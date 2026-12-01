"""Internal Knowledge Graph Temporal Reasoning & Cross-Document Contradiction Engine (Part 5)."""

from __future__ import annotations

import re
from collections import defaultdict
from typing import Any, Dict, List, Set

from database.models import DocumentAnalysisResult, SessionVerificationResult
from utils.text_utils import detect_present_categories
from validation.chronology_builder import build_chronology

_EXTENT_SQFT_RE = re.compile(r"(\d[\d,]*\.?\d*)\s*(?:sq\.?\s*ft|sqft|square\s*feet)", re.IGNORECASE)


def _norm_date_key(val: str) -> str:
    """Convert DD-MM-YYYY / YYYY-MM-DD into sortable YYYYMMDD."""
    m_iso = re.match(r"(\d{4})[-/](\d{1,2})[-/](\d{1,2})", val or "")
    if m_iso:
        return f"{m_iso.group(1)}{int(m_iso.group(2)):02d}{int(m_iso.group(3)):02d}"
    m_dmy = re.match(r"(\d{1,2})[-/](\d{1,2})[-/](\d{4})", val or "")
    if m_dmy:
        return f"{m_dmy.group(3)}{int(m_dmy.group(2)):02d}{int(m_dmy.group(1)):02d}"
    return ""


def _norm_name(name: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^A-Za-z0-9\u0900-\u0D7F\s]", "", (name or "").lower())).strip()


