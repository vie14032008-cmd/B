"""Pure Decimal CLO Calculation Engine supporting arbitrary N CLOs, additive + weighted_10 modes, and 1-to-many splits."""

from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Optional

from services.shared.course_presets import get_course_preset, resolve_course_preset
from services.shared.schemas import (
    BatchSummaryDTO,
    CalculatedStudentDTO,
    CloSummaryItem,
    CoursePreset,
    ParsedStudentRecord,
)


def mround_half_step(value: Decimal, step: Decimal = Decimal("0.5")) -> Decimal:
    """Round non-negative Decimal to nearest multiple of `step` using ROUND_HALF_UP (matches Excel MROUND)."""
    return (value / step).quantize(Decimal("1"), rounding=ROUND_HALF_UP) * step


def round_one_decimal(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)


def quantize_4(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)


def score_to_letter_grade(score: Optional[Decimal], is_absent: bool = False) -> str:
    """HUTECH 9-level letter grade scale matching BM05b thresholds."""
    if is_absent or score is None:
        return "F"
    s = float(score)
    if s < 3.0:
        return "F"
    if s < 4.0:
        return "F+"
    if s < 4.8:
        return "D"
    if s < 5.5:
        return "D+"
    if s < 6.3:
        return "C"
    if s < 7.0:
        return "C+"
    if s < 7.8:
        return "B"
    if s < 8.5:
        return "B+"
    return "A"


def _compute_component_raw(
    criteria,
    raw_scores: dict[str, Optional[float]],
) -> Decimal:
    if not criteria:
        return Decimal("0")
    if any(c.scoring_mode == "additive" for c in criteria):
        total = Decimal("0")
        for c in criteria:
            v = raw_scores.get(c.key)
            if v is not None:
                total += Decimal(str(v))
        return total

    total = Decimal("0")
    for c in criteria:
        v = raw_scores.get(c.key)
        if v is not None:
            total += Decimal(str(c.weight_in_component)) * Decimal(str(v))
    return total


