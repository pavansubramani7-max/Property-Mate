# Property-Mate — Security Architecture

## Implemented Controls
1. **Password Hashing:** Argon2id via `argon2-cffi` (with `PBKDF2-HMAC-SHA256`, 200,000 iterations fallback).
2. **Session Controls:**
   - No "Remember Me" or persistent cookie login.
   - Explicit inactivity expiry (`session_timeout_minutes`, default 30 min) clearing `pm_*` session keys and temporary directories.
3. **Role-Based Access Control (`core/rbac.py`):**
   - 6 canonical roles (`customer`, `lawyer`, `consultant`, `builder`, `enterprise_admin`, `platform_admin`) enforced at navigation and page entry (`require_capability`).
4. **Workspace Isolation:**
   - Queries in `WorkspaceRepository` scope workspaces, clients, and document metadata indices to the authenticated owner or explicitly assigned collaborators (`team_memberships`).
5. **Upload Validation:**
   - Extension allowlist (`.pdf`, `.jpg`, `.jpeg`, `.png`) plus magic-byte header verification (`%PDF`, `\xff\xd8`, `\x89PNG\r\n\x1a\n`) and filename sanitization.
6. **Zero PII Logging:**
   - `audit_logs` records operational events (`USER_LOGIN`, `DOCUMENTS_ANALYSED`, `REPORT_DOWNLOADED`, `TEMP_FILES_DELETED`) without writing document text, party names, or survey numbers.
7. **Parameterized SQLite Queries:**
   - All SQL queries use `?` placeholders; no string interpolation of user inputs.
