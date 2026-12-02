"""Property-Mate Enterprise — Calm High-Contrast Upload-to-Intelligence Platform."""

from __future__ import annotations

import streamlit as st

from components.login_gateway import (
    render_3d_architectural_showcase_html,
    render_enterprise_logo_html,
)
from components.theme import inject_enterprise_theme
from core.authentication import logout_cleanup
from core.rbac import has_capability, role_display_name
from core.session_manager import enforce_active_session, init_session_state, record_login
from database.models import UserRole
from nlp.translator import SUPPORTED_LANGUAGES
from utils.ui_helpers import (
    ensure_active_workspace,
    get_auth_service,
    get_user_repository,
    get_workspace_repository,
    safe_language_index,
)

st.set_page_config(
    page_title="Property-Mate Enterprise · AI Property Intelligence",
    page_icon=":material/verified_user:",
    layout="wide",
    initial_sidebar_state="auto",
)
inject_enterprise_theme()

auth_service = get_auth_service()
ws_repo = get_workspace_repository()
user_repo = get_user_repository()
init_session_state(st.session_state)
current_user = enforce_active_session(st.session_state, auth_service)

if current_user is None:
    st.html(
        """
        <style>
          [data-testid="stHeader"],
          [data-testid="stToolbar"],
          [data-testid="stSidebar"],
          [data-testid="collapsedControl"] { display: none !important; }
          .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] { background: transparent !important; }
          [data-testid="stMainBlockContainer"] {
            position: relative !important;
            z-index: 2 !important;
            max-width: 580px !important;
            margin: 0 auto !important;
            padding: 1.8rem 1.25rem 2.2rem 1.25rem !important;
          }
          [data-testid="stMainBlockContainer"] [data-testid="stVerticalBlockBorderWrapper"]:has([data-baseweb="tab-list"]),
          [data-testid="stMainBlockContainer"] [data-testid="stLayoutWrapper"]:has([data-baseweb="tab-list"]) > div,
          [data-testid="stMainBlockContainer"] [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] [data-testid="stTabs"]) {
            position: relative !important;
            z-index: 10 !important;
            pointer-events: auto !important;
            background: rgba(255, 255, 255, 0.96) !important;
            backdrop-filter: blur(20px) !important;
            -webkit-backdrop-filter: blur(20px) !important;
            border: 1px solid #C5D6DD !important;
            border-top: 4px solid #2F4A63 !important;
            border-radius: 18px !important;
            padding: 1.35rem 1.5rem 1.5rem 1.5rem !important;
            box-shadow: 0 22px 52px rgba(19, 27, 43, 0.12) !important;
            animation: pmPptCardFade 0.85s cubic-bezier(0.22, 1, 0.36, 1) 0.28s both !important;
          }
          [data-testid="stMainBlockContainer"] [data-baseweb="tab-list"] {
            background: #EDF3F6 !important;
            border: 1px solid #C5D6DD !important;
            border-radius: 11px !important;
            padding: 4px !important;
            gap: 4px !important;
            margin-bottom: 0.75rem !important;
          }
          [data-testid="stMainBlockContainer"] [data-baseweb="tab"] {
            flex: 1 1 0 !important;
            justify-content: center !important;
            border: none !important;
            border-radius: 8px !important;
            background: transparent !important;
            color: #2F4A63 !important;
            padding: 0.52rem 0.75rem !important;
          }
          [data-testid="stMainBlockContainer"] [aria-selected="true"][data-baseweb="tab"] {
            background: #FFFFFF !important;
            color: #131B2B !important;
            border: 1px solid #C5D6DD !important;
            border-top: 2.5px solid #5B91A3 !important;
            margin-bottom: 0 !important;
            box-shadow: 0 2px 8px rgba(19, 27, 43, 0.08) !important;
          }
          [data-testid="stMainBlockContainer"] .pm-login-brand-lockup {
            justify-content: center !important;
            margin-bottom: 0.15rem !important;
          }
          [data-testid="stMainBlockContainer"] h1 {
            text-align: center !important;
            font-size: clamp(2.15rem, 3.6vw, 2.85rem) !important;
            font-weight: 700 !important;
            letter-spacing: -0.025em !important;
            background: linear-gradient(90deg, #131B2B, #2F4A63, #5B91A3, #131B2B) !important;
            background-size: 220% auto !important;
            -webkit-background-clip: text !important;
            background-clip: text !important;
            -webkit-text-fill-color: transparent !important;
            animation: pmPptSlideFadeTitle 0.95s cubic-bezier(0.22, 1, 0.36, 1) both, pmTitleShimmer 5.5s ease 0.95s infinite !important;
          }
          @media (prefers-reduced-motion: reduce) {
            [data-testid="stMainBlockContainer"] h1,
            [data-testid="stMainBlockContainer"] [data-testid="stVerticalBlockBorderWrapper"] > div,
            .pm-ppt-accent-rule,
            .pm-login-title-wrap,
            .pm-login-anim-sub {
              animation: none !important;
              clip-path: none !important;
              filter: none !important;
              transform: none !important;
            }
          }
          [data-testid="stElementContainer"]:has(iframe[title="Interactive 3D Architectural Skyline Backdrop"]) {
            position: fixed !important;
            inset: 0 !important;
            height: 0 !important;
            min-height: 0 !important;
            margin: 0 !important;
            padding: 0 !important;
            z-index: 0 !important;
            pointer-events: none !important;
          }
          iframe[title="Interactive 3D Architectural Skyline Backdrop"] {
            position: fixed !important;
            inset: 0 !important;
            width: 100vw !important;
            height: 100vh !important;
            border: none !important;
            z-index: 0 !important;
            pointer-events: none !important;
          }
        </style>
        """
    )
    st.iframe(
        render_3d_architectural_showcase_html(ambient=False),
        height=1,
        alt="Interactive 3D Architectural Skyline Backdrop",
    )

    st.html(render_enterprise_logo_html())
    st.title("Property-Mate")
    st.html("<div class='pm-login-title-wrap'><div class='pm-ppt-accent-rule'></div><div class='pm-login-anim-sub'>INTELLIGENT PROPERTY &amp; LEGAL DUE DILIGENCE</div></div>")

    with st.container(border=True):
        auth_tab_in, auth_tab_reg, auth_tab_rec = st.tabs(
            ["Sign in", "Create account", "Reset password"]
        )

        with auth_tab_in:
            if st.session_state.get("pm_session_expired_notice"):
                st.warning(
                    "Your previous authenticated session expired due to inactivity. Sign in again below.",
                    title="Session Expired",
                    icon=":material/timer_off:",
                )

            st.caption("Sign in with your registered **username** or **email address**.")
            with st.form("pm_login_form", border=False):
                username = st.text_input(
                    "Username or Email",
                    key="login_username",
                    placeholder="Enter your username or email",
                    autocomplete="username",
                )
                password = st.text_input(
                    "Password",
                    type="password",
                    key="login_password",
                    placeholder="Enter password",
                    autocomplete="current-password",
                )
                submitted = st.form_submit_button(
                    "Sign in",
                    type="primary",
                    icon=":material/lock:",
                    width="stretch",
                )

            if submitted:
                ident = (username or "").strip()
                if not ident or not password:
                    st.error("Please enter both your username/email and password.", icon=":material/error:")
                else:
                    rate_info = auth_service.get_rate_limit_status(ident)
                    if int(rate_info["locked_seconds_remaining"]) > 0:
                        rem_s = int(rate_info["locked_seconds_remaining"])
                        st.error(
                            f"Too many failed attempts. Account cooldown active ({rem_s}s remaining).",
                            title="Rate Limit Cooldown Active",
                            icon=":material/timer:",
                        )
                    else:
                        login_user = None
                        login_err = ""
                        with st.status("Validating credentials...", expanded=False) as auth_status:
                            login_user, login_err = auth_service.authenticate(ident, password)
                            if login_user is not None:
                                auth_status.update(label="Identity verified.", state="complete")
                            else:
                                auth_status.update(label="Authentication declined", state="error")

                        if login_user is not None:
                            record_login(st.session_state, login_user)
                            ws_repo.log_audit(
                                login_user.username,
                                login_user.role.value,
                                "USER_LOGIN",
                                details=f"fp={st.session_state.pm_session_fingerprint}; mode=upload_to_intelligence",
                            )
                            st.rerun()
                        else:
                            ws_repo.log_audit(
                                ident[:32],
                                "anonymous",
                                "USER_LOGIN_FAILED",
                                details="Authentication rejected or cooldown triggered",
                            )
                            st.error(login_err, title="Authentication Declined", icon=":material/lock:")
                            if "invalid" in login_err.lower():
                                st.info(
                                    "Tip: Usernames and emails are case-insensitive; passwords are case-sensitive. "
                                    "If you registered earlier on a cloud session that restarted, re-create your account in **Create account** or use **Quick Sign in as Demo User** below.",
                                    icon=":material/info:",
                                )

            with st.expander("Quick Demo Accounts & Instant Sign-In", expanded=False):
                st.caption("Use an instant demo profile or create your own free account in **Create account**.")
                st.markdown(
                    "- **Customer:** `demo_user` / `User@PropertyMate1`\n"
                    "- **Lawyer:** `lawyer_demo` / `Lawyer@PropertyMate1`\n"
                    "- **Admin:** `admin` / `Admin@PropertyMate1`"
                )
                if st.button("Quick Sign in as Demo User", icon=":material/flash_on:", width="stretch", key="quick_demo_login_btn"):
                    demo_u, _ = auth_service.authenticate("demo_user", "User@PropertyMate1")
                    if demo_u is not None:
                        record_login(st.session_state, demo_u)
                        ws_repo.log_audit(demo_u.username, demo_u.role.value, "USER_LOGIN_DEMO")
                        st.rerun()

        with auth_tab_reg:
            st.caption("Create your account for instant workspace access. You can sign in later using either your **Username** or **Email**.")
            with st.form("pm_register_form", border=False):
                rg1, rg2 = st.columns(2)
                reg_user = rg1.text_input("Username", key="reg_username", placeholder="Choose username (or email)")
                reg_email = rg2.text_input("Email address", key="reg_email", placeholder="name@example.com")
                rg3, rg4 = st.columns(2)
                reg_name = rg3.text_input("Full name", key="reg_fullname", placeholder="Your full name")
                reg_org = rg4.text_input("Organisation", value="Personal", key="reg_org")
                rg5, rg6 = st.columns(2)
                reg_role = rg5.selectbox("Role", ["customer", "lawyer", "consultant", "builder"], key="reg_role")
                reg_code = rg6.text_input(
                    "Invite Code (optional)",
                    type="password",
                    key="reg_invite_code",
                    placeholder="Optional",
                )
                reg_pass = st.text_input(
                    "Password (min 8 chars, include uppercase, lowercase & number)",
                    type="password",
                    key="reg_password",
                    placeholder="e.g. MyPass@2026",
                )
                reg_submit = st.form_submit_button("Create Account & Sign In", type="primary", icon=":material/person_add:", width="stretch")

            if reg_submit:
                reg_u_clean = (reg_user or "").strip()
                reg_e_clean = (reg_email or "").strip()
                if not reg_u_clean and not reg_e_clean:
                    st.error("Please enter a Username or Email address.", icon=":material/error:")
                else:
                    created, reg_err = auth_service.register_user(
                        reg_u_clean,
                        reg_name,
                        reg_pass,
                        role=UserRole(reg_role),
                        organisation=reg_org,
                        require_owner_permission=False,
                        access_code=reg_code,
                        email=reg_e_clean,
                    )
                    if created is not None:
                        ws_repo.log_audit(created.username, created.role.value, "USER_REGISTERED_ACTIVE")
                        record_login(st.session_state, created)
                        st.rerun()
                    else:
                        # Seamless UX: if user clicks Create Account again with an existing account's matching password, log them right in
                        existing_user, _auth_err = auth_service.authenticate(reg_u_clean or reg_e_clean, reg_pass)
                        if existing_user is not None:
                            ws_repo.log_audit(existing_user.username, existing_user.role.value, "USER_LOGIN_EXISTING_REG")
                            record_login(st.session_state, existing_user)
                            st.rerun()
                        else:
                            st.error(reg_err, icon=":material/error:")

        with auth_tab_rec:
            with st.form("pm_recovery_form", border=False):
                rc1, rc2 = st.columns(2)
                rv_user = rc1.text_input("Username or Email", key="rec_username", placeholder="Your username or email")
                rv_name = rc2.text_input("Registered Full Name", key="rec_fullname", placeholder="Full name")
                rv_pass = st.text_input("New Password (8+ chars, upper + lower + digit)", type="password", key="rec_password")
                rec_submit = st.form_submit_button("Reset Password", type="primary", icon=":material/key:", width="stretch")
            if rec_submit:
                ok_rv, msg_rv = auth_service.reset_password_verified(rv_user, rv_name, rv_pass)
                if ok_rv:
                    ws_repo.log_audit(rv_user.strip()[:32], "anonymous", "PASSWORD_RESET_SUCCESS")
                    st.success(msg_rv)
                else:
                    st.error(msg_rv)

    st.stop()

