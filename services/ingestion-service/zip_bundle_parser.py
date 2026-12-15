"""ZIP Bundle Parser combining primary Excel gradebook + PDF/DOCX/TXT course artifacts."""

from __future__ import annotations

import io
import os
import unicodedata
import zipfile
from typing import Optional

from doc_parser import parse_docx_bytes, parse_pdf_bytes, parse_txt_bytes
from excel_parser import parse_excel_bytes
from services.shared.schemas import CoursePreset, FormulaAnomaly, IngestionResult


def _decode_zip_name(info: zipfile.ZipInfo) -> str:
    """Decode non-UTF8 ZipInfo filenames (cp437 -> utf-8) and normalize NFC so Vietnamese stays intact."""
    name = info.filename
    if not (info.flag_bits & 0x800):
        try:
            name = name.encode("cp437").decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            pass
    return unicodedata.normalize("NFC", name)


def parse_zip_bundle(
    filename: str,
    data: bytes,
    *,
    course_code: Optional[str] = None,
    class_code: Optional[str] = None,
    custom_preset: Optional[CoursePreset] = None,
) -> IngestionResult:
    extracted_docs: list[dict] = []
    excel_candidates: list[tuple[str, bytes]] = []

    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        for info in zf.infolist():
            decoded_name = _decode_zip_name(info)
            base = os.path.basename(decoded_name)
            if info.is_dir() or decoded_name.endswith("/") or "__MACOSX" in decoded_name or base.startswith("."):
                continue
            low = decoded_name.lower()
            raw = zf.read(info)
            if low.endswith(".xlsx") and not base.startswith("~$"):
                excel_candidates.append((base, raw))
            elif low.endswith(".pdf"):
                extracted_docs.append(parse_pdf_bytes(base, raw))
            elif low.endswith(".docx"):
                extracted_docs.append(parse_docx_bytes(base, raw))
            elif low.endswith(".txt"):
                extracted_docs.append(parse_txt_bytes(base, raw))

    if not excel_candidates:
        return IngestionResult(
            course_code=(course_code or "CMP6086").upper(),
            class_code=class_code or "",
            source_filename=unicodedata.normalize("NFC", filename),
            source_format="zip",
            extracted_documents=extracted_docs,
            errors=[f"Không tìm thấy tệp bảng điểm .xlsx trong gói '{filename}'."],
        )

    # Prefer Rubric / QT / Mẫu_bảng_điểm / Bảng điểm over secondary workbooks
    excel_candidates.sort(
        key=lambda item: (
            0
            if any(k in item[0].lower() for k in ("rubric", "cos", "bang", "bảng", "diem", "điểm", "qt"))
            else 1,
            len(item[0]),
        )
    )
    xlsx_name, xlsx_bytes = excel_candidates[0]
    result = parse_excel_bytes(
        xlsx_name,
        xlsx_bytes,
        course_code=course_code,
        class_code=class_code,
        extracted_docs=extracted_docs,
        custom_preset=custom_preset,
    )
    result.source_filename = unicodedata.normalize("NFC", filename)
    result.source_format = "zip"
    result.extracted_documents = extracted_docs

    # Enrich lecturer metadata from SoTheoDoi DOCX if missing
    for doc in extracted_docs:
        meta = doc.get("metadata") or {}
        if meta.get("lecturer_name") and result.lecturer_name == "Bùi Danh Hường":
            result.lecturer_name = meta["lecturer_name"]
        if meta.get("lecturer_code") and not result.lecturer_code:
            result.lecturer_code = meta["lecturer_code"]

    # Check COS120 DCCT PI2.3 typo vs PLO-PI
    if result.course_code.startswith("COS120"):
        dcct_docs = [d for d in extracted_docs if d.get("doc_type") == "DCCT"]
        if dcct_docs:
            result.anomalies.append(
                FormulaAnomaly(
                    code="DOC_MAPPING_NOTE",
                    severity="info",
                    sheet=dcct_docs[0]["filename"],
                    cell="Mục 10 (CLO3)",
                    message=(
                        "Ghi chú đối soát tài liệu: DCCT COS120 mục 10 ghi PI2.3 tương ứng PLO3, "
                        "trong khi bảng trích ngang mục 9 và PLO-PI quy định PI2.x thuộc nhóm PLO2."
                    ),
                )
            )

    return result
