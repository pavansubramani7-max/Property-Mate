"""Executive Property Summary Sheet builder aggregating owners, sellers, labeled dates, amounts, and schedule."""

from __future__ import annotations

import re
from typing import Any, Dict, List, Tuple

from database.models import DocumentAnalysisResult, SessionVerificationResult
from nlp.date_extractor import extract_dates


def _first_entity(docs: List[DocumentAnalysisResult], entity_type: str) -> str:
    for d in docs:
        for e in d.entities:
            if e.entity_type == entity_type:
                return (e.corrected_value or e.original_value).strip()
    return ""


def _all_entities(docs: List[DocumentAnalysisResult], entity_type: str) -> List[str]:
    vals: List[str] = []
    seen = set()
    for d in docs:
        for e in d.entities:
            if e.entity_type == entity_type:
                v = (e.corrected_value or e.original_value).strip()
                if v and v.lower() not in seen:
                    seen.add(v.lower())
                    vals.append(v)
    # Drop truncated prefix matches when a fuller name/value exists (e.g. "K. S." vs "K. S. Narayana Murthy")
    filtered = [
        v
        for v in vals
        if not any(other != v and other.lower().startswith(v.lower()) and len(other) > len(v) + 2 for other in vals)
    ]
    return filtered or vals


def _extract_labeled_dates(docs: List[DocumentAnalysisResult]) -> List[Tuple[str, str, int]]:
    """Classify each date inside document text by surrounding legal context."""
    rows: List[Tuple[str, str, int]] = []
    seen = set()

    for d in docs:
        for pg in d.pages:
            raw = pg.raw_text or ""
            for raw_date, _parsed in extract_dates(raw):
                idx = raw.find(raw_date)
                ctx = raw[max(0, idx - 85) : min(len(raw), idx + 65)].lower() if idx >= 0 else ""

                if "stamp" in ctx or "certificate" in ctx or "in-ka" in ctx or "ka" in ctx:
                    role = "Certificate / Stamp Date"
                elif "sale deed" in ctx or "registered" in ctx or "sub-registrar" in ctx or "ಕ್ರಯ ಪತ್ರ" in ctx:
                    role = "Sale Deed Registration Date"
                elif "khata" in ctx or "panchayat" in ctx or "municipal" in ctx or "ಖಾತಾ" in ctx:
                    role = "Khata Issue Date"
                elif "notary" in ctx or "sworn" in ctx or "verified" in ctx or "declaration" in ctx:
                    role = "Notary / Verification Date"
                elif "search period" in ctx or "encumbrance" in ctx:
                    role = "EC Search Period Date"
                else:
                    role = "Execution / Document Date"

                key = (role, raw_date)
                if key not in seen:
                    seen.add(key)
                    rows.append((role, raw_date, pg.page_number))

    if not rows:
        for d in docs:
            for e in d.entities:
                if e.entity_type in {"Registration date", "Document date"}:
                    v = e.corrected_value or e.original_value
                    key = (e.entity_type, v)
                    if key not in seen:
                        seen.add(key)
                        rows.append((e.entity_type, v, e.page_number))
    return rows


def _extract_pid_and_mr(docs: List[DocumentAnalysisResult]) -> List[str]:
    refs: List[str] = []
    seen = set()
    for d in docs:
        full_text = "\n".join(p.raw_text or "" for p in d.pages)
        for m in re.finditer(r"(?i)\b(?:PID\s*(?:No\.?|Number)?|MR/KT/[\d\-/]+|e-?Khata\s*(?:No\.?|ID)?)\s*[:\-]?\s*([A-Z0-9/\-]{5,35})", full_text):
            token = m.group(0).strip()
            if token.lower() not in seen:
                seen.add(token.lower())
                refs.append(token)
    for k in _all_entities(docs, "Khata number"):
        if k.lower() not in seen:
            seen.add(k.lower())
            refs.append(k)
    return refs


def _extract_consideration_fallback(docs: List[DocumentAnalysisResult]) -> str:
    val = _first_entity(docs, "Sale consideration")
    if val:
        return val
    for d in docs:
        full_text = "\n".join(p.raw_text or "" for p in d.pages)
        m = re.search(r"((?:Rs\.?|INR|₹|ರೂ\.?)\s*[0-9,]+(?:\.\d{1,2})?(?:/-)?)\s*(?:\([^)]*(?:Lakh|Crore|Rupees)[^)]*\))?", full_text, re.IGNORECASE)
        if m:
            # Skip nominal stamp paper fees like Rs. 100/- if larger consideration exists
            amt_digits = int(re.sub(r"[^\d]", "", m.group(1)) or "0")
            if amt_digits >= 10000:
                return m.group(1).strip()
    return "Not stated in document"