def run_temporal_and_contradiction_analysis(
    session_res: SessionVerificationResult,
) -> Dict[str, Any]:
    """Analyze temporal chains, duplicate docs, party mismatches, survey conflicts & measurements."""
    docs = session_res.documents
    chronology = build_chronology(docs)
    anomalies: List[Dict[str, Any]] = []

    # 1. Impossible date sequences inside individual deeds (Registration Date < Execution / Document Date)
    for doc in docs:
        doc_date_val = ""
        reg_date_val = ""
        doc_page = 1
        for ent in doc.entities:
            val = (ent.corrected_value or ent.original_value or "").strip()
            if ent.entity_type in {"Document date", "Date"} and not doc_date_val:
                doc_date_val = val
                doc_page = ent.page_number
            elif ent.entity_type == "Registration date" and not reg_date_val:
                reg_date_val = val
                doc_page = ent.page_number
        k_doc = _norm_date_key(doc_date_val)
        k_reg = _norm_date_key(reg_date_val)
        if k_doc and k_reg and k_reg < k_doc:
            anomalies.append(
                {
                    "anomaly_type": "impossible_date_sequences",
                    "severity": "HIGH",
                    "summary": (
                        f"Registration Date ({reg_date_val}) precedes Execution/Document Date ({doc_date_val}) "
                        f"in '{doc.filename}'."
                    ),
                    "source_documents": [doc.filename],
                    "page_numbers": [doc_page],
                    "evidence_snippet": f"Document Date: {doc_date_val} | Registration Date: {reg_date_val}",
                }
            )

    # 2. Duplicate files / SHA-256 or identical pages across uploaded documents
    sha_seen: Dict[str, str] = {}
    for doc in docs:
        sha = doc.integrity.sha256_hex if doc.integrity else ""
        if sha and sha in sha_seen:
            anomalies.append(
                {
                    "anomaly_type": "duplicate_ownership_claims",
                    "severity": "MODERATE",
                    "summary": f"Duplicate binary document detected: '{doc.filename}' is byte-identical to '{sha_seen[sha]}'.",
                    "source_documents": [sha_seen[sha], doc.filename],
                    "page_numbers": [1],
                    "evidence_snippet": f"Matching SHA-256 prefix: {sha[:16]}",
                }
            )
        elif sha:
            sha_seen[sha] = doc.filename

    # 3. Seller / Buyer party continuity & conflicting ownership claims across active/current deeds
    # Exclude prior root Mother Deeds & historical chain grantors inside Encumbrance Certificates (historical grantor != current seller)
    prior_root_grantors: Set[str] = set()
    for doc in docs:
        cat_l = doc.selected_category.lower()
        is_root = "mother" in cat_l
        for ent in doc.entities:
            val = (ent.corrected_value or ent.original_value or "").strip()
            if not val:
                continue
            if ent.entity_type == "Previous owner" or (ent.entity_type == "Seller" and is_root):
                prior_root_grantors.add(_norm_name(val))

    sellers_by_doc: List[tuple[str, str, int]] = []
    buyers_by_doc: Set[str] = set()
    prev_owners_by_doc: Set[str] = set(prior_root_grantors)
    for doc in docs:
        cat_l = doc.selected_category.lower()
        is_prior_root = "mother" in cat_l
        is_registry_history = any(k in cat_l for k in ("encumbrance", "form 15", "form 16"))
        for ent in doc.entities:
            val = (ent.corrected_value or ent.original_value or "").strip()
            if not val:
                continue
            nv = _norm_name(val)
            if ent.entity_type == "Seller" and not is_prior_root:
                if is_registry_history and nv in prior_root_grantors:
                    continue
                sellers_by_doc.append((doc.filename, val, ent.page_number))
            elif ent.entity_type == "Buyer":
                buyers_by_doc.add(nv)
            elif ent.entity_type == "Previous owner":
                prev_owners_by_doc.add(nv)

    distinct_sellers = {_norm_name(v): (fn, v, pg) for fn, v, pg in sellers_by_doc if _norm_name(v)}
    if len(distinct_sellers) > 1 and any(
        d.selected_category.lower() in {"sale deed", "mother deed", "khata certificate & extract"}
        for d in docs
    ):
        anomalies.append(
            {
                "anomaly_type": "inconsistent_parties",
                "severity": "HIGH",
                "summary": (
                    "Multiple distinct seller/owner names found across active transfer records: "
                    + ", ".join(f"{v[1]} ({v[0]})" for v in distinct_sellers.values())
                ),
                "source_documents": [v[0] for v in distinct_sellers.values()],
                "page_numbers": [v[2] for v in distinct_sellers.values()],
                "evidence_snippet": " | ".join(v[1] for v in distinct_sellers.values()),
            }
        )

    # Spelling or name discrepancies flagged on Seller/Owner (excluding missing_field reminders)
    for doc in docs:
        for f in doc.findings:
            if f.finding_type == "missing_field":
                continue
            if f.finding_type in {"spelling_mismatch", "cross_doc_mismatch", "seller_mismatch"} or (
                "seller" in f.field_name.lower() and f.discrepancy_classification != "Verified match"
            ):
                anomalies.append(
                    {
                        "anomaly_type": "inconsistent_parties",
                        "severity": "HIGH",
                        "summary": f"Seller/Party discrepancy in '{doc.filename}': {f.explanation}",
                        "source_documents": [doc.filename],
                        "page_numbers": [f.page_number],
                        "evidence_snippet": f.extracted_text[:160],
                    }
                )

    # 4. Missing link transaction check (Seller present without Mother Deed / prior link deed when span < 30y)
    cats = detect_present_categories(docs)
    has_mother = any("mother" in c or "gift" in c or "partition" in c for c in cats)
    if len(docs) >= 1 and any("sale" in c for c in cats) and not has_mother:
        anomalies.append(
            {
                "anomaly_type": "missing_transactions",
                "severity": "MODERATE",
                "summary": "Mother Deed / Prior Link Deed not supplied to verify continuous 30-year root of title.",
                "source_documents": [docs[0].filename],
                "page_numbers": [1],
                "evidence_snippet": "Missing prior root deed in uploaded bundle.",
            }
        )

    # 5. Conflicting survey numbers across uploaded property files
    doc_surveys: Dict[str, Set[str]] = defaultdict(set)
    for doc in docs:
        for sy in doc.survey_numbers:
            # Exclude adjacent four-side neighbour boundaries where labeled (EN / KN / HI)
            ctx_l = (sy.context_snippet or "").lower()
            if not any(
                b in ctx_l
                for b in (
                    "north:", "south:", "east:", "west:",
                    "(north)", "(south)", "(east)", "(west)",
                    "ಪೂರ್ವಕ್ಕೆ", "ಪಶ್ಚಿಮಕ್ಕೆ", "ಉತ್ತರಕ್ಕೆ", "ದಕ್ಷಿಣಕ್ಕೆ", "ಚಕ್ಕುಬಂದಿ",
                )
            ):
                doc_surveys[doc.filename].add(sy.normalized_number.upper())
    all_main_surveys = set().union(*doc_surveys.values()) if doc_surveys else set()
    if len(doc_surveys) >= 2 and len(all_main_surveys) > 1:
        # Check if disjoint survey sets appear across primary docs
        first_set = next(iter(doc_surveys.values()))
        if any(s != first_set and not (s & first_set) for s in doc_surveys.values()):
            anomalies.append(
                {
                    "anomaly_type": "conflicting_survey_numbers",
                    "severity": "CRITICAL",
                    "summary": (
                        "Conflicting primary Survey Numbers across documents: "
                        + "; ".join(f"{fn}: {', '.join(sorted(vals))}" for fn, vals in doc_surveys.items())
                    ),
                    "source_documents": list(doc_surveys.keys()),
                    "page_numbers": [1],
                    "evidence_snippet": ", ".join(sorted(all_main_surveys)),
                }
            )

    # 6. Conflicting property measurements / extents
    extents: Dict[str, tuple[float, str, int]] = {}
    for doc in docs:
        for pg in doc.pages:
            for m in _EXTENT_SQFT_RE.finditer(pg.raw_text or ""):
                try:
                    num = float(m.group(1).replace(",", ""))
                    if num > 50:
                        extents[doc.filename] = (num, m.group(0), pg.page_number)
                        break
                except ValueError:
                    pass
    distinct_ext = {round(v[0], 1) for v in extents.values()}
    if len(distinct_ext) > 1:
        anomalies.append(
            {
                "anomaly_type": "conflicting_property_measurements",
                "severity": "HIGH",
                "summary": (
                    "Property extent discrepancy across records: "
                    + "; ".join(f"{fn}: {v[1]}" for fn, v in extents.items())
                ),
                "source_documents": list(extents.keys()),
                "page_numbers": [v[2] for v in extents.values()],
                "evidence_snippet": " | ".join(v[1] for v in extents.values()),
            }
        )

    # 7. Missing mortgage release / reconveyance evidence
    has_release_doc = any("release" in c or "reconveyance" in c for c in cats)
    for doc in docs:
        ma = doc.mortgage_analysis
        if ma and ma.is_mortgage_related:
            has_rel_text = any("release" in i.lower() or "reconveyance" in i.lower() for i in ma.instrument_types_detected)
            # Check explicit unreleased/active mortgage words vs nil encumbrance
            full_low = " ".join((p.raw_text or "").lower() for p in doc.pages)
            explicit_unreleased = any(
                k in full_low
                for k in (
                    "unreleased mortgage", "equitable mortgage", "active mortgage", "active charge",
                    "subsisting", "charge in favour", "no reconveyance", "no release deed",
                    "not released", "unreleased_flag", "ಅಡಮಾನ ಬಾಕಿ",
                )
            )
            if (not has_release_doc and not has_rel_text) or explicit_unreleased:
                anomalies.append(
                    {
                        "anomaly_type": "missing_mortgage_releases",
                        "severity": "CRITICAL" if explicit_unreleased else "HIGH",
                        "summary": f"Mortgage reference in '{doc.filename}' lacks a corresponding registered Release / Reconveyance Deed.",
                        "source_documents": [doc.filename],
                        "page_numbers": [1],
                        "evidence_snippet": ma.closure_or_release_evidence,
                    }
                )

    return {
        "chronology_events": chronology,
        "anomalies": anomalies,
        "anomaly_counts_by_type": {
            k: sum(1 for a in anomalies if a["anomaly_type"] == k)
            for k in (
                "missing_transactions",
                "impossible_date_sequences",
                "inconsistent_parties",
                "conflicting_survey_numbers",
                "duplicate_ownership_claims",
                "missing_mortgage_releases",
                "conflicting_property_measurements",
            )
        },
    }
