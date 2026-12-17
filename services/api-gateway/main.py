"""QT06 API Gateway (port 8000) — supports embedded (in-process) and distributed (HTTP) modes."""

from __future__ import annotations

import asyncio
import hashlib
import json
import os
import sys
import threading
import time
from collections import OrderedDict, deque
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Optional

import httpx
from fastapi import Body, Depends, FastAPI, File, Form, HTTPException, Query, Request, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse, StreamingResponse

ROOT_DIR = Path(__file__).resolve().parents[2]
SERVICE_DIR = Path(__file__).resolve().parent
for p in (str(ROOT_DIR), str(SERVICE_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from auth import (  # noqa: E402
    BUILTIN_LOCKED_COURSES,
    HUTECH_ORG_UNITS,
    assert_batch_access,
    assert_course_access,
    authenticate_user,
    create_access_token,
    decode_token,
    ensure_default_users_seeded,
    get_current_user,
    register_user,
)
from services.shared.course_presets import (  # noqa: E402
    COURSE_PRESETS,
    get_course_preset,
    validate_course_preset_weights,
)
from services.shared.hutech_catalog import get_catalog_summary, search_majors, search_subjects  # noqa: E402
from services.shared.db import (  # noqa: E402
    create_batch,
    finalize_batch,
    get_batch_detail,
    get_course_from_db,
    init_db,
    list_all_courses,
    list_batches,
    list_custom_course_codes_for_user,
    replace_batch_recalculation,
    save_reconciliation_decision,
    upsert_course_preset,
)
from services.shared.schemas import (  # noqa: E402
    AgentAskRequest,
    AgentAskResponse,
    BatchAiInsightsDTO,
    CourseInferResponse,
    CoursePreset,
    FinalizeBatchRequest,
    IngestionResult,
    LoginRequest,
    LoginResponse,
    ParsedStudentRecord,
    ReconcileRequest,
    RegisterRequest,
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


# Concurrency controls, pooled HTTP client, bounded export LRU cache & Singleflight
_MAX_UPLOAD_BYTES = int(os.environ.get("QT06_MAX_UPLOAD_MB", "30")) * 1024 * 1024
_MAX_SSE_CLIENTS = int(os.environ.get("QT06_MAX_SSE_CLIENTS", "2000"))
_MAX_EXPORT_CACHE_BYTES = int(os.environ.get("QT06_EXPORT_CACHE_MB", "64")) * 1024 * 1024
_MAX_EXPORT_CACHE_ITEMS = int(os.environ.get("QT06_EXPORT_CACHE_ITEMS", "64"))
_HEAVY_INGEST_SEM = asyncio.Semaphore(int(os.environ.get("QT06_MAX_CONCURRENT_INGEST", "8")))
_HEAVY_EXPORT_SEM = asyncio.Semaphore(int(os.environ.get("QT06_MAX_CONCURRENT_EXPORT", "6")))

_http_client: Optional[httpx.AsyncClient] = None
_EMBEDDED_LOCK = threading.Lock()


def _get_http_client() -> httpx.AsyncClient:
    global _http_client
    if _http_client is None or _http_client.is_closed:
        _http_client = httpx.AsyncClient(
            timeout=httpx.Timeout(60.0, connect=5.0),
            limits=httpx.Limits(max_connections=200, max_keepalive_connections=50),
        )
    return _http_client


# Bounded LRU cache: (batch_id, updated_at, kind) -> (filename, mime, content, etag, course_code)
_EXPORT_CACHE: OrderedDict[tuple[int, str, str], tuple[str, str, bytes, str, str]] = OrderedDict()
_EXPORT_CACHE_BYTES = 0
_EXPORT_CACHE_LOCK = threading.Lock()
_EXPORT_INFLIGHT: dict[tuple[int, str, str], tuple[asyncio.Event, dict[str, Any]]] = {}

# Lightweight sliding-window rate limiter
_RATE_LOCK = threading.Lock()
_RATE_WINDOWS: dict[str, deque[float]] = {}
_RATE_LIMIT_ENABLED = os.environ.get("QT06_RATE_LIMIT_ENABLED", "1").strip() != "0"
_RATE_LIMIT_AUTH_RPM = int(os.environ.get("QT06_RATE_LIMIT_AUTH_RPM", "600"))
_RATE_LIMIT_HEAVY_RPM = int(os.environ.get("QT06_RATE_LIMIT_HEAVY_RPM", "1200"))


def _check_rate_limit(bucket: str, key: str, limit_rpm: int) -> Optional[int]:
    if not _RATE_LIMIT_ENABLED or limit_rpm <= 0:
        return None
    now = time.monotonic()
    cutoff = now - 60.0
    full_key = f"{bucket}:{key}"
    with _RATE_LOCK:
        dq = _RATE_WINDOWS.get(full_key)
        if dq is None:
            dq = deque()
            _RATE_WINDOWS[full_key] = dq
        while dq and dq[0] < cutoff:
            dq.popleft()
        if len(dq) >= limit_rpm:
            retry_after = max(1, int(60.0 - (now - dq[0])))
            return retry_after
        dq.append(now)
    return None


def _export_cache_get(key: tuple[int, str, str]) -> Optional[tuple[str, str, bytes, str]]:
    with _EXPORT_CACHE_LOCK:
        item = _EXPORT_CACHE.get(key)
        if item is None:
            return None
        _EXPORT_CACHE.move_to_end(key)
        fname, mime, content, etag, _ = item
        return fname, mime, content, etag


def _export_cache_put(key: tuple[int, str, str], fname: str, mime: str, content: bytes, etag: str, course_code: str) -> None:
    global _EXPORT_CACHE_BYTES
    size = len(content)
    if size > _MAX_EXPORT_CACHE_BYTES:
        return
    with _EXPORT_CACHE_LOCK:
        old = _EXPORT_CACHE.pop(key, None)
        if old is not None:
            _EXPORT_CACHE_BYTES -= len(old[2])
        _EXPORT_CACHE[key] = (fname, mime, content, etag, course_code.upper())
        _EXPORT_CACHE_BYTES += size
        while len(_EXPORT_CACHE) > _MAX_EXPORT_CACHE_ITEMS or _EXPORT_CACHE_BYTES > _MAX_EXPORT_CACHE_BYTES:
            _, evicted = _EXPORT_CACHE.popitem(last=False)
            _EXPORT_CACHE_BYTES -= len(evicted[2])


def _invalidate_export_cache(*, batch_id: Optional[int] = None, course_code: Optional[str] = None) -> None:
    global _EXPORT_CACHE_BYTES
    cc = course_code.upper() if course_code else None
    with _EXPORT_CACHE_LOCK:
        for k in list(_EXPORT_CACHE.keys()):
            if (batch_id is not None and k[0] == batch_id) or (cc is not None and _EXPORT_CACHE[k][4] == cc):
                evicted = _EXPORT_CACHE.pop(k)
                _EXPORT_CACHE_BYTES -= len(evicted[2])


def _get_embedded_modules():
    global _ing_mod, _eng_mod, _exp_mod, _agt_mod
    if _ing_mod is None:
        with _EMBEDDED_LOCK:
            if _ing_mod is None:
                _ing_mod = load_service_module("ingestion-service", "main")
                _eng_mod = load_service_module("clo-engine-service", "engine")
                _exp_mod = load_service_module("export-service", "main")
                _agt_mod = load_service_module("agent-service", "main")
    return _ing_mod, _eng_mod, _exp_mod, _agt_mod


# Scoped SSE subscribers: id(queue) -> (queue, optional authenticated user scope)
_sse_subscribers: dict[int, tuple[asyncio.Queue[str], Optional[UserDTO]]] = {}


def _scope_matches(user: Optional[UserDTO], scope: Optional[dict[str, Any]]) -> bool:
    if scope is None:
        return True
    if user is None:
        return False
    if user.role in ("admin", "qa_admin"):
        return True
    if user.role == "faculty_admin":
        return scope.get("faculty_code") == user.faculty_code
    if user.role == "dept_head":
        return scope.get("department_code") == user.department_code
    return scope.get("owner_username") == user.username


async def _publish_event(
    event_type: str,
    payload: dict[str, Any],
    *,
    scope: Optional[dict[str, Any]] = None,
) -> None:
    msg = json.dumps({"event": event_type, "data": payload}, ensure_ascii=False)
    for sub_id, (q, user) in list(_sse_subscribers.items()):
        if not _scope_matches(user, scope):
            continue
        try:
            q.put_nowait(msg)
        except asyncio.QueueFull:
            pass


@asynccontextmanager
async def lifespan(_app: FastAPI):
    global _http_client
    init_db()
    ensure_default_users_seeded()
    _get_http_client()
    yield
    if _http_client is not None and not _http_client.is_closed:
        await _http_client.aclose()
        _http_client = None


app = FastAPI(title="QT06 CLO Automation API Gateway", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["ETag", "X-Process-Time-Ms", "X-Export-Cache", "Content-Disposition"],
)
app.add_middleware(GZipMiddleware, minimum_size=500)


@app.middleware("http")
async def timing_middleware(request: Request, call_next):
    path = request.url.path
    if path.startswith("/api/v1/auth/login") or path.startswith("/api/v1/auth/register"):
        ip = request.client.host if request.client else "unknown"
        retry_after = _check_rate_limit("auth", ip, _RATE_LIMIT_AUTH_RPM)
        if retry_after is not None:
            return JSONResponse(
                status_code=429,
                content={"detail": "Quá nhiều yêu cầu đăng nhập/đăng ký, vui lòng thử lại sau giây lát."},
                headers={"Retry-After": str(retry_after)},
            )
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
    with _EXPORT_CACHE_LOCK:
        cache_entries = len(_EXPORT_CACHE)
        cache_mb = round(_EXPORT_CACHE_BYTES / (1024 * 1024), 2)
    return {
        "status": "ok",
        "service": "api-gateway",
        "service_mode": _service_mode(),
        "export_cache_entries": cache_entries,
        "export_cache_mb": cache_mb,
        "active_sse_clients": len(_sse_subscribers),
    }


@app.post("/api/v1/auth/login", response_model=LoginResponse)
def login(req: LoginRequest):
    user = authenticate_user(req.username, req.password)
    if user is None:
        raise HTTPException(status_code=401, detail="Sai tên đăng nhập hoặc mật khẩu.")
    token = create_access_token(user)
    return LoginResponse(access_token=token, user=user)


@app.post("/api/v1/auth/register", response_model=LoginResponse)
def register(req: RegisterRequest):
    user = register_user(req)
    token = create_access_token(user)
    return LoginResponse(access_token=token, user=user)


@app.get("/api/v1/auth/org-units")
def get_org_units():
    return HUTECH_ORG_UNITS


@app.get("/api/v1/auth/me", response_model=UserDTO)
def auth_me(user: UserDTO = Depends(get_current_user)):
    return user


@app.get("/api/v1/courses")
def get_courses():
    return [p.model_dump() for p in list_all_courses()]


@app.get("/api/v1/catalog/summary")
def get_hutech_catalog_summary():
    return get_catalog_summary()


@app.get("/api/v1/catalog/majors")
def get_hutech_catalog_majors(
    q: str = Query(default=""),
    cluster: str = Query(default=""),
    faculty: str = Query(default=""),
):
    return search_majors(q=q, cluster=cluster, faculty=faculty)


@app.get("/api/v1/catalog/subjects")
def get_hutech_catalog_subjects(
    q: str = Query(default=""),
    prefix: str = Query(default=""),
    major_code: str = Query(default=""),
):
    return search_subjects(q=q, prefix=prefix, major_code=major_code)


@app.post("/api/v1/courses")
async def create_or_update_course(
    preset: CoursePreset,
    user: UserDTO = Depends(get_current_user),
):
    code = preset.code.strip().upper()
    assert_course_access(user, code)
    normalized = preset.model_copy(update={"code": code})
    weight_errors = validate_course_preset_weights(normalized)
    if weight_errors:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "WEIGHT_VALIDATION_FAILED",
                "message": "Tổng trọng số cấu hình học phần khác 100%. Vui lòng sửa trước khi lưu.",
                "errors": weight_errors,
            },
        )
    saved = await asyncio.to_thread(
        upsert_course_preset,
        normalized,
        owner_username=user.username,
        is_custom=(code not in BUILTIN_LOCKED_COURSES),
    )
    _invalidate_export_cache(course_code=code)
    await _publish_event("course_saved", {"course_code": code}, scope=None)
    return saved.model_dump()


@app.put("/api/v1/courses/{course_code}")
async def update_course(
    course_code: str,
    preset: CoursePreset,
    user: UserDTO = Depends(get_current_user),
):
    code = course_code.strip().upper()
    assert_course_access(user, code)
    normalized = preset.model_copy(update={"code": code})
    weight_errors = validate_course_preset_weights(normalized)
    if weight_errors:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "WEIGHT_VALIDATION_FAILED",
                "message": "Tổng trọng số cấu hình học phần khác 100%. Vui lòng sửa trước khi lưu.",
                "errors": weight_errors,
            },
        )
    saved = await asyncio.to_thread(
        upsert_course_preset,
        normalized,
        owner_username=user.username,
        is_custom=(code not in BUILTIN_LOCKED_COURSES),
    )
    _invalidate_export_cache(course_code=code)
    await _publish_event("course_saved", {"course_code": code}, scope=None)
    return saved.model_dump()


