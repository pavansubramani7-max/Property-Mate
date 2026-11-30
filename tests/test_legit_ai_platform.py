"""Comprehensive tests for LEGIT AI hybrid engine, FastAPI security, tenant isolation & 99% script-purity translation."""

from __future__ import annotations

from fastapi.testclient import TestClient

from api.server import app as fastapi_app
from nlp.translator import evaluate_translation_quality, translate_table_rows, translate_text


def test_extracted_events_99_percent_script_purity_across_languages() -> None:
    sample_events = [
        {
            "Date": "14-05-2021",
            "Event": "Sale Execution",
            "Date Role / Meaning": "Execution Date",
            "Parties": "Ramesh Kumar to Suresh Babu",
            "Summary": "Sale Deed executed for property extent 1200 sq. ft. in Yelahanka Village.",
            "Page": 1,
        }
    ]
    for target_lang in ("ಕನ್ನಡ (Kannada)", "हिन्दी (Hindi)", "தமிழ் (Tamil)", "తెలుగు (Telugu)", "മലയാളം (Malayalam)"):
        tr_rows = translate_table_rows(sample_events, target_lang, translate_everything=True, use_neural=False)
        assert len(tr_rows) == 1
        combined_src = " ".join(str(v) for v in sample_events[0].values())
        combined_tr = " ".join(str(k) + " " + str(v) for k, v in tr_rows[0].items())
        q_res = evaluate_translation_quality(combined_src, combined_tr, target_lang, protect_identifiers=False)
        assert q_res["placeholder_leaks"] == 0
        assert float(q_res["purity_ratio"]) >= 0.99, f"{target_lang} leaked foreign script: {combined_tr}"


def test_legit_ai_public_modes_financial_math_and_honesty() -> None:
    client = TestClient(fastapi_app)
    cap = client.get("/api/v1/legit/capabilities")
    assert cap.status_code == 200
    assert cap.json()["central_ai"] == "LEGIT AI"
    assert len(cap.json()["answer_modes"]) == 4

    # General financial math works without fake claims
    emi = client.post(
        "/api/v1/legit/public-ask",
        json={
            "question": "Calculate EMI for 50 lakhs at 8.5% for 20 years",
            "answer_mode": "General Intelligence Mode",
            "preferred_language": "English",
        },
    )
    assert emi.status_code == 200
    body = emi.json()
    assert "Monthly EMI" in body["markdown_answer"]
    assert body["visual_payload"]["financial_breakdown"]["title"].startswith("Loan Principal")

    # Verified statutory research returns official IndiaCode URL cleanly
    stat = client.post(
        "/api/v1/legit/public-ask",
        json={
            "question": "Explain Section 54 Sale Deed and Encumbrance Certificate Form 15",
            "answer_mode": "Verified Research Mode",
            "preferred_language": "English",
        },
    )
    assert stat.status_code == 200
    assert len(stat.json()["external_links"]) >= 1


def test_legit_ai_auth_tenant_isolation_upload_security_and_dossier() -> None:
    client = TestClient(fastapi_app)

    # 1. Login user A (demo_user) and user B (lawyer_demo)
    a_login = client.post("/api/v1/auth/login", json={"username": "demo_user", "password": "User@PropertyMate1"})
    assert a_login.status_code == 200
    a_tok = a_login.json()["access_token"]
    a_csrf = a_login.json()["csrf_token"]
    a_hdrs = {"Authorization": f"Bearer {a_tok}", "X-CSRF-Token": a_csrf}

    b_login = client.post("/api/v1/auth/login", json={"username": "lawyer_demo", "password": "Lawyer@PropertyMate1"})
    assert b_login.status_code == 200
    b_tok = b_login.json()["access_token"]
    b_csrf = b_login.json()["csrf_token"]
    b_hdrs = {"Authorization": f"Bearer {b_tok}", "X-CSRF-Token": b_csrf}

    # 2. Create conversation for user A & check strict Grounded Mode empty-doc honesty
    conv_res = client.post("/api/v1/conversations", json={"title": "Plot Due Diligence"}, headers=a_hdrs)
    assert conv_res.status_code == 200
    conv_id = conv_res.json()["conversation"]["id"]

    no_doc_msg = client.post(
        f"/api/v1/conversations/{conv_id}/messages",
        json={"question": "Who is the seller?", "answer_mode": "Property-Mate Grounded Mode"},
        headers=a_hdrs,
    )
    assert no_doc_msg.status_code == 200
    assert no_doc_msg.json()["result"]["evidence_coverage"] == 0.0
    assert "no uploaded property documents" in no_doc_msg.json()["result"]["markdown_answer"].lower()

    # 3. Tenant isolation: user B cannot access or delete user A's conversation
    assert client.get(f"/api/v1/conversations/{conv_id}/messages", headers=b_hdrs).status_code == 404
    assert client.delete(f"/api/v1/conversations/{conv_id}", headers=b_hdrs).status_code == 404

    # 4. Run Sample Sale Deed investigation linked to conversation A
    inv_res = client.post(f"/api/v1/investigations/sample?conversation_id={conv_id}", headers=a_hdrs)
    assert inv_res.status_code == 200
    inv = inv_res.json()["investigation"]
    inv_id = inv["investigation_id"]
    assert len(inv["dossier"]["sections_27"]) == 27

    # User B cannot access user A's investigation
    assert client.get(f"/api/v1/investigations/{inv_id}", headers=b_hdrs).status_code == 404

    # 5. Ask grounded question with real citations + visual graph payload inside chat
    grounded = client.post(
        f"/api/v1/conversations/{conv_id}/messages",
        json={
            "question": "Who is the Seller and show ownership timeline & dossier summary",
            "answer_mode": "Combined Intelligence Mode",
            "investigation_id": inv_id,
        },
        headers=a_hdrs,
    )
    assert grounded.status_code == 200
    g_res = grounded.json()["result"]
    assert len(g_res["citations"]) >= 1
    assert g_res["calibrated_confidence"] > 0.7
    assert "ownership_graph" in g_res["visual_payload"]

    # 6. SSE stream endpoint returns progressive tokens + complete payload
    sse = client.post(
        f"/api/v1/conversations/{conv_id}/stream",
        json={"question": "What are the missing documents?", "investigation_id": inv_id},
        headers=a_hdrs,
    )
    assert sse.status_code == 200
    assert '"type": "token"' in sse.text and '"type": "complete"' in sse.text

    # 7. Upload malware scan rejects embedded JavaScript PDF cleanly
    mal_pdf = b"%PDF-1.4\n1 0 obj << /OpenAction << /S /JavaScript /JS (app.alert(1)) >> >>\n%%EOF"
    bad_up = client.post(
        "/api/v1/investigations/upload",
        data={"preferred_language": "English"},
        files={"files": ("evil.pdf", mal_pdf, "application/pdf")},
        headers=a_hdrs,
    )
    assert bad_up.status_code == 400
    assert "Security check rejected" in bad_up.json()["detail"]

    # 8. Export Excel, HTML, JSON & CSV + Delete cleanups
    for fmt in ("xlsx", "html", "json", "csv", "pdf"):
        exp = client.get(f"/api/v1/investigations/{inv_id}/export/{fmt}", headers=a_hdrs)
        assert exp.status_code == 200
        assert len(exp.content) > 100

    assert client.delete(f"/api/v1/investigations/{inv_id}", headers=a_hdrs).status_code == 200
    assert client.delete(f"/api/v1/conversations/{conv_id}", headers=a_hdrs).status_code == 200
    assert client.post("/api/v1/auth/logout", headers=a_hdrs).status_code == 200


