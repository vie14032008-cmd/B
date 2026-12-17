"""Pure Decimal CLO Calculation Engine supporting arbitrary N CLOs, additive + weighted_10 modes, and 1-to-many splits."""

from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Iterable, Optional

from services.shared.course_presets import resolve_course_preset
from services.shared.qt06_rules import (
    HUTECH_GRADE_ORDER,
    HUTECH_GRADE_UPPER_BOUNDS,
    QT06_CLASS_PASS_RATIO,
    QT06_DISCREPANCY_TOLERANCE,
    QT06_HALF_STEP,
    QT06_INDIVIDUAL_PASS_RATIO,
    evaluate_clo_conclusion,
    is_score_discrepant,
    mround_half_step,
    quantize_4,
    round_one_decimal,
    score_to_letter_grade,
)
from services.shared.schemas import (
    BatchSummaryDTO,
    CalculatedStudentDTO,
    CloSummaryItem,
    CoursePreset,
    ParsedStudentRecord,
    StudentCloDetail,
)

__all__ = [
    "HUTECH_GRADE_ORDER",
    "HUTECH_GRADE_UPPER_BOUNDS",
    "QT06_CLASS_PASS_RATIO",
    "QT06_DISCREPANCY_TOLERANCE",
    "QT06_HALF_STEP",
    "QT06_INDIVIDUAL_PASS_RATIO",
    "calculate_batch",
    "calculate_student",
    "evaluate_clo_conclusion",
    "is_score_discrepant",
    "mround_half_step",
    "quantize_4",
    "recalculate_raw_dict",
    "round_one_decimal",
    "score_to_letter_grade",
]


def _compute_component_raw(
    criteria: list[Any],
    raw_scores: dict[str, Optional[float]],
) -> Decimal:
    if not criteria:
        return Decimal("0")
    if any(c.scoring_mode == "additive" for c in criteria):
        return sum(
            (Decimal(str(raw_scores[c.key])) for c in criteria if raw_scores.get(c.key) is not None),
            Decimal("0"),
        )
    return sum(
        (
            Decimal(str(c.weight_in_component)) * Decimal(str(raw_scores[c.key]))
            for c in criteria
            if raw_scores.get(c.key) is not None
        ),
        Decimal("0"),
    )


def _compute_component_scores(
    preset: CoursePreset,
    raw_scores: dict[str, Optional[float]],
) -> tuple[Decimal, Decimal, Optional[Decimal], Optional[Decimal], Decimal, Decimal, Decimal]:
    qt_criteria = [c for c in preset.criteria if c.component == "QT"]
    ck_criteria = [c for c in preset.criteria if c.component == "CK"]

    qt_raw = _compute_component_raw(qt_criteria, raw_scores)
    calc_qt = mround_half_step(qt_raw, QT06_HALF_STEP)

    if preset.has_ck and ck_criteria:
        ck_raw: Optional[Decimal] = _compute_component_raw(ck_criteria, raw_scores)
        calc_ck: Optional[Decimal] = mround_half_step(ck_raw, QT06_HALF_STEP)
        avg = calc_qt * Decimal(str(preset.qt_weight)) + calc_ck * Decimal(str(preset.ck_weight))
        calc_total_raw = avg
        calc_total = round_one_decimal(avg)
        calc_total_mround = mround_half_step(avg, QT06_HALF_STEP)
    else:
        ck_raw = None
        calc_ck = None
        calc_total_raw = calc_qt
        calc_total = round_one_decimal(calc_qt)
        calc_total_mround = calc_qt

    return qt_raw, calc_qt, ck_raw, calc_ck, calc_total_raw, calc_total, calc_total_mround


def _compute_clo_scores(
    preset: CoursePreset,
    raw_scores: dict[str, Optional[float]],
) -> dict[str, Decimal]:
    clo_totals: dict[str, Decimal] = {clo.code: Decimal("0") for clo in preset.clos}
    for c in preset.criteria:
        raw_val = raw_scores.get(c.key)
        val = Decimal(str(raw_val)) if raw_val is not None else Decimal("0")
        if c.clo_rational_splits:
            for clo_code, (num, den) in c.clo_rational_splits.items():
                if clo_code in clo_totals:
                    clo_totals[clo_code] += (val * Decimal(num)) / Decimal(den)
        else:
            for clo_code, w in c.clo_splits.items():
                if clo_code in clo_totals:
                    clo_totals[clo_code] += val * Decimal(str(w))
    return clo_totals


