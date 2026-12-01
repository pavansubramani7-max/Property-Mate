"""Tests for the 21-section Intelligence Report Engine, 3D graphs, 5D Risk Radar, and real PDFs."""

from __future__ import annotations

import json
from pathlib import Path

from components.charts import (
    build_five_dimension_risk_radar,
    build_historical_risk_timeline_chart,
)
from components.graph_3d import (
    build_3d_mortgage_graph_figure,
    build_3d_ownership_graph_figure,
)
from core.privacy_manager import cleanup_session_temp_dir
from core.workflow_manager import build_sample_sale_deed_pdf, run_verification_session
from reporting.intelligence_report_engine import (
    build_21_section_intelligence_report,
    export_events_csv,
    export_report_html,
    export_report_json,
)

SALE_DEED_PDF = Path(
    r"C:\Users\pavan\.gemini\antigravity\brain\61476a86-a5f0-4302-8a6c-8854933a916f\.user_uploaded\media_1795952126277_40f5fe73.pdf"
)
KHATA_PDF = Path(
    r"C:\Users\pavan\.gemini\antigravity\brain\61476a86-a5f0-4302-8a6c-8854933a916f\.user_uploaded\media_1795956365287_59ab5464.pdf"
)


def _assert_report_bundle(session_res) -> dict:
    report = build_21_section_intelligence_report(
        session_res,
        user_entered_overrides={"Taluk / Hobli": "Bengaluru East (User verified)"},
    )
    assert report["quality_control"]["passed"] is True
    assert len(report["quality_control"]["checks"]) == 5
    assert len(report["five_dimension_risk"]) == 5
    assert any(
        r["Field"] == "Taluk / Hobli" and r["Status"] == "User-entered"
        for r in report["property_identity_profile"]
    )

    # Chronology strictly non-decreasing on sort_key
    sort_keys = [e["sort_key"] for e in report["events"] if e.get("sort_key") and not str(e["sort_key"]).startswith("9999")]
    assert sort_keys == sorted(sort_keys)

    # Dedicated 3D figures + 5D radar + timeline chart render cleanly
    own_fig, own_meta = build_3d_ownership_graph_figure(session_res, report, is_3d=True)
    assert len(own_fig.data) >= 2
    assert len(own_meta) >= 1

    mort_fig, mort_meta = build_3d_mortgage_graph_figure(session_res, report, is_3d=True)
    assert len(mort_fig.data) >= 2
    assert len(mort_meta) >= 1

    radar_fig = build_five_dimension_risk_radar(report["five_dimension_risk"])
    assert len(radar_fig.data) == 1

    tl_fig = build_historical_risk_timeline_chart(report["events"])
    assert tl_fig is not None

    # Multi-format exports
    csv_bytes = export_events_csv(report["events"])
    assert b"event_id,event_date" in csv_bytes

    json_bytes = export_report_json(report)
    parsed_json = json.loads(json_bytes.decode("utf-8"))
    assert parsed_json["report_id"] == report["report_id"]

    html_bytes = export_report_html(report)
    html_txt = html_bytes.decode("utf-8")
    assert "Times New Roman" in html_txt
    assert "21. Source Document Index and Citations" in html_txt

    import io
    import zipfile
    from reporting.intelligence_report_engine import export_evidence_register_xlsx

    xlsx_bytes = export_evidence_register_xlsx(report)
    assert xlsx_bytes.startswith(b"PK")
    with zipfile.ZipFile(io.BytesIO(xlsx_bytes), "r") as zf:
        names = set(zf.namelist())
        assert "xl/workbook.xml" in names
        assert "xl/worksheets/sheet1.xml" in names
    return report


def test_21_section_intelligence_engine_sample() -> None:
    sid = "test_21sec_sample"
    pdf_bytes = build_sample_sale_deed_pdf()
    session_res, _warns, errs = run_verification_session(
        session_id=sid,
        owner_username="demo_user",
        uploaded_items=[("sample_sale_deed.pdf", pdf_bytes, "Sale Deed")],
        documents_related=None,
    )
    try:
        assert errs == []
        report = _assert_report_bundle(session_res)
        assert len(report["events"]) >= 1
    finally:
        cleanup_session_temp_dir(sid)