# Active workspace bucket + subtle fixed 3D skyline watermark (zero vertical layout space)
ws_id, ws_name = ensure_active_workspace(current_user)

st.html(
    """
    <style>
      .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] { background: transparent !important; }
      [data-testid="stMainBlockContainer"] { position: relative !important; z-index: 2 !important; }
      [data-testid="stElementContainer"]:has(iframe[title="Workspace 3D Watermark Background"]) {
        position: fixed !important;
        inset: 0 !important;
        height: 0 !important;
        min-height: 0 !important;
        margin: 0 !important;
        padding: 0 !important;
        z-index: 0 !important;
        pointer-events: none !important;
      }
      iframe[title="Workspace 3D Watermark Background"] {
        position: fixed !important;
        inset: 0 !important;
        width: 100vw !important;
        height: 100vh !important;
        border: none !important;
        z-index: 0 !important;
        pointer-events: none !important;
      }
    </style>
    """
)
st.iframe(
    render_3d_architectural_showcase_html(ambient=True),
    height=1,
    alt="Workspace 3D Watermark Background",
)

# Clean, calm Sidebar Rail (minimal metadata + focused navigation)
with st.sidebar:
    st.html(
        f"""
        <div class="pm-sidebar-card">
          <div class="pm-sidebar-title">PROPERTY-MATE™</div>
          <div class="pm-sidebar-meta">
            <strong>{current_user.full_name}</strong><br/>
            {role_display_name(current_user.role)} · {current_user.organisation}
          </div>
        </div>
        """
    )

    st.session_state.pm_preferred_language = st.selectbox(
        "Explanation language",
        SUPPORTED_LANGUAGES,
        index=safe_language_index(st.session_state.get("pm_preferred_language", "English")),
        key="sidebar_lang_select",
    )

    if st.button("Sign out", icon=":material/logout:", width="stretch", key="sidebar_logout_btn"):
        ws_repo.log_audit(current_user.username, current_user.role.value, "USER_LOGOUT", ws_id)
        logout_cleanup(st.session_state)
        st.rerun()

