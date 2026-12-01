"""Synthetic Watermarked Property Test Case Generator (Part 8).

All names, registration numbers, coordinates, and tax IDs are strictly fictional
and every page carries a visible 'SAMPLE / NOT VALID FOR LEGAL USE' watermark.
"""

from __future__ import annotations

import io
import json
from pathlib import Path
from typing import Dict, List, Tuple

FIXTURES_ROOT = Path(__file__).resolve().parent


def _render_watermarked_pdf(heading: str, lines: List[str]) -> bytes:
    from reportlab.lib.colors import Color
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    w, h = A4

    # Visible Diagonal Watermark (SAMPLE / NOT VALID FOR LEGAL USE)
    c.saveState()
    c.translate(w * 0.5, h * 0.5)
    c.rotate(36)
    c.setFont("Helvetica-Bold", 28)
    c.setFillColor(Color(0.75, 0.25, 0.25, alpha=0.16))
    c.drawCentredString(0, 0, "SAMPLE / NOT VALID FOR LEGAL USE")
    c.restoreState()

    # Header Banner
    c.setFont("Helvetica-Bold", 8.5)
    c.setFillColor(Color(0.55, 0.15, 0.15))
    c.drawString(48, h - 28, "SYNTHETIC TEST FIXTURE — SAMPLE / NOT VALID FOR LEGAL USE")

    c.setFillColor(Color(0.06, 0.09, 0.16))
    c.setFont("Helvetica-Bold", 12.5)
    c.drawString(48, h - 52, heading)

    y = h - 78
    c.setFont("Helvetica", 10.0)
    for ln in lines:
        c.drawString(48, y, ln)
        y -= 17
        if y < 56:
            c.showPage()
            c.saveState()
            c.translate(w * 0.5, h * 0.5)
            c.rotate(36)
            c.setFont("Helvetica-Bold", 28)
            c.setFillColor(Color(0.75, 0.25, 0.25, alpha=0.16))
            c.drawCentredString(0, 0, "SAMPLE / NOT VALID FOR LEGAL USE")
            c.restoreState()
            c.setFillColor(Color(0.06, 0.09, 0.16))
            c.setFont("Helvetica", 10.0)
            y = h - 60

    c.showPage()
    c.save()
    return buf.getvalue()


