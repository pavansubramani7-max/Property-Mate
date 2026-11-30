"""Multilingual text normalization and comparison helpers."""

from __future__ import annotations

import re
import unicodedata


def normalize_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def normalize_for_comparison(text: str) -> str:
    """Produce a normalized comparison string without modifying original text."""
    nfc = unicodedata.normalize("NFC", text or "")
    cleaned = re.sub(r"[^\w\s/\-.\u0900-\u097F\u0C80-\u0CFF]", " ", nfc)
    return normalize_whitespace(cleaned).lower()


def normalize_name_token(name: str) -> str:
    """Strip common honorifics only for fuzzy comparison (never displayed as replacement)."""
    cleaned = normalize_for_comparison(name)
    cleaned = re.sub(
        r"\b(sri|shri|smt|mr|mrs|ms|dr|late|s/o|d/o|w/o|c/o|ಶ್ರೀ|ಶ್ರೀಮತಿ|श्री|श्रीमती)\b\.?",
        "",
        cleaned,
        flags=re.IGNORECASE,
    )
    return normalize_whitespace(cleaned)
