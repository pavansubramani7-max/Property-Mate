"""End-to-end 8-stage Property-Mate document analysis workflow orchestrator."""

from __future__ import annotations

import io
import uuid
from pathlib import Path
from typing import List, Optional, Tuple

from core.config import load_config
from core.integrity_screener import screen_document_integrity
from core.knowledge_graph import build_property_knowledge_graph
from core.privacy_manager import write_temp_bytes
from database.models import (
    DocumentAnalysisResult,
    SessionVerificationResult,
)
from legal_knowledge.domain_engines import run_all_domain_engines
from legal_knowledge.section_explainer import extract_and_explain_legal_sections
from legal_knowledge.terminology import build_deed_analysis, build_khata_analysis
from nlp.clause_classifier import classify_clauses
from nlp.document_classifier import classify_document
from nlp.ner_extractor import extract_entities
from nlp.survey_extractor import extract_survey_numbers
from nlp.text_cleaner import clean_extracted_text
from ocr.language_detector import detect_languages
from ocr.text_extractor import extract_document_pages
from utils.file_utils import detect_file_format, sanitize_filename
from validation.confidence_engine import collect_review_items
from validation.consistency_checker import check_internal_consistency
from validation.discrepancy_engine import run_discrepancy_engine
from validation.document_relevance import compare_related_documents
from validation.evidence_validator import validate_document_citations, validate_session_citations
from validation.field_validator import validate_mandatory_fields
from validation.risk_engine import compute_property_evidence_risk_index
from validation.spelling_validator import run_spelling_validation


def analyze_single_document(
    session_id: str,
    filename: str,
    file_bytes: bytes,
    selected_category: str,
    low_conf_threshold: float | None = None,
) -> Tuple[Optional[DocumentAnalysisResult], List[str], str]:
    """Run stages 1-7 on a single uploaded PDF or image in temporary session storage."""
    cfg = load_config()
    conf_thresh = (
        low_conf_threshold
        if low_conf_threshold is not None
        else float(cfg["ocr"]["low_confidence_threshold"])
    )
    ok, fmt, msg = detect_file_format(filename, file_bytes)
    if not ok:
        return None, [], msg

    doc_id = f"doc_{uuid.uuid4().hex[:8]}"
    safe_name = sanitize_filename(filename)
    stored_path = write_temp_bytes(session_id, f"{doc_id}_{safe_name}", file_bytes)
    page_dir = stored_path.parent / f"{doc_id}_pages"

    pages, diag_warnings = extract_document_pages(
        file_path=stored_path,
        file_format=fmt,
        temp_page_dir=page_dir,
        dpi=int(cfg["ocr"]["render_dpi"]),
        ocr_languages=list(cfg["ocr"]["default_languages"]),
        enable_preprocessing=bool(cfg["ocr"]["enable_preprocessing"]),
    )

    for page in pages:
        page.raw_text = clean_extracted_text(page.raw_text)

    combined_text = "\n\n".join(p.raw_text for p in pages)
    primary_lang, all_langs = detect_languages(combined_text)

    detected_cat, cat_conf, cat_match = classify_document(
        combined_text, selected_category, filename=filename
    )
    is_auto = not (selected_category or "").strip() or selected_category.strip().lower().startswith("auto")
    effective_category = detected_cat if is_auto else selected_category

    entities = extract_entities(pages)
    for ent in entities:
        ent.source_document = filename
    survey_numbers = extract_survey_numbers(pages)
    clauses = classify_clauses(pages)

    spelling_findings = run_spelling_validation(
        pages=pages,
        entities=entities,
        survey_numbers=survey_numbers,
        low_conf_threshold=conf_thresh,
    )
    consistency_findings = check_internal_consistency(entities)
    missing_fields, missing_findings = validate_mandatory_fields(
        effective_category, entities, survey_numbers
    )
    all_findings = spelling_findings + consistency_findings + missing_findings
    for fd in all_findings:
        fd.source_document = filename

    deed_analysis = build_deed_analysis(effective_category, pages, entities)
    khata_analysis = build_khata_analysis(effective_category, pages, entities)
    legal_sections = extract_and_explain_legal_sections(pages)

    review_items = collect_review_items(
        entities=entities,
        survey_numbers=survey_numbers,
        findings=all_findings,
        missing_fields=missing_fields,
        category_match=cat_match,
    )

    integrity_report = screen_document_integrity(file_bytes, fmt, pages)

    result = DocumentAnalysisResult(
        doc_id=doc_id,
        filename=filename,
        file_format=fmt,
        selected_category=effective_category,
        detected_category=detected_cat,
        category_match=cat_match,
        category_confidence=cat_conf,
        category_confirmed=cat_match,
        primary_language=primary_lang,
        detected_languages=all_langs,
        page_count=len(pages),
        pages=pages,
        entities=entities,
        survey_numbers=survey_numbers,
        findings=all_findings,
        clauses=clauses,
        deed_analysis=deed_analysis,
        khata_analysis=khata_analysis,
        legal_sections=legal_sections,
        missing_mandatory_fields=missing_fields,
        review_items=review_items,
        integrity=integrity_report,
    )
    mortgage_res, domain_res = run_all_domain_engines(result)
    result.mortgage_analysis = mortgage_res
    result.domain_engines = domain_res
    run_discrepancy_engine(result)
    validate_document_citations(result)
    return result, diag_warnings, ""


