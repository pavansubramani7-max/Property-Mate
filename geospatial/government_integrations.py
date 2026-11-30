"""Authoritative Indian Government Land & Urban Portal Integration Metadata Registry.

Never scrapes restricted portals, bypasses CAPTCHA/auth, or simulates official API lookups.
Every integration records official source URL, access availability, access time, and honest disclosure.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List


def get_government_portal_registry(*, state_regime: str = "Karnataka") -> List[Dict[str, Any]]:
    """Return honest availability, provenance, and lookup instructions for official portals."""
    now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    return [
        {
            "portal_id": "bhoomi",
            "portal_name": "Bhoomi Land Records (Karnataka Revenue Dept.)",
            "jurisdiction": "Karnataka Rural / Surveyed Land",
            "records_covered": "RTC (Pahani), Mutation Register (MR), Kharab / Government Land Classification",
            "official_source_url": "https://landrecords.karnataka.gov.in/",
            "access_mode": "MANUAL_LOOKUP_REQUIRED",
            "api_available": False,
            "verification_status": "UNAVAILABLE_WITHOUT_OFFICIAL_ACCESS",
            "dataset_date": "Live official portal (not cached locally)",
            "accessed_at_utc": now_utc,
            "provenance": "Official Karnataka Revenue Portal Registry",
            "honest_disclosure": (
                "No live Bhoomi API credentials configured and automated scraping is disabled. "
                "Verify RTC/Mutation directly on Bhoomi before proceeding."
            ),
        },
        {
            "portal_id": "kaveri",
            "portal_name": "Kaveri Online Services (Dept. of Stamps & Registration)",
            "jurisdiction": state_regime,
            "records_covered": "Encumbrance Certificate (Form 15 / Form 16), Registered Sale / Mortgage / Release Deeds",
            "official_source_url": "https://kaveri.karnataka.gov.in/",
            "access_mode": "MANUAL_LOOKUP_REQUIRED",
            "api_available": False,
            "verification_status": "UNAVAILABLE_WITHOUT_OFFICIAL_ACCESS",
            "dataset_date": "Live SRO registry (not queried automatically)",
            "accessed_at_utc": now_utc,
            "provenance": "Dept. of Stamps and Registration Registry",
            "honest_disclosure": (
                "SRO portals require citizen OTP authentication. Obtain a certified 15-30 year EC "
                "and certified copies of all prior link deeds."
            ),
        },
        {
            "portal_id": "eswathu",
            "portal_name": "e-Swathu / e-Aasthi Municipal Property System",
            "jurisdiction": "Karnataka Gram Panchayat / Municipal ULB",
            "records_covered": "Form 9, Form 11A, Form 11B, E-Khata & BBMP Khata",
            "official_source_url": "https://eswathu.karnataka.gov.in/",
            "access_mode": "MANUAL_LOOKUP_REQUIRED",
            "api_available": False,
            "verification_status": "UNAVAILABLE_WITHOUT_OFFICIAL_ACCESS",
            "dataset_date": "Municipal ULB database (not cached locally)",
            "accessed_at_utc": now_utc,
            "provenance": "RDPR / Municipal Administration Registry",
            "honest_disclosure": "Verify A-Khata vs B-Khata / Form 9-11B status directly with municipal office / portal.",
        },
        {
            "portal_id": "bda_bmrda",
            "portal_name": "BDA / BMRDA / RERA Master Plan & Layout Approvals",
            "jurisdiction": "Bengaluru Urban / Rural Planning Authority",
            "records_covered": "Revised Master Plan (RMP Zoning), Layout Release Orders, Building Plans, RERA Registration",
            "official_source_url": "https://rera.karnataka.gov.in/",
            "access_mode": "MANUAL_LOOKUP_REQUIRED",
            "api_available": False,
            "verification_status": "UNAVAILABLE_WITHOUT_OFFICIAL_ACCESS",
            "dataset_date": "Planning Authority records (not fetched automatically)",
            "accessed_at_utc": now_utc,
            "provenance": "Urban Development & RERA Registry",
            "honest_disclosure": "Independently confirm CDP zoning, DC Conversion order, Release Order, and OC/CC.",
        },
        {
            "portal_id": "lake_swd_gis",
            "portal_name": "Karnataka Lake Conservation (KTCDA) & Stormwater Drain GIS",
            "jurisdiction": "Bengaluru & Karnataka Watershed Basin",
            "records_covered": "Lake Boundaries, Secondary/Primary Rajakaluve Corridors, Flood & Wetland Zones",
            "official_source_url": "https://kgis.ksrsac.in/",
            "access_mode": "SYNTHETIC_REFERENCE_CATALOG_ONLY",
            "api_available": False,
            "verification_status": "SCREENING_REFERENCE_ONLY",
            "dataset_date": "2025-11-01 (Synthetic Reference + Fixture GeoJSON/JSON)",
            "accessed_at_utc": now_utc,
            "provenance": "Internal Reference Geo Fixture + KGIS Portal Documentation",
            "honest_disclosure": (
                "Distance screening uses Property-Mate reference centroids/fixtures; official Village Map, "
                "FMB, and KTCDA/BBMP SWD survey boundaries must be verified by a licensed surveyor."
            ),
        },
        {
            "portal_id": "ecourts",
            "portal_name": "eCourts India & High Court Litigation Registry",
            "jurisdiction": "All Indian Civil / Revenue Courts",
            "records_covered": "Pending Suits, Injunctions, Partition Actions, Attachment Orders",
            "official_source_url": "https://services.ecourts.gov.in/",
            "access_mode": "MANUAL_LOOKUP_REQUIRED",
            "api_available": False,
            "verification_status": "UNAVAILABLE_WITHOUT_OFFICIAL_ACCESS",
            "dataset_date": "Live judicial docket (not scraped automatically)",
            "accessed_at_utc": now_utc,
            "provenance": "eCourts Public Registry",
            "honest_disclosure": (
                "Absence of litigation clauses in uploaded deeds does NOT confirm zero court cases; "
                "advocates must run party/survey searches on eCourts."
            ),
        },
    ]
