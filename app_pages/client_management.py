"""12. Client Management — Lawyer, Consultant, and Enterprise client directory."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from utils.ui_helpers import get_workspace_repository, require_capability

require_capability("client_management")

user = st.session_state.pm_user
ws_repo = get_workspace_repository()

st.title("Client Management", icon=":material/group:")
st.caption("Manage property verification clients and connect them to isolated property workspaces.")

with st.form("add_client_form", border=True):
    st.subheader("Add client profile")
    c_name = st.text_input("Client full name", placeholder="e.g. Rajesh Kulkarni")
    c_contact = st.text_input("Contact email / phone", placeholder="e.g. client@example.com")
    c_notes = st.text_area("Matter notes (non-sensitive summary)")
    if st.form_submit_button("Save client", type="primary", icon=":material/person_add:"):
        if not c_name.strip():
            st.error("Client name is required.")
        else:
            created = ws_repo.create_client(user.username, c_name, c_contact, c_notes)
            ws_repo.log_audit(user.username, user.role.value, "CLIENT_CREATED", details=created.id)
            st.success(f"Added client **{created.client_name}**.")
            st.rerun()

clients = ws_repo.list_clients(user.username)
if clients:
    df = pd.DataFrame(
        [
            {
                "ID": c.id,
                "Client Name": c.client_name,
                "Contact": c.contact_info or "-",
                "Notes": c.notes or "-",
                "Created": c.created_at,
            }
            for c in clients
        ]
    )
    st.dataframe(df, hide_index=True, alt="Registered client profiles")
else:
    st.info("No clients added yet.")
