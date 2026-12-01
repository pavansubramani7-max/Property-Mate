"""UI clarity, browser tabs, semantic multi-highlight & Document-Synchronised Viewer regression tests."""

from __future__ import annotations

from pathlib import Path

from PIL import Image
from streamlit.testing.v1 import AppTest

from core.privacy_manager import cleanup_session_temp_dir
from core.workflow_manager import build_sample_sale_deed_pdf, run_verification_session
from database.models import BoundingBox
from ocr.bounding_boxes import SEMANTIC_HIGHLIGHT_COLORS, render_annotated_page
from reporting.annotation_manager import get_semantic_page_annotations, resolve_field_highlights

APP_PATH = str(Path(__file__).resolve().parent.parent / "app.py")


def test_semantic_4color_multi_highlights_and_coordinate_honesty() -> None:
    sid = "test_ui_sync_highlights"
    pdf_bytes = build_sample_sale_deed_pdf()
    session_res, _w, errs = run_verification_session(
        session_id=sid,
        owner_username="demo_user",
        uploaded_items=[("sample_sale_deed.pdf", pdf_bytes, "Sale Deed")],
        documents_related=None,
    )
    try:
        assert errs == []
        doc = session_res.documents[0]
        assert set(SEMANTIC_HIGHLIGHT_COLORS.keys()) == {"selected", "discrepancy", "uncertain", "context"}

        semantic = get_semantic_page_annotations(doc, 1)
        assert set(semantic.keys()) == {"selected", "discrepancy", "uncertain", "context"}
        assert len(semantic["context"]) >= 1

        # Exact survey number resolution navigates to correct page and locates boxes
        sy = doc.survey_numbers[0]
        pg_num, boxes, status = resolve_field_highlights(doc, survey_id=sy.survey_id, target_text=sy.normalized_number)
        assert pg_num == sy.page_number
        assert status == "exact"
        assert len(boxes) >= 1

        # Unrelated/non-existent text never highlights an approximate unrelated passage
        pg_miss, miss_boxes, miss_status = resolve_field_highlights(
            doc, page_number=1, target_text="UNRELATED_NONEXISTENT_TOKEN_XYZ_999"
        )
        assert pg_miss == 1
        assert miss_boxes == []
        assert miss_status == "unavailable"

        # Multiple simultaneous green selected boxes render without altering original document bytes
        img_path = Path(doc.pages[0].image_path)
        orig_bytes = img_path.read_bytes()
        multi_boxes = [
            BoundingBox(x=40, y=60, width=120, height=24, page_number=1),
            BoundingBox(x=40, y=100, width=150, height=24, page_number=1),
        ]
        rendered = render_annotated_page(
            img_path,
            semantic_groups=semantic,
            selected_boxes=multi_boxes,
            selected_role="selected",
        )
        assert isinstance(rendered, Image.Image)
        assert img_path.read_bytes() == orig_bytes
    finally:
        cleanup_session_temp_dir(sid)


def test_apptest_tabs_sync_button_and_state_preservation() -> None:
    at = AppTest.from_file(APP_PATH, default_timeout=20).run()
    assert not at.exception
    at.text_input(key="login_username").set_value("demo_user")
    at.text_input(key="login_password").set_value("User@PropertyMate1")
    at.form_submit_button[0].click().run()
    assert not at.exception

    # Run sample deed -> opens Document analysis with 6 reorganised browser tabs
    at.button(key="dash_sample_btn").click().run()
    assert not at.exception
    assert any("Document analysis" in t.value for t in at.title)
    assert len(at.tabs) == 6

    # Clicking Locate on a survey number on page 2 navigates viewer to page 2 and highlights without rerunning OCR
    locate_survey_btns = [b for b in at.button if (b.key or "").startswith("loc_sy_")]
    assert locate_survey_btns, "Expected survey Locate button in Property Details tab"
    docs_before = at.session_state["pm_verification_session"].documents
    locate_survey_btns[0].click().run()
    assert not at.exception
    assert at.session_state["pm_verification_session"].documents is docs_before
    focus = at.session_state["pm_highlight_focus"]
    assert focus["page_number"] >= 1
    assert focus["role"] == "selected"
    assert at.session_state["pm_active_page_num"] == focus["page_number"]

    # Clearing highlight keeps the current page open cleanly
    clr_btns = [b for b in at.button if (b.key or "").startswith("doc_viewer_clr_")]
    if clr_btns:
        clr_btns[0].click().run()
        assert not at.exception
        assert "pm_highlight_focus" not in at.session_state

    # Page Next preserves document session cleanly
    next_btn = [b for b in at.button if b.key == "doc_viewer_next"]
    if next_btn and not next_btn[0].disabled:
        next_btn[0].click().run()
        assert not at.exception
        assert at.session_state["pm_active_page_num"] >= 2

    # Switch to Complete Reports and confirm side-by-side sync viewer works cleanly
    at.switch_page("app_pages/analysis_report.py").run()
    assert not at.exception
    assert any("Complete Reports" in t.value for t in at.title)
    sync_cb = [c for c in at.checkbox if c.key == "rep_show_sync_doc"]
    assert sync_cb
    sync_cb[0].check().run()
    assert not at.exception


