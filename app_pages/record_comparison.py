"""7. Evidence Intelligence & Record Comparison — Relationship graph + cross-document matrix."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from components.graph_3d import build_evidence_networkx_graph, build_plotly_evidence_figure
from utils.ui_helpers import status_badge_markdown, translate_for_ui
from validation.document_relevance import compare_related_documents

session_res = st.session_state.get("pm_verification_session")
preferred_lang = st.session_state.get("pm_preferred_language", "English")
st.title(translate_for_ui("Record Comparison", preferred_lang), icon=":material/compare_arrows:")
st.caption("Evidence Intelligence · Cross-document entity resolution, NetworkX relationship visualization & discrepancy traceability.")

if not session_res or not session_res.documents:
    st.info("Upload two or more property documents (e.g. Sale Deed + EC + Khata) to compare records.")
    if st.button("Go to Upload Documents", type="primary", icon=":material/upload_file:"):
        st.switch_page("app_pages/home.py")
    st.stop()

with st.expander("Interactive Evidence Relationship Graph (NetworkX + Plotly)", expanded=True):
    mode_rc = st.segmented_control(
        "Evidence Graph Projection",
        ["3D Interactive", "2D Network"],
        default="2D Network",
        key="rc_graph_mode",
    )
    G_rc = build_evidence_networkx_graph(session_res, risk_index=session_res.risk_index)
    fig_rc, _ = build_plotly_evidence_figure(G_rc, is_3d=(mode_rc == "3D Interactive"))
    st.plotly_chart(fig_rc, width="stretch", alt=f"{mode_rc} graph of linked entities and evidence relationships")

if len(session_res.documents) < 2:
    st.warning(
        "Only 1 document is currently loaded. Upload at least 2 documents in the same session to run cross-document comparison.",
        icon=":material/info:",
    )
    if st.button("Upload additional documents", type="primary", icon=":material/upload_file:"):
        st.switch_page("app_pages/home.py")
    st.stop()

if session_res.documents_related is False:
    st.warning(
        session_res.relationship_warning or "Documents were marked as unrelated.",
        title="Unrelated documents mode",
        icon=":material/warning:",
    )

findings = compare_related_documents(session_res.documents)
for cf in findings:
    with st.container(border=True):
        st.markdown(f"{status_badge_markdown(cf.status)} **{translate_for_ui(cf.identifier_type, preferred_lang)}**")
        st.markdown(translate_for_ui(cf.summary, preferred_lang))
        comp_rows = [
            {
                translate_for_ui("Document", preferred_lang): fname,
                translate_for_ui("Extracted values", preferred_lang): translate_for_ui(
                    ", ".join(vals) if vals else "(Not detected)",
                    preferred_lang,
                ),
            }
            for fname, vals in cf.values_by_document.items()
        ]
        st.dataframe(
            pd.DataFrame(comp_rows),
            hide_index=True,
            alt=f"Cross-document values for {cf.identifier_type}",
        )
