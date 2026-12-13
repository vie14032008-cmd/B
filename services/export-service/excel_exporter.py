"""Excel Exporter for all 5 QT06 workbooks (TinhDiemCLO, BM02b, BM04, BM05a,b, BM06) across all 4 courses."""

from __future__ import annotations

import io
import os
from pathlib import Path
from typing import Any

import openpyxl

from services.shared.course_presets import resolve_course_preset


def get_templates_dir() -> Path:
    env_dir = os.environ.get("QT06_TEMPLATES_DIR")
    if env_dir:
        return Path(env_dir)
    return Path(__file__).resolve().parents[2] / "Project" / "excel_templates"


def _strip_external_links(wb: openpyxl.Workbook) -> None:
    if hasattr(wb, "_external_links"):
        wb._external_links = []


def _unmerge_rows(ws, min_row: int, max_row: int) -> None:
    to_unmerge = [
        str(rng)
        for rng in list(ws.merged_cells.ranges)
        if not (rng.max_row < min_row or rng.min_row > max_row)
    ]
    for rng in to_unmerge:
        ws.unmerge_cells(rng)


def _ensure_capacity(ws, start_row: int, needed: int, template_capacity: int) -> int:
    if needed < template_capacity:
        del_count = template_capacity - needed
        ws.delete_rows(start_row + needed, del_count)
        return -del_count
    if needed > template_capacity:
        extra = needed - template_capacity
        ws.insert_rows(start_row + template_capacity, extra)
        return extra
    return 0


def _effective_values(st: dict[str, Any]) -> dict[str, float]:
    rec = st.get("reconciled_values") or {}
    return {
        "QT": float(rec.get("QT", st.get("calc_qt") or 0.0)),
        "CK": float(rec.get("CK", st.get("calc_ck") or 0.0)),
        "HP": float(rec.get("HP", st.get("calc_total") or 0.0)),
    }


