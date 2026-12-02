"""Parameterized SQLite repository for users, roles, and app settings."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from database.db import get_connection
from database.models import AppSettingsRecord, UserRecord, UserRole


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class UserRepository:
    """Data access layer for persistent user and configuration records."""

    def __init__(self, db_path: Path | None = None) -> None:
        self.db_path = db_path

    def _row_to_user(self, row) -> UserRecord:
        return UserRecord(
            id=row["id"],
            username=row["username"],
            full_name=row["full_name"],
            email=(row["email"] if "email" in row.keys() else "") or "",
            role=UserRole(row["role"]),
            organisation=row["organisation"] or "Personal",
            is_active=bool(row["is_active"]),
            created_at=row["created_at"],
        )

    def get_user_auth(self, identifier: str) -> Optional[Tuple[UserRecord, str]]:
        """Look up user by exact or case-insensitive username OR email."""
        ident = (identifier or "").strip()
        if not ident:
            return None
        conn = get_connection(self.db_path)
        try:
            row = conn.execute(
                """
                SELECT id, username, full_name, email, password_hash, role, organisation, is_active, created_at
                FROM users
                WHERE LOWER(TRIM(username)) = LOWER(?)
                   OR (email != '' AND LOWER(TRIM(email)) = LOWER(?))
                ORDER BY CASE WHEN LOWER(TRIM(username)) = LOWER(?) THEN 0 ELSE 1 END, id ASC
                LIMIT 1
                """,
                (ident, ident, ident),
            ).fetchone()
            if not row:
                return None
            return self._row_to_user(row), row["password_hash"]
        finally:
            conn.close()

    def get_user(self, identifier: str) -> Optional[UserRecord]:
        found = self.get_user_auth(identifier)
        return found[0] if found else None

    def list_users(self) -> List[UserRecord]:
        conn = get_connection(self.db_path)
        try:
            rows = conn.execute(
                "SELECT id, username, full_name, email, role, organisation, is_active, created_at FROM users ORDER BY id ASC"
            ).fetchall()
            return [self._row_to_user(r) for r in rows]
        finally:
            conn.close()

    def create_user(
        self,
        username: str,
        full_name: str,
        password_hash: str,
        role: UserRole = UserRole.CUSTOMER,
        organisation: str = "Personal",
        is_active: bool = True,
        email: str = "",
    ) -> UserRecord:
        conn = get_connection(self.db_path)
        now = _utc_now()
        uname_clean = username.strip()
        email_clean = (email or "").strip().lower()
        if not email_clean and "@" in uname_clean:
            email_clean = uname_clean.lower()
        try:
            cur = conn.cursor()
            cur.execute(
                """
                INSERT INTO users (username, full_name, email, password_hash, role, organisation, is_active, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (uname_clean, full_name.strip(), email_clean, password_hash, role.value, organisation.strip() or "Personal", 1 if is_active else 0, now),
            )
            user_id = cur.lastrowid
            if role in {UserRole.ADMIN, UserRole.PLATFORM_ADMIN, UserRole.ENTERPRISE_ADMIN}:
                cur.execute(
                    "INSERT OR IGNORE INTO admins (user_id, granted_at) VALUES (?, ?)",
                    (user_id, now),
                )
            conn.commit()
            return UserRecord(
                id=int(user_id),
                username=uname_clean,
                full_name=full_name.strip(),
                email=email_clean,
                role=role,
                organisation=organisation.strip() or "Personal",
                is_active=is_active,
                created_at=now,
            )
        finally:
            conn.close()

    def set_user_active(self, username: str, is_active: bool) -> None:
        ident = (username or "").strip()
        conn = get_connection(self.db_path)
        try:
            conn.execute(
                "UPDATE users SET is_active = ? WHERE LOWER(TRIM(username)) = LOWER(?) OR (email != '' AND LOWER(TRIM(email)) = LOWER(?))",
                (1 if is_active else 0, ident, ident),
            )
            conn.commit()
        finally:
            conn.close()

    def update_password_hash(self, username: str, password_hash: str) -> None:
        ident = (username or "").strip()
        conn = get_connection(self.db_path)
        try:
            conn.execute(
                "UPDATE users SET password_hash = ? WHERE LOWER(TRIM(username)) = LOWER(?) OR (email != '' AND LOWER(TRIM(email)) = LOWER(?))",
                (password_hash, ident, ident),
            )
            conn.commit()
        finally:
            conn.close()

    def update_user_role(self, username: str, role: UserRole) -> None:
        conn = get_connection(self.db_path)
        now = _utc_now()
        try:
            cur = conn.cursor()
            row = cur.execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone()
            if not row:
                return
            user_id = row["id"]
            cur.execute("UPDATE users SET role = ? WHERE id = ?", (role.value, user_id))
            if role in {UserRole.ADMIN, UserRole.PLATFORM_ADMIN, UserRole.ENTERPRISE_ADMIN}:
                cur.execute(
                    "INSERT OR IGNORE INTO admins (user_id, granted_at) VALUES (?, ?)",
                    (user_id, now),
                )
            else:
                cur.execute("DELETE FROM admins WHERE user_id = ?", (user_id,))
            conn.commit()
        finally:
            conn.close()

    def get_all_settings(self) -> Dict[str, AppSettingsRecord]:
        conn = get_connection(self.db_path)
        try:
            rows = conn.execute(
                "SELECT key, value, description, updated_at FROM app_settings ORDER BY key ASC"
            ).fetchall()
            return {
                r["key"]: AppSettingsRecord(
                    key=r["key"],
                    value=r["value"],
                    description=r["description"],
                    updated_at=r["updated_at"],
                )
                for r in rows
            }
        finally:
            conn.close()

    def get_setting(self, key: str, default: str = "") -> str:
        conn = get_connection(self.db_path)
        try:
            row = conn.execute("SELECT value FROM app_settings WHERE key = ?", (key,)).fetchone()
            return row["value"] if row else default
        finally:
            conn.close()

    def set_setting(self, key: str, value: str, description: str | None = None) -> None:
        conn = get_connection(self.db_path)
        now = _utc_now()
        try:
            if description is None:
                conn.execute(
                    """
                    INSERT INTO app_settings (key, value, updated_at)
                    VALUES (?, ?, ?)
                    ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at
                    """,
                    (key, value, now),
                )
            else:
                conn.execute(
                    """
                    INSERT INTO app_settings (key, value, description, updated_at)
                    VALUES (?, ?, ?, ?)
                    ON CONFLICT(key) DO UPDATE SET
                        value = excluded.value,
                        description = excluded.description,
                        updated_at = excluded.updated_at
                    """,
                    (key, value, description, now),
                )
            conn.commit()
        finally:
            conn.close()

    def get_custom_categories(self) -> List[Dict[str, str]]:
        raw = self.get_setting("custom_document_categories", "[]")
        try:
            data = json.loads(raw)
            return data if isinstance(data, list) else []
        except json.JSONDecodeError:
            return []

    def add_custom_category(self, name: str, group: str, description: str) -> None:
        categories = self.get_custom_categories()
        if any(c.get("name", "").lower() == name.strip().lower() for c in categories):
            return
        categories.append(
            {"name": name.strip(), "group": group.strip(), "description": description.strip()}
        )
        self.set_setting("custom_document_categories", json.dumps(categories))
