"""Repository for property workspaces, clients, lawyer reviews, teams, and audit logs."""

from __future__ import annotations

import hashlib
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Tuple

from database.db import get_connection
from database.models import (
    AuditLogRecord,
    ClientProfileRecord,
    LawyerReviewRecord,
    PropertyWorkspaceRecord,
)


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class WorkspaceRepository:
    """Parameterized persistence for unified workspace metadata and audit events."""

    def __init__(self, db_path: Path | None = None) -> None:
        self.db_path = db_path

    # --- Property Workspaces ---
    def ensure_default_workspace(self, owner_username: str, organisation: str = "Personal") -> PropertyWorkspaceRecord:
        existing = self.list_workspaces(owner_username)
        if existing:
            return existing[0]
        return self.create_workspace(
            owner_username=owner_username,
            organisation=organisation,
            property_name="Primary Property Workspace",
            location_hint="Bengaluru",
        )

    def create_workspace(
        self,
        owner_username: str,
        property_name: str,
        organisation: str = "Personal",
        location_hint: str = "",
        client_name: str = "",
        project_name: str = "",
    ) -> PropertyWorkspaceRecord:
        ws_id = f"ws_{uuid.uuid4().hex[:8]}"
        now = _utc_now()
        conn = get_connection(self.db_path)
        try:
            conn.execute(
                """
                INSERT INTO property_workspaces
                (id, owner_username, organisation, property_name, location_hint, client_name, project_name, status, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, 'Active', ?)
                """,
                (
                    ws_id,
                    owner_username,
                    organisation or "Personal",
                    property_name.strip() or "Untitled Property",
                    location_hint.strip(),
                    client_name.strip(),
                    project_name.strip(),
                    now,
                ),
            )
            conn.commit()
            return PropertyWorkspaceRecord(
                id=ws_id,
                owner_username=owner_username,
                organisation=organisation or "Personal",
                property_name=property_name.strip() or "Untitled Property",
                location_hint=location_hint.strip(),
                client_name=client_name.strip(),
                project_name=project_name.strip(),
                status="Active",
                created_at=now,
            )
        finally:
            conn.close()

    def list_workspaces(self, owner_username: str, include_all_org: str | None = None) -> List[PropertyWorkspaceRecord]:
        conn = get_connection(self.db_path)
        try:
            if include_all_org:
                rows = conn.execute(
                    """
                    SELECT * FROM property_workspaces
                    WHERE owner_username = ? OR organisation = ?
                    ORDER BY created_at DESC
                    """,
                    (owner_username, include_all_org),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT DISTINCT pw.* FROM property_workspaces pw
                    LEFT JOIN team_memberships tm ON pw.id = tm.workspace_id
                    WHERE pw.owner_username = ? OR tm.member_username = ?
                    ORDER BY pw.created_at DESC
                    """,
                    (owner_username, owner_username),
                ).fetchall()
            return [
                PropertyWorkspaceRecord(
                    id=r["id"],
                    owner_username=r["owner_username"],
                    organisation=r["organisation"],
                    property_name=r["property_name"],
                    location_hint=r["location_hint"],
                    client_name=r["client_name"],
                    project_name=r["project_name"],
                    status=r["status"],
                    created_at=r["created_at"],
                )
                for r in rows
            ]
        finally:
            conn.close()

    def record_document_index(
        self,
        workspace_id: str,
        owner_username: str,
        filename: str,
        category: str,
        detected_language: str,
        page_count: int,
    ) -> None:
        conn = get_connection(self.db_path)
        try:
            conn.execute(
                """
                INSERT INTO workspace_doc_index
                (id, workspace_id, owner_username, filename, category, detected_language, page_count, status, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, 'Analysed', ?)
                """,
                (
                    f"wdoc_{uuid.uuid4().hex[:8]}",
                    workspace_id,
                    owner_username,
                    filename,
                    category,
                    detected_language,
                    page_count,
                    _utc_now(),
                ),
            )
            conn.commit()
        finally:
            conn.close()

    def list_workspace_doc_index(self, workspace_id: str, owner_username: str) -> List[Dict[str, object]]:
        conn = get_connection(self.db_path)
        try:
            rows = conn.execute(
                """
                SELECT id, filename, category, detected_language, page_count, status, created_at
                FROM workspace_doc_index
                WHERE workspace_id = ? AND owner_username = ?
                ORDER BY created_at DESC
                """,
                (workspace_id, owner_username),
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    # --- Client Management ---
    def create_client(
        self, owner_username: str, client_name: str, contact_info: str = "", notes: str = ""
    ) -> ClientProfileRecord:
        cid = f"cli_{uuid.uuid4().hex[:8]}"
        now = _utc_now()
        conn = get_connection(self.db_path)
        try:
            conn.execute(
                """
                INSERT INTO client_profiles (id, owner_username, client_name, contact_info, notes, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (cid, owner_username, client_name.strip(), contact_info.strip(), notes.strip(), now),
            )
            conn.commit()
            return ClientProfileRecord(
                id=cid,
                owner_username=owner_username,
                client_name=client_name.strip(),
                contact_info=contact_info.strip(),
                notes=notes.strip(),
                created_at=now,
            )
        finally:
            conn.close()

    def list_clients(self, owner_username: str) -> List[ClientProfileRecord]:
        conn = get_connection(self.db_path)
        try:
            rows = conn.execute(
                "SELECT * FROM client_profiles WHERE owner_username = ? ORDER BY created_at DESC",
                (owner_username,),
            ).fetchall()
            return [
                ClientProfileRecord(
                    id=r["id"],
                    owner_username=r["owner_username"],
                    client_name=r["client_name"],
                    contact_info=r["contact_info"],
                    notes=r["notes"],
                    created_at=r["created_at"],
                )
                for r in rows
            ]
        finally:
            conn.close()

    # --- Lawyer Review & Report Versioning ---
    def save_lawyer_review(
        self,
        workspace_id: str,
        reviewer_username: str,
        finding_id: str,
        ai_finding_summary: str,
        lawyer_decision: str,
        lawyer_comment: str,
        report_version: int = 1,
        original_prediction: str = "",
        corrected_value: str = "",
        extraction_source: str = "",
        training_consent: bool = False,
    ) -> LawyerReviewRecord:
        rid = f"rev_{uuid.uuid4().hex[:8]}"
        now = _utc_now()
        conn = get_connection(self.db_path)
        try:
            conn.execute(
                """
                INSERT INTO lawyer_reviews
                (id, workspace_id, reviewer_username, finding_id, ai_finding_summary, lawyer_decision, lawyer_comment,
                 original_prediction, corrected_value, extraction_source, training_consent, report_version, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    rid,
                    workspace_id,
                    reviewer_username,
                    finding_id,
                    ai_finding_summary[:240],
                    lawyer_decision,
                    lawyer_comment.strip(),
                    original_prediction[:240],
                    corrected_value[:240],
                    extraction_source[:120],
                    1 if training_consent else 0,
                    report_version,
                    now,
                ),
            )
            conn.commit()
            return LawyerReviewRecord(
                id=rid,
                workspace_id=workspace_id,
                reviewer_username=reviewer_username,
                finding_id=finding_id,
                ai_finding_summary=ai_finding_summary[:240],
                lawyer_decision=lawyer_decision,
                lawyer_comment=lawyer_comment.strip(),
                original_prediction=original_prediction[:240],
                corrected_value=corrected_value[:240],
                extraction_source=extraction_source[:120],
                training_consent=bool(training_consent),
                report_version=report_version,
                created_at=now,
            )
        finally:
            conn.close()

    def list_lawyer_reviews(self, workspace_id: str) -> List[LawyerReviewRecord]:
        conn = get_connection(self.db_path)
        try:
            rows = conn.execute(
                "SELECT * FROM lawyer_reviews WHERE workspace_id = ? ORDER BY created_at DESC",
                (workspace_id,),
            ).fetchall()
            return [
                LawyerReviewRecord(
                    id=r["id"],
                    workspace_id=r["workspace_id"],
                    reviewer_username=r["reviewer_username"],
                    finding_id=r["finding_id"],
                    ai_finding_summary=r["ai_finding_summary"],
                    lawyer_decision=r["lawyer_decision"],
                    lawyer_comment=r["lawyer_comment"],
                    original_prediction=r["original_prediction"] if "original_prediction" in r.keys() else "",
                    corrected_value=r["corrected_value"] if "corrected_value" in r.keys() else "",
                    extraction_source=r["extraction_source"] if "extraction_source" in r.keys() else "",
                    training_consent=bool(r["training_consent"]) if "training_consent" in r.keys() else False,
                    report_version=r["report_version"],
                    created_at=r["created_at"],
                )
                for r in rows
            ]
        finally:
            conn.close()

    def record_report_version(
        self, workspace_id: str, generated_by: str, report_mode: str, language: str
    ) -> int:
        conn = get_connection(self.db_path)
        try:
            row = conn.execute(
                "SELECT COALESCE(MAX(version_number), 0) AS max_v FROM report_versions WHERE workspace_id = ?",
                (workspace_id,),
            ).fetchone()
            next_v = int(row["max_v"]) + 1
            conn.execute(
                """
                INSERT INTO report_versions (id, workspace_id, generated_by, version_number, report_mode, language, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (f"rpt_{uuid.uuid4().hex[:8]}", workspace_id, generated_by, next_v, report_mode, language, _utc_now()),
            )
            conn.commit()
            return next_v
        finally:
            conn.close()

    def list_report_versions(self, workspace_id: str) -> List[Dict[str, object]]:
        conn = get_connection(self.db_path)
        try:
            rows = conn.execute(
                "SELECT * FROM report_versions WHERE workspace_id = ? ORDER BY version_number DESC",
                (workspace_id,),
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    # --- Team Collaboration ---
    def add_team_member(
        self, workspace_id: str, member_username: str, assigned_role: str, added_by: str
    ) -> None:
        conn = get_connection(self.db_path)
        try:
            conn.execute(
                """
                INSERT INTO team_memberships (id, workspace_id, member_username, assigned_role, added_by, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (f"tm_{uuid.uuid4().hex[:8]}", workspace_id, member_username, assigned_role, added_by, _utc_now()),
            )
            conn.commit()
        finally:
            conn.close()

    def list_team_members(self, workspace_id: str) -> List[Dict[str, object]]:
        conn = get_connection(self.db_path)
        try:
            rows = conn.execute(
                "SELECT * FROM team_memberships WHERE workspace_id = ? ORDER BY created_at DESC",
                (workspace_id,),
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    # --- Hash-Chained Audit Trail (metadata only, zero document PII) ---
    @staticmethod
    def _compute_audit_hash(
        prev_hash: str,
        timestamp: str,
        username: str,
        role: str,
        action: str,
        workspace_id: str,
        details: str,
    ) -> str:
        payload = f"{prev_hash}|{timestamp}|{username}|{role}|{action}|{workspace_id}|{details}"
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def log_audit(
        self,
        username: str,
        role: str,
        action: str,
        workspace_id: str = "",
        details: str = "",
    ) -> None:
        conn = get_connection(self.db_path)
        try:
            ts = _utc_now()
            clean_details = details[:200]
            last = conn.execute(
                "SELECT entry_hash FROM audit_logs ORDER BY id DESC LIMIT 1"
            ).fetchone()
            prev_hash = (last["entry_hash"] if last and last["entry_hash"] else "GENESIS")
            entry_hash = self._compute_audit_hash(
                prev_hash, ts, username, role, action, workspace_id, clean_details
            )
            conn.execute(
                """
                INSERT INTO audit_logs (timestamp, username, role, action, workspace_id, details, prev_hash, entry_hash)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (ts, username, role, action, workspace_id, clean_details, prev_hash, entry_hash),
            )
            conn.commit()
        finally:
            conn.close()

    def verify_audit_log_chain(self) -> Tuple[bool, int, str]:
        """Verify SHA-256 tamper-evidence across all hash-chained audit rows."""
        conn = get_connection(self.db_path)
        try:
            rows = conn.execute("SELECT * FROM audit_logs ORDER BY id ASC").fetchall()
            checked = 0
            expected_prev = "GENESIS"
            for r in rows:
                eh = r["entry_hash"] or ""
                ph = r["prev_hash"] or ""
                if not eh:
                    # Legacy pre-chain row created before schema upgrade
                    continue
                if checked > 0 and ph != expected_prev:
                    return False, checked, f"Chain break detected at audit row id={r['id']}"
                recomputed = self._compute_audit_hash(
                    ph, r["timestamp"], r["username"], r["role"], r["action"], r["workspace_id"], r["details"]
                )
                if recomputed != eh:
                    return False, checked, f"Hash mismatch detected at audit row id={r['id']}"
                expected_prev = eh
                checked += 1
            return True, checked, f"All {checked} chained audit event(s) verified untampered."
        finally:
            conn.close()

    def list_audit_logs(self, username: str | None = None, limit: int = 100) -> List[AuditLogRecord]:
        conn = get_connection(self.db_path)
        try:
            if username:
                rows = conn.execute(
                    "SELECT * FROM audit_logs WHERE username = ? ORDER BY id DESC LIMIT ?",
                    (username, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM audit_logs ORDER BY id DESC LIMIT ?",
                    (limit,),
                ).fetchall()
            return [
                AuditLogRecord(
                    id=r["id"],
                    timestamp=r["timestamp"],
                    username=r["username"],
                    role=r["role"],
                    action=r["action"],
                    workspace_id=r["workspace_id"],
                    details=r["details"],
                    prev_hash=r["prev_hash"] if "prev_hash" in r.keys() else "",
                    entry_hash=r["entry_hash"] if "entry_hash" in r.keys() else "",
                )
                for r in rows
            ]
        finally:
            conn.close()
