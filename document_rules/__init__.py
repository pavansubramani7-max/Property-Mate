"""Registry mapping document categories to rule modules."""

from __future__ import annotations

from types import ModuleType
from typing import Dict

from document_rules import (
    affidavit,
    ec,
    gift_deed,
    khata,
    mother_deed,
    partition_deed,
    release_deed,
    rtc,
    sale_deed,
)

_RULES_MAP: Dict[str, ModuleType] = {
    "Sale Deed": sale_deed,
    "Mother Deed / Parent Deed": mother_deed,
    "Gift Deed": gift_deed,
    "Partition Deed": partition_deed,
    "Release Deed": release_deed,
    "Encumbrance Certificate (EC)": ec,
    "Form 15 EC": ec,
    "Form 16 EC": ec,
    "A-Khata Certificate": khata,
    "B-Khata Certificate": khata,
    "E-Khata Certificate": khata,
    "Khata Extract": khata,
    "Khata Transfer Records": khata,
    "RTC / Pahani": rtc,
    "Mutation Register Extract": rtc,
    "Affidavit": affidavit,
}


def get_rules_for_category(category: str) -> ModuleType:
    if category in _RULES_MAP:
        return _RULES_MAP[category]
    lower = category.lower()
    if "khata" in lower:
        return khata
    if "ec" in lower or "encumbrance" in lower:
        return ec
    if "rtc" in lower or "pahani" in lower or "survey" in lower or "mutation" in lower:
        return rtc
    if "deed" in lower or "agreement" in lower:
        return sale_deed
    return affidavit
