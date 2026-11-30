"""Within-document consistency checks (dates, measurements, and identifiers)."""

from __future__ import annotations

import re
import uuid
from typing import List

from database.models import ExtractedEntity, SpellingFinding, StatusIndicator


def _parse_sqft(extent_text: str) -> float | None:
    m = re.search(r"([0-9,]+\.?[0-9]*)\s*(sq\.?\s*ft\.?|square\s+feet)", extent_text, re.I)
    if not m:
        return None
    try:
        return float(m.group(1).replace(",", ""))
    except ValueError:
        return None


def check_internal_consistency(entities: List[ExtractedEntity]) -> List[SpellingFinding]:
    """Flag inconsistent property extent values within the same document."""
    findings: List[SpellingFinding] = []
    extents = [e for e in entities if e.entity_type == "Property extent"]
    parsed_vals = []
    for ext in extents:
        val = _parse_sqft(ext.corrected_value or ext.original_value)
        if val is not None:
            parsed_vals.append((ext, val))

    if len(parsed_vals) > 1:
        ref_ent, ref_val = parsed_vals[0]
        for other_ent, other_val in parsed_vals[1:]:
            if abs(other_val - ref_val) > 0.5:
                findings.append(
                    SpellingFinding(
                        finding_id=f"cons_{uuid.uuid4().hex[:8]}",
                        field_name="Property extent",
                        extracted_text=other_ent.original_value,
                        reference_text=ref_ent.original_value,
                        suggested_correction=None,
                        finding_type="extent_inconsistency",
                        severity=StatusIndicator.POTENTIAL_ERROR,
                        page_number=other_ent.page_number,
                        explanation=(
                            f"Property extent '{other_ent.original_value}' differs from "
                            f"'{ref_ent.original_value}' on page {ref_ent.page_number}."
                        ),
                        bbox=other_ent.bbox,
                    )
                )
    return findings
