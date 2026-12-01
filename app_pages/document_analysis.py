"""Document Intelligence — 55/45 Synchronised Original Document Viewer & Uncluttered Browser Tabs."""

from __future__ import annotations

import html as _html
import uuid
from pathlib import Path

import streamlit as st

from core.workflow_manager import reanalyze_document_from_text, refresh_session_after_corrections
from database.models import ExtractedEntity, StatusIndicator
from legal_knowledge.terminology import detect_legal_terms_in_document
from nlp.translator import SUPPORTED_LANGUAGES, evaluate_translation_quality, normalize_digits, translate_table_rows, translate_text
from utils.chatbot_ui import render_property_mate_chatbot
from utils.ui_helpers import (
    clear_viewer_highlight,
    get_user_repository,
    nlp_tooltip_plain_text,
    pick_localized_text,
    render_excel_sheet_html,
    render_nlp_tooltip_html,
    render_synchronized_document_viewer,
    safe_language_index,
    set_viewer_highlight,
    status_badge_markdown,
    translate_for_ui,
)
from validation.risk_engine import compute_property_evidence_risk_index
from validation.stamp_duty_engine import compute_statutory_closing_costs
from validation.timeline_forensics import analyze_timeline_and_timestamps, build_title_chain_svg

session_res = st.session_state.get("pm_verification_session")
if session_res is None or not session_res.documents:
    st.title("Document analysis", icon=":material/document_scanner:")
    st.info(
        "No active document analysis in this session. Upload a document or run the sample Sale Deed from **Upload & Ingest**.",
        title="No document loaded",
        icon=":material/upload_file:",
    )
    if st.button("Go to Upload & Ingest", type="primary", icon=":material/upload_file:"):
        st.switch_page("app_pages/home.py")
    st.stop()

if session_res.owner_username != st.session_state.pm_user.username:
    st.error("Access denied: this analysis belongs to another user session.")
    st.stop()

repo = get_user_repository()
low_conf_thresh = float(repo.get_setting("ocr_low_confidence_threshold", "70") or 70)

st.title("Document analysis", icon=":material/document_scanner:")

if len(session_res.documents) > 1 and session_res.relationship_warning:
    st.warning(
        session_res.relationship_warning,
        title="Unrelated documents mode",
        icon=":material/warning:",
    )

_da_doc_sig = "|".join(d.doc_id for d in session_res.documents)
if st.session_state.get("_pm_da_doc_sig") != _da_doc_sig:
    st.session_state["_pm_da_doc_sig"] = _da_doc_sig
    st.session_state["pm_active_doc_index"] = 0
    st.session_state["pm_active_page_num"] = 1
    st.session_state["da_top_doc_sel"] = 0
    st.session_state["doc_viewer_doc_sel"] = 0
    clear_viewer_highlight()

st.session_state.setdefault("pm_active_doc_index", 0)
st.session_state.setdefault("pm_active_page_num", 1)
active_doc_idx = min(max(0, int(st.session_state.get("pm_active_doc_index", 0))), len(session_res.documents) - 1)
st.session_state["pm_active_doc_index"] = active_doc_idx

# Top Active Document & Quick Translation Switcher (atomic sync across metrics, viewer & all 6 tabs)
_top_c1, _top_c2 = st.columns([2.2, 1.15], vertical_alignment="bottom")
with _top_c1:
    if len(session_res.documents) > 1:
        _top_doc_labels = [
            f"{i + 1} of {len(session_res.documents)}: {d.filename} ({d.selected_category} · {d.primary_language})"
            for i, d in enumerate(session_res.documents)
        ]
        if st.session_state.get("da_top_doc_sel") != active_doc_idx:
            st.session_state["da_top_doc_sel"] = active_doc_idx

        def _on_top_doc_change() -> None:
            new_i = min(max(0, int(st.session_state.get("da_top_doc_sel", 0) or 0)), len(session_res.documents) - 1)
            st.session_state["pm_active_doc_index"] = new_i
            st.session_state["doc_viewer_doc_sel"] = new_i
            st.session_state["pm_active_page_num"] = 1
            clear_viewer_highlight()

        st.selectbox(
            f"Active Document ({len(session_res.documents)} uploaded)",
            options=range(len(session_res.documents)),
            format_func=lambda idx: _top_doc_labels[idx],
            key="da_top_doc_sel",
            on_change=_on_top_doc_change,
        )
    else:
        _single = session_res.documents[0]
        st.caption(f"Active Document: **{_single.filename}** ({_single.selected_category} · {_single.primary_language})")

