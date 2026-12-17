"""5 Typed Tools for the Deterministic Local QT06 AI Auditor."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Optional

from services.shared.course_presets import COURSE_PRESETS, get_course_preset
from services.shared.db import get_batch_detail, list_batches


def inspect_course_rules(course_code: str) -> dict[str, Any]:
    """Tool 1: Inspect authoritative course rules, criteria weights, CLO max points, and PLO mappings."""
    preset = get_course_preset(course_code)
    return {
        "course_code": preset.code,
        "course_name": preset.name,
        "qt_weight": preset.qt_weight,
        "ck_weight": preset.ck_weight,
        "has_ck": preset.has_ck,
        "individual_threshold": preset.individual_threshold,
        "class_threshold": preset.class_threshold,
        "criteria": [
            {
                "key": c.key,
                "label": c.label,
                "component": c.component,
                "weight_hp": c.weight_hp,
                "scoring_mode": c.scoring_mode,
                "max_raw": c.max_raw,
                "clo_splits": c.clo_splits,
            }
            for c in preset.criteria
        ],
        "clos": [clo.model_dump() for clo in preset.clos],
        "notes": preset.notes,
    }


def audit_formula_anomalies(batch_id: int, db_path: Optional[Path] = None) -> dict[str, Any]:
    """Tool 2: Audit formula anomalies, broken #REF! cells, header copy-paste errors, and Excel discrepancies."""
    batch = get_batch_detail(batch_id, db_path=db_path)
    if batch is None:
        return {"error": f"Không tìm thấy batch {batch_id}."}
    discrepant_students = [
        {
            "student_id": s["student_id"],
            "full_name": s["full_name"],
            "discrepancy_fields": s["discrepancy_fields"],
            "excel_qt": s["excel_qt"],
            "calc_qt": s["calc_qt"],
            "excel_total": s["excel_total"],
            "calc_total": s["calc_total"],
        }
        for s in batch["students"]
        if s["has_discrepancy"]
    ]
    return {
        "batch_id": batch_id,
        "course_code": batch["course_code"],
        "class_code": batch["class_code"],
        "anomaly_count": len(batch["anomalies"]),
        "anomalies": batch["anomalies"],
        "discrepancy_count": len(discrepant_students),
        "discrepant_students": discrepant_students[:20],
    }


def trace_student_clo(batch_id: int, student_id: str, db_path: Optional[Path] = None) -> dict[str, Any]:
    """Tool 3: Trace exact source cells, raw scores, CLO breakdown, and pass/fail status for a student."""
    batch = get_batch_detail(batch_id, db_path=db_path)
    if batch is None:
        return {"error": f"Không tìm thấy batch {batch_id}."}
    preset = get_course_preset(batch["course_code"])
    target = next((s for s in batch["students"] if s["student_id"] == student_id), None)
    if target is None:
        return {"error": f"Không tìm thấy MSSV '{student_id}' trong batch {batch_id}."}

    contributions = []
    for crit in preset.criteria:
        val = target["raw_scores"].get(crit.key)
        contributions.append(
            {
                "criterion": crit.key,
                "label": crit.label,
                "source_cell": target["source_cells"].get(crit.key, ""),
                "raw_score": val,
                "clo_splits": crit.clo_splits,
            }
        )
    return {
        "batch_id": batch_id,
        "course_code": batch["course_code"],
        "student_id": target["student_id"],
        "full_name": target["full_name"],
        "is_absent": target["is_absent"],
        "absent_fields": target["absent_fields"],
        "calc_qt": target["calc_qt"],
        "calc_ck": target["calc_ck"],
        "calc_total": target["calc_total"],
        "letter_grade": target["letter_grade"],
        "clo_scores": target["clo_scores"],
        "clo_passed": target["clo_passed"],
        "contributions": contributions,
    }


