"""Universal Zero-Template Excel & Bundle Schema-Inference Engine for ANY Course."""

from __future__ import annotations

import io
import math
import re
from typing import Any, Optional

import openpyxl

from doc_parser import extract_course_code_from_text
from fast_excel import load_fast_workbook
from services.shared.schemas import (
    AssessmentCriterion,
    CloDefinition,
    CoursePreset,
    FormulaAnomaly,
    IngestionResult,
    ParsedStudentRecord,
    PloMapping,
)


def _norm_mssv(val: Any) -> str:
    if val is None or isinstance(val, bool):
        return ""
    if isinstance(val, int):
        return str(val)
    if isinstance(val, float) and val.is_integer():
        return str(int(val))
    return str(val).strip()


def _split_name(full_name: str) -> tuple[str, str]:
    parts = [p for p in full_name.strip().split() if p]
    if not parts:
        return "", ""
    if len(parts) == 1:
        return parts[0], ""
    return " ".join(parts[:-1]), parts[-1]


def _split_cell_ref(cell_ref: str) -> tuple[str, str]:
    if "!" in cell_ref:
        sheet, coord = cell_ref.split("!", 1)
    else:
        sheet, coord = "", cell_ref
    col_l = re.sub(r"\d+", "", coord) or "?"
    return sheet.strip("'"), col_l


