"""QT06 API Gateway (port 8000) — supports embedded (in-process) and distributed (HTTP) modes."""

from __future__ import annotations

import asyncio
import hashlib
import json
import os
import sys
import time
from pathlib import Path
from typing import Any, Optional

import httpx
from fastapi import Depends, FastAPI, File, Form, HTTPException, Query, Request, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse, StreamingResponse

ROOT_DIR = Path(__file__).resolve().parents[2]
SERVICE_DIR = Path(__file__).resolve().parent
for p in (str(ROOT_DIR), str(SERVICE_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from auth import (  # noqa: E402
    assert_course_access,
    authenticate_user,
    create_access_token,
    get_current_user,
)
from services.shared.course_presets import COURSE_PRESETS  # noqa: E402
from services.shared.db import (  # noqa: E402
    create_batch,
    finalize_batch,
    get_batch_detail,
    init_db,
    list_batches,
    save_reconciliation_decision,
)
from services.shared.schemas import (  # noqa: E402
    AgentAskRequest,
    AgentAskResponse,
    IngestionResult,
    LoginRequest,
    LoginResponse,
    ReconcileRequest,
    UserDTO,
)
from services.shared.service_loader import load_service_module  # noqa: E402


def _service_mode() -> str:
    return os.environ.get("SERVICE_MODE", "embedded").strip().lower()


def _service_urls() -> dict[str, str]:
    return {
        "ingestion": os.environ.get("INGESTION_SERVICE_URL", "http://127.0.0.1:8001"),
        "clo": os.environ.get("CLO_ENGINE_URL", "http://127.0.0.1:8002"),
        "export": os.environ.get("EXPORT_SERVICE_URL", "http://127.0.0.1:8003"),
        "agent": os.environ.get("AGENT_SERVICE_URL", "http://127.0.0.1:8004"),
    }


# In-process service modules for embedded mode
_ing_mod = None
_eng_mod = None
_exp_mod = None
_agt_mod = None


def _get_embedded_modules():
    global _ing_mod, _eng_mod, _exp_mod, _agt_mod
    if _ing_mod is None:
        _ing_mod = load_service_module("ingestion-service", "main")
        _eng_mod = load_service_module("clo-engine-service", "engine")
        _exp_mod = load_service_module("export-service", "main")
        _agt_mod = load_service_module("agent-service", "main")
    return _ing_mod, _eng_mod, _exp_mod, _agt_mod


# SSE subscribers
_sse_queues: set[asyncio.Queue[str]] = set()


async def _publish_event(event_type: str, payload: dict[str, Any]) -> None:
    msg = json.dumps({"event": event_type, "data": payload}, ensure_ascii=False)
    for q in list(_sse_queues):
        try:
            q.put_nowait(msg)
        except asyncio.QueueFull:
            pass


from contextlib import asynccontextmanager


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(title="QT06 CLO Automation API Gateway", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["ETag", "X-Process-Time-Ms", "Content-Disposition"],
)
app.add_middleware(GZipMiddleware, minimum_size=500)


@app.middleware("http")
async def timing_middleware(request: Request, call_next):
    t0 = time.perf_counter()
    response = await call_next(request)
    elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)
    response.headers["X-Process-Time-Ms"] = str(elapsed_ms)
    return response


def _make_etag(payload_bytes: bytes) -> str:
    return f'"{hashlib.sha256(payload_bytes).hexdigest()[:16]}"'


def _json_with_etag(request: Request, data: Any) -> Response:
    raw = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    etag = _make_etag(raw)
    if request.headers.get("if-none-match") == etag:
        return Response(status_code=304, headers={"ETag": etag, "Cache-Control": "private, max-age=0, must-revalidate"})
    return Response(
        content=raw,
        media_type="application/json",
        headers={"ETag": etag, "Cache-Control": "private, max-age=0, must-revalidate"},
    )


@app.get("/health")
def health():
    return {"status": "ok", "service": "api-gateway", "service_mode": _service_mode()}


@app.post("/api/v1/auth/login", response_model=LoginResponse)
def login(req: LoginRequest):
    user = authenticate_user(req.username, req.password)
    if user is None:
        raise HTTPException(status_code=401, detail="Sai tên đăng nhập hoặc mật khẩu.")
    token = create_access_token(user)
    return LoginResponse(access_token=token, user=user)


@app.get("/api/v1/auth/me", response_model=UserDTO)
def auth_me(user: UserDTO = Depends(get_current_user)):
    return user


@app.get("/api/v1/courses")
def get_courses():
    return [p.model_dump() for p in COURSE_PRESETS.values()]


@app.get("/api/v1/batches")
def get_batches(request: Request, user: UserDTO = Depends(get_current_user)):
    allowed = None if user.role == "admin" else user.allowed_courses
    items = list_batches(allowed_courses=allowed)
    return _json_with_etag(request, items)


async def _run_pipeline_and_persist(
    ingestion: IngestionResult,
    owner: UserDTO,
) -> dict[str, Any]:
    target_code = ingestion.course_code.upper()
    assert_course_access(owner, target_code)

    if _service_mode() == "distributed":
        urls = _service_urls()
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                f"{urls['clo']}/calculate",
                json={
                    "course_code": target_code,
                    "students": [s.model_dump() for s in ingestion.students],
                },
            )
            if resp.status_code >= 400:
                raise HTTPException(status_code=resp.status_code, detail=resp.text)
            calc_data = resp.json()
            students_calc = calc_data["students"]
            summary = calc_data["summary"]
    else:
        _, eng_mod, _, _ = _get_embedded_modules()
        st_dtos, summary_dto = eng_mod.calculate_batch(target_code, ingestion.students)
        students_calc = [s.model_dump() for s in st_dtos]
        summary = summary_dto.model_dump()

    has_disc = any(s["has_discrepancy"] for s in students_calc)
    if ingestion.errors:
        status_str = "draft"
    elif has_disc:
        status_str = "reconciling"
    else:
        status_str = "calculated"

    batch_id = create_batch(
        course_code=target_code,
        class_code=ingestion.class_code,
        group_code=ingestion.group_code,
        academic_year=ingestion.academic_year,
        semester=ingestion.semester,
        lecturer_name=ingestion.lecturer_name,
        owner_username=owner.username,
        status=status_str,
        source_filename=ingestion.source_filename,
        errors=ingestion.errors,
        warnings=ingestion.warnings,
        anomalies=[a.model_dump() for a in ingestion.anomalies],
        extracted_docs=ingestion.extracted_documents,
        summary=summary,
        students=students_calc,
    )
    detail = get_batch_detail(batch_id)
    await _publish_event("batch_created", {"batch_id": batch_id, "course_code": target_code, "class_code": ingestion.class_code})
    return detail  # type: ignore[return-value]


