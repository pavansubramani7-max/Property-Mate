"""Tests for the unified platform: 6-role RBAC, 5-language support, KG, clauses, assistant, and FastAPI."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from api.server import app as fastapi_app
from core.authentication import AuthService, hash_password
from core.knowledge_graph import build_property_knowledge_graph
from core.rbac import has_capability
from core.workflow_manager import build_sample_sale_deed_pdf, run_verification_session
from database.db import init_db
from database.models import PageResult, UserRole
from database.workspace_repository import WorkspaceRepository
from legal_knowledge.assistant import answer_property_question
from nlp.clause_classifier import classify_clauses
from nlp.ner_extractor import extract_entities
from nlp.survey_extractor import extract_survey_numbers
from nlp.translator import translate_summary_with_protection
from ocr.language_detector import detect_languages


def test_rbac_capabilities_across_six_roles() -> None:
    assert has_capability(UserRole.CUSTOMER, "upload_documents")
    assert not has_capability(UserRole.CUSTOMER, "subscription_billing")
    assert not has_capability(UserRole.CUSTOMER, "lawyer_review")
    assert not has_capability(UserRole.CUSTOMER, "administration")

    assert has_capability(UserRole.LAWYER, "lawyer_review")
    assert has_capability(UserRole.LAWYER, "client_management")
    assert not has_capability(UserRole.LAWYER, "administration")

    assert has_capability(UserRole.BUILDER, "real_estate_portfolio")
    assert has_capability(UserRole.BUILDER, "team_collaboration")
    assert not has_capability(UserRole.BUILDER, "lawyer_review")

    assert has_capability(UserRole.ENTERPRISE_ADMIN, "administration")
    assert has_capability(UserRole.PLATFORM_ADMIN, "administration")


def test_six_language_detection_translation_and_numerals() -> None:
    from nlp.translator import localize_numerals, translate_text

    p_ta, l_ta = detect_languages("விற்பனை பத்திரம் சர்வே எண் 125/4")
    p_te, l_te = detect_languages("విక్రయ దస్తావేజు సర్వే నెం. 125/4")
    p_ml, l_ml = detect_languages("വില്പന ആധാരം സർവേ നമ്പർ 125/4")
    assert p_ta == "Tamil" and "Tamil" in l_ta
    assert p_te == "Telugu" and "Telugu" in l_te
    assert p_ml == "Malayalam" and "Malayalam" in l_ml

    # Malayalam NER + survey extraction
    ml_page = PageResult(
        page_number=1,
        width=800,
        height=1100,
        raw_text="വിൽപ്പനക്കാരൻ: രമേശ് കുമാർ\nവാങ്ങുന്നയാൾ: അനിത ശർമ്മ\nസർവേ നമ്പർ: ൧൨൫/൪",
    )
    ml_ents = extract_entities([ml_page])
    ml_surveys = extract_survey_numbers([ml_page])
    assert any(e.entity_type == "Seller" and "രമേശ്" in e.original_value for e in ml_ents)
    assert any(e.entity_type == "Buyer" and "അനിത" in e.original_value for e in ml_ents)
    assert any(s.normalized_number == "125/4" for s in ml_surveys)

    # Full sentence + word + numeral translation into Malayalam and Kannada
    text = "Sale Deed between Seller Ramesh Kumar and Buyer Anita Sharma for Survey number 125/4 dated 15-06-2025 for 1200 square feet."
    tr_ml, preserved = translate_text(
        text,
        "മലയാളം (Malayalam)",
        protect_identifiers=True,
        translate_numerals=True,
        protected_values=["Ramesh Kumar", "Anita Sharma"],
    )
    assert "Ramesh Kumar" in tr_ml
    assert "125/4" in tr_ml
    assert "൧൨൦൦" in tr_ml  # 1200 localized to Malayalam numerals
    assert "വില്പന ആധാരം" in tr_ml

    tr_kn, _ = translate_text("Property document verified", "ಕನ್ನಡ (Kannada)", protect_identifiers=False)
    assert "ಆಸ್ತಿ" in tr_kn and "ದಾಖಲೆ" in tr_kn
    assert localize_numerals("1200", "ಕನ್ನಡ (Kannada)") == "೧೨೦೦"

    # Full sentence + word + date + amount + numeral + transliteration into Kannada (zero English leftovers)
    kn_full, _ = translate_text(
        "Sale Deed Survey No. 125/4 dated 15-06-2025 for Rs. 65,00,000/- by Ramesh Kumar",
        "ಕನ್ನಡ (Kannada)",
        protect_identifiers=False,
        translate_numerals=True,
        transliterate_remaining_latin=True,
    )
    assert "ಸರ್ವೆ ಇಲ್ಲ" not in kn_full
    assert "೧೨೫/೪" in kn_full
    assert "೧೫-೦೬-೨೦೨೫" in kn_full
    assert "ರೂ." in kn_full and "೬೫,೦೦,೦೦೦" in kn_full
    assert "Ramesh" not in kn_full

    # Full translated PDF generation in Malayalam (includes Section 6 full translated document text)
    import pymupdf
    from reporting.report_generator import generate_pdf_report
    sample_pdf = build_sample_sale_deed_pdf()
    res, _, _ = run_verification_session(
        session_id="test_ml_pdf",
        owner_username="demo_user",
        uploaded_items=[("sample_sale_deed.pdf", sample_pdf, "Sale Deed")],
        documents_related=None,
        preferred_language="മലയാളം (Malayalam)",
    )
    assert res is not None
    ml_pdf = generate_pdf_report(res, report_mode="Full Translated Report", translate_numerals=True)
    assert ml_pdf.startswith(b"%PDF") and len(ml_pdf) > 5000
    pdf_doc = pymupdf.open(stream=ml_pdf, filetype="pdf")
    assert pdf_doc.page_count >= 2
    pdf_doc.close()


def test_sale_deed_extended_fields_and_clauses() -> None:
    sample_pdf = build_sample_sale_deed_pdf()
    res, _, errs = run_verification_session(
        session_id="test_ext_fields",
        owner_username="demo_user",
        uploaded_items=[("sample_sale_deed.pdf", sample_pdf, "Sale Deed")],
        documents_related=None,
    )
    assert errs == [] and res is not None
    doc = res.documents[0]
    types = {e.entity_type for e in doc.entities}
    assert {"Seller", "Buyer", "Previous owner", "Document date", "Registration date", "Sub-registrar office", "Village", "Taluk", "District"}.issubset(types)

    clause_types = {c.clause_type for c in doc.clauses}
    assert "Transfer / Conveyance Clause" in clause_types
    assert "Indemnity Clause" in clause_types


def test_knowledge_graph_chronology_and_assistant() -> None:
    sample_pdf = build_sample_sale_deed_pdf()
    res, _, _ = run_verification_session(
        session_id="test_kg_assist",
        owner_username="demo_user",
        uploaded_items=[("sample_sale_deed.pdf", sample_pdf, "Sale Deed")],
        documents_related=None,
    )
    assert res is not None
    kg = build_property_knowledge_graph(res.documents, workspace_name="Yelahanka Plot")
    assert len(kg.nodes) >= 5
    assert len(kg.edges) >= 5
    assert len(kg.chronology) == 1
    assert len(kg.missing_recommended_docs) >= 1
    assert len(kg.buyer_questions) >= 1

    ans = answer_property_question("Who is the Seller and what is the survey number?", res)
    assert any("Ramesh Kumar" in f for f in ans["facts"])
    assert any("125/4" in f for f in ans["facts"])


def test_workspace_lawyer_review_and_audit_isolation(tmp_path: Path) -> None:
    db_file = tmp_path / "ws_test.db"
    init_db(hash_password, db_path=db_file)
    ws_repo = WorkspaceRepository(db_path=db_file)

    ws1 = ws_repo.create_workspace("demo_user", "Plot 101", location_hint="Mysuru")
    ws2 = ws_repo.create_workspace("lawyer_demo", "Plot 202", location_hint="Bengaluru")
    assert len(ws_repo.list_workspaces("demo_user")) == 1
    assert ws_repo.list_workspaces("demo_user")[0].id == ws1.id
    assert ws_repo.list_workspaces("lawyer_demo")[0].id == ws2.id

    rev = ws_repo.save_lawyer_review(
        workspace_id=ws2.id,
        reviewer_username="lawyer_demo",
        finding_id="err_123",
        ai_finding_summary="Seller spelling variant",
        lawyer_decision="Confirmed",
        lawyer_comment="Verified against Mother Deed",
    )
    assert rev.lawyer_decision == "Confirmed"
    ws_repo.log_audit("lawyer_demo", "lawyer", "LAWYER_REVIEW_SAVED", ws2.id)
    assert len(ws_repo.list_audit_logs("lawyer_demo")) == 1


def test_fastapi_endpoints() -> None:
    client = TestClient(fastapi_app)
    h = client.get("/health")
    assert h.status_code == 200
    assert h.json()["status"] == "ok"

    pdf_bytes = build_sample_sale_deed_pdf()
    resp = client.post(
        "/api/v1/analyze",
        data={"category": "Sale Deed", "owner_username": "api_tester", "session_id": "api_s1"},
        files={"files": ("sample_sale_deed.pdf", pdf_bytes, "application/pdf")},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert "125/4" in body["documents"][0]["survey_numbers"]

    rep = client.post(
        "/api/v1/report/pdf",
        data={"category": "Sale Deed", "owner_username": "api_tester", "session_id": "api_s2"},
        files={"file": ("sample_sale_deed.pdf", pdf_bytes, "application/pdf")},
    )
    assert rep.status_code == 200
    assert rep.content.startswith(b"%PDF")


def test_kannada_to_hindi_zero_mixed_script_and_auto_detect_upload() -> None:
    from nlp.document_classifier import auto_detect_category
    from nlp.translator import translate_text
    from ocr.language_detector import detect_languages_detailed

    # 1. Mixed Kannada + English -> Hindi leaves ZERO Kannada chars & ZERO ASCII letters
    mixed_chronology = (
        "Sale Deed covering Survey 125/4 | "
        "ಶುದ್ಧ ಕ್ರಯ ಪತ್ರ ಮಾರಾಟಗಾರರು ರಮೇಶ್ ಕುಮಾರ್ ಯಲಹಂಕ ಸರ್ವೆ ನಂ. ೧೨೫/೪"
    )
    hi_out, _ = translate_text(
        mixed_chronology,
        "हिन्दी (Hindi)",
        protect_identifiers=False,
        translate_numerals=True,
        transliterate_remaining_latin=True,
    )
    assert "विक्रय विलेख" in hi_out
    assert "येलहंका" in hi_out
    assert "१२५/४" in hi_out
    assert not any(0x0C80 <= ord(ch) <= 0x0CFF for ch in hi_out), f"Leftover Kannada in Hindi output: {hi_out}"
    assert not any("a" <= ch.lower() <= "z" for ch in hi_out), f"Leftover Latin in Hindi output: {hi_out}"

    # Kannada -> English leaves ZERO Kannada chars and normalizes Kannada numerals
    en_out, _ = translate_text(
        "ದಿನಾಂಕ ೧೫-೧೧-೨೦೨೩ ಶುದ್ಧ ಕ್ರಯ ಪತ್ರ ಮಾರಾಟಗಾರರು ರಮೇಶ್ ಕುಮಾರ್ ಖರೀದಿದಾರರು ಅನಿತಾ ಶರ್ಮಾ ಯಲಹಂಕ ಸರ್ವೆ ನಂ. ೧೨೫/೪",
        "English",
        protect_identifiers=False,
        translate_numerals=True,
    )
    assert not any(0x0C80 <= ord(ch) <= 0x0CFF for ch in en_out), f"Leftover Kannada in English output: {en_out}"
    assert "Sale Deed" in en_out and "Yelahanka" in en_out
    assert "15-11-2023" in en_out and "125/4" in en_out

    mixed_date_en, _ = translate_text(
        "Page 1: Execution Date ೧೫-೧೧-೨೦೨೩",
        "English",
        protect_identifiers=False,
        translate_numerals=True,
    )
    assert "15-11-2023" in mixed_date_en
    assert not any(0x0C80 <= ord(ch) <= 0x0CFF for ch in mixed_date_en)

    # Kannada initials & names translate cleanly without "ke. es." / "en." phonetic glitches
    names_en, _ = translate_text(
        "ಕೆ. ಎಸ್. ನಾರಾಯಣಮೂರ್ತಿ | ಎನ್. ರಾಮಚಂದ್ರಪ್ಪ | ಕೆ. ಸೀತಾರಾಮಯ್ಯ | ರೇವತಿ ವೆಂಕಟೇಶ್",
        "English",
        protect_identifiers=False,
        translate_numerals=True,
    )
    assert "K. S. Narayana Murthy" in names_en, names_en
    assert "N. Ramachandrappa" in names_en, names_en
    assert "K. Seetharamaiah" in names_en, names_en
    assert "Revathi Venkatesh" in names_en, names_en

    from utils.ui_helpers import render_excel_sheet_html
    sheet_html = render_excel_sheet_html(
        [{"Date": "14/08/2023", "Event": "Sale Deed Registration", "Parties": "K. S. Narayana Murthy -> Revathi Venkatesh", "Page": 1}],
        title="Extracted Events & Timeline Sheet",
    )
    assert "pm-sheet-scroll" in sheet_html and "pm-sheet-bar" in sheet_html

    from pathlib import Path
    css_src = Path("styles/main.css").read_text(encoding="utf-8")
    assert "pmPptSlideFadeTitle" in css_src and "pmPptAccentSweep" in css_src
    doc_view_src = Path("app_pages/document_analysis.py").read_text(encoding="utf-8")
    assert "doc_has_indic" in doc_view_src and "default_tr_all" in doc_view_src and "render_excel_sheet_html" in doc_view_src

    # 2. ML Document Classifier across English & Kannada deeds/records
    assert auto_detect_category("ಶುದ್ಧ ಕ್ರಯ ಪತ್ರ ಮಾರಾಟಗಾರರು ಖರೀದಿದಾರರು ಕ್ರಯದ ಮೊತ್ತ ರೂ 500000")["category"] == "Sale Deed"
    assert "Khata" in auto_detect_category("BBMP A-Khata Certificate PID municipal tax assessment")["category"]
    assert auto_detect_category("ಪಹಣಿ ಪತ್ರ ಆರ್ ಟಿ ಸಿ ಗ್ರಾಮ ಹೋಬಳಿ ಸರ್ವೆ ನಂ 125/4 ಬೆಳೆ ವಿವರ")["category"] == "RTC / Pahani"
    assert "EC" in auto_detect_category("ಋಣಭಾರ ಪ್ರಮಾಣ ಪತ್ರ ಫಾರ್ಮ್ 16 ಶೂನ್ಯ ಋಣಭಾರ")["category"]

    # 3. Auto-detect workflow on upload without manual category selection
    pdf_bytes = build_sample_sale_deed_pdf()
    res, _, errs = run_verification_session(
        session_id="test_auto_cat",
        owner_username="demo_user",
        uploaded_items=[("uploaded_unknown_doc.pdf", pdf_bytes, "Auto-detect automatically (AI classifier)")],
        documents_related=None,
    )
    assert errs == [] and res is not None
    assert res.documents[0].selected_category == "Sale Deed"
    assert res.documents[0].category_match is True

    # 4. Detailed ML + script language detector
    lang_info = detect_languages_detailed("kraya patra maratagararu pahani hobli taluku")
    assert any("Kannada" in lg for lg in lang_info["languages"])


def test_affidavit_executive_summary_complete_fields_and_clean_kannada_pdf() -> None:
    import io
    import pymupdf
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas
    from core.summary_builder import build_executive_property_summary
    from reporting.report_generator import generate_pdf_report

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    w, h = A4
    p1_lines = [
        "CERTIFICATE OF PROPERTY OWNERSHIP AND POSSESSION (AFFIDAVIT)",
        "Certificate No: IN-KA77412098341205W | Date: 15-11-2023 | Purchased by: Smt. Revathi Venkatesh",
        "I, Smt. Revathi B. Venkatesh, W/o Sri B. R. Venkatesh, aged about 46 years, residing at Bengaluru - 560098.",
        "1. Declaration of Ownership: Survey Number 118/2A measuring 0 Acres 12.5 Guntas (13,612.5 sq. ft.) in",
        "Mallasandra Agrahara Village, Kengeri Hobli, Bengaluru South Taluk, Bengaluru Urban District.",
        "2. Source of Title: I purchased the said property from its previous owner Sri K. S.",
        "Narayana Murthy, S/o Late K. Seetharamaiah for total sale consideration of Rs. 80,00,000/-",
        "registered as Document No. KEN-1-04829-2023-24 dated 14/08/2023.",
        "3. Khata & Revenue Records: Panchayat issued Khata dated 28/09/2023 vide MR/KT/2023-24/0914 (PID No: 150200401900208412).",
        "4. Non-Encumbrance: Property is free from all encumbrances and no bank loans or litigation exist.",
    ]
    y = h - 55
    for ln in p1_lines:
        c.drawString(45, y, ln)
        y -= 20
    c.showPage()
    p2_lines = [
        "2. SCHEDULE DETAILS OF PROPERTY",
        "Village, Hobli, Taluk",
        "Mallasandra Agrahara Village, Kengeri Hobli, Bengaluru South Taluk, Bengaluru Urban District",
        "Survey Number and Sub-Division",
        "Survey No. 118/2A",
        "East (Poorva)",
        "30 feet wide Grama Panchayati Road",
        "West (Paschima)",
        "Land belonging to Sri M. Jagadeesh in Survey No. 118/1",
        "North (Uttara)",
        "Rajakaluve Buffer Zone in Survey No. 117",
        "South (Dakshina)",
        "Site belonging to Smt. Sumathi Devi in Survey No. 118/2B",
        "Verified on 15/11/2023 at Bengaluru.",
        "Identified by (Advocate): Sri M. K. Satish, Advocate (KAR/2419/2012)",
        "Sworn to and signed before me: Sri R. G. Deshpande, Notary Public",
        "Notary Book No: 412/2023 | Date: 15/11/2023 | Place: Bengaluru",
    ]
    y = h - 55
    for ln in p2_lines:
        c.drawString(45, y, ln)
        y -= 20
    c.showPage()
    c.save()

    res, _, errs = run_verification_session(
        session_id="test_affidavit_summary",
        owner_username="demo_user",
        uploaded_items=[("Affidavit of Ownership.pdf", buf.getvalue(), "Auto-detect automatically (AI classifier)")],
        documents_related=None,
        preferred_language="ಕನ್ನಡ (Kannada)",
    )
    assert errs == [] and res is not None
    summary = build_executive_property_summary(res)

    assert "Revathi" in summary["owners_buyers"]
    assert "Narayana Murthy" in summary["sellers_previous_owners"]
    assert "Satish" in summary["witnesses_officers"] and "Deshpande" in summary["witnesses_officers"]
    assert "80,00,000" in summary["consideration_amount"]
    assert "13,612.5" in summary["property_extent"]
    assert "118/2A" in summary["survey_numbers"]
    assert "412/2023" not in summary["survey_numbers"]
    assert len(summary["boundaries"]) == 4
    assert len(summary["labeled_dates"]) >= 3
    assert any("Sale Deed" in role or "Khata" in role for role, _, _ in summary["labeled_dates"])

    # Verify Kannada PDF compiles cleanly without IN->ನಲ್ಲಿ bug or Latin q/x leaks
    pdf_bytes = generate_pdf_report(
        res,
        report_mode="Full Translated Report",
        translate_numerals=True,
        use_neural_translation=False,
        translate_everything=True,
    )
    assert pdf_bytes.startswith(b"%PDF") and len(pdf_bytes) > 5000
    doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    assert doc.page_count >= 2
    doc.close()

    from nlp.translator import translate_text
    cleaned_id, _ = translate_text(
        "Certificate No: IN-KA77412098341205W tax requirements ask verify",
        "ಕನ್ನಡ (Kannada)",
        protect_identifiers=False,
        translate_numerals=True,
        transliterate_remaining_latin=True,
    )
    assert "ನಲ್ಲಿ-KA" not in cleaned_id
    assert "q" not in cleaned_id and "x" not in cleaned_id