def _append_bm06_dual_subscores(
    preset_code: str,
    raw_scores: dict[str, Optional[float]],
    calc_ck: Optional[Decimal],
    clo_scores: dict[str, float],
) -> None:
    if preset_code not in ("CMP6086", "CMP1048"):
        return
    tc1 = Decimal(str(raw_scores.get("PRE_TC1") or 0))
    tc2 = Decimal(str(raw_scores.get("PRE_TC2") or 0))
    tc3 = Decimal(str(raw_scores.get("PRE_TC3") or 0))
    tc4 = Decimal(str(raw_scores.get("PRE_TC4") or 0))
    clo_scores["PRE_TOTAL"] = float(calc_ck) if calc_ck is not None else 0.0
    if preset_code == "CMP6086":
        clo_scores["PRE_CLO2"] = float(quantize_4(Decimal("0.30") * tc1 + Decimal("0.30") * tc2))
        clo_scores["PRE_CLO3"] = float(quantize_4(Decimal("0.20") * tc3 + Decimal("0.20") * tc4))
    else:
        clo_scores["PRE_CLO2"] = float(quantize_4(Decimal("0.40") * tc1 + Decimal("0.20") * tc3))
        clo_scores["PRE_CLO3"] = float(quantize_4(Decimal("0.10") * tc2 + Decimal("0.20") * tc4))
        clo_scores["PRE_CLO4"] = float(quantize_4(Decimal("0.10") * tc1))


def _detect_score_discrepancies(
    preset: CoursePreset,
    record: ParsedStudentRecord,
    calc_qt: Decimal,
    calc_ck: Optional[Decimal],
    calc_total: Decimal,
) -> list[str]:
    fields: list[str] = []
    if is_score_discrepant(record.excel_qt, calc_qt):
        fields.append("QT")
    if preset.has_ck and is_score_discrepant(record.excel_ck, calc_ck):
        fields.append("CK")
    if is_score_discrepant(record.excel_total, calc_total):
        fields.append("HP")
    return fields


def _evaluate_reconciliation_state(
    preset: CoursePreset,
    record: ParsedStudentRecord,
    discrepancy_fields: list[str],
) -> tuple[list[str], str, str]:
    """Return (missing_excel_fields, reconciliation_status, reconciliation_label)."""
    missing_excel: list[str] = []
    if record.excel_qt is None:
        missing_excel.append("QT")
    if preset.has_ck and record.excel_ck is None:
        missing_excel.append("CK")
    if record.excel_total is None:
        missing_excel.append("HP")

    if discrepancy_fields:
        return missing_excel, "discrepancy", f"Lệch {', '.join(discrepancy_fields)}"
    if missing_excel == ["HP"]:
        return (
            missing_excel,
            "partial_missing_total",
            "Khớp một phần – thiếu điểm học phần từ Excel",
        )
    if missing_excel:
        name_map = {
            "QT": "điểm quá trình",
            "CK": "điểm cuối kỳ",
            "HP": "điểm học phần",
        }
        missing_txt = ", ".join(name_map.get(f, f) for f in missing_excel)
        return (
            missing_excel,
            "partial_missing_excel",
            f"Khớp một phần – thiếu {missing_txt} từ Excel",
        )
    return [], "full_match", "Khớp hoàn toàn"


def calculate_student(
    preset: CoursePreset,
    record: ParsedStudentRecord,
) -> CalculatedStudentDTO:
    qt_raw, calc_qt, ck_raw, calc_ck, calc_total_raw, calc_total, calc_total_mround = _compute_component_scores(
        preset, record.raw_scores
    )
    clo_totals = _compute_clo_scores(preset, record.raw_scores)
    clo_scores: dict[str, float] = {k: float(quantize_4(v)) for k, v in clo_totals.items()}
    _append_bm06_dual_subscores(preset.code, record.raw_scores, calc_ck, clo_scores)

    ind_thresh = Decimal(str(preset.individual_threshold))
    clo_passed: dict[str, bool] = {}
    clo_details: dict[str, StudentCloDetail] = {}
    for clo in preset.clos:
        max_dec = Decimal(str(clo.max_point))
        earned_dec = quantize_4(clo_totals[clo.code])
        thresh_dec = quantize_4(max_dec * ind_thresh)
        passed = earned_dec >= thresh_dec
        clo_passed[clo.code] = passed
        pct_val = (
            float(((earned_dec / max_dec) * Decimal("100")).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))
            if max_dec > 0
            else 0.0
        )
        clo_details[clo.code] = StudentCloDetail(
            clo_code=clo.code,
            earned=float(earned_dec),
            max_point=float(clo.max_point),
            pct=pct_val,
            threshold_point=round(clo.max_point * preset.individual_threshold, 2),
            passed=passed,
            status_label="Đạt" if passed else "Chưa đạt",
        )

    discrepancy_fields = _detect_score_discrepancies(preset, record, calc_qt, calc_ck, calc_total)
    missing_excel_fields, rec_status, rec_label = _evaluate_reconciliation_state(
        preset, record, discrepancy_fields
    )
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
        missing_fields=record.missing_fields,
        exempt_fields=record.exempt_fields,
        is_absent=record.is_absent,
        excel_qt=record.excel_qt,
        excel_ck=record.excel_ck,
        excel_total=record.excel_total,
        calc_qt_raw=float(quantize_4(qt_raw)),
        calc_qt=float(calc_qt),
        calc_ck_raw=float(quantize_4(ck_raw)) if ck_raw is not None else None,
        calc_ck=float(calc_ck) if calc_ck is not None else None,
        calc_total_raw=float(quantize_4(calc_total_raw)),
        calc_total=float(calc_total),
        calc_total_mround=float(calc_total_mround),
        letter_grade=letter,
        clo_scores=clo_scores,
        clo_passed=clo_passed,
        clo_details=clo_details,
        has_discrepancy=bool(discrepancy_fields),
        discrepancy_fields=discrepancy_fields,
        missing_excel_fields=missing_excel_fields,
        reconciliation_status=rec_status,  # type: ignore[arg-type]
        reconciliation_label=rec_label,
        reconciled_values={},
    )


