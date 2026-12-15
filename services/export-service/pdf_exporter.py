"""Native PDF Exporter & High-DPI Chart Renderer using PyMuPDF (zero external binary dependencies)."""

from __future__ import annotations

import base64
import html
import io
from pathlib import Path
from typing import Any

import pymupdf

from rubric_descriptors import assessment_tool_name, describe_rubric_levels
from services.shared.course_presets import resolve_course_preset


def _resolve_vn_fonts() -> tuple[Path, dict[str, str]] | None:
    """Resolve cross-platform Vietnamese TrueType fonts across Windows and Linux Docker."""
    candidates = [
        (
            Path(r"C:\Windows\Fonts"),
            {
                "serif_reg": "times.ttf",
                "serif_bold": "timesbd.ttf",
                "sans_reg": "arial.ttf",
                "sans_bold": "arialbd.ttf",
            },
        ),
        (
            Path("/usr/share/fonts/truetype/liberation"),
            {
                "serif_reg": "LiberationSerif-Regular.ttf",
                "serif_bold": "LiberationSerif-Bold.ttf",
                "sans_reg": "LiberationSans-Regular.ttf",
                "sans_bold": "LiberationSans-Bold.ttf",
            },
        ),
        (
            Path("/usr/share/fonts/truetype/dejavu"),
            {
                "serif_reg": "DejaVuSerif.ttf",
                "serif_bold": "DejaVuSerif-Bold.ttf",
                "sans_reg": "DejaVuSans.ttf",
                "sans_bold": "DejaVuSans-Bold.ttf",
            },
        ),
    ]
    for folder, names in candidates:
        if folder.exists() and (folder / names["serif_reg"]).exists():
            return folder, names
    return None


def _compute_clo_rates(batch: dict[str, Any], preset) -> list[tuple[str, float, int, int, str]]:
    """Return [(clo_code, rate_pct, passed, sample_size, conclusion)] ordered by preset.clos."""
    clos_summary = (batch.get("summary") or {}).get("clos") or {}
    out: list[tuple[str, float, int, int, str]] = []
    for clo in preset.clos:
        info = clos_summary.get(clo.code) or {}
        rate_pct = float(info.get("rate_pct") or 0.0)
        passed = int(info.get("passed") or 0)
        sample_size = int(info.get("sample_size") or 0)
        conc = str(info.get("conclusion") or ("Đạt" if rate_pct >= 70.0 else "Không đạt"))
        out.append((clo.code, rate_pct, passed, sample_size, conc))
    return out


