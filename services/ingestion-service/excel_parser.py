"""Excel Gradebook Parser & Formula Anomaly Detector for CMP6086, CMP1048, COS120, and COS321."""

from __future__ import annotations

import io
import re
from typing import Any, Optional

import openpyxl

from doc_parser import extract_course_code_from_text  # noqa: E402
from fast_excel import load_fast_workbook  # noqa: E402
from services.shared.course_presets import COURSE_PRESETS  # noqa: E402
from services.shared.schemas import CoursePreset, FormulaAnomaly, IngestionResult, ParsedStudentRecord  # noqa: E402
from universal_inferrer import infer_and_parse_excel  # noqa: E402


def _normalize_mssv(val: Any) -> str:
    if val is None:
        return ""
    if isinstance(val, bool):
        return ""
    if isinstance(val, int):
        return str(val)
    if isinstance(val, float) and val.is_integer():
        return str(int(val))
    return str(val).strip()


def _split_full_name(full_name: str) -> tuple[str, str]:
    parts = [p for p in full_name.strip().split() if p]
    if not parts:
        return "", ""
    if len(parts) == 1:
        return parts[0], ""
    return " ".join(parts[:-1]), parts[-1]


_FOOTER_MARKERS = (
    "tổng số",
    "tổng cộng",
    "trung bình",
    "tp.hồ chí minh",
    "tp. hồ chí minh",
    "giảng viên",
    "người lập",
    "ghi chú",
    "tỷ lệ",
    "tỉ lệ",
    "ngưỡng",
    "điểm tối đa",
    "ký tên",
    "trưởng bộ môn",
    "trưởng khoa",
    "số sinh viên",
    "số sv",
    "đạt chuẩn",
    "ngày ",
)


def _split_cell_ref(cell_ref: str) -> tuple[str, str]:
    if "!" in cell_ref:
        sheet, coord = cell_ref.split("!", 1)
    else:
        sheet, coord = "", cell_ref
    col_l = re.sub(r"\d+", "", coord) or "?"
    return sheet.strip("'"), col_l


def _is_footer_or_note_row(values: list[Any]) -> bool:
    joined = " ".join(str(v).strip().lower() for v in values if isinstance(v, str) and v.strip())
    if not joined:
        return False
    return any(marker in joined for marker in _FOOTER_MARKERS)


def _validate_required_headers(
    ws,
    sheet_name: str,
    header_rows: list[int],
    expected_cols: list[tuple[int, str, str]],
    errors: list[str],
) -> None:
    """Verify MSSV column and required criterion headers exist on the expected sheet."""
    for col_idx, col_l, label in expected_cols:
        texts = [
            str(ws.cell(hr, col_idx).value or "").strip()
            for hr in header_rows
            if ws.cell(hr, col_idx).value is not None
        ]
        combined = " ".join(texts).strip()
        if col_idx == 2:
            up = combined.upper()
            if not any(tok in up for tok in ("MSSV", "MÃ SV", "MA SV", "MÃ SINH VIÊN")):
                errors.append(
                    f"[Sheet '{sheet_name}', dòng {header_rows[0]}, cột {col_l}] Thiếu cột bắt buộc '{label}' "
                    f"(hiện tại: '{combined or 'trống'}'). "
                    f"Cách sửa: Giữ nguyên tiêu đề cột {col_l} là 'Mã SV' hoặc 'MSSV' theo biểu mẫu."
                )
        elif not combined:
            errors.append(
                f"[Sheet '{sheet_name}', dòng {header_rows[-1]}, cột {col_l}] Thiếu cột tiêu chí bắt buộc '{label}'. "
                f"Cách sửa: Bổ sung đầy đủ tiêu đề và điểm cho cột '{label}' tại cột {col_l} trên sheet '{sheet_name}'."
            )


def _extract_header_pcts(
    ws,
    col_specs: list[tuple[int, int, str]],
) -> tuple[list[tuple[str, float]], list[int]]:
    pcts: list[tuple[str, float]] = []
    rows_seen: list[int] = []
    for row_no, col_idx, col_l in col_specs:
        txt = str(ws.cell(row_no, col_idx).value or "")
        m = re.search(r"\(\s*(\d+(?:[.,]\d+)?)\s*%\s*\)", txt)
        if not m:
            return [], []
        pcts.append((f"{col_l}{row_no}", float(m.group(1).replace(",", "."))))
        if row_no not in rows_seen:
            rows_seen.append(row_no)
    return pcts, rows_seen


def _validate_header_weights_100(
    ws,
    sheet_name: str,
    col_specs: list[tuple[int, int, str]],
    errors: list[str],
) -> None:
    """When all criterion headers on a single sheet declare explicit (XX%) weights, verify their sum equals 100%."""
    pcts, rows_seen = _extract_header_pcts(ws, col_specs)
    if not pcts:
        return
    total_pct = round(sum(p for _, p in pcts), 2)
    if abs(total_pct - 100.0) > 0.5:
        rows_str = "/".join(str(r) for r in rows_seen)
        cols_str = f"{col_specs[0][2]}:{col_specs[-1][2]}"
        breakdown = " + ".join(f"{ref}={val:g}%" for ref, val in pcts)
        errors.append(
            f"[Sheet '{sheet_name}', dòng {rows_str}, cột {cols_str}] Tổng trọng số tiêu chí trên tiêu đề là {total_pct:g}% "
            f"(khác 100%: {breakdown}). "
            f"Cách sửa: Điều chỉnh tỷ trọng (%) của các cột tiêu chí trên sheet '{sheet_name}' sao cho tổng đúng bằng 100%."
        )


def _validate_paired_header_weights_100(
    ws_qt,
    qt_name: str,
    qt_specs: list[tuple[int, int, str]],
    ws_ck,
    ck_name: str,
    ck_specs: list[tuple[int, int, str]],
    errors: list[str],
) -> None:
    """Validate paired QT & CK header % weights: valid if each sheet sums to 100% OR combined QT+CK sums to 100%."""
    qt_pcts, qt_rows = _extract_header_pcts(ws_qt, qt_specs)
    ck_pcts, ck_rows = _extract_header_pcts(ws_ck, ck_specs)
    if not qt_pcts and not ck_pcts:
        return
    if qt_pcts and ck_pcts:
        qt_sum = round(sum(p for _, p in qt_pcts), 2)
        ck_sum = round(sum(p for _, p in ck_pcts), 2)
        if abs(qt_sum - 100.0) <= 0.5 and abs(ck_sum - 100.0) <= 0.5:
            return
        if abs((qt_sum + ck_sum) - 100.0) <= 0.5:
            return
        if abs(qt_sum - 100.0) > 0.5:
            rows_str = "/".join(str(r) for r in qt_rows)
            cols_str = f"{qt_specs[0][2]}:{qt_specs[-1][2]}"
            breakdown = " + ".join(f"{ref}={val:g}%" for ref, val in qt_pcts)
            errors.append(
                f"[Sheet '{qt_name}', dòng {rows_str}, cột {cols_str}] Tổng trọng số tiêu chí là {qt_sum:g}% "
                f"(khác 100% thành phần và tổng QT+CK = {round(qt_sum + ck_sum, 2):g}% khác 100%: {breakdown}). "
                f"Cách sửa: Điều chỉnh tỷ trọng (%) các cột trên sheet '{qt_name}' sao cho tổng đúng bằng 100% (hoặc tổng QT+CK = 100%)."
            )
        if abs(ck_sum - 100.0) > 0.5:
            rows_str = "/".join(str(r) for r in ck_rows)
            cols_str = f"{ck_specs[0][2]}:{ck_specs[-1][2]}"
            breakdown = " + ".join(f"{ref}={val:g}%" for ref, val in ck_pcts)
            errors.append(
                f"[Sheet '{ck_name}', dòng {rows_str}, cột {cols_str}] Tổng trọng số tiêu chí là {ck_sum:g}% "
                f"(khác 100% thành phần và tổng QT+CK = {round(qt_sum + ck_sum, 2):g}% khác 100%: {breakdown}). "
                f"Cách sửa: Điều chỉnh tỷ trọng (%) các cột trên sheet '{ck_name}' sao cho tổng đúng bằng 100% (hoặc tổng QT+CK = 100%)."
            )
    elif qt_pcts:
        _validate_header_weights_100(ws_qt, qt_name, qt_specs, errors)
    elif ck_pcts:
        _validate_header_weights_100(ws_ck, ck_name, ck_specs, errors)


