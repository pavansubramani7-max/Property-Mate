"""15. Team Collaboration — Workspace collaborator access management."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from utils.ui_helpers import (
    ensure_active_workspace,
    get_user_repository,
    get_workspace_repository,
    require_capability,
)

require_capability("team_collaboration")

user = st.session_state.pm_user
ws_id, ws_name = ensure_active_workspace(user)
ws_repo = get_workspace_repository()
user_repo = get_user_repository()

st.title("Team Collaboration", icon=":material/groups:")
st.caption(f"Grant controlled team access to property workspace **{ws_name}** (`{ws_id}`).")

all_usernames = [u.username for u in user_repo.list_users() if u.username != user.username and u.is_active]

with st.form("add_team_member_form", border=True):
    st.subheader("Add workspace collaborator")
    if all_usernames:
        member = st.selectbox("Select user", all_usernames)
        assigned = st.selectbox("Workspace role", ["Reviewer", "Analyst", "Viewer"])
        if st.form_submit_button("Grant access", type="primary", icon=":material/person_add:"):
            ws_repo.add_team_member(ws_id, member, assigned, user.username)
            ws_repo.log_audit(user.username, user.role.value, "TEAM_MEMBER_ADDED", ws_id, member)
            st.success(f"Added `{member}` as `{assigned}`.")
            st.rerun()
    else:
        st.info("No other active users available to add.")
        st.form_submit_button("Grant access", disabled=True)

members = ws_repo.list_team_members(ws_id)
if members:
    st.dataframe(
        pd.DataFrame(members),
        hide_index=True,
        alt="Team collaborators assigned to active property workspace",
    )
else:
    st.caption("No external collaborators assigned to this workspace yet.")
