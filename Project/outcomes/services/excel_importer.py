import io
import os
import re
import zipfile
from decimal import Decimal, InvalidOperation
from typing import Any
import openpyxl

from outcomes.models import ImportBatch, StudentScore
from outcomes.services.calculator import calculate_student_for_course, compute_course_batch_summary


KNOWN_COURSE_CODES = ("CMP6086", "CMP1048", "COS120", "COS321")


def _normalize_mssv(val: Any) -> str:
    if val is None:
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


def _is_absent_marker(val: Any) -> bool:
    return isinstance(val, str) and val.strip().upper() in ("V", "VẮNG", "VT")


def _parse_score(
    val: Any,
    cell_ref: str,
    field: str,
    row_no: int,
    errors: list[str],
    warnings: list[str],
    max_score: Decimal = Decimal("10"),
) -> Decimal | None:
    if val is None or (isinstance(val, str) and val.strip() == ""):
        warnings.append(f"Dòng {row_no} ({cell_ref}): Ô điểm {field} đang trống.")
        return None
    if isinstance(val, str):
        s = val.strip().upper()
        if s in ("V", "VẮNG", "VT"):
            warnings.append(f"Dòng {row_no} ({cell_ref}): Sinh viên vắng ({field} = {val}).")
            return Decimal("0")
        s = s.replace(",", ".")
        val = s
    try:
        dec = Decimal(str(val))
    except (InvalidOperation, ValueError):
        errors.append(f"Dòng {row_no} ({cell_ref}): Giá trị '{val}' ở cột {field} không hợp lệ.")
        return None
    if dec < Decimal("0") or dec > max_score:
        errors.append(f"Dòng {row_no} ({cell_ref}): Điểm {field} = {dec} ngoài thang [0, {max_score}].")
    return dec


def _parse_optional_decimal(val: Any) -> Decimal | None:
    if val is None or (isinstance(val, str) and val.strip() == ""):
        return None
    if _is_absent_marker(val):
        return None
    try:
        return Decimal(str(val)).quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError):
        return None


def _extract_xlsx_bytes_from_upload(file_obj, source_filename: str, errors: list[str], warnings: list[str], course_code: str) -> bytes | None:
    """Read raw bytes from .xlsx or extract the gradebook .xlsx from a .zip bundle."""
    if hasattr(file_obj, "seek"):
        try:
            file_obj.seek(0)
        except Exception:
            pass
    raw_bytes = file_obj.read() if hasattr(file_obj, "read") else bytes(file_obj)

    bio = io.BytesIO(raw_bytes)
    if zipfile.is_zipfile(bio):
        bio.seek(0)
        with zipfile.ZipFile(bio) as zf:
            names = zf.namelist()
            if "[Content_Types].xml" in names:
                # Direct .xlsx workbook
                return raw_bytes
            candidates = [
                n for n in names
                if n.lower().endswith(".xlsx")
                and "__MACOSX" not in n
                and not os.path.basename(n).startswith("._")
                and not os.path.basename(n).startswith("~$")
            ]
            if not candidates:
                errors.append(f"Tệp ZIP '{source_filename}' không chứa tệp bảng điểm .xlsx hợp lệ.")
                return None
            # Prefer workbook whose filename matches course code or gradebook keywords
            def _score_name(n: str) -> tuple[int, int, str]:
                b = os.path.basename(n).upper()
                has_code = 1 if course_code.upper() in b else 0
                has_kw = 1 if any(k in b for k in ("RUBRIC", "BANG", "ĐIỂM", "DIEM", "QT", "TINH")) else 0
                return (-has_code, -has_kw, b)

            chosen = sorted(candidates, key=_score_name)[0]
            warnings.append(f"Đã giải nén bảng điểm '{os.path.basename(chosen)}' từ gói ZIP '{source_filename}'.")
            return zf.read(chosen)

    return raw_bytes


def _detect_course_mismatch(wb_val, expected_code: str, errors: list[str]) -> None:
    """Detect if an uploaded workbook clearly belongs to a different course code (FR01)."""
    sheets = wb_val.sheetnames
    if "Mẫu_bảng_điểm" in sheets and expected_code != "COS321":
        errors.append(
            f"Cảnh báo sai học phần (FR01): Tệp tải lên có sheet 'Mẫu_bảng_điểm' thuộc học phần COS321, nhưng lớp đang chọn là '{expected_code}'."
        )
        return
    if "Điểm Quá trình" in sheets and "Điểm thi CK" in sheets and expected_code != "COS120":
        errors.append(
            f"Cảnh báo sai học phần (FR01): Tệp tải lên có sheet 'Điểm Quá trình' + 'Điểm thi CK' thuộc học phần COS120, nhưng lớp đang chọn là '{expected_code}'."
        )
        return
    if "Rubric QT" in sheets and "Rubric CK" in sheets and expected_code != "CMP6086":
        errors.append(
            f"Cảnh báo sai học phần (FR01): Tệp tải lên có sheet 'Rubric QT' + 'Rubric CK' thuộc học phần CMP6086, nhưng lớp đang chọn là '{expected_code}'."
        )
        return

    other_codes = [c for c in KNOWN_COURSE_CODES if c != expected_code]
    for sname in sheets[:3]:
        ws = wb_val[sname]
        for r in range(1, min(12, ws.max_row + 1)):
            for c in range(1, min(10, ws.max_column + 1)):
                v = ws.cell(r, c).value
                if isinstance(v, str):
                    upper_v = v.upper()
                    for other_code in other_codes:
                        if other_code in upper_v:
                            errors.append(
                                f"Cảnh báo sai học phần (FR01): Tệp tải lên chứa mã '{other_code}' tại {sname}!{openpyxl.utils.get_column_letter(c)}{r}, nhưng lớp đang chọn là '{expected_code}'."
                            )
                            return