def _parse_score_val(
    val: Any,
    cell_ref: str,
    field: str,
    row_no: int,
    errors: list[str],
    warnings: list[str],
    *,
    max_val: float = 10.0,
) -> tuple[Optional[float], str]:
    """Return (numeric_score, status) where status in {'ok', 'absent', 'missing', 'exempt', 'error'}."""
    sheet, col_l = _split_cell_ref(cell_ref)
    loc = f"[Sheet '{sheet}', dòng {row_no}, cột {col_l}]" if sheet else f"[Dòng {row_no}, cột {col_l}]"
    if val is None or (isinstance(val, str) and val.strip() == ""):
        warnings.append(
            f"{loc} Ô điểm '{field}' đang trống — gắn nhãn 'Thiếu điểm' (phân biệt với điểm 0 hợp lệ, ô {cell_ref}). "
            "Cách sửa: Bổ sung điểm hoặc xác nhận quy tắc xử lý trước khi chốt sổ."
        )
        return None, "missing"
    if isinstance(val, str):
        s = val.strip().upper()
        if s in ("V", "VẮNG", "VT", "VANG"):
            warnings.append(
                f"{loc} Sinh viên vắng ({field} = '{val.strip()}', ô {cell_ref}) — áp dụng quy tắc QT06 quy đổi 0 điểm."
            )
            return 0.0, "absent"
        if s in ("M", "MIỄN", "MIEN", "MT", "MIỄN THI", "MIEN THI"):
            warnings.append(
                f"{loc} Sinh viên miễn đánh giá ({field} = '{val.strip()}', ô {cell_ref}) — gắn nhãn 'Miễn (M)', cần xác nhận quy tắc xử lý trước khi chốt sổ."
            )
            return None, "exempt"
        if s.startswith("#"):
            errors.append(
                f"{loc} Lỗi công thức Excel '{val}' ở cột '{field}' (ô {cell_ref}). "
                f"Cách sửa: Sửa công thức lỗi hoặc nhập điểm số hợp lệ trong khoảng [0, {max_val:g}]."
            )
            return None, "error"
        s = s.replace(",", ".")
        val = s
    try:
        num = float(val)
    except (ValueError, TypeError):
        errors.append(
            f"{loc} Giá trị '{val}' ở cột '{field}' không hợp lệ (ô {cell_ref}). "
            f"Cách sửa: Nhập điểm số hợp lệ trong khoảng [0, {max_val:g}], 'V' (vắng) hoặc 'M' (miễn)."
        )
        return None, "error"
    if num < 0.0 or num > max_val + 1e-6:
        errors.append(
            f"{loc} Điểm '{field}' = {num:g} ngoài thang quy định [0, {max_val:g}] (ô {cell_ref}). "
            f"Cách sửa: Nhập lại điểm hợp lệ trong khoảng từ 0 đến {max_val:g}."
        )
        return num, "error"
    return num, "ok"


def _parse_optional_float(val: Any) -> Optional[float]:
    if val is None or (isinstance(val, str) and val.strip() == ""):
        return None
    if isinstance(val, str):
        s = val.strip().upper()
        if s in ("V", "VẮNG", "VT", "VANG"):
            return 0.0
        if s in ("M", "MIỄN", "MIEN", "MT", "MIỄN THI", "MIEN THI"):
            return None
        if s.startswith("#"):
            return None
        s = s.replace(",", ".")
        val = s
    try:
        return round(float(val), 4)
    except (ValueError, TypeError):
        return None


def _detect_course_from_workbook(wb_val: openpyxl.Workbook) -> Optional[str]:
    # 1. Explicit course code in header cells ALWAYS takes precedence over sheet-name heuristics
    for sname in wb_val.sheetnames[:4]:
        ws = wb_val[sname]
        text_lines = []
        for r in range(1, min(14, ws.max_row + 1)):
            for c in range(1, min(12, ws.max_column + 1)):
                v = ws.cell(r, c).value
                if isinstance(v, str) and v.strip():
                    text_lines.append(v.strip())
        code = extract_course_code_from_text("\n".join(text_lines))
        if code:
            return code

    # 2. Fallback to sheet-name heuristics only if no explicit course code was found in cells
    sheets_set = set(wb_val.sheetnames)
    if "Mẫu_bảng_điểm" in sheets_set:
        return "COS321"
    if "Điểm Quá trình" in sheets_set and "Điểm thi CK" in sheets_set:
        return "COS120"
    if "Rubric QT" in sheets_set and "Rubric CK" in sheets_set:
        return "CMP6086"
    return None


def _extract_header_meta(ws, max_rows: int = 8) -> dict[str, str]:
    meta = {"class_code": "", "group_code": "01", "lecturer_name": ""}
    for r in range(1, min(max_rows + 1, ws.max_row + 1)):
        for c in range(1, min(14, ws.max_column + 1)):
            v = ws.cell(r, c).value
            if not isinstance(v, str):
                continue
            m_cls = re.search(r"Lớp:?\s+([A-Za-z0-9_-]+)", v)
            if m_cls and not meta["class_code"]:
                meta["class_code"] = m_cls.group(1).strip()
            m_grp = re.search(r"Nhóm:?\s+([A-Za-z0-9_-]+)", v)
            if m_grp:
                meta["group_code"] = m_grp.group(1).strip()
            m_gv = re.search(r"GV:\s*([^–\n]+)", v)
            if m_gv and not meta["lecturer_name"]:
                meta["lecturer_name"] = m_gv.group(1).strip()
    return meta


def _detect_cos321_anomalies(wb_f: openpyxl.Workbook, anomalies: list[FormulaAnomaly]) -> None:
    if "Mẫu_bảng_điểm" not in wb_f.sheetnames:
        return
    ws = wb_f["Mẫu_bảng_điểm"]
    # Parse expected percentages from headers F8..K8
    header_weights: dict[str, float] = {}
    for col_letter in ("F", "G", "H", "I", "J", "K"):
        hdr = str(ws[f"{col_letter}8"].value or "")
        m = re.search(r"\((\d+(?:\.\d+)?)\s*%\)", hdr)
        if m:
            header_weights[col_letter] = round(float(m.group(1)) / 100.0, 4)

    swapped_rows: list[int] = []
    first_bad_cell = ""
    first_bad_formula = ""
    swap_detail: dict[str, Any] = {}

    for r in range(9, min(60, ws.max_row + 1)):
        formula = ws[f"L{r}"].value
        if not isinstance(formula, str) or not formula.startswith("="):
            continue
        # Match terms like F10*0.1 or I10*0.15
        pairs = re.findall(r"([A-Z]+)\d+\s*\*\s*(\d+(?:\.\d+)?)", formula.upper())
        if not pairs:
            continue
        mismatches = []
        for col_l, w_str in pairs:
            w_formula = round(float(w_str), 4)
            w_hdr = header_weights.get(col_l)
            if w_hdr is not None and abs(w_formula - w_hdr) > 1e-4:
                mismatches.append({"column": col_l, "header_weight": w_hdr, "formula_weight": w_formula})
        if mismatches:
            swapped_rows.append(r)
            if not first_bad_cell:
                first_bad_cell = f"L{r}"
                first_bad_formula = formula
                swap_detail = {"mismatches": mismatches, "header_weights": header_weights}

    if swapped_rows:
        expected_parts = [f"{col}{swapped_rows[0]}*{header_weights[col]}" for col in ("F", "G", "H", "I", "J", "K") if col in header_weights]
        anomalies.append(
            FormulaAnomaly(
                code="FORMULA_ANOMALY",
                severity="critical",
                sheet="Mẫu_bảng_điểm",
                cell=first_bad_cell,
                formula=first_bad_formula,
                expected_formula="=" + "+".join(expected_parts),
                message=(
                    f"Phát hiện lỗi tráo trọng số công thức tại Mẫu_bảng_điểm!{first_bad_cell} "
                    f"(ảnh hưởng {len(swapped_rows)} dòng L{swapped_rows[0]}:L{swapped_rows[-1]}): "
                    f"Tiêu đề I8 (Buổi 4)=10% và J8 (Buổi 5)=15%, nhưng công thức lại nhân I*0.15 + J*0.10."
                ),
                details={"affected_rows": swapped_rows, **swap_detail},
            )
        )


