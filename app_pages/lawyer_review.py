"""13. Lawyer Review — Side-by-side original document viewer and Accept/Correct/Reject/Escalate AI review."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

from core.workflow_manager import refresh_session_after_corrections
from ocr.bounding_boxes import render_annotated_page
from reporting.annotation_manager import get_page_annotations
from utils.ui_helpers import (
    ensure_active_workspace,
    get_user_repository,
    get_workspace_repository,
    require_capability,
    status_badge_markdown,
)

require_capability("lawyer_review")

user = st.session_state.pm_user
ws_id, ws_name = ensure_active_workspace(user)
ws_repo = get_workspace_repository()
user_repo = get_user_repository()
low_conf_thresh = float(user_repo.get_setting("ocr_low_confidence_threshold", "70") or 70)

st.title("Lawyer Review & Audit Workbench", icon=":material/gavel:")
st.caption(
    f"Workspace: **{ws_name}** (`{ws_id}`). Side-by-side original document & AI extraction review. "
    "AI findings and lawyer decisions are stored separately; reviewer corrections are never used for model training without explicit opt-in consent."
)

session_res = st.session_state.get("pm_verification_session")
if not session_res or not session_res.documents:
    st.info("Upload and analyse a document first to perform side-by-side human review.")
    if st.button("Go to Upload Documents", type="primary", icon=":material/upload_file:"):
        st.switch_page("app_pages/home.py")
else:
    doc_names = [f"{i + 1}. {d.filename} ({d.selected_category})" for i, d in enumerate(session_res.documents)]
    doc_idx = st.selectbox(
        "Select document under review",
        options=range(len(doc_names)),
        format_func=lambda i: doc_names[i],
        key="lawyer_doc_select",
    )
    doc = session_res.documents[doc_idx]

    training_consent = st.checkbox(
        "I explicitly grant permission for anonymized corrections to be evaluated for authorized quality improvement (default: OFF)",
        value=False,
        key="lawyer_training_consent",
    )

    left_viewer, right_review = st.columns([1.0, 1.25], gap="large")

    with left_viewer:
        with st.container(border=True):
            st.subheader("Original Document & Integrity Screen")
            pg_num = st.number_input(
                "Inspect page",
                min_value=1,
                max_value=max(1, doc.page_count),
                value=min(st.session_state.get("pm_active_page_num", 1), doc.page_count),
                key=f"law_pg_{doc.doc_id}",
            )
            st.session_state.pm_active_page_num = int(pg_num)
            page_obj = doc.pages[int(pg_num) - 1]

            if page_obj.image_path and Path(page_obj.image_path).exists():
                ann_boxes = get_page_annotations(doc, int(pg_num), low_conf_threshold=low_conf_thresh)
                annotated = render_annotated_page(
                    Path(page_obj.image_path),
                    survey_boxes=ann_boxes["survey"],
                    error_boxes=ann_boxes["error"],
                    uncertain_boxes=ann_boxes["uncertain"],
                )
                st.image(annotated, alt=f"Annotated original page {pg_num} of {doc.filename}", width="stretch")

            if page_obj.vision:
                v = page_obj.vision
                st.caption(
                    f"Page vision: Quality={v.quality_score:.0f}/100 · Blur={v.blur_variance:.1f} · "
                    f"Skew={v.orientation_angle_deg:.1f}° · Tables={len(v.extracted_tables)} · "
                    f"Visual regions (stamp/seal/sig)={len(v.regions)}"
                )
                if v.regions:
                    st.caption("Visual regions are localized heuristically only — NOT proof of signature/seal authenticity.")
            if doc.integrity:
                st.caption(
                    f"SHA-256: `{doc.integrity.sha256_hex[:18]}...` · "
                    f"Signatures: {doc.integrity.signature_validation_status}"
                )

    with right_review:
        tab_entities, tab_findings, tab_clauses, tab_history = st.tabs(
            [
                f"Entities ({len(doc.entities)})",
                f"Findings ({len(doc.findings)})",
                f"Clauses ({len(doc.clauses)})",
                "Audit History",
            ]
        )

        with tab_entities:
            st.caption("Accept, correct, reject, or escalate extracted field predictions.")
            for ent in doc.entities[:20]:
                with st.container(border=True):
                    st.markdown(
                        f"{status_badge_markdown(ent.status)} **{ent.entity_type}** (Page {ent.page_number}) · "
                        f"Status: `{ent.correction_status}` · Method: `{ent.extraction_method}` (`{ent.model_version}`)"
                    )
                    st.markdown(f"Original AI prediction: `{ent.original_value}` · Confidence: `{ent.confidence:.0f}%`")
                    c_dec, c_val = st.columns([1.1, 1.9])
                    action = c_dec.selectbox(
                        "Action",
                        ["Accepted", "Corrected", "Rejected", "Escalated"],
                        key=f"law_ent_act_{ent.entity_id}",
                    )
                    corr_text = c_val.text_input(
                        "Corrected value (if correcting)",
                        value=ent.corrected_value or ent.original_value,
                        key=f"law_ent_val_{ent.entity_id}",
                    )
                    note_text = st.text_input("Review rationale", key=f"law_ent_note_{ent.entity_id}")
                    if st.button("Save entity decision", key=f"law_ent_btn_{ent.entity_id}"):
                        ent.correction_status = action.lower() if action != "Corrected" else "edited"
                        if action == "Corrected" and corr_text.strip():
                            ent.corrected_value = corr_text.strip()
                        ws_repo.save_lawyer_review(
                            workspace_id=ws_id,
                            reviewer_username=user.username,
                            finding_id=ent.entity_id,
                            ai_finding_summary=f"{ent.entity_type}: {ent.original_value}",
                            lawyer_decision=action,
                            lawyer_comment=note_text,
                            original_prediction=ent.original_value,
                            corrected_value=corr_text.strip() if action == "Corrected" else "",
                            extraction_source=f"{doc.filename}:p{ent.page_number} ({ent.extraction_method})",
                            training_consent=training_consent,
                        )
                        ws_repo.log_audit(user.username, user.role.value, "ENTITY_REVIEW_SAVED", ws_id, ent.entity_id)
                        refresh_session_after_corrections(session_res)
                        st.success(f"Recorded {action} for {ent.entity_type} (original preserved).")
                        st.rerun()

        with tab_findings:
            all_findings = [(d.filename, f) for d in session_res.documents for f in d.findings]
            if not all_findings:
                st.success("No discrepancy findings pending review.")
            for fname, fd in all_findings:
                with st.container(border=True):
                    st.markdown(
                        f"{status_badge_markdown(fd.severity)} **{fd.field_name}** — `{fd.discrepancy_classification}` · "
                        f"`{fname}` (Page {fd.page_number}) · Calibrated conf: `{fd.calibrated_confidence:.0%}`"
                    )
                    st.caption(
                        f"{fd.explanation} | Method: `{fd.extraction_method}` (`{fd.model_version}`) | "
                        f"Citation verified: `{fd.evidence_verified}`"
                    )
                    c1, c2 = st.columns([1.2, 2.0])
                    decision = c1.selectbox(
                        "Decision",
                        ["Accepted", "Confirmed", "Corrected", "Rejected", "Escalated"],
                        key=f"law_dec_{fd.finding_id}",
                    )
                    comment = c2.text_input(
                        "Professional review note",
                        value=fd.lawyer_comment,
                        key=f"law_cmt_{fd.finding_id}",
                    )
                    if st.button("Record review decision", key=f"law_save_{fd.finding_id}"):
                        fd.lawyer_status = decision.lower()
                        fd.lawyer_comment = comment.strip()
                        if decision in {"Accepted", "Rejected", "Escalated"}:
                            fd.resolution = decision.lower()
                        ws_repo.save_lawyer_review(
                            workspace_id=ws_id,
                            reviewer_username=user.username,
                            finding_id=fd.finding_id,
                            ai_finding_summary=f"{fd.field_name}: {fd.extracted_text}",
                            lawyer_decision=decision,
                            lawyer_comment=comment,
                            original_prediction=fd.extracted_text,
                            corrected_value=comment.strip() if decision == "Corrected" else "",
                            extraction_source=f"{fname}:p{fd.page_number} ({fd.extraction_method})",
                            training_consent=training_consent,
                        )
                        ws_repo.log_audit(user.username, user.role.value, "LAWYER_REVIEW_SAVED", ws_id, fd.finding_id)
                        st.success("Decision recorded separately from AI finding.")
                        st.rerun()

        with tab_clauses:
            query = st.text_input("Search clauses by keyword or clause type", key="lawyer_clause_search")
            for cl in doc.clauses:
                if query and query.lower() not in (cl.clause_type + " " + cl.snippet).lower():
                    continue
                with st.container(border=True):
                    st.markdown(f"**{cl.clause_type}** — `{doc.filename}` (Page {cl.page_number}) · `{cl.model_version}`")
                    st.write(cl.snippet)
                    st.caption(f"Review note: {cl.explanation}")

        with tab_history:
            reviews = ws_repo.list_lawyer_reviews(ws_id)
            if reviews:
                st.dataframe(
                    pd.DataFrame(
                        [
                            {
                                "Finding/Entity ID": r.finding_id,
                                "Original Prediction": r.original_prediction or r.ai_finding_summary,
                                "Decision": r.lawyer_decision,
                                "Correction": r.corrected_value or "-",
                                "Source": r.extraction_source or "-",
                                "Consent": "Yes" if r.training_consent else "No",
                                "Reviewer": r.reviewer_username,
                                "Timestamp": r.created_at,
                            }
                            for r in reviews
                        ]
                    ),
                    hide_index=True,
                    alt="Lawyer review audit history with provenance and consent status",
                )
            else:
                st.caption("No review decisions recorded yet for this workspace.")
