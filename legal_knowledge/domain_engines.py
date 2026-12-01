"""12 Specialised Indian Property Legal Intelligence Engines + Flagship Section 58 Mortgage Engine."""

from __future__ import annotations

import re
from typing import Dict, List, Tuple

from database.models import (
    DocumentAnalysisResult,
    DomainEngineFinding,
    ExtractedEntity,
    MortgageAnalysis,
    PageResult,
)

SECTION_58_SIGNATURES: List[Tuple[str, Tuple[str, ...]]] = [
    (
        "Simple Mortgage — Section 58(b) TPA, 1882",
        ("simple mortgage", "personal covenant to pay", "without delivering possession", "cause the mortgaged property to be sold"),
    ),
    (
        "Mortgage by Conditional Sale — Section 58(c) TPA, 1882",
        ("mortgage by conditional sale", "ostensibly sells", "sale shall become void", "sale shall become absolute"),
    ),
    (
        "Usufructuary Mortgage — Section 58(d) TPA, 1882",
        ("usufructuary mortgage", "delivers possession", "rents and profits", "appropriate the profits"),
    ),
    (
        "English Mortgage — Section 58(e) TPA, 1882",
        ("english mortgage", "binds himself to repay", "transfers the mortgaged property absolutely", "re-transfer upon payment"),
    ),
    (
        "Mortgage by Deposit of Title Deeds (MODT / Equitable Mortgage) — Section 58(f) TPA, 1882",
        (
            "deposit of title deeds",
            "memorandum of deposit of title deeds",
            "modt",
            "equitable mortgage",
            "memorandum evidencing deposit",
            "ಮೂಲ ದಾಖಲೆಗಳ ಠೇವಣಿ",
        ),
    ),
    (
        "Anomalous Mortgage — Section 58(g) TPA, 1882",
        ("anomalous mortgage", "combined mortgage conditions"),
    ),
]

MORTGAGE_INSTRUMENT_SIGNALS: List[Tuple[str, Tuple[str, ...], str]] = [
    ("Mortgage Deed / MODT", ("mortgage deed", "memorandum of deposit of title deeds", "modt", "ಅಡಮಾನ ಪತ್ರ", "बंधक विलेख"), "1. Mortgage Creation"),
    ("Loan / Sanction Document", ("loan agreement", "sanction letter", "home loan", "term loan", "credit facility"), "3. Loan & Terms"),
    ("Further Charge / Modification", ("further charge", "supplemental mortgage", "mortgage modification"), "4. Further Charge / Modification"),
    ("Notice / SARFAESI / Enforcement", ("sarfaesi", "section 13(2)", "section 13(4)", "auction notice", "demand notice", "default"), "5. Notices & Enforcement"),
    ("Repayment / No-Dues Letter", ("no dues certificate", "no-dues certificate", "loan closure letter", "full and final repayment"), "6. Repayment / Closure Evidence"),
    ("Release / Reconveyance Deed", ("release of mortgage", "reconveyance deed", "satisfaction of charge", "receipt of discharge", "ಅಡಮಾನ ಬಿಡುಗಡೆ"), "7. Release & Reconveyance"),
    ("CERSAI / Registry Update", ("cersai", "security interest", "central registry"), "8. Registry Updates"),
]


def _extract_after(pattern: str, text: str) -> str:
    m = re.search(pattern, text, re.IGNORECASE)
    return re.sub(r"\s+", " ", m.group(1)).strip(" .,:;") if m else ""


