from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction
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
        "qt_total_weight": 0.50,
        "ck_total_weight": 0.50,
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


COS120_DEFAULT_CONFIG = {
    "code": "COS120",
    "name": "Cấu trúc dữ liệu và giải thuật",
    "version": "2026.1",
    "rounding_mode": "mround_0.5",
    "individual_threshold": Decimal("0.60"),
    "class_threshold": Decimal("0.70"),
    "clo_definitions": {
        "CLO1": {
            "weight": 0.40,
            "max_point": 4.0,
            "description": "Biểu diễn được các cấu trúc dữ liệu phù hợp cho bài toán tìm kiếm, sắp xếp, danh sách liên kết, hàng đợi, ngăn xếp, cây nhị phân và bảng băm.",
        },
        "CLO2": {
            "weight": 0.10,
            "max_point": 1.0,
            "description": "Phân tích được độ phức tạp trong các giải thuật.",
        },
        "CLO3": {
            "weight": 0.30,
            "max_point": 3.0,
            "description": "Áp dụng cấu trúc dữ liệu và giải thuật phù hợp để giải quyết các bài toán cụ thể.",
        },
        "CLO4": {
            "weight": 0.20,
            "max_point": 2.0,
            "description": "Thể hiện thái độ chuyên cần và tích cực trong học tập để tự điều chỉnh và phát triển năng lực học tập suốt đời.",
        },
    },
    "plo_mappings": [
        {
            "plo": "PLO2",
            "pi": "PI2.1",
            "description": "Phân tích và nhận diện các vấn đề cần giải quyết trong lĩnh vực CNTT",
            "evidence": "Bài tập về nhà + Kiểm tra giữa kỳ + Thi cuối kỳ (CLO1)",
            "tool": "Rubric",
            "standard": "Tối thiểu 70% người học đáp ứng",
        },
        {
            "plo": "PLO2",
            "pi": "PI2.2",
            "description": "Xây dựng và thực thi các giải pháp khả thi dựa trên kiến thức chuyên ngành",
            "evidence": "Bài tập về nhà + Thi cuối kỳ Câu 2 (CLO2)",
            "tool": "Rubric",
            "standard": "Tối thiểu 70% người học đáp ứng",
        },
        {
            "plo": "PLO2",
            "pi": "PI2.3",
            "description": "Áp dụng cấu trúc dữ liệu và giải thuật giải quyết bài toán cụ thể",
            "evidence": "Bài tập về nhà + Kiểm tra giữa kỳ + Thi cuối kỳ (CLO3)",
            "tool": "Rubric",
            "standard": "Tối thiểu 70% người học đáp ứng",
        },
        {
            "plo": "PLO6",
            "pi": "PI6.3",
            "description": "Thích ứng nhanh và phát triển năng lực học tập suốt đời",
            "evidence": "Chuyên cần, tích cực (CLO4)",
            "tool": "Rubric",
            "standard": "Tối thiểu 70% người học đáp ứng",
        },
    ],
    "assessment_rules": {
        "fields": ["AT", "HW", "GK", "CK_B1", "CK_B2", "CK_B3", "CK_B4"],
        "qt_total_weight": 0.50,
        "ck_total_weight": 0.50,
        "ck_additive": True,
        "ck_max_scores": {"CK_B1": 2.0, "CK_B2": 3.0, "CK_B3": 2.0, "CK_B4": 3.0},
        "qt_weights": {"AT": 0.20, "HW": 0.15, "GK": 0.15},
        "ck_weights": {"CK_B1": 0.10, "CK_B2": 0.15, "CK_B3": 0.10, "CK_B4": 0.15},
        "clo_weights": {
            "CLO1": {"HW": 0.05, "GK": 0.10, "CK_B1": 0.25, "CK_B2": "1/3", "CK_B3": 0.25, "CK_B4": "1/6"},
            "CLO2": {"HW": 0.05, "CK_B2": "1/6"},
            "CLO3": {"HW": 0.05, "GK": 0.05, "CK_B1": 0.25, "CK_B3": 0.25, "CK_B4": "1/3"},
            "CLO4": {"AT": 0.20},
        },
    },
}


