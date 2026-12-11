from decimal import Decimal, ROUND_HALF_UP
from typing import Any


CMP6086_DEFAULT_CONFIG = {
    "code": "CMP6086",
    "name": "Nhập môn ngành Khoa học dữ liệu",
    "version": "2026.1",
    "rounding_mode": "mround_0.5",
    "individual_threshold": Decimal("0.60"),
    "class_threshold": Decimal("0.70"),
    "clo_definitions": {
        "CLO1": {
            "weight": 0.10,
            "max_point": 1.0,
            "description": "Nhận biết được tổng quan về ngành học, cấu trúc chương trình đào tạo, yêu cầu và khả năng sau khi tốt nghiệp.",
        },
        "CLO2": {
            "weight": 0.40,
            "max_point": 4.0,
            "description": "Trình bày được các kỹ năng học đại học, năng lực số và ứng dụng AI cho học tập.",
        },
        "CLO3": {
            "weight": 0.30,
            "max_point": 3.0,
            "description": "Vận dụng được kiến thức và kỹ năng đã học để tham gia kiến tập và định hướng nghề nghiệp.",
        },
        "CLO4": {
            "weight": 0.20,
            "max_point": 2.0,
            "description": "Thể hiện thái độ chuyên cần và tích cực trong học tập để tự điều chỉnh và phát triển năng lực học tập suốt đời.",
        },
    },
    "plo_mappings": [
        {
            "plo": "PLO4",
            "pi": "PI4.1",
            "description": "Sử dụng công nghệ mới trong quản lý hoạt động chuyên môn.",
            "evidence": "Bài tập nhóm + Báo cáo môn học - CLO2",
            "tool": "Rubric",
            "standard": "Tối thiểu 70% người học đáp ứng",
        },
        {
            "plo": "PLO6",
            "pi": "PI6.1",
            "description": "Nhận biết được cơ hội khởi nghiệp.",
            "evidence": "Bài tập cá nhân - CLO1",
            "tool": "Rubric",
            "standard": "Tối thiểu 70% người học đáp ứng",
        },
        {
            "plo": "PLO6",
            "pi": "PI6.2",
            "description": "Thể hiện tư duy khởi nghiệp trong các tình huống kỹ thuật.",
            "evidence": "Bài thu hoạch kiến tập - CLO3",
            "tool": "Rubric",
            "standard": "Tối thiểu 70% người học đáp ứng",
        },
        {
            "plo": "PLO6",
            "pi": "PI6.3",
            "description": "Thích ứng nhanh với môi trường làm việc, có ý tưởng sáng tạo để tạo việc làm cho mình và cho người khác.",
            "evidence": "Chuyên cần - CLO4",
            "tool": "Rubric",
            "standard": "Tối thiểu 70% người học đáp ứng",
        },
    ],
    "assessment_rules": {
        "fields": ["AT", "CW1", "CW2", "EXAM", "PRE_TC1", "PRE_TC2", "PRE_TC3", "PRE_TC4"],
        "qt_weights": {"AT": 0.20, "CW1": 0.10, "CW2": 0.10, "EXAM": 0.10},
        "ck_weights": {"PRE_TC1": 0.15, "PRE_TC2": 0.15, "PRE_TC3": 0.10, "PRE_TC4": 0.10},
        "clo_weights": {
            "CLO1": {"CW1": 0.10},
            "CLO2": {"CW2": 0.10, "PRE_TC1": 0.15, "PRE_TC2": 0.15},
            "CLO3": {"EXAM": 0.10, "PRE_TC3": 0.10, "PRE_TC4": 0.10},
            "CLO4": {"AT": 0.20},
        },
    },
}


def d(val: Any) -> Decimal:
    return Decimal(str(val))


def mround_half_step(value: Decimal, step: Decimal = Decimal("0.5")) -> Decimal:
    """Round to nearest multiple of step using ROUND_HALF_UP (matches Excel MROUND for non-negative scores)."""
    return (value / step).quantize(Decimal("1"), rounding=ROUND_HALF_UP) * step


def round_one_decimal(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)