def test_seven_sections_feasibility_bundles_and_geospatial_map() -> None:
    """Verify 7 consolidated sections, Ideal vs Non-Ideal property bundles, and geospatial alerts."""
    from components.property_map import render_interactive_property_map_html
    from core.workflow_manager import (
        build_ideal_property_bundle,
        build_non_ideal_property_bundle,
        run_verification_session,
    )
    from reporting.dossier_builder import build_25_section_investigation_dossier

    ideal_items = build_ideal_property_bundle()
    res_ok, _, err_ok = run_verification_session(
        session_id="test_ideal_bundle",
        owner_username="demo_user",
        uploaded_items=ideal_items,
        documents_related=True,
    )
    assert not err_ok and res_ok is not None
    dos_ok = build_25_section_investigation_dossier(res_ok)
    assert len(dos_ok["sections_7"]) == 7
    assert len(dos_ok["sections_27"]) == 27
    feas_ok = dos_ok["feasibility"]
    assert feas_ok["verdict_band"] == "IDEAL"
    assert feas_ok["buy_score"] >= 75.0
    assert feas_ok["lake_alert_active"] is False
    assert feas_ok["drain_alert_active"] is False
    assert feas_ok["coordinates"]["found"] is True
    assert round(feas_ok["coordinates"]["lat"], 4) == 12.9784

    bad_items = build_non_ideal_property_bundle()
    res_bad, _, err_bad = run_verification_session(
        session_id="test_non_ideal_bundle",
        owner_username="demo_user",
        uploaded_items=bad_items,
        documents_related=True,
    )
    assert not err_bad and res_bad is not None
    dos_bad = build_25_section_investigation_dossier(res_bad)
    assert len(dos_bad["sections_7"]) == 7
    feas_bad = dos_bad["feasibility"]
    assert feas_bad["verdict_band"] == "NOT_FEASIBLE"
    assert feas_bad["buy_score"] <= 44.0
    assert feas_bad["lake_alert_active"] is True
    assert feas_bad["drain_alert_active"] is True
    assert feas_bad["govt_alert_active"] is True
    assert round(feas_bad["coordinates"]["lat"], 4) == 12.9279
    map_html = render_interactive_property_map_html(feas_bad, workspace_name="Yamalur Parcel")
    assert "Bellandur Lake" in map_html and "NOT FEASIBLE" in map_html


def test_api_sample_bundle_endpoints() -> None:
    """Verify FastAPI ideal and non-ideal bundle endpoints return feasibility & 7 sections."""
    client = TestClient(fastapi_app)
    login = client.post("/api/v1/auth/login", json={"username": "demo_user", "password": "User@PropertyMate1"})
    assert login.status_code == 200
    l_data = login.json()
    hdrs = {"Authorization": f"Bearer {l_data['access_token']}", "X-CSRF-Token": l_data["csrf_token"]}

    r_ideal = client.post("/api/v1/investigations/bundle/ideal", headers=hdrs)
    assert r_ideal.status_code == 200
    d_ideal = r_ideal.json()["investigation"]["dossier"]
    assert len(d_ideal["sections_7"]) == 7
    assert d_ideal["feasibility"]["verdict_band"] == "IDEAL"

    r_bad = client.post("/api/v1/investigations/bundle/non-ideal", headers=hdrs)
    assert r_bad.status_code == 200
    d_bad = r_bad.json()["investigation"]["dossier"]
    assert len(d_bad["sections_7"]) == 7
    assert d_bad["feasibility"]["verdict_band"] == "NOT_FEASIBLE"

    client.post("/api/v1/auth/logout", headers=hdrs)