def import_gradebook_workbook(file_obj, batch: ImportBatch) -> ImportBatch:
    """Parse an uploaded .xlsx or .zip gradebook (CMP6086, CMP1048, COS120, COS321), validate rows, compute CLOs, and persist StudentScore rows."""
    course_code = batch.class_section.course_config.code
    errors: list[str] = []
    warnings: list[str] = []

    xlsx_bytes = _extract_xlsx_bytes_from_upload(file_obj, batch.source_filename, errors, warnings, course_code)
    if xlsx_bytes is None:
        batch.students.all().delete()
        batch.errors_json = errors
        batch.warnings_json = warnings
        batch.summary_json = compute_course_batch_summary(
            course_code,
            batch.students.all(),
            class_threshold=batch.class_section.course_config.class_threshold,
            course_config=batch.class_section.course_config,
        )
        batch.status = "draft"
        batch.save()
        return batch

    try:
        wb_val = openpyxl.load_workbook(io.BytesIO(xlsx_bytes), data_only=True)
        wb_formula = openpyxl.load_workbook(io.BytesIO(xlsx_bytes), data_only=False)
    except Exception as exc:
        errors.append(f"Không thể đọc tệp Excel '{batch.source_filename}': {exc}")
        batch.students.all().delete()
        batch.errors_json = errors
        batch.warnings_json = warnings
        batch.status = "draft"
        batch.save()
        return batch

    _detect_course_mismatch(wb_val, course_code, errors)

    parsed_rows: list[dict[str, Any]] = []
    sheets = wb_val.sheetnames
    if not errors:
        if "Bang1_QT" in sheets and "Bang2_CK" in sheets:
            if course_code == "CMP1048":
                parsed_rows = _extract_cmp1048_from_tinh_clo(wb_val, errors, warnings)
            elif course_code == "COS120":
                parsed_rows = _extract_cos120_from_tinh_clo(wb_val, errors, warnings)
            elif course_code == "COS321":
                parsed_rows = _extract_cos321_from_tinh_clo(wb_val, errors, warnings)
            else:
                parsed_rows = _extract_cmp6086_from_tinh_clo(wb_val, errors, warnings)
        elif "BM05a" in sheets:
            if course_code == "CMP1048":
                parsed_rows = _extract_cmp1048_from_bm05a(wb_val, errors, warnings)
            else:
                parsed_rows = _extract_cmp6086_from_bm05a(wb_val, errors, warnings)
        elif "Rubric QT" in sheets and "Rubric CK" in sheets and course_code == "CMP6086":
            parsed_rows = _extract_cmp6086_from_rubric(wb_val, errors, warnings)
        elif "Điểm Quá trình" in sheets and "Điểm thi CK" in sheets and course_code == "COS120":
            parsed_rows = _extract_cos120_from_raw(wb_val, errors, warnings)
        elif "Mẫu_bảng_điểm" in sheets and course_code == "COS321":
            parsed_rows = _extract_cos321_from_raw(wb_val, wb_formula, errors, warnings)
        else:
            errors.append(
                f"Không nhận diện được cấu trúc tệp {course_code}. Tệp cần có sheet 'Bang1_QT'+'Bang2_CK', 'BM05a', 'Rubric QT'+'Rubric CK', 'Điểm Quá trình'+'Điểm thi CK', hoặc 'Mẫu_bảng_điểm'."
            )

    seen_ids: set[str] = set()
    for item in parsed_rows:
        sid = item["student_id"]
        if not sid:
            errors.append(f"Dòng {item['row_no']}: Thiếu MSSV.")
        elif sid in seen_ids:
            errors.append(f"Dòng {item['row_no']}: Trùng MSSV '{sid}'.")
        else:
            seen_ids.add(sid)

    batch.students.all().delete()

    cfg_obj = batch.class_section.course_config
    for idx, item in enumerate(parsed_rows, start=1):
        calc = calculate_student_for_course(
            course_code,
            item["raw_scores"],
            individual_threshold=cfg_obj.individual_threshold,
        )
        discrepancy_fields: list[str] = []
        if item["excel_qt"] is not None and abs(item["excel_qt"] - calc["calc_qt"]) > Decimal("0.001"):
            discrepancy_fields.append("QT")
        if item["excel_ck"] is not None and abs(item["excel_ck"] - calc["calc_ck"]) > Decimal("0.001"):
            discrepancy_fields.append("CK")
        if item["excel_total"] is not None and abs(item["excel_total"] - calc["calc_total"]) > Decimal("0.001"):
            discrepancy_fields.append("HP")

        StudentScore.objects.create(
            batch=batch,
            row_no=idx,
            student_id=item["student_id"],
            last_name=item["last_name"],
            first_name=item["first_name"],
            raw_scores={k: (float(v) if v is not None else None) for k, v in item["raw_scores"].items()},
            source_cells=item["source_cells"],
            excel_qt=item["excel_qt"],
            excel_ck=item["excel_ck"],
            excel_total=item["excel_total"],
            calc_qt_raw=calc["calc_qt_raw"],
            calc_qt=calc["calc_qt"],
            calc_ck_raw=calc["calc_ck_raw"],
            calc_ck=calc["calc_ck"],
            calc_total=calc["calc_total"],
            calc_total_mround=calc["calc_total_mround"],
            clo_scores=calc["clo_scores"],
            clo_passed=calc["clo_passed"],
            has_discrepancy=bool(discrepancy_fields),
            discrepancy_fields=discrepancy_fields,
        )

    batch.errors_json = errors
    batch.warnings_json = warnings
    batch.summary_json = compute_course_batch_summary(
        course_code,
        batch.students.all(),
        class_threshold=cfg_obj.class_threshold,
        course_config=cfg_obj,
    )
    if errors:
        batch.status = "draft"
    elif batch.students.filter(has_discrepancy=True).exists():
        batch.status = "reconciling"
    else:
        batch.status = "calculated"
    batch.save()
    return batch


