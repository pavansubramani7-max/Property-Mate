"""Reproducible CLI & API training pipeline for Property-Mate's local NumPy ML models.

Run directly:
    python training/train_models.py
"""

from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

import numpy as np

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from training.corpora import (
    audit_train_eval_leakage,
    build_deed_training_corpus,
    build_discrepancy_training_corpus,
    build_language_training_corpus,
)
from training.numpy_models import (
    NumpyFeatureSoftmaxClassifier,
    NumpyTfidfLinearClassifier,
    compute_macro_f1,
)


DEFAULT_MODELS_DIR = _ROOT / "models"
DEED_WEIGHTS_FILE = "deed_classifier_weights.json"
LANG_WEIGHTS_FILE = "language_detector_weights.json"
DISC_WEIGHTS_FILE = "discrepancy_classifier_weights.json"
MANIFEST_FILE = "training_manifest.json"


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _five_fold_cv_deed(texts: List[str], labels: List[str], seed: int = 42) -> Dict[str, Any]:
    """Stratified 5-fold out-of-fold CV on the training corpus for honest generalization estimate."""
    rng = np.random.default_rng(seed)
    classes = sorted(set(labels))
    cls_to_idx = {c: i for i, c in enumerate(classes)}
    folds: List[List[int]] = [[] for _ in range(5)]
    by_cls: Dict[str, List[int]] = {c: [] for c in classes}
    for i, lbl in enumerate(labels):
        by_cls[lbl].append(i)
    for c in classes:
        idxs = list(by_cls[c])
        rng.shuffle(idxs)
        for pos, idx in enumerate(idxs):
            folds[pos % 5].append(idx)

    y_all_true: List[int] = []
    y_all_pred: List[int] = []
    for k in range(5):
        val_set = set(folds[k])
        tr_x = [texts[i] for i in range(len(texts)) if i not in val_set]
        tr_y = [labels[i] for i in range(len(labels)) if i not in val_set]
        va_x = [texts[i] for i in folds[k]]
        va_y = [labels[i] for i in folds[k]]

        clf = NumpyTfidfLinearClassifier(
            word_ngrams=(1, 2), char_ngrams=(3, 5), use_words=True, use_chars=True, max_features=14000
        )
        clf.fit(tr_x, tr_y, val_fraction=0.0, epochs=420, lr=0.28, l2=5.0e-5, seed=seed + k)
        for tx, ty in zip(va_x, va_y):
            pred_lbl, _ = clf.predict(tx)
            y_all_true.append(cls_to_idx[ty])
            y_all_pred.append(cls_to_idx.get(pred_lbl, 0))

    y_t = np.array(y_all_true, dtype=np.int64)
    y_p = np.array(y_all_pred, dtype=np.int64)
    return {
        "cv_folds": 5,
        "cv_accuracy": round(float(np.mean(y_t == y_p)), 4),
        "cv_macro_f1": compute_macro_f1(y_t, y_p, len(classes)),
    }


def train_all_models(
    save_dir: str | Path = DEFAULT_MODELS_DIR,
    *,
    run_cv: bool = True,
    seed: int = 42,
) -> Dict[str, Any]:
    """Train all local Property-Mate NumPy ML models, calibrate, audit leakage, and save weights."""
    out_dir = Path(save_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. Load held-out eval texts purely for Zero-Leakage verification
    eval_texts: List[str] = []
    try:
        from evaluation.benchmark_dataset import INDEPENDENT_EVAL_DATASET

        eval_texts = [c.text for c in INDEPENDENT_EVAL_DATASET]
    except Exception:
        eval_texts = []

    # 2. DeedClassifier (28 Indian property document categories x 6 languages + noisy OCR)
    deed_texts, deed_labels = build_deed_training_corpus(seed=seed)
    deed_leakage = audit_train_eval_leakage(deed_texts, eval_texts)
    deed_clf = NumpyTfidfLinearClassifier(
        word_ngrams=(1, 2), char_ngrams=(3, 5), use_words=True, use_chars=True, max_features=14000
    )
    deed_metrics = deed_clf.fit(
        deed_texts, deed_labels, val_fraction=0.18, epochs=460, lr=0.28, l2=5.0e-5, seed=seed
    )
    if run_cv:
        deed_metrics["five_fold_cv"] = _five_fold_cv_deed(deed_texts, deed_labels, seed=seed)
    deed_path = out_dir / DEED_WEIGHTS_FILE
    deed_clf.save(deed_path)

    # 3. LanguageDetector (6 Indic & English scripts + mixed/noisy scans: char 2-4 grams)
    lang_texts, lang_labels = build_language_training_corpus(seed=seed)
    lang_leakage = audit_train_eval_leakage(lang_texts, eval_texts)
    lang_clf = NumpyTfidfLinearClassifier(
        word_ngrams=(1, 1), char_ngrams=(2, 4), use_words=False, use_chars=True, max_features=5500
    )
    lang_metrics = lang_clf.fit(
        lang_texts, lang_labels, val_fraction=0.18, epochs=360, lr=0.24, l2=8.0e-5, seed=seed
    )
    lang_path = out_dir / LANG_WEIGHTS_FILE
    lang_clf.save(lang_path)

    # 4. DiscrepancyClassifier (6 DISCREPANCY_CLASSES + noisy boundary coverage + Temperature Calibration)
    disc_X, disc_y = build_discrepancy_training_corpus(seed=seed)
    disc_clf = NumpyFeatureSoftmaxClassifier()
    disc_metrics = disc_clf.fit(
        disc_X, disc_y, val_fraction=0.20, epochs=1300, lr=0.28, l2=8.0e-5, seed=seed
    )
    disc_path = out_dir / DISC_WEIGHTS_FILE
    disc_clf.save(disc_path)

    manifest: Dict[str, Any] = {
        "schema_version": "3.0.0",
        "trained_at_utc": datetime.now(timezone.utc).isoformat(),
        "seed": seed,
        "runtime_backend": f"pure_numpy_{np.__version__}_zero_scipy",
        "zero_leakage_audit": {
            "deed_corpus": deed_leakage,
            "language_corpus": lang_leakage,
            "all_clean": bool(
                deed_leakage["zero_leakage_verified"] and lang_leakage["zero_leakage_verified"]
            ),
        },
        "models": {
            "deed_classifier": {
                "version": "3.0.0",
                "weights_file": str(deed_path.name),
                "sha256": _sha256_file(deed_path),
                "metrics": deed_metrics,
            },
            "language_detector": {
                "version": "3.0.0",
                "weights_file": str(lang_path.name),
                "sha256": _sha256_file(lang_path),
                "metrics": lang_metrics,
            },
            "discrepancy_classifier": {
                "version": "3.0.0",
                "weights_file": str(disc_path.name),
                "sha256": _sha256_file(disc_path),
                "metrics": disc_metrics,
            },
        },
    }

    manifest_path = out_dir / MANIFEST_FILE
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    return manifest


# Alias so test_training_pipeline.py can import `train_all`
train_all = train_all_models

if __name__ == "__main__":
    summary = train_all_models()
    print(json.dumps(summary, indent=2, ensure_ascii=False))