def export_tinh_clo(batch: dict[str, Any]) -> bytes:
    """Generate TinhDiemCLO workbook (Bang1_QT, Bang2_CK if has_ck, TongHop_CLO) with live Excel formulas."""
    wb = openpyxl.Workbook()
    preset = resolve_course_preset(batch["course_code"], batch.get("course_preset"))
    students = batch.get("students", [])
    n = len(students)

    # Sheet 1: Bang1_QT
    ws1 = wb.active
    ws1.title = "Bang1_QT"
    ws1["A1"] = f"BẢNG 1 – ĐIỂM CLO TỪ ĐIỂM QUÁ TRÌNH ({preset.code})"
    ws1["A2"] = f"Học phần: {preset.name} – Lớp {batch['class_code']} – Nhóm {batch.get('group_code', '01')} – GV: {batch.get('lecturer_name', '')}"

    qt_criteria = [c for c in preset.criteria if c.component == "QT"]
    ws1.cell(4, 1, "STT")
    ws1.cell(4, 2, "MSSV")
    ws1.cell(4, 3, "Họ và")
    ws1.cell(4, 4, "Tên")
    for idx, crit in enumerate(qt_criteria, start=5):
        ws1.cell(4, idx, f"{crit.key} ({int(crit.weight_hp * 100)}%)")
    qt_col = 5 + len(qt_criteria)
    ws1.cell(4, qt_col, "Điểm QT (MROUND 0.5)")

    for s_idx, st in enumerate(students):
        r = 5 + s_idx
        ws1.cell(r, 1, s_idx + 1)
        c_sid = ws1.cell(r, 2, str(st["student_id"]))
        c_sid.number_format = "@"
        ws1.cell(r, 3, st["last_name"])
        ws1.cell(r, 4, st["first_name"])
        raw = st.get("raw_scores", {})
        terms = []
        for c_offset, crit in enumerate(qt_criteria):
            col_i = 5 + c_offset
            col_l = openpyxl.utils.get_column_letter(col_i)
            ws1.cell(r, col_i, raw.get(crit.key, 0.0))
            terms.append(f"{col_l}{r}*{crit.weight_in_component}")
        ws1.cell(r, qt_col, f"=MROUND({'+'.join(terms)},0.5)" if terms else 0)

    # Sheet 2: Bang2_CK (if has_ck)
    ck_criteria = [c for c in preset.criteria if c.component == "CK"]
    if preset.has_ck and ck_criteria:
        ws2 = wb.create_sheet("Bang2_CK")
        ws2["A1"] = f"BẢNG 2 – ĐIỂM CLO TỪ ĐIỂM CUỐI KỲ ({preset.code})"
        ws2["A2"] = f"Học phần: {preset.name} – Lớp {batch['class_code']}"
        ws2.cell(4, 1, "STT")
        ws2.cell(4, 2, "MSSV")
        ws2.cell(4, 3, "Họ và")
        ws2.cell(4, 4, "Tên")
        for idx, crit in enumerate(ck_criteria, start=5):
            ws2.cell(4, idx, f"{crit.key} ({int(crit.weight_hp * 100)}%)")
        ck_col = 5 + len(ck_criteria)
        ws2.cell(4, ck_col, "Điểm CK (MROUND 0.5)")
        for s_idx, st in enumerate(students):
            r = 5 + s_idx
            ws2.cell(r, 1, s_idx + 1)
            c_sid = ws2.cell(r, 2, str(st["student_id"]))
            c_sid.number_format = "@"
            ws2.cell(r, 3, st["last_name"])
            ws2.cell(r, 4, st["first_name"])
            raw = st.get("raw_scores", {})
            if any(c.scoring_mode == "additive" for c in ck_criteria):
                first_l = openpyxl.utils.get_column_letter(5)
                last_l = openpyxl.utils.get_column_letter(5 + len(ck_criteria) - 1)
                for c_offset, crit in enumerate(ck_criteria):
                    ws2.cell(r, 5 + c_offset, raw.get(crit.key, 0.0))
                ws2.cell(r, ck_col, f"=MROUND(SUM({first_l}{r}:{last_l}{r}),0.5)")
            else:
                terms = []
                for c_offset, crit in enumerate(ck_criteria):
                    col_i = 5 + c_offset
                    col_l = openpyxl.utils.get_column_letter(col_i)
                    ws2.cell(r, col_i, raw.get(crit.key, 0.0))
                    terms.append(f"{col_l}{r}*{crit.weight_in_component}")
                ws2.cell(r, ck_col, f"=MROUND({'+'.join(terms)},0.5)" if terms else 0)

    # Sheet 3: TongHop_CLO
    ws_th = wb.create_sheet("TongHop_CLO")
    ws_th["A1"] = f"TỔNG HỢP ĐIỂM CLO ({preset.code})"
    ws_th["A2"] = f"Học phần: {preset.name} – Lớp {batch['class_code']} – Năm học {batch['academic_year']}"
    ws_th.cell(4, 1, "STT")
    ws_th.cell(4, 2, "MSSV")
    ws_th.cell(4, 3, "Họ và")
    ws_th.cell(4, 4, "Tên")

    clo_count = len(preset.clos)
    for idx, clo in enumerate(preset.clos, start=5):
        ws_th.cell(4, idx, f"{clo.code} ({int(clo.weight * 100)}%)")
    sum_col = 5 + clo_count
    hp_col = sum_col + 1
    hp_mround_col = sum_col + 2
    ws_th.cell(4, sum_col, "Tổng CLO")
    ws_th.cell(4, hp_col, "Điểm HP (0.1)")
    ws_th.cell(4, hp_mround_col, "Điểm HP (MROUND 0.5)")

    qt_col_l = openpyxl.utils.get_column_letter(qt_col)
    ck_col_l = openpyxl.utils.get_column_letter(5 + len(ck_criteria)) if ck_criteria else ""

    for s_idx, st in enumerate(students):
        r = 5 + s_idx
        ws_th.cell(r, 1, s_idx + 1)
        c_sid = ws_th.cell(r, 2, str(st["student_id"]))
        c_sid.number_format = "@"
        ws_th.cell(r, 3, st["last_name"])
        ws_th.cell(r, 4, st["first_name"])
        for idx, clo in enumerate(preset.clos, start=5):
            ws_th.cell(r, idx, st.get("clo_scores", {}).get(clo.code, 0.0))
        first_clo_l = openpyxl.utils.get_column_letter(5)
        last_clo_l = openpyxl.utils.get_column_letter(5 + clo_count - 1)
        ws_th.cell(r, sum_col, f"=SUM({first_clo_l}{r}:{last_clo_l}{r})")
        if preset.has_ck and ck_criteria:
            ws_th.cell(r, hp_col, f"=ROUND(Bang1_QT!{qt_col_l}{r}*{preset.qt_weight}+Bang2_CK!{ck_col_l}{r}*{preset.ck_weight},1)")
            ws_th.cell(r, hp_mround_col, f"=MROUND(Bang1_QT!{qt_col_l}{r}*{preset.qt_weight}+Bang2_CK!{ck_col_l}{r}*{preset.ck_weight},0.5)")
        else:
            ws_th.cell(r, hp_col, f"=ROUND(Bang1_QT!{qt_col_l}{r},1)")
            ws_th.cell(r, hp_mround_col, f"=Bang1_QT!{qt_col_l}{r}")

    # Summary block
    base = 5 + n + 1
    last_r = 5 + n - 1
    ws_th.cell(base, 3, "Điểm tối đa của CLO")
    ws_th.cell(base + 1, 3, "Ngưỡng đạt (60% điểm tối đa)")
    ws_th.cell(base + 2, 3, "Số SV đạt CLO")
    ws_th.cell(base + 3, 3, "Tổng số SV lấy mẫu")
    ws_th.cell(base + 4, 3, "Tỉ lệ SV đạt CLO")
    ws_th.cell(base + 5, 3, "Kết luận (tiêu chuẩn 70%)")

    for idx, clo in enumerate(preset.clos, start=5):
        col_l = openpyxl.utils.get_column_letter(idx)
        ws_th.cell(base, idx, clo.max_point)
        ws_th.cell(base + 1, idx, f"={col_l}{base}*0.6")
        ws_th.cell(base + 2, idx, f'=COUNTIF({col_l}5:{col_l}{last_r},">="&{col_l}{base+1})' if n > 0 else 0)
        ws_th.cell(base + 3, idx, f"=COUNTA(B5:B{last_r})" if n > 0 else 0)
        ws_th.cell(base + 4, idx, f'=IFERROR({col_l}{base+2}/{col_l}{base+3},0)')
        ws_th.cell(base + 5, idx, f'=IF({col_l}{base+4}>=0.7,"Đạt","Không đạt")')

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def export_bm02b(batch: dict[str, Any]) -> bytes:
    """Generate BM02b (Kế hoạch đánh giá CĐR CTĐT) supporting dynamic CLO/PLO rows."""
    tpl = get_templates_dir() / "2024_BM02b_QT06_DBCL_KH danh gia CDR CTDT.xlsx"
    wb = openpyxl.load_workbook(tpl)
    _strip_external_links(wb)
    ws = wb["Sheet1"]
    preset = resolve_course_preset(batch["course_code"], batch.get("course_preset"))

    ws["A3"] = "KHOA CÔNG NGHỆ THÔNG TIN"
    ws["E8"] = f"Năm học: {batch.get('academic_year', '2026-2027')}"
    ws["A9"] = "Tên CTĐT:  Công nghệ thông tin"
    ws["E10"] = "Trình độ đào tạo: Đại học"

    mappings = [m.model_dump() for m in preset.plo_mappings]
    if not mappings:
        mappings = [
            {
                "plo": clo.plo,
                "pi": clo.pi,
                "description": clo.description,
                "evidence": f"{clo.code}",
                "tool": "Rubric",
                "standard": "Tối thiểu 70% người học đáp ứng",
            }
            for clo in preset.clos
        ]

    _unmerge_rows(ws, 13, 16)
    _ensure_capacity(ws, 13, len(mappings), 4)
    for idx, m in enumerate(mappings):
        r = 13 + idx
        ws.cell(r, 1, m.get("plo", ""))
        ws.cell(r, 2, m.get("pi", ""))
        ws.cell(r, 3, m.get("description", ""))
        ws.cell(r, 4, f"{preset.code}_{preset.name}")
        ws.cell(r, 5, preset.code)
        ws.cell(r, 6, m.get("evidence", ""))
        ws.cell(r, 7, m.get("tool", "Rubric"))
        ws.cell(r, 8, m.get("standard", "Tối thiểu 70% người học đáp ứng"))
        ws.cell(r, 9, f"HK{batch.get('semester', '1A')} / năm học {batch.get('academic_year', '2026-2027')}")
        ws.cell(r, 10, batch.get("class_code", ""))
        ws.cell(r, 11, batch.get("lecturer_name", ""))
        ws.cell(r, 12, "Khoa CNTT")

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def export_bm04(batch: dict[str, Any]) -> bytes:
    """Generate BM04 (Tổng hợp KTDG đáp ứng CĐR HP) dynamically from course preset."""
    tpl = get_templates_dir() / "2024_BM04_QT06_DBCL_Tong hop KTDG dap ung CDR HP.xlsx"
    wb = openpyxl.load_workbook(tpl)
    _strip_external_links(wb)
    ws = wb["Sheet1"]
    preset = resolve_course_preset(batch["course_code"], batch.get("course_preset"))

    ws["A3"] = "KHOA CÔNG NGHỆ THÔNG TIN"
    ws["A8"] = f"Học phần: {preset.name}"
    ws["G8"] = f"Mã học phần: {preset.code}"
    ws["A9"] = f"Năm học: {batch.get('academic_year', '2026-2027')}"
    ws["G9"] = f"Học kỳ: {batch.get('semester', '1A')}"
    ws["A10"] = f"Giảng viên: {batch.get('lecturer_name', '')}"

    _unmerge_rows(ws, 14, ws.max_row)
    for r in range(15, 20):
        for c in range(1, 17):
            ws.cell(r, c).value = None

    clo_col_map: dict[str, tuple[int, int]] = {}
    for i, clo in enumerate(preset.clos):
        x_col = 9 + 2 * i
        w_col = 10 + 2 * i
        clo_col_map[clo.code] = (x_col, w_col)
        ws.cell(14, x_col, clo.code)
        ws.cell(14, w_col, "Tỉ trọng\n(%)")
    for extra_i in range(len(preset.clos), 4):
        ws.cell(14, 9 + 2 * extra_i).value = None
        ws.cell(14, 10 + 2 * extra_i).value = None

    criteria = preset.criteria
    # Template Table 1 has 4 rows (15..18) and SUM at row 19
    delta = _ensure_capacity(ws, 15, len(criteria), 4)
    for r in range(15, 15 + len(criteria)):
        for c in range(1, 17):
            ws.cell(r, c).value = None
    for idx, crit in enumerate(criteria):
        r = 15 + idx
        ws.cell(r, 1, idx + 1)
        ws.cell(r, 2, crit.key)
        ws.cell(r, 4, "Theo ĐCCT")
        ws.cell(r, 5, crit.label)
        ws.cell(r, 6, crit.max_raw)
        ws.cell(r, 7, crit.weight_hp)
        ws.cell(r, 8, crit.component)
        for clo_code, split_w in crit.clo_splits.items():
            if clo_code in clo_col_map and crit.weight_hp > 0:
                x_col, w_col = clo_col_map[clo_code]
                ws.cell(r, x_col, "x")
                ws.cell(r, w_col, round(split_w / crit.weight_hp, 4) if crit.scoring_mode == "weighted_10" else round(split_w, 4))

    sum_row = 15 + len(criteria)
    ws.cell(sum_row, 7, f"=SUM(G15:G{sum_row - 1})" if criteria else 0)

    # Populate Table 2 (template Table 2 has 4 rows starting at 29 + delta, SUM at 33 + delta)
    table2_start = 29 + delta
    _unmerge_rows(ws, table2_start, ws.max_row)
    t2_rows = []
    for crit in criteria:
        for clo_code, split_w in crit.clo_splits.items():
            t2_rows.append((clo_code, crit.key, crit.component, split_w, crit.max_raw))
    _ensure_capacity(ws, table2_start, len(t2_rows), 4)
    for r in range(table2_start, table2_start + len(t2_rows)):
        for c in range(1, 8):
            ws.cell(r, c).value = None
    for idx, (clo_code, key, comp, w_val, max_raw) in enumerate(t2_rows):
        r = table2_start + idx
        ws.cell(r, 1, clo_code)
        ws.cell(r, 2, key)
        ws.cell(r, 3, comp)
        ws.cell(r, 4, round(w_val, 4))
        ws.cell(r, 5, max_raw)
        ws.cell(r, 6, f"=D{r}*E{r}")
        ws.cell(r, 7, "x")
    t2_sum_row = table2_start + len(t2_rows)
    ws.cell(t2_sum_row, 4, f"=SUM(D{table2_start}:D{t2_sum_row - 1})" if t2_rows else 0)

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def export_bm05ab(batch: dict[str, Any]) -> bytes:
    """Generate BM05a,b supporting all 4 courses with live COUNTIF/AVERAGE/IF formulas."""
    tpl = get_templates_dir() / "2024_BM05a,b_QT06_DBCL_Tong hop du lieu diem cac bai KTDG HP.xlsx"
    wb = openpyxl.load_workbook(tpl)
    _strip_external_links(wb)

    preset = resolve_course_preset(batch["course_code"], batch.get("course_preset"))
    students = batch.get("students", [])
    n = len(students)

    # --- Sheet BM05a ---
    ws_a = wb["BM05a"]
    ws_a["A3"] = "KHOA CÔNG NGHỆ THÔNG TIN"
    ws_a["A8"] = f"Học phần: {preset.name}     Mã học phần: {preset.code}     Nhóm: {batch.get('group_code', '01')}     Lớp: {batch.get('class_code', '')}"
    ws_a["A9"] = f"Năm học: {batch.get('academic_year', '2026-2027')}     Học kỳ: {batch.get('semester', '1A')}"
    ws_a["A10"] = f"Giảng viên: {batch.get('lecturer_name', '')}"

    _unmerge_rows(ws_a, 12, 16)
    for r in range(12, 16):
        ws_a.cell(r, 1).value = None
        ws_a.cell(r, 2).value = None
    for idx, clo in enumerate(preset.clos[:4], start=12):
        ws_a.cell(idx, 1, clo.code)
        desc = clo.description
        if idx == 15 and len(preset.clos) > 4:
            extra_txt = "; ".join(f"{c.code}: {c.description}" for c in preset.clos[4:])
            desc = f"{desc}; {extra_txt}"
        ws_a.cell(idx, 2, desc)

    _unmerge_rows(ws_a, 20, ws_a.max_row)
    ws_a["N20"].value = None
    for r in range(23, 29):
        for c in range(1, 19):
            ws_a.cell(r, c).value = None

    criteria = preset.criteria
    # Put criteria sequentially starting at col E (5) up to col 5+len(criteria)-1, then QT, CK, Tổng
    crit_start_col = 5
    qt_col = crit_start_col + len(criteria)
    ck_col = qt_col + 1
    tot_col = qt_col + 2

    ws_a.cell(24, 1, "STT")
    ws_a.cell(24, 2, "MSSV")
    ws_a.cell(24, 3, "Họ và")
    ws_a.cell(24, 4, "Tên")
    for idx, crit in enumerate(criteria):
        col = crit_start_col + idx
        ws_a.cell(24, col, crit.key)
        ws_a.cell(25, col, crit.weight_hp)
        ws_a.cell(26, col, f"{crit.label} (/{int(crit.max_raw)})")
        ws_a.cell(27, col, crit.weight_in_component)
        ws_a.cell(28, col, ", ".join(crit.clo_splits.keys()) or "—")

    ws_a.cell(24, qt_col, "QT")
    ws_a.cell(25, qt_col, preset.qt_weight)
    ws_a.cell(26, qt_col, "(/10)")
    ws_a.cell(24, ck_col, "CK")
    ws_a.cell(25, ck_col, preset.ck_weight)
    ws_a.cell(26, ck_col, "(/10)")
    ws_a.cell(24, tot_col, "Tổng")
    qt_l = openpyxl.utils.get_column_letter(qt_col)
    ck_l = openpyxl.utils.get_column_letter(ck_col)
    tot_l = openpyxl.utils.get_column_letter(tot_col)
    ws_a.cell(25, tot_col, f"={qt_l}25+{ck_l}25")
    ws_a.cell(26, tot_col, "(/10)")

    _ensure_capacity(ws_a, 29, n, 30)
    for s_idx, st in enumerate(students):
        r = 29 + s_idx
        eff = _effective_values(st)
        raw = st.get("raw_scores", {})
        ws_a.cell(r, 1, s_idx + 1)
        c_sid = ws_a.cell(r, 2, str(st["student_id"]))
        c_sid.number_format = "@"
        ws_a.cell(r, 3, st["last_name"])
        ws_a.cell(r, 4, st["first_name"])
        for c_idx, crit in enumerate(criteria):
            ws_a.cell(r, crit_start_col + c_idx, raw.get(crit.key))
        ws_a.cell(r, qt_col, eff["QT"])
        ws_a.cell(r, ck_col, eff["CK"] if preset.has_ck else 0)
        ws_a.cell(r, tot_col, "Vắng" if st.get("is_absent") else eff["HP"])

    ws_a.cell(29 + n + 1, 4, f"=COUNTA(B29:B{29 + n - 1})" if n > 0 else 0)

    # --- Sheet BM05b ---
    ws_b = wb["BM05b"]
    _unmerge_rows(ws_b, 11, ws_b.max_row)
    ws_b["A3"] = "KHOA CÔNG NGHỆ THÔNG TIN"
    ws_b["A7"] = f"Học phần: {preset.name}     Mã học phần: {preset.code}     Nhóm: {batch.get('group_code', '01')}     Lớp: {batch.get('class_code', '')}"
    ws_b["A8"] = f"Năm học: {batch.get('academic_year', '2026-2027')}     Học kỳ: {batch.get('semester', '1A')}"
    ws_b["A9"] = f"Giảng viên: {batch.get('lecturer_name', '')}"

    for r in range(11, 14):
        ws_b.cell(r, 1).value = None
        ws_b.cell(r, 2).value = None
    for idx, clo in enumerate(preset.clos, start=11):
        if idx <= 13:
            ws_b.cell(idx, 1, clo.code)
            ws_b.cell(idx, 2, clo.description)

    delta_b = _ensure_capacity(ws_b, 18, n, 31)
    avg_row = 18 + n
    last_st_row = 18 + n - 1 if n > 0 else 18
    total_count_cell = f"$A${last_st_row}" if n > 0 else "1"

    for col_letter, label in [("F", "F"), ("H", "F+"), ("J", "D"), ("L", "D+"), ("N", "C"), ("P", "C+"), ("R", "B"), ("T", "B+"), ("V", "A")]:
        next_col = openpyxl.utils.get_column_letter(openpyxl.utils.column_index_from_string(col_letter) + 1)
        ws_b[f"{col_letter}16"] = f'=COUNTIF({col_letter}18:{col_letter}{last_st_row},"{label}")' if n > 0 else 0
        ws_b[f"{next_col}16"] = f"={col_letter}16/{total_count_cell}" if n > 0 else 0

    for s_idx, st in enumerate(students):
        r = 18 + s_idx
        r_a = 29 + s_idx
        ws_b.cell(r, 1, s_idx + 1)
        c_sid = ws_b.cell(r, 2, str(st["student_id"]))
        c_sid.number_format = "@"
        ws_b.cell(r, 3, st["last_name"])
        ws_b.cell(r, 4, st["first_name"])
        ws_b.cell(r, 5, f"=BM05a!{tot_l}{r_a}")
        ws_b.cell(r, 6, f'=IF(OR(E{r}="Vắng",AND(E{r}<$H$15,E{r}>=$F$15)),"F","")')
        ws_b.cell(r, 8, f'=IF(AND(E{r}<$J$15,E{r}>=$H$15),"F+","")')
        ws_b.cell(r, 10, f'=IF(AND(E{r}<$L$15,E{r}>=$J$15),"D","")')
        ws_b.cell(r, 12, f'=IF(AND(E{r}<$N$15,E{r}>=$L$15),"D+","")')
        ws_b.cell(r, 14, f'=IF(AND(E{r}<$P$15,E{r}>=$N$15),"C","")')
        ws_b.cell(r, 16, f'=IF(AND(E{r}<$R$15,E{r}>=$P$15),"C+","")')
        ws_b.cell(r, 18, f'=IF(AND(E{r}<$T$15,E{r}>=$R$15),"B","")')
        ws_b.cell(r, 20, f'=IF(AND(E{r}<$V$15,E{r}>=$T$15),"B+","")')
        ws_b.cell(r, 22, f'=IF(AND(E{r}<=$W$15,E{r}>=$V$15),"A","")')

    ws_b.cell(avg_row, 5, f"=AVERAGE(E18:E{last_st_row})" if n > 0 else 0)

    # Rewrite shifted formulas in the summary grade table (template R50..R69) & 0.5-step histogram (template R71..R112)
    sum_first_r = 51 + delta_b
    sum_last_r = 68 + delta_b
    sum_tot_r = 69 + delta_b
    ws_b.cell(sum_tot_r, 5, f"=SUM(E{sum_first_r}:E{sum_last_r})")
    ws_b.cell(sum_tot_r, 6, f"=SUM(F{sum_first_r}:F{sum_last_r})")

    hist_first_r = 72 + delta_b
    hist_last_r = 111 + delta_b
    hist_tot_r = 112 + delta_b
    for idx in range(20):
        hr = hist_first_r + 2 * idx
        if n > 0:
            ws_b.cell(hr, 5, f'=COUNTIFS($E$18:$E${last_st_row},">="&C{hr},$E$18:$E${last_st_row},"<="&C{hr+1})')
            ws_b.cell(hr, 6, f"=IFERROR(E{hr}/{total_count_cell},0)")
        else:
            ws_b.cell(hr, 5, 0)
            ws_b.cell(hr, 6, 0)
    ws_b.cell(hist_tot_r, 5, f"=SUM(E{hist_first_r}:E{hist_last_r})")
    ws_b.cell(hist_tot_r, 6, f"=SUM(F{hist_first_r}:F{hist_last_r})")

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _populate_generic_clo_sheet(
    ws,
    clo_code: str,
    clo_desc: str,
    clo_max_point: float,
    weight_pct: float,
    batch: dict[str, Any],
    students: list[dict[str, Any]],
) -> None:
    """Populate a BM06 single-CLO evaluation sheet dynamically for any CLO (supports 3 or 4 CLOs)."""
    n = len(students)
    _unmerge_rows(ws, 9, 61)
    ws["A3"] = "KHOA CÔNG NGHỆ THÔNG TIN"
    ws["A9"] = f"{clo_code}:"
    ws["D9"] = clo_desc
    ws["D10"] = "70% người học đạt 60% điểm của các tiêu chí đáp ứng chuẩn đầu ra"
    ws["D11"] = batch.get("academic_year", "2026-2027")
    ws["F11"] = batch.get("semester", "1A")
    ws["D12"] = batch.get("course_name", batch["course_code"])
    ws["F12"] = batch["course_code"]
    ws["E14"] = f"Tổng hợp đánh giá {clo_code}"
    ws["E15"] = f"Tỉ trọng: {int(round(weight_pct * 100))}%"
    ws["D16"] = f"Điểm đạt {clo_code} (thang {clo_max_point})"
    ws["D17"] = clo_max_point
    ws["E17"] = 10

    _ensure_capacity(ws, 18, n, 31)
    for idx, st in enumerate(students):
        r = 18 + idx
        eff = _effective_values(st)
        ws.cell(r, 1, idx + 1)
        ws.cell(r, 2, st["last_name"])
        ws.cell(r, 3, st["first_name"])
        ws.cell(r, 4, st.get("clo_scores", {}).get(clo_code, 0.0))
        ws.cell(r, 5, eff["HP"])

    base = 18 + n
    last_r = 18 + n - 1
    ws.cell(base + 3, 5, f"=COUNTA(B18:B{last_r})" if n > 0 else 0)
    ws.cell(base + 4, 5, 0.6)
    ws.cell(base + 5, 5, f"=E{base+4}*D17")
    ws.cell(base + 6, 5, f'=COUNTIF(D18:D{last_r},">="&E{base+5})' if n > 0 else 0)
    ws.cell(base + 7, 5, f'=IFERROR(E{base+6}/E{base+3},0)')
    ws.cell(base + 8, 5, f'=IF(E{base+7}>=0.7,"Đạt","Không đạt")')
    ws.cell(base + 18, 6, batch.get("lecturer_name", ""))


