"""1. Upload & Investigate Dashboard — Calm, Direct Upload -> Auto-Analysis -> 27-Section Dossier."""

from __future__ import annotations

import hashlib

import pandas as pd
import streamlit as st

from core.workflow_manager import (
    build_ideal_property_bundle,
    build_non_ideal_property_bundle,
    build_sample_sale_deed_pdf,
    run_verification_session,
)
from reporting.dossier_builder import build_25_section_investigation_dossier
from utils.chatbot_ui import render_property_mate_chatbot
from utils.ui_helpers import (
    ensure_active_workspace,
    get_user_repository,
    get_workspace_repository,
)

user = st.session_state.pm_user
ws_id, ws_name = ensure_active_workspace(user)
ws_repo = get_workspace_repository()
user_repo = get_user_repository()
preferred_lang = st.session_state.get("pm_preferred_language", "English")

st.title("Dashboard — Upload & Investigate Property Records", icon=":material/upload_file:")
st.caption(
    "Upload Sale Deeds, Mother Deeds, Khata Extracts, Encumbrance Certificates, Tax Receipts, or Scans. "
    "Property-Mate runs NLP + ML analysis across 7 consolidated sections, computes your Property Buy-Feasibility Score, "
    "extracts coordinates, checks Lake & Sewage Drain buffers, and renders an interactive property map."
)

session_res = st.session_state.get("pm_verification_session")
reports_hist = ws_repo.list_report_versions(ws_id)
doc_history = ws_repo.list_workspace_doc_index(ws_id, user.username)

