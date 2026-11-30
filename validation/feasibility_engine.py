"""Geospatial Coordinate Extractor, Lake/Drain Buffer Detector & NLP+ML Buy-Feasibility Engine."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

from database.models import DocumentAnalysisResult, SessionVerificationResult

# Verified reference waterbodies & primary stormwater corridors (Bengaluru basin reference catalog)
REFERENCE_WATER_FEATURES: List[Dict[str, Any]] = [
    {"name": "Bellandur Lake", "kind": "lake", "lat": 12.9352, "lon": 77.6680, "buffer_alert_m": 450, "severity": "CRITICAL"},
    {"name": "Yamalur / Bellandur Wetland Fringe", "kind": "lake", "lat": 12.9279, "lon": 77.6762, "buffer_alert_m": 500, "severity": "CRITICAL"},
    {"name": "Varthur Lake", "kind": "lake", "lat": 12.9408, "lon": 77.7418, "buffer_alert_m": 400, "severity": "CRITICAL"},
    {"name": "Agara Lake", "kind": "lake", "lat": 12.9209, "lon": 77.6422, "buffer_alert_m": 300, "severity": "HIGH"},
    {"name": "Ulsoor Lake", "kind": "lake", "lat": 12.9817, "lon": 77.6197, "buffer_alert_m": 300, "severity": "HIGH"},
    {"name": "Hebbal Lake", "kind": "lake", "lat": 13.0462, "lon": 77.5855, "buffer_alert_m": 350, "severity": "HIGH"},
    {"name": "Sankey Tank", "kind": "lake", "lat": 13.0085, "lon": 77.5739, "buffer_alert_m": 250, "severity": "HIGH"},
    {"name": "Yelahanka Lake", "kind": "lake", "lat": 13.1005, "lon": 77.6001, "buffer_alert_m": 350, "severity": "HIGH"},
    {"name": "Rachenahalli Lake", "kind": "lake", "lat": 13.0592, "lon": 77.6263, "buffer_alert_m": 300, "severity": "HIGH"},
    {"name": "Shanti Nagar Primary Stormwater Drain (K-100 Valley)", "kind": "drain", "lat": 12.9562, "lon": 77.5978, "buffer_alert_m": 300, "severity": "CRITICAL"},
    {"name": "Koramangala–Challaghatta Sewage & Stormwater Valley", "kind": "drain", "lat": 12.9310, "lon": 77.6510, "buffer_alert_m": 450, "severity": "CRITICAL"},
    {"name": "Vrishabhavathi Sewage & Drain Channel", "kind": "drain", "lat": 12.9465, "lon": 77.5345, "buffer_alert_m": 400, "severity": "CRITICAL"},
]

LOCALITY_CENTROIDS: Dict[str, Tuple[float, float, str]] = {
    "indiranagar": (12.9784, 77.6408, "Indiranagar Residential Grid, Bengaluru"),
    "yelahanka": (13.1007, 77.5963, "Yelahanka Taluk, Bengaluru North"),
    "bellandur": (12.9279, 77.6762, "Bellandur–Yamalur Lake Basin, Bengaluru"),
    "yamalur": (12.9279, 77.6762, "Yamalur–Bellandur Catchment, Bengaluru"),
    "shanti nagar": (12.9562, 77.5978, "Shanti Nagar Stormwater Corridor, Bengaluru"),
    "whitefield": (12.9698, 77.7500, "Whitefield Zone, Bengaluru East"),
    "jayanagar": (12.9308, 77.5838, "Jayanagar Approved Layout, Bengaluru"),
    "koramangala": (12.9352, 77.6245, "Koramangala Valley, Bengaluru"),
    "varthur": (12.9408, 77.7418, "Varthur Lake Basin, Bengaluru"),
    "hebbal": (13.0358, 77.5970, "Hebbal Lake Basin, Bengaluru"),
}

_DECIMAL_LATLON_RE = re.compile(
    r"(?:lat(?:itude)?\s*[:=]?\s*(-?\d{1,2}\.\d{3,7})\s*[°]?\s*[NS]?)\s*[,;/\s]+\s*"
    r"(?:(?:lon(?:gitude)?|lng)\s*[:=]?\s*(-?\d{1,3}\.\d{3,7})\s*[°]?\s*[EW]?)|"
    r"(-?\d{1,2}\.\d{3,7})\s*[°]?\s*([NS])\s*[,;/\s]+\s*(-?\d{1,3}\.\d{3,7})\s*[°]?\s*([EW])",
    re.IGNORECASE,
)


def haversine_meters(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance between two WGS-84 coordinates in meters."""
    r = 6_371_000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2.0) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2.0) ** 2
    return 2.0 * r * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))


