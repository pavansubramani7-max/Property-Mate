"""4. Auto-Ingest Property Document Vault — Drop files to immediately extract, map 3D graph & generate report."""

from __future__ import annotations

from typing import List, Tuple

import pandas as pd
import streamlit as st

from core.document_manager import get_all_category_names, get_categories_by_group
from core.workflow_manager import build_sample_sale_deed_pdf, run_verification_session
from nlp.translator import SUPPORTED_LANGUAGES
from ocr.ocr_engine import get_ocr_status
from reporting.dossier_builder import build_25_section_investigation_dossier
from utils.chatbot_ui import render_property_mate_chatbot
from utils.ui_helpers import (
    ensure_active_workspace,
    get_user_repository,
    get_workspace_repository,
)

user = st.session_state.pm_user
ws_id, ws_name = ensure_active_workspace(user)
repo = get_user_repository()
ws_repo = get_workspace_repository()
all_categories = get_all_category_names(repo)
grouped_categories = get_categories_by_group(repo)

st.html(
    f"""
    <div class="pm-hero-card">
      <div class="pm-tagline">PROPERTY-MATE AUTOMATIC INTELLIGENCE VAULT</div>
      <div class="pm-hero-badge">Auto-Pipeline Enabled · Drop Files -> Instant 3D Knowledge Graph & 21-Section Report · Workspace: {ws_name}</div>
    </div>
    """
)

col_hero, col_lang = st.columns([2.1, 1.0], vertical_alignment="center")
with col_hero:
    st.title("Understand Your Property Documents", icon=":material/upload_file:")
    st.caption(
        "Upload PDFs, scanned deeds, DOCX, or images — Property-Mate automatically extracts facts, underlines main events in color, builds the 3D Knowledge Graph, and prepares your Complete Report."
    )
with col_lang:
    lang_choice = st.selectbox(
        "Explanation language",
        SUPPORTED_LANGUAGES,
        index=SUPPORTED_LANGUAGES.index(st.session_state.get("pm_preferred_language", "English"))
        if st.session_state.get("pm_preferred_language", "English") in SUPPORTED_LANGUAGES
        else 0,
        key="home_lang_picker",
    )
    st.session_state.pm_preferred_language = lang_choice

AUTO_CATEGORY = "Auto-detect automatically (AI classifier)"
category_options = [AUTO_CATEGORY, *all_categories]


def _store_session_and_audit(session_res) -> None:
    session_res.workspace_id = ws_id
    session_res.workspace_name = ws_name
    st.session_state.pm_verification_session = session_res
    st.session_state.pm_active_doc_index = 0
    st.session_state.pm_active_page_num = 1
    st.session_state.pm_investigation_dossier = build_25_section_investigation_dossier(
        session_res, lawyer_reviews=ws_repo.list_lawyer_reviews(ws_id)
    )
    for d in session_res.documents:
        ws_repo.record_document_index(
            workspace_id=ws_id,
            owner_username=user.username,
            filename=d.filename,
            category=d.selected_category,
            detected_language=d.primary_language,
            page_count=d.page_count,
        )
    ws_repo.log_audit(
        user.username,
        user.role.value,
        "DOCUMENTS_ANALYSED",
        ws_id,
        f"count={len(session_res.documents)}",
    )


def _execute_pipeline(items: List[Tuple[str, bytes, str]], docs_related: bool | None) -> bool:
    low_conf = float(repo.get_setting("ocr_low_confidence_threshold", "70") or 70)
    with st.status("Auto-generating 3D Property Intelligence & 21-Section Report...", expanded=True) as stage_box:
        st.write("Stages 1-3: Validating uploads, SHA-256 digests & multilingual OCR/text...")
        session_res, warns, errs = run_verification_session(
            session_id=st.session_state.pm_session_id,
            owner_username=user.username,
            uploaded_items=items,
            documents_related=docs_related,
            preferred_language=st.session_state.pm_preferred_language,
            low_conf_threshold=low_conf,
        )
        if errs:
            stage_box.update(label="Pipeline reported validation issues.", state="error")
            for err in errs:
                st.error(err, icon=":material/error:")
            return False
        if session_res is not None:
            st.write("Stages 4-8: Annotating main events, building 3D Graph & compiling 21-section Intelligence Report...")
            _store_session_and_audit(session_res)
            stage_box.update(label="Completed! Redirecting to Document Intelligence & 3D Workspace...", state="complete")
            for w in warns:
                st.warning(w, icon=":material/warning:")
            return True
    return False


