"""6. Geospatial Map, Buy-Feasibility & Property Intelligence — Interactive Buffer Maps, Risk Analytics & 12 Domain Engines."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from components.charts import (
    build_discrepancy_severity_chart,
    build_document_confidence_chart,
    build_risk_distribution_chart,
)
from components.property_3d import build_3d_property_spatial_figure
from components.property_map import render_interactive_property_map_html
from components.theme import FONT_FAMILY, PALETTE, style_plotly_figure
from core.knowledge_graph import build_property_knowledge_graph
from utils.ui_helpers import translate_for_ui
from utils.visual_3d import render_3d_risk_scene_html
from validation.feasibility_engine import evaluate_property_buy_feasibility
from validation.risk_engine import compute_property_evidence_risk_index

session_res = st.session_state.get("pm_verification_session")
preferred_lang = st.session_state.get("pm_preferred_language", "English")
st.title(translate_for_ui("Property Intelligence", preferred_lang), icon=":material/map:")
st.caption("Interactive Geospatial Property Maps · Lake & Sewage Drain Buffers · Buy-Feasibility Scorer · Sec. 58 & 12 Domain Engines")

if not session_res or not session_res.documents:
    st.info("Upload and analyse at least one document to generate the Property Map, Lake/Drain Buffer Alerts, and Buy-Feasibility Intelligence.")
    if st.button("Go to Upload Documents", type="primary", icon=":material/upload_file:"):
        st.switch_page("app_pages/dashboard.py")
    st.stop()

kg = session_res.knowledge_graph or build_property_knowledge_graph(
    session_res.documents, workspace_name=session_res.workspace_name
)
risk_index = session_res.risk_index or compute_property_evidence_risk_index(session_res)
feas_pi = evaluate_property_buy_feasibility(session_res)

metric_grid = st.grid(4, min_column_width=280, gap="small")
metric_grid.metric("Buy-Feasibility Score", f"{feas_pi['buy_score']}/100", delta=feas_pi["verdict_band"], border=True, height="stretch")
metric_grid.metric("Evidence Risk Index", f"{risk_index.overall_score:.0f}/100", delta=risk_index.risk_band, delta_color="inverse", border=True, height="stretch")
metric_grid.metric("Lake / Drain Alerts", f"{sum(1 for a in feas_pi['alerts'] if 'LAKE' in a['category'] or 'DRAIN' in a['category'])} Active", border=True, height="stretch")
metric_grid.metric("Missing & buyer questions", f"{len(kg.missing_recommended_docs)} / {len(kg.buyer_questions)}", border=True, height="stretch")

tabs = st.tabs(
    [
        "Property Map & Buffers",
        "Buy-Feasibility & Risk",
        "Spatial Parcels",
        "Domain Engines",
        "Extracted Entities",
        "Missing Docs",
        "Questions",
    ]
)

with tabs[0]:
    st.caption(
        "Interactive HiDPI Pro GIS Map with Basemap Switcher (Obsidian / Satellite Night / Flood Matrix / Cadastral), "
        "Pan & Zoom, Lake & Primary Stormwater/Sewage Drain Red Buffers, and Buy-Feasibility Clearance Charts."
    )
    coords_pi = feas_pi.get("coordinates", {})
    presets = {
        "Document / Default Coordinates": (
            float(coords_pi["lat"]) if coords_pi.get("found") and coords_pi.get("lat") is not None else 12.9784,
            float(coords_pi["lon"]) if coords_pi.get("found") and coords_pi.get("lon") is not None else 77.6408,
        ),
        "Indiranagar Approved Site (12.9784, 77.6408)": (12.9784, 77.6408),
        "Bellandur / Yamalur Lake Buffer (12.9279, 77.6762)": (12.9279, 77.6762),
        "Shanti Nagar Drain Zone (12.9562, 77.5978)": (12.9562, 77.5978),
        "Ulsoor Lake Fringe (12.9817, 77.6197)": (12.9817, 77.6197),
    }

    pc0, pc1, pc2, pc3 = st.columns([1.6, 0.9, 0.9, 1.3], vertical_alignment="bottom")
    preset_pick = pc0.selectbox("Quick Locality Probe", list(presets.keys()), key="pi_loc_preset")
    p_lat, p_lon = presets[preset_pick]
    use_preset_ov = preset_pick != "Document / Default Coordinates"
    pi_ov = pc3.checkbox("Manual Lat/Lon Override", value=use_preset_ov, key="pi_map_ov")
    pi_lat = pc1.number_input("Latitude", value=p_lat, format="%.5f", key="pi_lat", disabled=not (pi_ov or use_preset_ov))
    pi_lon = pc2.number_input("Longitude", value=p_lon, format="%.5f", key="pi_lon", disabled=not (pi_ov or use_preset_ov))

    active_feas_pi = evaluate_property_buy_feasibility(
        session_res,
        override_lat=pi_lat if (pi_ov or use_preset_ov) else None,
        override_lon=pi_lon if (pi_ov or use_preset_ov) else None,
    )
    st.components.v1.html(
        render_interactive_property_map_html(
            active_feas_pi,
            workspace_name=session_res.workspace_name or "Parcel",
        ),
        height=625,
        scrolling=False,
    )

    g_left, g_right = st.columns(2, gap="medium")
    with g_left:
        wf_list = active_feas_pi.get("nearest_water_features", [])
        if wf_list:
            names = [f["name"][:22] for f in wf_list][::-1]
            dists = [float(f["distance_meters"]) for f in wf_list][::-1]
            lims = [float(f["buffer_alert_m"]) for f in wf_list][::-1]
            bar_cols = [PALETTE["red"] if d <= lm else PALETTE["green"] for d, lm in zip(dists, lims)]
            fig_clr = go.Figure()
            fig_clr.add_trace(
                go.Bar(
                    y=names,
                    x=dists,
                    orientation="h",
                    name="Actual Distance (m)",
                    marker_color=bar_cols,
                    text=[f"{d:.0f}m" for d in dists],
                    textposition="outside",
                )
            )
            fig_clr.add_trace(
                go.Scatter(
                    y=names,
                    x=lims,
                    mode="markers",
                    name="Buffer Limit (m)",
                    marker=dict(symbol="diamond", size=11, color=PALETTE["gold"], line=dict(width=1.5, color="#FFFFFF")),
                )
            )
            style_plotly_figure(fig_clr, title="Waterbody & Drain Safe-Clearance (m)", height=360)
            fig_clr.update_xaxes(title="Distance from Subject Parcel (meters)")
            st.plotly_chart(fig_clr, width="stretch", alt="Distance vs buffer clearance chart")

    with g_right:
        subs = active_feas_pi.get("sub_scores", {})
        if subs:
            cats = list(subs.keys())
            vals = [float(v) for v in subs.values()]
            fig_rad = go.Figure(
                go.Scatterpolar(
                    r=vals + [vals[0]],
                    theta=cats + [cats[0]],
                    fill="toself",
                    fillcolor="rgba(226, 183, 86, 0.20)",
                    line=dict(color=PALETTE["gold"], width=2.8),
                    marker=dict(color=PALETTE["teal"], size=8),
                )
            )
            style_plotly_figure(fig_rad, title=f"Buy-Feasibility 5-Pillar Profile ({active_feas_pi['buy_score']}/100)", height=360)
            fig_rad.update_layout(
                polar=dict(
                    bgcolor="rgba(11, 17, 30, 0.96)",
                    radialaxis=dict(visible=True, range=[0, 100], gridcolor=PALETTE["grid"], tickfont=dict(family=FONT_FAMILY, size=11, color=PALETTE["muted"])),
                    angularaxis=dict(gridcolor=PALETTE["grid"], tickfont=dict(family=FONT_FAMILY, size=12, color=PALETTE["text"])),
                ),
                showlegend=False,
            )
            st.plotly_chart(fig_rad, width="stretch", alt="Buy feasibility five pillar profile")

    if active_feas_pi.get("alerts"):
        for al in active_feas_pi["alerts"]:
            st.error(f"**{al['title']}** — {al['message']}", icon=":material/warning:")
    else:
        st.success("Zero critical lake-buffer, stormwater drain, B-Khata, or active suit flags triggered for these coordinates.", icon=":material/verified:")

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
