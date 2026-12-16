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
from services.shared.schemas import AgentAskRequest, AgentAskResponse, AgentToolTrace, BatchAiInsightsDTO  # noqa: E402
from ai_analytics import compute_batch_ai_insights  # noqa: E402
from llm_engine import get_last_llm_error, get_llm_config, try_run_llm_agent  # noqa: E402
from tools import (  # noqa: E402
    audit_formula_anomalies,
    detect_course_in_text,
    detect_student_id_in_text,
    draft_improvement_report,
    explain_discrepancy,
    inspect_course_rules,
    summarize_scope_governance,
    trace_student_clo,
    verify_qt06_readiness,
)

app = FastAPI(title="QT06 AI Auditor Agent Service", version="2.0.0")


def get_batch_ai_insights(batch_id: int, db_path: Optional[Path] = None) -> Optional[BatchAiInsightsDTO]:
    batch = get_batch_detail(batch_id, db_path=db_path)
    if batch is None:
        return None
    cfg = get_llm_config()
    raw = compute_batch_ai_insights(
        batch,
        llm_available=cfg is not None,
        llm_provider=cfg["provider"] if cfg else None,
        llm_model=cfg["model"] if cfg else None,
    )
    return BatchAiInsightsDTO(**raw)


def _dispatch_tool(
    tool_name: str,
    args: dict[str, Any],
    req: AgentAskRequest,
    default_course_code: str,
    db_path: Optional[Path] = None,
) -> Any:
    bid = args.get("batch_id", req.batch_id)
    if bid is not None:
        try:
            bid = int(bid)
        except Exception:
            bid = req.batch_id

    if tool_name == "analyze_class_ai_insights":
        if bid is None:
            return {"error": "Chưa có đợt tính điểm (batch_id) nào được mở."}
        ins = get_batch_ai_insights(bid, db_path=db_path)
        return ins.model_dump() if ins is not None else {"error": f"Không tìm thấy batch {bid}."}
    if tool_name == "trace_student_clo":
        if bid is None:
            return {"error": "Chưa có đợt tính điểm (batch_id) nào được mở."}
        return trace_student_clo(bid, str(args.get("student_id", "")), db_path=db_path)
    if tool_name == "explain_discrepancy":
        if bid is None:
            return {"error": "Chưa có đợt tính điểm (batch_id) nào được mở."}
        return explain_discrepancy(bid, args.get("student_id"), db_path=db_path)
    if tool_name == "audit_formula_anomalies":
        if bid is None:
            return {"error": "Chưa có đợt tính điểm (batch_id) nào được mở."}
        return audit_formula_anomalies(bid, db_path=db_path)
    if tool_name == "verify_qt06_readiness":
        if bid is None:
            return {"error": "Chưa có đợt tính điểm (batch_id) nào được mở."}
        return verify_qt06_readiness(bid, db_path=db_path)
    if tool_name == "draft_improvement_report":
        if bid is None:
            return {"error": "Chưa có đợt tính điểm (batch_id) nào được mở."}
        return draft_improvement_report(bid, db_path=db_path)
    if tool_name == "summarize_scope_governance":
        return summarize_scope_governance(
            user_role=req.user_role,
            username=req.username,
            department_code=req.department_code,
            faculty_code=req.faculty_code,
            db_path=db_path,
        )
    if tool_name == "inspect_course_rules":
        return inspect_course_rules(str(args.get("course_code") or default_course_code))
    return {"error": f"Unknown tool: {tool_name}"}


