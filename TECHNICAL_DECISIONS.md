# Property-Mate — Technical Decisions

1. **Preserve Streamlit Prototype While Decoupling Domain Services:**
   - Rather than discarding the working Streamlit `1.67.0` application, all business logic (auth/RBAC, OCR adapters, 5-language NLP, clause intelligence, knowledge graph, comparison, reporting) resides in pure Python modules so a FastAPI + React/TypeScript layer can consume the exact same services in production without rewriting intelligence logic.
2. **Backward-Compatible 6-Role RBAC:**
   - Support all 6 target roles (`customer`, `lawyer`, `consultant`, `builder`, `enterprise_admin`, `platform_admin`) while mapping legacy `"user"` → `customer` permissions and `"admin"` → `platform_admin` permissions so existing accounts (`demo_user`, `admin`) and tests remain uninterrupted.
3. **CPU-Friendly Modular AI Adapters (i7 8th Gen / 16 GB RAM):**
   - Use deterministic/statistical baselines + replaceable adapter interfaces (`OCRAdapter`, `TranslationAdapter`, `NERAdapter`) with lazy loading so the platform runs responsively on CPU without requiring CUDA. Heavy neural models (`IndicBERT v2`, `IndicTrans2`, `PaddleOCR`, `LayoutLMv3`) slot cleanly behind these adapters when provisioned.
4. **Evidence Traceability & Non-Fabrication Safeguards:**
   - Every extracted entity, knowledge-graph edge, chronology event, clause classification, and assistant answer carries `source_document` and `page_number` evidence. Missing fields remain `None`/`Unknown`. Bare statutory section numbers never guess an Act.
5. **Privacy-First Data Boundaries:**
   - Configurable retention policy (`session_only` temporary processing by default; workspace metadata and audit logs stored in SQLite without logging raw document text or PII).
6. **Streamlit `st.navigation(..., position="sidebar")`:**
   - Per Streamlit 1.67 guidelines, multi-section unified navigation (20 items) uses `st.navigation` with `position="sidebar"` and grouped `app_pages/` modules with Material Symbols icons and unique `url_path`s.