def calculate_cmp6086_student(
    raw_scores: dict[str, Decimal | None],
    individual_threshold: Decimal = Decimal("0.60"),
) -> dict[str, Any]:
    """Calculate QT, CK, HP, and CLO scores for one CMP6086 student."""
    at = raw_scores.get("AT") or Decimal("0")
    cw1 = raw_scores.get("CW1") or Decimal("0")
    cw2 = raw_scores.get("CW2") or Decimal("0")
    exam = raw_scores.get("EXAM") or Decimal("0")
    tc1 = raw_scores.get("PRE_TC1") or Decimal("0")
    tc2 = raw_scores.get("PRE_TC2") or Decimal("0")
    tc3 = raw_scores.get("PRE_TC3") or Decimal("0")
    tc4 = raw_scores.get("PRE_TC4") or Decimal("0")

    qt_raw = Decimal("2") * (
        Decimal("0.20") * at
        + Decimal("0.10") * cw1
        + Decimal("0.10") * cw2
        + Decimal("0.10") * exam
    )
    ck_raw = Decimal("2") * (
        Decimal("0.15") * tc1
        + Decimal("0.15") * tc2
        + Decimal("0.10") * tc3
        + Decimal("0.10") * tc4
    )

    qt_rounded = mround_half_step(qt_raw)
    ck_rounded = mround_half_step(ck_raw)
    total_rounded = round_one_decimal((qt_rounded + ck_rounded) / Decimal("2"))
    total_mround = mround_half_step((qt_raw + ck_raw) / Decimal("2"))

    clo1 = cw1 * Decimal("0.10")
    clo2 = cw2 * Decimal("0.10") + tc1 * Decimal("0.15") + tc2 * Decimal("0.15")
    clo3 = exam * Decimal("0.10") + tc3 * Decimal("0.10") + tc4 * Decimal("0.10")
    clo4 = at * Decimal("0.20")

    clo_scores = {
        "CLO1": float(clo1.quantize(Decimal("0.0001"))),
        "CLO2": float(clo2.quantize(Decimal("0.0001"))),
        "CLO3": float(clo3.quantize(Decimal("0.0001"))),
        "CLO4": float(clo4.quantize(Decimal("0.0001"))),
        "PRE_TOTAL": float(ck_rounded),
        "PRE_CLO2": float((Decimal("0.30") * tc1 + Decimal("0.30") * tc2).quantize(Decimal("0.0001"))),
        "PRE_CLO3": float((Decimal("0.20") * tc3 + Decimal("0.20") * tc4).quantize(Decimal("0.0001"))),
    }

    clo_passed = {
        "CLO1": clo1 >= Decimal("1.0") * individual_threshold,
        "CLO2": clo2 >= Decimal("4.0") * individual_threshold,
        "CLO3": clo3 >= Decimal("3.0") * individual_threshold,
        "CLO4": clo4 >= Decimal("2.0") * individual_threshold,
    }

    return {
        "calc_qt_raw": qt_raw.quantize(Decimal("0.0001")),
        "calc_qt": qt_rounded,
        "calc_ck_raw": ck_raw.quantize(Decimal("0.0001")),
        "calc_ck": ck_rounded,
        "calc_total": total_rounded,
        "calc_total_mround": total_mround,
        "clo_scores": clo_scores,
        "clo_passed": clo_passed,
    }


def compute_batch_summary(students_qs, class_threshold: Decimal = Decimal("0.70")) -> dict[str, Any]:
    """Compute class-level CLO pass counts, sample sizes, rates, and conclusions."""
    total_students = students_qs.count()
    summary_clos = {}
    for clo_key, max_pt in [("CLO1", 1.0), ("CLO2", 4.0), ("CLO3", 3.0), ("CLO4", 2.0)]:
        passed_count = sum(1 for s in students_qs if s.clo_passed.get(clo_key))
        rate = (passed_count / total_students) if total_students > 0 else 0.0
        summary_clos[clo_key] = {
            "max_point": max_pt,
            "threshold_point": round(max_pt * 0.6, 2),
            "passed": passed_count,
            "sample_size": total_students,
            "rate": round(rate, 4),
            "rate_pct": round(rate * 100, 1),
            "conclusion": "Đạt" if total_students > 0 and Decimal(str(rate)) >= class_threshold else "Không đạt",
        }
    return {
        "total_students": total_students,
        "clos": summary_clos,
    }