def extract_coordinates_from_documents(
    docs: List[DocumentAnalysisResult],
    override_lat: Optional[float] = None,
    override_lon: Optional[float] = None,
) -> Dict[str, Any]:
    """Extract explicit WGS-84 coordinates from document text or match named locality corridor honestly."""
    if override_lat and override_lon and (-90 <= override_lat <= 90) and (-180 <= override_lon <= 180):
        return {
            "found": True,
            "lat": float(override_lat),
            "lon": float(override_lon),
            "provenance": "User-entered coordinates",
            "source_document": "User Override",
            "page_number": 0,
            "raw_match": f"{override_lat:.6f}, {override_lon:.6f}",
        }

    for doc in docs:
        for pg in doc.pages:
            txt = pg.raw_text or ""
            m = _DECIMAL_LATLON_RE.search(txt)
            if m:
                if m.group(1) and m.group(2):
                    lat_v, lon_v = float(m.group(1)), float(m.group(2))
                else:
                    lat_v = float(m.group(3)) * (-1 if m.group(4).upper() == "S" else 1)
                    lon_v = float(m.group(5)) * (-1 if m.group(6).upper() == "W" else 1)
                if 6.0 <= lat_v <= 38.0 and 68.0 <= lon_v <= 98.0:
                    return {
                        "found": True,
                        "lat": round(lat_v, 6),
                        "lon": round(lon_v, 6),
                        "provenance": "Extracted explicitly from document",
                        "source_document": doc.filename,
                        "page_number": pg.page_number,
                        "raw_match": m.group(0).strip(),
                    }

    # Check locality corridor mentioned explicitly in supplied documents
    for doc in docs:
        full_low = " ".join((p.raw_text or "").lower() for p in doc.pages)
        for loc_key, (lat_v, lon_v, label) in LOCALITY_CENTROIDS.items():
            if loc_key in full_low:
                return {
                    "found": True,
                    "lat": lat_v,
                    "lon": lon_v,
                    "provenance": f"Named locality estimate ({label})",
                    "source_document": doc.filename,
                    "page_number": 1,
                    "raw_match": loc_key.title(),
                }

    return {
        "found": False,
        "lat": None,
        "lon": None,
        "provenance": "No latitude/longitude coordinates found in uploaded documents",
        "source_document": "None",
        "page_number": 0,
        "raw_match": "",
    }


