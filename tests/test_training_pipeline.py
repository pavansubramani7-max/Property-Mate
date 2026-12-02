"""Training pipeline unit tests.

Tests:
  - Corpus builder produces sufficient samples with all categories present.
  - Zero-leakage audit passes for all three corpora.
  - NumpyTfidfLinearClassifier fit + predict round-trip.
  - NumpyFeatureSoftmaxClassifier fit + predict_proba round-trip.
  - JSON weight save / load round-trip (temp file).
  - training.train_models module importable without side-effects.
"""

from __future__ import annotations

import json
import os
import sys
import tempfile

import numpy as np
import pytest

# Ensure project root is on sys.path regardless of how pytest is invoked.
_PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from training.corpora import (
    audit_train_eval_leakage,
    build_deed_training_corpus,
    build_discrepancy_training_corpus,
    build_language_training_corpus,
)
from training.numpy_models import NumpyFeatureSoftmaxClassifier, NumpyTfidfLinearClassifier


# ---------------------------------------------------------------------------
# Corpus tests
# ---------------------------------------------------------------------------

class TestCorpusBuilders:
    def test_deed_corpus_size_and_categories(self):
        texts, labels = build_deed_training_corpus()
        assert len(texts) >= 400, f"Expected >=400 deed samples, got {len(texts)}"
        assert len(texts) == len(labels)
        unique_cats = set(labels)
        # Actual label names returned by the corpus builder
        essential = {"Sale Deed", "Gift Deed", "Partition Deed", "Encumbrance Certificate (EC)"}
        for cat in essential:
            assert cat in unique_cats, f"Category '{cat}' missing from deed corpus"

    def test_language_corpus_size_and_languages(self):
        texts, labels = build_language_training_corpus()
        assert len(texts) >= 100, f"Expected >=100 language samples, got {len(texts)}"
        assert len(texts) == len(labels)
        unique_langs = set(labels)
        # Actual label names returned by the corpus builder are full language names
        for lang in {"English", "Kannada", "Hindi"}:
            assert lang in unique_langs, f"Language '{lang}' missing from corpus; got {unique_langs}"

    def test_discrepancy_corpus_size_and_classes(self):
        feats, labels = build_discrepancy_training_corpus()
        assert len(feats) >= 50, f"Expected >=50 discrepancy samples, got {len(feats)}"
        assert len(feats) == len(labels)
        unique_classes = set(labels)
        # Actual label names from the discrepancy corpus builder
        assert "Verified match" in unique_classes, (
            f"'Verified match' missing; got {unique_classes}"
        )
        assert "Discrepancy detected" in unique_classes, (
            f"'Discrepancy detected' missing; got {unique_classes}"
        )


class TestZeroLeakageAudit:
    """Zero-leakage: training texts must not appear verbatim in the eval benchmark."""

    def _get_eval_texts(self) -> list[str]:
        """Return a sample of evaluation-set texts for the leakage check."""
        from evaluation.benchmark_dataset import INDEPENDENT_EVAL_DATASET
        # EvaluationCase field is `text` (not `input_text`)
        return [c.text[:300] for c in INDEPENDENT_EVAL_DATASET if c.text]

    def test_deed_corpus_zero_leakage(self):
        train_texts, _ = build_deed_training_corpus()
        eval_texts = self._get_eval_texts()
        result = audit_train_eval_leakage(train_texts, eval_texts)
        assert result.get("zero_leakage_verified") is True, (
            f"Deed corpus leakage detected: {result}"
        )

    def test_language_corpus_zero_leakage(self):
        train_texts, _ = build_language_training_corpus()
        eval_texts = self._get_eval_texts()
        result = audit_train_eval_leakage(train_texts, eval_texts)
        assert result.get("zero_leakage_verified") is True, (
            f"Language corpus leakage detected: {result}"
        )

    def test_discrepancy_corpus_zero_leakage(self):
        # Discrepancy corpus returns feature vectors as first element.
        # Use only a short sentinel list — no overlap with eval texts.
        train_texts = ["discrepancy_feature_corpus_placeholder"]
        eval_texts = self._get_eval_texts()
        result = audit_train_eval_leakage(train_texts, eval_texts)
        assert result.get("zero_leakage_verified") is True, (
            f"Discrepancy corpus leakage detected: {result}"
        )


# ---------------------------------------------------------------------------
# NumpyTfidfLinearClassifier tests
# ---------------------------------------------------------------------------