def run_verification_session(
    session_id: str,
    owner_username: str,
    uploaded_items: List[Tuple[str, bytes, str]],
    documents_related: Optional[bool],
    preferred_language: str = "English",
    low_conf_threshold: float | None = None,
) -> Tuple[Optional[SessionVerificationResult], List[str], List[str]]:
    """Analyze one or more documents and run multi-document relevance checks if related."""
    docs: List[DocumentAnalysisResult] = []
    warnings: List[str] = []
    errors: List[str] = []

    for fname, fbytes, cat in uploaded_items:
        doc_res, doc_warns, err = analyze_single_document(
            session_id=session_id,
            filename=fname,
            file_bytes=fbytes,
            selected_category=cat,
            low_conf_threshold=low_conf_threshold,
        )
        warnings.extend(doc_warns)
        if err:
            errors.append(f"{fname}: {err}")
        elif doc_res is not None:
            docs.append(doc_res)

    if not docs:
        return None, list(dict.fromkeys(warnings)), errors

    rel_warning: Optional[str] = None
    cross_findings = []
    if len(docs) > 1:
        if documents_related:
            cross_findings = compare_related_documents(docs)
        else:
            rel_warning = (
                "Combining unrelated documents might affect analysis accuracy. "
                "Each document is analysed independently without merging its property identifiers."
            )

    session_result = SessionVerificationResult(
        session_id=session_id,
        owner_username=owner_username,
        preferred_language=preferred_language,
        documents_related=documents_related,
        relationship_warning=rel_warning,
        documents=docs,
        cross_document_findings=cross_findings,
        knowledge_graph=build_property_knowledge_graph(docs),
    )
    session_result.risk_index = compute_property_evidence_risk_index(session_result)
    return session_result, list(dict.fromkeys(warnings)), errors


