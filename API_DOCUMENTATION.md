# Property-Mate Enterprise & LEGIT AI — API Documentation

The FastAPI backend (`api/server.py`) powers the **Next.js 15 Clean White Institutional UI** (`web/`) and headless integrations, sharing the exact `core/`, `database/`, `nlp/`, `ocr/`, `geospatial/`, `legal_knowledge/`, `validation/`, and `reporting/` engines.

## Start the API Server
```bat
cd /d C:\Users\pavan\.gemini\antigravity\scratch\Property-Mate
C:\Users\pavan\.gemini\antigravity\scratch\python_env\python.exe -m uvicorn api.server:app --host 127.0.0.1 --port 8010
```

## Endpoints
- `GET /health` — Service liveness check (`{"status": "ok", "service": "property-mate", "central_ai": "LEGIT AI"}`).
- `GET /api/v1/legit/capabilities` — Answer modes, supported languages, model calibration metrics & honest LLM provider availability.
- `GET /api/v1/models/registry` — Honest versioned model registry (`ACTIVE_LOCAL` NumPy/OCR models + `REQUIRES_EXTERNAL_WEIGHTS_AND_DEPS` external deep-learning adapters with `validation_accuracy: null`).
- `GET /api/v1/geospatial/integrations` — Government & official land-record portal integration registry (status-labeled; no unauthenticated portal scraping).
- `POST /api/v1/geospatial/evaluate` — Coordinate validator + configurable screening-band evaluation against geospatial features.
- `POST /api/v1/legit/public-ask` & `POST /api/v1/legit/public-ask/stream` — Rate-limited public LEGIT AI endpoint (General & Verified Research modes; zero private documents).
- `POST /api/v1/auth/login`, `/register`, `/recover`, `/logout`, `GET /api/v1/auth/me` — Argon2id auth, brute-force lockout, Bearer token + CSRF protection.
- `GET/POST /api/v1/conversations`, `PATCH/DELETE /api/v1/conversations/{conv_id}`, `GET/POST /api/v1/conversations/{conv_id}/messages`, `POST /api/v1/conversations/{conv_id}/stream`, `PUT /api/v1/conversations/{conv_id}/messages/{msg_id}` — Tenant-isolated persistent LEGIT AI chats with SSE streaming, citations, calibrated confidence, suitability breakdown & geospatial map payloads.
- `GET /api/v1/investigations`, `POST /api/v1/investigations/sample`, `POST /api/v1/cases/green_meadows`, `POST /api/v1/cases/lakeview_enclave`, `POST /api/v1/investigations/upload`, `GET/DELETE /api/v1/investigations/{inv_id}`, `GET /api/v1/investigations/{inv_id}/export/{fmt}` (`pdf`, `xlsx`, `html`, `json`, `csv`) — Malware-scanned uploads, 10-section investigation reports, synthetic test cases & multi-format exports.
- `POST /api/v1/jobs/investigate`, `GET /api/v1/jobs`, `GET /api/v1/jobs/{job_id}` — SQLite-backed durable asynchronous document investigation jobs.
- `POST /api/v1/analyze` & `POST /api/v1/report/pdf` — Stateless document analysis and in-memory PDF report generation.
- `GET /api/v1/audit/logs` — SHA-256 hash-chained audit logs.
