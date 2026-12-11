from decimal import Decimal, ROUND_HALF_UP
from typing import Any

from outcomes.services.cmp6086_calculator import (
    CMP6086_DEFAULT_CONFIG,
    calculate_cmp6086_student,
    mround_half_step,
    round_one_decimal,
)


CMP1048_DEFAULT_CONFIG = {
    "code": "CMP1048",
    "name": "Mạng xã hội",
    "version": "2026.1",
    "rounding_mode": "round_0.1",
    "individual_threshold": Decimal("0.60"),
    "class_threshold": Decimal("0.70"),
    "clo_definitions": {
        "CLO1": {
            "weight": 0.15,
            "max_point": 1.5,
            "description": "Thiết kế, xây dựng và lập trình một mạng xã hội phục vụ mục đích cụ thể",
        },
        "CLO2": {
            "weight": 0.50,
            "max_point": 5.0,
            "description": "Đánh giá, khai thác các mạng xã hội có sẵn phục vụ cho các ý tưởng phát triển của cá nhân và đơn vị",
        },
        "CLO3": {
            "weight": 0.15,
            "max_point": 1.5,
            "description": "Lập luận, phân tích và giải quyết các vấn đề phân tích trong lĩnh vực công nghệ thông tin như: phát triển mạng xã hội",
        },
        "CLO4": {
            "weight": 0.05,
            "max_point": 0.5,
            "description": "Đọc hiểu tài liệu tiếng Anh để tìm hiểu kiến thức và công nghệ mới",
        },
    },
    "plo_mappings": [
        {
            "plo": "PLO2",
            "pi": "PI2.2",
            "description": "Xây dựng các giải pháp khả thi để giải quyết các vấn đề thuộc lĩnh vực CNTT",
            "evidence": "Điểm bài tập về nhà (CLO1)",
            "tool": "Rubric",
            "standard": "Tối thiểu 70% người học đáp ứng",
        },
        {
            "plo": "PLO3",
            "pi": "PI3.2",
            "description": "Phân tích và đánh giá các giải pháp công nghệ",
            "evidence": "Điểm bài kiểm tra tại lớp; điểm Nội dung và Trả lời câu hỏi của báo cáo đề tài (CLO2)",
            "tool": "Rubric",
            "standard": "Tối thiểu 70% người học đáp ứng",
        },
        {
            "plo": "PLO4",
            "pi": "PI4.1",
            "description": "Sử dụng công nghệ mới và kỹ năng giao tiếp, làm việc nhóm",
            "evidence": "Điểm kỹ năng trình bày và làm việc nhóm của báo cáo đề tài (CLO3)",
            "tool": "Rubric",
            "standard": "Tối thiểu 70% người học đáp ứng",
        },
        {
            "plo": "PLO5",
            "pi": "PI5.3",
            "description": "Tự học và đọc hiểu tài liệu chuyên ngành tiếng Anh",
            "evidence": "Điểm tiêu chí Nội dung bài trình bày của báo cáo đề tài (CLO4)",
            "tool": "Rubric",
            "standard": "Tối thiểu 70% người học đáp ứng",
        },
    ],
    "assessment_rules": {
        "fields": ["AT", "CW", "EXAM", "PRE_TC1", "PRE_TC2", "PRE_TC3", "PRE_TC4"],
        "qt_weights": {"AT": 0.15, "CW": 0.15, "EXAM": 0.20},
        "ck_weights": {"PRE_TC1": 0.25, "PRE_TC2": 0.05, "PRE_TC3": 0.10, "PRE_TC4": 0.10},
        "clo_weights": {
            "CLO1": {"CW": 0.15},
            "CLO2": {"EXAM": 0.20, "PRE_TC1": 0.20, "PRE_TC3": 0.10},
            "CLO3": {"PRE_TC2": 0.05, "PRE_TC4": 0.10},
            "CLO4": {"PRE_TC1": 0.05},
        },
    },
}


