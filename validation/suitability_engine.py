"""Configurable 100-Point Property Suitability Engine & Independent Critical Risk Overrides (Part 6)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from database.models import SessionVerificationResult

PERMITTED_RECOMMENDATIONS = (
    "PROCEED",
    "PROCEED WITH CAUTION",
    "DO NOT PROCEED",
    "INSUFFICIENT EVIDENCE",
)


@dataclass(frozen=True)
class SuitabilityWeights:
    """Configurable 100-point rubric weights summing strictly to 100."""

    title_and_ownership: float = 25.0
    legal_and_regulatory: float = 20.0
    financial_and_encumbrance: float = 15.0
    environmental_and_geospatial: float = 15.0
    documentary_integrity: float = 10.0
    survey_and_boundaries: float = 10.0
    litigation_and_disputes: float = 5.0


_LITIGATION_ACTIVE_RE = re.compile(
    r"\b(?:civil\s+suit|o\.?s\.?\s*no\.|stay\s+order|injunction\s+granted|"
    r"lis\s+pendens|attachment\s+order|pending\s+before\s+.*?court|demolition\s+notice)\b",
    re.IGNORECASE,
)


def compute_property_suitability(
    session_res: SessionVerificationResult,
    *,
    temporal_res: Dict[str, Any],
    geospatial_res: Dict[str, Any],
    cross_findings: List[Any],
    missing_records: List[str],
    weights: Optional[SuitabilityWeights] = None,
) -> Dict[str, Any]:
    """Compute traceable 0-100 Property Suitability Score with critical overrides & honest coverage."""
    w = weights or SuitabilityWeights()
    docs = session_res.documents
    deductions: List[Dict[str, Any]] = []
    critical_overrides: List[Dict[str, Any]] = []
    positive_findings: List[str] = []
    negative_findings: List[str] = []

    cats_present = {d.selected_category.lower() for d in docs}
    anomalies = temporal_res.get("anomalies", [])
    geo_findings = geospatial_res.get("geospatial_findings", [])
    env_signals = geospatial_res.get("document_environmental_signals", [])
    coords = geospatial_res.get("coordinates", {})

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

    # 1. Title and ownership (max 25)
    title_score = w.title_and_ownership
    has_sale_or_mother = any("sale" in c or "mother" in c or "gift" in c or "partition" in c for c in cats_present)
    if not has_sale_or_mother:
        title_score -= _deduct("Title and ownership", 15.0, title_score, "No primary conveyance deed (Sale/Mother/Gift/Partition Deed) supplied.", "Bundle Intake", "CRITICAL")
        negative_findings.append("Primary conveyance deed absent from uploaded records.")
    for a in anomalies:
        if a["anomaly_type"] == "inconsistent_parties":
            title_score -= _deduct("Title and ownership", 10.0, title_score, a["summary"], ", ".join(a["source_documents"]), a["severity"])
            negative_findings.append(a["summary"])
            if a["severity"] in {"CRITICAL", "HIGH"}:
                critical_overrides.append({"code": "SELLER_IDENTITY_CONFLICT", "reason": a["summary"], "source": ", ".join(a["source_documents"])})
        elif a["anomaly_type"] == "missing_transactions":
            title_score -= _deduct("Title and ownership", 4.0, title_score, a["summary"], ", ".join(a["source_documents"]), "MODERATE")
            negative_findings.append(a["summary"])
    if title_score >= 22.0 and has_sale_or_mother:
        positive_findings.append("Primary transfer instrument & seller/buyer roles aligned across reviewed deeds.")

    # 2. Legal and regulatory compliance (max 20)
    legal_score = w.legal_and_regulatory
    has_khata = any("khata" in c or "rtc" in c or "pahani" in c or "mutation" in c for c in cats_present)
    if not has_khata:
        legal_score -= _deduct("Legal and regulatory compliance", 7.0, legal_score, "No Khata, E-Swathu, Mutation, or RTC extract supplied.", "Missing Checklist", "MODERATE")
    for d in docs:
        if d.khata_analysis and (d.khata_analysis.khata_type_detected or "").upper() == "B-KHATA":
            legal_score -= _deduct("Legal and regulatory compliance", 11.0, legal_score, f"B-Khata / non-A-Khata classification detected in {d.filename}; DC Conversion & layout approval unverified.", d.filename, "CRITICAL")
            negative_findings.append(f"B-Khata detected in {d.filename}.")
            critical_overrides.append({"code": "UNCONVERTED_B_KHATA", "reason": f"B-Khata classification without full conversion approval in {d.filename}.", "source": d.filename})
    for sig in env_signals:
        if sig["signal_category"] == "govt_land_indicator":
            legal_score -= _deduct("Legal and regulatory compliance", 8.0, legal_score, sig["title"], sig["source_document"], "CRITICAL")
            negative_findings.append(f"{sig['title']} ({sig['source_document']} p.{sig['page_number']})")
    if legal_score >= 18.0 and has_khata:
        positive_findings.append("Municipal Khata / revenue assessment records present without B-Khata or acquisition red flags.")

    # 3. Financial and encumbrance (max 15)
    fin_score = w.financial_and_encumbrance
    has_ec = any("encumbrance" in c or "form 15" in c or "form 16" in c for c in cats_present)
    if not has_ec:
        fin_score -= _deduct("Financial and encumbrance", 6.0, fin_score, "Certified Encumbrance Certificate (EC) missing.", "Missing Checklist", "MODERATE")
    for a in anomalies:
        if a["anomaly_type"] == "missing_mortgage_releases":
            fin_score -= _deduct("Financial and encumbrance", 11.0, fin_score, a["summary"], ", ".join(a["source_documents"]), a["severity"])
            negative_findings.append(a["summary"])
            if a["severity"] == "CRITICAL":
                critical_overrides.append({"code": "UNRELEASED_MORTGAGE", "reason": a["summary"], "source": ", ".join(a["source_documents"])})
    for d in docs:
        full_low = " ".join((p.raw_text or "").lower() for p in d.pages)
        if "tax" in d.selected_category.lower() and ("arrears" in full_low or "discontinuous" in full_low or "unpaid" in full_low):
            fin_score -= _deduct("Financial and encumbrance", 4.0, fin_score, f"Tax arrears or discontinuous receipts noted in {d.filename}.", d.filename, "MODERATE")
            negative_findings.append(f"Tax arrears / discontinuity indicated in {d.filename}.")
    if fin_score >= 13.0 and has_ec:
        positive_findings.append("Encumbrance Certificate supplied with no unreleased active mortgage detected.")

    # 4. Environmental and geospatial (max 15)
    geo_score = w.environmental_and_geospatial
    if not coords.get("found"):
        note = coords.get("warning") or "Valid property coordinates unavailable for proximity screening."
        geo_score -= _deduct("Environmental and geospatial", 5.0, geo_score, note, coords.get("source_document", "Geospatial"), "MODERATE")
    elif "UNVERIFIED" in str(coords.get("validation_status", "")):
        geo_score -= _deduct("Environmental and geospatial", 3.0, geo_score, coords.get("warning", "Candidate locality only."), coords.get("source_document", "Geospatial"), "LOW")

    prox_alerts = [f for f in geo_findings if f.get("within_screening_band") and f.get("feature_kind") in {"lake", "stormwater_drain", "sewage_infrastructure", "flood_zone", "govt_restricted_zone"}]
    for pa in prox_alerts[:3]:
        geo_score -= _deduct("Environmental and geospatial", 6.0, geo_score, f"Property screening point within {pa['distance_meters']}m of {pa['feature_name']} (band <= {pa['screening_band_m']}m).", pa["source_dataset"], "HIGH")
        negative_findings.append(f"Within {pa['distance_meters']}m screening band of {pa['feature_name']}.")
    for sig in env_signals:
        if sig["signal_category"] in {"stormwater_drain", "sewage_wastewater", "flood_exposure"}:
            geo_score -= _deduct("Environmental and geospatial", 4.5, geo_score, sig["title"], sig["source_document"], "HIGH")
            negative_findings.append(f"{sig['title']} ({sig['source_document']} p.{sig['page_number']})")
    if prox_alerts and any(s["signal_category"] in {"stormwater_drain", "flood_exposure"} for s in env_signals):
        critical_overrides.append(
            {
                "code": "ENVIRONMENTAL_FLOOD_DRAIN_OVERLAP",
                "reason": "Waterbody / drainage / flood exposure indicators coincide within configured geospatial screening band.",
                "source": prox_alerts[0]["feature_name"],
            }
        )
    if geo_score >= 13.0 and coords.get("found"):
        positive_findings.append("Parcel coordinates clear of configured waterbody, drain, sewage, and flood screening bands.")

    # 5. Documentary integrity (max 10)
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

    # 6. Survey and boundaries (max 10)
    surv_score = w.survey_and_boundaries
    for a in anomalies:
        if a["anomaly_type"] == "conflicting_survey_numbers":
            surv_score -= _deduct("Survey and boundaries", 8.0, surv_score, a["summary"], ", ".join(a["source_documents"]), "CRITICAL")
            negative_findings.append(a["summary"])
            critical_overrides.append({"code": "CONFLICTING_SURVEY_NUMBERS", "reason": a["summary"], "source": ", ".join(a["source_documents"])})
        elif a["anomaly_type"] == "conflicting_property_measurements":
            surv_score -= _deduct("Survey and boundaries", 5.0, surv_score, a["summary"], ", ".join(a["source_documents"]), "HIGH")
            negative_findings.append(a["summary"])

    # 7. Litigation and disputes (max 5)
    lit_score = w.litigation_and_disputes
    for d in docs:
        for pg in d.pages:
            m_lit = _LITIGATION_ACTIVE_RE.search(pg.raw_text or "")
            if m_lit:
                lit_score -= _deduct("Litigation and disputes", 5.0, lit_score, f"Litigation / Court / Notice reference '{m_lit.group(0)}' in {d.filename} p.{pg.page_number}.", d.filename, "CRITICAL")
                negative_findings.append(f"Active dispute/notice reference '{m_lit.group(0)}' in {d.filename}.")
                critical_overrides.append({"code": "ACTIVE_LITIGATION_NOTICE", "reason": f"Litigation/stay/demolition notice '{m_lit.group(0)}' detected.", "source": d.filename})
                break

    total_score = round(
        max(0.0, title_score)
        + max(0.0, legal_score)
        + max(0.0, fin_score)
        + max(0.0, geo_score)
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
    unverified_findings = len(docs) * 0 + len(env_signals) + sum(1 for a in anomalies)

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

    # Build complete, plain-English buyer & advocate explanation of the decision
    if critical_overrides:
        override_titles = "; ".join(f"{i + 1}) {ov['reason']}" for i, ov in enumerate(critical_overrides[:4]))
        missing_note = (
            f" Additionally, {len(missing_records)} core record(s) remain missing ({', '.join(missing_records[:4])}), "
            f"keeping verified evidence coverage at {evidence_coverage_pct}%."
            if missing_records
            else f" Verified evidence coverage across core categories stands at {evidence_coverage_pct}%."
        )
        explanation_text = (
            f"Why this verdict was issued: Based on the 7 weighted due-diligence domains, the uploaded records earned "
            f"{total_score}/100 ({len(deductions)} deduction(s) applied across domain checks). "
            f"Because {len(critical_overrides)} unresolved critical risk blocker(s) were detected — {override_titles} — "
            f"the platform's safety rule caps the final score at {round(effective_score, 1)}/100 and sets the recommendation to "
            f"'{recommendation}'. Do not pay a non-refundable advance or execute registration until every blocker above is cleared by a qualified advocate."
            f"{missing_note}"
        )
    elif recommendation == "INSUFFICIENT EVIDENCE":
        explanation_text = (
            f"Why this verdict was issued: Insufficient documentary evidence was supplied (only {len(docs)} document(s), "
            f"covering {evidence_coverage_pct}% of the core residential verification bundle; missing: {', '.join(missing_records[:4]) or 'Prior deeds / EC / Khata'}). "
            f"Raw score across reviewed items was {total_score}/100, capped at {round(effective_score, 1)}/100 ('{recommendation}') "
            f"so missing documents are never mistaken for clean legal title."
        )
    elif recommendation == "PROCEED WITH CAUTION":
        ded_note = (
            f"{len(deductions)} deduction(s) lowered the domain sum from 100 to {total_score}/100"
            if deductions
            else f"no critical anomalies surfaced across supplied pages (score {total_score}/100)"
        )
        explanation_text = (
            f"Why this verdict was issued: Across the 7 weighted domains, {ded_note}. "
            f"Evidence coverage is {evidence_coverage_pct}% with {len(missing_records)} pending record(s)/checklist item(s)"
            + (f" ({', '.join(missing_records[:4])})" if missing_records else "")
            + ". Resolve the noted conditions and complete independent SRO, Revenue (Bhoomi/e-Swathu), and eCourts checks before closing."
        )
    else:
        explanation_text = (
            f"Why this verdict was issued: All 7 due-diligence domains scored cleanly ({total_score}/100) with "
            f"{evidence_coverage_pct}% core documentary evidence coverage and zero critical anomalies detected. "
            f"Proceed subject only to standard Sub-Registrar EC closing update, original deed inspection, and licensed physical survey confirmation."
        )

    return {
        "suitability_score": round(effective_score, 1),
        "raw_weighted_score": total_score,
        "recommendation": recommendation,
        "weights": {
            "Title and ownership": w.title_and_ownership,
            "Legal and regulatory compliance": w.legal_and_regulatory,
            "Financial and encumbrance": w.financial_and_encumbrance,
            "Environmental and geospatial": w.environmental_and_geospatial,
            "Documentary integrity": w.documentary_integrity,
            "Survey and boundaries": w.survey_and_boundaries,
            "Litigation and disputes": w.litigation_and_disputes,
        },
        "pillar_scores": {
            "Title and ownership": round(max(0.0, title_score), 1),
            "Legal and regulatory compliance": round(max(0.0, legal_score), 1),
            "Financial and encumbrance": round(max(0.0, fin_score), 1),
            "Environmental and geospatial": round(max(0.0, geo_score), 1),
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
