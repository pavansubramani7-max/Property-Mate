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
    # Prefer active current Sale/Conveyance/Gift/Agreement deeds before historical Mother Deeds
    active_conv = [
        d for d in docs
        if any(k in (d.selected_category or "").lower() for k in ("sale", "conveyance", "gift", "agreement"))
        and "mother" not in (d.selected_category or "").lower()
    ]
    ordered_docs = active_conv + [d for d in docs if d not in active_conv]

    val = _first_entity(ordered_docs, "Sale consideration")
    if val:
        return val
    for d in ordered_docs:
        full_text = "\n".join(p.raw_text or "" for p in d.pages)
        for m in re.finditer(
            r"((?:Rs\.?|INR|₹|ರೂ\.?)\s*[0-9೦-೯०-९,]+(?:\.\d{1,2})?(?:/-)?)\s*(?:\([^)]*(?:Lakh|Crore|Rupees|ಲಕ್ಷ|ಕೋಟಿ)[^)]*\))?",
            full_text,
            re.IGNORECASE,
        ):
            raw_amt = m.group(1).strip()
            ascii_digits = raw_amt.translate(str.maketrans("೦೧೨೩೪೫೬೭೮೯०१२३४५६७८९", "01234567890123456789"))
            amt_digits = int(re.sub(r"[^\d]", "", ascii_digits) or "0")
            if amt_digits >= 10000:
                return raw_amt
    return "Not stated in document"


def _detect_encumbrance_status(docs: List[DocumentAnalysisResult]) -> str:
    # 1. Inspect every document's structured Sec. 58 Mortgage engine & non-negated text FIRST
    #    (Never let a seller boilerplate "free from all encumbrances" mask an active MODT/charge in another clause or EC)
    active_charge_found = False
    released_charge_found = False
    for d in docs:
        raw_full = "\n".join(p.raw_text or "" for p in d.pages)
        low = re.sub(r"\s+", " ", raw_full.lower())
        # Strip negated English and Indic non-encumbrance clauses before scanning active charge keywords
        low_clean = re.sub(
            r"(?:free\s+from\s+all|without\s+any|no\s+pending|nil)\s+(?:bank\s+loans?|loans?|mortgages?|modt|charges?|liens?|encumbrances?)(?:\s*,\s*(?:loans?|mortgages?|modt|charges?|liens?|encumbrances?))*",
            "",
            low,
        )
        low_clean = re.sub(r"ಯಾವುದೇ[^.]{0,240}?(?:ಇರುವುದಿಲ್ಲ|ಮುಕ್ತ|ರಹಿತ)", "", low_clean)
        low_clean = re.sub(r"ಋಣಭಾರ\s*(?:ಗಳಿಂದ\s*ಮುಕ್ತ|ರಹಿತ)", "", low_clean)

        ma = d.mortgage_analysis
        if ma and ma.is_mortgage_related:
            has_rel = any("release" in i.lower() or "reconveyance" in i.lower() for i in ma.instrument_types_detected)
            explicit_unreleased = any(
                k in low for k in ("unreleased", "active charge", "subsisting", "no release deed", "no registered reconveyance", "zero reconveyance", "no reconveyance", "not released", "mortgage remaining")
            )
            if has_rel and not explicit_unreleased:
                released_charge_found = True
            else:
                active_charge_found = True
        elif any(w in low_clean for w in ("active charge", "subsisting", "equitable mortgage", "modt", "hypothecation", "unreleased mortgage", "attachment order", "ಅಡಮಾನ ಪತ್ರ", "ಅಡಮಾನ ಬಾಕಿ")):
            active_charge_found = True
        elif re.search(r"\b(?:mortgage|mortgagee|mortgagor|bank\s+lien)\b", low_clean):
            active_charge_found = True

    if active_charge_found:
        return "Active loan, charge, or MODT mortgage detected — verify Release/Reconveyance Deed and updated EC"
    if released_charge_found:
        return "Prior mortgage/charge noted alongside Release/Reconveyance reference — confirm latest Nil EC"

    combined = re.sub(r"\s+", " ", " ".join((p.raw_text or "").lower() for d in docs for p in d.pages))
    if any(
        ph in combined
        for ph in (
            "free from all encumbrances",
            "nil encumbrance",
            "no bank loans",
            "non-encumbrance",
            "no pending court litigation",
            "ಋಣಭಾರಗಳಿಂದ ಮುಕ್ತ",
            "ಋಣಭಾರ ರಹಿತ",
            "ಸಾಲ, ಅಡಮಾನ",
        )
    ):
        return "Declared free from bank loans, mortgages, and encumbrances"
    return "Not explicitly stated in uploaded document"