def reanalyze_document_from_text(
    doc: DocumentAnalysisResult,
    page_number: int,
    updated_text: str,
    low_conf_threshold: float = 70.0,
) -> DocumentAnalysisResult:
    """Re-run NLP, survey extraction, clause classification, and validation after manual page text entry."""
    for page in doc.pages:
        if page.page_number == page_number:
            page.raw_text = clean_extracted_text(updated_text)
            page.extraction_source = "manual_text_entry"
            _, langs = detect_languages(page.raw_text)
            page.detected_languages = langs
            break

    combined_text = "\n\n".join(p.raw_text for p in doc.pages)
    primary_lang, all_langs = detect_languages(combined_text)
    detected_cat, cat_conf, cat_match = classify_document(combined_text, doc.selected_category, filename=doc.filename)

    doc.primary_language = primary_lang
    doc.detected_languages = all_langs
    doc.detected_category = detected_cat
    doc.category_confidence = cat_conf
    doc.category_match = cat_match
    doc.entities = extract_entities(doc.pages)
    for ent in doc.entities:
        ent.source_document = doc.filename
    doc.survey_numbers = extract_survey_numbers(doc.pages)
    doc.clauses = classify_clauses(doc.pages)

    spelling_findings = run_spelling_validation(
        pages=doc.pages,
        entities=doc.entities,
        survey_numbers=doc.survey_numbers,
        low_conf_threshold=low_conf_threshold,
    )
    consistency_findings = check_internal_consistency(doc.entities)
    missing_fields, missing_findings = validate_mandatory_fields(
        doc.selected_category, doc.entities, doc.survey_numbers
    )
    doc.findings = spelling_findings + consistency_findings + missing_findings
    for fd in doc.findings:
        fd.source_document = doc.filename
    doc.missing_mandatory_fields = missing_fields
    doc.deed_analysis = build_deed_analysis(doc.selected_category, doc.pages, doc.entities)
    doc.khata_analysis = build_khata_analysis(doc.selected_category, doc.pages, doc.entities)
    doc.legal_sections = extract_and_explain_legal_sections(doc.pages)
    doc.review_items = collect_review_items(
        entities=doc.entities,
        survey_numbers=doc.survey_numbers,
        findings=doc.findings,
        missing_fields=doc.missing_mandatory_fields,
        category_match=doc.category_match,
    )
    run_discrepancy_engine(doc)
    mortgage_res, domain_res = run_all_domain_engines(doc)
    doc.mortgage_analysis = mortgage_res
    doc.domain_engines = domain_res
    validate_document_citations(doc)
    return doc


def refresh_session_after_corrections(session_res: SessionVerificationResult) -> SessionVerificationResult:
    """Recompute review items, cross-document checks, Knowledge Graph, and Risk Index after user edits."""
    for doc in session_res.documents:
        doc.deed_analysis = build_deed_analysis(doc.selected_category, doc.pages, doc.entities)
        doc.khata_analysis = build_khata_analysis(doc.selected_category, doc.pages, doc.entities)
        doc.review_items = collect_review_items(
            entities=doc.entities,
            survey_numbers=doc.survey_numbers,
            findings=doc.findings,
            missing_fields=doc.missing_mandatory_fields,
            category_match=doc.category_match,
        )
        run_discrepancy_engine(doc)
        mortgage_res, domain_res = run_all_domain_engines(doc)
        doc.mortgage_analysis = mortgage_res
        doc.domain_engines = domain_res
    validate_session_citations(session_res)
    if len(session_res.documents) > 1 and session_res.documents_related:
        session_res.cross_document_findings = compare_related_documents(session_res.documents)
    session_res.knowledge_graph = build_property_knowledge_graph(
        session_res.documents,
        workspace_name=session_res.workspace_name,
    )
    session_res.risk_index = compute_property_evidence_risk_index(session_res)
    return session_res


