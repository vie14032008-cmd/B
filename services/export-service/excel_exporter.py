"""Excel Exporter for all 5 QT06 workbooks (TinhDiemCLO, BM02b, BM04, BM05a,b, BM06) across all 4 courses."""

from __future__ import annotations

import io
import os
import re
from copy import copy
from functools import lru_cache
from pathlib import Path
from typing import Any

import openpyxl
from openpyxl.cell.cell import MergedCell
from openpyxl.chart import BarChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

from services.shared.course_presets import resolve_course_preset

_THIN_SIDE = Side(border_style="thin", color="BFBFBF")
_GRID_BORDER = Border(left=_THIN_SIDE, right=_THIN_SIDE, top=_THIN_SIDE, bottom=_THIN_SIDE)
_HEADER_FILL = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
_SUBHEADER_FILL = PatternFill(start_color="D9E1F2", end_color="D9E1F2", fill_type="solid")
_ZEBRA_FILL = PatternFill(start_color="F7FAFC", end_color="F7FAFC", fill_type="solid")
_CLO_TINT_FILL = PatternFill(start_color="EDF2F8", end_color="EDF2F8", fill_type="solid")
_SUMMARY_FILL = PatternFill(start_color="FFF8E1", end_color="FFF8E1", fill_type="solid")
_TITLE_FONT = Font(name="Times New Roman", bold=True, size=13, color="1F4E78")
_SUBTITLE_FONT = Font(name="Times New Roman", italic=True, size=11, color="333333")
_HEADER_FONT = Font(name="Times New Roman", bold=True, size=10.5, color="FFFFFF")
_DATA_FONT = Font(name="Times New Roman", size=11, color="111111")
_DATA_BOLD_FONT = Font(name="Times New Roman", bold=True, size=11, color="111111")
_NOTE_FONT = Font(name="Times New Roman", italic=True, size=10, color="444444")


def _configure_a4_print(ws, landscape: bool = True) -> None:
    ws.page_setup.orientation = ws.ORIENTATION_LANDSCAPE if landscape else ws.ORIENTATION_PORTRAIT
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0


def get_templates_dir() -> Path:
    env_dir = os.environ.get("QT06_TEMPLATES_DIR")
    if env_dir:
        return Path(env_dir)
    return Path(__file__).resolve().parents[2] / "Project" / "excel_templates"


@lru_cache(maxsize=16)
def _load_template_bytes(path_str: str) -> bytes:
    """Cache raw Excel template bytes in memory to eliminate repeated disk I/O."""
    return Path(path_str).read_bytes()


def _open_template_workbook(filename: str) -> openpyxl.Workbook:
    tpl = get_templates_dir() / filename
    wb = openpyxl.load_workbook(io.BytesIO(_load_template_bytes(str(tpl))))
    _strip_external_links(wb)
    return wb


def _save_and_close(wb: openpyxl.Workbook) -> bytes:
    buf = io.BytesIO()
    try:
        wb.save(buf)
        return buf.getvalue()
    finally:
        wb.close()


def _strip_external_links(wb: openpyxl.Workbook) -> None:
    if hasattr(wb, "_external_links"):
        wb._external_links = []


def _clear_cell_safe(ws, row: int, col: int) -> None:
    cell = ws.cell(row, col)
    if not isinstance(cell, MergedCell):
        cell.value = None


def _copy_row_style(ws, src_row: int, dst_row: int, max_col: int) -> None:
    if src_row in ws.row_dimensions and ws.row_dimensions[src_row].height is not None:
        ws.row_dimensions[dst_row].height = ws.row_dimensions[src_row].height
    for c in range(1, max_col + 1):
        src = ws.cell(src_row, c)
        dst = ws.cell(dst_row, c)
        if src.has_style:
            dst.font = copy(src.font)
            dst.fill = copy(src.fill)
            dst.border = copy(src.border)
            dst.alignment = copy(src.alignment)
            dst.number_format = src.number_format


