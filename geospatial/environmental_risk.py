"""Environmental & Spatial Document Text Scanner (Lake, Drain, Sewage, Flood & Govt Land Signals)."""

from __future__ import annotations

import re
from typing import Any, Dict, List

from database.models import DocumentAnalysisResult

_RULES = [
    (
        "lake_waterbody",
        "Lake / Wetland Mention",
        re.compile(
            r"\b(?:lake\s*bed|lakebed|rajakaluve|tank\s*bund|kere|lake\s+buffer|"
            r"wetland|water\s*body|waterbody|catchment|bellandur\s+lake|varthur\s+lake|ulsoor\s+lake|lakeview)\b",
            re.IGNORECASE,
        ),
        "Verify survey boundary against official Village Map and Waterbody Authority records; proximity alone is not illegal ownership.",
    ),
    (
        "stormwater_drain",
        "Stormwater / Rajakaluve Signal",
        re.compile(
            r"\b(?:storm\s*water\s+drain|stormwater\s+drain|primary\s+drain|secondary\s+drain|"
            r"rajakaluve|nala|nallah|drainage\s+channel|swd\s+corridor)\b",
            re.IGNORECASE,
        ),
        "Verify municipal SWD corridor setbacks with the urban local body and licensed surveyor.",
    ),
    (
        "sewage_wastewater",
        "Sewage / Wastewater Exposure Signal",
        re.compile(
            r"\b(?:sewage|sewerage|stp|sewage\s+treatment|effluent|wastewater|open\s+drain)\b",
            re.IGNORECASE,
        ),
        "Inspect municipal sanitation lines, STP odor/setback distances, and drainage approvals.",
    ),
    (
        "flood_exposure",
        "Flood / Low-Lying Zone Signal",
        re.compile(
            r"\b(?:flood\s*plain|floodplain|flood\s+prone|flood\s+hazard|waterlogging|low[-\s]?lying|inundation)\b",
            re.IGNORECASE,
        ),
        "Verify elevation contour and urban flood hazard exposure prior to purchase.",
    ),
    (
        "govt_land_indicator",
        "Government / Restricted Land Indicator",
        re.compile(
            r"\b(?:government\s+land|gomal|karab|kharab|khadam|inam\s+land|forest\s+land|"
            r"green\s*belt|land\s+acquisition|kiadb|bda\s+acquisition|ptcl\s+grant|b-khata|b\s+khata|"
            r"without\s+dc\s+conversion|conversion\s+pending|unconverted\s+agricultural)\b",
            re.IGNORECASE,
        ),
        "Requires authoritative verification via Bhoomi RTC, DC Conversion order, and Revenue Records before claiming restriction or clearance.",
    ),
]


def scan_environmental_and_location_signals(docs: List[DocumentAnalysisResult]) -> List[Dict[str, Any]]:
    """Extract document-level environmental, waterbody, drainage, flood, and restriction signals with exact sources."""
    hits: List[Dict[str, Any]] = []
    seen = set()
    for doc in docs:
        for pg in doc.pages:
            for line in (pg.raw_text or "").splitlines():
                clean = line.strip()
                if not clean:
                    continue
                for cat, title, pat, action in _RULES:
                    m = pat.search(clean)
                    if m:
                        tok = (cat, doc.filename, m.group(0).lower(), pg.page_number)
                        if tok in seen:
                            continue
                        seen.add(tok)
                        hits.append(
                            {
                                "signal_category": cat,
                                "title": f"{title}: '{m.group(0)}'",
                                "matched_term": m.group(0),
                                "snippet": clean[:220],
                                "source_document": doc.filename,
                                "page_number": pg.page_number,
                                "verification_status": "UNVERIFIED_DOCUMENT_MENTION",
                                "required_next_action": action,
                            }
                        )
    return hits
