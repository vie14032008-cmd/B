"""Pure Decimal QT06 Domain Policy & Grading Rules (Single Source of Truth for Python & .NET parity)."""

from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP
from typing import Optional

QT06_INDIVIDUAL_PASS_RATIO = Decimal("0.60")
QT06_CLASS_PASS_RATIO = Decimal("0.70")
QT06_DISCREPANCY_TOLERANCE = Decimal("0.001")
QT06_HALF_STEP = Decimal("0.5")

HUTECH_GRADE_ORDER: tuple[str, ...] = ("F", "F+", "D", "D+", "C", "C+", "B", "B+", "A")

HUTECH_GRADE_UPPER_BOUNDS: tuple[tuple[Decimal, str], ...] = (
    (Decimal("3.0"), "F"),
    (Decimal("4.0"), "F+"),
    (Decimal("4.8"), "D"),
    (Decimal("5.5"), "D+"),
    (Decimal("6.3"), "C"),
    (Decimal("7.0"), "C+"),
    (Decimal("7.8"), "B"),
    (Decimal("8.5"), "B+"),
)


def mround_half_step(value: Decimal, step: Decimal = QT06_HALF_STEP) -> Decimal:
    """Round non-negative Decimal to nearest multiple of `step` using ROUND_HALF_UP (matches Excel MROUND)."""
    return (value / step).quantize(Decimal("1"), rounding=ROUND_HALF_UP) * step


def round_one_decimal(value: Decimal) -> Decimal:
    """Round Decimal to 1 decimal place using ROUND_HALF_UP (matches Excel ROUND(..., 1))."""
    return value.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)


def quantize_4(value: Decimal) -> Decimal:
    """Quantize Decimal to 4 decimal places using ROUND_HALF_UP."""
    return value.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)


def score_to_letter_grade(score: Optional[Decimal], is_absent: bool = False) -> str:
    """Map numeric HP score onto HUTECH 9-level letter grade scale matching BM05b thresholds."""
    if is_absent or score is None:
        return "F"
    dec_score = score if isinstance(score, Decimal) else Decimal(str(score))
    for upper, grade in HUTECH_GRADE_UPPER_BOUNDS:
        if dec_score < upper:
            return grade
    return "A"


def is_score_discrepant(
    excel_value: Optional[float],
    calc_value: Optional[Decimal],
    tolerance: Decimal = QT06_DISCREPANCY_TOLERANCE,
) -> bool:
    """Return True when an Excel cell value differs from the Decimal engine result beyond tolerance."""
    if excel_value is None or calc_value is None:
        return False
    return abs(Decimal(str(excel_value)) - calc_value) > tolerance


def evaluate_clo_conclusion(
    passed_count: int,
    total_students: int,
    class_threshold: Decimal = QT06_CLASS_PASS_RATIO,
) -> str:
    """Evaluate QT06 class-level CLO conclusion against the 70% attainment threshold."""
    if total_students <= 0:
        return "Không đạt"
    rate = Decimal(passed_count) / Decimal(total_students)
    return "Đạt" if rate >= class_threshold else "Không đạt"
