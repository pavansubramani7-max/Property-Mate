"""Partition Deed extraction rules."""

MANDATORY_FIELDS = ["Survey number", "Property extent", "Registration date"]
IMPORTANT_CLAUSE_KEYWORDS = [
    ("schedule a", "Allocates specific property shares to individual family/co-owner parties."),
    ("joint family", "Records division of jointly owned or ancestral property."),
]
RIGHTS_AND_OBLIGATIONS = [
    "Each co-owner receives exclusive rights over their allotted schedule share.",
]
