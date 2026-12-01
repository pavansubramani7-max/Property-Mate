"""Mandatory field presence validation per document category."""

from __future__ import annotations

import uuid
from typing import List, Tuple

from database.models import (
    ExtractedEntity,
    SpellingFinding,
    StatusIndicator,
    SurveyNumberMatch,
)
from document_rules import get_rules_for_category


def validate_mandatory_fields(
    category: str,
    entities: List[ExtractedEntity],
    survey_numbers: List[SurveyNumberMatch],
) -> Tuple[List[str], List[SpellingFinding]]:
    """Check mandatory fields expected for the selected document category."""
    rules = get_rules_for_category(category)
    mandatory = list(getattr(rules, "MANDATORY_FIELDS", []))
    found_types = {e.entity_type for e in entities}
    if survey_numbers:
        found_types.add("Survey number")
    if any(loc in found_types for loc in ("Village", "Taluk", "District")):
        found_types.add("Property location")

    missing: List[str] = []
    findings: List[SpellingFinding] = []
    for field_name in mandatory:
        if field_name not in found_types:
            missing.append(field_name)
            findings.append(
                SpellingFinding(
                    finding_id=f"miss_{uuid.uuid4().hex[:8]}",
                    field_name=field_name,
                    extracted_text="(Not detected)",
                    reference_text=None,
                    suggested_correction=None,
                    finding_type="missing_field",
                    severity=StatusIndicator.REVIEW_REQUIRED,
                    page_number=1,
                    explanation=(
                        f"Expected '{field_name}' for {category} was not automatically detected. "
                        "Verify whether it appears under a different label or in a low-contrast scan."
                    ),
                )
            )
    return missing, findings