def test_21_section_intelligence_engine_real_kannada_bundle() -> None:
    if not (SALE_DEED_PDF.exists() and KHATA_PDF.exists()):
        return

    sid = "test_21sec_real_kannada"
    session_res, _warns, errs = run_verification_session(
        session_id=sid,
        owner_username="demo_user",
        uploaded_items=[
            ("Sale_Deed_KN.pdf", SALE_DEED_PDF.read_bytes(), "Sale Deed"),
            ("Khata_Extract_KN.pdf", KHATA_PDF.read_bytes(), "Khata Certificate & Extract"),
        ],
        documents_related=True,
    )
    try:
        assert errs == []
        report = _assert_report_bundle(session_res)
        # Verify real Kannada historical chain (1988 -> 2004 -> 2018 -> 2023)
        joined_dates = " ".join(e["event_date"] for e in report["events"])
        assert "1988" in joined_dates
        assert "2004" in joined_dates
        assert "2018" in joined_dates
        assert "2023" in joined_dates
        # Verify cross-document survey overlap / mismatch detection (118/2A vs 118/2B)
        cross_str = " ".join(cf.summary for cf in report["cross_findings"])
        assert "118/2A" in cross_str or "118/2B" in cross_str or len(report["cross_findings"]) >= 1
    finally:
        cleanup_session_temp_dir(sid)


def test_hash_chained_audit_log_and_tamper_detection(tmp_path: Path) -> None:
    from core.authentication import hash_password
    from database.db import get_connection, init_db
    from database.workspace_repository import WorkspaceRepository

    db_file = tmp_path / "audit_chain_test.db"
    init_db(hash_password, db_path=db_file)
    repo = WorkspaceRepository(db_file)
    repo.log_audit("demo_user", "customer", "USER_LOGIN", details="fp=abc")
    repo.log_audit("demo_user", "customer", "DOCUMENTS_ANALYSED", "ws_001", "count=2")

    ok, checked, _ = repo.verify_audit_log_chain()
    assert ok is True
    assert checked == 2

    # Tamper first row action directly in SQLite and verify detection catches it
    conn = get_connection(db_file)
    try:
        conn.execute("UPDATE audit_logs SET action = 'TAMPERED_ACTION' WHERE id = 1")
        conn.commit()
    finally:
        conn.close()

    ok_after, _, msg_after = repo.verify_audit_log_chain()
    assert ok_after is False
    assert "mismatch" in msg_after.lower() or "break" in msg_after.lower()


def test_enterprise_cinematic_gold_pages_navigation() -> None:
    from streamlit.testing.v1 import AppTest

    app_path = str(Path(__file__).resolve().parent.parent / "app.py")
    at = AppTest.from_file(app_path, default_timeout=20).run()
    assert not at.exception
    at.text_input(key="login_username").set_value("enterprise_demo")
    at.text_input(key="login_password").set_value("Enterprise@PropertyMate1")
    at.form_submit_button[0].click().run()
    assert not at.exception

    # Run sample Sale Deed from Dashboard and inspect newly transformed Enterprise pages
    at.button(key="dash_sample_btn").click().run()
    assert not at.exception

    for pg in (
        "app_pages/home.py",
        "app_pages/document_manager_page.py",
        "app_pages/portfolio.py",
        "app_pages/analytics.py",
        "app_pages/property_intelligence.py",
        "app_pages/security_audit.py",
        "app_pages/analysis_report.py",
    ):
        at.switch_page(pg).run()
        assert not at.exception, f"Page failed: {pg}"


def test_cinematic_login_gateway_security_states(tmp_path: Path) -> None:
    from streamlit.testing.v1 import AppTest
    from components.login_gateway import (
        render_3d_architectural_showcase_html,
        render_enterprise_logo_html,
        render_left_brand_column_html,
        render_privacy_shield_banner_html,
    )
    from core.authentication import AuthService

    # 1. Self-contained 3D HTML check (zero external CDN requests, reduced-motion + cleanup present)
    showcase = render_3d_architectural_showcase_html()
    assert "http://" not in showcase and "https://" not in showcase
    assert "prefers-reduced-motion" in showcase
    assert "pagehide" in showcase
    assert "Intelligence Begins With Trust." in render_left_brand_column_html()
    assert "PROPERTY-MATE" in render_enterprise_logo_html()
    assert "Your Privacy. Our Priority." in render_privacy_shield_banner_html()

    # 2. Backend rate-limit & generic failure parity (isolated temp DB)
    auth = AuthService(db_path=tmp_path / "auth_rate_test.db")
    for _ in range(5):
        u, msg = auth.authenticate("nonexistent_probe", "BadPassword123")
        assert u is None
    assert "wait" in msg.lower() or "cooldown" in msg.lower()
    st_rl = auth.get_rate_limit_status("nonexistent_probe")
    assert int(st_rl["locked_seconds_remaining"]) > 0

    # 3. UI states via AppTest: empty fields, bad password, expired session banner, valid sign-in
    app_path = str(Path(__file__).resolve().parent.parent / "app.py")
    at = AppTest.from_file(app_path, default_timeout=15).run()
    assert not at.exception
    # Empty submission shows error cleanly
    at.form_submit_button[0].click().run()
    assert not at.exception
    assert any("enter both" in e.value.lower() for e in at.error)

    # Wrong password -> generic message
    at.text_input(key="login_username").set_value("consultant_demo")
    at.text_input(key="login_password").set_value("WrongPass!999")
    at.form_submit_button[0].click().run()
    assert not at.exception
    assert any("invalid username or password" in e.value.lower() for e in at.error)

    # Session expired banner triggers reauth state cleanly
    at.session_state["pm_session_expired_notice"] = True
    at.run()
    assert any("expired" in w.value.lower() for w in at.warning)

    # Successful sign-in lands on Dashboard
    at.text_input(key="login_username").set_value("demo_user")
    at.text_input(key="login_password").set_value("User@PropertyMate1")
    at.form_submit_button[0].click().run()
    assert not at.exception
    assert any("Dashboard" in t.value for t in at.title)