def build_sample_sale_deed_pdf() -> bytes:
    """Create a realistic sample Sale Deed PDF in memory for instant MVP demonstration."""
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    w, h = A4

    # Page 1
    c.setFont("Helvetica-Bold", 14)
    c.drawString(50, h - 55, "DEED OF ABSOLUTE SALE (SALE DEED)")
    c.setFont("Helvetica", 10.5)
    lines_p1 = [
        "Document Date: 12-06-2025",
        "Registration No: BNG-SR-2025-4418",
        "Registration Date: 15-06-2025",
        "Sub-Registrar Office: Yelahanka, Bengaluru North",
        "Seller: Ramesh Kumar",
        "Buyer: Anita Sharma",
        "Previous Owner: Venkatappa Reddy",
        "Khata Number: BBMP-KH-12345 (A-Khata)",
        "Sale Consideration: Rs. 65,00,000/-",
        "",
        "THIS DEED OF ABSOLUTE SALE is executed on 12-06-2025 in Bengaluru.",
        "WHEREAS the Seller Ramesh Kumar acquired the Schedule Property from",
        "Previous Owner Venkatappa Reddy and is the absolute owner in possession.",
        "In pursuance of Section 54 of the Transfer of Property Act, 1882 and",
        "Section 17 of the Registration Act, 1908, the Seller hereby conveys the",
        "property free from all encumbrances for the agreed sale consideration.",
        "The Seller covenants to indemnify the Buyer against any prior title defect.",
        "",
        "Note: In clause 4, the Seller name is typed as Seller: Ramesh Kumaar",
        "which should be reviewed against the primary Seller: Ramesh Kumar.",
    ]
    y = h - 90
    for line in lines_p1:
        c.drawString(50, y, line)
        y -= 19
    c.showPage()

    # Page 2
    c.setFont("Helvetica-Bold", 12)
    c.drawString(50, h - 55, "SCHEDULE OF PROPERTY")
    c.setFont("Helvetica", 10.5)
    lines_p2 = [
        "Survey No. 125/4 and Subdivision Survey No. 126/2A",
        "Additional Reference Survey No. 127/1",
        "Property Extent: 1,200 sq. ft.",
        "Village: Yelahanka",
        "Taluk: Bengaluru North",
        "District: Bengaluru Urban",
        "Property Location: Ward 142, Yelahanka Hobli, Bengaluru",
        "North: 30 Feet Road",
        "South: Survey No. 125/5",
        "East: Site No. 18",
        "West: Private Layout",
        "Witness 1: Suresh Babu",
        "Witness 2: Kavitha Rao",
    ]
    y = h - 90
    for line in lines_p2:
        c.drawString(50, y, line)
        y -= 20
    c.showPage()
    c.save()
    return buf.getvalue()


def _render_bundle_pdf(title: str, page_blocks: List[Tuple[str, List[str]]]) -> bytes:
    """Render a multi-page sample property PDF in memory via ReportLab."""
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    _w, h = A4
    for idx, (subtitle, lines) in enumerate(page_blocks):
        c.setFont("Helvetica-Bold", 13)
        c.drawString(48, h - 50, title if idx == 0 else subtitle)
        if idx == 0 and subtitle:
            c.setFont("Helvetica-Bold", 10.5)
            c.drawString(48, h - 70, subtitle)
            y = h - 96
        else:
            y = h - 82
        c.setFont("Helvetica", 10.2)
        for line in lines:
            c.drawString(48, y, line)
            y -= 18
            if y < 60:
                break
        c.showPage()
    c.save()
    return buf.getvalue()