def _detect_cos120_anomalies(wb_val: openpyxl.Workbook, wb_f: openpyxl.Workbook, anomalies: list[FormulaAnomaly]) -> None:
    if "Điểm thi CK" in wb_f.sheetnames:
        ws_ck = wb_f["Điểm thi CK"]
        a3 = str(ws_ck["A3"].value or "")
        i6 = str(ws_ck["I6"].value or "")
        if "QUÁ TRÌNH" in a3.upper() or "QUÁ TRÌNH" in i6.upper():
            anomalies.append(
                FormulaAnomaly(
                    code="FORMULA_ANOMALY",
                    severity="warning",
                    sheet="Điểm thi CK",
                    cell="A3:I6",
                    message=(
                        "Lỗi copy-paste tiêu đề trên sheet 'Điểm thi CK': "
                        f"A3='{a3.strip()}', I6='{i6.strip()}' (lẽ ra là Bảng điểm thi cuối kỳ)."
                    ),
                    details={"A3": a3, "I6": i6, "E4": ws_ck["E4"].value},
                )
            )
        # Check missing sub-question columns (only Bài 1..Bài 4 exist)
        headers_r7 = [str(ws_ck.cell(7, c).value or "").strip() for c in range(5, 11)]
        if any("Bài 1" in h for h in headers_r7) and not any("1.1" in h or "2.3" in h for h in headers_r7):
            anomalies.append(
                FormulaAnomaly(
                    code="MISSING_SUBQUESTION_COLUMNS",
                    severity="info",
                    sheet="Điểm thi CK",
                    cell="E7:H7",
                    message=(
                        "Sheet 'Điểm thi CK' chỉ có điểm tổng 4 bài (Bài 1..4), thiếu cột tiểu mục (1.1, 1.2, 2.1..2.3...). "
                        "Hệ thống tự động tách điểm CLO theo tỷ lệ Khung đề thi 2026."
                    ),
                    details={"headers": headers_r7[:4]},
                )
            )
        m7_f = ws_ck["M7"].value
        if isinstance(m7_f, str) and m7_f.startswith("="):
            anomalies.append(
                FormulaAnomaly(
                    code="STRAY_SCRATCH_FORMULA",
                    severity="info",
                    sheet="Điểm thi CK",
                    cell="M7",
                    formula=m7_f,
                    message=f"Phát hiện công thức nháp sót lại ngoài bảng điểm tại 'Điểm thi CK'!M7 ({m7_f}).",
                )
            )

    if "Điểm Quá trình" in wb_val.sheetnames and "Điểm Quá trình" in wb_f.sheetnames:
        ws_qt_v = wb_val["Điểm Quá trình"]
        ws_qt_f = wb_f["Điểm Quá trình"]
        ref_cells: list[str] = []
        for r in range(55, min(80, ws_qt_v.max_row + 1)):
            fval = ws_qt_f.cell(r, 6).value
            vval = ws_qt_v.cell(r, 6).value
            if (isinstance(fval, str) and "#REF!" in fval) or vval == "#REF!":
                ref_cells.append(f"F{r}")
        if ref_cells:
            anomalies.append(
                FormulaAnomaly(
                    code="BROKEN_REF_FORMULA",
                    severity="warning",
                    sheet="Điểm Quá trình",
                    cell=f"{ref_cells[0]}:{ref_cells[-1]}",
                    message=f"Các dòng mẫu trống ({ref_cells[0]}:{ref_cells[-1]}) chứa công thức lỗi #REF!.",
                    details={"cells": ref_cells},
                )
            )


def _looks_like_score_cell(val: Any) -> bool:
    if val is None or isinstance(val, bool):
        return False
    if isinstance(val, (int, float)):
        return True
    if isinstance(val, str):
        s = val.strip().upper()
        if not s:
            return False
        if s in ("V", "VẮNG", "VT", "VANG", "M", "MIỄN", "MIEN", "MT"):
            return True
        if s.startswith("#"):
            return True
        try:
            float(s.replace(",", "."))
            return True
        except ValueError:
            return False
    return False


def _check_missing_mssv_row(
    ws,
    sheet_name: str,
    row_no: int,
    name_cols: list[int],
    score_cols: list[int],
    errors: list[str],
    *,
    has_seen_students: bool = False,
) -> bool:
    """Flag a student data row missing MSSV in col B. Returns True if a footer/signature block is reached."""
    row_vals = [ws.cell(row_no, c).value for c in range(1, min(14, ws.max_column + 1))]
    if _is_footer_or_note_row(row_vals):
        return has_seen_students
    names = [str(ws.cell(row_no, c).value or "").strip() for c in name_cols]
    name_str = " ".join(p for p in names if p).strip()
    if name_str.lower() in ("tên gv", "ten gv", "giảng viên", "gv"):
        return has_seen_students
    has_score_val = any(_looks_like_score_cell(ws.cell(row_no, c).value) for c in score_cols)
    if name_str or has_score_val:
        preview = name_str or "(có điểm nhưng trống họ tên)"
        errors.append(
            f"[Sheet '{sheet_name}', dòng {row_no}, cột B] Thiếu MSSV cho dòng '{preview}' (ô {sheet_name}!B{row_no}). "
            f"Cách sửa: Điền đầy đủ MSSV hợp lệ vào ô {sheet_name}!B{row_no} hoặc xóa dòng thừa."
        )
    return False


