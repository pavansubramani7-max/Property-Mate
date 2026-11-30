"""Document Integrity Screening: SHA-256 checksums, PDF metadata, digital signatures, duplicate detection, and visual anomaly checks."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Dict, List, Tuple

import cv2
import numpy as np

from database.models import DocumentIntegrityReport, PageResult
from preprocessing.document_vision import detect_duplicate_pages
from preprocessing.image_processor import load_image_bgr


def _screen_visual_anomalies(pages: List[PageResult]) -> Tuple[float, List[str]]:
    """Experimental screening for abrupt local contrast/noise variance spikes across page grid tiles."""
    anomalies: List[str] = []
    max_score = 0.0
    for pg in pages:
        if not pg.image_path or not Path(pg.image_path).exists():
            continue
        try:
            img = load_image_bgr(Path(pg.image_path))
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32)
            h, w = gray.shape[:2]
            if h < 120 or w < 120:
                continue
            cell_vars: List[float] = []
            for gy in range(4):
                for gx in range(4):
                    patch = gray[
                        (gy * h) // 4 : ((gy + 1) * h) // 4,
                        (gx * w) // 4 : ((gx + 1) * w) // 4,
                    ]
                    lap = cv2.Laplacian(patch, cv2.CV_32F)
                    cell_vars.append(float(np.var(lap)))
            med = float(np.median(cell_vars)) or 1.0
            ratio = float(max(cell_vars)) / med
            score = round(min(1.0, max(0.0, (ratio - 4.0) / 20.0)), 3)
            max_score = max(max_score, score)
            if score >= 0.65:
                anomalies.append(
                    f"Page {pg.page_number}: localized texture/sharpness variance ratio={ratio:.1f}x (experimental visual screen only)."
                )
        except Exception:
            continue
    return max_score, anomalies


def _inspect_pdf_integrity(file_bytes: bytes) -> Tuple[Dict[str, str], bool, str]:
    """Inspect PDF metadata, revision markers, and cryptographic /ByteRange signature presence."""
    meta: Dict[str, str] = {}
    sig_present = False
    sig_status = "No cryptographic PDF digital signature field detected"

    eof_count = file_bytes.count(b"%%EOF")
    meta["incremental_eof_markers"] = str(eof_count)

    try:
        import pymupdf

        with pymupdf.open(stream=file_bytes, filetype="pdf") as doc:
            raw_meta = doc.metadata or {}
            for k, v in raw_meta.items():
                if v:
                    meta[str(k)] = str(v)[:120]
            meta["is_encrypted"] = str(bool(doc.is_encrypted))
            meta["xref_count"] = str(doc.xref_length())

            sig_widgets = []
            for page in doc:
                for w in page.widgets() or []:
                    if "sig" in str(getattr(w, "field_type_string", "")).lower():
                        sig_widgets.append(w)
            if sig_widgets:
                sig_present = True
                sig_status = f"PDF Signature widget detected ({len(sig_widgets)} field(s)); checking /ByteRange."
    except Exception:
        pass

    # Check raw /ByteRange signature coverage using pypdf when signature objects exist
    try:
        import io
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(file_bytes))
        acro = reader.trailer.get("/Root", {}).get("/AcroForm")
        if acro and "/Fields" in acro:
            for fref in acro["/Fields"]:
                fobj = fref.get_object()
                if str(fobj.get("/FT", "")) == "/Sig":
                    sig_present = True
                    v_obj = fobj.get("/V")
                    if v_obj:
                        v_resolved = v_obj.get_object()
                        br = v_resolved.get("/ByteRange")
                        if br and len(br) == 4:
                            covered_end = int(br[2]) + int(br[3])
                            if covered_end == len(file_bytes):
                                sig_status = (
                                    "PDF cryptographic /ByteRange covers 100% of file bytes "
                                    "(certificate chain trust requires online/root CA check)."
                                )
                            else:
                                sig_status = (
                                    f"PDF signature /ByteRange covers {covered_end}/{len(file_bytes)} bytes "
                                    "(subsequent incremental bytes appended after signature)."
                                )
                        else:
                            sig_status = "PDF /Sig value present without valid /ByteRange array."
    except Exception:
        pass

    return meta, sig_present, sig_status


def screen_document_integrity(
    file_bytes: bytes,
    file_format: str,
    pages: List[PageResult],
) -> DocumentIntegrityReport:
    """Compute SHA-256 digest, PDF metadata & signature screening, duplicate pages, and visual screening."""
    sha256_hex = hashlib.sha256(file_bytes).hexdigest()
    dup_pages = detect_duplicate_pages(pages)
    vis_score, vis_anomalies = _screen_visual_anomalies(pages)

    if file_format == "pdf":
        meta, sig_present, sig_status = _inspect_pdf_integrity(file_bytes)
    else:
        meta = {"image_format": file_format.upper()}
        sig_present = False
        sig_status = "Not applicable (raster image format)"

    return DocumentIntegrityReport(
        sha256_hex=sha256_hex,
        file_size_bytes=len(file_bytes),
        pdf_metadata=meta,
        signature_fields_present=sig_present,
        signature_validation_status=sig_status,
        duplicate_pages=dup_pages,
        visual_anomaly_score=vis_score,
        visual_anomalies=vis_anomalies,
    )