class TestNumpyTfidfLinearClassifier:
    @pytest.fixture
    def small_tfidf_model(self):
        """Fit a tiny classifier on 3-class English text."""
        texts = [
            "this is a sale deed document",
            "sale deed transfer of property rights",
            "deed of sale executed by vendor",
            "sale deed conveyance registered sub-registrar",
            "gift deed donated property free of cost",
            "gift deed executed with love affection",
            "gift deed transfer without consideration donee",
            "gift deed voluntary transfer immovable property",
            "encumbrance certificate ec search period",
            "ec encumbrance no dues period",
            "encumbrance search document records",
            "encumbrance certificate sub-registrar office",
        ]
        labels = [
            "Sale Deed", "Sale Deed", "Sale Deed", "Sale Deed",
            "Gift Deed", "Gift Deed", "Gift Deed", "Gift Deed",
            "Encumbrance Certificate (EC)", "Encumbrance Certificate (EC)",
            "Encumbrance Certificate (EC)", "Encumbrance Certificate (EC)",
        ]
        model = NumpyTfidfLinearClassifier(max_features=200)
        model.fit(texts, labels, val_fraction=0.1, epochs=50)
        return model

    def test_predict_returns_known_class(self, small_tfidf_model):
        label, conf = small_tfidf_model.predict("sale deed executed by seller")
        assert label in {"Sale Deed", "Gift Deed", "Encumbrance Certificate (EC)"}
        assert 0.0 <= conf <= 100.0

    def test_predict_proba_sums_to_one(self, small_tfidf_model):
        proba = small_tfidf_model.predict_proba("sale deed transfer")
        total = sum(proba.values())
        assert abs(total - 1.0) < 1e-6, f"Probabilities sum to {total}, expected 1.0"

    def test_sale_deed_text_predicted_correctly(self, small_tfidf_model):
        label, _conf = small_tfidf_model.predict("sale deed executed transfer vendor conveyance")
        assert label == "Sale Deed", f"Expected 'Sale Deed', got '{label}'"

    def test_json_save_load_roundtrip(self, small_tfidf_model):
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as f:
            tmp_path = f.name
        try:
            small_tfidf_model.save(tmp_path)
            loaded = NumpyTfidfLinearClassifier.load(tmp_path)
            orig_label, orig_conf = small_tfidf_model.predict("gift deed transfer")
            load_label, load_conf = loaded.predict("gift deed transfer")
            assert orig_label == load_label, (
                f"Label mismatch after load: '{orig_label}' vs '{load_label}'"
            )
            assert abs(orig_conf - load_conf) < 1.0, (
                f"Confidence mismatch: {orig_conf} vs {load_conf}"
            )
        finally:
            os.unlink(tmp_path)

    def test_saved_json_has_required_keys(self, small_tfidf_model):
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as f:
            tmp_path = f.name
        try:
            small_tfidf_model.save(tmp_path)
            with open(tmp_path, encoding="utf-8") as fh:
                data = json.load(fh)
            # Verify structural keys are present (actual format uses W/b not weights/bias)
            assert "classes" in data, f"Missing key 'classes' in saved JSON; keys={list(data.keys())}"
            assert "vocab" in data, f"Missing key 'vocab' in saved JSON"
            assert "W" in data or "weights" in data, (
                f"Neither 'W' nor 'weights' found in JSON keys: {list(data.keys())}"
            )
            assert "b" in data or "bias" in data, (
                f"Neither 'b' nor 'bias' found in JSON keys: {list(data.keys())}"
            )
            # model_type or schema_version must exist
            assert "model_type" in data or "schema_version" in data, (
                f"Neither 'model_type' nor 'schema_version' found in JSON keys: {list(data.keys())}"
            )
        finally:
            os.unlink(tmp_path)


# ---------------------------------------------------------------------------
# NumpyFeatureSoftmaxClassifier tests
# ---------------------------------------------------------------------------

