"""8. Ownership / Transaction Chronology with complete 6-language Evidence Summaries."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from nlp.translator import SUPPORTED_LANGUAGES
from utils.ui_helpers import safe_language_index, translate_for_ui
from validation.chronology_builder import build_chronology

session_res = st.session_state.get("pm_verification_session")
preferred_lang = st.session_state.get("pm_preferred_language", "English")

if not session_res or not session_res.documents:
    st.title(
        translate_for_ui("Ownership & Transaction Chronology", preferred_lang),
        icon=":material/timeline:",
    )
    st.info(
        translate_for_ui(
            "Upload one or more deeds, EC, or RTC records to construct the supplied-record chronology.",
            preferred_lang,
        )
    )
    if st.button("Go to Upload Documents", type="primary", icon=":material/upload_file:"):
        st.switch_page("app_pages/home.py")
    st.stop()

c_lang, c_full = st.columns([1.4, 1.2], vertical_alignment="bottom")
chron_lang = c_lang.selectbox(
    "Translate chronology & evidence summaries into",
    SUPPORTED_LANGUAGES,
    index=safe_language_index(preferred_lang),
    key="chron_target_lang",
)
if st.session_state.get("_last_chron_lang") != chron_lang:
    st.session_state["_last_chron_lang"] = chron_lang
    st.session_state["chron_translate_all"] = chron_lang != "English"
    st.session_state["pm_preferred_language"] = chron_lang
    session_res.preferred_language = chron_lang

translate_all = c_full.checkbox(
    "Translate all words, dates, amounts & numerals",
    key="chron_translate_all",
)

st.title(
    translate_for_ui("Ownership & Transaction Chronology", chron_lang, translate_everything=translate_all),
    icon=":material/timeline:",
)
st.caption(
    translate_for_ui(
        "Built strictly from dates, parties, and registration references found in the uploaded documents. "
        "Translates complete Kannada or regional evidence into your chosen language with zero untranslated leftovers.",
        chron_lang,
        translate_everything=translate_all,
    )
)

events = build_chronology(session_res.documents)
rows = []
for ev in events:
    rows.append(
        {
            translate_for_ui("Date", chron_lang, translate_everything=translate_all): translate_for_ui(
                ev.event_date, chron_lang, translate_everything=translate_all
            ),
            translate_for_ui("Date Role / Meaning", chron_lang, translate_everything=translate_all): translate_for_ui(
                ev.date_role, chron_lang, translate_everything=translate_all
            ),
            translate_for_ui("Document", chron_lang, translate_everything=translate_all): (
                f"{ev.document_name} "
                f"({translate_for_ui(ev.event_type, chron_lang, translate_everything=translate_all)})"
            ),
            translate_for_ui("Parties", chron_lang, translate_everything=translate_all): translate_for_ui(
                ev.parties, chron_lang, translate_everything=translate_all
            ),
            translate_for_ui("Survey numbers", chron_lang, translate_everything=translate_all): translate_for_ui(
                ev.surveys_summary, chron_lang, translate_everything=translate_all
            ),
            translate_for_ui("Registration number", chron_lang, translate_everything=translate_all): translate_for_ui(
                ev.registration_ref or "Unknown", chron_lang, translate_everything=translate_all
            ),
            translate_for_ui("Page", chron_lang, translate_everything=translate_all): translate_for_ui(
                f"Page {ev.page_number}", chron_lang, translate_everything=translate_all
            ),
            translate_for_ui("Summary", chron_lang, translate_everything=translate_all): translate_for_ui(
                ev.summary, chron_lang, translate_everything=translate_all
            ),
        }
    )

st.dataframe(
    pd.DataFrame(rows),
    hide_index=True,
    alt="Chronological table of supplied property transactions",
)

st.subheader(translate_for_ui("Evidence summary by transaction", chron_lang, translate_everything=translate_all))
for idx, ev in enumerate(events, start=1):
    with st.container(border=True):
        st.markdown(
            f"**{translate_for_ui(str(idx), chron_lang, translate_everything=translate_all)}. "
            f"{translate_for_ui(ev.event_type, chron_lang, translate_everything=translate_all)}** — "
            f"`{ev.document_name}` "
            f"({translate_for_ui(f'Page {ev.page_number}', chron_lang, translate_everything=translate_all)}) · "
            f"{translate_for_ui('Date', chron_lang, translate_everything=translate_all)}: "
            f"**{translate_for_ui(ev.event_date, chron_lang, translate_everything=translate_all)}**"
        )
        st.markdown(
            f"- **{translate_for_ui('Summary', chron_lang, translate_everything=translate_all)} ({chron_lang}):** "
            f"{translate_for_ui(ev.summary, chron_lang, translate_everything=translate_all)}"
        )
        if ev.evidence_excerpt:
            translated_ev = translate_for_ui(ev.evidence_excerpt, chron_lang, translate_everything=translate_all)
            st.markdown(
                f"- **{translate_for_ui('Evidence', chron_lang, translate_everything=translate_all)} ({chron_lang}):** {translated_ev}"
            )
            with st.expander(f"Original source text ({ev.source_language})"):
                st.write(ev.evidence_excerpt)