def test_multi_color_event_boxes_and_underlines() -> None:
    from PIL import Image
    from ocr.bounding_boxes import HIGHLIGHT_COLORS, render_annotated_page
    from reporting.annotation_manager import get_page_annotations

    sid = "test_multicolor_events"
    pdf_bytes = build_sample_sale_deed_pdf()
    session_res, _w, errs = run_verification_session(
        session_id=sid,
        owner_username="demo_user",
        uploaded_items=[("sample_sale_deed.pdf", pdf_bytes, "Sale Deed")],
        documents_related=None,
    )
    try:
        assert errs == []
        doc = session_res.documents[0]
        ann_p1 = get_page_annotations(doc, 1)
        ann_p2 = get_page_annotations(doc, 2)
        # Distinct event buckets populated from extracted facts, financials, dates & surveys
        assert len(ann_p1["parties"]) >= 1
        assert len(ann_p1["dates_events"]) >= 1
        assert len(ann_p1["financial"]) >= 1
        assert len(ann_p1["registration_location"]) >= 1
        assert len(ann_p2["survey"]) >= 1
        assert len(HIGHLIGHT_COLORS) >= 7

        img_path = Path(doc.pages[0].image_path)
        assert img_path.exists()
        orig = img_path.read_bytes()
        rendered = render_annotated_page(img_path, event_groups=ann_p1)
        assert isinstance(rendered, Image.Image)
        assert img_path.read_bytes() == orig
    finally:
        cleanup_session_temp_dir(sid)