# Backwards-compatible alias
import_cmp6086_workbook = import_gradebook_workbook


def _is_footer_row(stt: Any, sid: str, last_name: str, first_name: str) -> bool:
    combined = f"{stt or ''} {last_name} {first_name}".lower()
    if any(k in combined for k in ("tổng số", "tp.", "tp hồ chí minh", "giảng viên", "người thực hiện")):
        return True
    if not sid and not last_name and not first_name:
        return True
    if stt is None and not sid:
        return True
    return False


def _extract_cmp6086_from_tinh_clo(wb_val, errors: list[str], warnings: list[str]) -> list[dict[str, Any]]:
    ws1 = wb_val["Bang1_QT"]
    ws2 = wb_val["Bang2_CK"]
    ws_th = wb_val["TongHop_CLO"] if "TongHop_CLO" in wb_val.sheetnames else None

    ck_by_sid: dict[str, tuple[int, dict[str, Any]]] = {}
    for r in range(5, ws2.max_row + 1):
        sid = _normalize_mssv(ws2.cell(r, 2).value)
        if not sid and ws2.cell(r, 3).value is None:
            continue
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

    rows: list[dict[str, Any]] = []
    for r in range(5, ws1.max_row + 1):
        sid = _normalize_mssv(ws1.cell(r, 2).value)
        last_name = str(ws1.cell(r, 3).value or "").strip()
        first_name = str(ws1.cell(r, 4).value or "").strip()
        if not sid and not last_name and not first_name:
            continue

        ck_entry = ck_by_sid.get(sid)
        if ck_entry is None:
            errors.append(f"Dòng {r} (Bang1_QT!B{r}): Không tìm thấy MSSV '{sid}' trong Bang2_CK.")
            ck_row, ck_data = r, {}
        else:
            ck_row, ck_data = ck_entry

        raw_scores = {
            "AT": _parse_score(ws1.cell(r, 5).value, f"Bang1_QT!E{r}", "AT", r, errors, warnings),
            "CW1": _parse_score(ws1.cell(r, 6).value, f"Bang1_QT!F{r}", "CW1", r, errors, warnings),
            "CW2": _parse_score(ws1.cell(r, 7).value, f"Bang1_QT!G{r}", "CW2", r, errors, warnings),
            "EXAM": _parse_score(ws1.cell(r, 8).value, f"Bang1_QT!H{r}", "EXAM", r, errors, warnings),
            "PRE_TC1": _parse_score(ck_data.get("PRE_TC1"), f"Bang2_CK!E{ck_row}", "PRE_TC1", r, errors, warnings),
            "PRE_TC2": _parse_score(ck_data.get("PRE_TC2"), f"Bang2_CK!F{ck_row}", "PRE_TC2", r, errors, warnings),
            "PRE_TC3": _parse_score(ck_data.get("PRE_TC3"), f"Bang2_CK!G{ck_row}", "PRE_TC3", r, errors, warnings),
            "PRE_TC4": _parse_score(ck_data.get("PRE_TC4"), f"Bang2_CK!H{ck_row}", "PRE_TC4", r, errors, warnings),
        }
        source_cells = {
            "AT": f"Bang1_QT!E{r}",
            "CW1": f"Bang1_QT!F{r}",
            "CW2": f"Bang1_QT!G{r}",
            "EXAM": f"Bang1_QT!H{r}",
            "PRE_TC1": f"Bang2_CK!E{ck_row}",
            "PRE_TC2": f"Bang2_CK!F{ck_row}",
            "PRE_TC3": f"Bang2_CK!G{ck_row}",
            "PRE_TC4": f"Bang2_CK!H{ck_row}",
        }
        rows.append(
            {
                "row_no": r,
                "student_id": sid,
                "last_name": last_name,
                "first_name": first_name,
                "raw_scores": raw_scores,
                "source_cells": source_cells,
                "excel_qt": _parse_optional_decimal(ws1.cell(r, 9).value),
                "excel_ck": _parse_optional_decimal(ck_data.get("excel_ck")),
                "excel_total": _parse_optional_decimal(th_by_sid.get(sid)),
            }
        )
    return rows