def _scan_text_hazards(docs: List[DocumentAnalysisResult]) -> Dict[str, List[Dict[str, Any]]]:
    """Scan all pages via NLP patterns for Lake, Sewage/Drain, Govt Restriction & Legal/Financial hazards."""
    buckets: Dict[str, List[Dict[str, Any]]] = {
        "lake": [],
        "sewage_drain": [],
        "govt_restriction": [],
        "legal_defect": [],
    }
    rules = [
        (
            "lake",
            "CRITICAL",
            re.compile(
                r"\b(?:lake\s*bed|lakebed|rajakaluve|tank\s*bund|kere|bellandur\s+lake|varthur\s+lake|ulsoor\s+lake|"
                r"hebbal\s+lake|lake\s+buffer|buffer\s+zone\s+of\s+lake|wetland|flood\s*plain|floodplain|catchment)\b",
                re.IGNORECASE,
            ),
            "Lake / Waterbody Buffer Signal",
        ),
        (
            "sewage_drain",
            "CRITICAL",
            re.compile(
                r"\b(?:sewage|sewer(?:age)?|storm\s*water\s+drain|stormwater\s+drain|primary\s+drain|"
                r"nala|nallah|open\s+drain|effluent|drainage\s+channel)\b",
                re.IGNORECASE,
            ),
            "Sewage / Primary Stormwater Drain Risk",
        ),
        (
            "govt_restriction",
            "CRITICAL",
            re.compile(
                r"\b(?:government\s+land|gomal|karab|kharab|khadam|inam\s+land|forest\s+land|"
                r"green\s*belt|land\s+acquisition|kiadb\s+notification|bda\s+acquisition|b-khata|b\s+khata|"
                r"without\s+dc\s+conversion|conversion\s+pending|unconverted\s+agricultural)\b",
                re.IGNORECASE,
            ),
            "Government / Zoning / B-Khata Restriction",
        ),
        (
            "legal_defect",
            "HIGH",
            re.compile(
                r"\b(?:stay\s+order|injunction|civil\s+suit|o\.?s\.?\s*no\.|attachment\s+order|"
                r"unreleased\s+mortgage|equitable\s+mortgage\s+active|lis\s+pendens|disputed\s+title|"
                r"encroachment\s+notice|demolition\s+notice)\b",
                re.IGNORECASE,
            ),
            "Legal Suit / Active Mortgage / Notice Flag",
        ),
    ]

    seen = set()
    for doc in docs:
        for pg in doc.pages:
            lines = (pg.raw_text or "").splitlines()
            for line in lines:
                clean = line.strip()
                if not clean:
                    continue
                for bkey, sev, pat, label in rules:
                    m = pat.search(clean)
                    if m:
                        tok = (bkey, doc.filename, m.group(0).lower())
                        if tok in seen:
                            continue
                        seen.add(tok)
                        buckets[bkey].append(
                            {
                                "bucket": bkey,
                                "severity": sev,
                                "title": f"{label}: '{m.group(0)}'",
                                "snippet": clean[:190],
                                "source_document": doc.filename,
                                "page_number": pg.page_number,
                            }
                        )
    return buckets