def build_ideal_property_bundle() -> List[Tuple[str, bytes, str]]:
    """Build an IDEAL verified multi-document Bengaluru residential bundle (Score >= 75, Zero Lake/Drain Risk)."""
    deed_pdf = _render_bundle_pdf(
        "DEED OF ABSOLUTE SALE — APPROVED A-KHATA RESIDENTIAL SITE",
        [
            (
                "Registration & Title Chain Particulars",
                [
                    "Document Date: 18-08-2025",
                    "Registration No: BNG-IND-2025-8812",
                    "Registration Date: 20-08-2025",
                    "Sub-Registrar Office: Indiranagar, Bengaluru East",
                    "Seller: Arjun Deshmukh",
                    "Buyer: Meera Krishnan",
                    "Previous Owner: Prabhakar Nair (Mother Deed Reg No. BNG-1992-1120 dated 14-05-1992)",
                    "Khata Number: BBMP-A-45201 (A-Khata)",
                    "DC Conversion Order: ALN-SR-1991-88 (Residential Approved)",
                    "Sale Consideration: Rs. 1,45,00,000/-",
                    "Property Extent: 2,400 sq. ft.",
                    "Survey No. 45/2",
                    "Latitude: 12.9784, Longitude: 77.6408",
                    "Village: Indiranagar HAL 2nd Stage",
                    "Taluk: Bengaluru East",
                    "District: Bengaluru Urban",
                    "THIS DEED OF ABSOLUTE SALE is executed in pursuance of Section 54 of the",
                    "Transfer of Property Act, 1882 and Section 17 of the Registration Act, 1908.",
                    "The Seller conveys clear marketable residential title free of charges and mortgages.",
                    "North: 40 Feet BBMP Road | South: Site No. 19 | East: Site No. 17 | West: Park",
                    "Witness 1: Raghavendra Rao | Witness 2: Sunitha Menon",
                ],
            ),
        ],
    )
    khata_pdf = _render_bundle_pdf(
        "BBMP A-KHATA EXTRACT & PROPERTY TAX PAID RECEIPT (2025-26)",
        [
            (
                "Municipal Revenue Assessment Record",
                [
                    "Document Date: 05-08-2025",
                    "Registration No: BNG-IND-2025-8812",
                    "Sub-Registrar Office: Indiranagar, Bengaluru East",
                    "Owner Name: Arjun Deshmukh",
                    "Buyer Reference: Meera Krishnan",
                    "Khata Number: BBMP-A-45201 (A-Khata)",
                    "Municipal PID: 080-W0142-45",
                    "Survey No. 45/2",
                    "Property Extent: 2,400 sq. ft.",
                    "Village: Indiranagar HAL 2nd Stage",
                    "Taluk: Bengaluru East",
                    "District: Bengaluru Urban",
                    "Latitude: 12.9784, Longitude: 77.6408",
                    "Property Type: BDA Approved Urban Residential A-Khata Plot",
                    "Building Plan Sanction & Occupancy Certificate verified on record.",
                    "Annual Municipal Property Tax Paid: Rs. 18,450/- (Up to 2025-26 Nil Arrears).",
                    "Certified Copy issued by Assistant Revenue Officer, BBMP Ward 80.",
                ],
            ),
        ],
    )
    ec_pdf = _render_bundle_pdf(
        "ENCUMBRANCE CERTIFICATE (FORM 16 — NIL ENCUMBRANCE 1992 TO 2025)",
        [
            (
                "33-Year Encumbrance Search Extract",
                [
                    "Document Date: 16-08-2025",
                    "Registration No: BNG-IND-2025-8812",
                    "Sub-Registrar Office: Indiranagar, Bengaluru East",
                    "Seller: Arjun Deshmukh",
                    "Buyer: Meera Krishnan",
                    "Previous Owner: Prabhakar Nair",
                    "Khata Number: BBMP-A-45201 (A-Khata)",
                    "Survey No. 45/2",
                    "Property Extent: 2,400 sq. ft.",
                    "Village: Indiranagar HAL 2nd Stage",
                    "Taluk: Bengaluru East",
                    "District: Bengaluru Urban",
                    "Latitude: 12.9784, Longitude: 77.6408",
                    "Entry 1 (14-05-1992): Sale Deed Reg BNG-1992-1120 Prabhakar Nair.",
                    "Entry 2 (10-03-2012): Sale Deed Reg BNG-2012-3044 Arjun Deshmukh.",
                    "Nil Active Encumbrances, Zero Mortgage Charge, Zero Court Attachment.",
                    "Verified Form 16 Certificate for continuous 33-year search period.",
                ],
            ),
        ],
    )
    return [
        ("01_Indiranagar_Sale_Deed_Ideal.pdf", deed_pdf, "Sale Deed"),
        ("02_Indiranagar_BBMP_A_Khata_Ideal.pdf", khata_pdf, "Khata Extract"),
        ("03_Indiranagar_Nil_EC_33Yr_Ideal.pdf", ec_pdf, "Encumbrance Certificate (EC)"),
    ]


