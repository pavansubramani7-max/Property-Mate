# Property-Mate — AI Model Registry

Central registry of active inference components, trained pure-NumPy ML models (v3.0.0), and governance policies. All runtime ML weights are stored as auditable JSON artifacts in `models/` (zero `pickle`, zero `scipy` DLLs).

## 1. Active Trained & Rule-Hybrid Models

| Model ID | Component | Active Version | Algorithm / Method | Target Languages | Calibration & Artifacts | Hardware Profile |
|----------|-----------|----------------|--------------------|------------------|-------------------------|------------------|
| `language_detector` | Script & Language Detector (`ocr/language_detector.py`) | `lang-detect-v3.0.0` | Unicode script-block profiling + trained `NumpyTfidfLinearClassifier` (char 2–4 n-grams, L2 softmax) | EN, KN, HI, TA, TE, ML | `models/language_detector_weights.json` (temperature-scaled) | Local CPU (pure NumPy) |
| `document_classifier` | 28-Category Deed Classifier (`nlp/document_classifier.py`) | `deed-cls-v3.0.0` | Hybrid 0.55 trained `NumpyTfidfLinearClassifier` (word 1–2 + char 3–5 n-grams, 8500 features) + 0.45 multilingual keyword rules | EN, KN, HI, TA, TE, ML | `models/deed_classifier_weights.json` (temperature-scaled, 5-fold CV) | Local CPU (pure NumPy) |
| `ner_extractor` | Property-NER (`nlp/ner_extractor.py`) | `property-ner-v2.3` | Multilingual role-anchored regex + prose boundary extraction; preserves verbatim original spelling | EN, KN, HI, TA, TE, ML | Deterministic rules; zero silent rewriting | Local CPU |
| `discrepancy_engine` | 6-Class Discrepancy & Evidence Classifier (`validation/discrepancy_engine.py`) | `discrepancy-v3.0.0` | Deterministic rules + Fuzzy matching + trained 12-feature `NumpyFeatureSoftmaxClassifier` | EN, KN, HI, TA, TE, ML | `models/discrepancy_classifier_weights.json` (temperature-scaled) | Local CPU (pure NumPy) |
| `ocr_pipeline` | Digital PDF & Multilingual OCR (`ocr/pdf_extractor.py`, `ocr/ocr_engine.py`) | `ocr-pymupdf-tesseract-v1.1` | PyMuPDF digital text + bbox coordinates + Tesseract/OpenCV scan enhancement | EN, KN, HI, TA, TE, ML | Local CPU; graceful fallback when `tesseract.exe` absent | Local CPU |
| `document_vision` | Stamps, Seals, Signatures, Tables & Quality (`ocr/document_vision.py`) | `vision-heuristics-v1.0` | HSV ink/seal region heuristics, grayscale table grid detection, Laplacian blur/skew, dHash duplicate detection | All scripts | Non-authenticating visual region flags only | Local CPU |
| `translator` | Protected-Identifier Multilingual Translator (`translation/translator.py`) | `translator-protected-v2.0` | Identifier masking (names, survey nos, dates, amounts) + native-script translation + zero-mixed-script validation | EN ↔ KN, HI, TA, TE, ML | Optional IndicTrans2 / local LLM plug-in | Local CPU |
| `rag_assistant` | Grounded Evidence Assistant (`rag/hybrid_rag.py`) | `rag-hybrid-v1.0` | Evidence-aware chunking + hybrid lexical/vector retrieval + Knowledge Graph citations + verbatim quotes | EN, KN, HI, TA, TE, ML | Explains cited evidence only; never invents facts or title opinions | Local CPU / Optional API |
| `integrity_screener` | Cryptographic Digest & PDF Screening (`validation/integrity_screener.py`) | `integrity-sha256-pdf-v1.0` | SHA-256 digest, PDF metadata/xref inspection, `/ByteRange` signature check, tile noise screening | All formats | Screening signals only; never proof of tampering | Local CPU |
| `mortgage_sec58` | Section 58 TPA Mortgage & 9-Stage Lifecycle (`validation/mortgage_engine.py`) | `mortgage-sec58-v1.0` | Clause-level Transfer of Property Act Sec. 58(b)–(g) classifier + lifecycle rule engine | EN, KN, HI, TA, TE, ML | Distinguishes principal from active balance | Local CPU |
| `domain_engines_12` | 12 Specialised Property Legal Domain Engines (`validation/legal_domain_engines.py`) | `legal-domain-engines-v1.0` | Rule schemas across Ownership, Mortgage, EC, Sale, Gift, Partition, Lease, Easement, Litigation, Revenue, JDA, GPA | EN, KN, HI, TA, TE, ML | Non-advisory statutory cross-referencing | Local CPU |
| `risk_index_engine` | Property Evidence Risk Index (`validation/risk_index.py`) | `risk-index-v1.0` | Weighted deterministic scoring (25/25/20/15/15) + critical finding override + deduplication | All | Measures evidence completeness & consistency; NEVER a title score | Local CPU |

## 2. Privacy & Governance Rules
- **Zero Document Persistence:** No uploaded document bytes, extracted PII, or reviewer corrections are written to persistent SQLite (`auth` + `settings` tables only).
- **Zero Leakage Verification:** `training/corpora.py` enforces Jaccard (< 0.85) and exact-match zero-leakage audits against `evaluation/benchmark_dataset.py`.
- **Non-Advisory Guardrails:** Models never label findings as fraud, forgery, illegal ownership, or defective title, and never use reviewer corrections for retraining without explicit permission.
