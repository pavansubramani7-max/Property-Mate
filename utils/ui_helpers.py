"""Shared Streamlit UI helpers, RBAC checks, and cached backend resources."""

from __future__ import annotations

from functools import lru_cache

import streamlit as st

from core.authentication import AuthService
from core.rbac import has_capability
from database.models import StatusIndicator, UserRecord
from database.user_repository import UserRepository
from database.workspace_repository import WorkspaceRepository
from nlp.translator import SUPPORTED_LANGUAGES, resolve_lang_code, translate_table_rows, translate_text


@st.cache_resource
def get_auth_service() -> AuthService:
    return AuthService()


@st.cache_resource
def get_user_repository() -> UserRepository:
    return UserRepository()


@st.cache_resource
def get_workspace_repository() -> WorkspaceRepository:
    return WorkspaceRepository()


def ensure_active_workspace(user: UserRecord) -> tuple[str, str]:
    """Ensure the authenticated session has a valid active property workspace."""
    ws_repo = get_workspace_repository()
    ws_id = st.session_state.get("pm_active_workspace_id") or ""
    if not ws_id:
        default_ws = ws_repo.ensure_default_workspace(user.username, user.organisation)
        st.session_state["pm_active_workspace_id"] = default_ws.id
        st.session_state["pm_active_workspace_name"] = default_ws.property_name
        return default_ws.id, default_ws.property_name
    return ws_id, st.session_state.get("pm_active_workspace_name", "Primary Property Workspace")


def require_capability(capability: str) -> None:
    """Stop page execution cleanly if the user's role lacks the required capability."""
    user = st.session_state.get("pm_user")
    if user is None or not has_capability(user.role, capability):
        st.error(
            "Your current role does not have permission to access this workspace section.",
            title="Access restricted",
            icon=":material/lock:",
        )
        st.stop()


def status_badge_markdown(status: StatusIndicator) -> str:
    """Return the exact visual status badge specified in the Product Blueprint."""
    if status == StatusIndicator.EXTRACTED_CHECKED:
        return ":green-badge[:material/check: Extracted and checked]"
    if status == StatusIndicator.POTENTIAL_ERROR:
        return ":red-badge[:material/close: Potential error]"
    if status == StatusIndicator.REVIEW_REQUIRED:
        return ":orange-badge[:material/warning: Review required]"
    return ":blue-badge[:material/info: Explanation]"


def pick_localized_text(
    preferred_language: str,
    english_text: str,
    kannada_text: str | None = None,
    hindi_text: str | None = None,
    tamil_text: str | None = None,
    telugu_text: str | None = None,
    malayalam_text: str | None = None,
) -> str:
    """Return English plus localized explanation when selected."""
    if preferred_language == "ಕನ್ನಡ (Kannada)" and kannada_text:
        return f"{kannada_text}\n\n**English reference:** {english_text}"
    if preferred_language == "हिन्दी (Hindi)" and hindi_text:
        return f"{hindi_text}\n\n**English reference:** {english_text}"
    if preferred_language == "தமிழ் (Tamil)" and tamil_text:
        return f"{tamil_text}\n\n**English reference:** {english_text}"
    if preferred_language == "తెలుగు (Telugu)" and telugu_text:
        return f"{telugu_text}\n\n**English reference:** {english_text}"
    if preferred_language == "മലയാളം (Malayalam)" and malayalam_text:
        return f"{malayalam_text}\n\n**English reference:** {english_text}"
    return english_text


def safe_language_index(lang: str) -> int:
    return SUPPORTED_LANGUAGES.index(lang) if lang in SUPPORTED_LANGUAGES else 0


@lru_cache(maxsize=4096)
def translate_for_ui(
    text: str,
    target_language: str,
    translate_everything: bool = True,
    use_neural: bool = True,
) -> str:
    """Translate UI labels, summaries, extracted events, and evidence cleanly into target_language."""
    if not text:
        return ""
    code = resolve_lang_code(target_language)
    if code == "en" and text.isascii():
        return text
    out, _ = translate_text(
        text,
        target_language=target_language,
        protect_identifiers=not translate_everything,
        translate_numerals=translate_everything,
        use_neural_translation=use_neural,
        transliterate_remaining_latin=translate_everything and code != "en",
    )
    return out


