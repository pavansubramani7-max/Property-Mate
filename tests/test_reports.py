"""Tests for end-to-end Sale Deed workflow and in-memory PDF report generation."""

from __future__ import annotations

from core.privacy_manager import cleanup_session_temp_dir
from core.workflow_manager import build_sample_sale_deed_pdf, run_verification_session
from reporting.report_generator import generate_pdf_report


def test_sample_sale_deed_pipeline_and_pdf_report() -> None:
    sid = "test_report_session"
    sample_pdf = build_sample_sale_deed_pdf()
    assert sample_pdf.startswith(b"%PDF")

    session_res, warns, errs = run_verification_session(
        session_id=sid,
        owner_username="demo_user",
        uploaded_items=[("sample_sale_deed.pdf", sample_pdf, "Sale Deed")],
        documents_related=None,
    )
    try:
        assert errs == []
        assert session_res is not None
        doc = session_res.documents[0]
        assert doc.page_count == 2
        assert any(s.normalized_number == "125/4" for s in doc.survey_numbers)
        assert any(s.normalized_number == "126/2A" for s in doc.survey_numbers)
        assert any(e.entity_type == "Seller" for e in doc.entities)
        assert any(e.entity_type == "Buyer" for e in doc.entities)
        assert any(f.finding_type == "spelling_mismatch" for f in doc.findings)
        assert len(doc.legal_sections) >= 2

        report_bytes = generate_pdf_report(session_res)
        assert report_bytes.startswith(b"%PDF")
        assert len(report_bytes) > 2000
    finally:
        cleanup_session_temp_dir(sid)


def test_owner_permission_gate_stamp_duty_and_requisition_notice(tmp_path) -> None:
    """Verify owner-gated signup lock/approval, statutory Stamp Duty + 1% TDS, and 6-language requisition notice."""
    from core.authentication import AuthService
    from reporting.requisition_generator import generate_seller_legal_requisition
    from validation.stamp_duty_engine import compute_statutory_closing_costs

    auth = AuthService(db_path=tmp_path / "perm_auth.db")
    u_pend, note = auth.register_user(
        "pending_applicant",
        "Applicant One",
        "StrongPass#2026",
        require_owner_permission=True,
        access_code="",
    )
    assert u_pend is not None and not u_pend.is_active
    assert note == "PENDING_OWNER_APPROVAL"
    logged, err = auth.authenticate("pending_applicant", "StrongPass#2026")
    assert logged is None and "pending owner approval" in err.lower()

    # Owner grants permission -> login succeeds immediately
    auth.repo.set_user_active("pending_applicant", True)
    logged_ok, _ = auth.authenticate("pending_applicant", "StrongPass#2026")
    assert logged_ok is not None

    costs = compute_statutory_closing_costs(
        consideration_raw="Rs. 1,25,00,000/-",
        state_regime="Karnataka (Kaveri SRO)",
        property_type="Converted Non-Agricultural Plot",
    )
    assert costs["consideration_inr"] == 12_500_000.0
    assert costs["tds_applicable"] is True
    assert costs["tds_194ia_inr"] == 125_000.0
    assert costs["stamp_duty_inr"] > 0

    notice_kn = generate_seller_legal_requisition(
        {
            "investigation_id": "INV-TEST",
            "executive_summary": {
                "current_buyer": "Vikramaditya Sharma",
                "current_seller": "Lakshmi Devi",
                "property_identity": "112/4",
                "full_location": "Whitefield, Bengaluru East",
                "consideration_amount": "Rs. 1,25,00,000/-",
            },
            "missing_records": ["Encumbrance Certificate — Form 15"],
            "all_findings": [],
        },
        target_language="ಕನ್ನಡ (Kannada)",
    )
    assert "Vikramaditya Sharma" in notice_kn
    assert "112/4" in notice_kn

    # Timeline & Timestamp Forensics verification (Sec. 23 window + SVG diagram)
    from database.models import DocumentAnalysisResult, ExtractedEntity, PageResult
    from validation.timeline_forensics import analyze_timeline_and_timestamps, build_title_chain_svg

    p1 = PageResult(
        page_number=1,
        width=800,
        height=1100,
        raw_text="Document Date: 14-03-2025\nRegistration Date: 20-03-2025\nSeller: Lakshmi Devi\nBuyer: Vikramaditya Sharma",
    )
    doc = DocumentAnalysisResult(
        doc_id="tl_1",
        filename="sale_2025.pdf",
        file_format="pdf",
        page_count=1,
        pages=[p1],
        selected_category="Sale Deed",
        detected_category="Sale Deed",
        category_confidence=0.98,
        category_match=True,
        primary_language="English",
        entities=[
            ExtractedEntity(entity_id="e1", entity_type="Document date", original_value="14-03-2025", normalized_value="2025-03-14", page_number=1),
            ExtractedEntity(entity_id="e2", entity_type="Registration date", original_value="20-03-2025", normalized_value="2025-03-20", page_number=1),
            ExtractedEntity(entity_id="e3", entity_type="Seller", original_value="Lakshmi Devi", normalized_value="lakshmi devi", page_number=1),
            ExtractedEntity(entity_id="e4", entity_type="Buyer", original_value="Vikramaditya Sharma", normalized_value="vikramaditya sharma", page_number=1),
        ],
    )
    tl = analyze_timeline_and_timestamps([doc])
    assert tl["timestamps"][0]["delay_days"] == 6
    assert tl["timestamps"][0]["severity"] == "OK"
    svg = build_title_chain_svg([doc], tl)
    assert "<svg" in svg and "#0F5B57" in svg


