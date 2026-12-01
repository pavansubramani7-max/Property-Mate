# Changelog

## v3.2.0 — Executive 7-Section Master Intelligence & Cloud Deployment Release
- **Executive Coastal Slate & Seafoam Mint UI (`.streamlit/config.toml`, `styles/main.css`, `app.py`):** Centered frosted-glass Sign-In gateway (`Sign in`, `Request access`, `Reset password`) with owner permission gating and compact 2-column forms, removing distracting login privacy banner clutter.
- **7-Section Master Intelligence Report & Section 7 Synthesis (`reporting/dossier_builder.py`, `app_pages/analysis_report.py`):** Consolidated cross-document analysis (`01` Cross-Document Comparisons, `02` Ownership & Chronology, `03` Survey & Boundaries, `04` Encumbrance & Financial Schedule, `05` Khata, Revenue & Clauses, `06` Litigation & Authenticity, and flagship `07` Master Legal Intelligence, Risk Matrix & Decision Verdict), plus contextual `ⓘ Learn` NLP popovers.
- **Page-1 Master PDF & Enriched HTML Reports (`reporting/pdf_builder.py`, `reporting/report_generator.py`, `reporting/intelligence_report_engine.py`):** Placed the 7-Section Master Intelligence Report & Section 7 Decision Headline on Page 1 of downloaded PDFs alongside Statutory Closing Costs (`Stamp Duty` + `Sec. 194-IA 1% TDS`), Draft Legal Requisition Notice, Verbatim Evidence Register, and the 15-Section Reference Appendix.
- **Atomic Multi-Document Switcher & Faster 6-Language Translation (`app_pages/document_analysis.py`, `utils/ui_helpers.py`, `nlp/translator.py`):** Synced document switching across top metrics, viewer, and all 6 tabs; ensured Kannada/Indic names always translate cleanly into English (`S/o`, `W/o`, dotted survey abbreviations) and cross-Indic scripts; added `@lru_cache(4096)`, pooled `requests.Session`, `45s` neural circuit breaker, and per-page translation caching.
- **20-Page Full Audit & 73-Test Verification (`components/graph_3d.py`, `tests/`):** Resolved `ClauseMatch.snippet` attribute error in 3D evidence graphs, eliminated Streamlit session-state and PyMuPDF CSS warnings, verified `0` errors across all 20 Streamlit pages and `73/73` passing pytest cases, and updated `README.md`.

## v2.0.0 — Unified All-in-One Workspace & 5-Language Intelligence Upgrade
- **Unified Sidebar Workspace:** Implemented all 20 integrated navigation sections (`Dashboard`, `My Properties`, `Document Manager`, `Upload Documents`, `AI Document Analysis`, `Property Intelligence`, `Record Comparison`, `Ownership / Transaction Chronology`, `AI Property Assistant`, `Language Centre`, `Complete Reports`, `Client Management`, `Lawyer Review`, `Real Estate Portfolio`, `Team Collaboration`, `Analytics`, `Subscription and Billing`, `Security and Audit`, `Settings`, `Administration`).
- **6-Role RBAC (`core/rbac.py`):** Added Customer, Lawyer, Consultant, Builder, Enterprise Administrator, and Platform Administrator capabilities with backward compatibility for legacy `user` and `admin` roles.
- **5-Language Support:** Extended language detection, digit normalization, OCR adapter registry, and protected-identifier translation to English, Kannada, Hindi, Tamil, and Telugu.
- **Expanded Sale Deed NER:** Added `Document date`, `Sub-registrar office`, `Village`, `Taluk`, `District`, and Kannada prose/typo extraction.
- **Property Knowledge Graph & Chronology (`core/knowledge_graph.py`, `validation/chronology_builder.py`):** Evidence-linked nodes/edges, timeline builder, missing-document checklist, and actionable buyer questions.
- **Clause Intelligence & Grounded AI Assistant (`nlp/clause_classifier.py`, `legal_knowledge/assistant.py`).**
- **Consolidated 25-Section PDF Report (`reporting/pdf_builder.py`)** + FastAPI REST adapter (`api/server.py`) + Docker profile (`Dockerfile`).

## v1.0.0 — Initial Property-Mate MVP
- Auth & privacy-first SQLite session architecture, 37+ document categories, PyMuPDF + OpenCV + Tesseract pipeline, green survey-number bounding-box viewer, RapidFuzz validation, and ReportLab PDF export.
