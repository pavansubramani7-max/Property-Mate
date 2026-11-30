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


@lru_cache(maxsize=2048)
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