def _extract_cmp6086_from_rubric(wb_val, errors: list[str], warnings: list[str]) -> list[dict[str, Any]]:
    """Extract raw CMP6086 scores from 'Rubric QT' + 'Rubric CK' starting at row 8."""
    ws1 = wb_val["Rubric QT"]
    ws2 = wb_val["Rubric CK"]

    ck_by_sid: dict[str, tuple[int, dict[str, Any]]] = {}
    for r in range(8, ws2.max_row + 1):
        stt = ws2.cell(r, 1).value
        sid = _normalize_mssv(ws2.cell(r, 2).value)
        ln = str(ws2.cell(r, 3).value or "").strip()
        fn = str(ws2.cell(r, 4).value or "").strip()
        if _is_footer_row(stt, sid, ln, fn):
            continue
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

    rows: list[dict[str, Any]] = []
    for r in range(8, ws1.max_row + 1):
        stt = ws1.cell(r, 1).value
        sid = _normalize_mssv(ws1.cell(r, 2).value)
        last_name = str(ws1.cell(r, 3).value or "").strip()
        first_name = str(ws1.cell(r, 4).value or "").strip()
        if _is_footer_row(stt, sid, last_name, first_name):
            continue

        ck_entry = ck_by_sid.get(sid)
        if ck_entry is None:
            errors.append(f"Dòng {r} (Rubric QT!B{r}): Không tìm thấy MSSV '{sid}' trong Rubric CK.")
            ck_row, ck_data = r, {}
        else:
            ck_row, ck_data = ck_entry

        raw_scores = {
            "AT": _parse_score(ws1.cell(r, 5).value, f"Rubric QT!E{r}", "AT", r, errors, warnings),
            "CW1": _parse_score(ws1.cell(r, 6).value, f"Rubric QT!F{r}", "CW1", r, errors, warnings),
            "CW2": _parse_score(ws1.cell(r, 7).value, f"Rubric QT!G{r}", "CW2", r, errors, warnings),
            "EXAM": _parse_score(ws1.cell(r, 8).value, f"Rubric QT!H{r}", "EXAM", r, errors, warnings),
            "PRE_TC1": _parse_score(ck_data.get("PRE_TC1"), f"Rubric CK!E{ck_row}", "PRE_TC1", r, errors, warnings),
            "PRE_TC2": _parse_score(ck_data.get("PRE_TC2"), f"Rubric CK!F{ck_row}", "PRE_TC2", r, errors, warnings),
            "PRE_TC3": _parse_score(ck_data.get("PRE_TC3"), f"Rubric CK!G{ck_row}", "PRE_TC3", r, errors, warnings),
            "PRE_TC4": _parse_score(ck_data.get("PRE_TC4"), f"Rubric CK!H{ck_row}", "PRE_TC4", r, errors, warnings),
        }
        source_cells = {
            "AT": f"Rubric QT!E{r}",
            "CW1": f"Rubric QT!F{r}",
            "CW2": f"Rubric QT!G{r}",
            "EXAM": f"Rubric QT!H{r}",
            "PRE_TC1": f"Rubric CK!E{ck_row}",
            "PRE_TC2": f"Rubric CK!F{ck_row}",
            "PRE_TC3": f"Rubric CK!G{ck_row}",
            "PRE_TC4": f"Rubric CK!H{ck_row}",
        }
        rows.append(
            {
                "row_no": r,
                "student_id": sid,
                "last_name": last_name,
                "first_name": first_name,
                "raw_scores": raw_scores,
                "source_cells": source_cells,
                "excel_qt": _parse_optional_decimal(ws1.cell(r, 9).value),
                "excel_ck": _parse_optional_decimal(ck_data.get("excel_ck")),
                "excel_total": None,
            }
        )
    return rows


def _extract_cmp6086_from_bm05a(wb_val, errors: list[str], warnings: list[str]) -> list[dict[str, Any]]:
    ws = wb_val["BM05a"]
    rows: list[dict[str, Any]] = []
    for r in range(29, ws.max_row + 1):
        stt = ws.cell(r, 1).value
        if isinstance(stt, str) and "Tổng số" in stt:
            break
        sid = _normalize_mssv(ws.cell(r, 2).value)
        last_name = str(ws.cell(r, 3).value or "").strip()
        first_name = str(ws.cell(r, 4).value or "").strip()
        if not sid and not last_name and not first_name:
            continue

        raw_scores = {
            "AT": _parse_score(ws.cell(r, 5).value, f"BM05a!E{r}", "AT", r, errors, warnings),
            "CW1": _parse_score(ws.cell(r, 6).value, f"BM05a!F{r}", "CW1", r, errors, warnings),
            "CW2": _parse_score(ws.cell(r, 7).value, f"BM05a!G{r}", "CW2", r, errors, warnings),
            "EXAM": _parse_score(ws.cell(r, 8).value, f"BM05a!H{r}", "EXAM", r, errors, warnings),
            "PRE_TC1": _parse_score(ws.cell(r, 9).value, f"BM05a!I{r}", "PRE_TC1", r, errors, warnings),
            "PRE_TC2": _parse_score(ws.cell(r, 10).value, f"BM05a!J{r}", "PRE_TC2", r, errors, warnings),
            "PRE_TC3": _parse_score(ws.cell(r, 11).value, f"BM05a!K{r}", "PRE_TC3", r, errors, warnings),
            "PRE_TC4": _parse_score(ws.cell(r, 12).value, f"BM05a!L{r}", "PRE_TC4", r, errors, warnings),
        }
        source_cells = {
            "AT": f"BM05a!E{r}",
            "CW1": f"BM05a!F{r}",
            "CW2": f"BM05a!G{r}",
            "EXAM": f"BM05a!H{r}",
            "PRE_TC1": f"BM05a!I{r}",
            "PRE_TC2": f"BM05a!J{r}",
            "PRE_TC3": f"BM05a!K{r}",
            "PRE_TC4": f"BM05a!L{r}",
        }
        rows.append(
            {
                "row_no": r,
                "student_id": sid,
                "last_name": last_name,
                "first_name": first_name,
                "raw_scores": raw_scores,
                "source_cells": source_cells,
                "excel_qt": _parse_optional_decimal(ws.cell(r, 14).value),
                "excel_ck": _parse_optional_decimal(ws.cell(r, 15).value),
                "excel_total": _parse_optional_decimal(ws.cell(r, 16).value),
            }
        )
    return rows


