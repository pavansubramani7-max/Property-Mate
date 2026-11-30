"""Confidence evaluation and human-review item aggregation."""

from __future__ import annotations

from typing import List

from database.models import (
    ExtractedEntity,
    SpellingFinding,
    StatusIndicator,
    SurveyNumberMatch,
)


def collect_review_items(
    entities: List[ExtractedEntity],
    survey_numbers: List[SurveyNumberMatch],
    findings: List[SpellingFinding],
    missing_fields: List[str],
    category_match: bool,
) -> List[str]:
    """Produce a clear checklist of items requiring human verification."""
    items: List[str] = []

    if not category_match:
        items.append("Uploaded document content may not match the selected document category.")

    for field in missing_fields:
        items.append(f"Mandatory field '{field}' was not detected automatically.")

    for sy in survey_numbers:
        if sy.status != StatusIndicator.EXTRACTED_CHECKED:
            items.append(
                f"Survey number '{sy.raw_text}' (page {sy.page_number}) has {sy.confidence:.0f}% confidence."
            )

    for ent in entities:
        if ent.confidence < 70.0:
            items.append(
                f"{ent.entity_type} '{ent.original_value}' (page {ent.page_number}) has low OCR confidence."
            )

    for finding in findings:
        if finding.resolution == "pending" and finding.finding_type in {
            "spelling_mismatch",
            "survey_discrepancy",
            "extent_inconsistency",
            "date_inconsistency",
        }:
            items.append(f"{finding.field_name} (page {finding.page_number}): {finding.explanation}")

    return list(dict.fromkeys(items))
