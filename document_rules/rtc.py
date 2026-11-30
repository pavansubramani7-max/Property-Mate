"""RTC / Pahani land revenue extraction rules."""

MANDATORY_FIELDS = ["Survey number", "Property extent"]
IMPORTANT_CLAUSE_KEYWORDS = [
    ("pahani", "Revenue record showing cultivator, owner/khatedar, extent, and crop details."),
    ("mutation", "References revenue mutation number (MR No.) for ownership changes."),
]
RIGHTS_AND_OBLIGATIONS = [
    "Revenue record (RTC/Pahani) should match survey number, subdivision, and extent in title deeds.",
]