def _resize_rows_preserving_merges(
    ws,
    start_row: int,
    needed: int,
    template_capacity: int,
    *,
    skip_vertical_inside: bool = False,
) -> int:
    """Resize a block of template rows while preserving and shifting every merged cell range cleanly."""
    template_end = start_row + template_capacity - 1
    delta = needed - template_capacity
    if delta == 0:
        return 0

    snapshot = [
        (rng.min_col, rng.min_row, rng.max_col, rng.max_row)
        for rng in list(ws.merged_cells.ranges)
    ]
    start_row_horizontal_patterns = [
        (c1, c2)
        for c1, r1, c2, r2 in snapshot
        if r1 == start_row and r2 == start_row
    ]

    for rng in list(ws.merged_cells.ranges):
        ws.unmerge_cells(str(rng))

    style_cols = max(ws.max_column, 26)
    if delta < 0:
        ws.delete_rows(start_row + needed, -delta)
    else:
        ws.insert_rows(start_row + template_capacity, delta)
        for r in range(start_row + template_capacity, start_row + needed):
            _copy_row_style(ws, start_row, r, style_cols)

    # Restore above-block merges, replicate start_row horizontal merges, and shift below-block merges
    restored: list[tuple[int, int, int, int]] = []
    for c1, r1, c2, r2 in snapshot:
        if r2 < start_row:
            restored.append((c1, r1, c2, r2))
        elif r1 > template_end:
            nr1, nr2 = r1 + delta, r2 + delta
            if nr1 >= 1 and nr2 >= nr1:
                restored.append((c1, nr1, c2, nr2))
        elif r1 == r2:
            # Handled via start_row_horizontal_patterns across 0..needed-1
            continue
        elif not skip_vertical_inside and r1 >= start_row and r2 <= template_end:
            new_r2 = min(start_row + max(needed, 1) - 1, r2 + delta)
            if new_r2 > r1 and needed > 0:
                restored.append((c1, r1, c2, new_r2))

    for r in range(start_row, start_row + needed):
        for c1, c2 in start_row_horizontal_patterns:
            restored.append((c1, r, c2, r))

    for c1, r1, c2, r2 in restored:
        try:
            ws.merge_cells(start_row=r1, start_column=c1, end_row=r2, end_column=c2)
        except Exception:
            pass

    return delta


_CELL_REF_RE = re.compile(r"(?<![A-Za-z0-9_])(\$?[A-Z]{1,3}\$?)(\d+)")


def _shift_formula_rows(formula: str, threshold_row: int, delta: int) -> str:
    if not formula or delta == 0:
        return formula

    def _repl(match: re.Match[str]) -> str:
        col_part, row_str = match.group(1), match.group(2)
        row_num = int(row_str)
        if row_num >= threshold_row:
            return f"{col_part}{max(1, row_num + delta)}"
        return match.group(0)

    return _CELL_REF_RE.sub(_repl, formula)


def _shift_sheet_chart_refs(ws, threshold_row: int, delta: int) -> None:
    if delta == 0:
        return
    for ch in getattr(ws, "_charts", []):
        for ser in getattr(ch, "series", []):
            val = getattr(ser, "val", None)
            if val is not None and getattr(val, "numRef", None) is not None and val.numRef.f:
                val.numRef.f = _shift_formula_rows(val.numRef.f, threshold_row, delta)
            cat = getattr(ser, "cat", None)
            if cat is not None:
                if getattr(cat, "numRef", None) is not None and cat.numRef.f:
                    cat.numRef.f = _shift_formula_rows(cat.numRef.f, threshold_row, delta)
                if getattr(cat, "strRef", None) is not None and cat.strRef.f:
                    cat.strRef.f = _shift_formula_rows(cat.strRef.f, threshold_row, delta)


def _effective_values(st: dict[str, Any]) -> dict[str, float]:
    rec = st.get("reconciled_values") or {}
    return {
        "QT": float(rec.get("QT", st.get("calc_qt") or 0.0)),
        "CK": float(rec.get("CK", st.get("calc_ck") or 0.0)),
        "HP": float(rec.get("HP", st.get("calc_total") or 0.0)),
    }


def _clo_formula_term(crit, clo_code: str, cell_ref: str) -> str:
    rat = crit.clo_rational_splits.get(clo_code)
    if rat and len(rat) == 2 and rat[1]:
        return f"{cell_ref}*{rat[0]}/{rat[1]}"
    return f"{cell_ref}*{crit.clo_splits[clo_code]}"


