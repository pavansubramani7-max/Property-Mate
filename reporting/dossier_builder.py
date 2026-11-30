"""Canonical 10-Section Property Intelligence & Due Diligence Report Engine (Part 2)."""

from __future__ import annotations

import re
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from database.dossier_models import (
    INVESTIGATION_OUTCOMES,
    TWELVE_RISK_CATEGORIES,
    ChainOfTitleEvent,
    DossierSectionContent,
    EntityProfile,
    EvidenceRecord,
    ExternalSearchRecord,
    ForensicDocumentProfile,
    RiskAssessmentItem,
)
from database.models import DocumentAnalysisResult, LawyerReviewRecord, SessionVerificationResult
from geospatial.geospatial_engine import ScreeningBands, evaluate_geospatial_intelligence
from reporting.intelligence_report_engine import NOT_AVAILABLE, build_21_section_intelligence_report
from validation.suitability_engine import compute_property_suitability
from validation.temporal_reasoning import run_temporal_and_contradiction_analysis

_SEVERITY_WEIGHT = {
    "CRITICAL": 4,
    "HIGH": 3,
    "MODERATE": 2,
    "LOW": 1,
    "INFORMATIONAL": 0,
}


def _infer_document_provenance(doc: DocumentAnalysisResult, combined_text: str) -> str:
    tl = combined_text.lower()
    if "certified copy" in tl or "ದೃಢೀಕೃತ ಪ್ರತಿ" in tl:
        return "Certified copy (text reference)"
    if "photocopy" in tl or "xerox" in tl:
        return "Ordinary photocopy reference"
    if any(p.extraction_source == "docx_xml" for p in doc.pages):
        return "Digital extract (DOCX)"
    if any(p.extraction_source == "pdf_text" for p in doc.pages):
        if "e-khata" in tl or "ಇ-ಖಾತಾ" in tl or "digital" in tl:
            return "Digital extract (Electronic Portal PDF)"
        return "Digital PDF copy (authenticity unverified)"
    if any(p.extraction_source in {"tesseract", "image"} for p in doc.pages):
        return "Scanned copy (authenticity unverified)"
    return "Unknown document provenance"


def _classify_property_type(docs: List[DocumentAnalysisResult], full_text: str) -> tuple[str, List[str]]:
    tl = full_text.lower()
    hits: List[str] = []
    checks = [
        ("Apartment / Flat", ("apartment", "flat", "undivided share", "uds", "super built", "rera")),
        ("Converted Non-Agricultural Land", ("conversion", "non-agricultural", "dc conversion", "ಭೂಪರಿವರ್ತನೆ", "aln")),
        ("Agricultural Land", ("agricultural", "pahani", "rtc", "ಪಹಣಿ", "wet land", "dry land", "punja", "nanja")),
        ("Residential Plot / Site", ("site no", "plot no", "residential site", "layout", "khata")),
        ("Independent House / Building", ("dwelling house", "rcc", "built-up", "house tax", "door no")),
        ("Commercial Property", ("commercial", "shop", "office space", "showroom", "trade")),
        ("Industrial Property", ("industrial", "factory", "kiadb", "warehouse")),
        ("Leasehold Property", ("lease deed", "lessor", "lessee", "leasehold")),
        ("Government-Granted / Assigned Land", ("grant", "saguvali chit", "ptcl", "darkhast", "assigned land")),
    ]
    for label, kws in checks:
        if any(kw in tl for kw in kws):
            hits.append(label)
    if not hits:
        return "Unclassified / General Immovable Property", []
    conflicts: List[str] = []
    if "Agricultural Land" in hits and "Converted Non-Agricultural Land" in hits:
        conflicts.append(
            "Both agricultural (RTC/land) and non-agricultural conversion signals appear across records; verify conversion order status and mutation consistency."
        )
    if "Agricultural Land" in hits and "Residential Plot / Site" in hits and "Converted Non-Agricultural Land" not in hits:
        conflicts.append(
            "Residential plot/Khata terms appear alongside agricultural signals without an explicit uploaded conversion order."
        )
    return ", ".join(hits[:4]), conflicts


def _detect_state_revenue_regime(full_text: str) -> str:
    tl = full_text.lower()
    if any(k in tl for k in ("bengaluru", "karnataka", "khata", "pahani", "bbmp", "kaveri", "hobli", "bhoomi", "akarband", "tippani")):
        return "Karnataka (Bhoomi RTC/Pahani, Kaveri SRO, BBMP/E-Swathu Khata, Akarband/Tippani)"
    if any(k in tl for k in ("tamil nadu", "chennai", "patta", "chitta", "adangal", "fmb", "tslr")):
        return "Tamil Nadu (Patta/Chitta, Adangal, FMB, TSLR, TNREGINET)"
    if any(k in tl for k in ("telangana", "hyderabad", "dharani", "andhra", "mandal", "ror-1b")):
        return "Telangana / Andhra Pradesh (Dharani/ROR-1B, Pahani, Mandal Revenue Records)"
    if any(k in tl for k in ("maharashtra", "pune", "mumbai", "satbara", "7/12", "ferfar")):
        return "Maharashtra (7/12 Satbara, 8A, Ferfar Mutation, IGR)"
    return "General Indian Jurisdictional Land-Record Regime"


