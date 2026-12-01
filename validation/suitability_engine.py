"""Configurable 100-Point Property Suitability Engine & Independent Critical Risk Overrides (Part 6)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from database.models import SessionVerificationResult
from utils.text_utils import detect_present_categories

PERMITTED_RECOMMENDATIONS = (
    "PROCEED",
    "PROCEED WITH CAUTION",
    "DO NOT PROCEED",
    "INSUFFICIENT EVIDENCE",
)


@dataclass(frozen=True)
class SuitabilityWeights:
    """Configurable 100-point rubric weights summing strictly to 100 across 6 documentary domains."""

    title_and_ownership: float = 30.0
    legal_and_regulatory: float = 25.0
    financial_and_encumbrance: float = 20.0
    documentary_integrity: float = 10.0
    survey_and_boundaries: float = 10.0
    litigation_and_disputes: float = 5.0


_LITIGATION_ACTIVE_RE = re.compile(
    r"\b(?:civil\s+suit|o\.?s\.?\s*no\.|stay\s+order|injunction\s+granted|"
    r"lis\s+pendens|attachment\s+order|pending\s+before\s+.*?court|demolition\s+notice)\b",
    re.IGNORECASE,
)

_GOVT_LAND_RE = re.compile(
    r"\b(?:government\s+land|gomal|assigned\s+land|ptcl\s+(?:act|land)|"
    r"preliminary\s+acquisition|final\s+acquisition\s+notification)\b",
    re.IGNORECASE,
)


def compute_property_suitability(
    session_res: SessionVerificationResult,
    *,
    temporal_res: Dict[str, Any],
    cross_findings: List[Any],
    missing_records: List[str],
    weights: Optional[SuitabilityWeights] = None,
) -> Dict[str, Any]:
    """Compute traceable 0-100 Property Suitability Score across 6 documentary domains."""
    w = weights or SuitabilityWeights()
    docs = session_res.documents
    deductions: List[Dict[str, Any]] = []
    critical_overrides: List[Dict[str, Any]] = []
    positive_findings: List[str] = []
    negative_findings: List[str] = []

    cats_present = detect_present_categories(docs)
    anomalies = temporal_res.get("anomalies", [])

    def _deduct(pillar: str, pts: float, max_pts: float, reason: str, doc_ref: str = "Workspace", severity: str = "MODERATE") -> float:
        applied = round(min(pts, max_pts), 2)
        if applied > 0:
            deductions.append(
                {
                    "pillar": pillar,
                    "points_deducted": applied,
                    "severity": severity,
                    "reason": reason,
                    "source": doc_ref,
                }
            )
        return applied

    # 1. Title and ownership (max 30)
    title_score = w.title_and_ownership
    has_sale_or_mother = any("sale" in c or "mother" in c or "gift" in c or "partition" in c for c in cats_present)
    if not has_sale_or_mother:
        title_score -= _deduct("Title and ownership", 18.0, title_score, "No primary conveyance deed (Sale/Mother/Gift/Partition Deed) supplied.", "Bundle Intake", "CRITICAL")
        negative_findings.append("Primary conveyance deed absent from uploaded records.")
    for a in anomalies:
        if a["anomaly_type"] == "inconsistent_parties":
            ded_pts = 15.0 if a["severity"] in {"CRITICAL", "HIGH"} else 10.0
            title_score -= _deduct("Title and ownership", ded_pts, title_score, a["summary"], ", ".join(a["source_documents"]), a["severity"])
            negative_findings.append(a["summary"])
            if a["severity"] in {"CRITICAL", "HIGH"}:
                critical_overrides.append({"code": "SELLER_IDENTITY_CONFLICT", "reason": a["summary"], "source": ", ".join(a["source_documents"])})
        elif a["anomaly_type"] == "missing_transactions":
            title_score -= _deduct("Title and ownership", 6.0, title_score, a["summary"], ", ".join(a["source_documents"]), "MODERATE")
            negative_findings.append(a["summary"])
    if title_score >= 26.0 and has_sale_or_mother:
        positive_findings.append("Primary transfer instrument & seller/buyer roles aligned across reviewed deeds.")

    # 2. Legal and regulatory compliance (max 25)
    legal_score = w.legal_and_regulatory
    has_khata = any("khata" in c or "rtc" in c or "pahani" in c or "mutation" in c for c in cats_present)
    if not has_khata:
        legal_score -= _deduct("Legal and regulatory compliance", 10.0, legal_score, "No Khata, E-Swathu, Mutation, or RTC extract supplied.", "Missing Checklist", "MODERATE")
    for d in docs:
        if d.khata_analysis and (d.khata_analysis.khata_type_detected or "").upper() == "B-KHATA":
            legal_score -= _deduct("Legal and regulatory compliance", 15.0, legal_score, f"B-Khata / non-A-Khata classification detected in {d.filename}; DC Conversion & layout approval unverified.", d.filename, "CRITICAL")
            negative_findings.append(f"B-Khata detected in {d.filename}.")
            critical_overrides.append({"code": "UNCONVERTED_B_KHATA", "reason": f"B-Khata classification without full conversion approval in {d.filename}.", "source": d.filename})
        for pg in d.pages:
            pg_txt = pg.raw_text or ""
            m_gov = _GOVT_LAND_RE.search(pg_txt)
            if m_gov:
                ctx_gov = pg_txt[max(0, m_gov.start() - 35) : min(len(pg_txt), m_gov.end() + 35)].lower()
                if not any(
                    neg in ctx_gov
                    for neg in (
                        "no acquisition",
                        "nil acquisition",
                        "not government",
                        "free from acquisition",
                        "free from government",
                        "free from any",
                        "no government",
                    )
                ):
                    legal_score -= _deduct("Legal and regulatory compliance", 10.0, legal_score, f"Government/restricted land reference '{m_gov.group(0)}' in {d.filename} p.{pg.page_number}.", d.filename, "CRITICAL")
                    negative_findings.append(f"Government/restricted land indicator '{m_gov.group(0)}' ({d.filename} p.{pg.page_number})")
                    break
    if legal_score >= 22.0 and has_khata:
        positive_findings.append("Municipal Khata / revenue assessment records present without B-Khata or acquisition red flags.")

    # 3. Financial and encumbrance (max 20)
    fin_score = w.financial_and_encumbrance
    has_ec = any("encumbrance" in c or "form 15" in c or "form 16" in c for c in cats_present)
    if not has_ec:
        fin_score -= _deduct("Financial and encumbrance", 8.0, fin_score, "Certified Encumbrance Certificate (EC) missing.", "Missing Checklist", "MODERATE")
    for a in anomalies:
        if a["anomaly_type"] == "missing_mortgage_releases":
            ded_pts = 15.0 if a["severity"] == "CRITICAL" else 11.0
            fin_score -= _deduct("Financial and encumbrance", ded_pts, fin_score, a["summary"], ", ".join(a["source_documents"]), a["severity"])
            negative_findings.append(a["summary"])
            if a["severity"] == "CRITICAL":
                critical_overrides.append({"code": "UNRELEASED_MORTGAGE", "reason": a["summary"], "source": ", ".join(a["source_documents"])})
    for d in docs:
        full_low = " ".join((p.raw_text or "").lower() for p in d.pages)
        has_zero_arrears = any(
            neg in full_low
            for neg in ("zero arrears", "no arrears", "nil arrears", "arrears: nil", "arrears: zero", "arrears: 0")
        )
        if (
            "tax" in d.selected_category.lower()
            and not has_zero_arrears
            and ("arrears" in full_low or "discontinuous" in full_low or "unpaid" in full_low)
        ):
            fin_score -= _deduct("Financial and encumbrance", 5.0, fin_score, f"Tax arrears or discontinuous receipts noted in {d.filename}.", d.filename, "MODERATE")
            negative_findings.append(f"Tax arrears / discontinuity indicated in {d.filename}.")
    if fin_score >= 17.0 and has_ec:
        positive_findings.append("Encumbrance Certificate supplied with no unreleased active mortgage detected.")

    # 4. Documentary integrity (max 10)
    int_score = w.documentary_integrity
    for a in anomalies:
        if a["anomaly_type"] == "impossible_date_sequences":
            int_score -= _deduct("Documentary integrity", 5.0, int_score, a["summary"], ", ".join(a["source_documents"]), "HIGH")
            negative_findings.append(a["summary"])
        elif a["anomaly_type"] == "duplicate_ownership_claims":
            int_score -= _deduct("Documentary integrity", 3.5, int_score, a["summary"], ", ".join(a["source_documents"]), "MODERATE")
    low_ocr_docs = [
        d.filename
        for d in docs
        if d.pages and (sum(float(p.mean_ocr_confidence or 0.0) for p in d.pages) / len(d.pages)) < 70.0
    ]
    if low_ocr_docs:
        int_score -= _deduct("Documentary integrity", 3.0, int_score, f"Low OCR readability (<70%) in: {', '.join(low_ocr_docs)}", ", ".join(low_ocr_docs), "LOW")

    # 5. Survey and boundaries (max 10)
    surv_score = w.survey_and_boundaries
    for a in anomalies:
        if a["anomaly_type"] == "conflicting_survey_numbers":
            surv_score -= _deduct("Survey and boundaries", 8.0, surv_score, a["summary"], ", ".join(a["source_documents"]), "CRITICAL")
            negative_findings.append(a["summary"])
            critical_overrides.append({"code": "CONFLICTING_SURVEY_NUMBERS", "reason": a["summary"], "source": ", ".join(a["source_documents"])})
        elif a["anomaly_type"] == "conflicting_property_measurements":
            surv_score -= _deduct("Survey and boundaries", 5.0, surv_score, a["summary"], ", ".join(a["source_documents"]), "HIGH")
            negative_findings.append(a["summary"])

    # 6. Litigation and disputes (max 5)
    lit_score = w.litigation_and_disputes
    for d in docs:
        for pg in d.pages:
            pg_txt = pg.raw_text or ""
            m_lit = _LITIGATION_ACTIVE_RE.search(pg_txt)
            if m_lit:
                ctx_lit = pg_txt[max(0, m_lit.start() - 35) : min(len(pg_txt), m_lit.end() + 35)].lower()
                if any(neg in ctx_lit for neg in ("no pending", "free from all", "free from any", "without any suit")):
                    continue
                lit_score -= _deduct("Litigation and disputes", 5.0, lit_score, f"Litigation / Court / Notice reference '{m_lit.group(0)}' in {d.filename} p.{pg.page_number}.", d.filename, "CRITICAL")
                negative_findings.append(f"Active dispute/notice reference '{m_lit.group(0)}' in {d.filename}.")
                critical_overrides.append({"code": "ACTIVE_LITIGATION_NOTICE", "reason": f"Litigation/stay/demolition notice '{m_lit.group(0)}' detected.", "source": d.filename})
                break

    total_score = round(
        max(0.0, title_score)
        + max(0.0, legal_score)
        + max(0.0, fin_score)
        + max(0.0, int_score)
        + max(0.0, surv_score)
        + max(0.0, lit_score),
        1,
    )

    # Evidence coverage computation (percentage of core due-diligence categories verified on disk)
    expected_core = 6  # Sale Deed, Mother Deed, EC, Khata, Tax Receipt, Conversion/Layout
    present_core = sum(
        [
            1 if any("sale" in c for c in cats_present) else 0,
            1 if any("mother" in c for c in cats_present) else 0,
            1 if has_ec else 0,
            1 if has_khata else 0,
            1 if any("tax" in c or "khata" in c for c in cats_present) else 0,
            1 if any("conversion" in c or "layout" in c or "rtc" in c for c in cats_present) else 0,
        ]
    )
    evidence_coverage_pct = round((present_core / expected_core) * 100.0, 1)

    verified_findings = sum(len(d.entities) + len(d.survey_numbers) for d in docs)
    unverified_findings = sum(1 for a in anomalies)

    # Strict Decision Rules (Part 2 Section 10 & Part 6)
    if critical_overrides or total_score < 50.0:
        recommendation = "DO NOT PROCEED"
        effective_score = min(total_score, 49.0) if critical_overrides else total_score
    elif len(docs) < 2 and evidence_coverage_pct < 35.0:
        recommendation = "INSUFFICIENT EVIDENCE"
        effective_score = min(total_score, 68.0)
    elif negative_findings or missing_records or evidence_coverage_pct < 80.0 or total_score < 80.0:
        recommendation = "PROCEED WITH CAUTION"
        effective_score = total_score
    else:
        recommendation = "PROCEED"
        effective_score = total_score

    conditions_token = [
        "Verify Seller government ID & authority to execute conveyance.",
        "Confirm no token advance is irrevocable until original mother deeds and 15-30 yr EC are produced.",
    ] + [f"Resolve: {ov['reason']}" for ov in critical_overrides]

    conditions_reg = [
        "Obtain Advocate-certified Search Report from SRO (Kaveri) & eCourts docket check.",
        "Complete licensed surveyor boundary measurement against Village Map / FMB.",
        "Verify original tax-paid & utility no-dues receipts up to registration date.",
    ]

    # Build short, customer-friendly 1-sentence verdict explanation (no score clutter)
    short_missing = [str(m).split(" (")[0].strip() for m in missing_records[:4]]
    if critical_overrides:
        blk_labels = ", ".join(ov["code"].replace("_", " ").title() for ov in critical_overrides[:3])
        explanation_text = (
            f"Blocked by {len(critical_overrides)} critical risk(s): {blk_labels}. "
            f"Do not pay a token advance or register until resolved."
        )
    elif recommendation == "INSUFFICIENT EVIDENCE":
        explanation_text = (
            f"Reviewed {len(docs)} uploaded file(s) so far. "
            f"Upload {', '.join(short_missing) or 'Mother Deed, EC & Khata'} for complete title verification."
        )
    elif recommendation == "PROCEED WITH CAUTION":
        explanation_text = (
            f"Reviewed {len(docs)} uploaded record(s) with consistent extracted facts. "
            + (f"Obtain pending: {', '.join(short_missing)}." if short_missing else "Complete standard SRO & court checks before closing.")
        )
    else:
        explanation_text = (
            f"All due-diligence checks passed cleanly across {len(docs)} uploaded document(s) with zero critical blockers."
        )

    return {
        "suitability_score": round(effective_score, 1),
        "raw_weighted_score": total_score,
        "recommendation": recommendation,
        "weights": {
            "Title and ownership": w.title_and_ownership,
            "Legal and regulatory compliance": w.legal_and_regulatory,
            "Financial and encumbrance": w.financial_and_encumbrance,
            "Documentary integrity": w.documentary_integrity,
            "Survey and boundaries": w.survey_and_boundaries,
            "Litigation and disputes": w.litigation_and_disputes,
        },
        "pillar_scores": {
            "Title and ownership": round(max(0.0, title_score), 1),
            "Legal and regulatory compliance": round(max(0.0, legal_score), 1),
            "Financial and encumbrance": round(max(0.0, fin_score), 1),
            "Documentary integrity": round(max(0.0, int_score), 1),
            "Survey and boundaries": round(max(0.0, surv_score), 1),
            "Litigation and disputes": round(max(0.0, lit_score), 1),
        },
        "deduction_ledger": deductions,
        "critical_overrides": critical_overrides,
        "positive_findings": positive_findings,
        "negative_findings": negative_findings,
        "evidence_coverage_pct": evidence_coverage_pct,
        "verified_finding_count": verified_findings,
        "unverified_finding_count": unverified_findings,
        "critical_alerts_count": len(critical_overrides),
        "missing_document_count": len(missing_records),
        "score_calculation_explanation": explanation_text,
        "conditions_before_token": conditions_token,
        "conditions_before_registration": conditions_reg,
    }
