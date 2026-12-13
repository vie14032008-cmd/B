"""Document parser for PDF (PyMuPDF), DOCX (python-docx), and TXT syllabi/rubrics/checklists."""

from __future__ import annotations

import io
import re
from typing import Any

import docx
import pymupdf


def classify_document(filename: str, text_preview: str) -> str:
    low = filename.lower()
    up_txt = text_preview.upper()
    if "checklist" in low or "CHECKLIST KIỂM TRA CHUẨN ĐẦU RA" in up_txt:
        return "CheckList"
    if "rubric" in low or "RUBRIC ĐÁNH GIÁ" in up_txt:
        return "Rubric"
    if "dcct" in low or "ĐỀ CƯƠNG CHI TIẾT" in up_txt:
        return "DCCT"
    if "plo" in low or "CHUẨN ĐẦU RA CHƯƠNG TRÌNH ĐÀO TẠO" in up_txt:
        return "PLO-PI"
    if "so theo doi" in low or "sổ theo dõi" in low or "SỔ THEO DÕI KIỂM TRA ĐÁNH GIÁ" in up_txt:
        return "SoTheoDoi"
    if "khung de thi" in low or low.endswith(".txt"):
        return "KhungDeThi"
    return "OtherDocument"


def _extract_metadata_from_text(text: str) -> dict[str, Any]:
    meta: dict[str, Any] = {}
    code_match = re.search(r"\b(CMP6086|CMP1048|COS120|COS321)\b", text.upper())
    if code_match:
        meta["course_code"] = code_match.group(1)

    gv_match = re.search(r"Họ và tên giảng viên:\s*([^\t\n]+)", text)
    if gv_match:
        meta["lecturer_name"] = gv_match.group(1).strip()

    gv_code = re.search(r"Mã giảng viên:\s*([A-Z0-9]+)", text)
    if gv_code:
        meta["lecturer_code"] = gv_code.group(1).strip()

    clos_found = sorted(set(re.findall(r"\bCLO[1-9]\b", text.upper())))
    if clos_found:
        meta["clos"] = clos_found

    plos_found = sorted(set(re.findall(r"\bPLO[1-9]\b", text.upper())))
    if plos_found:
        meta["plos"] = plos_found

    pis_found = sorted(set(re.findall(r"\bPI\d+\.\d+\b", text.upper())))
    if pis_found:
        meta["pis"] = pis_found
    return meta


def parse_pdf_bytes(filename: str, data: bytes) -> dict[str, Any]:
    doc = pymupdf.open(stream=data, filetype="pdf")
    pages_text = [page.get_text() for page in doc]
    full_text = "\n".join(pages_text)
    doc_type = classify_document(filename, full_text[:1500])
    meta = _extract_metadata_from_text(full_text)
    return {
        "filename": filename,
        "format": "pdf",
        "doc_type": doc_type,
        "page_count": len(doc),
        "metadata": meta,
        "preview": full_text.strip()[:500],
    }


def parse_docx_bytes(filename: str, data: bytes) -> dict[str, Any]:
    d = docx.Document(io.BytesIO(data))
    paras = [p.text.strip() for p in d.paragraphs if p.text.strip()]
    tables_summary = [f"{len(t.rows)}x{len(t.columns)}" for t in d.tables]
    full_text = "\n".join(paras)
    for t in d.tables[:2]:
        for row in t.rows[:5]:
            full_text += "\n" + " | ".join(c.text.strip() for c in row.cells)
    doc_type = classify_document(filename, full_text[:1500])
    meta = _extract_metadata_from_text(full_text)
    return {
        "filename": filename,
        "format": "docx",
        "doc_type": doc_type,
        "paragraph_count": len(paras),
        "table_shapes": tables_summary,
        "metadata": meta,
        "preview": "\n".join(paras[:6])[:500],
    }


def parse_txt_bytes(filename: str, data: bytes) -> dict[str, Any]:
    text = data.decode("utf-8", errors="replace")
    doc_type = classify_document(filename, text[:1500])
    meta = _extract_metadata_from_text(text)
    return {
        "filename": filename,
        "format": "txt",
        "doc_type": doc_type,
        "metadata": meta,
        "preview": text.strip()[:500],
    }
