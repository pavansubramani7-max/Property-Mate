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


_ABBREV_END_RE = re.compile(
    r"(?i)\b(?:no|nos|sy|sq|ft|dt|st|mr|mrs|ms|dr|rs|sec|art|sub-reg|reg|o\.s|w\.p|r\.a|c\.a|s\.l\.p|e\.g|i\.e|vs|etc)\.$"
)


def extract_clean_sentence(text: str, start: int, end: int, max_len: int = 320) -> str:
    """Expand a match span to intact grammatical sentence/clause boundaries without cutting words."""
    if not text:
        return ""
    n = len(text)
    s = max(0, min(start, n))
    e = max(s, min(end, n))

    # Walk backward to sentence boundary (.?!;\n or Indic danda) skipping abbreviations
    left = s
    while left > 0 and (s - left) < 220:
        ch = text[left - 1]
        if ch in "\n;?!।":
            break
        if ch == ".":
            prefix = text[max(0, left - 12) : left].strip()
            if not _ABBREV_END_RE.search(prefix) and (left >= n or text[left].isspace()):
                break
        left -= 1

    # Walk forward to sentence boundary (.?!;\n or Indic danda) skipping abbreviations
    right = e
    while right < n and (right - left) < max_len:
        ch = text[right]
        if ch in "\n?!।":
            right += 1
            break
        if ch == ";":
            right += 1
            break
        if ch == ".":
            prefix = text[max(left, right - 12) : right + 1].strip()
            if not _ABBREV_END_RE.search(prefix) and (right + 1 >= n or text[right + 1].isspace()):
                right += 1
                break
        right += 1

    snippet = re.sub(r"\s+", " ", text[left:right]).strip(" \t\r\n-–:")
    if len(snippet) > max_len:
        cut = snippet[: max_len - 1].rsplit(" ", 1)[0]
        snippet = f"{cut}..." if cut else snippet[:max_len]
    return snippet


_COMPOSITE_HEADING_SPECS = (
    ("mother deed", re.compile(r"(?im)^(?:registered\s+)?mother\s+deed\b")),
    ("encumbrance certificate", re.compile(r"(?im)^(?:form\s+15\s+encumbrance|government\s+of\s+karnataka\s*[-–]\s*form\s+15\s+encumbrance)")),
    ("khata", re.compile(r"(?im)^(?:bbmp\s+|municipal\s+)?[ae]-?khata\s+(?:certificate|extract)\b")),
    ("tax receipt", re.compile(r"(?im)^(?:municipal\s+)?property\s+tax\s+paid\s+receipt\b")),
    ("conversion order", re.compile(r"(?im)^(?:office\s+of\s+the\s+deputy\s+commissioner\s*[-–]\s*land\s+conversion|dc\s+land\s+conversion\s+order)\b")),
)


def detect_present_categories(documents: list) -> set[str]:
    """Collect document categories plus any formally headed sub-instruments inside a composite PDF."""
    cats = {d.selected_category.lower() for d in documents}
    for d in documents:
        if getattr(d, "page_count", 1) < 2 and len(getattr(d, "pages", [])) < 2:
            continue
        for pg in getattr(d, "pages", []):
            txt = pg.raw_text or ""
            for label, pat in _COMPOSITE_HEADING_SPECS:
                if pat.search(txt):
                    cats.add(label)
    return cats