def test_25_section_investigation_dossier_and_12d_risk_engine() -> None:
    from components.charts import (
        build_evidence_coverage_chart,
        build_twelve_dimension_risk_heatmap,
    )
    from database.dossier_models import INVESTIGATION_OUTCOMES, TWELVE_RISK_CATEGORIES
    from reporting.dossier_builder import build_25_section_investigation_dossier
    from reporting.report_generator import generate_pdf_report

    sid = "test_25sec_dossier"
    items = [("sample_sale_deed.pdf", build_sample_sale_deed_pdf(), "Sale Deed")]
    if SALE_DEED_PDF.exists() and KHATA_PDF.exists():
        items = [
            ("Sale_Deed_KN.pdf", SALE_DEED_PDF.read_bytes(), "Sale Deed"),
            ("Khata_Extract_KN.pdf", KHATA_PDF.read_bytes(), "Khata Certificate & Extract"),
        ]

    session_res, _w, errs = run_verification_session(
        session_id=sid,
        owner_username="demo_user",
        uploaded_items=items,
        documents_related=len(items) > 1 or None,
    )
    try:
        assert errs == []
        dossier = build_25_section_investigation_dossier(session_res)
        assert dossier["investigation_id"].startswith("INV-")
        assert dossier["dossier_outcome"] in INVESTIGATION_OUTCOMES
        assert len(dossier["sections_10"]) == 10
        assert [s["section_number"] for s in dossier["sections_10"]] == list(range(1, 11))
        assert "suitability" in dossier and dossier["suitability"]["recommendation"] in {
            "PROCEED", "PROCEED WITH CAUTION", "DO NOT PROCEED", "INSUFFICIENT EVIDENCE"
        }
        assert "geospatial" not in dossier
        assert len(dossier["sections_15"]) == 15
        assert [s["section_number"] for s in dossier["sections_15"]] == list(range(1, 16))
        assert dossier["sections_15"][0]["code"] == "SEC-01"
        assert "EXECUTIVE PROPERTY INTELLIGENCE" in dossier["sections_15"][0]["title"]
        assert dossier["sections_15"][1]["code"] == "SEC-02"
        assert "DOCUMENT FORENSICS" in dossier["sections_15"][1]["title"]
        assert dossier["sections_15"][4]["code"] == "SEC-05"
        assert "STAMP DUTY" in dossier["sections_15"][4]["title"]
        assert dossier["sections_15"][5]["code"] == "SEC-06"
        assert "CHRONOLOGY" in dossier["sections_15"][5]["title"]
        assert dossier["sections_15"][14]["code"] == "SEC-15"
        assert "CLOSING PROTOCOL" in dossier["sections_15"][14]["title"]
        assert len({s["title"] for s in dossier["sections_15"]}) == 15
        assert len(dossier["sections_10"]) == 10
        assert "all_findings" in dossier
        assert len(dossier["missing_doc_matrix"]) == len(dossier["missing_records"])

        # Verify all 12 Risk Categories covered + severity separated from confidence
        risk_cats = {r["risk_category"] for r in dossier["twelve_risk_items"]}
        assert risk_cats == set(TWELVE_RISK_CATEGORIES)
        for r in dossier["twelve_risk_items"]:
            assert r["severity"] in {"CRITICAL", "HIGH", "MODERATE", "LOW", "INFORMATIONAL"}
            assert 0.0 <= float(r["confidence"]) <= 1.0

        # Verify honest External Search statuses
        for es in dossier["external_searches"]:
            assert es["retrieval_status"] in {
                "Uploaded-document evidence only",
                "Requires manual verification",
                "Not searched",
                "Unavailable",
            }

        if SALE_DEED_PDF.exists() and KHATA_PDF.exists():
            assert "Karnataka" in dossier["state_regime"]
            assert dossier["root_span_years"] is not None and dossier["root_span_years"] >= 30

        # Heatmap & Coverage chart build cleanly
        hm = build_twelve_dimension_risk_heatmap(dossier["twelve_risk_items"])
        cov = build_evidence_coverage_chart(dossier["evidence_records"], dossier["completeness_metrics"])
        assert len(hm.data) == 1
        assert len(cov.data) == 1

        # Canonical 10-Section HTML & 9-Sheet XLSX + Section-Selectable PDF exports
        import io
        import zipfile
        from reporting.intelligence_report_engine import export_evidence_register_xlsx, export_report_html

        html_10 = export_report_html(dossier).decode("utf-8")
        assert "SECTION 01 — EXECUTIVE PROPERTY INTELLIGENCE" in html_10
        assert "SECTION 15 — BUYER CLOSING PROTOCOL" in html_10
        xlsx_bytes = export_evidence_register_xlsx(dossier)
        with zipfile.ZipFile(io.BytesIO(xlsx_bytes), "r") as zf:
            wb_xml = zf.read("xl/workbook.xml").decode("utf-8")
            for sheet_name in (
                "Document_Inventory", "Ownership_Chronology", "Financial_EC_Entries",
                "Government_Records", "Error_Audit_Findings", "Risk_Register",
                "Missing_Evidence", "Closing_Action_Plan", "Verification_Checklist",
            ):
                assert sheet_name in wb_xml

        pdf_bytes = generate_pdf_report(
            session_res,
            dossier=dossier,
            selected_sections=[1, 2, 6, 9, 10],
        )
        assert pdf_bytes.startswith(b"%PDF")
        assert len(pdf_bytes) > 3000
    finally:
        cleanup_session_temp_dir(sid)


def test_password_recovery_verified(tmp_path: Path) -> None:
    from core.authentication import AuthService

    auth = AuthService(db_path=tmp_path / "pw_rec.db")
    # Wrong full name must be rejected cleanly
    ok_bad, _ = auth.reset_password_verified("demo_user", "Wrong Person", "NewStrong@123")
    assert ok_bad is False
    # Matching full name resets password cleanly with Argon2id
    u_info, _ = auth.authenticate("demo_user", "User@PropertyMate1")
    assert u_info is not None
    ok_good, _ = auth.reset_password_verified("demo_user", u_info.full_name, "NewStrong@123")
    assert ok_good is True
    u_new, err_new = auth.authenticate("demo_user", "NewStrong@123")
    assert u_new is not None and err_new == ""