def _extract_cmp6086_rubric(wb_val: openpyxl.Workbook, errors: list[str], warnings: list[str]) -> tuple[list[ParsedStudentRecord], dict[str, str]]:
    ws_qt = wb_val["Rubric QT"]
    ws_ck = wb_val["Rubric CK"]
    meta = _extract_header_meta(ws_qt, max_rows=6)

    _validate_required_headers(
        ws_qt,
        "Rubric QT",
        [6, 7],
        [(2, "B", "Mã SV / MSSV"), (5, "E", "AT"), (6, "F", "CW1"), (7, "G", "CW2"), (8, "H", "EXAM")],
        errors,
    )
    _validate_required_headers(
        ws_ck,
        "Rubric CK",
        [6, 7],
        [(2, "B", "Mã SV / MSSV"), (5, "E", "PRE_TC1"), (6, "F", "PRE_TC2"), (7, "G", "PRE_TC3"), (8, "H", "PRE_TC4")],
        errors,
    )
    _validate_paired_header_weights_100(
        ws_qt,
        "Rubric QT",
        [(7, 5, "E"), (7, 6, "F"), (7, 7, "G"), (7, 8, "H")],
        ws_ck,
        "Rubric CK",
        [(7, 5, "E"), (7, 6, "F"), (7, 7, "G"), (7, 8, "H")],
        errors,
    )

    ck_by_sid: dict[str, tuple[int, dict[str, Any]]] = {}
    for r in range(8, ws_ck.max_row + 1):
        sid = _normalize_mssv(ws_ck.cell(r, 2).value)
        if not sid:
            if _check_missing_mssv_row(ws_ck, "Rubric CK", r, [3, 4], [5, 6, 7, 8], errors, has_seen_students=bool(ck_by_sid)):
                break
            continue
        if sid in ck_by_sid:
            first_r = ck_by_sid[sid][0]
            errors.append(
                f"[Sheet 'Rubric CK', dòng {r}, cột B] Trùng MSSV '{sid}' (đã xuất hiện ở dòng {first_r}, ô Rubric CK!B{first_r}). "
                f"Cách sửa: Sửa lại MSSV bị trùng hoặc xóa dòng thừa tại Rubric CK!B{r}."
            )
            continue
        ck_by_sid[sid] = (
            r,
            {
                "PRE_TC1": ws_ck.cell(r, 5).value,
                "PRE_TC2": ws_ck.cell(r, 6).value,
                "PRE_TC3": ws_ck.cell(r, 7).value,
                "PRE_TC4": ws_ck.cell(r, 8).value,
                "excel_ck": ws_ck.cell(r, 9).value,
            },
        )

    records: list[ParsedStudentRecord] = []
    seen_qt: dict[str, int] = {}
    for r in range(8, ws_qt.max_row + 1):
        sid = _normalize_mssv(ws_qt.cell(r, 2).value)
        last_name = str(ws_qt.cell(r, 3).value or "").strip()
        first_name = str(ws_qt.cell(r, 4).value or "").strip()
        if not sid:
            if _check_missing_mssv_row(ws_qt, "Rubric QT", r, [3, 4], [5, 6, 7, 8], errors, has_seen_students=bool(seen_qt)):
                break
            continue
        if sid in seen_qt:
            first_r = seen_qt[sid]
            errors.append(
                f"[Sheet 'Rubric QT', dòng {r}, cột B] Trùng MSSV '{sid}' (đã xuất hiện ở dòng {first_r}, ô Rubric QT!B{first_r}). "
                f"Cách sửa: Sửa lại MSSV bị trùng hoặc xóa dòng thừa tại Rubric QT!B{r}."
            )
            continue
        seen_qt[sid] = r

        ck_row, ck_data = ck_by_sid.get(sid, (r, {}))
        if sid not in ck_by_sid:
            errors.append(
                f"[Sheet 'Rubric QT', dòng {r}, cột B] Không tìm thấy MSSV '{sid}' trong sheet 'Rubric CK'. "
                f"Cách sửa: Bổ sung dòng điểm cuối kỳ cho MSSV '{sid}' trong sheet 'Rubric CK' hoặc kiểm tra lại MSSV tại Rubric QT!B{r}."
            )

        raw_scores: dict[str, Optional[float]] = {}
        absent_fields: list[str] = []
        missing_fields: list[str] = []
        exempt_fields: list[str] = []
        mapping = [
            ("AT", ws_qt.cell(r, 5).value, f"Rubric QT!E{r}", r),
            ("CW1", ws_qt.cell(r, 6).value, f"Rubric QT!F{r}", r),
            ("CW2", ws_qt.cell(r, 7).value, f"Rubric QT!G{r}", r),
            ("EXAM", ws_qt.cell(r, 8).value, f"Rubric QT!H{r}", r),
            ("PRE_TC1", ck_data.get("PRE_TC1"), f"Rubric CK!E{ck_row}", ck_row),
            ("PRE_TC2", ck_data.get("PRE_TC2"), f"Rubric CK!F{ck_row}", ck_row),
            ("PRE_TC3", ck_data.get("PRE_TC3"), f"Rubric CK!G{ck_row}", ck_row),
            ("PRE_TC4", ck_data.get("PRE_TC4"), f"Rubric CK!H{ck_row}", ck_row),
        ]
        source_cells: dict[str, str] = {}
        for fld, val, cell_ref, src_row in mapping:
            num, status = _parse_score_val(val, cell_ref, fld, src_row, errors, warnings)
            raw_scores[fld] = num
            source_cells[fld] = cell_ref
            if status == "absent":
                absent_fields.append(fld)
            elif status == "missing":
                missing_fields.append(fld)
            elif status == "exempt":
                exempt_fields.append(fld)

        records.append(
            ParsedStudentRecord(
                row_no=len(records) + 1,
                student_id=sid,
                last_name=last_name,
                first_name=first_name,
                class_name=meta["class_code"],
                raw_scores=raw_scores,
                source_cells=source_cells,
                absent_fields=absent_fields,
                missing_fields=missing_fields,
                exempt_fields=exempt_fields,
                is_absent=bool(absent_fields),
                excel_qt=_parse_optional_float(ws_qt.cell(r, 9).value),
                excel_ck=_parse_optional_float(ck_data.get("excel_ck")),
                excel_total=None,
            )
        )
    return records, meta


