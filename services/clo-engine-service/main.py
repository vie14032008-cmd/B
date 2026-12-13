"""CLO Engine Microservice (port 8002)."""

from __future__ import annotations

import sys
from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

ROOT_DIR = Path(__file__).resolve().parents[2]
SERVICE_DIR = Path(__file__).resolve().parent
for p in (str(ROOT_DIR), str(SERVICE_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from typing import Optional
from engine import calculate_batch  # noqa: E402
from services.shared.course_presets import COURSE_PRESETS, get_course_preset  # noqa: E402
from services.shared.schemas import BatchSummaryDTO, CalculatedStudentDTO, CoursePreset, ParsedStudentRecord  # noqa: E402

app = FastAPI(title="QT06 CLO Engine Service", version="1.0.0")


class CalculateRequest(BaseModel):
    course_code: str
    students: list[ParsedStudentRecord]
    course_preset: Optional[CoursePreset] = None


class CalculateResponse(BaseModel):
    course_code: str
    students: list[CalculatedStudentDTO]
    summary: BatchSummaryDTO


@app.get("/health")
def health():
    return {"status": "ok", "service": "clo-engine-service", "courses": list(COURSE_PRESETS.keys())}


@app.get("/courses")
def list_courses():
    return [preset.model_dump() for preset in COURSE_PRESETS.values()]


@app.get("/courses/{course_code}")
def get_course(course_code: str):
    try:
        return get_course_preset(course_code).model_dump()
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@app.post("/calculate", response_model=CalculateResponse)
def calculate(req: CalculateRequest):
    try:
        students, summary = calculate_batch(req.course_code, req.students, preset=req.course_preset)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return CalculateResponse(course_code=req.course_code.upper(), students=students, summary=summary)
