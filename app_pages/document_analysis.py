"""5. Document Intelligence — Spacious Legal Viewer, Live 3D Evidence Graph & Structured Extraction."""

from __future__ import annotations

import uuid
from pathlib import Path

import pandas as pd
import streamlit as st

from components.property_map import render_interactive_property_map_html
from core.workflow_manager import reanalyze_document_from_text, refresh_session_after_corrections
from database.models import BoundingBox, ExtractedEntity, StatusIndicator
from legal_knowledge.terminology import detect_legal_terms_in_document
from nlp.translator import SUPPORTED_LANGUAGES, evaluate_translation_quality, translate_table_rows, translate_text
from ocr.bounding_boxes import render_annotated_page
from reporting.annotation_manager import EVENT_BUCKET_META, get_page_annotations
from utils.chatbot_ui import render_property_mate_chatbot
from utils.ui_helpers import get_user_repository, pick_localized_text, status_badge_markdown, translate_for_ui
from validation.chronology_builder import build_chronology
from validation.feasibility_engine import evaluate_property_buy_feasibility
from validation.risk_engine import compute_property_evidence_risk_index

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
preferred_lang = st.session_state.get("pm_preferred_language", "English")
low_conf_thresh = float(repo.get_setting("ocr_low_confidence_threshold", "70") or 70)

st.title("Document analysis", icon=":material/document_scanner:")

# Multi-document selector & relationship status
if len(session_res.documents) > 1:
    if session_res.relationship_warning:
        st.warning(
            session_res.relationship_warning,
            title="Unrelated documents mode",
            icon=":material/warning:",
        )
    elif session_res.cross_document_findings:
        with st.expander("Cross-document property identifier verification summary", expanded=True):
            for cf in session_res.cross_document_findings:
                st.markdown(f"{status_badge_markdown(cf.status)} **{cf.identifier_type}:** {cf.summary}")

    st.session_state.setdefault("pm_active_doc_index", 0)
    st.session_state.setdefault("pm_active_page_num", 1)
    doc_names = [f"{i + 1}. {d.filename} ({d.selected_category})" for i, d in enumerate(session_res.documents)]
    chosen_doc = st.selectbox(
        "Active workspace document",
        options=range(len(doc_names)),
        format_func=lambda idx: doc_names[idx],
        index=min(st.session_state.pm_active_doc_index, len(doc_names) - 1),
        key="analysis_doc_selector",
    )
    if chosen_doc != st.session_state.pm_active_doc_index:
        st.session_state.pm_active_doc_index = chosen_doc
        st.session_state.pm_active_page_num = 1

doc = session_res.documents[min(st.session_state.pm_active_doc_index, len(session_res.documents) - 1)]

total_extracted_chars = sum(len((p.raw_text or "").strip()) for p in doc.pages)
if total_extracted_chars < 30:
    st.warning(
        "Very little readable text was extracted (possible scanned file without local Tesseract OCR). "
        "Open **Search, Zoom & Manual Text Fallback** under the viewer to inspect or supply page text.",
        title="Scanned document text notice",
        icon=":material/document_scanner:",
    )