def _populate_tinh_clo_component_sheet(
    ws,
    title: str,
    subtitle: str,
    comp_label: str,
    criteria: list[Any],
    clos: list[Any],
    students: list[dict[str, Any]],
) -> tuple[str, dict[str, str]]:
    """Populate Bang1_QT or Bang2_CK with criterion scores, MROUND subtotal formula, and per-CLO live formulas."""
    ws["A1"] = title
    ws["A1"].font = _TITLE_FONT
    ws["A2"] = subtitle
    ws["A2"].font = _SUBTITLE_FONT

    ws.cell(4, 1, "STT")
    ws.cell(4, 2, "MSSV")
    ws.cell(4, 3, "Họ và")
    ws.cell(4, 4, "Tên")
    for idx, crit in enumerate(criteria, start=5):
        clos_str = ", ".join(crit.clo_splits.keys()) or "Ngoài CLO"
        ws.cell(4, idx, f"{crit.key} - {crit.label} ({int(round(crit.weight_hp * 100))}%)\n{clos_str}")
    comp_col = 5 + len(criteria)
    ws.cell(4, comp_col, f"Điểm {comp_label}\n(MROUND 0.5)")

    active_clos = [
        clo for clo in clos if any(clo.code in crit.clo_splits for crit in criteria)
    ]
    comp_clo_cols: dict[str, str] = {}
    for offset, clo in enumerate(active_clos, start=1):
        c_col = comp_col + offset
        comp_clo_cols[clo.code] = openpyxl.utils.get_column_letter(c_col)
        terms = [
            f"{crit.key}×{crit.clo_splits[clo.code]:g}"
            for crit in criteria
            if clo.code in crit.clo_splits
        ]
        formula_hint = " + ".join(terms[:3]) + (" + …" if len(terms) > 3 else "")
        ws.cell(4, c_col, f"{clo.code}\n= {formula_hint}" if formula_hint else f"{clo.code}\n(từ {comp_label})")

    max_col = comp_col + len(active_clos)
    ws.row_dimensions[4].height = 44
    for c_i in range(1, max_col + 1):
        cell = ws.cell(4, c_i)
        cell.font = _HEADER_FONT
        cell.fill = _HEADER_FILL
        cell.border = _GRID_BORDER
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    is_additive = any(c.scoring_mode == "additive" for c in criteria)
    for s_idx, st in enumerate(students):
        r = 5 + s_idx
        ws.row_dimensions[r].height = 20
        ws.cell(r, 1, s_idx + 1)
        c_sid = ws.cell(r, 2, str(st["student_id"]))
        c_sid.number_format = "@"
        ws.cell(r, 3, st["last_name"])
        ws.cell(r, 4, st["first_name"])
        raw = st.get("raw_scores", {})

        for c_offset, crit in enumerate(criteria):
            col_i = 5 + c_offset
            c_sc = ws.cell(r, col_i, raw.get(crit.key) or 0.0)
            c_sc.number_format = "0.0"

        if not criteria:
            c_comp = ws.cell(r, comp_col, 0)
        elif is_additive:
            first_l = openpyxl.utils.get_column_letter(5)
            last_l = openpyxl.utils.get_column_letter(5 + len(criteria) - 1)
            c_comp = ws.cell(r, comp_col, f"=MROUND(SUM({first_l}{r}:{last_l}{r}),0.5)")
        else:
            terms = [
                f"{openpyxl.utils.get_column_letter(5 + c_offset)}{r}*{crit.weight_in_component}"
                for c_offset, crit in enumerate(criteria)
            ]
            c_comp = ws.cell(r, comp_col, f"=MROUND({'+'.join(terms)},0.5)")
        c_comp.number_format = "0.0"

        for offset, clo in enumerate(active_clos, start=1):
            c_col = comp_col + offset
            clo_terms = [
                _clo_formula_term(
                    crit,
                    clo.code,
                    f"{openpyxl.utils.get_column_letter(5 + c_offset)}{r}",
                )
                for c_offset, crit in enumerate(criteria)
                if clo.code in crit.clo_splits
            ]
            c_clo = ws.cell(r, c_col, f"={'+'.join(clo_terms)}" if clo_terms else 0)
            c_clo.number_format = "0.00"

        for c_i in range(1, max_col + 1):
            cell = ws.cell(r, c_i)
            cell.border = _GRID_BORDER
            cell.font = _DATA_BOLD_FONT if c_i == comp_col else _DATA_FONT
            cell.alignment = Alignment(
                horizontal="left" if c_i in (3, 4) else "center",
                vertical="center",
            )
            if c_i >= comp_col:
                cell.fill = _CLO_TINT_FILL
            elif s_idx % 2 == 1:
                cell.fill = _ZEBRA_FILL

    ws.column_dimensions["A"].width = 6
    ws.column_dimensions["B"].width = 15
    ws.column_dimensions["C"].width = 20
    ws.column_dimensions["D"].width = 12
    for c_i in range(5, max_col + 1):
        col_l = openpyxl.utils.get_column_letter(c_i)
        ws.column_dimensions[col_l].width = 13 if c_i == comp_col else 11.5
    _configure_a4_print(ws, landscape=True)
    return openpyxl.utils.get_column_letter(comp_col), comp_clo_cols