def analyze_mortgage_instrument(pages: List[PageResult], category: str = "") -> MortgageAnalysis:
    """Section 58 Transfer of Property Act clause-first mortgage analysis and lifecycle tracker."""
    full_text = "\n".join(p.raw_text or "" for p in pages)
    low = re.sub(r"\s+", " ", full_text.lower())
    # Strip negated encumbrance phrases ("free from all mortgages", Kannada "ಯಾವುದೇ ... ಅಡಮಾನ ... ಇರುವುದಿಲ್ಲ", "no/zero release or reconveyance")
    low_eff = re.sub(
        r"(?:free\s+from\s+all|nil|no\s+pending|without\s+any)\s+(?:bank\s+loans?|loans?|mortgages?|modt|charges?|liens?|encumbrances?)(?:\s*,\s*(?:loans?|mortgages?|modt|charges?|liens?|encumbrances?))*",
        "",
        low,
    )
    low_eff = re.sub(r"ಯಾವುದೇ[^.]{0,240}?(?:ಇರುವುದಿಲ್ಲ|ಮುಕ್ತ|ರಹಿತ)", "", low_eff)
    low_eff = re.sub(r"ಋಣಭಾರ\s*(?:ಗಳಿಂದ\s*ಮುಕ್ತ|ರಹಿತ)", "", low_eff)
    low_eff = re.sub(
        r"\b(?:no|zero|nil|without(?:\s+any)?|not\s+(?:filed|executed|registered|discharged)|missing)\b[^.;]{0,95}\b(?:release(?:\s+of\s+mortgage|\s+deed)?|reconveyance(?:\s+deed)?|satisfaction\s+of\s+charge|discharge)\b",
        "unreleased_flag",
        low_eff,
    )

    detected_sec58 = [
        mtype for mtype, kws in SECTION_58_SIGNATURES if any(kw in low_eff for kw in kws)
    ]
    detected_insts: List[str] = []
    stages: List[str] = []
    for inst_name, kws, stage_name in MORTGAGE_INSTRUMENT_SIGNALS:
        if any(kw in low_eff for kw in kws):
            detected_insts.append(inst_name)
            stages.append(stage_name)

    has_mortgage_context = bool(
        detected_sec58
        or detected_insts
        or any(
            kw in low_eff
            for kw in (
                "mortgagor",
                "mortgagee",
                "hypothecation",
                "secured property",
                "equitable mortgage",
                "ಅಡಮಾನ",
                "गिरवी",
            )
        )
        or "mortgage" in category.lower()
    )

    if not has_mortgage_context:
        if any(k in low for k in ("free from all encumbrances", "no bank loans", "ಋಣಭಾರಗಳಿಂದ ಮುಕ್ತ", "ಋಣಭಾರ ರಹಿತ")):
            return MortgageAnalysis(
                is_mortgage_related=False,
                closure_or_release_evidence="Document contains non-encumbrance declaration (not an active mortgage instrument).",
                status_note="Non-encumbrance clause present in supplied document; confirm independently via up-to-date Form 15/16 EC.",
                confidence=0.82,
            )
        return MortgageAnalysis(is_mortgage_related=False, confidence=0.0)

    if not detected_sec58:
        detected_sec58 = ["Unclassified Mortgage Instrument (clauses require advocate review under Sec. 58 TPA)"]

    mortgagor = _extract_after(r"(?:mortgagor|borrower)[ \t]*[:\-][ \t]*([^\n,;]{2,70})", full_text)
    mortgagee = _extract_after(r"(?:mortgagee|lender|bank|creditor)[ \t]*[:\-][ \t]*([^\n,;]{2,80})", full_text)
    guarantor = _extract_after(r"guarantor[ \t]*[:\-][ \t]*([^\n,;]{2,70})", full_text)
    principal = _extract_after(
        r"(?:principal\s+(?:amount|sum)(?:\s+secured)?|loan\s+amount|sum\s+secured|credit\s+limit)[ \t]*(?:of|:|\-)?[ \t]*"
        r"((?:Rs\.?|INR|₹|ರೂ\.?)\s*[0-9,]+(?:\.\d{1,2})?(?:/-)?)",
        full_text,
    )
    interest = _extract_after(r"interest(?:\s+rate)?[ \t]*(?:at|of|:)?[ \t]*([0-9]+(?:\.[0-9]+)?%\s*[^\n,;]{0,40})", full_text)
    redemption = _extract_after(r"(redemption[^\n.]{5,110})", full_text)
    enforcement = _extract_after(r"((?:sarfaesi|default|enforcement)[^\n.]{5,110})", full_text)

    if mortgagor or mortgagee:
        stages.append("2. Secured Parties & Property")

    has_release = any("Release" in i or "Reconveyance" in i for i in detected_insts)
    has_closure = any("No-Dues" in i or "Closure" in i for i in detected_insts)
    if has_release and has_closure:
        closure_text = "Both loan closure letter and registered release/reconveyance reference found."
    elif has_release:
        closure_text = "Release / reconveyance reference found (verify registration receipt & updated EC)."
    elif has_closure:
        closure_text = "No-Dues / closure letter referenced — requires registered Release/Reconveyance Deed and updated EC."
    else:
        stages.append("9. Unresolved Uncertainty")
        closure_text = "No registered release or reconveyance deed uploaded in current session."

    return MortgageAnalysis(
        is_mortgage_related=True,
        mortgage_types_detected=detected_sec58,
        instrument_types_detected=detected_insts or ["Mortgage Reference"],
        mortgagor=mortgagor or "Not explicitly labelled",
        mortgagee=mortgagee or "Not explicitly labelled",
        borrower=mortgagor or "Not explicitly labelled",
        guarantor=guarantor or "Not stated",
        original_principal_secured=principal or "Not extracted (distinguished from current balance)",
        interest_terms=interest or "Not specified",
        repayment_and_redemption=redemption or "Not specified",
        default_and_enforcement=enforcement or "None cited in supplied text",
        lifecycle_stages_present=sorted(set(stages)),
        closure_or_release_evidence=closure_text,
        confidence=0.88 if (detected_sec58 and (mortgagor or principal)) else 0.72,
    )


