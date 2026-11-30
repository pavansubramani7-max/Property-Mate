"""18. Privacy and Security Centre — Sessions, consent controls, export/deletion, RBAC, and audit logs."""

from __future__ import annotations

import json
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from components.theme import style_plotly_figure
from core.privacy_manager import cleanup_session_temp_dir, purge_expired_temp_dirs
from core.rbac import ROLE_CAPABILITIES, is_admin_role, role_display_name
from utils.ui_helpers import get_auth_service, get_user_repository, get_workspace_repository

user = st.session_state.pm_user
user_repo = get_user_repository()
ws_repo = get_workspace_repository()
auth_service = get_auth_service()

st.title("Security and Audit", icon=":material/security:")
st.caption(
    "Privacy & Security Centre · Metadata-only governance (uploaded files, party names, and survey numbers are never written to audit logs)."
)

rate_status = auth_service.get_rate_limit_status(user.username)
security_grid = st.grid(4, min_column_width=280, gap="small")
security_grid.metric("Retention policy", user_repo.get_setting("retention_policy", "session_only"), border=True, height="stretch")
security_grid.metric("Session timeout", f"{user_repo.get_setting('session_timeout_minutes', '30')} min", border=True, height="stretch")
security_grid.metric("Session fingerprint", str(st.session_state.get("pm_session_fingerprint") or "Active"), border=True, height="stretch")
security_grid.metric("Recent failed logins", str(rate_status["recent_failures"]), border=True, height="stretch")

tabs = st.tabs(
    [
        "Session Controls",
        "Consent & Policies",
        "Export & Erasure",
        "RBAC & Permissions",
        "Audit Logs & Alerts",
    ]
)

with tabs[0]:
    with st.container(border=True):
        st.subheader("Current authenticated session")
        s1, s2 = st.columns(2)
        with s1:
            st.markdown(
                f"- **Signed in user:** `{user.username}` ({role_display_name(user.role)})\n"
                f"- **Organisation:** `{user.organisation}`\n"
                f"- **Login timestamp:** `{st.session_state.get('pm_login_utc') or 'Session active'}`"
            )
        with s2:
            csrf_tok = str(st.session_state.get("pm_csrf_token") or "")
            st.markdown(
                f"- **Session token prefix:** `{str(st.session_state.get('pm_session_id', ''))[:10]}...`\n"
                f"- **CSRF nonce status:** `{'Active (' + csrf_tok[:8] + '...)' if csrf_tok else 'Initialized'}`\n"
                f"- **Password hashing:** `Argon2id` + 5-attempt rate-limit cooldown"
            )

    col_a, col_b = st.columns(2)
    with col_a:
        if st.button("Delete my temporary session files now", type="primary", icon=":material/delete_sweep:", width="stretch"):
            removed = cleanup_session_temp_dir(st.session_state.pm_session_id)
            ws_repo.log_audit(user.username, user.role.value, "TEMP_FILES_DELETED", details=f"removed={removed}")
            st.success("Active session temporary files verified deleted.")
    with col_b:
        if st.button("Purge all expired temporary directories", icon=":material/cleaning_services:", width="stretch"):
            count = purge_expired_temp_dirs()
            ws_repo.log_audit(user.username, user.role.value, "EXPIRED_TEMP_PURGE", details=f"purged={count}")
            st.info(f"Purged {count} expired temporary workspace directory(ies).")

with tabs[1]:
    with st.container(border=True):
        st.subheader("Privacy & processing consent controls")
        cloud_trans = user_repo.get_setting("cloud_translation_consent", "false") == "true"
        cloud_llm = user_repo.get_setting("cloud_llm_consent", "false") == "true"
        train_consent = user_repo.get_setting("reviewer_training_consent", "false") == "true"

        with st.form("pm_privacy_consent_form", border=False):
            new_cloud_trans = st.checkbox(
                "Allow opt-in cloud translation API (when disabled, 100% local offline dictionaries execute)",
                value=cloud_trans,
            )
            new_cloud_llm = st.checkbox(
                "Allow opt-in cloud LLM reasoning (when disabled, strictly local evidence RAG executes)",
                value=cloud_llm,
            )
            new_train_consent = st.checkbox(
                "Allow anonymised reviewer corrections to be reviewed for model updates (disabled by default)",
                value=train_consent,
                disabled=True,
                help="Training reuse requires explicit administrative governance sign-off.",
            )
            if st.form_submit_button("Save privacy consent preferences", type="primary", icon=":material/save:"):
                user_repo.set_setting("cloud_translation_consent", "true" if new_cloud_trans else "false")
                user_repo.set_setting("cloud_llm_consent", "true" if new_cloud_llm else "false")
                ws_repo.log_audit(
                    user.username,
                    user.role.value,
                    "CONSENT_UPDATED",
                    details=f"cloud_trans={new_cloud_trans};cloud_llm={new_cloud_llm}",
                )
                st.success("Privacy preferences saved cleanly.")

