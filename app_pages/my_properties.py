"""2. My Properties — Create and switch isolated property workspaces."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from core.rbac import has_capability
from utils.ui_helpers import ensure_active_workspace, get_workspace_repository

user = st.session_state.pm_user
ws_repo = get_workspace_repository()
active_ws_id, active_ws_name = ensure_active_workspace(user)

st.title("My Properties", icon=":material/home:")
st.caption("Organise uploaded documents and due diligence sessions into isolated property workspaces.")

include_org = user.organisation if has_capability(user.role, "administration") else None
workspaces = ws_repo.list_workspaces(user.username, include_all_org=include_org)

with st.container(border=True):
    st.subheader("Switch active property workspace")
    ws_map = {f"{w.property_name} ({w.location_hint or 'No location'}) [{w.id}]": w for w in workspaces}
    labels = list(ws_map.keys())
    default_idx = next((i for i, lbl in enumerate(labels) if ws_map[lbl].id == active_ws_id), 0)
    selected_label = st.selectbox("Active property workspace", labels, index=default_idx, key="my_prop_switch")
    if st.button("Set as active workspace", type="primary", icon=":material/check_circle:", key="my_prop_set_btn"):
        chosen = ws_map[selected_label]
        st.session_state.pm_active_workspace_id = chosen.id
        st.session_state.pm_active_workspace_name = chosen.property_name
        ws_repo.log_audit(user.username, user.role.value, "WORKSPACE_SWITCHED", chosen.id)
        st.success(f"Active workspace switched to **{chosen.property_name}**.")
        st.rerun()

with st.container(border=True):
    st.subheader("Create a new property workspace")
    with st.form("create_workspace_form", border=False):
        p_name = st.text_input("Property name / title", placeholder="e.g. Yelahanka Site #18 (Sy. No. 125/4)")
        p_loc = st.text_input("Location / Village / City", placeholder="e.g. Yelahanka, Bengaluru")
        p_client = st.text_input("Client name (optional)", placeholder="For lawyers/consultants")
        p_proj = st.text_input("Project / portfolio name (optional)", placeholder="For builders")
        if st.form_submit_button("Create workspace", type="primary", icon=":material/add:"):
            if not p_name.strip():
                st.error("Property name is required.")
            else:
                created = ws_repo.create_workspace(
                    owner_username=user.username,
                    organisation=user.organisation,
                    property_name=p_name,
                    location_hint=p_loc,
                    client_name=p_client,
                    project_name=p_proj,
                )
                st.session_state.pm_active_workspace_id = created.id
                st.session_state.pm_active_workspace_name = created.property_name
                ws_repo.log_audit(user.username, user.role.value, "WORKSPACE_CREATED", created.id)
                st.success(f"Created and activated **{created.property_name}**.")
                st.rerun()

if workspaces:
    df = pd.DataFrame(
        [
            {
                "ID": w.id,
                "Property": w.property_name,
                "Location": w.location_hint or "-",
                "Client": w.client_name or "-",
                "Project": w.project_name or "-",
                "Owner": w.owner_username,
                "Status": w.status,
            }
            for w in workspaces
        ]
    )
    st.dataframe(df, hide_index=True, alt="List of property workspaces accessible to the current user")
