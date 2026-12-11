import io
import zipfile
from decimal import Decimal
from pathlib import Path
from typing import Any
import openpyxl
from django.conf import settings

from outcomes.models import ImportBatch, StudentScore


def _effective_values(student: StudentScore) -> dict[str, float]:
    """Return final QT, CK, HP values after applying any ReconciliationDecision."""
    decisions = {d.field_name: float(d.chosen_value) for d in student.decisions.all()}
    return {
        "QT": decisions.get("QT", float(student.calc_qt or 0)),
        "CK": decisions.get("CK", float(student.calc_ck or 0)),
        "HP": decisions.get("HP", float(student.calc_total or 0)),
    }


def _strip_external_links(wb: openpyxl.Workbook) -> None:
    if hasattr(wb, "_external_links"):
        wb._external_links = []


def _unmerge_rows(ws, min_row: int, max_row: int) -> None:
    """Unmerge any merged cell ranges that overlap [min_row, max_row] so cells are writable and row deletion is safe."""
    to_unmerge = [
        str(rng)
        for rng in list(ws.merged_cells.ranges)
        if not (rng.max_row < min_row or rng.min_row > max_row)
    ]
    for rng in to_unmerge:
        ws.unmerge_cells(rng)


def _delete_extra_rows(ws, start_row: int, keep_count: int, template_capacity: int) -> int:
    """Delete unused sample rows from a fixed-capacity template table and return deleted count."""
    if keep_count < template_capacity:
        del_start = start_row + keep_count
        del_count = template_capacity - keep_count
        ws.delete_rows(del_start, del_count)
        return del_count
    return 0


def _ensure_capacity(ws, start_row: int, needed: int, template_capacity: int) -> int:
    """Adjust template rows to match `needed` students; returns row delta (negative if deleted)."""
    if needed < template_capacity:
        return -_delete_extra_rows(ws, start_row, needed, template_capacity)
    if needed > template_capacity:
        extra = needed - template_capacity
        ws.insert_rows(start_row + template_capacity, extra)
        return extra
    return 0


