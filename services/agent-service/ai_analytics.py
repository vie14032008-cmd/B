"""Statistical & ML-style AI analytics for QT06 batches (risk scoring, Z-score outliers, Pearson correlation).

Runs locally in pure Python (<5 ms for 1,000 students) with zero external API dependency,
so risk detection and root-cause analysis are always available even in offline mode.
"""

from __future__ import annotations

import math
from statistics import mean, median, pstdev
from typing import Any


def _pearson(xs: list[float], ys: list[float]) -> float:
    n = len(xs)
    if n < 3 or len(ys) != n:
        return 0.0
    mx = mean(xs)
    my = mean(ys)
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    den_x = math.sqrt(sum((x - mx) ** 2 for x in xs))
    den_y = math.sqrt(sum((y - my) ** 2 for y in ys))
    if den_x == 0.0 or den_y == 0.0:
        return 0.0
    return round(num / (den_x * den_y), 3)


def _robust_z_scores(values: list[float]) -> list[float]:
    """Compute modified Z-scores using median/MAD, falling back to mean/std when MAD=0."""
    if len(values) < 3:
        return [0.0 for _ in values]
    med = median(values)
    abs_devs = [abs(v - med) for v in values]
    mad = median(abs_devs)
    if mad > 1e-6:
        return [round(0.6745 * (v - med) / mad, 2) for v in values]
    sd = pstdev(values)
    if sd > 1e-6:
        mu = mean(values)
        return [round((v - mu) / sd, 2) for v in values]
    return [0.0 for _ in values]


