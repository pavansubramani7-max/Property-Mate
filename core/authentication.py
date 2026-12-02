"""Authentication, password hashing, and strict session-expiry enforcement.

Security rules from specification:
- No Remember Me option
- No persistent login across new sessions
- Secure password hashing (Argon2id with PBKDF2-SHA256 fallback)
- Session state and temporary files cleared on logout or expiry
"""

from __future__ import annotations

import hashlib
import hmac
import re
import secrets
import time
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from core.config import load_config
from core.privacy_manager import cleanup_session_temp_dir, purge_expired_temp_dirs
from database.db import init_db
from database.models import UserRecord, UserRole
from database.user_repository import UserRepository

try:
    from argon2 import PasswordHasher  # type: ignore
    from argon2.exceptions import VerifyMismatchError  # type: ignore

    _ARGON2_HASHER: Optional[PasswordHasher] = PasswordHasher()
except ImportError:
    _ARGON2_HASHER = None
    VerifyMismatchError = Exception  # type: ignore


def hash_password(password: str) -> str:
    """Hash a password with Argon2id (or PBKDF2-HMAC-SHA256 fallback)."""
    if _ARGON2_HASHER is not None:
        return _ARGON2_HASHER.hash(password)
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 200_000).hex()
    return f"pbkdf2_sha256$200000${salt}${digest}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify plaintext password against stored Argon2 or PBKDF2 hash."""
    if stored_hash.startswith("$argon2") and _ARGON2_HASHER is not None:
        try:
            return bool(_ARGON2_HASHER.verify(stored_hash, password))
        except VerifyMismatchError:
            return False
    if stored_hash.startswith("pbkdf2_sha256$"):
        parts = stored_hash.split("$")
        if len(parts) != 4:
            return False
        _, iter_str, salt, expected = parts
        digest = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt.encode("utf-8"),
            int(iter_str),
        ).hex()
        return hmac.compare_digest(digest, expected)
    return False


