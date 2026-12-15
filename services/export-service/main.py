"""Export Microservice (port 8003) producing all 5 Excel workbooks + 2 Word docs + combined ZIP."""

from __future__ import annotations

import io
import os
import re
import sys
import unicodedata
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel

ROOT_DIR = Path(__file__).resolve().parents[2]
SERVICE_DIR = Path(__file__).resolve().parent
for p in (str(ROOT_DIR), str(SERVICE_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from docx_exporter import export_rubric_docx, export_so_theo_doi_docx  # noqa: E402
from excel_exporter import (  # noqa: E402
    export_bm02b,
    export_bm04,
    export_bm05ab,
    export_bm06,
    export_tinh_clo,
)
from pdf_exporter import export_rubric_pdf  # noqa: E402
from services.shared.course_presets import resolve_course_preset  # noqa: E402

app = FastAPI(title="QT06 Export Service", version="1.0.0")
_EXPORT_EXECUTOR = ThreadPoolExecutor(
    max_workers=max(2, min(4, int(os.environ.get("QT06_EXPORT_THREADS", "4")))),
    thread_name_prefix="qt06-export",
)


class ExportPayload(BaseModel):
    batch: dict[str, Any]


def _to_ascii_filename_segment(text: str) -> str:
    """Convert Vietnamese course name into clean ASCII-safe filename segment for HTTP/ZIP portability."""
    normalized = text.replace("Đ", "D").replace("đ", "d")
    decomposed = unicodedata.normalize("NFKD", normalized)
    ascii_only = "".join(ch for ch in decomposed if not unicodedata.combining(ch) and ord(ch) < 128)
    sanitized = re.sub(r'[\\/:*?"<>|]+', " ", ascii_only)
    collapsed = re.sub(r"\s+", " ", sanitized).strip()
    return collapsed or "Hoc phan"


def build_export_artifact(batch: dict[str, Any], kind: str) -> tuple[str, str, bytes]:
    code = str(batch["course_code"]).strip().upper()
    preset = resolve_course_preset(code, batch.get("course_preset"))
    raw_course_name = str(batch.get("course_name") or preset.name or code)
    course_name_ascii = _to_ascii_filename_segment(raw_course_name)
    folder_name = f"{code}_BM_QT06_TinhCLO"
    k = kind.strip().lower()

    xlsx_mime = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    docx_mime = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"

    tinh_clo_name = f"{code}_Tinh diem CLO (Bang 1, Bang 2, Tong hop).xlsx"
    bm02b_name = f"2024_BM02b_QT06_DBCL_KH danh gia CDR CTDT_{code}.xlsx"
    bm04_name = f"2024_BM04_QT06_DBCL_Tong hop KTDG dap ung CDR HP_{code}.xlsx"
    bm05_name = f"2024_BM05a,b_QT06_DBCL_Tong hop du lieu diem cac bai KTDG HP_{code}.xlsx"
    bm06_name = f"2024_BM06_QT06_DBCL_Danh gia CDR HP_{code}.xlsx"
    rubric_docx_name = f"[{code}] Rubric HP {course_name_ascii}.docx"
    rubric_pdf_name = f"[{code}] Rubric HP {course_name_ascii}.pdf"
    so_theo_doi_name = f"[{code}] So theo doi kiem tra danh gia {course_name_ascii}.docx"

    if k in ("tinh_clo", "tinhdiemclo"):
        return tinh_clo_name, xlsx_mime, export_tinh_clo(batch)
    if k == "bm02b":
        return bm02b_name, xlsx_mime, export_bm02b(batch)
    if k == "bm04":
        return bm04_name, xlsx_mime, export_bm04(batch)
    if k in ("bm05ab", "bm05"):
        return bm05_name, xlsx_mime, export_bm05ab(batch)
    if k == "bm06":
        return bm06_name, xlsx_mime, export_bm06(batch)
    if k == "rubric_docx":
        return rubric_docx_name, docx_mime, export_rubric_docx(batch)
    if k in ("rubric_pdf", "pdf"):
        return rubric_pdf_name, "application/pdf", export_rubric_pdf(batch)
    if k == "so_theo_doi_docx":
        return so_theo_doi_name, docx_mime, export_so_theo_doi_docx(batch)
    if k == "zip":
        tasks = [
            (tinh_clo_name, export_tinh_clo),
            (bm02b_name, export_bm02b),
            (bm04_name, export_bm04),
            (bm05_name, export_bm05ab),
            (bm06_name, export_bm06),
            (rubric_docx_name, export_rubric_docx),
            (rubric_pdf_name, export_rubric_pdf),
            (so_theo_doi_name, export_so_theo_doi_docx),
        ]
        futures = [(fname, _EXPORT_EXECUTOR.submit(fn, batch)) for fname, fn in tasks]
        buf = io.BytesIO()
        # Office OOXML (.xlsx/.docx) and PDF streams are already compressed; ZIP_STORED saves double-deflate CPU
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as zf:
            for fname, fut in futures:
                zf.writestr(f"{folder_name}/{fname}", fut.result())
        return f"{folder_name}.zip", "application/zip", buf.getvalue()

    raise KeyError(f"Loại xuất tệp không hợp lệ: {kind}")


@app.get("/health")
def health():
    return {"status": "ok", "service": "export-service"}


@app.post("/export/{kind}")
def export_endpoint(kind: str, payload: ExportPayload):
    try:
        filename, mime, content = build_export_artifact(payload.batch, kind)
    except KeyError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return Response(
        content=content,
        media_type=mime,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
