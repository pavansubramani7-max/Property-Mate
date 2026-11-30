"""Tests for privacy architecture, zero document DB tables, auth, and temp cleanup."""

from __future__ import annotations

import sqlite3
import time
from pathlib import Path

from core.authentication import AuthService, is_session_expired, logout_cleanup
from core.privacy_manager import cleanup_session_temp_dir, write_temp_bytes


def test_sqlite_contains_only_auth_and_settings_tables(tmp_path: Path) -> None:
    db_file = tmp_path / "test_pm.db"
    auth = AuthService(db_path=db_file)
    user, err = auth.authenticate("demo_user", "User@PropertyMate1")
    assert user is not None and err == ""

    bad_user, bad_err = auth.authenticate("demo_user", "WrongPassword!")
    assert bad_user is None and "Invalid" in bad_err

    conn = sqlite3.connect(str(db_file))
    tables = {
        row[0]
        for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
    }
    conn.close()

    assert {"users", "admins", "roles", "app_settings"}.issubset(tables)
    assert "documents" not in tables
    assert "property_records" not in tables


def test_temp_cleanup_and_session_expiry(tmp_path: Path) -> None:
    sid = "sess_privacy_test"
    written = write_temp_bytes(sid, "deed.pdf", b"%PDF-1.4 dummy", base_dir=tmp_path)
    assert written.exists()

    assert cleanup_session_temp_dir(sid, base_dir=tmp_path) is True
    assert not written.exists()

    state = {"pm_session_id": sid, "pm_user": "someone", "other": "keep"}
    logout_cleanup(state)
    assert "pm_user" not in state
    assert state["other"] == "keep"

    assert is_session_expired(time.time() - 3600, timeout_seconds=1800) is True
    assert is_session_expired(time.time() - 10, timeout_seconds=1800) is False
