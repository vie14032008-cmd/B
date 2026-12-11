from decimal import Decimal, InvalidOperation
from typing import Any
import openpyxl

from outcomes.models import ImportBatch, StudentScore
from outcomes.services.calculator import calculate_student_for_course, compute_course_batch_summary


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


def _parse_score(val: Any, cell_ref: str, field: str, row_no: int, errors: list[str], warnings: list[str]) -> Decimal | None:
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
    if dec < Decimal("0") or dec > Decimal("10"):
        errors.append(f"Dòng {row_no} ({cell_ref}): Điểm {field} = {dec} ngoài thang [0, 10].")
    return dec


def _parse_optional_decimal(val: Any) -> Decimal | None:
    if val is None or (isinstance(val, str) and val.strip() == ""):
        return None
    try:
        return Decimal(str(val)).quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError):
        return None


def _detect_course_mismatch(wb_val, expected_code: str, errors: list[str]) -> None:
    """Detect if an uploaded workbook clearly belongs to a different course code (FR01)."""
    other_code = "CMP1048" if expected_code == "CMP6086" else "CMP6086"
    for sname in wb_val.sheetnames[:3]:
        ws = wb_val[sname]
        for r in range(1, min(12, ws.max_row + 1)):
            for c in range(1, min(10, ws.max_column + 1)):
                v = ws.cell(r, c).value
                if isinstance(v, str) and other_code in v.upper():
                    errors.append(
                        f"Cảnh báo sai học phần (FR01): Tệp tải lên chứa mã '{other_code}' tại {sname}!{openpyxl.utils.get_column_letter(c)}{r}, nhưng lớp đang chọn là '{expected_code}'."
                    )
                    return


def import_gradebook_workbook(file_obj, batch: ImportBatch) -> ImportBatch:
    """Parse an uploaded CMP6086 or CMP1048 Excel workbook, validate rows, compute CLOs, and persist StudentScore rows."""
    wb_val = openpyxl.load_workbook(file_obj, data_only=True)
    course_code = batch.class_section.course_config.code

    errors: list[str] = []
    warnings: list[str] = []
    _detect_course_mismatch(wb_val, course_code, errors)

    parsed_rows: list[dict[str, Any]] = []
    if not errors:
        if "Bang1_QT" in wb_val.sheetnames and "Bang2_CK" in wb_val.sheetnames:
            if course_code == "CMP1048":
                parsed_rows = _extract_cmp1048_from_tinh_clo(wb_val, errors, warnings)
            else:
                parsed_rows = _extract_cmp6086_from_tinh_clo(wb_val, errors, warnings)
        elif "BM05a" in wb_val.sheetnames:
            if course_code == "CMP1048":
                parsed_rows = _extract_cmp1048_from_bm05a(wb_val, errors, warnings)
            else:
                parsed_rows = _extract_cmp6086_from_bm05a(wb_val, errors, warnings)
        else:
            errors.append(
                f"Không nhận diện được cấu trúc tệp {course_code}. Tệp cần có sheet 'Bang1_QT' + 'Bang2_CK' hoặc sheet 'BM05a'."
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

    for idx, item in enumerate(parsed_rows, start=1):
        calc = calculate_student_for_course(
            course_code,
            item["raw_scores"],
            individual_threshold=batch.class_section.course_config.individual_threshold,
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
        class_threshold=batch.class_section.course_config.class_threshold,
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
