"""Sale Deed document-specific extraction rules."""

MANDATORY_FIELDS = [
    "Seller",
    "Buyer",
    "Survey number",
    "Registration number",
    "Registration date",
    "Property extent",
    "Property location",
]

IMPORTANT_CLAUSE_KEYWORDS = [
    ("consideration", "Records the agreed sale price and receipt acknowledgement."),
    ("indemnity", "Seller undertakes to indemnify the buyer against prior title defects."),
    ("free from all encumbrances", "Seller declares the property is free from prior mortgages or charges."),
    ("possession", "States when physical/legal possession is handed over to the buyer."),
    ("schedule", "Describes the property survey number, extent, and four boundaries."),
]

RIGHTS_AND_OBLIGATIONS = [
    "Seller transfers absolute ownership rights and delivers possession as stated in the deed.",
    "Buyer assumes responsibility for future property taxes, Khata transfer, and municipal compliance.",
    "Both parties confirm execution before the Sub-Registrar with witnesses.",
]