def render_clo_chart_png(batch: dict[str, Any]) -> bytes:
    """Render 'Hình 1. Kết quả mức độ đạt chuẩn đầu ra học phần' bar chart as crisp 180-DPI PNG."""
    preset = resolve_course_preset(batch["course_code"], batch.get("course_preset"))
    rows = _compute_clo_rates(batch, preset)
    if not rows:
        rows = [("CLO1", 0.0, 0, 0, "Không đạt")]

    w, h = 640, 300
    doc = pymupdf.open()
    page = doc.new_page(width=w, height=h)
    page.draw_rect(pymupdf.Rect(0, 0, w, h), color=(0.85, 0.88, 0.92), fill=(1, 1, 1), width=1)

    resolved = _resolve_vn_fonts()
    font_name = "helv"
    font_bold = "hebo"
    if resolved:
        fonts_dir, font_files = resolved
        sans_reg = fonts_dir / font_files["sans_reg"]
        sans_bold = fonts_dir / font_files["sans_bold"]
        if sans_reg.exists():
            page.insert_font(fontname="vn_reg", fontfile=str(sans_reg))
            font_name = "vn_reg"
            if sans_bold.exists():
                page.insert_font(fontname="vn_bold", fontfile=str(sans_bold))
                font_bold = "vn_bold"
            else:
                font_bold = "vn_reg"

    title = f"Kết quả mức độ đạt CĐR học phần {preset.code} ({batch.get('class_code', '')})"
    page.insert_text((28, 28), title, fontname=font_bold, fontsize=12, color=(0.12, 0.25, 0.45))

    chart_left, chart_right = 64, w - 32
    chart_top, chart_bottom = 52, h - 54
    chart_h = chart_bottom - chart_top
    chart_w = chart_right - chart_left

    # Grid lines 0..100%
    for pct in (0, 25, 50, 75, 100):
        y = chart_bottom - (pct / 100.0) * chart_h
        page.draw_line((chart_left, y), (chart_right, y), color=(0.90, 0.92, 0.94), width=0.8)
        page.insert_text((22, y + 3), f"{pct}%", fontname=font_name, fontsize=8.5, color=(0.40, 0.45, 0.52))

    # Axes
    page.draw_line((chart_left, chart_top), (chart_left, chart_bottom), color=(0.35, 0.40, 0.48), width=1.1)
    page.draw_line((chart_left, chart_bottom), (chart_right, chart_bottom), color=(0.35, 0.40, 0.48), width=1.1)

    # 70% QT06 Threshold line
    y_70 = chart_bottom - 0.70 * chart_h
    page.draw_line(
        (chart_left, y_70),
        (chart_right, y_70),
        color=(0.82, 0.18, 0.18),
        width=1.2,
        dashes="[4 3]",
    )
    page.insert_text((chart_right - 92, y_70 - 5), "Chuẩn QT06: 70%", fontname=font_bold, fontsize=8.5, color=(0.82, 0.18, 0.18))

    # Bars
    count = len(rows)
    slot_w = chart_w / max(count, 1)
    bar_w = min(56.0, slot_w * 0.52)
    for idx, (code, rate_pct, passed, sample_size, _) in enumerate(rows):
        cx = chart_left + slot_w * (idx + 0.5)
        bar_h = max(2.0, min(100.0, rate_pct) / 100.0 * chart_h)
        rect = pymupdf.Rect(cx - bar_w / 2.0, chart_bottom - bar_h, cx + bar_w / 2.0, chart_bottom)
        fill_col = (0.13, 0.55, 0.36) if rate_pct >= 70.0 else (0.85, 0.48, 0.10)
        page.draw_rect(rect, color=fill_col, fill=fill_col)

        pct_lbl = f"{rate_pct:.1f}% ({passed}/{sample_size})"
        page.insert_text(
            (cx - len(pct_lbl) * 2.1, max(chart_top + 10, chart_bottom - bar_h - 6)),
            pct_lbl,
            fontname=font_bold,
            fontsize=8.5,
            color=(0.15, 0.20, 0.28),
        )
        page.insert_text(
            (cx - len(code) * 3.0, chart_bottom + 16),
            code,
            fontname=font_bold,
            fontsize=9.5,
            color=(0.12, 0.25, 0.45),
        )

    png_bytes = page.get_pixmap(dpi=180).tobytes("png")
    doc.close()
    return png_bytes


def _criterion_table_rows_html(criteria: list[Any], comp: str) -> str:
    rows_html = []
    for cr in criteria:
        if cr.component != comp:
            continue
        clos_str = ", ".join(cr.clo_splits.keys()) or "Ngoài CLO"
        pct_str = f"{round(cr.weight_hp * 100, 1):g}%"
        tot_txt, kha_txt, tb_txt, yeu_txt = describe_rubric_levels(cr)
        rows_html.append(
            "<tr>"
            f"<td><b>{html.escape(clos_str)}</b></td>"
            f"<td><b>{html.escape(cr.key)}</b>: {html.escape(cr.label)}</td>"
            f"<td class='c'>{html.escape(pct_str)}</td>"
            f"<td>{html.escape(tot_txt)}</td>"
            f"<td>{html.escape(kha_txt)}</td>"
            f"<td>{html.escape(tb_txt)}</td>"
            f"<td>{html.escape(yeu_txt)}</td>"
            "<td class='c'>….</td>"
            "</tr>"
        )
    return "\n".join(rows_html)


