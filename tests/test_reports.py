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
