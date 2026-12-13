"""Word DOCX Exporter for So_theo_doi_KTDG.docx and Rubric.docx."""

from __future__ import annotations

import io
from typing import Any

import docx
from docx.shared import Pt

from services.shared.course_presets import resolve_course_preset


def export_so_theo_doi_docx(batch: dict[str, Any]) -> bytes:
    """Generate Sổ theo dõi kiểm tra đánh giá (.docx)."""
    preset = resolve_course_preset(batch["course_code"], batch.get("course_preset"))
    students = batch.get("students", [])
    doc = docx.Document()

    h = doc.add_heading("SỔ THEO DÕI KIỂM TRA ĐÁNH GIÁ", level=1)
    h.alignment = 1
    doc.add_paragraph(
        f"Học kỳ {batch.get('semester', '1A')}  Năm học {batch.get('academic_year', '2026-2027')}"
    )
    doc.add_paragraph("Khoa/ Viện quản lý học phần: Khoa Công nghệ Thông tin")
    doc.add_paragraph(
        f"Tên học phần: {preset.name}\tMã học phần: {preset.code}\tNhóm học phần: {batch.get('group_code', '01')}\tLớp: {batch.get('class_code', '')}"
    )
    doc.add_paragraph(f"Số tín chỉ: {preset.credits}\tTổng số tiết: {preset.total_hours}")
    doc.add_paragraph(f"Họ và tên giảng viên: {batch.get('lecturer_name', '')}")

    doc.add_heading("1. CHUẨN ĐẦU RA HỌC PHẦN", level=2)
    t_clo = doc.add_table(rows=1, cols=3)
    t_clo.style = "Table Grid"
    hdr = t_clo.rows[0].cells
    hdr[0].text = "CLO"
    hdr[1].text = "Miêu tả"
    hdr[2].text = "Ngưỡng đạt"
    for clo in preset.clos:
        row = t_clo.add_row().cells
        row[0].text = clo.code
        row[1].text = clo.description
        row[2].text = f"70% SV >= {round(clo.max_point * preset.individual_threshold, 2)}/{clo.max_point}"

    doc.add_heading("2. PHƯƠNG PHÁP KIỂM TRA ĐÁNH GIÁ", level=2)
    t_crit = doc.add_table(rows=1, cols=4)
    t_crit.style = "Table Grid"
    ch = t_crit.rows[0].cells
    ch[0].text = "Thành phần"
    ch[1].text = "Tiêu chí"
    ch[2].text = "Trọng số HP"
    ch[3].text = "CLO ánh xạ"
    for crit in preset.criteria:
        row = t_crit.add_row().cells
        row[0].text = crit.component
        row[1].text = f"{crit.key} - {crit.label}"
        row[2].text = f"{int(round(crit.weight_hp * 100))}%"
        row[3].text = ", ".join(crit.clo_splits.keys()) or "Ngoài CLO"

    doc.add_heading(f"3. BẢNG ĐIỂM CHI TIẾT ({len(students)} sinh viên)", level=2)
    t_st = doc.add_table(rows=1, cols=7)
    t_st.style = "Table Grid"
    sh = t_st.rows[0].cells
    sh[0].text = "STT"
    sh[1].text = "Mã SV"
    sh[2].text = "Họ và tên SV"
    sh[3].text = "Điểm QT"
    sh[4].text = "Điểm CK"
    sh[5].text = "Điểm HP"
    sh[6].text = "Điểm chữ"

    for idx, st in enumerate(students, start=1):
        rec = st.get("reconciled_values") or {}
        qt = rec.get("QT", st.get("calc_qt"))
        ck = rec.get("CK", st.get("calc_ck"))
        hp = rec.get("HP", st.get("calc_total"))
        row = t_st.add_row().cells
        row[0].text = str(idx)
        row[1].text = str(st["student_id"])
        row[2].text = st.get("full_name", f"{st['last_name']} {st['first_name']}".strip())
        row[3].text = "V" if st.get("is_absent") and not preset.has_ck else (f"{qt:.1f}" if qt is not None else "-")
        row[4].text = "—" if not preset.has_ck else ("Vắng" if "CK" in st.get("absent_fields", []) else (f"{ck:.1f}" if ck is not None else "-"))
        row[5].text = f"{hp:.1f}" if hp is not None else "-"
        row[6].text = st.get("letter_grade", "F")

    p_sign = doc.add_paragraph(f"\nTP. Hồ Chí Minh — Giảng viên phụ trách: {batch.get('lecturer_name', '')}")
    for run in p_sign.runs:
        run.font.size = Pt(11)

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def export_rubric_docx(batch: dict[str, Any]) -> bytes:
    """Generate Rubric đánh giá học phần (.docx)."""
    preset = resolve_course_preset(batch["course_code"], batch.get("course_preset"))
    doc = docx.Document()

    h = doc.add_heading("RUBRIC ĐÁNH GIÁ HỌC PHẦN", level=1)
    h.alignment = 1
    doc.add_paragraph(f"Học phần: {preset.name} ({preset.code})")
    doc.add_paragraph(f"Lớp: {batch.get('class_code', '')} | Giảng viên: {batch.get('lecturer_name', '')}")

    doc.add_heading("1. Chuẩn đầu ra học phần (CLO)", level=2)
    for clo in preset.clos:
        doc.add_paragraph(f"- {clo.code} ({int(clo.weight * 100)}%, max {clo.max_point}đ): {clo.description}")

    doc.add_heading("2. Rubric tổng thể & thang đánh giá chi tiết", level=2)
    t = doc.add_table(rows=1, cols=7)
    t.style = "Table Grid"
    hdr = t.rows[0].cells
    hdr[0].text = "CLO"
    hdr[1].text = "Tiêu chí"
    hdr[2].text = "Tỷ trọng"
    hdr[3].text = "Tốt (10 - 8.5)"
    hdr[4].text = "Khá (8.4 - 7.0)"
    hdr[5].text = "Trung bình (6.9 - 5.5)"
    hdr[6].text = "Yếu (< 5.5)"

    for crit in preset.criteria:
        row = t.add_row().cells
        row[0].text = ", ".join(crit.clo_splits.keys()) or "Ngoài CLO"
        row[1].text = f"{crit.key}: {crit.label}"
        row[2].text = f"{int(round(crit.weight_hp * 100))}%"
        row[3].text = "Đáp ứng xuất sắc đầy đủ yêu cầu tiêu chí."
        row[4].text = "Đáp ứng tốt phần lớn yêu cầu, sai sót nhỏ."
        row[5].text = "Đạt mức tối thiểu theo yêu cầu cơ bản."
        row[6].text = "Không đạt yêu cầu hoặc vắng."

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()
