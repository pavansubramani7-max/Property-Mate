"""6. 3D Risk & Property Intelligence — Plotly + NetworkX 3D Evidence Graph, Spatial Model, Risk Analytics & 12 Domain Engines."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from components.charts import (
    build_discrepancy_severity_chart,
    build_document_confidence_chart,
    build_risk_distribution_chart,
)
from components.graph_3d import (
    build_3d_mortgage_graph_figure,
    build_3d_ownership_graph_figure,
    build_evidence_networkx_graph,
    build_plotly_evidence_figure,
)
from components.property_3d import build_3d_property_spatial_figure
from core.knowledge_graph import build_property_knowledge_graph
from reporting.intelligence_report_engine import build_21_section_intelligence_report
from utils.ui_helpers import translate_for_ui
from utils.visual_3d import render_3d_digital_twin_html, render_3d_risk_scene_html
from validation.risk_engine import compute_property_evidence_risk_index

session_res = st.session_state.get("pm_verification_session")
preferred_lang = st.session_state.get("pm_preferred_language", "English")
st.title(translate_for_ui("Property Intelligence", preferred_lang), icon=":material/hub:")
st.caption("3D Risk Intelligence · NetworkX + Plotly Evidence Graph · Spatial Property Layers · Sec. 58 & 12 Domain Engines")

if not session_res or not session_res.documents:
    st.info("Upload and analyse at least one document to generate the 3D Risk Intelligence workspace, Evidence Graph, and Spatial Model.")
    if st.button("Go to Upload Documents", type="primary", icon=":material/upload_file:"):
        st.switch_page("app_pages/home.py")
    st.stop()

kg = session_res.knowledge_graph or build_property_knowledge_graph(
    session_res.documents, workspace_name=session_res.workspace_name
)
risk_index = session_res.risk_index or compute_property_evidence_risk_index(session_res)

metric_grid = st.grid(4, min_column_width=280, gap="small")
metric_grid.metric("Evidence Risk Index", f"{risk_index.overall_score:.0f}/100", delta=risk_index.risk_band, delta_color="inverse", border=True, height="stretch")
metric_grid.metric("Graph entities", str(len(kg.nodes)), border=True, height="stretch")
metric_grid.metric("Evidence links", str(len(kg.edges)), border=True, height="stretch")
metric_grid.metric("Missing & buyer questions", f"{len(kg.missing_recommended_docs)} / {len(kg.buyer_questions)}", border=True, height="stretch")

tabs = st.tabs(
    [
        "Evidence Graph",
        "Risk Analytics",
        "Spatial Model",
        "Domain Engines",
        "Knowledge Graph",
        "Missing Docs",
        "Questions",
    ]
)

with tabs[0]:
    st.caption(
        "Interactive 3D/2D Property Evidence Network powered by NetworkX & Plotly. Central Property node connects "
        "Ownership, Documents, Mortgages, Litigation clauses, Financial values, Survey numbers, Boundaries & Timeline events."
    )
    G = build_evidence_networkx_graph(session_res, risk_index=risk_index)
    all_cats = sorted({str(d.get("category", "Evidence")) for _, d in G.nodes(data=True) if d.get("category") != "Property"})
    all_sevs = ["High", "Moderate", "Low", "Info"]

    graph_controls = st.grid(3, min_column_width=210, gap="small")
    view_mode = graph_controls.segmented_control(
        "View mode", ["2D Planar", "3D Interactive"], default="2D Planar", key="pi_graph_mode"
    )
    graph_domain = graph_controls.segmented_control(
        "Graph domain",
        ["Evidence Network", "Ownership Chain", "Mortgage Lifecycle"],
        default="Evidence Network",
        key="pi_graph_domain",
    )
    show_all_lbl = graph_controls.checkbox("Show all node labels", value=False, key="pi_show_all_lbl")

    with st.expander("Filter Graph Domains & Risk Severity", expanded=False):
        sev_filter = st.pills(
            "Filter by severity",
            all_sevs,
            selection_mode="multi",
            default=all_sevs,
            key="pi_sev_filter",
        )
        cat_filter = st.pills(
            "Filter connected domains",
            all_cats,
            selection_mode="multi",
            default=all_cats,
            key="pi_cat_filter",
        )

    node_choices = [
        f"{d.get('category')} · {d.get('label')} [{nid}]"
        for nid, d in G.nodes(data=True)
        if (not cat_filter or d.get("category") in cat_filter or d.get("category") == "Property")
    ]
    selected_nid = None
    if node_choices:
        picked = st.selectbox("Inspect a graph node", options=node_choices, key="pi_node_inspect")
        selected_nid = picked.rsplit("[", 1)[-1].rstrip("]")

    if graph_domain == "Ownership Chain":
        rep_snapshot = build_21_section_intelligence_report(session_res)
        fig_3d, _ = build_3d_ownership_graph_figure(
            session_res, rep_snapshot, is_3d=(view_mode != "2D Planar")
        )
    elif graph_domain == "Mortgage Lifecycle":
        rep_snapshot = build_21_section_intelligence_report(session_res)
        fig_3d, _ = build_3d_mortgage_graph_figure(
            session_res, rep_snapshot, is_3d=(view_mode != "2D Planar")
        )
    else:
        fig_3d, _ = build_plotly_evidence_figure(
            G,
            is_3d=(view_mode != "2D Planar"),
            allowed_categories=cat_filter or all_cats,
            allowed_severities=sev_filter or all_sevs,
            highlight_node_id=selected_nid,
            show_leaf_labels=show_all_lbl,
        )
    st.plotly_chart(fig_3d, width="stretch", alt=f"{view_mode} property evidence graph grouped by {graph_domain}")

    if selected_nid:
        ndata = G.nodes[selected_nid]
        with st.expander(f"Node evidence · {ndata.get('label')}", expanded=False):
            st.badge(f"{ndata.get('category')} · {ndata.get('severity')}", color="blue")
            st.markdown(f"**Source document:** `{ndata.get('document')}` (page `{ndata.get('page')}`)")
            st.markdown(f"**Extraction method:** `{ndata.get('method')}` · **Confidence:** `{float(ndata.get('confidence', 0.8)):.0%}`")
            st.info(str(ndata.get("detail", "")), icon=":material/fact_check:")

    with st.expander("Alternate HTML5 Canvas 3D Twin Viewer", on_change="rerun"):
        reduced_motion = st.checkbox("Reduced motion / 2D fallback mode", value=False, key="pi_reduced_motion")
        st.iframe(
            render_3d_digital_twin_html(session_res, reduced_motion=reduced_motion),
            height=515,
            alt="Interactive Canvas 3D Property Digital Twin",
        )

with tabs[1]:
    st.warning(risk_index.disclaimer, title="Scope of Property Evidence Risk Index", icon=":material/shield:")
    if risk_index.critical_override_applied:
        st.error(
            f"Critical evidence finding override applied: {risk_index.critical_override_reason}",
            icon=":material/priority_high:",
        )

    r_mode = st.segmented_control(
        "Risk Analytics Projection",
        ["2D Breakdown", "3D Risk Space"],
        default="2D Breakdown",
        key="pi_risk_proj",
    )
    st.plotly_chart(
        build_risk_distribution_chart(risk_index, is_3d=(r_mode == "3D Risk Space")),
        width="stretch",
        alt=f"{r_mode} property evidence risk by category",
    )

    rc1, rc2 = st.columns(2, gap="medium")
    with rc1:
        st.plotly_chart(build_document_confidence_chart(session_res), width="stretch", alt="Document classification and OCR confidence")
    with rc2:
        st.plotly_chart(build_discrepancy_severity_chart(session_res), width="stretch", alt="Mix of evidence findings and review items")

    with st.expander("3D Isometric Risk Towers & Traceable Factors Table", expanded=True):
        st.iframe(render_3d_risk_scene_html(risk_index), height=355, alt="Interactive 3D Property Evidence Risk Towers")
        if risk_index.factors:
            r_df = pd.DataFrame(
                [
                    {
                        "Risk ID": f.risk_id,
                        "Category": f.category,
                        "Severity": f.severity,
                        "Points": f.score_contribution,
                        "Finding": f.finding,
                        "Reference": f.evidence_reference,
                        "Confidence": f"{f.confidence:.0%}",
                        "Status": f.verification_status,
                        "Recommended Action": f.recommended_action,
                    }
                    for f in risk_index.factors
                ]
            )
            st.dataframe(r_df, hide_index=True, alt="Explainable Property Evidence Risk Index breakdown")

with tabs[2]:
    st.info(
        "Conceptual 3D parcel & directional boundary visualization built strictly from extracted survey identifiers, "
        "extents, and four-side schedule clauses. Not a cadastral GIS survey measurement.",
        title="Spatial Model Traceability",
        icon=":material/map:",
    )
    spatial_controls = st.grid(2, min_column_width=280, gap="small")
    selected_layers = spatial_controls.pills(
        "Active 3D Property Layers",
        ["Land Parcel", "Plot Boundaries", "Building Envelope", "Survey Markers"],
        selection_mode="multi",
        default=["Land Parcel", "Plot Boundaries", "Building Envelope", "Survey Markers"],
        key="pi_spatial_layers",
    )
    cam_preset = spatial_controls.selectbox(
        "Camera perspective",
        ["Top-Down Plan", "Isometric 3D", "Street Front"],
        key="pi_spatial_cam",
    )

    st.plotly_chart(
        build_3d_property_spatial_figure(
            session_res,
            layers=selected_layers or ["Land Parcel"],
            camera_preset=cam_preset,
        ),
        width="stretch",
        alt="Conceptual parcel footprint, directional property boundaries, building envelope, and survey markers",
    )

    b_rows = [
        {"Document": d.filename, "Direction / Location": e.entity_type, "Stated Value": e.corrected_value or e.original_value, "Page": e.page_number}
        for d in session_res.documents
        for e in d.entities
        if e.entity_type in {"Village", "Taluk", "District", "Property extent"} or e.entity_type.startswith("Boundary (")
    ]
    if b_rows:
        st.dataframe(pd.DataFrame(b_rows), hide_index=True, alt="Documented survey locations and four-side boundaries")

    with st.expander("Authorised Coordinate Pin Plotter (optional — user-supplied GPS only)"):
        c_lat, c_lon = st.columns(2)
        lat_in = c_lat.number_input("Authorised Latitude (e.g. 13.1007)", value=0.0, format="%.6f", key="spatial_lat")
        lon_in = c_lon.number_input("Authorised Longitude (e.g. 77.5963)", value=0.0, format="%.6f", key="spatial_lon")
        if lat_in != 0.0 and lon_in != 0.0:
            st.map(pd.DataFrame([{"lat": lat_in, "lon": lon_in}]))

with tabs[3]:
    for d in session_res.documents:
        st.subheader(f"{d.filename} ({d.selected_category})")
        ma = d.mortgage_analysis
        if ma:
            with st.container(border=True):
                st.markdown(f"**Section 58 TPA Mortgage Intelligence** (`{ma.model_version}`)")
                if ma.is_mortgage_related:
                    st.markdown(f"- **Sec. 58 Categories:** {', '.join(ma.mortgage_types_detected)}")
                    st.markdown(f"- **Instruments:** {', '.join(ma.instrument_types_detected)}")
                    st.markdown(f"- **Mortgagor / Lender:** `{ma.mortgagor}` / `{ma.mortgagee}`")
                    st.markdown(f"- **Original Principal Secured:** `{ma.original_principal_secured}` *(not an inference of current balance)*")
                    st.markdown(f"- **Lifecycle Stages Present:** {', '.join(ma.lifecycle_stages_present)}")
                st.info(f"**Closure / Release Status:** {ma.closure_or_release_evidence} — *{ma.status_note}*")

        applicable_engines = [eng for eng in d.domain_engines if eng.applicable]
        if applicable_engines:
            st.markdown("**Applicable Domain Intelligence Engines (of 12)**")
            st.dataframe(
                pd.DataFrame(
                    [
                        {
                            "Engine": eng.engine_name,
                            "Confidence": f"{eng.confidence:.0%}",
                            "Signals": ", ".join(eng.extracted_signals) or "-",
                            "Statutes": ", ".join(eng.statutory_references),
                            "Summary": eng.summary,
                        }
                        for eng in applicable_engines
                    ]
                ),
                hide_index=True,
                alt=f"Domain engines activated for {d.filename}",
            )

with tabs[4]:
    st.caption(
        translate_for_ui(
            "Every relationship is backed by an uploaded document and page reference. No speculative links are inferred.",
            preferred_lang,
        )
    )
    if kg.edges:
        edge_df = pd.DataFrame(
            [
                {
                    translate_for_ui("Source", preferred_lang): translate_for_ui(
                        next((n.label for n in kg.nodes if n.node_id == e.source_id), e.source_id),
                        preferred_lang,
                    ),
                    translate_for_ui("Relationship", preferred_lang): translate_for_ui(e.relation, preferred_lang),
                    translate_for_ui("Target", preferred_lang): translate_for_ui(
                        next((n.label for n in kg.nodes if n.node_id == e.target_id), e.target_id),
                        preferred_lang,
                    ),
                    translate_for_ui("Document", preferred_lang): e.source_document,
                    translate_for_ui("Page", preferred_lang): translate_for_ui(str(e.page_number), preferred_lang),
                    translate_for_ui("Evidence", preferred_lang): translate_for_ui(e.evidence_snippet, preferred_lang),
                }
                for e in kg.edges
            ]
        )
        st.dataframe(edge_df, hide_index=True, alt="Evidence-linked Property Knowledge Graph relationships")

    if kg.nodes:
        node_df = pd.DataFrame(
            [
                {
                    translate_for_ui("Entity Type", preferred_lang): translate_for_ui(n.node_type, preferred_lang),
                    translate_for_ui("Label", preferred_lang): translate_for_ui(n.label, preferred_lang),
                    translate_for_ui("Source Document", preferred_lang): n.source_document,
                    translate_for_ui("Page", preferred_lang): translate_for_ui(str(n.page_number), preferred_lang),
                }
                for n in kg.nodes
            ]
        )
        st.dataframe(node_df, hide_index=True, alt="Property Knowledge Graph nodes")

with tabs[5]:
    if kg.missing_recommended_docs:
        for item in kg.missing_recommended_docs:
            st.warning(translate_for_ui(item, preferred_lang), icon=":material/warning:")
    else:
        st.success(translate_for_ui("All baseline supporting property documents appear represented in this session.", preferred_lang), icon=":material/check_circle:")

with tabs[6]:
    if kg.buyer_questions:
        for q in kg.buyer_questions:
            st.info(translate_for_ui(q, preferred_lang), icon=":material/gavel:")
    else:
        st.info(translate_for_ui("No specific discrepancies require follow-up questions beyond standard lawyer title review.", preferred_lang))
