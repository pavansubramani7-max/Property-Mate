"""14. Market, Valuation & Real Estate Portfolio Analytics (Evidence-Tagged, Zero Fabricated Prices)."""

from __future__ import annotations

import re

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from components.theme import style_plotly_figure
from core.rbac import has_capability
from core.summary_builder import build_executive_property_summary
from utils.ui_helpers import get_workspace_repository, require_capability

require_capability("real_estate_portfolio")

user = st.session_state.pm_user
ws_repo = get_workspace_repository()

st.title("Market & Valuation Analytics", icon=":material/business:")
st.caption(
    "Portfolio completeness tracking alongside evidence-tagged historical consideration & user-supplied valuation comparables."
)

tab_port, tab_val = st.tabs(["Portfolio Document Completeness", "Market & Valuation Comparables"])

with tab_port:
    include_org = user.organisation if has_capability(user.role, "administration") else None
    workspaces = ws_repo.list_workspaces(user.username, include_all_org=include_org)

    rows = []
    for w in workspaces:
        docs = ws_repo.list_workspace_doc_index(w.id, w.owner_username)
        cats = {str(d["category"]).lower() for d in docs}
        score = sum(
            1
            for key in ("sale deed", "mother", "ec", "khata", "rtc")
            if any(key in c for c in cats)
        )
        rows.append(
            {
                "Workspace": w.property_name,
                "Project": w.project_name or "-",
                "Client": w.client_name or "-",
                "Location": w.location_hint or "-",
                "Docs Indexed": len(docs),
                "Completeness (%)": int((score / 5) * 100),
                "Status": w.status,
            }
        )

    if rows:
        df_port = pd.DataFrame(rows)
        st.dataframe(df_port, hide_index=True, width="stretch", alt="Portfolio completeness across property workspaces")
        fig_p = go.Figure(
            go.Bar(
                x=df_port["Workspace"],
                y=df_port["Completeness (%)"],
                marker_color="#D4AF37",
                text=[f"{v}%" for v in df_port["Completeness (%)"]],
                textposition="outside",
            )
        )
        style_plotly_figure(fig_p, title="Portfolio Documentary Completeness by Workspace", height=330)
        fig_p.update_yaxes(range=[0, 115])
        st.plotly_chart(fig_p, width="stretch", alt="Portfolio completeness by property workspace")
    else:
        st.info("Create property workspaces in **Property Workspace** to track portfolio completeness.")

with tab_val:
    st.warning(
        "Property-Mate NEVER fabricates live market rates. Figures below distinguish strictly between "
        "**Historical (Deed Consideration)**, **User-Supplied Benchmark**, and **Unavailable** — calculations are estimates only, NOT a certified valuation.",
        title="Evidence & Valuation Disclaimer",
        icon=":material/price_check:",
    )

    session_res = st.session_state.get("pm_verification_session")
    extracted_consid = "Unavailable in supplied documents"
    extracted_extent = "Unavailable in supplied documents"
    extracted_loc = "Unavailable in supplied documents"
    parsed_sqft = 0.0
    parsed_price = 0.0

    if session_res and session_res.documents:
        ex = build_executive_property_summary(session_res)
        extracted_consid = ex.get("consideration_amount") or extracted_consid
        extracted_extent = ex.get("property_extent") or extracted_extent
        extracted_loc = ex.get("full_location") or extracted_loc
        num_m = re.search(r"(\d[\d,]{3,})", extracted_consid)
        if num_m:
            try:
                parsed_price = float(num_m.group(1).replace(",", ""))
            except ValueError:
                parsed_price = 0.0
        area_m = re.search(r"(\d+(?:\.\d+)?)\s*(?:sq\.?\s*ft|sqft|ಚ\.ಅಡಿ)", extracted_extent, re.IGNORECASE)
        if area_m:
            try:
                parsed_sqft = float(area_m.group(1))
            except ValueError:
                parsed_sqft = 0.0

    val_rows = [
        {
            "Metric": "Recorded Sale Consideration / Value",
            "Value": extracted_consid,
            "Source Provenance": "Historical (Extracted from Deed)" if parsed_price > 0 else "Unavailable",
        },
        {
            "Metric": "Recorded Property Extent / Area",
            "Value": extracted_extent,
            "Source Provenance": "Extracted from Uploaded Records" if session_res and session_res.documents else "Unavailable",
        },
        {
            "Metric": "Location Schedule",
            "Value": extracted_loc,
            "Source Provenance": "Extracted from Uploaded Records" if session_res and session_res.documents else "Unavailable",
        },
    ]
    if parsed_price > 0 and parsed_sqft > 0:
        val_rows.append(
            {
                "Metric": "Implied Historical Price / Sq.Ft",
                "Value": f"INR {parsed_price / parsed_sqft:,.2f} / sq.ft",
                "Source Provenance": "Historical Derived (Recorded Value / Recorded Sq.Ft)",
            }
        )
    st.dataframe(pd.DataFrame(val_rows), hide_index=True, width="stretch", alt="Evidence-tagged valuation baseline")

    with st.container(border=True):
        st.subheader("User-Supplied Comparable & Rate Estimator")
        c1, c2, c3 = st.columns(3)
        user_sqft = c1.number_input("Subject Area (sq.ft, user-supplied if missing)", min_value=0.0, value=parsed_sqft, step=50.0, key="val_user_sqft")
        comp_rate = c2.number_input("Comparable Market Benchmark Rate (INR / sq.ft, user-supplied)", min_value=0.0, value=0.0, step=250.0, key="val_comp_rate")
        comp_label = c3.text_input("Benchmark Reference Source", value="User-Supplied Comparable / SRO Guidance", key="val_comp_source")

        if user_sqft > 0 and comp_rate > 0:
            est_total = user_sqft * comp_rate
            st.info(
                f"**Estimated Benchmark Total (`{comp_label}`):** `INR {est_total:,.0f}` "
                f"({user_sqft:,.0f} sq.ft x INR {comp_rate:,.0f}/sq.ft) · *Status: Estimated (User-Supplied Rate — Not a Certified Valuation).*"
            )
            labels = ["User-Supplied Comparable Estimate"]
            vals = [est_total]
            colors = ["#D4AF37"]
            if parsed_price > 0:
                labels.insert(0, "Historical Recorded Consideration")
                vals.insert(0, parsed_price)
                colors.insert(0, "#10B981")
            fig_comp = go.Figure(go.Bar(x=labels, y=vals, marker_color=colors))
            style_plotly_figure(fig_comp, title="Historical Recorded Consideration vs. User-Supplied Benchmark", height=300)
            st.plotly_chart(fig_comp, width="stretch", alt="Recorded property consideration compared with a user-supplied benchmark")
        else:
            st.caption("Enter an authorized comparable INR/sq.ft rate and area above to compare against extracted historical deed consideration.")
