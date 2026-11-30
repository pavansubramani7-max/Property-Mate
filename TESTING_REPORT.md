# Property-Mate — Testing Report

## 1. Automated Test Suite (`pytest`)
Command executed:
```powershell
$env:PYTHONPATH="C:\Users\pavan\.gemini\antigravity\scratch\Property-Mate"
python -m pytest tests\ -v --tb=short -p no:cacheprovider --rootdir=C:\Users\pavan\.gemini\antigravity\scratch\Property-Mate
```
Observed result: **52 passed, 1 warning** (1 `StarletteDeprecationWarning` from `fastapi.testclient`) across 11 test modules:
- `tests/test_advanced_architecture.py` (3 tests): Document Vision (stamps, seals, quality, tables, duplicates), Integrity Screening & Citation Validation, Cross-Document Linking, Human Review, RAG & Evaluation.
- `tests/test_app.py` (2 tests): Login, sample workflow, unified navigation, Lawyer & Admin RBAC pages.
- `tests/test_master_intelligence.py` (2 tests): DOCX & TIFF ingestion, Section 58 Mortgage engine, 12 Domain Engines, Risk Index.
- `tests/test_ner.py` (7 tests): Multilingual NER, broken-PDF Indic spacing repair across 5 Indic scripts, table-cell newlines, receipt-code date guard, and classification across all 6 languages (English, Kannada, Hindi, Tamil, Telugu, Malayalam).
- `tests/test_ocr.py` (2 tests): Multilingual language detection, PDF extraction & annotation preserving original text.
- `tests/test_privacy.py` (2 tests): SQLite schema constraints (`auth` + `settings` only), temp cleanup & session expiry.
- `tests/test_reports.py` (1 test): Sample Sale Deed pipeline + multilingual PDF report generation.
- `tests/test_survey.py` (1 test): Multilingual survey number extraction + bounding boxes.
- `tests/test_training_pipeline.py` (19 tests): Deed/language/discrepancy corpus builders, zero-leakage audits against `INDEPENDENT_EVAL_DATASET`, `NumpyTfidfLinearClassifier` & `NumpyFeatureSoftmaxClassifier` fit/predict/JSON round-trip, side-effect-free imports.
- `tests/test_unified_platform.py` (8 tests): 6-role RBAC, 6-language detection/translation/numerals, extended Sale Deed fields, Knowledge Graph, Chronology, Assistant, Workspace isolation, FastAPI endpoints, Kannada→Hindi zero-mixed-script translation, Affidavit executive summary & Kannada PDF.
- `tests/test_validation.py` (5 tests): Name spelling mismatch preservation, document category mismatch, multi-document relevance, legal section citation safety, Khata critical rules.

## 2. Independent 6-Language Benchmark Metrics (Measured)
Measured across `evaluation/benchmark_dataset.py` (**26 independent held-out cases** spanning EN, KN, HI, TA, TE, ML across 14 document types and 2 scan quality levels):
- **Classification Macro-F1:** `1.0` (100%)
- **Language Accuracy:** `1.0` (100%)
- **Field Exact Match:** `1.0` (100%)
- **Entity F1:** `1.0` (100%)
- **Discrepancy FPR:** `0.0` (0.0% — 0/24 clean negatives)
- **Discrepancy TPR:** `1.0` (100% — 2/2 positive discrepancy cases)
- **Citation Correctness:** `1.0` (100%)
- **Unsupported Claims:** `0`
- **Zero Leakage Verified:** `true`
- **Avg CER / Avg WER:** `0.0009` / `0.0061`

## 3. Trained Pure-NumPy ML Models (`models/training_manifest.json`)
- **Deed Classifier (`deed-cls-v3.0.0`):** 594 samples, 28 classes, 8500 features — `train_accuracy: 1.0`, `val_accuracy: 0.9735`, `val_macro_f1: 0.9688`, 5-fold CV `0.9798` acc / `0.9795` macro-F1, ECE calibrated `0.201741 → 0.032148`.
- **Language Detector (`lang-detect-v3.0.0`):** 186 samples, 6 classes, 4500 features — `train_accuracy: 1.0`, `val_accuracy: 1.0`, `val_macro_f1: 1.0`, ECE calibrated `0.00323 → 1e-06`.
- **Discrepancy Classifier (`discrepancy-v3.0.0`):** 360 samples, 6 classes, 12 features — `train_accuracy: 0.9757`, `val_accuracy: 0.9861`, `val_macro_f1: 0.9872`, Brier `0.016525`, ECE calibrated `0.042091 → 0.009451`.

## 4. Known Environment Limitations
- `tesseract.exe` is not installed on the local Windows host, so CER/WER benchmarks measure text extraction and simulated scan-noise degradation rather than live raster OCR. Raster OCR requires installing Tesseract language packs (`eng`, `kan`, `hin`, `tam`, `tel`, `mal`) or running inside the Docker profile (`Dockerfile`).