def run_agent_query(req: AgentAskRequest, db_path: Optional[Path] = None) -> AgentAskResponse:
    q = req.question.strip()
    low = q.lower()
    traces: list[AgentToolTrace] = []
    data: dict[str, Any] = {}
    parts: list[str] = []

    batch = get_batch_detail(req.batch_id, db_path=db_path) if req.batch_id is not None else None
    course_code = req.course_code or detect_course_in_text(q) or (batch["course_code"] if batch else "CMP6086")

    # 0. Prefer real tool-calling LLM (Gemini / Groq / OpenAI-compatible) when API key is configured
    batch_context: Optional[str] = None
    if batch is not None:
        ins = compute_batch_ai_insights(batch)
        clos_raw = batch.get("summary", {}).get("clos", {})
        clo_list = list(clos_raw.values()) if isinstance(clos_raw, dict) else list(clos_raw)
        clo_str = ", ".join(f"{c['clo_code']}={c['rate_pct']}% ({c['conclusion']})" for c in clo_list)
        risk_str = "; ".join(
            f"{s['student_id']} {s['full_name']} (QT={s['calc_qt']}, CK={s['calc_ck']}, HP={s['calc_total']}, {s['letter_grade']}, rủi ro {s['risk_score']}/100: {', '.join(s['reasons'][:2])})"
            for s in ins["at_risk_students"][:8]
        ) or "Không có"
        out_str = "; ".join(
            f"{o['student_id']} {o['full_name']} ({o['explanation']})"
            for o in ins["outliers"][:5]
        ) or "Không có"
        batch_context = (
            f"- Học phần: {batch['course_code']} – {batch.get('course_name', '')} | Lớp: {batch.get('class_code', '')} | Tổng SV: {ins['total_students']} | ĐTB: {batch.get('summary', {}).get('average_score', 0)}\n"
            f"- Tỉ lệ đạt CLO (chuẩn 70%): {clo_str}\n"
            f"- Phân nhóm rủi ro: Cao={ins['high_risk_count']}, Theo dõi={ins['medium_risk_count']}, An toàn={ins['safe_count']}\n"
            f"- SV cần hỗ trợ: {risk_str}\n"
            f"- Điểm bất thường QT-CK/Z-score: {out_str}"
        )

    llm_resp = try_run_llm_agent(
        req=req,
        course_code=course_code,
        tool_executor=lambda name, fargs: _dispatch_tool(name, fargs, req, course_code, db_path=db_path),
        batch_context=batch_context,
    )
    if llm_resp is not None:
        return llm_resp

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

    # 3b. AI/ML Risk, Outlier & Correlation Analysis
    if any(k in low for k in ("rủi ro", "nguy cơ", "rớt", "nhóm yếu", "bất thường", "ngoại lai", "z-score", "tương quan", "nguyên nhân", "phụ đạo", "phân tích sâu")):
        if batch is not None:
            ins = compute_batch_ai_insights(batch)
            traces.append(
                AgentToolTrace(
                    tool="analyze_class_ai_insights",
                    arguments={"batch_id": req.batch_id},
                    result_summary=f"high_risk={ins['high_risk_count']}, outliers={ins['outlier_count']}",
                )
            )
            data["ai_insights"] = ins
            lines = [f"**AI Phân tích Rủi ro & Bất thường ({batch['course_code']} – Lớp {batch['class_code']})**: {ins['headline']}"]
            if ins["at_risk_students"]:
                top_risk = "; ".join(
                    f"{s['student_id']} ({s['full_name']}, điểm rủi ro {s['risk_score']}/100)"
                    for s in ins["at_risk_students"][:5]
                )
                lines.append(f"- Nhóm SV cần ưu tiên hỗ trợ: {top_risk}.")
            if ins["outliers"]:
                top_out = "; ".join(f"{o['student_id']} ({o['explanation']})" for o in ins["outliers"][:3])
                lines.append(f"- Điểm bất thường thống kê: {top_out}")
            if ins["recommendations"]:
                lines.append("- Khuyến nghị: " + " ".join(ins["recommendations"][:2]))
            parts.append("\n".join(lines))

    # 4a. Direct CLO attainment check ("CLO nào chưa đạt?", "CLO dưới 70%")
    asks_clo_status = ("clo" in low) and any(k in low for k in ("chưa đạt", "không đạt", "dưới 70", "đạt", "tỉ lệ", "tỷ lệ"))
    if asks_clo_status and batch is not None:
        clos_raw = batch.get("summary", {}).get("clos", {})
        clo_items = list(clos_raw.values()) if isinstance(clos_raw, dict) else list(clos_raw)
        failing = [c for c in clo_items if float(c.get("rate_pct", 0)) < 70.0]
        detail_str = ", ".join(f"{c['clo_code']} ({c['rate_pct']}%)" for c in clo_items)
        traces.append(
            AgentToolTrace(
                tool="verify_qt06_readiness",
                arguments={"batch_id": req.batch_id, "focus": "clo_attainment"},
                result_summary=f"{len(failing)}/{len(clo_items)} CLOs below 70%",
            )
        )
        data["clo_attainment"] = {
            "total_clos": len(clo_items),
            "failing_clos": [c["clo_code"] for c in failing],
            "details": clo_items,
        }
        if failing:
            fail_str = ", ".join(f"{c['clo_code']} ({c['rate_pct']}%)" for c in failing)
            parts.append(
                f"**Kết quả đạt CLO ({batch['course_code']} – Lớp {batch['class_code']})**: "
                f"Có **{len(failing)}/{len(clo_items)} CLO chưa đạt** ngưỡng 70%: {fail_str}. "
                f"Chi tiết toàn bộ: {detail_str}."
            )
        else:
            parts.append(
                f"**Kết quả đạt CLO ({batch['course_code']} – Lớp {batch['class_code']})**: "
                f"**0/{len(clo_items)} CLO chưa đạt** — tất cả {len(clo_items)}/{len(clo_items)} CLO đều đạt ngưỡng ≥ 70% ({detail_str})."
            )

    # 4b. Readiness check
    if any(k in low for k in ("chốt", "xuất", "sẵn sàng", "readiness", "finalize", "export")) or (
        "đạt" in low and not asks_clo_status
    ):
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
            status_txt = "Sẵn sàng chốt sổ & xuất 8 tệp QT06" if res.get("ready_to_finalize") else f"Chưa sẵn sàng (còn {len(res.get('pending_reconciliations', []))} sinh viên chưa đối soát)"
            parts.append(f"**Kiểm tra điều kiện QT06**: {status_txt}.")
            if res.get("clos_failing_70pct"):
                parts.append(f"Lưu ý các CLO chưa đạt ngưỡng lớp 70%: {', '.join(res['clos_failing_70pct'])}.")

    # 5. Draft improvement report (Sổ theo dõi / BM06)
    if any(k in low for k in ("cải tiến", "nhận xét", "soạn báo cáo", "giải pháp")):
        if req.batch_id is not None:
            res = draft_improvement_report(req.batch_id, db_path=db_path)
            traces.append(
                AgentToolTrace(
                    tool="draft_improvement_report",
                    arguments={"batch_id": req.batch_id},
                    result_summary=f"Drafted QT06 report ({len(res.get('failed_clos', []))} CLOs < 70%)",
                )
            )
            data["improvement_report"] = res
            parts.append(f"**Dự thảo Phân tích kết quả & Giải pháp cải tiến QT06**:\n{res.get('draft_text', res.get('error', ''))}")
        else:
            parts.append("Vui lòng chọn một lớp học phần (batch) để AI soạn mục Phân tích & Giải pháp cải tiến.")

    # 6. Scope-isolated governance summary
    if any(k in low for k in ("tổng hợp", "tiến độ", "bộ môn", "khoa", "toàn trường", "chưa chốt", "quản trị", "điểm nghẽn")):
        res = summarize_scope_governance(
            user_role=req.user_role,
            username=req.username,
            department_code=req.department_code,
            faculty_code=req.faculty_code,
            db_path=db_path,
        )
        traces.append(
            AgentToolTrace(
                tool="summarize_scope_governance",
                arguments={"user_role": req.user_role, "scope": res["scope_label"]},
                result_summary=f"{res['total_batches']} classes ({res['finalized_count']} finalized, {res['pending_count']} pending)",
            )
        )
        data["governance_summary"] = res
        gov_lines = [
            f"**Tổng hợp quản trị QT06 ({res['scope_label']})**: "
            f"{res['total_batches']} lớp học phần ({res['finalized_count']} đã chốt, {res['pending_count']} đang xử lý/chờ chốt), "
            f"{res['total_anomalies']} cảnh báo công thức, {res['total_discrepancies']} chênh lệch điểm."
        ]
        if res["classes_below_70"]:
            below_str = "; ".join(f"{c['course_code']}-{c['class_code']} ({', '.join(c['low_clos'])})" for c in res["classes_below_70"][:5])
            gov_lines.append(f"- Lớp có CLO dưới chuẩn 70%: {below_str}.")
        if res["unfinalized_classes"]:
            gov_lines.append(f"- Lớp chưa chốt hồ sơ: {', '.join(res['unfinalized_classes'][:5])}.")
        parts.append("\n".join(gov_lines))

    # 7. Course rules (default fallback or explicit rule inquiry)
    if not traces or any(k in low for k in ("quy tắc", "rule", "trọng số", "tỷ trọng", "preset", "cách tính")):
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
        engine_mode="deterministic-offline",
        model_name=None,
    )


@app.get("/health")
def health():
    cfg = get_llm_config()
    return {
        "status": "ok",
        "service": "agent-service",
        "llm_available": cfg is not None,
        "llm_provider": cfg["provider"] if cfg else None,
        "llm_model": cfg["model"] if cfg else None,
        "last_error": get_last_llm_error(),
    }


@app.get("/insights/{batch_id}", response_model=BatchAiInsightsDTO)
def insights_endpoint(batch_id: int):
    res = get_batch_ai_insights(batch_id)
    if res is None:
        from fastapi import HTTPException

        raise HTTPException(status_code=404, detail=f"Batch {batch_id} không tồn tại.")
    return res


@app.post("/ask", response_model=AgentAskResponse)
def ask_endpoint(req: AgentAskRequest):
    return run_agent_query(req)