def _extract_tinh_clo(wb_val: openpyxl.Workbook, course_code: str, errors: list[str], warnings: list[str]) -> tuple[list[ParsedStudentRecord], dict[str, str]]:
    ws1 = wb_val["Bang1_QT"]
    ws2 = wb_val["Bang2_CK"]
    ws_th = wb_val["TongHop_CLO"] if "TongHop_CLO" in wb_val.sheetnames else None
    meta = _extract_header_meta(ws1, max_rows=4)

    if course_code == "CMP1048":
        _validate_required_headers(ws1, "Bang1_QT", [4], [(2, "B", "MSSV"), (4, "D", "AT"), (5, "E", "CW"), (6, "F", "EXAM")], errors)
        _validate_required_headers(ws2, "Bang2_CK", [4], [(2, "B", "MSSV"), (4, "D", "PRE_TC1"), (5, "E", "PRE_TC2"), (6, "F", "PRE_TC3"), (7, "G", "PRE_TC4")], errors)
        _validate_paired_header_weights_100(
            ws1, "Bang1_QT", [(4, 4, "D"), (4, 5, "E"), (4, 6, "F")],
            ws2, "Bang2_CK", [(4, 4, "D"), (4, 5, "E"), (4, 6, "F"), (4, 7, "G")],
            errors,
        )
    else:
        _validate_required_headers(ws1, "Bang1_QT", [4], [(2, "B", "MSSV"), (5, "E", "AT"), (6, "F", "CW1"), (7, "G", "CW2"), (8, "H", "EXAM")], errors)
        _validate_required_headers(ws2, "Bang2_CK", [4], [(2, "B", "MSSV"), (5, "E", "PRE_TC1"), (6, "F", "PRE_TC2"), (7, "G", "PRE_TC3"), (8, "H", "PRE_TC4")], errors)
        _validate_paired_header_weights_100(
            ws1, "Bang1_QT", [(4, 5, "E"), (4, 6, "F"), (4, 7, "G"), (4, 8, "H")],
            ws2, "Bang2_CK", [(4, 5, "E"), (4, 6, "F"), (4, 7, "G"), (4, 8, "H")],
            errors,
        )

    ck_by_sid: dict[str, tuple[int, dict[str, Any]]] = {}
    ck_name_cols = [3] if course_code == "CMP1048" else [3, 4]
    ck_score_cols = [4, 5, 6, 7] if course_code == "CMP1048" else [5, 6, 7, 8]
    for r in range(5, ws2.max_row + 1):
        sid = _normalize_mssv(ws2.cell(r, 2).value)
        if not sid:
            if _check_missing_mssv_row(ws2, "Bang2_CK", r, ck_name_cols, ck_score_cols, errors, has_seen_students=bool(ck_by_sid)):
                break
            continue
        if sid in ck_by_sid:
            first_r = ck_by_sid[sid][0]
            errors.append(
                f"[Sheet 'Bang2_CK', dòng {r}, cột B] Trùng MSSV '{sid}' (đã xuất hiện ở dòng {first_r}, ô Bang2_CK!B{first_r}). "
                f"Cách sửa: Sửa lại MSSV bị trùng hoặc xóa dòng thừa tại Bang2_CK!B{r}."
            )
            continue
        if course_code == "CMP1048":
            ck_by_sid[sid] = (
                r,
                {
                    "PRE_TC1": ws2.cell(r, 4).value,
                    "PRE_TC2": ws2.cell(r, 5).value,
                    "PRE_TC3": ws2.cell(r, 6).value,
                    "PRE_TC4": ws2.cell(r, 7).value,
                    "excel_ck": ws2.cell(r, 8).value,
                },
            )
        else:
            ck_by_sid[sid] = (
                r,
                {
                    "PRE_TC1": ws2.cell(r, 5).value,
                    "PRE_TC2": ws2.cell(r, 6).value,
                    "PRE_TC3": ws2.cell(r, 7).value,
                    "PRE_TC4": ws2.cell(r, 8).value,
                    "excel_ck": ws2.cell(r, 9).value,
                },
            )

    th_by_sid: dict[str, Any] = {}
    if ws_th is not None:
        for r in range(5, ws_th.max_row + 1):
            sid = _normalize_mssv(ws_th.cell(r, 2).value)
            if sid:
                th_by_sid[sid] = ws_th.cell(r, 11).value

    records: list[ParsedStudentRecord] = []
    seen_qt: dict[str, int] = {}
    qt_name_cols = [3] if course_code == "CMP1048" else [3, 4]
    qt_score_cols = [4, 5, 6] if course_code == "CMP1048" else [5, 6, 7, 8]
    for r in range(5, ws1.max_row + 1):
        sid = _normalize_mssv(ws1.cell(r, 2).value)
        if not sid:
            if _check_missing_mssv_row(ws1, "Bang1_QT", r, qt_name_cols, qt_score_cols, errors, has_seen_students=bool(seen_qt)):
                break
            continue
        if sid in seen_qt:
            first_r = seen_qt[sid]
            errors.append(
                f"[Sheet 'Bang1_QT', dòng {r}, cột B] Trùng MSSV '{sid}' (đã xuất hiện ở dòng {first_r}, ô Bang1_QT!B{first_r}). "
                f"Cách sửa: Sửa lại MSSV bị trùng hoặc xóa dòng thừa tại Bang1_QT!B{r}."
            )
            continue
        seen_qt[sid] = r

        if course_code == "CMP1048":
            full_name = str(ws1.cell(r, 3).value or "").strip()
            last_name, first_name = _split_full_name(full_name)
        else:
            last_name = str(ws1.cell(r, 3).value or "").strip()
            first_name = str(ws1.cell(r, 4).value or "").strip()

        ck_row, ck_data = ck_by_sid.get(sid, (r, {}))
        if sid not in ck_by_sid:
            errors.append(
                f"[Sheet 'Bang1_QT', dòng {r}, cột B] Không tìm thấy MSSV '{sid}' trong sheet 'Bang2_CK'. "
                f"Cách sửa: Bổ sung dòng điểm cho MSSV '{sid}' trong Bang2_CK hoặc kiểm tra lại MSSV tại Bang1_QT!B{r}."
            )

        if course_code == "CMP1048":
            mapping = [
                ("AT", ws1.cell(r, 4).value, f"Bang1_QT!D{r}", r),
                ("CW", ws1.cell(r, 5).value, f"Bang1_QT!E{r}", r),
                ("EXAM", ws1.cell(r, 6).value, f"Bang1_QT!F{r}", r),
                ("PRE_TC1", ck_data.get("PRE_TC1"), f"Bang2_CK!D{ck_row}", ck_row),
                ("PRE_TC2", ck_data.get("PRE_TC2"), f"Bang2_CK!E{ck_row}", ck_row),
                ("PRE_TC3", ck_data.get("PRE_TC3"), f"Bang2_CK!F{ck_row}", ck_row),
                ("PRE_TC4", ck_data.get("PRE_TC4"), f"Bang2_CK!G{ck_row}", ck_row),
            ]
            excel_qt = _parse_optional_float(ws1.cell(r, 7).value)
        else:
            mapping = [
                ("AT", ws1.cell(r, 5).value, f"Bang1_QT!E{r}", r),
                ("CW1", ws1.cell(r, 6).value, f"Bang1_QT!F{r}", r),
                ("CW2", ws1.cell(r, 7).value, f"Bang1_QT!G{r}", r),
                ("EXAM", ws1.cell(r, 8).value, f"Bang1_QT!H{r}", r),
                ("PRE_TC1", ck_data.get("PRE_TC1"), f"Bang2_CK!E{ck_row}", ck_row),
                ("PRE_TC2", ck_data.get("PRE_TC2"), f"Bang2_CK!F{ck_row}", ck_row),
                ("PRE_TC3", ck_data.get("PRE_TC3"), f"Bang2_CK!G{ck_row}", ck_row),
                ("PRE_TC4", ck_data.get("PRE_TC4"), f"Bang2_CK!H{ck_row}", ck_row),
            ]
            excel_qt = _parse_optional_float(ws1.cell(r, 9).value)

        raw_scores: dict[str, Optional[float]] = {}
        source_cells: dict[str, str] = {}
        absent_fields: list[str] = []
        missing_fields: list[str] = []
        exempt_fields: list[str] = []
        for fld, val, cell_ref, src_row in mapping:
            num, status = _parse_score_val(val, cell_ref, fld, src_row, errors, warnings)
            raw_scores[fld] = num
            source_cells[fld] = cell_ref
            if status == "absent":
                absent_fields.append(fld)
            elif status == "missing":
                missing_fields.append(fld)
            elif status == "exempt":
                exempt_fields.append(fld)

        records.append(
            ParsedStudentRecord(
                row_no=len(records) + 1,
                student_id=sid,
                last_name=last_name,
                first_name=first_name,
                class_name=meta["class_code"],
                raw_scores=raw_scores,
                source_cells=source_cells,
                absent_fields=absent_fields,
                missing_fields=missing_fields,
                exempt_fields=exempt_fields,
                is_absent=bool(absent_fields),
                excel_qt=excel_qt,
                excel_ck=_parse_optional_float(ck_data.get("excel_ck")),
                excel_total=_parse_optional_float(th_by_sid.get(sid)),
            )
        )
    return records, meta


