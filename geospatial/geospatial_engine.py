"""Dedicated Geospatial Verification Engine with Provider Abstraction, Coordinate Guardrails & Configurable Screening Bands."""

from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Protocol

from database.models import DocumentAnalysisResult, SessionVerificationResult
from geospatial.environmental_risk import scan_environmental_and_location_signals
from geospatial.government_integrations import get_government_portal_registry

_GIS_FIXTURE_PATH = (
    Path(__file__).resolve().parent.parent
    / "tests"
    / "fixtures"
    / "property_cases"
    / "gis_fixtures"
    / "lakes_and_drains.json"
)


@dataclass
class ScreeningBands:
    """Configurable proximity screening bands (screening aids only, NOT statutory buffer law)."""

    lake_screening_m: float = 150.0
    waterbody_screening_m: float = 200.0
    drain_screening_m: float = 100.0
    sewage_screening_m: float = 250.0
    flood_screening_m: float = 350.0
    protected_screening_m: float = 300.0


class BaseGeoProvider(Protocol):
    provider_name: str
    dataset_name: str
    dataset_date: str

    def list_features(self) -> List[Dict[str, Any]]: ...


class LocalReferenceGeoProvider:
    """Offline-capable reference GIS provider backed by synthetic/reference Bengaluru & fixture datasets."""

    def __init__(self, fixture_path: Path | None = None) -> None:
        self.fixture_path = fixture_path or _GIS_FIXTURE_PATH
        self.provider_name = "LocalReferenceGeoProvider"
        self.dataset_name = "Property-Mate Reference & Synthetic GIS Basin Catalog"
        self.dataset_date = "2025-11-15"

    def list_features(self) -> List[Dict[str, Any]]:
        features: List[Dict[str, Any]] = [
            {"feature_name": "Bellandur Lake", "kind": "lake", "lat": 12.9352, "lon": 77.6680, "source_dataset": "Bengaluru Basin Reference", "dataset_update_date": "2025-10-01"},
            {"feature_name": "Varthur Lake", "kind": "lake", "lat": 12.9408, "lon": 77.7418, "source_dataset": "Bengaluru Basin Reference", "dataset_update_date": "2025-10-01"},
            {"feature_name": "Agara Lake", "kind": "lake", "lat": 12.9209, "lon": 77.6422, "source_dataset": "Bengaluru Basin Reference", "dataset_update_date": "2025-10-01"},
            {"feature_name": "Ulsoor Lake", "kind": "lake", "lat": 12.9817, "lon": 77.6197, "source_dataset": "Bengaluru Basin Reference", "dataset_update_date": "2025-10-01"},
            {"feature_name": "Hebbal Lake", "kind": "lake", "lat": 13.0462, "lon": 77.5855, "source_dataset": "Bengaluru Basin Reference", "dataset_update_date": "2025-10-01"},
            {"feature_name": "K-100 Primary Stormwater Drain", "kind": "stormwater_drain", "lat": 12.9562, "lon": 77.5978, "source_dataset": "Bengaluru SWD Reference", "dataset_update_date": "2025-10-01"},
            {"feature_name": "Koramangala-Challaghatta Sewage Corridor", "kind": "sewage_infrastructure", "lat": 12.9310, "lon": 77.6510, "source_dataset": "BWSSB Reference STP/Channel", "dataset_update_date": "2025-10-01"},
            {"feature_name": "Indiranagar 100ft Main Road Corridor", "kind": "road_connectivity", "lat": 12.9784, "lon": 77.6408, "source_dataset": "Urban Road Network Reference", "dataset_update_date": "2025-10-01"},
            {"feature_name": "Peenya Industrial Estate Fringe", "kind": "industrial_facility", "lat": 13.0285, "lon": 77.5197, "source_dataset": "KIADB Industrial Zone Reference", "dataset_update_date": "2025-10-01"},
        ]
        if self.fixture_path.exists():
            try:
                loaded = json.loads(self.fixture_path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict) and isinstance(loaded.get("features"), list):
                    features.extend(loaded["features"])
            except Exception:
                pass
        return features


