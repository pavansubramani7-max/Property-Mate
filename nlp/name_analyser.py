"""Name extraction and cross-occurrence fuzzy comparison.

Critical safeguard: Retain exact original names as written. Flag possible spelling
differences without ever auto-merging or overwriting original text.
"""

from __future__ import annotations

from typing import List, Tuple

from rapidfuzz import fuzz

from database.models import ExtractedEntity
from utils.text_utils import normalize_name_token


def compare_entity_names(
    entities: List[ExtractedEntity],
    similarity_low: int = 76,
    similarity_high: int = 99,
) -> List[Tuple[ExtractedEntity, ExtractedEntity, float]]:
    """Find pairs of party names with the same role that look slightly different."""
    party_roles = {"Seller", "Buyer", "Previous owner", "Witness", "Owner"}
    relevant = [e for e in entities if e.entity_type in party_roles and e.original_value.strip()]
    mismatches: List[Tuple[ExtractedEntity, ExtractedEntity, float]] = []

    for i in range(len(relevant)):
        for j in range(i + 1, len(relevant)):
            a, b = relevant[i], relevant[j]
            if a.entity_type != b.entity_type:
                continue
            norm_a = normalize_name_token(a.original_value)
            norm_b = normalize_name_token(b.original_value)
            if not norm_a or not norm_b or norm_a == norm_b:
                continue
            score = float(fuzz.token_sort_ratio(norm_a, norm_b))
            if similarity_low <= score <= similarity_high:
                mismatches.append((a, b, round(score, 1)))
    return mismatches
