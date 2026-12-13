"""5 Typed Tools for the Deterministic Local QT06 AI Auditor."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Optional

from services.shared.course_presets import COURSE_PRESETS, get_course_preset
from services.shared.db import get_batch_detail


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
    for s in batch["students"]:
        if s["has_discrepancy"]:
            for fld in s["discrepancy_fields"]:
                if (s["student_id"], fld) not in decided_keys:
                    pending_reconciliations.append(f"{s['student_id']} ({fld})")

    critical_anomalies = [a for a in batch["anomalies"] if a.get("severity") == "critical"]
    clos_failing = [
        k for k, v in batch["summary"].get("clos", {}).items() if v.get("conclusion") != "Đạt"
    ]
    ready_to_finalize = len(batch["errors"]) == 0 and len(pending_reconciliations) == 0

    return {
        "batch_id": batch_id,
        "course_code": batch["course_code"],
        "status": batch["status"],
        "ready_to_finalize": ready_to_finalize,
        "error_count": len(batch["errors"]),
        "pending_reconciliations": pending_reconciliations,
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


def detect_course_in_text(text: str) -> Optional[str]:
    m = re.search(r"\b(CMP6086|CMP1048|COS120_CHECKLIST|COS120|COS321)\b", text.upper())
    return m.group(1) if m else None


def detect_student_id_in_text(text: str) -> Optional[str]:
    m = re.search(r"\b(\d{9,12})\b", text)
    return m.group(1) if m else None
