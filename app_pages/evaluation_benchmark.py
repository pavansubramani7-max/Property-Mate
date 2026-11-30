"""19. Evaluation & Model Registry — Independent 6-language benchmarks and model governance."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from core.model_registry import get_training_manifest, list_model_registry
from evaluation.evaluator import run_independent_evaluation
from utils.ui_helpers import require_capability

require_capability("evaluation_models")

st.title("Evaluation & Model Registry", icon=":material/fact_check:")
st.caption(
    "Independent evaluation harness measuring actual achieved metrics separately across languages, "
    "document types, and scan qualities alongside the live Model Registry."
)

col_btn, col_badge = st.columns([1, 3])
with col_btn:
    if st.button("Run / Refresh Benchmark", icon=":material/refresh:", type="primary"):
        with st.spinner("Running 26-case independent multilingual benchmark..."):
            st.session_state["eval_benchmark_results"] = run_independent_evaluation()

if "eval_benchmark_results" not in st.session_state:
    st.session_state["eval_benchmark_results"] = run_independent_evaluation()

results = st.session_state["eval_benchmark_results"]
ov = results["overall"]

with col_badge:
    if ov.get("Zero Leakage Verified"):
        st.success(
            f"Zero Leakage Verified ({ov.get('Cases', 0)} held-out benchmark cases)",
            icon=":material/verified:",
        )
    else:
        st.warning("Train/eval leakage check not verified.", icon=":material/warning:")

if not ov["Tesseract Local Available"]:
    st.info(
        "Note: `tesseract.exe` is not installed in this local environment. "
        "CER/WER benchmarks below measure text extraction & simulated scan-noise degradation pipelines directly; "
        "scanned-image OCR CER/WER on raster files requires installing Tesseract language packs or running Docker.",
        title="Environment scope disclosure",
        icon=":material/info:",
    )

m1, m2, m3, m4, m5, m6, m7 = st.columns(7)
m1.metric("Macro-F1 (Doc Cls)", f"{ov['Classification Macro F1']:.1%}", border=True, height="stretch")
m2.metric("Field Exact Match", f"{ov['Field Exact Match']:.1%}", border=True, height="stretch")
m3.metric("Entity F1", f"{ov['Entity F1']:.1%}", border=True, height="stretch")
m4.metric("Discrepancy FPR", f"{ov['Discrepancy FPR']:.1%}", border=True, height="stretch")
m5.metric("Discrepancy TPR", f"{ov.get('Discrepancy TPR', 0.0):.1%}", border=True, height="stretch")
m6.metric("Citation Correctness", f"{ov['Citation Correctness']:.1%}", border=True, height="stretch")
m7.metric("Unsupported Claims", str(ov["Unsupported Claims"]), border=True, height="stretch")

tab_lang, tab_doc, tab_qual, tab_cases, tab_registry = st.tabs(
    ["By Language", "By Document Type", "By Scan Quality", "Per-Case Metrics", "Model Registry"]
)

with tab_lang:
    df_l = pd.DataFrame([{"Language": k, **v} for k, v in results["by_language"].items()])
    st.dataframe(df_l, hide_index=True, alt="Evaluation metrics stratified by language")

with tab_doc:
    df_d = pd.DataFrame([{"Document Type": k, **v} for k, v in results["by_document_type"].items()])
    st.dataframe(df_d, hide_index=True, alt="Evaluation metrics stratified by document category")

with tab_qual:
    df_q = pd.DataFrame([{"Scan Quality": k, **v} for k, v in results["by_scan_quality"].items()])
    st.dataframe(df_q, hide_index=True, alt="Evaluation metrics stratified by scan quality")

with tab_cases:
    st.dataframe(pd.DataFrame(results["per_case"]), hide_index=True, alt="Independent benchmark per-case breakdown")

with tab_registry:
    st.caption("Central Model Registry documenting active versions, algorithms, deployment profiles, and privacy rules.")
    st.dataframe(pd.DataFrame(list_model_registry()), hide_index=True, alt="Property-Mate central model registry")

    manifest = get_training_manifest()
    if manifest:
        st.subheader("Training & Calibration Manifest", icon=":material/model_training:")
        mc1, mc2, mc3 = st.columns(3)
        mc1.metric("Trained At (UTC)", str(manifest.get("trained_at_utc", ""))[:19], border=True)
        mc2.metric("Random Seed", str(manifest.get("seed", "—")), border=True)
        mc3.metric("Runtime Backend", str(manifest.get("runtime_backend", "—")), border=True)

        models_meta = manifest.get("models", {})
        if isinstance(models_meta, dict) and models_meta:
            rows = []
            for model_name, info in models_meta.items():
                m = info.get("metrics", {})
                rows.append(
                    {
                        "Model": model_name,
                        "Version": info.get("version", ""),
                        "Val Accuracy": m.get("val_accuracy"),
                        "Val Macro-F1": m.get("val_macro_f1"),
                        "ECE Before": m.get("ece_before_calibration"),
                        "ECE After": m.get("ece_after_calibration"),
                        "Temperature": m.get("temperature"),
                        "Weights SHA-256": str(info.get("sha256", ""))[:16] + "...",
                    }
                )
            st.dataframe(pd.DataFrame(rows), hide_index=True, alt="Trained model calibration metrics")
