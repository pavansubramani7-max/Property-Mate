"""Unified 21-Section Property Intelligence Report Engine & Quality Control Gate."""

from __future__ import annotations

import csv
import html
import io
import json
import re
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from core.knowledge_graph import build_property_knowledge_graph
from core.summary_builder import build_executive_property_summary
from database.models import (
    DocumentAnalysisResult,
    LawyerReviewRecord,
    PropertyEvidenceRiskIndex,
    SessionVerificationResult,
)
from nlp.date_extractor import extract_dates, parse_date_safe
from validation.chronology_builder import build_chronology
from validation.document_relevance import compare_related_documents
from validation.risk_engine import compute_property_evidence_risk_index

NOT_AVAILABLE = "Not available in supplied records"


def _val_or_na(vals: List[str]) -> str:
    clean = [v.strip() for v in vals if v and v.strip()]
    return ", ".join(dict.fromkeys(clean)) if clean else NOT_AVAILABLE


def _entity_values_with_source(
    docs: List[DocumentAnalysisResult],
    entity_type: str,
    lawyer_reviews: Optional[List[LawyerReviewRecord]] = None,
) -> Tuple[str, str, str]:
    """Return (value, provenance_status, source_ref) distinguishing Verified / Extracted / Missing."""
    reviewed_vals = {
        r.corrected_value.strip(): r.lawyer_decision
        for r in (lawyer_reviews or [])
        if r.corrected_value and r.lawyer_decision in {"Confirmed", "Corrected"}
    }
    found: List[str] = []
    sources: List[str] = []
    status = "Extracted"
    for d in docs:
        for e in d.entities:
            if e.entity_type == entity_type:
                v = (e.corrected_value or e.original_value or "").strip()
                if not v:
                    continue
                if e.corrected_value or v in reviewed_vals:
                    status = "Verified (Human Review)"
                if v not in found:
                    found.append(v)
                    sources.append(f"{d.filename}:p.{e.page_number}")
    if not found:
        return NOT_AVAILABLE, "Missing", "None"
    return ", ".join(found), status, ", ".join(dict.fromkeys(sources))


