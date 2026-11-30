# Property-Mate — Privacy Policy Draft

1. **Purpose Limitation:** Uploaded property documents are processed solely to generate document readings, consistency checks, and verification reports requested by the authenticated user.
2. **Temporary Processing (Default `session_only`):** Uploaded PDF/image files and rendered page previews are stored inside session-scoped temporary directories (`data/tmp/<session_id>`) and deleted upon report download, manual purge, logout, or expiry (`temp_expiry_minutes`).
3. **Database Boundaries:** The persistent SQLite database stores user accounts, roles, workspace names, non-sensitive client metadata, lawyer review decisions, and operational audit timestamps—never raw property document files in `session_only` mode.
4. **No Unconsented AI Training:** Uploaded customer documents are never used to train models or sent to third-party public LLM APIs without an explicit, approved, and disclosed processing path.
5. **User Control:** Users may clear active session data and delete temporary files at any time via **Complete Reports**, **Document Manager**, **Security and Audit**, or **Sign out**.
