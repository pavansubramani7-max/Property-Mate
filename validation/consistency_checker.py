"""Within-document full-file consistency and defect detection (dates, measurements, legal, regulatory & environmental flags)."""

from __future__ import annotations

import re
import uuid
from typing import List, Optional, Tuple

from database.models import ExtractedEntity, PageResult, SpellingFinding, StatusIndicator
from nlp.date_extractor import parse_date_safe
from utils.text_utils import extract_clean_sentence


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
        "Incomplete / Blank Field Placeholder",
        "blank_placeholder",
        re.compile(r"(?i)(?:_{4,}|\[blank\]|\bto\s+be\s+filled\b|\btbd\b)"),
        StatusIndicator.REVIEW_REQUIRED,
        "Unfilled blank placeholder detected inside document text; confirm whether official execution or missing schedule details exist.",
    ),
]

_NEGATION_GUARD_RE = re.compile(
    r"(?i)(?:free\s+from\s+(?:all\s+)?(?:encumbrances?|litigations?|disputes?|charges?|mortgages?|modt|liens?)|"
    r"no\s+pending\s+(?:suit|litigation|dispute|mortgage|encumbrance)|nil\s+encumbrance|"
    r"(?:without|no|free\s+from)\s+(?:any\s+)?b[\-\s]?khata|(?:no|nil|zero)\s+(?:mortgage|modt|charge|litigation|arrears))"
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

    # 3. Registration Date vs Document Execution Date checks (Sec. 23 Registration Act)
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
        elif (r_dt - d_dt).days > 125 and (r_dt - d_dt).days <= 3650:
            findings.append(
                SpellingFinding(
                    finding_id=f"cons_{uuid.uuid4().hex[:8]}",
                    field_name="Late Registration Window",
                    extracted_text=f"Reg: {re_ent.original_value}",
                    reference_text=f"Exec: {de_ent.original_value}",
                    suggested_correction=None,
                    finding_type="date_inconsistency",
                    severity=StatusIndicator.REVIEW_REQUIRED,
                    page_number=re_ent.page_number,
                    explanation=(
                        f"Registration occurred {(r_dt - d_dt).days} days after execution (>4-month statutory limit under Sec. 23 Registration Act); verify condonation endorsement."
                    ),
                    bbox=re_ent.bbox,
                )
            )

    # 3b. Partial or duplicate four-side boundaries inside same document
    bnd_ents = [e for e in entities if e.entity_type.startswith("Boundary (")]
    if 1 <= len({e.entity_type for e in bnd_ents}) < 4:
        missing_dirs = [
            d for d in ("North", "South", "East", "West")
            if f"Boundary ({d})" not in {e.entity_type for e in bnd_ents}
        ]
        findings.append(
            SpellingFinding(
                finding_id=f"cons_{uuid.uuid4().hex[:8]}",
                field_name="Incomplete Schedule Boundaries",
                extracted_text=bnd_ents[0].original_value,
                reference_text=f"Missing: {', '.join(missing_dirs)}",
                suggested_correction=None,
                finding_type="boundary_mismatch",
                severity=StatusIndicator.REVIEW_REQUIRED,
                page_number=bnd_ents[0].page_number,
                explanation=f"Property schedule extracted {4 - len(missing_dirs)} of 4 directions; missing direction(s): {', '.join(missing_dirs)}. Verify full four-side chakbandi schedule.",
                bbox=bnd_ents[0].bbox,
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
                    sentence = extract_clean_sentence(txt, m.start(), m.end(), max_len=280)
                    sent_key = (ftype, sentence.lower(), pg.page_number)
                    if sent_key in seen:
                        continue
                    seen.add(sent_key)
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
                            explanation=f"{note} Sentence: \"{sentence}\"",
                            bbox=tok_bbox,
                        )
                    )

        # 6. Contradictory internal declarations (Nil Encumbrance vs Active Charge, A-Khata vs B-Khata)
        nil_match = re.search(r"(?i)(?:free\s+from\s+all\s+encumbrances|nil\s+encumbrance)", combined_low)
        charge_match = re.search(r"(?i)(?:mortgage\s+created|modt|active\s+charge|charge\s+subsisting|unreleased\s+mortgage)", combined_low)
        if nil_match and charge_match and not has_release_evidence:
            charge_ctx = combined_low[max(0, charge_match.start() - 55) : min(len(combined_low), charge_match.end() + 40)]
            if not _NEGATION_GUARD_RE.search(charge_ctx):
                nil_pg = next((p.page_number for p in pages if nil_match.group(0).lower() in (p.raw_text or "").lower()), 1)
                pg_txt_nil = next((p.raw_text or "" for p in pages if p.page_number == nil_pg), "")
                real_nil = re.search(re.escape(nil_match.group(0)), pg_txt_nil, re.I)
                exact_nil = real_nil.group(0) if real_nil else nil_match.group(0)
                findings.append(
                    SpellingFinding(
                        finding_id=f"cons_{uuid.uuid4().hex[:8]}",
                        field_name="Contradictory Encumbrance Declaration",
                        extracted_text=exact_nil,
                        reference_text=charge_match.group(0),
                        suggested_correction=None,
                        finding_type="encumbrance_flag",
                        severity=StatusIndicator.POTENTIAL_ERROR,
                        page_number=nil_pg,
                        explanation=f"Document states '{exact_nil}' on p.{nil_pg} while also referencing '{charge_match.group(0)}' without discharge evidence.",
                    )
                )
        akhata_m = re.search(r"(?i)a[\-\s]?khata", combined_low)
        bkhata_m = re.search(r"(?i)(?:b[\-\s]?khata|b[\-\s]?register)", combined_low)
        if akhata_m and bkhata_m:
            b_ctx = combined_low[max(0, bkhata_m.start() - 35) : min(len(combined_low), bkhata_m.end() + 25)]
            if not _NEGATION_GUARD_RE.search(b_ctx):
                bk_pg = next((p.page_number for p in pages if bkhata_m.group(0).lower() in (p.raw_text or "").lower()), 1)
                pg_txt_bk = next((p.raw_text or "" for p in pages if p.page_number == bk_pg), "")
                real_bk = re.search(re.escape(bkhata_m.group(0)), pg_txt_bk, re.I)
                exact_bk = real_bk.group(0) if real_bk else bkhata_m.group(0)
                findings.append(
                    SpellingFinding(
                        finding_id=f"cons_{uuid.uuid4().hex[:8]}",
                        field_name="Contradictory Khata Classification",
                        extracted_text=exact_bk,
                        reference_text=akhata_m.group(0),
                        suggested_correction=None,
                        finding_type="regulatory_classification_flag",
                        severity=StatusIndicator.POTENTIAL_ERROR,
                        page_number=bk_pg,
                        explanation=f"Document contains conflicting '{akhata_m.group(0)}' and '{exact_bk}' references; verify official BBMP / e-Swathu Khata status.",
                    )
                )

    return findings
