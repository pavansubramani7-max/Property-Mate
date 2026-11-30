"""Safe file handling utilities for PDF, PNG, JPG, TIFF, and DOCX temporary document processing."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Tuple

SUPPORTED_EXTENSIONS = {".pdf", ".jpg", ".jpeg", ".png", ".tif", ".tiff", ".docx"}


def sanitize_filename(filename: str) -> str:
    base = Path(filename).name
    cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", base)
    return cleaned or "document.bin"


def detect_file_format(filename: str, content: bytes) -> Tuple[bool, str, str]:
    """Validate supported format and basic readability via magic bytes."""
    ext = Path(filename).suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        return (
            False,
            ext,
            f"Unsupported file extension '{ext}'. Allowed: PDF, JPG, JPEG, PNG, TIF, TIFF, DOCX.",
        )
    if not content or len(content) < 8:
        return False, ext, "Uploaded file appears empty or corrupted."

    if ext == ".pdf":
        if not content.startswith(b"%PDF"):
            return False, "pdf", "File has .pdf extension but does not start with a valid %PDF header."
        return True, "pdf", "Valid PDF header detected."

    if ext in {".jpg", ".jpeg"}:
        if not content.startswith(b"\xff\xd8"):
            return False, "jpeg", "File does not have a valid JPEG signature."
        return True, "jpeg", "Valid JPEG signature detected."

    if ext == ".png":
        if not content.startswith(b"\x89PNG\r\n\x1a\n"):
            return False, "png", "File does not have a valid PNG signature."
        return True, "png", "Valid PNG signature detected."

    if ext in {".tif", ".tiff"}:
        if not (content.startswith(b"II*\x00") or content.startswith(b"MM\x00*")):
            return False, "tiff", "File does not have a valid TIFF header (II* or MM*)."
        return True, "tiff", "Valid TIFF header detected."

    if ext == ".docx":
        if not content.startswith(b"PK\x03\x04"):
            return False, "docx", "File does not appear to be a valid DOCX ZIP package."
        return True, "docx", "Valid DOCX archive signature detected."

    return False, ext, "Unsupported file format."