LOCALITY_CENTROID_CANDIDATES: Dict[str, tuple[float, float, str]] = {
    "indiranagar": (12.9784, 77.6408, "Indiranagar Candidate Locality"),
    "yelahanka": (13.1007, 77.5963, "Yelahanka Candidate Locality"),
    "whitefield": (12.9698, 77.7500, "Whitefield Candidate Locality"),
    "jayanagar": (12.9308, 77.5838, "Jayanagar Candidate Locality"),
    "green meadows": (12.9712, 77.6495, "Green Meadows Synthetic Fixture Locality"),
    "lakeview enclave": (12.9345, 77.6748, "Lakeview Enclave Synthetic Fixture Locality"),
}

_LABELLED_COORD_RE = re.compile(
    r"lat(?:itude)?\s*[:=]\s*([-+]?\d+(?:\.\d+)?)\s*[°]?\s*([NS]?)\s*[,;/|\s]+\s*"
    r"(?:lon(?:gitude)?|lng)\s*[:=]\s*([-+]?\d+(?:\.\d+)?)\s*[°]?\s*([EW]?)",
    re.IGNORECASE,
)

_PAIR_COORD_RE = re.compile(
    r"\b([-+]?\d{1,3}\.\d{3,7})\s*[,/]\s*([-+]?\d{1,3}\.\d{3,7})\b"
)


