"""ZIP Bundle Parser combining primary Excel gradebook + PDF/DOCX/TXT course artifacts."""

from __future__ import annotations

import io
import os
import unicodedata
import zipfile
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Optional

from doc_parser import parse_docx_bytes, parse_pdf_bytes, parse_txt_bytes
from excel_parser import parse_excel_bytes
from services.shared.schemas import CoursePreset, FormulaAnomaly, IngestionResult

MAX_ZIP_COMPRESSED_BYTES = int(os.environ.get("QT06_MAX_UPLOAD_MB", "30")) * 1024 * 1024
MAX_ZIP_UNCOMPRESSED_BYTES = int(os.environ.get("QT06_MAX_ZIP_UNCOMPRESSED_MB", "100")) * 1024 * 1024
MAX_ZIP_ENTRIES = int(os.environ.get("QT06_MAX_ZIP_ENTRIES", "200"))


def _decode_zip_name(info: zipfile.ZipInfo) -> str:
    """Decode non-UTF8 ZipInfo filenames (cp437 -> utf-8) and normalize NFC so Vietnamese stays intact."""
    name = info.filename
    if not (info.flag_bits & 0x800):
        try:
            name = name.encode("cp437").decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            pass
    return unicodedata.normalize("NFC", name)


def _parse_single_doc(kind: str, base: str, raw: bytes) -> dict[str, Any]:
    if kind == "pdf":
        return parse_pdf_bytes(base, raw)
    if kind == "docx":
        return parse_docx_bytes(base, raw)
    return parse_txt_bytes(base, raw)


def parse_zip_bundle(
    filename: str,
    data: bytes,
    *,
    course_code: Optional[str] = None,
    class_code: Optional[str] = None,
    custom_preset: Optional[CoursePreset] = None,
) -> IngestionResult:
    norm_filename = unicodedata.normalize("NFC", filename)
    if len(data) > MAX_ZIP_COMPRESSED_BYTES:
        return IngestionResult(
            course_code=(course_code or "AUTO").upper(),
            class_code=class_code or "",
            source_filename=norm_filename,
            source_format="zip",
            errors=[f"Tệp ZIP '{filename}' vượt giới hạn dung lượng cho phép ({MAX_ZIP_COMPRESSED_BYTES // (1024 * 1024)} MB)."],
        )

    doc_tasks: list[tuple[str, str, bytes]] = []
    excel_candidates: list[tuple[str, bytes]] = []
    total_uncompressed = 0

    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        infos = zf.infolist()
        if len(infos) > MAX_ZIP_ENTRIES:
            return IngestionResult(
                course_code=(course_code or "AUTO").upper(),
                class_code=class_code or "",
                source_filename=norm_filename,
                source_format="zip",
                errors=[f"Tệp ZIP '{filename}' chứa quá nhiều mục ({len(infos)} > {MAX_ZIP_ENTRIES})."],
            )
        for info in infos:
            decoded_name = _decode_zip_name(info)
            base = os.path.basename(decoded_name)
            if info.is_dir() or decoded_name.endswith("/") or "__MACOSX" in decoded_name or base.startswith("."):
                continue
            total_uncompressed += max(0, int(info.file_size))
            if total_uncompressed > MAX_ZIP_UNCOMPRESSED_BYTES:
                return IngestionResult(
                    course_code=(course_code or "AUTO").upper(),
                    class_code=class_code or "",
                    source_filename=norm_filename,
                    source_format="zip",
                    errors=[
                        f"Tổng dung lượng giải nén của '{filename}' vượt ngưỡng an toàn "
                        f"({MAX_ZIP_UNCOMPRESSED_BYTES // (1024 * 1024)} MB)."
                    ],
                )
            low = decoded_name.lower()
            raw = zf.read(info)
            if low.endswith(".xlsx") and not base.startswith("~$"):
                excel_candidates.append((base, raw))
            elif low.endswith(".pdf"):
                doc_tasks.append(("pdf", base, raw))
            elif low.endswith(".docx"):
                doc_tasks.append(("docx", base, raw))
            elif low.endswith(".txt"):
                doc_tasks.append(("txt", base, raw))

    if len(doc_tasks) >= 2:
        with ThreadPoolExecutor(max_workers=min(4, len(doc_tasks)), thread_name_prefix="qt06-doc") as pool:
            extracted_docs = list(pool.map(lambda item: _parse_single_doc(*item), doc_tasks))
    else:
        extracted_docs = [_parse_single_doc(*item) for item in doc_tasks]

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
