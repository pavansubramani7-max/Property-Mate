"""Khata document extraction rules (A-Khata, B-Khata, E-Khata, Extract, Transfer)."""

MANDATORY_FIELDS = ["Khata number", "Property location"]
IMPORTANT_CLAUSE_KEYWORDS = [
    ("a-khata", "Regular municipal tax assessment register entry."),
    ("b-khata", "Separate register for properties pending planning/conversion regularization."),
    ("e-khata", "Digitally issued municipal property tax assessment record."),
]
RIGHTS_AND_OBLIGATIONS = [
    "A Khata entry records municipal property tax assessment and is NOT a standalone title/ownership deed.",
]