def haversine_meters(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle WGS-84 distance in meters."""
    r = 6_371_000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2.0) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2.0) ** 2
    return 2.0 * r * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))


def _validate_india_or_wgs84(
    lat_val: float,
    lon_val: float,
    *,
    source_document: str,
    page_number: int,
    raw_match: str,
    user_entered: bool = False,
) -> Dict[str, Any]:
    """Validate coordinates; explicitly catch invalid bounds and reversed India lat/lon."""
    if abs(lat_val) < 1e-6 and abs(lon_val) < 1e-6:
        return {
            "found": False,
            "lat": None,
            "lon": None,
            "validation_status": "INVALID_COORDINATES",
            "warning": "Zero/null coordinates (0.0, 0.0) rejected as invalid.",
            "source_document": source_document,
            "page_number": page_number,
            "raw_match": raw_match,
            "boundary_disclaimer": "No verified coordinates; boundary polygon unavailable.",
        }
    # Check India latitude (6..38) vs longitude (68..98) reversal explicitly
    if (68.0 <= lat_val <= 98.0) and (6.0 <= lon_val <= 38.0):
        return {
            "found": False,
            "lat": None,
            "lon": None,
            "raw_lat": lat_val,
            "raw_lon": lon_val,
            "validation_status": "REVERSED_COORDINATES",
            "warning": (
                f"Detected reversed latitude/longitude order ({lat_val}, {lon_val}): "
                "longitude value placed in latitude field. Confirm correct order before plotting."
            ),
            "source_document": source_document,
            "page_number": page_number,
            "raw_match": raw_match,
            "boundary_disclaimer": "Rejected reversed coordinates pending user/surveyor correction.",
        }
    if not (-90.0 <= lat_val <= 90.0 and -180.0 <= lon_val <= 180.0):
        return {
            "found": False,
            "lat": None,
            "lon": None,
            "validation_status": "INVALID_COORDINATES",
            "warning": f"Coordinates ({lat_val}, {lon_val}) exceed valid WGS-84 bounds (lat [-90,90], lon [-180,180]).",
            "source_document": source_document,
            "page_number": page_number,
            "raw_match": raw_match,
            "boundary_disclaimer": "Invalid WGS-84 coordinates rejected.",
        }
    return {
        "found": True,
        "lat": round(lat_val, 6),
        "lon": round(lon_val, 6),
        "validation_status": "USER_SUPPLIED" if user_entered else "EXTRACTED_FROM_DOCUMENT",
        "warning": "",
        "source_document": source_document,
        "page_number": page_number,
        "raw_match": raw_match,
        "boundary_disclaimer": (
            "Single point coordinate only — does NOT represent the full legal parcel boundary without a licensed survey sketch."
        ),
    }


def extract_and_validate_coordinates(
    docs: List[DocumentAnalysisResult],
    *,
    override_lat: Optional[float] = None,
    override_lon: Optional[float] = None,
) -> Dict[str, Any]:
    """Extract and validate coordinates from documents or manual inputs without silent guessing."""
    if override_lat is not None and override_lon is not None:
        return _validate_india_or_wgs84(
            float(override_lat),
            float(override_lon),
            source_document="User Supplied Input",
            page_number=0,
            raw_match=f"{override_lat}, {override_lon}",
            user_entered=True,
        )

    for doc in docs:
        for pg in doc.pages:
            txt = pg.raw_text or ""
            m = _LABELLED_COORD_RE.search(txt)
            if m:
                la = float(m.group(1)) * (-1 if m.group(2).upper() == "S" else 1)
                lo = float(m.group(3)) * (-1 if m.group(4).upper() == "W" else 1)
                return _validate_india_or_wgs84(
                    la, lo, source_document=doc.filename, page_number=pg.page_number, raw_match=m.group(0)
                )
            m2 = _PAIR_COORD_RE.search(txt)
            if m2:
                la, lo = float(m2.group(1)), float(m2.group(2))
                return _validate_india_or_wgs84(
                    la, lo, source_document=doc.filename, page_number=pg.page_number, raw_match=m2.group(0)
                )

    # Candidate locality fallback (strictly labeled UNVERIFIED)
    for doc in docs:
        low = " ".join((p.raw_text or "").lower() for p in doc.pages)
        for key, (la, lo, label) in LOCALITY_CENTROID_CANDIDATES.items():
            if key in low:
                return {
                    "found": True,
                    "lat": la,
                    "lon": lo,
                    "validation_status": "CANDIDATE LOCATION — UNVERIFIED",
                    "warning": (
                        f"Exact GPS coordinates missing in supplied documents; inferred centroid for '{label}'. "
                        "Marked CANDIDATE LOCATION — UNVERIFIED."
                    ),
                    "source_document": doc.filename,
                    "page_number": 1,
                    "raw_match": key,
                    "boundary_disclaimer": (
                        "Inferred locality point only (CANDIDATE LOCATION — UNVERIFIED); NOT a property boundary."
                    ),
                }

    return {
        "found": False,
        "lat": None,
        "lon": None,
        "validation_status": "MISSING_COORDINATES",
        "warning": "No valid latitude/longitude coordinates found in uploaded documents.",
        "source_document": "None",
        "page_number": 0,
        "raw_match": "",
        "boundary_disclaimer": "Coordinates absent; geospatial boundary check unavailable.",
    }


def evaluate_geospatial_intelligence(
    session_res: SessionVerificationResult,
    *,
    override_lat: Optional[float] = None,
    override_lon: Optional[float] = None,
    bands: Optional[ScreeningBands] = None,
    provider: Optional[BaseGeoProvider] = None,
    gis_available: bool = True,
) -> Dict[str, Any]:
    """Run complete Geospatial, Environmental & Government Integration Intelligence."""
    active_bands = bands or ScreeningBands()
    active_provider = provider or LocalReferenceGeoProvider()
    docs = session_res.documents
    coords = extract_and_validate_coordinates(
        docs, override_lat=override_lat, override_lon=override_lon
    )
    text_signals = scan_environmental_and_location_signals(docs)
    portals = get_government_portal_registry()

    findings: List[Dict[str, Any]] = []
    if not gis_available:
        findings.append(
            {
                "feature_name": "External GIS Dataset Unavailable",
                "feature_kind": "system_status",
                "distance_meters": None,
                "source_dataset": "N/A",
                "dataset_update_date": "N/A",
                "verification_status": "GIS_UNAVAILABLE",
                "risk_relevance": "INFORMATIONAL — Geospatial screening could not run because GIS provider is disabled/offline.",
                "applicable_regulation_if_verified": "Verify location manually on KGIS / Bhoomi / SWD Village Map.",
                "required_next_action": "Enable authorized GIS provider or supply official village/FMB map.",
            }
        )
    elif coords.get("found") and coords.get("lat") is not None and coords.get("lon") is not None:
        plat = float(coords["lat"])
        plon = float(coords["lon"])
        coord_is_unverified = "UNVERIFIED" in str(coords.get("validation_status", ""))

        for feat in active_provider.list_features():
            dist = round(haversine_meters(plat, plon, float(feat["lat"]), float(feat["lon"])), 1)
            kind = str(feat.get("kind", "waterbody"))
            if kind == "lake":
                thresh = active_bands.lake_screening_m
                reg = "Jurisdiction-specific Lake Buffer / Karnataka Tank Conservation & Development Authority norms (must be verified from official survey)."
            elif kind in {"stormwater_drain", "waterbody"}:
                thresh = active_bands.drain_screening_m if kind == "stormwater_drain" else active_bands.waterbody_screening_m
                reg = "Municipal Primary/Secondary SWD setback rules under RMP / Town Planning Act (must be verified on official FMB/Village Map)."
            elif kind == "sewage_infrastructure":
                thresh = active_bands.sewage_screening_m
                reg = "Pollution Control Board / BWSSB STP & sewerage setback guidelines."
            elif kind == "flood_zone":
                thresh = active_bands.flood_screening_m
                reg = "Disaster Management & Urban Flood Catchment Zoning norms."
            elif kind == "protected_area":
                thresh = active_bands.protected_screening_m
                reg = "Forest / Eco-Sensitive Zone / Protected Heritage notification."
            elif kind == "govt_restricted_zone":
                thresh = 50.0
                reg = "Revenue / KIADB / BDA Acquisition Notification (must be confirmed with issuing authority)."
            elif kind == "road_connectivity":
                thresh = 250.0
                reg = "Verify road width & public right-of-way under municipal sanction records."
            else:
                thresh = 500.0
                reg = "Industrial / Surrounding Land-Use compatibility under Comprehensive Development Plan."

            within_screen = dist <= thresh
            if kind in {"govt_restricted_zone", "protected_area"} and within_screen:
                relevance = "HIGH_SCREENING_ALERT"
            elif kind in {"lake", "stormwater_drain", "sewage_infrastructure", "flood_zone"} and within_screen:
                relevance = "PROXIMITY_SCREENING_ALERT"
            elif kind == "road_connectivity":
                relevance = "CONNECTIVITY_INDICATOR"
            else:
                relevance = "OUTSIDE_SCREENING_BAND"

            ver_status = (
                "SUSPECTED_CANDIDATE_POINT_UNVERIFIED"
                if coord_is_unverified
                else ("SYNTHETIC_OR_REFERENCE_SCREENING" if within_screen else "OUTSIDE_CONFIGURED_BAND")
            )
            action = (
                f"Verify exact survey boundary against {feat.get('source_dataset', 'official survey map')} "
                "(a nearby lake/feature is NOT proof of illegality without survey overlap)."
                if within_screen
                else "No screening proximity overlap flagged on reference catalog; confirm FMB on site."
            )
            findings.append(
                {
                    "feature_name": feat["feature_name"],
                    "feature_kind": kind,
                    "lat": feat["lat"],
                    "lon": feat["lon"],
                    "distance_meters": dist,
                    "screening_band_m": thresh,
                    "within_screening_band": within_screen,
                    "source_dataset": feat.get("source_dataset", active_provider.dataset_name),
                    "dataset_update_date": feat.get("dataset_update_date", active_provider.dataset_date),
                    "verification_status": ver_status,
                    "risk_relevance": relevance,
                    "applicable_regulation_if_verified": reg,
                    "required_next_action": action,
                }
            )
        findings.sort(key=lambda x: x["distance_meters"] if x["distance_meters"] is not None else 1e9)

    # Check coordinate vs survey locality mismatch signal
    survey_docs = [s.normalized_number for d in docs for s in d.survey_numbers]
    coord_vs_survey_note = (
        "Coordinates extracted alongside survey references; licensed surveyor must confirm coordinate-to-FMB alignment."
        if (coords.get("found") and survey_docs)
        else "Cannot cross-verify GPS coordinates against Survey Sketch because either coordinates or survey numbers are incomplete."
    )

    return {
        "provider": active_provider.provider_name,
        "dataset_name": active_provider.dataset_name,
        "dataset_update_date": active_provider.dataset_date,
        "gis_available": gis_available,
        "evaluated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
        "screening_bands_meters": {
            "lake_screening_m": active_bands.lake_screening_m,
            "waterbody_screening_m": active_bands.waterbody_screening_m,
            "drain_screening_m": active_bands.drain_screening_m,
            "sewage_screening_m": active_bands.sewage_screening_m,
            "flood_screening_m": active_bands.flood_screening_m,
            "protected_screening_m": active_bands.protected_screening_m,
        },
        "screening_disclaimer": (
            "Proximity bands are configurable technical screening indicators only. Statutory buffer applicability "
            "must be verified from jurisdiction-specific official notifications and physical FMB survey maps."
        ),
        "coordinates": coords,
        "geospatial_findings": findings,
        "document_environmental_signals": text_signals,
        "government_integrations": portals,
        "coordinate_vs_survey_note": coord_vs_survey_note,
    }
