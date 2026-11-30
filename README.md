# PROPERTY-MATE ENTERPRISE
## India's AI-Powered Property Intelligence, Forensic Document Analysis & Due Diligence Platform

> **"Analyze. Verify. Trust."** — Understand every detail of your property from evidence-linked document analysis.

[![Python](https://img.shields.io/badge/Python-3.13-blue.svg)](https://python.org)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.67%2B-FF4B4B.svg)](https://streamlit.io)
[![FastAPI](https://img.shields.io/badge/FastAPI-REST%20API-009688.svg)](https://fastapi.tiangolo.com)
[![Tests](https://img.shields.io/badge/Tests-64%20cases%20(13%20modules)-brightgreen.svg)](#testing)
[![Frontend](https://img.shields.io/badge/LEGIT%20AI-Next.js%2015%20%2B%20Leaflet%20GIS-0F172A.svg)](#fastapi-rest-service--legit-ai-web-platform)
[![Languages](https://img.shields.io/badge/Languages-6%20Indic%20Scripts-orange.svg)](#language-support)
[![ML Models](https://img.shields.io/badge/NumPy%20ML-Zero%20SciPy%20DLL-success.svg)](#ml-models--zero-leakage-audit)

---

## Table of Contents
1. [Overview](#overview)
2. [UI & Visual Architecture](#ui--visual-architecture)
3. [Strict 10-Section Property Intelligence Report](#strict-10-section-property-intelligence-report)
4. [Geospatial, Temporal & Suitability Engines](#geospatial-temporal--suitability-engines)
5. [Synthetic Sample Testing Lab](#synthetic-sample-testing-lab)
6. [Honest Implementation Status Matrix](#honest-implementation-status-matrix)
7. [ML Models & Zero-Leakage Audit](#ml-models--zero-leakage-audit)
8. [Privacy, Security & Role-Based Access Control](#privacy-security--role-based-access-control)
9. [Installation & Quick Start](#installation--quick-start)
10. [FastAPI REST Service & LEGIT AI Web Platform](#fastapi-rest-service--legit-ai-web-platform)
11. [Testing](#testing)
12. [Deployment](#deployment)
13. [Version History](#version-history)
14. [Important Disclaimers](#important-disclaimers)

---

## Overview

**Property-Mate Enterprise** (central AI: **LEGIT AI**) is an evidence-driven Indian property intelligence and document due diligence platform built with a shared **FastAPI** engine, primary **Next.js 15 Clean White Institutional UI**, and **Streamlit** compatibility workspace.

Instead of acting as a generic chatbot or certifying legal title, Property-Mate executes a traceable documentary pipeline:

```
LOGIN (Argon2id + Brute-Force Lockout)
  → UPLOAD DOCUMENTS (PDF, DOCX, JPG, PNG, TIFF + Malware Scan)
  → OCR & SCRIPT NORMALIZATION (EN / KN / HI / TA / TE / ML)
  → DOCUMENT CLASSIFICATION, VISION REGIONS & ENTITY / SURVEY EXTRACTION
  → TEMPORAL & CONTRADICTION REASONING + GEOSPATIAL PROXIMITY SCREENING
  → 100-POINT SUITABILITY SCORING + STRICT 10-SECTION INVESTIGATION REPORT
  → EXPORT (PDF / 9-Sheet XLSX / HTML / JSON / CSV)
```

---

## UI & Visual Architecture

Property-Mate uses a **Clean White & Warm Alabaster Institutional Theme**:

- **Palette & Typography:** Pure white (`#FFFFFF`) primary canvas, warm alabaster (`#F8FAFC` / `#F1F5F9`) secondary panels, midnight slate (`#0F172A` / `#334155`) high-contrast text, and restrained antique gold (`#9E7316`) highlights.
- **Primary Web Platform (`web/`):** Focused 6-item navigation (`Home`, `Investigate Property`, `Intelligence Reports`, `Document Library`, `LEGIT AI`, `Security & Account`) with zero decorative 3D/radar clutter, interactive **Leaflet** geospatial property screening maps (`PropertyGeoMap.tsx`), and expandable **10-Section Report Viewer** (`DossierViewer.tsx`).
- **Streamlit Compatibility Workspace (`app.py`, `app_pages/`):** Preserved Clean White workflow synced to the same 10-section report, suitability breakdown, and geospatial screening.

---

## Strict 10-Section Property Intelligence Report

Every investigation, AI summary, and export renders **exactly 10 numbered sections** (`reporting/dossier_builder.py`):

| Section | Title | Core Coverage |
|---|---|---|
| `01` | Executive Property Intelligence | Property identity, suitability score, purchase recommendation, alerts, strengths/weaknesses, evidence coverage |
| `02` | Document Forensics and Authenticity Assessment | Document inventory, OCR confidence, vision regions (stamps/seals/signatures), duplicate pages, manual checks |
| `03` | Ownership, Title Chain and Legal Validity | Root of title, historical chronology, seller identity consistency, Mother/Sale deeds, POA/succession |
| `04` | Encumbrance, Financial and Liability Investigation | Encumbrance Certificate periods, active mortgages, unreleased loans, tax continuity, consideration checks |
| `05` | Government Records, Land Classification and Regulatory Compliance | RTC/Pahani, Mutation, A/B/E-Khata, DC Conversion, acquisition indicators, BDA/RERA & source distinction |
| `06` | Geospatial, Environmental and Location Intelligence | Coordinate validator, Leaflet map, configurable screening bands, lake/drain/SWD/STP proximity findings |
| `07` | Survey, Boundary, Access and Physical Verification | Survey/sub-division numbers, extents, N/S/E/W boundaries, access road, surveyor verification flags |
| `08` | Litigation, Disputes and Historical Risk | Litigation indicators, injunctions, disputes, acquisition notices, required court-record verification |
| `09` | Risk Assessment, Evidence Gaps and Verification Checklist | Consolidated severity register (`CRITICAL`–`INFORMATIONAL`), citations, model confidence vs legal severity |
| `10` | Final Purchase Suitability and Decision Intelligence | 100-point ledger breakdown, critical risk overrides, pre-token & pre-registration buyer conditions |

### Single-Source Multi-Format Exports
- **PDF Report (`.pdf`):** Institutional ReportLab 10-section dossier with cover page, TOC, and disclaimers.
- **Excel Workbook (`.xlsx`):** 9-sheet evidence register (`Document_Inventory`, `Ownership_Chronology`, `Financial_EC_Entries`, `Government_Records`, `Geospatial_Findings`, `Risk_Register`, `Missing_Evidence`, `Suitability_Scoring`, `Verification_Checklist`).
- **Standalone HTML (`.html`)**, **Structured JSON (`.json`)**, and **Chronology CSV (`.csv`)**.

---

## Geospatial, Temporal & Suitability Engines

- **Coordinate Validator & Reference Provider (`geospatial/geospatial_engine.py`):** Explicitly catches reversed lat/lon (`REVERSED_COORDINATES`), invalid bounds (`INVALID_COORDINATES`), missing coordinates (`MISSING_COORDINATES`), unverified locality-inferred centroids (`CANDIDATE LOCATION — UNVERIFIED`), and GIS offline states without claiming statutory buffer legality.
- **Temporal & Contradiction Reasoning (`validation/temporal_reasoning.py`):** Audits registration date < execution date sequences, seller continuity across deeds, unreleased mortgages, survey number conflicts, and duplicate-document claims.
- **100-Point Suitability Engine (`validation/suitability_engine.py`):** Title & Ownership (`25`), Legal & Regulatory (`20`), Financial & Encumbrance (`15`), Environmental & Geospatial (`15`), Documentary Integrity (`10`), Survey & Boundaries (`10`), Litigation & Disputes (`5`), plus non-overridable critical risk rules yielding strictly `PROCEED`, `PROCEED WITH CAUTION`, `DO NOT PROCEED`, or `INSUFFICIENT EVIDENCE`.

---

## Synthetic Sample Testing Lab

Watermarked synthetic test bundles (`SAMPLE / NOT VALID FOR LEGAL USE`) stored permanently in `tests/fixtures/property_cases/`:

- **Case A — GREEN MEADOWS (`case_builder.py` / `POST /api/v1/cases/green_meadows`):** 14 consistent digital records (Mother Deed, 2008 & 2016 Sale Deeds, EC, RTC, MR, A-Khata, Conversion, Layout, Tax Receipts, RERA, NOCs, Survey Sketch) returning high suitability (`>= 85`), clean chronology, and `0` critical overrides.
- **Case B — LAKEVIEW ENCLAVE (`POST /api/v1/cases/lakeview_enclave`):** Intentionally defective bundle (seller identity conflict, B-Khata/agricultural mismatch, unreleased SBI mortgage, bellandur lake & Rajakaluve overlap, date inversion, conflicting survey & extent, active O.S. suit notice) returning `DO NOT PROCEED`.

---

## Honest Implementation Status Matrix

| Capability | Status | Notes |
|---|---|---|
| Core Python pipeline, 10-section report, 9-sheet XLSX / PDF / HTML / JSON / CSV | **Implemented & Tested** | Pure Python + NumPy + PyMuPDF + ReportLab |
| Pure-NumPy classifiers (`DeedClassifier`, `LanguageDetector`, `DiscrepancyClassifier`) | **Implemented & Tested** | Versioned in `core/model_registry.py` with zero data leakage |
| External DL adapters (`LayoutLMv3`, `Legal-BERT`, `IndicBERT`, `BGE-M3`, `YOLO`, `PaddleOCR`) | **Requires external weights & deps** | Honestly flagged `REQUIRES_EXTERNAL_WEIGHTS_AND_DEPS` (`validation_accuracy: null`) |
| Geospatial screening (`LocalReferenceGeoProvider` + Bengaluru reference lakes/drains) | **Implemented & Tested** | Reference GIS dataset for Bengaluru/Karnataka; nationwide parcels require official GIS data |
| Government portal integrations (`Bhoomi`, `Kaveri`, `e-Swathu`, `BDA`, `eCourts`) | **Requires official data access** | Public status registry only; no unauthorized scraping |
| Cloud LLM synthesis (Gemini / OpenAI / Anthropic / Ollama) | **Requires external credentials** | Off by default (`external_ai_consent=False`); local deterministic synthesis works offline |

---

## Complete Repository Structure

```
Property-Mate/
├── app.py                              # Unified Streamlit entrypoint, login gateway & navigation
├── config.yaml                         # Runtime settings (ports, timeouts, OCR thresholds)
├── requirements.txt                    # Python runtime & test dependencies
├── restart_streamlit.bat               # Windows helper to restart Streamlit cleanly on port 8501
├── Dockerfile                          # Container image with Python 3.13 + multi-script Tesseract OCR
├── .streamlit/
│   └── config.toml                     # Clean White light theme, Times New Roman font & layout padding
├── styles/
│   └── main.css                        # Light editorial surfaces, sidebar rail & protected Material Icons
│
├── api/
│   └── server.py                       # FastAPI REST service (/health, /api/v1/analyze, /api/v1/report/pdf)
│
├── app_pages/                          # 20 Streamlit pages (visible core + hidden compatibility routes)
│   ├── dashboard.py                    # Upload & Investigate launchpad (10-stage auto-pipeline + tabs)
│   ├── analysis_report.py              # Complete Reports: 4-tab 27-Section Dossier, 3D analytics & exports
│   ├── document_analysis.py            # Forensic Viewer: 7-color annotated pages, 8-tab inspector & AI Q&A
│   ├── property_intelligence.py        # 3D Knowledge Hub: 3D evidence, spatial parcel, Sec. 58 & 12 engines
│   ├── ai_assistant.py                 # Hybrid RAG AI Legal Assistant
│   ├── language_centre.py              # Full-report Indic translation & legal glossary
│   ├── security_audit.py               # Integrity screening, consent & SHA-256 audit log viewer
│   ├── lawyer_review.py                # Human advocate side-by-side verification & corrections
│   ├── admin_panel.py                  # User/role administration (Enterprise Admin)
│   └── [home.py, chronology.py, record_comparison.py, document_manager_page.py,
│        my_properties.py, portfolio.py, analytics.py, evaluation_benchmark.py,
│        client_management.py, team_collaboration.py, settings.py]
│
├── components/                         # UI theming, 3D login backdrop, Plotly 3D graphs & charts
│   ├── theme.py
│   ├── login_gateway.py
│   ├── charts.py
│   ├── graph_3d.py
│   └── property_3d.py
│
├── core/                               # Auth, RBAC, config, RAG privacy, workflow orchestration
│   ├── authentication.py
│   ├── config.py
│   ├── document_manager.py
│   ├── integrity_screener.py
│   ├── knowledge_graph.py
│   ├── model_registry.py
│   ├── privacy_manager.py
│   ├── rbac.py
│   ├── session_manager.py
│   ├── summary_builder.py
│   └── workflow_manager.py
│
├── database/                           # SQLite auth/settings/audit persistence + Pydantic dossier models
│   ├── db.py
│   ├── dossier_models.py
│   ├── models.py
│   ├── user_repository.py
│   └── workspace_repository.py
│
├── document_rules/                     # 9 category validation rule modules
│   ├── affidavit.py, ec.py, gift_deed.py, khata.py, mother_deed.py,
│   └── partition_deed.py, release_deed.py, rtc.py, sale_deed.py
│
├── evaluation/                         # 26-case held-out benchmark suite & leakage evaluator
├── legal_knowledge/                    # 12 domain engines, Hybrid BM25+TF-IDF+KG RAG, TPA/RERA references
├── models/                             # Calibrated pure-NumPy JSON weights + SHA-256 manifest
├── nlp/                                # Multi-script NER, classifier, date/survey extractors, translator
├── ocr/                                # PyMuPDF + optional Tesseract OCR + 7-color bbox renderer
├── preprocessing/                      # Document vision (blur, stamps/seals/sig, tables), enhancement, layout
├── reporting/                          # 10-Section dossier builder, 7-color annotations, ReportLab PDF, 9-sheet XLSX
├── training/                           # Corpora, pure-NumPy Softmax + TF-IDF trainer, zero-leakage check
├── utils/                              # Chatbot UI, file/text helpers
├── validation/                         # Discrepancy engine, evidence citation gate, 100-pt suitability & temporal reasoning
├── tests/                              # 64 automated tests across 13 test files + synthetic property_cases fixtures
└── data/                               # Runtime SQLite (auth/settings/audit only) & purged tmp workspace
```

---

## Language Support (Zero Script Mixing)

Property-Mate supports **6 Indian languages** with full native script and numeral normalization (plus expandable architecture):

| Language | Script | Unicode Range | Numeral Set |
|---|---|---|---|
| **English** | Latin | `U+0041–U+007A` | `0–9` |
| **Kannada** (ಕನ್ನಡ) | Kannada | `U+0C80–U+0CFF` | `೦–೯` |
| **Hindi** (हिन्दी) | Devanagari | `U+0900–U+097F` | `०–९` |
| **Tamil** (தமிழ்) | Tamil | `U+0B80–U+0BFF` | `௦–௯` |
| **Telugu** (తెలుగు) | Telugu | `U+0C00–U+0C7F` | `౦–౯` |
| **Malayalam** (മലയാളം) | Malayalam | `U+0D00–U+0D7F` | `൦–൯` |

---

## 28 Supported Indian Property Document Types

Sale Deed · Mother Deed / Parent Deed · Gift Deed · Partition Deed · Release Deed · Agreement of Sale · Will Deed · General Power of Attorney · Joint Development Agreement · A-Khata Certificate · B-Khata Certificate · E-Khata Certificate · Khata Extract · Khata Transfer Records · Property Tax Receipts · Encumbrance Certificate (EC) · Form 15 EC · Form 16 EC · RTC / Pahani · Mutation Register Extract · Land Conversion Order · Occupancy Certificate · Completion Certificate · RERA Certificate · Affidavit · NOC · Indemnity Bond · Rental / Lease Agreement.

---

## ML Models & Zero-Leakage Audit

All 3 local ML models run cleanly in **pure NumPy** (`models/*.json`) with zero compiled `.pyd` DLL dependencies (`models/training_manifest.json`):

| Model | Weights File | Samples | Val Accuracy | Val Macro-F1 | Temperature | ECE (Calibrated) |
|---|---|---|---|---|---|---|
| **DeedClassifier** (28 classes, 12,000 TF-IDF features) | `models/deed_classifier_weights.json` | 990 | **100.0%** *(5-fold CV: 100.0%)* | **100.0%** *(CV: 100.0%)* | `0.35` | `0.000035` |
| **LanguageDetector** (6 languages, 4,500 features) | `models/language_detector_weights.json` | 186 | **100.0%** | **100.0%** | `0.35` | `0.0000` |
| **DiscrepancyClassifier** (6 classes, 12 tabular features) | `models/discrepancy_classifier_weights.json` | 360 | **98.61%** *(train: 99.65%)* | **98.72%** | `0.35` | `0.0096` |

- **Zero Data-Leakage Audit:** `deed_corpus` (990 train / 26 eval) and `language_corpus` (186 train / 26 eval) verified at `0` exact overlaps and `0` near-duplicate overlaps (Jaccard threshold `0.85`). Held-out 26-case benchmark evaluation measures **100.0% Category Acc**, **100.0% Language Acc**, **100.0% Entity F1**, **0.0 Discrepancy FPR**, and **100.0% Citation Correctness**.
- Retrain weights anytime: `python training/train_models.py`

---

## Privacy, Security & Role-Based Access Control

- **Authentication & Recovery (`core/authentication.py`):**
  - **Argon2id** password hashing (`PBKDF2-HMAC-SHA256` fallback).
  - **Brute-force rate limiting:** `5` failed attempts within a 300s window triggers a `60s` cooldown across both known and unknown accounts.
  - **Verified Password Recovery (`reset_password_verified`):** Validates registered full name before resetting credentials.
  - **No "Remember Me":** Idle sessions expire automatically (`session_timeout_minutes: 30` default in `config.yaml`) and purge temporary uploaded artifacts on expiry, logout, or report download.
- **Data Isolation (`database/`):** SQLite stores **only** authentication records, user settings, workspace metadata, and a **SHA-256 hash-chained audit ledger**; uploaded document bytes never persist to SQLite.
- **Cloud AI Opt-Out by Default:** External translation/cloud AI stays disabled unless explicitly consented by the user.
- **6 RBAC Roles (`core/rbac.py`):** `customer`, `owner` (`Property Owner`), `lawyer`, `consultant`, `builder`, `enterprise_admin`.

*(Local evaluation sandbox accounts shown inside the Login UI's collapsible Security Architecture & Demo Accounts section: `demo_user`, `lawyer_demo`, `enterprise_demo`, `admin`.)*

---

## Installation & Quick Start

### Prerequisites
- **Python 3.11+** (verified on **Python 3.13.18**)
- **Tesseract OCR** *(optional for digital PDFs/DOCX; required with `eng`, `kan`, `hin`, `tam`, `tel`, `mal` language data for raster scan images)*

### Setup & Launch (LEGIT AI Next.js + FastAPI + Streamlit)

```bash
# 1. Install Python dependencies
pip install -r requirements.txt

# 2. (Optional) Re-train local JSON ML weights
python training/train_models.py

# 3. Configure optional external LLM provider in server environment (for General Intelligence synthesis)
#    Supported: LEGIT_AI_PROVIDER=gemini|openai|anthropic|ollama
#    GEMINI_API_KEY=... | OPENAI_API_KEY=... | ANTHROPIC_API_KEY=... | OLLAMA_BASE_URL=http://127.0.0.1:11434

# 4. Start FastAPI REST + SSE Streaming API (port 8010)
uvicorn api.server:app --host 127.0.0.1 --port 8010

# 5. Start LEGIT AI Next.js Frontend (port 3000)
cd web
npm install
npm run build
npm run start

# 6. Start Classic Streamlit Enterprise App (port 8501)
streamlit run app.py --server.port 8501 --server.headless true
```

On Windows, you can also run `restart_streamlit.bat` for the Streamlit UI, and Node.js LTS is available under `C:\Users\pavan\.gemini\antigravity\scratch\nodejs` (`npm.cmd run build` / `npm.cmd run start`).

---

## FastAPI REST Service & LEGIT AI Web Platform

- **Public LEGIT AI Gateway:** `http://localhost:3000` (`web/src/app/page.tsx`) — Next.js 15 App Router Clean White & Warm Alabaster UI + live SSE prompt console.
- **LEGIT AI Conversational Workspace:** `http://localhost:3000/workspace` (`web/src/app/workspace/page.tsx`) — Focused 6-item navigation (`Home`, `Investigate Property`, `Intelligence Reports`, `Document Library`, `LEGIT AI`, `Security & Account`), Leaflet `PropertyGeoMap` interactive GIS screening map, 100-point suitability ledger, 1-click synthetic test runners (`GREEN MEADOWS` / `LAKEVIEW ENCLAVE`), and strict **10-Section `DossierViewer`**.
- **Auth Gateway:** `http://localhost:3000/auth` — Argon2id sign in, registration, and verified password recovery.
- **Classic Streamlit Suite:** `http://localhost:8501` — Clean White compatibility workspace backed by the exact same 10-section report and geospatial/suitability engines.

Start the shared API adapter ([`api/server.py`](api/server.py)) with Uvicorn:

```bash
uvicorn api.server:app --host 127.0.0.1 --port 8010
```

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/health` | Service health check (`{"status": "ok", "service": "property-mate", "central_ai": "LEGIT AI"}`) |
| `GET` | `/api/v1/models/registry` | Honest versioned model registry (`ACTIVE_LOCAL` + external DL status) |
| `GET/POST` | `/api/v1/geospatial/integrations` & `/evaluate` | Government portal registry & coordinate/screening evaluation |
| `GET` | `/api/v1/legit/capabilities` | Answer modes, language engine & configured LLM provider status |
| `POST` | `/api/v1/legit/public-ask` / `/stream` | Rate-limited public LEGIT AI query & SSE streaming |
| `POST` | `/api/v1/auth/login` / `/register` / `/recover` | Argon2id authentication, Bearer + CSRF tokens, lockout |
| `GET/POST/PATCH/DELETE` | `/api/v1/conversations` | Tenant-isolated conversation search, rename, consent & deletion |
| `POST/PUT` | `/api/v1/conversations/{id}/stream` | SSE token streaming, citations, edit-and-regenerate & geo/suitability payloads |
| `GET/POST/DELETE` | `/api/v1/investigations` & `/cases/{name}` | Malware-scanned uploads, Green Meadows / Lakeview Enclave cases & 10-Section Report |
| `POST/GET` | `/api/v1/jobs/investigate` & `/jobs` | SQLite-backed durable asynchronous document investigation jobs |
| `GET` | `/api/v1/investigations/{id}/export/{fmt}` | Export `pdf`, `xlsx` (9 sheets), `html`, `json`, or `csv` |
| `POST` | `/api/v1/analyze` & `/api/v1/report/pdf` | Stateless multipart extraction & binary `application/pdf` report |

*(See [`API_DOCUMENTATION.md`](API_DOCUMENTATION.md) for payload fields and conventions.)*

---

## Testing

Run the full unit, ML pipeline, privacy, geospatial, suitability, reporting, and headless Streamlit `AppTest` suite from the repository root:

```powershell
# Windows PowerShell
$env:PYTHONPATH = "."
python -m pytest tests -v -p no:cacheprovider --rootdir=.
```

See the pytest summary across all 13 test modules (`64` test cases including synthetic `GREEN MEADOWS` vs `LAKEVIEW ENCLAVE` quality gates, coordinate validation edge cases, model registry honesty checks, 10-section dossier & 9-sheet `.xlsx` exports).

---

## Deployment

Build and run with Docker (includes Python 3.13 + Tesseract OCR packs for `eng`, `kan`, `hin`, `tam`, `tel`, `mal` and exposes ports `8501` and `8000`):

```bash
docker build -t property-mate .
docker run -p 8501:8501 property-mate
```

See [`DEPLOYMENT_GUIDE.md`](DEPLOYMENT_GUIDE.md) for production reverse-proxy, TLS, and environment configuration.

---

## Version History

| Version | Highlights |
|---|---|
| **Enterprise Clean White Edition** *(Current)* | Clean white `#FFFFFF` institutional UI + dark slate typography + antique gold accents · Times New Roman throughout with protected Material Icons · Light-mode 3D canvas architectural backdrop (`0.78` login / `0.11` watermark) & light-mode Plotly 3D graphs · Tabbed Login Gateway (`Sign in`, `Create account`, `Reset password`) + verified recovery · Focused sidebar (`visibility="hidden"` compatibility routes) · Full-width 4-tab 27-Section Dossier (`PDF` / `XLSX` / `HTML` / `JSON` / `CSV`) · 12-Category Risk Engine · 7-color event highlight boxes & underlines · `60/60` pytest tests passing |
| **v3.0.1** | Universal 5-script Indic glyph-spacing repair, PDF table-cell extraction, receipt-code date guard, `52/52` tests |
| **v3.0.0** | Pure-NumPy ML training pipeline (zero SciPy DLL), boundary-aware discrepancy classifier, 26-case zero-leakage evaluation |
| **v2.x / v1.0** | Unified multi-role platform, FastAPI backend, hybrid RAG, Document Vision, 3D Digital Twin, 6 Indic languages |

---

## Important Disclaimers

- Property-Mate Enterprise is a **documentary intelligence and evidence-extraction aid** — it **does not** certify legal title, replace a Sub-Registrar Encumbrance search, or constitute legal advice.
- Never characterizes extracted errors or missing files as fraud, forgery, or illegal ownership.
- Preserves raw extracted text verbatim without silent overwrites and blocks findings lacking traceable source passages (`evidence_validator.py`).
- Always consult a qualified property advocate for binding title clearance.
