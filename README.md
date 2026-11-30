# PROPERTY-MATE ENTERPRISE
## India's AI-Powered Property Intelligence, Forensic Document Analysis & Due Diligence Platform

> **"Analyze. Verify. Trust."** — Understand every detail of your property from evidence-linked document analysis.

[![Python](https://img.shields.io/badge/Python-3.13-blue.svg)](https://python.org)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.67%2B-FF4B4B.svg)](https://streamlit.io)
[![FastAPI](https://img.shields.io/badge/FastAPI-REST%20API-009688.svg)](https://fastapi.tiangolo.com)
[![Tests](https://img.shields.io/badge/Tests-63%20passed%20(13%20modules)-brightgreen.svg)](#testing)
[![Frontend](https://img.shields.io/badge/LEGIT%20AI-Next.js%2015%20%2B%20Three.js-0F172A.svg)](#legit-ai-web-platform)
[![Languages](https://img.shields.io/badge/Languages-6%20Indic%20Scripts-orange.svg)](#language-support)
[![ML Models](https://img.shields.io/badge/NumPy%20ML-Zero%20SciPy%20DLL-success.svg)](#ml-models--zero-leakage-audit)

---

## Table of Contents
1. [Overview](#overview)
2. [UI & Visual Architecture](#ui--visual-architecture)
3. [27-Section Property Intelligence Dossier](#27-section-property-intelligence-dossier)
4. [12-Category Risk Engine & Documentary Outcomes](#12-category-risk-engine--documentary-outcomes)
5. [Forensic Document Viewer & 3D Visual Intelligence](#forensic-document-viewer--3d-visual-intelligence)
6. [Complete Repository Structure](#complete-repository-structure)
7. [Language Support (Zero Script Mixing)](#language-support-zero-script-mixing)
8. [28 Supported Indian Property Document Types](#28-supported-indian-property-document-types)
9. [ML Models & Zero-Leakage Audit](#ml-models--zero-leakage-audit)
10. [Privacy, Security & Role-Based Access Control](#privacy-security--role-based-access-control)
11. [Installation & Quick Start](#installation--quick-start)
12. [FastAPI REST Service](#fastapi-rest-service)
13. [Testing](#testing)
14. [Deployment](#deployment)
15. [Version History](#version-history)
16. [Important Disclaimers](#important-disclaimers)

---

## Overview

**Property-Mate Enterprise** is an evidence-driven Indian property intelligence and document due diligence ecosystem built in **Python + Streamlit** with a shared **FastAPI** backend.

Instead of functioning as a generic summarizer or chatbot, Property-Mate runs a 10-stage automated investigation pipeline upon document upload:

```
LOGIN (Argon2id + Rate Lockout)
  → UPLOAD DOCUMENTS (PDF, DOCX, JPG, PNG, TIFF)
  → OCR & SCRIPT NORMALIZATION (EN / KN / HI / TA / TE / ML)
  → DOCUMENT CLASSIFICATION & ENTITY / SURVEY / CLAUSE EXTRACTION
  → CROSS-DOCUMENT VERIFICATION & CHRONOLOGY RECONSTRUCTION
  → 12-CATEGORY RISK ENGINE + 27-SECTION DOSSIER + 3D KNOWLEDGE GRAPHS
  → EXPORT (PDF / Excel .xlsx / HTML / JSON / CSV)
```

| User Role | Primary Workflow |
|---|---|
| **Customer / Buyer** | Upload deeds/extracts, inspect 27-section dossier, query AI assistant, download multilingual PDF |
| **Property Owner** | Manage property folders, track completeness gaps, verify Khata & tax continuity |
| **Lawyer / Advocate** | Side-by-side extraction vs. original inspection, human corrections, discrepancy sign-off |
| **Real Estate Consultant** | Cross-document comparison, comparable consideration metrics, client case workflows |
| **Builder / Developer** | JDA review, conversion/RERA record validation, multi-file batch ingestion |
| **Enterprise Admin** | RBAC administration, SHA-256 hash-chained audit logs, model & privacy governance |

---

## UI & Visual Architecture

Property-Mate uses a **Clean White Institutional Theme** designed for high legal readability and uncluttered due diligence workflows:

- **Palette & Typography ([`.streamlit/config.toml`](.streamlit/config.toml), [`styles/main.css`](styles/main.css), [`components/theme.py`](components/theme.py)):**
  - White `#FFFFFF` primary canvas, alabaster `#F8FAFC` surfaces/sidebar, midnight slate `#0F172A` high-contrast body text, and antique gold `#9E7316` accents.
  - Consistent **Times New Roman** serif typography across headings, reports, forms, tables, and Plotly/Canvas visualizations, with explicit protection for `Material Symbols` icon font ligatures.
- **Architectural 3D Backdrop & Subtle Watermark ([`components/login_gateway.py`](components/login_gateway.py)):**
  - Full-viewport interactive HTML5 Canvas 3D skyline, orbiting astrolabe rings, geodesic globe, and telemetry badges on the login gateway (`opacity: 0.78` on light `#FFFFFF -> #F8FAFC`), stepping down to a faint fixed `opacity: 0.11` watermark behind authenticated workspaces.
  - Fully respects `prefers-reduced-motion` and cleans up animation frames on `pagehide`.
- **Streamlined Navigation ([`app.py`](app.py)):**
  - Focused sidebar exposes the core investigation workflow (**Upload & Investigate**, **Intelligence Report**, **Document Viewer**, **3D Knowledge Hub**, **AI Assistant**) plus **Language Centre**, **Security & Audit**, and role-gated **Lawyer Review** / **Administration**.
  - Secondary and compatibility routes remain registered in `st.navigation(..., visibility="hidden")` so deep links and `st.switch_page(...)` transitions work cleanly without crowding the sidebar.

---

## 27-Section Property Intelligence Dossier

The Dossier Engine ([`database/dossier_models.py`](database/dossier_models.py), [`reporting/dossier_builder.py`](reporting/dossier_builder.py)) compiles every uploaded record into a unified **27-Section Dossier** inside full-width tabs in [`app_pages/analysis_report.py`](app_pages/analysis_report.py):

| Range | Sections Included |
|---|---|
| **SEC-01 to SEC-05** · Identity & Parties | `01` Executive Intelligence Summary · `02` Property Identity Intelligence · `03` Document Inventory and Forensic Analysis · `04` Party and Entity Intelligence · `05` Property Classification |
| **SEC-06 to SEC-11** · Title & Authority | `06` Root of Title Investigation · `07` Chain of Title Analysis · `08` Ownership Intelligence · `09` Succession and Inheritance Intelligence · `10` Authority and Transfer Validity Review · `11` Transaction Intelligence |
| **SEC-12 to SEC-17** · Finance & Disputes | `12` Financial Intelligence · `13` Encumbrance Intelligence · `14` Tax and Statutory Dues · `15` Financial Obligation Intelligence · `16` Litigation and Dispute Intelligence · `17` Government and Restriction Intelligence |
| **SEC-18 to SEC-21** · Revenue & Survey | `18` Revenue and Land-Record Intelligence · `19` Land-Use and Zoning Intelligence · `20` Building and Regulatory Approval Intelligence · `21` Survey, Boundary and Access Intelligence |
| **SEC-22 to SEC-27** · Evidence & Assessment | `22` Evidence Intelligence · `23` Inconsistency and Anomaly Intelligence · `24` Risk Intelligence Engine (12 Categories) · `25` Missing Document Intelligence · `26` External Record Verification · `27` Final Property Intelligence Assessment |

### Multi-Format Report Exports ([`reporting/report_generator.py`](reporting/report_generator.py), [`reporting/intelligence_report_engine.py`](reporting/intelligence_report_engine.py), [`reporting/pdf_builder.py`](reporting/pdf_builder.py))
- **PDF Dossier (`.pdf`):** Section-selectable black-and-gold/institutional ReportLab report with cover page, TOC, page numbering, and full 6-language numeral/script support.
- **Excel Workbook (`.xlsx`):** Multi-sheet evidence register.
- **Standalone HTML (`.html`):** Portable formatted report.
- **Structured JSON (`.json`):** Full dossier schema payload.
- **Chronology CSV (`.csv`):** Event timeline export.

---

## 12-Category Risk Engine & Documentary Outcomes

Every investigation evaluates 12 distinct due-diligence risk categories with **severity** (`CRITICAL`, `HIGH`, `MODERATE`, `LOW`, `INFORMATIONAL`) explicitly separated from **AI extraction confidence** (`0.0–1.0`):

1. Title-chain risk
2. Ownership risk
3. Succession risk
4. Encumbrance risk
5. Litigation risk
6. Financial risk
7. Land-classification risk
8. Regulatory risk
9. Boundary risk
10. Documentation risk
11. Transaction risk
12. Evidence reliability risk

### Standardized Documentary Review Outcomes
1. `DOCUMENTARY REVIEW COMPLETE — NO MATERIAL ISSUES IDENTIFIED IN THE REVIEWED MATERIAL.`
2. `DOCUMENTARY REVIEW COMPLETE — ISSUES REQUIRE VERIFICATION.`
3. `DOCUMENTARY REVIEW INCOMPLETE — CRITICAL EVIDENCE MISSING.`
4. `DOCUMENTARY REVIEW INCOMPLETE — INSUFFICIENT SOURCE MATERIAL.`

### Honest External Verification Disclosure
Offline/session mode never simulates Sub-Registrar, Bhoomi, Kaveri, or e-Swathu portal lookups; external verification ledgers explicitly record `"Uploaded-document evidence only"`, `"Requires manual verification"`, `"Not searched"`, or `"Unavailable"`.

---

## Forensic Document Viewer & 3D Visual Intelligence

### 7-Color Multi-Event Annotation Engine ([`reporting/annotation_manager.py`](reporting/annotation_manager.py), [`ocr/bounding_boxes.py`](ocr/bounding_boxes.py), [`app_pages/document_analysis.py`](app_pages/document_analysis.py))
Extracted page images are annotated in-memory (originals untouched) with color-coded bounding boxes and crisp baseline underlines filterable via **Filters & Zoom**:

| Layer Key | Category | Color |
|---|---|---|
| `survey` | Survey Numbers | Emerald (`#10B981`) |
| `parties` | Parties & Ownership | Gold (`#D4AF37`) |
| `dates_events` | Dates & Timeline Events | Violet (`#A855F7`) |
| `financial` | Financial & Mortgage | Cyan (`#06B6D4`) |
| `registration_location` | Khata / Reg. / Boundaries | Royal Blue (`#3B82F6`) |
| `error` | Discrepancy Flags | Crimson (`#EF4444`) |
| `uncertain` | Low OCR Confidence | Amber (`#F59E0B`) |

### Interactive 3D Visualizations & Analytics ([`components/graph_3d.py`](components/graph_3d.py), [`components/property_3d.py`](components/property_3d.py), [`components/charts.py`](components/charts.py), [`utils/visual_3d.py`](utils/visual_3d.py))
- **3D Property Evidence & Risk Graph** (NetworkX + Plotly 3D/2D constellation with domain filters and node evidence inspector)
- **3D Ownership & Title-Chain Network** + **3D Encumbrance & Mortgage Lifecycle**
- **3D Conceptual Property Parcel & Survey Model** (isometric/top-down/street camera presets over directional N/S/E/W boundaries and survey markers)
- **HTML5 Canvas 3D Property Digital Twin** & **3D Isometric Risk Towers**
- **10 Investigation Charts**: Risk space, 12-Category Severity Heatmap, 5-Pillar Risk Radar, Chronological Event Timeline, Evidence Traceability Coverage, Confidence & OCR Quality, and Discrepancy Mix.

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
├── reporting/                          # 27-section dossier builder, 7-color annotations, ReportLab PDF, XLSX
├── training/                           # Corpora, pure-NumPy Softmax + TF-IDF trainer, zero-leakage check
├── utils/                              # Chatbot UI, 3D HTML5 canvas twins/towers, file/text helpers
├── validation/                         # Discrepancy engine, evidence citation gate, 12D risk engine
├── tests/                              # 60 automated tests across 12 test files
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
| **DeedClassifier** (28 classes, 8,500 TF-IDF features) | `models/deed_classifier_weights.json` | 594 | **97.35%** *(5-fold CV: 97.98%)* | **96.88%** *(CV: 97.95%)* | `0.50` | `0.0321` |
| **LanguageDetector** (6 languages, 4,500 features) | `models/language_detector_weights.json` | 186 | **100.0%** | **100.0%** | `0.35` | `<0.0001` |
| **DiscrepancyClassifier** (6 classes, 12 tabular features) | `models/discrepancy_classifier_weights.json` | 360 | **98.61%** | **98.72%** | `0.45` | `0.0095` |

- **Zero Data-Leakage Audit:** `deed_corpus` (594 train / 26 eval) and `language_corpus` (186 train / 26 eval) verified at `0` exact overlaps and `0` near-duplicate overlaps (Jaccard threshold `0.85`).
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

- **Public LEGIT AI Gateway:** `http://localhost:3000` (`web/src/app/page.tsx`) — Next.js 15 App Router + Three.js (`HeroScene3D`) + Framer Motion + live SSE prompt console.
- **LEGIT AI Conversational Workspace:** `http://localhost:3000/workspace` (`web/src/app/workspace/page.tsx`) — Persistent tenant-isolated conversations, drag-and-drop PDF/DOCX/Image uploads, 4 Answer Modes, 6-language translation, inline `OwnershipGraph3D` + Recharts risk/timeline visuals, and 27-Section `DossierViewer`.
- **Auth Gateway:** `http://localhost:3000/auth` — Argon2id sign in, registration, and verified password recovery.
- **Classic Streamlit Suite:** `http://localhost:8501` — Complete Clean White Enterprise workspace preserved alongside LEGIT AI.

Start the shared API adapter ([`api/server.py`](api/server.py)) with Uvicorn:

```bash
uvicorn api.server:app --host 127.0.0.1 --port 8010
```

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/health` | Service health check (`{"status": "ok", "service": "property-mate", "central_ai": "LEGIT AI"}`) |
| `GET` | `/api/v1/legit/capabilities` | Answer modes, language engine & configured LLM provider status |
| `POST` | `/api/v1/legit/public-ask` / `/stream` | Rate-limited public LEGIT AI query & SSE streaming |
| `POST` | `/api/v1/auth/login` / `/register` / `/recover` | Argon2id authentication, Bearer + CSRF tokens, lockout |
| `GET/POST/PATCH/DELETE` | `/api/v1/conversations` | Tenant-isolated conversation search, rename, consent & deletion |
| `POST/PUT` | `/api/v1/conversations/{id}/stream` | SSE token streaming, citations, edit-and-regenerate & visual payloads |
| `GET/POST/DELETE` | `/api/v1/investigations` | Malware-scanned uploads, sample deed run & 27-Section Dossier |
| `GET` | `/api/v1/investigations/{id}/export/{fmt}` | Export `pdf`, `xlsx`, `html`, `json`, or `csv` |
| `POST` | `/api/v1/analyze` | Stateless multipart extraction returning entities, surveys & warnings |
| `POST` | `/api/v1/report/pdf` | Generates and returns a binary `application/pdf` verification report |

*(See [`API_DOCUMENTATION.md`](API_DOCUMENTATION.md) for payload fields and conventions.)*

---

## Testing

Run the full unit, ML pipeline, privacy, reporting, and headless Streamlit `AppTest` suite from the repository root:

```powershell
# Windows PowerShell
$env:PYTHONPATH = "."
python -m pytest tests -v -p no:cacheprovider --rootdir=.
```

**Latest Verified Result:** **`63 passed, 1 warning in 55.31s`** *(Starlette's upstream `httpx` deprecation warning in `TestClient`)* across **13 test modules** + clean Next.js `tsc --noEmit` and `next build`:

| Test File | Cases | Coverage |
|---|---|---|
| `tests/test_training_pipeline.py` | 19 | Corpora, zero-leakage audit, NumPy TF-IDF & Softmax round-trip |
| `tests/test_intelligence_report.py` | 8 | 27-Section Dossier, 12D Risk Engine, 7-color event boxes, audit hash chain, password recovery, login states & UI navigation |
| `tests/test_unified_platform.py` | 8 | 6-role RBAC, 6-language translation/numerals, FastAPI endpoints, Khata/Mortgage/JDA, Kannada PDF |
| `tests/test_ner.py` | 7 | Multi-script NER, broken Indic PDF glyph repair, table-cell & boundary guards |
| `tests/test_validation.py` | 5 | Discrepancy classes, field rules, spelling/category mismatch, Khata rules |
| `tests/test_legit_ai_platform.py` | 3 | Extracted-event >=99% script-purity translation, LEGIT AI 4 modes & financial solver, auth/RBAC/tenant isolation, SSE stream & malware upload rejection |
| `tests/test_advanced_architecture.py` | 3 | Document Vision (blur/stamps/tables), integrity screening, RAG & citation gate |
| `tests/test_app.py` | 2 | End-to-end headless `AppTest` login, sample workflow, tabs, chatbot & RBAC |
| `tests/test_master_intelligence.py` | 2 | DOCX/TIFF ingestion, Sec. 58 mortgage lifecycle & 12 domain engines |
| `tests/test_ocr.py` | 2 | Multilingual language detection & non-destructive page annotation |
| `tests/test_privacy.py` | 2 | SQLite schema boundary, session expiry & temporary workspace cleanup |
| `tests/test_reports.py` | 1 | Sample Sale Deed pipeline & ReportLab PDF generation |
| `tests/test_survey.py` | 1 | Multilingual survey number extraction with bounding boxes |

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