with st.container(border=True):
    uploaded_files = st.file_uploader(
        "Drop property files here — extraction, 3D graph & complete report generate automatically (PDF, JPG, PNG, TIFF, DOCX)",
        type=["pdf", "jpg", "jpeg", "png", "tif", "tiff", "docx"],
        accept_multiple_files=True,
        key="home_file_uploader",
    )

    with st.expander("Optional: Manual category / multi-document relationship overrides", expanded=False):
        selected_category = st.selectbox(
            "Default category override",
            options=category_options,
            index=0,
            key="home_doc_category",
        )
        documents_related: bool = True
        if uploaded_files and len(uploaded_files) > 1:
            rel_choice = st.segmented_control(
                "Do these files belong to the same property?",
                ["Yes, related property", "No, separate unrelated properties"],
                default="Yes, related property",
                key="home_multi_doc_relation",
            )
            documents_related = rel_choice == "Yes, related property"
        re_run_clicked = st.button(
            "Re-run with manual category overrides",
            icon=":material/refresh:",
            disabled=not uploaded_files,
            key="home_analyze_btn",
        )

    # Automatic zero-click ingestion & report generation immediately upon file upload!
    if uploaded_files:
        upload_sig = tuple((uf.name, len(uf.getvalue())) for uf in uploaded_files)
        if upload_sig != st.session_state.get("_last_auto_upload_sig") or re_run_clicked:
            items: List[Tuple[str, bytes, str]] = [
                (uf.name, uf.getvalue(), selected_category) for uf in uploaded_files
            ]
            docs_rel = documents_related if len(items) > 1 else None
            st.session_state["_last_auto_upload_sig"] = upload_sig
            if _execute_pipeline(items, docs_rel):
                st.switch_page("app_pages/analysis_report.py")

        # Summary if user returns to vault after auto-processing
        preview_rows = [
            {
                "Filename": uf.name,
                "Format": uf.name.rsplit(".", 1)[-1].upper() if "." in uf.name else "FILE",
                "Size (KB)": round(len(uf.getvalue()) / 1024.0, 1),
                "Status": "Auto-Processed",
            }
            for uf in uploaded_files
        ]
        st.dataframe(pd.DataFrame(preview_rows), hide_index=True, width="stretch", alt="Uploaded files summary")

    if st.button("Try Built-In Sample Sale Deed (Auto-Analyse)", icon=":material/play_arrow:", key="home_sample_btn"):
        sample_pdf = build_sample_sale_deed_pdf()
        st.session_state["_last_auto_upload_sig"] = ("sample_sale_deed.pdf", len(sample_pdf))
        if _execute_pipeline([("sample_sale_deed.pdf", sample_pdf, "Sale Deed")], None):
            st.switch_page("app_pages/document_analysis.py")

ocr_status = get_ocr_status()
if not ocr_status["tesseract_available"]:
    st.caption(
        "Note: Digital PDFs & DOCX are extracted natively across all scripts. Install local Tesseract OCR (`eng`, `kan`, `hin`, `tam`, `tel`, `mal`) for raster scan images."
    )

render_property_mate_chatbot(
    st.session_state.get("pm_verification_session"),
    preferred_lang=st.session_state.get("pm_preferred_language", "English"),
    key_prefix="upload_chat",
)