with _top_c2:
    _cur_pref = st.session_state.get("pm_preferred_language", "English")
    if st.session_state.get("da_display_lang") != _cur_pref:
        st.session_state["da_display_lang"] = _cur_pref if _cur_pref in SUPPORTED_LANGUAGES else "English"

    def _on_da_lang_change() -> None:
        picked_l = st.session_state.get("da_display_lang", "English")
        st.session_state["pm_preferred_language"] = picked_l
        active_d = session_res.documents[min(max(0, int(st.session_state.get("pm_active_doc_index", 0))), len(session_res.documents) - 1)]
        st.session_state[f"doc_full_tr_lang_{active_d.doc_id}"] = picked_l
        st.session_state[f"_last_doc_tr_lang_{active_d.doc_id}"] = picked_l
        st.session_state[f"doc_full_tr_nums_{active_d.doc_id}"] = True

    st.selectbox(
        "Display & Translate Language",
        SUPPORTED_LANGUAGES,
        index=safe_language_index(_cur_pref),
        key="da_display_lang",
        on_change=_on_da_lang_change,
    )

preferred_lang = st.session_state.get("pm_preferred_language", "English")
active_doc_idx = min(max(0, int(st.session_state.get("pm_active_doc_index", 0))), len(session_res.documents) - 1)
doc = session_res.documents[active_doc_idx]

total_extracted_chars = sum(len((p.raw_text or "").strip()) for p in doc.pages)
if total_extracted_chars < 30:
    st.warning(
        "Very little readable text was extracted (possible scanned file without local Tesseract OCR). "
        "Open **Manual Text Edit & Re-Analysis Fallback** under the viewer to inspect or supply page text.",
        title="Scanned document text notice",
        icon=":material/document_scanner:",
    )

if not doc.category_match and not doc.category_confirmed:
    st.warning(
        f"Selected category **{doc.selected_category}**, whereas document text resembles **{doc.detected_category}**.",
        title="Document category check",
        icon=":material/warning:",
    )
    c1, c2 = st.columns(2)
    if c1.button(f"Switch to {doc.detected_category}", type="primary", key=f"switch_cat_{doc.doc_id}"):
        doc.selected_category = doc.detected_category
        doc.category_match = True
        doc.category_confirmed = True
        refresh_session_after_corrections(session_res)
        st.rerun()
    if c2.button(f"Keep {doc.selected_category}", key=f"keep_cat_{doc.doc_id}"):
        doc.category_confirmed = True
        st.rerun()

party_roles = {"Seller", "Buyer", "Previous owner", "Witness"}
party_ents = [e for e in doc.entities if e.entity_type in party_roles]
land_ents = [e for e in doc.entities if e.entity_type not in party_roles]
risk_idx = session_res.risk_index or compute_property_evidence_risk_index(session_res)

# Compact Single-Row Summary Metrics (preserved keys/labels without noise)
metric_grid = st.grid(5, min_column_width=240, gap="small")
metric_grid.metric("Document type", doc.selected_category, delta=doc.primary_language, help=nlp_tooltip_plain_text("doc_classification"), border=True, height="stretch")
metric_grid.metric("People extracted", str(len(party_ents)), help=nlp_tooltip_plain_text("owner_extraction"), border=True, height="stretch")
metric_grid.metric("Survey numbers", str(len(doc.survey_numbers)), help=nlp_tooltip_plain_text("survey_extraction"), border=True, height="stretch")
metric_grid.metric("Errors / review items", str(len(doc.findings)), help=nlp_tooltip_plain_text("name_discrepancy"), border=True, height="stretch")
metric_grid.metric("Evidence Risk Profile", risk_idx.risk_band, delta=f"{len(risk_idx.factors)} signals", delta_color="inverse", help=nlp_tooltip_plain_text("suitability_scoring"), border=True, height="stretch")

st.space("small")

# =====================================================================
# SYNCHRONISED 2-COLUMN WORKSPACE: LEFT (~55% DOCUMENT) | RIGHT (~45% INFO)
# =====================================================================
viewer_col, intel_col = st.columns([1.22, 1.0], gap="large")