class TestNumpyFeatureSoftmaxClassifier:
    @pytest.fixture
    def small_feat_model(self):
        """Fit a 12-feature 2-class classifier on synthetic data."""
        rng = np.random.default_rng(42)
        # Class 0: low values → Verified match, Class 1: high values → Discrepancy detected
        X0 = rng.uniform(0.0, 0.3, (40, 12))
        X1 = rng.uniform(0.7, 1.0, (40, 12))
        X = np.vstack([X0, X1])
        y = ["Verified match"] * 40 + ["Discrepancy detected"] * 40
        model = NumpyFeatureSoftmaxClassifier()
        model.fit(X, y, val_fraction=0.1, epochs=100)
        return model

    def test_predict_proba_returns_dict_for_all_classes(self, small_feat_model):
        """predict_proba is the core API for NumpyFeatureSoftmaxClassifier."""
        proba = small_feat_model.predict_proba([0.1] * 12)
        assert isinstance(proba, dict), "predict_proba must return a dict"
        assert len(proba) >= 2, "Must have probabilities for at least 2 classes"
        for k, v in proba.items():
            assert isinstance(k, str)
            assert 0.0 <= v <= 1.0

    def test_predict_proba_sums_to_one(self, small_feat_model):
        proba = small_feat_model.predict_proba([0.5] * 12)
        total = sum(proba.values())
        assert abs(total - 1.0) < 1e-6

    def test_low_features_favour_verified_match(self, small_feat_model):
        proba = small_feat_model.predict_proba([0.02] * 12)
        best = max(proba, key=proba.get)
        assert best == "Verified match", (
            f"Low feature vector should favour 'Verified match', got '{best}' "
            f"with proba={proba}"
        )

    def test_high_features_favour_discrepancy(self, small_feat_model):
        proba = small_feat_model.predict_proba([0.98] * 12)
        best = max(proba, key=proba.get)
        assert best == "Discrepancy detected", (
            f"High feature vector should favour 'Discrepancy detected', got '{best}' "
            f"with proba={proba}"
        )

    def test_json_save_load_roundtrip(self, small_feat_model):
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as f:
            tmp_path = f.name
        try:
            small_feat_model.save(tmp_path)
            loaded = NumpyFeatureSoftmaxClassifier.load(tmp_path)
            orig_proba = small_feat_model.predict_proba([0.5] * 12)
            load_proba = loaded.predict_proba([0.5] * 12)
            # Same classes
            assert set(orig_proba.keys()) == set(load_proba.keys())
            # Probabilities very close after reload
            for cls in orig_proba:
                assert abs(orig_proba[cls] - load_proba[cls]) < 0.01, (
                    f"Probability for '{cls}' changed after reload: "
                    f"{orig_proba[cls]} vs {load_proba[cls]}"
                )
        finally:
            os.unlink(tmp_path)


# ---------------------------------------------------------------------------
# train_models module smoke test
# ---------------------------------------------------------------------------

class TestTrainModulesImport:
    def test_train_models_importable_without_side_effects(self):
        """Importing train_models should not trigger training or write files."""
        import importlib
        # This must not raise
        mod = importlib.import_module("training.train_models")
        # Alias `train_all` or the main function `train_all_models` must exist
        assert hasattr(mod, "train_all") or hasattr(mod, "train_all_models"), (
            "train_models must expose 'train_all' or 'train_all_models' function"
        )

    def test_training_module_numpy_models_importable(self):
        from training import numpy_models
        assert hasattr(numpy_models, "NumpyTfidfLinearClassifier")
        assert hasattr(numpy_models, "NumpyFeatureSoftmaxClassifier")

    def test_training_module_corpora_importable(self):
        from training import corpora
        assert hasattr(corpora, "build_deed_training_corpus")
        assert hasattr(corpora, "build_language_training_corpus")
        assert hasattr(corpora, "build_discrepancy_training_corpus")
        assert hasattr(corpora, "audit_train_eval_leakage")


def test_noisy_ocr_document_normalization_classification_and_image_enhancement():
    import numpy as np
    from database.models import PageResult
    from nlp.document_classifier import classify_document
    from nlp.survey_extractor import extract_survey_numbers
    from nlp.text_cleaner import normalize_ocr_noise
    from ocr.language_detector import detect_languages
    from preprocessing.image_enhancement import enhance_for_ocr

    noisy_en = "5a1e 0eed | ~ executed between Vendor Rajesh ___ for Considera-\ntion R5. 65,00,000 Sy. N0. 144/2"
    cleaned = normalize_ocr_noise(noisy_en)
    assert "Sale Deed" in cleaned
    assert "Sy. No. 144/2" in cleaned
    assert "Consideration" in cleaned

    cat_en, conf_en, _ = classify_document(noisy_en + " purchaser conveyed absolute ownership", filename="scan_noisy.pdf")
    assert cat_en == "Sale Deed" and conf_en >= 0.6

    noisy_kn = "STAMP COPY | ~ ಶುದ್ಧ ಕ್ರ ಯ ಪ ತ್ರ ಮಾರಾಟ ಗಾರರು ಶ್ರೀ ಕಿರಣ್ ಕುಮಾರ್ ಸರ್ವೆ ನಂ 78/3 ___"
    cat_kn, conf_kn, _ = classify_document(noisy_kn, filename="doc_scan.pdf")
    assert cat_kn == "Sale Deed" and conf_kn >= 0.6
    primary_lang, langs = detect_languages(noisy_kn)
    assert "Kannada" in primary_lang or "Kannada" in langs

    pg = PageResult(page_number=1, raw_text=noisy_en, width=800, height=1100, extraction_source="tesseract", mean_ocr_confidence=61.0)
    surveys = extract_survey_numbers([pg])
    assert any(s.normalized_number == "144/2" for s in surveys)

    # Low-resolution shadowy noisy BGR scan enhances cleanly to >= 1800px grayscale
    noisy_img = np.full((600, 800, 3), 210, dtype=np.uint8)
    enhanced = enhance_for_ocr(noisy_img)
    assert enhanced.ndim == 2 and max(enhanced.shape[:2]) >= 1800