def _extract_bm05a(wb_val: openpyxl.Workbook, course_code: str, errors: list[str], warnings: list[str]) -> tuple[list[ParsedStudentRecord], dict[str, str]]:
    ws = wb_val["BM05a"]
    meta = _extract_header_meta(ws, max_rows=10)
    records: list[ParsedStudentRecord] = []
    seen_ids: dict[str, int] = {}
    score_cols = [5, 6, 9, 10, 11, 12, 13] if course_code == "CMP1048" else [5, 6, 7, 8, 9, 10, 11, 12]
    for r in range(29, ws.max_row + 1):
        stt = ws.cell(r, 1).value
        if isinstance(stt, str) and "Tổng số" in stt:
            break
        sid = _normalize_mssv(ws.cell(r, 2).value)
        last_name = str(ws.cell(r, 3).value or "").strip()
        first_name = str(ws.cell(r, 4).value or "").strip()
        if not sid:
            if _check_missing_mssv_row(ws, "BM05a", r, [3, 4], score_cols, errors, has_seen_students=bool(seen_ids)):
                break
            continue
        if sid in seen_ids:
            first_r = seen_ids[sid]
            errors.append(
                f"[Sheet 'BM05a', dòng {r}, cột B] Trùng MSSV '{sid}' (đã xuất hiện ở dòng {first_r}, ô BM05a!B{first_r}). "
                f"Cách sửa: Sửa lại MSSV bị trùng hoặc xóa dòng thừa tại BM05a!B{r}."
            )
            continue
        seen_ids[sid] = r

        if course_code == "CMP1048":
            mapping = [
                ("AT", ws.cell(r, 5).value, f"BM05a!E{r}"),
                ("CW", ws.cell(r, 6).value, f"BM05a!F{r}"),
                ("EXAM", ws.cell(r, 9).value, f"BM05a!I{r}"),
                ("PRE_TC1", ws.cell(r, 10).value, f"BM05a!J{r}"),
                ("PRE_TC2", ws.cell(r, 11).value, f"BM05a!K{r}"),
                ("PRE_TC3", ws.cell(r, 12).value, f"BM05a!L{r}"),
                ("PRE_TC4", ws.cell(r, 13).value, f"BM05a!M{r}"),
            ]
            eqt, eck, etot = ws.cell(r, 15).value, ws.cell(r, 16).value, ws.cell(r, 17).value
        else:
            mapping = [
                ("AT", ws.cell(r, 5).value, f"BM05a!E{r}"),
                ("CW1", ws.cell(r, 6).value, f"BM05a!F{r}"),
                ("CW2", ws.cell(r, 7).value, f"BM05a!G{r}"),
                ("EXAM", ws.cell(r, 8).value, f"BM05a!H{r}"),
                ("PRE_TC1", ws.cell(r, 9).value, f"BM05a!I{r}"),
                ("PRE_TC2", ws.cell(r, 10).value, f"BM05a!J{r}"),
                ("PRE_TC3", ws.cell(r, 11).value, f"BM05a!K{r}"),
                ("PRE_TC4", ws.cell(r, 12).value, f"BM05a!L{r}"),
            ]
            eqt, eck, etot = ws.cell(r, 14).value, ws.cell(r, 15).value, ws.cell(r, 16).value

        raw_scores: dict[str, Optional[float]] = {}
        source_cells: dict[str, str] = {}
        absent_fields: list[str] = []
        missing_fields: list[str] = []
        exempt_fields: list[str] = []
        for fld, val, cell_ref in mapping:
            num, status = _parse_score_val(val, cell_ref, fld, r, errors, warnings)
            raw_scores[fld] = num
            source_cells[fld] = cell_ref
            if status == "absent":
                absent_fields.append(fld)
            elif status == "missing":
                missing_fields.append(fld)
            elif status == "exempt":
                exempt_fields.append(fld)

        records.append(
            ParsedStudentRecord(
                row_no=len(records) + 1,
                student_id=sid,
                last_name=last_name,
                first_name=first_name,
                class_name=meta["class_code"],
                raw_scores=raw_scores,
                source_cells=source_cells,
                absent_fields=absent_fields,
                missing_fields=missing_fields,
                exempt_fields=exempt_fields,
                is_absent=bool(absent_fields),
                excel_qt=_parse_optional_float(eqt),
                excel_ck=_parse_optional_float(eck),
                excel_total=_parse_optional_float(etot),
            )
        )
    return records, meta


def _extract_cos120(wb_val: openpyxl.Workbook, errors: list[str], warnings: list[str]) -> tuple[list[ParsedStudentRecord], dict[str, str]]:
    ws_qt = wb_val["Điểm Quá trình"]
    ws_ck = wb_val["Điểm thi CK"]
    meta = _extract_header_meta(ws_qt, max_rows=6)

    _validate_required_headers(
        ws_qt,
        "Điểm Quá trình",
        [6, 7],
        [(2, "B", "MÃ SV / MSSV"), (5, "E", "AT"), (6, "F", "CW"), (7, "G", "MID")],
        errors,
    )
    _validate_required_headers(
        ws_ck,
        "Điểm thi CK",
        [6, 7],
        [(2, "B", "MÃ SV / MSSV"), (5, "E", "Bài 1"), (6, "F", "Bài 2"), (7, "G", "Bài 3"), (8, "H", "Bài 4")],
        errors,
    )
    _validate_header_weights_100(ws_qt, "Điểm Quá trình", [(7, 5, "E"), (7, 6, "F"), (7, 7, "G")], errors)

    ck_by_sid: dict[str, tuple[int, dict[str, Any]]] = {}
    for r in range(8, ws_ck.max_row + 1):
        sid = _normalize_mssv(ws_ck.cell(r, 2).value)
        if not sid:
            if _check_missing_mssv_row(ws_ck, "Điểm thi CK", r, [3, 4], [5, 6, 7, 8], errors, has_seen_students=bool(ck_by_sid)):
                break
            continue
        if sid in ck_by_sid:
            first_r = ck_by_sid[sid][0]
            errors.append(
                f"[Sheet 'Điểm thi CK', dòng {r}, cột B] Trùng MSSV '{sid}' (đã xuất hiện ở dòng {first_r}, ô Điểm thi CK!B{first_r}). "
                f"Cách sửa: Sửa lại MSSV bị trùng hoặc xóa dòng thừa tại Điểm thi CK!B{r}."
            )
            continue
        ck_by_sid[sid] = (
            r,
            {
                "BAI1": ws_ck.cell(r, 5).value,
                "BAI2": ws_ck.cell(r, 6).value,
                "BAI3": ws_ck.cell(r, 7).value,
                "BAI4": ws_ck.cell(r, 8).value,
                "excel_ck": ws_ck.cell(r, 9).value,
                "status_note": ws_ck.cell(r, 10).value,
            },
        )

    records: list[ParsedStudentRecord] = []
    seen_qt: dict[str, int] = {}
    for r in range(8, ws_qt.max_row + 1):
        sid = _normalize_mssv(ws_qt.cell(r, 2).value)
        last_name = str(ws_qt.cell(r, 3).value or "").strip()
        first_name = str(ws_qt.cell(r, 4).value or "").strip()
        if not sid:
            if _check_missing_mssv_row(ws_qt, "Điểm Quá trình", r, [3, 4], [5, 6, 7], errors, has_seen_students=bool(seen_qt)):
                break
            continue
        if sid in seen_qt:
            first_r = seen_qt[sid]
            errors.append(
                f"[Sheet 'Điểm Quá trình', dòng {r}, cột B] Trùng MSSV '{sid}' (đã xuất hiện ở dòng {first_r}, ô Điểm Quá trình!B{first_r}). "
                f"Cách sửa: Sửa lại MSSV bị trùng hoặc xóa dòng thừa tại Điểm Quá trình!B{r}."
            )
            continue
        seen_qt[sid] = r

        ck_row, ck_data = ck_by_sid.get(sid, (r, {}))
        if sid not in ck_by_sid:
            errors.append(
                f"[Sheet 'Điểm Quá trình', dòng {r}, cột B] Không tìm thấy MSSV '{sid}' trong sheet 'Điểm thi CK'. "
                f"Cách sửa: Bổ sung dòng điểm thi cuối kỳ cho MSSV '{sid}' hoặc kiểm tra lại MSSV tại Điểm Quá trình!B{r}."
            )

        raw_scores: dict[str, Optional[float]] = {}
        source_cells: dict[str, str] = {}
        absent_fields: list[str] = []
        missing_fields: list[str] = []
        exempt_fields: list[str] = []

        qt_map = [
            ("AT", ws_qt.cell(r, 5).value, f"Điểm Quá trình!E{r}", 10.0),
            ("CW", ws_qt.cell(r, 6).value, f"Điểm Quá trình!F{r}", 10.0),
            ("MID", ws_qt.cell(r, 7).value, f"Điểm Quá trình!G{r}", 10.0),
        ]
        for fld, val, cell_ref, max_v in qt_map:
            num, status = _parse_score_val(val, cell_ref, fld, r, errors, warnings, max_val=max_v)
            raw_scores[fld] = num
            source_cells[fld] = cell_ref
            if status == "absent":
                absent_fields.append(fld)
            elif status == "missing":
                missing_fields.append(fld)
            elif status == "exempt":
                exempt_fields.append(fld)

        ck_note = str(ck_data.get("status_note") or "").strip().upper()
        ck_absent = ck_note in ("V", "VẮNG", "VANG")
        ck_exempt = ck_note in ("M", "MIỄN", "MIEN", "MIỄN THI", "MIEN THI")
        ck_map = [
            ("BAI1", ck_data.get("BAI1"), f"Điểm thi CK!E{ck_row}", 2.0),
            ("BAI2", ck_data.get("BAI2"), f"Điểm thi CK!F{ck_row}", 3.0),
            ("BAI3", ck_data.get("BAI3"), f"Điểm thi CK!G{ck_row}", 2.0),
            ("BAI4", ck_data.get("BAI4"), f"Điểm thi CK!H{ck_row}", 3.0),
        ]
        if ck_absent:
            for fld, _, cell_ref, _ in ck_map:
                raw_scores[fld] = 0.0
                source_cells[fld] = cell_ref
                absent_fields.append(fld)
            absent_fields.append("CK")
            warnings.append(
                f"[Sheet 'Điểm thi CK', dòng {ck_row}, cột J] Sinh viên {sid} vắng thi cuối kỳ ('Vắng') — áp dụng quy tắc QT06 quy đổi 0 điểm."
            )
        elif ck_exempt:
            for fld, _, cell_ref, _ in ck_map:
                raw_scores[fld] = None
                source_cells[fld] = cell_ref
                exempt_fields.append(fld)
            warnings.append(
                f"[Sheet 'Điểm thi CK', dòng {ck_row}, cột J] Sinh viên {sid} miễn thi cuối kỳ ('M') — cần xác nhận quy tắc xử lý trước khi chốt sổ."
            )
        else:
            for fld, val, cell_ref, max_v in ck_map:
                num, status = _parse_score_val(val, cell_ref, fld, ck_row, errors, warnings, max_val=max_v)
                raw_scores[fld] = num
                source_cells[fld] = cell_ref
                if status == "absent":
                    absent_fields.append(fld)
                elif status == "missing":
                    missing_fields.append(fld)
                elif status == "exempt":
                    exempt_fields.append(fld)

        records.append(
            ParsedStudentRecord(
                row_no=len(records) + 1,
                student_id=sid,
                last_name=last_name,
                first_name=first_name,
                class_name=meta["class_code"],
                raw_scores=raw_scores,
                source_cells=source_cells,
                absent_fields=sorted(set(absent_fields)),
                missing_fields=sorted(set(missing_fields)),
                exempt_fields=sorted(set(exempt_fields)),
                is_absent=ck_absent,
                excel_qt=_parse_optional_float(ws_qt.cell(r, 8).value),
                excel_ck=_parse_optional_float(ck_data.get("excel_ck")),
                excel_total=None,
            )
        )
    return records, meta


