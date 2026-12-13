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


_STOP_CODES = {
    "QT06", "QT2B", "BM01", "BM02", "BM03", "BM04", "BM05", "BM06",
    "BM07", "BM08", "BM09", "BM10", "BM11", "BM12",
    "CLO1", "CLO2", "CLO3", "CLO4", "CLO5", "CLO6", "CLO7", "CLO8",
    "PLO1", "PLO2", "PLO3", "PLO4", "PLO5", "PLO6", "PLO7", "PLO8", "PLO9",
}


def extract_course_code_from_text(text: str, filename: str = "") -> str | None:
    """Detect any course code like CMP6086, SE2026, AI3010, DB2044, LAB109 from text or filename."""
    # 1. Explicit label in DCCT / SoTheoDoi / Excel header
    m_lbl = re.search(
        r"Mã\s*(?:học\s*phần|HP|môn)\s*[:：]?\s*([A-Z]{2,5}\d{3,5})\b",
        text,
        flags=re.IGNORECASE,
    )
    if m_lbl:
        cand = m_lbl.group(1).upper()
        if cand not in _STOP_CODES:
            return cand

    # 2. Known codes fast-path
    m_known = re.search(r"\b(CMP6086|CMP1048|COS120|COS321)\b", f"{filename} {text}".upper())
    if m_known:
        return m_known.group(1)

    # 3. Bracketed / general academic course code in text or filename
    for src in (filename, text[:4000]):
        for m in re.finditer(r"\b([A-Z]{2,5}\d{3,5})\b", src.upper()):
            cand = m.group(1)
            if cand not in _STOP_CODES and not cand.startswith(("BM0", "BM1", "PLO", "CLO", "PI")):
                return cand
    return None


def _extract_metadata_from_text(text: str, filename: str = "") -> dict[str, Any]:
    meta: dict[str, Any] = {}
    detected_code = extract_course_code_from_text(text, filename=filename)
    if detected_code:
        meta["course_code"] = detected_code

    m_name = re.search(r"Tên tiếng Việt:\s*([^\n]+)", text, flags=re.IGNORECASE)
    if not m_name:
        m_name = re.search(r"(?:Tên\s+)?[Hh]ọc\s*phần:\s*([^\n\t]{3,80})", text)
    if m_name:
        cname = re.sub(r"\s+(?:Mã|Lớp|Nhóm|Học kỳ).*$", "", m_name.group(1)).strip(" :–-")
        if cname:
            meta["course_name"] = cname

    gv_match = re.search(r"Họ và tên giảng viên:\s*([^\t\n]+)", text)
    if gv_match:
        meta["lecturer_name"] = gv_match.group(1).strip()

    gv_code = re.search(r"Mã giảng viên:\s*([A-Z0-9]+)", text)
    if gv_code:
        meta["lecturer_code"] = gv_code.group(1).strip()

    clos_found = sorted(set(re.findall(r"\bCLO[1-9]\b", text.upper())))
    if clos_found:
        meta["clos"] = clos_found

    # Extract structured CLO definitions: "CLO1: ..." or "- CLO1: ... (PI2.1, PLO2)"
    clo_defs: dict[str, dict[str, str]] = {}
    for m in re.finditer(
        r"(?:^|\n)\s*[-•*]?\s*(CLO[1-9])\s*[:：\-]\s*([^\n]{5,240})",
        text,
        flags=re.IGNORECASE,
    ):
        ccode = m.group(1).upper()
        desc = m.group(2).strip()
        if ccode not in clo_defs and len(desc) > 5:
            # Look nearby for PI/PLO
            window = text[m.start() : min(len(text), m.end() + 120)]
            m_pi = re.search(r"\b(PI\d+\.\d+)\b", window.upper())
            m_plo = re.search(r"\b(PLO[1-9])\b", window.upper())
            clo_defs[ccode] = {
                "code": ccode,
                "description": desc,
                "pi": m_pi.group(1) if m_pi else "",
                "plo": m_plo.group(1) if m_plo else "",
            }
    if clo_defs:
        meta["clo_definitions"] = clo_defs

    # Extract QT/CK weights if stated in DCCT/Rubric
    m_qt = re.search(r"(?:Đánh giá\s+)?[Qq]uá\s+trình\s*[:(\-]?\s*(\d{2})\s*%", text)
    m_ck = re.search(r"(?:Thi\s+kết\s+thúc\s+(?:học\s+phần|HP)|Cuối\s+kỳ)\s*[:(\-]?\s*(\d{2})\s*%", text)
    if m_qt and m_ck:
        q_val, c_val = int(m_qt.group(1)), int(m_ck.group(1))
        if q_val + c_val == 100:
            meta["qt_weight"] = round(q_val / 100.0, 4)
            meta["ck_weight"] = round(c_val / 100.0, 4)

    # Extract PI descriptions if present
    pi_defs: dict[str, str] = {}
    for m in re.finditer(r"\b(PI\d+\.\d+)\s+([^\n]{8,180})", text):
        pi_code = m.group(1).upper()
        if pi_code not in pi_defs:
            pi_defs[pi_code] = m.group(2).strip()
    if pi_defs:
        meta["pi_descriptions"] = pi_defs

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
    meta = _extract_metadata_from_text(full_text, filename=filename)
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
    meta = _extract_metadata_from_text(full_text, filename=filename)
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
    meta = _extract_metadata_from_text(text, filename=filename)
    return {
        "filename": filename,
        "format": "txt",
        "doc_type": doc_type,
        "metadata": meta,
        "preview": text.strip()[:500],
    }
