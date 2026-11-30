"""Within-document full-file consistency and defect detection (dates, measurements, legal, regulatory & environmental flags)."""

from __future__ import annotations

import re
import uuid
from typing import List, Optional, Tuple

from database.models import ExtractedEntity, PageResult, SpellingFinding, StatusIndicator
from nlp.date_extractor import parse_date_safe


def _parse_sqft(extent_text: str) -> float | None:
    m = re.search(r"([0-9,]+\.?[0-9]*)\s*(sq\.?\s*ft\.?|square\s+feet)", extent_text, re.I)
    if m:
        try:
            return float(m.group(1).replace(",", ""))
        except ValueError:
            return None
    m_sqm = re.search(r"([0-9,]+\.?[0-9]*)\s*(sq\.?\s*m\.?|square\s+met(?:er|re)s?)", extent_text, re.I)
    if m_sqm:
        try:
            return float(m_sqm.group(1).replace(",", "")) * 10.7639
        except ValueError:
            return None
    m_ac = re.search(r"([0-9,]+\.?[0-9]*)\s*acres?", extent_text, re.I)
    if m_ac:
        try:
            return float(m_ac.group(1).replace(",", "")) * 43560.0
        except ValueError:
            return None
    return None


def _parse_amount(val: str) -> float | None:
    m = re.search(r"([0-9][0-9,]{2,}(?:\.\d{1,2})?)", val or "")
    if not m:
        return None
    try:
        return float(m.group(1).replace(",", ""))
    except ValueError:
        return None


_FULL_FILE_RISK_SIGNALS: List[Tuple[str, str, re.Pattern[str], StatusIndicator, str]] = [
    (
        "Litigation / Court Notice",
        "litigation_notice",
        re.compile(
            r"(?i)\b(?:pending\s+(?:o\.?s\.?|civil\s+suit|suit|litigation)|o\.?s\.?\s*no\.?\s*\d+/\d+|"
            r"w\.?p\.?\s*no\.?\s*\d+/\d+|status\s+quo(?:\s+order)?|injunction\s+granted|"
            r"stay\s+order|lis\s+pendens|demolition\s+notice|encroachment\s+notice|attachment\s+order)\b"
        ),
        StatusIndicator.POTENTIAL_ERROR,
        "Active suit, court notice, or statutory restraint phrase detected inside document text; immediate advocate & eCourts verification required.",
    ),
    (
        "Khata / Conversion Risk",
        "regulatory_classification_flag",
        re.compile(r"(?i)\b(?:b[\-\s]?khata|b[\-\s]?register|unconverted\s+agricultural|without\s+dc\s+conversion|revenue\s+site\s+without\s+approval)\b"),
        StatusIndicator.POTENTIAL_ERROR,
        "Non-A-Khata / unconverted revenue-site indicator found; verify DC Conversion, betterment charges & layout sanction.",
    ),
    (
        "Encumbrance / Unreleased Mortgage",
        "encumbrance_flag",
        re.compile(r"(?i)\b(?:mortgage\s+created|memorandum\s+of\s+deposit\s+of\s+title\s+deeds|modt|mortgage\s+not\s+released|unreleased\s+mortgage|active\s+charge|charge\s+subsisting)\b"),
        StatusIndicator.POTENTIAL_ERROR,
        "Mortgage or MODT charge indicator found in document text; verify registered Release/Reconveyance Deed & CERSAI closure.",
    ),
    (
        "Environmental / Drain / Flood Risk",
        "environmental_flag",
        re.compile(r"(?i)\b(?:stormwater\s+drain|rajakaluve|unsurveyed\s+wetland|lake\s+buffer|nala\s+encroachment|sewage\s+treatment|stp\s+buffer|flood\s+zone|waterlogged)\b"),
        StatusIndicator.REVIEW_REQUIRED,
        "Environmental proximity or drainage/wetland reference found inside text; verify against Village Map, FMB & KTCDA buffer survey.",
    ),
    (
        "Incomplete / Blank Field Placeholder",
        "blank_placeholder",
        re.compile(r"(?i)(?:_{4,}|\[blank\]|\bto\s+be\s+filled\b|\btbd\b)"),
        StatusIndicator.REVIEW_REQUIRED,
        "Unfilled blank placeholder detected inside document text; confirm whether official execution or missing schedule details exist.",
    ),
]

_NEGATION_GUARD_RE = re.compile(
    r"(?i)(?:free\s+from\s+(?:all\s+)?(?:encumbrances?|litigations?|disputes?|charges?)|"
    r"no\s+pending\s+(?:suit|litigation|dispute|mortgage|encumbrance)|nil\s+encumbrance)"
)


