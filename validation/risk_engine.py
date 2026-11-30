"""Deterministic, explainable PROPERTY EVIDENCE RISK INDEX (NOT a legal title guarantee)."""

from __future__ import annotations

import uuid
from typing import Dict, List

from database.models import (
    PropertyEvidenceRiskIndex,
    RiskFactorItem,
    SessionVerificationResult,
    StatusIndicator,
)


def _band_for_score(score: float) -> str:
    if score <= 19.0:
        return "Low evidence risk"
    if score <= 39.0:
        return "Moderate evidence risk"
    if score <= 59.0:
        return "Elevated evidence risk"
    if score <= 79.0:
        return "High evidence risk"
    return "Very high evidence risk"


def compute_property_evidence_risk_index(
    session_res: SessionVerificationResult,
) -> PropertyEvidenceRiskIndex:
    """Compute explainable weighted Property Evidence Risk Index strictly from verified evidence."""
    weights: Dict[str, float] = {
        "Ownership evidence": 0.25,
        "Mortgage and encumbrance evidence": 0.25,
        "Property identity and boundaries": 0.20,
        "Document consistency": 0.15,
        "Missing evidence": 0.15,
    }
    cat_risk: Dict[str, float] = {k: 0.0 for k in weights}
    factors: List[RiskFactorItem] = []
    seen_keys = set()  # Double-counting prevention across identical signals
    critical_override = False
    critical_reason = ""

    def add_factor(
        cat: str,
        sev: str,
        pts: float,
        finding: str,
        ev_ref: str,
        doc_id: str,
        page: int,
        expl: str,
        conf: float,
        action: str,
        dedup_token: str,
    ) -> None:
        nonlocal critical_override, critical_reason
        if dedup_token in seen_keys:
            return
        seen_keys.add(dedup_token)
        cat_risk[cat] = min(100.0, cat_risk[cat] + pts)
        if sev == "Critical":
            critical_override = True
            critical_reason = finding
        factors.append(
            RiskFactorItem(
                risk_id=f"risk_{uuid.uuid4().hex[:8]}",
                category=cat,
                severity=sev,
                score_contribution=round(pts, 1),
                finding=finding,
                evidence_reference=ev_ref,
                document_id=doc_id,
                page=page,
                explanation=expl,
                confidence=round(conf, 2),
                verification_status="Requires professional review" if sev != "Low" else "Evidence found",
                recommended_action=action,
            )
        )

    present_cats = {d.selected_category.lower() for d in session_res.documents}

    # 1. Per-document evidence analysis
    for d in session_res.documents:
        # Ownership evidence
        has_owner_party = any(e.entity_type in {"Seller", "Buyer", "Previous owner"} for e in d.entities)
        if not has_owner_party:
            add_factor(
                "Ownership evidence",
                "High",
                45.0,
                f"No Seller/Buyer/Owner name automatically extracted in {d.filename}",
                f"{d.filename}:p1",
                d.doc_id,
                1,
                "Ownership chain parties are missing or unreadable in extracted text.",
                0.85,
                "Verify full ownership names manually on the original document.",
                f"no_party_{d.doc_id}",
            )
        if not d.category_match:
            add_factor(
                "Document consistency",
                "High",
                40.0,
                f"Document type mismatch: selected '{d.selected_category}' vs detected '{d.detected_category}'",
                f"{d.filename}:p1",
                d.doc_id,
                1,
                "Uploaded content classifies closer to a different document category.",
                d.category_confidence,
                "Confirm document type or switch category before relying on field rules.",
                f"cat_mis_{d.doc_id}",
            )

        # Mortgage & encumbrance evidence
        if d.mortgage_analysis and d.mortgage_analysis.is_mortgage_related:
            has_rel = any("Release" in i or "Reconveyance" in i for i in d.mortgage_analysis.instrument_types_detected)
            if any("SARFAESI" in i or "Enforcement" in i for i in d.mortgage_analysis.instrument_types_detected):
                add_factor(
                    "Mortgage and encumbrance evidence",
                    "Critical",
                    85.0,
                    f"Enforcement / SARFAESI reference detected in {d.filename}",
                    f"{d.filename}:p1",
                    d.doc_id,
                    1,
                    "Uploaded document references debt enforcement or auction notice.",
                    0.92,
                    "Obtain immediate legal verification of loan litigation/enforcement status.",
                    "mort_enforcement",
                )
            elif not has_rel:
                add_factor(
                    "Mortgage and encumbrance evidence",
                    "High",
                    55.0,
                    f"Mortgage / MODT instrument present without registered Release Deed ({d.filename})",
                    f"{d.filename}:p1",
                    d.doc_id,
                    1,
                    "Absence of an uploaded release deed does not prove debt remains active, but closure is unverified.",
                    0.84,
                    "Obtain registered Release/Reconveyance Deed and latest Form 15/16 EC.",
                    "mort_no_release",
                )

        # Property identity & boundaries
        if not d.survey_numbers:
            add_factor(
                "Property identity and boundaries",
                "High",
                45.0,
                f"No Survey / Hissa / Site identifier detected in {d.filename}",
                f"{d.filename}:p1",
                d.doc_id,
                1,
                "Property survey identity could not be confirmed automatically.",
                0.85,
                "Locate Survey/Site/CTS number manually on the schedule page.",
                f"no_survey_{d.doc_id}",
            )
        bnd_count = sum(1 for e in d.entities if e.entity_type.startswith("Boundary ("))
        if "deed" in d.selected_category.lower() and bnd_count < 4:
            add_factor(
                "Property identity and boundaries",
                "Moderate",
                20.0,
                f"Only {bnd_count}/4 directional boundaries extracted in {d.filename}",
                f"{d.filename}:p{d.page_count}",
                d.doc_id,
                d.page_count,
                "Incomplete East/West/North/South schedule extraction.",
                0.78,
                "Confirm all four boundaries directly from the Property Schedule.",
                f"partial_bnd_{d.doc_id}",
            )

        # Internal findings (spelling/extent/OCR/missing)
        for fd in d.findings:
            if not fd.evidence_verified:
                continue
            cls = fd.discrepancy_classification
            if cls == "Discrepancy detected":
                add_factor(
                    "Document consistency",
                    "High",
                    35.0,
                    f"{fd.field_name}: {fd.explanation[:110]}",
                    f"{d.filename}:p{fd.page_number}",
                    d.doc_id,
                    fd.page_number,
                    fd.explanation,
                    fd.calibrated_confidence,
                    "Reconcile conflicting entries across pages or deeds.",
                    f"fd_disc_{fd.field_name}_{fd.extracted_text[:20]}",
                )
            elif cls in {"Possible match", "Requires human review"}:
                add_factor(
                    "Document consistency",
                    "Moderate",
                    18.0,
                    f"{fd.field_name} variant: '{fd.extracted_text}'",
                    f"{d.filename}:p{fd.page_number}",
                    d.doc_id,
                    fd.page_number,
                    fd.explanation,
                    fd.calibrated_confidence,
                    "Verify minor spelling or subdivision variant with original records.",
                    f"fd_var_{fd.field_name}_{fd.extracted_text[:20]}",
                )
            elif cls == "Missing evidence":
                add_factor(
                    "Missing evidence",
                    "Moderate",
                    15.0,
                    f"Mandatory field not detected: {fd.field_name}",
                    f"{d.filename}:p1",
                    d.doc_id,
                    1,
                    fd.explanation,
                    0.8,
                    f"Locate '{fd.field_name}' on original document or supporting deed.",
                    f"miss_fld_{fd.field_name}",
                )

    # 2. Cross-document contradictions (critical overrides on survey or extent conflicts)
    for cf in session_res.cross_document_findings:
        if cf.classification == "Discrepancy detected" or cf.status == StatusIndicator.POTENTIAL_ERROR:
            is_survey = "survey" in cf.identifier_type.lower()
            target_cat = (
                "Property identity and boundaries"
                if any(w in cf.identifier_type.lower() for w in ("survey", "extent", "boundar"))
                else "Document consistency"
            )
            add_factor(
                target_cat,
                "Critical" if is_survey else "High",
                85.0 if is_survey else 55.0,
                f"Cross-document {cf.identifier_type} mismatch",
                ", ".join(cf.values_by_document.keys()),
                session_res.documents[0].doc_id,
                1,
                cf.summary,
                cf.confidence,
                "Confirm whether uploaded files relate to the same property parcel.",
                f"cross_{cf.identifier_type}",
            )

    # 3. Baseline Missing Supporting Records (does NOT assert wrongdoing!)
    if session_res.knowledge_graph and session_res.knowledge_graph.missing_recommended_docs:
        if not any("encumbrance" in c or "ec" in c for c in present_cats):
            add_factor(
                "Mortgage and encumbrance evidence",
                "Moderate",
                25.0,
                "Up-to-date Encumbrance Certificate (EC Form 15/16) not uploaded",
                "Workspace inventory",
                "",
                1,
                "Missing EC prevents confirming absence of subsequent registered charges.",
                0.9,
                "Obtain certified 15–30 year Form 15/16 EC from Sub-Registrar.",
                "miss_ec_doc",
            )
        if not any("mother" in c or "parent" in c for c in present_cats):
            add_factor(
                "Ownership evidence",
                "Moderate",
                22.0,
                "Prior Mother / Parent Deed not uploaded",
                "Workspace inventory",
                "",
                1,
                "Missing prior title chain document limits multi-generation title verification.",
                0.9,
                "Collect prior link deeds to establish chain of title.",
                "miss_mother_doc",
            )
        missing_n = len(session_res.knowledge_graph.missing_recommended_docs)
        add_factor(
            "Missing evidence",
            "Moderate" if missing_n >= 2 else "Low",
            min(85.0, missing_n * 16.0),
            f"{missing_n} supporting property record(s) recommended for complete due diligence",
            "Workspace checklist",
            "",
            1,
            "Missing supporting evidence reflects incomplete submission, NOT wrongdoing.",
            0.92,
            "Upload missing Khata, EC, Tax Receipt, or Mother Deed records.",
            "miss_bundle_summary",
        )

    weighted = sum(cat_risk[c] * weights[c] for c in weights)
    if critical_override and weighted < 65.0:
        weighted = 65.0  # Ensure low-risk counts cannot conceal a genuinely critical contradiction

    final_score = round(min(100.0, max(0.0, weighted)), 1)
    return PropertyEvidenceRiskIndex(
        overall_score=final_score,
        risk_band=_band_for_score(final_score),
        category_scores={k: round(v, 1) for k, v in cat_risk.items()},
        category_weights=weights,
        critical_override_applied=critical_override,
        critical_override_reason=critical_reason,
        factors=factors,
    )