with viewer_col:
    doc = render_synchronized_document_viewer(
        session_res,
        key_prefix="doc_viewer",
        low_conf_thresh=low_conf_thresh,
        compact_controls=False,
    )
    active_doc_idx = min(max(0, int(st.session_state.get("pm_active_doc_index", 0))), len(session_res.documents) - 1)
    active_page_num = max(1, min(int(st.session_state.get("pm_active_page_num", 1)), max(1, doc.page_count)))
    page_obj = doc.pages[active_page_num - 1]
    party_ents = [e for e in doc.entities if e.entity_type in party_roles]
    land_ents = [e for e in doc.entities if e.entity_type not in party_roles]

    raw_exp = st.expander(
        "Manual Text Edit & Re-Analysis Fallback",
        expanded=(total_extracted_chars < 30),
        on_change="rerun",
    )
    if raw_exp.open:
        with raw_exp:
            edited_page_text = st.text_area(
                f"Page {active_page_num} text (edit or paste to re-analyse)",
                value=page_obj.raw_text,
                height=180,
                key=f"raw_txt_{doc.doc_id}_{active_page_num}",
            )
            if st.button("Re-analyse Page Text", icon=":material/refresh:", key=f"reanalyze_txt_{doc.doc_id}_{active_page_num}"):
                reanalyze_document_from_text(doc, active_page_num, edited_page_text, low_conf_threshold=low_conf_thresh)
                refresh_session_after_corrections(session_res)
                st.rerun()

