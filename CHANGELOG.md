# Changelog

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
