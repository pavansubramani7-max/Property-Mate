"""Automated Buyer Legal Requisition & Missing-Evidence Demand Notice Generator (6 Languages)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List

from nlp.translator import translate_text


def generate_seller_legal_requisition(
    dossier: Dict[str, Any],
    target_language: str = "English",
    *,
    use_neural: bool = False,
) -> str:
    """Draft an evidence-grounded Legal Requisition Notice from Buyer to Seller for all flagged defects & missing records."""
    ex = dossier.get("executive_summary") or {}
    buyer = ex.get("current_buyer") or ex.get("owners_buyers") or "Prospective Purchaser"
    seller = ex.get("current_seller") or ex.get("sellers_previous") or "Vendor / Current Owner"
    survey = ex.get("property_identity") or "As per Schedule"
    location = ex.get("full_location") or "Jurisdiction on Record"
    value = ex.get("consideration_amount") or "As agreed"
    inv_id = dossier.get("investigation_id", "CASE")
    date_str = datetime.now(timezone.utc).strftime("%d-%m-%Y")

    findings: List[Dict[str, Any]] = dossier.get("all_findings") or []
    missing: List[str] = dossier.get("missing_records") or []
    req_lines: List[str] = []

    for idx, miss in enumerate(missing, start=1):
        req_lines.append(f"{idx}. Produce certified original / updated copy of: {str(miss).strip()}.")
    offset = len(req_lines)
    for idx, f in enumerate(findings[:10], start=offset + 1):
        req_lines.append(
            f"{idx}. Rectify / clarify [{f.get('Document', 'Document')} p.{f.get('Page', '-')}] "
            f"{f.get('Field', 'Record')}: {f.get('Explanation', '')}"
        )

    if not req_lines:
        req_lines.append(
            "1. Produce original Mother Deeds, current Form 15/16 EC through closing date, latest Tax Paid Receipts, and original Seller Govt ID prior to registration."
        )

    notice_en = (
        f"PRE-PURCHASE LEGAL REQUISITION & DOCUMENTARY CLEARANCE NOTICE\n"
        f"Reference: {inv_id} | Date: {date_str}\n\n"
        f"To (Seller / Vendor): {seller}\n"
        f"From (Buyer / Purchaser): {buyer}\n"
        f"Subject Property: Survey / Parcel No. {survey}, {location}\n"
        f"Agreed Consideration: {value}\n\n"
        f"Dear {seller},\n"
        f"Pursuant to preliminary documentary scrutiny of the property records submitted for the above schedule property, "
        f"please provide and verify the following pending statutory records and clarifications prior to advance/token payment or Sale Deed execution:\n\n"
        + "\n".join(req_lines)
        + "\n\nKindly furnish certified copies along with originals for advocate verification and independent SRO / Revenue / eCourts clearance.\n"
        f"Issued without prejudice to all legal rights of the Buyer."
    )

    if target_language and target_language != "English":
        translated, _ = translate_text(
            notice_en,
            target_language,
            translate_numerals=False,
            use_neural_translation=use_neural,
            protect_identifiers=True,
        )
        return translated or notice_en
    return notice_en
