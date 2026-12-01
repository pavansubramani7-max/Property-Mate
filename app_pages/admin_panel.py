"""20. Administration — User & 6-role RBAC management, document categories, and platform settings."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from core.document_manager import get_document_catalogue
from core.privacy_manager import purge_expired_temp_dirs
from core.rbac import role_display_name
from database.models import UserRole
from ocr.ocr_engine import get_ocr_status
from utils.ui_helpers import (
    get_auth_service,
    get_user_repository,
    get_workspace_repository,
    require_capability,
)

require_capability("administration")

auth_service = get_auth_service()
repo = get_user_repository()
ws_repo = get_workspace_repository()
current_user = st.session_state.pm_user

st.title("Administration", icon=":material/admin_panel_settings:")

tab_users, tab_cats, tab_status = st.tabs(
    ["User & Role Management", "Document Categories", "System Status & Hybrid Settings"],
    on_change="rerun",
)

if tab_users.open:
    with tab_users:
        users = repo.list_users()
        pending_users = [u for u in users if not u.is_active]
        if pending_users:
            with st.container(border=True):
                st.markdown(f"**Pending owner permission requests ({len(pending_users)})**")
                for pu in pending_users:
                    pc1, pc2 = st.columns([2.5, 1.0], vertical_alignment="center")
                    pc1.markdown(f"`{pu.username}` · {pu.full_name} ({role_display_name(pu.role)}, {pu.organisation})")
                    if pc2.button("Approve & Activate", key=f"approve_{pu.username}", type="primary", width="stretch"):
                        repo.set_user_active(pu.username, True)
                        ws_repo.log_audit(current_user.username, current_user.role.value, "USER_APPROVED_BY_OWNER", details=pu.username)
                        st.success(f"Approved '{pu.username}'.")
                        st.rerun()

        with st.form("admin_invite_code_form", border=True):
            st.markdown("**Owner Permission / Invite Code (Privacy Gate for New Account Requests)**")
            cur_code = auth_service.get_registration_invite_code()
            new_code = st.text_input("Active Invite Permission Code", value=cur_code, key="admin_invite_code_inp")
            if st.form_submit_button("Update Invite Code", icon=":material/key:"):
                if new_code.strip():
                    repo.set_setting("registration_invite_code", new_code.strip())
                    ws_repo.log_audit(current_user.username, current_user.role.value, "INVITE_CODE_UPDATED")
                    st.success("Owner invite permission code updated.")
                else:
                    st.error("Invite code cannot be empty.")

        user_df = pd.DataFrame(
            [
                {
                    "ID": u.id,
                    "Username": u.username,
                    "Full name": u.full_name,
                    "Role": role_display_name(u.role),
                    "Organisation": u.organisation,
                    "Active": u.is_active,
                    "Created": u.created_at,
                }
                for u in users
            ]
        )
        st.dataframe(user_df, hide_index=True, alt="Registered user accounts across all 6 roles")

        with st.form("admin_create_user_form", border=True):
            st.markdown("**Create new user account**")
            u_name = st.text_input("Username", key="admin_new_uname")
            u_full = st.text_input("Full name", key="admin_new_fname")
            u_org = st.text_input("Organisation", value="Personal", key="admin_new_org")
            u_pass = st.text_input("Initial password", type="password", key="admin_new_pass")
            u_role = st.selectbox(
                "Role",
                ["customer", "lawyer", "consultant", "builder", "enterprise_admin", "platform_admin"],
                key="admin_new_role",
            )
            if st.form_submit_button("Create account", type="primary", icon=":material/person_add:"):
                created, err = auth_service.register_user(
                    u_name,
                    u_full,
                    u_pass,
                    role=UserRole(u_role),
                    organisation=u_org,
                )
                if created:
                    ws_repo.log_audit(current_user.username, current_user.role.value, "ADMIN_CREATED_USER", details=created.username)
                    st.success(f"Created {role_display_name(created.role)} account '{created.username}'.")
                    st.rerun()
                else:
                    st.error(err)

        usernames = [u.username for u in users if u.username != current_user.username]
        if usernames:
            with st.container(border=True):
                st.markdown("**Modify account status or role**")
                target = st.selectbox("Select account", usernames, key="admin_target_user")
                c1, c2, c3 = st.columns(3)
                if c1.button("Activate account", key="admin_act_btn", width="stretch"):
                    repo.set_user_active(target, True)
                    ws_repo.log_audit(current_user.username, current_user.role.value, "USER_ACTIVATED", details=target)
                    st.rerun()
                if c2.button("Deactivate account", key="admin_deact_btn", width="stretch"):
                    repo.set_user_active(target, False)
                    ws_repo.log_audit(current_user.username, current_user.role.value, "USER_DEACTIVATED", details=target)
                    st.rerun()
                new_r = c3.selectbox(
                    "New role",
                    ["customer", "lawyer", "consultant", "builder", "enterprise_admin", "platform_admin"],
                    key="admin_change_role_sel",
                )
                if st.button("Update role", key="admin_update_role_btn"):
                    repo.update_user_role(target, UserRole(new_r))
                    ws_repo.log_audit(current_user.username, current_user.role.value, "ROLE_UPDATED", details=f"{target}->{new_r}")
                    st.rerun()

if tab_cats.open:
    with tab_cats:
        catalogue = get_document_catalogue(repo)
        cat_df = pd.DataFrame(
            [{"Category": c.name, "Group": c.group, "Description": c.description} for c in catalogue]
        )
        st.dataframe(cat_df, hide_index=True, alt="Supported property document categories")

        with st.form("admin_add_cat_form", border=True):
            st.markdown("**Add extensible document category**")
            cat_name = st.text_input("Category name", key="admin_cat_name")
            cat_group = st.text_input("Category group", value="Building and supporting documents", key="admin_cat_group")
            cat_desc = st.text_area("Description", key="admin_cat_desc")
            if st.form_submit_button("Add category", type="primary", icon=":material/add:"):
                if cat_name.strip():
                    repo.add_custom_category(cat_name, cat_group, cat_desc)
                    st.success(f"Added category '{cat_name.strip()}'.")
                    st.rerun()
                else:
                    st.error("Category name is required.")

if tab_status.open:
    with tab_status:
        ocr = get_ocr_status()
        s1, s2, s3, s4, s5, s6 = st.columns(6)
        s1.metric("Tesseract", "Ready" if ocr["tesseract_available"] else "Missing", border=True, height="stretch")
        s2.metric("Kannada", "Yes" if ocr["supports_kannada"] else "No", border=True, height="stretch")
        s3.metric("Hindi", "Yes" if ocr["supports_hindi"] else "No", border=True, height="stretch")
        s4.metric("Tamil", "Yes" if ocr["supports_tamil"] else "No", border=True, height="stretch")
        s5.metric("Telugu", "Yes" if ocr["supports_telugu"] else "No", border=True, height="stretch")
        s6.metric("Malayalam", "Yes" if ocr.get("supports_malayalam") else "No", border=True, height="stretch")

        with st.form("admin_settings_form", border=True):
            st.markdown("**Hybrid deployment & privacy settings**")
            dep_mode = st.selectbox(
                "Deployment profile",
                ["hybrid_local_first", "cloud", "private_onprem"],
                index=["hybrid_local_first", "cloud", "private_onprem"].index(
                    repo.get_setting("deployment_mode", "hybrid_local_first")
                )
                if repo.get_setting("deployment_mode", "hybrid_local_first") in ["hybrid_local_first", "cloud", "private_onprem"]
                else 0,
            )
            ret_policy = st.selectbox(
                "Retention policy",
                ["session_only", "private_workspace"],
                index=0 if repo.get_setting("retention_policy", "session_only") == "session_only" else 1,
            )
            timeout_val = st.number_input(
                "Session expiry timeout (minutes)",
                min_value=5,
                max_value=180,
                value=int(repo.get_setting("session_timeout_minutes", "30") or 30),
            )
            temp_ttl = st.number_input(
                "Abandoned temp upload expiry (minutes)",
                min_value=5,
                max_value=180,
                value=int(repo.get_setting("temp_expiry_minutes", "30") or 30),
            )
            conf_thresh = st.slider(
                "OCR low-confidence highlight threshold (%)",
                min_value=40,
                max_value=95,
                value=int(repo.get_setting("ocr_low_confidence_threshold", "70") or 70),
            )
            if st.form_submit_button("Save settings", type="primary", icon=":material/save:"):
                repo.set_setting("deployment_mode", dep_mode)
                repo.set_setting("retention_policy", ret_policy)
                repo.set_setting("session_timeout_minutes", str(timeout_val))
                repo.set_setting("temp_expiry_minutes", str(temp_ttl))
                repo.set_setting("ocr_low_confidence_threshold", str(conf_thresh))
                ws_repo.log_audit(current_user.username, current_user.role.value, "SETTINGS_UPDATED")
                st.success("Settings updated.")

        if st.button("Purge expired temporary directories now", icon=":material/cleaning_services:"):
            removed = purge_expired_temp_dirs(expiry_minutes=0)
            st.info(f"Removed {removed} temporary session directory(ies).")