COS321_DEFAULT_CONFIG = {
    "code": "COS321",
    "name": "Thực hành Cấu trúc dữ liệu và giải thuật",
    "version": "2026.1",
    "rounding_mode": "mround_0.5",
    "individual_threshold": Decimal("0.60"),
    "class_threshold": Decimal("0.70"),
    "clo_definitions": {
        "CLO1": {
            "weight": 0.35,
            "max_point": 3.5,
            "description": "Lựa chọn được các cấu trúc dữ liệu phù hợp cho bài toán cần giải quyết.",
        },
        "CLO2": {
            "weight": 0.35,
            "max_point": 3.5,
            "description": "Cài đặt được các thuật toán trên cấu trúc dữ liệu phù hợp kết hợp với các công cụ AI.",
        },
        "CLO3": {
            "weight": 0.30,
            "max_point": 3.0,
            "description": "Thể hiện thái độ chuyên cần và tích cực trong học tập để tự điều chỉnh và phát triển năng lực học tập suốt đời.",
        },
    },
    "plo_mappings": [
        {
            "plo": "PLO2",
            "pi": "PI2.1",
            "description": "Phân tích và nhận diện các vấn đề cần giải quyết trong lĩnh vực CNTT",
            "evidence": "Bài thực hành 1, 2, 3 (CLO1)",
            "tool": "Rubric",
            "standard": "Tối thiểu 70% người học đáp ứng",
        },
        {
            "plo": "PLO2",
            "pi": "PI2.2",
            "description": "Xây dựng và thực thi các giải pháp khả thi dựa trên kiến thức chuyên ngành",
            "evidence": "Bài thực hành 4, 5, 6 (CLO2)",
            "tool": "Rubric",
            "standard": "Tối thiểu 70% người học đáp ứng",
        },
        {
            "plo": "PLO6",
            "pi": "PI6.3",
            "description": "Thích ứng nhanh và phát triển năng lực học tập suốt đời",
            "evidence": "Chuyên cần, tích cực 6 buổi (CLO3)",
            "tool": "Rubric",
            "standard": "Tối thiểu 70% người học đáp ứng",
        },
    ],
    "assessment_rules": {
        "fields": ["AT", "B1", "B2", "B3", "B4", "B5", "B6"],
        "qt_total_weight": 1.0,
        "ck_total_weight": 0.0,
        "qt_weights": {"AT": 0.30, "B1": 0.10, "B2": 0.10, "B3": 0.15, "B4": 0.10, "B5": 0.15, "B6": 0.10},
        "ck_weights": {},
        "clo_weights": {
            "CLO1": {"B1": 0.10, "B2": 0.10, "B3": 0.15},
            "CLO2": {"B4": 0.10, "B5": 0.15, "B6": 0.10},
            "CLO3": {"AT": 0.30},
        },
    },
}


COURSE_CONFIGS: dict[str, dict[str, Any]] = {
    "CMP6086": CMP6086_DEFAULT_CONFIG,
    "CMP1048": CMP1048_DEFAULT_CONFIG,
    "COS120": COS120_DEFAULT_CONFIG,
    "COS321": COS321_DEFAULT_CONFIG,
}


def get_course_config(course_code: str) -> dict[str, Any]:
    return COURSE_CONFIGS.get(course_code, CMP6086_DEFAULT_CONFIG)


def _to_decimal(val: Any) -> Decimal:
    """Convert numeric or 'a/b' fraction string to exact high-precision Decimal."""
    if isinstance(val, Decimal):
        return val
    if isinstance(val, str) and "/" in val:
        frac = Fraction(val.strip())
        return Decimal(frac.numerator) / Decimal(frac.denominator)
    return Decimal(str(val))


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