def build_green_meadows_bundle() -> List[Tuple[str, bytes, str]]:
    """CASE A — IDEAL DOCUMENTARY CASE: GREEN MEADOWS (Coherent 14-document synthetic bundle)."""
    common = [
        "Project / Layout: Green Meadows Synthetic Approved Layout",
        "Survey No. 142/1",
        "Property Extent: 2,400 sq. ft.",
        "Village: Green Meadows East",
        "Taluk: Model Taluk North",
        "District: Bengaluru Urban (Synthetic Test Fixture)",
        "Latitude: 12.9712, Longitude: 77.6495",
        "Seller: Vikramaditya Shenoy",
        "Buyer: Nandini Kulkarni",
        "Previous Owner: Harishchandra Rao",
        "Khata Number: SYN-GM-AKH-4410 (A-Khata)",
    ]
    specs: List[Tuple[str, str, List[str]]] = [
        ("01_GM_Mother_Deed_1991.pdf", "Mother Deed", [
            "SYNTHETIC MOTHER DEED (ROOT OF TITLE — 1991)",
            "Document Date: 10-04-1991",
            "Registration Date: 15-04-1991",
            "Registration No: SYN-GM-1991-0118",
            "Sub-Registrar Office: Model East Office",
            "Seller: Harishchandra Rao",
            "Buyer: Vikramaditya Shenoy",
            "Survey No. 142/1",
            "Property Extent: 2,400 sq. ft.",
            "Village: Green Meadows East",
            "Taluk: Model Taluk North",
            "District: Bengaluru Urban",
            "Latitude: 12.9712, Longitude: 77.6495",
            "Note: Original 1991 allotment conveyance establishing 34-year root of title.",
        ]),
        ("02_GM_Sale_Deed_2025.pdf", "Sale Deed", [
            "SYNTHETIC DEED OF ABSOLUTE SALE (SALE DEED)",
            "Document Date: 14-07-2025",
            "Registration Date: 18-07-2025",
            "Registration No: SYN-GM-2025-8821",
            "Sub-Registrar Office: Model East Office",
            "Sale Consideration: Rs. 1,25,00,000/-",
            "Executed under Section 54 of the Transfer of Property Act, 1882 & Section 17 Registration Act, 1908.",
            "Witness 1: Prasad Hegde | Witness 2: Suma Kamath",
            "North: 40 Feet Layout Road | South: Site No. 22 | East: Park Zone | West: Site No. 20",
            *common,
        ]),
        ("03_GM_Encumbrance_Certificate_34Yr.pdf", "Encumbrance Certificate (EC)", [
            "SYNTHETIC ENCUMBRANCE CERTIFICATE (FORM 16 — NIL ENCUMBRANCE 1991–2025)",
            "Document Date: 16-07-2025",
            "Registration No: SYN-GM-EC-2025-99",
            "Entry 1 (15-04-1991): Root Mother Deed Reg SYN-GM-1991-0118.",
            "Entry 2 (12-09-2010): Conveyance Reg SYN-GM-2010-4410 to Vikramaditya Shenoy.",
            "Nil Active Mortgages, Nil Charges, Nil Court Attachments.",
            *common,
        ]),
        ("04_GM_RTC_Pahani.pdf", "RTC (Pahani)", [
            "SYNTHETIC RECORD OF RIGHTS, TENANCY & CROPS (RTC / PAHANI)",
            "Document Date: 02-06-2025",
            "Registration No: SYN-GM-RTC-2025",
            "Land Classification: Converted Non-Agricultural Urban Residential Parcel",
            *common,
        ]),
        ("05_GM_Mutation_Record.pdf", "Mutation Register", [
            "SYNTHETIC MUTATION REGISTER EXTRACT (MR NO. H14/2010-11)",
            "Document Date: 10-11-2010",
            "Registration No: SYN-GM-MR-2010",
            "Mutation approved transferring Khata entry from Harishchandra Rao to Vikramaditya Shenoy.",
            *common,
        ]),
        ("06_GM_Khata_Certificate.pdf", "Khata Certificate & Extract", [
            "SYNTHETIC MUNICIPAL A-KHATA CERTIFICATE",
            "Document Date: 01-07-2025",
            "Registration No: SYN-GM-KHC-2025",
            "Municipal Property ID: SYN-PID-142-21",
            "Classification: Approved A-Khata Residential Plot",
            *common,
        ]),
        ("07_GM_Khata_Extract.pdf", "Khata Certificate & Extract", [
            "SYNTHETIC MUNICIPAL A-KHATA ASSESSMENT EXTRACT",
            "Document Date: 01-07-2025",
            "Registration No: SYN-GM-KHE-2025",
            "Annual Assessment Value Recorded. Built Area Plan Approved.",
            *common,
        ]),
        ("08_GM_Tax_Receipts_Continuous.pdf", "Tax Receipt", [
            "SYNTHETIC CONTINUOUS PROPERTY TAX PAID RECEIPTS (2020–2026)",
            "Document Date: 05-06-2025",
            "Registration No: SYN-GM-TAX-2025",
            "Property Tax Paid Rs. 16,200/- for 2025-26. Zero arrears across continuous assessment years.",
            *common,
        ]),
        ("09_GM_Land_Conversion_Order.pdf", "Conversion Order", [
            "SYNTHETIC OFFICIAL LAND CONVERSION ORDER (DC CONVERSION)",
            "Document Date: 05-08-2008",
            "Registration No: SYN-GM-ALN-2008-19",
            "Deputy Commissioner Conversion granted for non-agricultural residential layout use.",
            *common,
        ]),
        ("10_GM_Approved_Layout_Plan.pdf", "Layout Plan Approval", [
            "SYNTHETIC SANCTIONED RESIDENTIAL LAYOUT PLAN APPROVAL",
            "Document Date: 20-02-2009",
            "Registration No: SYN-GM-BDA-2009",
            "Layout Release Order granted covering roads, civic amenities & Site No. 21.",
            *common,
        ]),
        ("11_GM_Survey_Sketch_FMB.pdf", "Survey Sketch", [
            "SYNTHETIC LICENSED SURVEY SKETCH & CHAKBANDI",
            "Document Date: 12-06-2025",
            "Registration No: SYN-GM-FMB-2025",
            "Dimensions: 40 ft x 60 ft = 2,400 sq. ft.",
            "North: 40 Feet Layout Road | South: Site No. 22 | East: Park Zone | West: Site No. 20",
            *common,
        ]),
        ("12_GM_Seller_Identity_Authority.pdf", "Affidavit of Ownership", [
            "SYNTHETIC SELLER IDENTITY & OWNERSHIP AUTHORITY DECLARATION",
            "Document Date: 12-07-2025",
            "Registration No: SYN-GM-ID-2025",
            "Self-executed conveyance by principal holder Vikramaditya Shenoy (no GPA delegation required).",
            *common,
        ]),
        ("13_GM_Building_Sanction_Approval.pdf", "Building Plan & Occupancy Certificate", [
            "SYNTHETIC SANCTIONED BUILDING PLAN & OCCUPANCY APPROVAL",
            "Document Date: 18-05-2025",
            "Registration No: SYN-GM-BLD-2025",
            "Ground + 1 residential plan sanction & commencement clearance verified.",
            *common,
        ]),
        ("14_GM_Utility_Clearance_Note.pdf", "Other Property Record", [
            "SYNTHETIC SUPPLEMENTARY UTILITY & NO-ARREARS NOTE",
            "Document Date: 10-07-2025",
            "Registration No: SYN-GM-UTL-2025",
            "Municipal water & electricity meter clearance attached.",
            *common,
        ]),
    ]
    return [(fn, _render_watermarked_pdf(fn.replace(".pdf", ""), lines), cat) for fn, cat, lines in specs]


