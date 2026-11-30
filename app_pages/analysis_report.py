"""11. Complete Reports — Calm, Full-Width 27-Section Property Intelligence Dossier & Exports."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from components.charts import (
    build_discrepancy_severity_chart,
    build_document_confidence_chart,
    build_evidence_coverage_chart,
    build_five_dimension_risk_radar,
    build_historical_risk_timeline_chart,
    build_twelve_dimension_risk_heatmap,
)
from components.graph_3d import (
    build_3d_mortgage_graph_figure,
    build_3d_ownership_graph_figure,
    build_evidence_networkx_graph,
    build_plotly_evidence_figure,
)
from core.privacy_manager import cleanup_session_temp_dir
from nlp.translator import SUPPORTED_LANGUAGES, translate_table_rows
from reporting.dossier_builder import build_25_section_investigation_dossier
from reporting.intelligence_report_engine import (
    export_events_csv,
    export_evidence_register_xlsx,
    export_report_html,
    export_report_json,
)
from reporting.report_generator import generate_pdf_report
from utils.ui_helpers import (
    ensure_active_workspace,
    get_workspace_repository,
    safe_language_index,
    translate_for_ui,
)
from validation.risk_engine import compute_property_evidence_risk_index

user = st.session_state.pm_user
ws_id, ws_name = ensure_active_workspace(user)
ws_repo = get_workspace_repository()

session_res = st.session_state.get("pm_verification_session")
if session_res is None or not session_res.documents:
    st.title("Complete Reports", icon=":material/picture_as_pdf:")
    st.info(
        "Upload property files from **Upload & Investigate** to automatically generate the 27-section Property Intelligence Dossier.",
        title="No active investigation",
        icon=":material/info:",
    )
    if st.button("Go to Upload & Investigate", type="primary", icon=":material/upload_file:"):
        st.switch_page("app_pages/dashboard.py")
    st.stop()

if session_res.owner_username != user.username:
    st.error("Access denied.")
    st.stop()

st.title("Complete Reports", icon=":material/picture_as_pdf:")

user_overrides = {
    k: v
    for k, v in {
        "Survey Number(s)": st.session_state.get("pm_ov_survey", ""),
        "Khata / Assessment No.": st.session_state.get("pm_ov_khata", ""),
        "Municipal Property ID / PID": st.session_state.get("pm_ov_pid", ""),
        "Village": st.session_state.get("pm_ov_village", ""),
        "Extent / Area": st.session_state.get("pm_ov_extent", ""),
    }.items()
    if v
}

lawyer_reviews = ws_repo.list_lawyer_reviews(ws_id)
versions = ws_repo.list_report_versions(ws_id)
next_version = (int(versions[0]["version_number"]) + 1) if versions else 1

dossier = build_25_section_investigation_dossier(
    session_res,
    lawyer_reviews=lawyer_reviews,
    user_entered_overrides=user_overrides,
)
st.session_state.pm_investigation_dossier = dossier

ex = dossier["executive_summary"]
qc = dossier["quality_control"]
comp = dossier["completeness_metrics"]
risk_idx = dossier["risk_index"] or compute_property_evidence_risk_index(session_res)
sections_27 = dossier.get("sections_27", dossier["sections_25"])
evidence_records = dossier["evidence_records"]

# Clean Header Metadata + Investigation Outcome
outcome_txt = dossier["dossier_outcome"]
st.caption(
    f"Investigation `{dossier['investigation_id']}` · Property Type: **{dossier['property_classification']}** · "
    f"Regime: **{dossier['state_regime']}** · Outcome: **{outcome_txt}**"
)
if "CRITICAL EVIDENCE MISSING" in outcome_txt or "INSUFFICIENT" in outcome_txt:
    st.error(
        f"{outcome_txt} — Documentary verification status only; not a legal title certificate.",
        title="Investigation Outcome",
        icon=":material/gavel:",
    )
else:
    st.warning(
        f"{outcome_txt} — Documentary verification status only; not a legal title certificate.",
        title="Investigation Outcome",
        icon=":material/gavel:",
    )

# Balanced 4-Column KPI Row (zero narrow 6-column crowding!)
summary_grid = st.grid(4, min_column_width=280, gap="small")
summary_grid.metric("Documents Processed", f"{comp['documents_processed']} ({comp['pages_analysed']} pp.)", border=True, height="stretch")
summary_grid.metric("Parties & Entities", str(comp["entities_identified"]), border=True, height="stretch")
summary_grid.metric("Timeline Events", f"{comp['events_extracted']} ({comp['evidence_linked']} cited)", border=True, height="stretch")
summary_grid.metric("Conflicts / Gaps", f"{comp['unresolved_inconsistencies']} / {ex['missing_records_count']}", border=True, height="stretch")

# Clean Toolbar Row (Search + Language + Immediate PDF Export)
report_controls = st.grid(4, min_column_width=280, gap="small")
dossier_query = report_controls.text_input(
    "Search across all 27 Dossier sections, parties, surveys & findings",
    placeholder="Search survey no., party, EVID-001, mortgage, Khata...",
    key="rep_unified_search",
)
chosen_report_lang = report_controls.selectbox(
    "Report language",
    SUPPORTED_LANGUAGES,
    index=safe_language_index(st.session_state.get("pm_preferred_language", "English")),
    key="report_target_lang",
)
session_res.preferred_language = chosen_report_lang
st.session_state.pm_preferred_language = chosen_report_lang

if st.session_state.get("_last_report_lang") != chosen_report_lang:
    st.session_state["_last_report_lang"] = chosen_report_lang
    st.session_state["report_mode_select"] = (
        "Full Translated Report" if chosen_report_lang != "English" else "Bilingual"
    )
    st.session_state["report_translate_everything"] = chosen_report_lang != "English"
    st.session_state["report_use_neural"] = chosen_report_lang != "English"

report_mode = report_controls.segmented_control(
    "Language mode",
    ["Full Translated Report", "Bilingual", "Original-language"],
    key="report_mode_select",
)
active_mode = report_mode or ("Full Translated Report" if chosen_report_lang != "English" else "Bilingual")
translate_everything = report_controls.checkbox("Translate all text", key="report_translate_everything")
use_neural_pdf = st.session_state.get("report_use_neural", chosen_report_lang != "English")

st.space("small")

# =====================================================================
# CALM FULL-WIDTH TABBED DOSSIER INTERFACE (Replaces cramped 3-strip layout)
# =====================================================================
tab_dossier, tab_analytics, tab_evidence, tab_exports = st.tabs(
    [
        "Dossier",
        "Analytics",
        "Evidence & Audit",
        "Exports",
    ]
)

with tab_dossier:
    toc_groups = {
        "All 27 Sections": list(range(1, 28)),
        "01–05 · Identity & Parties": [1, 2, 3, 4, 5],
        "06–11 · Title Chain & Authority": [6, 7, 8, 9, 10, 11],
        "12–17 · Finance, Encumbrance & Disputes": [12, 13, 14, 15, 16, 17],
        "18–21 · Revenue, Zoning & Survey": [18, 19, 20, 21],
        "22–27 · Evidence, Risk, Missing Docs & Final": [22, 23, 24, 25, 26, 27],
    }
    f1, f2, f3 = st.columns([1.15, 1.0, 1.4], vertical_alignment="bottom")
    chosen_group = f1.selectbox("Section Group", list(toc_groups.keys()), key="rep_toc_group")
    allowed_sec_nums = set(toc_groups[chosen_group])
    toc_jump = f2.selectbox(
        "Highlight Section",
        options=[s["section_number"] for s in sections_27],
        format_func=lambda n: next(s["title"] for s in sections_27 if s["section_number"] == n),
        key="rep_toc_jump",
    )
    sev_filter_rep = f3.pills(
        "Risk Severity Filter",
        ["CRITICAL", "HIGH", "MODERATE", "LOW", "INFORMATIONAL"],
        selection_mode="multi",
        default=["CRITICAL", "HIGH", "MODERATE", "LOW", "INFORMATIONAL"],
        key="rep_sev_filter",
    ) or ["CRITICAL", "HIGH", "MODERATE", "LOW", "INFORMATIONAL"]

    q_l = dossier_query.strip().lower()
    rendered_any = False
    for sec in sections_27:
        if not q_l and sec["section_number"] not in allowed_sec_nums:
            continue
        blob = " ".join([sec["title"], sec["summary"], *sec.get("key_points", []), *sec.get("warnings", [])]).lower()
        if q_l and q_l not in blob and not any(q_l in str(r).lower() for r in sec.get("table_rows", [])):
            continue
        rendered_any = True
        is_open = (sec["section_number"] == toc_jump) or (sec["section_number"] in {1, 24, 25, 27}) or bool(q_l)
        do_tr_sec = chosen_report_lang != "English" and active_mode != "Original-language"
        sec_title_ui = (
            translate_for_ui(sec["title"], chosen_report_lang, translate_everything=translate_everything, use_neural=use_neural_pdf)
            if do_tr_sec
            else sec["title"]
        )
        with st.expander(sec_title_ui, expanded=is_open):
            st.markdown(
                translate_for_ui(sec["summary"], chosen_report_lang, translate_everything=translate_everything, use_neural=use_neural_pdf)
                if do_tr_sec
                else sec["summary"]
            )
            for warn in sec.get("warnings", []):
                w_txt = translate_for_ui(warn, chosen_report_lang, translate_everything=translate_everything, use_neural=use_neural_pdf) if do_tr_sec else warn
                st.warning(w_txt, icon=":material/warning:")
            for kp in sec.get("key_points", []):
                kp_txt = translate_for_ui(kp, chosen_report_lang, translate_everything=translate_everything, use_neural=use_neural_pdf) if do_tr_sec else kp
                st.markdown(f"- {kp_txt}")
            t_rows = sec.get("table_rows") or []
            if sec["section_number"] == 24 and t_rows:
                t_rows = [r for r in t_rows if str(r.get("severity", "")) in sev_filter_rep]
            if t_rows:
                disp_rows = (
                    translate_table_rows(t_rows, chosen_report_lang, translate_everything=translate_everything, use_neural=use_neural_pdf)
                    if do_tr_sec
                    else t_rows
                )
                st.dataframe(pd.DataFrame(disp_rows), hide_index=True, width="stretch", alt=sec["title"])
            elif sec["section_number"] not in {1, 5, 6, 8, 9, 10, 12, 15, 17, 19, 20, 27}:
                empty_msg = "No entries found in uploaded documents for this section."
                st.caption(translate_for_ui(empty_msg, chosen_report_lang, translate_everything=translate_everything) if do_tr_sec else empty_msg)
    if not rendered_any:
        st.info(f"No sections matched search query `{dossier_query}`.")

with tab_analytics:
    st.subheader("Interactive 3D & Multidimensional Analytics")
    viz_pick = st.selectbox(
        "Select Investigation Analytical Chart",
        [
        "1. Ownership & Title-Chain Graph",
            "2. Chronological Ownership & Event Timeline",
        "3. Encumbrance & Mortgage Lifecycle",
            "4. 12-Category Investigation Risk Heatmap",
            "5. Investigation Completeness & Evidence Coverage",
        "6. Evidence-to-Claim Knowledge Graph",
            "7. 5-Pillar Risk Intelligence Radar",
            "8. Property Identity Comparison Table",
            "9. Document Extraction & Classification Confidence",
            "10. Discrepancy & Verification Mix",
        ],
        key="rep_analytics_picker",
    )
    if viz_pick.startswith("1."):
        is_3d_own = st.checkbox("Use 3D perspective", value=False, key="rep_own_3d_chk")
        fig_o, _ = build_3d_ownership_graph_figure(session_res, dossier, is_3d=is_3d_own)
        fig_o.update_layout(height=540)
        st.plotly_chart(fig_o, width="stretch", alt="Ownership chain graph linking owners, source deeds, and title gaps")
    elif viz_pick.startswith("2."):
        st.plotly_chart(build_historical_risk_timeline_chart(dossier["events"]), width="stretch", alt="Chronological property ownership and evidence events")
    elif viz_pick.startswith("3."):
        is_3d_mort = st.checkbox("Use 3D perspective", value=False, key="rep_mort_3d_chk")
        fig_m, _ = build_3d_mortgage_graph_figure(session_res, dossier, is_3d=is_3d_mort)
        fig_m.update_layout(height=540)
        st.plotly_chart(fig_m, width="stretch", alt="Mortgage lifecycle showing instruments, parties, and release evidence")
    elif viz_pick.startswith("4."):
        st.plotly_chart(build_twelve_dimension_risk_heatmap(dossier["twelve_risk_items"]), width="stretch", alt="Heatmap of twelve property risk categories by severity")
    elif viz_pick.startswith("5."):
        st.plotly_chart(build_evidence_coverage_chart(evidence_records, comp), width="stretch", alt="Document, entity, event, and evidence coverage counts")
    elif viz_pick.startswith("6."):
        graph_3d = st.checkbox("Use 3D perspective", value=False, key="rep_evidence_3d_chk")
        G_ev = build_evidence_networkx_graph(session_res, risk_index=risk_idx)
        fig_e, _ = build_plotly_evidence_figure(G_ev, is_3d=graph_3d)
        fig_e.update_layout(height=540)
        st.plotly_chart(fig_e, width="stretch", alt="Evidence graph linking source documents to extracted claims")
    elif viz_pick.startswith("7."):
        st.plotly_chart(build_five_dimension_risk_radar(dossier["five_dimension_risk"]), width="stretch", alt="Five-dimension property evidence risk radar")
    elif viz_pick.startswith("8."):
        st.dataframe(pd.DataFrame(dossier["property_identity_profile"]), hide_index=True, width="stretch", alt="Property Identity Comparison")
    elif viz_pick.startswith("9."):
        st.plotly_chart(build_document_confidence_chart(session_res), width="stretch", alt="Document classification and OCR confidence")
    else:
        st.plotly_chart(build_discrepancy_severity_chart(session_res), width="stretch", alt="Evidence findings, missing records, and verification mix")

with tab_evidence:
    ev_left, ev_right = st.columns([1.2, 1.0], gap="large")
    with ev_left:
        st.subheader("Uploaded Document Inventory")
        inv_table_rows = [
            {
                translate_for_ui("Document", chosen_report_lang, translate_everything=translate_everything): d.filename,
                translate_for_ui("Category", chosen_report_lang, translate_everything=translate_everything): translate_for_ui(d.selected_category, chosen_report_lang, translate_everything=translate_everything),
                translate_for_ui("Language", chosen_report_lang, translate_everything=translate_everything): translate_for_ui(d.primary_language, chosen_report_lang, translate_everything=translate_everything),
                translate_for_ui("Pages", chosen_report_lang, translate_everything=translate_everything): translate_for_ui(str(d.page_count), chosen_report_lang, translate_everything=translate_everything),
                translate_for_ui("Survey numbers", chosen_report_lang, translate_everything=translate_everything): translate_for_ui(", ".join(s.normalized_number for s in d.survey_numbers) or "None", chosen_report_lang, translate_everything=translate_everything),
            }
            for d in session_res.documents
        ]
        st.dataframe(pd.DataFrame(inv_table_rows), hide_index=True, width="stretch", alt="Document inventory summary table")

        st.subheader("External Verification & Quality Control")
        st.dataframe(pd.DataFrame(dossier["external_searches"]), hide_index=True, width="stretch", alt="External verification ledger")
        with st.expander(f"Pre-Report Quality Control Audit ({'Passed' if qc['passed'] else 'Review Limitations'})", expanded=False):
            st.dataframe(pd.DataFrame(qc["checks"]), hide_index=True, width="stretch", alt="Quality control checks")

    with ev_right:
        with st.container(border=True):
            st.subheader("Live Evidence Trace Inspector")
            st.caption("Select any extracted Evidence ID to read its verbatim quote and jump directly to the annotated document page.")
            q_ev_l = dossier_query.strip().lower()
            matching_evs = [
                ev for ev in evidence_records
                if not q_ev_l or q_ev_l in f"{ev['evidence_id']} {ev['exact_passage']} {ev['related_entity']} {ev['source_document']}".lower()
            ]
            if matching_evs:
                picked_idx = st.selectbox(
                    "Trace Evidence Record",
                    options=range(len(matching_evs)),
                    format_func=lambda i: f"{matching_evs[i]['evidence_id']} · {matching_evs[i]['related_entity']} ({matching_evs[i]['source_document']} p.{matching_evs[i]['page_number']})",
                    key="rep_ev_inspector_sel",
                )
                ev = matching_evs[picked_idx]
                st.badge(f"{ev['evidence_type']} · Conf {float(ev['extraction_confidence']):.0%}", color="blue")
                st.markdown(f"**Finding Ref:** `{ev['finding_id']}` · **Status:** `{ev['verification_status']}`")
                st.markdown(f"**Source:** `{ev['source_document']}` (Page `{ev['page_number']}`)")
                st.code(ev["exact_passage"], language="text")
                if st.button(
                    f"Open Page {ev['page_number']} in Document Viewer",
                    type="primary",
                    icon=":material/open_in_new:",
                    width="stretch",
                    key="rep_ev_jump_btn",
                ):
                    st.session_state.pm_active_doc_index = int(ev.get("doc_index", 0))
                    st.session_state.pm_active_page_num = int(ev.get("page_number", 1))
                    st.switch_page("app_pages/document_analysis.py")
            else:
                st.info("No evidence records match active search filter.")

with tab_exports:
    st.subheader("Export Complete or Selected-Section Dossier")
    export_sec_nums = st.multiselect(
        "Select PDF sections (leave all selected for complete 27-section Dossier)",
        options=[s["section_number"] for s in sections_27],
        default=[s["section_number"] for s in sections_27],
        format_func=lambda n: f"SEC-{n:02d}",
        key="rep_pdf_sec_select",
    )
    with st.spinner(f"Building Black & Gold {active_mode} PDF Dossier..."):
        try:
            pdf_bytes = generate_pdf_report(
                session_res,
                report_mode=active_mode,
                report_version=next_version,
                lawyer_reviews=lawyer_reviews,
                translate_numerals=translate_everything,
                use_neural_translation=use_neural_pdf,
                translate_everything=translate_everything,
                dossier=dossier,
                selected_sections=export_sec_nums or None,
            )
            pdf_err = ""
        except Exception as exc:
            pdf_bytes = b""
            pdf_err = str(exc)

    if pdf_err:
        st.error(f"PDF export error: {pdf_err}")
    else:
        st.success(f"Dossier Exports Ready · PDF ({len(pdf_bytes) // 1024} KB) · Investigation `{dossier['investigation_id']}`")

    ex1, ex2, ex3, ex4, ex5 = st.columns(5)
    with ex1:
        dl = st.download_button(
            f"PDF (v{next_version})",
            data=pdf_bytes,
            file_name=f"property_mate_dossier_{dossier['investigation_id']}_v{next_version}.pdf",
            mime="application/pdf",
            type="primary",
            disabled=not pdf_bytes,
            width="stretch",
            key="report_download_btn",
        )
        if dl:
            ws_repo.record_report_version(ws_id, user.username, active_mode, chosen_report_lang)
            ws_repo.log_audit(user.username, user.role.value, "REPORT_DOWNLOADED", ws_id, f"v{next_version}")
            cleanup_session_temp_dir(st.session_state.pm_session_id)
            st.success("Downloaded & temporary files purged.")
    with ex2:
        st.download_button(
            "Excel (.xlsx)",
            data=export_evidence_register_xlsx(dossier),
            file_name=f"property_mate_evidence_{dossier['investigation_id']}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            width="stretch",
            key="report_xlsx_dl_btn",
        )
    with ex3:
        st.download_button(
            "HTML",
            data=export_report_html(dossier),
            file_name=f"property_mate_dossier_{dossier['investigation_id']}.html",
            mime="text/html",
            width="stretch",
            key="report_html_dl_btn",
        )
    with ex4:
        st.download_button(
            "JSON",
            data=export_report_json(dossier),
            file_name=f"property_mate_dossier_{dossier['investigation_id']}.json",
            mime="application/json",
            width="stretch",
            key="report_json_dl_btn",
        )
    with ex5:
        st.download_button(
            "CSV Events",
            data=export_events_csv(dossier["events"]),
            file_name=f"property_mate_events_{dossier['investigation_id']}.csv",
            mime="text/csv",
            width="stretch",
            key="report_csv_dl_btn",
        )

    with st.expander("Optional: Supplement User-Entered Property Identity Fields", expanded=False):
        with st.form("pm_user_prop_overrides"):
            ov_c1, ov_c2, ov_c3 = st.columns(3)
            ov_survey = ov_c1.text_input("Survey Number(s)", value=st.session_state.get("pm_ov_survey", ""))
            ov_khata = ov_c2.text_input("Khata / Assessment No.", value=st.session_state.get("pm_ov_khata", ""))
            ov_pid = ov_c3.text_input("Municipal Property ID / PID", value=st.session_state.get("pm_ov_pid", ""))
            ov_c4, ov_c5 = st.columns(2)
            ov_village = ov_c4.text_input("Village / Ward", value=st.session_state.get("pm_ov_village", ""))
            ov_extent = ov_c5.text_input("Extent / Area", value=st.session_state.get("pm_ov_extent", ""))
            if st.form_submit_button("Apply User Overrides", icon=":material/save:"):
                st.session_state["pm_ov_survey"] = ov_survey.strip()
                st.session_state["pm_ov_khata"] = ov_khata.strip()
                st.session_state["pm_ov_pid"] = ov_pid.strip()
                st.session_state["pm_ov_village"] = ov_village.strip()
                st.session_state["pm_ov_extent"] = ov_extent.strip()
                st.rerun()

    if versions:
        with st.expander(f"Report Version History ({len(versions)})", expanded=False):
            st.dataframe(pd.DataFrame(versions), hide_index=True, width="stretch", alt="Version history")