def run_report_quality_control(
    session_res: SessionVerificationResult,
    chronology_events: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Module 16: Execute pre-report verification checks and surface honest limitations."""
    checks: List[Dict[str, str]] = []
    limitations: List[str] = []

    docs = session_res.documents
    total_chars = sum(len((p.raw_text or "").strip()) for d in docs for p in d.pages)
    checks.append({
        "Check": "1. Document ingestion & text extraction",
        "Status": "Passed" if docs and total_chars > 30 else "Warning",
        "Details": f"{len(docs)} document(s), {total_chars} characters extracted.",
    })
    if total_chars < 30:
        limitations.append("Minimal readable text was extracted (possible scanned file without local Tesseract OCR).")

    # Date validation & chronology duplicate/order check
    invalid_dates = 0
    seen_ev_sigs = set()
    dup_events = 0
    for d in docs:
        for p in d.pages:
            for raw_d, parsed in extract_dates(p.raw_text or ""):
                if parsed is None:
                    invalid_dates += 1
    for ev in chronology_events:
        sig = (ev["event_date"], ev["event_category"], ev["document_name"])
        if sig in seen_ev_sigs:
            dup_events += 1
        seen_ev_sigs.add(sig)

    checks.append({
        "Check": "2. Extracted date validation & duplicate event check",
        "Status": "Passed" if invalid_dates == 0 else "Review required",
        "Details": f"Unparseable dates: {invalid_dates} · Duplicate timeline triggers suppressed: {dup_events}.",
    })

    # Citation correctness
    unsupported = sum(d.citation_audit.unsupported_findings for d in docs if d.citation_audit)
    checks.append({
        "Check": "3. Source-page citation integrity",
        "Status": "Passed" if unsupported == 0 else "Review required",
        "Details": f"Unsupported claims blocked: {unsupported}.",
    })

    # Contradictory records & missing evidence
    cross = session_res.cross_document_findings or (
        compare_related_documents(docs) if len(docs) > 1 and session_res.documents_related is not False else []
    )
    contradictions = sum(1 for c in cross if c.status.value in {"potential_error", "review"})
    checks.append({
        "Check": "4. Cross-document consistency & conflict audit",
        "Status": "Discrepancy noted" if contradictions > 0 else "Passed",
        "Details": f"{contradictions} cross-document difference(s) flagged for review.",
    })

    kg = session_res.knowledge_graph
    missing_cnt = len(kg.missing_recommended_docs) if kg else 0
    checks.append({
        "Check": "5. Supporting record completeness audit",
        "Status": "Incomplete bundle" if missing_cnt > 0 else "Passed",
        "Details": f"{missing_cnt} supporting document type(s) not present in uploaded bundle.",
    })
    if missing_cnt > 0:
        limitations.append(
            f"{missing_cnt} supporting record(s) (e.g. Link Deeds, certified 15-30 yr EC, Khata, Tax Receipt) were not supplied; report reflects only uploaded files."
        )

    return {
        "passed": total_chars > 0 and unsupported == 0,
        "checks": checks,
        "limitations": limitations,
        "checked_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
    }


def _reconstruct_historical_events(
    session_res: SessionVerificationResult,
    lawyer_reviews: Optional[List[LawyerReviewRecord]] = None,
) -> List[Dict[str, Any]]:
    """Module 4: Rich historical event engine from earliest identifiable record to latest."""
    base_events = build_chronology(session_res.documents)
    reviewed_ids = {r.finding_id for r in (lawyer_reviews or []) if r.lawyer_decision == "Confirmed"}
    enriched: List[Dict[str, Any]] = []
    seen_keys = set()

    for idx, ev in enumerate(base_events, start=1):
        sig = (ev.event_date, ev.event_type, ev.document_name, ev.page_number)
        if sig in seen_keys:
            continue
        seen_keys.add(sig)
        doc_obj = next((d for d in session_res.documents if d.filename == ev.document_name), None)
        cat_l = ev.event_type.lower()
        if "mortgage" in cat_l or "modt" in cat_l:
            ev_cat = "Mortgage Creation / Charge"
        elif "release" in cat_l or "reconveyance" in cat_l:
            ev_cat = "Mortgage Release"
        elif "khata" in cat_l or "mutation" in cat_l:
            ev_cat = "Khata / Mutation Record"
        elif "ec" in cat_l or "encumbrance" in cat_l:
            ev_cat = "Encumbrance Certificate Entry"
        elif "conversion" in cat_l:
            ev_cat = "Land Conversion Event"
        elif "gift" in cat_l:
            ev_cat = "Gift Transfer"
        elif "partition" in cat_l:
            ev_cat = "Partition Event"
        elif "tax" in cat_l:
            ev_cat = "Tax Assessment / Payment"
        elif "sale" in cat_l or "deed" in cat_l:
            ev_cat = "Ownership / Deed Transfer"
        else:
            ev_cat = "Supporting Legal Record"

        mean_conf = (
            round(
                sum(p.mean_ocr_confidence for p in doc_obj.pages) / max(1, len(doc_obj.pages)),
                1,
            )
            if doc_obj
            else 85.0
        )
        parsed = parse_date_safe(ev.event_date)
        enriched.append(
            {
                "event_id": f"EVT-{idx:03d}",
                "event_date": ev.event_date,
                "sort_key": ev.sort_key,
                "date_status": "Parsed exact date" if parsed else "Approximate / unparsed date",
                "event_date_type": ev.date_role,
                "event_category": ev_cat,
                "involved_parties": ev.parties or NOT_AVAILABLE,
                "property_identifier": ev.surveys_summary or NOT_AVAILABLE,
                "description": ev.summary,
                "source_document": ev.document_name,
                "document_name": ev.document_name,
                "source_page": ev.page_number,
                "extracted_evidence": ev.evidence_excerpt or NOT_AVAILABLE,
                "confidence": f"{mean_conf:.0f}%",
                "verification_status": "Verified (Reviewed)" if reviewed_ids else "Extracted from source",
                "connected_events": ev.registration_ref or "-",
            }
        )

    # Also capture prior recital dates referenced inside deeds (e.g. 1988 Mother Deed, 2004 Partition, 2018 Conversion)
    for d in session_res.documents:
        for p in d.pages:
            raw_text = p.raw_text or ""
            for raw_d, parsed in extract_dates(raw_text):
                if parsed is None:
                    continue
                sk = parsed.strftime("%Y-%m-%d")
                if any(e["sort_key"] == sk and e["source_document"] == d.filename for e in enriched):
                    continue
                pos = raw_text.find(raw_d)
                snippet = re.sub(r"\s+", " ", raw_text[max(0, pos - 90) : min(len(raw_text), pos + 130)]).strip()
                sl = snippet.lower()
                if "conversion" in sl or "ಭೂಪರಿವರ್ತನೆ" in sl or "aln" in sl:
                    ev_cat = "Land Conversion Reference"
                    role = "Conversion Order Date"
                elif "partition" in sl or "ವಿಭಾಗ" in sl:
                    ev_cat = "Prior Partition Recital"
                    role = "Recited Partition Date"
                elif "mother" in sl or "ಮೂಲ" in sl or "198" in sk or "199" in sk or "200" in sk:
                    ev_cat = "Historical Link Deed Reference"
                    role = "Recited Prior Deed Date"
                elif "tax" in sl or "rcpt" in sl or "ರಶೀದಿ" in sl or "ತೆರಿಗೆ" in sl:
                    ev_cat = "Tax Payment Reference"
                    role = "Tax Receipt Date"
                else:
                    continue
                enriched.append(
                    {
                        "event_id": f"EVT-{len(enriched) + 1:03d}",
                        "event_date": raw_d,
                        "sort_key": sk,
                        "date_status": "Parsed historical reference",
                        "event_date_type": role,
                        "event_category": ev_cat,
                        "involved_parties": NOT_AVAILABLE,
                        "property_identifier": _val_or_na([s.normalized_number for s in d.survey_numbers[:3]]),
                        "description": f"Historical reference cited in {d.filename} (p.{p.page_number}).",
                        "source_document": d.filename,
                        "document_name": d.filename,
                        "source_page": p.page_number,
                        "extracted_evidence": snippet[:220],
                        "confidence": f"{p.mean_ocr_confidence:.0f}%",
                        "verification_status": "Extracted recital (verify original)",
                        "connected_events": f"Cited inside {d.filename}",
                    }
                )

    enriched.sort(key=lambda item: item["sort_key"])
    for idx, item in enumerate(enriched, start=1):
        item["event_id"] = f"EVT-{idx:03d}"
    return enriched


def compute_five_dimension_risk_breakdown(
    session_res: SessionVerificationResult,
    risk_index: PropertyEvidenceRiskIndex,
) -> List[Dict[str, Any]]:
    """Module 8: Map workspace risk signals transparently into 5 domain risk pillars."""
    docs = session_res.documents
    cross = session_res.cross_document_findings or []
    chron = session_res.knowledge_graph.chronology if session_res.knowledge_graph else []

    legal_pts = 0.0
    doc_pts = 0.0
    fin_pts = 0.0
    prop_pts = 0.0
    temp_pts = 0.0

    for f in risk_index.factors:
        cat_l = f.category.lower()
        if "mortgage" in cat_l or "ownership" in cat_l:
            legal_pts += f.score_contribution * 0.6
        if "missing" in cat_l or "consistency" in cat_l:
            doc_pts += f.score_contribution * 0.65
        if "mortgage" in cat_l:
            fin_pts += f.score_contribution * 0.85
        if "identity" in cat_l or "boundar" in cat_l or "survey" in cat_l:
            prop_pts += f.score_contribution * 0.9

    for d in docs:
        if d.clauses and any("litigation" in c.clause_type.lower() for c in d.clauses):
            legal_pts += 25.0
        if not d.category_match:
            doc_pts += 20.0
        if any(f.finding_type == "date_inconsistency" for f in d.findings):
            temp_pts += 35.0
        if any(f.finding_type == "survey_discrepancy" for f in d.findings):
            prop_pts += 30.0

    for cf in cross:
        if cf.status.value in {"potential_error", "review"}:
            if "survey" in cf.identifier_type.lower():
                prop_pts += 28.0
            else:
                doc_pts += 20.0

    if len(chron) < 2 and len(docs) >= 1:
        temp_pts += 15.0

    return [
        {"Category": "Legal risk", "Score": round(min(100.0, legal_pts), 1), "Basis": "Ownership continuity, litigation clauses & statutory charge notices"},
        {"Category": "Document risk", "Score": round(min(100.0, doc_pts), 1), "Basis": "OCR quality, category match, missing supporting records & text flags"},
        {"Category": "Financial risk", "Score": round(min(100.0, fin_pts), 1), "Basis": "Mortgage/MODT charge signals, consideration & release completeness"},
        {"Category": "Property and survey risk", "Score": round(min(100.0, prop_pts), 1), "Basis": "Survey/subdivision overlap, extent tolerance & boundary schedule"},
        {"Category": "Temporal risk", "Score": round(min(100.0, temp_pts), 1), "Basis": "Chronological continuity, missing dates & date parsing anomalies"},
    ]


def build_21_section_intelligence_report(
    session_res: SessionVerificationResult,
    *,
    lawyer_reviews: Optional[List[LawyerReviewRecord]] = None,
    user_entered_overrides: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    """Assemble the complete 21-section evidence-grounded Intelligence Report."""
    docs = session_res.documents
    kg = session_res.knowledge_graph or build_property_knowledge_graph(
        docs, workspace_name=session_res.workspace_name
    )
    risk_idx = session_res.risk_index or compute_property_evidence_risk_index(session_res)
    exec_sum = build_executive_property_summary(session_res)
    events = _reconstruct_historical_events(session_res, lawyer_reviews=lawyer_reviews)
    qc = run_report_quality_control(session_res, events)
    five_risk = compute_five_dimension_risk_breakdown(session_res, risk_idx)
    cross_findings = session_res.cross_document_findings or (
        compare_related_documents(docs) if len(docs) > 1 and session_res.documents_related is not False else []
    )
    overrides = user_entered_overrides or {}

    def _prop_field(label: str, entity_type: str, default_val: Optional[str] = None) -> Dict[str, str]:
        if overrides.get(label):
            return {"Field": label, "Value": overrides[label], "Status": "User-entered", "Source": "User input"}
        val, status, src = _entity_values_with_source(docs, entity_type, lawyer_reviews)
        if val == NOT_AVAILABLE and default_val:
            return {"Field": label, "Value": default_val, "Status": "Extracted", "Source": "Workspace summary"}
        return {"Field": label, "Value": val, "Status": status, "Source": src}

    surveys_all = sorted({s.normalized_number for d in docs for s in d.survey_numbers if s.normalized_number})
    property_identity_profile = [
        {"Field": "Property / Workspace ID", "Value": session_res.workspace_name or session_res.workspace_id, "Status": "Verified", "Source": "Active Workspace"},
        _prop_field("Survey Number(s)", "Survey number", ", ".join(surveys_all) if surveys_all else None),
        _prop_field("Khata / Assessment No.", "Khata number"),
        _prop_field("Municipal Property ID / PID", "Property ID"),
        _prop_field("Village", "Village"),
        _prop_field("Taluk / Hobli", "Taluk"),
        _prop_field("District", "District"),
        _prop_field("Extent / Area", "Property extent"),
        _prop_field("Location / Address", "Property location"),
        _prop_field("Registration Reference(s)", "Registration number"),
        _prop_field("Conversion Order No.", "Conversion order"),
        _prop_field("North Boundary", "Boundary (North)"),
        _prop_field("South Boundary", "Boundary (South)"),
        _prop_field("East Boundary", "Boundary (East)"),
        _prop_field("West Boundary", "Boundary (West)"),
    ]

    total_expected = 5  # Sale Deed, Mother/Link Deed, EC, Khata, Tax Receipt
    completeness_pct = min(100, int(round(((total_expected - len(kg.missing_recommended_docs)) / total_expected) * 100)))

    mortgage_rows = []
    for d in docs:
        ma = d.mortgage_analysis
        if ma and ma.is_mortgage_related:
            mortgage_rows.append({
                "Document": d.filename,
                "Mortgage Types": ", ".join(ma.mortgage_types_detected),
                "Instruments": ", ".join(ma.instrument_types_detected),
                "Borrower (Mortgagor)": ma.mortgagor or NOT_AVAILABLE,
                "Lender (Mortgagee)": ma.mortgagee or NOT_AVAILABLE,
                "Original Principal": ma.original_principal_secured or NOT_AVAILABLE,
                "Release / Closure Evidence": ma.closure_or_release_evidence,
                "Status Note": ma.status_note,
            })

    khata_rows = []
    for d in docs:
        ka = d.khata_analysis
        if ka:
            khata_rows.append({
                "Document": d.filename,
                "Khata Type": ka.khata_type_detected or NOT_AVAILABLE,
                "Khata No.": ka.khata_number or NOT_AVAILABLE,
                "Explanation": ka.explanation,
                "Rule Note": ka.critical_rule_note,
            })

    litigation_rows = []
    for d in docs:
        for cl in d.clauses:
            if any(k in cl.clause_type.lower() for k in ("litigation", "suit", "injunction", "stay", "acquisition", "dispute", "restriction", "indemnity", "encumbrance")):
                litigation_rows.append({
                    "Document": d.filename,
                    "Page": cl.page_number,
                    "Clause Type": cl.clause_type,
                    "Extract": (cl.snippet or "")[:200],
                    "Confidence": f"{cl.confidence:.0%}" if cl.confidence <= 1.0 else f"{cl.confidence:.0f}%",
                })

    all_findings = [
        {
            "Finding ID": f.finding_id,
            "Document": d.filename,
            "Page": f.page_number,
            "Field": f.field_name,
            "Severity": f.severity.value if hasattr(f.severity, "value") else str(f.severity),
            "Extracted": f.extracted_text,
            "Reference": f.reference_text or "-",
            "Classification": f.discrepancy_classification or f.finding_type,
            "Confidence": round(float(f.calibrated_confidence or 0.0), 2),
            "Resolution": f.resolution or "pending",
            "Explanation": f.explanation,
        }
        for d in docs
        for f in d.findings
    ]
    for cf in cross_findings:
        if cf.status.value in {"potential_error", "review"}:
            all_findings.append(
                {
                    "Finding ID": f"CROSS-{cf.identifier_type.upper().replace(' ', '_')[:12]}",
                    "Document": ", ".join(cf.values_by_document.keys()) or "Cross-Document",
                    "Page": "-",
                    "Field": f"Cross-Document · {cf.identifier_type}",
                    "Severity": cf.status.value,
                    "Extracted": "; ".join(f"{k}: {v}" for k, v in list(cf.values_by_document.items())[:4]),
                    "Reference": "-",
                    "Classification": "Discrepancy detected" if cf.status.value == "potential_error" else "Requires human review",
                    "Confidence": round(float(cf.confidence or 0.85), 2),
                    "Resolution": "pending",
                    "Explanation": cf.summary,
                }
            )

    return {
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
        "report_id": f"PM-REP-{uuid.uuid4().hex[:8].upper()}",
        "workspace_id": session_res.workspace_id,
        "workspace_name": session_res.workspace_name,
        "quality_control": qc,
        "executive_summary": {
            "property_identity": exec_sum["survey_numbers"],
            "current_buyer": exec_sum["current_buyer"],
            "current_seller": exec_sum["current_seller"],
            "owners_buyers": exec_sum["owners_buyers"],
            "sellers_previous": exec_sum["sellers_previous_owners"],
            "property_extent": exec_sum["property_extent"],
            "full_location": exec_sum["full_location"],
            "khata_pid": exec_sum["khata_pid"],
            "documents_analysed": len(docs),
            "documents_processed_ok": sum(1 for d in docs if sum(len((p.raw_text or "").strip()) for p in d.pages) > 0),
            "historical_events_count": len(events),
            "ownership_links_count": len([n for n in kg.nodes if n.node_type == "Person"]),
            "mortgage_findings_count": len(mortgage_rows),
            "khata_findings_count": len(khata_rows),
            "unresolved_discrepancies": len(all_findings) + sum(1 for cf in cross_findings if cf.status.value in {"potential_error", "review"}),
            "missing_records_count": len(kg.missing_recommended_docs),
            "verification_completeness_pct": max(0, completeness_pct),
            "encumbrance_status": exec_sum["encumbrance_status"],
            "consideration_amount": exec_sum["consideration_amount"],
            "narrative": (
                f"Analysed {len(docs)} uploaded record(s) across {sum(d.page_count for d in docs)} page(s), identifying "
                f"{len(events)} chronological event(s) and survey identifier(s) [{exec_sum['survey_numbers']}]. "
                f"Document completeness stands at {max(0, completeness_pct)}% against the standard residential due-diligence bundle. "
                f"Evidence risk assessment: {risk_idx.risk_band}. This report summarizes extracted documentary records and is NOT a legal certification of title."
            ),
        },
        "property_identity_profile": property_identity_profile,
        "documents": docs,
        "events": events,
        "mortgage_rows": mortgage_rows,
        "khata_rows": khata_rows,
        "litigation_rows": litigation_rows,
        "five_dimension_risk": five_risk,
        "risk_index": risk_idx,
        "cross_findings": cross_findings,
        "all_findings": all_findings,
        "missing_records": kg.missing_recommended_docs,
        "buyer_questions": kg.buyer_questions,
        "knowledge_graph": kg,
        "lawyer_reviews": lawyer_reviews or [],
    }


def export_events_csv(events: List[Dict[str, Any]]) -> bytes:
    """Export chronological property events as UTF-8 CSV."""
    buf = io.StringIO()
    cols = [
        "event_id", "event_date", "event_date_type", "event_category",
        "involved_parties", "property_identifier", "source_document",
        "source_page", "confidence", "verification_status", "description",
    ]
    writer = csv.DictWriter(buf, fieldnames=cols, extrasaction="ignore")
    writer.writeheader()
    for ev in events:
        writer.writerow(ev)
    return buf.getvalue().encode("utf-8-sig")


def export_report_json(report: Dict[str, Any]) -> bytes:
    """Export canonical 15-Section Property Intelligence Report JSON."""
    if ("sections_15" in report or "sections_10" in report or "sections" in report) and not report.get("documents"):
        return json.dumps(report, indent=2, ensure_ascii=False, default=str).encode("utf-8")

    payload = {
        "report_id": report.get("investigation_id") or report.get("report_id", ""),
        "generated_at_utc": report.get("generated_at_utc", ""),
        "workspace_name": report.get("workspace_name", ""),
        "dossier_outcome": report.get("dossier_outcome", ""),
        "property_classification": report.get("property_classification", ""),
        "state_regime": report.get("state_regime", ""),
        "sections_15": report.get("sections_15") or report.get("sections") or report.get("sections_10", []),
        "sections_10": report.get("sections_10") or report.get("sections", []),
        "suitability": report.get("suitability", {}),
        "temporal_analysis": report.get("temporal_analysis", {}),
        "all_findings": report.get("all_findings", []),
        "quality_control": report.get("quality_control", {}),
        "executive_summary": report.get("executive_summary", {}),
        "property_identity_profile": report.get("property_identity_profile", []),
        "historical_events": report.get("events", []),
        "mortgage_intelligence": report.get("mortgage_rows", []),
        "khata_intelligence": report.get("khata_rows", []),
        "litigation_and_clauses": report.get("litigation_rows", []),
        "twelve_risk_items": report.get("twelve_risk_items", []),
        "missing_evidence": report.get("missing_records", []),
        "advocate_checklist": report.get("advocate_checklist", report.get("buyer_questions", [])),
        "source_documents": [
            {
                "doc_id": d.doc_id,
                "filename": d.filename,
                "category": d.selected_category,
                "language": d.primary_language,
                "pages": d.page_count,
                "sha256": d.integrity.sha256_hex if d.integrity else None,
            }
            for d in report.get("documents", [])
        ],
    }
    return json.dumps(payload, indent=2, ensure_ascii=False, default=str).encode("utf-8")


def export_report_html(report: Dict[str, Any]) -> bytes:
    """Render a clean White & Alabaster standalone readable HTML Canonical 10-Section Report."""
    esc = lambda v: html.escape(str(v or NOT_AVAILABLE))

    opt_secs = report.get("sections_optimized") or []
    canonical_secs = report.get("sections_15") or report.get("sections") or report.get("sections_10")
    if opt_secs or canonical_secs:
        inv_id = esc(report.get("investigation_id") or report.get("report_id", "REPORT"))
        outcome = esc(report.get("dossier_outcome", ""))
        suit = report.get("suitability") or {}
        rec = esc(suit.get("recommendation", "PROCEED WITH CAUTION"))
        docs_cnt = len(report.get("forensic_docs") or report.get("documents") or [])
        sec_blocks = []
        for s_o in opt_secs:
            cls_master = " master-card" if s_o.get("is_master_section") else ""
            hl = f"<div class='master-hl'>{esc(str(s_o['master_highlight']).replace('**', ''))}</div>" if s_o.get("master_highlight") else ""
            tbl_html = ""
            for tb in s_o.get("tables") or []:
                t_rows = tb.get("rows") or []
                if t_rows and isinstance(t_rows[0], dict):
                    cols = list(t_rows[0].keys())
                    th = "".join(f"<th>{esc(c)}</th>" for c in cols)
                    trs = "".join("<tr>" + "".join(f"<td>{esc(r.get(c, ''))}</td>" for c in cols) + "</tr>" for r in t_rows)
                    tb_hdr = f"<h3>{esc(tb.get('title', ''))}</h3>" if tb.get("title") else ""
                    tbl_html += f"{tb_hdr}<div class='tbl-wrap'><table><thead><tr>{th}</tr></thead><tbody>{trs}</tbody></table></div>"
            sec_blocks.append(
                f"<section class='{cls_master}'><h2>{s_o['section_number']}. {esc(s_o['title'])}</h2>{hl}<p>{esc(s_o.get('summary', ''))}</p>{tbl_html}</section>"
            )

        ev_recs = report.get("evidence_records") or []
        if ev_recs:
            th = "<th>Evidence ID</th><th>Document</th><th>Page</th><th>Entity / Event</th><th>Verbatim Passage</th><th>Status</th>"
            trs = "".join(
                f"<tr><td>{esc(ev.get('evidence_id'))}</td><td>{esc(ev.get('source_document'))}</td><td>{esc(ev.get('page_number'))}</td>"
                f"<td>{esc(ev.get('related_entity'))}</td><td>{esc(ev.get('exact_passage'))}</td><td>{esc(ev.get('verification_status'))}</td></tr>"
                for ev in ev_recs[:80]
            )
            sec_blocks.append(f"<section><h2>Verbatim Evidence Traceability Register</h2><div class='tbl-wrap'><table><thead><tr>{th}</tr></thead><tbody>{trs}</tbody></table></div></section>")

        req_txt = report.get("legal_requisition_text") or ""
        if req_txt.strip():
            sec_blocks.append(f"<section><h2>Draft Legal Requisition Notice</h2><pre style='white-space:pre-wrap;font-family:inherit;'>{esc(req_txt)}</pre></section>")

        sc_html = report.get("statutory_costs") or {}
        if float(sc_html.get("consideration_inr", 0.0) or 0.0) > 0:
            sc_rows = (
                f"<tr><td>Declared Consideration</td><td>Rs. {float(sc_html.get('consideration_inr', 0.0)):,.0f}</td><td>Sec. 54 Transfer of Property Act</td></tr>"
                f"<tr><td>Stamp Duty Estimate</td><td>Rs. {float(sc_html.get('stamp_duty_inr', 0.0)):,.0f}</td><td>{esc(sc_html.get('stamp_duty_rate_label', 'State Rate'))}</td></tr>"
                f"<tr><td>Registration Fee</td><td>Rs. {float(sc_html.get('registration_fee_inr', 0.0)):,.0f}</td><td>Registration Act</td></tr>"
                f"<tr><td>Total Govt Closing Outflow</td><td><strong>Rs. {float(sc_html.get('estimated_total_govt_outflow_inr', 0.0)):,.0f}</strong></td><td>Combined Statutory Outflow</td></tr>"
            )
            if sc_html.get("tds_applicable"):
                sc_rows += f"<tr><td>Sec. 194-IA 1% TDS</td><td>Rs. {float(sc_html.get('tds_194ia_inr', 0.0)):,.0f}</td><td>Challan Form 26QB Mandatory (&gt;= Rs. 50L)</td></tr>"
            sec_blocks.append(
                "<section><h2>Statutory Stamp Duty, Registration Fee &amp; Sec. 194-IA TDS Schedule</h2>"
                f"<div class='tbl-wrap'><table><thead><tr><th>Component</th><th>Amount</th><th>Rate / Provision</th></tr></thead><tbody>{sc_rows}</tbody></table></div></section>"
            )

        if canonical_secs:
            sec_blocks.append("<div class='hero' style='margin-top:26px;'><h2>Complete 15-Section Forensic Reference Appendix</h2></div>")
            for s in canonical_secs:
                kps = "".join(f"<li>{esc(kp)}</li>" for kp in s.get("key_points", []) if kp)
                warns = "".join(f"<p style='color:#991B1B;font-weight:bold;'>Alert: {esc(w)}</p>" for w in s.get("warnings", []) if w)
                t_rows = s.get("table_rows") or []
                tbl_html = ""
                if t_rows and isinstance(t_rows[0], dict):
                    cols = list(t_rows[0].keys())
                    th = "".join(f"<th>{esc(c)}</th>" for c in cols)
                    trs = "".join("<tr>" + "".join(f"<td>{esc(r.get(c, ''))}</td>" for c in cols) + "</tr>" for r in t_rows)
                    tbl_html = f"<div class='tbl-wrap'><table><thead><tr>{th}</tr></thead><tbody>{trs}</tbody></table></div>"
                sec_blocks.append(
                    f"<section><h2>{esc(s['title'])}</h2><p>{esc(s.get('summary', ''))}</p>"
                    f"{warns}{f'<ul>{kps}</ul>' if kps else ''}{tbl_html}</section>"
                )

        return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>Property-Mate 7-Section Master Intelligence Report — {inv_id}</title>
<style>
  body {{ font-family: 'Inter', 'Segoe UI', system-ui, sans-serif; background:#F3F5F7; color:#131B2B; max-width:1180px; margin:24px auto; padding:0 20px; line-height:1.65; font-size:16px; }}
  h1, h2 {{ font-family: 'Inter', 'Segoe UI', system-ui, sans-serif; color:#131B2B; font-weight:600; border-bottom:2px solid #5B91A3; padding-bottom:6px; }}
  h3 {{ color:#2F4A63; margin:14px 0 6px 0; font-size:16px; }}
  p, li {{ color:#131B2B; font-weight:400; }}
  strong {{ color:#131B2B; font-weight:600; }}
  .hero {{ background:#FFFFFF; border:1px solid #C5D6DD; border-left:5px solid #2F4A63; border-radius:12px; padding:18px 22px; margin-bottom:18px; }}
  section {{ background:#FFFFFF; border:1px solid #C5D6DD; border-radius:12px; padding:18px 22px; margin:16px 0; }}
  section.master-card {{ background:linear-gradient(180deg, #F4F8FA 0%, #FFFFFF 35%); border:2px solid #2F4A63; border-left:6px solid #131B2B; }}
  .master-hl {{ background:#CFEAE0; border-left:4px solid #2F4A63; border-radius:8px; padding:10px 14px; font-weight:600; margin:10px 0; color:#131B2B; }}
  .tbl-wrap {{ width:100%; overflow:auto; max-height:460px; border:1px solid #C5D6DD; border-radius:8px; margin-top:10px; }}
  table {{ width:100%; border-collapse:collapse; font-size:14.5px; font-family:'Inter', 'Segoe UI', system-ui, sans-serif; color:#131B2B; }}
  th, td {{ border:1px solid #E3EBEF; padding:9px 12px; text-align:left; vertical-align:top; color:#131B2B; min-width:120px; }}
  th {{ background:#CFEAE0; color:#131B2B; font-weight:600; position:sticky; top:0; }}
  tbody tr:nth-child(even) {{ background:#F8FAFC; }}
</style></head><body>
<div class="hero">
  <h1>PROPERTY-MATE ENTERPRISE · 7-SECTION MASTER INTELLIGENCE REPORT ({inv_id})</h1>
  <p><strong>Documents Analysed:</strong> {docs_cnt} · <strong>Master Assessment:</strong> {rec}</p>
  <p><strong>Outcome:</strong> {outcome}</p>
  <p style="font-size:13px;color:#2F4A63;font-weight:600;">Disclaimer: Documentary &amp; analytical screening report only — NOT a government title certificate or substitute for a qualified property advocate.</p>
</div>
{''.join(sec_blocks)}</body></html>""".encode("utf-8")

    ex = report["executive_summary"]

    def _tbl(headers: List[str], rows: List[List[str]]) -> str:
        th = "".join(f"<th>{esc(h)}</th>" for h in headers)
        trs = "".join("<tr>" + "".join(f"<td>{esc(c)}</td>" for c in r) + "</tr>" for r in rows)
        return f"<table><thead><tr>{th}</tr></thead><tbody>{trs or '<tr><td colspan=\"99\">Not available in supplied records</td></tr>'}</tbody></table>"

    sections = [
        ("01. Executive Intelligence Summary", f"<p>{esc(ex['narrative'])}</p>" + _tbl(
            ["Metric", "Value"],
            [
                ["Property Survey ID", ex["property_identity"]],
                ["Buyers / Current Owners", ex["owners_buyers"]],
                ["Sellers / Previous Owners", ex["sellers_previous"]],
                ["Documents Analysed", f"{ex['documents_processed_ok']} / {ex['documents_analysed']}"],
                ["Historical Events Identified", str(ex["historical_events_count"])],
                ["Unresolved Discrepancies", str(ex["unresolved_discrepancies"])],
                ["Completeness", f"{ex['verification_completeness_pct']}%"],
            ],
        )),
        ("02. Property Identity Profile", _tbl(["Field", "Value", "Provenance", "Source"], [[r["Field"], r["Value"], r["Status"], r["Source"]] for r in report["property_identity_profile"]])),
        ("03. Document Inventory & Completeness", _tbl(["Doc ID", "Filename", "Category", "Language", "Pages", "SHA-256"], [[d.doc_id, d.filename, d.selected_category, d.primary_language, str(d.page_count), (d.integrity.sha256_hex[:16] + "...") if d.integrity else "-"] for d in report["documents"]])),
        ("04. Document-by-Document Analysis", _tbl(["Filename", "Detected Category", "Entities", "Surveys", "Flags"], [[d.filename, d.detected_category, str(len(d.entities)), ", ".join(s.normalized_number for s in d.survey_numbers) or "-", str(len(d.findings))] for d in report["documents"]])),
        ("05. Historical Ownership Reconstruction", f"<p><b>Sellers / Prior Owners:</b> {esc(ex['sellers_previous'])}<br/><b>Purchasers / Current Owners:</b> {esc(ex['owners_buyers'])}</p>"),
        ("06. Complete Chronological Event Timeline", _tbl(["ID", "Date", "Role", "Category", "Parties", "Source", "Status"], [[e["event_id"], e["event_date"], e["event_date_type"], e["event_category"], e["involved_parties"], f"{e['source_document']} p.{e['source_page']}", e["verification_status"]] for e in report["events"]])),
        ("07. Mortgage and Encumbrance Intelligence", _tbl(["Document", "Types", "Borrower", "Lender", "Release Evidence", "Note"], [[m["Document"], m["Mortgage Types"], m["Borrower (Mortgagor)"], m["Lender (Mortgagee)"], m["Release / Closure Evidence"], m["Status Note"]] for m in report["mortgage_rows"]])),
        ("08. Khata and Mutation Intelligence", _tbl(["Document", "Khata Type", "Khata No.", "Rule Note"], [[k["Document"], k["Khata Type"], k["Khata No."], k["Rule Note"]] for k in report["khata_rows"]])),
        ("09. Land and Survey Intelligence", _tbl(["Document", "Survey Nos."], [[d.filename, ", ".join(s.normalized_number for s in d.survey_numbers) or NOT_AVAILABLE] for d in report["documents"]])),
        ("10. Tax and Administrative Records", f"<p>Tax & administrative excerpts follow uploaded municipal/receipt evidence across {ex['documents_analysed']} document(s).</p>"),
        ("11. Litigation and Legal Proceedings", _tbl(["Document", "Page", "Clause", "Excerpt"], [[l["Document"], str(l["Page"]), l["Clause Type"], l["Extract"]] for l in report["litigation_rows"]])),
        ("12. 3D Ownership Relationship Graph Summary", "<p>Interactive 3D Ownership graph available inside the Streamlit Intelligence Report UI; textual ownership summary shown in Section 05.</p>"),
        ("13. 3D Mortgage Relationship Graph Summary", "<p>Interactive 3D Mortgage lifecycle graph available inside the Streamlit Intelligence Report UI; mortgage records tabulated in Section 07.</p>"),
        ("14. 3D Evidence Knowledge Graph Summary", f"<p>{len(report['knowledge_graph'].nodes)} evidence nodes and {len(report['knowledge_graph'].edges)} verified links mapped strictly to source documents.</p>"),
        ("15. Multidimensional Risk Intelligence", _tbl(["Dimension", "Score (0-100)", "Evidence Basis"], [[r["Category"], str(r["Score"]), r["Basis"]] for r in report["five_dimension_risk"]])),
        ("16. Cross-Document Discrepancy Analysis", _tbl(["Identifier", "Status", "Summary"], [[cf.identifier_type, cf.status.value, cf.summary] for cf in report["cross_findings"]])),
        ("17. Missing Evidence and Verification Gaps", "<ul>" + "".join(f"<li>{esc(m)}</li>" for m in report["missing_records"]) + "</ul>" if report["missing_records"] else "<p>No standard checklist gaps noted.</p>"),
        ("18. Unresolved Issues", _tbl(["Document", "Page", "Field", "Classification", "Explanation"], [[f["Document"], str(f["Page"]), f["Field"], f["Classification"], f["Explanation"]] for f in report["all_findings"]])),
        ("19. Recommended Next Verification Steps", "<ul>" + "".join(f"<li>{esc(q)}</li>" for q in report["buyer_questions"]) + "</ul>" if report["buyer_questions"] else "<p>Proceed with standard advocate title verification on certified originals.</p>"),
        ("20. Final Evidence-Based Intelligence Conclusion", f"<p>{esc(ex['narrative'])} <strong>Important:</strong> Property-Mate evaluates documentary evidence completeness and consistency only and does NOT certify legal title.</p>"),
        ("21. Source Document Index and Citations", _tbl(["Doc ID", "Filename", "Category", "Citation Check"], [[d.doc_id, d.filename, d.selected_category, f"{d.citation_audit.verified_citations if d.citation_audit else 0} verified"] for d in report["documents"]])),
    ]
    body_html = "".join(f"<section><h2>{esc(t)}</h2>{c}</section>" for t, c in sections)
    full = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>Property-Mate Intelligence Report — {esc(report['report_id'])}</title>
<style>
  body {{ font-family: 'Times New Roman', Times, serif; background:#05070C; color:#F5F2EB; max-width:1120px; margin:24px auto; padding:0 20px; line-height:1.58; }}
  h1, h2 {{ font-family: 'Times New Roman', Times, serif; color:#F3E5AB; border-bottom:1px solid rgba(212,175,55,0.45); padding-bottom:6px; }}
  section {{ background:#0B101B; border:1px solid rgba(212,175,55,0.28); border-radius:10px; padding:16px 20px; margin:16px 0; }}
  table {{ width:100%; border-collapse:collapse; margin-top:8px; font-size:14px; }}
  th, td {{ border:1px solid rgba(212,175,55,0.22); padding:7px 10px; text-align:left; }}
  th {{ background:#141A29; color:#F3E5AB; font-family: 'Times New Roman', Times, serif; }}
</style></head><body>
<h1>PROPERTY-MATE ENTERPRISE — 21-SECTION INTELLIGENCE REPORT</h1>
<p><strong>Report ID:</strong> {esc(report['report_id'])} · <strong>Workspace:</strong> {esc(report['workspace_name'])} · <strong>Generated:</strong> {esc(report['generated_at_utc'])}</p>
{body_html}
</body></html>"""
    return full.encode("utf-8")


def export_evidence_register_xlsx(report: Dict[str, Any]) -> bytes:
    """Export a clean, styled multi-sheet ECMA-376 Excel Evidence Register (.xlsx) with black Times New Roman font & freeze panes."""
    import zipfile

    _STYLES_XML = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<fonts count="2">'
        '<font><sz val="11"/><color rgb="FF000000"/><name val="Times New Roman"/></font>'
        '<font><b/><sz val="11"/><color rgb="FF000000"/><name val="Times New Roman"/></font>'
        '</fonts>'
        '<fills count="3">'
        '<fill><patternFill patternType="none"/></fill>'
        '<fill><patternFill patternType="gray125"/></fill>'
        '<fill><patternFill patternType="solid"><fgColor rgb="FFE2E8F0"/><bgColor indexed="64"/></patternFill></fill>'
        '</fills>'
        '<borders count="2">'
        '<border><left/><right/><top/><bottom/><diagonal/></border>'
        '<border>'
        '<left style="thin"><color rgb="FF94A3B8"/></left>'
        '<right style="thin"><color rgb="FF94A3B8"/></right>'
        '<top style="thin"><color rgb="FF94A3B8"/></top>'
        '<bottom style="thin"><color rgb="FF94A3B8"/></bottom>'
        '<diagonal/>'
        '</border>'
        '</borders>'
        '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
        '<cellXfs count="2">'
        '<xf numFmtId="0" fontId="0" fillId="0" borderId="1" xfId="0" applyFont="1" applyBorder="1" applyAlignment="1">'
        '<alignment vertical="top" wrapText="1"/>'
        '</xf>'
        '<xf numFmtId="0" fontId="1" fillId="2" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1">'
        '<alignment vertical="center" wrapText="1"/>'
        '</xf>'
        '</cellXfs>'
        '<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles>'
        '</styleSheet>'
    ).encode("utf-8")

    def _sheet_xml(headers: List[str], rows: List[List[object]]) -> bytes:
        def _col_letter(idx: int) -> str:
            res = ""
            n = idx + 1
            while n > 0:
                n, rem = divmod(n - 1, 26)
                res = chr(65 + rem) + res
            return res

        def _cell(ref: str, val: object, style_idx: int) -> str:
            s = html.escape(str(val if val is not None else ""))
            return f'<c r="{ref}" s="{style_idx}" t="inlineStr"><is><t xml:space="preserve">{s}</t></is></c>'

        all_rows = [headers] + rows
        col_widths = [max(16, min(54, len(str(h)) + 6)) for h in headers]
        for row in rows:
            for c_idx, val in enumerate(row):
                if c_idx < len(col_widths):
                    col_widths[c_idx] = max(col_widths[c_idx], min(54, len(str(val or "")) + 4))

        cols_xml = "".join(
            f'<col min="{c_i}" max="{c_i}" width="{w}" customWidth="1"/>'
            for c_i, w in enumerate(col_widths, start=1)
        )

        row_xml = []
        for r_idx, row in enumerate(all_rows, start=1):
            is_hdr = r_idx == 1
            style_i = 1 if is_hdr else 0
            max_lines = 1
            if not is_hdr:
                for c_idx, val in enumerate(row):
                    w = col_widths[c_idx] if c_idx < len(col_widths) else 28
                    txt_len = len(str(val or ""))
                    max_lines = max(max_lines, min(6, max(1, (txt_len // max(10, w - 3)) + 1)))
            ht = 26 if is_hdr else max(22, max_lines * 16 + 6)
            cells = "".join(_cell(f"{_col_letter(c_idx)}{r_idx}", val, style_i) for c_idx, val in enumerate(row))
            row_xml.append(f'<row r="{r_idx}" ht="{ht}" customHeight="1">{cells}</row>')

        xml_str = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            '<sheetViews><sheetView workbookViewId="0">'
            '<pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/>'
            '</sheetView></sheetViews>'
            f'<cols>{cols_xml}</cols>'
            f'<sheetData>{"".join(row_xml)}</sheetData>'
            '</worksheet>'
        )
        return xml_str.encode("utf-8")

    error_rows = [
        [
            f.get("Finding ID", ""),
            f.get("Document", ""),
            f.get("Page", ""),
            f.get("Field", ""),
            f.get("Severity", ""),
            f.get("Classification", ""),
            f.get("Extracted", ""),
            f.get("Explanation", ""),
        ]
        for f in report.get("all_findings", [])
    ]
    gov_rows = [
        [k.get("Document", ""), k.get("Khata Type", ""), k.get("Khata No.", ""), k.get("Rule Note", "")]
        for k in report.get("khata_rows", [])
    ] + [
        [es.get("source_authority", ""), es.get("retrieval_status", ""), es.get("property_identifiers_used", ""), "Manual Portal Verification Required"]
        for es in report.get("external_searches", [])
    ]
    _all_secs = report.get("sections_15") or report.get("sections") or report.get("sections_10") or []
    sec10_tbl = next(
        (s.get("table_rows") for s in _all_secs if s.get("section_number") in {15, 10} and "CLOSING" in str(s.get("title", "")).upper()),
        [],
    )
    action_rows = [
        [r.get("Priority", ""), r.get("Stage", ""), r.get("Required Action", ""), r.get("Authority / Proof", "")]
        for r in (sec10_tbl or [])
    ] or [[1, item, "Mandatory Pre-Closing Verification", "Advocate / Official Portal"] for item in report.get("advocate_checklist", [])]
    checklist_rows = [[i + 1, item, "Pending Buyer/Advocate Verification"] for i, item in enumerate(report.get("advocate_checklist", report.get("buyer_questions", [])))]
    doc_inv_rows = [
        [
            d.doc_id if hasattr(d, "doc_id") else d.get("doc_id", ""),
            d.filename if hasattr(d, "filename") else d.get("filename", ""),
            d.selected_category if hasattr(d, "selected_category") else d.get("Detected Category", d.get("category", "")),
            d.primary_language if hasattr(d, "primary_language") else d.get("Language", d.get("language", "")),
            d.page_count if hasattr(d, "page_count") else d.get("Pages", d.get("page_count", 1)),
        ]
        for d in (report.get("forensic_docs") or report.get("documents", []))
    ]

    sheets = [
        ("Document_Inventory", ["Doc ID", "Filename", "Category", "Language", "Pages"], doc_inv_rows),
        ("Ownership_Chronology", ["Event ID", "Date", "Role", "Category", "Parties", "Source Doc", "Page", "Confidence"], [[e["event_id"], e["event_date"], e["event_date_type"], e["event_category"], e["involved_parties"], e["source_document"], e["source_page"], e["confidence"]] for e in report.get("events", [])]),
        ("Financial_EC_Entries", ["Document", "Types", "Borrower", "Lender", "Release Evidence", "Note"], [[m.get("Document", ""), m.get("Mortgage Types", ""), m.get("Borrower (Mortgagor)", ""), m.get("Lender (Mortgagee)", ""), m.get("Release / Closure Evidence", ""), m.get("Status Note", "")] for m in report.get("mortgage_rows", [])]),
        ("Government_Records", ["Record / Portal", "Type / Status", "Ref / Access Mode", "Note / Official URL"], gov_rows),
        ("Error_Audit_Findings", ["Finding ID", "Document", "Page", "Field", "Severity", "Classification", "Extracted", "Explanation"], error_rows),
        ("Risk_Register", ["Risk ID", "Category", "Severity", "AI Confidence", "Explanation", "Recommended Action"], [[r.get("risk_id", ""), r.get("risk_category", ""), r.get("severity", ""), r.get("confidence", ""), r.get("explanation", ""), r.get("recommended_action", "")] for r in report.get("twelve_risk_items", [])]),
        ("Missing_Evidence", ["Recommended Document", "Why It Matters", "Suggested Authority"], [[m.get("Document Recommended", m) if isinstance(m, dict) else str(m), m.get("Why It Matters", "Establishes continuity or compliance") if isinstance(m, dict) else "-", m.get("Suggested Authority", "SRO / Revenue") if isinstance(m, dict) else "Competent Authority"] for m in (report.get("missing_doc_matrix") or report.get("missing_records", []))]),
        ("Closing_Action_Plan", ["Priority", "Stage", "Required Action", "Authority / Proof"], action_rows),
        ("Verification_Checklist", ["Item #", "Verification Step", "Status"], checklist_rows),
    ]

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        overrides = "".join(
            f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
            for i in range(1, len(sheets) + 1)
        )
        zf.writestr(
            "[Content_Types].xml",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
            '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
            f'{overrides}</Types>',
        )
        zf.writestr(
            "_rels/.rels",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
            '</Relationships>',
        )
        wb_sheets = "".join(
            f'<sheet name="{html.escape(name)}" sheetId="{i}" r:id="rId{i}"/>'
            for i, (name, _, _) in enumerate(sheets, start=1)
        )
        zf.writestr(
            "xl/workbook.xml",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            f'<sheets>{wb_sheets}</sheets></workbook>',
        )
        wb_rels = "".join(
            f'<Relationship Id="rId{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{i}.xml"/>'
            for i in range(1, len(sheets) + 1)
        ) + f'<Relationship Id="rId{len(sheets) + 1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
        zf.writestr(
            "xl/_rels/workbook.xml.rels",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            f'{wb_rels}</Relationships>',
        )
        zf.writestr("xl/styles.xml", _STYLES_XML)
        for i, (_name, hdrs, rws) in enumerate(sheets, start=1):
            zf.writestr(f"xl/worksheets/sheet{i}.xml", _sheet_xml(hdrs, rws))
    return buf.getvalue()