def _summarize_class_attainment(
    preset: CoursePreset,
    items: Iterable[tuple[str, bool, bool, bool, bool, str, dict[str, bool], Optional[float]]],
) -> BatchSummaryDTO:
    """Shared class-level aggregation for both CalculatedStudentDTO and persisted student dicts."""
    materialized = list(items)
    total_students = len(materialized)
    grade_dist = {g: 0 for g in HUTECH_GRADE_ORDER}
    absent_count = 0
    missing_score_student_count = 0
    exempt_student_count = 0
    discrepancy_count = 0
    partial_reconciliation_count = 0
    full_match_count = 0
    score_sum = 0.0

    for letter, is_abs, has_missing, has_exempt, has_disc, rec_status, _, calc_total in materialized:
        grade_dist[letter] = grade_dist.get(letter, 0) + 1
        if is_abs:
            absent_count += 1
        if has_missing:
            missing_score_student_count += 1
        if has_exempt:
            exempt_student_count += 1
        if has_disc:
            discrepancy_count += 1
        if rec_status in ("partial_missing_total", "partial_missing_excel"):
            partial_reconciliation_count += 1
        elif rec_status == "full_match":
            full_match_count += 1
        score_sum += calc_total or 0.0

    cls_thresh = Decimal(str(preset.class_threshold))
    clos_summary: dict[str, CloSummaryItem] = {}
    for clo in preset.clos:
        passed_count = sum(1 for _, _, _, _, _, _, cp, _ in materialized if cp.get(clo.code))
        rate = Decimal(passed_count) / Decimal(total_students) if total_students > 0 else Decimal("0")
        clos_summary[clo.code] = CloSummaryItem(
            clo_code=clo.code,
            max_point=clo.max_point,
            threshold_point=round(clo.max_point * preset.individual_threshold, 2),
            passed=passed_count,
            sample_size=total_students,
            rate=float(quantize_4(rate)),
            rate_pct=float((rate * Decimal("100")).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)),
            conclusion=evaluate_clo_conclusion(passed_count, total_students, cls_thresh),
        )

    avg_score = round(score_sum / total_students, 2) if total_students > 0 else 0.0
    return BatchSummaryDTO(
        total_students=total_students,
        absent_count=absent_count,
        missing_score_student_count=missing_score_student_count,
        exempt_student_count=exempt_student_count,
        discrepancy_count=discrepancy_count,
        partial_reconciliation_count=partial_reconciliation_count,
        full_match_count=full_match_count,
        individual_threshold_pct=round(preset.individual_threshold * 100.0, 1),
        class_threshold_pct=round(preset.class_threshold * 100.0, 1),
        clos=clos_summary,
        grade_distribution=grade_dist,
        average_score=avg_score,
    )


def calculate_batch(
    course_code: str,
    records: list[ParsedStudentRecord],
    preset: Optional[CoursePreset] = None,
) -> tuple[list[CalculatedStudentDTO], BatchSummaryDTO]:
    resolved_preset = resolve_course_preset(course_code, preset)
    calculated = [calculate_student(resolved_preset, r) for r in records]
    summary = _summarize_class_attainment(
        resolved_preset,
        (
            (
                st.letter_grade,
                st.is_absent,
                bool(st.missing_fields),
                bool(st.exempt_fields),
                st.has_discrepancy,
                st.reconciliation_status,
                st.clo_passed,
                st.calc_total,
            )
            for st in calculated
        ),
    )
    return calculated, summary


def recalculate_raw_dict(
    course_code: str,
    students: list[dict[str, Any]],
    preset: Optional[CoursePreset] = None,
) -> BatchSummaryDTO:
    """Recompute summary DTO from persisted student dicts."""
    resolved = resolve_course_preset(course_code, preset)
    return _summarize_class_attainment(
        resolved,
        (
            (
                str(st.get("letter_grade", "F")),
                bool(st.get("is_absent")),
                bool(st.get("missing_fields")),
                bool(st.get("exempt_fields")),
                bool(st.get("has_discrepancy")),
                str(st.get("reconciliation_status") or "full_match"),
                dict(st.get("clo_passed") or {}),
                st.get("calc_total"),
            )
            for st in students
        ),
    )
