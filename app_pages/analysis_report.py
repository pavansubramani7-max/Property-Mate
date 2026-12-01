"""11. Complete Reports — Canonical 10-Section Property Intelligence Report & Exports."""

from __future__ import annotations

import html as _html
import pandas as pd
import streamlit as st

from core.privacy_manager import cleanup_session_temp_dir
from nlp.translator import SUPPORTED_LANGUAGES, normalize_digits, translate_table_rows
from reporting.dossier_builder import build_10_section_investigation_report
from reporting.intelligence_report_engine import (
    export_events_csv,
    export_evidence_register_xlsx,
    export_report_html,
    export_report_json,
)
from reporting.report_generator import generate_pdf_report
from reporting.requisition_generator import generate_seller_legal_requisition
from utils.ui_helpers import (
    ensure_active_workspace,
    get_workspace_repository,
    render_nlp_tooltip_html,
    render_synchronized_document_viewer,
    safe_language_index,
    set_viewer_highlight,
    translate_for_ui,
)
from validation.risk_engine import compute_property_evidence_risk_index
from validation.stamp_duty_engine import compute_statutory_closing_costs

user = st.session_state.pm_user
ws_id, ws_name = ensure_active_workspace(user)
ws_repo = get_workspace_repository()

session_res = st.session_state.get("pm_verification_session")
if session_res is None or not session_res.documents:
    st.title("Complete Reports", icon=":material/picture_as_pdf:")
    st.info(
        "Upload property files from **Upload & Investigate** to automatically generate the 10-Section Property Intelligence Report.",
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


def _fmt_hdr(col: str) -> str:
    return col.replace("_", " ").title() if "_" in col else col


def _render_scrollable_sheet(rows: list[dict], title: str = "") -> None:
    """Render a crisp, high-visibility, scrollable executive table with semantic status pills."""
    if not rows:
        return
    cols = list(rows[0].keys())
    th = "".join(f"<th>{_html.escape(_fmt_hdr(str(c)))}</th>" for c in cols)
    trs = []
    for r in rows[:80]:
        tds = []
        for c in cols:
            raw_v = str(r.get(c, "-") if r.get(c) is not None else "-")
            val = _html.escape(raw_v)
            u_v = raw_v.strip().upper()
            if u_v in {"CRITICAL", "DISCREPANCY", "POTENTIAL_ERROR"}:
                val = f"<span style='display:inline-block;background:#FEE2E2;border:1px solid #DC2626;color:#991B1B;padding:3px 10px;border-radius:999px;font-weight:700;font-size:0.86rem;'>{val}</span>"
            elif u_v in {"HIGH", "MODERATE", "MISSING", "REVIEW REQUIRED"}:
                val = f"<span style='display:inline-block;background:#FEF3C7;border:1px solid #D97706;color:#92400E;padding:3px 10px;border-radius:999px;font-weight:700;font-size:0.86rem;'>{val}</span>"
            elif u_v in {"PROCEED", "PASS", "LOW", "VERIFIED", "VERIFIED MATCH", "MATCH", "CLEAR"}:
                val = f"<span style='display:inline-block;background:#DCFCE7;border:1px solid #16A34A;color:#166534;padding:3px 10px;border-radius:999px;font-weight:700;font-size:0.86rem;'>{val}</span>"
            tds.append(f"<td>{val}</td>")
        trs.append("<tr>" + "".join(tds) + "</tr>")
    cap = (
        f"<div class='pm-sheet-bar'>"
        f"<span class='pm-sheet-title'>{_html.escape(title)} · {len(rows)} row(s) × {len(cols)} col(s)</span>"
        f"<span class='pm-sheet-hint'>↔ Swipe / scroll horizontally to inspect all columns</span>"
        f"</div>"
        if title
        else ""
    )
    cls_scroll = "pm-sheet-scroll" if title else "pm-sheet-scroll standalone"
    st.html(
        f"{cap}<div class='{cls_scroll}'><table><thead><tr>{th}</tr></thead>"
        f"<tbody>{''.join(trs)}</tbody></table></div>"
    )


def _format_insight_html(text: str) -> str:
    """Escape text and format **Label:** smoothly at balanced 600 weight."""
    escaped = _html.escape(text.replace("`", ""))
    import re as _re
    return _re.sub(r"\*\*([^*]+)\*\*", r"<strong style='color:#1E293B;font-weight:600;'>\1</strong>", escaped)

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

dossier = build_10_section_investigation_report(
    session_res,
    lawyer_reviews=lawyer_reviews,
    user_entered_overrides=user_overrides,
)
st.session_state.pm_investigation_dossier = dossier

ex = dossier["executive_summary"]
qc = dossier["quality_control"]
comp = dossier["completeness_metrics"]
suit = dossier["suitability"]
risk_idx = dossier["risk_index"] or compute_property_evidence_risk_index(session_res)
sections_10 = dossier.get("sections_15") or dossier.get("sections") or dossier["sections_10"]
opt_sections = dossier.get("sections_optimized") or sections_10
evidence_records = dossier["evidence_records"]

# 4-Card High-Visibility Property & Parties Snapshot Grid (Strict Uploaded Document Facts & Cross-Checks)
all_errs = [
    f for f in (dossier.get("all_findings") or [])
    if "missing" not in str(f.get("Field", "")).lower() and "missing" not in str(f.get("Classification", "")).lower()
]
cross_list = dossier.get("cross_findings") or []
_snap_lang = st.session_state.get("pm_preferred_language", "English")
def _snap_tr(v: object) -> str:
    txt = str(v or "")
    if not txt or (_snap_lang == "English" and txt.isascii()):
        return txt
    tr_v = translate_for_ui(txt, _snap_lang, translate_everything=True, use_neural=True)
    return normalize_digits(tr_v) if _snap_lang == "English" else tr_v

buyer_disp = _snap_tr(ex.get("current_buyer") or ex.get("owners_buyers") or "Not stated in uploaded records")
seller_disp = _snap_tr(ex.get("current_seller") or ex.get("sellers_previous") or "Not stated in uploaded records")
raw_seller_sub = (
    ex["sellers_previous"]
    if ex.get("sellers_previous") and ex["sellers_previous"] != (ex.get("current_seller") or "") and "Previous owner" in ex["sellers_previous"]
    else f"Uploaded files: {comp['documents_processed']} · Pages: {comp['pages_analysed']}"
)
seller_sub = _snap_tr(raw_seller_sub)
prop_id_disp = _snap_tr(ex.get("property_identity", "-"))
cons_disp = _snap_tr(ex.get("consideration_amount", "Not stated"))
prop_loc = _snap_tr(ex.get("full_location") or "-")
prop_ext = _snap_tr(ex.get("property_extent") or "-")
st.html(
    f"""
    <div class="pm-snapshot-grid">
      <div class="pm-snap-card accent-buyer">
        <div class="pm-snap-kicker">Buyer / Purchaser</div>
        <div class="pm-snap-value">{_html.escape(buyer_disp)}</div>
        <div class="pm-snap-sub">Current owner / transferee extracted from uploaded records</div>
      </div>
      <div class="pm-snap-card accent-seller">
        <div class="pm-snap-kicker">Seller / Vendor</div>
        <div class="pm-snap-value">{_html.escape(seller_disp)}</div>
        <div class="pm-snap-sub">{_html.escape(seller_sub)}</div>
      </div>
      <div class="pm-snap-card accent-property">
        <div class="pm-snap-kicker">Survey &amp; Property ID</div>
        <div class="pm-snap-value">{_html.escape(prop_id_disp)}</div>
        <div class="pm-snap-sub"><b>Extent:</b> {_html.escape(prop_ext)} · <b>Loc:</b> {_html.escape(prop_loc[:96])}</div>
      </div>
      <div class="pm-snap-card accent-status">
        <div class="pm-snap-kicker">Value &amp; Cross-Comparisons</div>
        <div class="pm-snap-value">{_html.escape(cons_disp)}</div>
        <div class="pm-snap-sub"><b>{len(cross_list)}</b> Cross-Check(s) · <b>{len(all_errs)}</b> Flag(s)</div>
      </div>
    </div>
    """
)

# Clean Unclipped Filter & Language Bar (Search + Report Language + Language Mode)
c_f1, c_f2, c_f3, c_f4 = st.columns([1.45, 1.05, 1.05, 0.85], vertical_alignment="bottom")
dossier_query = c_f1.text_input(
    "Search across all 15 sections & evidence",
    placeholder="Search survey no., buyer, seller, mortgage...",
    key="rep_unified_search",
)
chosen_report_lang = c_f2.selectbox(
    "Report language",
    SUPPORTED_LANGUAGES,
    index=safe_language_index(st.session_state.get("pm_preferred_language", "English")),
    key="report_target_lang",
)
session_res.preferred_language = chosen_report_lang
st.session_state.pm_preferred_language = chosen_report_lang

has_indic_bundle = any(d.primary_language != "English" for d in session_res.documents)
if "report_mode_select" not in st.session_state:
    st.session_state["report_mode_select"] = (
        "Full Translated Report" if (chosen_report_lang != "English" or has_indic_bundle) else "Bilingual"
    )
if st.session_state.get("_last_report_lang") != chosen_report_lang:
    st.session_state["_last_report_lang"] = chosen_report_lang
    st.session_state["report_mode_select"] = (
        "Full Translated Report" if (chosen_report_lang != "English" or has_indic_bundle) else "Bilingual"
    )
    st.session_state["report_translate_everything"] = (chosen_report_lang != "English" or has_indic_bundle)
    st.session_state["report_use_neural"] = (chosen_report_lang != "English" or has_indic_bundle)

report_mode = c_f3.selectbox(
    "Language mode",
    ["Full Translated Report", "Bilingual", "Original-language"],
    key="report_mode_select",
)
active_mode = report_mode or ("Full Translated Report" if (chosen_report_lang != "English" or has_indic_bundle) else "Bilingual")
translate_everything = c_f4.checkbox("Translate all text", key="report_translate_everything")
use_neural_pdf = st.session_state.get("report_use_neural", chosen_report_lang != "English" or has_indic_bundle)

st.space("small")

# =====================================================================
# OPTIMISED NON-OVERLAPPING ANALYSIS SECTIONS + TOOLS + BOTTOM EXPORTS
# =====================================================================
tab_dossier, tab_suit, tab_evidence, tab_exports = st.tabs(
    [
        f"Key Analysis Sections ({len(opt_sections)})",
        "Closing Costs & Requisition",
        "Evidence & Audit",
        "Exports",
    ]
)

with tab_dossier:
    oc1, oc2, oc3 = st.columns([1.6, 0.85, 1.05], vertical_alignment="bottom")
    toc_jump = oc1.selectbox(
        "Filter Section",
        options=[0] + [s["section_number"] for s in opt_sections],
        index=0,
        format_func=lambda n: f"All {len(opt_sections)} Core Sections" if n == 0 else f"{n}. {next(s['title'] for s in opt_sections if s['section_number'] == n)}",
        key="rep_toc_jump",
    )
    expand_all_sec = oc2.checkbox("Expand all", value=False, key="rep_expand_all")
    rep_sync_doc = oc3.checkbox("Show Document (55/45)", value=False, key="rep_show_sync_doc")

    if rep_sync_doc:
        rep_doc_col, rep_sec_col = st.columns([1.22, 1.0], gap="large")
        with rep_doc_col:
            render_synchronized_document_viewer(session_res, key_prefix="rep_dossier_sync")
    else:
        rep_sec_col = st.container()

    with rep_sec_col:
        q_l = dossier_query.strip().lower()
        rendered_any = False
        for sec in opt_sections:
            if not q_l and toc_jump != 0 and sec["section_number"] != toc_jump:
                continue
            sec_tables = sec.get("tables") or ([{"title": sec["title"], "rows": sec.get("table_rows") or []}] if sec.get("table_rows") else [])
            blob = " ".join([sec["title"], sec.get("summary", "")]).lower()
            if q_l and q_l not in blob and not any(q_l in str(r).lower() for tb in sec_tables for r in tb.get("rows", [])):
                continue
            rendered_any = True
            is_open = bool(expand_all_sec or (sec["section_number"] == toc_jump) or (toc_jump == 0 and sec["section_number"] in {1, 7}) or q_l)
            do_tr_sec = (chosen_report_lang != "English" or has_indic_bundle) and active_mode != "Original-language"
            raw_hdr = f"{sec['section_number']}. {sec['title']}"
            sec_title_ui = (
                translate_for_ui(raw_hdr, chosen_report_lang, translate_everything=translate_everything, use_neural=use_neural_pdf)
                if do_tr_sec
                else raw_hdr
            )
            sec_sum_ui = (
                translate_for_ui(sec["summary"], chosen_report_lang, translate_everything=translate_everything, use_neural=use_neural_pdf)
                if do_tr_sec
                else sec["summary"]
            )
            with st.expander(sec_title_ui, expanded=is_open):
                if sec.get("is_master_section") and sec.get("master_highlight"):
                    hl_disp = _html.escape(str(sec["master_highlight"]).replace("**", ""))
                    st.html(
                        f"<div style='background:linear-gradient(135deg,#CFEAE0 0%,#F4F8FA 100%);"
                        f"border:1.5px solid #2F4A63;border-left:6px solid #131B2B;border-radius:10px;"
                        f"padding:0.75rem 1rem;margin-bottom:0.55rem;color:#131B2B;font-weight:600;font-size:0.98rem;'>"
                        f"{hl_disp}</div>"
                    )
                concept_k = str(sec.get("concept_key") or "")
                if concept_k:
                    st.html(
                        render_nlp_tooltip_html(
                            concept_k,
                            heading_html=f"<span style='font-size:0.95rem;color:#2F4A63;'>{_html.escape(sec_sum_ui or sec_title_ui)}</span>",
                        )
                    )
                elif sec_sum_ui:
                    st.caption(sec_sum_ui)
                tl_f = dossier.get("timeline_forensics") or {}
                if sec.get("show_chain_svg") and tl_f.get("chain_svg"):
                    st.html(f"<div style='margin:0.25rem 0 0.7rem 0;'>{tl_f['chain_svg']}</div>")
                for tb in sec_tables:
                    rows = tb.get("rows") or []
                    if not rows:
                        continue
                    tb_title = str(tb.get("title", sec["title"]))
                    disp_rows = (
                        translate_table_rows(rows[:60], chosen_report_lang, translate_everything=translate_everything, use_neural=use_neural_pdf)
                        if do_tr_sec
                        else rows[:60]
                    )
                    _render_scrollable_sheet(disp_rows, tb_title)
        if not rendered_any:
            st.info(f"No sections matched search query `{dossier_query}`.")

    # Bottom Download Strip ("at last only" after reading the 10 sections)
    st.space("small")
    with st.container(border=True):
        st.markdown("**Download Complete 7-Section Master Report & Evidence Bundle**")
        _bot_pdf_key = (
            "pdf-7sec-v2",
            dossier["investigation_id"],
            next_version,
            len(session_res.documents),
            comp["pages_analysed"],
            len(lawyer_reviews),
            active_mode,
            chosen_report_lang,
            bool(translate_everything),
            tuple(sorted(user_overrides.items())),
        )
        if st.session_state.get("_pm_bottom_pdf_key") != _bot_pdf_key:
            try:
                st.session_state["_pm_bottom_pdf_bytes"] = generate_pdf_report(
                    session_res,
                    report_mode=active_mode,
                    report_version=next_version,
                    lawyer_reviews=lawyer_reviews,
                    translate_numerals=translate_everything,
                    use_neural_translation=use_neural_pdf,
                    translate_everything=translate_everything,
                    dossier=dossier,
                )
                st.session_state["_pm_bottom_pdf_key"] = _bot_pdf_key
            except Exception:
                st.session_state["_pm_bottom_pdf_bytes"] = b""
        bot_pdf_bytes = st.session_state.get("_pm_bottom_pdf_bytes") or b""
        b1, b2, b3, b4 = st.columns(4)
        b1.download_button(
            f"Download PDF (v{next_version})",
            data=bot_pdf_bytes,
            file_name=f"property_mate_master_7sec_{dossier['investigation_id']}_v{next_version}.pdf",
            mime="application/pdf",
            type="primary",
            disabled=not bot_pdf_bytes,
            width="stretch",
            key="bottom_quick_pdf_dl",
        )
        b2.download_button(
            "Excel Register (.xlsx)",
            data=export_evidence_register_xlsx(dossier),
            file_name=f"property_mate_evidence_{dossier['investigation_id']}_v{next_version}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            width="stretch",
            key="bottom_quick_xlsx_dl",
        )
        b3.download_button(
            "Web Report (.html)",
            data=export_report_html(dossier),
            file_name=f"property_mate_master_7sec_{dossier['investigation_id']}_v{next_version}.html",
            mime="text/html",
            width="stretch",
            key="bottom_quick_html_dl",
        )
        b4.download_button(
            "JSON Data (.json)",
            data=export_report_json(dossier),
            file_name=f"property_mate_report_{dossier['investigation_id']}.json",
            mime="application/json",
            width="stretch",
            key="bottom_quick_json_dl",
        )

with tab_suit:
    st.subheader("Statutory Closing Costs, Stamp Duty & Tax Clearance")
    sc_base = dossier.get("statutory_costs") or compute_statutory_closing_costs(
        consideration_raw=str(ex.get("consideration_amount", "")),
        state_regime=dossier["state_regime"],
        property_type=dossier["property_classification"],
    )
    sc_c1, sc_c2 = st.columns([1.4, 1.0], vertical_alignment="bottom")
    custom_amt = sc_c1.text_input(
        "Deal Consideration (auto-extracted; override to test another price)",
        value=str(int(sc_base["consideration_inr"])) if sc_base.get("consideration_inr") else str(ex.get("consideration_amount", "")),
        key="rep_custom_consideration",
    )
    calc_costs = compute_statutory_closing_costs(
        consideration_raw=custom_amt,
        state_regime=dossier["state_regime"],
        property_type=dossier["property_classification"],
    )
    sc_c2.caption(calc_costs["statutory_basis"])
    if calc_costs["consideration_inr"] > 0:
        m_a, m_b, m_c, m_d = st.columns(4)
        m_a.metric("Stamp Duty Est.", f"Rs. {calc_costs['stamp_duty_inr']:,.0f}", border=True, height="stretch")
        m_b.metric("Registration Fee", f"Rs. {calc_costs['registration_fee_inr']:,.0f}", border=True, height="stretch")
        m_c.metric("1% TDS Sec. 194-IA", f"Rs. {calc_costs['tds_194ia_inr']:,.0f}" if calc_costs["tds_applicable"] else "Not Required (<50L)", border=True, height="stretch")
        m_d.metric("Govt Closing Total", f"Rs. {calc_costs['estimated_total_govt_outflow_inr']:,.0f}", border=True, height="stretch")
    for sc_note in calc_costs.get("notes", []):
        st.info(sc_note, icon=":material/account_balance:")

    st.subheader("6-Language Buyer Legal Requisition & Demand Notice")
    req_lang = st.selectbox("Notice language", SUPPORTED_LANGUAGES, index=safe_language_index(chosen_report_lang), key="rep_req_lang")
    req_notice = generate_seller_legal_requisition(dossier, target_language=req_lang, use_neural=(req_lang != "English"))
    st.text_area("Drafted Legal Notice (Buyer to Seller)", value=req_notice, height=230, key="rep_req_preview")

    st.subheader("Buyer Closing Clearance Plan")
    sec15_tbl = next(
        (s.get("table_rows") for s in sections_10 if s.get("section_number") in {15, 10} and "CLOSING" in str(s.get("title", "")).upper()),
        None,
    )
    if sec15_tbl:
        _render_scrollable_sheet(sec15_tbl, "Buyer Closing Protocol & Legal Clearance Roadmap")

with tab_evidence:
    ev_doc_col, ev_right = st.columns([1.22, 1.0], gap="large")
    with ev_doc_col:
        render_synchronized_document_viewer(session_res, key_prefix="rep_ev_sync")

    with ev_right:
        with st.container(border=True):
            st.html(render_nlp_tooltip_html("evidence_citation", heading_html="<span style='font-size:1.22rem;font-weight:600;color:#131B2B;'>Live Evidence Trace Inspector</span>"))
            st.caption("Select an Evidence ID to view its verbatim passage and highlight the source on the document at left.")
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
                st.badge(f"{ev['evidence_type']} · Verified Source", color="green")
                st.markdown(f"**Finding Ref:** `{ev['finding_id']}` · **Status:** `{ev['verification_status']}`")
                st.markdown(f"**Source:** `{ev['source_document']}` (Page `{ev['page_number']}`)")
                st.code(ev["exact_passage"], language="text")
                b_ev1, b_ev2 = st.columns(2)
                if b_ev1.button(
                    f"Highlight Page {ev['page_number']}",
                    type="primary",
                    icon=":material/center_focus_strong:",
                    width="stretch",
                    key="rep_ev_sync_btn",
                ):
                    set_viewer_highlight(
                        doc_index=int(ev.get("doc_index", 0)),
                        page_number=int(ev.get("page_number", 1)),
                        label=f"{ev['evidence_id']}: {ev['related_entity']}",
                        target_text=str(ev.get("exact_passage", ""))[:80],
                        role="selected",
                    )
                    st.rerun()
                if b_ev2.button(
                    f"Open Full Workspace",
                    icon=":material/open_in_new:",
                    width="stretch",
                    key="rep_ev_jump_btn",
                ):
                    set_viewer_highlight(
                        doc_index=int(ev.get("doc_index", 0)),
                        page_number=int(ev.get("page_number", 1)),
                        label=f"{ev['evidence_id']}: {ev['related_entity']}",
                        target_text=str(ev.get("exact_passage", ""))[:80],
                        role="selected",
                    )
                    st.switch_page("app_pages/document_analysis.py")
            else:
                st.info("No evidence records match active search filter.")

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

with tab_exports:
    st.subheader("Export Complete 7-Section Master Dossier & Reference Bundle")
    export_sec_nums = st.multiselect(
        "Filter 15-Section Reference Appendix (all 7 Master Sections + Section 7 Verdict always included)",
        options=[s["section_number"] for s in sections_10],
        default=[s["section_number"] for s in sections_10],
        format_func=lambda n: f"SEC-{n:02d}",
        key="rep_pdf_sec_select",
    )
    with st.spinner(f"Building {active_mode} 7-Section Master PDF Dossier..."):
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
        st.success(f"Master Exports Ready · PDF ({len(pdf_bytes) // 1024} KB) · Investigation `{dossier['investigation_id']}`")

    ex1, ex2, ex3, ex4, ex5 = st.columns(5)
    with ex1:
        dl = st.download_button(
            f"PDF (v{next_version})",
            data=pdf_bytes,
            file_name=f"property_mate_master_7sec_{dossier['investigation_id']}_v{next_version}.pdf",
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
            file_name=f"property_mate_evidence_{dossier['investigation_id']}_v{next_version}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            width="stretch",
            key="report_xlsx_dl_btn",
        )
    with ex3:
        st.download_button(
            "HTML",
            data=export_report_html(dossier),
            file_name=f"property_mate_master_7sec_{dossier['investigation_id']}_v{next_version}.html",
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