@app.post("/api/v1/courses/infer", response_model=CourseInferResponse)
async def infer_course_endpoint(
    file: UploadFile = File(...),
    course_code: Optional[str] = Form(default=None),
    class_code: Optional[str] = Form(default=None),
    user: UserDTO = Depends(get_current_user),
):
    req_code = (course_code or "").strip()
    if req_code and req_code.upper() != "AUTO":
        assert_course_access(user, req_code)

    raw = await file.read()
    if len(raw) > _MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"Tệp tải lên vượt quá giới hạn {_MAX_UPLOAD_BYTES // (1024 * 1024)} MB.",
        )
    fname = file.filename or "upload.xlsx"
    if _service_mode() == "distributed":
        urls = _service_urls()
        client = _get_http_client()
        resp = await client.post(
            f"{urls['ingestion']}/ingest/infer",
            files={"file": (fname, raw)},
            data={k: v for k, v in {"course_code": req_code or None, "class_code": class_code}.items() if v},
        )
        if resp.status_code >= 400:
            raise HTTPException(status_code=resp.status_code, detail=resp.text)
        res = CourseInferResponse(**resp.json())
    else:
        ing_mod, _, _, _ = _get_embedded_modules()
        try:
            async with _HEAVY_INGEST_SEM:
                res = await asyncio.to_thread(
                    ing_mod.infer_bytes, fname, raw, course_code=req_code or None, class_code=class_code
                )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    assert_course_access(user, res.preset.code)
    return res


