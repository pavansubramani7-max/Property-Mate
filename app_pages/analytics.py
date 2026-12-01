"""16. Analytics — Risk Index, Integrity Screening, Confidence & Extraction Charts (real data only)."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from utils.ui_helpers import require_capability
from validation.risk_engine import compute_property_evidence_risk_index

require_capability("analytics")

st.title("Analytics", icon=":material/analytics:")
session_res = st.session_state.get("pm_verification_session")

if not session_res or not session_res.documents:
    st.info("Analyse one or more documents in the current session to inspect Risk Index, OCR, language, and discrepancy charts.")
    st.stop()

risk_index = session_res.risk_index or compute_property_evidence_risk_index(session_res)

m1, m2, m3, m4 = st.columns(4)
m1.metric("Evidence Risk Profile", risk_index.risk_band, delta=f"{len(risk_index.factors)} flagged", delta_color="inverse", border=True, height="stretch")
m2.metric("Documents", str(len(session_res.documents)), border=True, height="stretch")
m3.metric("Risk Factors Flagged", str(len(risk_index.factors)), border=True, height="stretch")
m4.metric(
    "Citation Verification Rate",
    f"{min((d.citation_audit.citation_correctness_rate for d in session_res.documents if d.citation_audit), default=1.0):.0%}",
    border=True,
    height="stretch",
)

doc_rows = []
for d in session_res.documents:
    mean_conf = round(sum(p.mean_ocr_confidence for p in d.pages) / len(d.pages), 1) if d.pages else 0.0
    doc_rows.append(
        {
            "Document": d.filename,
            "Category": d.selected_category,
            "Language": d.primary_language,
            "Pages": d.page_count,
            "Mean Confidence (%)": mean_conf,
            "Entities": len(d.entities),
            "Surveys": len(d.survey_numbers),
            "Clauses": len(d.clauses),
            "Findings": len(d.findings),
            "SHA-256 (Prefix)": d.integrity.sha256_hex[:14] if d.integrity else "-",
        }
    )

df = pd.DataFrame(doc_rows)
st.dataframe(df, hide_index=True, alt="Document intelligence extraction and integrity metrics")

c1, c2 = st.columns(2)
with c1:
    st.subheader("Entities, surveys & clauses extracted")
    st.bar_chart(df, x="Document", y=["Entities", "Surveys", "Clauses"], alt="Entities, surveys, and clauses extracted per document")
with c2:
    st.subheader("Evidence Signals Flagged by Domain")
    if risk_index.factors:
        cat_counts = (
            pd.DataFrame([f.model_dump() for f in risk_index.factors])
            .groupby("category", as_index=False)
            .size()
            .rename(columns={"category": "Domain", "size": "Signals Flagged"})
        )
        st.bar_chart(cat_counts, x="Domain", y="Signals Flagged", alt="Evidence signals flagged by domain")
    else:
        st.success("Zero discrepancy or risk signals flagged across uploaded records.")

if risk_index.factors:
    sev_counts = (
        pd.DataFrame([f.model_dump() for f in risk_index.factors])
        .groupby("severity", as_index=False)
        .size()
        .rename(columns={"size": "Count"})
    )
    st.subheader("Risk Severity Distribution")
    st.bar_chart(sev_counts, x="severity", y="Count", alt="Count of evidence risk items by severity")