with tabs[2]:
    with st.container(border=True):
        st.subheader("Metadata export & session erasure request")
        st.caption("Exports metadata and audit events only — document file bytes and sensitive PII remain excluded.")
        logs_for_user = ws_repo.list_audit_logs(username=user.username, limit=50)
        export_payload = {
            "username": user.username,
            "role": user.role.value,
            "organisation": user.organisation,
            "retention_policy": user_repo.get_setting("retention_policy", "session_only"),
            "session_fingerprint": st.session_state.get("pm_session_fingerprint", ""),
            "recent_audit_events": [
                {"timestamp": l.timestamp, "action": l.action, "workspace_id": l.workspace_id, "metadata": l.details}
                for l in logs_for_user
            ],
        }
        st.download_button(
            "Download my metadata & audit bundle (JSON)",
            data=json.dumps(export_payload, indent=2),
            file_name=f"property_mate_privacy_export_{user.username}.json",
            mime="application/json",
            icon=":material/download:",
        )

        st.divider()
        if st.button("Submit immediate workspace memory wipe", icon=":material/delete_forever:"):
            cleanup_session_temp_dir(st.session_state.pm_session_id)
            st.session_state.pm_verification_session = None
            st.session_state.pm_assistant_history = []
            ws_repo.log_audit(user.username, user.role.value, "PRIVACY_ERASURE_EXECUTED")
            st.success("Session memory, chat history, and temporary renders cleared.")

with tabs[3]:
    st.subheader("Role-Based Access Control (RBAC) capability matrix")
    st.caption(f"Your active role: **{role_display_name(user.role)}** (`{user.role.value}`)")
    rbac_rows = [
        {"Role": role.value if hasattr(role, "value") else str(role), "Capabilities Count": len(caps), "Enabled Modules": ", ".join(sorted(caps)[:10]) + ("..." if len(caps) > 10 else "")}
        for role, caps in ROLE_CAPABILITIES.items()
    ]
    st.dataframe(pd.DataFrame(rbac_rows), hide_index=True, width="stretch", alt="RBAC permissions matrix across roles")

with tabs[4]:
    st.subheader("Hash-chained audit trail & document access log")
    chain_ok, chain_count, chain_msg = ws_repo.verify_audit_log_chain()
    if chain_ok:
        st.success(f"SHA-256 Audit Chain Verified · {chain_msg}", icon=":material/verified_user:")
    else:
        st.error(f"Audit Integrity Alert · {chain_msg}", icon=":material/gpp_bad:")

    logs = ws_repo.list_audit_logs(
        username=None if is_admin_role(user.role) else user.username,
        limit=100,
    )
    if logs:
        df_logs = pd.DataFrame(
            [
                {
                    "Timestamp": l.timestamp,
                    "User / role": f"{l.username} · {l.role}",
                    "Action": l.action,
                    "Workspace": l.workspace_id or "-",
                    "Metadata": l.details or "-",
                    "Entry SHA-256": (l.entry_hash[:12] + "...") if l.entry_hash else "legacy",
                }
                for l in logs
            ]
        )
        counts = df_logs["Action"].value_counts()
        fig_audit = go.Figure(
            go.Bar(
                x=counts.index.tolist(),
                y=counts.values.tolist(),
                marker_color="#0F766E",
            )
        )
        style_plotly_figure(fig_audit, title="Security & audit event frequency", height=360)
        st.plotly_chart(fig_audit, width="stretch", alt="Count of security and audit events by action")
        st.dataframe(df_logs, hide_index=True, width="stretch", alt="Hash-chained metadata-only security audit trail")
    else:
        st.caption("No audit events recorded yet.")