with st.container(border=True):
    uploaded_files = st.file_uploader(
        "Drop property documents here (PDF, DOCX, JPG, PNG, TIFF)",
        type=["pdf", "jpg", "jpeg", "png", "tif", "tiff", "docx"],
        accept_multiple_files=True,
        key="dash_auto_uploader",
    )

    if uploaded_files:
        seen_hashes: dict[str, str] = {}
        preview_rows = []
        dup_notes = []
        for uf in uploaded_files:
            raw_b = uf.getvalue()
            sha = hashlib.sha256(raw_b).hexdigest()[:14]
            if sha in seen_hashes:
                dup_notes.append(f"`{uf.name}` matches content of `{seen_hashes[sha]}`.")
            else:
                seen_hashes[sha] = uf.name
            preview_rows.append(
                {
                    "Document": uf.name,
                    "Type": uf.name.rsplit(".", 1)[-1].upper() if "." in uf.name else "FILE",
                    "Size (KB)": round(len(raw_b) / 1024.0, 1),
                    "SHA-256": f"{sha}...",
                }
            )
        st.dataframe(pd.DataFrame(preview_rows), hide_index=True, width="stretch", alt="Queued property documents")
        if dup_notes:
            st.warning("Duplicate content notice: " + " ".join(dup_notes), icon=":material/content_copy:")

    with st.container(horizontal=True):
        gen_clicked = st.button(
            "Generate Intelligence Report",
            type="primary",
            icon=":material/analytics:",
            disabled=not uploaded_files,
            key="dash_generate_btn",
        )
        ideal_clicked = st.button(
            "Run Ideal Property Bundle",
            icon=":material/verified:",
            key="dash_ideal_btn",
            help="3-document approved Indiranagar A-Khata residential parcel (Zero Lake/Drain risk)",
        )
        non_ideal_clicked = st.button(
            "Run Non-Ideal Risk Bundle",
            icon=":material/warning:",
            key="dash_non_ideal_btn",
            help="3-document Bellandur/Yamalur parcel inside Lake + Sewage Drain buffers, B-Khata, Mortgage & Civil Suit",
        )
        sample_clicked = st.button(
            "Try Sample Sale Deed",
            icon=":material/play_arrow:",
            key="dash_sample_btn",
        )
        open_existing_clicked = False
        if session_res and session_res.documents:
            open_existing_clicked = st.button(
                "Open Active 7-Section Report",
                icon=":material/picture_as_pdf:",
                key="dash_report_btn",
            )

    upload_sig = tuple((uf.name, len(uf.getvalue())) for uf in uploaded_files) if uploaded_files else None
    should_run = bool(
        uploaded_files
        and (gen_clicked or upload_sig != st.session_state.get("_last_auto_upload_sig"))
    )

    if should_run and uploaded_files:
        low_conf = float(user_repo.get_setting("ocr_low_confidence_threshold", "70") or 70)
        items = [(uf.name, uf.getvalue(), "Auto-detect automatically (AI classifier)") for uf in uploaded_files]
        with st.status("Running 10-Stage Property Investigation Pipeline...", expanded=True) as st_box:
            st.write("1. Document ingestion & SHA-256 validation...")
            st.write("2–4. OCR, classification & multilingual entity extraction...")
            res, warns, errs = run_verification_session(
                session_id=st.session_state.pm_session_id,
                owner_username=user.username,
                uploaded_items=items,
                documents_related=True if len(items) > 1 else None,
                preferred_language=preferred_lang,
                low_conf_threshold=low_conf,
            )
            if errs:
                st_box.update(label="Investigation stopped on validation errors.", state="error")
                for err in errs:
                    st.error(err, icon=":material/error:")
            elif res is not None:
                st.write("5–8. Ownership chronology, cross-document comparison & 12-category risk scoring...")
                res.workspace_id = ws_id
                res.workspace_name = ws_name
                st.session_state.pm_verification_session = res
                st.session_state.pm_active_doc_index = 0
                st.session_state.pm_active_page_num = 1
                st.write("9–10. Compiling complete 27-Section Property Intelligence Dossier...")
                st.session_state.pm_investigation_dossier = build_25_section_investigation_dossier(
                    res, lawyer_reviews=ws_repo.list_lawyer_reviews(ws_id)
                )
                st.session_state["_last_auto_upload_sig"] = upload_sig
                for d in res.documents:
                    ws_repo.record_document_index(ws_id, user.username, d.filename, d.selected_category, d.primary_language, d.page_count)
                ws_repo.log_audit(user.username, user.role.value, "DOCUMENTS_ANALYSED", ws_id, f"count={len(res.documents)}")
                st_box.update(label="27-Section Property Intelligence Report Ready!", state="complete")
                for w in warns:
                    st.warning(w, icon=":material/warning:")
                st.switch_page("app_pages/analysis_report.py")

    if ideal_clicked or non_ideal_clicked:
        bundle_items = build_ideal_property_bundle() if ideal_clicked else build_non_ideal_property_bundle()
        bundle_tag = "ideal_bundle" if ideal_clicked else "non_ideal_bundle"
        low_conf = float(user_repo.get_setting("ocr_low_confidence_threshold", "70") or 70)
        res, _, errs = run_verification_session(
            session_id=st.session_state.pm_session_id,
            owner_username=user.username,
            uploaded_items=bundle_items,
            documents_related=True,
            preferred_language=preferred_lang,
            low_conf_threshold=low_conf,
        )
        if res and not errs:
            res.workspace_id = ws_id
            res.workspace_name = ws_name
            st.session_state.pm_verification_session = res
            st.session_state.pm_active_doc_index = 0
            st.session_state.pm_active_page_num = 1
            st.session_state.pm_investigation_dossier = build_25_section_investigation_dossier(
                res, lawyer_reviews=ws_repo.list_lawyer_reviews(ws_id)
            )
            for d in res.documents:
                ws_repo.record_document_index(ws_id, user.username, d.filename, d.selected_category, d.primary_language, d.page_count)
            ws_repo.log_audit(user.username, user.role.value, "SAMPLE_BUNDLE_ANALYSED", ws_id, details=bundle_tag)
            st.switch_page("app_pages/analysis_report.py")

    if sample_clicked:
        sample_pdf = build_sample_sale_deed_pdf()
        low_conf = float(user_repo.get_setting("ocr_low_confidence_threshold", "70") or 70)
        res, _, _ = run_verification_session(
            session_id=st.session_state.pm_session_id,
            owner_username=user.username,
            uploaded_items=[("sample_sale_deed.pdf", sample_pdf, "Sale Deed")],
            documents_related=None,
            preferred_language=preferred_lang,
            low_conf_threshold=low_conf,
        )
        if res:
            res.workspace_id = ws_id
            res.workspace_name = ws_name
            st.session_state.pm_verification_session = res
            st.session_state.pm_active_doc_index = 0
            st.session_state.pm_active_page_num = 1
            st.session_state.pm_investigation_dossier = build_25_section_investigation_dossier(
                res, lawyer_reviews=ws_repo.list_lawyer_reviews(ws_id)
            )
            ws_repo.record_document_index(ws_id, user.username, "sample_sale_deed.pdf", "Sale Deed", res.documents[0].primary_language, res.documents[0].page_count)
            ws_repo.log_audit(user.username, user.role.value, "SAMPLE_ANALYSED", ws_id, details="demo_sample=True")
            st.switch_page("app_pages/document_analysis.py")

    if open_existing_clicked:
        st.switch_page("app_pages/analysis_report.py")

st.space("small")

# Calm Tabbed Utilities below Upload Zone (zero crowded side-by-side forms)
tab_ai, tab_hist = st.tabs(["Property-Mate AI Q&A", "Recent Investigations"])
with tab_ai:
    render_property_mate_chatbot(
        session_res,
        preferred_lang=preferred_lang,
        key_prefix="dash_ai",
        max_visible_messages=4,
    )

with tab_hist:
    if doc_history or reports_hist:
        hist_rows = [
            {
                "Document": item["filename"],
                "Category": item["category"],
                "Language": item["detected_language"],
                "Pages": item["page_count"],
            }
            for item in doc_history[:8]
        ]
        if hist_rows:
            st.dataframe(pd.DataFrame(hist_rows), hide_index=True, width="stretch", alt="Recent investigation documents")
        if reports_hist:
            st.caption(f"Saved report exports: `{len(reports_hist)}` · Latest: v{reports_hist[0]['version_number']} ({reports_hist[0]['language']})")
    else:
        st.caption("No past investigations recorded yet. Upload documents above to begin.")