def calculate_cmp1048_student(
    raw_scores: dict[str, Decimal | None],
    individual_threshold: Decimal = Decimal("0.60"),
) -> dict[str, Any]:
    """Calculate QT, CK, HP, and CLO scores for one CMP1048 student (PRE_TC1 splits 20% CLO2 + 5% CLO4)."""
    at = raw_scores.get("AT") or Decimal("0")
    cw = raw_scores.get("CW") or Decimal("0")
    exam = raw_scores.get("EXAM") or Decimal("0")
    tc1 = raw_scores.get("PRE_TC1") or Decimal("0")
    tc2 = raw_scores.get("PRE_TC2") or Decimal("0")
    tc3 = raw_scores.get("PRE_TC3") or Decimal("0")
    tc4 = raw_scores.get("PRE_TC4") or Decimal("0")

    qt_raw = Decimal("2") * (Decimal("0.15") * at + Decimal("0.15") * cw + Decimal("0.20") * exam)
    ck_raw = Decimal("2") * (
        Decimal("0.25") * tc1 + Decimal("0.05") * tc2 + Decimal("0.10") * tc3 + Decimal("0.10") * tc4
    )

    qt_rounded = mround_half_step(qt_raw)
    ck_rounded = mround_half_step(ck_raw)
    total_rounded = round_one_decimal((qt_rounded + ck_rounded) / Decimal("2"))
    total_mround = mround_half_step((qt_raw + ck_raw) / Decimal("2"))

    clo1 = cw * Decimal("0.15")
    clo2 = exam * Decimal("0.20") + tc1 * Decimal("0.20") + tc3 * Decimal("0.10")
    clo3 = tc2 * Decimal("0.05") + tc4 * Decimal("0.10")
    clo4 = tc1 * Decimal("0.05")

    clo_scores = {
        "CLO1": float(clo1.quantize(Decimal("0.0001"))),
        "CLO2": float(clo2.quantize(Decimal("0.0001"))),
        "CLO3": float(clo3.quantize(Decimal("0.0001"))),
        "CLO4": float(clo4.quantize(Decimal("0.0001"))),
        "PRE_TOTAL": float(ck_rounded),
        "PRE_CLO2": float((Decimal("0.40") * tc1 + Decimal("0.20") * tc3).quantize(Decimal("0.0001"))),
        "PRE_CLO3": float((Decimal("0.10") * tc2 + Decimal("0.20") * tc4).quantize(Decimal("0.0001"))),
        "PRE_CLO4": float((Decimal("0.10") * tc1).quantize(Decimal("0.0001"))),
    }

    clo_passed = {
        "CLO1": clo1 >= Decimal("1.5") * individual_threshold,
        "CLO2": clo2 >= Decimal("5.0") * individual_threshold,
        "CLO3": clo3 >= Decimal("1.5") * individual_threshold,
        "CLO4": clo4 >= Decimal("0.5") * individual_threshold,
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


def calculate_student_for_course(
    course_code: str,
    raw_scores: dict[str, Decimal | None],
    individual_threshold: Decimal = Decimal("0.60"),
) -> dict[str, Any]:
    if course_code == "CMP1048":
        return calculate_cmp1048_student(raw_scores, individual_threshold)
    return calculate_cmp6086_student(raw_scores, individual_threshold)


def compute_course_batch_summary(
    course_code: str,
    students_qs,
    class_threshold: Decimal = Decimal("0.70"),
) -> dict[str, Any]:
    cfg = CMP1048_DEFAULT_CONFIG if course_code == "CMP1048" else CMP6086_DEFAULT_CONFIG
    clo_defs = cfg["clo_definitions"]
    total_students = students_qs.count()
    summary_clos = {}
    for clo_key in ["CLO1", "CLO2", "CLO3", "CLO4"]:
        max_pt = float(clo_defs[clo_key]["max_point"])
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