def export_bm02b(batch: ImportBatch) -> bytes:
    """Generate BM02b (Kế hoạch đánh giá CĐR CTĐT) for the batch's class section."""
    tpl = Path(settings.EXCEL_TEMPLATES_DIR) / "2024_BM02b_QT06_DBCL_KH danh gia CDR CTDT.xlsx"
    wb = openpyxl.load_workbook(tpl)
    _strip_external_links(wb)
    ws = wb["Sheet1"]

    sec = batch.class_section
    cfg = sec.course_config

    ws["A3"] = sec.department.upper()
    ws["E8"] = f"Năm học: {sec.academic_year}"
    ws["A9"] = f"Tên CTĐT:  {sec.program_name}"
    ws["E10"] = f"Trình độ đào tạo: {sec.degree_level}"

    mappings = cfg.plo_mappings or []
    # Template has rows 13..16 (4 rows)
    _unmerge_rows(ws, 13, 16)
    delta = _ensure_capacity(ws, 13, len(mappings), 4)
    for idx, m in enumerate(mappings):
        r = 13 + idx
        ws.cell(r, 1, m.get("plo", ""))
        ws.cell(r, 2, m.get("pi", ""))
        ws.cell(r, 3, m.get("description", ""))
        ws.cell(r, 4, f"{cfg.code}_{cfg.name}")
        ws.cell(r, 5, cfg.code)
        ws.cell(r, 6, m.get("evidence", ""))
        ws.cell(r, 7, m.get("tool", "Rubric"))
        ws.cell(r, 8, m.get("standard", "Tối thiểu 70% người học đáp ứng"))
        ws.cell(r, 9, f"HK{sec.semester} / năm học {sec.academic_year}")
        ws.cell(r, 10, int(sec.cohort) if str(sec.cohort).isdigit() else sec.cohort)
        ws.cell(r, 11, sec.lecturer_name)
        ws.cell(r, 12, sec.department)

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def export_bm04(batch: ImportBatch) -> bytes:
    """Generate BM04 (Tổng hợp kiểm tra đánh giá đáp ứng CĐR HP)."""
    tpl = Path(settings.EXCEL_TEMPLATES_DIR) / "2024_BM04_QT06_DBCL_Tong hop KTDG dap ung CDR HP.xlsx"
    wb = openpyxl.load_workbook(tpl)
    _strip_external_links(wb)
    ws = wb["Sheet1"]

    sec = batch.class_section
    cfg = sec.course_config

    ws["A3"] = sec.department.upper()
    ws["A8"] = f"Học phần: {cfg.name}"
    ws["G8"] = f"Mã học phần: {cfg.code}"
    ws["A9"] = f"Năm học: {sec.academic_year}"
    ws["G9"] = f"Học kỳ: {sec.semester}"
    ws["A10"] = f"Giảng viên: {sec.lecturer_name}"

    # Clear sample rows in Table 1 (15..19) and populate course assessment groups
    _unmerge_rows(ws, 15, 19)
    for r in range(15, 20):
        for c in range(1, 17):
            ws.cell(r, c, None)

    if cfg.code == "CMP1048":
        table1_rows = [
            (1, "CW", "Bài 1 – 6", "Bài tập về nhà", 10, 0.15, "QT", {9: "x", 10: 1}),
            (2, "EXAM", "Bài 1 – 4", "Bài kiểm tra tại lớp", 10, 0.2, "QT", {11: "x", 12: 1}),
            (
                3,
                "PRE",
                "Bài 1 – 7",
                "Báo cáo và vấn đáp đề tài (Nội dung 50%: CLO2 40% + CLO4 10%; Kỹ năng 10%; Trả lời 20%; Làm việc nhóm 20%)",
                10,
                0.5,
                "CK",
                {11: "x", 12: 0.6, 13: "x", 14: 0.3, 15: "x", 16: 0.1},
            ),
            (4, "AT", "Bài 1 – 7", "Chuyên cần", 10, 0.15, "QT", {}),
        ]
        table2_rows = [
            ("CLO1", "CW", "QT", 0.15, "=F15", "=G15*J15", 10),
            ("CLO2", "EXAM", "QT", 0.20, "=F16", "=G16*L16", 10),
            (None, "PRE", "CK", 0.30, "=F17", "=G17*L17", 6),
            ("CLO3", "PRE", "CK", 0.15, "=F17", "=G17*N17", 3),
            ("CLO4", "PRE", "CK", 0.05, "=F17", "=G17*P17", 1),
        ]
    else:
        table1_rows = [
            (1, "CW1", "Bài 1 – 2", "Bài tập cá nhân", 10, 0.1, "QT", {9: "x", 10: 1}),
            (2, "CW2", "Bài 3 - 6", "Bài tập nhóm", 10, 0.1, "QT", {11: "x", 12: 1}),
            (3, "EXAM", "Bài 7", "Bài thu hoạch kiến tập", 10, 0.1, "QT", {13: "x", 14: 1}),
            (
                4,
                "PRE",
                "Bài 1 – 7",
                "Báo cáo và vấn đáp đề tài (Nội dung & trình bày 15%; AI & kỹ năng 15%; Kiến tập 10%; Vấn đáp 10%)",
                10,
                0.5,
                "CK",
                {11: "x", 12: 0.6, 13: "x", 14: 0.4},
            ),
            (5, "AT", "Bài 1 – 6", "Chuyên cần", 10, 0.2, "QT", {15: "x", 16: 1}),
        ]
        table2_rows = [
            ("CLO1", "CW1", "QT", 1.0, "=F15", "=D30*E30", None),
            ("CLO2", "CW2", "QT", 1.0, "=F16", "=D31*E31", None),
            (None, "PRE", "CK", 0.6, "=F18", "=D32*E32", None),
            ("CLO3", "EXAM", "QT", 1.0, "=F17", "=D33*E33", None),
            (None, "PRE", "CK", 0.4, "=F18", "=D34*E34", None),
            ("CLO4", "AT", "QT", 1.0, "=F19", "=D35*E35", None),
        ]

    for idx, (stt, code, lesson, desc, scale, weight, typ, clo_cols) in enumerate(table1_rows):
        r = 15 + idx
        ws.cell(r, 1, stt)
        ws.cell(r, 2, code)
        ws.cell(r, 4, lesson)
        ws.cell(r, 5, desc)
        ws.cell(r, 6, scale)
        ws.cell(r, 7, weight)
        ws.cell(r, 8, typ)
        for col_idx, val in clo_cols.items():
            ws.cell(r, col_idx, val)
    sum_end = 15 + len(table1_rows) - 1
    ws["G20"] = f"=SUM(G15:G{sum_end})"

    # Table 2 (rows 30..35)
    _unmerge_rows(ws, 30, 35)
    for r in range(30, 36):
        for c in range(1, 8):
            ws.cell(r, c, None)
    for idx, (clo, tool, typ, ratio, max_ref, contrib_formula, fixed_max) in enumerate(table2_rows):
        r = 30 + idx
        ws.cell(r, 1, clo)
        ws.cell(r, 2, tool)
        ws.cell(r, 3, typ)
        ws.cell(r, 4, ratio if cfg.code != "CMP1048" else contrib_formula)
        ws.cell(r, 5, max_ref)
        ws.cell(r, 6, fixed_max if fixed_max is not None else f"=D{r}*E{r}")
        ws.cell(r, 7, "x")

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def export_bm05ab(batch: ImportBatch) -> bytes:
    """Generate BM05a,b (Dữ liệu điểm học phần & Phân bố xếp loại)."""
    tpl = Path(settings.EXCEL_TEMPLATES_DIR) / "2024_BM05a,b_QT06_DBCL_Tong hop du lieu diem cac bai KTDG HP.xlsx"
    wb = openpyxl.load_workbook(tpl)
    _strip_external_links(wb)

    sec = batch.class_section
    cfg = sec.course_config
    students = list(batch.students.all().prefetch_related("decisions"))
    n = len(students)

    # --- Sheet BM05a ---
    ws_a = wb["BM05a"]
    ws_a["A3"] = sec.department.upper()
    ws_a["A8"] = f"Học phần: {cfg.name}     Mã học phần: {cfg.code}     Nhóm: {sec.group_code}     Lớp: {sec.class_code}"
    ws_a["A9"] = f"Năm học: {sec.academic_year}     Học kỳ: {sec.semester}"
    ws_a["A10"] = f"Giảng viên: {sec.lecturer_name}"

    clos = cfg.clo_definitions or {}
    for idx, clo_key in enumerate(["CLO1", "CLO2", "CLO3", "CLO4"], start=12):
        ws_a.cell(idx, 1, clo_key)
        ws_a.cell(idx, 2, clos.get(clo_key, {}).get("description", ""))

    # Configure header in row 24..28
    _unmerge_rows(ws_a, 24, 58)
    if cfg.code == "CMP1048":
        ws_a["E24"] = "AT"
        ws_a["F24"] = "CW"
        ws_a["G24"] = "EXAM"
        ws_a["H24"] = None
        ws_a["I24"] = None
        ws_a["J24"] = "PRE"
        ws_a["O24"] = "QT"
        ws_a["P24"] = "CK"
        ws_a["Q24"] = "Tổng"

        ws_a["E25"] = 0.15
        ws_a["F25"] = 0.15
        ws_a["G25"] = 0.2
        ws_a["J25"] = 0.5
        ws_a["O25"] = "=E25+F25+G25"
        ws_a["P25"] = "=J25"
        ws_a["Q25"] = "=O25+P25"

        ws_a["E26"] = "(/10)"
        ws_a["F26"] = "Bài tập về nhà (/10)"
        ws_a["I26"] = "Kiểm tra tại lớp (/10)"
        ws_a["J26"] = "TC1 Nội dung (/10)"
        ws_a["K26"] = "TC2 Kỹ năng TB (/10)"
        ws_a["L26"] = "TC3 Trả lời câu hỏi (/10)"
        ws_a["M26"] = "TC4 Làm việc nhóm (/10)"
        ws_a["N26"] = "Tổng (/10)"
        ws_a["O26"] = "(/10)"
        ws_a["P26"] = "(/10)"
        ws_a["Q26"] = "(/10)"

        ws_a["J27"] = 0.25
        ws_a["K27"] = 0.05
        ws_a["L27"] = 0.1
        ws_a["M27"] = 0.1

        ws_a["F28"] = "CLO1"
        ws_a["G28"] = "CLO2"
        ws_a["J28"] = "CLO2, CLO4"
        ws_a["K28"] = "CLO3"
        ws_a["L28"] = "CLO2"
        ws_a["M28"] = "CLO3"

        _ensure_capacity(ws_a, 29, n, 30)
        for idx, st in enumerate(students):
            r = 29 + idx
            eff = _effective_values(st)
            raw = st.raw_scores
            ws_a.cell(r, 1, idx + 1)
            c_sid = ws_a.cell(r, 2, str(st.student_id))
            c_sid.number_format = "@"
            ws_a.cell(r, 3, st.last_name)
            ws_a.cell(r, 4, st.first_name)
            ws_a.cell(r, 5, raw.get("AT"))
            ws_a.cell(r, 6, raw.get("CW"))
            ws_a.cell(r, 7, None)
            ws_a.cell(r, 8, None)
            ws_a.cell(r, 9, raw.get("EXAM"))
            ws_a.cell(r, 10, raw.get("PRE_TC1"))
            ws_a.cell(r, 11, raw.get("PRE_TC2"))
            ws_a.cell(r, 12, raw.get("PRE_TC3"))
            ws_a.cell(r, 13, raw.get("PRE_TC4"))
            ws_a.cell(r, 14, eff["CK"])
            ws_a.cell(r, 15, eff["QT"])
            ws_a.cell(r, 16, eff["CK"])
            ws_a.cell(r, 17, eff["HP"])
    else:
        ws_a["E24"] = "AT"
        ws_a["F24"] = "CW1"
        ws_a["G24"] = "CW2"
        ws_a["H24"] = "EXAM"
        ws_a["I24"] = "PRE"
        ws_a["N24"] = "QT"
        ws_a["O24"] = "CK"
        ws_a["P24"] = "Tổng"
        ws_a["Q24"] = None

        ws_a["E25"] = 0.2
        ws_a["F25"] = 0.1
        ws_a["G25"] = 0.1
        ws_a["H25"] = 0.1
        ws_a["I25"] = 0.5
        ws_a["N25"] = "=E25+F25+G25+H25"
        ws_a["O25"] = "=I25"
        ws_a["P25"] = "=N25+O25"

        ws_a["E26"] = "Chuyên cần"
        ws_a["F26"] = "Bài tập cá nhân"
        ws_a["G26"] = "Bài tập nhóm"
        ws_a["H26"] = "Bài thu hoạch kiến tập"
        ws_a["I26"] = "TC1 Nội dung báo cáo và trình bày (/10)"
        ws_a["J26"] = "TC2 Ứng dụng AI và kỹ năng học tập (/10)"
        ws_a["K26"] = "TC3 Phản ánh nghề nghiệp và kiến tập (/10)"
        ws_a["L26"] = "TC4 Vấn đáp (/10)"
        ws_a["M26"] = "Tổng (/10)"
        ws_a["N26"] = "(/10)"
        ws_a["O26"] = "(/10)"
        ws_a["P26"] = "(/10)"

        ws_a["I27"] = 0.15
        ws_a["J27"] = 0.15
        ws_a["K27"] = 0.10
        ws_a["L27"] = 0.10

        ws_a["E28"] = "CLO4"
        ws_a["F28"] = "CLO1"
        ws_a["G28"] = "CLO2"
        ws_a["H28"] = "CLO3"
        ws_a["I28"] = "CLO2"
        ws_a["J28"] = "CLO2"
        ws_a["K28"] = "CLO3"
        ws_a["L28"] = "CLO3"

        # Template BM05a has 30 student rows (29..58)
        _ensure_capacity(ws_a, 29, n, 30)
        for idx, st in enumerate(students):
            r = 29 + idx
            eff = _effective_values(st)
            raw = st.raw_scores
            ws_a.cell(r, 1, idx + 1)
            c_sid = ws_a.cell(r, 2, str(st.student_id))
            c_sid.number_format = "@"
            ws_a.cell(r, 3, st.last_name)
            ws_a.cell(r, 4, st.first_name)
            ws_a.cell(r, 5, raw.get("AT"))
            ws_a.cell(r, 6, raw.get("CW1"))
            ws_a.cell(r, 7, raw.get("CW2"))
            ws_a.cell(r, 8, raw.get("EXAM"))
            ws_a.cell(r, 9, raw.get("PRE_TC1"))
            ws_a.cell(r, 10, raw.get("PRE_TC2"))
            ws_a.cell(r, 11, raw.get("PRE_TC3"))
            ws_a.cell(r, 12, raw.get("PRE_TC4"))
            ws_a.cell(r, 13, eff["CK"])
            ws_a.cell(r, 14, eff["QT"])
            ws_a.cell(r, 15, eff["CK"])
            ws_a.cell(r, 16, eff["HP"])
            ws_a.cell(r, 17, None)

    total_row_a = 29 + n + 1
    ws_a.cell(total_row_a, 4, n)

    # --- Sheet BM05b ---
    ws_b = wb["BM05b"]
    _unmerge_rows(ws_b, 11, 48)
    ws_b["A3"] = sec.department.upper()
    for idx, clo_key in enumerate(["CLO1", "CLO2", "CLO3", "CLO4"], start=11):
        ws_b.cell(idx, 1, clo_key)
        ws_b.cell(idx, 2, clos.get(clo_key, {}).get("description", ""))

    # Template BM05b has 30 student rows (19..48) in Mẫu? Let's clear 19..48 and adapt cleanly
    # First find where 'AVERAGE' row is in BM05b (in Mẫu it's row 49 for 30 students)
    avg_row = 19 + n
    # Delete extra sample rows between 19+n and 48 if n < 30, or insert if n > 30
    _unmerge_rows(ws_b, 19, 48)
    _ensure_capacity(ws_b, 19, n, 30)

    last_st_row = 19 + n - 1 if n > 0 else 19
    total_count_cell = f"$A${last_st_row}" if n > 0 else "1"
    for col_letter, label in [("F", "F"), ("H", "F+"), ("J", "D"), ("L", "D+"), ("N", "C"), ("P", "C+"), ("R", "B"), ("T", "B+"), ("V", "A")]:
        next_col = openpyxl.utils.get_column_letter(openpyxl.utils.column_index_from_string(col_letter) + 1)
        ws_b[f"{col_letter}17"] = f'=COUNTIF({col_letter}19:{next_col}{last_st_row},"{label}")' if n > 0 else 0
        ws_b[f"{next_col}17"] = f"={col_letter}17/{total_count_cell}" if n > 0 else 0

    for idx, st in enumerate(students):
        r = 19 + idx
        r_a = 29 + idx
        ws_b.cell(r, 1, idx + 1)
        c_sid = ws_b.cell(r, 2, str(st.student_id))
        c_sid.number_format = "@"
        ws_b.cell(r, 3, st.last_name)
        ws_b.cell(r, 4, st.first_name)
        total_col_letter = "Q" if cfg.code == "CMP1048" else "P"
        ws_b.cell(r, 5, f"=BM05a!{total_col_letter}{r_a}")
        ws_b.cell(r, 6, f'=IF(OR(E{r}="Vắng",AND(E{r}<$H$16,E{r}>=$F$16)),"F","")')
        ws_b.cell(r, 8, f'=IF(AND(E{r}<$J$16,E{r}>=$H$16),"F+","")')
        ws_b.cell(r, 10, f'=IF(AND(E{r}<$L$16,E{r}>=$J$16),"D","")')
        ws_b.cell(r, 12, f'=IF(AND(E{r}<$N$16,E{r}>=$L$16),"D+","")')
        ws_b.cell(r, 14, f'=IF(AND(E{r}<$P$16,E{r}>=$N$16),"C","")')
        ws_b.cell(r, 16, f'=IF(AND(E{r}<$R$16,E{r}>=$P$16),"C+","")')
        ws_b.cell(r, 18, f'=IF(AND(E{r}<$T$16,E{r}>=$R$16),"B","")')
        ws_b.cell(r, 20, f'=IF(AND(E{r}<$V$16,E{r}>=$T$16),"B+","")')
        ws_b.cell(r, 22, f'=IF(AND(E{r}<=$W$16,E{r}>=$V$16),"A","")')

    if n > 0:
        ws_b.cell(avg_row, 5, f"=AVERAGE(E19:E{last_st_row})")

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _populate_single_clo_sheet(
    ws,
    clo_key: str,
    clo_desc: str,
    assessment_label: str,
    weight_pct_label: str,
    criteria_label: str,
    score_key: str,
    sec,
    cfg,
    students: list[StudentScore],
    max_point: float = 10.0,
    from_clo_scores: bool = False,
) -> None:
    n = len(students)
    _unmerge_rows(ws, 9, 61)
    ws["A3"] = sec.department.upper()
    ws["A9"] = f"{clo_key}:"
    ws["D9"] = clo_desc
    ws["D10"] = "70% người học đạt 60% điểm của câu hỏi đáp ứng chuẩn đầu ra"
    ws["D11"] = sec.academic_year
    ws["F11"] = sec.semester
    ws["D12"] = cfg.name
    ws["F12"] = cfg.code
    ws["E14"] = assessment_label
    ws["E15"] = weight_pct_label
    ws["D16"] = criteria_label
    ws["D17"] = max_point
    ws["E17"] = 10

    # Template single sheet has 31 student rows (18..48)
    _ensure_capacity(ws, 18, n, 31)
    for idx, st in enumerate(students):
        r = 18 + idx
        eff = _effective_values(st)
        if from_clo_scores:
            crit_val = st.clo_scores.get(score_key)
            exam_val = eff["CK"]
        else:
            crit_val = st.raw_scores.get(score_key)
            exam_val = crit_val
        ws.cell(r, 1, idx + 1)
        ws.cell(r, 2, st.last_name)
        ws.cell(r, 3, st.first_name)
        ws.cell(r, 4, crit_val)
        ws.cell(r, 5, exam_val)

    base = 18 + n
    last_r = 18 + n - 1
    ws.cell(base + 3, 5, n)  # Tổng số SV lấy mẫu
    ws.cell(base + 4, 5, 0.6)
    ws.cell(base + 5, 5, f"=E{base+4}*D17")
    ws.cell(base + 6, 5, f'=COUNTIF(D18:D{last_r},">="&E{base+5})' if n > 0 else 0)
    ws.cell(base + 7, 5, f'=IFERROR(E{base+6}/E{base+3},"")')
    ws.cell(base + 8, 5, f'=IF(E{base+7}>=0.7,"Đạt","Không đạt")')
    ws.cell(base + 18, 6, sec.lecturer_name)