def explain_discrepancy(
    batch_id: int,
    student_id: Optional[str] = None,
    db_path: Optional[Path] = None,
) -> dict[str, Any]:
    """Tool 4: Explain root cause of Excel vs App discrepancies in a batch or for a specific student."""
    batch = get_batch_detail(batch_id, db_path=db_path)
    if batch is None:
        return {"error": f"Không tìm thấy batch {batch_id}."}
    targets = [
        s
        for s in batch["students"]
        if s["has_discrepancy"] and (student_id is None or s["student_id"] == student_id)
    ]
    explanations = []
    for s in targets:
        reasons = []
        if batch["course_code"] == "COS321" and any(a.get("code") == "FORMULA_ANOMALY" for a in batch["anomalies"]):
            reasons.append(
                "Công thức Excel tại Mẫu_bảng_điểm!L đã tráo trọng số Buổi 4 (I*0.15 thay vì 0.10) và Buổi 5 (J*0.10 thay vì 0.15). "
                f"App tính đúng theo tiêu đề I8=10%, J8=15%: QT={s['calc_qt']} so với Excel QT={s['excel_qt']}."
            )
        elif "HP" in s["discrepancy_fields"] and s["excel_total"] == s["calc_total_mround"]:
            reasons.append(
                f"Khác biệt làm tròn kép QT06: Excel TongHop_CLO dùng MROUND((QT+CK)/2, 0.5)={s['excel_total']}, "
                f"còn BM05a dùng ROUND((QT+CK)/2, 1)={s['calc_total']}."
            )
        else:
            reasons.append(
                f"Sai lệch ở {', '.join(s['discrepancy_fields'])}: App(QT={s['calc_qt']}, CK={s['calc_ck']}, HP={s['calc_total']}) "
                f"vs Excel(QT={s['excel_qt']}, CK={s['excel_ck']}, HP={s['excel_total']})."
            )
        explanations.append(
            {
                "student_id": s["student_id"],
                "full_name": s["full_name"],
                "discrepancy_fields": s["discrepancy_fields"],
                "explanation": " ".join(reasons),
            }
        )
    return {
        "batch_id": batch_id,
        "course_code": batch["course_code"],
        "discrepancy_count": len(explanations),
        "explanations": explanations,
    }


def verify_qt06_readiness(batch_id: int, db_path: Optional[Path] = None) -> dict[str, Any]:
    """Tool 5: Verify if batch is ready to finalize and export all 5 Excel + 2 DOCX QT06 deliverables."""
    batch = get_batch_detail(batch_id, db_path=db_path)
    if batch is None:
        return {"error": f"Không tìm thấy batch {batch_id}."}

    decided_keys = {(d["student_id"], d["field_name"]) for d in batch["decisions"]}
    pending_reconciliations = []
    missing_or_exempt_students = []
    partial_reconciliation_count = 0
    for s in batch["students"]:
        if s["has_discrepancy"]:
            for fld in s["discrepancy_fields"]:
                if (s["student_id"], fld) not in decided_keys:
                    pending_reconciliations.append(f"{s['student_id']} ({fld})")
        if s.get("missing_fields"):
            missing_or_exempt_students.append(
                f"{s['student_id']} (Thiếu điểm: {', '.join(s['missing_fields'])})"
            )
        if s.get("exempt_fields"):
            missing_or_exempt_students.append(
                f"{s['student_id']} (Miễn (M): {', '.join(s['exempt_fields'])})"
            )
        if s.get("reconciliation_status") in ("partial_missing_total", "partial_missing_excel"):
            partial_reconciliation_count += 1

    critical_anomalies = [a for a in batch["anomalies"] if a.get("severity") == "critical"]
    clos_failing = [
        k for k, v in batch["summary"].get("clos", {}).items() if v.get("conclusion") != "Đạt"
    ]
    ready_to_finalize = (
        len(batch["errors"]) == 0
        and len(pending_reconciliations) == 0
        and len(missing_or_exempt_students) == 0
    )

    return {
        "batch_id": batch_id,
        "course_code": batch["course_code"],
        "status": batch["status"],
        "ready_to_finalize": ready_to_finalize,
        "error_count": len(batch["errors"]),
        "pending_reconciliations": pending_reconciliations,
        "missing_or_exempt_students": missing_or_exempt_students,
        "partial_reconciliation_count": partial_reconciliation_count,
        "critical_anomalies": [a.get("message") for a in critical_anomalies],
        "clos_failing_70pct": clos_failing,
        "deliverables": [
            "TinhDiemCLO.xlsx",
            "2024_BM02b_QT06_DBCL_KH_danh_gia_CDR_CTDT.xlsx",
            "2024_BM04_QT06_DBCL_Tong_hop_KTDG_CDR_HP.xlsx",
            "2024_BM05a,b_QT06_DBCL_Tong_hop_du_lieu_diem.xlsx",
            "2024_BM06_QT06_DBCL_Danh_gia_CDR_HP.xlsx",
            "So_theo_doi_KTDG.docx",
            "Rubric.docx",
        ],
    }