def calculate_student_from_config(
    cfg: dict[str, Any],
    raw_scores: dict[str, Decimal | None],
    individual_threshold: Decimal | None = None,
) -> dict[str, Any]:
    """Generic config-driven calculator supporting 3 or 4 CLOs, additive CK, and multi-CLO splits."""
    threshold = individual_threshold if individual_threshold is not None else _to_decimal(cfg.get("individual_threshold", "0.60"))
    rules = cfg.get("assessment_rules", {})
    clo_defs = cfg.get("clo_definitions", {})

    qt_total_w = _to_decimal(rules.get("qt_total_weight", 0.50))
    ck_total_w = _to_decimal(rules.get("ck_total_weight", 0.50))
    qt_weights = rules.get("qt_weights", {})
    ck_weights = rules.get("ck_weights", {})
    ck_additive = bool(rules.get("ck_additive", False))
    clo_weights = rules.get("clo_weights", {})

    scores = {k: (raw_scores.get(k) if raw_scores.get(k) is not None else Decimal("0")) for k in rules.get("fields", raw_scores.keys())}

    if qt_total_w > 0 and qt_weights:
        qt_weighted = sum((_to_decimal(w) * scores.get(f, Decimal("0")) for f, w in qt_weights.items()), Decimal("0"))
        qt_raw = qt_weighted / qt_total_w
        qt_rounded = mround_half_step(qt_raw)
    else:
        qt_raw = Decimal("0")
        qt_rounded = Decimal("0.0")

    if ck_total_w > 0 and ck_weights:
        if ck_additive:
            ck_raw = sum((scores.get(f, Decimal("0")) for f in ck_weights.keys()), Decimal("0"))
            ck_rounded = ck_raw.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        else:
            ck_weighted = sum((_to_decimal(w) * scores.get(f, Decimal("0")) for f, w in ck_weights.items()), Decimal("0"))
            ck_raw = ck_weighted / ck_total_w
            ck_rounded = mround_half_step(ck_raw)
    else:
        ck_raw = Decimal("0")
        ck_rounded = Decimal("0.0")

    if ck_total_w == 0:
        total_rounded = qt_rounded
        total_mround = qt_rounded
    else:
        total_rounded = round_one_decimal(qt_total_w * qt_rounded + ck_total_w * ck_rounded)
        total_mround = mround_half_step(qt_total_w * qt_raw + ck_total_w * ck_raw)

    clo_scores: dict[str, float] = {}
    clo_passed: dict[str, bool] = {}

    for clo_key, cdef in clo_defs.items():
        comp_map = clo_weights.get(clo_key, {})
        val = sum((_to_decimal(w) * scores.get(f, Decimal("0")) for f, w in comp_map.items()), Decimal("0"))
        clo_scores[clo_key] = float(val.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP))
        max_pt = _to_decimal(cdef["max_point"])
        clo_passed[clo_key] = val >= max_pt * threshold

    # Useful sub-component breakdowns for BM06 / TinhDiemCLO traceability
    if cfg.get("code") == "COS120":
        ck_fields = set(ck_weights.keys())
        for clo_key in clo_defs:
            comp_map = clo_weights.get(clo_key, {})
            ck_part = sum(
                (_to_decimal(w) * scores.get(f, Decimal("0")) for f, w in comp_map.items() if f in ck_fields),
                Decimal("0"),
            )
            qt_part = sum(
                (_to_decimal(w) * scores.get(f, Decimal("0")) for f, w in comp_map.items() if f not in ck_fields),
                Decimal("0"),
            )
            clo_scores[f"CK_{clo_key}"] = float((ck_part * Decimal("2")).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP))
            clo_scores[f"QT_{clo_key}"] = float((qt_part * Decimal("2")).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP))

    return {
        "calc_qt_raw": qt_raw.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP),
        "calc_qt": qt_rounded,
        "calc_ck_raw": ck_raw.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP),
        "calc_ck": ck_rounded,
        "calc_total": total_rounded,
        "calc_total_mround": total_mround,
        "clo_scores": clo_scores,
        "clo_passed": clo_passed,
    }


def calculate_cos120_student(
    raw_scores: dict[str, Decimal | None],
    individual_threshold: Decimal = Decimal("0.60"),
) -> dict[str, Any]:
    """Calculate QT, CK, HP, and 4 CLO scores for one COS120 student."""
    return calculate_student_from_config(COS120_DEFAULT_CONFIG, raw_scores, individual_threshold)


def calculate_cos321_student(
    raw_scores: dict[str, Decimal | None],
    individual_threshold: Decimal = Decimal("0.60"),
) -> dict[str, Any]:
    """Calculate QT (100% HP) and 3 CLO scores for one COS321 student."""
    return calculate_student_from_config(COS321_DEFAULT_CONFIG, raw_scores, individual_threshold)


def calculate_student_for_course(
    course_code: str,
    raw_scores: dict[str, Decimal | None],
    individual_threshold: Decimal = Decimal("0.60"),
    course_config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if course_code == "CMP1048" and course_config is None:
        return calculate_cmp1048_student(raw_scores, individual_threshold)
    if course_code == "CMP6086" and course_config is None:
        return calculate_cmp6086_student(raw_scores, individual_threshold)
    cfg = course_config if course_config is not None else get_course_config(course_code)
    return calculate_student_from_config(cfg, raw_scores, individual_threshold)


def compute_course_batch_summary(
    course_code: str,
    students_qs,
    class_threshold: Decimal = Decimal("0.70"),
    course_config: Any | None = None,
) -> dict[str, Any]:
    """Compute class-level CLO pass counts, sample sizes, rates, and conclusions for 3 or 4 CLOs."""
    if course_config is not None and hasattr(course_config, "clo_definitions"):
        clo_defs = course_config.clo_definitions
        ind_threshold = float(course_config.individual_threshold)
    elif isinstance(course_config, dict):
        clo_defs = course_config.get("clo_definitions", {})
        ind_threshold = float(course_config.get("individual_threshold", 0.60))
    else:
        cfg = get_course_config(course_code)
        clo_defs = cfg["clo_definitions"]
        ind_threshold = float(cfg.get("individual_threshold", 0.60))

    students_list = list(students_qs)
    total_students = len(students_list)
    summary_clos: dict[str, Any] = {}
    for clo_key, cdef in clo_defs.items():
        max_pt = float(cdef["max_point"])
        passed_count = sum(1 for s in students_list if s.clo_passed.get(clo_key))
        rate = (passed_count / total_students) if total_students > 0 else 0.0
        summary_clos[clo_key] = {
            "max_point": max_pt,
            "threshold_point": round(max_pt * ind_threshold, 2),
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