def _populate_dual_clo_sheet(
    ws,
    clo_key: str,
    clo_desc: str,
    left_label: str,
    left_weight_label: str,
    left_key: str,
    right_label: str,
    right_weight_label: str,
    right_criteria_header: str,
    right_clo_key: str,
    right_max_point: float,
    sec,
    cfg,
    students: list[StudentScore],
) -> None:
    n = len(students)
    _unmerge_rows(ws, 9, 65)
    ws["A3"] = sec.department.upper()
    ws["A9"] = clo_key
    ws["E9"] = clo_desc
    ws["E10"] = "70% người học đạt 60% điểm của câu hỏi đáp ứng chuẩn đầu ra"
    ws["F14"] = left_label
    ws["N14"] = right_label
    ws["F15"] = left_weight_label
    ws["N15"] = right_weight_label
    ws["M16"] = right_criteria_header
    ws["E18"] = 10
    ws["F18"] = 10
    ws["M18"] = right_max_point
    ws["N18"] = 10

    # Template dual sheet has 31 student rows (19..49)
    _ensure_capacity(ws, 19, n, 31)
    for idx, st in enumerate(students):
        r = 19 + idx
        eff = _effective_values(st)
        left_val = st.raw_scores.get(left_key)
        right_clo_val = st.clo_scores.get(right_clo_key)
        right_total_val = eff["CK"]

        ws.cell(r, 1, idx + 1)
        c1 = ws.cell(r, 2, str(st.student_id))
        c1.number_format = "@"
        ws.cell(r, 3, st.last_name)
        ws.cell(r, 4, st.first_name)
        ws.cell(r, 5, left_val)
        ws.cell(r, 6, left_val)

        ws.cell(r, 9, idx + 1)
        c2 = ws.cell(r, 10, str(st.student_id))
        c2.number_format = "@"
        ws.cell(r, 11, st.last_name)
        ws.cell(r, 12, st.first_name)
        ws.cell(r, 13, right_clo_val)
        ws.cell(r, 14, right_total_val)

    base = 19 + n
    last_r = 19 + n - 1
    # Clean external-link formulas in summary rows and set clean formulas
    ws.cell(base + 3, 6, n)
    ws.cell(base + 3, 14, n)
    ws.cell(base + 4, 6, 0.6)
    ws.cell(base + 4, 14, 0.6)
    ws.cell(base + 5, 1, "Tiêu chuẩn CLO: 70% SV ≥")
    ws.cell(base + 5, 6, f"=F{base+4}*E18")
    ws.cell(base + 5, 14, f"=N{base+4}*M18")
    ws.cell(base + 6, 6, f'=COUNTIF(E19:E{last_r},">="&F{base+5})' if n > 0 else 0)
    ws.cell(base + 6, 14, f'=COUNTIF(M19:M{last_r},">="&N{base+5})' if n > 0 else 0)
    ws.cell(base + 7, 6, f'=IFERROR(F{base+6}/F{base+3},"")')
    ws.cell(base + 7, 14, f'=IFERROR(N{base+6}/N{base+3},"")')
    ws.cell(base + 8, 6, f'=IF(F{base+7}>=0.7,"Đạt","Không đạt")')
    ws.cell(base + 8, 14, f'=IF(N{base+7}>=0.7,"Đạt","Không đạt")')

    ws.cell(base + 12, 6, f"=F{base+3}+N{base+3}")
    ws.cell(base + 13, 6, f"=F{base+6}+N{base+6}")
    ws.cell(base + 14, 6, f'=IFERROR(F{base+13}/F{base+12},"")')
    ws.cell(base + 15, 6, f'=IF(F{base+14}>=0.7,"Đạt","Không đạt")')