def export_rubric_pdf(batch: dict[str, Any]) -> bytes:
    """Generate print-ready A4 PDF matching Golden '[CODE] Rubric HP ...pdf' via PyMuPDF Story."""
    preset = resolve_course_preset(batch["course_code"], batch.get("course_preset"))
    cls = html.escape(str(batch.get("class_code", "")))
    lect = html.escape(str(batch.get("lecturer_name", "")))
    sem = html.escape(str(batch.get("semester", "1A")))
    ay = html.escape(str(batch.get("academic_year", "2026-2027")))

    clo_items = "\n".join(
        f"<li><b>{html.escape(c.code)}</b> (<i>{round(c.weight * 100, 1):g}% — tối đa {c.max_point:g}đ</i>): {html.escape(c.description)}</li>"
        for c in preset.clos
    )

    overview_rows = []
    for cr in preset.criteria:
        clos_str = ", ".join(cr.clo_splits.keys()) or "Ngoài CLO"
        comp_txt = f"Đánh giá quá trình ({int(round(preset.qt_weight * 100))}%)" if cr.component == "QT" else f"Thi kết thúc học phần ({int(round(preset.ck_weight * 100))}%)"
        overview_rows.append(
            "<tr>"
            f"<td><b>{html.escape(clos_str)}</b></td>"
            f"<td>{html.escape(comp_txt)}</td>"
            f"<td>{html.escape(cr.key)} – {html.escape(cr.label)}</td>"
            f"<td class='c'>{round(cr.weight_hp * 100, 1):g}%</td>"
            f"<td>{html.escape(assessment_tool_name(cr))}</td>"
            f"<td class='c'>{cr.max_raw:g}</td>"
            "</tr>"
        )

    qt_rows_html = _criterion_table_rows_html(preset.criteria, "QT")
    ck_rows_html = _criterion_table_rows_html(preset.criteria, "CK") if preset.has_ck else ""

    ck_section_html = ""
    if ck_rows_html:
        ck_section_html = f"""
        <h3>3.2. Rubric chi tiết – Thi kết thúc học phần ({int(round(preset.ck_weight * 100))}%)</h3>
        <table>
          <thead>
            <tr>
              <th style="width:9%">CĐR</th>
              <th style="width:19%">Tiêu chí</th>
              <th style="width:7%">Tỷ lệ</th>
              <th style="width:15%">Tốt (10 – 9)</th>
              <th style="width:15%">Khá (8.9 – 7)</th>
              <th style="width:15%">Trung bình (6.9 – 5)</th>
              <th style="width:13%">Yếu (&lt; 5)</th>
              <th style="width:7%">Điểm</th>
            </tr>
          </thead>
          <tbody>{ck_rows_html}</tbody>
        </table>
        """

    resolved = _resolve_vn_fonts()
    fonts_dir = resolved[0] if resolved else None
    font_files = resolved[1] if resolved else None
    archive = pymupdf.Archive(str(fonts_dir)) if fonts_dir else None
    font_css = (
        f"@font-face {{ font-family: 'VNSerif'; src: url('{font_files['serif_reg']}'); font-weight: normal; }}\n"
        f"@font-face {{ font-family: 'VNSerif'; src: url('{font_files['serif_bold']}'); font-weight: bold; }}\n"
        "body { font-family: 'VNSerif', serif; font-size: 9.5pt; color: #1a202c; line-height: 1.35; }\n"
        if fonts_dir and font_files
        else "body { font-family: sans-serif; font-size: 9.5pt; color: #1a202c; line-height: 1.35; }\n"
    )
    user_css = (
        font_css
        + """
        h1 { text-align: center; font-size: 14pt; color: #1f4e79; margin: 0 0 4pt 0; }
        .sub { text-align: center; font-size: 11pt; font-weight: bold; margin: 0 0 10pt 0; }
        h2 { font-size: 11pt; color: #1f4e79; margin: 10pt 0 4pt 0; }
        h3 { font-size: 10pt; color: #1f4e79; margin: 8pt 0 4pt 0; }
        ul { margin: 2pt 0 6pt 14pt; padding: 0; }
        li { margin-bottom: 2pt; }
        table { border-collapse: collapse; width: 100%; margin: 4pt 0 8pt 0; }
        th { background-color: #1f4e79; color: #ffffff; border: 0.6pt solid #2d3748; padding: 4pt; font-size: 8.5pt; text-align: center; }
        td { border: 0.6pt solid #4a5568; padding: 3.5pt 4pt; font-size: 8.5pt; vertical-align: top; }
        .c { text-align: center; }
        .meta { margin: 4pt 0 6pt 0; font-size: 9pt; }
        """
    )

    logo_path = Path(__file__).resolve().parents[1] / "shared" / "assets" / "hutech_logo.png"
    logo_html = ""
    if logo_path.exists():
        b64_logo = base64.b64encode(logo_path.read_bytes()).decode("ascii")
        logo_html = f'<img src="data:image/png;base64,{b64_logo}" style="height:38pt;display:block;margin:0 auto 6pt auto;"/>'

    doc_html = f"""
    <html><body>
      {logo_html}
      <h1>RUBRIC ĐÁNH GIÁ HỌC PHẦN</h1>
      <p class="sub">{html.escape(preset.name)} ({html.escape(preset.code)})</p>
      <h2>1. Chuẩn đầu ra học phần (CLO)</h2>
      <ul>{clo_items}</ul>

      <h2>2. Rubric tổng thể</h2>
      <table>
        <thead>
          <tr>
            <th style="width:11%">CĐR (CLO)</th>
            <th style="width:21%">Thành phần đánh giá</th>
            <th style="width:28%">Tiêu chí / Bài đánh giá</th>
            <th style="width:10%">Trọng số HP</th>
            <th style="width:20%">Công cụ đánh giá</th>
            <th style="width:10%">Thang điểm</th>
          </tr>
        </thead>
        <tbody>{"".join(overview_rows)}</tbody>
      </table>

      <h2>3. Rubric chi tiết</h2>
      <div class="meta">
        <b>Giảng viên:</b> {lect or '………………………………'} &nbsp;|&nbsp;
        <b>Khoa/Viện:</b> Công nghệ Thông tin &nbsp;|&nbsp;
        <b>Lớp:</b> {cls or '…………'} &nbsp;|&nbsp;
        <b>Học kỳ:</b> {sem} – <b>Năm học:</b> {ay}
      </div>

      <h3>3.1. Rubric chi tiết – Đánh giá quá trình ({int(round(preset.qt_weight * 100))}%)</h3>
      <table>
        <thead>
          <tr>
            <th style="width:9%">CĐR</th>
            <th style="width:19%">Tiêu chí</th>
            <th style="width:7%">Tỷ lệ</th>
            <th style="width:15%">Tốt (10 – 9)</th>
            <th style="width:15%">Khá (8.9 – 7)</th>
            <th style="width:15%">Trung bình (6.9 – 5)</th>
            <th style="width:13%">Yếu (&lt; 5)</th>
            <th style="width:7%">Điểm</th>
          </tr>
        </thead>
        <tbody>{qt_rows_html}</tbody>
      </table>
      {ck_section_html}
    </body></html>
    """

    story = pymupdf.Story(html=doc_html, user_css=user_css, archive=archive)
    buf = io.BytesIO()
    writer = pymupdf.DocumentWriter(buf)
    mediabox = pymupdf.paper_rect("a4")
    where = mediabox + (36, 36, -36, -36)
    more = 1
    while more:
        dev = writer.begin_page(mediabox)
        more, _ = story.place(where)
        story.draw(dev)
        writer.end_page()
    writer.close()

    pdf_doc = pymupdf.open(stream=buf.getvalue(), filetype="pdf")
    if fonts_dir:
        pdf_doc.subset_fonts()
    out_bytes = pdf_doc.tobytes(garbage=4, deflate=True)
    pdf_doc.close()
    return out_bytes