def evaluate_property_buy_feasibility(
    session_res: SessionVerificationResult,
    *,
    override_lat: Optional[float] = None,
    override_lon: Optional[float] = None,
) -> Dict[str, Any]:
    """Compute holistic Property Buy-Feasibility Score (0-100), Geo/Lake/Drain Alerts & Map Payload."""
    docs = session_res.documents
    coords = extract_coordinates_from_documents(docs, override_lat=override_lat, override_lon=override_lon)
    hazards = _scan_text_hazards(docs)

    alerts: List[Dict[str, Any]] = []
    nearest_water: List[Dict[str, Any]] = []
    lake_penalty = 0.0
    drain_penalty = 0.0
    govt_penalty = 0.0
    legal_penalty = 0.0
    enc_penalty = 0.0

    # 1. Geospatial proximity analysis when latitude/longitude exist
    if coords["found"] and coords["lat"] is not None and coords["lon"] is not None:
        plat, plon = float(coords["lat"]), float(coords["lon"])
        for feat in REFERENCE_WATER_FEATURES:
            dist = round(haversine_meters(plat, plon, feat["lat"], feat["lon"]), 1)
            entry = {**feat, "distance_meters": dist}
            nearest_water.append(entry)
            if dist <= feat["buffer_alert_m"]:
                if feat["kind"] == "lake":
                    lake_penalty = max(lake_penalty, 78.0 if dist <= 150 else 58.0)
                    alerts.append(
                        {
                            "category": "LAKE_BUFFER_ALERT",
                            "severity": "CRITICAL",
                            "title": f"Lake Buffer Alert: Within {dist:.0f}m of {feat['name']}",
                            "message": (
                                f"Property coordinates ({plat:.4f}, {plon:.4f}) lie {dist:.0f}m from {feat['name']} "
                                f"(NGT / municipal 30m–75m lake buffer & flood catchment zone)."
                            ),
                            "source_document": coords["source_document"],
                            "page_number": coords["page_number"],
                            "distance_meters": dist,
                        }
                    )
                else:
                    drain_penalty = max(drain_penalty, 75.0)
                    alerts.append(
                        {
                            "category": "STORMWATER_DRAIN_ALERT",
                            "severity": "CRITICAL",
                            "title": f"Stormwater / Sewage Drain Buffer Alert: {dist:.0f}m from {feat['name']}",
                            "message": (
                                f"Coordinates lie {dist:.0f}m from {feat['name']}. Primary drains carry strict no-construction "
                                "buffer restrictions and flooding/sewage backflow risk."
                            ),
                            "source_document": coords["source_document"],
                            "page_number": coords["page_number"],
                            "distance_meters": dist,
                        }
                    )
        nearest_water.sort(key=lambda x: x["distance_meters"])

    # 2. Textual NLP Hazard Alerts
    for item in hazards["lake"]:
        lake_penalty = min(95.0, max(lake_penalty, 45.0) + 20.0)
        alerts.append(
            {
                "category": "LAKE_TEXT_ALERT",
                "severity": "CRITICAL",
                "title": item["title"],
                "message": f"Document excerpt flags waterbody/lake-buffer proximity: \"{item['snippet']}\"",
                "source_document": item["source_document"],
                "page_number": item["page_number"],
            }
        )

    for item in hazards["sewage_drain"]:
        drain_penalty = min(95.0, max(drain_penalty, 45.0) + 22.0)
        alerts.append(
            {
                "category": "SEWAGE_DRAIN_TEXT_ALERT",
                "severity": "CRITICAL",
                "title": item["title"],
                "message": f"Document excerpt flags sewage/stormwater drain proximity: \"{item['snippet']}\"",
                "source_document": item["source_document"],
                "page_number": item["page_number"],
            }
        )

    for item in hazards["govt_restriction"]:
        govt_penalty = min(95.0, govt_penalty + 35.0)
        alerts.append(
            {
                "category": "GOVT_REGULATORY_ALERT",
                "severity": "CRITICAL",
                "title": item["title"],
                "message": f"Regulatory / B-Khata / Government land risk signal: \"{item['snippet']}\"",
                "source_document": item["source_document"],
                "page_number": item["page_number"],
            }
        )

    for item in hazards["legal_defect"]:
        legal_penalty = min(95.0, legal_penalty + 34.0)
        alerts.append(
            {
                "category": "LEGAL_LITIGATION_ALERT",
                "severity": "HIGH",
                "title": item["title"],
                "message": f"Legal / litigation / active notice clause detected: \"{item['snippet']}\"",
                "source_document": item["source_document"],
                "page_number": item["page_number"],
            }
        )

    # 3. Incorporate Calibrated ML Discrepancy & Risk Engine Signals
    high_findings = sum(
        1
        for d in docs
        for f in d.findings
        if f.discrepancy_classification in {"Discrepancy detected", "Possible match", "Requires human review"}
    )
    if high_findings:
        legal_penalty = min(95.0, legal_penalty + high_findings * 14.0)

    for d in docs:
        if d.khata_analysis and (d.khata_analysis.khata_type_detected or "").upper() == "B-KHATA":
            govt_penalty = min(95.0, max(govt_penalty, 55.0))
        if d.mortgage_analysis and d.mortgage_analysis.is_mortgage_related:
            has_rel = any("Release" in i or "Reconveyance" in i for i in d.mortgage_analysis.instrument_types_detected)
            if not has_rel:
                enc_penalty = min(95.0, max(enc_penalty, 65.0))
                alerts.append(
                    {
                        "category": "ENCUMBRANCE_ALERT",
                        "severity": "CRITICAL",
                        "title": f"Active / Unreleased Mortgage Detected ({d.filename})",
                        "message": "Mortgage instrument noted without a matching Release / Reconveyance Deed in supplied records.",
                        "source_document": d.filename,
                        "page_number": 1,
                    }
                )

    cross_conflicts = sum(1 for cf in session_res.cross_document_findings if cf.status.value != "Extracted and checked")
    if cross_conflicts:
        legal_penalty = min(95.0, legal_penalty + cross_conflicts * 15.0)

    # Missing foundational records penalty (if single-doc lacking EC or Khata/Mother Deed)
    cats_present = {d.selected_category.lower() for d in docs}
    has_ec = any("encumbrance" in c or "ec" in c or "form 15" in c or "form 16" in c for c in cats_present)
    has_khata = any("khata" in c for c in cats_present)
    if not has_ec:
        enc_penalty = min(95.0, enc_penalty + 22.0)
    if not has_khata:
        govt_penalty = min(95.0, govt_penalty + 12.0)

    # Compute transparent positive Sub-Scores (100 = cleanest, 0 = worst)
    title_legal_score = round(max(5.0, 100.0 - legal_penalty), 1)
    lake_buffer_score = round(max(5.0, 100.0 - lake_penalty), 1)
    drain_safety_score = round(max(5.0, 100.0 - drain_penalty), 1)
    encumbrance_score = round(max(5.0, 100.0 - enc_penalty), 1)
    govt_compliance_score = round(max(5.0, 100.0 - govt_penalty), 1)

    buy_score = round(
        0.30 * title_legal_score
        + 0.25 * lake_buffer_score
        + 0.15 * drain_safety_score
        + 0.15 * encumbrance_score
        + 0.15 * govt_compliance_score,
        1,
    )

    critical_count = sum(1 for a in alerts if a["severity"] == "CRITICAL")
    if critical_count >= 2 or buy_score < 48.0:
        buy_score = min(buy_score, 44.0)
        verdict = "NOT FEASIBLE — CRITICAL LEGAL / LAKE / DRAIN RISKS (DO NOT PROCEED)"
        verdict_band = "NOT_FEASIBLE"
    elif critical_count == 1 or buy_score < 74.0:
        verdict = "CONDITIONAL — VERIFY IDENTIFIED RISKS & ORIGINAL RECORDS BEFORE BUYING"
        verdict_band = "CONDITIONAL"
    else:
        verdict = "IDEAL / FEASIBLE TO PROCEED (SUBJECT TO ADVOCATE ORIGINAL VERIFICATION)"
        verdict_band = "IDEAL"

    mean_cls_conf = round(sum(float(d.category_confidence or 0.8) for d in docs) / max(1, len(docs)), 3)

    return {
        "buy_score": buy_score,
        "verdict": verdict,
        "verdict_band": verdict_band,
        "ml_model_confidence": mean_cls_conf,
        "sub_scores": {
            "Title & Legal Compliance": title_legal_score,
            "Lake & Waterbody Buffer Safety": lake_buffer_score,
            "Sewage / Stormwater Drain Safety": drain_safety_score,
            "Encumbrance & Debt Clarity": encumbrance_score,
            "Municipal / Govt Feasibility": govt_compliance_score,
        },
        "coordinates": coords,
        "nearest_water_features": nearest_water[:5],
        "alerts": alerts,
        "lake_alert_active": any("LAKE" in a["category"] for a in alerts),
        "drain_alert_active": any("DRAIN" in a["category"] for a in alerts),
        "govt_alert_active": any("GOVT" in a["category"] for a in alerts),
    }