def build_executive_property_summary(session_res: SessionVerificationResult) -> Dict[str, Any]:
    """Assemble a complete, human-ready Property Fact Sheet across uploaded documents."""
    docs = session_res.documents
    sellers = _all_entities(docs, "Seller")
    buyers = _all_entities(docs, "Buyer")
    prev_owners = _all_entities(docs, "Previous owner")

    # Separate active Sale/Conveyance parties from predecessor chain so an interim owner
    # (e.g. Mother Deed buyer who later acts as Sale Deed seller) is classified cleanly as Seller/Prior Owner.
    conveyance_docs = [
        d for d in docs
        if any(k in (d.selected_category or "").lower() for k in ("sale", "conveyance", "gift", "agreement"))
        and "mother" not in (d.selected_category or "").lower()
    ]
    conv_sellers = _all_entities(conveyance_docs, "Seller") if conveyance_docs else []
    conv_buyers = _all_entities(conveyance_docs, "Buyer") if conveyance_docs else []

    active_sellers = conv_sellers or sellers
    prior_seller_names = {s.lower() for s in (active_sellers + prev_owners)}
    active_buyers = conv_buyers or [b for b in buyers if b.lower() not in prior_seller_names] or buyers

    # Fallback: recover Buyer / Seller from mortgage parties or EC chronology if still empty
    if not active_sellers:
        for d in docs:
            ma = d.mortgage_analysis
            if ma and ma.mortgagor:
                active_sellers = [ma.mortgagor]
                break
        if not active_sellers and prev_owners:
            active_sellers = list(prev_owners)
    if not active_buyers:
        for d in docs:
            for e in d.entities:
                if e.entity_type in {"Owner", "Applicant", "Declarant"}:
                    val = (e.corrected_value or e.original_value or "").strip()
                    if val and val.lower() not in {x.lower() for x in active_sellers}:
                        active_buyers.append(val)

    # Deduplicate prior chain owners without repeating active sellers verbatim
    extra_prev = [p for p in (prev_owners + [s for s in sellers if s not in active_sellers]) if p.lower() not in {a.lower() for a in active_sellers}]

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
    boundary_surveys: List[str] = []
    for d in docs:
        for s in d.survey_numbers:
            ctx_l = (s.context_snippet or "").lower()
            is_bnd = any(
                b in ctx_l
                for b in (
                    "north:", "south:", "east:", "west:",
                    "(north)", "(south)", "(east)", "(west)",
                    "ಪೂರ್ವಕ್ಕೆ", "ಪಶ್ಚಿಮಕ್ಕೆ", "ಉತ್ತರಕ್ಕೆ", "ದಕ್ಷಿಣಕ್ಕೆ", "ಚಕ್ಕುಬಂದಿ",
                )
            )
            if is_bnd:
                if s.normalized_number not in boundary_surveys:
                    boundary_surveys.append(s.normalized_number)
                continue
            if s.normalized_number not in seen_sy:
                seen_sy.add(s.normalized_number)
                surveys.append(s.normalized_number)
    if not surveys:
        surveys = boundary_surveys

    owner_buyer_text = ", ".join(active_buyers) if active_buyers else "Not extracted"
    seller_prev_text = ", ".join(active_sellers) if active_sellers else "Not extracted"
    if active_sellers and extra_prev:
        seller_prev_text = f"Seller: {', '.join(active_sellers)} | Previous owner: {', '.join(extra_prev)}"
    elif not active_sellers and extra_prev:
        seller_prev_text = f"Previous owner: {', '.join(extra_prev)}"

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
        "current_buyer": ", ".join(active_buyers) if active_buyers else "Not stated in supplied records",
        "current_seller": ", ".join(active_sellers) if active_sellers else (", ".join(extra_prev) if extra_prev else "Not stated in supplied records"),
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
