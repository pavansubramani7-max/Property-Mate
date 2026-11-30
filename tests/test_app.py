"""Headless Streamlit AppTest UI, RBAC, and unified navigation verification."""

from __future__ import annotations

from pathlib import Path

from streamlit.testing.v1 import AppTest

APP_PATH = str(Path(__file__).resolve().parent.parent / "app.py")


def test_login_sample_workflow_and_unified_navigation() -> None:
    at = AppTest.from_file(APP_PATH, default_timeout=15).run()
    assert not at.exception
    assert any("Property-Mate" in t.value for t in at.title)

    # Authenticate as customer demo_user
    at.text_input(key="login_username").set_value("demo_user")
    at.text_input(key="login_password").set_value("User@PropertyMate1")
    at.form_submit_button[0].click().run()
    assert not at.exception

    # Unified Dashboard renders with front-and-center AI chatbot
    assert any("Dashboard" in t.value for t in at.title)
    at.text_input(key="dash_ai_input").set_value("What is A-Khata vs B-Khata?")
    at.form("dash_ai_form").form_submit_button[0].click().run()
    assert not at.exception
    assert any("A-Khata" in m.value for m in at.markdown)

    # Run sample Sale Deed from Dashboard -> switches to AI Document Analysis
    at.button(key="dash_sample_btn").click().run()
    assert not at.exception
    assert any("Document analysis" in t.value for t in at.title)
    assert any(m.label == "Survey numbers" and int(m.value) >= 3 for m in at.metric)
    assert any(m.label == "People extracted" and int(m.value) >= 4 for m in at.metric)
    assert len(at.tabs) >= 6

    # Inline Property-Mate Chatbot is visible right on AI Document Analysis
    at.text_input(key="analysis_chat_input").set_value("Who is the Seller and is this safe to buy?")
    at.form("analysis_chat_form").form_submit_button[0].click().run()
    assert not at.exception
    assert any("Ramesh Kumar" in m.value for m in at.markdown)

    # Navigate to Property Intelligence, Language Centre, and Complete Reports
    at.switch_page("app_pages/property_intelligence.py").run()
    assert not at.exception
    assert any("Property Intelligence" in t.value for t in at.title)

    at.switch_page("app_pages/language_centre.py").run()
    assert not at.exception
    assert any("Language Centre" in t.value for t in at.title)
    at.selectbox(key="lang_centre_target").select("മലയാളം (Malayalam)").run()
    assert not at.exception
    assert any("വില്പന ആധാരം" in i.value for i in at.info)

    at.switch_page("app_pages/analysis_report.py").run()
    assert not at.exception
    assert any("Complete Reports" in t.value for t in at.title)
    assert len(at.dataframe) >= 1


def test_lawyer_and_admin_rbac_pages() -> None:
    at = AppTest.from_file(APP_PATH, default_timeout=15).run()
    at.text_input(key="login_username").set_value("lawyer_demo")
    at.text_input(key="login_password").set_value("Lawyer@PropertyMate1")
    at.form_submit_button[0].click().run()
    assert not at.exception

    at.switch_page("app_pages/lawyer_review.py").run()
    assert not at.exception
    assert any("Lawyer Review" in t.value for t in at.title)

    # Admin login
    at2 = AppTest.from_file(APP_PATH, default_timeout=15).run()
    at2.text_input(key="login_username").set_value("admin")
    at2.text_input(key="login_password").set_value("Admin@PropertyMate1")
    at2.form_submit_button[0].click().run()
    assert not at2.exception

    at2.switch_page("app_pages/admin_panel.py").run()
    assert not at2.exception
    assert any("Administration" in t.value for t in at2.title)
