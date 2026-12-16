"""Word DOCX Exporter producing full Golden-grade So_theo_doi_KTDG.docx (with Hình 1 chart) and Rubric.docx (3 tables)."""

from __future__ import annotations

import io
from pathlib import Path
from typing import Any

import docx
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Inches, Pt, RGBColor

from pdf_exporter import render_clo_chart_png
from rubric_descriptors import assessment_tool_name, describe_rubric_levels
from services.shared.ai_analytics import compute_batch_ai_insights
from services.shared.course_presets import resolve_course_preset


def _configure_doc_style(
    doc: docx.Document,
    *,
    landscape: bool = False,
    header_code: str | None = None,
) -> None:
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(10.5)
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    for sec in doc.sections:
        if landscape:
            sec.orientation = WD_ORIENT.LANDSCAPE
            sec.page_width = Cm(29.7)
            sec.page_height = Cm(21.0)
            sec.top_margin = Cm(1.5)
            sec.bottom_margin = Cm(1.5)
            sec.left_margin = Cm(1.8)
            sec.right_margin = Cm(1.8)
        else:
            sec.orientation = WD_ORIENT.PORTRAIT
            sec.page_width = Cm(21.0)
            sec.page_height = Cm(29.7)
            sec.top_margin = Cm(1.5)
            sec.bottom_margin = Cm(1.5)
            sec.left_margin = Cm(1.5)
            sec.right_margin = Cm(1.5)
        if header_code:
            p_hdr = sec.header.paragraphs[0]
            p_hdr.alignment = 2
            r_hdr = p_hdr.add_run(header_code)
            r_hdr.font.name = "Times New Roman"
            r_hdr.font.size = Pt(9.5)
            r_hdr.italic = True


def _shade_cell(cell, hex_color: str) -> None:
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def _style_header_row(row, headers: list[str], fill_hex: str = "1F4E79", font_pt: float = 9.5) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    tr_pr.append(OxmlElement("w:tblHeader"))
    for idx, text in enumerate(headers):
        cell = row.cells[idx]
        cell.text = ""
        p = cell.paragraphs[0]
        p.alignment = 1
        run = p.add_run(text)
        run.bold = True
        run.font.name = "Times New Roman"
        run.font.size = Pt(font_pt)
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        _shade_cell(cell, fill_hex)


def _set_cell_text(cell, text: str, *, bold: bool = False, size_pt: float = 9.0, align: int = 0) -> None:
    p = cell.paragraphs[0]
    p.text = ""
    p.alignment = align
    run = p.add_run(text)
    run.bold = bold
    run.font.name = "Times New Roman"
    run.font.size = Pt(size_pt)


def _append_detailed_rubric_table(doc: docx.Document, criteria: list[Any], comp: str) -> None:
    headers = [
        "CĐR",
        "Tiêu chí",
        "Tỷ lệ (%)",
        "Tốt (10 – 9)",
        "Khá (8.9 – 7)",
        "Trung bình (6.9 – 5)",
        "Yếu (< 5)",
        "Điểm",
    ]
    matched = [cr for cr in criteria if cr.component == comp]
    data_rows = max(1, len(matched))
    tbl = doc.add_table(rows=1 + data_rows, cols=8)
    tbl.style = "Table Grid"
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    _style_header_row(tbl.rows[0], headers, font_pt=8.5)
    if not matched:
        row = tbl.rows[1].cells
        _set_cell_text(row[0], "—", align=1, size_pt=8.5)
        _set_cell_text(row[1], f"Không có thành phần {comp} cho học phần này", size_pt=8.5)
        for i in range(2, 8):
            _set_cell_text(row[i], "—", align=1, size_pt=8.5)
        return
    for idx, cr in enumerate(matched, start=1):
        row = tbl.rows[idx].cells
        clos_str = ", ".join(cr.clo_splits.keys()) or "Ngoài CLO"
        tot_txt, kha_txt, tb_txt, yeu_txt = describe_rubric_levels(cr)
        _set_cell_text(row[0], clos_str, bold=True, align=1, size_pt=8.5)
        _set_cell_text(row[1], f"{cr.key}: {cr.label}", size_pt=8.5)
        _set_cell_text(row[2], f"{round(cr.weight_hp * 100, 1):g}%", align=1, size_pt=8.5)
        _set_cell_text(row[3], tot_txt, size_pt=8.0)
        _set_cell_text(row[4], kha_txt, size_pt=8.0)
        _set_cell_text(row[5], tb_txt, size_pt=8.0)
        _set_cell_text(row[6], yeu_txt, size_pt=8.0)
        _set_cell_text(row[7], "….", align=1, size_pt=8.5)