def draft_improvement_report(batch_id: int, db_path: Optional[Path] = None) -> dict[str, Any]:
    """Tool 6: Draft academic Vietnamese QT06 improvement & analysis paragraph for Sổ theo dõi / BM06."""
    batch = get_batch_detail(batch_id, db_path=db_path)
    if batch is None:
        return {"error": f"Không tìm thấy batch {batch_id}."}

    preset = get_course_preset(batch["course_code"])
    summary = batch.get("summary") or {}
    clos_map = summary.get("clos") or {}
    total_sv = int(summary.get("total_students") or len(batch.get("students") or []))
    absent_cnt = int(summary.get("absent_count") or 0)
    avg_score = float(summary.get("average_score") or 0.0)

    passed_clos: list[str] = []
    failed_clos: list[str] = []
    for clo in preset.clos:
        info = clos_map.get(clo.code) or {}
        pct = float(info.get("rate_pct") or 0.0)
        if pct >= 70.0:
            passed_clos.append(f"{clo.code} ({pct:.1f}%)")
        else:
            failed_clos.append(f"{clo.code} ({pct:.1f}%)")

    # Identify weak criteria (average < 60% of max_raw)
    students = batch.get("students") or []
    weak_criteria: list[str] = []
    for crit in preset.criteria:
        vals = [
            float(s["raw_scores"][crit.key])
            for s in students
            if not s.get("is_absent") and isinstance((s.get("raw_scores") or {}).get(crit.key), (int, float))
        ]
        if vals and crit.max_raw > 0:
            ratio = (sum(vals) / len(vals)) / crit.max_raw
            if ratio < 0.60:
                weak_criteria.append(f"{crit.key} – {crit.label} (TB {sum(vals)/len(vals):.2f}/{crit.max_raw:g})")

    lines = [
        f"Kết quả đánh giá học phần {preset.name} ({preset.code}) – Lớp {batch.get('class_code', '')} (Sĩ số lấy mẫu: {total_sv} SV, điểm HP trung bình: {avg_score:.2f}/10, vắng: {absent_cnt} SV):"
    ]
    if passed_clos:
        lines.append(f"- Các chuẩn đầu ra đạt yêu cầu QT06 (≥70% SV đạt ≥60% điểm tối đa): {', '.join(passed_clos)}.")
    if failed_clos:
        lines.append(
            f"- Các chuẩn đầu ra chưa đạt ngưỡng 70%: {', '.join(failed_clos)}. "
            + (f"Tiêu chí có mức điểm thấp cần lưu ý: {'; '.join(weak_criteria)}. " if weak_criteria else "")
            + "Giải pháp cải tiến: Bổ sung bài tập mẫu có hướng dẫn, tăng thời lượng ôn tập giải thuật/thực hành trọng tâm cho các tiêu chí gắn với nhóm CLO chưa đạt, và nhắc nhở chuyên cần sớm từ tuần 3."
        )
    else:
        lines.append("- Toàn bộ chuẩn đầu ra đều đạt chuẩn ≥70%; đề xuất tiếp tục duy trì Rubric hiện hành và cập nhật ngân hàng câu hỏi đánh giá định kỳ.")

    if batch.get("anomalies"):
        lines.append(f"- Ghi chú kiểm toán dữ liệu nguồn: Đã phát hiện {len(batch['anomalies'])} cảnh báo công thức/biểu mẫu trong tệp gốc và chuẩn hóa theo quy trình QT06.")

    draft_text = "\n".join(lines)
    return {
        "batch_id": batch_id,
        "course_code": batch["course_code"],
        "class_code": batch["class_code"],
        "passed_clos": passed_clos,
        "failed_clos": failed_clos,
        "weak_criteria": weak_criteria,
        "draft_text": draft_text,
    }


