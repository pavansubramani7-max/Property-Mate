"""Part 1-8 Comprehensive 25-Section Property Investigation Dossier Engine.

Data-first structured builder: constructs validated Pydantic entity, forensic document,
chain-of-title, evidence, external-search, and 12-category risk records BEFORE assembling
all 25 Dossier sections with deterministic investigation outcome determination.
"""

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
from reporting.intelligence_report_engine import NOT_AVAILABLE, build_21_section_intelligence_report
from validation.feasibility_engine import evaluate_property_buy_feasibility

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


def build_25_section_investigation_dossier(
    session_res: SessionVerificationResult,
    *,
    lawyer_reviews: Optional[List[LawyerReviewRecord]] = None,
    user_entered_overrides: Optional[Dict[str, str]] = None,
    external_searches: Optional[List[ExternalSearchRecord]] = None,
) -> Dict[str, Any]:
    """Assemble structured Pydantic entities and all 25 Sections of the Master Investigation Dossier."""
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
    govt_hits = [k for k in ("acquisition", "government grant", "assigned land", "ptcl", "easement", "right of way", "attachment", "ದರಖಾಸ್ತು") if k in tl]
    zoning_hits = [k for k in ("conversion", "non-agricultural", "zoning", "layout approval", "cda", "bda", "bmda", "ಭೂಪರಿವರ್ತನೆ") if k in tl]
    bldg_hits = [k for k in ("sanctioned plan", "commencement certificate", "completion certificate", "occupancy certificate", "rera", "fire noc", "association") if k in tl]

    missing_doc_matrix = [
        {
            "Document Recommended": m,
            "Why It Matters": "Establishes prior ownership transfer, continuous encumbrance status, or current tax assessment.",
            "Related Finding": "Missing Recommended Support",
            "Potential Risk": "Gap in documentary history or unverified statutory charges.",
            "Suggested Authority": "Sub-Registrar Office / Municipal Revenue Office",
            "Essential to Resolve Uncertainty?": "Recommended (verified basis depends on property type)",
        }
        for m in missing_recs
    ]

    ex = base["executive_summary"]
    sections: List[DossierSectionContent] = [
        DossierSectionContent(
            section_number=1, code="SEC-01", title="SECTION 01 — EXECUTIVE INTELLIGENCE SUMMARY",
            summary=f"Investigation `{inv_id}` analysed {len(docs)} uploaded document(s) ({sum(d.page_count for d in docs)} pages). {ex['narrative']}",
            key_points=[
                f"Investigation ID: {inv_id} | Scope: {len(docs)} document(s)",
                f"Property Identification: {ex['property_identity']}",
                f"Chronology Events: {ex['historical_events_count']} | Critical/High Risk Flags: {crit_high}",
                f"Outcome Classification: {outcome}",
            ],
            warnings=[f"{len(missing_recs)} recommended record(s) absent from uploaded bundle."] if missing_recs else [],
        ),
        DossierSectionContent(
            section_number=2, code="SEC-02", title="SECTION 02 — PROPERTY IDENTITY INTELLIGENCE",
            summary="17-attribute property identity profile comparing Survey, Subdivision, Village, Taluk, District, Extent, Boundaries, Municipal PID & Registration references across all files.",
            table_rows=base["property_identity_profile"],
            warnings=[cf.summary for cf in base["cross_findings"] if cf.status.value in {"potential_error", "review"}],
        ),
        DossierSectionContent(
            section_number=3, code="SEC-03", title="SECTION 03 — DOCUMENT INVENTORY AND FORENSIC ANALYSIS",
            summary="Forensic intake inventory distinguishing digital extracts, scanned copies, photocopies & unknown provenance. Text extraction does NOT certify document authenticity.",
            table_rows=[fd.model_dump() for fd in forensic_docs],
        ),
        DossierSectionContent(
            section_number=4, code="SEC-04", title="SECTION 04 — PARTY AND ENTITY INTELLIGENCE",
            summary=f"Identified {len(entities_profiles)} role-linked party/authority occurrence(s) across documents without merging distinct individuals by similarity.",
            table_rows=[ep.model_dump() for ep in entities_profiles],
        ),
        DossierSectionContent(
            section_number=5, code="SEC-05", title="SECTION 05 — PROPERTY CLASSIFICATION",
            summary=f"Detected Property Classification: **{prop_type}**.",
            key_points=prop_conflicts or ["No conflicting property-type classification signals detected in uploaded records."],
            warnings=prop_conflicts,
        ),
        DossierSectionContent(
            section_number=6, code="SEC-06", title="SECTION 06 — ROOT OF TITLE INVESTIGATION",
            summary=(
                f"Earliest dated record identified: **{earliest_ev['event_date']}** ({earliest_ev['event_category']} in `{earliest_ev['source_document']}`). "
                f"Supported documentary search span: **{span_yrs} year(s) ({min_yr} to {max_yr})**."
                if earliest_ev and span_yrs is not None
                else "Insufficient multi-year historical deeds to establish a 30-year root of title."
            ),
            warnings=["Supplied records do NOT cover a full 30-year unbroken chain of certified original deeds."] if (span_yrs is None or span_yrs < 30) else [],
        ),
        DossierSectionContent(
            section_number=7, code="SEC-07", title="SECTION 07 — CHAIN OF TITLE ANALYSIS",
            summary=f"Constructed {len(chain_events)} chronological transfer/link event(s) ordered earliest to latest.",
            table_rows=[ce.model_dump() for ce in chain_events],
        ),
        DossierSectionContent(
            section_number=8, code="SEC-08", title="SECTION 08 — OWNERSHIP INTELLIGENCE",
            summary=f"Current Named Claimants/Buyers: **{ex['owners_buyers']}** | Prior Sellers/Transferors: **{ex['sellers_previous']}**. Note: Municipal Khata/Mutation records remain revenue assessments and NEVER prove clear legal title.",
        ),
        DossierSectionContent(
            section_number=9, code="SEC-09", title="SECTION 09 — SUCCESSION AND INHERITANCE INTELLIGENCE",
            summary=(
                f"Detected succession/partition signals in documents: {', '.join(succ_hits)}. Legal heirship rights cannot be determined solely from document recitals."
                if succ_hits else "No Death Certificate, Legal Heir Certificate, Will, or Probate instruments detected in uploaded documents."
            ),
            warnings=["Confirm family-tree & non-claim affidavits if title flows through prior partition or inheritance."] if succ_hits else [],
        ),
        DossierSectionContent(
            section_number=10, code="SEC-10", title="SECTION 10 — AUTHORITY AND TRANSFER VALIDITY REVIEW",
            summary=(
                f"Representative/GPA/Board authority terms found: {', '.join(auth_hits)}. Verify live validity and non-revocation of any Power of Attorney."
                if auth_hits else "No GPA/SPA/Company Board Resolution instruments supplied; transactions appear executed by named principals or authority records were omitted."
            ),
        ),
        DossierSectionContent(
            section_number=11, code="SEC-11", title="SECTION 11 — TRANSACTION INTELLIGENCE",
            summary=f"Consolidated transaction register across {len(docs)} record(s).",
            table_rows=[ce.model_dump() for ce in chain_events],
        ),
        DossierSectionContent(
            section_number=12, code="SEC-12", title="SECTION 12 — FINANCIAL INTELLIGENCE",
            summary=f"Declared Consideration / Financial References extracted: **{ex['consideration_amount']}**. Note: Declared deed values are distinct from independently verified market valuations.",
        ),
        DossierSectionContent(
            section_number=13, code="SEC-13", title="SECTION 13 — ENCUMBRANCE INTELLIGENCE",
            summary=f"Encumbrance Overview: {ex['encumbrance_status']}. Absence of a mortgage deed in supplied files does NOT confirm freedom from encumbrances without a certified EC.",
            table_rows=base["mortgage_rows"],
        ),
        DossierSectionContent(
            section_number=14, code="SEC-14", title="SECTION 14 — TAX AND STATUTORY DUES",
            summary="Tax payment receipts and municipal assessment extracts reviewed below. Missing consecutive tax years require up-to-date municipal receipts & no-dues confirmation.",
            table_rows=[e for e in events if "tax" in e["event_category"].lower() or "khata" in e["event_category"].lower()],
        ),
        DossierSectionContent(
            section_number=15, code="SEC-15", title="SECTION 15 — FINANCIAL OBLIGATION INTELLIGENCE",
            summary=(
                "Lender/charge obligations extracted in Section 13 require written Bank Closure/NOC & registered Reconveyance verification."
                if base["mortgage_rows"] else "No active loan/lender statements uploaded; verify via CERSAI & certified EC."
            ),
        ),
        DossierSectionContent(
            section_number=16, code="SEC-16", title="SECTION 16 — LITIGATION AND DISPUTE INTELLIGENCE",
            summary="Extracted court/dispute/indemnity notices from supplied pages. Note: Uploaded records are separate from live eCourts docket searches.",
            table_rows=base["litigation_rows"],
        ),
        DossierSectionContent(
            section_number=17, code="SEC-17", title="SECTION 17 — GOVERNMENT AND RESTRICTION INTELLIGENCE",
            summary=(
                f"Statutory/restriction terms noted: {', '.join(govt_hits)}."
                if govt_hits else "No explicit land acquisition, PTCL grant, or government attachment notice extracted in uploaded text; statutory authority checks remain mandatory."
            ),
        ),
        DossierSectionContent(
            section_number=18, code="SEC-18", title="SECTION 18 — REVENUE AND LAND-RECORD INTELLIGENCE",
            summary=f"Applicable Jurisdiction Regime: **{state_regime}**.",
            table_rows=base["khata_rows"],
        ),
        DossierSectionContent(
            section_number=19, code="SEC-19", title="SECTION 19 — LAND-USE AND ZONING INTELLIGENCE",
            summary=(
                f"Detected conversion/zoning keywords: {', '.join(zoning_hits)}. Verify issuance authenticity with Planning Authority / DC Office."
                if zoning_hits else "No standalone DC Conversion Order or CDP Zoning Certificate was uploaded in this bundle."
            ),
        ),
        DossierSectionContent(
            section_number=20, code="SEC-20", title="SECTION 20 — BUILDING AND REGULATORY APPROVAL INTELLIGENCE",
            summary=(
                f"Regulatory keywords referenced: {', '.join(bldg_hits)}."
                if bldg_hits else "Sanctioned Building Plan, CC, OC, Fire NOC, and RERA approvals were not supplied in the uploaded set (verify applicability by property type)."
            ),
        ),
        DossierSectionContent(
            section_number=21, code="SEC-21", title="SECTION 21 — SURVEY, BOUNDARY AND ACCESS INTELLIGENCE",
            summary=f"Normalized Survey Nos.: **{ex['property_identity']}**. Documentary comparison cannot substitute for an independent physical land survey and access-road inspection.",
            table_rows=[r for r in base["property_identity_profile"] if "Boundary" in r["Field"] or "Survey" in r["Field"] or "Extent" in r["Field"]],
        ),
        DossierSectionContent(
            section_number=22, code="SEC-22", title="SECTION 22 — EVIDENCE INTELLIGENCE",
            summary=f"{len(evidence_records)} traceable source-linked Evidence Record(s) anchored to document IDs and page numbers.",
            table_rows=[ev.model_dump() for ev in evidence_records[:50]],
            evidence_ids=[ev.evidence_id for ev in evidence_records],
        ),
        DossierSectionContent(
            section_number=23, code="SEC-23", title="SECTION 23 — INCONSISTENCY AND ANOMALY INTELLIGENCE",
            summary=f"Detected {len(base['all_findings'])} page-level flag(s) and {sum(1 for cf in base['cross_findings'] if cf.status.value in {'potential_error', 'review'})} cross-document difference(s). Anomalies highlight verification points, never unproven fraud claims.",
            table_rows=base["all_findings"],
        ),
        DossierSectionContent(
            section_number=24, code="SEC-24", title="SECTION 24 — RISK INTELLIGENCE ENGINE (12 CATEGORIES)",
            summary="12-Category Risk Assessment explicitly separating Severity Level (CRITICAL/HIGH/MODERATE/LOW/INFORMATIONAL) from AI Extraction Confidence.",
            table_rows=[r.model_dump() for r in risk_items],
        ),
        DossierSectionContent(
            section_number=25, code="SEC-25", title="SECTION 25 — MISSING DOCUMENT INTELLIGENCE",
            summary=(
                f"{len(missing_doc_matrix)} recommended record(s) not present in uploaded bundle. Absence indicates documentary scope limits, not necessarily legal invalidity."
                if missing_doc_matrix else "Core documentary categories appear represented; verify certified originals prior to closing."
            ),
            table_rows=missing_doc_matrix,
        ),
        DossierSectionContent(
            section_number=26, code="SEC-26", title="SECTION 26 — EXTERNAL RECORD VERIFICATION",
            summary="Separation of Uploaded-Document Evidence from Independent Government Portal Records. External official registries were NOT scraped automatically.",
            table_rows=[es.model_dump() for es in ext_records],
        ),
        DossierSectionContent(
            section_number=27, code="SEC-27", title="SECTION 27 — FINAL PROPERTY INTELLIGENCE ASSESSMENT",
            summary=f"**OUTCOME:** {outcome} *(Documentary review summary only — NOT a certificate of legal title or ownership.)*",
            key_points=base["buyer_questions"] or ["Obtain certified copies of prior link deeds, 15-30 yr EC, latest tax receipt, and physical land survey measurement."],
            warnings=missing_recs,
        ),
    ]

    # Cross-section unified search index across all 27 sections
    search_index: List[Dict[str, object]] = []
    for sec in sections:
        blob = " ".join([sec.title, sec.summary, *sec.key_points, *sec.warnings]).lower()
        search_index.append({"kind": "Section", "section_number": sec.section_number, "label": sec.title, "blob": blob})
    for ev in evidence_records:
        search_index.append({"kind": "Evidence", "section_number": 22, "label": f"{ev.evidence_id} · {ev.source_document} p.{ev.page_number}", "blob": f"{ev.evidence_id} {ev.exact_passage} {ev.related_entity}".lower()})

    feasibility = evaluate_property_buy_feasibility(session_res)
    coords = feasibility["coordinates"]
    coord_text = (
        f"Latitude `{coords['lat']}`, Longitude `{coords['lon']}` ({coords['provenance']})"
        if coords.get("found")
        else "No latitude/longitude coordinates detected in supplied pages (enter manually on Map tab to probe lake & drain buffers)."
    )

    sections_7: List[DossierSectionContent] = [
        DossierSectionContent(
            section_number=1,
            code="M-01",
            title="1. Executive Buy-Feasibility Verdict & Decision",
            summary=(
                f"**Buy-Feasibility Score: {feasibility['buy_score']}/100 ({feasibility['verdict_band']})** — "
                f"{feasibility['verdict']}. Analysed {len(docs)} document(s) ({sum(d.page_count for d in docs)} pages); "
                f"Dossier Classification: `{outcome}`."
            ),
            key_points=[
                f"{k}: {v}/100" for k, v in feasibility["sub_scores"].items()
            ] + [f"ML Document Classifier Mean Confidence: {round(feasibility['ml_model_confidence'] * 100, 1)}%"],
            warnings=[f"[{a['severity']}] {a['title']}" for a in feasibility["alerts"][:6]],
        ),
        DossierSectionContent(
            section_number=2,
            code="M-02",
            title="2. Geospatial Location, Lake & Stormwater Drain Safety",
            summary=(
                f"**Coordinates:** {coord_text}. "
                f"Lake Alert: **{'ACTIVE' if feasibility['lake_alert_active'] else 'CLEAR'}** | "
                f"Sewage/Drain Alert: **{'ACTIVE' if feasibility['drain_alert_active'] else 'CLEAR'}** | "
                f"Govt/Khata Alert: **{'ACTIVE' if feasibility['govt_alert_active'] else 'CLEAR'}**."
            ),
            key_points=[
                f"{wf['name']} ({wf['kind'].title()}): {wf['distance_meters']}m away (Alert radius <= {wf['buffer_alert_m']}m)"
                for wf in feasibility["nearest_water_features"][:4]
            ] or ["Add Lat/Lon coordinates on the Property Map tab to compute exact lake & stormwater drain buffer distances."],
            table_rows=base["property_identity_profile"],
            warnings=[a["message"] for a in feasibility["alerts"] if "LAKE" in a["category"] or "DRAIN" in a["category"]],
        ),
        DossierSectionContent(
            section_number=3,
            code="M-03",
            title="3. Ownership, Root of Title & Chronological Chain",
            summary=(
                f"Property Type: **{prop_type}** | Current Claimants/Buyers: **{ex['owners_buyers']}** | "
                f"Sellers/Prior Holders: **{ex['sellers_previous']}**. "
                + (
                    f"Root span across uploaded records: **{span_yrs} year(s) ({min_yr}–{max_yr})**."
                    if span_yrs is not None else "Insufficient historical link deeds for a 30-year chain."
                )
            ),
            key_points=sections[8].warnings + sections[9].key_points + (
                [sections[8].summary, sections[9].summary]
            ),
            table_rows=[ce.model_dump() for ce in chain_events],
            warnings=sections[5].warnings + sections[8].warnings,
        ),
        DossierSectionContent(
            section_number=4,
            code="M-04",
            title="4. Municipal Khata, Zoning, Taxes & Government Approvals",
            summary=(
                f"Regime: **{state_regime}** | Zoning/Conversion Signals: {', '.join(zoning_hits) if zoning_hits else 'None extracted'} | "
                f"Govt/Restriction Signals: {', '.join(govt_hits) if govt_hits else 'None extracted'}."
            ),
            key_points=[
                sections[17].summary,
                sections[18].summary,
                sections[19].summary,
            ],
            table_rows=base["khata_rows"],
            warnings=[a["message"] for a in feasibility["alerts"] if "GOVT" in a["category"]],
        ),
        DossierSectionContent(
            section_number=5,
            code="M-05",
            title="5. Encumbrances, Loans, Litigation & Financial Terms",
            summary=(
                f"Consideration / Value: **{ex['consideration_amount']}** | "
                f"Encumbrance Status: **{ex['encumbrance_status']}** | "
                f"Active Suit/Mortgage Alerts: {sum(1 for a in feasibility['alerts'] if 'LEGAL' in a['category'] or 'ENCUMBRANCE' in a['category'])}."
            ),
            table_rows=(base["mortgage_rows"] or []) + (base["litigation_rows"] or []),
            warnings=[a["message"] for a in feasibility["alerts"] if "LEGAL" in a["category"] or "ENCUMBRANCE" in a["category"]],
        ),
        DossierSectionContent(
            section_number=6,
            code="M-06",
            title="6. Parties, Document Forensics, Discrepancies & Missing Records",
            summary=(
                f"Extracted {len(entities_profiles)} party record(s), {len(base['all_findings'])} page-level discrepancy flag(s), "
                f"and {len(missing_doc_matrix)} missing recommended support document(s)."
            ),
            table_rows=(base["all_findings"][:20] if base["all_findings"] else missing_doc_matrix),
            warnings=[cf.summary for cf in base["cross_findings"] if cf.status.value in {"potential_error", "review"}] + missing_recs[:4],
        ),
        DossierSectionContent(
            section_number=7,
            code="M-07",
            title="7. Evidence Citations, 12-Category Risk & Buyer Action Plan",
            summary=(
                f"{len(evidence_records)} exact document+page Evidence Citation(s) recorded across {len(ext_records)} registry verification checks. "
                "Documentary review is NOT a legal title certificate — complete physical survey & SRO/eCourts checks prior to payment."
            ),
            key_points=base["buyer_questions"] or ["Verify original registered deeds, 15-30 yr EC, A-Khata/RERA/DC Conversion, and physical boundary survey."],
            table_rows=[r.model_dump() for r in risk_items],
            evidence_ids=[ev.evidence_id for ev in evidence_records],
            warnings=missing_recs,
        ),
    ]

    return {
        **base,
        "investigation_id": inv_id,
        "dossier_outcome": outcome,
        "property_classification": prop_type,
        "state_regime": state_regime,
        "root_span_years": span_yrs,
        "feasibility": feasibility,
        "forensic_docs": [fd.model_dump() for fd in forensic_docs],
        "entity_profiles": [ep.model_dump() for ep in entities_profiles],
        "chain_events": [ce.model_dump() for ce in chain_events],
        "evidence_records": [ev.model_dump() for ev in evidence_records],
        "twelve_risk_items": [r.model_dump() for r in risk_items],
        "external_searches": [es.model_dump() for es in ext_records],
        "missing_doc_matrix": missing_doc_matrix,
        "sections_7": [s.model_dump() for s in sections_7],
        "sections_27": [s.model_dump() for s in sections],
        "sections_25": [s.model_dump() for s in sections],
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
        },
    }