if not doc.category_match and not doc.category_confirmed:
    st.warning(
        f"Selected category **{doc.selected_category}**, whereas document text resembles **{doc.detected_category}** ({doc.category_confidence:.0%}).",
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

# Crisp Top KPI Strip (preserved test keys/labels)
metric_grid = st.grid(5, min_column_width=280, gap="small")
metric_grid.metric("Document type", doc.selected_category, delta=f"{doc.category_confidence:.0%} · {doc.primary_language}", border=True, height="stretch")
metric_grid.metric("People extracted", str(len(party_ents)), border=True, height="stretch")
metric_grid.metric("Survey numbers", str(len(doc.survey_numbers)), border=True, height="stretch")
metric_grid.metric("Errors / review items", str(len(doc.findings)), border=True, height="stretch")
metric_grid.metric("Evidence Risk Index", f"{risk_idx.overall_score:.0f}/100", delta=risk_idx.risk_band, delta_color="inverse", border=True, height="stretch")

st.space("small")

# COMPACT BUY-FEASIBILITY & INTERACTIVE GEOSPATIAL PROPERTY MAP (Replaces Graph Section)
feas_doc = evaluate_property_buy_feasibility(session_res)
band_cls = str(feas_doc.get("verdict_band", "CONDITIONAL")).lower()
lake_badge = "<span class='pm-badge pm-badge-red'>LAKE ALERT</span>" if feas_doc.get("lake_alert_active") else "<span class='pm-badge pm-badge-green'>LAKE CLEAR</span>"
drain_badge = "<span class='pm-badge pm-badge-red'>SEWAGE / DRAIN ALERT</span>" if feas_doc.get("drain_alert_active") else "<span class='pm-badge pm-badge-green'>DRAIN CLEAR</span>"
govt_badge = "<span class='pm-badge pm-badge-red'>GOVT / B-KHATA ALERT</span>" if feas_doc.get("govt_alert_active") else "<span class='pm-badge pm-badge-green'>KHATA / GOVT OK</span>"
c_info = feas_doc.get("coordinates", {})
coord_str = f"{c_info['lat']:.4f}° N, {c_info['lon']:.4f}° E ({c_info['provenance']})" if c_info.get("found") else "No coordinates detected in uploaded pages"

st.html(
    f"""
    <div class="pm-feasibility-card {band_cls}">
      <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px;">
        <div>
          <div style="font-size:0.84rem; font-weight:700; color:#E2B756; letter-spacing:0.12em;">NLP + ML PROPERTY BUY-FEASIBILITY VERDICT</div>
          <div style="font-size:1.3rem; font-weight:700; color:#FFFFFF; margin-top:2px;">{feas_doc['verdict']}</div>
          <div style="font-size:0.9rem; color:#CBD5E1; margin-top:4px;">Coordinates: {coord_str}</div>
        </div>
        <div style="text-align:right;">
          <div style="font-size:2.1rem; font-weight:700; color:#F3CD73; line-height:1;">{feas_doc['buy_score']}/100</div>
          <div style="margin-top:6px;">{lake_badge}{drain_badge}{govt_badge}</div>
        </div>
      </div>
    </div>
    """
)
with st.expander("Interactive Property, Lake & Stormwater Drain Buffer Map", expanded=True):
    map_layers = st.pills(
        "Map Overlays",
        ["Risk", "Boundary", "Connectivity", "Utility"],
        selection_mode="multi",
        default=["Risk", "Boundary", "Connectivity", "Utility"],
        key=f"da_map_layers_{doc.doc_id}",
    ) or ["Risk", "Boundary", "Connectivity", "Utility"]
    st.components.v1.html(
        render_interactive_property_map_html(
            feas_doc,
            workspace_name=session_res.workspace_name or doc.filename,
            layers_enabled=map_layers,
        ),
        height=625,
        scrolling=False,
    )

st.space("small")

# CLEAN 2-ZONE WORKSPACE (Annotated Document Viewer left · Spacious 8-Tab Inspector right)
viewer_col, intel_col = st.columns([1.0, 1.35], gap="large")

with viewer_col:
    with st.container(border=True):
        active_page_num = max(1, min(st.session_state.get("pm_active_page_num", 1), doc.page_count))
        st.session_state.pm_active_page_num = active_page_num
        cur_pg = doc.pages[active_page_num - 1]
        page_obj = doc.pages[active_page_num - 1]
        ann_boxes = get_page_annotations(doc, active_page_num, low_conf_threshold=low_conf_thresh)
        bucket_keys = list(EVENT_BUCKET_META.keys())
        bucket_labels = {k: str(EVENT_BUCKET_META[k]["label"]) for k in bucket_keys}
        enabled_keys = list(bucket_keys)
        zoom_pct = 100
        focus_box = None

        # Non-truncating horizontal control strip
        with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
            st.markdown(f"**Document Viewer · Page {active_page_num} of {doc.page_count}**")
            with st.container(horizontal=True):
                if st.button("Prev", icon=":material/chevron_left:", disabled=active_page_num <= 1, key="viewer_prev"):
                    st.session_state.pm_active_page_num = active_page_num - 1
                    st.rerun()
                if st.button("Next", icon=":material/chevron_right:", disabled=active_page_num >= doc.page_count, key="viewer_next"):
                    st.session_state.pm_active_page_num = active_page_num + 1
                    st.rerun()
                with st.popover("Filters & Zoom", icon=":material/tune:"):
                    enabled_keys = st.pills(
                        "Highlight Event Colors",
                        options=bucket_keys,
                        format_func=lambda k: bucket_labels[k],
                        selection_mode="multi",
                        default=bucket_keys,
                        key=f"viewer_event_layers_{doc.doc_id}",
                    ) or []
                    search_q = st.text_input("Search inside document", placeholder="Survey no., party name...", key=f"viewer_search_{doc.doc_id}")
                    if search_q.strip():
                        hits = [p.page_number for p in doc.pages if search_q.strip().lower() in (p.raw_text or "").lower()]
                        st.caption(f"Matches on page(s): {', '.join(str(h) for h in hits) or 'None'}")
                    zoom_pct = st.slider("Preview Zoom (%)", min_value=60, max_value=140, value=100, step=10, key=f"viewer_zoom_{doc.doc_id}")

                    focus_options = ["None"]
                    focus_map: dict[str, BoundingBox] = {}
                    for sy in doc.survey_numbers:
                        if sy.page_number == active_page_num and sy.bboxes:
                            lbl = f"Survey {sy.normalized_number}"
                            focus_options.append(lbl)
                            focus_map[lbl] = sy.bboxes[0]
                    for fd in doc.findings:
                        if fd.page_number == active_page_num and fd.bbox is not None:
                            lbl = f"{fd.field_name}: {fd.extracted_text[:24]}"
                            focus_options.append(lbl)
                            focus_map[lbl] = fd.bbox
                    selected_focus = st.selectbox("Focus annotation box", options=focus_options, key=f"viewer_focus_{doc.doc_id}_{active_page_num}")
                    focus_box = focus_map.get(selected_focus)

                    if cur_pg.vision:
                        v = cur_pg.vision
                        st.caption(f"Quality: {v.quality_score:.0f}/100 · Tables: {len(v.extracted_tables)} · Regions: {len(v.regions)}")
                    if doc.integrity:
                        st.caption(f"SHA-256: `{doc.integrity.sha256_hex[:20]}...`")

        # Clean compact event-color legend bar
        legend_html = " ".join(
            f"<span style='display:inline-flex;align-items:center;gap:5px;margin:2px 10px 2px 0;font-size:0.84rem;color:#0F172A;'>"
            f"<span style='width:12px;height:4px;background:{EVENT_BUCKET_META[k]['hex']};display:inline-block;border-radius:2px;'></span>"
            f"{EVENT_BUCKET_META[k]['label']}</span>"
            for k in bucket_keys
        )
        st.html(f"<div style='margin:2px 0 8px 0;line-height:1.5;'>{legend_html}</div>")

        if page_obj.image_path and Path(page_obj.image_path).exists():
            annotated = render_annotated_page(
                Path(page_obj.image_path),
                selected_box=focus_box,
                event_groups=ann_boxes,
                enabled_groups=enabled_keys,
            )
            img_width_arg = "stretch" if zoom_pct == 100 else int(620 * (zoom_pct / 100.0))
            st.image(
                annotated,
                caption=f"{doc.filename} — Page {active_page_num}",
                alt=f"Annotated view of {doc.filename} page {active_page_num}",
                width=img_width_arg,
            )
        else:
            st.caption(f"Extracted Text Preview — Page {active_page_num} ({page_obj.extraction_source})")
            st.text((page_obj.raw_text or "No extractable text on this page.")[:1600])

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
    def _tl(txt: str) -> str:
        return translate_for_ui(txt, preferred_lang, translate_everything=tr_full, use_neural=tr_full) if tr_full else txt

    tab_people_events, tab_land_deed, tab_khata_legal, tab_errors, tab_translate, tab_ai = st.tabs(
        [
            f"{_tl('Parties & Events')} ({len(party_ents)})",
            f"{_tl('Land & Deed')} ({len(doc.survey_numbers)})",
            _tl("Khata & Legal"),
            f"{_tl('Errors & Flags')} ({len(doc.findings)})",
            _tl("Translation"),
            _tl("AI Assistant"),
        ]
    )

    with tab_people_events:
        st.subheader(_tl("Extracted Parties & Roles"))
        if not party_ents:
            st.info(_tl("No Seller, Buyer, Previous owner, or Witness names were automatically matched."))
        else:
            raw_party_rows = [
                {
                    "Role": e.entity_type,
                    "Extracted Name": e.original_value,
                    "Corrected / Reviewed": e.corrected_value or "-",
                    "Page": e.page_number,
                    "Confidence": f"{e.confidence:.0f}%",
                }
                for e in party_ents
            ]
            party_rows = (
                translate_table_rows(raw_party_rows, preferred_lang, translate_everything=True, use_neural=True)
                if tr_full
                else raw_party_rows
            )
            st.dataframe(pd.DataFrame(party_rows), hide_index=True, width="stretch", alt="Extracted document parties and roles")

            with st.expander(_tl("Review or Correct Party Name"), expanded=False):
                picked_p = st.selectbox(
                    _tl("Select extracted party"),
                    options=range(len(party_ents)),
                    format_func=lambda i: f"{_tl(party_ents[i].entity_type)}: {party_ents[i].original_value} (P.{party_ents[i].page_number})",
                    key=f"pick_party_{doc.doc_id}",
                )
                ent = party_ents[picked_p]
                c_p1, c_p2 = st.columns([2.2, 1.0], vertical_alignment="bottom")
                new_val = c_p1.text_input(_tl("Updated party spelling"), value=ent.corrected_value or ent.original_value, key=f"edit_ent_{ent.entity_id}")
                if c_p2.button(_tl("Save Correction"), key=f"save_ent_{ent.entity_id}", width="stretch"):
                    ent.corrected_value = new_val.strip()
                    ent.correction_status = "edited"
                    refresh_session_after_corrections(session_res)
                    st.rerun()

        with st.expander(_tl("Add missing party manually")):
            with st.form(f"add_party_form_{doc.doc_id}", border=False):
                new_role = st.selectbox(_tl("Party role"), ["Seller", "Buyer", "Previous owner", "Witness"], key=f"add_party_role_{doc.doc_id}")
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

        st.subheader(_tl("Extracted Events & Timeline"))
        doc_events = build_chronology([doc])
        if doc_events:
            raw_ev_rows = [
                {
                    "Date": ev.event_date,
                    "Event": ev.event_type,
                    "Date Role / Meaning": ev.date_role,
                    "Parties": ev.parties,
                    "Summary": ev.summary,
                    "Page": ev.page_number,
                }
                for ev in doc_events
            ]
            ev_rows = (
                translate_table_rows(raw_ev_rows, preferred_lang, translate_everything=True, use_neural=True)
                if tr_full
                else raw_ev_rows
            )
            st.dataframe(pd.DataFrame(ev_rows), hide_index=True, width="stretch", alt="Extracted document events timeline")
            if tr_full:
                sample_src = " ".join(ev.summary for ev in doc_events)
                sample_tr = " ".join(str(r.get(_tl("Summary"), "")) for r in ev_rows)
                q_audit = evaluate_translation_quality(sample_src, sample_tr, preferred_lang, protect_identifiers=False)
                st.caption(
                    f"{_tl('Confidence')}: `{float(q_audit['confidence_score']) * 100:.1f}%` · Script purity: `{float(q_audit['purity_ratio']) * 100:.1f}%`"
                )
        else:
            st.caption(_tl("No dated timeline events extracted in this document."))

    with tab_land_deed:
        st.subheader(_tl("Property Identity & Survey Numbers"))
        if doc.survey_numbers:
            grid_cols = st.columns(2, gap="medium")
            for idx, sy in enumerate(doc.survey_numbers):
                with grid_cols[idx % 2]:
                    with st.container(border=True):
                        st.markdown(f":green-badge[:material/check: {_tl('Verified')}] &nbsp; **{_tl('Page')} {sy.page_number}** · `{sy.confidence:.0f}%`")
                        st.markdown(f"### {sy.normalized_number}")
                        if sy.subdivision:
                            st.caption(f"{_tl('Subdivision')}: {sy.subdivision}")
        else:
            st.warning(_tl("No survey numbers were detected automatically in this document."))

        if land_ents:
            st.markdown(f"**{_tl('Property schedule and boundaries table')}**")
            raw_land = [
                {
                    "Field": e.entity_type,
                    "Extracted Value": e.corrected_value or e.original_value,
                    "Page": e.page_number,
                }
                for e in land_ents
            ]
            land_rows = translate_table_rows(raw_land, preferred_lang, translate_everything=True, use_neural=True) if tr_full else raw_land
            st.dataframe(pd.DataFrame(land_rows), hide_index=True, width="stretch", alt="Property schedule and boundaries table")
            with st.expander(_tl("Correct Extracted Schedule Field"), expanded=False):
                l_idx = st.selectbox(
                    _tl("Choose field"),
                    options=range(len(land_ents)),
                    format_func=lambda i: f"{_tl(land_ents[i].entity_type)}: {land_ents[i].corrected_value or land_ents[i].original_value}",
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

        st.divider()
        st.subheader(_tl("Deed Classification & Purpose"))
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
            if doc.deed_analysis.found_details_summary:
                raw_sum = [{"Field": k, "Extracted Value": v} for k, v in doc.deed_analysis.found_details_summary.items()]
                sum_rows = translate_table_rows(raw_sum, preferred_lang, translate_everything=True, use_neural=True) if tr_full else raw_sum
                st.dataframe(pd.DataFrame(sum_rows), hide_index=True, width="stretch", alt="Deed extracted fields summary")
            with st.expander(_tl("Detected Clauses, Rights & Obligations"), expanded=False):
                for clause in doc.deed_analysis.important_clauses:
                    st.markdown(f"- **{_tl('Clause')}:** {_tl(clause)}")
                for ro in doc.deed_analysis.rights_and_obligations:
                    st.markdown(f"- **{_tl('Obligation')}:** {_tl(ro)}")

    with tab_khata_legal:
        st.subheader(_tl("Khata & Municipal Intelligence"))
        if doc.khata_analysis:
            with st.container(border=True):
                st.markdown(f"{status_badge_markdown(StatusIndicator.EXPLANATION)} **{_tl(doc.khata_analysis.khata_type_detected or 'Khata Record')}**")
                if doc.khata_analysis.khata_number:
                    st.markdown(f"{_tl('Khata number')}: `{doc.khata_analysis.khata_number}`")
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
            st.info(_tl("No Khata signals detected in this file. Khata records remain municipal tax extracts and do not independently confer legal title."))

        st.divider()
        st.subheader(_tl("Statutory Sections & Legal Terms"))
        if not doc.legal_sections:
            st.info(_tl("No statutory section citations detected in this document."))
        for ls in doc.legal_sections:
            with st.container(border=True):
                title = f"Section {ls.section_number} — {ls.act_name}" if ls.act_name else f"Section {ls.section_number} — Act unspecified"
                st.markdown(f"{status_badge_markdown(StatusIndicator.EXPLANATION if ls.act_name else StatusIndicator.REVIEW_REQUIRED)} **{_tl(title)}** ({_tl('Page')} {ls.page_number})")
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
            with st.expander(_tl("Legal Terms Detected in Document"), expanded=False):
                for term in detected_terms:
                    st.markdown(f"- **{_tl(term['term'])}:** {pick_localized_text(preferred_lang, term['en'], term.get('kn'), term.get('hi'), term.get('ta'), term.get('te'), term.get('ml'))}")

    with tab_errors:
        st.subheader(_tl("Discrepancies & Review Flags"))
        if not doc.findings:
            st.success(_tl("Zero discrepancy flags detected on this document."), icon=":material/check_circle:")
        for finding in doc.findings:
            with st.container(border=True):
                st.markdown(f"{status_badge_markdown(finding.severity)} **{_tl(finding.field_name)}** ({_tl('Page')} {finding.page_number})")
                st.markdown(f"{_tl('Extracted')}: `{finding.extracted_text}`" + (f" · {_tl('Reference')}: `{finding.reference_text}`" if finding.reference_text else ""))
                st.caption(_tl(finding.explanation))
                b1, b2 = st.columns(2)
                if b1.button(_tl("Accept suggestion"), key=f"acc_{finding.finding_id}", width="stretch"):
                    finding.resolution = "accepted"
                    refresh_session_after_corrections(session_res)
                    st.rerun()
                if b2.button(_tl("Dismiss / Ignore"), key=f"rej_{finding.finding_id}", width="stretch"):
                    finding.resolution = "rejected"
                    refresh_session_after_corrections(session_res)
                    st.rerun()

    with tab_translate:
        st.subheader(_tl("Full Translated Document Text"))
        tr_c1, tr_c2 = st.columns([1.4, 1.2], vertical_alignment="bottom")
        doc_tr_lang = tr_c1.selectbox(
            _tl("Translate document into"),
            SUPPORTED_LANGUAGES,
            index=SUPPORTED_LANGUAGES.index(preferred_lang) if preferred_lang in SUPPORTED_LANGUAGES else 1,
            key=f"doc_full_tr_lang_{doc.doc_id}",
        )
        last_tr_key = f"_last_doc_tr_lang_{doc.doc_id}"
        nums_key = f"doc_full_tr_nums_{doc.doc_id}"
        if st.session_state.get(last_tr_key) != doc_tr_lang:
            st.session_state[last_tr_key] = doc_tr_lang
            st.session_state[nums_key] = doc_tr_lang != "English"
        doc_tr_all = tr_c2.checkbox(_tl("Translate everything (names, dates, numerals)"), key=nums_key)
        prot_list = [e.corrected_value or e.original_value for e in doc.entities] + [s.normalized_number for s in doc.survey_numbers]
        for pg in doc.pages:
            raw_pg = (pg.raw_text or "").strip()
            if not raw_pg:
                continue
            tr_pg, _ = translate_text(
                raw_pg,
                target_language=doc_tr_lang,
                protect_identifiers=not doc_tr_all,
                translate_numerals=doc_tr_all,
                protected_values=prot_list if not doc_tr_all else None,
                use_neural_translation=True,
                transliterate_remaining_latin=doc_tr_all and doc_tr_lang != "English",
            )
            q_pg = evaluate_translation_quality(raw_pg, tr_pg, doc_tr_lang, protect_identifiers=not doc_tr_all)
            with st.container(border=True):
                st.markdown(f"**{_tl('Page')} {pg.page_number} — {doc_tr_lang}** · Purity: `{float(q_pg['purity_ratio']) * 100:.1f}%`")
                st.text(tr_pg)

    with tab_ai:
        render_property_mate_chatbot(
            session_res,
            preferred_lang=preferred_lang,
            key_prefix="analysis_chat",
            max_visible_messages=5,
        )

    if st.button(_tl("Open Complete 27-Section Intelligence Report"), type="primary", icon=":material/picture_as_pdf:", width="stretch", key="analysis_to_report_btn"):
        st.switch_page("app_pages/analysis_report.py")