def test_contextual_nlp_learning_tooltips_honest_and_accessible() -> None:
    from utils.ui_helpers import NLP_LEARNING_CATALOG, nlp_tooltip_plain_text, render_nlp_tooltip_html

    assert len(NLP_LEARNING_CATALOG) >= 12
    for key, entry in NLP_LEARNING_CATALOG.items():
        assert entry["concept"].strip(), f"Missing concept for {key}"
        assert entry["how_it_works"].strip(), f"Missing how_it_works for {key}"
        assert entry["helps_you"].strip(), f"Missing helps_you for {key}"
        combined = " ".join(entry.values()).lower()
        assert "guarantee" not in combined or "not a legal title guarantee" in combined
        assert "fraud" not in combined

        plain = nlp_tooltip_plain_text(key)
        assert "NLP Concept Used:" in plain
        assert "How It Works:" in plain
        assert "How This Helps You:" in plain

        html_out = render_nlp_tooltip_html(key, heading_html="<span>Test</span>")
        assert 'class="pm-tip-wrap"' in html_out or "class='pm-tip-wrap'" in html_out
        assert "tabindex='0'" in html_out
        assert "1. NLP Concept Used" in html_out
        assert "2. How It Works" in html_out
        assert "3. How This Helps You" in html_out

    # Rule-based modules must never be misrepresented as deep neural transformers
    assert "rule-based" in NLP_LEARNING_CATALOG["owner_extraction"]["concept"].lower()
    assert "regex" in NLP_LEARNING_CATALOG["survey_extraction"]["concept"].lower()

    css_txt = (Path(__file__).resolve().parent.parent / "styles" / "main.css").read_text(encoding="utf-8")
    assert ".pm-tip-wrap:hover .pm-tip-popover" in css_txt
    assert ".pm-tip-wrap:focus .pm-tip-popover" in css_txt
    assert "flex-direction: column" in css_txt
    assert "@media (max-width: 720px)" in css_txt


def test_optimized_analysis_sections_deduplicated_and_table_driven() -> None:
    from reporting.dossier_builder import build_10_section_investigation_report
    from reporting.intelligence_report_engine import export_report_html
    from reporting.report_generator import generate_pdf_report

    sid = "test_opt_sections"
    pdf_bytes = build_sample_sale_deed_pdf()
    session_res, _w, errs = run_verification_session(
        session_id=sid,
        owner_username="demo_user",
        uploaded_items=[("sample_sale_deed.pdf", pdf_bytes, "Sale Deed")],
        documents_related=None,
    )
    try:
        assert errs == []
        dossier = build_10_section_investigation_report(session_res)
        # Always 7 clean sections with Section 7 as strongest Master Legal Intelligence Verdict
        assert len(dossier["sections_15"]) == 15
        assert len(dossier["sections_10"]) == 10
        opt = dossier["sections_optimized"]
        assert len(opt) == 7
        assert [s["section_number"] for s in opt] == [1, 2, 3, 4, 5, 6, 7]

        titles = [s["title"] for s in opt]
        assert len(titles) == len(set(titles))
        assert titles[0] == "Cross-Document Comparisons & Consistency"
        assert titles[6] == "Master Legal Intelligence, Risk Matrix & Decision Verdict"
        assert opt[6]["is_master_section"] is True
        assert len(opt[6]["tables"]) == 2
        assert "Missing Information & Verification Checklist" not in titles

        # Top verdict hero box & clumsy login privacy checkbox must be removed
        root = Path(__file__).resolve().parent.parent
        rep_src = (root / "app_pages" / "analysis_report.py").read_text(encoding="utf-8")
        app_src = (root / "app.py").read_text(encoding="utf-8")
        assert "pm-report-hero" not in rep_src
        assert "login_privacy_ack" not in app_src
        assert "render_privacy_shield_banner_html" not in app_src

        # Enriched HTML and PDF exports include Section 7 Master Dossier front-and-center
        import pymupdf
        html_out = export_report_html(dossier).decode("utf-8")
        assert "7-SECTION MASTER INTELLIGENCE REPORT" in html_out
        assert "Master Legal Intelligence, Risk Matrix &amp; Decision Verdict" in html_out
        pdf_out = generate_pdf_report(session_res, dossier=dossier)
        assert pdf_out[:4] == b"%PDF" and len(pdf_out) > 8000
        pdf_doc = pymupdf.open(stream=pdf_out, filetype="pdf")
        try:
            page1_txt = " ".join(pdf_doc[0].get_text().split())
            all_pdf_txt = " ".join(" ".join(pg.get_text() for pg in pdf_doc).split())
        finally:
            pdf_doc.close()
        assert "7-Section Master Intelligence Report" in page1_txt
        assert "Section 7 Master Decision Headline" in page1_txt
        assert "Section 7: Master Legal Intelligence" in all_pdf_txt
        assert all_pdf_txt.index("7-Section Master Intelligence &") < all_pdf_txt.index("Complete 15-Section Reference Appendix")

        # Direct call without passing dossier must also include 7-Section Master Intelligence
        pdf_auto = generate_pdf_report(session_res)
        pdf_auto_doc = pymupdf.open(stream=pdf_auto, filetype="pdf")
        try:
            assert "7-Section Master Intelligence Report" in " ".join(pdf_auto_doc[0].get_text().split())
        finally:
            pdf_auto_doc.close()

        sec_cons = opt[0]
        for tb in sec_cons["tables"]:
            for row in tb["rows"]:
                st_val = row.get("Status") or row.get("Readability")
                assert st_val in {"Match", "Verified Match", "Discrepancy", "Review Required"}
    finally:
        cleanup_session_temp_dir(sid)