def export_tinh_clo(batch: dict[str, Any]) -> bytes:
    """Generate TinhDiemCLO workbook (Bang1_QT, Bang2_CK if has_ck, TongHop_CLO) with live cross-sheet formulas."""
    wb = openpyxl.Workbook()
    preset = resolve_course_preset(batch["course_code"], batch.get("course_preset"))
    students = batch.get("students", [])
    n = len(students)

    qt_criteria = [c for c in preset.criteria if c.component == "QT"]
    qt_col_l, qt_clo_cols = _populate_tinh_clo_component_sheet(
        wb.active,
        f"BẢNG 1 – ĐIỂM CLO TỪ ĐIỂM QUÁ TRÌNH ({preset.code})",
        f"Học phần: {preset.name} – Lớp {batch['class_code']} – Nhóm {batch.get('group_code', '01')} – GV: {batch.get('lecturer_name', '')}",
        "QT",
        qt_criteria,
        preset.clos,
        students,
    )
    wb.active.title = "Bang1_QT"

    ck_criteria = [c for c in preset.criteria if c.component == "CK"]
    ck_col_l = ""
    ck_clo_cols: dict[str, str] = {}
    if preset.has_ck and ck_criteria:
        ws2 = wb.create_sheet("Bang2_CK")
        ck_col_l, ck_clo_cols = _populate_tinh_clo_component_sheet(
            ws2,
            f"BẢNG 2 – ĐIỂM CLO TỪ ĐIỂM CUỐI KỲ ({preset.code})",
            f"Học phần: {preset.name} – Lớp {batch['class_code']} – Năm học {batch.get('academic_year', '2026-2027')}",
            "CK",
            ck_criteria,
            preset.clos,
            students,
        )

    # Sheet 3: TongHop_CLO
    ws_th = wb.create_sheet("TongHop_CLO")
    ws_th["A1"] = f"TỔNG HỢP ĐIỂM CLO TỪ BẢNG 1 VÀ BẢNG 2 ({preset.code})"
    ws_th["A1"].font = _TITLE_FONT
    ws_th["A2"] = f"Học phần: {preset.name} – Lớp {batch['class_code']} – Năm học {batch.get('academic_year', '2026-2027')} – GV: {batch.get('lecturer_name', '')}"
    ws_th["A2"].font = _SUBTITLE_FONT
    ws_th.cell(4, 1, "STT")
    ws_th.cell(4, 2, "MSSV")
    ws_th.cell(4, 3, "Họ và")
    ws_th.cell(4, 4, "Tên")

    clo_count = len(preset.clos)
    for idx, clo in enumerate(preset.clos, start=5):
        ws_th.cell(4, idx, f"{clo.code}\n{int(round(clo.weight * 100))}% ({idx - 4})")
    sum_col = 5 + clo_count
    check_col = sum_col + 1
    hp_col = sum_col + 2
    hp_mround_col = sum_col + 3
    diff_col = sum_col + 4

    ws_th.cell(4, sum_col, "Tổng CLO")
    ws_th.cell(4, check_col, "Kiểm tra\n(chưa làm tròn)")
    ws_th.cell(4, hp_col, "Điểm HP\n(ROUND 0.1)")
    ws_th.cell(4, hp_mround_col, "Điểm HP\n(MROUND 0.5)")
    ws_th.cell(4, diff_col, "Lệch")
    ws_th.row_dimensions[4].height = 36
    for c_i in range(1, diff_col + 1):
        cell = ws_th.cell(4, c_i)
        cell.font = _HEADER_FONT
        cell.fill = _HEADER_FILL
        cell.border = _GRID_BORDER
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    sum_l = openpyxl.utils.get_column_letter(sum_col)
    check_l = openpyxl.utils.get_column_letter(check_col)
    hp_mround_l = openpyxl.utils.get_column_letter(hp_mround_col)
    first_clo_l = openpyxl.utils.get_column_letter(5)
    last_clo_l = openpyxl.utils.get_column_letter(5 + clo_count - 1) if clo_count > 0 else "E"

    for s_idx, st in enumerate(students):
        r = 5 + s_idx
        ws_th.row_dimensions[r].height = 20
        ws_th.cell(r, 1, s_idx + 1)
        c_sid = ws_th.cell(r, 2, str(st["student_id"]))
        c_sid.number_format = "@"
        ws_th.cell(r, 3, st["last_name"])
        ws_th.cell(r, 4, st["first_name"])
        for idx, clo in enumerate(preset.clos, start=5):
            parts = []
            if clo.code in qt_clo_cols:
                parts.append(f"Bang1_QT!{qt_clo_cols[clo.code]}{r}")
            if clo.code in ck_clo_cols:
                parts.append(f"Bang2_CK!{ck_clo_cols[clo.code]}{r}")
            c_cl = ws_th.cell(r, idx, f"={'+'.join(parts)}" if parts else 0)
            c_cl.number_format = "0.00"
        c_sum = ws_th.cell(r, sum_col, f"=SUM({first_clo_l}{r}:{last_clo_l}{r})" if clo_count > 0 else 0)
        c_sum.number_format = "0.00"
        c_chk = ws_th.cell(r, check_col, f"={sum_l}{r}")
        c_chk.number_format = "0.00"
        if preset.has_ck and ck_criteria and ck_col_l:
            c_hp = ws_th.cell(r, hp_col, f"=ROUND(Bang1_QT!{qt_col_l}{r}*{preset.qt_weight}+Bang2_CK!{ck_col_l}{r}*{preset.ck_weight},1)")
            c_hpm = ws_th.cell(r, hp_mround_col, f"=MROUND(Bang1_QT!{qt_col_l}{r}*{preset.qt_weight}+Bang2_CK!{ck_col_l}{r}*{preset.ck_weight},0.5)")
        else:
            c_hp = ws_th.cell(r, hp_col, f"=ROUND(Bang1_QT!{qt_col_l}{r},1)")
            c_hpm = ws_th.cell(r, hp_mround_col, f"=Bang1_QT!{qt_col_l}{r}")
        c_hp.number_format = "0.0"
        c_hpm.number_format = "0.0"
        c_dif = ws_th.cell(r, diff_col, f"={check_l}{r}-{hp_mround_l}{r}")
        c_dif.number_format = "0.00"

        for c_i in range(1, diff_col + 1):
            cell = ws_th.cell(r, c_i)
            cell.border = _GRID_BORDER
            cell.font = _DATA_BOLD_FONT if c_i in (sum_col, hp_col, hp_mround_col) else _DATA_FONT
            cell.alignment = Alignment(
                horizontal="left" if c_i in (3, 4) else "center",
                vertical="center",
            )
            if 5 <= c_i < sum_col:
                cell.fill = _CLO_TINT_FILL
            elif s_idx % 2 == 1:
                cell.fill = _ZEBRA_FILL

    # Summary block preserving exact row anchor base = 5 + n + 1
    base = 5 + n + 1
    last_r = 5 + n - 1
    summary_labels = [
        (base, "Điểm tối đa của CLO"),
        (base + 1, "Ngưỡng đạt (60% điểm tối đa)"),
        (base + 2, "Số SV đạt CLO"),
        (base + 3, "Tổng số SV lấy mẫu"),
        (base + 4, "Tỉ lệ SV đạt CLO"),
        (base + 5, "Kết luận (tiêu chuẩn 70%)"),
    ]
    for sr, slabel in summary_labels:
        ws_th.row_dimensions[sr].height = 21
        lbl_cell = ws_th.cell(sr, 3, slabel)
        lbl_cell.font = _DATA_BOLD_FONT
        lbl_cell.fill = _SUMMARY_FILL
        lbl_cell.border = _GRID_BORDER
        lbl_cell.alignment = Alignment(horizontal="left", vertical="center")
        d_pad = ws_th.cell(sr, 4)
        d_pad.fill = _SUMMARY_FILL
        d_pad.border = _GRID_BORDER

    c_note_hdr = ws_th.cell(base + 7, 1, "Ghi chú:")
    c_note_hdr.font = _DATA_BOLD_FONT
    c_note_txt = ws_th.cell(base + 8, 1, '- Cột "Lệch" = Tổng CLO − Điểm HP (MROUND 0.5); phản ánh sai số do làm tròn kép từng thành phần.')
    c_note_txt.font = _NOTE_FONT

    for idx, clo in enumerate(preset.clos, start=5):
        col_l = openpyxl.utils.get_column_letter(idx)
        c0 = ws_th.cell(base, idx, clo.max_point)
        c0.number_format = "0.00"
        c1 = ws_th.cell(base + 1, idx, f"={col_l}{base}*0.6")
        c1.number_format = "0.00"
        c2 = ws_th.cell(base + 2, idx, f'=COUNTIF({col_l}5:{col_l}{last_r},">="&{col_l}{base+1})' if n > 0 else 0)
        c2.number_format = "0"
        c3 = ws_th.cell(base + 3, idx, f"=COUNTA(B5:B{last_r})" if n > 0 else 0)
        c3.number_format = "0"
        c4 = ws_th.cell(base + 4, idx, f'=IFERROR({col_l}{base+2}/{col_l}{base+3},0)')
        c4.number_format = "0.0%"
        c5 = ws_th.cell(base + 5, idx, f'=IF({col_l}{base+4}>=0.7,"Đạt","Không đạt")')
        for sr_c in (c0, c1, c2, c3, c4, c5):
            sr_c.font = _DATA_BOLD_FONT if sr_c in (c4, c5) else _DATA_FONT
            sr_c.fill = _SUMMARY_FILL if sr_c in (c4, c5) else _SUBHEADER_FILL
            sr_c.border = _GRID_BORDER
            sr_c.alignment = Alignment(horizontal="center", vertical="center")

    ws_th.column_dimensions["A"].width = 6
    ws_th.column_dimensions["B"].width = 15
    ws_th.column_dimensions["C"].width = 28
    ws_th.column_dimensions["D"].width = 12
    for c_i in range(5, diff_col + 1):
        col_l = openpyxl.utils.get_column_letter(c_i)
        ws_th.column_dimensions[col_l].width = 13.5 if c_i >= sum_col else 11.5

    if clo_count > 0:
        chart = BarChart()
        chart.type = "col"
        chart.style = 10
        chart.title = f"Mức độ đạt chuẩn đầu ra học phần ({preset.code})"
        chart.y_axis.title = "Tỉ lệ SV đạt (%)"
        chart.y_axis.scaling.min = 0.0
        chart.y_axis.scaling.max = 1.0
        chart.legend = None
        data_ref = Reference(ws_th, min_col=5, min_row=base + 4, max_col=4 + clo_count, max_row=base + 4)
        cats_ref = Reference(ws_th, min_col=5, min_row=4, max_col=4 + clo_count, max_row=4)
        chart.add_data(data_ref, from_rows=True, titles_from_data=False)
        chart.set_categories(cats_ref)
        chart.width = 16
        chart.height = 9.5
        ws_th.add_chart(chart, f"A{base + 10}")

    _configure_a4_print(ws_th, landscape=True)
    return _save_and_close(wb)


