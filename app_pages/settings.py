"""19. Settings — Language preferences, OCR engine adapters, and retention diagnostics."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from nlp.translator import SUPPORTED_LANGUAGES
from ocr.ocr_engine import get_ocr_adapter_catalogue, get_ocr_status
from utils.ui_helpers import get_user_repository, safe_language_index

repo = get_user_repository()

st.title("Settings", icon=":material/settings:")

with st.container(border=True):
    st.subheader("Language & display preferences")
    lang = st.selectbox(
        "Preferred explanation language (6 languages)",
        SUPPORTED_LANGUAGES,
        index=safe_language_index(st.session_state.get("pm_preferred_language", "English")),
        key="settings_lang_control",
    )
    st.session_state.pm_preferred_language = lang
    st.caption(
        "Property-Mate always preserves original Kannada, Hindi, Tamil, Telugu, Malayalam, or English extracted text and "
        "shows explanations in your chosen language."
    )

with st.container(border=True):
    st.subheader("Replaceable OCR & deployment diagnostics")
    ocr = get_ocr_status()
    st.markdown(f"- **Tesseract binary:** `{ocr['executable'] or 'Not installed (digital PDFs supported via PyMuPDF)'}`")
    st.markdown(f"- **Installed Tesseract packs:** `{', '.join(ocr['languages']) or 'None'}`")
    st.markdown(f"- **Active OCR adapter:** `{repo.get_setting('active_ocr_engine', 'tesseract_plus_pymupdf')}`")
    st.markdown(f"- **Deployment profile:** `{repo.get_setting('deployment_mode', 'hybrid_local_first')}`")
    st.markdown(f"- **Document retention policy:** `{repo.get_setting('retention_policy', 'session_only')}`")
    st.markdown(f"- **Session timeout:** `{repo.get_setting('session_timeout_minutes', '30')} minutes`")

    st.dataframe(
        pd.DataFrame(get_ocr_adapter_catalogue()),
        hide_index=True,
        alt="OCR engine adapter registry and license status",
    )