def _extract_cmp1048_from_tinh_clo(wb_val, errors: list[str], warnings: list[str]) -> list[dict[str, Any]]:
    ws1 = wb_val["Bang1_QT"]
    ws2 = wb_val["Bang2_CK"]
    ws_th = wb_val["TongHop_CLO"] if "TongHop_CLO" in wb_val.sheetnames else None

    ck_by_sid: dict[str, tuple[int, dict[str, Any]]] = {}
    for r in range(5, ws2.max_row + 1):
        sid = _normalize_mssv(ws2.cell(r, 2).value)
        if not sid and ws2.cell(r, 3).value is None:
            continue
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

    th_by_sid: dict[str, Any] = {}
    if ws_th is not None:
        for r in range(5, ws_th.max_row + 1):
            sid = _normalize_mssv(ws_th.cell(r, 2).value)
            if sid:
                th_by_sid[sid] = ws_th.cell(r, 11).value

    rows: list[dict[str, Any]] = []
    for r in range(5, ws1.max_row + 1):
        sid = _normalize_mssv(ws1.cell(r, 2).value)
        full_name = str(ws1.cell(r, 3).value or "").strip()
        if not sid and not full_name:
            continue
        last_name, first_name = _split_full_name(full_name)

        ck_entry = ck_by_sid.get(sid)
        if ck_entry is None:
            errors.append(f"Dòng {r} (Bang1_QT!B{r}): Không tìm thấy MSSV '{sid}' trong Bang2_CK.")
            ck_row, ck_data = r, {}
        else:
            ck_row, ck_data = ck_entry

        raw_scores = {
            "AT": _parse_score(ws1.cell(r, 4).value, f"Bang1_QT!D{r}", "AT", r, errors, warnings),
            "CW": _parse_score(ws1.cell(r, 5).value, f"Bang1_QT!E{r}", "CW", r, errors, warnings),
            "EXAM": _parse_score(ws1.cell(r, 6).value, f"Bang1_QT!F{r}", "EXAM", r, errors, warnings),
            "PRE_TC1": _parse_score(ck_data.get("PRE_TC1"), f"Bang2_CK!D{ck_row}", "PRE_TC1", r, errors, warnings),
            "PRE_TC2": _parse_score(ck_data.get("PRE_TC2"), f"Bang2_CK!E{ck_row}", "PRE_TC2", r, errors, warnings),
            "PRE_TC3": _parse_score(ck_data.get("PRE_TC3"), f"Bang2_CK!F{ck_row}", "PRE_TC3", r, errors, warnings),
            "PRE_TC4": _parse_score(ck_data.get("PRE_TC4"), f"Bang2_CK!G{ck_row}", "PRE_TC4", r, errors, warnings),
        }
        source_cells = {
            "AT": f"Bang1_QT!D{r}",
            "CW": f"Bang1_QT!E{r}",
            "EXAM": f"Bang1_QT!F{r}",
            "PRE_TC1": f"Bang2_CK!D{ck_row}",
            "PRE_TC2": f"Bang2_CK!E{ck_row}",
            "PRE_TC3": f"Bang2_CK!F{ck_row}",
            "PRE_TC4": f"Bang2_CK!G{ck_row}",
        }
        rows.append(
            {
                "row_no": r,
                "student_id": sid,
                "last_name": last_name,
                "first_name": first_name,
                "raw_scores": raw_scores,
                "source_cells": source_cells,
                "excel_qt": _parse_optional_decimal(ws1.cell(r, 7).value),
                "excel_ck": _parse_optional_decimal(ck_data.get("excel_ck")),
                "excel_total": _parse_optional_decimal(th_by_sid.get(sid)),
            }
        )
    return rows


def _extract_cmp1048_from_bm05a(wb_val, errors: list[str], warnings: list[str]) -> list[dict[str, Any]]:
    ws = wb_val["BM05a"]
    rows: list[dict[str, Any]] = []
    for r in range(29, ws.max_row + 1):
        stt = ws.cell(r, 1).value
        if isinstance(stt, str) and "Tổng số" in stt:
            break
        sid = _normalize_mssv(ws.cell(r, 2).value)
        last_name = str(ws.cell(r, 3).value or "").strip()
        first_name = str(ws.cell(r, 4).value or "").strip()
        if not sid and not last_name and not first_name:
            continue

        raw_scores = {
            "AT": _parse_score(ws.cell(r, 5).value, f"BM05a!E{r}", "AT", r, errors, warnings),
            "CW": _parse_score(ws.cell(r, 6).value, f"BM05a!F{r}", "CW", r, errors, warnings),
            "EXAM": _parse_score(ws.cell(r, 9).value, f"BM05a!I{r}", "EXAM", r, errors, warnings),
            "PRE_TC1": _parse_score(ws.cell(r, 10).value, f"BM05a!J{r}", "PRE_TC1", r, errors, warnings),
            "PRE_TC2": _parse_score(ws.cell(r, 11).value, f"BM05a!K{r}", "PRE_TC2", r, errors, warnings),
            "PRE_TC3": _parse_score(ws.cell(r, 12).value, f"BM05a!L{r}", "PRE_TC3", r, errors, warnings),
            "PRE_TC4": _parse_score(ws.cell(r, 13).value, f"BM05a!M{r}", "PRE_TC4", r, errors, warnings),
        }
        source_cells = {
            "AT": f"BM05a!E{r}",
            "CW": f"BM05a!F{r}",
            "EXAM": f"BM05a!I{r}",
            "PRE_TC1": f"BM05a!J{r}",
            "PRE_TC2": f"BM05a!K{r}",
            "PRE_TC3": f"BM05a!L{r}",
            "PRE_TC4": f"BM05a!M{r}",
        }
        rows.append(
            {
                "row_no": r,
                "student_id": sid,
                "last_name": last_name,
                "first_name": first_name,
                "raw_scores": raw_scores,
                "source_cells": source_cells,
                "excel_qt": _parse_optional_decimal(ws.cell(r, 15).value),
                "excel_ck": _parse_optional_decimal(ws.cell(r, 16).value),
                "excel_total": _parse_optional_decimal(ws.cell(r, 17).value),
            }
        )
    return rows


