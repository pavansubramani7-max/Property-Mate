"""10. Language Centre — Built-in 6-language engine, word/sentence/numeral translator, and glossary."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from nlp.translator import (
    PROPERTY_TERM_TRANSLATIONS,
    SUPPORTED_LANGUAGES,
    translate_text,
)
from ocr.ocr_engine import get_ocr_status

st.title("Language Centre", icon=":material/translate:")
st.caption(
    "All 6 Indian property languages (English, ಕನ್ನಡ, हिन्दी, தமிழ், తెలుగు, മലയാളം) "
    "are built in for Unicode extraction, NLP, legal explanations, and full-report translation."
)

ocr = get_ocr_status()
lang_rows = [
    {
        "Language": "English",
        "Built-in support": "NLP + digital PDF (PyMuPDF)",
        "Scanned OCR pack": "Installed" if ocr["supports_english"] else "Optional (Tesseract eng)",
    },
    {
        "Language": "ಕನ್ನಡ (Kannada)",
        "Built-in support": "NLP + digital PDF (PyMuPDF)",
        "Scanned OCR pack": "Installed" if ocr["supports_kannada"] else "Optional (Tesseract kan)",
    },
    {
        "Language": "हिन्दी (Hindi)",
        "Built-in support": "NLP + digital PDF (PyMuPDF)",
        "Scanned OCR pack": "Installed" if ocr["supports_hindi"] else "Optional (Tesseract hin)",
    },
    {
        "Language": "தமிழ் (Tamil)",
        "Built-in support": "NLP + digital PDF (PyMuPDF)",
        "Scanned OCR pack": "Installed" if ocr["supports_tamil"] else "Optional (Tesseract tam)",
    },
    {
        "Language": "తెలుగు (Telugu)",
        "Built-in support": "NLP + digital PDF (PyMuPDF)",
        "Scanned OCR pack": "Installed" if ocr["supports_telugu"] else "Optional (Tesseract tel)",
    },
    {
        "Language": "മലയാളം (Malayalam)",
        "Built-in support": "NLP + digital PDF (PyMuPDF)",
        "Scanned OCR pack": "Installed" if ocr.get("supports_malayalam") else "Optional (Tesseract mal)",
    },
]
st.dataframe(pd.DataFrame(lang_rows), hide_index=True, width="stretch", alt="Six-language built-in intelligence and OCR readiness matrix")

default_sample = (
    "Sale Deed between Seller Ramesh Kumar and Buyer Anita Sharma for Survey number 125/4 "
    "dated 15-06-2025 for 1200 square feet in Bengaluru."
)
if "lang_centre_input" not in st.session_state:
    st.session_state["lang_centre_input"] = default_sample

with st.container(border=True):
    st.subheader("Full word, sentence, document & numeral translator")

    session_res = st.session_state.get("pm_verification_session")
    if session_res and session_res.documents:
        if st.button("Load text from active uploaded document", icon=":material/description:", key="lang_load_doc_btn"):
            doc_text = "\n\n".join(p.raw_text for p in session_res.documents[0].pages if p.raw_text)
            st.session_state["lang_centre_input"] = doc_text[:4000]
            st.rerun()

    language_controls = st.grid(4, min_column_width=200, gap="small")
    target_lang = language_controls.selectbox(
        "Target language",
        SUPPORTED_LANGUAGES,
        index=SUPPORTED_LANGUAGES.index(st.session_state.get("pm_preferred_language", "English"))
        if st.session_state.get("pm_preferred_language", "English") in SUPPORTED_LANGUAGES
        else 0,
        key="lang_centre_target",
    )
    translate_nums = language_controls.checkbox("Localize numerals", value=True, key="lang_centre_nums")
    protect_ids = language_controls.checkbox("Protect names & Survey/Reg IDs", value=False, key="lang_centre_prot")
    use_neural = language_controls.checkbox(
        "Full neural translation (online)",
        value=True,
        help="Translates complete arbitrary sentences via deep-translator when internet is available; automatically falls back to offline dictionary if offline.",
        key="lang_centre_neural",
    )

    sample_input = st.text_area(
        "Enter any word, sentence, number, or uploaded document text",
        height=140,
        key="lang_centre_input",
    )

    # Translate reactively on any edit, selection, or button click
    st.button("Translate now", type="primary", icon=":material/translate:", key="lang_centre_btn")
    if sample_input.strip():
        translated, preserved = translate_text(
            sample_input,
            target_language=target_lang,
            protect_identifiers=protect_ids,
            translate_numerals=translate_nums,
            use_neural_translation=use_neural,
            transliterate_remaining_latin=not protect_ids,
        )
        st.markdown(f"**Translated output ({target_lang}):**")
        st.info(translated)
        if protect_ids and preserved:
            st.caption(f"Protected identifiers kept verbatim: {', '.join(preserved)}")

st.subheader("Six-language property terminology reference")
term_rows = []
for term, langs in PROPERTY_TERM_TRANSLATIONS.items():
    term_rows.append(
        {
            "English": term,
            "Kannada": langs.get("ಕನ್ನಡ (Kannada)", "-"),
            "Hindi": langs.get("हिन्दी (Hindi)", "-"),
            "Tamil": langs.get("தமிழ் (Tamil)", "-"),
            "Telugu": langs.get("తెలుగు (Telugu)", "-"),
            "Malayalam": langs.get("മലയാളം (Malayalam)", "-"),
        }
    )
st.dataframe(pd.DataFrame(term_rows), hide_index=True, width="stretch", alt="Six-language legal property terminology dictionary")
