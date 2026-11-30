"""3. Enterprise Document Vault — Filterable records, integrity SHA-256, preview, export & secure purge."""

from __future__ import annotations

import json
import pandas as pd
import streamlit as st

from core.privacy_manager import cleanup_session_temp_dir
from utils.ui_helpers import ensure_active_workspace, get_workspace_repository

user = st.session_state.pm_user
ws_id, ws_name = ensure_active_workspace(user)
ws_repo = get_workspace_repository()

st.title("Document Manager", icon=":material/folder:")
st.caption(f"Enterprise Document Vault · Active workspace: **{ws_name}** (`{ws_id}`) · Access limited to owner/team roles.")

session_res = st.session_state.get("pm_verification_session")
if session_res and session_res.documents:
    st.subheader("Active session vault (memory-isolated)")

    f1, f2 = st.columns([1.6, 1.0])
    search_q = f1.text_input("Search filename, category, or survey", placeholder="Type filename or 118/2A...", key="vault_search")
    cats_avail = sorted({d.selected_category for d in session_res.documents})
    cat_filter = f2.multiselect("Filter categories", options=cats_avail, default=cats_avail, key="vault_cat_filter")

    filtered_docs = [
        (idx, d)
        for idx, d in enumerate(session_res.documents)
        if d.selected_category in cat_filter
        and (
            not search_q.strip()
            or search_q.lower() in d.filename.lower()
            or search_q.lower() in d.selected_category.lower()
            or any(search_q.lower() in s.normalized_number.lower() for s in d.survey_numbers)
        )
    ]

    rows = []
    for idx, d in filtered_docs:
        sha_short = d.integrity.sha256_hex[:14] + "..." if d.integrity else "Not computed"
        rows.append(
            {
                "#": idx + 1,
                "Filename": d.filename,
                "Selected Category": d.selected_category,
                "Detected Category": d.detected_category,
                "Match": "Verified" if d.category_match else "Mismatch",
                "Language": d.primary_language,
                "Pages": d.page_count,
                "Survey Nos.": ", ".join(s.normalized_number for s in d.survey_numbers[:5]) or "-",
                "SHA-256": sha_short,
                "Flags": len(d.findings),
                "Status": "Analysed",
            }
        )
    st.dataframe(pd.DataFrame(rows), hide_index=True, alt="Enterprise Document Vault active records")

    if filtered_docs:
        sel_idx = st.selectbox(
            "Preview document metadata & page summary",
            options=[idx for idx, _ in filtered_docs],
            format_func=lambda i: session_res.documents[i].filename,
            key="vault_preview_doc",
        )
        pdoc = session_res.documents[sel_idx]
        with st.expander(f"Inspect {pdoc.filename} ({pdoc.page_count} page(s))", on_change="rerun"):
            if pdoc.integrity:
                st.caption(
                    f"SHA-256: `{pdoc.integrity.sha256_hex}` · Signature Check: `{pdoc.integrity.signature_validation_status}`"
                )
            if pdoc.pages:
                st.text((pdoc.pages[0].raw_text or "")[:900])
            meta_export = {
                "filename": pdoc.filename,
                "category": pdoc.selected_category,
                "language": pdoc.primary_language,
                "pages": pdoc.page_count,
                "surveys": [s.normalized_number for s in pdoc.survey_numbers],
                "sha256": pdoc.integrity.sha256_hex if pdoc.integrity else None,
            }
            st.download_button(
                "Download extracted metadata (JSON)",
                data=json.dumps(meta_export, indent=2, ensure_ascii=False),
                file_name=f"{pdoc.filename}_metadata.json",
                mime="application/json",
                icon=":material/download:",
                key=f"vault_dl_{pdoc.doc_id}",
            )

    c1, c2, c3 = st.columns(3)
    if c1.button("Upload more documents", type="primary", icon=":material/upload_file:", width="stretch"):
        st.switch_page("app_pages/home.py")
    if c2.button("Inspect in 3-col Legal AI", icon=":material/document_scanner:", width="stretch"):
        st.switch_page("app_pages/document_analysis.py")
    if c3.button("Purge active session files", icon=":material/delete:", width="stretch"):
        cleanup_session_temp_dir(st.session_state.pm_session_id)
        st.session_state.pm_verification_session = None
        ws_repo.log_audit(user.username, user.role.value, "SESSION_DOCS_PURGED", ws_id)
        st.rerun()
else:
    st.info("No documents loaded in the active session vault yet.")
    if st.button("Go to Upload Documents", type="primary", icon=":material/upload_file:"):
        st.switch_page("app_pages/home.py")

st.subheader("Workspace document index (metadata only)")
idx_rows = ws_repo.list_workspace_doc_index(ws_id, user.username)
if idx_rows:
    st.dataframe(pd.DataFrame(idx_rows), hide_index=True, alt="Indexed metadata of documents processed in this workspace")
else:
    st.caption("No metadata history recorded yet for this workspace.")
