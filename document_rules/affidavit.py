"""Affidavit and supporting declaration extraction rules."""

MANDATORY_FIELDS = ["Property location"]
IMPORTANT_CLAUSE_KEYWORDS = [
    ("solemnly affirm", "Sworn declaration before an authorized notary or magistrate."),
    ("indemnify", "Deponent confirms accuracy of stated facts."),
]
RIGHTS_AND_OBLIGATIONS = [
    "An affidavit records a sworn statement and must be corroborated by primary title documents.",
]
