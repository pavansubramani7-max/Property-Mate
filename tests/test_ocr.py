"""Tests for multilingual language detection, PDF page extraction, and bounding-box rendering."""

from __future__ import annotations

from pathlib import Path

from PIL import Image

from core.workflow_manager import build_sample_sale_deed_pdf
from database.models import BoundingBox
from ocr.bounding_boxes import render_annotated_page
from ocr.language_detector import detect_languages
from preprocessing.pdf_processor import extract_pdf_pages


def test_detect_languages_multilingual() -> None:
    primary_en, langs_en = detect_languages("This Sale Deed is executed in Bengaluru for Survey No. 125/4.")
    assert primary_en == "English"
    assert langs_en == ["English"]

    primary_kn, langs_kn = detect_languages("ಕ್ರಯ ಪತ್ರ ಮಾರಾಟಗಾರರು ರಮೇಶ್ ಕುಮಾರ್ ಸರ್ವೆ ನಂ. 125/4")
    assert primary_kn == "Kannada"
    assert "Kannada" in langs_kn

    primary_mix, langs_mix = detect_languages(
        "Sale Deed executed in Bengaluru. ಮಾರಾಟಗಾರರು ರಮೇಶ್ ಕುಮಾರ್ ಸರ್ವೆ ನಂ. 125/4."
    )
    assert primary_mix.startswith("Mixed")
    assert "English" in langs_mix and "Kannada" in langs_mix

    primary_hi, langs_hi = detect_languages("विक्रय विलेख विक्रेता रमेश कुमार खसरा संख्या 125/4")
    assert primary_hi == "Hindi"
    assert "Hindi" in langs_hi


def test_pdf_extraction_and_annotation_preserves_original(tmp_path: Path) -> None:
    pdf_path = tmp_path / "sample.pdf"
    pdf_path.write_bytes(build_sample_sale_deed_pdf())

    pages = extract_pdf_pages(pdf_path, tmp_path / "pages", dpi=120)
    assert len(pages) == 2
    _, img_path, w, h, raw_text, tokens = pages[0]
    assert img_path.exists()
    assert w > 0 and h > 0
    assert "Ramesh Kumar" in raw_text
    assert len(tokens) > 10

    orig_bytes = img_path.read_bytes()
    annotated = render_annotated_page(
        img_path,
        survey_boxes=[BoundingBox(x=20, y=20, width=80, height=24, page_number=1)],
        error_boxes=[BoundingBox(x=20, y=60, width=80, height=24, page_number=1)],
    )
    assert isinstance(annotated, Image.Image)
    assert img_path.read_bytes() == orig_bytes