def _extract_cos120_from_raw(wb_val, errors: list[str], warnings: list[str]) -> list[dict[str, Any]]:
    """Extract raw COS120 scores from 'Điểm Quá trình' + 'Điểm thi CK' starting at row 8 (additive CK Bài 1..4 max 2/3/2/3)."""
    ws_qt = wb_val["Điểm Quá trình"]
    ws_ck = wb_val["Điểm thi CK"]

    ck_title = str(ws_ck.cell(3, 1).value or "")
    if "QUÁ TRÌNH" in ck_title.upper():
        warnings.append(
            "Lưu ý tiêu đề sheet 'Điểm thi CK': ô A3/I6 vẫn giữ nhãn copy-paste 'BẢNG ĐIỂM QUÁ TRÌNH'; hệ thống đã ánh xạ đúng Bài 1..4 (thang 2/3/2/3) sang điểm cuối kỳ."
        )

    ck_by_sid: dict[str, tuple[int, dict[str, Any]]] = {}
    for r in range(8, ws_ck.max_row + 1):
        stt = ws_ck.cell(r, 1).value
        sid = _normalize_mssv(ws_ck.cell(r, 2).value)
        ln = str(ws_ck.cell(r, 3).value or "").strip()
        fn = str(ws_ck.cell(r, 4).value or "").strip()
        if _is_footer_row(stt, sid, ln, fn):
            continue
        ck_by_sid[sid] = (
            r,
            {
                "CK_B1": ws_ck.cell(r, 5).value,
                "CK_B2": ws_ck.cell(r, 6).value,
                "CK_B3": ws_ck.cell(r, 7).value,
                "CK_B4": ws_ck.cell(r, 8).value,
                "excel_ck": ws_ck.cell(r, 9).value,
            },
        )

    rows: list[dict[str, Any]] = []
    for r in range(8, ws_qt.max_row + 1):
        stt = ws_qt.cell(r, 1).value
        sid = _normalize_mssv(ws_qt.cell(r, 2).value)
        last_name = str(ws_qt.cell(r, 3).value or "").strip()
        first_name = str(ws_qt.cell(r, 4).value or "").strip()
        if _is_footer_row(stt, sid, last_name, first_name):
            continue

        ck_entry = ck_by_sid.get(sid)
        if ck_entry is None:
            errors.append(f"Dòng {r} (Điểm Quá trình!B{r}): Không tìm thấy MSSV '{sid}' trong 'Điểm thi CK'.")
            ck_row, ck_data = r, {}
        else:
            ck_row, ck_data = ck_entry

        qt_marker = ws_qt.cell(r, 8).value
        if _is_absent_marker(qt_marker):
            warnings.append(f"Dòng {r} (Điểm Quá trình!H{r}): Sinh viên {sid} vắng QT (H{r} = {qt_marker}).")

        raw_scores = {
            "AT": _parse_score(ws_qt.cell(r, 5).value, f"Điểm Quá trình!E{r}", "AT", r, errors, warnings),
            "HW": _parse_score(ws_qt.cell(r, 6).value, f"Điểm Quá trình!F{r}", "HW", r, errors, warnings),
            "GK": _parse_score(ws_qt.cell(r, 7).value, f"Điểm Quá trình!G{r}", "GK", r, errors, warnings),
            "CK_B1": _parse_score(ck_data.get("CK_B1"), f"Điểm thi CK!E{ck_row}", "CK_B1", r, errors, warnings, max_score=Decimal("2")),
            "CK_B2": _parse_score(ck_data.get("CK_B2"), f"Điểm thi CK!F{ck_row}", "CK_B2", r, errors, warnings, max_score=Decimal("3")),
            "CK_B3": _parse_score(ck_data.get("CK_B3"), f"Điểm thi CK!G{ck_row}", "CK_B3", r, errors, warnings, max_score=Decimal("2")),
            "CK_B4": _parse_score(ck_data.get("CK_B4"), f"Điểm thi CK!H{ck_row}", "CK_B4", r, errors, warnings, max_score=Decimal("3")),
        }
        source_cells = {
            "AT": f"Điểm Quá trình!E{r}",
            "HW": f"Điểm Quá trình!F{r}",
            "GK": f"Điểm Quá trình!G{r}",
            "CK_B1": f"Điểm thi CK!E{ck_row}",
            "CK_B2": f"Điểm thi CK!F{ck_row}",
            "CK_B3": f"Điểm thi CK!G{ck_row}",
            "CK_B4": f"Điểm thi CK!H{ck_row}",
        }
        rows.append(
            {
                "row_no": r,
                "student_id": sid,
                "last_name": last_name,
                "first_name": first_name,
                "raw_scores": raw_scores,
                "source_cells": source_cells,
                "excel_qt": _parse_optional_decimal(qt_marker),
                "excel_ck": _parse_optional_decimal(ck_data.get("excel_ck")),
                "excel_total": None,
            }
        )
    return rows


