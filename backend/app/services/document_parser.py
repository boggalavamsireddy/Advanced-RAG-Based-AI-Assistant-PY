"""Secure resume upload validation, storage, and PDF/DOCX text extraction."""

import hashlib
import io
from pathlib import Path
import re
from typing import List, Tuple
import uuid
import zipfile

import docx
import fitz  # PyMuPDF
from fastapi import HTTPException, UploadFile, status

from app.core.config import get_settings

ALLOWED_EXTENSIONS = {".pdf", ".docx"}
PDF_MAGIC = b"%PDF-"
ZIP_MAGIC = b"PK\x03\x04"


def _sanitize_filename(filename: str) -> str:
    base = Path(filename or "resume.pdf").name
    cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", base)
    return cleaned[:180] or "resume.pdf"


async def validate_and_store_resume(
    upload: UploadFile, user_id: str
) -> Tuple[str, str, str, int, str, Path]:
    """Validate uploaded PDF/DOCX and persist outside webroot.

    Returns (original_filename, stored_filename, file_type, size_bytes, sha256_hash, full_path).
    """
    settings = get_settings()
    safe_name = _sanitize_filename(upload.filename or "resume")
    ext = Path(safe_name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file type. Only PDF (.pdf) and Word (.docx) resumes are supported.",
        )

    content = await upload.read()
    size_bytes = len(content)
    if size_bytes == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )
    if size_bytes > settings.max_upload_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds the maximum limit of {settings.MAX_UPLOAD_SIZE_MB} MB.",
        )

    # Magic-byte validation to prevent extension spoofing
    if ext == ".pdf" and not content.startswith(PDF_MAGIC):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid PDF signature. Please upload a valid PDF document.",
        )
    if ext == ".docx":
        if not content.startswith(ZIP_MAGIC):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid DOCX signature. Please upload a valid .docx Word document.",
            )
        try:
            with zipfile.ZipFile(io.BytesIO(content), "r") as zf:
                if "word/document.xml" not in zf.namelist():
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="Uploaded file is not a valid DOCX document.",
                    )
        except zipfile.BadZipFile:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Corrupted DOCX archive.",
            )

    file_hash = hashlib.sha256(content).hexdigest()
    user_dir = settings.resumes_dir / user_id
    user_dir.mkdir(parents=True, exist_ok=True)
    stored_filename = f"{uuid.uuid4()}{ext}"
    dest_path = (user_dir / stored_filename).resolve()

    # Path traversal guard
    if user_dir.resolve() not in dest_path.parents:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid storage path.")

    dest_path.write_bytes(content)

    file_type = "pdf" if ext == ".pdf" else "docx"
    return safe_name, stored_filename, file_type, size_bytes, file_hash, dest_path


def extract_text_from_document(file_path: Path, file_type: str) -> Tuple[str, str, List[str]]:
    """Extract clean text from PDF or DOCX.

    Returns (raw_text, extraction_status, warnings).
    extraction_status is 'completed', 'scanned_or_empty', or 'failed'.
    """
    warnings: List[str] = []
    text_chunks: List[str] = []

    try:
        if file_type == "pdf":
            with fitz.open(file_path) as doc:
                page_count = len(doc)
                if page_count == 0:
                    return "", "scanned_or_empty", ["The PDF contains zero pages."]
                if page_count > 10:
                    warnings.append(
                        f"Resume has {page_count} pages. Standard resumes are typically 1–2 pages."
                    )
                for page in doc:
                    page_text = page.get_text("text") or ""
                    if page_text.strip():
                        text_chunks.append(page_text)
        elif file_type == "docx":
            document = docx.Document(str(file_path))
            for para in document.paragraphs:
                if para.text.strip():
                    text_chunks.append(para.text.strip())
            for table in document.tables:
                for row in table.rows:
                    row_vals = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                    if row_vals:
                        text_chunks.append(" | ".join(row_vals))
            if document.tables:
                warnings.append(
                    "Document contains tables. Some Applicant Tracking Systems struggle with multi-column table layouts."
                )
        else:
            return "", "failed", ["Unsupported file type."]
    except Exception as exc:
        return "", "failed", [f"Document parsing encountered an error: {type(exc).__name__}"]

    raw_text = "\n".join(text_chunks).strip()
    # Normalize excessive blank lines while keeping structure
    raw_text = re.sub(r"\r\n?", "\n", raw_text)
    raw_text = re.sub(r"\n{3,}", "\n\n", raw_text)

    alnum_chars = sum(1 for ch in raw_text if ch.isalnum())
    if alnum_chars < 40:
        warnings.append(
            "Little or no selectable text was found. This appears to be a scanned/image-based PDF or empty document. "
            "Please upload a text-selectable PDF/DOCX or manually enter your extracted details below."
        )
        return raw_text, "scanned_or_empty", warnings

    return raw_text, "completed", warnings
