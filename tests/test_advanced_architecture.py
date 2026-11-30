"""Tests for Advanced Document Intelligence enhancement: Vision, Integrity, Discrepancy, Evidence, Review, RAG & Evaluation."""

from __future__ import annotations

import io
from pathlib import Path

import cv2
import numpy as np

from core.authentication import hash_password
from core.integrity_screener import screen_document_integrity
from core.model_registry import list_model_registry
from core.privacy_manager import cleanup_session_temp_dir
from core.workflow_manager import build_sample_sale_deed_pdf, run_verification_session
from database.db import init_db
from database.models import DocumentAnalysisResult, ExtractedEntity, PageResult, SpellingFinding, StatusIndicator
from database.workspace_repository import WorkspaceRepository
from evaluation.evaluator import run_independent_evaluation
from legal_knowledge.rag_engine import hybrid_retrieve_and_rerank
from preprocessing.document_vision import (
    analyze_page_vision,
    compute_dhash_64,
    detect_duplicate_pages,
    dhash_similarity,
)
from validation.discrepancy_engine import DISCREPANCY_CLASSES, run_discrepancy_engine, sanitize_non_accusatory_text
from validation.document_relevance import compare_related_documents
from validation.evidence_validator import validate_document_citations


def test_document_vision_stamps_quality_tables_and_duplicates(tmp_path: Path) -> None:
    img = np.full((800, 600, 3), 245, dtype=np.uint8)
    # Draw dark printed lines + red stamp/seal circle + bottom signature squiggle
    cv2.putText(img, "SALE DEED", (40, 70), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (20, 20, 20), 2)
    cv2.circle(img, (480, 640), 45, (20, 30, 210), 4)
    cv2.line(img, (80, 660), (220, 640), (30, 30, 30), 2)
    cv2.line(img, (110, 645), (190, 675), (30, 30, 30), 2)

    p1 = tmp_path / "page1.png"
    cv2.imwrite(str(p1), img)

    vision = analyze_page_vision(p1, tokens=[], page_number=1)
    assert vision.quality_score > 0
    assert vision.perceptual_hash
    assert any(r.region_type in {"stamp", "seal"} for r in vision.regions)
    for r in vision.regions:
        assert "not establish" in r.note.lower() or "review" in r.note.lower()

    # Duplicate / near-duplicate page detection via dHash
    v2 = analyze_page_vision(p1, tokens=[], page_number=2)
    dups = detect_duplicate_pages(
        [
            PageResult(page_number=1, width=600, height=800, raw_text="p1", vision=vision),
            PageResult(page_number=2, width=600, height=800, raw_text="p2", vision=v2),
        ]
    )
    assert len(dups) == 1 and dups[0][2] == 1.0
    assert dhash_similarity(compute_dhash_64(img), compute_dhash_64(img)) == 1.0


def test_integrity_screening_discrepancy_classes_and_citation_validation() -> None:
    pdf_bytes = build_sample_sale_deed_pdf()
    sid = "test_adv_integrity"
    res, _, errs = run_verification_session(
        session_id=sid,
        owner_username="demo_user",
        uploaded_items=[("sample_sale_deed.pdf", pdf_bytes, "Auto-detect automatically (AI classifier)")],
        documents_related=None,
    )
    try:
        assert errs == [] and res is not None
        doc = res.documents[0]
        assert doc.integrity is not None
        assert len(doc.integrity.sha256_hex) == 64
        assert "not proof of tampering" in doc.integrity.disclaimer.lower()

        # Provenance & 6 standardized discrepancy classes
        for ent in doc.entities:
            assert ent.extraction_method and ent.model_version
        for fd in doc.findings:
            assert fd.discrepancy_classification in DISCREPANCY_CLASSES
            assert "fraud" not in fd.explanation.lower()
            assert "illegal ownership" not in fd.explanation.lower()
        assert sanitize_non_accusatory_text("Potential fraud or defective title") == "Potential inconsistency requiring review or inconsistency requiring review"

        # Unsupported fabricated finding is flagged and never treated as verified fact
        fake = SpellingFinding(
            finding_id="fake_999",
            field_name="Seller",
            extracted_text="NON_EXISTENT_PHANTOM_PERSON_XYZ",
            finding_type="spelling_mismatch",
            severity=StatusIndicator.EXTRACTED_CHECKED,
            page_number=99,
            explanation="Unsupported claim",
            source_document=doc.filename,
        )
        doc.findings.append(fake)
        audit = validate_document_citations(doc)
        assert "fake_999" in audit.flagged_unsupported_ids
        assert fake.evidence_verified is False
        assert fake.discrepancy_classification == "Unreadable or inconclusive"
    finally:
        cleanup_session_temp_dir(sid)