def _extract_cos321_from_raw(wb_val, wb_formula, errors: list[str], warnings: list[str]) -> list[dict[str, Any]]:
    """Extract raw COS321 scores from 'Mẫu_bảng_điểm' starting at row 9, detecting formula weight swaps in column L."""
    ws = wb_val["Mẫu_bảng_điểm"]
    ws_f = wb_formula["Mẫu_bảng_điểm"]

    # Detect weight swap between header row 8 (I8=10%, J8=15%) and formula in col L (e.g. J10*0.1+I10*0.15)
    hdr_i = str(ws_f.cell(8, 9).value or "")
    hdr_j = str(ws_f.cell(8, 10).value or "")
    if "10%" in hdr_i and "15%" in hdr_j:
        swap_rows: list[int] = []
        sample_formula = ""
        for r in range(9, ws_f.max_row + 1):
            fval = ws_f.cell(r, 12).value
            if isinstance(fval, str) and fval.startswith("="):
                compact = fval.replace(" ", "").upper()
                has_j_01 = bool(re.search(rf"(?:J{r}\*0\.1(?:0+)?(?![0-9])|0\.1(?:0+)?\*J{r}(?![0-9]))", compact))
                has_i_015 = bool(re.search(rf"(?:I{r}\*0\.15(?![0-9])|0\.15\*I{r}(?![0-9]))", compact))
                if has_j_01 and has_i_015:
                    swap_rows.append(r)
                    if not sample_formula:
                        sample_formula = fval
        if swap_rows:
            warnings.append(
                f"Phát hiện lỗi hoán đổi trọng số công thức tại Mẫu_bảng_điểm!L{swap_rows[0]} ({sample_formula}) trên {len(swap_rows)} dòng: "
                f"Tiêu đề I8 ghi 10% và J8 ghi 15%, nhưng công thức nhân I với 0.15 và J với 0.10. Hệ thống tính theo đúng tiêu đề Rubric."
            )

    rows: list[dict[str, Any]] = []
    for r in range(9, ws.max_row + 1):
        stt = ws.cell(r, 1).value
        sid = _normalize_mssv(ws.cell(r, 2).value)
        last_name = str(ws.cell(r, 3).value or "").strip()
        first_name = str(ws.cell(r, 4).value or "").strip()
        if _is_footer_row(stt, sid, last_name, first_name):
            continue

        m_val = ws.cell(r, 13).value
        vals_ek = [ws.cell(r, c).value for c in range(5, 12)]
        if _is_absent_marker(m_val) and all(v is None for v in vals_ek):
            warnings.append(f"Dòng {r} (Mẫu_bảng_điểm!M{r}): Sinh viên {sid} vắng ({m_val}).")
            raw_scores = {k: None for k in ("AT", "B1", "B2", "B3", "B4", "B5", "B6")}
        else:
            raw_scores = {
                "AT": _parse_score(ws.cell(r, 5).value, f"Mẫu_bảng_điểm!E{r}", "AT", r, errors, warnings),
                "B1": _parse_score(ws.cell(r, 6).value, f"Mẫu_bảng_điểm!F{r}", "B1", r, errors, warnings),
                "B2": _parse_score(ws.cell(r, 7).value, f"Mẫu_bảng_điểm!G{r}", "B2", r, errors, warnings),
                "B3": _parse_score(ws.cell(r, 8).value, f"Mẫu_bảng_điểm!H{r}", "B3", r, errors, warnings),
                "B4": _parse_score(ws.cell(r, 9).value, f"Mẫu_bảng_điểm!I{r}", "B4", r, errors, warnings),
                "B5": _parse_score(ws.cell(r, 10).value, f"Mẫu_bảng_điểm!J{r}", "B5", r, errors, warnings),
                "B6": _parse_score(ws.cell(r, 11).value, f"Mẫu_bảng_điểm!K{r}", "B6", r, errors, warnings),
            }

        source_cells = {
            "AT": f"Mẫu_bảng_điểm!E{r}",
            "B1": f"Mẫu_bảng_điểm!F{r}",
            "B2": f"Mẫu_bảng_điểm!G{r}",
            "B3": f"Mẫu_bảng_điểm!H{r}",
            "B4": f"Mẫu_bảng_điểm!I{r}",
            "B5": f"Mẫu_bảng_điểm!J{r}",
            "B6": f"Mẫu_bảng_điểm!K{r}",
        }
        rows.append(
            {
                "row_no": r,
                "student_id": sid,
                "last_name": last_name,
                "first_name": first_name,
                "raw_scores": raw_scores,
                "source_cells": source_cells,
                "excel_qt": _parse_optional_decimal(m_val),
                "excel_ck": None,
                "excel_total": None,
            }
        )
    return rows