@app.get("/api/v1/batches")
def get_batches(request: Request, user: UserDTO = Depends(get_current_user)):
    if user.role in ("admin", "qa_admin"):
        items = list_batches()
    elif user.role == "faculty_admin":
        items = list_batches(faculty_code=user.faculty_code)
    elif user.role == "dept_head":
        items = list_batches(department_code=user.department_code)
    else:
        items = list_batches(owner_username=user.username)
    return _json_with_etag(request, items)


async def _run_calculation_service(
    course_code: str,
    students: list[ParsedStudentRecord],
    preset: Optional[CoursePreset] = None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    if _service_mode() == "distributed":
        urls = _service_urls()
        payload: dict[str, Any] = {
            "course_code": course_code,
            "students": [s.model_dump() for s in students],
        }
        if preset is not None:
            payload["course_preset"] = preset.model_dump()
        client = _get_http_client()
        resp = await client.post(f"{urls['clo']}/calculate", json=payload)
        if resp.status_code >= 400:
            raise HTTPException(status_code=resp.status_code, detail=resp.text)
        calc_data = resp.json()
        return calc_data["students"], calc_data["summary"]

    _, eng_mod, _, _ = _get_embedded_modules()
    st_dtos, summary_dto = await asyncio.to_thread(eng_mod.calculate_batch, course_code, students, preset=preset)
    return [s.model_dump() for s in st_dtos], summary_dto.model_dump()


async def _run_pipeline_and_persist(
    ingestion: IngestionResult,
    owner: UserDTO,
    *,
    force_upsert_preset: bool = False,
) -> dict[str, Any]:
    target_code = ingestion.course_code.upper()
    assert_course_access(owner, target_code)

    # Pre-calculation gate (Item 01): block calculation if input file has errors affecting results
    if ingestion.errors:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "INPUT_VALIDATION_FAILED",
                "message": (
                    f"Tệp '{ingestion.source_filename}' còn {len(ingestion.errors)} lỗi ảnh hưởng kết quả. "
                    "Hệ thống đã chặn tính điểm cho đến khi sửa tệp đầu vào."
                ),
                "errors": ingestion.errors,
                "warnings": ingestion.warnings,
            },
        )

    saved_preset = await asyncio.to_thread(get_course_from_db, target_code)
    effective_preset: Optional[CoursePreset] = None
    if force_upsert_preset and ingestion.inferred_preset is not None:
        candidate_preset = ingestion.inferred_preset.model_copy(update={"code": target_code})
        weight_errors = validate_course_preset_weights(candidate_preset)
        if weight_errors:
            raise HTTPException(
                status_code=422,
                detail={
                    "code": "WEIGHT_VALIDATION_FAILED",
                    "message": "Tổng trọng số cấu hình khác 100%. Đã chặn tính điểm cho đến khi điều chỉnh.",
                    "errors": weight_errors,
                    "warnings": ingestion.warnings,
                },
            )
        effective_preset = await asyncio.to_thread(
            upsert_course_preset,
            candidate_preset,
            owner_username=owner.username,
            is_custom=(target_code not in BUILTIN_LOCKED_COURSES),
        )
    elif saved_preset is not None:
        effective_preset = saved_preset
    elif ingestion.inferred_preset is not None:
        candidate_preset = ingestion.inferred_preset.model_copy(update={"code": target_code})
        weight_errors = validate_course_preset_weights(candidate_preset)
        if weight_errors:
            raise HTTPException(
                status_code=422,
                detail={
                    "code": "WEIGHT_VALIDATION_FAILED",
                    "message": "Tổng trọng số cấu hình khác 100%. Đã chặn tính điểm cho đến khi điều chỉnh.",
                    "errors": weight_errors,
                    "warnings": ingestion.warnings,
                },
            )
        effective_preset = await asyncio.to_thread(
            upsert_course_preset,
            candidate_preset,
            owner_username=owner.username,
            is_custom=(target_code not in BUILTIN_LOCKED_COURSES),
        )
    else:
        effective_preset = await asyncio.to_thread(get_course_preset, target_code)

    if effective_preset is not None:
        weight_errors = validate_course_preset_weights(effective_preset)
        if weight_errors:
            raise HTTPException(
                status_code=422,
                detail={
                    "code": "WEIGHT_VALIDATION_FAILED",
                    "message": "Tổng trọng số cấu hình học phần khác 100%. Đã chặn tính điểm.",
                    "errors": weight_errors,
                    "warnings": ingestion.warnings,
                },
            )

    students_calc, summary = await _run_calculation_service(
        target_code,
        ingestion.students,
        preset=effective_preset,
    )

    has_disc = any(s["has_discrepancy"] for s in students_calc)
    if ingestion.errors:
        status_str = "draft"
    elif has_disc:
        status_str = "reconciling"
    else:
        status_str = "calculated"

    def _persist() -> Optional[dict[str, Any]]:
        bid = create_batch(
            course_code=target_code,
            class_code=ingestion.class_code,
            group_code=ingestion.group_code,
            academic_year=ingestion.academic_year,
            semester=ingestion.semester,
            lecturer_name=ingestion.lecturer_name,
            owner_username=owner.username,
            faculty_code=owner.faculty_code,
            department_code=owner.department_code,
            status=status_str,
            source_filename=ingestion.source_filename,
            errors=ingestion.errors,
            warnings=ingestion.warnings,
            anomalies=[a.model_dump() for a in ingestion.anomalies],
            extracted_docs=ingestion.extracted_documents,
            summary=summary,
            students=students_calc,
        )
        return get_batch_detail(bid)

    detail = await asyncio.to_thread(_persist)
    batch_id = int(detail["id"]) if detail else 0
    await _publish_event(
        "batch_created",
        {"batch_id": batch_id, "course_code": target_code, "class_code": ingestion.class_code},
        scope={
            "owner_username": owner.username,
            "faculty_code": owner.faculty_code,
            "department_code": owner.department_code,
        },
    )
    return detail  # type: ignore[return-value]


