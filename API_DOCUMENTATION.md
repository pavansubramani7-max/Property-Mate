# Property-Mate & LEGIT AI — API Documentation

The FastAPI backend (`api/server.py`) powers both the **Next.js + Three.js LEGIT AI Web Platform** (`web/`) and headless integrations, sharing the exact `core/`, `database/`, `nlp/`, `ocr/`, `legal_knowledge/`, `validation/`, and `reporting/` engines.

## Start the API Server
```bat
cd /d C:\Users\pavan\.gemini\antigravity\scratch\Property-Mate
C:\Users\pavan\.gemini\antigravity\scratch\python_env\python.exe -m uvicorn api.server:app --host 127.0.0.1 --port 8010
```

## Endpoints
- `GET /health` — Service liveness check (`{"status": "ok", "service": "property-mate", "central_ai": "LEGIT AI"}`).
- `GET /api/v1/legit/capabilities` — Answer modes, supported languages, model calibration metrics & honest LLM provider availability.
- `POST /api/v1/legit/public-ask` & `POST /api/v1/legit/public-ask/stream` — Rate-limited public LEGIT AI endpoint (General & Verified Research modes; zero private documents).
- `POST /api/v1/auth/login`, `/register`, `/recover`, `/logout`, `GET /api/v1/auth/me` — Argon2id auth, brute-force lockout, Bearer token + CSRF protection.
- `GET/POST /api/v1/conversations`, `PATCH/DELETE /api/v1/conversations/{conv_id}`, `GET/POST /api/v1/conversations/{conv_id}/messages`, `POST /api/v1/conversations/{conv_id}/stream`, `PUT /api/v1/conversations/{conv_id}/messages/{msg_id}` — Tenant-isolated persistent LEGIT AI chats with SSE token streaming, citations, confidence, follow-ups & visual payloads.
- `GET /api/v1/investigations`, `POST /api/v1/investigations/sample`, `POST /api/v1/investigations/upload`, `GET/DELETE /api/v1/investigations/{inv_id}`, `GET /api/v1/investigations/{inv_id}/export/{fmt}` (`pdf`, `xlsx`, `html`, `json`, `csv`) — Malware-scanned uploads, 27-section dossiers & multi-format exports.
- `POST /api/v1/analyze` & `POST /api/v1/report/pdf` — Stateless document analysis and in-memory PDF report generation.
- `GET /api/v1/audit/logs` — SHA-256 hash-chained audit logs.
