"""Export Microservice (port 8003) producing all 5 Excel workbooks + 2 Word docs + combined ZIP."""

from __future__ import annotations

import io
import sys
import zipfile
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

app = FastAPI(title="QT06 Export Service", version="1.0.0")


class ExportPayload(BaseModel):
    batch: dict[str, Any]


def build_export_artifact(batch: dict[str, Any], kind: str) -> tuple[str, str, bytes]:
    code = batch["course_code"]
    cls = batch["class_code"]
    k = kind.strip().lower()

    xlsx_mime = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    docx_mime = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"

    if k in ("tinh_clo", "tinhdiemclo"):
        return f"{code}_Tinh_diem_CLO_{cls}.xlsx", xlsx_mime, export_tinh_clo(batch)
    if k == "bm02b":
        return f"2024_BM02b_QT06_DBCL_KH_danh_gia_CDR_CTDT_{code}_{cls}.xlsx", xlsx_mime, export_bm02b(batch)
    if k == "bm04":
        return f"2024_BM04_QT06_DBCL_Tong_hop_KTDG_CDR_HP_{code}_{cls}.xlsx", xlsx_mime, export_bm04(batch)
    if k in ("bm05ab", "bm05"):
        return f"2024_BM05a,b_QT06_DBCL_Tong_hop_du_lieu_diem_{code}_{cls}.xlsx", xlsx_mime, export_bm05ab(batch)
    if k == "bm06":
        return f"2024_BM06_QT06_DBCL_Danh_gia_CDR_HP_{code}_{cls}.xlsx", xlsx_mime, export_bm06(batch)
    if k == "rubric_docx":
        return f"Rubric_{code}_{cls}.docx", docx_mime, export_rubric_docx(batch)
    if k in ("rubric_pdf", "pdf"):
        return f"[{code}]_Rubric_HP_{cls}.pdf", "application/pdf", export_rubric_pdf(batch)
    if k == "so_theo_doi_docx":
        return f"So_theo_doi_KTDG_{code}_{cls}.docx", docx_mime, export_so_theo_doi_docx(batch)
    if k == "zip":
        files = {
            f"{code}_Tinh_diem_CLO_{cls}.xlsx": export_tinh_clo(batch),
            f"2024_BM02b_QT06_DBCL_KH_danh_gia_CDR_CTDT_{code}_{cls}.xlsx": export_bm02b(batch),
            f"2024_BM04_QT06_DBCL_Tong_hop_KTDG_CDR_HP_{code}_{cls}.xlsx": export_bm04(batch),
            f"2024_BM05a,b_QT06_DBCL_Tong_hop_du_lieu_diem_{code}_{cls}.xlsx": export_bm05ab(batch),
            f"2024_BM06_QT06_DBCL_Danh_gia_CDR_HP_{code}_{cls}.xlsx": export_bm06(batch),
            f"Rubric_{code}_{cls}.docx": export_rubric_docx(batch),
            f"[{code}]_Rubric_HP_{cls}.pdf": export_rubric_pdf(batch),
            f"So_theo_doi_KTDG_{code}_{cls}.docx": export_so_theo_doi_docx(batch),
        }
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            for fname, content in files.items():
                zf.writestr(fname, content)
        return f"QT06_Full_Bundle_{code}_{cls}.zip", "application/zip", buf.getvalue()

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