@app.post("/api/v1/batches/upload")
async def upload_batch(
    file: UploadFile = File(...),
    course_code: Optional[str] = Form(default=None),
    class_code: Optional[str] = Form(default=None),
    custom_preset_json: Optional[str] = Form(default=None),
    user: UserDTO = Depends(get_current_user),
):
    retry_after = _check_rate_limit("heavy", user.username, _RATE_LIMIT_HEAVY_RPM)
    if retry_after is not None:
        raise HTTPException(
            status_code=429,
            detail="Tài khoản đang gửi quá nhiều yêu cầu xử lý cùng lúc, vui lòng thử lại sau.",
            headers={"Retry-After": str(retry_after)},
        )

    req_code = (course_code or "").strip()
    if req_code and req_code.upper() != "AUTO":
        assert_course_access(user, req_code)

    parsed_custom_preset: Optional[CoursePreset] = None
    if custom_preset_json and custom_preset_json.strip():
        try:
            parsed_custom_preset = CoursePreset.model_validate_json(custom_preset_json)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"custom_preset_json không hợp lệ: {exc}")

    raw = await file.read()
    if len(raw) > _MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"Tệp tải lên vượt quá giới hạn {_MAX_UPLOAD_BYTES // (1024 * 1024)} MB.",
        )
    fname = file.filename or "upload.xlsx"
    if _service_mode() == "distributed":
        urls = _service_urls()
        form_data = {
            k: v
            for k, v in {
                "course_code": req_code or None,
                "class_code": class_code,
                "custom_preset_json": custom_preset_json if parsed_custom_preset is not None else None,
            }.items()
            if v
        }
        client = _get_http_client()
        resp = await client.post(
            f"{urls['ingestion']}/ingest/file",
            files={"file": (fname, raw)},
            data=form_data,
        )
        if resp.status_code >= 400:
            raise HTTPException(status_code=resp.status_code, detail=resp.text)
        ingestion = IngestionResult(**resp.json())
    else:
        ing_mod, _, _, _ = _get_embedded_modules()
        try:
            async with _HEAVY_INGEST_SEM:
                ingestion = await asyncio.to_thread(
                    ing_mod.ingest_bytes,
                    fname,
                    raw,
                    course_code=req_code or None,
                    class_code=class_code,
                    custom_preset=parsed_custom_preset,
                )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    return await _run_pipeline_and_persist(
        ingestion,
        user,
        force_upsert_preset=(parsed_custom_preset is not None),
    )


