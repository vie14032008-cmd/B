"""AI Auditor Agent Microservice (port 8004) — local deterministic QT06 Auditor with 5 typed tools."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Optional

from fastapi import FastAPI

ROOT_DIR = Path(__file__).resolve().parents[2]
SERVICE_DIR = Path(__file__).resolve().parent
for p in (str(ROOT_DIR), str(SERVICE_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from services.shared.db import get_batch_detail  # noqa: E402
from services.shared.schemas import AgentAskRequest, AgentAskResponse, AgentToolTrace  # noqa: E402
from tools import (  # noqa: E402
    audit_formula_anomalies,
    detect_course_in_text,
    detect_student_id_in_text,
    explain_discrepancy,
    inspect_course_rules,
    trace_student_clo,
    verify_qt06_readiness,
)

app = FastAPI(title="QT06 AI Auditor Agent Service", version="1.0.0")


def run_agent_query(req: AgentAskRequest, db_path: Optional[Path] = None) -> AgentAskResponse:
    q = req.question.strip()
    low = q.lower()
    traces: list[AgentToolTrace] = []
    data: dict[str, Any] = {}
    parts: list[str] = []

    batch = get_batch_detail(req.batch_id, db_path=db_path) if req.batch_id is not None else None
    course_code = req.course_code or detect_course_in_text(q) or (batch["course_code"] if batch else "CMP6086")
    sid = detect_student_id_in_text(q)

    # 1. Trace specific student if MSSV detected
    if sid and req.batch_id is not None:
        res = trace_student_clo(req.batch_id, sid, db_path=db_path)
        traces.append(
            AgentToolTrace(
                tool="trace_student_clo",
                arguments={"batch_id": req.batch_id, "student_id": sid},
                result_summary=f"Traced {res.get('full_name', sid)} ({res.get('letter_grade', 'N/A')})",
            )
        )
        data["student_trace"] = res
        if "error" not in res:
            clos_txt = ", ".join(f"{k}={v}" for k, v in res["clo_scores"].items() if k.startswith("CLO"))
            parts.append(
                f"**Truy vết sinh viên {res['student_id']} ({res['full_name']})**: "
                f"QT={res['calc_qt']}, CK={res['calc_ck']}, HP={res['calc_total']} ({res['letter_grade']}). "
                f"Điểm CLO: {clos_txt}."
            )
        else:
            parts.append(res["error"])

    # 2. Discrepancy explanation
    if any(k in low for k in ("lệch", "chênh", "discrepancy", "khác", "sai số", "làm tròn")):
        if req.batch_id is not None:
            res = explain_discrepancy(req.batch_id, sid, db_path=db_path)
            traces.append(
                AgentToolTrace(
                    tool="explain_discrepancy",
                    arguments={"batch_id": req.batch_id, "student_id": sid},
                    result_summary=f"Found {res.get('discrepancy_count', 0)} discrepancy items",
                )
            )
            data["discrepancy"] = res
            if res.get("explanations"):
                exp_lines = [f"- {e['student_id']} ({e['full_name']}): {e['explanation']}" for e in res["explanations"][:5]]
                parts.append("**Giải thích chênh lệch Excel vs App**:\n" + "\n".join(exp_lines))
            else:
                parts.append("Batch này không có sinh viên nào bị chênh lệch giữa App và Excel.")

    # 3. Formula / anomaly audit
    if any(k in low for k in ("lỗi", "công thức", "anomaly", "audit", "kiểm tra", "tráo", "copy", "ref")):
        if req.batch_id is not None:
            res = audit_formula_anomalies(req.batch_id, db_path=db_path)
            traces.append(
                AgentToolTrace(
                    tool="audit_formula_anomalies",
                    arguments={"batch_id": req.batch_id},
                    result_summary=f"{res.get('anomaly_count', 0)} anomalies, {res.get('discrepancy_count', 0)} discrepancies",
                )
            )
            data["anomaly_audit"] = res
            if res.get("anomalies"):
                a_lines = [f"- [{a['severity'].upper()}] {a['sheet']}!{a['cell']}: {a['message']}" for a in res["anomalies"]]
                parts.append("**Kiểm toán công thức & dữ liệu nguồn**:\n" + "\n".join(a_lines))
            else:
                parts.append("Không phát hiện bất thường công thức Excel trong batch này.")

    # 4. Readiness check
    if any(k in low for k in ("chốt", "xuất", "sẵn sàng", "readiness", "finalize", "export", "đạt")):
        if req.batch_id is not None:
            res = verify_qt06_readiness(req.batch_id, db_path=db_path)
            traces.append(
                AgentToolTrace(
                    tool="verify_qt06_readiness",
                    arguments={"batch_id": req.batch_id},
                    result_summary=f"ready_to_finalize={res.get('ready_to_finalize')}",
                )
            )
            data["readiness"] = res
            status_txt = "Sẵn sàng chốt sổ & xuất 7 tệp QT06" if res.get("ready_to_finalize") else f"Chưa sẵn sàng (còn {len(res.get('pending_reconciliations', []))} sinh viên chưa đối soát)"
            parts.append(f"**Kiểm tra điều kiện QT06**: {status_txt}.")
            if res.get("clos_failing_70pct"):
                parts.append(f"Lưu ý các CLO chưa đạt ngưỡng lớp 70%: {', '.join(res['clos_failing_70pct'])}.")

    # 5. Course rules (default fallback or explicit rule inquiry)
    if not traces or any(k in low for k in ("quy tắc", "rule", "trọng số", "tỷ trọng", "clo", "preset", "cách tính")):
        res = inspect_course_rules(course_code)
        traces.append(
            AgentToolTrace(
                tool="inspect_course_rules",
                arguments={"course_code": course_code},
                result_summary=f"{res['course_code']} ({len(res['clos'])} CLOs, {len(res['criteria'])} criteria)",
            )
        )
        data["course_rules"] = res
        clo_str = "; ".join(f"{c['code']} max {c['max_point']}đ ({int(c['weight']*100)}%)" for c in res["clos"])
        parts.append(f"**Quy tắc học phần {res['course_code']} – {res['course_name']}**: {clo_str}.")

    return AgentAskResponse(
        answer="\n\n".join(parts),
        tool_traces=traces,
        data=data,
    )


@app.get("/health")
def health():
    return {"status": "ok", "service": "agent-service"}


@app.post("/ask", response_model=AgentAskResponse)
def ask_endpoint(req: AgentAskRequest):
    return run_agent_query(req)
