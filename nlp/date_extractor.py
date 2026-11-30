"""Date extraction and timeline consistency helpers."""

from __future__ import annotations

import re
from datetime import datetime
from typing import List, Optional, Tuple

from nlp.multilingual_processor import normalize_digits

_D = r"[0-9೦-೯०-९௦-௯౦-౯൦-൯]"
DATE_PATTERN = re.compile(
    rf"\b({_D}{{1,2}}([-/.]){_D}{{1,2}}\2{_D}{{2,4}}|"
    rf"{_D}{{4}}([-/]){_D}{{1,2}}\3{_D}{{1,2}}|"
    r"\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?\s+\d{4})\b",
    re.IGNORECASE,
)


def parse_date_safe(raw: str) -> Optional[datetime]:
    cleaned = normalize_digits(re.sub(r"\s+", " ", raw.strip())).replace(".", "-")
    formats = [
        "%d-%m-%Y",
        "%d/%m/%Y",
        "%Y-%m-%d",
        "%Y/%m/%d",
        "%d-%m-%y",
        "%d/%m/%y",
        "%d %b %Y",
        "%d %B %Y",
    ]
    for fmt in formats:
        try:
            return datetime.strptime(cleaned, fmt)
        except ValueError:
            continue
    return None


def extract_dates(text: str) -> List[Tuple[str, Optional[datetime]]]:
    results: List[Tuple[str, Optional[datetime]]] = []
    seen = set()
    for m in DATE_PATTERN.finditer(text or ""):
        raw = m.group(1)
        if raw in seen:
            continue
        seen.add(raw)
        results.append((raw, parse_date_safe(raw)))
    return results
