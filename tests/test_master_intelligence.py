"""Tests for TIFF/DOCX ingestion, 12 Domain Engines, Sec. 58 Mortgage Engine, Risk Index, 3D Visuals & 15-section PDF."""

from __future__ import annotations

import io
from pathlib import Path

from docx import Document
from PIL import Image

from core.privacy_manager import cleanup_session_temp_dir
from core.workflow_manager import build_sample_sale_deed_pdf, run_verification_session
from database.models import PageResult
from legal_knowledge.domain_engines import analyze_mortgage_instrument, run_all_domain_engines
from reporting.report_generator import generate_pdf_report
from utils.visual_3d import render_3d_digital_twin_html, render_3d_risk_scene_html


def test_docx_and_tiff_ingestion_pipeline() -> None:
    # Build in-memory DOCX Sale Deed
    doc = Document()
    doc.add_heading("DEED OF ABSOLUTE SALE", level=1)
    doc.add_paragraph("Document Date: 09-09-2024")
    doc.add_paragraph("Seller: Kiran Shetty")
    doc.add_paragraph("Buyer: Pooja Nair")
    doc.add_paragraph("Survey No. 55/2 measuring 1,200 sq. ft. in Hebbal Village, Bengaluru.")
    docx_buf = io.BytesIO()
    doc.save(docx_buf)

    # Build in-memory TIFF image
    tif_buf = io.BytesIO()
    Image.new("RGB", (600, 800), color=(245, 245, 245)).save(tif_buf, format="TIFF")

    sid = "test_docx_tiff"
    res, warns, errs = run_verification_session(
        session_id=sid,
        owner_username="demo_user",
        uploaded_items=[
            ("sale_deed.docx", docx_buf.getvalue(), "Auto-detect automatically (AI classifier)"),
            ("scan_doc.tiff", tif_buf.getvalue(), "Auto-detect automatically (AI classifier)"),
        ],
        documents_related=False,
    )
    try:
        assert errs == [] and res is not None
        assert len(res.documents) == 2
        docx_res = res.documents[0]
        assert docx_res.file_format == "docx"
        assert docx_res.selected_category == "Sale Deed"
        assert any("55/2" == s.normalized_number for s in docx_res.survey_numbers)
        assert res.documents[1].file_format == "tiff"
    finally:
        cleanup_session_temp_dir(sid)


def test_section_58_mortgage_twelve_domain_engines_and_risk_index() -> None:
    # Mortgage by Deposit of Title Deeds (MODT) with No-Dues + SARFAESI check
    modt_pages = [
        PageResult(
            page_number=1,
            width=800,
            height=1100,
            raw_text=(
                "MEMORANDUM OF DEPOSIT OF TITLE DEEDS (MODT)\n"
                "Mortgagor: Vikram Deshmukh\n"
                "Mortgagee: State Bank of India\n"
                "Principal Amount Secured: Rs. 45,00,000/-\n"
                "Interest Rate: 8.75% per annum\n"
                "Deposit of title deeds intended as equitable mortgage security for Survey No. 72/1.\n"
                "No-Dues Certificate issued upon repayment; release of mortgage pending registration.\n"
            ),
        )
    ]
    ma = analyze_mortgage_instrument(modt_pages, "Mortgage Deed")
    assert ma.is_mortgage_related is True
    assert any("58(f)" in m for m in ma.mortgage_types_detected)
    assert "Vikram Deshmukh" in ma.mortgagor
    assert "45,00,000" in ma.original_principal_secured
    assert "Release & Reconveyance" in " ".join(ma.lifecycle_stages_present)

    # Full workflow: 12 domain engines + Property Evidence Risk Index + 3D HTML + 15-section PDF with SVG charts
    sid = "test_risk_3d_pdf"
    res, _, errs = run_verification_session(
        session_id=sid,
        owner_username="demo_user",
        uploaded_items=[("sample_sale_deed.pdf", build_sample_sale_deed_pdf(), "Sale Deed")],
        documents_related=None,
    )
    try:
        assert errs == [] and res is not None
        assert len(res.documents[0].domain_engines) == 12
        assert res.risk_index is not None
        assert 0.0 <= res.risk_index.overall_score <= 100.0
        assert "NOT a legal opinion" in res.risk_index.disclaimer
        assert res.knowledge_graph is not None and res.knowledge_graph.chronology
        assert res.knowledge_graph.chronology[0].date_role == "Registration Date"

        html_twin = render_3d_digital_twin_html(res, reduced_motion=False)
        html_risk = render_3d_risk_scene_html(res.risk_index)
        assert "3D Property Digital Twin" in html_twin
        assert "3D Property Evidence Risk Towers" in html_risk

        pdf_bytes = generate_pdf_report(res, report_mode="Full Translated Report")
        assert pdf_bytes.startswith(b"%PDF") and len(pdf_bytes) > 8000
    finally:
        cleanup_session_temp_dir(sid)