def calculate_student(
    preset: CoursePreset,
    record: ParsedStudentRecord,
) -> CalculatedStudentDTO:
    qt_criteria = [c for c in preset.criteria if c.component == "QT"]
    ck_criteria = [c for c in preset.criteria if c.component == "CK"]

    qt_raw = _compute_component_raw(qt_criteria, record.raw_scores)
    calc_qt = mround_half_step(qt_raw, Decimal("0.5"))

    if preset.has_ck and ck_criteria:
        ck_raw = _compute_component_raw(ck_criteria, record.raw_scores)
        calc_ck = mround_half_step(ck_raw, Decimal("0.5"))
        qt_w = Decimal(str(preset.qt_weight))
        ck_w = Decimal(str(preset.ck_weight))
        avg = calc_qt * qt_w + calc_ck * ck_w
        calc_total = round_one_decimal(avg)
        calc_total_mround = mround_half_step(avg, Decimal("0.5"))
    else:
        ck_raw = None
        calc_ck = None
        calc_total = round_one_decimal(calc_qt)
        calc_total_mround = calc_qt

    # Compute CLO scores using exact rational splits when available, else float weights via Decimal
    clo_totals: dict[str, Decimal] = {clo.code: Decimal("0") for clo in preset.clos}
    for c in preset.criteria:
        raw_val = record.raw_scores.get(c.key)
        val = Decimal(str(raw_val)) if raw_val is not None else Decimal("0")
        if c.clo_rational_splits:
            for clo_code, (num, den) in c.clo_rational_splits.items():
                if clo_code in clo_totals:
                    clo_totals[clo_code] += (val * Decimal(num)) / Decimal(den)
        else:
            for clo_code, w in c.clo_splits.items():
                if clo_code in clo_totals:
                    clo_totals[clo_code] += val * Decimal(str(w))

    clo_scores: dict[str, float] = {
        k: float(quantize_4(v)) for k, v in clo_totals.items()
    }

    # Helper sub-scores used by BM06 dual-assessment sheets
    if preset.code == "CMP6086":
        tc1 = Decimal(str(record.raw_scores.get("PRE_TC1") or 0))
        tc2 = Decimal(str(record.raw_scores.get("PRE_TC2") or 0))
        tc3 = Decimal(str(record.raw_scores.get("PRE_TC3") or 0))
        tc4 = Decimal(str(record.raw_scores.get("PRE_TC4") or 0))
        clo_scores["PRE_TOTAL"] = float(calc_ck) if calc_ck is not None else 0.0
        clo_scores["PRE_CLO2"] = float(quantize_4(Decimal("0.30") * tc1 + Decimal("0.30") * tc2))
        clo_scores["PRE_CLO3"] = float(quantize_4(Decimal("0.20") * tc3 + Decimal("0.20") * tc4))
    elif preset.code == "CMP1048":
        tc1 = Decimal(str(record.raw_scores.get("PRE_TC1") or 0))
        tc2 = Decimal(str(record.raw_scores.get("PRE_TC2") or 0))
        tc3 = Decimal(str(record.raw_scores.get("PRE_TC3") or 0))
        tc4 = Decimal(str(record.raw_scores.get("PRE_TC4") or 0))
        clo_scores["PRE_TOTAL"] = float(calc_ck) if calc_ck is not None else 0.0
        clo_scores["PRE_CLO2"] = float(quantize_4(Decimal("0.40") * tc1 + Decimal("0.20") * tc3))
        clo_scores["PRE_CLO3"] = float(quantize_4(Decimal("0.10") * tc2 + Decimal("0.20") * tc4))
        clo_scores["PRE_CLO4"] = float(quantize_4(Decimal("0.10") * tc1))

    ind_thresh = Decimal(str(preset.individual_threshold))
    clo_passed: dict[str, bool] = {}
    for clo in preset.clos:
        thresh_pt = quantize_4(Decimal(str(clo.max_point)) * ind_thresh)
        clo_passed[clo.code] = quantize_4(clo_totals[clo.code]) >= thresh_pt

    discrepancy_fields: list[str] = []
    if record.excel_qt is not None and abs(Decimal(str(record.excel_qt)) - calc_qt) > Decimal("0.001"):
        discrepancy_fields.append("QT")
    if preset.has_ck and calc_ck is not None and record.excel_ck is not None:
        if abs(Decimal(str(record.excel_ck)) - calc_ck) > Decimal("0.001"):
            discrepancy_fields.append("CK")
    if record.excel_total is not None and abs(Decimal(str(record.excel_total)) - calc_total) > Decimal("0.001"):
        discrepancy_fields.append("HP")

    letter = score_to_letter_grade(calc_total, is_absent=record.is_absent)

    return CalculatedStudentDTO(
        row_no=record.row_no,
        student_id=record.student_id,
        last_name=record.last_name,
        first_name=record.first_name,
        full_name=f"{record.last_name} {record.first_name}".strip(),
        class_name=record.class_name,
        raw_scores=record.raw_scores,
        source_cells=record.source_cells,
        absent_fields=record.absent_fields,
        is_absent=record.is_absent,
        excel_qt=record.excel_qt,
        excel_ck=record.excel_ck,
        excel_total=record.excel_total,
        calc_qt_raw=float(quantize_4(qt_raw)),
        calc_qt=float(calc_qt),
        calc_ck_raw=float(quantize_4(ck_raw)) if ck_raw is not None else None,
        calc_ck=float(calc_ck) if calc_ck is not None else None,
        calc_total=float(calc_total),
        calc_total_mround=float(calc_total_mround),
        letter_grade=letter,
        clo_scores=clo_scores,
        clo_passed=clo_passed,
        has_discrepancy=bool(discrepancy_fields),
        discrepancy_fields=discrepancy_fields,
        reconciled_values={},
    )