def test_multi_doc_switching_and_kannada_english_name_translation() -> None:
    from nlp.translator import translate_table_rows, translate_text
    from tests.fixtures.property_cases.case_builder import build_lakeview_enclave_bundle

    # 1. Kannada name -> English & Hindi must NEVER stay stuck in Kannada script
    kn_sample = "ಶ್ರೀ ಮಂಜುನಾಥ್ ಕೆ. ಎಸ್. ಬಿನ್ ರಾಮಚಂದ್ರಪ್ಪ, ಸರ್ವೆ ನಂ. 125/4, ಬೆಂಗಳೂರು"
    en_prot, _ = translate_text(
        kn_sample,
        "English",
        protect_identifiers=True,
        protected_values=["ಮಂಜುನಾಥ್ ಕೆ. ಎಸ್.", "ರಾಮಚಂದ್ರಪ್ಪ"],
        use_neural_translation=False,
    )
    assert "Manjunath" in en_prot and "Ramachandrappa" in en_prot
    assert not any("\u0C80" <= ch <= "\u0CFF" for ch in en_prot)

    hi_out, _ = translate_text(
        kn_sample,
        "हिन्दी (Hindi)",
        protect_identifiers=False,
        translate_numerals=True,
        transliterate_remaining_latin=True,
        use_neural_translation=False,
    )
    assert not any("\u0C80" <= ch <= "\u0CFF" for ch in hi_out)
    assert "S/o" not in hi_out and "೧" not in hi_out

    tbl_en = translate_table_rows(
        [{"Owner": "ಶ್ರೀ ರಾಮಚಂದ್ರಪ್ಪ", "Survey": "125/4"}],
        "English",
        use_neural=False,
    )
    assert tbl_en[0]["Owner"] == "Sri Ramachandrappa"

    # 2. Switching between 3 uploaded documents in Document Analysis updates metrics & viewer together
    sid = "test_multi_doc_switch"
    bundle = build_lakeview_enclave_bundle()[:3]
    session_res, _, errs = run_verification_session(
        session_id=sid,
        owner_username="demo_user",
        uploaded_items=bundle,
        documents_related=True,
    )
    try:
        assert not errs and len(session_res.documents) == 3
        at = AppTest.from_file(APP_PATH, default_timeout=25).run()
        assert not at.exception
        at.text_input(key="login_username").set_value("demo_user")
        at.text_input(key="login_password").set_value("User@PropertyMate1")
        at.form_submit_button[0].click().run()
        at.session_state["pm_verification_session"] = session_res
        at.switch_page("app_pages/document_analysis.py").run()
        assert not at.exception
        assert at.session_state["pm_active_doc_index"] == 0
        assert any(m.label == "Document type" and m.value == session_res.documents[0].selected_category for m in at.metric)

        # Switch to Document 2 using Top Document Switcher
        top_sel = [s for s in at.selectbox if s.key == "da_top_doc_sel"]
        assert top_sel
        top_sel[0].set_value(1).run()
        assert not at.exception
        assert at.session_state["pm_active_doc_index"] == 1
        assert any(m.label == "Document type" and m.value == session_res.documents[1].selected_category for m in at.metric)

        # Switch to Document 3 using Viewer Selectbox
        vw_sel = [s for s in at.selectbox if s.key == "doc_viewer_doc_sel"]
        assert vw_sel
        vw_sel[0].set_value(2).run()
        assert not at.exception
        assert at.session_state["pm_active_doc_index"] == 2
        assert any(m.label == "Document type" and m.value == session_res.documents[2].selected_category for m in at.metric)
    finally:
        cleanup_session_temp_dir(sid)



