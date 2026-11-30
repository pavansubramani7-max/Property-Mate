"""Gift Deed extraction rules."""

MANDATORY_FIELDS = ["Seller", "Buyer", "Survey number", "Registration date"]
IMPORTANT_CLAUSE_KEYWORDS = [
    ("love and affection", "Explains voluntary transfer without monetary consideration."),
    ("acceptance", "Confirms the donee accepted the gift during the donor's lifetime."),
    ("irrevocable", "Clarifies whether the gift is unconditional and irrevocable."),
]
RIGHTS_AND_OBLIGATIONS = [
    "Donor transfers ownership voluntarily without payment.",
    "Donee must accept the gift and complete mutation/Khata updates.",
]