def test_seller_amount_encumbrance_and_chain_verdict_audit() -> None:
    """Verify current Sale Deed consideration wins over Mother Deed, EC prior seller doesn't false-flag,
    Kannada non-encumbrance isn't flagged as active mortgage, and unreleased MODT blocks PROCEED."""
    from core.summary_builder import build_executive_property_summary
    from database.models import (
        DocumentAnalysisResult,
        ExtractedEntity,
        PageResult,
        SessionVerificationResult,
        SurveyNumberMatch,
    )
    from legal_knowledge.domain_engines import analyze_mortgage_instrument
    from reporting.dossier_builder import build_10_section_investigation_report

    # 1. Clean Kannada Sale Deed non-encumbrance multi-line clause must NOT trigger active mortgage
    kn_clean_pg = PageResult(
        page_number=1,
        width=800,
        height=1100,
        raw_text=(
            "ಋಣಭಾರ ರಹಿತ ಘೋಷಣೆ: ಸದರಿ ಆಸ್ತಿಯ ಮೇಲೆ ಯಾವುದೇ ಬ್ಯಾಂಕ್ ಸಾಲ,\n"
            "ಅಡಮಾನ, ಭೋಗ್ಯ, ಜಪ್ತಿ ಇರುವುದಿಲ್ಲವೆಂದು ಮಾರಾಟಗಾರರು ದೃಢೀಕರಿಸಿರುತ್ತಾರೆ.\n"
            "ಕ್ರಯದ ಮೌಲ್ಯ: ₹ 80,00,000/-"
        ),
    )
    ma_kn = analyze_mortgage_instrument([kn_clean_pg], "Sale Deed")
    assert ma_kn.is_mortgage_related is False

    # 2. Active Sale Deed Rs. 1,25,00,000/- beats Mother Deed Rs. 4,50,000/- & EC prior seller doesn't conflict
    md_doc = DocumentAnalysisResult(
        doc_id="md1",
        filename="01_Mother_Deed_1992.pdf",
        file_format="pdf",
        page_count=1,
        pages=[PageResult(page_number=1, width=800, height=1100, raw_text="Mother Deed free from all encumbrances.")],
        selected_category="Mother Deed / Parent Deed",
        detected_category="Mother Deed / Parent Deed",
        category_confidence=0.9,
        category_match=True,
        primary_language="English",
        survey_numbers=[SurveyNumberMatch(survey_id="s1", raw_text="112/4", normalized_number="112/4", page_number=1)],
        entities=[
            ExtractedEntity(entity_id="m1", entity_type="Seller", original_value="Raghavendra Rao", normalized_value="raghavendra rao", page_number=1),
            ExtractedEntity(entity_id="m2", entity_type="Buyer", original_value="Lakshmi Devi", normalized_value="lakshmi devi", page_number=1),
            ExtractedEntity(entity_id="m3", entity_type="Sale consideration", original_value="Rs. 4,50,000/-", normalized_value="rs. 4,50,000/-", page_number=1),
        ],
    )
    sd_doc = DocumentAnalysisResult(
        doc_id="sd1",
        filename="02_Sale_Deed_2025.pdf",
        file_format="pdf",
        page_count=1,
        pages=[PageResult(page_number=1, width=800, height=1100, raw_text="Sale Deed free from all encumbrances. Consideration Rs. 1,25,00,000/-.")],
        selected_category="Sale Deed",
        detected_category="Sale Deed",
        category_confidence=0.95,
        category_match=True,
        primary_language="English",
        survey_numbers=[SurveyNumberMatch(survey_id="s2", raw_text="112/4", normalized_number="112/4", page_number=1)],
        entities=[
            ExtractedEntity(entity_id="e1", entity_type="Seller", original_value="Lakshmi Devi", normalized_value="lakshmi devi", page_number=1),
            ExtractedEntity(entity_id="e2", entity_type="Buyer", original_value="Vikramaditya Sharma", normalized_value="vikramaditya sharma", page_number=1),
            ExtractedEntity(entity_id="e3", entity_type="Previous owner", original_value="Raghavendra Rao", normalized_value="raghavendra rao", page_number=1),
            ExtractedEntity(entity_id="e4", entity_type="Sale consideration", original_value="Rs. 1,25,00,000/-", normalized_value="rs. 1,25,00,000/-", page_number=1),
        ],
    )
    ec_doc = DocumentAnalysisResult(
        doc_id="ec1",
        filename="03_EC_Form15.pdf",
        file_format="pdf",
        page_count=1,
        pages=[PageResult(page_number=1, width=800, height=1100, raw_text="Encumbrance Certificate Nil encumbrance.")],
        selected_category="Encumbrance Certificate (EC)",
        detected_category="Encumbrance Certificate (EC)",
        category_confidence=0.9,
        category_match=True,
        primary_language="English",
        survey_numbers=[SurveyNumberMatch(survey_id="s3", raw_text="112/4", normalized_number="112/4", page_number=1)],
        entities=[
            ExtractedEntity(entity_id="ec_s1", entity_type="Seller", original_value="Raghavendra Rao", normalized_value="raghavendra rao", page_number=1),
            ExtractedEntity(entity_id="ec_s2", entity_type="Seller", original_value="Lakshmi Devi", normalized_value="lakshmi devi", page_number=1),
            ExtractedEntity(entity_id="ec_b1", entity_type="Buyer", original_value="Vikramaditya Sharma", normalized_value="vikramaditya sharma", page_number=1),
        ],
    )
    sess_ok = SessionVerificationResult(
        session_id="ok_audit",
        workspace_id="w_ok",
        workspace_name="w_ok",
        owner_username="demo",
        documents=[md_doc, sd_doc, ec_doc],
    )
    snap_ok = build_executive_property_summary(sess_ok)
    assert snap_ok["current_seller"] == "Lakshmi Devi"
    assert snap_ok["current_buyer"] == "Vikramaditya Sharma"
    assert snap_ok["consideration_amount"] == "Rs. 1,25,00,000/-"
    assert "Declared free" in snap_ok["encumbrance_status"]

    # 3. Unreleased MODT phrase "zero Reconveyance Deed or Release Deed" must NEVER mark Release found
    ec_modt_pg = PageResult(
        page_number=1,
        width=800,
        height=1100,
        raw_text="Form 15 EC: Active Equitable Mortgage MODT Rs. 45,00,000/- subsisting. Unreleased mortgage — zero Reconveyance Deed or Release Deed recorded.",
    )
    ma_modt = analyze_mortgage_instrument([ec_modt_pg], "Form 15 EC")
    assert ma_modt.is_mortgage_related is True
    assert "No registered release" in ma_modt.closure_or_release_evidence

    sd_claim_free = DocumentAnalysisResult(
        doc_id="sd_bad",
        filename="sale_claim_free.pdf",
        file_format="pdf",
        page_count=1,
        pages=[PageResult(page_number=1, width=800, height=1100, raw_text="Seller claims free from all encumbrances. Consideration Rs. 95,00,000/-.")],
        selected_category="Sale Deed",
        detected_category="Sale Deed",
        category_confidence=0.9,
        category_match=True,
        primary_language="English",
    )
    ec_modt_doc = DocumentAnalysisResult(
        doc_id="ec_bad",
        filename="ec_modt.pdf",
        file_format="pdf",
        page_count=1,
        pages=[ec_modt_pg],
        selected_category="Form 15 EC",
        detected_category="Form 15 EC",
        category_confidence=0.9,
        category_match=True,
        primary_language="English",
        mortgage_analysis=ma_modt,
    )
    sess_bad = SessionVerificationResult(
        session_id="bad_audit",
        workspace_id="w_bad",
        workspace_name="w_bad",
        owner_username="demo",
        documents=[sd_claim_free, ec_modt_doc],
    )
    dos_bad = build_10_section_investigation_report(sess_bad)
    assert "Active loan, charge, or MODT" in dos_bad["executive_summary"]["encumbrance_status"]
    assert dos_bad["suitability"]["recommendation"] == "DO NOT PROCEED"