_ENGINE_SPECS: List[Tuple[str, Tuple[str, ...], str, List[str]]] = [
    (
        "Ownership Intelligence",
        ("owner", "title", "sale deed", "mother deed", "khatedar", "ಮಾಲೀಕತ್ವ", "स्वामित्व"),
        "Identifies stated current owners, transferors, and claimed title-origin instruments.",
        ["Transfer of Property Act, 1882 — Sec. 7 & 8"],
    ),
    (
        "Encumbrance Intelligence",
        ("encumbrance", "form 15", "form 16", "charge", "lien", "ಋಣಭಾರ", "வில்லங்கம்", "भार प्रमाण"),
        "Reviews Form 15/16 registered encumbrances, non-encumbrance statements, and search gaps.",
        ["Registration Act, 1908 — Sec. 57"],
    ),
    (
        "Sale & Purchase Intelligence",
        ("sale deed", "deed of absolute sale", "agreement of sale", "consideration", "vendor", "vendee", "ಕ್ರಯ ಪತ್ರ", "विक्रय विलेख"),
        "Evaluates conveyance terms, consideration acknowledgement, indemnity, and execution formalities.",
        ["Transfer of Property Act, 1882 — Sec. 54 & 55", "Registration Act, 1908 — Sec. 17"],
    ),
    (
        "Gift & Settlement Intelligence",
        ("gift deed", "donor", "donee", "settlement", "natural love and affection", "ದಾನ ಪತ್ರ", "दान पत्र"),
        "Checks acceptance by donee, absence of monetary consideration, and revocation clauses.",
        ["Transfer of Property Act, 1882 — Sec. 122–126"],
    ),
    (
        "Partition Intelligence",
        ("partition deed", "coparcener", "ancestral", "allotted share", "schedule a", "ವಿಭಾಗ ಪತ್ರ", "बंटवारा"),
        "Extracts divided family shares, Schedule A/B allotments, and joint-owner signatures.",
        ["Hindu Succession Act / Transfer of Property Act partition rules"],
    ),
    (
        "Lease & Tenancy Intelligence",
        ("lease", "rental agreement", "tenancy", "lessor", "lessee", "monthly rent", "security deposit", "ಬಾಡಿಗೆ ಕರಾರು", "किराया अनुबंध"),
        "Inspects tenure duration (Sec. 107 registration threshold >= 1 year), rent, deposit, and termination notice.",
        ["Transfer of Property Act, 1882 — Sec. 105–107"],
    ),
    (
        "Easement Intelligence",
        ("easement", "right of way", "common passage", "ingress", "egress", "access road", "rajakaluve", "ದಾರಿ ಹಕ್ಕು"),
        "Screens shared passage rights, access roads, utility corridors, and buffer-zone proximity.",
        ["Indian Easements Act, 1882"],
    ),
    (
        "Litigation & Court-Order Intelligence",
        ("court", "suit", "injunction", "attachment", "stay order", "litigation", "writ", "decree", "ನ್ಯಾಯಾಲಯ", "न्यायालय"),
        "Flags cited suits, injunctions, attachments, or non-litigation declarations for legal check.",
        ["Code of Civil Procedure / Sec. 52 TPA (Lis Pendens)"],
    ),
    (
        "Revenue Record Intelligence",
        ("rtc", "pahani", "mutation", "khatauni", "jamabandi", "adangal", "conversion order", "section 95", "ಪಹಣಿ", "ಭೂ ಪರಿವರ್ತನೆ"),
        "Tracks agricultural-vs-converted revenue status, cultivation entries, and mutation register links.",
        ["Karnataka Land Revenue Act, 1964 — Sec. 95 & 128"],
    ),
    (
        "Development Agreement Intelligence",
        ("joint development agreement", "jda", "developer", "landowner", "sharing ratio", "rera", "sanction plan"),
        "Identifies landowner-builder sharing ratios, RERA registration references, and sanctioned plans.",
        ["RERA Act, 2016 — Sec. 3 & 14"],
    ),
    (
        "Power of Attorney Intelligence",
        ("power of attorney", "gpa", "principal", "attorney holder", "ಮುಖತ್ಯಾರನಾಮೆ", "मुख्तारनामा"),
        "Checks authority scope (execution/registration/sale powers), revocability, and principal survival risk.",
        ["Powers of Attorney Act, 1882"],
    ),
]


