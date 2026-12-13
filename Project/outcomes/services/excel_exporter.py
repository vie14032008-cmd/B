import io
import zipfile
from pathlib import Path
from typing import Any
import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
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


def export_tinh_clo(batch: ImportBatch) -> bytes:
    """Generate <CODE>_Tinh diem CLO (Bang 1, Bang 2, Tong hop).xlsx with Bang1_QT, Bang2_CK, and TongHop_CLO using live Excel formulas."""
    sec = batch.class_section
    cfg = sec.course_config
    code = cfg.code
    clos = cfg.clo_definitions or {}
    students = list(batch.students.all().prefetch_related("decisions"))
    n = len(students)

    wb = openpyxl.Workbook()
    ws1 = wb.active
    ws1.title = "Bang1_QT"
    ws2 = wb.create_sheet("Bang2_CK")
    ws_th = wb.create_sheet("TongHop_CLO")

    thin = Side(style="thin", color="CCCCCC")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    hdr_fill = PatternFill("solid", fgColor="D9E2F3")
    title_font = Font(name="Arial", size=13, bold=True)
    sub_font = Font(name="Arial", size=10, italic=True)
    hdr_font = Font(name="Arial", size=10, bold=True)
    body_font = Font(name="Arial", size=10)
    hdr_align = Alignment(horizontal="center", vertical="center", wrap_text=True)

    subtitle = (
        f"Học phần: {cfg.name} ({code}) – Nhóm {sec.group_code} – Lớp {sec.class_code} "
        f"– HK{sec.semester} {sec.academic_year} – GV: {sec.lecturer_name}"
    )

    def _init_sheet_header(ws, title: str, headers: list[str]) -> None:
        ws["A1"] = title
        ws["A1"].font = title_font
        ws["A2"] = subtitle
        ws["A2"].font = sub_font
        for col_idx, text in enumerate(headers, start=1):
            c = ws.cell(4, col_idx, text)
            c.font = hdr_font
            c.fill = hdr_fill
            c.alignment = hdr_align
            c.border = border
        ws.row_dimensions[4].height = 36

    def _style_data_row(ws, row_idx: int, col_count: int, sid_col: int = 2) -> None:
        for c_idx in range(1, col_count + 1):
            cell = ws.cell(row_idx, c_idx)
            cell.font = body_font
            cell.border = border
            if c_idx == sid_col:
                cell.number_format = "@"

    def _val_or_zero(val: Any) -> float:
        return float(val) if val is not None else 0.0

    # ------------------------------------------------------------------
    # Populate Bang1_QT, Bang2_CK, and TongHop_CLO per course layout
    # ------------------------------------------------------------------
    if code == "CMP1048":
        h1 = [
            "STT", "MSSV", "Họ và tên",
            "AT (15%)", "CW (15%)\nCLO1", "EXAM (20%)\nCLO2",
            "Điểm quá trình", "CLO1\n= CW × 0,15", "CLO2 (QT)\n= EXAM × 0,2",
        ]
        _init_sheet_header(ws1, "BẢNG 1 – ĐIỂM CLO TỪ ĐIỂM QUÁ TRÌNH", h1)
        for idx, st in enumerate(students):
            r = 5 + idx
            raw = st.raw_scores
            ws1.cell(r, 1, idx + 1)
            ws1.cell(r, 2, str(st.student_id))
            ws1.cell(r, 3, st.full_name)
            ws1.cell(r, 4, _val_or_zero(raw.get("AT")))
            ws1.cell(r, 5, _val_or_zero(raw.get("CW")))
            ws1.cell(r, 6, _val_or_zero(raw.get("EXAM")))
            ws1.cell(r, 7, f"=MROUND(2*(D{r}*0.15+E{r}*0.15+F{r}*0.2),0.5)")
            ws1.cell(r, 8, f"=E{r}*0.15")
            ws1.cell(r, 9, f"=F{r}*0.2")
            _style_data_row(ws1, r, len(h1))

        h2 = [
            "STT", "MSSV", "Họ và tên",
            "Nội dung (50%)\nCLO2 + CLO4", "Kỹ năng TB (10%)\nCLO3",
            "Trả lời câu hỏi (20%)\nCLO2", "Làm việc nhóm (20%)\nCLO3",
            "Tổng (điểm CK)", "CLO2 (CK)\n= ND×0,2 + TL×0,1",
            "CLO3\n= KN×0,05 + NH×0,1", "CLO4\n= ND×0,05",
        ]
        _init_sheet_header(ws2, "BẢNG 2 – ĐIỂM CLO TỪ ĐIỂM CUỐI KỲ", h2)
        for idx, st in enumerate(students):
            r = 5 + idx
            raw = st.raw_scores
            ws2.cell(r, 1, idx + 1)
            ws2.cell(r, 2, str(st.student_id))
            ws2.cell(r, 3, st.full_name)
            ws2.cell(r, 4, _val_or_zero(raw.get("PRE_TC1")))
            ws2.cell(r, 5, _val_or_zero(raw.get("PRE_TC2")))
            ws2.cell(r, 6, _val_or_zero(raw.get("PRE_TC3")))
            ws2.cell(r, 7, _val_or_zero(raw.get("PRE_TC4")))
            ws2.cell(r, 8, f"=MROUND(2*(D{r}*0.25+E{r}*0.05+F{r}*0.1+G{r}*0.1),0.5)")
            ws2.cell(r, 9, f"=D{r}*0.2+F{r}*0.1")
            ws2.cell(r, 10, f"=E{r}*0.05+G{r}*0.1")
            ws2.cell(r, 11, f"=D{r}*0.05")
            _style_data_row(ws2, r, len(h2))

        h3 = [
            "STT", "MSSV", "Họ và tên",
            "CLO1\n15%\n(1)", "CLO2\n50%\n(2)", "CLO3\n15%\n(3)", "CLO4\n5%\n(4)",
            "Tổng\n(5)=(1)+(2)+(3)+(4)", "Chuyên cần × 0,15\n(6)",
            "Kiểm tra: (5)+(6)\n(chưa làm tròn)", "Điểm HP\n= ROUND((QT+CK)/2, 1)", "Lệch",
        ]
        _init_sheet_header(ws_th, "TỔNG HỢP ĐIỂM CLO TỪ BẢNG 1 VÀ BẢNG 2", h3)
        for idx, st in enumerate(students):
            r = 5 + idx
            ws_th.cell(r, 1, idx + 1)
            ws_th.cell(r, 2, str(st.student_id))
            ws_th.cell(r, 3, st.full_name)
            ws_th.cell(r, 4, f"=Bang1_QT!H{r}")
            ws_th.cell(r, 5, f"=Bang1_QT!I{r}+Bang2_CK!I{r}")
            ws_th.cell(r, 6, f"=Bang2_CK!J{r}")
            ws_th.cell(r, 7, f"=Bang2_CK!K{r}")
            ws_th.cell(r, 8, f"=D{r}+E{r}+F{r}+G{r}")
            ws_th.cell(r, 9, f"=Bang1_QT!D{r}*0.15")
            ws_th.cell(r, 10, f"=H{r}+I{r}")
            ws_th.cell(r, 11, f"=ROUND((Bang1_QT!G{r}+Bang2_CK!H{r})/2,1)")
            ws_th.cell(r, 12, f"=J{r}-K{r}")
            _style_data_row(ws_th, r, len(h3))
        clo_cols_th = [("CLO1", "D", 1.5), ("CLO2", "E", 5.0), ("CLO3", "F", 1.5), ("CLO4", "G", 0.5)]

    elif code == "COS120":
        h1 = [
            "STT", "MSSV", "Họ và", "Tên",
            "AT - Chuyên cần (20%)\nCLO4", "HW - Bài tập về nhà (15%)\nCLO1,2,3",
            "GK - Kiểm tra giữa kỳ (15%)\nCLO1,3", "Điểm quá trình",
            "CLO1 (QT)", "CLO2 (QT)", "CLO3 (QT)", "CLO4 (QT)",
        ]
        _init_sheet_header(ws1, "BẢNG 1 – ĐIỂM CLO TỪ ĐIỂM QUÁ TRÌNH", h1)
        for idx, st in enumerate(students):
            r = 5 + idx
            raw = st.raw_scores
            ws1.cell(r, 1, idx + 1)
            ws1.cell(r, 2, str(st.student_id))
            ws1.cell(r, 3, st.last_name)
            ws1.cell(r, 4, st.first_name)
            ws1.cell(r, 5, _val_or_zero(raw.get("AT")))
            ws1.cell(r, 6, _val_or_zero(raw.get("HW")))
            ws1.cell(r, 7, _val_or_zero(raw.get("GK")))
            ws1.cell(r, 8, f"=MROUND(E{r}*0.4+F{r}*0.3+G{r}*0.3,0.5)")
            ws1.cell(r, 9, f"=F{r}*0.05+G{r}*0.1")
            ws1.cell(r, 10, f"=F{r}*0.05")
            ws1.cell(r, 11, f"=F{r}*0.05+G{r}*0.05")
            ws1.cell(r, 12, f"=E{r}*0.2")
            _style_data_row(ws1, r, len(h1))

        h2 = [
            "STT", "MSSV", "Họ và", "Tên",
            "Bài 1 (/2)\nCLO1,3", "Bài 2 (/3)\nCLO1,2", "Bài 3 (/2)\nCLO1,3", "Bài 4 (/3)\nCLO1,3",
            "Điểm CK\n(=SUM)", "CLO1 (CK)", "CLO2 (CK)", "CLO3 (CK)",
        ]
        _init_sheet_header(ws2, "BẢNG 2 – ĐIỂM CLO TỪ ĐIỂM CUỐI KỲ", h2)
        for idx, st in enumerate(students):
            r = 5 + idx
            raw = st.raw_scores
            ws2.cell(r, 1, idx + 1)
            ws2.cell(r, 2, str(st.student_id))
            ws2.cell(r, 3, st.last_name)
            ws2.cell(r, 4, st.first_name)
            ws2.cell(r, 5, _val_or_zero(raw.get("CK_B1")))
            ws2.cell(r, 6, _val_or_zero(raw.get("CK_B2")))
            ws2.cell(r, 7, _val_or_zero(raw.get("CK_B3")))
            ws2.cell(r, 8, _val_or_zero(raw.get("CK_B4")))
            ws2.cell(r, 9, f"=SUM(E{r}:H{r})")
            ws2.cell(r, 10, f"=E{r}*0.25+F{r}/3+G{r}*0.25+H{r}/6")
            ws2.cell(r, 11, f"=F{r}/6")
            ws2.cell(r, 12, f"=E{r}*0.25+G{r}*0.25+H{r}/3")
            _style_data_row(ws2, r, len(h2))

        h3 = [
            "STT", "MSSV", "Họ và", "Tên",
            "CLO1\n40%\n(1)", "CLO2\n10%\n(2)", "CLO3\n30%\n(3)", "CLO4\n20%\n(4)",
            "Tổng\n(5)=(1)+(2)+(3)+(4)", "Kiểm tra\n(chưa làm tròn)",
            "Điểm HP\n= ROUND((QT+CK)/2, 1)", "Lệch",
        ]
        _init_sheet_header(ws_th, "TỔNG HỢP ĐIỂM CLO TỪ BẢNG 1 VÀ BẢNG 2", h3)
        for idx, st in enumerate(students):
            r = 5 + idx
            ws_th.cell(r, 1, idx + 1)
            ws_th.cell(r, 2, str(st.student_id))
            ws_th.cell(r, 3, st.last_name)
            ws_th.cell(r, 4, st.first_name)
            ws_th.cell(r, 5, f"=Bang1_QT!I{r}+Bang2_CK!J{r}")
            ws_th.cell(r, 6, f"=Bang1_QT!J{r}+Bang2_CK!K{r}")
            ws_th.cell(r, 7, f"=Bang1_QT!K{r}+Bang2_CK!L{r}")
            ws_th.cell(r, 8, f"=Bang1_QT!L{r}")
            ws_th.cell(r, 9, f"=E{r}+F{r}+G{r}+H{r}")
            ws_th.cell(r, 10, f"=I{r}")
            ws_th.cell(r, 11, f"=ROUND((Bang1_QT!H{r}+Bang2_CK!I{r})/2,1)")
            ws_th.cell(r, 12, f"=J{r}-K{r}")
            _style_data_row(ws_th, r, len(h3))
        clo_cols_th = [("CLO1", "E", 4.0), ("CLO2", "F", 1.0), ("CLO3", "G", 3.0), ("CLO4", "H", 2.0)]

    elif code == "COS321":
        h1 = [
            "STT", "MSSV", "Họ và", "Tên",
            "AT - Chuyên cần (30%)\nCLO3",
            "Buổi 1 (10%)\nCLO1", "Buổi 2 (10%)\nCLO1", "Buổi 3 (15%)\nCLO1",
            "Buổi 4 (10%)\nCLO2", "Buổi 5 (15%)\nCLO2", "Buổi 6 (10%)\nCLO2",
            "Điểm quá trình", "CLO1\n(35%)", "CLO2\n(35%)", "CLO3\n(30%)",
        ]
        _init_sheet_header(ws1, "BẢNG 1 – ĐIỂM CLO TỪ ĐIỂM QUÁ TRÌNH (100% QT)", h1)
        for idx, st in enumerate(students):
            r = 5 + idx
            raw = st.raw_scores
            ws1.cell(r, 1, idx + 1)
            ws1.cell(r, 2, str(st.student_id))
            ws1.cell(r, 3, st.last_name)
            ws1.cell(r, 4, st.first_name)
            ws1.cell(r, 5, _val_or_zero(raw.get("AT")))
            ws1.cell(r, 6, _val_or_zero(raw.get("B1")))
            ws1.cell(r, 7, _val_or_zero(raw.get("B2")))
            ws1.cell(r, 8, _val_or_zero(raw.get("B3")))
            ws1.cell(r, 9, _val_or_zero(raw.get("B4")))
            ws1.cell(r, 10, _val_or_zero(raw.get("B5")))
            ws1.cell(r, 11, _val_or_zero(raw.get("B6")))
            ws1.cell(r, 12, f"=MROUND(E{r}*0.3+F{r}*0.1+G{r}*0.1+H{r}*0.15+I{r}*0.1+J{r}*0.15+K{r}*0.1,0.5)")
            ws1.cell(r, 13, f"=F{r}*0.1+G{r}*0.1+H{r}*0.15")
            ws1.cell(r, 14, f"=I{r}*0.1+J{r}*0.15+K{r}*0.1")
            ws1.cell(r, 15, f"=E{r}*0.3")
            _style_data_row(ws1, r, len(h1))

        h2 = ["STT", "MSSV", "Họ và", "Tên", "Ghi chú"]
        _init_sheet_header(ws2, "BẢNG 2 – HỌC PHẦN THỰC HÀNH 100% QUÁ TRÌNH (KHÔNG THI CUỐI KỲ)", h2)
        for idx, st in enumerate(students):
            r = 5 + idx
            ws2.cell(r, 1, idx + 1)
            ws2.cell(r, 2, str(st.student_id))
            ws2.cell(r, 3, st.last_name)
            ws2.cell(r, 4, st.first_name)
            ws2.cell(r, 5, "Không thi CK (100% QT)")
            _style_data_row(ws2, r, len(h2))

        h3 = [
            "STT", "MSSV", "Họ và", "Tên",
            "CLO1\n35%\n(1)", "CLO2\n35%\n(2)", "CLO3\n30%\n(3)",
            "Tổng\n(4)=(1)+(2)+(3)", "Kiểm tra\n(chưa làm tròn)",
            "Điểm HP\n= MROUND(QT, 0.5)", "Lệch",
        ]
        _init_sheet_header(ws_th, "TỔNG HỢP ĐIỂM CLO (COS321 – 3 CLO)", h3)
        for idx, st in enumerate(students):
            r = 5 + idx
            ws_th.cell(r, 1, idx + 1)
            ws_th.cell(r, 2, str(st.student_id))
            ws_th.cell(r, 3, st.last_name)
            ws_th.cell(r, 4, st.first_name)
            ws_th.cell(r, 5, f"=Bang1_QT!M{r}")
            ws_th.cell(r, 6, f"=Bang1_QT!N{r}")
            ws_th.cell(r, 7, f"=Bang1_QT!O{r}")
            ws_th.cell(r, 8, f"=E{r}+F{r}+G{r}")
            ws_th.cell(r, 9, f"=H{r}")
            ws_th.cell(r, 10, f"=Bang1_QT!L{r}")
            ws_th.cell(r, 11, f"=I{r}-J{r}")
            _style_data_row(ws_th, r, len(h3))
        clo_cols_th = [("CLO1", "E", 3.5), ("CLO2", "F", 3.5), ("CLO3", "G", 3.0)]

    else:
        # CMP6086 default
        h1 = [
            "STT", "MSSV", "Họ và", "Tên",
            "AT- Chuyên cần (20%) CLO4", "CW1- Bài tập cá nhân (10%)\nCLO1",
            "CW2- Bài tập nhóm (10%)\nCLO2", "EXAM- Bài thu hoạch kiến tập (10%) CLO3",
            "Điểm quá trình", "CLO1\n= CW1 × 0,1", "CLO2\n= CW2 × 0,1",
            "CLO3\n= EXAM × 0,1", "CLO4\n= AT × 0,2",
        ]
        _init_sheet_header(ws1, "BẢNG 1 – ĐIỂM CLO TỪ ĐIỂM QUÁ TRÌNH", h1)
        for idx, st in enumerate(students):
            r = 5 + idx
            raw = st.raw_scores
            ws1.cell(r, 1, idx + 1)
            ws1.cell(r, 2, str(st.student_id))
            ws1.cell(r, 3, st.last_name)
            ws1.cell(r, 4, st.first_name)
            ws1.cell(r, 5, _val_or_zero(raw.get("AT")))
            ws1.cell(r, 6, _val_or_zero(raw.get("CW1")))
            ws1.cell(r, 7, _val_or_zero(raw.get("CW2")))
            ws1.cell(r, 8, _val_or_zero(raw.get("EXAM")))
            ws1.cell(r, 9, f"=MROUND(2*(E{r}*0.2+F{r}*0.1+G{r}*0.1+H{r}*0.1),0.5)")
            ws1.cell(r, 10, f"=F{r}*0.1")
            ws1.cell(r, 11, f"=G{r}*0.1")
            ws1.cell(r, 12, f"=H{r}*0.1")
            ws1.cell(r, 13, f"=E{r}*0.2")
            _style_data_row(ws1, r, len(h1))

        h2 = [
            "STT", "MSSV", "Họ và", "Tên",
            "TC1 Nội dung báo cáo và trình bày (15%) - CLO2",
            "TC2 Ứng dụng AI và kỹ năng học tập (15%) - CLO2",
            "TC3 Phản ánh nghề nghiệp và kiến tập (10%) CLO3",
            "TC4 Vấn đáp (10%) CLO3",
            "Điểm CK",
            "CLO2\n= TC1 × 0,15 + TC2 × 0,15",
            "CLO3\n= TC3 × 0,1 + TC4 × 0,1",
        ]
        _init_sheet_header(ws2, "BẢNG 2 – ĐIỂM CLO TỪ ĐIỂM CUỐI KỲ", h2)
        for idx, st in enumerate(students):
            r = 5 + idx
            raw = st.raw_scores
            ws2.cell(r, 1, idx + 1)
            ws2.cell(r, 2, str(st.student_id))
            ws2.cell(r, 3, st.last_name)
            ws2.cell(r, 4, st.first_name)
            ws2.cell(r, 5, _val_or_zero(raw.get("PRE_TC1")))
            ws2.cell(r, 6, _val_or_zero(raw.get("PRE_TC2")))
            ws2.cell(r, 7, _val_or_zero(raw.get("PRE_TC3")))
            ws2.cell(r, 8, _val_or_zero(raw.get("PRE_TC4")))
            ws2.cell(r, 9, f"=MROUND(2*(E{r}*0.15+F{r}*0.15+G{r}*0.1+H{r}*0.1),0.5)")
            ws2.cell(r, 10, f"=E{r}*0.15+F{r}*0.15")
            ws2.cell(r, 11, f"=G{r}*0.1+H{r}*0.1")
            _style_data_row(ws2, r, len(h2))

        h3 = [
            "STT", "MSSV", "Họ và", "Tên",
            "CLO1\n10%\n(1)", "CLO2\n40%\n(2)", "CLO3\n30%\n(3)", "CLO4\n20%\n(4)",
            "Tổng\n(5)=(1)+(2)+(3)+(4)", "Kiểm tra\n(chưa làm tròn)",
            "Điểm HP\n= MROUND((QT+CK)/2; 0.5)", "Lệch",
        ]
        _init_sheet_header(ws_th, "TỔNG HỢP ĐIỂM CLO TỪ BẢNG 1 VÀ BẢNG 2", h3)
        for idx, st in enumerate(students):
            r = 5 + idx
            ws_th.cell(r, 1, idx + 1)
            ws_th.cell(r, 2, str(st.student_id))
            ws_th.cell(r, 3, st.last_name)
            ws_th.cell(r, 4, st.first_name)
            ws_th.cell(r, 5, f"=Bang1_QT!J{r}")
            ws_th.cell(r, 6, f"=Bang1_QT!K{r}+Bang2_CK!J{r}")
            ws_th.cell(r, 7, f"=Bang1_QT!L{r}+Bang2_CK!K{r}")
            ws_th.cell(r, 8, f"=Bang1_QT!M{r}")
            ws_th.cell(r, 9, f"=E{r}+F{r}+G{r}+H{r}")
            ws_th.cell(r, 10, f"=I{r}")
            ws_th.cell(r, 11, f"=MROUND((Bang1_QT!I{r}+Bang2_CK!I{r})/2,0.5)")
            ws_th.cell(r, 12, f"=J{r}-K{r}")
            _style_data_row(ws_th, r, len(h3))
        clo_cols_th = [("CLO1", "E", 1.0), ("CLO2", "F", 4.0), ("CLO3", "G", 3.0), ("CLO4", "H", 2.0)]

    # Summary block on TongHop_CLO with live formulas
    sum_base = 5 + n + 1
    last_r = 5 + n - 1
    ws_th.cell(sum_base, 3, "Tổng số SV lấy mẫu:").font = hdr_font
    ws_th.cell(sum_base + 1, 3, "Điểm tối đa CLO:").font = hdr_font
    ws_th.cell(sum_base + 2, 3, "Ngưỡng đạt cá nhân (60%):").font = hdr_font
    ws_th.cell(sum_base + 3, 3, "Số SV đạt CLO:").font = hdr_font
    ws_th.cell(sum_base + 4, 3, "Tỉ lệ SV đạt CLO:").font = hdr_font
    ws_th.cell(sum_base + 5, 3, "Kết luận (≥70%):").font = hdr_font

    for clo_key, col_let, max_pt in clo_cols_th:
        c_idx = openpyxl.utils.column_index_from_string(col_let)
        ws_th.cell(sum_base, c_idx, n)
        ws_th.cell(sum_base + 1, c_idx, max_pt)
        ws_th.cell(sum_base + 2, c_idx, f"={col_let}{sum_base+1}*0.6")
        ws_th.cell(sum_base + 3, c_idx, f'=COUNTIF({col_let}5:{col_let}{last_r},">="&{col_let}{sum_base+2})' if n > 0 else 0)
        rate_cell = ws_th.cell(sum_base + 4, c_idx, f'=IFERROR({col_let}{sum_base+3}/{col_let}{sum_base},0)')
        rate_cell.number_format = "0.0%"
        ws_th.cell(sum_base + 5, c_idx, f'=IF({col_let}{sum_base+4}>=0.7,"Đạt","Không đạt")')

    for ws in (ws1, ws2, ws_th):
        ws.column_dimensions["A"].width = 6
        ws.column_dimensions["B"].width = 15
        ws.column_dimensions["C"].width = 22
        ws.column_dimensions["D"].width = 14
        for c_idx in range(5, ws.max_column + 1):
            ws.column_dimensions[openpyxl.utils.get_column_letter(c_idx)].width = 16

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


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
    # Template has rows 13..16 (4 rows); unmerge from 13 to max_row so rows below shift safely
    _unmerge_rows(ws, 13, ws.max_row)
    _ensure_capacity(ws, 13, len(mappings), 4)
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
    """Generate BM04 (Tổng hợp kiểm tra đánh giá đáp ứng CĐR HP) for CMP6086, CMP1048, COS120, or COS321."""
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

    _unmerge_rows(ws, 13, ws.max_row)
    for r in range(15, 20):
        for c in range(1, 17):
            ws.cell(r, c).value = None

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
        ws["O14"] = "CLO4"
        ws["P14"] = "Tỉ trọng\n(%)"
    elif cfg.code == "COS120":
        table1_rows = [
            (1, "AT", "Bài 1 – 8", "Chuyên cần, tích cực", 10, 0.20, "QT", {15: "x", 16: 1}),
            (2, "HW", "Bài 1 – 8", "Bài tập về nhà / trên lớp", 10, 0.15, "QT", {9: "x", 10: 0.3333, 11: "x", 12: 0.3333, 13: "x", 14: 0.3334}),
            (3, "GK", "Bài 1 – 5", "Kiểm tra giữa kỳ", 10, 0.15, "QT", {9: "x", 10: 0.6667, 13: "x", 14: 0.3333}),
            (4, "CK", "Bài 1 – 4", "Thi tự luận cuối kỳ (Bài 1: 2đ, Bài 2: 3đ, Bài 3: 2đ, Bài 4: 3đ)", 10, 0.50, "CK", {9: "x", 10: 0.5, 11: "x", 12: 0.1, 13: "x", 14: 0.4}),
        ]
        table2_rows = [
            ("CLO1", "HW", "QT", 0.05, "=F16", None, 0.5),
            (None, "GK", "QT", 0.10, "=F17", None, 1.0),
            (None, "CK", "CK", 0.25, "=F18", None, 2.5),
            ("CLO2", "HW", "QT", 0.05, "=F16", None, 0.5),
            (None, "CK", "CK", 0.05, "=F18", None, 0.5),
            ("CLO3", "HW", "QT", 0.05, "=F16", None, 0.5),
            (None, "GK", "QT", 0.05, "=F17", None, 0.5),
            (None, "CK", "CK", 0.20, "=F18", None, 2.0),
            ("CLO4", "AT", "QT", 0.20, "=F15", None, 2.0),
        ]
        ws["O14"] = "CLO4"
        ws["P14"] = "Tỉ trọng\n(%)"
    elif cfg.code == "COS321":
        table1_rows = [
            (1, "AT", "Buổi 1 – 6", "Chuyên cần, tích cực (6 buổi)", 10, 0.30, "QT", {13: "x", 14: 1.0}),
            (2, "TH1-3", "Buổi 1 – 3", "Bài thực hành 1 (10%), 2 (10%), 3 (15%)", 10, 0.35, "QT", {9: "x", 10: 1.0}),
            (3, "TH4-6", "Buổi 4 – 6", "Bài thực hành 4 (10%), 5 (15%), 6 (10%)", 10, 0.35, "QT", {11: "x", 12: 1.0}),
        ]
        table2_rows = [
            ("CLO1", "TH1-3", "QT", 0.35, "=F16", None, 3.5),
            ("CLO2", "TH4-6", "QT", 0.35, "=F17", None, 3.5),
            ("CLO3", "AT", "QT", 0.30, "=F15", None, 3.0),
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
    ws.cell(sum_end + 1, 7, f"=SUM(G15:G{sum_end})")

    # Table 2 starts at row 30 (template has rows 29..33)
    for r in range(29, 36):
        for c in range(1, 8):
            ws.cell(r, c).value = None
    _ensure_capacity(ws, 30, len(table2_rows), 4)
    for idx, (clo, tool, typ, ratio, max_ref, contrib_formula, fixed_max) in enumerate(table2_rows):
        r = 30 + idx
        ws.cell(r, 1, clo)
        ws.cell(r, 2, tool)
        ws.cell(r, 3, typ)
        ws.cell(r, 4, contrib_formula if cfg.code == "CMP1048" else ratio)
        ws.cell(r, 5, max_ref)
        ws.cell(r, 6, fixed_max if fixed_max is not None else f"=D{r}*E{r}")
        ws.cell(r, 7, "x")
    t2_sum_row = 30 + len(table2_rows)
    ws.cell(t2_sum_row, 4, f"=SUM(D30:D{t2_sum_row - 1})")

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def export_bm05ab(batch: ImportBatch) -> bytes:
    """Generate BM05a,b (Dữ liệu điểm học phần & Phân bố xếp loại) for all 4 courses."""
    tpl = Path(settings.EXCEL_TEMPLATES_DIR) / "2024_BM05a,b_QT06_DBCL_Tong hop du lieu diem cac bai KTDG HP.xlsx"
    wb = openpyxl.load_workbook(tpl)
    _strip_external_links(wb)

    sec = batch.class_section
    cfg = sec.course_config
    students = list(batch.students.all().prefetch_related("decisions"))
    n = len(students)
    clos = cfg.clo_definitions or {}

    # --- Sheet BM05a ---
    ws_a = wb["BM05a"]
    ws_a["A3"] = sec.department.upper()
    ws_a["A8"] = f"Học phần: {cfg.name}     Mã học phần: {cfg.code}     Nhóm: {sec.group_code}     Lớp: {sec.class_code}"
    ws_a["A9"] = f"Năm học: {sec.academic_year}     Học kỳ: {sec.semester}"
    ws_a["A10"] = f"Giảng viên: {sec.lecturer_name}"

    for idx, clo_key in enumerate(["CLO1", "CLO2", "CLO3", "CLO4"], start=12):
        if clo_key in clos:
            ws_a.cell(idx, 1, clo_key)
            ws_a.cell(idx, 2, clos[clo_key].get("description", ""))
        else:
            ws_a.cell(idx, 1).value = None
            ws_a.cell(idx, 2).value = None

    _unmerge_rows(ws_a, 20, ws_a.max_row)
    ws_a["N20"].value = None
    # Clear header block 24..28 (all columns 1..18) before populating
    for r in range(24, 29):
        for c in range(1, 18):
            ws_a.cell(r, c).value = None
    ws_a["A24"], ws_a["B24"], ws_a["C24"], ws_a["D24"] = "STT", "MSSV", "Họ và", "Tên"

    if cfg.code == "CMP1048":
        ws_a["E24"] = "AT"
        ws_a["F24"] = "CW"
        ws_a["G24"] = "EXAM"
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
            ws_a.cell(r, 7).value = None
            ws_a.cell(r, 8).value = None
            ws_a.cell(r, 9, raw.get("EXAM"))
            ws_a.cell(r, 10, raw.get("PRE_TC1"))
            ws_a.cell(r, 11, raw.get("PRE_TC2"))
            ws_a.cell(r, 12, raw.get("PRE_TC3"))
            ws_a.cell(r, 13, raw.get("PRE_TC4"))
            ws_a.cell(r, 14, eff["CK"])
            ws_a.cell(r, 15, eff["QT"])
            ws_a.cell(r, 16, eff["CK"])
            ws_a.cell(r, 17, eff["HP"])
        total_col_letter = "Q"

    elif cfg.code == "COS120":
        ws_a["E24"] = "AT"
        ws_a["F24"] = "HW"
        ws_a["G24"] = "GK"
        ws_a["H24"] = "CK (Bài 1–4)"
        ws_a["M24"] = "QT"
        ws_a["N24"] = "CK"
        ws_a["O24"] = "Tổng"

        ws_a["E25"] = 0.20
        ws_a["F25"] = 0.15
        ws_a["G25"] = 0.15
        ws_a["H25"] = 0.50
        ws_a["M25"] = "=E25+F25+G25"
        ws_a["N25"] = "=H25"
        ws_a["O25"] = "=M25+N25"

        ws_a["E26"] = "Chuyên cần (/10)"
        ws_a["F26"] = "Bài tập về nhà (/10)"
        ws_a["G26"] = "Kiểm tra GK (/10)"
        ws_a["H26"] = "Bài 1 (/2)"
        ws_a["I26"] = "Bài 2 (/3)"
        ws_a["J26"] = "Bài 3 (/2)"
        ws_a["K26"] = "Bài 4 (/3)"
        ws_a["L26"] = "Tổng CK (/10)"
        ws_a["M26"] = "(/10)"
        ws_a["N26"] = "(/10)"
        ws_a["O26"] = "(/10)"

        ws_a["E28"] = "CLO4"
        ws_a["F28"] = "CLO1,2,3"
        ws_a["G28"] = "CLO1,3"
        ws_a["H28"] = "CLO1,3"
        ws_a["I28"] = "CLO1,2"
        ws_a["J28"] = "CLO1,3"
        ws_a["K28"] = "CLO1,3"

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
            ws_a.cell(r, 6, raw.get("HW"))
            ws_a.cell(r, 7, raw.get("GK"))
            ws_a.cell(r, 8, raw.get("CK_B1"))
            ws_a.cell(r, 9, raw.get("CK_B2"))
            ws_a.cell(r, 10, raw.get("CK_B3"))
            ws_a.cell(r, 11, raw.get("CK_B4"))
            ws_a.cell(r, 12, eff["CK"])
            ws_a.cell(r, 13, eff["QT"])
            ws_a.cell(r, 14, eff["CK"])
            ws_a.cell(r, 15, eff["HP"])
            ws_a.cell(r, 16).value = None
            ws_a.cell(r, 17).value = None
        total_col_letter = "O"

    elif cfg.code == "COS321":
        ws_a["E24"] = "AT"
        ws_a["F24"] = "TH1"
        ws_a["G24"] = "TH2"
        ws_a["H24"] = "TH3"
        ws_a["I24"] = "TH4"
        ws_a["J24"] = "TH5"
        ws_a["K24"] = "TH6"
        ws_a["L24"] = "QT"
        ws_a["M24"] = "CK"
        ws_a["N24"] = "Tổng"

        ws_a["E25"] = 0.30
        ws_a["F25"] = 0.10
        ws_a["G25"] = 0.10
        ws_a["H25"] = 0.15
        ws_a["I25"] = 0.10
        ws_a["J25"] = 0.15
        ws_a["K25"] = 0.10
        ws_a["L25"] = "=SUM(E25:K25)"
        ws_a["M25"] = 0
        ws_a["N25"] = "=L25+M25"

        ws_a["E26"] = "Chuyên cần (/10)"
        ws_a["F26"] = "Buổi 1 (/10)"
        ws_a["G26"] = "Buổi 2 (/10)"
        ws_a["H26"] = "Buổi 3 (/10)"
        ws_a["I26"] = "Buổi 4 (/10)"
        ws_a["J26"] = "Buổi 5 (/10)"
        ws_a["K26"] = "Buổi 6 (/10)"
        ws_a["L26"] = "(/10)"
        ws_a["M26"] = "Không thi CK"
        ws_a["N26"] = "(/10)"

        ws_a["E28"] = "CLO3"
        ws_a["F28"] = "CLO1"
        ws_a["G28"] = "CLO1"
        ws_a["H28"] = "CLO1"
        ws_a["I28"] = "CLO2"
        ws_a["J28"] = "CLO2"
        ws_a["K28"] = "CLO2"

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
            ws_a.cell(r, 6, raw.get("B1"))
            ws_a.cell(r, 7, raw.get("B2"))
            ws_a.cell(r, 8, raw.get("B3"))
            ws_a.cell(r, 9, raw.get("B4"))
            ws_a.cell(r, 10, raw.get("B5"))
            ws_a.cell(r, 11, raw.get("B6"))
            ws_a.cell(r, 12, eff["QT"])
            ws_a.cell(r, 13).value = None
            ws_a.cell(r, 14, eff["HP"])
            ws_a.cell(r, 15).value = None
            ws_a.cell(r, 16).value = None
            ws_a.cell(r, 17).value = None
        total_col_letter = "N"

    else:
        ws_a["E24"] = "AT"
        ws_a["F24"] = "CW1"
        ws_a["G24"] = "CW2"
        ws_a["H24"] = "EXAM"
        ws_a["I24"] = "PRE"
        ws_a["N24"] = "QT"
        ws_a["O24"] = "CK"
        ws_a["P24"] = "Tổng"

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
            ws_a.cell(r, 17).value = None
        total_col_letter = "P"

    total_row_a = 29 + n + 1
    ws_a.cell(total_row_a, 4, n)

    # --- Sheet BM05b ---
    ws_b = wb["BM05b"]
    _unmerge_rows(ws_b, 11, ws_b.max_row)
    ws_b["A3"] = sec.department.upper()
    for idx, clo_key in enumerate(["CLO1", "CLO2", "CLO3"], start=11):
        if clo_key in clos:
            ws_b.cell(idx, 1, clo_key)
            ws_b.cell(idx, 2, clos[clo_key].get("description", ""))
        else:
            ws_b.cell(idx, 1).value = None
            ws_b.cell(idx, 2).value = None

    # Write clean Xếp loại (R15), Thang điểm (R16), Số lượng/Tỉ lệ (R17), Header (R18)
    grade_bands = [
        ("F", "F", 0, 2.9),
        ("H", "F+", 3, 3.9),
        ("J", "D", 4, 4.7),
        ("L", "D+", 4.8, 5.4),
        ("N", "C", 5.5, 6.2),
        ("P", "C+", 6.3, 6.9),
        ("R", "B", 7, 7.7),
        ("T", "B+", 7.8, 8.4),
        ("V", "A", 8.5, 10),
    ]
    ws_b["A14"].value = None
    ws_b["A15"] = "Xếp loại"
    ws_b["A16"] = "Thang điểm"
    ws_b["A17"] = "Số lượng SV/ Tỷ lệ SV theo xếp loại"
    ws_b["A18"], ws_b["B18"], ws_b["C18"], ws_b["E18"], ws_b["F18"] = "STT", "MSSV", "Họ và tên", "Điểm", "XẾP LOẠI"
    for col_letter, label, low, high in grade_bands:
        c_idx = openpyxl.utils.column_index_from_string(col_letter)
        ws_b.cell(15, c_idx, label)
        ws_b.cell(16, c_idx, low)
        ws_b.cell(16, c_idx + 1, high)

    avg_row = 19 + n
    delta_b = _ensure_capacity(ws_b, 19, n, 30)

    last_st_row = 19 + n - 1 if n > 0 else 19
    total_count_cell = f"$A${last_st_row}" if n > 0 else "1"
    for col_letter, label, _, _ in grade_bands:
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

    ws_b.cell(avg_row, 5, f"=AVERAGE(E19:E{last_st_row})" if n > 0 else 0)

    # Rewrite shifted grade summary & 0.5-step histogram formulas below student table
    for g_idx, (col_letter, _, _, _) in enumerate(grade_bands):
        next_col = openpyxl.utils.get_column_letter(openpyxl.utils.column_index_from_string(col_letter) + 1)
        sr = 51 + 2 * g_idx + delta_b
        ws_b.cell(sr, 5, f"={col_letter}17")
        ws_b.cell(sr, 6, f"={next_col}17")
    sum_tot_r = 69 + delta_b
    ws_b.cell(sum_tot_r, 5, f"=SUM(E{51 + delta_b}:E{68 + delta_b})")
    ws_b.cell(sum_tot_r, 6, f"=SUM(F{51 + delta_b}:F{68 + delta_b})")

    hist_first_r = 72 + delta_b
    hist_last_r = 111 + delta_b
    hist_tot_r = 112 + delta_b
    for idx in range(20):
        hr = hist_first_r + 2 * idx
        if n > 0:
            ws_b.cell(hr, 5, f'=COUNTIFS($E$19:$E${last_st_row},">="&C{hr},$E$19:$E${last_st_row},"<="&C{hr+1})')
            ws_b.cell(hr, 6, f"=IFERROR(E{hr}/{total_count_cell},0)")
        else:
            ws_b.cell(hr, 5, 0)
            ws_b.cell(hr, 6, 0)
    ws_b.cell(hist_tot_r, 5, f"=SUM(E{hist_first_r}:E{hist_last_r})")
    ws_b.cell(hist_tot_r, 6, f"=SUM(F{hist_first_r}:F{hist_last_r})")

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
    total_source: str = "CK",
) -> None:
    n = len(students)
    _unmerge_rows(ws, 9, ws.max_row)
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
            exam_val = eff.get(total_source, eff["CK"])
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
    _unmerge_rows(ws, 9, ws.max_row)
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
    """Generate BM06 (Đánh giá từng CLO) supporting 4 CLOs (CMP6086, CMP1048, COS120) and 3 CLOs (COS321)."""
    tpl = Path(settings.EXCEL_TEMPLATES_DIR) / "2024_BM06_QT06_DBCL_Danh gia CDR HP.xlsx"
    wb = openpyxl.load_workbook(tpl)
    _strip_external_links(wb)

    sec = batch.class_section
    cfg = sec.course_config
    clos = cfg.clo_definitions or {}
    students = list(batch.students.all().prefetch_related("decisions"))

    if cfg.code == "CMP1048":
        ws_clo4 = wb.copy_worksheet(wb["CLO1"])
        ws_clo4.title = "CLO4"
        wb._sheets = [wb["CLO1"], wb["CLO2"], wb["CLO3"], ws_clo4]
        _populate_single_clo_sheet(
            wb["CLO1"], "CLO1", clos.get("CLO1", {}).get("description", ""),
            "CW – Bài tập về nhà", "Tỉ trọng: 15%", "Điểm tiêu chí ứng với CLO (Bài tập về nhà)",
            "CW", sec, cfg, students,
        )
        _populate_dual_clo_sheet(
            wb["CLO2"], "CLO2", clos.get("CLO2", {}).get("description", ""),
            "EXAM – Kiểm tra tại lớp", "Tỉ trọng: 20%", "EXAM",
            "PRE – Báo cáo và vấn đáp đề tài", "Tỉ trọng: 50% (CLO2: 30%)",
            "Điểm tiêu chí ứng với CLO (Nội dung×0,4 + Trả lời câu hỏi×0,2)",
            "PRE_CLO2", 6.0, sec, cfg, students,
        )
        _populate_single_clo_sheet(
            wb["CLO3"], "CLO3", clos.get("CLO3", {}).get("description", ""),
            "PRE – Báo cáo và vấn đáp đề tài", "Tỉ trọng: 50% (CLO3: 15%)",
            "Điểm tiêu chí ứng với CLO (Kỹ năng TB×0,1 + Làm việc nhóm×0,2)",
            "PRE_CLO3", sec, cfg, students, max_point=3.0, from_clo_scores=True,
        )
        _populate_single_clo_sheet(
            wb["CLO4"], "CLO4", clos.get("CLO4", {}).get("description", ""),
            "PRE – Báo cáo và vấn đáp đề tài", "Tỉ trọng: 50% (CLO4: 5%)",
            "Điểm tiêu chí ứng với CLO (Nội dung×0,1)",
            "PRE_CLO4", sec, cfg, students, max_point=1.0, from_clo_scores=True,
        )

    elif cfg.code == "COS120":
        # 4 single CLO sheets (CLO1, CLO2, CLO3, CLO4)
        ws_clo2 = wb.copy_worksheet(wb["CLO1"])
        ws_clo2.title = "CLO2_SINGLE"
        ws_clo4 = wb.copy_worksheet(wb["CLO1"])
        ws_clo4.title = "CLO4"
        wb.remove(wb["CLO2"])
        ws_clo2.title = "CLO2"
        wb._sheets = [wb["CLO1"], wb["CLO2"], wb["CLO3"], wb["CLO4"]]

        _populate_single_clo_sheet(
            wb["CLO1"], "CLO1", clos.get("CLO1", {}).get("description", ""),
            "HW + GK + CK – Tổng hợp đánh giá CLO1", "Tỉ trọng: 40%",
            "Điểm tiêu chí ứng với CLO1 (tối đa 4,0)",
            "CLO1", sec, cfg, students, max_point=4.0, from_clo_scores=True, total_source="HP",
        )
        _populate_single_clo_sheet(
            wb["CLO2"], "CLO2", clos.get("CLO2", {}).get("description", ""),
            "HW + CK Bài 2 – Phân tích độ phức tạp", "Tỉ trọng: 10%",
            "Điểm tiêu chí ứng với CLO2 (tối đa 1,0)",
            "CLO2", sec, cfg, students, max_point=1.0, from_clo_scores=True, total_source="HP",
        )
        _populate_single_clo_sheet(
            wb["CLO3"], "CLO3", clos.get("CLO3", {}).get("description", ""),
            "HW + GK + CK – Áp dụng CTDL & giải thuật", "Tỉ trọng: 30%",
            "Điểm tiêu chí ứng với CLO3 (tối đa 3,0)",
            "CLO3", sec, cfg, students, max_point=3.0, from_clo_scores=True, total_source="HP",
        )
        _populate_single_clo_sheet(
            wb["CLO4"], "CLO4", clos.get("CLO4", {}).get("description", ""),
            "AT – Chuyên cần, tích cực", "Tỉ trọng: 20%",
            "Điểm tiêu chí ứng với CLO4 (Chuyên cần)",
            "AT", sec, cfg, students,
        )

    elif cfg.code == "COS321":
        # 3-CLO BM06: CLO1 (3.5), CLO2 (3.5), CLO3 (AT /10)
        ws_clo2 = wb.copy_worksheet(wb["CLO1"])
        ws_clo2.title = "CLO2_SINGLE"
        wb.remove(wb["CLO2"])
        ws_clo2.title = "CLO2"
        wb._sheets = [wb["CLO1"], wb["CLO2"], wb["CLO3"]]

        _populate_single_clo_sheet(
            wb["CLO1"], "CLO1", clos.get("CLO1", {}).get("description", ""),
            "TH1–3 – Thực hành lựa chọn cấu trúc dữ liệu", "Tỉ trọng: 35%",
            "Điểm tiêu chí ứng với CLO1 (tối đa 3,5)",
            "CLO1", sec, cfg, students, max_point=3.5, from_clo_scores=True, total_source="QT",
        )
        _populate_single_clo_sheet(
            wb["CLO2"], "CLO2", clos.get("CLO2", {}).get("description", ""),
            "TH4–6 – Cài đặt thuật toán kết hợp AI", "Tỉ trọng: 35%",
            "Điểm tiêu chí ứng với CLO2 (tối đa 3,5)",
            "CLO2", sec, cfg, students, max_point=3.5, from_clo_scores=True, total_source="QT",
        )
        _populate_single_clo_sheet(
            wb["CLO3"], "CLO3", clos.get("CLO3", {}).get("description", ""),
            "AT – Chuyên cần, tích cực (6 buổi)", "Tỉ trọng: 30%",
            "Điểm tiêu chí ứng với CLO3 (Chuyên cần)",
            "AT", sec, cfg, students,
        )

    else:
        # CMP6086: CLO1=single, CLO2=dual, CLO3=dual, CLO4=single
        ws_clo3_dual = wb.copy_worksheet(wb["CLO2"])
        ws_clo3_dual.title = "CLO3_TMP"
        wb["CLO3"].title = "CLO4"
        ws_clo3_dual.title = "CLO3"
        wb._sheets = [wb["CLO1"], wb["CLO2"], wb["CLO3"], wb["CLO4"]]

        _populate_single_clo_sheet(
            wb["CLO1"], "CLO1", clos.get("CLO1", {}).get("description", ""),
            "CW1 – Bài tập cá nhân", "Tỉ trọng: 10%", "Điểm tiêu chí ứng với CLO (Bài tập cá nhân)",
            "CW1", sec, cfg, students,
        )
        _populate_dual_clo_sheet(
            wb["CLO2"], "CLO2", clos.get("CLO2", {}).get("description", ""),
            "CW2 – Bài tập nhóm", "Tỉ trọng: 10%", "CW2",
            "PRE – Báo cáo và vấn đáp đề tài", "Tỉ trọng: 50% (CLO2: 30%)",
            "Điểm tiêu chí ứng với CLO (Nội dung×0,3 + Ứng dụng AI×0,3)",
            "PRE_CLO2", 6.0, sec, cfg, students,
        )
        _populate_dual_clo_sheet(
            wb["CLO3"], "CLO3", clos.get("CLO3", {}).get("description", ""),
            "EXAM – Bài thu hoạch kiến tập", "Tỉ trọng: 10%", "EXAM",
            "PRE – Báo cáo và vấn đáp đề tài", "Tỉ trọng: 50% (CLO3: 20%)",
            "Điểm tiêu chí ứng với CLO (Nghề nghiệp, kiến tập×0,2 + Vấn đáp×0,2)",
            "PRE_CLO3", 4.0, sec, cfg, students,
        )
        _populate_single_clo_sheet(
            wb["CLO4"], "CLO4", clos.get("CLO4", {}).get("description", ""),
            "AT – Chuyên cần", "Tỉ trọng: 20%", "Điểm tiêu chí ứng với CLO (Chuyên cần)",
            "AT", sec, cfg, students,
        )

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def export_all_zip(batch: ImportBatch) -> bytes:
    """Package all 5 QT06 workbooks (BM02b, BM04, BM05a,b, BM06, TinhDiemCLO) into a single ZIP file."""
    code = batch.class_section.course_config.code
    cls = batch.class_section.class_code
    files = {
        f"2024_BM02b_QT06_DBCL_KH danh gia CDR CTDT_{code}_{cls}.xlsx": export_bm02b(batch),
        f"2024_BM04_QT06_DBCL_Tong hop KTDG dap ung CDR HP_{code}_{cls}.xlsx": export_bm04(batch),
        f"2024_BM05a,b_QT06_DBCL_Tong hop du lieu diem cac bai KTDG HP_{code}_{cls}.xlsx": export_bm05ab(batch),
        f"2024_BM06_QT06_DBCL_Danh gia CDR HP_{code}_{cls}.xlsx": export_bm06(batch),
        f"{code}_Tinh diem CLO (Bang 1, Bang 2, Tong hop).xlsx": export_tinh_clo(batch),
    }
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for fname, content in files.items():
            zf.writestr(fname, content)
    return buf.getvalue()