def _detect_encumbrance_status(docs: List[DocumentAnalysisResult]) -> str:
    combined = " ".join((p.raw_text or "").lower() for d in docs for p in d.pages)
    if any(
        ph in combined
        for ph in (
            "free from all encumbrances",
            "nil encumbrance",
            "no bank loans",
            "non-encumbrance",
            "no pending court litigation",
            "ಋಣಭಾರಗಳಿಂದ ಮುಕ್ತ",
        )
    ):
        return "Declared free from bank loans, mortgages, and encumbrances"
    if any(w in combined for w in ("mortgage", "hypothecation", "loan", "lien", "ಅಡಮಾನ")):
        return "References a loan, charge, or mortgage (lawyer review required)"
    return "Not explicitly stated in uploaded document"


def build_executive_property_summary(session_res: SessionVerificationResult) -> Dict[str, Any]:
    """Assemble a complete, human-ready Property Fact Sheet across uploaded documents."""
    docs = session_res.documents
    sellers = _all_entities(docs, "Seller")
    buyers = _all_entities(docs, "Buyer")
    prev_owners = _all_entities(docs, "Previous owner")
    witnesses = _all_entities(docs, "Witness")
    reg_refs = _all_entities(docs, "Registration number")
    pid_khata = _extract_pid_and_mr(docs)
    dates = _extract_labeled_dates(docs)

    village = _first_entity(docs, "Village")
    taluk = _first_entity(docs, "Taluk")
    district = _first_entity(docs, "District")
    location = _first_entity(docs, "Property location")
    loc_parts = [p for p in (village, taluk, district) if p]
    full_location = ", ".join(loc_parts) if loc_parts else (location or "Not stated")

    extent = _first_entity(docs, "Property extent") or "Not stated"
    amount = _extract_consideration_fallback(docs)
    sro = _first_entity(docs, "Sub-registrar office") or "Not stated"
    encumbrance = _detect_encumbrance_status(docs)

    boundaries: Dict[str, str] = {}
    for d in docs:
        for e in d.entities:
            if e.entity_type.startswith("Boundary ("):
                dir_name = e.entity_type[len("Boundary (") : -1]
                boundaries.setdefault(dir_name, e.corrected_value or e.original_value)

    surveys: List[str] = []
    seen_sy = set()
    for d in docs:
        for s in d.survey_numbers:
            if s.normalized_number not in seen_sy:
                seen_sy.add(s.normalized_number)
                surveys.append(s.normalized_number)

    owner_buyer_text = ", ".join(buyers) if buyers else "Not extracted"
    seller_prev_text = ", ".join(sellers or prev_owners) if (sellers or prev_owners) else "Not extracted"
    if sellers and prev_owners:
        seller_prev_text = f"Seller: {', '.join(sellers)} | Previous owner: {', '.join(prev_owners)}"

    primary_doc = docs[0]
    takeaways: List[str] = [
        f"Document identified as {primary_doc.selected_category} ({primary_doc.primary_language}).",
        f"Current owner / buyer: {owner_buyer_text}. Seller / previous owner: {seller_prev_text}.",
        f"Survey number(s): {', '.join(surveys) if surveys else 'None detected'}. Extent: {extent}. Amount: {amount}.",
        f"Encumbrance & dispute status: {encumbrance}.",
    ]
    total_findings = sum(len(d.findings) for d in docs)
    if total_findings > 0:
        takeaways.append(
            f"Attention required: {total_findings} review items flagged (verify supporting Sale Deed, EC, and Khata)."
        )

    return {
        "document_types": ", ".join(f"{d.selected_category} ({d.category_confidence:.0%})" for d in docs),
        "source_languages": ", ".join(dict.fromkeys(d.primary_language for d in docs)),
        "owners_buyers": owner_buyer_text,
        "sellers_previous_owners": seller_prev_text,
        "witnesses_officers": ", ".join(witnesses) if witnesses else "Not stated",
        "registration_refs": ", ".join(reg_refs) if reg_refs else "Not stated",
        "khata_pid": ", ".join(pid_khata) if pid_khata else "Not stated",
        "labeled_dates": dates,
        "survey_numbers": ", ".join(surveys) if surveys else "None detected",
        "property_extent": extent,
        "consideration_amount": amount,
        "sub_registrar_office": sro,
        "full_location": full_location,
        "boundaries": boundaries,
        "encumbrance_status": encumbrance,
        "takeaways": takeaways,
    }
