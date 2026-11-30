"""Privacy and temporary workspace cleanup manager.

Enforces zero permanent storage of uploaded property documents, extracted OCR text,
or generated PDF reports on the server.
"""

from __future__ import annotations

import shutil
import time
from pathlib import Path

from core.config import get_temp_base_dir, load_config
from utils.logging_utils import get_logger

logger = get_logger(__name__)


def get_session_temp_dir(session_id: str, base_dir: Path | None = None) -> Path:
    root = base_dir or get_temp_base_dir()
    safe_id = "".join(ch for ch in session_id if ch.isalnum() or ch in ("-", "_")) or "default"
    session_dir = root / safe_id
    session_dir.mkdir(parents=True, exist_ok=True)
    return session_dir


def write_temp_bytes(session_id: str, filename: str, data: bytes, base_dir: Path | None = None) -> Path:
    session_dir = get_session_temp_dir(session_id, base_dir=base_dir)
    target = session_dir / filename
    target.write_bytes(data)
    return target


def cleanup_session_temp_dir(session_id: str, base_dir: Path | None = None) -> bool:
    """Delete all temporary files for a given session."""
    root = base_dir or get_temp_base_dir()
    safe_id = "".join(ch for ch in session_id if ch.isalnum() or ch in ("-", "_"))
    if not safe_id:
        return False
    session_dir = root / safe_id
    if session_dir.exists() and session_dir.is_dir():
        shutil.rmtree(session_dir, ignore_errors=True)
        logger.info("Cleaned up temporary workspace for session %s", safe_id[:8])
        return True
    return False


def purge_expired_temp_dirs(
    expiry_minutes: int | None = None,
    base_dir: Path | None = None,
) -> int:
    """Remove abandoned session directories older than expiry_minutes."""
    cfg = load_config()
    ttl_min = expiry_minutes if expiry_minutes is not None else int(cfg["privacy"]["temp_expiry_minutes"])
    root = base_dir or get_temp_base_dir()
    if not root.exists():
        return 0
    cutoff = time.time() - max(ttl_min, 1) * 60
    removed = 0
    for child in root.iterdir():
        if not child.is_dir():
            continue
        try:
            latest_mtime = child.stat().st_mtime
            for item in child.rglob("*"):
                latest_mtime = max(latest_mtime, item.stat().st_mtime)
            if latest_mtime < cutoff:
                shutil.rmtree(child, ignore_errors=True)
                removed += 1
        except OSError:
            continue
    if removed:
        logger.info("Purged %d expired temporary session directories", removed)
    return removed