def calculate_batch(
    course_code: str,
    records: list[ParsedStudentRecord],
    preset: Optional[CoursePreset] = None,
) -> tuple[list[CalculatedStudentDTO], BatchSummaryDTO]:
    resolved_preset = resolve_course_preset(course_code, preset)
    calculated = [calculate_student(resolved_preset, r) for r in records]
    total_students = len(calculated)

    grade_order = ["F", "F+", "D", "D+", "C", "C+", "B", "B+", "A"]
    grade_dist = {g: 0 for g in grade_order}
    for st in calculated:
        grade_dist[st.letter_grade] = grade_dist.get(st.letter_grade, 0) + 1

    cls_thresh = Decimal(str(resolved_preset.class_threshold))
    clos_summary: dict[str, CloSummaryItem] = {}
    for clo in resolved_preset.clos:
        passed_count = sum(1 for st in calculated if st.clo_passed.get(clo.code))
        rate = Decimal(passed_count) / Decimal(total_students) if total_students > 0 else Decimal("0")
        rate_4 = float(quantize_4(rate))
        rate_pct = float((rate * Decimal("100")).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))
        passed_class = total_students > 0 and rate >= cls_thresh
        clos_summary[clo.code] = CloSummaryItem(
            clo_code=clo.code,
            max_point=clo.max_point,
            threshold_point=round(clo.max_point * resolved_preset.individual_threshold, 2),
            passed=passed_count,
            sample_size=total_students,
            rate=rate_4,
            rate_pct=rate_pct,
            conclusion="Đạt" if passed_class else "Không đạt",
        )

    avg_score = (
        round(sum((st.calc_total or 0.0) for st in calculated) / total_students, 2)
        if total_students > 0
        else 0.0
    )
    summary = BatchSummaryDTO(
        total_students=total_students,
        absent_count=sum(1 for st in calculated if st.is_absent),
        discrepancy_count=sum(1 for st in calculated if st.has_discrepancy),
        clos=clos_summary,
        grade_distribution=grade_dist,
        average_score=avg_score,
    )
    return calculated, summary


def recalculate_raw_dict(
    course_code: str,
    students: list[dict[str, Any]],
    preset: Optional[CoursePreset] = None,
) -> BatchSummaryDTO:
    """Recompute summary DTO from persisted student dicts."""
    resolved = resolve_course_preset(course_code, preset)
    total_students = len(students)
    grade_order = ["F", "F+", "D", "D+", "C", "C+", "B", "B+", "A"]
    grade_dist = {g: 0 for g in grade_order}
    for st in students:
        lg = st.get("letter_grade", "F")
        grade_dist[lg] = grade_dist.get(lg, 0) + 1

    cls_thresh = Decimal(str(resolved.class_threshold))
    clos_summary: dict[str, CloSummaryItem] = {}
    for clo in resolved.clos:
        passed_count = sum(1 for st in students if st.get("clo_passed", {}).get(clo.code))
        rate = Decimal(passed_count) / Decimal(total_students) if total_students > 0 else Decimal("0")
        rate_4 = float(quantize_4(rate))
        rate_pct = float((rate * Decimal("100")).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))
        clos_summary[clo.code] = CloSummaryItem(
            clo_code=clo.code,
            max_point=clo.max_point,
            threshold_point=round(clo.max_point * resolved.individual_threshold, 2),
            passed=passed_count,
            sample_size=total_students,
            rate=rate_4,
            rate_pct=rate_pct,
            conclusion="Đạt" if total_students > 0 and rate >= cls_thresh else "Không đạt",
        )
    avg_score = (
        round(sum((st.get("calc_total") or 0.0) for st in students) / total_students, 2)
        if total_students > 0
        else 0.0
    )
    return BatchSummaryDTO(
        total_students=total_students,
        absent_count=sum(1 for st in students if st.get("is_absent")),
        discrepancy_count=sum(1 for st in students if st.get("has_discrepancy")),
        clos=clos_summary,
        grade_distribution=grade_dist,
        average_score=avg_score,
    )