def summarize_scope_governance(
    *,
    user_role: str = "lecturer",
    username: str = "",
    department_code: str = "",
    faculty_code: str = "",
    db_path: Optional[Path] = None,
) -> dict[str, Any]:
    """Tool 7: Strictly scope-isolated governance summary for Lecturer / Dept Head / Faculty Admin / QA."""
    role = (user_role or "lecturer").strip().lower()
    if role in ("admin", "qa_admin"):
        batches = list_batches(db_path=db_path)
        scope_label = "Toàn trường HUTECH (DKC)"
    elif role == "faculty_admin":
        batches = list_batches(faculty_code=faculty_code or "CNTT", db_path=db_path)
        scope_label = f"Khoa {faculty_code or 'CNTT'}"
    elif role == "dept_head":
        batches = list_batches(department_code=department_code or "BM_KHDL", db_path=db_path)
        scope_label = f"Bộ môn {department_code or 'BM_KHDL'}"
    else:
        batches = list_batches(owner_username=username, db_path=db_path) if username else []
        scope_label = f"Cá nhân giảng viên ({username})"

    finalized_count = sum(1 for b in batches if b["status"] == "finalized")
    pending_count = len(batches) - finalized_count
    total_anomalies = sum(int(b.get("anomaly_count") or 0) for b in batches)
    total_discrepancies = sum(int(b.get("discrepancy_count") or 0) for b in batches)

    classes_below_70: list[dict[str, Any]] = []
    unfinalized_classes: list[str] = []
    for b in batches:
        if b["status"] != "finalized":
            unfinalized_classes.append(f"{b['course_code']}-{b['class_code']} (ID {b['id']}, {b['status']})")
        det = get_batch_detail(b["id"], db_path=db_path)
        if det:
            clos = (det.get("summary") or {}).get("clos") or {}
            low_clos = [f"{k}:{v.get('rate_pct')}%" for k, v in clos.items() if float(v.get("rate_pct") or 0) < 70.0]
            if low_clos:
                classes_below_70.append(
                    {
                        "batch_id": b["id"],
                        "course_code": b["course_code"],
                        "class_code": b["class_code"],
                        "owner": b["owner_username"],
                        "low_clos": low_clos,
                    }
                )

    return {
        "scope_label": scope_label,
        "user_role": role,
        "total_batches": len(batches),
        "finalized_count": finalized_count,
        "pending_count": pending_count,
        "total_anomalies": total_anomalies,
        "total_discrepancies": total_discrepancies,
        "classes_below_70": classes_below_70,
        "unfinalized_classes": unfinalized_classes,
    }


def detect_course_in_text(text: str) -> Optional[str]:
    m = re.search(r"\b(CMP6086|CMP1048|COS120_CHECKLIST|COS120|COS321)\b", text.upper())
    return m.group(1) if m else None


def detect_student_id_in_text(text: str) -> Optional[str]:
    m = re.search(r"\b(\d{9,12})\b", text)
    return m.group(1) if m else None
