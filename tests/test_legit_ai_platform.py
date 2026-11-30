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
    assert len(inv["dossier"]["sections_10"]) == 10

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
    assert "suitability_breakdown" in g_res["visual_payload"]
    assert "geospatial_map" in g_res["visual_payload"]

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


def test_part14_master_platform_gates_geospatial_suitability_and_synthetic_cases() -> None:
    """Comprehensive Part 14 quality gates: 10 sections, Green Meadows vs Lakeview Enclave,
    reversed/invalid/missing coordinates, GIS offline, jobs, model registry, and cloud opt-out.
    """
    from core.model_registry import get_model_registry_rows
    from core.privacy_manager import cleanup_session_temp_dir
    from core.workflow_manager import build_sample_sale_deed_pdf, run_verification_session
    from geospatial.geospatial_engine import evaluate_geospatial_intelligence, extract_and_validate_coordinates
    from reporting.dossier_builder import build_10_section_investigation_report

    # 1. Model Registry honesty check: un-installed DL models must NOT report invented accuracy
    rows = get_model_registry_rows()
    by_id = {r["model_id"]: r for r in rows}
    assert by_id["deed_classifier"]["dependencies_satisfied"] is True
    assert by_id["deed_classifier"]["validation_accuracy"] is not None
    if not by_id["layoutlmv3_adapter"]["dependencies_satisfied"]:
        assert by_id["layoutlmv3_adapter"]["runtime_status"] == "REQUIRES_EXTERNAL_WEIGHTS_AND_DEPS"
        assert by_id["layoutlmv3_adapter"]["validation_accuracy"] is None

    # 2. Coordinate Validation Edge Cases: reversed lat/lon, invalid bounds, (0,0), missing, candidate unverified, GIS off
    sid_geo = "test_part14_geo"
    res_s, _, _ = run_verification_session(
        session_id=sid_geo,
        owner_username="demo_user",
        uploaded_items=[("sample.pdf", build_sample_sale_deed_pdf(), "Sale Deed")],
        documents_related=True,
    )
    try:
        # Reversed India coords (lon placed as lat)
        rev = extract_and_validate_coordinates(res_s.documents, override_lat=77.6408, override_lon=12.9784)
        assert rev["found"] is False and rev["validation_status"] == "REVERSED_COORDINATES"
        # Invalid out-of-range
        inv_b = extract_and_validate_coordinates(res_s.documents, override_lat=199.5, override_lon=77.6)
        assert inv_b["found"] is False and inv_b["validation_status"] == "INVALID_COORDINATES"
        # Invalid zero
        zero_b = extract_and_validate_coordinates(res_s.documents, override_lat=0.0, override_lon=0.0)
        assert zero_b["found"] is False and zero_b["validation_status"] == "INVALID_COORDINATES"
        # No coordinates found when document has no known locality centroid (Yelahanka is in sample, test clean empty list)
        miss = extract_and_validate_coordinates([])
        assert miss["found"] is False and miss["validation_status"] == "MISSING_COORDINATES"
        # Candidate locality inferred -> explicitly marked UNVERIFIED
        cand = extract_and_validate_coordinates(res_s.documents)
        assert cand["validation_status"] == "CANDIDATE LOCATION — UNVERIFIED"
        # GIS unavailable fallback
        geo_off = evaluate_geospatial_intelligence(res_s, gis_available=False)
        assert geo_off["gis_available"] is False
        assert geo_off["geospatial_findings"][0]["verification_status"] == "GIS_UNAVAILABLE"
    finally:
        cleanup_session_temp_dir(sid_geo)

    # 3. API Cases (Green Meadows Ideal vs Lakeview Enclave Defective) + Durable Job + Cloud Opt-Out
    client = TestClient(fastapi_app)
    login = client.post("/api/v1/auth/login", json={"username": "demo_user", "password": "User@PropertyMate1"})
    assert login.status_code == 200
    tok = login.json()["access_token"]
    csrf = login.json()["csrf_token"]
    hdrs = {"Authorization": f"Bearer {tok}", "X-CSRF-Token": csrf}

    # Case A: Green Meadows (Ideal)
    r_gm = client.post("/api/v1/cases/green_meadows", headers=hdrs)
    assert r_gm.status_code == 200
    d_gm = r_gm.json()["investigation"]["dossier"]
    assert len(d_gm["sections_10"]) == 10
    assert d_gm["suitability"]["suitability_score"] >= 85.0
    assert d_gm["suitability"]["critical_alerts_count"] == 0
    assert d_gm["temporal_analysis"]["anomaly_counts_by_type"]["inconsistent_parties"] == 0

    # Case B: Lakeview Enclave (Defective High-Risk)
    r_lv = client.post("/api/v1/cases/lakeview_enclave", headers=hdrs)
    assert r_lv.status_code == 200
    d_lv = r_lv.json()["investigation"]["dossier"]
    assert len(d_lv["sections_10"]) == 10
    assert d_lv["suitability"]["recommendation"] == "DO NOT PROCEED"
    assert d_lv["suitability"]["suitability_score"] <= 35.0
    anoms_lv = d_lv["temporal_analysis"]["anomaly_counts_by_type"]
    assert anoms_lv["impossible_date_sequences"] >= 1
    assert anoms_lv["conflicting_survey_numbers"] >= 1
    assert anoms_lv["missing_mortgage_releases"] >= 1
    assert anoms_lv["conflicting_property_measurements"] >= 1

    # Background Job Upload + Cloud Opt-Out Verification
    conv = client.post(
        "/api/v1/conversations",
        json={"title": "Part 14 Job Test", "external_ai_consent": False},
        headers=hdrs,
    ).json()["conversation"]
    job_resp = client.post(
        "/api/v1/jobs/investigate",
        data={"preferred_language": "English", "conversation_id": conv["id"]},
        files={"files": ("sample_deed.pdf", build_sample_sale_deed_pdf(), "application/pdf")},
        headers=hdrs,
    )
    assert job_resp.status_code == 200
    job_id = job_resp.json()["job"]["id"]
    job_done = client.get(f"/api/v1/jobs/{job_id}", headers=hdrs)
    assert job_done.status_code == 200
    assert job_done.json()["job"]["status"] in {"PENDING", "RUNNING", "COMPLETED"}

    # Cloud opt-out: must stay strictly on local CPU
    ask_lv = client.post(
        f"/api/v1/conversations/{conv['id']}/messages",
        json={
            "question": "Why has the purchase suitability score decreased and how far is the nearest lake?",
            "answer_mode": "Combined Intelligence Mode",
            "investigation_id": d_lv["investigation_id"],
            "external_ai_consent": False,
        },
        headers=hdrs,
    )
    assert ask_lv.status_code == 200
    ask_res = ask_lv.json()["result"]
    assert ask_res["external_ai_consent"] is False
    assert "Local" in ask_res["processing_location"]
    assert "DO NOT PROCEED" in ask_res["markdown_answer"]

    # Registry & Government Integrations Endpoints
    assert client.get("/api/v1/models/registry").status_code == 200
    assert len(client.get("/api/v1/geospatial/integrations").json()["integrations"]) >= 5

    client.post("/api/v1/auth/logout", headers=hdrs)
