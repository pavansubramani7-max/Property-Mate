# Property-Mate Enterprise — Current Architecture

## 1. High-Level Module Map

```text
Property-Mate/
├── api/                       # FastAPI REST + SSE streaming backend (LEGIT AI + Jobs + Geospatial + Registry)
├── app.py                     # Streamlit compatibility entrypoint (auth gate, session enforcement, st.navigation)
├── config.yaml                # Runtime privacy, OCR, validation, auth settings
├── .streamlit/config.toml     # Clean White & Warm Alabaster institutional theme
├── app_pages/                 # Streamlit multipage compatibility views
├── core/                      # Config, Argon2id auth, privacy cleanup, document catalogue, model_registry, workflow
├── database/                  # SQLite schema (auth + conversations + investigation_jobs + audit ledger)
├── preprocessing/             # PyMuPDF page renderer, OpenCV deskew/CLAHE, Document Vision regions/duplicates
├── ocr/                       # Tesseract wrapper, script detector, 7-color bounding-box page annotator
├── nlp/                       # Cleaner, NumPy DeedClassifier/LanguageDetector/DiscrepancyClassifier, NER, survey, date
├── document_rules/            # Per-document mandatory fields and clause keyword rules
├── geospatial/                # Coordinate validator, LocalReferenceGeoProvider, screening bands, honest gov registry
├── validation/                # Suitability engine (100-pt ledger), temporal_reasoning, mandatory & consistency checks
├── legal_knowledge/           # LEGIT AI engine, hybrid RAG, curated Indian property acts/sections, financial solver
├── reporting/                 # 10-Section Dossier builder, 9-sheet XLSX / HTML / JSON / CSV / ReportLab PDF exports
├── tests/                     # Pytest suite + fixtures/property_cases (Green Meadows & Lakeview Enclave synthetic PDFs)
├── utils/                     # File magic-byte check, logging, text normalization, UI helpers
└── web/                       # Primary Next.js 15 App Router UI (Clean White & Alabaster + Leaflet GIS map)
```

## 2. Startup Procedure

```powershell
# FastAPI REST + SSE Backend (port 8010)
C:\Users\pavan\.gemini\antigravity\scratch\python_env\python.exe -m uvicorn api.server:app --host 127.0.0.1 --port 8010

# Next.js LEGIT AI Web Platform (port 3000)
Set-Location C:\Users\pavan\.gemini\antigravity\scratch\Property-Mate\web
npm.cmd run build
npm.cmd run start

# Streamlit Compatibility Workspace (port 8501)
C:\Users\pavan\.gemini\antigravity\scratch\python_env\python.exe -m streamlit run app.py --server.port 8501 --server.headless true
```

## 3. End-to-End Evidence Flow
1. User authenticates against SQLite (`data/property_mate.db`, `users` + `roles` + `admins` + `app_settings` + `investigation_jobs` + `audit_logs`).
2. Uploads pass magic-byte and embedded-JS/PDF validation before temporary workspace processing (`data/tmp/<session_id>/`).
3. `core/workflow_manager.py` orchestrates PDF/DOCX/image extraction, vision region/duplicate checks, language/script normalization, classification, entity/survey/date extraction, and legal clause matching.
4. `validation/temporal_reasoning.py` checks chronology order, party continuity, unreleased mortgages, survey mismatches, and measurements.
5. `geospatial/geospatial_engine.py` validates coordinates (`REVERSED_COORDINATES`, `INVALID_COORDINATES`, `MISSING_COORDINATES`, `CANDIDATE LOCATION — UNVERIFIED`) and runs configurable screening bands over `LocalReferenceGeoProvider`.
6. `validation/suitability_engine.py` computes the 100-point ledger across 7 weighted pillars and applies explicit critical-risk overrides (`PROCEED`, `PROCEED WITH CAUTION`, `DO NOT PROCEED`, `INSUFFICIENT EVIDENCE`).
7. `reporting/dossier_builder.py` compiles **exactly 10 structured sections** (`SECTION 01` – `SECTION 10`), served consistently across Next.js, Streamlit, LEGIT AI chat citations, PDF, 9-sheet `.xlsx`, `.html`, `.json`, and `.csv`.