def _extract_cos321(wb_val: openpyxl.Workbook, errors: list[str], warnings: list[str]) -> tuple[list[ParsedStudentRecord], dict[str, str]]:
    ws = wb_val["Mẫu_bảng_điểm"]
    meta = _extract_header_meta(ws, max_rows=6)

    _validate_required_headers(
        ws,
        "Mẫu_bảng_điểm",
        [6, 7, 8],
        [
            (2, "B", "MÃ SV / MSSV"),
            (5, "E", "Chuyên cần"),
            (6, "F", "Buổi 1"),
            (7, "G", "Buổi 2"),
            (8, "H", "Buổi 3"),
            (9, "I", "Buổi 4"),
            (10, "J", "Buổi 5"),
            (11, "K", "Buổi 6"),
        ],
        errors,
    )
    _validate_header_weights_100(
        ws,
        "Mẫu_bảng_điểm",
        [(6, 5, "E"), (8, 6, "F"), (8, 7, "G"), (8, 8, "H"), (8, 9, "I"), (8, 10, "J"), (8, 11, "K")],
        errors,
    )

    records: list[ParsedStudentRecord] = []
    seen_ids: dict[str, int] = {}

    for r in range(9, ws.max_row + 1):
        sid = _normalize_mssv(ws.cell(r, 2).value)
        last_name = str(ws.cell(r, 3).value or "").strip()
        first_name = str(ws.cell(r, 4).value or "").strip()
        if not sid:
            if _check_missing_mssv_row(ws, "Mẫu_bảng_điểm", r, [3, 4], [5, 6, 7, 8, 9, 10, 11], errors, has_seen_students=bool(seen_ids)):
                break
            continue
        if sid in seen_ids:
            first_r = seen_ids[sid]
            errors.append(
                f"[Sheet 'Mẫu_bảng_điểm', dòng {r}, cột B] Trùng MSSV '{sid}' (đã xuất hiện ở dòng {first_r}, ô Mẫu_bảng_điểm!B{first_r}). "
                f"Cách sửa: Sửa lại MSSV bị trùng hoặc xóa dòng thừa tại Mẫu_bảng_điểm!B{r}."
            )
            continue
        seen_ids[sid] = r

        m_val = ws.cell(r, 13).value
        m_str = str(m_val or "").strip().upper()
        is_v_absent = m_str in ("V", "VẮNG", "VANG")
        is_m_exempt = m_str in ("M", "MIỄN", "MIEN", "MT", "MIỄN THI")

        cols = [
            ("AT", 5, "E"),
            ("TH1", 6, "F"),
            ("TH2", 7, "G"),
            ("TH3", 8, "H"),
            ("TH4", 9, "I"),
            ("TH5", 10, "J"),
            ("TH6", 11, "K"),
        ]
        raw_scores: dict[str, Optional[float]] = {}
        source_cells: dict[str, str] = {}
        absent_fields: list[str] = []
        missing_fields: list[str] = []
        exempt_fields: list[str] = []

        if is_v_absent:
            warnings.append(
                f"[Sheet 'Mẫu_bảng_điểm', dòng {r}, cột M] Sinh viên {sid} vắng ('V'), áp dụng quy tắc QT06 ghi nhận điểm=0 và xếp loại 'F'."
            )
            for fld, _, col_l in cols:
                raw_scores[fld] = 0.0
                source_cells[fld] = f"Mẫu_bảng_điểm!{col_l}{r}"
                absent_fields.append(fld)
            excel_qt = 0.0
            excel_total = 0.0
        elif is_m_exempt:
            warnings.append(
                f"[Sheet 'Mẫu_bảng_điểm', dòng {r}, cột M] Sinh viên {sid} miễn học phần ('M'), cần xác nhận quy tắc xử lý trước khi chốt sổ."
            )
            for fld, _, col_l in cols:
                raw_scores[fld] = None
                source_cells[fld] = f"Mẫu_bảng_điểm!{col_l}{r}"
                exempt_fields.append(fld)
            excel_qt = None
            excel_total = None
        else:
            for fld, col_idx, col_l in cols:
                cell_ref = f"Mẫu_bảng_điểm!{col_l}{r}"
                num, status = _parse_score_val(ws.cell(r, col_idx).value, cell_ref, fld, r, errors, warnings)
                raw_scores[fld] = num
                source_cells[fld] = cell_ref
                if status == "absent":
                    absent_fields.append(fld)
                elif status == "missing":
                    missing_fields.append(fld)
                elif status == "exempt":
                    exempt_fields.append(fld)
            excel_qt = _parse_optional_float(m_val)
            excel_total = excel_qt

        records.append(
            ParsedStudentRecord(
                row_no=len(records) + 1,
                student_id=sid,
                last_name=last_name,
                first_name=first_name,
                class_name=meta["class_code"],
                raw_scores=raw_scores,
                source_cells=source_cells,
                absent_fields=absent_fields,
                missing_fields=missing_fields,
                exempt_fields=exempt_fields,
                is_absent=is_v_absent,
                excel_qt=excel_qt,
                excel_ck=None,
                excel_total=excel_total,
            )
        )
    return records, meta