def _parse_score(
    val: Any,
    cell_ref: str,
    field: str,
    row_no: int,
    errors: list[str],
    warnings: list[str],
    max_val: float = 10.0,
) -> tuple[Optional[float], str]:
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
                f"Cách sửa: Sửa công thức lỗi hoặc nhập điểm hợp lệ trong [0, {max_val:g}]."
            )
            return None, "error"
        val = s.replace(",", ".")
    try:
        num = float(val)
    except (ValueError, TypeError):
        errors.append(
            f"{loc} Giá trị '{val}' ở cột '{field}' không hợp lệ (ô {cell_ref}). "
            f"Cách sửa: Nhập số trong [0, {max_val:g}], 'V' (vắng) hoặc 'M' (miễn)."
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
        val = s.replace(",", ".")
    try:
        return round(float(val), 4)
    except (ValueError, TypeError):
        return None


def _extract_clo_tokens(text: str) -> list[str]:
    """Extract CLO codes like ['CLO1', 'CLO2', 'CLO3'] from 'CLO1,2,3' or 'CLO1 + CLO3'."""
    found: list[str] = []
    for m in re.finditer(r"CLO\s*([1-9](?:\s*[,;&/+]\s*[1-9])*)", text, flags=re.IGNORECASE):
        nums = re.findall(r"[1-9]", m.group(1))
        for n in nums:
            code = f"CLO{n}"
            if code not in found:
                found.append(code)
    return found


def _looks_like_student_id(val: Any) -> bool:
    s = _norm_mssv(val)
    if not s or len(s) < 4 or len(s) > 20:
        return False
    low = s.lower()
    if any(bad in low for bad in ("tổng", "trung bình", "mssv", "mã sv", "clo", "stt", "/10", "ghi chú")):
        return False
    return bool(re.match(r"^[A-Za-z0-9_-]{4,20}$", s)) and any(ch.isdigit() for ch in s)


def _expand_linear_formula_weights(
    ws_f,
    row_no: int,
    formula: str,
    depth: int = 0,
) -> tuple[dict[str, float], bool]:
    """Recursively extract {col_letter: multiplier} from an Excel formula on `row_no`.
    Returns (weights_map, is_pure_sum).
    """
    if not isinstance(formula, str) or not formula.startswith("=") or depth > 4:
        return {}, False

    expr = formula.strip()[1:].replace(" ", "").upper()
    # Unwrap MROUND(...,step) or ROUND(...,digits)
    m_wrap = re.match(r"^(?:MROUND|ROUND)\((.+),[^,()]+\)$", expr)
    if m_wrap:
        expr = m_wrap.group(1)

    # Pure SUM(A8:D8)
    m_sum = re.match(r"^SUM\(([A-Z]+)\d+:([A-Z]+)\d+\)$", expr)
    if m_sum:
        c1 = openpyxl.utils.column_index_from_string(m_sum.group(1))
        c2 = openpyxl.utils.column_index_from_string(m_sum.group(2))
        return {openpyxl.utils.get_column_letter(c): 1.0 for c in range(c1, c2 + 1)}, True

    # Expand SUM(A8:C8) inside compound expressions before matching linear terms
    def _replace_sum(m_s):
        c1 = openpyxl.utils.column_index_from_string(m_s.group(1))
        c2 = openpyxl.utils.column_index_from_string(m_s.group(2))
        return "+".join(f"{openpyxl.utils.get_column_letter(c)}{row_no}" for c in range(c1, c2 + 1))

    expr = re.sub(r"SUM\(([A-Z]+)\d+:([A-Z]+)\d+\)", _replace_sum, expr)

    # Check if there's an outer divisor like (E8*2+F8*3)/5 or (E8+F8)/2
    outer_div = 1.0
    m_div = re.match(r"^\((.+)\)/(\d+(?:\.\d+)?)$", expr)
    if m_div:
        expr = m_div.group(1)
        outer_div = float(m_div.group(2)) or 1.0

    # Parse weighted terms like E8*0.4 or 0.4*E8 or bare +L10
    weights: dict[str, float] = {}
    tokens = [t for t in expr.split("+") if t]
    if not tokens:
        return {}, False

    for tok in tokens:
        m_left = re.match(r"^([A-Z]+)\d+\*(\d+(?:\.\d+)?)$", tok)
        m_right = re.match(r"^(\d+(?:\.\d+)?)\*([A-Z]+)\d+$", tok)
        m_bare = re.match(r"^([A-Z]+)\d+$", tok)
        if m_left:
            col_l, w = m_left.group(1), float(m_left.group(2)) / outer_div
            weights[col_l] = round(weights.get(col_l, 0.0) + w, 6)
        elif m_right:
            w, col_l = float(m_right.group(1)) / outer_div, m_right.group(2)
            weights[col_l] = round(weights.get(col_l, 0.0) + w, 6)
        elif m_bare:
            col_l = m_bare.group(1)
            sub_formula = ws_f[f"{col_l}{row_no}"].value
            if isinstance(sub_formula, str) and sub_formula.startswith("=") and "!" not in sub_formula:
                sub_w, sub_sum = _expand_linear_formula_weights(ws_f, row_no, sub_formula, depth + 1)
                if sub_w and not sub_sum:
                    for k, v in sub_w.items():
                        weights[k] = round(weights.get(k, 0.0) + v / outer_div, 6)
                    continue
            weights[col_l] = round(weights.get(col_l, 0.0) + 1.0 / outer_div, 6)

    is_pure_sum = bool(weights) and all(abs(v - 1.0) < 1e-6 for v in weights.values()) and outer_div == 1.0
    return weights, is_pure_sum


def _extract_workbook_metadata(wb_val: openpyxl.Workbook) -> dict[str, str]:
    meta = {"course_code": "", "course_name": "", "class_code": "", "group_code": "01", "lecturer_name": ""}
    all_text_chunks: list[str] = []
    for sname in wb_val.sheetnames[:4]:
        ws = wb_val[sname]
        for r in range(1, min(14, ws.max_row + 1)):
            for c in range(1, min(16, ws.max_column + 1)):
                v = ws.cell(r, c).value
                if not isinstance(v, str):
                    continue
                s = v.strip()
                if not s:
                    continue
                all_text_chunks.append(s)
                if not meta["course_name"]:
                    m_hp = re.search(r"Học\s*phần\s*[:：]\s*([^\n\t]+)", s, flags=re.IGNORECASE)
                    if m_hp:
                        cname = re.sub(r"\s+(?:Mã|Lớp|Nhóm|Học\s*kỳ).*$", "", m_hp.group(1)).strip(" :–-")
                        if cname:
                            meta["course_name"] = cname
                if not meta["class_code"]:
                    m_cls = re.search(r"Lớp\s*[:：]\s*([A-Za-z0-9_-]+)", s, flags=re.IGNORECASE)
                    if m_cls:
                        meta["class_code"] = m_cls.group(1).strip()
                m_grp = re.search(r"Nhóm\s*[:：]\s*([A-Za-z0-9_-]+)", s, flags=re.IGNORECASE)
                if m_grp:
                    meta["group_code"] = m_grp.group(1).strip()
                if not meta["lecturer_name"]:
                    m_gv = re.search(r"(?:Giảng\s*viên|GV)\s*[:：]\s*([^–\n]+)", s, flags=re.IGNORECASE)
                    if m_gv:
                        meta["lecturer_name"] = m_gv.group(1).strip()

    joined = "\n".join(all_text_chunks)
    code = extract_course_code_from_text(joined)
    if code:
        meta["course_code"] = code
    return meta


def _find_student_header_row(ws_val) -> tuple[Optional[int], Optional[int]]:
    """Return (header_row, mssv_col) if sheet contains a student table."""
    for r in range(1, min(30, ws_val.max_row + 1)):
        for c in range(1, min(10, ws_val.max_column + 1)):
            v = ws_val.cell(r, c).value
            if isinstance(v, str):
                up = " ".join(v.strip().upper().split())
                if up in ("MSSV", "MÃ SV", "MÃ SINH VIÊN", "MA SV", "MÃ SV:") or "MÃ SV" in up or "MSSV" in up:
                    return r, c
    return None, None


def _classify_sheet_role(sname: str, title_text: str) -> str:
    low = f"{sname} {title_text}".lower()
    if any(k in low for k in ("điểm danh", "diem danh", "chuyên cần chi tiết", "bài tập chi tiết")):
        return "SKIP_DETAIL"
    has_ck_kw = any(k in low for k in ("cuối kỳ", "cuoi ky", "cuoiky", "thi ck", "rubric ck", "bang2", "bảng 2", "điểm ck", "chấm đồ án"))
    has_qt_kw = any(k in low for k in ("quá trình", "qua trinh", "quatrinh", "rubric qt", "bang1", "bảng 1", "thực hành", "thuc hanh", "mẫu_bảng_điểm"))
    if "bm05a" in low or "tonghop" in low or "tổng hợp" in low:
        return "COMBINED"
    # Note: guard against COS120-style copy-paste where sheet name says CK while title says QT
    sname_low = sname.lower()
    if any(k in sname_low for k in ("ck", "cuối kỳ", "cuoi ky", "cuoiky", "bang2")):
        return "CK"
    if any(k in sname_low for k in ("qt", "quá trình", "qua trinh", "quatrinh", "bang1", "thực hành", "mẫu_bảng_điểm")):
        return "QT"
    if has_ck_kw and not has_qt_kw:
        return "CK"
    if has_qt_kw and not has_ck_kw:
        return "QT"
    return "QT"


def _analyze_sheet(
    ws_val,
    ws_f,
    sname: str,
    anomalies: list[FormulaAnomaly],
) -> Optional[dict[str, Any]]:
    hdr_row, mssv_col = _find_student_header_row(ws_val)
    if hdr_row is None or mssv_col is None:
        return None

    # Gather sheet title lines above header_row
    title_lines = []
    for r in range(1, hdr_row):
        for c in range(1, min(12, ws_val.max_column + 1)):
            v = ws_val.cell(r, c).value
            if isinstance(v, str) and v.strip():
                title_lines.append(v.strip())
    title_text = " ".join(title_lines)

    # Find first actual student data row
    data_start: Optional[int] = None
    for r in range(hdr_row + 1, min(hdr_row + 15, ws_val.max_row + 1)):
        if _looks_like_student_id(ws_val.cell(r, mssv_col).value):
            data_start = r
            break
    if data_start is None:
        return None

    # Check if this is an attendance grid ('X' marks) -> skip
    sample_vals = [
        str(ws_val.cell(r, c).value or "").strip().upper()
        for r in range(data_start, min(data_start + 8, ws_val.max_row + 1))
        for c in range(mssv_col + 1, min(mssv_col + 10, ws_val.max_column + 1))
    ]
    if sample_vals and sum(1 for v in sample_vals if v == "X") >= max(4, len(sample_vals) // 3):
        return None

    # Determine name columns (between mssv_col and first numeric/score/formula column)
    name_cols: list[int] = []
    for c in range(mssv_col + 1, min(mssv_col + 5, ws_val.max_column + 1)):
        hdr_c = " ".join(
            str(ws_val.cell(hr, c).value or "").strip().lower()
            for hr in range(hdr_row, data_start)
        )
        v0 = ws_val.cell(data_start, c).value
        if any(k in hdr_c for k in ("họ", "tên", "lớp", "class")) or (
            isinstance(v0, str)
            and v0.strip()
            and v0.strip().upper() not in ("V", "VẮNG", "VT")
            and not re.match(r"^-?\d+(?:[.,]\d+)?$", v0.strip())
        ):
            name_cols.append(c)
        else:
            break

    # Skip a pure "Lớp" column from name columns if present (keep last/first name cols)
    filtered_name_cols: list[int] = []
    for c in name_cols:
        hdr_c = str(ws_val.cell(hdr_row, c).value or "").strip().lower()
        if hdr_c in ("lớp", "class", "mã lớp"):
            continue
        filtered_name_cols.append(c)
    if not filtered_name_cols and name_cols:
        filtered_name_cols = [name_cols[0]]

    first_score_col = (max(name_cols) + 1) if name_cols else (mssv_col + 1)

    # Scan candidate columns from first_score_col to max_column
    # Identify total column and subtotal columns vs raw criterion columns
    max_scan_col = min(ws_val.max_column, 24)
    col_infos: list[dict[str, Any]] = []
    for c in range(first_score_col, max_scan_col + 1):
        col_l = openpyxl.utils.get_column_letter(c)
        # Merge header text across hdr_row..data_start-1, ignoring generic parent banners at hdr_row
        parts = []
        for hr in range(hdr_row, data_start):
            cell_v = ws_val.cell(hr, c).value
            if cell_v is None:
                continue
            s = str(cell_v).strip()
            if not s:
                continue
            if hr == hdr_row and any(g in s.lower() for g in ("các tiêu chí đánh giá", "điểm các buổi")):
                continue
            parts.append(s)
        hdr_text = " ".join(parts).strip()
        f0 = ws_f.cell(data_start, c).value
        v0 = ws_val.cell(data_start, c).value
        has_any_data = any(
            ws_val.cell(rr, c).value is not None
            for rr in range(data_start, min(data_start + 8, ws_val.max_row + 1))
        )
        if not hdr_text and not has_any_data and f0 is None:
            continue
        is_same_sheet_formula = isinstance(f0, str) and f0.startswith("=") and "!" not in f0
        is_total_hdr = any(
            k in hdr_text.lower()
            for k in ("điểm quá trình", "điểm ck", "điểm cuối kỳ", "điểm hp", "tổng", "kết quả", "qt", "ck")
        ) and not any(k in hdr_text.lower() for k in ("rubric", "clo"))
        col_infos.append(
            {
                "col": c,
                "col_l": col_l,
                "hdr_text": hdr_text,
                "f0": f0,
                "v0": v0,
                "is_same_sheet_formula": is_same_sheet_formula,
                "is_total_hdr": is_total_hdr,
            }
        )

    if not col_infos:
        return None

    # Choose total_col: prefer last column with same-sheet formula or total header
    total_col_info = None
    for info in reversed(col_infos):
        if info["is_same_sheet_formula"] or info["is_total_hdr"]:
            total_col_info = info
            break

    # Criteria columns: columns BEFORE total_col (or all columns if no total_col), excluding helper subtotal formula columns
    cutoff_col = total_col_info["col"] if total_col_info else (max_scan_col + 1)
    formula_weights: dict[str, float] = {}
    is_pure_sum = False
    if total_col_info and total_col_info["is_same_sheet_formula"]:
        # Find first non-absent student row with formula in total_col
        for r_try in range(data_start, min(data_start + 10, ws_val.max_row + 1)):
            if _looks_like_student_id(ws_val.cell(r_try, mssv_col).value):
                f_try = ws_f.cell(r_try, total_col_info["col"]).value
                if isinstance(f_try, str) and f_try.startswith("="):
                    formula_weights, is_pure_sum = _expand_linear_formula_weights(ws_f, r_try, f_try)
                    if formula_weights:
                        break

    criteria_cols = [
        info
        for info in col_infos
        if info["col"] < cutoff_col and not info["is_same_sheet_formula"] and (info["hdr_text"] or info["v0"] is not None)
    ]
    if not criteria_cols:
        return None

    role = _classify_sheet_role(sname, title_text)
    if role == "SKIP_DETAIL":
        return None

    # Parse header weights, scales, CLOs, and detect formula anomalies
    parsed_criteria: list[dict[str, Any]] = []
    for idx, info in enumerate(criteria_cols, start=1):
        hdr = info["hdr_text"] or f"TC{idx}"
        col_l = info["col_l"]

        # Weight from header % or numeric weight cell
        m_pct = re.search(r"\(?\s*(\d+(?:\.\d+)?)\s*%\s*\)?", hdr)
        hdr_w: Optional[float] = round(float(m_pct.group(1)) / 100.0, 4) if m_pct else None
        if hdr_w is None:
            for hr in range(hdr_row + 1, data_start):
                val = ws_val.cell(hr, info["col"]).value
                if isinstance(val, (int, float)) and 0 < float(val) <= 1.0:
                    hdr_w = round(float(val), 4)
                    break

        # Scale (max_raw) from header (e.g., "(2.5đ)" or "(/2.5)" or "2.5 điểm")
        m_scale = re.search(r"\(\s*(\d+(?:[.,]\d+)?)\s*đ(?:iểm)?\s*\)", hdr, flags=re.IGNORECASE)
        if not m_scale:
            m_scale = re.search(r"/\s*(\d+(?:[.,]\d+)?)", hdr)
        explicit_scale = float(m_scale.group(1).replace(",", ".")) if m_scale else None

        # Observed max value across student rows
        obs_vals = []
        for r in range(data_start, ws_val.max_row + 1):
            if not _looks_like_student_id(ws_val.cell(r, mssv_col).value):
                continue
            ov = _parse_optional_float(ws_val.cell(r, info["col"]).value)
            if ov is not None:
                obs_vals.append(ov)
        obs_max = max(obs_vals) if obs_vals else 0.0

        clos = _extract_clo_tokens(hdr)
        parsed_criteria.append(
            {
                "col": info["col"],
                "col_l": col_l,
                "label": re.sub(r"\s+", " ", hdr).strip(),
                "hdr_w": hdr_w,
                "formula_w": formula_weights.get(col_l),
                "explicit_scale": explicit_scale,
                "obs_max": obs_max,
                "clos": clos,
            }
        )

    # Check if additive mode applies
    has_explicit_small_scales = any(
        c["explicit_scale"] is not None and c["explicit_scale"] < 10.0 for c in parsed_criteria
    )
    is_additive = is_pure_sum or (has_explicit_small_scales and not any(c["hdr_w"] for c in parsed_criteria))

    # Formula anomaly check: compare header % vs formula multipliers
    if not is_additive and total_col_info:
        hdr_ws = [c["hdr_w"] for c in parsed_criteria if c["hdr_w"] is not None]
        frm_ws = [c["formula_w"] for c in parsed_criteria if c["formula_w"] is not None]
        if len(hdr_ws) == len(parsed_criteria) and len(frm_ws) == len(parsed_criteria):
            hdr_sum = sum(hdr_ws) or 1.0
            frm_sum = sum(frm_ws) or 1.0
            mismatches = []
            for c in parsed_criteria:
                norm_h = round(float(c["hdr_w"]) / hdr_sum, 4)
                norm_f = round(float(c["formula_w"]) / frm_sum, 4)
                if abs(norm_h - norm_f) > 0.005:
                    mismatches.append(
                        {
                            "column": c["col_l"],
                            "header_weight": norm_h,
                            "formula_weight": norm_f,
                        }
                    )
            if mismatches:
                r0 = data_start
                f_str = str(ws_f.cell(r0, total_col_info["col"]).value or "")
                anomalies.append(
                    FormulaAnomaly(
                        code="FORMULA_ANOMALY",
                        severity="critical",
                        sheet=sname,
                        cell=f"{sname}!{total_col_info['col_l']}{r0}",
                        message=(
                            f"Phát hiện sai lệch trọng số công thức tại {sname}!{total_col_info['col_l']}{r0}: "
                            + "; ".join(
                                f"cột {m['column']} tiêu đề={round(m['header_weight']*100,1)}% nhưng công thức={round(m['formula_weight']*100,1)}%"
                                for m in mismatches
                            )
                            + "."
                        ),
                        formula=f_str,
                        details={"mismatches": mismatches},
                    )
                )

    # Read student rows from this sheet and flag student rows missing MSSV
    mssv_col_l = openpyxl.utils.get_column_letter(mssv_col)
    footer_markers = (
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
        "ngày ",
    )
    rows_out: list[dict[str, Any]] = []
    missing_mssv_rows: list[tuple[int, str]] = []
    for r in range(data_start, ws_val.max_row + 1):
        sid = _norm_mssv(ws_val.cell(r, mssv_col).value)
        if not _looks_like_student_id(sid):
            row_strs = [
                str(ws_val.cell(r, c).value).strip().lower()
                for c in range(1, min(14, ws_val.max_column + 1))
                if isinstance(ws_val.cell(r, c).value, str) and ws_val.cell(r, c).value.strip()
            ]
            if any(m in " ".join(row_strs) for m in footer_markers):
                if rows_out:
                    break
                continue
            names = [str(ws_val.cell(r, c).value or "").strip() for c in filtered_name_cols]
            name_preview = " ".join(p for p in names if p).strip()
            if name_preview.lower() in ("tên gv", "ten gv", "giảng viên", "gv"):
                if rows_out:
                    break
                continue
            has_score_val = any(
                isinstance(ws_val.cell(r, c["col"]).value, (int, float))
                and not isinstance(ws_val.cell(r, c["col"]).value, bool)
                for c in parsed_criteria
            )
            if not sid and (name_preview or has_score_val):
                missing_mssv_rows.append((r, name_preview or "(có điểm nhưng trống họ tên)"))
            continue
        if len(filtered_name_cols) >= 2:
            last_name = str(ws_val.cell(r, filtered_name_cols[0]).value or "").strip()
            first_name = str(ws_val.cell(r, filtered_name_cols[1]).value or "").strip()
        elif len(filtered_name_cols) == 1:
            last_name, first_name = _split_name(str(ws_val.cell(r, filtered_name_cols[0]).value or ""))
        else:
            last_name, first_name = "", ""

        tot_val = ws_val.cell(r, total_col_info["col"]).value if total_col_info else None
        tot_up = tot_val.strip().upper() if isinstance(tot_val, str) else ""
        is_tot_absent = tot_up in ("V", "VẮNG", "VT", "VANG")
        is_tot_exempt = tot_up in ("M", "MIỄN", "MIEN", "MT", "MIỄN THI", "MIEN THI")
        rows_out.append(
            {
                "row_no": r,
                "student_id": sid,
                "last_name": last_name,
                "first_name": first_name,
                "total_val": tot_val,
                "is_tot_absent": is_tot_absent,
                "is_tot_exempt": is_tot_exempt,
                "raw_cells": {c["col_l"]: ws_val.cell(r, c["col"]).value for c in parsed_criteria},
            }
        )

    return {
        "sheet": sname,
        "role": role,
        "hdr_row": hdr_row,
        "mssv_col_l": mssv_col_l,
        "data_start": data_start,
        "total_col": total_col_info["col_l"] if total_col_info else None,
        "is_additive": is_additive,
        "criteria": parsed_criteria,
        "rows": rows_out,
        "missing_mssv_rows": missing_mssv_rows,
    }


def _build_criterion_key(label: str, comp: str, idx: int, used: set[str]) -> str:
    low = label.lower()
    base = None
    if "chuyên cần" in low or low.startswith("at"):
        base = "AT"
    elif "giữa kỳ" in low or "mid" in low or low.startswith("gk"):
        base = "MID"
    elif "bài tập" in low or low.startswith("cw"):
        base = f"CW{idx}"
    elif "thực hành" in low or "buổi" in low:
        base = f"TH{idx}"
    elif "câu" in low or "bài " in low:
        base = f"{comp}_Q{idx}"
    elif "tiêu chí" in low or "tc" in low:
        base = f"PRE_TC{idx}"
    else:
        base = f"{comp}_C{idx}"
    cand = base
    n = 2
    while cand in used:
        cand = f"{base}_{n}"
        n += 1
    used.add(cand)
    return cand


def _enrich_from_docs(extracted_docs: list[dict[str, Any]]) -> dict[str, Any]:
    info: dict[str, Any] = {
        "course_code": "",
        "course_name": "",
        "lecturer_name": "",
        "lecturer_code": "",
        "qt_weight": None,
        "ck_weight": None,
        "clo_definitions": {},
        "pi_descriptions": {},
        "clos_mentioned": [],
    }
    for doc in extracted_docs:
        meta = doc.get("metadata") or {}
        if meta.get("course_code") and not info["course_code"]:
            info["course_code"] = meta["course_code"]
        if meta.get("course_name") and not info["course_name"]:
            info["course_name"] = meta["course_name"]
        if meta.get("lecturer_name") and not info["lecturer_name"]:
            info["lecturer_name"] = meta["lecturer_name"]
        if meta.get("lecturer_code") and not info["lecturer_code"]:
            info["lecturer_code"] = meta["lecturer_code"]
        if meta.get("qt_weight") is not None and meta.get("ck_weight") is not None:
            info["qt_weight"] = meta["qt_weight"]
            info["ck_weight"] = meta["ck_weight"]
        for k, v in (meta.get("clo_definitions") or {}).items():
            info["clo_definitions"].setdefault(k, v)
        for k, v in (meta.get("pi_descriptions") or {}).items():
            info["pi_descriptions"].setdefault(k, v)
        for c in (meta.get("clos") or []):
            if c not in info["clos_mentioned"]:
                info["clos_mentioned"].append(c)
    return info


def infer_and_parse_excel(
    filename: str,
    data: bytes,
    *,
    extracted_docs: Optional[list[dict[str, Any]]] = None,
    course_code_hint: Optional[str] = None,
    class_code_hint: Optional[str] = None,
    preset_override: Optional[CoursePreset] = None,
) -> tuple[IngestionResult, Optional[CoursePreset], list[dict[str, Any]]]:
    """Universal Zero-Template Excel Parser + CoursePreset Auto-Inferrer."""
    wb_val = load_fast_workbook(data)
    wb_f = openpyxl.load_workbook(io.BytesIO(data), data_only=False)
    try:
        return _infer_and_parse_excel_impl(
            wb_val,
            wb_f,
            filename,
            extracted_docs=extracted_docs,
            course_code_hint=course_code_hint,
            class_code_hint=class_code_hint,
            preset_override=preset_override,
        )
    finally:
        wb_val.close()
        wb_f.close()


def _infer_and_parse_excel_impl(
    wb_val: Any,
    wb_f: openpyxl.Workbook,
    filename: str,
    *,
    extracted_docs: Optional[list[dict[str, Any]]] = None,
    course_code_hint: Optional[str] = None,
    class_code_hint: Optional[str] = None,
    preset_override: Optional[CoursePreset] = None,
) -> tuple[IngestionResult, Optional[CoursePreset], list[dict[str, Any]]]:
    docs = extracted_docs or []
    doc_info = _enrich_from_docs(docs)
    wb_meta = _extract_workbook_metadata(wb_val)

    raw_hint = (course_code_hint or "").strip().upper()
    if raw_hint in ("", "AUTO"):
        raw_hint = ""

    resolved_code = (
        raw_hint
        or wb_meta.get("course_code")
        or doc_info.get("course_code")
        or extract_course_code_from_text(filename, filename=filename)
        or f"CUSTOM_{re.sub(r'[^A-Z0-9]+', '_', filename.rsplit('.', 1)[0].upper())[:12]}"
    )
    resolved_name = (
        (preset_override.name if preset_override else "")
        or wb_meta.get("course_name")
        or doc_info.get("course_name")
        or f"Học phần {resolved_code}"
    )

    errors: list[str] = []
    warnings: list[str] = []
    anomalies: list[FormulaAnomaly] = []
    inference_notes: list[str] = []

    analyzed_sheets: list[dict[str, Any]] = []
    for sname in wb_val.sheetnames:
        info = _analyze_sheet(wb_val[sname], wb_f[sname], sname, anomalies)
        if info is not None:
            analyzed_sheets.append(info)

    if not analyzed_sheets:
        res = IngestionResult(
            course_code=resolved_code,
            detected_course_code=wb_meta.get("course_code") or doc_info.get("course_code") or None,
            class_code=class_code_hint or wb_meta.get("class_code") or "26DTH1",
            group_code=wb_meta.get("group_code") or "01",
            lecturer_name=wb_meta.get("lecturer_name") or doc_info.get("lecturer_name") or "Giảng viên",
            lecturer_code=doc_info.get("lecturer_code") or "",
            source_filename=filename,
            source_format="xlsx",
            extracted_documents=docs,
            anomalies=anomalies,
            errors=[f"Không tìm thấy bảng điểm có cột MSSV hợp lệ trong '{filename}'."],
            warnings=warnings,
            auto_inferred=True,
        )
        return res, None, []

    qt_sheets = [s for s in analyzed_sheets if s["role"] == "QT"]
    ck_sheets = [s for s in analyzed_sheets if s["role"] == "CK"]
    # If only COMBINED sheet found, treat as QT unless nothing else
    if not qt_sheets and not ck_sheets:
        qt_sheets = analyzed_sheets[:1]

    # Decide QT / CK component weights
    has_ck = bool(ck_sheets)
    if preset_override is not None:
        qt_weight = preset_override.qt_weight
        ck_weight = preset_override.ck_weight
        has_ck = preset_override.has_ck and bool(ck_sheets)
    elif not has_ck:
        qt_weight, ck_weight = 1.0, 0.0
    elif doc_info["qt_weight"] is not None and doc_info["ck_weight"] is not None:
        qt_weight = float(doc_info["qt_weight"])
        ck_weight = float(doc_info["ck_weight"])
        inference_notes.append(f"Lấy tỷ trọng QT/CK = {int(qt_weight*100)}%/{int(ck_weight*100)}% từ tài liệu Đề cương/Rubric.")
    else:
        # Check if raw header percentages across QT and CK directly sum to ~1.0 (e.g. 40% + 60%)
        qt_raw_sum = sum(c["hdr_w"] or 0.0 for s in qt_sheets for c in s["criteria"])
        ck_raw_sum = sum(c["hdr_w"] or 0.0 for s in ck_sheets for c in s["criteria"])
        if qt_raw_sum > 0 and ck_raw_sum > 0 and abs((qt_raw_sum + ck_raw_sum) - 1.0) <= 0.02:
            qt_weight = round(qt_raw_sum, 4)
            ck_weight = round(1.0 - qt_weight, 4)
            inference_notes.append(
                f"Suy luận tỷ trọng QT/CK = {int(round(qt_weight*100))}%/{int(round(ck_weight*100))}% trực tiếp từ tổng % tiêu đề 2 sheet."
            )
        elif qt_raw_sum > 0 and qt_raw_sum < 0.99 and ck_raw_sum == 0:
            qt_weight = round(qt_raw_sum, 4)
            ck_weight = round(1.0 - qt_weight, 4)
            inference_notes.append(
                f"Suy luận tỷ trọng QT/CK = {int(round(qt_weight*100))}%/{int(round(ck_weight*100))}% từ tổng % tiêu đề QT."
            )
        elif ck_raw_sum > 0 and ck_raw_sum < 0.99 and qt_raw_sum == 0:
            ck_weight = round(ck_raw_sum, 4)
            qt_weight = round(1.0 - ck_weight, 4)
            inference_notes.append(
                f"Suy luận tỷ trọng QT/CK = {int(round(qt_weight*100))}%/{int(round(ck_weight*100))}% từ tổng % tiêu đề CK."
            )
        else:
            qt_weight, ck_weight = 0.5, 0.5
            inference_notes.append("Mặc định tỷ trọng QT/CK = 50%/50% (có thể chỉnh sửa trong Cấu hình môn).")

    # Build criteria specs + map Excel columns
    used_keys: set[str] = set()
    criteria_models: list[AssessmentCriterion] = []
    sheet_col_bindings: list[dict[str, Any]] = []  # links each sheet's cols to criterion keys

    def _process_component_sheets(sheets_list: list[dict[str, Any]], comp: str, comp_weight: float):
        all_raw_crit = [(s, c) for s in sheets_list for c in s["criteria"]]
        if not all_raw_crit or comp_weight <= 0:
            return
        is_additive = any(s["is_additive"] for s in sheets_list)

        if is_additive:
            max_raws: list[float] = []
            for _, c in all_raw_crit:
                if c["explicit_scale"] is not None:
                    mr = float(c["explicit_scale"])
                else:
                    # Round observed max up to nearest 0.5 (minimum 1.0)
                    mr = max(1.0, math.ceil(c["obs_max"] * 2.0) / 2.0)
                max_raws.append(mr)
            total_max = sum(max_raws) or 10.0
            inference_notes.append(
                f"Thành phần {comp}: nhận diện chấm điểm cộng gộp (additive, tổng thang = {total_max:g} điểm)."
            )
            for idx, ((s, c), mr) in enumerate(zip(all_raw_crit, max_raws), start=1):
                key = _build_criterion_key(c["label"], comp, idx, used_keys)
                w_in_comp = round(mr / total_max, 6)
                w_hp = round(w_in_comp * comp_weight, 6)
                clos = c["clos"] or [f"CLO{((idx - 1) % 3) + 1}"]
                if not c["clos"]:
                    warnings.append(f"Tự suy luận ánh xạ {s['sheet']}!{c['col_l']} ({c['label']}) → {', '.join(clos)}.")
                pt_mult = (comp_weight * 10.0) / total_max
                per_clo_mult = round(pt_mult / len(clos), 6)
                clo_splits = {cl: per_clo_mult for cl in clos}
                criteria_models.append(
                    AssessmentCriterion(
                        key=key,
                        label=c["label"],
                        component=comp,
                        weight_hp=w_hp,
                        weight_in_component=w_in_comp,
                        max_raw=mr,
                        scoring_mode="additive",
                        clo_splits=clo_splits,
                    )
                )
                sheet_col_bindings.append({"sheet_info": s, "col_l": c["col_l"], "key": key, "max_raw": mr})
        else:
            # Weighted_10: prefer header weights, then formula weights, then equal
            raw_ws: list[Optional[float]] = []
            for _, c in all_raw_crit:
                raw_ws.append(c["hdr_w"] if c["hdr_w"] is not None else c["formula_w"])
            if all(w is not None and w > 0 for w in raw_ws):
                w_sum = sum(float(w) for w in raw_ws if w is not None) or 1.0
                norm_ws = [float(w) / w_sum for w in raw_ws]  # type: ignore[arg-type]
                src_note = "tiêu đề %" if any(c["hdr_w"] is not None for _, c in all_raw_crit) else "công thức Excel"
                inference_notes.append(f"Thành phần {comp}: suy luận trọng số chuẩn từ {src_note}.")
            else:
                norm_ws = [1.0 / len(all_raw_crit) for _ in all_raw_crit]
                warnings.append(f"Thành phần {comp}: không thấy trọng số rõ ràng, tạm chia đều ({round(100/len(all_raw_crit),1)}%/tiêu chí).")

            # Ensure weights sum to exactly 1.0
            rounded_ws = [round(w, 6) for w in norm_ws]
            diff = round(1.0 - sum(rounded_ws), 6)
            if rounded_ws:
                rounded_ws[-1] = round(rounded_ws[-1] + diff, 6)

            for idx, ((s, c), w_in_comp) in enumerate(zip(all_raw_crit, rounded_ws), start=1):
                key = _build_criterion_key(c["label"], comp, idx, used_keys)
                w_hp = round(w_in_comp * comp_weight, 6)
                clos = c["clos"]
                if not clos:
                    clos = [f"CLO{((idx - 1) % 3) + 1}"]
                    warnings.append(f"Tự suy luận ánh xạ {s['sheet']}!{c['col_l']} ({c['label']}) → {', '.join(clos)}.")
                per_clo_hp = round(w_hp / len(clos), 6)
                clo_splits = {cl: per_clo_hp for cl in clos}
                criteria_models.append(
                    AssessmentCriterion(
                        key=key,
                        label=c["label"],
                        component=comp,
                        weight_hp=w_hp,
                        weight_in_component=w_in_comp,
                        max_raw=10.0,
                        scoring_mode="weighted_10",
                        clo_splits=clo_splits,
                    )
                )
                sheet_col_bindings.append({"sheet_info": s, "col_l": c["col_l"], "key": key, "max_raw": 10.0})

    if preset_override is not None:
        criteria_models = list(preset_override.criteria)
        # Bind columns sequentially by component to preset_override criteria
        qt_crits = [c for c in criteria_models if c.component == "QT"]
        ck_crits = [c for c in criteria_models if c.component == "CK"]
        qt_cols = [(s, c) for s in qt_sheets for c in s["criteria"]]
        ck_cols = [(s, c) for s in ck_sheets for c in s["criteria"]]
        for (s, c), crit in zip(qt_cols, qt_crits):
            sheet_col_bindings.append({"sheet_info": s, "col_l": c["col_l"], "key": crit.key, "max_raw": crit.max_raw})
        for (s, c), crit in zip(ck_cols, ck_crits):
            sheet_col_bindings.append({"sheet_info": s, "col_l": c["col_l"], "key": crit.key, "max_raw": crit.max_raw})
    else:
        _process_component_sheets(qt_sheets, "QT", qt_weight)
        if has_ck:
            _process_component_sheets(ck_sheets, "CK", ck_weight)

    # Synthesize CloDefinition & PloMapping from criteria + PDF enrichment
    if preset_override is not None:
        synthesized_preset = preset_override
    else:
        clo_max_map: dict[str, float] = {}
        clo_evid_map: dict[str, list[str]] = {}
        for crit in criteria_models:
            for cl_code, split_w in crit.clo_splits.items():
                clo_max_map[cl_code] = round(clo_max_map.get(cl_code, 0.0) + crit.max_raw * split_w, 4)
                clo_evid_map.setdefault(cl_code, []).append(crit.label)
        for cl_code in doc_info.get("clos_mentioned", []):
            clo_max_map.setdefault(cl_code, 0.0)

        sorted_clos = sorted(clo_max_map.keys(), key=lambda x: int(re.sub(r"\D", "", x) or "99"))
        clos_models: list[CloDefinition] = []
        plo_models: list[PloMapping] = []
        for idx, cl_code in enumerate(sorted_clos, start=1):
            max_pt = round(clo_max_map[cl_code], 4)
            w_cl = round(max_pt / 10.0, 4)
            doc_cl = (doc_info.get("clo_definitions") or {}).get(cl_code, {})
            pi_code = doc_cl.get("pi") or f"PI2.{idx}"
            plo_code = doc_cl.get("plo") or f"PLO{(idx % 6) + 1}"
            desc = doc_cl.get("description") or f"Chuẩn đầu ra {cl_code} của học phần {resolved_name}."
            clos_models.append(
                CloDefinition(
                    code=cl_code,
                    weight=w_cl,
                    max_point=max_pt,
                    plo=plo_code,
                    pi=pi_code,
                    description=desc,
                )
            )
            pi_desc = (doc_info.get("pi_descriptions") or {}).get(pi_code) or desc
            plo_models.append(
                PloMapping(
                    plo=plo_code,
                    pi=pi_code,
                    description=pi_desc,
                    evidence=", ".join(clo_evid_map.get(cl_code, [])) + f" ({cl_code})",
                )
            )

        synthesized_preset = CoursePreset(
            code=resolved_code,
            name=resolved_name,
            version="2026.auto",
            qt_weight=qt_weight,
            ck_weight=ck_weight,
            has_ck=has_ck,
            rounding_mode="mround_0.5",
            criteria=criteria_models,
            clos=clos_models,
            plo_mappings=plo_models,
            notes=inference_notes,
        )

    # Validate missing MSSV rows and explicit header weight sums across analyzed sheets
    for sh in qt_sheets + ck_sheets:
        for mr, preview in sh.get("missing_mssv_rows", []):
            mc = sh.get("mssv_col_l", "B")
            errors.append(
                f"[Sheet '{sh['sheet']}', dòng {mr}, cột {mc}] Thiếu MSSV cho dòng '{preview}' (ô {sh['sheet']}!{mc}{mr}). "
                f"Cách sửa: Điền đầy đủ MSSV hợp lệ vào ô {sh['sheet']}!{mc}{mr} hoặc xóa dòng thừa."
            )

    if preset_override is None:
        qt_weighted = [s for s in qt_sheets if not s["is_additive"]]
        ck_weighted = [s for s in ck_sheets if not s["is_additive"]]
        qt_all_hdr = bool(qt_weighted) and all(
            c["hdr_w"] is not None for s in qt_weighted for c in s["criteria"]
        )
        ck_all_hdr = bool(ck_weighted) and all(
            c["hdr_w"] is not None for s in ck_weighted for c in s["criteria"]
        )
        qt_sum_pct = round(sum((c["hdr_w"] or 0.0) * 100.0 for s in qt_weighted for c in s["criteria"]), 2)
        ck_sum_pct = round(sum((c["hdr_w"] or 0.0) * 100.0 for s in ck_weighted for c in s["criteria"]), 2)
        if has_ck and qt_all_hdr and ck_all_hdr:
            per_sheet_ok = abs(qt_sum_pct - 100.0) <= 0.5 and abs(ck_sum_pct - 100.0) <= 0.5
            combined_ok = abs((qt_sum_pct + ck_sum_pct) - 100.0) <= 0.5
            if not per_sheet_ok and not combined_ok:
                errors.append(
                    f"[Tiêu đề trọng số QT/CK] Tổng trọng số tiêu chí không bằng 100% "
                    f"(QT={qt_sum_pct:g}%, CK={ck_sum_pct:g}%, cộng gộp={round(qt_sum_pct + ck_sum_pct, 2):g}%). "
                    "Cách sửa: Điều chỉnh tỷ trọng (%) trên tiêu đề sao cho mỗi sheet bằng 100% hoặc tổng QT+CK bằng 100%."
                )
        elif not has_ck and qt_all_hdr and abs(qt_sum_pct - 100.0) > 0.5:
            sh0 = qt_weighted[0]
            errors.append(
                f"[Sheet '{sh0['sheet']}', dòng {sh0['hdr_row']}] Tổng trọng số tiêu chí trên tiêu đề là {qt_sum_pct:g}% (khác 100%). "
                f"Cách sửa: Điều chỉnh tỷ trọng (%) các cột tiêu chí trên sheet '{sh0['sheet']}' sao cho tổng đúng bằng 100%."
            )

    # Merge student rows across QT and CK sheets by MSSV
    primary_qt = qt_sheets[0] if qt_sheets else analyzed_sheets[0]
    ck_by_sid: dict[str, tuple[dict[str, Any], dict[str, Any]]] = {}
    for s in ck_sheets:
        mc = s.get("mssv_col_l", "B")
        for row in s["rows"]:
            sid_ck = row["student_id"]
            if sid_ck in ck_by_sid:
                first_sh, first_row = ck_by_sid[sid_ck]
                errors.append(
                    f"[Sheet '{s['sheet']}', dòng {row['row_no']}, cột {mc}] Trùng MSSV '{sid_ck}' "
                    f"(đã xuất hiện ở dòng {first_row['row_no']}, ô {first_sh['sheet']}!{mc}{first_row['row_no']}). "
                    f"Cách sửa: Sửa lại MSSV bị trùng hoặc xóa dòng thừa tại {s['sheet']}!{mc}{row['row_no']}."
                )
                continue
            ck_by_sid[sid_ck] = (s, row)

    bindings_by_sheet: dict[str, list[dict[str, Any]]] = {}
    for b in sheet_col_bindings:
        bindings_by_sheet.setdefault(b["sheet_info"]["sheet"], []).append(b)

    records: list[ParsedStudentRecord] = []
    seen_ids: dict[str, int] = {}
    qt_mc = primary_qt.get("mssv_col_l", "B")
    for row in primary_qt["rows"]:
        sid = row["student_id"]
        if sid in seen_ids:
            first_r = seen_ids[sid]
            errors.append(
                f"[Sheet '{primary_qt['sheet']}', dòng {row['row_no']}, cột {qt_mc}] Trùng MSSV '{sid}' "
                f"(đã xuất hiện ở dòng {first_r}, ô {primary_qt['sheet']}!{qt_mc}{first_r}). "
                f"Cách sửa: Sửa lại MSSV bị trùng hoặc xóa dòng thừa tại {primary_qt['sheet']}!{qt_mc}{row['row_no']}."
            )
            continue
        seen_ids[sid] = row["row_no"]

        raw_scores: dict[str, Optional[float]] = {}
        source_cells: dict[str, str] = {}
        absent_fields: list[str] = []
        missing_fields: list[str] = []
        exempt_fields: list[str] = []

        # Parse QT columns for this student
        for b in bindings_by_sheet.get(primary_qt["sheet"], []):
            col_l = b["col_l"]
            key = b["key"]
            cell_ref = f"{primary_qt['sheet']}!{col_l}{row['row_no']}"
            if row["is_tot_absent"]:
                raw_scores[key] = 0.0
                absent_fields.append(key)
            elif row.get("is_tot_exempt"):
                raw_scores[key] = None
                exempt_fields.append(key)
            else:
                num, status = _parse_score(
                    row["raw_cells"].get(col_l),
                    cell_ref,
                    key,
                    row["row_no"],
                    errors,
                    warnings,
                    max_val=b["max_raw"],
                )
                raw_scores[key] = num
                if status == "absent":
                    absent_fields.append(key)
                elif status == "missing":
                    missing_fields.append(key)
                elif status == "exempt":
                    exempt_fields.append(key)
            source_cells[key] = cell_ref

        excel_qt = 0.0 if row["is_tot_absent"] else _parse_optional_float(row["total_val"])
        excel_ck: Optional[float] = None
        is_ck_absent = False

        if has_ck:
            ck_entry = ck_by_sid.get(sid)
            if ck_entry is None:
                warnings.append(
                    f"[Sheet '{primary_qt['sheet']}', dòng {row['row_no']}, cột {qt_mc}] Không thấy MSSV '{sid}' trong sheet Cuối kỳ."
                )
            else:
                ck_sheet, ck_row = ck_entry
                is_ck_absent = ck_row["is_tot_absent"]
                is_ck_exempt = bool(ck_row.get("is_tot_exempt"))
                for b in bindings_by_sheet.get(ck_sheet["sheet"], []):
                    col_l = b["col_l"]
                    key = b["key"]
                    cell_ref = f"{ck_sheet['sheet']}!{col_l}{ck_row['row_no']}"
                    if is_ck_absent:
                        raw_scores[key] = 0.0
                        absent_fields.append(key)
                    elif is_ck_exempt:
                        raw_scores[key] = None
                        exempt_fields.append(key)
                    else:
                        num, status = _parse_score(
                            ck_row["raw_cells"].get(col_l),
                            cell_ref,
                            key,
                            ck_row["row_no"],
                            errors,
                            warnings,
                            max_val=b["max_raw"],
                        )
                        raw_scores[key] = num
                        if status == "absent":
                            absent_fields.append(key)
                        elif status == "missing":
                            missing_fields.append(key)
                        elif status == "exempt":
                            exempt_fields.append(key)
                    source_cells[key] = cell_ref
                excel_ck = 0.0 if is_ck_absent else _parse_optional_float(ck_row["total_val"])

        overall_absent = row["is_tot_absent"] or is_ck_absent or any(
            k in absent_fields for k in raw_scores if not has_ck
        )
        excel_total = excel_qt if not has_ck else None

        records.append(
            ParsedStudentRecord(
                row_no=len(records) + 1,
                student_id=sid,
                last_name=row["last_name"],
                first_name=row["first_name"],
                class_name=class_code_hint or wb_meta.get("class_code") or "",
                raw_scores=raw_scores,
                source_cells=source_cells,
                absent_fields=sorted(set(absent_fields)),
                missing_fields=sorted(set(missing_fields)),
                exempt_fields=sorted(set(exempt_fields)),
                is_absent=overall_absent,
                excel_qt=excel_qt,
                excel_ck=excel_ck,
                excel_total=excel_total,
            )
        )

    res = IngestionResult(
        course_code=resolved_code,
        detected_course_code=wb_meta.get("course_code") or doc_info.get("course_code") or resolved_code,
        class_code=class_code_hint or wb_meta.get("class_code") or "26DTH1",
        group_code=wb_meta.get("group_code") or "01",
        lecturer_name=wb_meta.get("lecturer_name") or doc_info.get("lecturer_name") or "Giảng viên",
        lecturer_code=doc_info.get("lecturer_code") or "",
        source_filename=filename,
        source_format="xlsx",
        extracted_documents=docs,
        students=records,
        anomalies=anomalies,
        errors=errors,
        warnings=warnings,
        inferred_preset=synthesized_preset,
        auto_inferred=preset_override is None,
        inference_notes=inference_notes,
    )
    sheet_preview = [
        {
            "sheet": s["sheet"],
            "role": s["role"],
            "student_count": len(s["rows"]),
            "is_additive": s["is_additive"],
            "criteria": [
                {"col": c["col_l"], "label": c["label"], "header_w": c["hdr_w"], "formula_w": c["formula_w"], "clos": c["clos"]}
                for c in s["criteria"]
            ],
        }
        for s in analyzed_sheets
    ]
    return res, synthesized_preset, sheet_preview