def render_excel_sheet_html(
    rows: list[dict],
    title: str = "",
    max_height_px: int = 420,
    swipe_hint: str = "Swipe / scroll horizontally to view all columns",
) -> str:
    """Render a crystal-clear, touch-swipeable Excel spreadsheet grid in Coastal Teal styling."""
    import html as _html

    if not rows:
        return ""
    cols = list(rows[0].keys())
    th_cells = "".join(
        f"<th>{_html.escape(str(c).replace('_', ' '))}</th>"
        for c in cols
    )
    body_rows: list[str] = []
    for row in rows[:150]:
        tds: list[str] = []
        for col in cols:
            raw_v = row.get(col)
            txt = str(raw_v) if raw_v is not None and str(raw_v).strip() != "" else "-"
            cls = " class='pm-col-num'" if col.lower() in {"page", "sl", "sl. no.", "#"} or txt.isdigit() else ""
            tds.append(f"<td{cls}>{_html.escape(txt)}</td>")
        body_rows.append(f"<tr>{''.join(tds)}</tr>")

    bar = (
        f"<div class='pm-sheet-bar'>"
        f"<span class='pm-sheet-title'>{_html.escape(title)} · {len(rows)} row(s) × {len(cols)} col(s)</span>"
        f"<span class='pm-sheet-hint'>↔ {_html.escape(swipe_hint)}</span>"
        f"</div>"
        if title
        else ""
    )
    cls_scroll = "pm-sheet-scroll" if title else "pm-sheet-scroll standalone"
    return (
        f"{bar}"
        f"<div class='{cls_scroll}' style='max-height:{int(max_height_px)}px;'>"
        f"<table><thead><tr>{th_cells}</tr></thead>"
        f"<tbody>{''.join(body_rows)}</tbody></table></div>"
    )


def set_viewer_highlight(
    *,
    doc_index: int = 0,
    page_number: int = 1,
    label: str = "",
    target_text: str = "",
    role: str = "selected",
    entity_id: str = "",
    survey_id: str = "",
    finding_id: str = "",
    clause_id: str = "",
) -> None:
    """Point the Document Viewer to a specific page and exact highlight target without rerunning OCR/NLP."""
    st.session_state["pm_active_doc_index"] = max(0, int(doc_index))
    st.session_state["pm_active_page_num"] = max(1, int(page_number or 1))
    st.session_state["pm_highlight_focus"] = {
        "doc_index": max(0, int(doc_index)),
        "page_number": max(1, int(page_number or 1)),
        "label": label,
        "target_text": target_text,
        "role": role,
        "entity_id": entity_id,
        "survey_id": survey_id,
        "finding_id": finding_id,
        "clause_id": clause_id,
    }


def clear_viewer_highlight() -> None:
    """Clear the active highlight target while keeping the current page open."""
    st.session_state.pop("pm_highlight_focus", None)


