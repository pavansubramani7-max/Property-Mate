# Property-Mate — Current Architecture

## 1. High-Level Module Map

```text
Property-Mate/
├── app.py                     # Streamlit entrypoint, auth gate, session enforcement, st.navigation
├── config.yaml                # Runtime privacy, OCR, validation, auth settings
├── .streamlit/config.toml     # Brand theme (#142D4E navy, #237A57 forest green, #FFFFFF, #F3F5F7)
├── app_pages/                 # Streamlit multipage scripts (st.Page targets)
├── core/                      # Config, auth, session, privacy cleanup, document catalogue, workflow
├── database/                  # SQLite connection, Pydantic models, user/settings repository
├── preprocessing/             # PyMuPDF page renderer, OpenCV deskew/CLAHE, layout reconstruction
├── ocr/                       # Tesseract wrapper, script detector, bounding-box image annotator
├── nlp/                       # Cleaner, classifier, NER, survey, date, name, spelling modules
├── document_rules/            # Per-document mandatory fields and clause keyword rules
├── validation/                # Mandatory checks, consistency, multi-doc relevance, confidence
├── legal_knowledge/           # Curated Acts/sections, Khata/Deed explanations, glossary
├── reporting/                 # Page annotation collector and ReportLab PDF builder
├── utils/                     # File magic-byte check, logging, text normalization, UI helpers
└── tests/                     # Pytest unit, integration, privacy, report, and AppTest UI tests
```

## 2. Current Startup Procedure
```bat
cd /d C:\Users\pavan\.gemini\antigravity\scratch\Property-Mate
C:\Users\pavan\.gemini\antigravity\scratch\python_env\python.exe -m streamlit run app.py
```

## 3. Current Data Flow
1. User authenticates against SQLite (`data/property_mate.db`, `users` + `roles` + `admins` + `app_settings`).
2. `app_pages/home.py` validates file magic bytes (`PDF`, `JPG`, `JPEG`, `PNG`) and writes temporary session files into `data/tmp/<session_id>/`.
3. `core/workflow_manager.py` orchestrates `extract_document_pages()` → `clean_extracted_text()` → `detect_languages()` → `classify_document()` → `extract_entities()` → `extract_survey_numbers()` → `detect_spelling_and_field_errors()` → `build_deed_analysis()` / `build_khata_analysis()` / `extract_and_explain_legal_sections()`.
4. `app_pages/document_analysis.py` renders annotated page copies via `render_annotated_page()` alongside interactive structured tabs.
5. `reporting/pdf_builder.py` builds PDF bytes purely in memory for `st.download_button`, and `core/privacy_manager.py` cleans up temporary files on download, explicit clear, logout, or session expiry.