def run_all_domain_engines(
    doc: DocumentAnalysisResult,
) -> Tuple[MortgageAnalysis, List[DomainEngineFinding]]:
    """Execute all 12 Specialised Legal Intelligence Engines on a single document cleanly."""
    full_text = "\n".join(p.raw_text or "" for p in doc.pages)
    low = full_text.lower()

    mortgage_res = analyze_mortgage_instrument(doc.pages, doc.selected_category)
    engine_results: List[DomainEngineFinding] = []

    # Engine 2: Flagship Mortgage Engine summary
    engine_results.append(
        DomainEngineFinding(
            engine_name="Mortgage Intelligence",
            applicable=mortgage_res.is_mortgage_related or "encumbrance" in low,
            summary=(
                f"Sec. 58 classes: {', '.join(mortgage_res.mortgage_types_detected)}; Closure: {mortgage_res.closure_or_release_evidence}"
                if mortgage_res.is_mortgage_related
                else mortgage_res.closure_or_release_evidence
            ),
            extracted_signals=mortgage_res.lifecycle_stages_present or mortgage_res.instrument_types_detected,
            statutory_references=["Transfer of Property Act, 1882 — Sec. 58"],
            validation_notes=[mortgage_res.status_note] if mortgage_res.is_mortgage_related else [],
            confidence=mortgage_res.confidence or 0.75,
        )
    )

    for eng_name, kws, summary_txt, stat_refs in _ENGINE_SPECS:
        matched = [kw for kw in kws if kw in low]
        applicable = bool(matched) or (eng_name.split()[0].lower() in doc.selected_category.lower())
        engine_results.append(
            DomainEngineFinding(
                engine_name=eng_name,
                applicable=applicable,
                summary=summary_txt,
                extracted_signals=matched[:6],
                statutory_references=stat_refs,
                validation_notes=[
                    "Requires original-record verification by an advocate."
                ]
                if applicable
                else [],
                confidence=round(min(0.95, 0.55 + 0.1 * len(matched)), 2) if applicable else 0.0,
            )
        )

    return mortgage_res, engine_results