def test_cross_document_linking_human_review_rag_and_evaluation(tmp_path: Path) -> None:
    # Cross-doc extent normalization & boundary conflict preservation
    d1 = DocumentAnalysisResult(
        doc_id="docA",
        filename="sale_deed_1.pdf",
        file_format="pdf",
        selected_category="Sale Deed",
        detected_category="Sale Deed",
        category_match=True,
        category_confidence=0.95,
        pages=[PageResult(page_number=1, width=800, height=1100, raw_text="Survey No. 10/1 Extent 1 Acre North: Main Road")],
        entities=[
            ExtractedEntity(entity_id="e1", entity_type="Buyer", original_value="Anita Sharma", page_number=1),
            ExtractedEntity(entity_id="e2", entity_type="Property extent", original_value="1 Acre", page_number=1),
            ExtractedEntity(entity_id="e3", entity_type="Boundary (North)", original_value="Main Road", page_number=1),
        ],
    )
    d2 = DocumentAnalysisResult(
        doc_id="docB",
        filename="rtc_2.pdf",
        file_format="pdf",
        selected_category="RTC / Pahani",
        detected_category="RTC / Pahani",
        category_match=True,
        category_confidence=0.92,
        pages=[PageResult(page_number=1, width=800, height=1100, raw_text="Survey No. 10/1 Extent 20,000 sq. ft. North: River Canal")],
        entities=[
            ExtractedEntity(entity_id="e4", entity_type="Seller", original_value="Anita Sharma", page_number=1),
            ExtractedEntity(entity_id="e5", entity_type="Property extent", original_value="20,000 sq. ft.", page_number=1),
            ExtractedEntity(entity_id="e6", entity_type="Boundary (North)", original_value="River Canal", page_number=1),
        ],
    )
    cross = compare_related_documents([d1, d2])
    ext_finding = next(c for c in cross if c.identifier_type == "Property extent")
    assert ext_finding.classification == "Discrepancy detected"
    assert ext_finding.conflicting_values_preserved is True
    assert ext_finding.values_by_document["sale_deed_1.pdf"] == ["1 Acre"]
    assert ext_finding.values_by_document["rtc_2.pdf"] == ["20,000 sq. ft."]

    # Human Review SQLite provenance + default opt-out training consent
    db_file = tmp_path / "review_test.db"
    init_db(hash_password, db_path=db_file)
    ws_repo = WorkspaceRepository(db_path=db_file)
    ws = ws_repo.create_workspace("lawyer_demo", "Benchmark Plot")
    rev = ws_repo.save_lawyer_review(
        workspace_id=ws.id,
        reviewer_username="lawyer_demo",
        finding_id="e5",
        ai_finding_summary="Property extent: 20,000 sq. ft.",
        lawyer_decision="Escalated",
        lawyer_comment="Need survey phodi check",
        original_prediction="20,000 sq. ft.",
        corrected_value="",
        extraction_source="rtc_2.pdf:p1 (ner_regex_prose)",
        training_consent=False,
    )
    assert rev.lawyer_decision == "Escalated"
    assert rev.training_consent is False
    listed = ws_repo.list_lawyer_reviews(ws.id)
    assert listed[0].original_prediction == "20,000 sq. ft."
    assert listed[0].training_consent is False

    # Hybrid BM25 + Vector + KG RAG
    sid = "test_rag_eval"
    res, _, _ = run_verification_session(
        session_id=sid,
        owner_username="demo_user",
        uploaded_items=[("sample_sale_deed.pdf", build_sample_sale_deed_pdf(), "Sale Deed")],
        documents_related=None,
    )
    try:
        chunks = hybrid_retrieve_and_rerank("Yelahanka survey 125/4 Ramesh Kumar", res, top_k=3)
        assert chunks and chunks[0].score > 0
        assert any("125/4" in c.text or "Ramesh" in c.text for c in chunks)
    finally:
        cleanup_session_temp_dir(sid)

    # Independent 6-language Evaluation Harness + Model Registry
    eval_res = run_independent_evaluation()
    assert len(eval_res["by_language"]) == 6
    assert "clean_digital" in eval_res["by_scan_quality"]
    assert "noisy_scan_sim" in eval_res["by_scan_quality"]
    ov = eval_res["overall"]
    assert ov["Classification Macro F1"] >= 0.85
    assert ov["Citation Correctness"] == 1.0
    assert ov["Unsupported Claims"] == 0
    assert len(list_model_registry()) >= 8