def _build_evidence_and_twelve_risks(
    docs: List[DocumentAnalysisResult],
    base_report: Dict[str, Any],
    prop_conflicts: List[str],
    root_span_years: Optional[int],
) -> tuple[List[EvidenceRecord], List[RiskAssessmentItem]]:
    evidence_list: List[EvidenceRecord] = []
    risks: List[RiskAssessmentItem] = []

    def _add_ev(
        finding_id: str,
        doc: DocumentAnalysisResult,
        doc_idx: int,
        page_num: int,
        passage: str,
        entity: str,
        event_ref: str,
        ev_type: str,
        conf: float,
        status: str,
    ) -> str:
        ev_id = f"EVID-{len(evidence_list) + 1:03d}"
        evidence_list.append(
            EvidenceRecord(
                evidence_id=ev_id,
                finding_id=finding_id,
                source_doc_id=doc.doc_id,
                source_document=doc.filename,
                doc_index=doc_idx,
                page_number=page_num,
                exact_passage=(passage or NOT_AVAILABLE)[:320],
                related_entity=entity,
                related_event=event_ref,
                evidence_type=ev_type,
                extraction_confidence=round(min(1.0, max(0.0, conf if conf <= 1.0 else conf / 100.0)), 2),
                verification_status=status,
            )
        )
        return ev_id

    doc_idx_map = {d.filename: idx for idx, d in enumerate(docs)}

    # Populate structured EvidenceRecords from every finding, survey, party & event
    for d_idx, d in enumerate(docs):
        for fnd in d.findings:
            eid = _add_ev(
                fnd.finding_id, d, d_idx, fnd.page_number,
                fnd.explanation or fnd.extracted_text,
                fnd.field_name, "Discrepancy Audit", "Flagged Finding",
                fnd.calibrated_confidence, fnd.resolution or "pending",
            )
            cat_l = fnd.finding_type.lower()
            if "date" in cat_l:
                rcat, sev = "Title-chain risk", "HIGH"
            elif "survey" in cat_l:
                rcat, sev = "Boundary risk", "CRITICAL"
            elif "spelling" in cat_l:
                rcat, sev = "Ownership risk", "MODERATE"
            elif "ocr" in cat_l:
                rcat, sev = "Evidence reliability risk", "MODERATE"
            else:
                rcat, sev = "Documentation risk", "MODERATE"
            risks.append(
                RiskAssessmentItem(
                    risk_id=f"RSK-{len(risks) + 1:03d}",
                    risk_category=rcat,
                    severity=sev,
                    confidence=round(float(fnd.calibrated_confidence or 0.85), 2),
                    evidence_ids=[eid],
                    evidence_summary=f"{d.filename} p.{fnd.page_number}: {fnd.extracted_text}",
                    explanation=fnd.explanation,
                    potential_impact="May indicate drafting typo, record mismatch, or omitted parcel details requiring verification.",
                    recommended_action=f"Verify '{fnd.field_name}' against certified original copy at Sub-Registrar Office.",
                    responsible_authority="Sub-Registrar Office / Property Advocate",
                    resolution_status=fnd.resolution.title(),
                )
            )

        for sy in d.survey_numbers[:6]:
            _add_ev(
                sy.survey_id, d, d_idx, sy.page_number,
                sy.context_snippet or sy.normalized_number,
                f"Survey {sy.normalized_number}", "Survey Identification", "Property Identifier",
                sy.confidence, "Extracted",
            )

        for cl in d.clauses[:6]:
            _add_ev(
                cl.clause_id, d, d_idx, cl.page_number,
                cl.snippet or cl.explanation,
                cl.clause_type, "Clause Classification", "Legal Clause",
                cl.confidence, "Requires professional review",
            )

    # Cross-document conflicts mapped cleanly
    for cf in base_report.get("cross_findings", []):
        if cf.status.value in {"potential_error", "review"}:
            first_doc_name = next(iter(cf.values_by_document.keys()), docs[0].filename if docs else "")
            d_i = doc_idx_map.get(first_doc_name, 0)
            d_obj = docs[d_i] if docs else None
            ev_id = ""
            if d_obj:
                ev_id = _add_ev(
                    f"CROSS-{cf.identifier_type}", d_obj, d_i, 1,
                    cf.summary, cf.identifier_type, "Cross-Document Comparison", "Cross-Document Variance",
                    cf.confidence, "Requires professional review",
                )
            sev = "HIGH" if "survey" in cf.identifier_type.lower() or "extent" in cf.identifier_type.lower() else "MODERATE"
            rcat = "Boundary risk" if "survey" in cf.identifier_type.lower() or "extent" in cf.identifier_type.lower() else "Ownership risk"
            risks.append(
                RiskAssessmentItem(
                    risk_id=f"RSK-{len(risks) + 1:03d}",
                    risk_category=rcat,
                    severity=sev,
                    confidence=round(float(cf.confidence or 0.88), 2),
                    evidence_ids=[ev_id] if ev_id else [],
                    evidence_summary=cf.summary,
                    explanation=f"Cross-document difference observed for {cf.identifier_type}.",
                    potential_impact="Subdivision split, typographical divergence, or mismatched parcels must be reconciled.",
                    recommended_action=f"Reconcile {cf.identifier_type} across certified deeds, Khata & EC.",
                    responsible_authority="Survey Settlement Dept / Advocate",
                    resolution_status="Pending review",
                )
            )

    # Ensure ALL 12 Risk Categories have explicit transparent evaluation entries (never hidden or guessed low without evidence)
    present_cats = {r.risk_category for r in risks}
    missing_docs = base_report.get("missing_records", [])
    mort_rows = base_report.get("mortgage_rows", [])
    lit_rows = base_report.get("litigation_rows", [])

    if "Encumbrance risk" not in present_cats:
        if any("absent" in str(m.get("Release / Closure Evidence", "")).lower() for m in mort_rows):
            risks.append(
                RiskAssessmentItem(
                    risk_id=f"RSK-{len(risks) + 1:03d}",
                    risk_category="Encumbrance risk",
                    severity="CRITICAL",
                    confidence=0.90,
                    evidence_summary="Mortgage/MODT instrument present without matching registered Release Deed / Bank NOC.",
                    explanation="Uploaded bundle contains charge/mortgage signals without complete discharge proof.",
                    potential_impact="Property may still carry subsisting lender charge or require registered reconveyance.",
                    recommended_action="Obtain registered Release/Reconveyance Deed, CERSAI search & latest Form 15/16 EC.",
                    responsible_authority="Lending Bank / Sub-Registrar Office / CERSAI",
                )
            )
        elif any("ec" in str(m).lower() or "encumbrance" in str(m).lower() for m in missing_docs):
            risks.append(
                RiskAssessmentItem(
                    risk_id=f"RSK-{len(risks) + 1:03d}",
                    risk_category="Encumbrance risk",
                    severity="HIGH",
                    confidence=0.92,
                    evidence_summary="Encumbrance Certificate (15-30 yr Form 15/16) not present in uploaded bundle.",
                    explanation="Encumbrance position cannot be established without a certified Sub-Registrar EC.",
                    potential_impact="Unrecorded or subsequent registered mortgages, liens, or court attachments could exist.",
                    recommended_action="Obtain certified EC from Sub-Registrar for minimum 15-30 years.",
                    responsible_authority="Sub-Registrar Office",
                )
            )

    if "Title-chain risk" not in present_cats and (root_span_years is None or root_span_years < 30 or missing_docs):
        risks.append(
            RiskAssessmentItem(
                risk_id=f"RSK-{len(risks) + 1:03d}",
                risk_category="Title-chain risk",
                severity="HIGH" if any("mother" in m.lower() or "link" in m.lower() for m in missing_docs) else "MODERATE",
                confidence=0.88,
                evidence_summary=f"Documentary span verified from supplied records: {root_span_years or 0} year(s); missing: {len(missing_docs)} checklist class(es).",
                explanation="Prior predecessor link/mother deeds needed to verify full 30-year unbroken flow of title are absent.",
                potential_impact="Chain of title continuity prior to the earliest uploaded deed remains unverified.",
                recommended_action="Collect all prior Mother/Link Deeds covering 30+ years back to root allotment/grant.",
                responsible_authority="Property Legal Counsel / SRO",
            )
        )

    if "Land-classification risk" not in present_cats and prop_conflicts:
        risks.append(
            RiskAssessmentItem(
                risk_id=f"RSK-{len(risks) + 1:03d}",
                risk_category="Land-classification risk",
                severity="HIGH",
                confidence=0.84,
                evidence_summary=" | ".join(prop_conflicts),
                explanation="Agricultural and urban/converted land indicators overlap in uploaded text.",
                potential_impact="Land-use violation or restriction under state Land Reforms / PTCL enactments if unconverted.",
                recommended_action="Verify official DC Conversion Order & latest RTC/Pahani mutation entry.",
                responsible_authority="District Collector / Tahsildar Revenue Dept",
            )
        )

    if "Litigation risk" not in present_cats:
        if lit_rows:
            risks.append(
                RiskAssessmentItem(
                    risk_id=f"RSK-{len(risks) + 1:03d}",
                    risk_category="Litigation risk",
                    severity="HIGH",
                    confidence=0.86,
                    evidence_summary=f"{len(lit_rows)} litigation/restriction clause extract(s) found.",
                    explanation="Document text references litigation, indemnity, or legal dispute terms.",
                    potential_impact="Pending suits, injunctions, or lis pendens may restrict transferability.",
                    recommended_action="Conduct independent eCourts Civil & High Court docket search by party & survey no.",
                    responsible_authority="District / High Court Registry & Advocate",
                )
            )

    # Backfill remaining risk pillars honestly as INFORMATIONAL / requires independent search (never fabricating Low!)
    present_cats = {r.risk_category for r in risks}
    for cat in TWELVE_RISK_CATEGORIES:
        if cat not in present_cats:
            risks.append(
                RiskAssessmentItem(
                    risk_id=f"RSK-{len(risks) + 1:03d}",
                    risk_category=cat,
                    severity="INFORMATIONAL",
                    confidence=0.85,
                    evidence_summary="Reviewed within uploaded bundle; no contradiction surfaced, independent official check required.",
                    explanation=f"Uploaded documents did not surface an explicit conflict under {cat}; documentary review alone does not substitute for official authority verification.",
                    potential_impact="Unassessed external records (official registries/court/planning authorities) remain outside uploaded files.",
                    recommended_action=f"Complete independent verification for {cat} prior to final execution.",
                    responsible_authority="Qualified Property Advocate & Competent Authority",
                    resolution_status="Requires independent verification",
                )
            )

    risks.sort(key=lambda r: (-_SEVERITY_WEIGHT.get(r.severity, 0), r.risk_id))
    return evidence_list, risks