@app.post("/api/v1/batches/upload")
async def upload_batch(
    file: UploadFile = File(...),
    course_code: Optional[str] = Form(default=None),
    class_code: Optional[str] = Form(default=None),
    user: UserDTO = Depends(get_current_user),
):
    if course_code:
        assert_course_access(user, course_code)

    raw = await file.read()
    fname = file.filename or "upload.xlsx"
    if _service_mode() == "distributed":
        urls = _service_urls()
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                f"{urls['ingestion']}/ingest/file",
                files={"file": (fname, raw)},
                data={k: v for k, v in {"course_code": course_code, "class_code": class_code}.items() if v},
            )
            if resp.status_code >= 400:
                raise HTTPException(status_code=resp.status_code, detail=resp.text)
            ingestion = IngestionResult(**resp.json())
    else:
        ing_mod, _, _, _ = _get_embedded_modules()
        try:
            ingestion = ing_mod.ingest_bytes(fname, raw, course_code=course_code, class_code=class_code)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    return await _run_pipeline_and_persist(ingestion, user)


@app.post("/api/v1/batches/demo/{course_code}")
async def demo_batch(
    course_code: str,
    user: UserDTO = Depends(get_current_user),
):
    code = course_code.strip().upper()
    assert_course_access(user, code)

    if _service_mode() == "distributed":
        urls = _service_urls()
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(f"{urls['ingestion']}/ingest/demo/{code}")
            if resp.status_code >= 400:
                raise HTTPException(status_code=resp.status_code, detail=resp.text)
            ingestion = IngestionResult(**resp.json())
    else:
        ing_mod, _, _, _ = _get_embedded_modules()
        try:
            ingestion = ing_mod.ingest_demo_dataset(code)
        except (KeyError, FileNotFoundError) as exc:
            raise HTTPException(status_code=404, detail=str(exc))

    return await _run_pipeline_and_persist(ingestion, user)


def _to_mobile_compact(detail: dict[str, Any]) -> dict[str, Any]:
    """Strip heavy desktop-only fields for mobile view to minimize bandwidth and parse latency."""
    compact = dict(detail)
    compact["extracted_documents"] = [
        {"filename": d.get("filename"), "doc_type": d.get("doc_type"), "format": d.get("format")}
        for d in detail.get("extracted_documents", [])
    ]
    compact["students"] = [
        {
            "row_no": s["row_no"],
            "student_id": s["student_id"],
            "full_name": s["full_name"],
            "is_absent": s["is_absent"],
            "excel_qt": s["excel_qt"],
            "excel_ck": s["excel_ck"],
            "excel_total": s["excel_total"],
            "calc_qt": s["calc_qt"],
            "calc_ck": s["calc_ck"],
            "calc_total": s["calc_total"],
            "letter_grade": s["letter_grade"],
            "clo_scores": s["clo_scores"],
            "clo_passed": s["clo_passed"],
            "has_discrepancy": s["has_discrepancy"],
            "discrepancy_fields": s["discrepancy_fields"],
            "reconciled_values": s["reconciled_values"],
        }
        for s in detail.get("students", [])
    ]
    return compact