# Focused visible sidebar pages + hidden compatibility routes (keeps all st.switch_page routes & tests intact)
NAV_SECTIONS = [
    ("Investigate", [
        ("dashboard", "app_pages/dashboard.py", "Upload & Investigate", ":material/upload_file:", "Upload property files and run the 10-Section Property Investigation pipeline.", "visible"),
        ("complete_reports", "app_pages/analysis_report.py", "Intelligence Report", ":material/picture_as_pdf:", "10-Section Property Intelligence Report, Suitability & Exports.", "visible"),
        ("ai_analysis", "app_pages/document_analysis.py", "Document Viewer", ":material/document_scanner:", "Multi-color event highlights, entities & translation.", "visible"),
        ("ai_assistant", "app_pages/ai_assistant.py", "LEGIT AI Assistant", ":material/smart_toy:", "Evidence-grounded property legal assistant.", "visible"),
    ]),
    ("Governance", [
        ("language_centre", "app_pages/language_centre.py", "Language Centre", ":material/translate:", "Multilingual legal terminology & translation.", "visible"),
        ("security_audit", "app_pages/security_audit.py", "Security & Audit", ":material/security:", "Hash-chained audit logs, consent & privacy controls.", "visible"),
        ("lawyer_review", "app_pages/lawyer_review.py", "Lawyer Review", ":material/gavel:", "Human advocate review & annotations.", "visible"),
        ("administration", "app_pages/admin_panel.py", "Administration", ":material/admin_panel_settings:", "Platform user & role administration.", "visible"),
    ]),
    ("Additional Tools", [
        ("property_intelligence", "app_pages/property_intelligence.py", "Property Intelligence", ":material/analytics:", "Domain engines & spatial inspection.", "hidden"),
        ("upload_documents", "app_pages/home.py", "Batch Upload", ":material/cloud_upload:", "Batch multi-document uploader.", "hidden"),
        ("record_comparison", "app_pages/record_comparison.py", "Compare Documents", ":material/compare_arrows:", "Cross-document comparison.", "hidden"),
        ("chronology", "app_pages/chronology.py", "Chronology", ":material/timeline:", "Ownership & transaction chronology.", "hidden"),
        ("document_manager", "app_pages/document_manager_page.py", "Document Archive", ":material/folder:", "Uploaded file metadata & SHA-256 checksums.", "hidden"),
        ("my_properties", "app_pages/my_properties.py", "Properties & History", ":material/history:", "Property investigations list.", "hidden"),
        ("client_management", "app_pages/client_management.py", "Clients", ":material/group:", "Client records.", "hidden"),
        ("real_estate_portfolio", "app_pages/portfolio.py", "Valuation Analytics", ":material/business:", "Consideration & comparable metrics.", "hidden"),
        ("team_collaboration", "app_pages/team_collaboration.py", "Team", ":material/groups:", "Collaborator assignments.", "hidden"),
        ("analytics", "app_pages/analytics.py", "Risk Analytics", ":material/analytics:", "OCR confidence & risk distribution.", "hidden"),
        ("evaluation_models", "app_pages/evaluation_benchmark.py", "Model Benchmarks", ":material/fact_check:", "CER/WER/F1/FPR benchmarks.", "hidden"),
        ("settings", "app_pages/settings.py", "Settings", ":material/settings:", "Application preferences.", "hidden"),
    ]),
]

flat_pages = []
for _group_title, items in NAV_SECTIONS:
    for cap, path, title, icon, help_txt, vis in items:
        if has_capability(current_user.role, cap):
            flat_pages.append(
                st.Page(path, title=title, icon=icon, help=help_txt, url_path=cap, visibility=vis)
            )

active_page = st.navigation(flat_pages, position="top")
active_page.run()
