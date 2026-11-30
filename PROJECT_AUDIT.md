# Property-Mate — Project Audit (Phase 0)

**Audit Date:** 2026-11-29  
**Repository Path:** `C:\Users\pavan\.gemini\antigravity\scratch\Property-Mate`  
**Runtime:** Python `3.13.18` · Streamlit `1.67.0` · SQLite · Pytest `9.2.0`

---

## 1. Existing Technology & Dependencies
- **UI Framework:** Streamlit (`1.67.0`) using `st.navigation` and `app_pages/` (5 pages: `home.py`, `document_analysis.py`, `analysis_report.py`, `settings.py`, `admin_panel.py`).
- **PDF & Image Processing:** `pymupdf` (`2.2`), `pypdf` (`7.1.0`), `opencv-python-headless`, `pillow`.
- **OCR:** `pytesseract` wrapper (`ocr/ocr_engine.py`). *Environment note:* `tesseract.exe` binary is not currently installed on the host PATH, so scanned image/PDF OCR gracefully degrades with a diagnostic warning and manual text fallback, while digital PDFs extract text and word bounding boxes natively via PyMuPDF.
- **NLP & Fuzzy Matching:** Regex + rule-based multilingual extractors (`nlp/`), `rapidfuzz`, `scikit-learn` (installed, not yet trained on labelled property corpora).
- **Database & Security:** `sqlite3` (`database/db.py`, `database/user_repository.py`) with `argon2-cffi` password hashing (`PBKDF2-SHA256` fallback), strict session-only temporary file storage (`core/privacy_manager.py`).
- **Reporting:** `reportlab` (`reporting/pdf_builder.py`) generating in-memory PDFs.

## 2. Existing Implemented Features (Preserved)
1. **Authentication & Privacy:** Login/registration forms, Argon2id hashing, no "Remember Me", explicit session timeout, logout & temporary-file cleanup (`core/authentication.py`, `core/privacy_manager.py`).
2. **Document Catalogue & Upload:** 37+ Indian property categories across 5 groups, magic-byte validation (`utils/file_utils.py`), category mismatch detection (`nlp/document_classifier.py`), multi-document relationship declaration (`Yes, related` vs `No, unrelated`).
3. **Extraction & Bounding-Box Viewer:** PyMuPDF page rendering + word coordinates (`preprocessing/pdf_processor.py`), green survey-number bounding-box highlights, red error highlights, yellow low-confidence OCR highlights (`ocr/bounding_boxes.py`).
4. **Multilingual NLP (EN / KN / HI):** Party extraction (`Seller`, `Buyer`, `Previous owner`, `Witness`), survey/subdivision extraction (`125/4`, `126/2A`, Kannada/Devanagari digits), RapidFuzz spelling-mismatch detection without overwriting originals, strict non-inventing statutory section explainer (`legal_knowledge/section_explainer.py`), Khata A/B/E explanation (`legal_knowledge/terminology.py`).
5. **Interactive Review & PDF Export:** Editable extracted fields in `document_analysis.py`, ReportLab PDF download in `analysis_report.py`.

## 3. Existing Test Baseline
- Executed `python -m pytest -v`: **16 passed** across `test_app.py`, `test_ner.py`, `test_ocr.py`, `test_privacy.py`, `test_reports.py`, `test_survey.py`, and `test_validation.py`.

## 4. Gaps, Bugs & Missing Components vs. Master Specification
1. **Missing Sale Deed Fields:** `Document date`, `Sub-registrar office`, `Village`, `Taluk`, and `District` are not yet extracted separately in `nlp/ner_extractor.py`.
2. **Missing Languages:** Tamil (`தமிழ்`) and Telugu (`తెలుగు`) script detection, digit normalization, and terminology/translation layers are absent (only English, Kannada, and Hindi exist).
3. **Single-Role & Flat Navigation:** Only `admin` and `user` roles exist; the 6 unified roles (`Customer`, `Lawyer`, `Consultant`, `Builder`, `Enterprise Administrator`, `Platform Administrator`) and the 20-section unified sidebar workspace do not exist yet.
4. **Missing Domain Capabilities:**
   - Persistent (privacy-controlled) Property Workspaces, Client Management, Portfolio Tracker, and Team Collaboration tables/repositories.
   - Property Knowledge Graph (`Property`, `Person`, `Document`, `SurveyNumber`, `ECTransaction`) with strict page-evidence links.
   - Ownership / Transaction Chronology builder.
   - Clause Intelligence classifier (`Transfer`, `Consideration`, `Possession`, `Boundaries`, `Easements`, `Mortgage`, `Indemnity`, etc.).
   - Evidence-grounded AI Property Assistant (Q&A strictly bounded to uploaded text + curated legal references).
   - Lawyer Review workflow separating AI findings from Lawyer-approved findings + report version history.
   - Security Audit Log (metadata-only, never logging sensitive document text).
   - Replaceable OCR & AI Model Registry (`AI_MODEL_REGISTRY.md` + adapter interfaces).
   - Complete 25-section Property Intelligence Report with protected-identifier bilingual/translated output.
5. **Technical Risks Identified:**
   - Local hardware has Intel i7 8th Gen / 16 GB RAM / integrated GPU (no CUDA): heavy transformer models (`IndicBERT v2`, `IndicTrans2`, `LayoutLMv3`) must use lazy loading and replaceable adapter interfaces so the platform remains fast and functional on CPU.
   - Tesseract binary absence on local Windows requires clear OCR adapter diagnostics and graceful handling of scanned documents.