def build_lakeview_enclave_bundle() -> List[Tuple[str, bytes, str]]:
    """CASE B — NON-IDEAL HIGH-RISK DOCUMENTARY CASE: LAKEVIEW ENCLAVE (10 planted defects)."""
    specs: List[Tuple[str, str, List[str]]] = [
        ("01_LV_Sale_Deed_2025.pdf", "Sale Deed", [
            "SYNTHETIC DRAFT SALE DEED — LAKEVIEW ENCLAVE (PLANTED HIGH-RISK CASE)",
            "Document Date: 20-08-2025",
            "Registration Date: 12-08-2025",  # Planted impossible date sequence (< Document Date!)
            "Registration No: SYN-LV-2025-7741",
            "Sub-Registrar Office: Model South Office",
            "Seller: Mahendra Varma",
            "Buyer: Deepika Deshpande",
            "Survey No. 91/2",
            "Property Extent: 1,600 sq. ft.",
            "Village: Lakeview Enclave",
            "Taluk: Model Taluk South",
            "District: Bengaluru Urban (Synthetic Test Fixture)",
            "Latitude: 12.9345, Longitude: 77.6748",  # Near Synthetic Emerald Tank & Synthetic Lakeview Primary Drain
            "Sale Consideration: Rs. 62,00,000/-",
            "Note: Historical Mother Deed prior to 2021 is missing from seller file.",
            "Clause 6 recital mentions open drainage channel and low-lying flood plain risk along East side.",
            "North: 20 ft Mud Track | South: Survey No. 91/9 | East: Stormwater Drain | West: Unsurveyed Wetland",
        ]),
        ("02_LV_Khata_B_Mismatch.pdf", "Khata Certificate & Extract", [
            "SYNTHETIC REVENUE EXTRACT — B-KHATA & SELLER MISMATCH",
            "Document Date: 05-08-2025",
            "Registration No: SYN-LV-KH-2025",
            "Seller: Mahendraa Varma",  # Planted seller spelling / identity mismatch
            "Buyer: Deepika Deshpande",
            "Khata Number: SYN-LV-BKH-8812 (B-Khata without DC conversion)",
            "Survey No. 91/7",  # Planted conflicting survey number (vs 91/2)
            "Property Extent: 1,350 sq. ft.",  # Planted conflicting measurement (1,350 vs 1,600 sq. ft.)
            "Village: Lakeview Enclave",
            "District: Bengaluru Urban",
            "Latitude: 12.9345, Longitude: 77.6748",
            "Note: Conversion pending without DC conversion order; no approved layout plan supplied.",
            "Encroachment warning noted near rajakaluve / stormwater drain & sewage channel.",
        ]),
        ("03_LV_EC_Unreleased_Mortgage.pdf", "Encumbrance Certificate (EC)", [
            "SYNTHETIC FORM 15 ENCUMBRANCE & MORTGAGE RECORD",
            "Document Date: 14-08-2025",
            "Registration No: SYN-LV-EC-2025",
            "Seller: Mahendra Varma",
            "Survey No. 91/2",
            "Active Equitable Mortgage Rs. 45,00,000/- in favour of Horizon Urban Co-operative Bank.",
            "Unreleased mortgage — zero Reconveyance Deed or Release Deed recorded.",
            "Civil Suit O.S. No. 518/2024 pending before Civil Court alleging boundary overlap.",
        ]),
        ("04_LV_Tax_Discontinuous.pdf", "Tax Receipt", [
            "SYNTHETIC DISCONTINUOUS PROPERTY TAX RECEIPT",
            "Document Date: 01-07-2025",
            "Registration No: SYN-LV-TAX-2025",
            "Seller: Suresh Chandra Verma",  # Distinct third seller claim!
            "Survey No. 91/2",
            "Tax arrears unpaid for 2021-2024; discontinuous receipts flagged.",
        ]),
    ]
    return [(fn, _render_watermarked_pdf(fn.replace(".pdf", ""), lines), cat) for fn, cat, lines in specs]