def _add_hutech_header(doc: docx.Document) -> None:
    """Insert centered official HUTECH institutional logo at the top of DOCX deliverables."""
    logo_path = Path(__file__).resolve().parents[1] / "shared" / "assets" / "hutech_logo.png"
    if logo_path.exists():
        p_logo = doc.add_paragraph()
        p_logo.alignment = 1
        p_logo.paragraph_format.space_before = Pt(0)
        p_logo.paragraph_format.space_after = Pt(4)
        p_logo.add_run().add_picture(str(logo_path), width=Inches(1.9))


def export_so_theo_doi_docx(batch: dict[str, Any]) -> bytes:
    """Generate full Golden 4-section Sổ theo dõi kiểm tra đánh giá (.docx) with embedded Hình 1 CLO chart."""
    preset = resolve_course_preset(batch["course_code"], batch.get("course_preset"))
    students = batch.get("students", [])
    doc = docx.Document()
    _configure_doc_style(doc, landscape=True, header_code="BM03a/QT08/ĐT")
    _add_hutech_header(doc)

    h = doc.add_heading("SỔ THEO DÕI KIỂM TRA ĐÁNH GIÁ", level=1)
    h.alignment = 1
    p_sem = doc.add_paragraph(
        f"Học kỳ {batch.get('semester', '1A')}  Năm học {batch.get('academic_year', '2026 – 2027')}"
    )
    p_sem.alignment = 1
    doc.add_paragraph("Khoa/ Viện/ Trung tâm quản lý học phần: KHOA CÔNG NGHỆ THÔNG TIN")
    doc.add_paragraph(
        f"Tên học phần: {preset.name}\tMã học phần: {preset.code}\tNhóm học phần: {batch.get('group_code', '01')}\tLớp: {batch.get('class_code', '')}"
    )
    doc.add_paragraph(f"Số tín chỉ: {preset.credits}\tTổng số tiết: {preset.total_hours}")
    lcode = str(batch.get("lecturer_code") or "").strip()
    lect_line = f"Họ và tên giảng viên: {batch.get('lecturer_name', '')}"
    if lcode:
        lect_line += f"\tMã giảng viên: {lcode}"
    doc.add_paragraph(lect_line)

    # 1. Chuẩn đầu ra học phần
    doc.add_heading("1. CHUẨN ĐẦU RA HỌC PHẦN", level=2)
    doc.add_paragraph("Chuẩn đầu ra học phần theo ĐCCT.")
    t_clo = doc.add_table(rows=1 + len(preset.clos), cols=3)
    t_clo.style = "Table Grid"
    _style_header_row(t_clo.rows[0], ["CLO", "Miêu tả(*)", "Ghi chú(+)"])
    for idx, clo in enumerate(preset.clos, start=1):
        row = t_clo.rows[idx].cells
        _set_cell_text(row[0], clo.code, bold=True, align=1)
        _set_cell_text(row[1], clo.description)
        _set_cell_text(row[2], f"{int(round(preset.class_threshold * 100))}% (≥ {round(clo.max_point * preset.individual_threshold, 2)}/{clo.max_point:g})", align=1)

    # 2. Hình thức kiểm tra đánh giá (chuẩn 3 cột gộp theo nhóm QT & CK)
    doc.add_heading("2. HÌNH THỨC KIỂM TRA ĐÁNH GIÁ", level=2)
    qt_criteria = [c for c in preset.criteria if c.component == "QT"]
    ck_criteria = [c for c in preset.criteria if c.component == "CK"]
    t_crit_rows: list[tuple[bool, str, str, str]] = []
    if qt_criteria:
        t_crit_rows.append((True, "ĐÁNH GIÁ QUÁ TRÌNH", f"{int(round(preset.qt_weight * 100))} %", "CLO*"))
        for cr in qt_criteria:
            t_crit_rows.append((False, f"{cr.key} – {cr.label}", f"{round(cr.weight_hp * 100, 1):g} %", ", ".join(cr.clo_splits.keys()) or "Ngoài CLO"))
    if preset.has_ck and ck_criteria:
        t_crit_rows.append((True, "ĐÁNH GIÁ CUỐI KỲ", f"{int(round(preset.ck_weight * 100))} %", "CLO*"))
        for cr in ck_criteria:
            t_crit_rows.append((False, f"{cr.key} – {cr.label}", f"{round(cr.weight_hp * 100, 1):g} %", ", ".join(cr.clo_splits.keys()) or "Ngoài CLO"))
    if not t_crit_rows:
        t_crit_rows.append((True, "ĐÁNH GIÁ HỌC PHẦN", "100 %", "CLO*"))

    t_crit = doc.add_table(rows=len(t_crit_rows), cols=3)
    t_crit.style = "Table Grid"
    for idx, (is_group, c0, c1, c2) in enumerate(t_crit_rows):
        row = t_crit.rows[idx].cells
        if is_group:
            for ci, txt in enumerate((c0, c1, c2)):
                _set_cell_text(row[ci], txt, bold=True, align=1 if ci > 0 else 0, size_pt=9.5)
                _shade_cell(row[ci], "D9E1F2")
        else:
            _set_cell_text(row[0], c0, size_pt=9.0)
            _set_cell_text(row[1], c1, align=1, size_pt=9.0)
            _set_cell_text(row[2], c2, align=1, size_pt=9.0)

    # 3. Bảng theo dõi điểm quá trình (tiêu đề 2 dòng gộp chuẩn mẫu BM03a/QT08/ĐT)
    doc.add_heading(f"3. BẢNG THEO DÕI ĐIỂM QUÁ TRÌNH ({len(students)} sinh viên)", level=2)
    show_qt_cols = qt_criteria if len(qt_criteria) <= 5 else []
    qt_sub_headers = [f"{c.label} (/{int(c.max_raw)})" for c in show_qt_cols] + ["Tổng QT (/10)"]
    if preset.has_ck:
        qt_sub_headers.append("CK (/10)")
    qt_sub_headers.extend(["HP (/10)", "Xếp loại"])
    total_cols = 4 + len(qt_sub_headers)

    t_st = doc.add_table(rows=2 + len(students), cols=total_cols)
    t_st.style = "Table Grid"
    fixed_headers = ["STT", "Mã SV", "Họ và tên SV", "Mã lớp"]
    for ci, h_txt in enumerate(fixed_headers):
        t_st.cell(0, ci).merge(t_st.cell(1, ci))
        _set_cell_text(t_st.cell(0, ci), h_txt, bold=True, align=1, size_pt=8.0)
        _shade_cell(t_st.cell(0, ci), "1F4E79")
        t_st.cell(0, ci).paragraphs[0].runs[0].font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    # Merge row 0 across dynamic score columns ("Điểm quá trình* & Tổng hợp")
    t_st.cell(0, 4).merge(t_st.cell(0, total_cols - 1))
    _set_cell_text(t_st.cell(0, 4), "Điểm quá trình* & Tổng hợp đánh giá", bold=True, align=1, size_pt=8.0)
    _shade_cell(t_st.cell(0, 4), "1F4E79")
    t_st.cell(0, 4).paragraphs[0].runs[0].font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    t_st.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))
    t_st.rows[1]._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))
    for offset, sub_txt in enumerate(qt_sub_headers):
        c_cell = t_st.cell(1, 4 + offset)
        _set_cell_text(c_cell, sub_txt, bold=True, align=1, size_pt=7.5)
        _shade_cell(c_cell, "D9E1F2")

    for idx, st in enumerate(students, start=2):
        rec = st.get("reconciled_values") or {}
        qt = rec.get("QT", st.get("calc_qt"))
        ck = rec.get("CK", st.get("calc_ck"))
        hp = rec.get("HP", st.get("calc_total"))
        raw = st.get("raw_scores") or {}
        vals = [
            str(idx - 1),
            str(st["student_id"]),
            st.get("full_name") or f"{st['last_name']} {st['first_name']}".strip(),
            batch.get("class_code", ""),
        ]
        for cr in show_qt_cols:
            rv = raw.get(cr.key)
            vals.append("V" if (rv is None and cr.key in (st.get("absent_fields") or [])) else (f"{rv:g}" if isinstance(rv, (int, float)) else "-"))
        vals.append("V" if st.get("is_absent") and not preset.has_ck else (f"{qt:.1f}" if qt is not None else "-"))
        if preset.has_ck:
            vals.append("V" if "CK" in (st.get("absent_fields") or []) else (f"{ck:.1f}" if ck is not None else "-"))
        vals.append(f"{hp:.1f}" if hp is not None else "-")
        vals.append(st.get("letter_grade", "F"))

        row = t_st.rows[idx].cells
        for ci, val in enumerate(vals):
            _set_cell_text(row[ci], val, size_pt=8.0, align=1 if ci != 2 else 0)

    # 4. Đánh giá chuẩn đầu ra học phần + Biểu đồ Hình 1 + Phân tích + Ký tên
    doc.add_heading("4. ĐÁNH GIÁ CHUẨN ĐẦU RA HỌC PHẦN", level=2)
    clos_summary = (batch.get("summary") or {}).get("clos") or {}
    t_res = doc.add_table(rows=1 + len(preset.clos), cols=6)
    t_res.style = "Table Grid"
    _style_header_row(t_res.rows[0], ["CLO", "Thang tối đa", "Ngưỡng đạt (60%)", "SV đạt", "Tỷ lệ đạt", "Kết luận (≥70%)"])
    passed_list, failed_list = [], []
    for idx, clo in enumerate(preset.clos, start=1):
        info = clos_summary.get(clo.code) or {}
        rate_pct = float(info.get("rate_pct") or 0.0)
        passed = int(info.get("passed") or 0)
        sample_size = int(info.get("sample_size") or len(students))
        conc = str(info.get("conclusion") or ("Đạt" if rate_pct >= 70.0 else "Không đạt"))
        if rate_pct >= 70.0:
            passed_list.append(f"{clo.code} ({rate_pct:.1f}%)")
        else:
            failed_list.append(f"{clo.code} ({rate_pct:.1f}%)")
        row = t_res.rows[idx].cells
        _set_cell_text(row[0], clo.code, bold=True, align=1)
        _set_cell_text(row[1], f"{clo.max_point:g}", align=1)
        _set_cell_text(row[2], f"{round(clo.max_point * preset.individual_threshold, 2):g}", align=1)
        _set_cell_text(row[3], f"{passed}/{sample_size}", align=1)
        _set_cell_text(row[4], f"{rate_pct:.1f}%", align=1)
        _set_cell_text(row[5], conc, bold=True, align=1)

    png_bytes = render_clo_chart_png(batch)
    p_img = doc.add_paragraph()
    p_img.alignment = 1
    p_img.add_run().add_picture(io.BytesIO(png_bytes), width=Inches(5.8))
    p_cap = doc.add_paragraph("Hình 1. Kết quả mức độ đạt chuẩn đầu ra học phần")
    p_cap.alignment = 1
    p_cap.runs[0].italic = True

    p_ana = doc.add_paragraph()
    p_ana.add_run("Phân tích kết quả và giải pháp cải tiến: ").bold = True
    summary_text = []
    if passed_list:
        summary_text.append(f"Các chuẩn đầu ra đạt ngưỡng ≥70%: {', '.join(passed_list)}.")
    if failed_list:
        summary_text.append(
            f"Các chuẩn đầu ra dưới ngưỡng 70%: {', '.join(failed_list)} — cần tăng cường bài tập thực hành và hướng dẫn trọng tâm phần kiến thức tương ứng."
        )
    else:
        summary_text.append("100% chuẩn đầu ra học phần đạt tiêu chuẩn QT06; tiếp tục duy trì Rubric đánh giá hiện hành.")
    p_ana.add_run(" ".join(summary_text))

    # Tự động chèn phân tích AI định lượng (Phân nhóm rủi ro, bất thường Z-score & tương quan Pearson)
    ai_ins = compute_batch_ai_insights(batch)
    p_ai_head = doc.add_paragraph()
    p_ai_head.add_run("Chẩn đoán AI định lượng (Rủi ro học tập, Bất thường Z-score & Tương quan Pearson): ").bold = True
    p_ai_head.add_run(
        f"Phân nhóm {ai_ins['total_students']} SV — Nguy cơ cao: {ai_ins['high_risk_count']} SV, "
        f"Cần theo dõi: {ai_ins['medium_risk_count']} SV, An toàn: {ai_ins['safe_count']} SV; "
        f"Điểm lệch QT–CK / ngoại lai Z-score: {ai_ins['outlier_count']} SV."
    )

    if ai_ins["at_risk_students"]:
        risk_preview = "; ".join(
            f"{s['student_id']} {s['full_name']} (rủi ro {s['risk_score']}/100: {', '.join(s['reasons'][:2])})"
            for s in ai_ins["at_risk_students"][:5]
        )
        p_risk = doc.add_paragraph(f"- Nhóm sinh viên cần ưu tiên hỗ trợ/phụ đạo: {risk_preview}.")
        p_risk.paragraph_format.left_indent = Cm(0.5)

    if ai_ins["criterion_impacts"]:
        top_crit = "; ".join(
            f"{c['criterion_code']} (TB {c['avg_pct']}%, tương quan r={c['pearson_r']:+.2f})"
            for c in ai_ins["criterion_impacts"][:4]
        )
        p_corr = doc.add_paragraph(f"- Tương quan tiêu chí đánh giá ↔ Điểm HP (Pearson r): {top_crit}.")
        p_corr.paragraph_format.left_indent = Cm(0.5)

    if ai_ins["outliers"]:
        out_preview = "; ".join(f"{o['student_id']} ({o['explanation']})" for o in ai_ins["outliers"][:3])
        p_out = doc.add_paragraph(f"- Điểm bất thường thống kê cần rà soát: {out_preview}")
        p_out.paragraph_format.left_indent = Cm(0.5)

    for rec in ai_ins["recommendations"][:2]:
        p_rec = doc.add_paragraph(f"- Khuyến nghị cải tiến: {rec}")
        p_rec.paragraph_format.left_indent = Cm(0.5)

    t_sign = doc.add_table(rows=1, cols=2)
    t_sign.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_cell_text(t_sign.rows[0].cells[0], "TP. HCM, ngày ........ tháng ........ năm ........\nTRƯỞNG KHOA / BỘ MÔN", align=1, size_pt=9.5)
    _set_cell_text(t_sign.rows[0].cells[1], f"TP. HCM, ngày ........ tháng ........ năm ........\nGIẢNG VIÊN PHỤ TRÁCH\n\n\n{batch.get('lecturer_name', '')}", align=1, size_pt=9.5)

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def export_rubric_docx(batch: dict[str, Any]) -> bytes:
    """Generate full Golden 3-section, >=3-table Rubric đánh giá học phần (.docx)."""
    preset = resolve_course_preset(batch["course_code"], batch.get("course_preset"))
    doc = docx.Document()
    _configure_doc_style(doc, landscape=False)
    _add_hutech_header(doc)

    h = doc.add_heading("RUBRIC ĐÁNH GIÁ HỌC PHẦN", level=1)
    h.alignment = 1
    p_name = doc.add_paragraph(f"{preset.name} ({preset.code})")
    p_name.alignment = 1
    p_name.runs[0].bold = True

    doc.add_heading("1. Chuẩn đầu ra học phần (CLO)", level=2)
    for clo in preset.clos:
        doc.add_paragraph(
            f"{clo.code} ({round(clo.weight * 100, 1):g}%, max {clo.max_point:g}đ): {clo.description}"
        )

    doc.add_heading("2. Rubric tổng thể", level=2)
    t0 = doc.add_table(rows=1 + len(preset.criteria), cols=6)
    t0.style = "Table Grid"
    _style_header_row(t0.rows[0], ["CĐR (CLO)", "Loại / Bài đánh giá", "Tiêu chí đánh giá", "Trọng số HP", "Công cụ đánh giá", "Thang điểm"])
    for idx, crit in enumerate(preset.criteria, start=1):
        row = t0.rows[idx].cells
        comp_txt = f"Đánh giá quá trình ({int(round(preset.qt_weight * 100))}%)" if crit.component == "QT" else f"Thi kết thúc học phần ({int(round(preset.ck_weight * 100))}%)"
        _set_cell_text(row[0], ", ".join(crit.clo_splits.keys()) or "Ngoài CLO", bold=True, align=1)
        _set_cell_text(row[1], comp_txt)
        _set_cell_text(row[2], f"{crit.key} – {crit.label}")
        _set_cell_text(row[3], f"{round(crit.weight_hp * 100, 1):g}%", align=1)
        _set_cell_text(row[4], assessment_tool_name(crit), size_pt=8.5)
        _set_cell_text(row[5], f"{crit.max_raw:g}", align=1)

    doc.add_heading("3. Rubric chi tiết", level=2)
    doc.add_paragraph(f"Thang đo Rubric đánh giá học phần {preset.name} ({preset.code})")
    doc.add_paragraph(f"Tên giảng viên: {batch.get('lecturer_name', '') or '………………………………'}   Khoa/Viện: Công nghệ Thông tin")
    doc.add_paragraph(f"Lớp: {batch.get('class_code', '') or '……………'}   Học kỳ: {batch.get('semester', '1A')}   Năm học: {batch.get('academic_year', '2026-2027')}")

    p_qt = doc.add_paragraph(f"3.1. Rubric chi tiết – Đánh giá quá trình ({int(round(preset.qt_weight * 100))}%)")
    p_qt.runs[0].bold = True
    _append_detailed_rubric_table(doc, preset.criteria, "QT")

    p_ck = doc.add_paragraph(
        f"3.2. Rubric chi tiết – Thi kết thúc học phần ({int(round(preset.ck_weight * 100))}%)"
        if preset.has_ck
        else "3.2. Rubric chi tiết – Tổng hợp cuối kỳ (Không thi kết thúc học phần)"
    )
    p_ck.runs[0].bold = True
    _append_detailed_rubric_table(doc, preset.criteria, "CK")

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()