def render_synchronized_document_viewer(
    session_res: object,
    *,
    key_prefix: str = "sync_viewer",
    low_conf_thresh: float = 70.0,
    compact_controls: bool = True,
) -> object:
    """Render the left-panel Original Document viewer synchronized with field selections."""
    import html as _html
    import re as _re
    from pathlib import Path
    from ocr.bounding_boxes import render_annotated_page
    from reporting.annotation_manager import get_semantic_page_annotations, resolve_field_highlights

    docs = getattr(session_res, "documents", []) or []
    if not docs:
        st.info("No document loaded.")
        return None

    doc_sig = "|".join(str(getattr(d, "doc_id", i)) for i, d in enumerate(docs))
    sig_key = f"{key_prefix}_doc_sig"
    sel_key = f"{key_prefix}_doc_sel"
    if st.session_state.get(sig_key) != doc_sig:
        st.session_state[sig_key] = doc_sig
        st.session_state["pm_active_doc_index"] = 0
        st.session_state["pm_active_page_num"] = 1
        st.session_state[sel_key] = 0
        clear_viewer_highlight()

    st.session_state.setdefault("pm_active_doc_index", 0)
    st.session_state.setdefault("pm_active_page_num", 1)
    active_doc_idx = min(max(0, int(st.session_state.get("pm_active_doc_index", 0))), len(docs) - 1)
    doc = docs[active_doc_idx]

    with st.container(border=True):
        if len(docs) > 1:
            doc_names = [f"{i + 1}. {d.filename} ({d.selected_category})" for i, d in enumerate(docs)]
            if st.session_state.get(sel_key) != active_doc_idx:
                st.session_state[sel_key] = active_doc_idx

            def _on_viewer_doc_change() -> None:
                chosen = int(st.session_state.get(sel_key, 0) or 0)
                st.session_state["pm_active_doc_index"] = min(max(0, chosen), len(docs) - 1)
                st.session_state["pm_active_page_num"] = 1
                clear_viewer_highlight()

            chosen_doc = st.selectbox(
                "Original Document",
                options=range(len(docs)),
                format_func=lambda idx: doc_names[idx],
                key=sel_key,
                on_change=_on_viewer_doc_change,
            )
            if chosen_doc != active_doc_idx:
                st.session_state.pm_active_doc_index = chosen_doc
                st.session_state.pm_active_page_num = 1
                clear_viewer_highlight()
                st.rerun()

        active_page_num = max(1, min(int(st.session_state.get("pm_active_page_num", 1)), max(1, doc.page_count)))
        st.session_state.pm_active_page_num = active_page_num
        page_obj = doc.pages[active_page_num - 1]

        focus = st.session_state.get("pm_highlight_focus")
        focus_active = (
            isinstance(focus, dict)
            and int(focus.get("doc_index", -1)) == active_doc_idx
            and int(focus.get("page_number", -1)) == active_page_num
        )
        selected_boxes = []
        coord_status = "none"
        selected_role = "selected"
        if focus_active:
            _, selected_boxes, coord_status = resolve_field_highlights(
                doc,
                page_number=active_page_num,
                target_text=str(focus.get("target_text", "")),
                entity_id=str(focus.get("entity_id", "")),
                survey_id=str(focus.get("survey_id", "")),
                finding_id=str(focus.get("finding_id", "")),
                clause_id=str(focus.get("clause_id", "")),
            )
            selected_role = str(focus.get("role", "selected"))

        semantic_boxes = get_semantic_page_annotations(doc, active_page_num, low_conf_threshold=low_conf_thresh)
        semantic_roles = ["selected", "discrepancy", "uncertain", "context"]
        semantic_labels = {
            "selected": "Selected Field (Green)",
            "discrepancy": "Discrepancy (Red)",
            "uncertain": "Review Needed (Yellow)",
            "context": "Context Ref (Blue)",
        }
        enabled_roles = list(semantic_roles)
        zoom_pct = 100

        with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
            st.markdown(f"**Original Document · Page {active_page_num} of {doc.page_count}**")
            with st.container(horizontal=True):
                if st.button("Prev", icon=":material/chevron_left:", disabled=active_page_num <= 1, key=f"{key_prefix}_prev"):
                    st.session_state.pm_active_page_num = active_page_num - 1
                    st.rerun()
                if st.button("Next", icon=":material/chevron_right:", disabled=active_page_num >= doc.page_count, key=f"{key_prefix}_next"):
                    st.session_state.pm_active_page_num = active_page_num + 1
                    st.rerun()
                with st.popover("Zoom & Highlights", icon=":material/tune:"):
                    enabled_roles = st.pills(
                        "Highlight layers",
                        options=semantic_roles,
                        format_func=lambda k: semantic_labels[k],
                        selection_mode="multi",
                        default=semantic_roles,
                        key=f"{key_prefix}_layers_{doc.doc_id}",
                    ) or []
                    search_q = st.text_input("Search inside document", placeholder="Survey no., party name...", key=f"{key_prefix}_search_{doc.doc_id}")
                    if search_q.strip():
                        hits = [p.page_number for p in doc.pages if search_q.strip().lower() in (p.raw_text or "").lower()]
                        st.caption(f"Matches on page(s): {', '.join(str(h) for h in hits) or 'None'}")
                    zoom_pct = st.slider("Zoom (%)", min_value=60, max_value=140, value=100, step=10, key=f"{key_prefix}_zoom_{doc.doc_id}")
                    if page_obj.vision:
                        v = page_obj.vision
                        q_lbl = "Clear Digital / Scan" if v.quality_score >= 70 else "Review Scan Clarity"
                        st.caption(f"Visual Quality: {q_lbl} · Regions: {len(v.regions)}")

        # 4-Color Consistent Legend
        legend_items = [
            ("#22C55E", "Selected"),
            ("#EF4444", "Discrepancy"),
            ("#F59E0B", "Review Needed"),
            ("#3B82F6", "Reference"),
        ]
        legend_html = " ".join(
            f"<span style='display:inline-flex;align-items:center;gap:5px;margin:2px 10px 2px 0;font-size:0.84rem;color:#131B2B;font-weight:500;'>"
            f"<span style='width:12px;height:4px;background:{hx};display:inline-block;border-radius:2px;'></span>{lbl}</span>"
            for hx, lbl in legend_items
        )
        st.html(f"<div style='margin:2px 0 6px 0;line-height:1.45;'>{legend_html}</div>")

        if focus_active:
            fc1, fc2 = st.columns([3.0, 1.0], vertical_alignment="center")
            lbl_focus = str(focus.get("label", "Selected item"))
            if coord_status == "exact":
                fc1.success(f"Highlighted on Page {active_page_num}: **{lbl_focus}**", icon=":material/center_focus_strong:")
            else:
                fc1.info(
                    f"Navigated to Page {active_page_num} for **{lbl_focus}** — exact coordinate box unavailable on this page (never approximated).",
                    icon=":material/my_location:",
                )
            if fc2.button("Clear", key=f"{key_prefix}_clr_{doc.doc_id}_{active_page_num}", width="stretch"):
                clear_viewer_highlight()
                st.rerun()

        if page_obj.image_path and Path(page_obj.image_path).exists():
            annotated = render_annotated_page(
                Path(page_obj.image_path),
                semantic_groups=semantic_boxes,
                enabled_groups=enabled_roles,
                selected_boxes=selected_boxes if "selected" in enabled_roles else (),
                selected_role=selected_role,
            )
            img_width_arg = "stretch" if zoom_pct == 100 else int(660 * (zoom_pct / 100.0))
            st.image(
                annotated,
                caption=f"{doc.filename} — Page {active_page_num}",
                alt=f"Annotated view of {doc.filename} page {active_page_num}",
                width=img_width_arg,
            )
        else:
            st.caption(f"Extracted Text Preview — Page {active_page_num} ({page_obj.extraction_source})")
            raw_preview = (page_obj.raw_text or "No extractable text on this page.")[:2000]
            escaped_preview = _html.escape(raw_preview)
            tgt = str(focus.get("target_text", "")).strip() if focus_active else ""
            if tgt and len(tgt) >= 3 and _re.search(_re.escape(_html.escape(tgt)), escaped_preview, _re.IGNORECASE):
                escaped_preview = _re.sub(
                    _re.escape(_html.escape(tgt)),
                    lambda m: f"<mark style='background:#DCFCE7;color:#131B2B;border-bottom:2px solid #22C55E;padding:0 2px;border-radius:3px;font-weight:600;'>{m.group(0)}</mark>",
                    escaped_preview,
                    count=3,
                    flags=_re.IGNORECASE,
                )
            st.html(
                f"<div style='background:#FFFFFF;border:1px solid #C5D6DD;border-radius:10px;padding:12px 14px;"
                f"font-family:var(--pm-font);font-size:0.93rem;line-height:1.6;color:#131B2B;white-space:pre-wrap;max-height:540px;overflow-y:auto;'>"
                f"{escaped_preview}</div>"
            )

        if not compact_controls and doc.integrity:
            st.caption(f"SHA-256: `{doc.integrity.sha256_hex[:20]}...`")

    return doc