@app.get("/api/v1/batches/{batch_id}")
def get_batch(
    batch_id: int,
    request: Request,
    filter: str = Query(default="all", pattern="^(all|discrepancy)$"),
    view: str = Query(default="full", pattern="^(full|mobile)$"),
    user: UserDTO = Depends(get_current_user),
):
    detail = get_batch_detail(batch_id, only_discrepancy=(filter == "discrepancy"))
    if detail is None:
        raise HTTPException(status_code=404, detail=f"Batch {batch_id} không tồn tại.")
    assert_course_access(user, detail["course_code"])
    payload = _to_mobile_compact(detail) if view == "mobile" else detail
    return _json_with_etag(request, payload)


@app.post("/api/v1/batches/{batch_id}/students/{sid}/reconcile")
async def reconcile_student(
    batch_id: int,
    sid: str,
    req: ReconcileRequest,
    user: UserDTO = Depends(get_current_user),
):
    detail = get_batch_detail(batch_id)
    if detail is None:
        raise HTTPException(status_code=404, detail=f"Batch {batch_id} không tồn tại.")
    assert_course_access(user, detail["course_code"])

    try:
        decision = save_reconciliation_decision(
            batch_id=batch_id,
            student_id=sid,
            field_name=req.field_name,
            chosen_source=req.chosen_source,
            custom_value=req.custom_value,
            reason=req.reason,
            decided_by=user.username,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    await _publish_event("reconciled", {"batch_id": batch_id, "student_id": sid, "field_name": req.field_name})
    return decision


@app.post("/api/v1/batches/{batch_id}/finalize")
async def finalize_batch_endpoint(
    batch_id: int,
    user: UserDTO = Depends(get_current_user),
):
    detail = get_batch_detail(batch_id)
    if detail is None:
        raise HTTPException(status_code=404, detail=f"Batch {batch_id} không tồn tại.")
    assert_course_access(user, detail["course_code"])

    try:
        updated = finalize_batch(batch_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    await _publish_event("batch_finalized", {"batch_id": batch_id, "status": "finalized"})
    return updated


@app.get("/api/v1/batches/{batch_id}/export/{kind}")
async def export_batch(
    batch_id: int,
    kind: str,
    user: UserDTO = Depends(get_current_user),
):
    detail = get_batch_detail(batch_id)
    if detail is None:
        raise HTTPException(status_code=404, detail=f"Batch {batch_id} không tồn tại.")
    assert_course_access(user, detail["course_code"])

    if _service_mode() == "distributed":
        urls = _service_urls()
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(f"{urls['export']}/export/{kind}", json={"batch": detail})
            if resp.status_code >= 400:
                raise HTTPException(status_code=resp.status_code, detail=resp.text)
            return Response(
                content=resp.content,
                media_type=resp.headers.get("content-type", "application/octet-stream"),
                headers={"Content-Disposition": resp.headers.get("content-disposition", "attachment")},
            )

    _, _, exp_mod, _ = _get_embedded_modules()
    try:
        filename, mime, content = exp_mod.build_export_artifact(detail, kind)
    except KeyError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return Response(
        content=content,
        media_type=mime,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.post("/api/v1/agent/ask", response_model=AgentAskResponse)
async def agent_ask(
    req: AgentAskRequest,
    user: UserDTO = Depends(get_current_user),
):
    if req.batch_id is not None:
        detail = get_batch_detail(req.batch_id)
        if detail is None:
            raise HTTPException(status_code=404, detail=f"Batch {req.batch_id} không tồn tại.")
        assert_course_access(user, detail["course_code"])
    elif req.course_code:
        assert_course_access(user, req.course_code)

    if _service_mode() == "distributed":
        urls = _service_urls()
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(f"{urls['agent']}/ask", json=req.model_dump())
            if resp.status_code >= 400:
                raise HTTPException(status_code=resp.status_code, detail=resp.text)
            return AgentAskResponse(**resp.json())

    _, _, _, agt_mod = _get_embedded_modules()
    return agt_mod.run_agent_query(req)


@app.get("/api/v1/events/stream")
async def events_stream(request: Request):
    queue: asyncio.Queue[str] = asyncio.Queue(maxsize=50)
    _sse_queues.add(queue)

    async def event_generator():
        try:
            yield f"data: {json.dumps({'event': 'connected', 'service_mode': _service_mode()})}\n\n"
            while True:
                if await request.is_disconnected():
                    break
                try:
                    msg = await asyncio.wait_for(queue.get(), timeout=15.0)
                    yield f"data: {msg}\n\n"
                except asyncio.TimeoutError:
                    yield ": keep-alive\n\n"
        finally:
            _sse_queues.discard(queue)

    return StreamingResponse(event_generator(), media_type="text/event-stream")