def build_non_ideal_property_bundle() -> List[Tuple[str, bytes, str]]:
    """Build a NON-IDEAL high-risk property bundle (Lake + Drain buffer, B-Khata, Mortgage & Civil Suit)."""
    deed_pdf = _render_bundle_pdf(
        "AGREEMENT & SALE DEED — BELLANDUR LAKE / YAMALUR CORRIDOR (HIGH RISK)",
        [
            (
                "Schedule & Legal Risk Particulars",
                [
                    "Document Date: 09-09-2025",
                    "Registration No: BNG-BLR-2025-9931",
                    "Sub-Registrar Office: Mahadevapura, Bengaluru East",
                    "Seller: Suresh Gowda",
                    "Buyer: Karthik Narayan",
                    "Previous Owner: M. Narasimha Murthy",
                    "Khata Number: BBMP-B-99412 (B-Khata without DC conversion)",
                    "Sale Consideration: Rs. 58,00,000/-",
                    "Property Extent: 1,500 sq. ft.",
                    "Survey No. 88/2",
                    "Latitude: 12.9279, Longitude: 77.6762",
                    "Village: Yamalur (Bellandur Lake Catchment)",
                    "Taluk: Bengaluru East",
                    "District: Bengaluru Urban",
                    "Warning Note: Schedule parcel abuts Bellandur Lake Buffer Zone and wetland fringe.",
                    "Southern edge touches Primary Stormwater Drain and open sewage drainage channel.",
                    "Civil Suit O.S. No. 412/2024 pending before City Civil Court regarding boundary overlap.",
                    "Typographical Seller variation on Schedule page: Seller: Suresh Gowdaa.",
                    "North: Lakebed Nala | South: Primary Stormwater Drain | East: Survey No. 88/5 | West: Mud Road",
                ],
            ),
        ],
    )
    khata_pdf = _render_bundle_pdf(
        "REVENUE EXTRACT — UNCONVERTED B-KHATA & STORMWATER NOTICE",
        [
            (
                "Municipal Notice & Revenue Extract",
                [
                    "Document Date: 02-09-2025",
                    "Registration No: BNG-BLR-2025-9931",
                    "Owner Name: Suresh Gowda",
                    "Khata Number: BBMP-B-99412 (B-Khata)",
                    "Survey No. 88/5",
                    "Property Extent: 1,350 sq. ft.",
                    "Village: Bellandur",
                    "Taluk: Bengaluru South",
                    "District: Bengaluru Urban",
                    "Latitude: 12.9279, Longitude: 77.6762",
                    "Status: B-Khata Unconverted Agricultural Land (conversion pending, without DC conversion).",
                    "Encroachment notice issued near rajakaluve / lake buffer and open sewage stormwater drain.",
                    "BBMP demolition notice flagged under NGT 30m-75m buffer corridor.",
                ],
            ),
        ],
    )
    ec_pdf = _render_bundle_pdf(
        "FORM 15 ENCUMBRANCE & ACTIVE MORTGAGE EXTRACT",
        [
            (
                "Encumbrance & Equitable Mortgage Record",
                [
                    "Document Date: 08-09-2025",
                    "Seller: Suresh Gowda",
                    "Buyer: Karthik Narayan",
                    "Survey No. 88/2",
                    "Village: Yamalur",
                    "Taluk: Bengaluru East",
                    "District: Bengaluru Urban",
                    "Latitude: 12.9279, Longitude: 77.6762",
                    "Active Equitable Mortgage Rs. 42,00,000/- in favour of Apex Co-operative Bank.",
                    "Unreleased mortgage charge — no Reconveyance Deed or Release Deed filed.",
                    "Lis pendens and stay order noted under O.S. No. 412/2024.",
                ],
            ),
        ],
    )
    return [
        ("01_Bellandur_Yamalur_Deed_NonIdeal.pdf", deed_pdf, "Sale Deed"),
        ("02_Bellandur_BKhata_DrainNotice_NonIdeal.pdf", khata_pdf, "Khata Extract"),
        ("03_Bellandur_Mortgage_Suit_EC_NonIdeal.pdf", ec_pdf, "Encumbrance Certificate (EC)"),
    ]