def _extract_cos120_from_tinh_clo(wb_val, errors: list[str], warnings: list[str]) -> list[dict[str, Any]]:
    ws1 = wb_val["Bang1_QT"]
    ws2 = wb_val["Bang2_CK"]
    ws_th = wb_val["TongHop_CLO"] if "TongHop_CLO" in wb_val.sheetnames else None

    ck_by_sid: dict[str, tuple[int, dict[str, Any]]] = {}
    for r in range(5, ws2.max_row + 1):
        sid = _normalize_mssv(ws2.cell(r, 2).value)
        if not sid and ws2.cell(r, 3).value is None:
            continue
        ck_by_sid[sid] = (
            r,
            {
                "CK_B1": ws2.cell(r, 5).value,
                "CK_B2": ws2.cell(r, 6).value,
                "CK_B3": ws2.cell(r, 7).value,
                "CK_B4": ws2.cell(r, 8).value,
                "excel_ck": ws2.cell(r, 9).value,
            },
        )

    th_by_sid: dict[str, Any] = {}
    if ws_th is not None:
        for r in range(5, ws_th.max_row + 1):
            sid = _normalize_mssv(ws_th.cell(r, 2).value)
            if sid:
                th_by_sid[sid] = ws_th.cell(r, 11).value

    rows: list[dict[str, Any]] = []
    for r in range(5, ws1.max_row + 1):
        stt = ws1.cell(r, 1).value
        sid = _normalize_mssv(ws1.cell(r, 2).value)
        last_name = str(ws1.cell(r, 3).value or "").strip()
        first_name = str(ws1.cell(r, 4).value or "").strip()
        if _is_footer_row(stt, sid, last_name, first_name):
            continue

        ck_entry = ck_by_sid.get(sid)
        if ck_entry is None:
            errors.append(f"Dòng {r} (Bang1_QT!B{r}): Không tìm thấy MSSV '{sid}' trong Bang2_CK.")
            ck_row, ck_data = r, {}
        else:
            ck_row, ck_data = ck_entry

        raw_scores = {
            "AT": _parse_score(ws1.cell(r, 5).value, f"Bang1_QT!E{r}", "AT", r, errors, warnings),
            "HW": _parse_score(ws1.cell(r, 6).value, f"Bang1_QT!F{r}", "HW", r, errors, warnings),
            "GK": _parse_score(ws1.cell(r, 7).value, f"Bang1_QT!G{r}", "GK", r, errors, warnings),
            "CK_B1": _parse_score(ck_data.get("CK_B1"), f"Bang2_CK!E{ck_row}", "CK_B1", r, errors, warnings, max_score=Decimal("2")),
            "CK_B2": _parse_score(ck_data.get("CK_B2"), f"Bang2_CK!F{ck_row}", "CK_B2", r, errors, warnings, max_score=Decimal("3")),
            "CK_B3": _parse_score(ck_data.get("CK_B3"), f"Bang2_CK!G{ck_row}", "CK_B3", r, errors, warnings, max_score=Decimal("2")),
            "CK_B4": _parse_score(ck_data.get("CK_B4"), f"Bang2_CK!H{ck_row}", "CK_B4", r, errors, warnings, max_score=Decimal("3")),
        }
        source_cells = {
            "AT": f"Bang1_QT!E{r}",
            "HW": f"Bang1_QT!F{r}",
            "GK": f"Bang1_QT!G{r}",
            "CK_B1": f"Bang2_CK!E{ck_row}",
            "CK_B2": f"Bang2_CK!F{ck_row}",
            "CK_B3": f"Bang2_CK!G{ck_row}",
            "CK_B4": f"Bang2_CK!H{ck_row}",
        }
        rows.append(
            {
                "row_no": r,
                "student_id": sid,
                "last_name": last_name,
                "first_name": first_name,
                "raw_scores": raw_scores,
                "source_cells": source_cells,
                "excel_qt": _parse_optional_decimal(ws1.cell(r, 8).value),
                "excel_ck": _parse_optional_decimal(ck_data.get("excel_ck")),
                "excel_total": _parse_optional_decimal(th_by_sid.get(sid)),
            }
        )
    return rows


def _extract_cos321_from_tinh_clo(wb_val, errors: list[str], warnings: list[str]) -> list[dict[str, Any]]:
    ws1 = wb_val["Bang1_QT"]
    ws_th = wb_val["TongHop_CLO"] if "TongHop_CLO" in wb_val.sheetnames else None

    th_by_sid: dict[str, Any] = {}
    if ws_th is not None:
        for r in range(5, ws_th.max_row + 1):
            sid = _normalize_mssv(ws_th.cell(r, 2).value)
            if sid:
                th_by_sid[sid] = ws_th.cell(r, 10).value

    rows: list[dict[str, Any]] = []
    for r in range(5, ws1.max_row + 1):
        stt = ws1.cell(r, 1).value
        sid = _normalize_mssv(ws1.cell(r, 2).value)
        last_name = str(ws1.cell(r, 3).value or "").strip()
        first_name = str(ws1.cell(r, 4).value or "").strip()
        if _is_footer_row(stt, sid, last_name, first_name):
            continue

        raw_scores = {
            "AT": _parse_score(ws1.cell(r, 5).value, f"Bang1_QT!E{r}", "AT", r, errors, warnings),
            "B1": _parse_score(ws1.cell(r, 6).value, f"Bang1_QT!F{r}", "B1", r, errors, warnings),
            "B2": _parse_score(ws1.cell(r, 7).value, f"Bang1_QT!G{r}", "B2", r, errors, warnings),
            "B3": _parse_score(ws1.cell(r, 8).value, f"Bang1_QT!H{r}", "B3", r, errors, warnings),
            "B4": _parse_score(ws1.cell(r, 9).value, f"Bang1_QT!I{r}", "B4", r, errors, warnings),
            "B5": _parse_score(ws1.cell(r, 10).value, f"Bang1_QT!J{r}", "B5", r, errors, warnings),
            "B6": _parse_score(ws1.cell(r, 11).value, f"Bang1_QT!K{r}", "B6", r, errors, warnings),
        }
        source_cells = {
            "AT": f"Bang1_QT!E{r}",
            "B1": f"Bang1_QT!F{r}",
            "B2": f"Bang1_QT!G{r}",
            "B3": f"Bang1_QT!H{r}",
            "B4": f"Bang1_QT!I{r}",
            "B5": f"Bang1_QT!J{r}",
            "B6": f"Bang1_QT!K{r}",
        }
        rows.append(
            {
                "row_no": r,
                "student_id": sid,
                "last_name": last_name,
                "first_name": first_name,
                "raw_scores": raw_scores,
                "source_cells": source_cells,
                "excel_qt": _parse_optional_decimal(ws1.cell(r, 12).value),
                "excel_ck": None,
                "excel_total": _parse_optional_decimal(th_by_sid.get(sid)),
            }
        )
    return rows
