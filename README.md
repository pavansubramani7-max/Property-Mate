# PROPERTY-MATE ENTERPRISE
## India's AI-Powered Property Intelligence, Forensic Document Analysis & Due Diligence Platform

> **"Analyze. Verify. Trust."** — Understand every detail of your property from evidence-linked document analysis.

[![Python](https://img.shields.io/badge/Python-3.13-blue.svg)](https://python.org)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.67%2B-FF4B4B.svg)](https://streamlit.io)
[![FastAPI](https://img.shields.io/badge/FastAPI-REST%20API-009688.svg)](https://fastapi.tiangolo.com)
[![Tests](https://img.shields.io/badge/Tests-73%20passed%20(20%20pages%20audited)-brightgreen.svg)](#testing)
[![Frontend](https://img.shields.io/badge/LEGIT%20AI-Next.js%2015%20%2B%20Leaflet%20GIS-131B2B.svg)](#fastapi-rest-service--legit-ai-web-platform)
[![Languages](https://img.shields.io/badge/Languages-6%20Indic%20Scripts-5B91A3.svg)](#language-support-zero-script-mixing)
[![ML Models](https://img.shields.io/badge/NumPy%20ML-Zero%20SciPy%20DLL-success.svg)](#ml-models--zero-leakage-audit)

---

## Table of Contents
1. [Overview](#overview)
2. [UI & Visual Architecture](#ui--visual-architecture)
3. [7-Section Master Property Intelligence Report & 15-Section Appendix](#7-section-master-property-intelligence-report--15-section-appendix)
4. [Multilingual Translation & Multi-Document Workspace](#multilingual-translation--multi-document-workspace)
5. [Geospatial, Temporal & Suitability Engines](#geospatial-temporal--suitability-engines)
6. [Synthetic Sample Testing Lab](#synthetic-sample-testing-lab)
7. [Honest Implementation Status Matrix](#honest-implementation-status-matrix)
8. [Complete Repository Structure](#complete-repository-structure)
9. [ML Models & Zero-Leakage Audit](#ml-models--zero-leakage-audit)
10. [Privacy, Security & Role-Based Access Control](#privacy-security--role-based-access-control)
11. [Installation & Quick Start](#installation--quick-start)
12. [FastAPI REST Service & LEGIT AI Web Platform](#fastapi-rest-service--legit-ai-web-platform)
13. [Testing](#testing)
14. [Deployment (Streamlit Cloud, Local Windows & Docker)](#deployment-streamlit-cloud-local-windows--docker)
15. [Version History](#version-history)
16. [Important Disclaimers](#important-disclaimers)

---

## Overview

**Property-Mate Enterprise** (central AI: **LEGIT AI**) is an evidence-driven Indian property intelligence and document due diligence platform built with a shared **FastAPI** backend, **Streamlit 1.67+** flagship investigation workspace (`app.py`, `app_pages/`), and companion **Next.js 15 Clean Institutional UI** (`web/`).

Instead of acting as a generic chatbot or certifying legal title, Property-Mate executes a traceable, cross-document verification pipeline:

```
LOGIN GATEWAY (Argon2id + Owner Invite / Approval + Brute-Force Lockout)
  → UPLOAD DOCUMENTS (PDF, DOCX, JPG, PNG, TIFF + Malware Scan; works on any uploaded bundle)
  → OCR & SCRIPT NORMALIZATION (EN / KN / HI / TA / TE / ML)
  → DOCUMENT CLASSIFICATION, VISION REGIONS & ENTITY / SURVEY EXTRACTION
  → CROSS-DOCUMENT COMPARISON, TEMPORAL REASONING & GEOSPATIAL PROXIMITY SCREENING
  → 7-SECTION MASTER INTELLIGENCE DOSSIER + SECTION 7 DECISION VERDICT + 15-SECTION APPENDIX
  → EXPORT (Page-1 Master PDF / Standalone HTML / 9-Sheet XLSX / JSON / CSV)
```

---

## UI & Visual Architecture

Property-Mate uses an **Executive Coastal Slate & Seafoam Theme** defined in `.streamlit/config.toml` and `styles/main.css`:

- **Palette & Typography:** Midnight Navy (`#131B2B`) high-contrast text, Coastal Slate (`#2F4A63`) primary headers and borders, Muted Teal (`#5B91A3`) semantic rules, Seafoam Mint (`#CFEAE0`) callouts and table headers over clean `#F3F5F7` / `#FFFFFF` canvases with crisp `sans-serif` typography and protected Material Symbols (`:material/...:`).
- **Streamlined Executive Login Gateway (`app.py`, `components/login_gateway.py`):** Centered frosted card (`max-width: 580px`) with pill-styled tabs (`Sign in`, `Request access`, `Reset password`), compact 2-column onboarding fields, and subtle animated architectural canvas without distracting consent clutter.
- **Contextual `ⓘ Learn` NLP Popovers (`utils/ui_helpers.py`):** Hover/tap `ⓘ Learn` explainers placed directly under section concepts disclosing the exact NLP/ML technique (*1. NLP Concept Used*, *2. How It Works*, *3. How This Helps You*).

---

## 7-Section Master Property Intelligence Report & 15-Section Appendix

Both the live **Complete Reports** workspace (`app_pages/analysis_report.py`) and exported **PDF / HTML** deliverables lead with **7 deduplicated, table-driven Master Intelligence Sections** (`reporting/dossier_builder.py`) culminating in **flagship Section 7 Master Synthesis**, followed by the complete **15-Section Reference Appendix**:

| Section | Title | Core Coverage |
|---|---|---|
| `01` | **Cross-Document Comparisons & Consistency** | Multi-document cross-checks on buyer, seller, survey numbers, consideration, extents, dates, and readability status (`Match`, `Verified Match`, `Discrepancy`, `Review Required`) — operates directly on uploaded documents |
| `02` | **Ownership Details, Parties & Chronology** | Seller/Buyer/Previous Owner/Witness roster, SVG historical chain-of-title graph, transfer sequence, and time gaps |
| `03` | **Property Identification, Survey & Boundaries** | Survey/sub-division numbers, consolidated property profile, extent/area, N/S/E/W boundaries, village/taluk |
| `04` | **Encumbrance, Mortgage & Financial Schedule** | Encumbrance Certificate periods, active/unreleased mortgages (Sec. 58 TPA), consideration & tax continuity |
| `05` | **Khata, Revenue Records & Legal Clauses** | A/B/E-Khata analysis, RTC/Pahani, Mutation, DC Land Conversion, BDA/RERA flags, and deed clause summary |
| `06` | **Litigation, Dispute & Authenticity Forensics** | Litigation/injunction indicators, visual stamp/seal & duplicate page forensics, SHA-256 checksums, document inventory |
| `07` | **Master Legal Intelligence, Risk Matrix & Decision Verdict** *(Flagship)* | Synthesizes **all cross-document conflicts**, `Master Legal Risk & Contradiction Matrix`, `Decision Telemetry, Financial Liability & Buyer Safeguard Protocol`, pre-token / pre-registration conditions, and Statutory Closing Costs (`Stamp Duty` + `Sec. 194-IA 1% TDS`) |

### Multi-Format Single-Source Exports
- **Page-1 Master PDF (`reporting/pdf_builder.py`, `reporting/report_generator.py`):** Starts directly on **Page 1** with the **7-Section Master Intelligence Report**, **Section 7 Master Decision Headline**, Executive Property Summary Sheet, all 7 Master Sections, **Statutory Stamp Duty & Sec. 194-IA TDS Schedule**, **Buyer Legal Requisition Notice Draft**, **Source-Linked Verbatim Evidence Register**, analytics SVGs, and the **Complete 15-Section Reference Appendix** + reflowed multilingual page translations. Even direct callers without pre-built `dossier` (including `/api/v1/report/pdf`) auto-generate the complete 7-section + 15-section bundle.
- **Standalone HTML (`reporting/intelligence_report_engine.py`):** Executive Slate/Seafoam web report featuring sticky-header scrollable tables, Section 7 highlighted master card, Statutory Closing Costs ledger, Verbatim Evidence Register, Legal Requisition draft, and all 15 reference sections.
- **Excel Workbook (`.xlsx`):** 9-sheet formatted evidence register (`Document_Inventory`, `Ownership_Chronology`, `Financial_EC_Entries`, `Government_Records`, `Error_Audit_Findings`, `Risk_Register`, `Missing_Evidence`, `Closing_Action_Plan`, `Verification_Checklist`).
- **Structured JSON (`.json`)** and **Chronology Events CSV (`.csv`)**.

---

## Multilingual Translation & Multi-Document Workspace

- **55/45 Synchronized Document Viewer & Atomic Multi-Document Switcher (`app_pages/document_analysis.py`, `utils/ui_helpers.py`):**
  - Top **Active Document (`N uploaded`)** and **Display & Translate Language** bar synchronized atomically via Streamlit `on_change` callbacks and document-signature state resets (`_pm_da_doc_sig`, `doc_viewer_doc_sel`) across metric cards, category warnings, the annotated viewer, and all 6 inspection tabs (`Ownership`, `Property Details`, `Document Analysis`, `Verification`, `Translation`, `AI Assistant`).
- **Complete 6-Language & Cross-Script Translation Engine (`nlp/translator.py`):**
  - **Foreign-Script Names Never Left Untranslated:** Translates Kannada/Indic party names and addresses into readable English (e.g., `ಶ್ರೀ ಮಂಜುನಾಥ್ ಕೆ. ಎಸ್. ಬಿನ್ ರಾಮಚಂದ್ರಪ್ಪ` → `Sri Manjunath K. S. S/o Ramachandrappa`) and across Indic scripts (preserving Brahmi vowel lengths directly between Kannada, Hindi, Tamil, Telugu, and Malayalam) even when alphanumeric IDs/survey numbers remain protected.
  - **Full Table & Sentence Translation:** `translate_table_rows()` translates non-ASCII Indic cells into English cleanly alongside full Indic-to-Indic table localization.
  - **High-Speed Streamlit Execution:** Process-wide `@lru_cache(4096)` memoization, O(1) dictionary fast-paths for exact UI labels, pooled `requests.Session` (`1.6s` timeout), a `45s` neural cooldown circuit breaker when external translation endpoints are unreachable, and session-cached per-page translations in the `Translation` tab.

---

## Geospatial, Temporal & Suitability Engines

- **Coordinate Validator & Reference Provider (`geospatial/geospatial_engine.py`):** Explicitly catches reversed lat/lon (`REVERSED_COORDINATES`), invalid bounds (`INVALID_COORDINATES`), missing coordinates (`MISSING_COORDINATES`), unverified locality-inferred centroids (`CANDIDATE LOCATION — UNVERIFIED`), and GIS offline states without claiming statutory buffer legality.
- **Temporal & Contradiction Reasoning (`validation/temporal_reasoning.py`):** Audits registration date < execution date sequences, seller continuity across deeds, unreleased mortgages, survey number conflicts, and duplicate-document claims.
- **100-Point Suitability & Risk Engines (`validation/suitability_engine.py`, `validation/risk_engine.py`):** Evaluates Title & Ownership, Legal & Regulatory, Financial & Encumbrance, Documentary Integrity, Survey & Boundaries, and Litigation & Disputes, applying critical risk rules (`PROCEED`, `PROCEED WITH CAUTION`, `DO NOT PROCEED`, `INSUFFICIENT EVIDENCE`).

---

## Synthetic Sample Testing Lab

Watermarked synthetic test bundles (`SAMPLE / NOT VALID FOR LEGAL USE`) stored in `tests/fixtures/property_cases/`:

- **Case A — GREEN MEADOWS (`case_builder.py` / `POST /api/v1/cases/green_meadows`):** 14 consistent digital records (Mother Deed, Sale Deeds, EC, RTC, MR, A-Khata, Conversion, Layout, Tax Receipts, Survey Sketch, etc.) returning clean chronology and `0` critical overrides.
- **Case B — LAKEVIEW ENCLAVE (`POST /api/v1/cases/lakeview_enclave`):** Intentionally defective bundle (seller identity conflict, B-Khata/agricultural mismatch, unreleased SBI mortgage, conflicting survey & extent, active suit notice) returning `DO NOT PROCEED`.

---

## Honest Implementation Status Matrix

| Capability | Status | Notes |
|---|---|---|
| Core Python pipeline, 7-Section Master + 15-Section Appendix, Page-1 PDF / HTML / 9-Sheet XLSX / JSON / CSV | **Implemented & Tested** | Pure Python + NumPy + PyMuPDF + ReportLab |
| Pure-NumPy classifiers (`DeedClassifier`, `LanguageDetector`, `DiscrepancyClassifier`) | **Implemented & Tested** | Versioned in `core/model_registry.py` with zero data leakage |
| All 20 Streamlit pages + 55/45 synchronized multi-doc viewer & cached 6-language translation | **Implemented & Tested** | Audited cleanly (`0` page exceptions across all 20 pages) |
| External DL adapters (`LayoutLMv3`, `Legal-BERT`, `IndicBERT`, `BGE-M3`, `YOLO`, `PaddleOCR`) | **Requires external weights & deps** | Honestly flagged `REQUIRES_EXTERNAL_WEIGHTS_AND_DEPS` (`validation_accuracy: null`) |
| Geospatial screening (`LocalReferenceGeoProvider` + Bengaluru reference lakes/drains) | **Implemented & Tested** | Reference GIS dataset for Bengaluru/Karnataka; nationwide parcels require official GIS data |
| Government portal integrations (`Bhoomi`, `Kaveri`, `e-Swathu`, `BDA`, `eCourts`) | **Requires official data access** | Public status registry only; no unauthorized scraping |
| Cloud LLM synthesis (Gemini / OpenAI / Anthropic / Ollama) | **Requires external credentials** | Off by default (`external_ai_consent=False`); local deterministic synthesis works offline |

---

## Complete Repository Structure

```
Property-Mate/
├── app.py                              # Unified Streamlit entrypoint, frosted Login Gateway & top nav
├── config.yaml                         # Runtime settings (ports, timeouts, OCR thresholds)
├── requirements.txt                    # Python 3.13 + Streamlit 1.67+ dependencies
├── packages.txt                        # Linux apt system packages for Streamlit Cloud (tesseract-ocr + 6 packs, libgl1)
├── restart_streamlit.bat               # Windows batch helper to restart Streamlit cleanly on port 8501
├── Dockerfile                          # Container image with Python 3.13 + multi-script Tesseract OCR
├── .streamlit/
│   └── config.toml                     # Coastal Slate & Seafoam light theme, typography & widget styling
├── styles/
│   └── main.css                        # Responsive layout, scrollable tables, hover/tap NLP popovers & mobile CSS
│
├── api/
│   └── server.py                       # FastAPI REST service (/health, /api/v1/analyze, /api/v1/report/pdf)
│
├── app_pages/                          # All 20 Streamlit pages (audited 0 failures)
│   ├── dashboard.py                    # Upload & Investigate launchpad (multi-file pipeline & quick samples)
│   ├── analysis_report.py              # Complete Reports: 7-Section Master Intelligence, Closing Costs, Evidence & Exports
│   ├── document_analysis.py            # Forensic Viewer: Top multi-doc switcher, 4-color highlights, 6 tabs & cached translation
│   ├── property_intelligence.py        # 3D Knowledge Hub: 3D evidence, spatial parcel, Sec. 58 & 12 engines
│   ├── ai_assistant.py                 # Hybrid RAG AI Legal Assistant
│   ├── language_centre.py              # Full-report Indic translation & legal glossary
│   ├── security_audit.py               # Integrity screening, consent & SHA-256 audit log viewer
│   ├── lawyer_review.py                # Human advocate side-by-side verification & corrections
│   ├── admin_panel.py                  # User/role/owner-permission administration (Enterprise Admin)
│   └── [home.py, chronology.py, record_comparison.py, document_manager_page.py,
│        my_properties.py, portfolio.py, analytics.py, evaluation_benchmark.py,
│        client_management.py, team_collaboration.py, settings.py]
│
├── components/                         # UI theming, 3D login backdrop, Plotly 3D graphs & charts
├── core/                               # Auth, RBAC, config, RAG privacy, workflow orchestration & model registry
├── database/                           # SQLite auth/settings/audit persistence + Pydantic dossier models
├── document_rules/                     # 9 category validation rule modules
├── evaluation/                         # 26-case held-out benchmark suite & leakage evaluator
├── geospatial/                         # Coordinate validator & reference screening engine
├── legal_knowledge/                    # 12 domain engines, Hybrid BM25+TF-IDF+KG RAG, TPA/RERA references
├── models/                             # Calibrated pure-NumPy JSON weights + SHA-256 manifest
├── nlp/                                # Multi-script NER, classifier, date/survey extractors, fast translator
├── ocr/                                # PyMuPDF + optional Tesseract OCR + 4-color semantic bbox renderer
├── preprocessing/                      # Document vision (blur, stamps/seals/sig, tables), enhancement, layout
├── reporting/                          # 7-Section & 15-Section builders, Page-1 PyMuPDF PDF, HTML, 9-sheet XLSX
├── training/                           # Corpora, pure-NumPy Softmax + TF-IDF trainer, zero-leakage check
├── utils/                              # Synchronized document viewer, NLP tooltip helpers, cached UI utilities
├── validation/                         # Discrepancy engine, evidence citation gate, 100-pt suitability & temporal reasoning
├── web/                                # Companion Next.js 15 App Router UI + Leaflet GIS map
├── tests/                              # 73 automated tests across 14 test modules + synthetic property_cases fixtures
└── data/                               # Runtime SQLite (auth/settings/audit only) & purged tmp workspace
```

---

## Language Support (Zero Script Mixing)

Property-Mate supports **6 Indian languages** with full native script and numeral normalization:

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
| **DiscrepancyClassifier** (6 classes, 12 tabular features) | `models/discrepancy_classifier_weights.json` | 360 | **100.0%** | **100.0%** | `0.35` | `0.003048` |

### Independent 26-Case Held-Out Evaluation (`evaluation/evaluator.py`)
- **Zero Data-Leakage Audit:** `deed_corpus` (990 train / 26 eval) and `language_corpus` (186 train / 26 eval) verified at `0` exact overlaps and `0` near-duplicate overlaps (Jaccard threshold `0.85`).
- **Overall Empirical Results Across All 6 Languages:**
  - **Category Accuracy:** `100.0%` (`1.0`) · **Classification Macro-F1:** `100.0%` (`1.0`)
  - **Language Accuracy:** `100.0%` (`1.0`)
  - **Field Exact Match:** `100.0%` (`1.0`) · **Entity F1:** `100.0%` (`1.0`)
  - **Discrepancy TPR:** `100.0%` (`1.0`) · **Discrepancy FPR:** `0.0%` (`0.0`)
  - **Citation Correctness:** `100.0%` (`1.0`) · **Unsupported Claims:** `0`
  - **Digital Text / Noise Degradation:** `0.0009` avg CER · `0.0061` avg WER *(local Tesseract off; Docker/Streamlit Cloud install Tesseract language packs automatically via `packages.txt`)*
- Retrain weights anytime: `python training/train_models.py`

---

## Privacy, Security & Role-Based Access Control

- **Authentication & Recovery (`core/authentication.py`):**
  - **Argon2id** password hashing (`PBKDF2-HMAC-SHA256` fallback).
  - **Owner Permission Gate:** New accounts require an Owner Invite Code or explicit administrator approval before activation.
  - **Brute-force rate limiting:** `5` failed attempts within a 300s window triggers a `60s` cooldown across both known and unknown accounts.
  - **Verified Password Recovery (`reset_password_verified`):** Validates registered full name before resetting credentials.
  - **No "Remember Me":** Idle sessions expire automatically (`session_timeout_minutes: 30` default in `config.yaml`) and purge temporary uploaded artifacts on expiry, logout, or report download.
- **Data Isolation (`database/`):** SQLite stores **only** authentication records, user settings, workspace metadata, and a **SHA-256 hash-chained audit ledger**; uploaded document bytes never persist to SQLite.
- **Cloud AI Opt-Out by Default:** External AI synthesis remains off unless explicitly consented (`external_ai_consent=False`).
- **6 RBAC Roles (`core/rbac.py`):** `customer`, `owner` (`Property Owner`), `lawyer`, `consultant`, `builder`, `enterprise_admin`.

*(Local evaluation demo accounts shown inside the Login UI's collapsible Access Guide: `demo_user`, `lawyer_demo`, `enterprise_demo`, `admin`.)*

---

## Installation & Quick Start

### Prerequisites
- **Python 3.11+** (verified on **Python 3.13.18**)
- **Tesseract OCR** *(optional for digital PDFs/DOCX; required with `eng`, `kan`, `hin`, `tam`, `tel`, `mal` language data for raster scan images)*

### Local Launch

```bash
# 1. Install Python dependencies
pip install -r requirements.txt

# 2. (Optional) Re-train local JSON ML weights
python training/train_models.py

# 3. Start Streamlit Enterprise App (port 8501)
streamlit run app.py --server.port 8501 --server.headless true
```

On Windows PowerShell inside the project folder (`C:\Users\pavan\.gemini\antigravity\scratch\Property-Mate`):

```powershell
.\restart_streamlit.bat
```

*(Note: in PowerShell 5.1, use `;` rather than `&&` if chaining commands.)*

---

## FastAPI REST Service & LEGIT AI Web Platform

Start the shared API adapter ([`api/server.py`](api/server.py)) with Uvicorn:

```bash
uvicorn api.server:app --host 127.0.0.1 --port 8010
```

Companion Next.js 15 frontend (`web/`):
- **Public LEGIT AI Gateway:** `http://localhost:3000` (`web/src/app/page.tsx`)
- **LEGIT AI Workspace:** `http://localhost:3000/workspace` (`web/src/app/workspace/page.tsx`) — Interactive Leaflet `PropertyGeoMap`, 100-point suitability ledger, and report viewer.

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/health` | Service health check (`{"status": "ok", "service": "property-mate", "central_ai": "LEGIT AI"}`) |
| `GET` | `/api/v1/models/registry` | Honest versioned model registry (`ACTIVE_VERIFIED` + external DL status) |
| `GET/POST` | `/api/v1/geospatial/integrations` & `/evaluate` | Government portal registry & coordinate/screening evaluation |
| `GET` | `/api/v1/legit/capabilities` | Answer modes, language engine & configured LLM provider status |
| `POST` | `/api/v1/legit/public-ask` / `/stream` | Rate-limited public LEGIT AI query & SSE streaming |
| `POST` | `/api/v1/auth/login` / `/register` / `/recover` | Argon2id authentication, Bearer + CSRF tokens, lockout |
| `GET/POST/PATCH/DELETE` | `/api/v1/conversations` | Tenant-isolated conversation search, rename, consent & deletion |
| `POST/PUT` | `/api/v1/conversations/{id}/stream` | SSE token streaming, citations, edit-and-regenerate & geo/suitability payloads |
| `GET/POST/DELETE` | `/api/v1/investigations` & `/cases/{name}` | Malware-scanned uploads, Green Meadows / Lakeview Enclave cases & Investigation Dossier |
| `POST/GET` | `/api/v1/jobs/investigate` & `/jobs` | SQLite-backed durable asynchronous document investigation jobs |
| `GET` | `/api/v1/investigations/{id}/export/{fmt}` | Export `pdf`, `xlsx` (9 sheets), `html`, `json`, or `csv` |
| `POST` | `/api/v1/analyze` & `/api/v1/report/pdf` | Stateless multipart extraction & binary `application/pdf` 7-Section Master Dossier |

*(See [`API_DOCUMENTATION.md`](API_DOCUMENTATION.md) for payload schemas and conventions.)*

---

## Testing

Run the full automated suite from the repository root (`73` tests across all 14 test files, plus 20-page end-to-end UI smoke audit):

```powershell
# Windows PowerShell
$env:PYTHONPATH = "."
python -m pytest tests -v -p no:cacheprovider --rootdir=.
```

Latest verified run: **`73 passed, 1 warning`** in `pytest` (`StarletteDeprecationWarning` from `fastapi/testclient.py`) and **`0` exceptions** across all 20 Streamlit pages (`AppTest`).

---

## Deployment (Streamlit Cloud, Local Windows & Docker)

### 1. Streamlit Community Cloud (Recommended One-Click Cloud Hosting)
The repository includes both `requirements.txt` and `packages.txt` (multi-language Tesseract OCR packs + `libgl1`) ready for Streamlit Cloud:
1. Open [share.streamlit.io](https://share.streamlit.io) and sign in with GitHub.
2. Click **Create app** -> **Deploy a public app from GitHub**.
3. Select repository **`pavansubramani7-max/Property-Mate`**, branch **`main`**, and main file **`app.py`**.
4. Click **Deploy**.

### 2. Local Windows Server
Run inside the repository directory:
```powershell
.\restart_streamlit.bat
```
Access the live app at `http://localhost:8501`.

### 3. Docker Container
Includes Python 3.13 + Tesseract OCR packs (`eng`, `kan`, `hin`, `tam`, `tel`, `mal`) and exposes ports `8501` and `8000`:
```bash
docker build -t property-mate:latest .
docker run -p 8501:8501 property-mate:latest
```

See [`DEPLOYMENT_GUIDE.md`](DEPLOYMENT_GUIDE.md) for production reverse-proxy, TLS, and environment configuration.

---

## Version History

| Version | Highlights |
|---|---|
| **v3.2 — Executive 7-Section Master & Cloud Edition** *(Current)* | Coastal Slate & Seafoam Mint theme (`#131B2B · #2F4A63 · #5B91A3 · #CFEAE0`) · Centered frosted Login card without privacy banner clutter · **7-Section Master Intelligence Report** with flagship **Section 7 Master Synthesis & Decision Verdict** placed front-and-center on **Page 1** of exported PDF & HTML reports + Statutory Stamp Duty / 1% TDS ledger + 15-Section Appendix · Atomic top multi-doc switcher in Document Analysis + `ⓘ Learn` concept tooltips · Fast cached 6-language translation forcing full Kannada/Indic name translation into English & cross-Indic scripts (`@lru_cache(4096)` + `1.6s` pooled session + `45s` neural circuit breaker) · Fixed `ClauseMatch` 3D graph attribute & PDF CSS warnings · `73/73` pytest tests & `20/20` Streamlit pages verified |
| **v3.0.1** | Universal 5-script Indic glyph-spacing repair, PDF table-cell extraction, receipt-code date guard |
| **v3.0.0** | Pure-NumPy ML training pipeline (zero SciPy DLL), boundary-aware discrepancy classifier, 26-case zero-leakage evaluation |
| **v2.x / v1.0** | Unified multi-role platform, FastAPI backend, hybrid RAG, Document Vision, 3D Digital Twin, 6 Indic languages |

---

## Important Disclaimers

- Property-Mate Enterprise is a **documentary intelligence and evidence-extraction aid** — it **does not** certify legal title, replace a Sub-Registrar Encumbrance search, or constitute legal advice.
- Never characterizes extracted errors or missing files as fraud, forgery, or illegal ownership.
- Preserves raw extracted text verbatim without silent overwrites and blocks findings lacking traceable source passages (`evidence_validator.py`).
- Always consult a qualified property advocate for binding title clearance.