@app.post("/api/v1/batches/demo/{course_code}")
async def demo_batch(
    course_code: str,
    user: UserDTO = Depends(get_current_user),
):
    code = course_code.strip().upper()
    assert_course_access(user, code)

    if _service_mode() == "distributed":
        urls = _service_urls()
        client = _get_http_client()
        resp = await client.post(f"{urls['ingestion']}/ingest/demo/{code}")
        if resp.status_code >= 400:
            raise HTTPException(status_code=resp.status_code, detail=resp.text)
        ingestion = IngestionResult(**resp.json())
    else:
        ing_mod, _, _, _ = _get_embedded_modules()
        try:
            async with _HEAVY_INGEST_SEM:
                ingestion = await asyncio.to_thread(ing_mod.ingest_demo_dataset, code)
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
            "missing_fields": s.get("missing_fields", []),
            "exempt_fields": s.get("exempt_fields", []),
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
            "reconciliation_status": s.get("reconciliation_status", "full_match"),
            "reconciliation_label": s.get("reconciliation_label", "Khớp hoàn toàn"),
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
    assert_batch_access(user, detail)
    payload = _to_mobile_compact(detail) if view == "mobile" else detail
    return _json_with_etag(request, payload)


@app.post("/api/v1/batches/{batch_id}/students/{sid}/reconcile")
async def reconcile_student(
    batch_id: int,
    sid: str,
    req: ReconcileRequest,
    user: UserDTO = Depends(get_current_user),
):
    detail = await asyncio.to_thread(get_batch_detail, batch_id)
    if detail is None:
        raise HTTPException(status_code=404, detail=f"Batch {batch_id} không tồn tại.")
    assert_batch_access(user, detail)

    try:
        decision = await asyncio.to_thread(
            save_reconciliation_decision,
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

    _invalidate_export_cache(batch_id=batch_id)
    await _publish_event(
        "reconciled",
        {"batch_id": batch_id, "student_id": sid, "field_name": req.field_name},
        scope={
            "owner_username": detail.get("owner_username"),
            "faculty_code": detail.get("faculty_code"),
            "department_code": detail.get("department_code"),
        },
    )
    return decision


@app.post("/api/v1/batches/{batch_id}/recalculate")
async def recalculate_batch_endpoint(
    batch_id: int,
    payload: Optional[dict[str, Any]] = Body(default=None),
    user: UserDTO = Depends(get_current_user),
):
    detail = await asyncio.to_thread(get_batch_detail, batch_id)
    if detail is None:
        raise HTTPException(status_code=404, detail=f"Batch {batch_id} không tồn tại.")
    course_code = str(detail["course_code"]).upper()
    assert_batch_access(user, detail)

    if payload:
        try:
            preset_obj = CoursePreset.model_validate(payload)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Preset không hợp lệ: {exc}")
        candidate = preset_obj.model_copy(update={"code": course_code})
        weight_errors = validate_course_preset_weights(candidate)
        if weight_errors:
            raise HTTPException(
                status_code=422,
                detail={
                    "code": "WEIGHT_VALIDATION_FAILED",
                    "message": "Tổng trọng số cấu hình khác 100%. Đã chặn tính lại.",
                    "errors": weight_errors,
                },
            )
        active_preset = await asyncio.to_thread(
            upsert_course_preset,
            candidate,
            owner_username=user.username,
            is_custom=(course_code not in BUILTIN_LOCKED_COURSES),
        )
    else:
        active_preset = await asyncio.to_thread(get_course_preset, course_code)

    parsed_students = [
        ParsedStudentRecord(
            row_no=int(s.get("row_no", idx + 1)),
            student_id=str(s["student_id"]),
            last_name=str(s.get("last_name", "")),
            first_name=str(s.get("first_name", "")),
            class_name=str(s.get("class_name", "")),
            raw_scores=dict(s.get("raw_scores") or {}),
            source_cells=dict(s.get("source_cells") or {}),
            absent_fields=list(s.get("absent_fields") or []),
            missing_fields=list(s.get("missing_fields") or []),
            exempt_fields=list(s.get("exempt_fields") or []),
            is_absent=bool(s.get("is_absent", False)),
            excel_qt=s.get("excel_qt"),
            excel_ck=s.get("excel_ck"),
            excel_total=s.get("excel_total"),
        )
        for idx, s in enumerate(detail.get("students", []))
    ]
    students_calc, summary = await _run_calculation_service(
        course_code,
        parsed_students,
        preset=active_preset,
    )
    has_disc = any(s["has_discrepancy"] for s in students_calc)
    if detail.get("errors"):
        status_str = "draft"
    elif has_disc:
        status_str = "reconciling"
    else:
        status_str = "calculated"

    updated = await asyncio.to_thread(
        replace_batch_recalculation,
        batch_id=batch_id,
        summary=summary,
        students=students_calc,
        status=status_str,
    )
    _invalidate_export_cache(batch_id=batch_id)
    await _publish_event(
        "batch_recalculated",
        {"batch_id": batch_id, "course_code": course_code},
        scope={
            "owner_username": detail.get("owner_username"),
            "faculty_code": detail.get("faculty_code"),
            "department_code": detail.get("department_code"),
        },
    )
    return updated


@app.post("/api/v1/batches/{batch_id}/finalize")
async def finalize_batch_endpoint(
    batch_id: int,
    req: Optional[FinalizeBatchRequest] = Body(default=None),
    user: UserDTO = Depends(get_current_user),
):
    detail = await asyncio.to_thread(get_batch_detail, batch_id)
    if detail is None:
        raise HTTPException(status_code=404, detail=f"Batch {batch_id} không tồn tại.")
    assert_batch_access(user, detail)

    try:
        updated = await asyncio.to_thread(
            finalize_batch,
            batch_id,
            confirm_missing_scores=bool(req.confirm_missing_scores) if req else False,
            missing_score_rule=req.missing_score_rule if req else "",
            confirmed_by=user.username,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    _invalidate_export_cache(batch_id=batch_id)
    await _publish_event(
        "batch_finalized",
        {"batch_id": batch_id, "status": "finalized"},
        scope={
            "owner_username": detail.get("owner_username"),
            "faculty_code": detail.get("faculty_code"),
            "department_code": detail.get("department_code"),
        },
    )
    return updated


def _extract_filename_from_disposition(header_val: str, fallback: str) -> str:
    if 'filename="' in header_val:
        return header_val.split('filename="', 1)[1].split('"', 1)[0] or fallback
    return fallback


async def _generate_export_artifact(detail: dict[str, Any], kind: str) -> tuple[str, str, bytes]:
    if _service_mode() == "distributed":
        urls = _service_urls()
        client = _get_http_client()
        resp = await client.post(f"{urls['export']}/export/{kind}", json={"batch": detail})
        if resp.status_code >= 400:
            raise HTTPException(status_code=resp.status_code, detail=resp.text)
        disp = resp.headers.get("content-disposition", "")
        fname = _extract_filename_from_disposition(disp, f"{detail['course_code']}_{kind}")
        mime = resp.headers.get("content-type", "application/octet-stream")
        return fname, mime, resp.content

    _, _, exp_mod, _ = _get_embedded_modules()
    try:
        async with _HEAVY_EXPORT_SEM:
            return await asyncio.to_thread(exp_mod.build_export_artifact, detail, kind)
    except KeyError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.get("/api/v1/batches/{batch_id}/export/{kind}")
async def export_batch(
    batch_id: int,
    kind: str,
    request: Request,
    user: UserDTO = Depends(get_current_user),
):
    retry_after = _check_rate_limit("heavy", user.username, _RATE_LIMIT_HEAVY_RPM)
    if retry_after is not None:
        raise HTTPException(
            status_code=429,
            detail="Tài khoản đang tải quá nhiều biểu mẫu cùng lúc, vui lòng thử lại sau.",
            headers={"Retry-After": str(retry_after)},
        )

    detail = await asyncio.to_thread(get_batch_detail, batch_id)
    if detail is None:
        raise HTTPException(status_code=404, detail=f"Batch {batch_id} không tồn tại.")
    assert_batch_access(user, detail)

    norm_kind = kind.strip().lower()
    cache_key = (batch_id, str(detail.get("updated_at") or ""), norm_kind)
    cached = _export_cache_get(cache_key)
    cache_status = "HIT"

    if cached is not None:
        filename, mime, content, etag = cached
    else:
        inflight = _EXPORT_INFLIGHT.get(cache_key)
        if inflight is not None:
            evt, holder = inflight
            await evt.wait()
            if "err" in holder:
                raise holder["err"]
            filename, mime, content, etag = holder["res"]
            cache_status = "COALESCED"
        else:
            evt = asyncio.Event()
            holder: dict[str, Any] = {}
            _EXPORT_INFLIGHT[cache_key] = (evt, holder)
            cache_status = "MISS"
            try:
                detail_copy = dict(detail)
                preset = await asyncio.to_thread(get_course_preset, detail_copy["course_code"])
                detail_copy["course_preset"] = preset.model_dump()
                filename, mime, content = await _generate_export_artifact(detail_copy, kind)
                etag = _make_etag(content)
                _export_cache_put(cache_key, filename, mime, content, etag, str(detail_copy["course_code"]))
                holder["res"] = (filename, mime, content, etag)
            except Exception as exc:
                holder["err"] = exc
                raise
            finally:
                _EXPORT_INFLIGHT.pop(cache_key, None)
                evt.set()

    common_headers = {
        "Content-Disposition": f'attachment; filename="{filename}"',
        "ETag": etag,
        "Cache-Control": "private, max-age=0, must-revalidate",
        "X-Export-Cache": cache_status,
    }
    if request.headers.get("if-none-match") == etag:
        return Response(status_code=304, headers=common_headers)
    return Response(
        content=content,
        media_type=mime,
        headers=common_headers,
    )


@app.post("/api/v1/agent/ask", response_model=AgentAskResponse)
async def agent_ask(
    req: AgentAskRequest,
    user: UserDTO = Depends(get_current_user),
):
    if req.batch_id is not None:
        detail = await asyncio.to_thread(get_batch_detail, req.batch_id)
        if detail is None:
            raise HTTPException(status_code=404, detail=f"Batch {req.batch_id} không tồn tại.")
        assert_batch_access(user, detail)
    elif req.course_code:
        assert_course_access(user, req.course_code)

    scoped_req = req.model_copy(
        update={
            "user_role": user.role,
            "username": user.username,
            "department_code": user.department_code,
            "faculty_code": user.faculty_code,
        }
    )

    if _service_mode() == "distributed":
        urls = _service_urls()
        client = _get_http_client()
        resp = await client.post(f"{urls['agent']}/ask", json=scoped_req.model_dump())
        if resp.status_code >= 400:
            raise HTTPException(status_code=resp.status_code, detail=resp.text)
        return AgentAskResponse(**resp.json())

    _, _, _, agt_mod = _get_embedded_modules()
    return await asyncio.to_thread(agt_mod.run_agent_query, scoped_req)


@app.get("/api/v1/agent/status")
async def agent_status(user: UserDTO = Depends(get_current_user)):
    if _service_mode() == "distributed":
        urls = _service_urls()
        client = _get_http_client()
        resp = await client.get(f"{urls['agent']}/health")
        if resp.status_code < 400:
            return resp.json()
    _, _, _, agt_mod = _get_embedded_modules()
    return agt_mod.health()


@app.get("/api/v1/batches/{batch_id}/ai-insights", response_model=BatchAiInsightsDTO)
async def batch_ai_insights(
    batch_id: int,
    user: UserDTO = Depends(get_current_user),
):
    detail = await asyncio.to_thread(get_batch_detail, batch_id)
    if detail is None:
        raise HTTPException(status_code=404, detail=f"Batch {batch_id} không tồn tại.")
    assert_batch_access(user, detail)

    if _service_mode() == "distributed":
        urls = _service_urls()
        client = _get_http_client()
        resp = await client.get(f"{urls['agent']}/insights/{batch_id}")
        if resp.status_code >= 400:
            raise HTTPException(status_code=resp.status_code, detail=resp.text)
        return BatchAiInsightsDTO(**resp.json())

    _, _, _, agt_mod = _get_embedded_modules()
    res = await asyncio.to_thread(agt_mod.get_batch_ai_insights, batch_id)
    if res is None:
        raise HTTPException(status_code=404, detail=f"Batch {batch_id} không tồn tại.")
    return res


@app.get("/api/v1/events/stream")
async def events_stream(request: Request, token: Optional[str] = Query(default=None)):
    if len(_sse_subscribers) >= _MAX_SSE_CLIENTS:
        raise HTTPException(status_code=503, detail="Máy chủ đang đạt ngưỡng kết nối thời gian thực tối đa.")

    sub_user: Optional[UserDTO] = None
    if token:
        try:
            sub_user = decode_token(token)
        except HTTPException:
            sub_user = None

    queue: asyncio.Queue[str] = asyncio.Queue(maxsize=50)
    sub_id = id(queue)
    _sse_subscribers[sub_id] = (queue, sub_user)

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
            _sse_subscribers.pop(sub_id, None)

    return StreamingResponse(event_generator(), media_type="text/event-stream")
