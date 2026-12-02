"""SQLite database initialization for auth, RBAC, workspaces, clients, reviews, and audit logs.

Privacy rule: Raw property documents and sensitive extracted text are never
written to SQLite in session-only mode. Audit logs record operational events only.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

from core.config import get_database_path


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def get_connection(db_path: Path | None = None) -> sqlite3.Connection:
    path = db_path or get_database_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(
    hash_password_fn: Callable[[str], str],
    db_path: Path | None = None,
) -> None:
    """Create tables if missing and seed roles, settings, and demo accounts."""
    conn = get_connection(db_path)
    try:
        cur = conn.cursor()
        cur.executescript(
            """
            CREATE TABLE IF NOT EXISTS roles (
                name TEXT PRIMARY KEY,
                permissions TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                full_name TEXT NOT NULL,
                email TEXT NOT NULL DEFAULT '',
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL REFERENCES roles(name),
                organisation TEXT NOT NULL DEFAULT 'Personal',
                is_active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS admins (
                user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
                granted_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS app_settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS property_workspaces (
                id TEXT PRIMARY KEY,
                owner_username TEXT NOT NULL,
                organisation TEXT NOT NULL DEFAULT 'Personal',
                property_name TEXT NOT NULL,
                location_hint TEXT NOT NULL DEFAULT '',
                client_name TEXT NOT NULL DEFAULT '',
                project_name TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'Active',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS workspace_doc_index (
                id TEXT PRIMARY KEY,
                workspace_id TEXT NOT NULL,
                owner_username TEXT NOT NULL,
                filename TEXT NOT NULL,
                category TEXT NOT NULL,
                detected_language TEXT NOT NULL,
                page_count INTEGER NOT NULL DEFAULT 1,
                status TEXT NOT NULL DEFAULT 'Analysed',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS client_profiles (
                id TEXT PRIMARY KEY,
                owner_username TEXT NOT NULL,
                client_name TEXT NOT NULL,
                contact_info TEXT NOT NULL DEFAULT '',
                notes TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS lawyer_reviews (
                id TEXT PRIMARY KEY,
                workspace_id TEXT NOT NULL,
                reviewer_username TEXT NOT NULL,
                finding_id TEXT NOT NULL,
                ai_finding_summary TEXT NOT NULL,
                lawyer_decision TEXT NOT NULL,
                lawyer_comment TEXT NOT NULL DEFAULT '',
                original_prediction TEXT NOT NULL DEFAULT '',
                corrected_value TEXT NOT NULL DEFAULT '',
                extraction_source TEXT NOT NULL DEFAULT '',
                training_consent INTEGER NOT NULL DEFAULT 0,
                report_version INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS team_memberships (
                id TEXT PRIMARY KEY,
                workspace_id TEXT NOT NULL,
                member_username TEXT NOT NULL,
                assigned_role TEXT NOT NULL,
                added_by TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS report_versions (
                id TEXT PRIMARY KEY,
                workspace_id TEXT NOT NULL,
                generated_by TEXT NOT NULL,
                version_number INTEGER NOT NULL,
                report_mode TEXT NOT NULL,
                language TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                username TEXT NOT NULL,
                role TEXT NOT NULL,
                action TEXT NOT NULL,
                workspace_id TEXT NOT NULL DEFAULT '',
                details TEXT NOT NULL DEFAULT '',
                prev_hash TEXT NOT NULL DEFAULT '',
                entry_hash TEXT NOT NULL DEFAULT ''
            );

            CREATE TABLE IF NOT EXISTS conversations (
                id TEXT PRIMARY KEY,
                owner_username TEXT NOT NULL,
                workspace_id TEXT NOT NULL DEFAULT '',
                title TEXT NOT NULL,
                answer_mode TEXT NOT NULL DEFAULT 'Combined Intelligence Mode',
                language TEXT NOT NULL DEFAULT 'English',
                external_ai_consent INTEGER NOT NULL DEFAULT 0,
                pinned_investigation_id TEXT NOT NULL DEFAULT '',
                retention_days INTEGER NOT NULL DEFAULT 30,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS conversation_messages (
                id TEXT PRIMARY KEY,
                conversation_id TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
                owner_username TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                answer_mode TEXT NOT NULL DEFAULT '',
                intent TEXT NOT NULL DEFAULT '',
                citations_json TEXT NOT NULL DEFAULT '[]',
                confidence REAL NOT NULL DEFAULT 0.0,
                evidence_coverage REAL NOT NULL DEFAULT 0.0,
                facts_json TEXT NOT NULL DEFAULT '[]',
                inferences_json TEXT NOT NULL DEFAULT '[]',
                warnings_json TEXT NOT NULL DEFAULT '[]',
                follow_ups_json TEXT NOT NULL DEFAULT '[]',
                visual_payload_json TEXT NOT NULL DEFAULT '{}',
                provider_used TEXT NOT NULL DEFAULT 'local_grounded',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS investigation_records (
                id TEXT PRIMARY KEY,
                owner_username TEXT NOT NULL,
                workspace_id TEXT NOT NULL DEFAULT '',
                investigation_id TEXT NOT NULL,
                title TEXT NOT NULL,
                property_classification TEXT NOT NULL DEFAULT '',
                outcome TEXT NOT NULL DEFAULT '',
                risk_score REAL NOT NULL DEFAULT 0.0,
                summary_json TEXT NOT NULL DEFAULT '{}',
                dossier_json TEXT NOT NULL DEFAULT '{}',
                events_json TEXT NOT NULL DEFAULT '[]',
                graphs_json TEXT NOT NULL DEFAULT '{}',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS api_sessions (
                token_hash TEXT PRIMARY KEY,
                username TEXT NOT NULL,
                role TEXT NOT NULL,
                csrf_token TEXT NOT NULL,
                expires_at INTEGER NOT NULL,
                revoked INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS investigation_jobs (
                id TEXT PRIMARY KEY,
                owner_username TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'PENDING',
                progress_pct INTEGER NOT NULL DEFAULT 0,
                stage_label TEXT NOT NULL DEFAULT 'Queued',
                investigation_id TEXT NOT NULL DEFAULT '',
                error_message TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            """
        )

        al_cols = {row["name"] for row in cur.execute("PRAGMA table_info(audit_logs)").fetchall()}
        for col_name, col_def in (
            ("prev_hash", "TEXT NOT NULL DEFAULT ''"),
            ("entry_hash", "TEXT NOT NULL DEFAULT ''"),
        ):
            if col_name not in al_cols:
                cur.execute(f"ALTER TABLE audit_logs ADD COLUMN {col_name} {col_def}")

        # Backfill organisation & email columns if DB existed from earlier prototype
        cols = {row["name"] for row in cur.execute("PRAGMA table_info(users)").fetchall()}
        if "organisation" not in cols:
            cur.execute("ALTER TABLE users ADD COLUMN organisation TEXT NOT NULL DEFAULT 'Personal'")
        if "email" not in cols:
            cur.execute("ALTER TABLE users ADD COLUMN email TEXT NOT NULL DEFAULT ''")
        cur.execute(
            "UPDATE users SET email = LOWER(TRIM(username)) WHERE (email IS NULL OR email = '') AND instr(username, '@') > 0"
        )

        lr_cols = {row["name"] for row in cur.execute("PRAGMA table_info(lawyer_reviews)").fetchall()}
        for col_name, col_def in (
            ("original_prediction", "TEXT NOT NULL DEFAULT ''"),
            ("corrected_value", "TEXT NOT NULL DEFAULT ''"),
            ("extraction_source", "TEXT NOT NULL DEFAULT ''"),
            ("training_consent", "INTEGER NOT NULL DEFAULT 0"),
        ):
            if col_name not in lr_cols:
                cur.execute(f"ALTER TABLE lawyer_reviews ADD COLUMN {col_name} {col_def}")

        now = _utc_now()
        role_defs = [
            ("user", "upload_documents,analyze_documents,correct_fields,download_reports"),
            ("admin", "manage_users,manage_categories,view_status,manage_settings,analyze_documents"),
            ("customer", "upload_documents,analyze_documents,correct_fields,download_reports"),
            ("lawyer", "client_management,lawyer_review,multi_doc_compare,download_reports"),
            ("consultant", "client_management,portfolio,report_sharing,download_reports"),
            ("builder", "portfolio,bulk_intake,completeness_tracking,team_collaboration"),
            ("enterprise_admin", "org_management,audit_logs,workflows,bulk_processing"),
            ("platform_admin", "full_platform_administration,manage_users,manage_categories,manage_settings"),
        ]
        for rname, perms in role_defs:
            cur.execute(
                "INSERT OR IGNORE INTO roles (name, permissions) VALUES (?, ?)",
                (rname, perms),
            )

        default_settings = [
            ("session_timeout_minutes", "30", "Auto-expire inactive user sessions (minutes)"),
            ("temp_expiry_minutes", "30", "Delete abandoned temporary uploads after (minutes)"),
            ("default_explanation_language", "English", "Default UI explanation language"),
            ("ocr_low_confidence_threshold", "70", "Confidence below which OCR tokens are highlighted yellow"),
            ("custom_document_categories", "[]", "JSON list of admin-added document categories"),
            ("deployment_mode", "hybrid_local_first", "Deployment profile: hybrid_local_first | cloud | private_onprem"),
            ("retention_policy", "session_only", "Document retention: session_only | private_workspace"),
            ("active_ocr_engine", "tesseract_plus_pymupdf", "OCR engine adapter identifier"),
        ]
        for key, value, desc in default_settings:
            cur.execute(
                "INSERT OR IGNORE INTO app_settings (key, value, description, updated_at) VALUES (?, ?, ?, ?)",
                (key, value, desc, now),
            )

        seed_accounts = [
            ("admin", "Platform Administrator", "Admin@PropertyMate1", "admin", "Property-Mate Platform"),
            ("demo_user", "Demo Homebuyer", "User@PropertyMate1", "user", "Personal"),
            ("lawyer_demo", "Adv. Meera Rao", "Lawyer@PropertyMate1", "lawyer", "Rao Legal Associates"),
            ("consultant_demo", "Kiran Estates", "Consultant@PropertyMate1", "consultant", "Kiran Realty Advisors"),
            ("builder_demo", "Skyline Builders", "Builder@PropertyMate1", "builder", "Skyline Developments"),
            ("enterprise_demo", "Metro Bank Ops", "Enterprise@PropertyMate1", "enterprise_admin", "Metro Housing Finance"),
        ]
        for uname, fname, pwd, role_name, org in seed_accounts:
            exists = cur.execute("SELECT 1 FROM users WHERE username = ?", (uname,)).fetchone()
            if not exists:
                cur.execute(
                    """
                    INSERT INTO users (username, full_name, password_hash, role, organisation, is_active, created_at)
                    VALUES (?, ?, ?, ?, ?, 1, ?)
                    """,
                    (uname, fname, hash_password_fn(pwd), role_name, org, now),
                )
                uid = cur.lastrowid
                if role_name in {"admin", "platform_admin", "enterprise_admin"}:
                    cur.execute(
                        "INSERT OR IGNORE INTO admins (user_id, granted_at) VALUES (?, ?)",
                        (uid, now),
                    )

        conn.commit()
    finally:
        conn.close()
