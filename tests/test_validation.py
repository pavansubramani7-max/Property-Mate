"""Tests for validation rules, category mismatch, multi-doc relevance, and legal section safety."""

from __future__ import annotations

from database.models import (
    DocumentAnalysisResult,
    ExtractedEntity,
    PageResult,
    StatusIndicator,
    SurveyNumberMatch,
)
from legal_knowledge.section_explainer import extract_and_explain_legal_sections
from legal_knowledge.terminology import build_khata_analysis
from nlp.document_classifier import classify_document
from nlp.spelling_checker import detect_spelling_and_field_errors
from validation.document_relevance import compare_related_documents


def test_name_spelling_mismatch_does_not_overwrite_original() -> None:
    pages = [PageResult(page_number=1, width=800, height=1100, raw_text="Seller: Ramesh Kumar\nSeller: Ramesh Kumaar")]
    entities = [
        ExtractedEntity(entity_id="e1", entity_type="Seller", original_value="Ramesh Kumar", page_number=1),
        ExtractedEntity(entity_id="e2", entity_type="Seller", original_value="Ramesh Kumaar", page_number=1),
    ]
    findings = detect_spelling_and_field_errors(pages, entities, [])
    assert any(f.finding_type == "spelling_mismatch" for f in findings)
    assert entities[1].original_value == "Ramesh Kumaar"


def test_document_category_mismatch_detection() -> None:
    ec_text = "ENCUMBRANCE CERTIFICATE Form 15 search period 01-01-2020 to 01-01-2025"
    detected, conf, matches = classify_document(ec_text, "Sale Deed")
    assert detected in {"Encumbrance Certificate (EC)", "Form 15 EC"}
    assert matches is False
    assert conf > 0.5


def test_multi_document_relevance_flags_mismatch() -> None:
    d1 = DocumentAnalysisResult(
        doc_id="d1",
        filename="sale_deed.pdf",
        file_format="pdf",
        selected_category="Sale Deed",
        detected_category="Sale Deed",
        category_match=True,
        category_confidence=0.95,
        survey_numbers=[SurveyNumberMatch(survey_id="s1", raw_text="125/4", normalized_number="125/4", page_number=1)],
    )
    d2 = DocumentAnalysisResult(
        doc_id="d2",
        filename="ec.pdf",
        file_format="pdf",
        selected_category="Encumbrance Certificate (EC)",
        detected_category="Encumbrance Certificate (EC)",
        category_match=True,
        category_confidence=0.95,
        survey_numbers=[SurveyNumberMatch(survey_id="s2", raw_text="999/1", normalized_number="999/1", page_number=1)],
    )
    cross = compare_related_documents([d1, d2])
    sy_finding = next(c for c in cross if c.identifier_type == "Survey numbers")
    assert sy_finding.status == StatusIndicator.POTENTIAL_ERROR


def test_legal_section_never_invents_act_from_bare_section_number() -> None:
    page = PageResult(
        page_number=1,
        width=800,
        height=1100,
        raw_text=(
            "As per Section 54 of the Transfer of Property Act, 1882 the sale is executed. "
            "Also refer to Section 72 regarding municipal compliance."
        ),
    )
    sections = extract_and_explain_legal_sections([page])
    sec54 = next(s for s in sections if s.section_number == "54")
    sec72 = next(s for s in sections if s.section_number == "72")
    assert sec54.act_name == "Transfer of Property Act, 1882"
    assert sec72.act_name is None


def test_khata_critical_rule_present() -> None:
    page = PageResult(page_number=1, width=800, height=1100, raw_text="BBMP B-Khata Certificate No. 4567")
    kh = build_khata_analysis("B-Khata Certificate", [page], [])
    assert kh is not None
    assert kh.khata_type_detected == "B-Khata"
    assert "does not establish clear ownership" in kh.critical_rule_note