def export_bm06(batch: dict[str, Any]) -> bytes:
    """Generate BM06 dynamically supporting 3 CLOs (COS321) or 4 CLOs (CMP6086, CMP1048, COS120)."""
    tpl = get_templates_dir() / "2024_BM06_QT06_DBCL_Danh gia CDR HP.xlsx"
    wb = openpyxl.load_workbook(tpl)
    _strip_external_links(wb)

    preset = resolve_course_preset(batch["course_code"], batch.get("course_preset"))
    students = batch.get("students", [])

    # Build exact number of CLO sheets matching preset.clos (3 for COS321, 4 for CMP6086/CMP1048/COS120)
    template_single = wb["CLO1"]
    desired_sheets = []
    for clo in preset.clos:
        if clo.code in wb.sheetnames and clo.code == "CLO1":
            ws_clo = template_single
        else:
            ws_clo = wb.copy_worksheet(template_single)
            ws_clo.title = f"{clo.code}_NEW"
        desired_sheets.append((clo, ws_clo))

    # Remove old unused template sheets
    keep_objs = {ws for _, ws in desired_sheets}
    for sname in list(wb.sheetnames):
        if wb[sname] not in keep_objs:
            wb.remove(wb[sname])

    for clo, ws_clo in desired_sheets:
        ws_clo.title = clo.code
        _populate_generic_clo_sheet(
            ws_clo,
            clo.code,
            clo.description,
            clo.max_point,
            clo.weight,
            batch,
            students,
        )

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
