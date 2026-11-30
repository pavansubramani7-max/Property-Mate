"""Unified page text & bounding-box extraction for PDFs, images (JPG/PNG/TIFF), and DOCX."""

from __future__ import annotations

from pathlib import Path
from typing import List, Optional, Tuple

from PIL import Image, ImageSequence

from database.models import PageResult, PageVisionSummary
from nlp.text_cleaner import repair_indic_pdf_spacing
from ocr.language_detector import detect_languages
from ocr.ocr_engine import run_tesseract_ocr
from preprocessing.document_vision import analyze_page_vision
from preprocessing.image_processor import get_image_dimensions
from preprocessing.layout_detector import reconstruct_lines_from_tokens
from preprocessing.pdf_processor import extract_pdf_pages


def _extract_docx_pages(file_path: Path) -> List[PageResult]:
    """Extract structured paragraphs and tables from DOCX files without losing original text."""
    from docx import Document

    doc = Document(str(file_path))
    blocks: List[str] = []
    tables_out: List[List[List[str]]] = []

    for p in doc.paragraphs:
        txt = (p.text or "").strip()
        if txt:
            blocks.append(txt)

    for tbl in doc.tables:
        t_rows: List[List[str]] = []
        for row in tbl.rows:
            cells = [re_ws(c.text) for c in row.cells]
            if any(cells):
                t_rows.append(cells)
                blocks.append(" | ".join(cells))
        if t_rows:
            tables_out.append(t_rows)

    full_text = "\n".join(blocks)
    # Chunk large DOCX cleanly (~3500 chars per virtual page)
    chunks: List[str] = []
    if len(full_text) <= 3500:
        chunks = [full_text]
    else:
        buf: List[str] = []
        cur_len = 0
        for b in blocks:
            if buf and cur_len + len(b) > 3500:
                chunks.append("\n".join(buf))
                buf = [b]
                cur_len = len(b)
            else:
                buf.append(b)
                cur_len += len(b) + 1
        if buf:
            chunks.append("\n".join(buf))

    pages: List[PageResult] = []
    for idx, ch in enumerate(chunks or [""], start=1):
        _, langs = detect_languages(ch)
        pages.append(
            PageResult(
                page_number=idx,
                width=800,
                height=1100,
                raw_text=ch,
                detected_languages=langs,
                mean_ocr_confidence=100.0,
                extraction_source="docx_xml",
                ocr_engine_version="python-docx-1.2",
                vision=PageVisionSummary(
                    quality_score=100.0,
                    reading_order_blocks=ch.splitlines(),
                    extracted_tables=tables_out if idx == 1 else [],
                ),
            )
        )
    return pages


def re_ws(val: str) -> str:
    return " ".join((val or "").split())


def extract_document_pages(
    file_path: Path,
    file_format: str,
    temp_page_dir: Path,
    dpi: int = 180,
    ocr_languages: Optional[List[str]] = None,
    enable_preprocessing: bool = True,
) -> Tuple[List[PageResult], List[str]]:
    """Extract pages, images, text, languages, word bounding boxes, and vision summaries."""
    warnings: List[str] = []
    pages: List[PageResult] = []

    if file_format == "pdf":
        pdf_pages = extract_pdf_pages(file_path, temp_page_dir, dpi=dpi)
        for page_num, img_path, width, height, raw_text, tokens in pdf_pages:
            if len(raw_text.strip()) < 30 and len(tokens) < 5:
                ocr_text, ocr_tokens, mean_conf, ocr_warn = run_tesseract_ocr(
                    img_path,
                    page_number=page_num,
                    requested_langs=ocr_languages,
                    enable_preprocessing=enable_preprocessing,
                )
                if ocr_warn:
                    warnings.append(ocr_warn)
                effective_text = ocr_text or raw_text
                effective_tokens = ocr_tokens or tokens
                source = "tesseract" if ocr_tokens else "pdf_scanned_no_ocr"
            else:
                effective_text = raw_text
                if not effective_text.strip() and tokens:
                    effective_text = "\n".join(reconstruct_lines_from_tokens(tokens))
                effective_text = repair_indic_pdf_spacing(effective_text)
                effective_tokens = tokens
                mean_conf = 100.0
                source = "pdf_text"

            _, langs = detect_languages(effective_text)
            vision_summary = analyze_page_vision(
                img_path, effective_tokens, page_number=page_num, pdf_path=file_path
            )
            if vision_summary.is_low_quality:
                warnings.append(
                    f"Page {page_num} scan quality score is low ({vision_summary.quality_score:.0f}/100); review extracted values carefully."
                )
            pages.append(
                PageResult(
                    page_number=page_num,
                    width=width,
                    height=height,
                    raw_text=effective_text,
                    detected_languages=langs,
                    mean_ocr_confidence=mean_conf,
                    extraction_source=source,
                    words=effective_tokens,
                    image_path=str(img_path),
                    vision=vision_summary,
                )
            )
    elif file_format == "docx":
        pages = _extract_docx_pages(file_path)
    elif file_format == "tiff":
        temp_page_dir.mkdir(parents=True, exist_ok=True)
        with Image.open(file_path) as tif:
            for idx, frame in enumerate(ImageSequence.Iterator(tif), start=1):
                frame_png = temp_page_dir / f"tiff_page_{idx}.png"
                frame.convert("RGB").save(frame_png, format="PNG")
                w, h = frame.size
                ocr_text, ocr_tokens, mean_conf, ocr_warn = run_tesseract_ocr(
                    frame_png,
                    page_number=idx,
                    requested_langs=ocr_languages,
                    enable_preprocessing=enable_preprocessing,
                )
                if ocr_warn:
                    warnings.append(ocr_warn)
                _, langs = detect_languages(ocr_text)
                vis = analyze_page_vision(frame_png, ocr_tokens, page_number=idx, pdf_path=None)
                pages.append(
                    PageResult(
                        page_number=idx,
                        width=w,
                        height=h,
                        raw_text=ocr_text,
                        detected_languages=langs,
                        mean_ocr_confidence=mean_conf,
                        extraction_source="tesseract" if ocr_tokens else "image_no_ocr",
                        words=ocr_tokens,
                        image_path=str(frame_png),
                        vision=vis,
                    )
                )
    else:
        width, height = get_image_dimensions(file_path)
        ocr_text, ocr_tokens, mean_conf, ocr_warn = run_tesseract_ocr(
            file_path,
            page_number=1,
            requested_langs=ocr_languages,
            enable_preprocessing=enable_preprocessing,
        )
        if ocr_warn:
            warnings.append(ocr_warn)
        _, langs = detect_languages(ocr_text)
        vision_summary = analyze_page_vision(file_path, ocr_tokens, page_number=1, pdf_path=None)
        if vision_summary.is_low_quality:
            warnings.append(
                f"Page 1 scan quality score is low ({vision_summary.quality_score:.0f}/100); review extracted values carefully."
            )
        pages.append(
            PageResult(
                page_number=1,
                width=width,
                height=height,
                raw_text=ocr_text,
                detected_languages=langs,
                mean_ocr_confidence=mean_conf,
                extraction_source="tesseract" if ocr_tokens else "image_no_ocr",
                words=ocr_tokens,
                image_path=str(file_path),
                vision=vision_summary,
            )
        )

    return pages, list(dict.fromkeys(warnings))
