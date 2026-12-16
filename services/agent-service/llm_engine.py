"""Real LLM Function-Calling Engine for QT06 AI Assistant.

Supports free-tier Google Gemini API (GEMINI_API_KEY) and Groq / OpenAI-compatible
APIs (GROQ_API_KEY or OPENAI_API_KEY) using pure httpx with native tool-calling.
Grading math stays 100% deterministic via tool execution; reasoning, diagnosis,
and natural Vietnamese generation are performed by the real LLM.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Callable, Optional

import httpx

from services.shared.schemas import AgentAskRequest, AgentAskResponse, AgentToolTrace


def get_llm_config() -> Optional[dict[str, str]]:
    """Detect configured LLM provider from environment variables."""
    gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if gemini_key:
        return {
            "provider": "gemini",
            "api_key": gemini_key,
            "model": os.environ.get("QT06_LLM_MODEL", "gemini-flash-lite-latest").strip() or "gemini-flash-lite-latest",
            "base_url": os.environ.get(
                "QT06_GEMINI_BASE_URL",
                "https://generativelanguage.googleapis.com/v1beta",
            ).rstrip("/"),
        }

    groq_key = os.environ.get("GROQ_API_KEY", "").strip()
    if groq_key:
        return {
            "provider": "groq",
            "api_key": groq_key,
            "model": os.environ.get("QT06_LLM_MODEL", "llama-3.3-70b-versatile").strip() or "llama-3.3-70b-versatile",
            "base_url": os.environ.get("QT06_LLM_BASE_URL", "https://api.groq.com/openai/v1").rstrip("/"),
        }

    openai_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if openai_key:
        return {
            "provider": "openai",
            "api_key": openai_key,
            "model": os.environ.get("QT06_LLM_MODEL", "gpt-4o-mini").strip() or "gpt-4o-mini",
            "base_url": os.environ.get("QT06_LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/"),
        }

    return None


TOOL_SPECS: list[dict[str, Any]] = [
    {
        "name": "analyze_class_ai_insights",
        "description": "Phân tích sâu bằng AI/thống kê cho lớp học phần đang mở: phân nhóm sinh viên nguy cơ cao/trung bình/an toàn, phát hiện điểm lệch QT-CK hoặc ngoại lai Z-score, tính tương quan Pearson giữa từng bài kiểm tra và điểm tổng để chỉ ra điểm nghẽn CLO.",
        "parameters": {
            "type": "object",
            "properties": {
                "batch_id": {"type": "integer", "description": "ID của đợt tính điểm (batch) hiện tại."}
            },
            "required": ["batch_id"],
        },
    },
    {
        "name": "verify_qt06_readiness",
        "description": "Kiểm tra điều kiện chốt hồ sơ QT06 (8 tệp), danh sách CLO chưa đạt ngưỡng 70% và số sinh viên chưa đối soát.",
        "parameters": {
            "type": "object",
            "properties": {
                "batch_id": {"type": "integer", "description": "ID của đợt tính điểm."}
            },
            "required": ["batch_id"],
        },
    },
    {
        "name": "audit_formula_anomalies",
        "description": "Kiểm toán các lỗi công thức Excel ẩn (ví dụ tráo trọng số, lệch công thức giữa các dòng) và cảnh báo dữ liệu nguồn.",
        "parameters": {
            "type": "object",
            "properties": {
                "batch_id": {"type": "integer", "description": "ID của đợt tính điểm."}
            },
            "required": ["batch_id"],
        },
    },
    {
        "name": "explain_discrepancy",
        "description": "Giải thích chi tiết chênh lệch điểm giữa hệ thống QT06 và tệp Excel của giảng viên (sai số làm tròn MROUND 0.5, lỗi công thức, vắng thi).",
        "parameters": {
            "type": "object",
            "properties": {
                "batch_id": {"type": "integer", "description": "ID của đợt tính điểm."},
                "student_id": {"type": "string", "description": "Mã số sinh viên cụ thể (tùy chọn)."},
            },
            "required": ["batch_id"],
        },
    },
    {
        "name": "trace_student_clo",
        "description": "Truy vết chi tiết điểm QT, CK, HP, điểm chữ và từng CLO về tận ô Excel nguồn của một sinh viên theo MSSV.",
        "parameters": {
            "type": "object",
            "properties": {
                "batch_id": {"type": "integer", "description": "ID của đợt tính điểm."},
                "student_id": {"type": "string", "description": "Mã số sinh viên cần truy vết."},
            },
            "required": ["batch_id", "student_id"],
        },
    },
    {
        "name": "draft_improvement_report",
        "description": "Lấy dữ liệu chuẩn để soạn mục Phân tích kết quả & Giải pháp cải tiến QT06 cho Sổ theo dõi / BM06.",
        "parameters": {
            "type": "object",
            "properties": {
                "batch_id": {"type": "integer", "description": "ID của đợt tính điểm."}
            },
            "required": ["batch_id"],
        },
    },
    {
        "name": "summarize_scope_governance",
        "description": "Tổng hợp tiến độ nộp hồ sơ QT06, các lớp có CLO dưới chuẩn 70% và điểm nghẽn trong đúng phạm vi quản lý (Giảng viên / Bộ môn / Khoa / Toàn trường).",
        "parameters": {
            "type": "object",
            "properties": {},
        },
    },
    {
        "name": "inspect_course_rules",
        "description": "Xem quy tắc tính CLO, trọng số QT/CK và danh sách tiêu chí đánh giá của một mã học phần (ví dụ CMP6086, COS120, COS321, CMP1048).",
        "parameters": {
            "type": "object",
            "properties": {
                "course_code": {"type": "string", "description": "Mã học phần, ví dụ CMP6086."}
            },
            "required": ["course_code"],
        },
    },
]


def _build_system_prompt(
    req: AgentAskRequest,
    course_code: str,
    batch_context: Optional[str] = None,
) -> str:
    ctx_block = f"\nDữ liệu tóm tắt của lớp đang mở:\n{batch_context}\n" if batch_context else ""
    return (
        "Bạn là Trợ lý AI Chuyên gia Đảm bảo Chất lượng & Sư phạm của Trường Đại học Công nghệ TP.HCM (HUTECH · DKC), "
        "phụ trách quy trình đánh giá Chuẩn đầu ra học phần (QT06).\n"
        f"- Vai trò người dùng hiện tại: {req.user_role} (username={req.username}, department={req.department_code}, faculty={req.faculty_code}).\n"
        f"- Ngữ cảnh lớp đang mở: batch_id={req.batch_id}, course_code={course_code}.{ctx_block}"
        "Nguyên tắc bắt buộc:\n"
        "1. KHÔNG BAO GIỜ bịa số liệu, MSSV, tên sinh viên hay tỉ lệ CLO. Nếu thông tin đã có trong dữ liệu tóm tắt ở trên thì dùng ngay; nếu cần chi tiết hơn hãy gọi tools.\n"
        "2. Trả lời bằng tiếng Việt tự nhiên, sắc sảo, cấu trúc rõ ràng (gạch đầu dòng ngắn gọn, in đậm ý chính). "
        "Khi người dùng hỏi câu mở (ví dụ: viết email nhắc nhở sinh viên, đề xuất giáo án phụ đạo, phân tích nguyên nhân, soạn nhận xét ĐBCL), "
        "hãy dùng số liệu thật của lớp để trả lời trực tiếp, đầy đủ và hữu ích ngay lập tức.\n"
        "3. Hệ thống xuất trọn bộ 8 tệp chuẩn QT06 (5 Excel + 2 Word + 1 PDF).\n"
        "4. Tôn trọng nghiêm ngặt phạm vi dữ liệu theo vai trò người dùng."
    )


def _summarize_tool_result(tool_name: str, result: Any) -> str:
    if not isinstance(result, dict):
        return str(result)[:140]
    if "error" in result:
        return str(result["error"])[:140]
    if tool_name == "analyze_class_ai_insights":
        return f"high_risk={result.get('high_risk_count', 0)}, outliers={result.get('outlier_count', 0)}"
    if tool_name == "verify_qt06_readiness":
        return f"ready_to_finalize={result.get('ready_to_finalize')}, failing_clos={len(result.get('clos_failing_70pct', []))}"
    if tool_name == "audit_formula_anomalies":
        return f"{result.get('anomaly_count', 0)} anomalies, {result.get('discrepancy_count', 0)} discrepancies"
    if tool_name == "explain_discrepancy":
        return f"Found {result.get('discrepancy_count', 0)} discrepancy items"
    if tool_name == "trace_student_clo":
        return f"Traced {result.get('full_name', '')} ({result.get('letter_grade', 'N/A')})"
    if tool_name == "draft_improvement_report":
        return f"Drafted report ({len(result.get('failed_clos', []))} CLOs < 70%)"
    if tool_name == "summarize_scope_governance":
        return f"{result.get('total_batches', 0)} classes ({result.get('finalized_count', 0)} finalized)"
    if tool_name == "inspect_course_rules":
        return f"{result.get('course_code', '')} ({len(result.get('clos', []))} CLOs)"
    return "OK"


_LAST_LLM_ERROR: Optional[str] = None


def get_last_llm_error() -> Optional[str]:
    return _LAST_LLM_ERROR


def _to_gemini_schema(obj: Any) -> Any:
    if isinstance(obj, dict):
        out: dict[str, Any] = {}
        for k, v in obj.items():
            if k == "type" and isinstance(v, str):
                out[k] = v.upper()
            else:
                out[k] = _to_gemini_schema(v)
        return out
    if isinstance(obj, list):
        return [_to_gemini_schema(x) for x in obj]
    return obj


def _gemini_tool_declarations() -> list[dict[str, Any]]:
    """Gemini v1beta rejects OBJECT parameters with empty properties; omit parameters when empty."""
    decls: list[dict[str, Any]] = []
    for spec in TOOL_SPECS:
        params = spec.get("parameters") or {}
        props = params.get("properties") or {}
        if props:
            decls.append(
                {
                    "name": spec["name"],
                    "description": spec["description"],
                    "parameters": _to_gemini_schema(params),
                }
            )
        else:
            decls.append({"name": spec["name"], "description": spec["description"]})
    return decls


def _safe_json_obj(val: Any) -> Any:
    """Ensure tool output contains only JSON-serializable primitives (handles Decimal, datetime, etc.)."""
    return json.loads(json.dumps(val, ensure_ascii=False, default=str))


_CACHED_GEMINI_MODELS: list[str] = []
_WORKING_GEMINI_MODEL: Optional[str] = None
_GEMINI_NO_TOOLS_MODELS: set[str] = set()


def _discover_gemini_models(client: httpx.Client, cfg: dict[str, str]) -> list[str]:
    """Query Gemini /v1beta/models once to discover currently active flash models."""
    global _CACHED_GEMINI_MODELS
    if _CACHED_GEMINI_MODELS:
        return list(_CACHED_GEMINI_MODELS)
    try:
        r = client.get(f"{cfg['base_url']}/models?key={cfg['api_key']}", timeout=8.0)
        if r.status_code >= 400:
            return []
        items = r.json().get("models") or []
        lite_models: list[str] = []
        flash_models: list[str] = []
        for m in items:
            methods = m.get("supportedGenerationMethods") or []
            if "generateContent" not in methods:
                continue
            raw_name = str(m.get("name") or "")
            short = raw_name.removeprefix("models/")
            if not short or any(
                x in short
                for x in (
                    "embedding",
                    "tts",
                    "image",
                    "audio",
                    "preview",
                    "exp",
                    "omni",
                    "live",
                    "robotics",
                    "computer",
                    "learnlm",
                )
            ):
                continue
            if "flash-lite" in short:
                lite_models.append(short)
            elif "flash" in short:
                flash_models.append(short)
        # Prefer fast, high-free-quota flash-lite & stable numbered flash models first
        discovered = sorted(lite_models, reverse=True) + sorted(flash_models, reverse=True)
        _CACHED_GEMINI_MODELS = discovered[:5]
        return list(_CACHED_GEMINI_MODELS)
    except Exception:
        return []


def _run_gemini(
    cfg: dict[str, str],
    req: AgentAskRequest,
    course_code: str,
    tool_executor: Callable[[str, dict[str, Any]], Any],
    batch_context: Optional[str] = None,
) -> Optional[AgentAskResponse]:
    global _LAST_LLM_ERROR, _WORKING_GEMINI_MODEL
    sys_prompt = _build_system_prompt(req, course_code, batch_context=batch_context)
    decls = _gemini_tool_declarations()

    errors: list[str] = []
    with httpx.Client(timeout=20.0) as client:
        candidate_models: list[str] = []
        if os.environ.get("QT06_LLM_MODEL", "").strip():
            candidate_models.append(cfg["model"])
        if _WORKING_GEMINI_MODEL and _WORKING_GEMINI_MODEL not in candidate_models:
            candidate_models.append(_WORKING_GEMINI_MODEL)
        for fb in ("gemini-flash-lite-latest", "gemini-3.5-flash-lite", "gemini-3.8-flash", "gemini-flash-latest"):
            if fb not in candidate_models:
                candidate_models.append(fb)
        # Only incur model-discovery network call if we do not yet have a proven working model
        if not _WORKING_GEMINI_MODEL:
            for m in _discover_gemini_models(client, cfg):
                if m not in candidate_models and "2.5" not in m and "2.0" not in m:
                    candidate_models.append(m)

        for model_name in candidate_models[:4]:
            url = f"{cfg['base_url']}/models/{model_name}:generateContent?key={cfg['api_key']}"
            gen_cfg: dict[str, Any] = {"temperature": 0.25, "maxOutputTokens": 1100}
            payload_base: dict[str, Any] = {
                "systemInstruction": {"parts": [{"text": sys_prompt}]},
                "generationConfig": gen_cfg,
            }
            if model_name not in _GEMINI_NO_TOOLS_MODELS:
                payload_base["tools"] = [{"functionDeclarations": decls}]

            contents: list[dict[str, Any]] = []
            for turn in req.history[-8:]:
                role = "model" if turn.role == "assistant" else "user"
                contents.append({"role": role, "parts": [{"text": turn.content}]})
            contents.append({"role": "user", "parts": [{"text": req.question.strip()}]})

            traces: list[AgentToolTrace] = []
            data: dict[str, Any] = {}
            failed_model = False

            for _ in range(3):
                try:
                    resp = client.post(url, json={**payload_base, "contents": contents})
                    if resp.status_code == 400 and "tools" in payload_base:
                        # Remember that this model rejected tool declarations and retry immediately
                        _GEMINI_NO_TOOLS_MODELS.add(model_name)
                        payload_base.pop("tools", None)
                        resp = client.post(url, json={**payload_base, "contents": contents})
                except Exception as exc:
                    errors.append(f"{model_name} {type(exc).__name__}: {str(exc)[:100]}")
                    failed_model = True
                    break
                if resp.status_code >= 400:
                    try:
                        err_msg = resp.json().get("error", {}).get("message", resp.text[:160])
                    except Exception:
                        err_msg = resp.text[:160]
                    errors.append(f"{model_name} HTTP {resp.status_code}: {err_msg[:140]}")
                    failed_model = True
                    break
                body = resp.json()
                candidates = body.get("candidates") or []
                if not candidates:
                    errors.append(f"{model_name}: empty candidates")
                    failed_model = True
                    break
                model_content = candidates[0].get("content") or {}
                parts = model_content.get("parts") or []
                fn_calls = [p["functionCall"] for p in parts if "functionCall" in p]
                if not fn_calls:
                    text_parts = [p.get("text", "") for p in parts if "text" in p]
                    answer = "\n".join(t for t in text_parts if t.strip()).strip()
                    if not answer:
                        errors.append(f"{model_name}: empty text")
                        failed_model = True
                        break
                    _LAST_LLM_ERROR = None
                    if not os.environ.get("QT06_LLM_MODEL", "").strip():
                        _WORKING_GEMINI_MODEL = model_name
                    return AgentAskResponse(
                        answer=answer,
                        tool_traces=traces,
                        data=data,
                        engine_mode="llm:gemini",
                        model_name=model_name,
                    )

                contents.append({"role": "model", "parts": parts})
                fn_response_parts: list[dict[str, Any]] = []
                for fc in fn_calls:
                    fname = fc.get("name", "")
                    fargs = fc.get("args") or {}
                    result = tool_executor(fname, fargs)
                    safe_result = _safe_json_obj(result)
                    data[fname] = safe_result
                    traces.append(
                        AgentToolTrace(
                            tool=fname,
                            arguments=fargs,
                            result_summary=_summarize_tool_result(fname, safe_result),
                        )
                    )
                    fn_response_parts.append(
                        {
                            "functionResponse": {
                                "name": fname,
                                "response": {"result": safe_result},
                            }
                        }
                    )
                contents.append({"role": "user", "parts": fn_response_parts})

            if not failed_model:
                break

    if errors:
        _LAST_LLM_ERROR = " | ".join(errors[:3])
    return None


def _run_openai_compat(
    cfg: dict[str, str],
    req: AgentAskRequest,
    course_code: str,
    tool_executor: Callable[[str, dict[str, Any]], Any],
) -> Optional[AgentAskResponse]:
    url = f"{cfg['base_url']}/chat/completions"
    headers = {
        "Authorization": f"Bearer {cfg['api_key']}",
        "Content-Type": "application/json",
    }
    messages: list[dict[str, Any]] = [
        {"role": "system", "content": _build_system_prompt(req, course_code)},
    ]
    for turn in req.history[-8:]:
        messages.append({"role": turn.role, "content": turn.content})
    messages.append({"role": "user", "content": req.question.strip()})

    oai_tools = [{"type": "function", "function": spec} for spec in TOOL_SPECS]
    traces: list[AgentToolTrace] = []
    data: dict[str, Any] = {}

    with httpx.Client(timeout=28.0) as client:
        for _ in range(4):
            resp = client.post(
                url,
                headers=headers,
                json={
                    "model": cfg["model"],
                    "messages": messages,
                    "tools": oai_tools,
                    "tool_choice": "auto",
                    "temperature": 0.25,
                    "max_tokens": 1400,
                },
            )
            if resp.status_code >= 400:
                return None
            body = resp.json()
            choices = body.get("choices") or []
            if not choices:
                return None
            msg = choices[0].get("message") or {}
            tool_calls = msg.get("tool_calls") or []
            if not tool_calls:
                answer = (msg.get("content") or "").strip()
                if not answer:
                    return None
                return AgentAskResponse(
                    answer=answer,
                    tool_traces=traces,
                    data=data,
                    engine_mode=f"llm:{cfg['provider']}",
                    model_name=cfg["model"],
                )

            messages.append(msg)
            for tc in tool_calls:
                fn = tc.get("function") or {}
                fname = fn.get("name", "")
                raw_args = fn.get("arguments") or "{}"
                try:
                    fargs = json.loads(raw_args) if isinstance(raw_args, str) else dict(raw_args)
                except Exception:
                    fargs = {}
                result = tool_executor(fname, fargs)
                data[fname] = result
                traces.append(
                    AgentToolTrace(
                        tool=fname,
                        arguments=fargs,
                        result_summary=_summarize_tool_result(fname, result),
                    )
                )
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tc.get("id", fname),
                        "content": json.dumps(result, ensure_ascii=False, default=str)[:8000],
                    }
                )

    return None


def try_run_llm_agent(
    req: AgentAskRequest,
    course_code: str,
    tool_executor: Callable[[str, dict[str, Any]], Any],
    batch_context: Optional[str] = None,
) -> Optional[AgentAskResponse]:
    """Run real LLM with function calling when an API key is configured; returns None to trigger fallback."""
    global _LAST_LLM_ERROR
    cfg = get_llm_config()
    if cfg is None:
        return None
    try:
        if cfg["provider"] == "gemini":
            return _run_gemini(cfg, req, course_code, tool_executor, batch_context=batch_context)
        return _run_openai_compat(cfg, req, course_code, tool_executor)
    except Exception as exc:
        _LAST_LLM_ERROR = f"{type(exc).__name__}: {str(exc)[:200]}"
        return None
