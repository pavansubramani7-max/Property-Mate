"""Tenant-isolated repository for LEGIT AI conversations, messages, sessions, and investigations."""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from database.db import get_connection


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _to_json_safe(obj: Any) -> Any:
    if hasattr(obj, "model_dump"):
        return obj.model_dump(mode="json")
    return str(obj)


class LegitRepository:
    """Strict tenant-isolated persistence for LEGIT AI conversations, messages, tokens, and investigations."""

    def __init__(self, db_path: Path | None = None) -> None:
        self.db_path = db_path

    # --- Conversations ---
    def create_conversation(
        self,
        owner_username: str,
        *,
        title: str = "New Investigation Chat",
        workspace_id: str = "",
        answer_mode: str = "Combined Intelligence Mode",
        language: str = "English",
        external_ai_consent: bool = False,
        retention_days: int = 30,
    ) -> Dict[str, Any]:
        cid = f"conv_{uuid.uuid4().hex[:10]}"
        now = _utc_now()
        conn = get_connection(self.db_path)
        try:
            conn.execute(
                """
                INSERT INTO conversations
                (id, owner_username, workspace_id, title, answer_mode, language, external_ai_consent,
                 pinned_investigation_id, retention_days, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, '', ?, ?, ?)
                """,
                (
                    cid,
                    owner_username,
                    workspace_id,
                    (title or "New Investigation Chat")[:140],
                    answer_mode,
                    language,
                    1 if external_ai_consent else 0,
                    int(retention_days),
                    now,
                    now,
                ),
            )
            conn.commit()
            return self.get_conversation(cid, owner_username) or {}
        finally:
            conn.close()

    def list_conversations(self, owner_username: str, search: str = "") -> List[Dict[str, Any]]:
        conn = get_connection(self.db_path)
        try:
            q = f"%{search.strip()}%"
            if search.strip():
                rows = conn.execute(
                    """
                    SELECT DISTINCT c.* FROM conversations c
                    LEFT JOIN conversation_messages m ON c.id = m.conversation_id
                    WHERE c.owner_username = ? AND (c.title LIKE ? OR m.content LIKE ?)
                    ORDER BY c.updated_at DESC
                    """,
                    (owner_username, q, q),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM conversations WHERE owner_username = ? ORDER BY updated_at DESC",
                    (owner_username,),
                ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    def get_conversation(self, conversation_id: str, owner_username: str) -> Optional[Dict[str, Any]]:
        conn = get_connection(self.db_path)
        try:
            row = conn.execute(
                "SELECT * FROM conversations WHERE id = ? AND owner_username = ?",
                (conversation_id, owner_username),
            ).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def update_conversation(
        self,
        conversation_id: str,
        owner_username: str,
        *,
        title: str | None = None,
        answer_mode: str | None = None,
        language: str | None = None,
        external_ai_consent: bool | None = None,
        pinned_investigation_id: str | None = None,
        retention_days: int | None = None,
    ) -> Optional[Dict[str, Any]]:
        existing = self.get_conversation(conversation_id, owner_username)
        if not existing:
            return None
        conn = get_connection(self.db_path)
        try:
            conn.execute(
                """
                UPDATE conversations
                SET title = ?, answer_mode = ?, language = ?, external_ai_consent = ?,
                    pinned_investigation_id = ?, retention_days = ?, updated_at = ?
                WHERE id = ? AND owner_username = ?
                """,
                (
                    (title if title is not None else existing["title"])[:140],
                    answer_mode if answer_mode is not None else existing["answer_mode"],
                    language if language is not None else existing["language"],
                    1 if (external_ai_consent if external_ai_consent is not None else bool(existing["external_ai_consent"])) else 0,
                    pinned_investigation_id if pinned_investigation_id is not None else existing["pinned_investigation_id"],
                    int(retention_days if retention_days is not None else existing["retention_days"]),
                    _utc_now(),
                    conversation_id,
                    owner_username,
                ),
            )
            conn.commit()
            return self.get_conversation(conversation_id, owner_username)
        finally:
            conn.close()

    def delete_conversation(self, conversation_id: str, owner_username: str) -> bool:
        conn = get_connection(self.db_path)
        try:
            cur = conn.execute(
                "DELETE FROM conversations WHERE id = ? AND owner_username = ?",
                (conversation_id, owner_username),
            )
            conn.commit()
            return cur.rowcount > 0
        finally:
            conn.close()

    # --- Messages ---
    def add_message(
        self,
        conversation_id: str,
        owner_username: str,
        *,
        role: str,
        content: str,
        answer_mode: str = "",
        intent: str = "",
        citations: List[Dict[str, Any]] | None = None,
        confidence: float = 0.0,
        evidence_coverage: float = 0.0,
        facts: List[str] | None = None,
        inferences: List[str] | None = None,
        warnings: List[str] | None = None,
        follow_ups: List[str] | None = None,
        visual_payload: Dict[str, Any] | None = None,
        provider_used: str = "local_grounded",
    ) -> Dict[str, Any]:
        mid = f"msg_{uuid.uuid4().hex[:12]}"
        now = _utc_now()
        conn = get_connection(self.db_path)
        try:
            conn.execute(
                """
                INSERT INTO conversation_messages
                (id, conversation_id, owner_username, role, content, answer_mode, intent,
                 citations_json, confidence, evidence_coverage, facts_json, inferences_json,
                 warnings_json, follow_ups_json, visual_payload_json, provider_used, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    mid,
                    conversation_id,
                    owner_username,
                    role,
                    content,
                    answer_mode,
                    intent,
                    json.dumps(citations or [], ensure_ascii=False),
                    float(confidence),
                    float(evidence_coverage),
                    json.dumps(facts or [], ensure_ascii=False),
                    json.dumps(inferences or [], ensure_ascii=False),
                    json.dumps(warnings or [], ensure_ascii=False),
                    json.dumps(follow_ups or [], ensure_ascii=False),
                    json.dumps(visual_payload or {}, ensure_ascii=False),
                    provider_used,
                    now,
                ),
            )
            conn.execute(
                "UPDATE conversations SET updated_at = ? WHERE id = ? AND owner_username = ?",
                (now, conversation_id, owner_username),
            )
            conn.commit()
            return {
                "id": mid,
                "conversation_id": conversation_id,
                "owner_username": owner_username,
                "role": role,
                "content": content,
                "answer_mode": answer_mode,
                "intent": intent,
                "citations": citations or [],
                "confidence": float(confidence),
                "evidence_coverage": float(evidence_coverage),
                "facts": facts or [],
                "inferences": inferences or [],
                "warnings": warnings or [],
                "follow_ups": follow_ups or [],
                "visual_payload": visual_payload or {},
                "provider_used": provider_used,
                "created_at": now,
            }
        finally:
            conn.close()

    def list_messages(self, conversation_id: str, owner_username: str) -> List[Dict[str, Any]]:
        conn = get_connection(self.db_path)
        try:
            rows = conn.execute(
                """
                SELECT * FROM conversation_messages
                WHERE conversation_id = ? AND owner_username = ?
                ORDER BY created_at ASC, rowid ASC
                """,
                (conversation_id, owner_username),
            ).fetchall()
            out: List[Dict[str, Any]] = []
            for r in rows:
                d = dict(r)
                d["citations"] = json.loads(d.pop("citations_json", "[]") or "[]")
                d["facts"] = json.loads(d.pop("facts_json", "[]") or "[]")
                d["inferences"] = json.loads(d.pop("inferences_json", "[]") or "[]")
                d["warnings"] = json.loads(d.pop("warnings_json", "[]") or "[]")
                d["follow_ups"] = json.loads(d.pop("follow_ups_json", "[]") or "[]")
                d["visual_payload"] = json.loads(d.pop("visual_payload_json", "{}") or "{}")
                out.append(d)
            return out
        finally:
            conn.close()

    def truncate_messages_after(self, conversation_id: str, owner_username: str, message_id: str) -> bool:
        """Delete a message and any subsequent replies so prompt edit/regenerate stays clean."""
        conn = get_connection(self.db_path)
        try:
            row = conn.execute(
                "SELECT rowid FROM conversation_messages WHERE id = ? AND conversation_id = ? AND owner_username = ?",
                (message_id, conversation_id, owner_username),
            ).fetchone()
            if not row:
                return False
            conn.execute(
                "DELETE FROM conversation_messages WHERE conversation_id = ? AND owner_username = ? AND rowid >= ?",
                (conversation_id, owner_username, int(row["rowid"])),
            )
            conn.commit()
            return True
        finally:
            conn.close()

    # --- Investigations (structured metadata & dossier graphs, strict tenant isolation) ---
    def save_investigation(
        self,
        owner_username: str,
        *,
        investigation_id: str,
        title: str,
        workspace_id: str = "",
        property_classification: str = "",
        outcome: str = "",
        risk_score: float = 0.0,
        summary: Dict[str, Any] | None = None,
        dossier: Dict[str, Any] | None = None,
        events: List[Dict[str, Any]] | None = None,
        graphs: Dict[str, Any] | None = None,
    ) -> Dict[str, Any]:
        rec_id = f"invrec_{uuid.uuid4().hex[:10]}"
        now = _utc_now()
        conn = get_connection(self.db_path)
        try:
            conn.execute(
                """
                INSERT INTO investigation_records
                (id, owner_username, workspace_id, investigation_id, title, property_classification,
                 outcome, risk_score, summary_json, dossier_json, events_json, graphs_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    rec_id,
                    owner_username,
                    workspace_id,
                    investigation_id,
                    title[:180],
                    property_classification,
                    outcome,
                    float(risk_score),
                    json.dumps(summary or {}, ensure_ascii=False, default=_to_json_safe),
                    json.dumps(dossier or {}, ensure_ascii=False, default=_to_json_safe),
                    json.dumps(events or [], ensure_ascii=False, default=_to_json_safe),
                    json.dumps(graphs or {}, ensure_ascii=False, default=_to_json_safe),
                    now,
                ),
            )
            conn.commit()
            return self.get_investigation(investigation_id, owner_username) or {}
        finally:
            conn.close()

    def list_investigations(self, owner_username: str) -> List[Dict[str, Any]]:
        conn = get_connection(self.db_path)
        try:
            rows = conn.execute(
                """
                SELECT id, owner_username, workspace_id, investigation_id, title,
                       property_classification, outcome, risk_score, summary_json, created_at
                FROM investigation_records
                WHERE owner_username = ?
                ORDER BY created_at DESC, rowid DESC
                """,
                (owner_username,),
            ).fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["summary"] = json.loads(d.pop("summary_json", "{}") or "{}")
                out.append(d)
            return out
        finally:
            conn.close()

    def get_investigation(self, investigation_id: str, owner_username: str) -> Optional[Dict[str, Any]]:
        conn = get_connection(self.db_path)
        try:
            row = conn.execute(
                """
                SELECT * FROM investigation_records
                WHERE (investigation_id = ? OR id = ?) AND owner_username = ?
                ORDER BY rowid DESC LIMIT 1
                """,
                (investigation_id, investigation_id, owner_username),
            ).fetchone()
            if not row:
                return None
            d = dict(row)
            d["summary"] = json.loads(d.pop("summary_json", "{}") or "{}")
            d["dossier"] = json.loads(d.pop("dossier_json", "{}") or "{}")
            d["events"] = json.loads(d.pop("events_json", "[]") or "[]")
            d["graphs"] = json.loads(d.pop("graphs_json", "{}") or "{}")
            return d
        finally:
            conn.close()

    def delete_investigation(self, investigation_id: str, owner_username: str) -> bool:
        conn = get_connection(self.db_path)
        try:
            cur = conn.execute(
                "DELETE FROM investigation_records WHERE (investigation_id = ? OR id = ?) AND owner_username = ?",
                (investigation_id, investigation_id, owner_username),
            )
            conn.commit()
            return cur.rowcount > 0
        finally:
            conn.close()

    # --- API Auth Session Tokens ---
    def save_session_token(
        self,
        token_hash: str,
        username: str,
        role: str,
        csrf_token: str,
        expires_at: int,
    ) -> None:
        conn = get_connection(self.db_path)
        try:
            conn.execute(
                """
                INSERT OR REPLACE INTO api_sessions
                (token_hash, username, role, csrf_token, expires_at, revoked, created_at)
                VALUES (?, ?, ?, ?, ?, 0, ?)
                """,
                (token_hash, username, role, csrf_token, int(expires_at), _utc_now()),
            )
            conn.commit()
        finally:
            conn.close()

    def get_session_token(self, token_hash: str) -> Optional[Dict[str, Any]]:
        conn = get_connection(self.db_path)
        try:
            row = conn.execute(
                "SELECT * FROM api_sessions WHERE token_hash = ? AND revoked = 0",
                (token_hash,),
            ).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def revoke_session_token(self, token_hash: str) -> None:
        conn = get_connection(self.db_path)
        try:
            conn.execute("UPDATE api_sessions SET revoked = 1 WHERE token_hash = ?", (token_hash,))
            conn.commit()
        finally:
            conn.close()

    # --- Durable Investigation Jobs ---
    def create_job(self, owner_username: str, *, stage_label: str = "Queued") -> Dict[str, Any]:
        jid = f"job_{uuid.uuid4().hex[:10]}"
        now = _utc_now()
        conn = get_connection(self.db_path)
        try:
            conn.execute(
                """
                INSERT INTO investigation_jobs
                (id, owner_username, status, progress_pct, stage_label, investigation_id, error_message, created_at, updated_at)
                VALUES (?, ?, 'PENDING', 5, ?, '', '', ?, ?)
                """,
                (jid, owner_username, stage_label, now, now),
            )
            conn.commit()
            return self.get_job(jid, owner_username) or {}
        finally:
            conn.close()

    def update_job(
        self,
        job_id: str,
        owner_username: str,
        *,
        status: str | None = None,
        progress_pct: int | None = None,
        stage_label: str | None = None,
        investigation_id: str | None = None,
        error_message: str | None = None,
    ) -> Optional[Dict[str, Any]]:
        existing = self.get_job(job_id, owner_username)
        if not existing:
            return None
        conn = get_connection(self.db_path)
        try:
            conn.execute(
                """
                UPDATE investigation_jobs
                SET status = ?, progress_pct = ?, stage_label = ?, investigation_id = ?, error_message = ?, updated_at = ?
                WHERE id = ? AND owner_username = ?
                """,
                (
                    status if status is not None else existing["status"],
                    progress_pct if progress_pct is not None else existing["progress_pct"],
                    stage_label if stage_label is not None else existing["stage_label"],
                    investigation_id if investigation_id is not None else existing["investigation_id"],
                    error_message if error_message is not None else existing["error_message"],
                    _utc_now(),
                    job_id,
                    owner_username,
                ),
            )
            conn.commit()
            return self.get_job(job_id, owner_username)
        finally:
            conn.close()

    def get_job(self, job_id: str, owner_username: str) -> Optional[Dict[str, Any]]:
        conn = get_connection(self.db_path)
        try:
            row = conn.execute(
                "SELECT * FROM investigation_jobs WHERE id = ? AND owner_username = ?",
                (job_id, owner_username),
            ).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def list_jobs(self, owner_username: str) -> List[Dict[str, Any]]:
        conn = get_connection(self.db_path)
        try:
            rows = conn.execute(
                "SELECT * FROM investigation_jobs WHERE owner_username = ? ORDER BY created_at DESC LIMIT 30",
                (owner_username,),
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()