with intel_col:
    tr_full = preferred_lang != "English"
    doc_has_indic = (doc.primary_language != "English") or any(
        any(0x0900 <= ord(ch) <= 0x0D7F for ch in (p.raw_text or ""))
        for p in doc.pages
    ) or any(
        any(0x0900 <= ord(ch) <= 0x0D7F for ch in (e.corrected_value or e.original_value or ""))
        for e in doc.entities
    )
    need_content_tr = tr_full or doc_has_indic

    def _tl(txt: str) -> str:
        if not txt:
            return ""
        if not tr_full and txt.isascii():
            return txt
        out_txt = translate_for_ui(txt, preferred_lang, translate_everything=True, use_neural=True)
        return normalize_digits(out_txt) if not tr_full else out_txt

    tab_ownership, tab_property, tab_doc_analysis, tab_verification, tab_translate, tab_ai = st.tabs(
        [
            f"{_tl('Ownership')} ({len(party_ents)})",
            f"{_tl('Property Details')} ({len(doc.survey_numbers) + len(land_ents)})",
            _tl("Document Analysis"),
            f"{_tl('Verification')} ({len(doc.findings)})",
            _tl("Translation"),
            _tl("AI Assistant"),
        ]
    )

    # -----------------------------------------------------------------
    # TAB 1: OWNERSHIP (Parties, Joint Owners/Heirs & Timeline)
    # -----------------------------------------------------------------
    with tab_ownership:
        st.html(render_nlp_tooltip_html("owner_extraction", heading_html=f"<span style='font-size:1.12rem;font-weight:600;color:#131B2B;'>{_html.escape(_tl('Extracted Parties & Ownership'))}</span>"))
        st.caption(_tl("Facts extracted directly from document text. Click Locate to highlight the source text on the left."))
        if not party_ents:
            st.info(_tl("No Seller, Buyer, Previous owner, or Witness names were automatically matched."))
        else:
            for e in party_ents:
                val_disp = _tl(e.corrected_value or e.original_value)
                stat_lbl = "Corrected" if e.corrected_value else ("Manual" if e.correction_status == "manual_added" else "Extracted")
                with st.container(border=True):
                    r1, r2 = st.columns([3.0, 1.0], vertical_alignment="center")
                    r1.markdown(
                        f"**{_tl(e.entity_type)}:** {val_disp}  \n"
                        f"<span style='font-size:0.86rem;color:#2F4A63;'>{_tl('Page')} {e.page_number} · {stat_lbl} ({e.confidence:.0f}%)</span>",
                        unsafe_allow_html=True,
                    )
                    if r2.button(f"{_tl('Locate')} p.{e.page_number}", key=f"loc_party_{doc.doc_id}_{e.entity_id}", width="stretch"):
                        set_viewer_highlight(
                            doc_index=active_doc_idx,
                            page_number=e.page_number,
                            label=f"{e.entity_type}: {e.corrected_value or e.original_value}",
                            target_text=e.corrected_value or e.original_value,
                            role="selected",
                            entity_id=e.entity_id,
                        )
                        st.rerun()

            with st.expander(_tl("Review or Correct Party Name"), expanded=False):
                picked_p = st.selectbox(
                    _tl("Select extracted party"),
                    options=range(len(party_ents)),
                    format_func=lambda i: f"{_tl(party_ents[i].entity_type)}: {_tl(party_ents[i].original_value)} ({_tl('Page')} {party_ents[i].page_number})",
                    key=f"pick_party_{doc.doc_id}",
                )
                ent = party_ents[picked_p]
                c_p1, c_p2 = st.columns([2.2, 1.0], vertical_alignment="bottom")
                new_val = c_p1.text_input(_tl("Updated party spelling"), value=ent.corrected_value or ent.original_value, key=f"edit_ent_{ent.entity_id}")
                if c_p2.button(_tl("Save"), key=f"save_ent_{ent.entity_id}", width="stretch"):
                    ent.corrected_value = new_val.strip()
                    ent.correction_status = "edited"
                    refresh_session_after_corrections(session_res)
                    st.rerun()

        with st.expander(_tl("Add missing party manually"), expanded=False):
            with st.form(f"add_party_form_{doc.doc_id}", border=False):
                new_role = st.selectbox(_tl("Party role"), ["Seller", "Buyer", "Previous owner", "Joint owner", "Legal heir", "Witness"], key=f"add_party_role_{doc.doc_id}")
                new_name = st.text_input(_tl("Name as written in document"), key=f"add_party_name_{doc.doc_id}")
                new_page = st.number_input(_tl("Page number"), min_value=1, max_value=max(1, doc.page_count), value=1, key=f"add_party_page_{doc.doc_id}")
                if st.form_submit_button(_tl("Add Party"), icon=":material/person_add:"):
                    if new_name.strip():
                        doc.entities.append(
                            ExtractedEntity(
                                entity_id=f"ent_{uuid.uuid4().hex[:8]}",
                                entity_type=new_role,
                                original_value=new_name.strip(),
                                normalized_value=new_name.strip().lower(),
                                page_number=int(new_page),
                                confidence=100.0,
                                status=StatusIndicator.EXTRACTED_CHECKED,
                                correction_status="manual_added",
                                context_snippet="Added manually by user during review.",
                            )
                        )
                        refresh_session_after_corrections(session_res)
                        st.rerun()

        st.divider()
        st.html(render_nlp_tooltip_html("ownership_history", heading_html=f"<span style='font-size:1.2rem;font-weight:600;color:#131B2B;'>{_html.escape(_tl('Ownership Transfer Timeline'))}</span>"))
        doc_tl = analyze_timeline_and_timestamps([doc])
        st.caption(f"{_tl('Span')}: {_tl(str(doc_tl['span_summary']))}")
        chain_svg = build_title_chain_svg([doc], doc_tl)
        if chain_svg:
            st.html(chain_svg)
        if doc_tl.get("milestones"):
            for idx_m, m in enumerate(doc_tl["milestones"][:8]):
                pg_m = int(m.get("page", 1))
                with st.container(border=True):
                    mc1, mc2 = st.columns([3.0, 1.0], vertical_alignment="center")
                    mc1.markdown(
                        f"**{_tl(str(m.get('date', '-')))}** · {_tl(str(m.get('event_type', '-')))}  \n"
                        f"<span style='font-size:0.86rem;color:#2F4A63;'>{_tl('Parties')}: {_tl(str(m.get('parties', '-')))} · {_tl(str(m.get('gap_label', '')))}</span>",
                        unsafe_allow_html=True,
                    )
                    if mc2.button(f"{_tl('Locate')} p.{pg_m}", key=f"loc_tl_{doc.doc_id}_{idx_m}", width="stretch"):
                        set_viewer_highlight(
                            doc_index=active_doc_idx,
                            page_number=pg_m,
                            label=f"Timeline Event ({m.get('date', '')})",
                            target_text=str(m.get("date", "")),
                            role="selected",
                        )
                        st.rerun()
        else:
            st.caption(_tl("No dated ownership milestones extracted in this document."))

    # -----------------------------------------------------------------
    # TAB 2: PROPERTY DETAILS (Surveys, Subdivisions, Address, Area, Khata)
    # -----------------------------------------------------------------
    with tab_property:
        st.html(render_nlp_tooltip_html("survey_extraction", heading_html=f"<span style='font-size:1.2rem;font-weight:600;color:#131B2B;'>{_html.escape(_tl('Survey & Subdivision Numbers'))}</span>"))
        if doc.survey_numbers:
            for idx_s, sy in enumerate(doc.survey_numbers):
                with st.container(border=True):
                    sc1, sc2 = st.columns([3.0, 1.0], vertical_alignment="center")
                    sub_txt = f" · {_tl('Subdivision')}: {_tl(sy.subdivision)}" if sy.subdivision else ""
                    sc1.markdown(
                        f"**{_tl('Survey No.')}:** `{_tl(sy.normalized_number)}`{sub_txt}  \n"
                        f"<span style='font-size:0.86rem;color:#2F4A63;'>{_tl('Page')} {sy.page_number} · Verified</span>",
                        unsafe_allow_html=True,
                    )
                    if sc2.button(f"{_tl('Locate')} p.{sy.page_number}", key=f"loc_sy_{doc.doc_id}_{idx_s}", width="stretch"):
                        set_viewer_highlight(
                            doc_index=active_doc_idx,
                            page_number=sy.page_number,
                            label=f"Survey {sy.normalized_number}",
                            target_text=sy.normalized_number,
                            role="selected",
                            survey_id=sy.survey_id,
                        )
                        st.rerun()
        else:
            st.info(_tl("No survey numbers were detected automatically in this document."))

        if land_ents:
            st.html(render_nlp_tooltip_html("property_schedule", heading_html=f"<span style='font-size:1.2rem;font-weight:600;color:#131B2B;'>{_html.escape(_tl('Address, Area & Boundaries'))}</span>"))
            for e in land_ents:
                val_str = _tl(e.corrected_value or e.original_value)
                with st.container(border=True):
                    lc1, lc2 = st.columns([3.0, 1.0], vertical_alignment="center")
                    lc1.markdown(
                        f"**{_tl(e.entity_type)}:** {val_str}  \n"
                        f"<span style='font-size:0.86rem;color:#2F4A63;'>{_tl('Page')} {e.page_number} · {e.confidence:.0f}%</span>",
                        unsafe_allow_html=True,
                    )
                    if lc2.button(f"{_tl('Locate')} p.{e.page_number}", key=f"loc_land_{doc.doc_id}_{e.entity_id}", width="stretch"):
                        set_viewer_highlight(
                            doc_index=active_doc_idx,
                            page_number=e.page_number,
                            label=f"{e.entity_type}: {e.corrected_value or e.original_value}",
                            target_text=e.corrected_value or e.original_value,
                            role="selected",
                            entity_id=e.entity_id,
                        )
                        st.rerun()

            with st.expander(_tl("Correct Property Field"), expanded=False):
                l_idx = st.selectbox(
                    _tl("Choose field"),
                    options=range(len(land_ents)),
                    format_func=lambda i: f"{_tl(land_ents[i].entity_type)}: {_tl(land_ents[i].corrected_value or land_ents[i].original_value)}",
                    key=f"pick_land_{doc.doc_id}",
                )
                l_ent = land_ents[l_idx]
                l_in, l_btn = st.columns([2.2, 1.0], vertical_alignment="bottom")
                edited_land = l_in.text_input(_tl("Corrected value"), value=l_ent.corrected_value or l_ent.original_value, key=f"edit_land_{l_ent.entity_id}")
                if l_btn.button(_tl("Save"), key=f"save_land_{l_ent.entity_id}", width="stretch"):
                    l_ent.corrected_value = edited_land.strip()
                    l_ent.correction_status = "edited"
                    refresh_session_after_corrections(session_res)
                    st.rerun()

        st.html(render_nlp_tooltip_html("khata_lookup", heading_html=f"<span style='font-size:1.2rem;font-weight:600;color:#131B2B;'>{_html.escape(_tl('Khata Information'))}</span>"))
        if doc.khata_analysis:
            with st.container(border=True):
                st.markdown(f"{status_badge_markdown(StatusIndicator.EXPLANATION)} **{_tl(doc.khata_analysis.khata_type_detected or 'Khata Record')}**")
                if doc.khata_analysis.khata_number:
                    kc1, kc2 = st.columns([3.0, 1.0], vertical_alignment="center")
                    kc1.markdown(f"**{_tl('Khata Number')}:** `{_tl(doc.khata_analysis.khata_number)}`")
                    if kc2.button(_tl("Locate"), key=f"loc_khata_{doc.doc_id}", width="stretch"):
                        set_viewer_highlight(
                            doc_index=active_doc_idx,
                            page_number=1,
                            label=f"Khata {doc.khata_analysis.khata_number}",
                            target_text=doc.khata_analysis.khata_number,
                            role="selected",
                        )
                        st.rerun()
                st.markdown(
                    pick_localized_text(
                        preferred_lang,
                        doc.khata_analysis.explanation,
                        doc.khata_analysis.kannada_explanation,
                        doc.khata_analysis.hindi_explanation,
                        doc.khata_analysis.tamil_explanation,
                        doc.khata_analysis.telugu_explanation,
                        doc.khata_analysis.malayalam_explanation,
                    )
                )
                st.warning(_tl(doc.khata_analysis.critical_rule_note), title=_tl("Critical legal rule"), icon=":material/gavel:")
        else:
            st.info(_tl("No Khata details detected in this file."))

    # -----------------------------------------------------------------
    # TAB 3: DOCUMENT ANALYSIS (Deed Type, Clauses, Sections & Legal Terms)
    # -----------------------------------------------------------------
    with tab_doc_analysis:
        st.html(render_nlp_tooltip_html("deed_explanation", heading_html=f"<span style='font-size:1.2rem;font-weight:600;color:#131B2B;'>{_html.escape(_tl('Detected Document Type & Meaning'))}</span>"))
        if doc.deed_analysis:
            with st.container(border=True):
                st.markdown(f"{status_badge_markdown(StatusIndicator.EXPLANATION)} **{_tl(doc.deed_analysis.deed_type)}**")
                st.markdown(
                    pick_localized_text(
                        preferred_lang,
                        doc.deed_analysis.purpose_explanation,
                        doc.deed_analysis.kannada_explanation,
                        doc.deed_analysis.hindi_explanation,
                        doc.deed_analysis.tamil_explanation,
                        doc.deed_analysis.telugu_explanation,
                        doc.deed_analysis.malayalam_explanation,
                    )
                )
            if doc.clauses:
                st.html(render_nlp_tooltip_html("clause_matching", heading_html=f"<span style='font-size:1.15rem;font-weight:600;color:#131B2B;'>{_html.escape(_tl('Key Legal Clauses'))}</span>"))
                for cl in doc.clauses:
                    with st.container(border=True):
                        cc1, cc2 = st.columns([3.0, 1.0], vertical_alignment="center")
                        cc1.markdown(
                            f"**{_tl(cl.clause_type)}** · {_tl('Page')} {cl.page_number}  \n"
                            f"<span style='font-size:0.86rem;color:#2F4A63;'>{_tl((cl.explanation or cl.snippet)[:160])}</span>",
                            unsafe_allow_html=True,
                        )
                        if cc2.button(f"{_tl('Locate')} p.{cl.page_number}", key=f"loc_cl_{doc.doc_id}_{cl.clause_id}", width="stretch"):
                            set_viewer_highlight(
                                doc_index=active_doc_idx,
                                page_number=cl.page_number,
                                label=cl.clause_type,
                                target_text=cl.snippet[:90],
                                role="context",
                                clause_id=cl.clause_id,
                            )
                            st.rerun()
            with st.expander(_tl("General Rights & Obligations Note"), expanded=False):
                for clause in doc.deed_analysis.important_clauses:
                    st.markdown(f"- **{_tl('Clause')}:** {_tl(clause)}")
                for ro in doc.deed_analysis.rights_and_obligations:
                    st.markdown(f"- **{_tl('Obligation')}:** {_tl(ro)}")

        st.html(render_nlp_tooltip_html("statutory_lookup", heading_html=f"<span style='font-size:1.15rem;font-weight:600;color:#131B2B;'>{_html.escape(_tl('Statutory References & Terminology'))}</span>"))
        if not doc.legal_sections:
            st.caption(_tl("No explicit statutory section citations detected in this document."))
        for idx_ls, ls in enumerate(doc.legal_sections):
            with st.container(border=True):
                title = f"Section {ls.section_number} — {ls.act_name}" if ls.act_name else f"Section {ls.section_number} — Act unspecified"
                lc1, lc2 = st.columns([3.0, 1.0], vertical_alignment="center")
                lc1.markdown(f"{status_badge_markdown(StatusIndicator.EXPLANATION if ls.act_name else StatusIndicator.REVIEW_REQUIRED)} **{_tl(title)}** ({_tl('Page')} {ls.page_number})")
                if lc2.button(f"{_tl('Locate')} p.{ls.page_number}", key=f"loc_ls_{doc.doc_id}_{idx_ls}", width="stretch"):
                    set_viewer_highlight(
                        doc_index=active_doc_idx,
                        page_number=ls.page_number,
                        label=f"Section {ls.section_number}",
                        target_text=f"Section {ls.section_number}",
                        role="context",
                    )
                    st.rerun()
                with st.expander(_tl("Read legal explanation"), expanded=False):
                    st.markdown(
                        pick_localized_text(
                            preferred_lang,
                            ls.plain_english_meaning,
                            ls.kannada_explanation,
                            ls.hindi_explanation,
                            ls.tamil_explanation,
                            ls.telugu_explanation,
                            ls.malayalam_explanation,
                        )
                    )
                    st.caption(_tl(ls.reason_in_document))

        detected_terms = detect_legal_terms_in_document(doc.pages)
        if detected_terms:
            with st.expander(_tl("Legal Terminology Glossary"), expanded=False):
                for term in detected_terms:
                    st.markdown(f"- **{_tl(term['term'])}:** {pick_localized_text(preferred_lang, term['en'], term.get('kn'), term.get('hi'), term.get('ta'), term.get('te'), term.get('ml'))}")

    # -----------------------------------------------------------------
    # TAB 4: VERIFICATION (Discrepancies, Cross-Doc Comparisons & Timestamps)
    # -----------------------------------------------------------------
    with tab_verification:
        st.html(render_nlp_tooltip_html("name_discrepancy", heading_html=f"<span style='font-size:1.15rem;font-weight:600;color:#131B2B;'>{_html.escape(_tl('Discrepancy & Verification Checks'))}</span>"))
        st.caption(_tl("Clearly distinguishes automated discrepancies (Red) from review-required checks (Yellow)."))
        if session_res.cross_document_findings:
            st.html(render_nlp_tooltip_html("cross_doc_verification", heading_html=f"<strong style='color:#131B2B;'>{_html.escape(_tl('Cross-Document Comparison Results'))}</strong>"))
            for idx_cf, cf in enumerate(session_res.cross_document_findings):
                st.markdown(f"{status_badge_markdown(cf.status)} **{_tl(cf.identifier_type)}:** {_tl(cf.summary)}")

        if not doc.findings:
            st.success(_tl("Zero document-level discrepancy or missing-field flags detected."), icon=":material/check_circle:")
        else:
            ordered_findings = sorted(
                doc.findings,
                key=lambda x: (
                    0 if x.severity == StatusIndicator.POTENTIAL_ERROR else (1 if x.finding_type != "missing_field" else 2),
                    x.page_number,
                ),
            )
            for finding in ordered_findings:
                is_err = finding.severity == StatusIndicator.POTENTIAL_ERROR
                role_color = "discrepancy" if is_err else "uncertain"
                with st.container(border=True):
                    st.markdown(
                        f"{status_badge_markdown(finding.severity)} **{_tl(finding.field_name)}** "
                        f"· `{finding.discrepancy_classification or finding.finding_type}` · **{_tl('Page')} {finding.page_number}**"
                    )
                    st.markdown(
                        f"**{_tl('Value')}:** `{_tl(finding.extracted_text)}`"
                        + (f" · **{_tl('Expected / Ref')}:** `{_tl(finding.reference_text)}`" if finding.reference_text else "")
                    )
                    st.caption(_tl(finding.explanation))
                    b1, b2, b3 = st.columns(3)
                    if b1.button(f"{_tl('Highlight')} p.{finding.page_number}", key=f"jmp_{finding.finding_id}", width="stretch"):
                        set_viewer_highlight(
                            doc_index=active_doc_idx,
                            page_number=finding.page_number,
                            label=f"{finding.field_name}: {finding.extracted_text[:28]}",
                            target_text=finding.extracted_text,
                            role=role_color,
                            finding_id=finding.finding_id,
                        )
                        st.rerun()
                    if b2.button(_tl("Confirm"), key=f"acc_{finding.finding_id}", width="stretch"):
                        finding.resolution = "accepted"
                        refresh_session_after_corrections(session_res)
                        st.rerun()
                    if b3.button(_tl("Dismiss"), key=f"rej_{finding.finding_id}", width="stretch"):
                        finding.resolution = "rejected"
                        refresh_session_after_corrections(session_res)
                        st.rerun()

        with st.expander(_tl("Technical Timestamps, Seals & Stamp Estimate"), expanded=False):
            doc_tl_v = analyze_timeline_and_timestamps([doc])
            ts_row = (doc_tl_v.get("timestamps") or [None])[0]
            if ts_row:
                st.markdown(f"- **Execution Date:** {ts_row['execution_date']} | **Registration Date:** {ts_row['registration_date']}")
                st.markdown(f"- **Sec. 23 Check:** {ts_row['statutory_status']}")
            sha_disp = doc.integrity.sha256_hex[:20] + "..." if doc.integrity else "Computed in session"
            cons_ent = next((e.corrected_value or e.original_value for e in doc.entities if e.entity_type == "Sale consideration"), "")
            doc_costs = compute_statutory_closing_costs(consideration_raw=cons_ent, state_regime="Karnataka", property_type=doc.selected_category)
            st.markdown(f"- **SHA-256 Digest:** `{sha_disp}`")
            if doc_costs["estimated_total_govt_outflow_inr"] > 0:
                st.markdown(f"- **Estimated Stamp + Reg Fee:** Rs. {doc_costs['estimated_total_govt_outflow_inr']:,.0f}")

    # -----------------------------------------------------------------
    # TAB 5: TRANSLATION (Fast Cached Complete Multi-Language Translation)
    # -----------------------------------------------------------------
    with tab_translate:
        st.html(render_nlp_tooltip_html("multilingual_translation", heading_html=f"<span style='font-size:1.2rem;font-weight:600;color:#131B2B;'>{_html.escape(_tl('Full Translated Document Text'))}</span>"))
        tr_c1, tr_c2, tr_c3 = st.columns([1.3, 1.25, 0.95], vertical_alignment="bottom")
        doc_lang_key = f"doc_full_tr_lang_{doc.doc_id}"
        pref_sync_key = f"_pref_sync_tr_{doc.doc_id}"
        if st.session_state.get(pref_sync_key) != preferred_lang:
            st.session_state[pref_sync_key] = preferred_lang
            st.session_state[doc_lang_key] = preferred_lang
        doc_tr_lang = tr_c1.selectbox(
            _tl("Translate document into"),
            SUPPORTED_LANGUAGES,
            index=safe_language_index(st.session_state.get(doc_lang_key, preferred_lang)),
            key=doc_lang_key,
        )
        last_tr_key = f"_last_doc_tr_lang_{doc.doc_id}"
        nums_key = f"doc_full_tr_nums_{doc.doc_id}"
        default_tr_all = (doc_tr_lang != doc.primary_language) or doc_has_indic
        if st.session_state.get(last_tr_key) != doc_tr_lang:
            st.session_state[last_tr_key] = doc_tr_lang
            st.session_state[nums_key] = default_tr_all
        doc_tr_all = tr_c2.checkbox(_tl("Translate everything (names, dates, numerals)"), key=nums_key)
        active_pg_only = tr_c3.checkbox(
            _tl("Current page only"),
            value=(len(doc.pages) > 6),
            key=f"doc_tr_cur_pg_{doc.doc_id}",
        )
        prot_list = [e.corrected_value or e.original_value for e in doc.entities] + [s.normalized_number for s in doc.survey_numbers]
        tr_cache = st.session_state.setdefault("_pm_page_tr_cache", {})
        pages_to_render = [doc.pages[active_page_num - 1]] if active_pg_only else doc.pages
        for pg in pages_to_render:
            raw_pg = (pg.raw_text or "").strip()
            if not raw_pg:
                continue
            c_key = (doc.doc_id, pg.page_number, doc_tr_lang, bool(doc_tr_all), hash(raw_pg))
            if c_key in tr_cache:
                tr_pg, q_pg = tr_cache[c_key]
            else:
                tr_pg, _ = translate_text(
                    raw_pg,
                    target_language=doc_tr_lang,
                    protect_identifiers=not doc_tr_all,
                    translate_numerals=doc_tr_all,
                    protected_values=prot_list if not doc_tr_all else None,
                    use_neural_translation=True,
                    transliterate_remaining_latin=doc_tr_all,
                )
                q_pg = evaluate_translation_quality(raw_pg, tr_pg, doc_tr_lang, protect_identifiers=not doc_tr_all)
                tr_cache[c_key] = (tr_pg, q_pg)
            verif_lbl = _tl("Verified Script Output") if q_pg.get("passed_99_threshold") else _tl("Translated Output")
            with st.container(border=True):
                st.markdown(f"**{_tl('Page')} {pg.page_number} — {doc_tr_lang}** · :green-badge[{verif_lbl}]")
                st.text(tr_pg)
                with st.expander(_tl("Compare original extracted page text"), expanded=False):
                    st.text(raw_pg)

    # -----------------------------------------------------------------
    # TAB 6: AI ASSISTANT (Preserved Chatbot)
    # -----------------------------------------------------------------
    with tab_ai:
        st.html(render_nlp_tooltip_html("hybrid_rag_assistant", heading_html=f"<span style='font-size:1.08rem;font-weight:600;color:#131B2B;'>{_html.escape(_tl('Property-Mate Document Q&A'))}</span>"))
        render_property_mate_chatbot(
            session_res,
            preferred_lang=preferred_lang,
            key_prefix="analysis_chat",
            max_visible_messages=5,
        )

    if st.button(_tl("Open Complete Intelligence Report"), type="primary", icon=":material/picture_as_pdf:", width="stretch", key="analysis_to_report_btn"):
        st.switch_page("app_pages/analysis_report.py")