def materialize_all_synthetic_cases() -> Dict[str, List[Path]]:
    """Write permanent synthetic watermarked PDFs and expected JSON artifacts into tests/fixtures/property_cases."""
    from core.workflow_manager import run_verification_session
    from reporting.dossier_builder import build_10_section_investigation_report

    written: Dict[str, List[Path]] = {"green_meadows": [], "lakeview_enclave": []}
    for case_slug, builder in (
        ("green_meadows", build_green_meadows_bundle),
        ("lakeview_enclave", build_lakeview_enclave_bundle),
    ):
        case_dir = FIXTURES_ROOT / case_slug
        docs_dir = case_dir / "documents"
        docs_dir.mkdir(parents=True, exist_ok=True)
        bundle = builder()
        for fn, bts, _cat in bundle:
            fp = docs_dir / fn
            fp.write_bytes(bts)
            written[case_slug].append(fp)

        res, _w, _e = run_verification_session(
            session_id=f"fixture_{case_slug}",
            owner_username="demo_user",
            uploaded_items=bundle,
            documents_related=True,
        )
        if res is not None:
            rep = build_10_section_investigation_report(res)
            (case_dir / "expected_extraction.json").write_text(
                json.dumps(
                    {
                        "case_name": case_slug,
                        "documents_count": len(res.documents),
                        "survey_numbers": rep["executive_summary"]["property_identity"],
                        "findings_count": len(rep.get("all_findings", [])),
                    },
                    indent=2,
                ),
                encoding="utf-8",
            )
            (case_dir / "expected_risk.json").write_text(
                json.dumps(
                    {
                        "suitability_score": rep["suitability"]["suitability_score"],
                        "recommendation": rep["suitability"]["recommendation"],
                        "critical_overrides": rep["suitability"]["critical_overrides"],
                        "temporal_anomalies": rep["temporal_analysis"]["anomaly_counts_by_type"],
                    },
                    indent=2,
                ),
                encoding="utf-8",
            )
            (case_dir / "expected_report_10.json").write_text(
                json.dumps(
                    {
                        "section_count": len(rep["sections_10"]),
                        "section_titles": [s["title"] for s in rep["sections_10"]],
                        "recommendation": rep["suitability"]["recommendation"],
                    },
                    indent=2,
                ),
                encoding="utf-8",
            )
    return written