# Strictly honest catalog grounded in the codebase's real NLP & rule-based engines.
NLP_LEARNING_CATALOG: dict[str, dict[str, str]] = {
    "doc_classification": {
        "title": "Document Classification",
        "concept": "Text Classification (TF-IDF Linear Classifier + Multilingual Lexicon Matching)",
        "how_it_works": "Analyses word frequencies and regional legal terms in your file to suggest whether it is a Sale Deed, Mother Deed, Khata, EC, or Tax Receipt.",
        "helps_you": "Quickly confirm what type of property paper you uploaded and catch mislabelled files before relying on them.",
    },
    "owner_extraction": {
        "title": "Owner & Party Extraction",
        "concept": "Rule-Based Named Entity Extraction (NER) & Multilingual Pattern Matching",
        "how_it_works": "Scans English, Kannada, Hindi, Tamil, Telugu, and Malayalam legal phrasing cues to pull out Seller, Buyer, Previous Owner, and Witness names verbatim.",
        "helps_you": "Locate every person named in the document without reading dense multi-page deeds line by line.",
    },
    "ownership_history": {
        "title": "Ownership Transfer History",
        "concept": "Temporal Information Extraction & Knowledge-Graph Relation Mapping",
        "how_it_works": "Extracts execution and registration dates alongside party roles to arrange recorded transfers chronologically without filling in missing links.",
        "helps_you": "See the sequence of transfers present in your uploaded files and spot any missing link or out-of-order dates that need an advocate's check.",
    },
    "survey_extraction": {
        "title": "Survey & Subdivision Matching",
        "concept": "Regex Pattern Matching & OCR Token Coordinate Mapping",
        "how_it_works": "Matches regional survey and subdivision patterns (such as Sy. No. or ಸರ್ವೆ ನಂ.) and links them to exact word coordinates on the page.",
        "helps_you": "Jump straight to the survey number inside the original scan so you can verify land parcel identity in seconds.",
    },
    "property_schedule": {
        "title": "Address, Area & Boundary Extraction",
        "concept": "Rule-Based Pattern Matching & Entity Labelling",
        "how_it_works": "Recognises structured address, area measurement, and East/West/North/South boundary cues inside schedule paragraphs.",
        "helps_you": "Check whether measurements and boundaries match your physical expectations or other uploaded records.",
    },
    "khata_lookup": {
        "title": "Khata & Municipal Rule Lookup",
        "concept": "Rule-Based Keyword Detection & Curated Municipal Reference Lookup",
        "how_it_works": "Detects A-Khata, B-Khata, or E-Khata identifiers and pairs them with plain-language municipal assessment rules.",
        "helps_you": "Understand that a Khata extract is a tax record — not standalone proof of legal ownership — and check if conversion/approval papers are also needed.",
    },
    "deed_explanation": {
        "title": "Deed Classification & Explanation",
        "concept": "Text Classification & Curated Legal Explanation Lookup",
        "how_it_works": "Matches the identified instrument category to a curated plain-English explanation written without altering the original legal text.",
        "helps_you": "Understand the practical purpose of the deed in everyday language before meeting a property lawyer.",
    },
    "clause_matching": {
        "title": "Key Legal Clauses",
        "concept": "Rule-Based Clause Pattern Matching",
        "how_it_works": "Searches paragraphs for indemnity, encumbrance, possession, restriction, or litigation phrasing patterns.",
        "helps_you": "Zero in on special conditions or obligations in the text that warrant careful reading before signing.",
    },
    "statutory_lookup": {
        "title": "Statutory References & Glossary",
        "concept": "Strict Pattern Detection & Curated Act Reference Lookup",
        "how_it_works": "Detects explicitly named sections and acts in your text and matches them only when an Act context is stated (never guessing unnamed sections).",
        "helps_you": "Understand what cited property laws cover in simple terms instead of looking up legal jargon manually.",
    },
    "name_discrepancy": {
        "title": "Name & Field Discrepancy Detection",
        "concept": "Fuzzy String Matching (rapidfuzz) & Calibrated Feature Scoring",
        "how_it_works": "Compares extracted spellings and formats using similarity ratios and rule checks, flagging variations without changing original names.",
        "helps_you": "Notice minor spelling differences or low-clarity OCR text early so you can verify whether a discrepancy requires clarification.",
    },
    "cross_doc_verification": {
        "title": "Cross-Document Verification",
        "concept": "Entity Matching & Rule-Based Cross-Document Comparison",
        "how_it_works": "Compares survey numbers, seller/buyer names, extents, and dates across multiple uploaded files linked to the same property.",
        "helps_you": "Spot conflicting details between deeds, ECs, or revenue records early, before paying an advance.",
    },
    "multilingual_translation": {
        "title": "Document Translation",
        "concept": "Multilingual Dictionary Lookup, Transliteration & Numeral Normalization",
        "how_it_works": "Translates regional-language property terms into your chosen language while letting you keep names and identifiers protected.",
        "helps_you": "Read deeds written in Kannada, Hindi, Tamil, Telugu, or Malayalam in a language you are comfortable with alongside the original text.",
    },
    "hybrid_rag_assistant": {
        "title": "Evidence-Grounded Q&A",
        "concept": "Hybrid Information Retrieval (BM25 + TF-IDF Cosine Reranking + Knowledge Graph)",
        "how_it_works": "Searches indexed pages and extracted graph links in your session to retrieve matching page passages for your question.",
        "helps_you": "Ask plain questions about your uploaded papers and immediately see which page backs each point (always verify with an advocate).",
    },
    "suitability_scoring": {
        "title": "Documentary Completeness & Risk Check",
        "concept": "Deterministic Rule-Based Scoring & Threshold Overrides",
        "how_it_works": "Checks which standard documents, links, and conflict flags appear in your bundle using transparent weighted checklist rules.",
        "helps_you": "See at a glance which documents are still missing or inconsistent — this is a review aid, not a legal title guarantee.",
    },
    "evidence_citation": {
        "title": "Citation Grounding Check",
        "concept": "Exact Substring & Page-Boundary Verification",
        "how_it_works": "Verifies that every flagged finding points to an existing filename, valid page number, and verifiable passage from extracted text.",
        "helps_you": "Verify every automated note directly on the original page instead of taking any claim on trust.",
    },
}