def export_bm06(batch: ImportBatch) -> bytes:
    """Generate BM06 (Đánh giá từng CLO: CLO1..CLO4) for CMP6086."""
    tpl = Path(settings.EXCEL_TEMPLATES_DIR) / "2024_BM06_QT06_DBCL_Danh gia CDR HP.xlsx"
    wb = openpyxl.load_workbook(tpl)
    _strip_external_links(wb)

    sec = batch.class_section
    cfg = sec.course_config
    clos = cfg.clo_definitions or {}
    students = list(batch.students.all().prefetch_related("decisions"))

    # Arrange sheets for 4 CLOs depending on course structure
    if cfg.code == "CMP1048":
        # CMP1048: CLO1=single, CLO2=dual, CLO3=single, CLO4=single
        ws_clo4 = wb.copy_worksheet(wb["CLO1"])
        ws_clo4.title = "CLO4"
        wb._sheets = [wb["CLO1"], wb["CLO2"], wb["CLO3"], ws_clo4]
    else:
        # CMP6086: CLO1=single, CLO2=dual, CLO3=dual, CLO4=single
        ws_clo3_dual = wb.copy_worksheet(wb["CLO2"])
        ws_clo3_dual.title = "CLO3_TMP"
        wb["CLO3"].title = "CLO4"
        ws_clo3_dual.title = "CLO3"
        wb._sheets = [wb["CLO1"], wb["CLO2"], wb["CLO3"], wb["CLO4"]]

    if cfg.code == "CMP1048":
        _populate_single_clo_sheet(
            wb["CLO1"],
            "CLO1",
            clos.get("CLO1", {}).get("description", ""),
            "CW – Bài tập về nhà",
            "Tỉ trọng: 15%",
            "Điểm tiêu chí ứng với CLO (Bài tập về nhà)",
            "CW",
            sec,
            cfg,
            students,
        )
        _populate_dual_clo_sheet(
            wb["CLO2"],
            "CLO2",
            clos.get("CLO2", {}).get("description", ""),
            "EXAM – Kiểm tra tại lớp",
            "Tỉ trọng: 20%",
            "EXAM",
            "PRE – Báo cáo và vấn đáp đề tài",
            "Tỉ trọng: 50% (CLO2: 30%)",
            "Điểm tiêu chí ứng với CLO (Nội dung×0,4 + Trả lời câu hỏi×0,2)",
            "PRE_CLO2",
            6.0,
            sec,
            cfg,
            students,
        )
        _populate_single_clo_sheet(
            wb["CLO3"],
            "CLO3",
            clos.get("CLO3", {}).get("description", ""),
            "PRE – Báo cáo và vấn đáp đề tài",
            "Tỉ trọng: 50% (CLO3: 15%)",
            "Điểm tiêu chí ứng với CLO (Kỹ năng TB×0,1 + Làm việc nhóm×0,2)",
            "PRE_CLO3",
            sec,
            cfg,
            students,
            max_point=3.0,
            from_clo_scores=True,
        )
        _populate_single_clo_sheet(
            wb["CLO4"],
            "CLO4",
            clos.get("CLO4", {}).get("description", ""),
            "PRE – Báo cáo và vấn đáp đề tài",
            "Tỉ trọng: 50% (CLO4: 5%)",
            "Điểm tiêu chí ứng với CLO (Nội dung×0,1)",
            "PRE_CLO4",
            sec,
            cfg,
            students,
            max_point=1.0,
            from_clo_scores=True,
        )
    else:
        _populate_single_clo_sheet(
            wb["CLO1"],
            "CLO1",
            clos.get("CLO1", {}).get("description", ""),
            "CW1 – Bài tập cá nhân",
            "Tỉ trọng: 10%",
            "Điểm tiêu chí ứng với CLO (Bài tập cá nhân)",
            "CW1",
            sec,
            cfg,
            students,
        )
        _populate_dual_clo_sheet(
            wb["CLO2"],
            "CLO2",
            clos.get("CLO2", {}).get("description", ""),
            "CW2 – Bài tập nhóm",
            "Tỉ trọng: 10%",
            "CW2",
            "PRE – Báo cáo và vấn đáp đề tài",
            "Tỉ trọng: 50% (CLO2: 30%)",
            "Điểm tiêu chí ứng với CLO (Nội dung×0,3 + Ứng dụng AI×0,3)",
            "PRE_CLO2",
            6.0,
            sec,
            cfg,
            students,
        )
        _populate_dual_clo_sheet(
            wb["CLO3"],
            "CLO3",
            clos.get("CLO3", {}).get("description", ""),
            "EXAM – Bài thu hoạch kiến tập",
            "Tỉ trọng: 10%",
            "EXAM",
            "PRE – Báo cáo và vấn đáp đề tài",
            "Tỉ trọng: 50% (CLO3: 20%)",
            "Điểm tiêu chí ứng với CLO (Nghề nghiệp, kiến tập×0,2 + Vấn đáp×0,2)",
            "PRE_CLO3",
            4.0,
            sec,
            cfg,
            students,
        )
        _populate_single_clo_sheet(
            wb["CLO4"],
            "CLO4",
            clos.get("CLO4", {}).get("description", ""),
            "AT – Chuyên cần",
            "Tỉ trọng: 20%",
            "Điểm tiêu chí ứng với CLO (Chuyên cần)",
            "AT",
            sec,
            cfg,
            students,
        )

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def export_all_zip(batch: ImportBatch) -> bytes:
    """Package all 4 QT06 workbooks into a single ZIP file."""
    code = batch.class_section.course_config.code
    cls = batch.class_section.class_code
    files = {
        f"2024_BM02b_QT06_DBCL_KH danh gia CDR CTDT_{code}_{cls}.xlsx": export_bm02b(batch),
        f"2024_BM04_QT06_DBCL_Tong hop KTDG dap ung CDR HP_{code}_{cls}.xlsx": export_bm04(batch),
        f"2024_BM05a,b_QT06_DBCL_Tong hop du lieu diem cac bai KTDG HP_{code}_{cls}.xlsx": export_bm05ab(batch),
        f"2024_BM06_QT06_DBCL_Danh gia CDR HP_{code}_{cls}.xlsx": export_bm06(batch),
    }
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for fname, content in files.items():
            zf.writestr(fname, content)
    return buf.getvalue()
