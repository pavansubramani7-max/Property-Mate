"""Wrapper for spelling and OCR-vs-document error classification."""

from __future__ import annotations

from typing import List

from database.models import (
    ExtractedEntity,
    PageResult,
    SpellingFinding,
    SurveyNumberMatch,
)
from nlp.spelling_checker import detect_spelling_and_field_errors


def run_spelling_validation(
    pages: List[PageResult],
    entities: List[ExtractedEntity],
    survey_numbers: List[SurveyNumberMatch],
    low_conf_threshold: float = 70.0,
) -> List[SpellingFinding]:
    return detect_spelling_and_field_errors(
        pages=pages,
        entities=entities,
        survey_numbers=survey_numbers,
        low_conf_threshold=low_conf_threshold,
    )