class AuthService:
    """Handles login, user creation, brute-force rate limiting, and session timeout validation."""

    MAX_FAILED_ATTEMPTS = 5
    WINDOW_SECONDS = 300.0
    LOCKOUT_SECONDS = 60.0

    def __init__(self, db_path: Path | None = None) -> None:
        self.db_path = db_path
        init_db(hash_password, db_path=self.db_path)
        self.repo = UserRepository(db_path=self.db_path)
        self._failed_attempts: Dict[str, List[float]] = defaultdict(list)
        self._locked_until: Dict[str, float] = {}

    def _prune_failures(self, uname_l: str, now: float) -> None:
        self._failed_attempts[uname_l] = [
            ts for ts in self._failed_attempts[uname_l] if (now - ts) <= self.WINDOW_SECONDS
        ]

    def get_rate_limit_status(self, username: str) -> Dict[str, object]:
        uname_l = (username or "").strip().lower()
        now = time.time()
        self._prune_failures(uname_l, now)
        locked_rem = max(0, int(self._locked_until.get(uname_l, 0.0) - now))
        return {
            "recent_failures": len(self._failed_attempts.get(uname_l, [])),
            "locked_seconds_remaining": locked_rem,
        }

    def authenticate(self, username: str, password: str) -> Tuple[Optional[UserRecord], str]:
        purge_expired_temp_dirs()
        if not username or not password:
            return None, "Please enter both username and password."
        uname = username.strip()
        uname_l = uname.lower()
        now = time.time()
        locked_until = self._locked_until.get(uname_l, 0.0)
        if now < locked_until:
            wait_s = max(1, int(locked_until - now))
            return None, f"Too many failed attempts. Account cooldown active ({wait_s}s remaining)."

        self._prune_failures(uname_l, now)
        found = self.repo.get_user_auth(uname)
        if not found:
            self._failed_attempts[uname_l].append(now)
            if len(self._failed_attempts[uname_l]) >= self.MAX_FAILED_ATTEMPTS:
                self._locked_until[uname_l] = now + self.LOCKOUT_SECONDS
                return None, f"Too many failed attempts. Please wait {int(self.LOCKOUT_SECONDS)}s before retrying."
            return None, "Invalid username or password."
        user, password_hash = found
        if not verify_password(password, password_hash):
            self._failed_attempts[uname_l].append(now)
            if len(self._failed_attempts[uname_l]) >= self.MAX_FAILED_ATTEMPTS:
                self._locked_until[uname_l] = now + self.LOCKOUT_SECONDS
                return None, f"Too many failed attempts. Please wait {int(self.LOCKOUT_SECONDS)}s before retrying."
            return None, "Invalid username or password."
        if not user.is_active:
            return None, "Account access is pending owner approval or restricted. Contact the administrator for permission."

        self._failed_attempts.pop(uname_l, None)
        self._locked_until.pop(uname_l, None)
        if user.email:
            self._failed_attempts.pop(user.email.strip().lower(), None)
            self._locked_until.pop(user.email.strip().lower(), None)
        return user, ""

    def get_registration_invite_code(self) -> str:
        code = self.repo.get_setting("registration_invite_code", "").strip()
        if not code:
            code = "PM-OWNER-2026"
            self.repo.set_setting(
                "registration_invite_code",
                code,
                "Owner permission code enabling immediate approval of new account requests",
            )
        return code

    def register_user(
        self,
        username: str,
        full_name: str,
        password: str,
        role: UserRole = UserRole.CUSTOMER,
        organisation: str = "Personal",
        *,
        require_owner_permission: bool = False,
        access_code: str = "",
        email: str = "",
    ) -> Tuple[Optional[UserRecord], str]:
        cfg = load_config()
        min_len = int(cfg["auth"]["min_password_length"])
        uname = (username or "").strip()
        clean_email = (email or "").strip().lower()
        if not uname and clean_email:
            uname = clean_email
        if not clean_email and "@" in uname:
            clean_email = uname.lower()

        if len(uname) < 3 or not re.match(r"^[A-Za-z0-9_.\-@+]+$", uname):
            return None, "Username must be at least 3 characters (letters, digits, _ . - @ +)."
        if clean_email and not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", clean_email):
            return None, "Please enter a valid email address (e.g. name@example.com)."
        if len(password) < min_len:
            return None, f"Password must be at least {min_len} characters."
        if not (re.search(r"[A-Z]", password) and re.search(r"[a-z]", password) and re.search(r"\d", password)):
            return None, "Password must contain at least one uppercase letter, lowercase letter, and number."

        existing = self.repo.get_user_auth(uname)
        if existing is not None:
            existing_user, existing_hash = existing
            if (
                not require_owner_permission
                and not existing_user.is_active
                and verify_password(password, existing_hash)
            ):
                self.repo.set_user_active(existing_user.username, True)
                self._failed_attempts.pop(existing_user.username.lower(), None)
                self._locked_until.pop(existing_user.username.lower(), None)
                reactivated = self.repo.get_user(existing_user.username)
                return reactivated, ""
            return None, "Username already exists. Switch to Sign in or Reset password."

        if clean_email:
            existing_by_email = self.repo.get_user_auth(clean_email)
            if existing_by_email is not None:
                return None, "An account with this email is already registered. Use Sign in instead."

        is_active = True
        status_note = ""
        if require_owner_permission:
            expected_code = self.get_registration_invite_code()
            provided = (access_code or "").strip()
            if not provided or not hmac.compare_digest(provided, expected_code):
                is_active = False
                status_note = "PENDING_OWNER_APPROVAL"

        user = self.repo.create_user(
            uname,
            full_name.strip() or uname,
            hash_password(password),
            role=role,
            organisation=organisation,
            is_active=is_active,
            email=clean_email,
        )
        self._failed_attempts.pop(uname.lower(), None)
        self._locked_until.pop(uname.lower(), None)
        if clean_email:
            self._failed_attempts.pop(clean_email, None)
            self._locked_until.pop(clean_email, None)
        return user, status_note

    def reset_password_verified(self, username: str, full_name: str, new_password: str) -> Tuple[bool, str]:
        """Verify username/email + registered full name (rate-limited) before updating Argon2id password hash."""
        uname = (username or "").strip()
        fname = (full_name or "").strip()
        if not uname or not fname or not new_password:
            return False, "Please provide username/email, registered full name, and a new password."
        uname_l = uname.lower()
        now = time.time()
        locked_until = self._locked_until.get(uname_l, 0.0)
        if now < locked_until:
            wait_s = max(1, int(locked_until - now))
            return False, f"Too many recovery attempts. Wait {wait_s}s before retrying."

        cfg = load_config()
        min_len = int(cfg["auth"]["min_password_length"])
        if len(new_password) < min_len or not (
            re.search(r"[A-Z]", new_password) and re.search(r"[a-z]", new_password) and re.search(r"\d", new_password)
        ):
            return False, f"New password must be at least {min_len} chars with uppercase, lowercase, and a digit."

        found = self.repo.get_user_auth(uname)
        if not found or not hmac.compare_digest(found[0].full_name.strip().lower(), fname.lower()):
            self._failed_attempts[uname_l].append(now)
            if len(self._failed_attempts[uname_l]) >= self.MAX_FAILED_ATTEMPTS:
                self._locked_until[uname_l] = now + self.LOCKOUT_SECONDS
            return False, "Account recovery details could not be verified."

        target_user = found[0]
        self.repo.update_password_hash(target_user.username, hash_password(new_password))
        self._failed_attempts.pop(uname_l, None)
        self._locked_until.pop(uname_l, None)
        self._failed_attempts.pop(target_user.username.lower(), None)
        self._locked_until.pop(target_user.username.lower(), None)
        return True, "Password updated securely with Argon2id. Sign in with your new credentials."

    def get_session_timeout_seconds(self) -> int:
        raw = self.repo.get_setting("session_timeout_minutes", "30")
        try:
            minutes = max(1, int(raw))
        except ValueError:
            minutes = 30
        return minutes * 60


def is_session_expired(last_activity_ts: float | None, timeout_seconds: int) -> bool:
    if not last_activity_ts:
        return True
    return (time.time() - last_activity_ts) > timeout_seconds


def logout_cleanup(session_state: dict) -> None:
    """Clear sensitive session state and delete temporary uploaded files."""
    session_id = session_state.get("pm_session_id")
    if session_id:
        cleanup_session_temp_dir(str(session_id))
    for key in list(session_state.keys()):
        if key.startswith("pm_"):
            del session_state[key]
