"""Encumbrance Certificate (EC / Form 15 / Form 16) extraction rules."""

MANDATORY_FIELDS = ["Survey number", "Property location"]
IMPORTANT_CLAUSE_KEYWORDS = [
    ("form 15", "Lists registered transactions, mortgages, or liens found in the search period."),
    ("form 16", "Indicates no registered encumbrances were found during the specified search period."),
    ("search period", "Defines the exact start and end dates covered by the EC search."),
]
RIGHTS_AND_OBLIGATIONS = [
    "Reflects only registered instruments recorded at the Sub-Registrar office for the searched period.",
    "Does not by itself prove clear title or cover unregistered claims.",
]