def compute_batch_ai_insights(
    batch: dict[str, Any],
    llm_available: bool = False,
    llm_provider: str | None = None,
    llm_model: str | None = None,
) -> dict[str, Any]:
    students: list[dict[str, Any]] = batch.get("students", [])
    summary: dict[str, Any] = batch.get("summary", {})
    clos_map: dict[str, Any] = summary.get("clos", {})
    total_clos = max(1, len(clos_map))

    # 1. At-risk student scoring & 3-tier classification
    at_risk_students: list[dict[str, Any]] = []
    high_cnt = 0
    med_cnt = 0
    safe_cnt = 0

    totals_all: list[float] = []
    qt_ck_gaps: list[tuple[dict[str, Any], float]] = []

    for st in students:
        qt = st.get("calc_qt")
        ck = st.get("calc_ck")
        hp = st.get("calc_total")
        if hp is not None:
            totals_all.append(float(hp))
        if qt is not None and ck is not None and not st.get("is_absent"):
            qt_ck_gaps.append((st, float(qt) - float(ck)))

        clo_passed: dict[str, bool] = st.get("clo_passed") or {}
        failed_clos = [k for k, ok in clo_passed.items() if not ok]
        fail_ratio = len(failed_clos) / total_clos

        score = 0
        reasons: list[str] = []

        if st.get("is_absent"):
            score += 60
            reasons.append("Vắng thi (V)")
        if hp is not None and float(hp) < 4.0:
            score += 45
            reasons.append(f"Điểm HP {float(hp):.1f} < 4.0 (rớt môn)")
        elif hp is not None and float(hp) < 5.5:
            score += 22
            reasons.append(f"Điểm HP {float(hp):.1f} ở vùng cận rớt (4.0–5.4)")

        if failed_clos:
            score += int(round(fail_ratio * 40))
            reasons.append(f"Chưa đạt {len(failed_clos)}/{total_clos} CLO ({', '.join(failed_clos)})")

        if qt is not None and ck is not None and not st.get("is_absent"):
            gap = float(qt) - float(ck)
            if gap >= 3.5:
                score += 15
                reasons.append(f"Tụt dốc mạnh ở cuối kỳ (QT {float(qt):.1f} → CK {float(ck):.1f})")

        score = min(100, score)
        if score >= 50 or (hp is not None and float(hp) < 4.0) or fail_ratio >= 0.5:
            level = "high"
            high_cnt += 1
        elif score >= 20 or len(failed_clos) >= 1:
            level = "medium"
            med_cnt += 1
        else:
            level = "safe"
            safe_cnt += 1

        if level in ("high", "medium"):
            at_risk_students.append(
                {
                    "student_id": st.get("student_id", ""),
                    "full_name": st.get("full_name") or f"{st.get('last_name', '')} {st.get('first_name', '')}".strip(),
                    "risk_level": level,
                    "risk_score": score,
                    "calc_qt": qt,
                    "calc_ck": ck,
                    "calc_total": hp,
                    "letter_grade": st.get("letter_grade", ""),
                    "failed_clos": failed_clos,
                    "reasons": reasons,
                }
            )

    at_risk_students.sort(key=lambda x: (-x["risk_score"], x["calc_total"] if x["calc_total"] is not None else -1.0))

    # 2. Statistical Outlier Detection (QT-CK divergence + robust Z-score)
    outliers: list[dict[str, Any]] = []
    seen_outlier_sids: set[str] = set()

    if qt_ck_gaps:
        gap_vals = [g for _, g in qt_ck_gaps]
        gap_zs = _robust_z_scores(gap_vals)
        for (st, gap), z in zip(qt_ck_gaps, gap_zs):
            if abs(gap) >= 3.5 or abs(z) >= 2.5:
                sid = st.get("student_id", "")
                seen_outlier_sids.add(sid)
                direction = "QT cao bất thường so với CK" if gap > 0 else "CK cao bất thường so với QT"
                outliers.append(
                    {
                        "student_id": sid,
                        "full_name": st.get("full_name") or f"{st.get('last_name', '')} {st.get('first_name', '')}".strip(),
                        "outlier_type": "QT_CK_DIVERGENCE",
                        "calc_qt": st.get("calc_qt"),
                        "calc_ck": st.get("calc_ck"),
                        "calc_total": st.get("calc_total"),
                        "qt_ck_gap": round(gap, 2),
                        "z_score": z,
                        "explanation": f"{direction} (QT={st.get('calc_qt')}, CK={st.get('calc_ck')}, lệch {gap:+.2f}đ, z={z:+.2f}). Nên kiểm tra lại bài thi hoặc ô nhập điểm.",
                    }
                )

    non_absent = [st for st in students if st.get("calc_total") is not None and not st.get("is_absent")]
    if len(non_absent) >= 5:
        hp_vals = [float(st["calc_total"]) for st in non_absent]
        hp_zs = _robust_z_scores(hp_vals)
        for st, z in zip(non_absent, hp_zs):
            sid = st.get("student_id", "")
            if abs(z) >= 2.6 and sid not in seen_outlier_sids:
                seen_outlier_sids.add(sid)
                outliers.append(
                    {
                        "student_id": sid,
                        "full_name": st.get("full_name") or f"{st.get('last_name', '')} {st.get('first_name', '')}".strip(),
                        "outlier_type": "SCORE_ZSCORE_OUTLIER",
                        "calc_qt": st.get("calc_qt"),
                        "calc_ck": st.get("calc_ck"),
                        "calc_total": st.get("calc_total"),
                        "qt_ck_gap": round(float(st["calc_qt"]) - float(st["calc_ck"]), 2)
                        if (st.get("calc_qt") is not None and st.get("calc_ck") is not None)
                        else None,
                        "z_score": z,
                        "explanation": f"Điểm tổng kết {st.get('calc_total')} lệch xa phân bố chung của lớp (z={z:+.2f}).",
                    }
                )

    outliers.sort(key=lambda x: -abs(x["z_score"]))

    # 3. Criterion Impact & Pearson Correlation with Final Score
    crit_buckets: dict[str, list[tuple[float, float]]] = {}
    for st in students:
        if st.get("is_absent") or st.get("calc_total") is None:
            continue
        hp = float(st["calc_total"])
        raw = st.get("raw_scores") or {}
        for k, v in raw.items():
            if isinstance(v, (int, float)):
                crit_buckets.setdefault(k, []).append((float(v), hp))

    criterion_impacts: list[dict[str, Any]] = []
    for code, pairs in crit_buckets.items():
        if len(pairs) < 2:
            continue
        xs = [p[0] for p in pairs]
        ys = [p[1] for p in pairs]
        mx = max(xs)
        # Infer standard rubric scale (10 if scores > 4, else max observed rounded up nicely)
        inferred_max = 10.0 if mx > 4.0 else (round(mx, 1) if mx > 0 else 10.0)
        avg_val = mean(xs)
        avg_pct = round(min(100.0, (avg_val / inferred_max) * 100.0), 1) if inferred_max > 0 else 0.0
        below_60 = sum(1 for x in xs if x < inferred_max * 0.6)
        r_val = _pearson(xs, ys)
        criterion_impacts.append(
            {
                "criterion_code": code,
                "avg_score": round(avg_val, 2),
                "max_score": inferred_max,
                "avg_pct": avg_pct,
                "pearson_r": r_val,
                "below_60_count": below_60,
                "sample_size": len(pairs),
            }
        )

    # Sort bottlenecks first: lowest avg_pct and highest impact correlation
    criterion_impacts.sort(key=lambda x: (x["avg_pct"], -x["pearson_r"]))

    # 4. Headline & Actionable Recommendations
    failing_clos = [c for c in clos_map.values() if float(c.get("rate_pct", 0)) < 70.0]
    if failing_clos:
        fail_names = ", ".join(f"{c['clo_code']} ({c['rate_pct']}%)" for c in failing_clos)
        headline = f"Phát hiện {len(failing_clos)} CLO dưới chuẩn 70% ({fail_names}), {high_cnt} SV nguy cơ cao và {len(outliers)} điểm bất thường thống kê."
    elif high_cnt > 0 or outliers:
        headline = f"Tất cả {len(clos_map)} CLO đều đạt chuẩn ≥70%, nhưng có {high_cnt} SV nguy cơ cao và {len(outliers)} điểm lệch bất thường cần lưu ý."
    else:
        headline = f"Lớp đạt chuẩn tốt: {len(clos_map)}/{len(clos_map)} CLO ≥70%, {safe_cnt}/{len(students)} SV ở nhóm an toàn, không có điểm bất thường."

    recommendations: list[str] = []
    if failing_clos and criterion_impacts:
        worst = criterion_impacts[0]
        recommendations.append(
            f"Điểm nghẽn lớn nhất nằm ở thành phần '{worst['criterion_code']}' (TB {worst['avg_score']}/{worst['max_score']} = {worst['avg_pct']}%, {worst['below_60_count']}/{worst['sample_size']} SV dưới 60%, tương quan r={worst['pearson_r']:+.2f}). Nên tăng bài tập mẫu & ôn tập trực tiếp phần này."
        )
    if high_cnt > 0:
        recommendations.append(
            f"Cần hỗ trợ/phụ đạo sớm cho {high_cnt} sinh viên nhóm Nguy cơ cao (ưu tiên {min(5, high_cnt)} SV có điểm rủi ro cao nhất trong danh sách)."
        )
    if outliers:
        recommendations.append(
            f"Rà soát lại {len(outliers)} trường hợp lệch QT–CK hoặc ngoại lai Z-score để chắc chắn không có lỗi nhập điểm hoặc sai công thức."
        )
    if not recommendations:
        recommendations.append("Duy trì cấu trúc đánh giá hiện tại và tiếp tục theo dõi chuyên cần ở các khóa tiếp theo.")

    return {
        "batch_id": batch.get("id", 0),
        "course_code": batch.get("course_code", ""),
        "class_code": batch.get("class_code", ""),
        "total_students": len(students),
        "high_risk_count": high_cnt,
        "medium_risk_count": med_cnt,
        "safe_count": safe_cnt,
        "outlier_count": len(outliers),
        "headline": headline,
        "at_risk_students": at_risk_students[:15],
        "outliers": outliers[:10],
        "criterion_impacts": criterion_impacts[:8],
        "recommendations": recommendations,
        "llm_available": llm_available,
        "llm_provider": llm_provider,
        "llm_model": llm_model,
    }