def check_internal_consistency(
    entities: List[ExtractedEntity],
    pages: Optional[List[PageResult]] = None,
) -> List[SpellingFinding]:
    """Audit full document top-to-bottom for internal measurement, amount, date, party & risk inconsistencies."""
    findings: List[SpellingFinding] = []
    seen = set()

    # 1. Extent inconsistencies
    extents = [e for e in entities if e.entity_type == "Property extent"]
    parsed_vals = []
    for ext in extents:
        val = _parse_sqft(ext.corrected_value or ext.original_value)
        if val is not None:
            parsed_vals.append((ext, val))
    if len(parsed_vals) > 1:
        ref_ent, ref_val = parsed_vals[0]
        for other_ent, other_val in parsed_vals[1:]:
            if abs(other_val - ref_val) > max(1.0, 0.005 * ref_val):
                findings.append(
                    SpellingFinding(
                        finding_id=f"cons_{uuid.uuid4().hex[:8]}",
                        field_name="Property extent",
                        extracted_text=other_ent.original_value,
                        reference_text=ref_ent.original_value,
                        suggested_correction=None,
                        finding_type="extent_inconsistency",
                        severity=StatusIndicator.POTENTIAL_ERROR,
                        page_number=other_ent.page_number,
                        explanation=(
                            f"Property extent '{other_ent.original_value}' on p.{other_ent.page_number} differs from "
                            f"'{ref_ent.original_value}' on p.{ref_ent.page_number}."
                        ),
                        bbox=other_ent.bbox,
                    )
                )

    # 2. Consideration amount inconsistencies within the same file
    amts = [(e, _parse_amount(e.corrected_value or e.original_value)) for e in entities if e.entity_type == "Sale consideration"]
    valid_amts = [(e, a) for e, a in amts if a is not None and a > 1000]
    if len(valid_amts) > 1:
        ref_e, ref_a = valid_amts[0]
        for oe, oa in valid_amts[1:]:
            if abs(oa - ref_a) > 1.0:
                findings.append(
                    SpellingFinding(
                        finding_id=f"cons_{uuid.uuid4().hex[:8]}",
                        field_name="Sale consideration",
                        extracted_text=oe.original_value,
                        reference_text=ref_e.original_value,
                        suggested_correction=None,
                        finding_type="amount_inconsistency",
                        severity=StatusIndicator.POTENTIAL_ERROR,
                        page_number=oe.page_number,
                        explanation=(
                            f"Consideration '{oe.original_value}' (p.{oe.page_number}) does not match "
                            f"'{ref_e.original_value}' (p.{ref_e.page_number})."
                        ),
                        bbox=oe.bbox,
                    )
                )

    # 3. Registration Date earlier than Document Execution Date inside the same file
    doc_dates = [(e, parse_date_safe(e.corrected_value or e.original_value)) for e in entities if e.entity_type == "Document date"]
    reg_dates = [(e, parse_date_safe(e.corrected_value or e.original_value)) for e in entities if e.entity_type == "Registration date"]
    valid_dd = [(e, dt) for e, dt in doc_dates if dt is not None]
    valid_rd = [(e, dt) for e, dt in reg_dates if dt is not None]
    if valid_dd and valid_rd:
        de_ent, d_dt = valid_dd[0]
        re_ent, r_dt = valid_rd[0]
        if r_dt < d_dt:
            findings.append(
                SpellingFinding(
                    finding_id=f"cons_{uuid.uuid4().hex[:8]}",
                    field_name="Registration vs. Document Date",
                    extracted_text=f"Reg: {re_ent.original_value}",
                    reference_text=f"Exec: {de_ent.original_value}",
                    suggested_correction=None,
                    finding_type="date_inconsistency",
                    severity=StatusIndicator.POTENTIAL_ERROR,
                    page_number=re_ent.page_number,
                    explanation=(
                        f"Registration date '{re_ent.original_value}' precedes execution/document date "
                        f"'{de_ent.original_value}' — impossible chronology requiring Sub-Registrar verification."
                    ),
                    bbox=re_ent.bbox,
                )
            )

    # 4. Seller and Buyer identity overlap in same document
    sellers = {(e.corrected_value or e.original_value).strip().lower(): e for e in entities if e.entity_type == "Seller"}
    buyers = {(e.corrected_value or e.original_value).strip().lower(): e for e in entities if e.entity_type == "Buyer"}
    for nm, b_ent in buyers.items():
        if len(nm) > 3 and nm in sellers:
            findings.append(
                SpellingFinding(
                    finding_id=f"cons_{uuid.uuid4().hex[:8]}",
                    field_name="Seller / Buyer Conflict",
                    extracted_text=b_ent.original_value,
                    reference_text=sellers[nm].original_value,
                    suggested_correction=None,
                    finding_type="party_conflict",
                    severity=StatusIndicator.POTENTIAL_ERROR,
                    page_number=b_ent.page_number,
                    explanation=f"Same name '{b_ent.original_value}' appears as both Seller and Buyer inside this document.",
                    bbox=b_ent.bbox,
                )
            )

    # 5. Full-page scan top-to-bottom for embedded legal/regulatory/encumbrance/environmental defects
    if pages:
        combined_low = " ".join((p.raw_text or "").lower() for p in pages)
        has_release_evidence = any(
            k in combined_low for k in ("release deed", "reconveyance", "loan closed", "no due certificate", "satisfaction of charge")
        )
        for pg in pages:
            txt = pg.raw_text or ""
            for label, ftype, pat, sev, note in _FULL_FILE_RISK_SIGNALS:
                for m in pat.finditer(txt):
                    # Skip mortgage warning if explicit release/closure evidence exists in the file
                    if ftype == "encumbrance_flag" and has_release_evidence:
                        continue
                    ctx = txt[max(0, m.start() - 45) : min(len(txt), m.end() + 45)]
                    if _NEGATION_GUARD_RE.search(ctx):
                        continue
                    key = (ftype, m.group(0).lower(), pg.page_number)
                    if key in seen:
                        continue
                    seen.add(key)
                    tok_bbox = None
                    target_word = m.group(0).split()[0].lower().strip(".,;:")
                    for tok in pg.words:
                        if tok.text.lower().strip(".,;:") == target_word:
                            tok_bbox = tok.bbox
                            break
                    findings.append(
                        SpellingFinding(
                            finding_id=f"cons_{uuid.uuid4().hex[:8]}",
                            field_name=label,
                            extracted_text=m.group(0),
                            reference_text=None,
                            suggested_correction=None,
                            finding_type=ftype,
                            severity=sev,
                            page_number=pg.page_number,
                            explanation=f"{note} [Matched '{m.group(0)}' on page {pg.page_number}]",
                            bbox=tok_bbox,
                        )
                    )
                    break  # one clear representative hit per defect type per page

    return findings