def export_bm02b(batch: dict[str, Any]) -> bytes:
    """Generate BM02b (Kế hoạch đánh giá CĐR CTĐT) supporting dynamic CLO/PLO rows."""
    wb = _open_template_workbook("2024_BM02b_QT06_DBCL_KH danh gia CDR CTDT.xlsx")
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

    # Unmerge sample PLO grouping merge (e.g. A13:A14) so each mapping row can store its own PLO code
    for rng in list(ws.merged_cells.ranges):
        if rng.min_row >= 13 and rng.max_row <= 16:
            ws.unmerge_cells(str(rng))
    _resize_rows_preserving_merges(ws, 13, len(mappings), 4, skip_vertical_inside=True)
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
        ws.cell(r, 10, batch.get('class_code', ''))
        ws.cell(r, 11, batch.get('lecturer_name', ''))
        ws.cell(r, 12, "Khoa CNTT")

    _configure_a4_print(ws, landscape=True)
    return _save_and_close(wb)


def export_bm04(batch: dict[str, Any]) -> bytes:
    """Generate BM04 (Tổng hợp KTDG đáp ứng CĐR HP) dynamically preserving all template merges."""
    wb = _open_template_workbook("2024_BM04_QT06_DBCL_Tong hop KTDG dap ung CDR HP.xlsx")
    ws = wb["Sheet1"]
    preset = resolve_course_preset(batch["course_code"], batch.get("course_preset"))

    ws["A3"] = "KHOA CÔNG NGHỆ THÔNG TIN"
    ws["A8"] = f"Học phần: {preset.name}"
    ws["G8"] = f"Mã học phần: {preset.code}"
    ws["A9"] = f"Năm học: {batch.get('academic_year', '2026-2027')}"
    ws["G9"] = f"Học kỳ: {batch.get('semester', '1A')}"
    ws["A10"] = f"Giảng viên: {batch.get('lecturer_name', '')}"

    # Dynamically widen or preserve CLO contribution header span I13:P13 without touching template merges elsewhere
    clo_count = max(1, len(preset.clos))
    last_clo_end_col = 8 + 2 * max(3, clo_count)
    for rng in list(ws.merged_cells.ranges):
        if rng.min_row == 13 and rng.max_row == 13 and rng.min_col == 9:
            ws.unmerge_cells(str(rng))
            ws.merge_cells(start_row=13, start_column=9, end_row=13, end_column=last_clo_end_col)
            break

    clo_col_map: dict[str, tuple[int, int]] = {}
    for i, clo in enumerate(preset.clos):
        x_col = 9 + 2 * i
        w_col = 10 + 2 * i
        clo_col_map[clo.code] = (x_col, w_col)
        ws.cell(14, x_col, clo.code)
        ws.cell(14, w_col, "Tỉ trọng\n(%)")
    for extra_i in range(len(preset.clos), 4):
        _clear_cell_safe(ws, 14, 9 + 2 * extra_i)
        _clear_cell_safe(ws, 14, 10 + 2 * extra_i)

    criteria = preset.criteria
    # Template Table 1 has 4 rows (15..18) with B{r}:C{r} horizontal merges; resize preserving all merges
    delta = _resize_rows_preserving_merges(ws, 15, len(criteria), 4, skip_vertical_inside=True)
    for r in range(15, 15 + len(criteria)):
        for c in range(1, max(17, last_clo_end_col + 1)):
            _clear_cell_safe(ws, r, c)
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
    t2_rows = []
    for crit in criteria:
        for clo_code, split_w in crit.clo_splits.items():
            t2_rows.append((clo_code, crit.key, crit.component, split_w, crit.max_raw))
    _resize_rows_preserving_merges(ws, table2_start, len(t2_rows), 4, skip_vertical_inside=True)
    for r in range(table2_start, table2_start + len(t2_rows)):
        for c in range(1, 8):
            _clear_cell_safe(ws, r, c)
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

    _configure_a4_print(ws, landscape=True)
    return _save_and_close(wb)