def build_10_section_investigation_report(
    session_res: SessionVerificationResult,
    *,
    lawyer_reviews: Optional[List[LawyerReviewRecord]] = None,
    user_entered_overrides: Optional[Dict[str, str]] = None,
    external_searches: Optional[List[ExternalSearchRecord]] = None,
    override_lat: Optional[float] = None,
    override_lon: Optional[float] = None,
    screening_bands: Optional[ScreeningBands] = None,
    gis_available: bool = True,
) -> Dict[str, Any]:
    """Assemble the canonical 10-Section Property Intelligence & Purchase Decision Report."""
    base = build_21_section_intelligence_report(
        session_res,
        lawyer_reviews=lawyer_reviews,
        user_entered_overrides=user_entered_overrides,
    )
    docs = session_res.documents
    events = base["events"]
    inv_id = f"INV-{uuid.uuid4().hex[:8].upper()}"
    full_text = "\n".join(p.raw_text or "" for d in docs for p in d.pages)
    total_chars = sum(len((p.raw_text or "").strip()) for d in docs for p in d.pages)

    # Forensic document profiles (Section 03)
    forensic_docs: List[ForensicDocumentProfile] = []
    for d in docs:
        d_txt = "\n".join(p.raw_text or "" for p in d.pages)
        mean_ocr = round(sum(p.mean_ocr_confidence for p in d.pages) / max(1, len(d.pages)), 1)
        parties = ", ".join(
            dict.fromkeys(
                f"{e.entity_type}: {e.corrected_value or e.original_value}"
                for e in d.entities
                if e.entity_type in {"Seller", "Buyer", "Previous owner", "Witness"}
            )
        ) or NOT_AVAILABLE
        reg_nos = ", ".join(
            dict.fromkeys(e.corrected_value or e.original_value for e in d.entities if e.entity_type == "Registration number")
        ) or NOT_AVAILABLE
        dates_d = [e.corrected_value or e.original_value for e in d.entities if "date" in e.entity_type.lower()]
        forensic_docs.append(
            ForensicDocumentProfile(
                doc_id=d.doc_id,
                filename=d.filename,
                category=d.selected_category,
                detected_category=d.detected_category,
                language=d.primary_language,
                page_count=d.page_count,
                provenance_classification=_infer_document_provenance(d, d_txt),
                execution_date=dates_d[0] if dates_d else NOT_AVAILABLE,
                registration_date=dates_d[1] if len(dates_d) > 1 else NOT_AVAILABLE,
                registration_number=reg_nos,
                parties_summary=parties[:180],
                extraction_status="Processed (Text Extracted)" if len(d_txt.strip()) > 30 else "Limited / Scanned Text",
                mean_ocr_confidence=mean_ocr,
                illegibility_indicator="Low confidence regions present" if mean_ocr < 70 else "Clear / Legible",
                completeness_note="Complete pages sequenced" if d.page_count >= 1 else "Incomplete",
                sha256_hex=d.integrity.sha256_hex if d.integrity else "",
            )
        )

    # Entity profiles (Section 04) — NEVER merging separate individuals strictly by similarity!
    entities_profiles: List[EntityProfile] = []
    seen_exact: Dict[tuple, EntityProfile] = {}
    for d in docs:
        for e in d.entities:
            nm = (e.corrected_value or e.original_value or "").strip()
            if not nm:
                continue
            et_l = e.entity_type.lower()
            if any(k in et_l for k in ("buyer", "seller", "previous", "witness", "owner", "officer")):
                rg = "Individual / Party"
            elif any(k in et_l for k in ("bank", "lender", "authority", "court", "sro")):
                rg = "Organization / Authority"
            else:
                continue
            key = (nm, e.entity_type)
            if key not in seen_exact:
                ep = EntityProfile(
                    entity_id=f"ENT-{len(entities_profiles) + 1:03d}",
                    name=nm,
                    role=e.entity_type,
                    role_group=rg,
                    source_documents=[d.filename],
                    pages=[e.page_number],
                    transaction_context=e.context_snippet[:140] if e.context_snippet else d.selected_category,
                    confidence=round(float(e.confidence) / 100.0 if e.confidence > 1 else float(e.confidence), 2),
                )
                seen_exact[key] = ep
                entities_profiles.append(ep)
            else:
                if d.filename not in seen_exact[key].source_documents:
                    seen_exact[key].source_documents.append(d.filename)
                if e.page_number not in seen_exact[key].pages:
                    seen_exact[key].pages.append(e.page_number)

    # Root of Title & Chronology span (Sections 06 & 07)
    parsed_years = []
    for ev in events:
        sk = str(ev.get("sort_key", ""))
        if len(sk) >= 4 and sk[:4].isdigit() and not sk.startswith("9999"):
            parsed_years.append(int(sk[:4]))
    min_yr = min(parsed_years) if parsed_years else None
    max_yr = max(parsed_years) if parsed_years else None
    span_yrs = (max_yr - min_yr) if (min_yr and max_yr) else None
    earliest_ev = next((e for e in events if not str(e.get("sort_key", "")).startswith("9999")), events[0] if events else None)

    prop_type, prop_conflicts = _classify_property_type(docs, full_text)
    state_regime = _detect_state_revenue_regime(full_text)
    evidence_records, risk_items = _build_evidence_and_twelve_risks(docs, base, prop_conflicts, span_yrs)

    # Chain-of-title structured events
    chain_events: List[ChainOfTitleEvent] = [
        ChainOfTitleEvent(
            event_id=e["event_id"],
            sort_key=e["sort_key"],
            previous_party=base["executive_summary"]["sellers_previous"] if "sale" in e["event_category"].lower() else NOT_AVAILABLE,
            new_party=e["involved_parties"],
            transaction_type=e["event_category"],
            execution_date=e["event_date"],
            registration_date=e["event_date"] if "reg" in e["event_date_type"].lower() else NOT_AVAILABLE,
            document_number=e.get("connected_events", "-"),
            property_extent=next((r["Value"] for r in base["property_identity_profile"] if r["Field"] == "Extent / Area"), NOT_AVAILABLE),
            consideration=base["executive_summary"].get("consideration_amount", NOT_AVAILABLE),
            supporting_document=e["source_document"],
            page_number=e["source_page"],
            verification_status=e["verification_status"],
            notes=e["description"],
        )
        for e in events
    ]

    # Deterministic Investigation Outcome (Section 25)
    missing_recs = base["missing_records"]
    crit_high = sum(1 for r in risk_items if r.severity in {"CRITICAL", "HIGH"})
    if total_chars < 30 or not docs:
        outcome = INVESTIGATION_OUTCOMES[3]
    elif len(missing_recs) >= 3 or any(r.severity == "CRITICAL" for r in risk_items):
        outcome = INVESTIGATION_OUTCOMES[2]
    elif crit_high > 0 or base["executive_summary"]["unresolved_discrepancies"] > 0:
        outcome = INVESTIGATION_OUTCOMES[1]
    else:
        outcome = INVESTIGATION_OUTCOMES[0]

    # External searches ledger (Part 4 — strictly honest)
    ext_records = external_searches or [
        ExternalSearchRecord(
            source_authority="State Registration / Kaveri / Sub-Registrar Encumbrance Portal",
            property_identifiers_used=base["executive_summary"]["property_identity"],
            retrieval_status="Uploaded-document evidence only",
        ),
        ExternalSearchRecord(
            source_authority="State Land & Revenue Portal (Bhoomi RTC / Municipal e-Khata)",
            property_identifiers_used=base["executive_summary"]["property_identity"],
            retrieval_status="Requires manual verification",
        ),
        ExternalSearchRecord(
            source_authority="eCourts District & High Court Litigation Registry",
            property_identifiers_used=base["executive_summary"]["owners_buyers"],
            retrieval_status="Not searched",
        ),
    ]

    # Helpers for domain signals in Sections 09, 10, 14, 17, 19, 20
    tl = full_text.lower()
    succ_hits = [k for k in ("death certificate", "legal heir", "will", "probate", "partition", "settlement", "release", "relinquishment", "ವಿಭಾಗ") if k in tl]
    auth_hits = [k for k in ("power of attorney", "gpa", "spa", "authorized", "resolution", "guardian") if k in tl]
    govt_hits = [k for k in ("acquisition", "government land", "gomal", "kharab", "assigned land", "ptcl", "conversion pending", "b-khata", "ದರಖಾಸ್ತು") if k in tl]
    zoning_hits = [k for k in ("conversion", "non-agricultural", "zoning", "layout approval", "cda", "bda", "bmrda", "occupancy", "completion certificate", "rera", "ಭೂಪರಿವರ್ತನೆ") if k in tl]

    temporal_res = run_temporal_and_contradiction_analysis(session_res)
    geospatial_res = evaluate_geospatial_intelligence(
        session_res,
        override_lat=override_lat,
        override_lon=override_lon,
        bands=screening_bands,
        gis_available=gis_available,
    )
    suitability = compute_property_suitability(
        session_res,
        temporal_res=temporal_res,
        geospatial_res=geospatial_res,
        cross_findings=base["cross_findings"],
        missing_records=missing_recs,
    )

    missing_doc_matrix = [
        {
            "Document Recommended": m,
            "Why It Matters": "Establishes prior ownership transfer, continuous encumbrance status, or current tax assessment.",
            "Related Finding": "Missing Recommended Support",
            "Potential Risk": "Gap in documentary history or unverified statutory charges.",
            "Suggested Authority": "Sub-Registrar Office / Municipal Revenue / Planning Authority",
            "Essential to Resolve Uncertainty?": "Recommended (verified basis depends on property type)",
        }
        for m in missing_recs
    ]

    ex = base["executive_summary"]
    generated_date = base["generated_at_utc"]

    # Enriched Forensics table rows (Section 02 — includes vision quality, stamp/seal/signature detection, alteration screening)
    forensic_rows: List[Dict[str, Any]] = []
    for fd, d in zip(forensic_docs, docs):
        q_scores = [p.vision.quality_score for p in d.pages if p.vision]
        stamps = sum(sum(1 for r in (p.vision.regions if p.vision else []) if r.region_type in {"stamp", "seal"}) for p in d.pages)
        sigs = sum(sum(1 for r in (p.vision.regions if p.vision else []) if r.region_type == "signature") for p in d.pages)
        dup_flag = any(p.vision and p.vision.duplicate_of_page is not None for p in d.pages)
        tamper_note = (
            "Visual anomaly/low-contrast regions noted (visual screening only — NOT proof of forgery)"
            if any(p.vision and p.vision.is_low_quality for p in d.pages)
            else "No gross pixel alteration flagged by local screening (not visual authenticity proof)"
        )
        forensic_rows.append(
            {
                "Document": fd.filename,
                "Detected Category": fd.detected_category,
                "Language": fd.language,
                "Pages": fd.page_count,
                "Reg. Number": fd.registration_number,
                "Exec / Reg Dates": f"{fd.execution_date} / {fd.registration_date}",
                "OCR Confidence": f"{fd.mean_ocr_confidence}%",
                "Vision Quality": f"{round(sum(q_scores) / len(q_scores), 1) if q_scores else 0.0}/100",
                "Stamps / Seals": stamps,
                "Signatures": sigs,
                "Duplicate Page": "Yes" if dup_flag else "No",
                "SHA-256 Prefix": fd.sha256_hex[:14] + "..." if fd.sha256_hex else "-",
                "Screening Note": tamper_note,
            }
        )

    # Boundary & Survey table (Section 07)
    boundary_rows = [
        r for r in base["property_identity_profile"]
        if any(k in r["Field"] for k in ("Survey", "Extent", "Boundary", "Village", "Taluk", "District"))
    ]

    # Consolidated Temporal & Cross-Doc warnings
    temporal_anomalies = temporal_res.get("anomalies", [])
    coords = geospatial_res["coordinates"]
    coord_summary = (
        f"Latitude {coords['lat']}, Longitude {coords['lon']} (Status: {coords['validation_status']}, Source: {coords['source_document']} p.{coords['page_number']})"
        if coords.get("found")
        else f"Status: {coords['validation_status']} — {coords.get('warning', 'Coordinates absent')}"
    )

    geo_table = [
        {
            "feature_name": g["feature_name"],
            "distance_meters": g["distance_meters"] if g["distance_meters"] is not None else "N/A",
            "source_dataset": g["source_dataset"],
            "dataset_update_date": g["dataset_update_date"],
            "verification_status": g["verification_status"],
            "risk_relevance": g["risk_relevance"],
            "applicable_regulation_if_verified": g["applicable_regulation_if_verified"],
            "required_next_action": g["required_next_action"],
        }
        for g in geospatial_res.get("geospatial_findings", [])
    ]

    advocate_checklist = [
        "Verify original Mother Deeds (30+ yr root of title) and registered Sale/Gift/Partition deeds at Sub-Registrar (Kaveri).",
        "Obtain Advocate-certified Form 15 / Form 16 Encumbrance Certificate directly from SRO up to closing date.",
        "Confirm official Khata (A-Khata / e-Swathu Form 9-11A) and Bhoomi RTC/Pahani + Mutation (MR) entries.",
        "Run independent Civil & High Court litigation search on eCourts by seller/prior-owner names & survey numbers.",
        "Commission licensed land surveyor to measure plot dimensions against Village Map, Tippani & FMB sketch.",
    ]

    # Enriched Section 08 Litigation, Disputes, Court Notices & Historical Conflict Analysis
    sec8_rows: List[Dict[str, Any]] = []
    seen_lit = set()
    for lr in base["litigation_rows"]:
        sig = (lr["Document"], lr["Page"], lr["Clause Type"])
        if sig not in seen_lit:
            seen_lit.add(sig)
            is_active = any(k in lr["Clause Type"].lower() for k in ("litigation", "suit", "injunction", "stay", "acquisition", "notice"))
            sec8_rows.append(
                {
                    "Source Document": lr["Document"],
                    "Page": lr["Page"],
                    "Dispute / Risk Category": lr["Clause Type"],
                    "Severity": "CRITICAL" if is_active else "MODERATE",
                    "Extracted Reference": lr["Extract"],
                    "Verification Status": "Action Required — eCourts / Advocate Docket Check" if is_active else "Clause Flagged — Verify Compliance",
                }
            )
    _sec8_page_pat = re.compile(
        r"(?i)\b(?:pending\s+(?:o\.?s\.?|civil\s+suit|suit|litigation|case)|o\.?s\.?\s*no\.?\s*\d+/\d+|"
        r"w\.?p\.?\s*no\.?\s*\d+/\d+|status\s+quo|injunction|stay\s+order|lis\s+pendens|demolition\s+notice|"
        r"encroachment\s+notice|attachment\s+order|caveat\s+petition|partition\s+suit)\b"
    )
    for d in docs:
        for pg in d.pages:
            txt = pg.raw_text or ""
            for m in _sec8_page_pat.finditer(txt):
                ctx = re.sub(r"\s+", " ", txt[max(0, m.start() - 40) : min(len(txt), m.end() + 90)]).strip()
                if any(neg in ctx.lower() for neg in ("free from all", "no pending", "without any suit")):
                    continue
                if any(
                    r["Source Document"] == d.filename
                    and r["Page"] == pg.page_number
                    and m.group(0).lower() in str(r["Extracted Reference"]).lower()
                    for r in sec8_rows
                ):
                    continue
                sig = (d.filename, pg.page_number, m.group(0).lower())
                if sig in seen_lit:
                    continue
                seen_lit.add(sig)
                sec8_rows.append(
                    {
                        "Source Document": d.filename,
                        "Page": pg.page_number,
                        "Dispute / Risk Category": f"Detected Litigation / Notice ({m.group(0)})",
                        "Severity": "CRITICAL",
                        "Extracted Reference": ctx[:200],
                        "Verification Status": "Unresolved Active Dispute Reference — Verify Court Docket",
                    }
                )
    for a in temporal_anomalies:
        if a["anomaly_type"] in {"inconsistent_parties", "missing_transactions", "impossible_date_sequences", "conflicting_survey_numbers", "missing_mortgage_releases"}:
            sec8_rows.append(
                {
                    "Source Document": ", ".join(a.get("source_documents", [])) or "Cross-Document",
                    "Page": "-",
                    "Dispute / Risk Category": f"Historical Conflict ({a['anomaly_type'].replace('_', ' ').title()})",
                    "Severity": a.get("severity", "HIGH"),
                    "Extracted Reference": a.get("summary", ""),
                    "Verification Status": "Historical Discrepancy Requiring Advocate Resolution",
                }
            )
    has_active_disputes = any(r["Severity"] == "CRITICAL" for r in sec8_rows)
    sec8_court_matrix = [
        {
            "Source Document": "Civil Court Registry (eCourts)",
            "Page": "-",
            "Dispute / Risk Category": "Original Suits (O.S.), Partition Suits & Injunctions",
            "Severity": "CRITICAL" if has_active_disputes else "MANDATORY CHECK",
            "Extracted Reference": "Search by Seller, Prior Owners (30 yrs) & Survey No.",
            "Verification Status": "Dispute Found in Docs — Immediate Docket Check" if has_active_disputes else "Not Searched Online — Mandatory Advocate Search",
        },
        {
            "Source Document": "High Court CIS / Appeals Index",
            "Page": "-",
            "Dispute / Risk Category": "Writ Petitions (W.P.) / Regular Appeals / Stay Orders",
            "Severity": "MANDATORY CHECK",
            "Extracted Reference": "Search High Court portal against Survey/Village & Parties.",
            "Verification Status": "Not Searched Online — Mandatory Advocate Search",
        },
        {
            "Source Document": "Revenue / PTCL / Acquisition Index",
            "Page": "-",
            "Dispute / Risk Category": "Tahsildar / Assistant Commissioner / KIADB / BDA Acquisition",
            "Severity": "MANDATORY CHECK",
            "Extracted Reference": "Verify Section 4(1)/6(1) notifications & KLR dispute registers.",
            "Verification Status": "Uploaded Text Only — Official Revenue Search Required",
        },
        {
            "Source Document": "Sub-Registrar Book-II & DRT Index",
            "Page": "-",
            "Dispute / Risk Category": "Court Attachment Orders & Bank Recovery Proceedings",
            "Severity": "MANDATORY CHECK",
            "Extracted Reference": "Verify Form 15 EC & DRT recovery certificates against Seller.",
            "Verification Status": "Uploaded Text Only — Certified SRO Search Required",
        },
    ]
    sec8_table_rows = sec8_rows + sec8_court_matrix
    sec8_warnings = list(
        dict.fromkeys(
            [f"{ov['reason']} ({ov['source']})" for ov in suitability["critical_overrides"] if ov["code"] == "ACTIVE_LITIGATION_NOTICE"]
            + [
                f"[{r['Dispute / Risk Category']}] {r['Extracted Reference']} ({r['Source Document']} p.{r['Page']})"
                for r in sec8_rows
                if r["Severity"] == "CRITICAL"
            ]
        )
    )

    # STRICT CANONICAL 10 SECTIONS (Part 2 — Do not create additional numbered report sections)
    sections_10: List[DossierSectionContent] = [
        DossierSectionContent(
            section_number=1,
            code="SEC-01",
            title="SECTION 01 — EXECUTIVE PROPERTY INTELLIGENCE",
            summary=(
                f"**Investigation ID:** `{inv_id}` | **Generated:** `{generated_date}` | "
                f"**Property Classification:** {prop_type} | **Survey / ID:** {ex['property_identity']} | "
                f"**Suitability Score:** **{suitability['suitability_score']}/100** | "
                f"**Purchase Recommendation:** **{suitability['recommendation']}** | "
                f"**Evidence Coverage:** {suitability['evidence_coverage_pct']}% | "
                f"**Investigation Status:** {outcome}."
            ),
            key_points=[
                f"Positive Findings: {'; '.join(suitability['positive_findings']) or 'None confirmed yet.'}",
                f"Material Negative Findings: {'; '.join(suitability['negative_findings']) or 'None detected inside uploaded pages.'}",
                f"Immediate Buyer Action: {suitability['conditions_before_token'][0]}",
            ],
            table_rows=[
                {"Metric": "Suitability Score", "Value": f"{suitability['suitability_score']}/100"},
                {"Metric": "Recommendation", "Value": suitability["recommendation"]},
                {"Metric": "Evidence Coverage", "Value": f"{suitability['evidence_coverage_pct']}%"},
                {"Metric": "Documents Processed", "Value": f"{len(docs)} doc(s) / {sum(d.page_count for d in docs)} page(s)"},
                {"Metric": "Critical Alerts", "Value": str(suitability["critical_alerts_count"])},
                {"Metric": "Missing Recommended Records", "Value": str(len(missing_recs))},
            ],
            warnings=[f"[CRITICAL] {ov['reason']}" for ov in suitability["critical_overrides"]],
        ),
        DossierSectionContent(
            section_number=2,
            code="SEC-02",
            title="SECTION 02 — DOCUMENT FORENSICS AND AUTHENTICITY ASSESSMENT",
            summary=(
                f"Forensic intake reviewed {len(docs)} uploaded record(s) ({sum(d.page_count for d in docs)} page(s)) "
                "across document classification, registration references, OCR quality, missing pages, duplicate checksums/dHash, "
                "HSV stamp/seal/signature-region screening, and visual quality. "
                "**Important:** Visual screening NEVER declares forgery or certifies stamp/signature authenticity."
            ),
            key_points=[
                f"{fd.filename}: Detected '{fd.detected_category}' ({fd.language}) · Reg No: {fd.registration_number} · OCR: {fd.mean_ocr_confidence}% · SHA-256: {fd.sha256_hex[:12]}..."
                for fd in forensic_docs
            ],
            table_rows=forensic_rows,
            warnings=[a["summary"] for a in temporal_anomalies if a["anomaly_type"] == "duplicate_ownership_claims"],
        ),
        DossierSectionContent(
            section_number=3,
            code="SEC-03",
            title="SECTION 03 — OWNERSHIP, TITLE CHAIN AND LEGAL VALIDITY",
            summary=(
                f"Root span across uploaded records: {f'{span_yrs} year(s) ({min_yr} to {max_yr})' if span_yrs is not None else 'Insufficient dated predecessor deeds for 30-year chain'}. "
                f"Buyers/Claimants: **{ex['owners_buyers']}** | Sellers/Transferors: **{ex['sellers_previous']}**. "
                f"Succession signals: {', '.join(succ_hits) if succ_hits else 'None'} | "
                f"POA/Transfer Authority terms: {', '.join(auth_hits) if auth_hits else 'None uploaded'}."
            ),
            key_points=[
                f"Seller Identity Consistency: {'Conflict/Discrepancy detected' if any(a['anomaly_type'] == 'inconsistent_parties' for a in temporal_anomalies) else 'Consistent across supplied documents'}",
                f"Chronology Events Reconstructed: {len(chain_events)}",
            ] + [f"[{a['anomaly_type']}] {a['summary']}" for a in temporal_anomalies if a["anomaly_type"] in {"inconsistent_parties", "missing_transactions", "impossible_date_sequences"}],
            table_rows=[ce.model_dump() for ce in chain_events],
            warnings=(["Supplied bundle does not establish a full 30-year unbroken title chain."] if (span_yrs is None or span_yrs < 30) else [])
            + [a["summary"] for a in temporal_anomalies if a["anomaly_type"] in {"inconsistent_parties", "impossible_date_sequences"}],
        ),
        DossierSectionContent(
            section_number=4,
            code="SEC-04",
            title="SECTION 04 — ENCUMBRANCE, FINANCIAL AND LIABILITY INVESTIGATION",
            summary=(
                f"Encumbrance Overview: **{ex['encumbrance_status']}** | Declared Consideration: **{ex['consideration_amount']}**. "
                "Examines Form 15/16 EC entries, Section 58 TPA mortgages, Release/Reconveyance deeds, property tax continuity, and payment terms. "
                "Absence of an uploaded loan deed never proves nil encumbrances without a current SRO Encumbrance Certificate."
            ),
            key_points=[
                a["summary"] for a in temporal_anomalies if a["anomaly_type"] == "missing_mortgage_releases"
            ] or ["Verify CERSAI charge registry and SRO Form 15/16 EC through closing date."],
            table_rows=base["mortgage_rows"] or [
                {"Document": d.filename, "Category": d.selected_category, "Financial / Tax Extract": ex["consideration_amount"]}
                for d in docs
                if any(k in d.selected_category.lower() for k in ("encumbrance", "tax", "mortgage", "sale"))
            ],
            warnings=[a["summary"] for a in temporal_anomalies if a["anomaly_type"] == "missing_mortgage_releases"],
        ),
        DossierSectionContent(
            section_number=5,
            code="SEC-05",
            title="SECTION 05 — GOVERNMENT RECORDS, LAND CLASSIFICATION AND REGULATORY COMPLIANCE",
            summary=(
                f"Applicable Regime: **{state_regime}** | Property Type: **{prop_type}**. "
                "Strictly separates **uploaded document claims** from **verified official government portals** (Bhoomi RTC/Pahani, Mutation, "
                "e-Swathu / BBMP A-B-E Khata, DC Conversion, BDA/BMRDA Layout & Building Approval, OC/CC, RERA). Official registries were NOT queried automatically."
            ),
            key_points=[
                f"Regulatory/Zoning signals in uploaded text: {', '.join(zoning_hits) if zoning_hits else 'No conversion/layout/OC/RERA approvals uploaded'}",
                f"Government/Restriction indicators in text: {', '.join(govt_hits) if govt_hits else 'None extracted (official verification still required)'}",
            ],
            table_rows=base["khata_rows"] + [
                {
                    "Portal": p["portal_name"],
                    "Status": p["verification_status"],
                    "Access": p["access_mode"],
                    "Source URL": p["official_source_url"],
                }
                for p in geospatial_res["government_integrations"]
            ],
            warnings=prop_conflicts + [
                f"{sig['title']} ({sig['source_document']} p.{sig['page_number']})"
                for sig in geospatial_res["document_environmental_signals"]
                if sig["signal_category"] == "govt_land_indicator"
            ],
        ),
        DossierSectionContent(
            section_number=6,
            code="SEC-06",
            title="SECTION 06 — GEOSPATIAL, ENVIRONMENTAL AND LOCATION INTELLIGENCE",
            summary=(
                f"**Coordinate Validation:** {coord_summary}. "
                f"**Dataset:** {geospatial_res['dataset_name']} (Updated {geospatial_res['dataset_update_date']}). "
                "Configurable screening bands flag proximity to lakes, waterbodies, rajakaluve/stormwater drains, sewage infrastructure, "
                "flood zones, and connectivity corridors. A nearby lake is NOT automatic proof of illegality; official FMB/KTCDA survey verification applies."
            ),
            key_points=[
                geospatial_res["screening_disclaimer"],
                coords.get("boundary_disclaimer", ""),
                geospatial_res["coordinate_vs_survey_note"],
            ],
            table_rows=geo_table,
            warnings=([coords["warning"]] if coords.get("warning") else [])
            + [
                f"{sig['title']} ({sig['source_document']} p.{sig['page_number']}) — {sig['verification_status']}"
                for sig in geospatial_res["document_environmental_signals"]
            ],
        ),
        DossierSectionContent(
            section_number=7,
            code="SEC-07",
            title="SECTION 07 — SURVEY, BOUNDARY, ACCESS AND PHYSICAL VERIFICATION",
            summary=(
                f"Normalized Survey/Subdivision Refs: **{ex['property_identity']}**. "
                "Evaluates plot dimensions, North/South/East/West chakbandi boundaries, survey sketches, road access, easements, "
                "encroachment indicators, and coordinate-vs-survey reconciliation. Licensed physical land survey remains mandatory."
            ),
            key_points=[a["summary"] for a in temporal_anomalies if a["anomaly_type"] in {"conflicting_survey_numbers", "conflicting_property_measurements"}]
            or ["Four-side schedule boundaries extracted; confirm on ground via licensed surveyor & Village Map/FMB."],
            table_rows=boundary_rows,
            warnings=[a["summary"] for a in temporal_anomalies if a["anomaly_type"] in {"conflicting_survey_numbers", "conflicting_property_measurements"}],
        ),
        DossierSectionContent(
            section_number=8,
            code="SEC-08",
            title="SECTION 08 — LITIGATION, DISPUTES AND HISTORICAL RISK",
            summary=(
                f"Identified {len(sec8_rows)} litigation, dispute, court-notice, restrictive-covenant, or historical conflict item(s) across uploaded evidence, "
                f"paired with {len(sec8_court_matrix)} mandatory official court & tribunal verification tracks. "
                "**Important:** Absence of litigation references in uploaded documents does NOT indicate that no litigation exists; "
                "independent Civil Court (eCourts), High Court, Revenue Tribunal, and DRT searches remain mandatory."
            ),
            key_points=[
                f"Active Dispute / Litigation Notices Detected: {sum(1 for r in sec8_rows if r['Severity'] == 'CRITICAL')}",
                f"Historical Title / Transaction Conflicts Surfaced: {sum(1 for r in sec8_rows if 'Historical Conflict' in r['Dispute / Risk Category'])}",
                "Independent eCourts Civil & High Court search required across all sellers, predecessor owners (30 yrs), and survey numbers.",
            ],
            table_rows=sec8_table_rows,
            warnings=sec8_warnings,
        ),
        DossierSectionContent(
            section_number=9,
            code="SEC-09",
            title="SECTION 09 — RISK ASSESSMENT, EVIDENCE GAPS AND VERIFICATION CHECKLIST",
            summary=(
                f"Consolidated 12-Category Risk Register ({len(risk_items)} entries) separating Severity from AI Extraction Confidence, "
                f"paired with {len(evidence_records)} exact document+page Evidence Citations and {len(missing_doc_matrix)} missing-evidence items."
            ),
            key_points=base["buyer_questions"] or advocate_checklist,
            table_rows=[r.model_dump() for r in risk_items],
            evidence_ids=[ev.evidence_id for ev in evidence_records],
            warnings=missing_recs,
        ),
        DossierSectionContent(
            section_number=10,
            code="SEC-10",
            title="SECTION 10 — FINAL PURCHASE SUITABILITY AND DECISION INTELLIGENCE",
            summary=(
                f"**FINAL RECOMMENDATION:** **{suitability['recommendation']}** | "
                f"**Suitability Score:** **{suitability['suitability_score']}/100** | "
                f"{suitability['score_calculation_explanation']} "
                "*(Documentary, analytical & geospatial screening report only — NOT a government title certificate or substitute for a qualified property advocate.)*"
            ),
            key_points=[
                "Conditions Before Token Payment: " + "; ".join(suitability["conditions_before_token"]),
                "Conditions Before Registration: " + "; ".join(suitability["conditions_before_registration"]),
            ] + advocate_checklist,
            table_rows=[
                {
                    "Suitability Pillar": k,
                    "Score Awarded": v,
                    "Max Weight": suitability["weights"][k],
                }
                for k, v in suitability["pillar_scores"].items()
            ] + [
                {
                    "Suitability Pillar": f"Deduction · {d['pillar']}",
                    "Score Awarded": f"-{d['points_deducted']}",
                    "Max Weight": d["reason"],
                }
                for d in suitability["deduction_ledger"]
            ],
            warnings=[f"[{ov['code']}] {ov['reason']}" for ov in suitability["critical_overrides"]],
        ),
    ]

    # Cross-section unified search index strictly over Sections 1..10 and Evidence Records
    search_index: List[Dict[str, object]] = []
    for sec in sections_10:
        blob = " ".join([sec.title, sec.summary, *sec.key_points, *sec.warnings]).lower()
        search_index.append({"kind": "Section", "section_number": sec.section_number, "label": sec.title, "blob": blob})
    for ev in evidence_records:
        search_index.append({"kind": "Evidence", "section_number": 9, "label": f"{ev.evidence_id} · {ev.source_document} p.{ev.page_number}", "blob": f"{ev.evidence_id} {ev.exact_passage} {ev.related_entity}".lower()})

    return {
        **base,
        "investigation_id": inv_id,
        "dossier_outcome": outcome,
        "property_classification": prop_type,
        "state_regime": state_regime,
        "root_span_years": span_yrs,
        "forensic_docs": forensic_rows,
        "entity_profiles": [ep.model_dump() for ep in entities_profiles],
        "chain_events": [ce.model_dump() for ce in chain_events],
        "evidence_records": [ev.model_dump() for ev in evidence_records],
        "twelve_risk_items": [r.model_dump() for r in risk_items],
        "external_searches": [es.model_dump() for es in ext_records],
        "missing_doc_matrix": missing_doc_matrix,
        "temporal_analysis": temporal_res,
        "geospatial": geospatial_res,
        "suitability": suitability,
        "advocate_checklist": advocate_checklist,
        "sections": [s.model_dump() for s in sections_10],
        "sections_10": [s.model_dump() for s in sections_10],
        "search_index": search_index,
        "completeness_metrics": {
            "documents_processed": len(docs),
            "pages_analysed": sum(d.page_count for d in docs),
            "entities_identified": len(entities_profiles),
            "events_extracted": len(events),
            "findings_generated": len(base["all_findings"]),
            "evidence_linked": len(evidence_records),
            "unresolved_inconsistencies": ex["unresolved_discrepancies"],
            "informational_unassessed_risks": sum(1 for r in risk_items if r.severity == "INFORMATIONAL"),
            "evidence_coverage_pct": suitability["evidence_coverage_pct"],
            "suitability_score": suitability["suitability_score"],
        },
    }


def build_25_section_investigation_dossier(
    session_res: SessionVerificationResult,
    *,
    lawyer_reviews: Optional[List[LawyerReviewRecord]] = None,
    user_entered_overrides: Optional[Dict[str, str]] = None,
    external_searches: Optional[List[ExternalSearchRecord]] = None,
) -> Dict[str, Any]:
    """Compatibility alias delegating directly to the canonical 10-Section Report Builder."""
    return build_10_section_investigation_report(
        session_res,
        lawyer_reviews=lawyer_reviews,
        user_entered_overrides=user_entered_overrides,
        external_searches=external_searches,
    )
