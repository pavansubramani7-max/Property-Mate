"""Mother Deed / Parent Deed extraction rules."""

MANDATORY_FIELDS = ["Previous owner", "Survey number", "Registration number", "Registration date"]
IMPORTANT_CLAUSE_KEYWORDS = [
    ("chain of title", "Establishes historical ownership prior to subsequent transfers."),
    ("schedule", "Identifies the parent parcel survey number and extent."),
]
RIGHTS_AND_OBLIGATIONS = [
    "Serves as historical proof of how the seller acquired valid title.",
]