def export_bm05ab(batch: dict[str, Any]) -> bytes:
    """Generate BM05a,b supporting all courses with live formulas, preserved merges, and shifted charts."""
    wb = _open_template_workbook("2024_BM05a,b_QT06_DBCL_Tong hop du lieu diem cac bai KTDG HP.xlsx")

    preset = resolve_course_preset(batch["course_code"], batch.get("course_preset"))
    students = batch.get("students", [])
    n = len(students)

    # --- Sheet BM05a ---
    ws_a = wb["BM05a"]
    ws_a["A3"] = "KHOA CÔNG NGHỆ THÔNG TIN"
    ws_a["A8"] = f"Học phần: {preset.name}     Mã học phần: {preset.code}     Nhóm: {batch.get('group_code', '01')}     Lớp: {batch.get('class_code', '')}"
    ws_a["A9"] = f"Năm học: {batch.get('academic_year', '2026-2027')}     Học kỳ: {batch.get('semester', '1A')}"
    ws_a["A10"] = f"Giảng viên: {batch.get('lecturer_name', '')}"

    # Write CLO1..CLO3 into merged rows 12..14 (appending CLO4+ cleanly without touching A16='Viết tắt:')
    for r in range(12, 15):
        _clear_cell_safe(ws_a, r, 1)
        _clear_cell_safe(ws_a, r, 2)
    for idx, clo in enumerate(preset.clos[:3], start=12):
        ws_a.cell(idx, 1, clo.code)
        desc = clo.description
        if idx == 14 and len(preset.clos) > 3:
            extra_txt = "; ".join(f"{c.code}: {c.description}" for c in preset.clos[3:])
            desc = f"{desc}; {extra_txt}"
        ws_a.cell(idx, 2, desc)

    # Only unmerge dynamic criterion header sub-ranges (cols >= 5, rows 23..27); keep A23:D27 & footer merges intact!
    for rng in list(ws_a.merged_cells.ranges):
        if rng.min_row >= 23 and rng.max_row <= 27 and rng.min_col >= 5:
            ws_a.unmerge_cells(str(rng))
    _clear_cell_safe(ws_a, 20, 14)  # N20
    for r in range(23, 28):
        for c in range(5, 19):
            _clear_cell_safe(ws_a, r, c)
    for c in range(1, 19):
        _clear_cell_safe(ws_a, 28, c)

    criteria = preset.criteria
    orig_max_col = max(ws_a.max_column, 18)
    crit_start_col = 5
    qt_col = crit_start_col + len(criteria)
    ck_col = qt_col + 1
    tot_col = qt_col + 2

    for idx, crit in enumerate(criteria):
        col = crit_start_col + idx
        ws_a.cell(23, col, crit.component)
        ws_a.cell(24, col, crit.key)
        ws_a.cell(25, col, crit.weight_hp)
        ws_a.cell(26, col, f"{crit.label} (/{int(crit.max_raw)})")
        ws_a.cell(27, col, ", ".join(crit.clo_splits.keys()) or "—")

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

    _resize_rows_preserving_merges(ws_a, 29, n, 30, skip_vertical_inside=True)
    for r in range(24, 29 + n):
        for c in range(tot_col + 1, orig_max_col + 1):
            _clear_cell_safe(ws_a, r, c)

    for s_idx, st in enumerate(students):
        r = 29 + s_idx
        eff = _effective_values(st)
        raw = st.get("raw_scores", {})
        rec = st.get("reconciled_values") or {}
        ws_a.cell(r, 1, s_idx + 1)
        c_sid = ws_a.cell(r, 2, str(st["student_id"]))
        c_sid.number_format = "@"
        ws_a.cell(r, 3, st["last_name"])
        ws_a.cell(r, 4, st["first_name"])
        for c_idx, crit in enumerate(criteria):
            ws_a.cell(r, crit_start_col + c_idx, raw.get(crit.key))
        ws_a.cell(r, qt_col, eff["QT"])
        ws_a.cell(r, ck_col, eff["CK"] if preset.has_ck else 0)
        if st.get("is_absent"):
            ws_a.cell(r, tot_col, "Vắng")
        elif "HP" in rec:
            ws_a.cell(r, tot_col, eff["HP"])
        elif preset.has_ck:
            ws_a.cell(r, tot_col, f"=ROUND({qt_l}{r}*{preset.qt_weight}+{ck_l}{r}*{preset.ck_weight},1)")
        else:
            ws_a.cell(r, tot_col, f"=ROUND({qt_l}{r},1)")

    ws_a.cell(29 + n + 1, 4, f"=COUNTA(B29:B{29 + n - 1})" if n > 0 else 0)

    # --- Sheet BM05b ---
    ws_b = wb["BM05b"]
    ws_b["A3"] = "KHOA CÔNG NGHỆ THÔNG TIN"
    ws_b["A7"] = "=BM05a!A8"
    ws_b["A8"] = "=BM05a!A9"
    ws_b["A9"] = "=BM05a!A10"

    # Keep row 14 (Xếp loại F..A) untouched; write CLO1..CLO3 into merged rows 11..13 (appending CLO4+ cleanly)
    for r in range(11, 14):
        _clear_cell_safe(ws_b, r, 1)
        _clear_cell_safe(ws_b, r, 2)
    for idx, clo in enumerate(preset.clos[:3], start=11):
        ws_b.cell(idx, 1, clo.code)
        desc = clo.description
        if idx == 13 and len(preset.clos) > 3:
            extra_txt = "; ".join(f"{c.code}: {c.description}" for c in preset.clos[3:])
            desc = f"{desc}; {extra_txt}"
        ws_b.cell(idx, 2, desc)

    delta_b = _resize_rows_preserving_merges(ws_b, 18, n, 31, skip_vertical_inside=True)
    _shift_sheet_chart_refs(ws_b, 49, delta_b)

    # Shift any remaining static formulas in shifted bottom blocks (>= 49 + delta_b)
    if delta_b != 0:
        for r in range(max(19, 49 + delta_b), ws_b.max_row + 1):
            for c in range(1, ws_b.max_column + 1):
                cell = ws_b.cell(r, c)
                if not isinstance(cell, MergedCell) and isinstance(cell.value, str) and cell.value.startswith("="):
                    val = _shift_formula_rows(cell.value, 49, delta_b)
                    val = val.replace("$A$48", f"$A${18 + n - 1}" if n > 0 else "1").replace("A48", f"A{18 + n - 1}" if n > 0 else "1")
                    cell.value = val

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

    # Rewrite shifted formulas in the summary grade table & 0.5-step histogram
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

    _configure_a4_print(ws_a, landscape=True)
    _configure_a4_print(ws_b, landscape=True)
    return _save_and_close(wb)


