"""Ingestion Microservice (port 8001) handling .xlsx, .zip bundles, .pdf, and .docx."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile

ROOT_DIR = Path(__file__).resolve().parents[2]
SERVICE_DIR = Path(__file__).resolve().parent
for p in (str(ROOT_DIR), str(SERVICE_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from doc_parser import parse_docx_bytes, parse_pdf_bytes, parse_txt_bytes  # noqa: E402
from excel_parser import parse_excel_bytes  # noqa: E402
from zip_bundle_parser import parse_zip_bundle  # noqa: E402
from services.shared.schemas import IngestionResult  # noqa: E402

app = FastAPI(title="QT06 Ingestion Service", version="1.0.0")


def _default_data_gv_dir() -> Path:
    env_dir = os.environ.get("DATA_GV_DIR")
    if env_dir:
        return Path(env_dir)
    # Default sibling of repo root B: D:\1.Cong_Viec\thi\Gotalent\data_GV
    return ROOT_DIR.parent / "data_GV"


DEMO_DATASET_MAP = {
    "CMP6086": ("Input_CMP6086.zip", "26DKHA1"),
    "CMP1048": (str(Path("CMP1048_BM_QT06_TinhCLO") / "CMP1048_Tinh diem CLO (Bang 1, Bang 2, Tong hop).xlsx"), "23DKHA1"),
    "COS120": ("Input_COS120_Cau truc du lieu & Giai thuat.zip", "25DTHB3"),
    "COS120_CHECKLIST": ("Input_COS120_Cau truc du lieu & Giai thuat.zip", "25DTHB3"),
    "COS321": ("Input_COS321_TH cau truc du lieu & Giai thuat.zip", "25DTHD1"),
}


def ingest_bytes(
    filename: str,
    data: bytes,
    *,
    course_code: Optional[str] = None,
    class_code: Optional[str] = None,
) -> IngestionResult:
    low = filename.lower()
    if low.endswith(".zip"):
        return parse_zip_bundle(filename, data, course_code=course_code, class_code=class_code)
    if low.endswith(".xlsx"):
        return parse_excel_bytes(filename, data, course_code=course_code, class_code=class_code)
    if low.endswith(".pdf"):
        doc = parse_pdf_bytes(filename, data)
        return IngestionResult(
            course_code=(course_code or doc.get("metadata", {}).get("course_code") or "CMP6086"),
            class_code=class_code or "",
            source_filename=filename,
            source_format="pdf",
            extracted_documents=[doc],
            warnings=["Chỉ tải lên tệp PDF tài liệu; cần bảng điểm .xlsx hoặc gói .zip để tính CLO sinh viên."],
        )
    if low.endswith(".docx"):
        doc = parse_docx_bytes(filename, data)
        return IngestionResult(
            course_code=(course_code or doc.get("metadata", {}).get("course_code") or "CMP6086"),
            class_code=class_code or "",
            source_filename=filename,
            source_format="docx",
            extracted_documents=[doc],
            warnings=["Chỉ tải lên tệp DOCX tài liệu; cần bảng điểm .xlsx hoặc gói .zip để tính CLO sinh viên."],
        )
    if low.endswith(".txt"):
        doc = parse_txt_bytes(filename, data)
        return IngestionResult(
            course_code=(course_code or "COS120"),
            class_code=class_code or "",
            source_filename=filename,
            source_format="txt",
            extracted_documents=[doc],
        )
    raise ValueError(f"Định dạng tệp không được hỗ trợ: {filename}")


def ingest_demo_dataset(course_code: str) -> IngestionResult:
    code = course_code.strip().upper()
    if code not in DEMO_DATASET_MAP:
        raise KeyError(f"Không có dataset mẫu cho '{course_code}'.")
    rel_path, default_class = DEMO_DATASET_MAP[code]
    full_path = _default_data_gv_dir() / rel_path
    if not full_path.exists():
        raise FileNotFoundError(f"Không tìm thấy tệp demo tại: {full_path}")
    data = full_path.read_bytes()
    return ingest_bytes(full_path.name, data, course_code=code, class_code=default_class)


@app.get("/health")
def health():
    return {"status": "ok", "service": "ingestion-service", "data_gv_dir": str(_default_data_gv_dir())}


@app.post("/ingest/file", response_model=IngestionResult)
async def ingest_file_endpoint(
    file: UploadFile = File(...),
    course_code: Optional[str] = Form(default=None),
    class_code: Optional[str] = Form(default=None),
):
    data = await file.read()
    try:
        return ingest_bytes(file.filename or "upload.xlsx", data, course_code=course_code, class_code=class_code)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/ingest/demo/{course_code}", response_model=IngestionResult)
def ingest_demo_endpoint(course_code: str):
    try:
        return ingest_demo_dataset(course_code)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