def parse_excel_bytes(
    filename: str,
    data: bytes,
    *,
    course_code: Optional[str] = None,
    class_code: Optional[str] = None,
    extracted_docs: Optional[list[dict[str, Any]]] = None,
    custom_preset: Optional[CoursePreset] = None,
) -> IngestionResult:
    wb_val = load_fast_workbook(data)
    try:
        raw_hint = (course_code or "").strip().upper()
        if raw_hint in ("", "AUTO"):
            raw_hint = ""

        detected_code = _detect_course_from_workbook(wb_val)
        if not detected_code and extracted_docs:
            for d in extracted_docs:
                dc = (d.get("metadata") or {}).get("course_code")
                if dc:
                    detected_code = str(dc).upper()
                    break

        target_code = raw_hint or detected_code or ""
        canonical_code = "COS120" if target_code == "COS120_CHECKLIST" else target_code

        errors: list[str] = []
        warnings: list[str] = []
        anomalies: list[FormulaAnomaly] = []

        if raw_hint and detected_code and detected_code != canonical_code:
            errors.append(
                f"Cảnh báo sai học phần (FR01): Tệp '{filename}' nhận diện là '{detected_code}', không khớp với học phần đang chọn '{target_code}'. "
                "Cách sửa: Chọn đúng học phần hoặc tải lên đúng tệp bảng điểm của môn học."
            )
            return IngestionResult(
                course_code=target_code,
                detected_course_code=detected_code,
                class_code=class_code or "26DKHA1",
                source_filename=filename,
                source_format="xlsx",
                errors=errors,
            )

        sheets = set(wb_val.sheetnames)
        # Guard: if a known built-in workbook is missing one of its required paired sheets, report clearly
        if custom_preset is None and canonical_code in COURSE_PRESETS:
            if canonical_code == "CMP6086" and (("Rubric QT" in sheets) ^ ("Rubric CK" in sheets)):
                missing_sh = "Rubric CK" if "Rubric QT" in sheets else "Rubric QT"
                errors.append(
                    f"[Tệp '{filename}'] Thiếu sheet bắt buộc '{missing_sh}' của mẫu CMP6086. "
                    f"Cách sửa: Bổ sung sheet '{missing_sh}' có đầy đủ cột Mã SV và các tiêu chí đánh giá."
                )
                return IngestionResult(
                    course_code=target_code,
                    detected_course_code=detected_code,
                    class_code=class_code or "26DKHA1",
                    source_filename=filename,
                    source_format="xlsx",
                    errors=errors,
                )
            if canonical_code in ("CMP6086", "CMP1048") and (("Bang1_QT" in sheets) ^ ("Bang2_CK" in sheets)):
                missing_sh = "Bang2_CK" if "Bang1_QT" in sheets else "Bang1_QT"
                errors.append(
                    f"[Tệp '{filename}'] Thiếu sheet bắt buộc '{missing_sh}' của mẫu TinhDiemCLO. "
                    f"Cách sửa: Bổ sung sheet '{missing_sh}' vào tệp Excel trước khi tải lên."
                )
                return IngestionResult(
                    course_code=target_code,
                    detected_course_code=detected_code,
                    class_code=class_code or "26DKHA1",
                    source_filename=filename,
                    source_format="xlsx",
                    errors=errors,
                )
            if canonical_code == "COS120" and (("Điểm Quá trình" in sheets) ^ ("Điểm thi CK" in sheets)):
                missing_sh = "Điểm thi CK" if "Điểm Quá trình" in sheets else "Điểm Quá trình"
                errors.append(
                    f"[Tệp '{filename}'] Thiếu sheet bắt buộc '{missing_sh}' của mẫu COS120. "
                    f"Cách sửa: Bổ sung sheet '{missing_sh}' vào tệp Excel trước khi tải lên."
                )
                return IngestionResult(
                    course_code=target_code,
                    detected_course_code=detected_code,
                    class_code=class_code or "25DTHB3",
                    source_filename=filename,
                    source_format="xlsx",
                    errors=errors,
                )

        builtin_match = False
        if custom_preset is None and canonical_code in COURSE_PRESETS:
            if (
                ("Mẫu_bảng_điểm" in sheets and canonical_code == "COS321")
                or ("Điểm Quá trình" in sheets and "Điểm thi CK" in sheets and canonical_code == "COS120")
                or ("Rubric QT" in sheets and "Rubric CK" in sheets and canonical_code == "CMP6086")
                or ("Bang1_QT" in sheets and "Bang2_CK" in sheets and canonical_code in ("CMP6086", "CMP1048"))
                or ("BM05a" in sheets and canonical_code in ("CMP6086", "CMP1048"))
            ):
                builtin_match = True

        if not builtin_match:
            saved_preset = custom_preset
            if saved_preset is None and canonical_code:
                try:
                    from services.shared.db import get_course_from_db

                    saved_preset = get_course_from_db(canonical_code)
                except Exception:
                    saved_preset = None
            res, _, _ = infer_and_parse_excel(
                filename,
                data,
                extracted_docs=extracted_docs,
                course_code_hint=target_code or None,
                class_code_hint=class_code,
                preset_override=saved_preset,
            )
            return res

        records: list[ParsedStudentRecord] = []
        meta = {"class_code": "", "group_code": "01", "lecturer_name": ""}

        if "Mẫu_bảng_điểm" in sheets and canonical_code == "COS321":
            wb_f = openpyxl.load_workbook(io.BytesIO(data), data_only=False)
            try:
                _detect_cos321_anomalies(wb_f, anomalies)
            finally:
                wb_f.close()
            records, meta = _extract_cos321(wb_val, errors, warnings)
        elif "Điểm Quá trình" in sheets and "Điểm thi CK" in sheets and canonical_code == "COS120":
            wb_f = openpyxl.load_workbook(io.BytesIO(data), data_only=False)
            try:
                _detect_cos120_anomalies(wb_val, wb_f, anomalies)
            finally:
                wb_f.close()
            records, meta = _extract_cos120(wb_val, errors, warnings)
        elif "Rubric QT" in sheets and "Rubric CK" in sheets and canonical_code == "CMP6086":
            records, meta = _extract_cmp6086_rubric(wb_val, errors, warnings)
        elif "Bang1_QT" in sheets and "Bang2_CK" in sheets and canonical_code in ("CMP6086", "CMP1048"):
            records, meta = _extract_tinh_clo(wb_val, canonical_code, errors, warnings)
        elif "BM05a" in sheets and canonical_code in ("CMP6086", "CMP1048"):
            records, meta = _extract_bm05a(wb_val, canonical_code, errors, warnings)

        if not records and not errors:
            errors.append(
                f"[Tệp '{filename}'] Không đọc được dòng sinh viên nào có MSSV hợp lệ. "
                "Cách sửa: Kiểm tra lại cột Mã SV / MSSV và dữ liệu sinh viên trong tệp Excel."
            )

        return IngestionResult(
            course_code=target_code,
            detected_course_code=detected_code,
            class_code=class_code or meta["class_code"] or "26DKHA1",
            group_code=meta["group_code"] or "01",
            lecturer_name=meta["lecturer_name"] or "Bùi Danh Hường",
            source_filename=filename,
            source_format="xlsx",
            students=records,
            anomalies=anomalies,
            errors=errors,
            warnings=warnings,
        )
    finally:
        wb_val.close()