def _populate_generic_clo_sheet(
    ws,
    clo_code: str,
    clo_desc: str,
    clo_max_point: float,
    weight_pct: float,
    mapped_criteria_label: str,
    batch: dict[str, Any],
    students: list[dict[str, Any]],
) -> None:
    """Populate a BM06 single-CLO evaluation sheet dynamically while preserving template merges."""
    n = len(students)
    ws["A3"] = "KHOA CÔNG NGHỆ THÔNG TIN"
    ws["A9"] = f"{clo_code}:"
    ws["D9"] = clo_desc
    ws["D10"] = "70% người học đạt 60% điểm của các tiêu chí đáp ứng chuẩn đầu ra"
    ws["D11"] = batch.get("academic_year", "2026-2027")
    ws["F11"] = batch.get("semester", "1A")
    ws["D12"] = batch.get("course_name", batch["course_code"])
    ws["F12"] = batch["course_code"]
    ws["E14"] = mapped_criteria_label
    ws["E15"] = f"Tỉ trọng: {int(round(weight_pct * 100))}%"
    ws["D16"] = f"Điểm đạt {clo_code} (thang {clo_max_point})"
    ws["D17"] = clo_max_point
    ws["E17"] = 10

    _resize_rows_preserving_merges(ws, 18, n, 31)
    for idx, st in enumerate(students):
        r = 18 + idx
        clo_val = float(st.get("clo_scores", {}).get(clo_code, 0.0) or 0.0)
        norm_10 = round((clo_val / clo_max_point) * 10.0, 2) if clo_max_point > 0 else 0.0
        ws.cell(r, 1, idx + 1)
        ws.cell(r, 2, st["last_name"])
        ws.cell(r, 3, st["first_name"])
        ws.cell(r, 4, clo_val)
        ws.cell(r, 5, norm_10)

    base = 18 + n
    last_r = 18 + n - 1
    ws.cell(base + 3, 5, f"=COUNTA(B18:B{last_r})" if n > 0 else 0)
    ws.cell(base + 4, 5, 0.6)
    ws.cell(base + 5, 5, f"=E{base+4}*D17")
    ws.cell(base + 6, 5, f'=COUNTIF(D18:D{last_r},">="&E{base+5})' if n > 0 else 0)
    ws.cell(base + 7, 5, f'=IFERROR(E{base+6}/E{base+3},0)')
    ws.cell(base + 8, 5, f'=IF(E{base+7}>=0.7,"Đạt","Không đạt")')
    ws.cell(base + 14, 6, batch.get("lecturer_name", ""))


def export_bm06(batch: dict[str, Any]) -> bytes:
    """Generate BM06 dynamically supporting any number of CLOs (2..6+)."""
    wb = _open_template_workbook("2024_BM06_QT06_DBCL_Danh gia CDR HP.xlsx")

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
        mapped_labels = [
            f"{c.key} – {c.label}"
            for c in preset.criteria
            if clo.code in c.clo_splits
        ]
        mapped_criteria_label = ", ".join(mapped_labels) if mapped_labels else f"Tổng hợp đánh giá {clo.code}"
        _populate_generic_clo_sheet(
            ws_clo,
            clo.code,
            clo.description,
            clo.max_point,
            clo.weight,
            mapped_criteria_label,
            batch,
            students,
        )
        _configure_a4_print(ws_clo, landscape=False)

    return _save_and_close(wb)
