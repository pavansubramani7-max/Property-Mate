"""Streamlit session state initialization and expiry helper."""

from __future__ import annotations

import hashlib
import secrets
import time
from datetime import datetime, timezone
from typing import Any, Optional

from core.authentication import AuthService, is_session_expired, logout_cleanup
from database.models import UserRecord


def init_session_state(session_state: Any) -> None:
    """Initialize required Property-Mate session keys in one deterministic place."""
    if "pm_session_id" not in session_state:
        session_state["pm_session_id"] = secrets.token_hex(12)
    if "pm_csrf_token" not in session_state:
        session_state["pm_csrf_token"] = secrets.token_urlsafe(24)
    if "pm_login_utc" not in session_state:
        session_state["pm_login_utc"] = ""
    if "pm_session_fingerprint" not in session_state:
        session_state["pm_session_fingerprint"] = ""
    if "pm_user" not in session_state:
        session_state["pm_user"] = None
    if "pm_last_activity" not in session_state:
        session_state["pm_last_activity"] = None
    if "pm_preferred_language" not in session_state:
        session_state["pm_preferred_language"] = "English"
    if "pm_verification_session" not in session_state:
        session_state["pm_verification_session"] = None
    if "pm_active_doc_index" not in session_state:
        session_state["pm_active_doc_index"] = 0
    if "pm_active_page_num" not in session_state:
        session_state["pm_active_page_num"] = 1
    if "pm_session_expired_notice" not in session_state:
        session_state["pm_session_expired_notice"] = False
    if "pm_active_workspace_id" not in session_state:
        session_state["pm_active_workspace_id"] = ""
    if "pm_active_workspace_name" not in session_state:
        session_state["pm_active_workspace_name"] = "Primary Property Workspace"
    if "pm_assistant_history" not in session_state:
        session_state["pm_assistant_history"] = []


def record_login(session_state: Any, user: UserRecord) -> None:
    sid = secrets.token_hex(12)
    session_state["pm_session_id"] = sid
    session_state["pm_csrf_token"] = secrets.token_urlsafe(24)
    session_state["pm_login_utc"] = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    session_state["pm_session_fingerprint"] = hashlib.sha256(f"{sid}:{user.username}".encode("utf-8")).hexdigest()[:16]
    session_state["pm_user"] = user
    session_state["pm_last_activity"] = time.time()
    session_state["pm_verification_session"] = None
    session_state["pm_active_doc_index"] = 0
    session_state["pm_active_page_num"] = 1
    session_state["pm_session_expired_notice"] = False
    session_state["pm_active_workspace_id"] = ""
    session_state["pm_active_workspace_name"] = "Primary Property Workspace"
    session_state["pm_assistant_history"] = []


def enforce_active_session(session_state: Any, auth_service: AuthService) -> Optional[UserRecord]:
    """Verify login state and explicit session expiry on each interaction."""
    init_session_state(session_state)
    user = session_state.get("pm_user")
    if user is None:
        return None
    timeout = auth_service.get_session_timeout_seconds()
    if is_session_expired(session_state.get("pm_last_activity"), timeout):
        logout_cleanup(session_state)
        init_session_state(session_state)
        session_state["pm_session_expired_notice"] = True
        return None
    session_state["pm_last_activity"] = time.time()
    return user