def nlp_tooltip_plain_text(topic_key: str) -> str:
    """Return concise plain-text explanation suitable for Streamlit native widget help tooltips."""
    item = NLP_LEARNING_CATALOG.get(topic_key)
    if not item:
        return ""
    return (
        f"NLP Concept Used: {item['concept']}\n\n"
        f"How It Works: {item['how_it_works']}\n\n"
        f"How This Helps You: {item['helps_you']}"
    )


def render_nlp_tooltip_html(
    topic_key: str,
    *,
    heading_html: str = "",
    badge_text: str = "ⓘ Learn",
    align_right: bool = False,
) -> str:
    """Return an inline hover/tap ⓘ Learn popover with 3 sections: Concept, How It Works, How This Helps You."""
    import html as _html

    item = NLP_LEARNING_CATALOG.get(topic_key)
    if not item:
        return heading_html
    cls_align = " align-right" if align_right else ""
    aria = _html.escape(f"Learn how {item['title']} works")
    popover = (
        f"<span class='pm-tip-wrap{cls_align}' tabindex='0' role='button' aria-label='{aria}'>"
        f"<span class='pm-tip-badge'>{_html.escape(badge_text)}</span>"
        f"<span class='pm-tip-popover'>"
        f"<div class='pm-tip-topic'>{_html.escape(item['title'])}</div>"
        f"<div class='pm-tip-block'><span class='pm-tip-label'>1. NLP Concept Used</span>{_html.escape(item['concept'])}</div>"
        f"<div class='pm-tip-block'><span class='pm-tip-label'>2. How It Works</span>{_html.escape(item['how_it_works'])}</div>"
        f"<div class='pm-tip-help-box'><span class='pm-tip-label'>3. How This Helps You</span>{_html.escape(item['helps_you'])}</div>"
        f"</span></span>"
    )
    if not heading_html:
        return popover
    return f"<div class='pm-tip-row'>{heading_html} {popover}</div>"
