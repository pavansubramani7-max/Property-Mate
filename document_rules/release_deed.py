"""Release Deed extraction rules."""

MANDATORY_FIELDS = ["Survey number", "Registration date"]
IMPORTANT_CLAUSE_KEYWORDS = [
    ("relinquish", "Records formal giving up of a co-owner's or heir's claim/share."),
    ("consideration", "States whether release is with or without monetary consideration."),
]
RIGHTS_AND_OBLIGATIONS = [
    "Releasor waives future claims over the released property share.",
]
