"""Pure-NumPy Machine Learning models with JSON weight serialization and calibration.

No compiled SciPy/scikit-learn `.pyd` binaries are required, ensuring deterministic,
portable execution under restricted Windows Application Control environments.
"""

from __future__ import annotations

import json
import math
import re
from collections import Counter
from pathlib import Path
from typing import Any, Dict, Iterable, List, Sequence, Tuple

import numpy as np


_WORD_RE = re.compile(r"[A-Za-z0-9\u0900-\u097F\u0B80-\u0BFF\u0C00-\u0C7F\u0C80-\u0CFF\u0D00-\u0D7F]+")


def _extract_ngrams(
    text: str,
    *,
    word_ngrams: Tuple[int, int] = (1, 2),
    char_ngrams: Tuple[int, int] = (3, 5),
    use_words: bool = True,
    use_chars: bool = True,
) -> List[str]:
    """Extract normalized word and char_wb n-gram tokens across Indic & Latin scripts."""
    norm = re.sub(r"\s+", " ", (text or "").strip().lower())
    if not norm:
        return []

    feats: List[str] = []
    if use_words:
        words = _WORD_RE.findall(norm)
        for n in range(word_ngrams[0], word_ngrams[1] + 1):
            for i in range(0, max(0, len(words) - n + 1)):
                feats.append("w:" + " ".join(words[i : i + n]))

    if use_chars:
        for tok in norm.split(" "):
            if not tok:
                continue
            padded = f" {tok} "
            tlen = len(padded)
            for n in range(char_ngrams[0], char_ngrams[1] + 1):
                if tlen < n:
                    continue
                for i in range(tlen - n + 1):
                    feats.append("c:" + padded[i : i + n])
    return feats


def _softmax(logits: np.ndarray, temperature: float = 1.0) -> np.ndarray:
    scaled = logits / max(float(temperature), 1e-4)
    shifted = scaled - np.max(scaled, axis=-1, keepdims=True)
    exp_x = np.exp(np.clip(shifted, -50.0, 50.0))
    return exp_x / np.sum(exp_x, axis=-1, keepdims=True)


def compute_ece(probs: np.ndarray, y_true: np.ndarray, n_bins: int = 10) -> float:
    """Compute Expected Calibration Error (ECE) on predicted probability matrix."""
    if len(y_true) == 0:
        return 0.0
    confs = np.max(probs, axis=1)
    preds = np.argmax(probs, axis=1)
    accs = (preds == y_true).astype(np.float64)
    ece = 0.0
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    n = float(len(y_true))
    for i in range(n_bins):
        lo, hi = bins[i], bins[i + 1]
        if i == 0:
            mask = (confs >= lo) & (confs <= hi)
        else:
            mask = (confs > lo) & (confs <= hi)
        cnt = int(np.sum(mask))
        if cnt > 0:
            ece += (cnt / n) * abs(float(np.mean(accs[mask])) - float(np.mean(confs[mask])))
    return round(float(ece), 6)


def compute_macro_f1(y_true: np.ndarray, y_pred: np.ndarray, n_classes: int) -> float:
    """Compute Macro-F1 across present classes."""
    f1s: List[float] = []
    for c in range(n_classes):
        tp = int(np.sum((y_true == c) & (y_pred == c)))
        fp = int(np.sum((y_true != c) & (y_pred == c)))
        fn = int(np.sum((y_true == c) & (y_pred != c)))
        if tp + fp + fn == 0:
            continue
        p = tp / float(tp + fp) if (tp + fp) > 0 else 0.0
        r = tp / float(tp + fn) if (tp + fn) > 0 else 0.0
        f1s.append((2.0 * p * r / (p + r)) if (p + r) > 0 else 0.0)
    return round(float(sum(f1s) / len(f1s)) if f1s else 0.0, 4)


def _optimize_temperature(logits: np.ndarray, y_true: np.ndarray) -> float:
    """Find temperature T in [0.35, 3.0] minimizing held-out Negative Log Likelihood."""
    if len(y_true) < 4:
        return 1.0
    best_t = 1.0
    best_nll = float("inf")
    idx = np.arange(len(y_true))
    for t in np.linspace(0.35, 3.0, 54):
        p = _softmax(logits, temperature=float(t))
        nll = -float(np.mean(np.log(np.clip(p[idx, y_true], 1e-12, 1.0))))
        if nll < best_nll:
            best_nll = nll
            best_t = float(t)
    return round(best_t, 4)


class NumpyTfidfLinearClassifier:
    """L2-regularized TF-IDF + Softmax Logistic Regression classifier in pure NumPy."""

    def __init__(
        self,
        *,
        word_ngrams: Tuple[int, int] = (1, 2),
        char_ngrams: Tuple[int, int] = (3, 5),
        use_words: bool = True,
        use_chars: bool = True,
        max_features: int = 8500,
    ) -> None:
        self.word_ngrams = word_ngrams
        self.char_ngrams = char_ngrams
        self.use_words = use_words
        self.use_chars = use_chars
        self.max_features = max_features

        self.classes_: List[str] = []
        self.vocab_: Dict[str, int] = {}
        self.idf_: np.ndarray = np.zeros(0, dtype=np.float64)
        self.W_: np.ndarray = np.zeros((0, 0), dtype=np.float64)
        self.b_: np.ndarray = np.zeros(0, dtype=np.float64)
        self.temperature_: float = 1.0
        self.metrics_: Dict[str, Any] = {}

    def _featurize(self, text: str) -> np.ndarray:
        vec = np.zeros(len(self.vocab_), dtype=np.float64)
        if not self.vocab_:
            return vec
        tokens = _extract_ngrams(
            text,
            word_ngrams=self.word_ngrams,
            char_ngrams=self.char_ngrams,
            use_words=self.use_words,
            use_chars=self.use_chars,
        )
        counts = Counter(tokens)
        for tok, tf in counts.items():
            idx = self.vocab_.get(tok)
            if idx is not None:
                vec[idx] = (1.0 + math.log(tf)) * float(self.idf_[idx])
        norm = float(np.linalg.norm(vec))
        if norm > 0.0:
            vec /= norm
        return vec

    def _featurize_batch(self, texts: Sequence[str]) -> np.ndarray:
        mat = np.zeros((len(texts), len(self.vocab_)), dtype=np.float64)
        for i, txt in enumerate(texts):
            mat[i] = self._featurize(txt)
        return mat

    def fit(
        self,
        texts: Sequence[str],
        labels: Sequence[str],
        *,
        val_fraction: float = 0.18,
        epochs: int = 320,
        lr: float = 0.18,
        l2: float = 1.5e-4,
        seed: int = 42,
    ) -> Dict[str, Any]:
        """Train stratified train/val split, optimize Adam softmax weights, calibrate T."""
        rng = np.random.default_rng(seed)
        self.classes_ = sorted(set(labels))
        cls_to_idx = {c: i for i, c in enumerate(self.classes_)}
        n_classes = len(self.classes_)

        # Stratified train / validation split
        by_cls: Dict[str, List[int]] = {c: [] for c in self.classes_}
        for i, lbl in enumerate(labels):
            by_cls[lbl].append(i)

        train_idx: List[int] = []
        val_idx: List[int] = []
        for c in self.classes_:
            idxs = list(by_cls[c])
            rng.shuffle(idxs)
            n_val = max(1, int(round(len(idxs) * val_fraction))) if len(idxs) >= 4 else 0
            val_idx.extend(idxs[:n_val])
            train_idx.extend(idxs[n_val:])

        train_texts = [texts[i] for i in train_idx]
        y_train = np.array([cls_to_idx[labels[i]] for i in train_idx], dtype=np.int64)
        val_texts = [texts[i] for i in val_idx]
        y_val = np.array([cls_to_idx[labels[i]] for i in val_idx], dtype=np.int64)

        # Build vocabulary & IDF on training split ONLY (strictly no val leakage)
        df_counts: Counter[str] = Counter()
        tf_totals: Counter[str] = Counter()
        for txt in train_texts:
            toks = _extract_ngrams(
                txt,
                word_ngrams=self.word_ngrams,
                char_ngrams=self.char_ngrams,
                use_words=self.use_words,
                use_chars=self.use_chars,
            )
            tf_totals.update(toks)
            df_counts.update(set(toks))

        # Rank features preferring word tokens + discriminative frequent char ngrams
        scored_feats = sorted(
            df_counts.keys(),
            key=lambda f: ((2.0 if f.startswith("w:") else 1.0) * tf_totals[f], f),
            reverse=True,
        )[: self.max_features]
        scored_feats.sort()
        self.vocab_ = {tok: idx for idx, tok in enumerate(scored_feats)}

        n_train = max(len(train_texts), 1)
        self.idf_ = np.array(
            [math.log((1.0 + n_train) / (1.0 + df_counts[tok])) + 1.0 for tok in scored_feats],
            dtype=np.float64,
        )

        X_train = self._featurize_batch(train_texts)
        X_val = self._featurize_batch(val_texts) if val_texts else X_train
        if len(val_texts) == 0:
            y_val = y_train

        n_feats = len(self.vocab_)
        self.W_ = np.zeros((n_feats, n_classes), dtype=np.float64)
        self.b_ = np.zeros(n_classes, dtype=np.float64)

        # Inverse-frequency balanced sample weights (capped for stability)
        cls_counts = np.bincount(y_train, minlength=n_classes).astype(np.float64)
        cls_weights = np.clip(len(y_train) / (n_classes * np.maximum(cls_counts, 1.0)), 0.5, 3.0)
        sample_w = cls_weights[y_train][:, None]

        y_onehot = np.zeros((len(y_train), n_classes), dtype=np.float64)
        y_onehot[np.arange(len(y_train)), y_train] = 1.0

        # Adam optimizer
        m_W = np.zeros_like(self.W_)
        v_W = np.zeros_like(self.W_)
        m_b = np.zeros_like(self.b_)
        v_b = np.zeros_like(self.b_)
        beta1, beta2, eps = 0.9, 0.999, 1e-8

        best_val_loss = float("inf")
        best_W = self.W_.copy()
        best_b = self.b_.copy()
        weight_sum = float(np.sum(sample_w))

        for step in range(1, epochs + 1):
            logits = X_train @ self.W_ + self.b_
            probs = _softmax(logits)
            diff = (probs - y_onehot) * (sample_w / weight_sum)
            grad_W = X_train.T @ diff + l2 * self.W_
            grad_b = np.sum(diff, axis=0)

            lr_t = lr * 0.5 * (1.0 + math.cos(math.pi * (step - 1) / float(epochs)))
            lr_t = max(lr_t, lr * 0.05)

            m_W = beta1 * m_W + (1.0 - beta1) * grad_W
            v_W = beta2 * v_W + (1.0 - beta2) * (grad_W * grad_W)
            m_b = beta1 * m_b + (1.0 - beta1) * grad_b
            v_b = beta2 * v_b + (1.0 - beta2) * (grad_b * grad_b)

            m_W_hat = m_W / (1.0 - beta1**step)
            v_W_hat = v_W / (1.0 - beta2**step)
            m_b_hat = m_b / (1.0 - beta1**step)
            v_b_hat = v_b / (1.0 - beta2**step)

            self.W_ -= lr_t * m_W_hat / (np.sqrt(v_W_hat) + eps)
            self.b_ -= lr_t * m_b_hat / (np.sqrt(v_b_hat) + eps)

            if step % 20 == 0 or step == epochs:
                val_logits = X_val @ self.W_ + self.b_
                val_probs = _softmax(val_logits)
                val_loss = -float(
                    np.mean(np.log(np.clip(val_probs[np.arange(len(y_val)), y_val], 1e-12, 1.0)))
                )
                if val_loss <= best_val_loss:
                    best_val_loss = val_loss
                    best_W = self.W_.copy()
                    best_b = self.b_.copy()

        self.W_ = best_W
        self.b_ = best_b

        # Calibration metrics on held-out validation split
        val_logits = X_val @ self.W_ + self.b_
        val_probs_raw = _softmax(val_logits, temperature=1.0)
        ece_before = compute_ece(val_probs_raw, y_val)
        self.temperature_ = _optimize_temperature(val_logits, y_val)
        val_probs_cal = _softmax(val_logits, temperature=self.temperature_)
        ece_after = compute_ece(val_probs_cal, y_val)

        train_preds = np.argmax(X_train @ self.W_ + self.b_, axis=1)
        val_preds = np.argmax(val_logits, axis=1)
        train_acc = round(float(np.mean(train_preds == y_train)), 4)
        val_acc = round(float(np.mean(val_preds == y_val)), 4)
        val_macro_f1 = compute_macro_f1(y_val, val_preds, n_classes)

        self.metrics_ = {
            "num_samples_total": len(texts),
            "num_train": len(train_texts),
            "num_val": len(val_texts),
            "num_classes": n_classes,
            "num_features": n_feats,
            "train_accuracy": train_acc,
            "val_accuracy": val_acc,
            "val_macro_f1": val_macro_f1,
            "val_loss": round(best_val_loss, 4),
            "ece_before_calibration": ece_before,
            "ece_after_calibration": ece_after,
            "temperature": self.temperature_,
        }
        return self.metrics_

    def predict_proba(self, text: str) -> Dict[str, float]:
        if not self.classes_ or not self.vocab_:
            return {}
        vec = self._featurize(text)
        logits = vec @ self.W_ + self.b_
        probs = _softmax(logits[None, :], temperature=self.temperature_)[0]
        return {cls: round(float(p), 6) for cls, p in zip(self.classes_, probs)}

    def predict(self, text: str) -> Tuple[str, float]:
        probs = self.predict_proba(text)
        if not probs:
            return "Unknown", 0.0
        best = max(probs.items(), key=lambda kv: kv[1])
        return best[0], round(best[1] * 100.0, 2)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "model_type": "NumpyTfidfLinearClassifier",
            "config": {
                "word_ngrams": list(self.word_ngrams),
                "char_ngrams": list(self.char_ngrams),
                "use_words": self.use_words,
                "use_chars": self.use_chars,
                "max_features": self.max_features,
            },
            "classes": self.classes_,
            "vocab": self.vocab_,
            "idf": np.round(self.idf_, 6).tolist(),
            "W": np.round(self.W_, 6).tolist(),
            "b": np.round(self.b_, 6).tolist(),
            "temperature": self.temperature_,
            "metrics": self.metrics_,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "NumpyTfidfLinearClassifier":
        cfg = data.get("config", {})
        inst = cls(
            word_ngrams=tuple(cfg.get("word_ngrams", (1, 2))),
            char_ngrams=tuple(cfg.get("char_ngrams", (3, 5))),
            use_words=bool(cfg.get("use_words", True)),
            use_chars=bool(cfg.get("use_chars", True)),
            max_features=int(cfg.get("max_features", 8500)),
        )
        inst.classes_ = list(data["classes"])
        inst.vocab_ = {str(k): int(v) for k, v in data["vocab"].items()}
        inst.idf_ = np.asarray(data["idf"], dtype=np.float64)
        inst.W_ = np.asarray(data["W"], dtype=np.float64)
        inst.b_ = np.asarray(data["b"], dtype=np.float64)
        inst.temperature_ = float(data.get("temperature", 1.0))
        inst.metrics_ = dict(data.get("metrics", {}))
        return inst

    def save(self, path: str | Path) -> None:
        out = Path(path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(self.to_dict(), ensure_ascii=False), encoding="utf-8")

    @classmethod
    def load(cls, path: str | Path) -> "NumpyTfidfLinearClassifier":
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls.from_dict(payload)


class NumpyFeatureSoftmaxClassifier:
    """Calibrated multinomial softmax model over dense numerical comparison features."""

    FEATURE_NAMES: Tuple[str, ...] = (
        "fuzzy_ratio",
        "token_sort_ratio",
        "exact_norm_match",
        "same_root_diff_sub",
        "is_boundary_context",
        "unit_equiv_match",
        "min_ocr_conf",
        "missing_evidence_flag",
        "unreadable_flag",
        "critical_severity_flag",
        "cross_doc_flag",
        "date_conflict_flag",
    )

    def __init__(self) -> None:
        self.classes_: List[str] = []
        self.mean_: np.ndarray = np.zeros(len(self.FEATURE_NAMES), dtype=np.float64)
        self.std_: np.ndarray = np.ones(len(self.FEATURE_NAMES), dtype=np.float64)
        self.W_: np.ndarray = np.zeros((len(self.FEATURE_NAMES), 0), dtype=np.float64)
        self.b_: np.ndarray = np.zeros(0, dtype=np.float64)
        self.temperature_: float = 1.0
        self.metrics_: Dict[str, Any] = {}

    def fit(
        self,
        X: np.ndarray,
        labels: Sequence[str],
        *,
        val_fraction: float = 0.2,
        epochs: int = 450,
        lr: float = 0.14,
        l2: float = 1e-3,
        seed: int = 42,
    ) -> Dict[str, Any]:
        rng = np.random.default_rng(seed)
        self.classes_ = sorted(set(labels))
        cls_to_idx = {c: i for i, c in enumerate(self.classes_)}
        n_classes = len(self.classes_)

        by_cls: Dict[str, List[int]] = {c: [] for c in self.classes_}
        for i, lbl in enumerate(labels):
            by_cls[lbl].append(i)
        train_idx, val_idx = [], []
        for c in self.classes_:
            idxs = list(by_cls[c])
            rng.shuffle(idxs)
            n_val = max(1, int(round(len(idxs) * val_fraction)))
            val_idx.extend(idxs[:n_val])
            train_idx.extend(idxs[n_val:])

        X_tr_raw = np.asarray(X[train_idx], dtype=np.float64)
        y_tr = np.array([cls_to_idx[labels[i]] for i in train_idx], dtype=np.int64)
        X_val_raw = np.asarray(X[val_idx], dtype=np.float64)
        y_val = np.array([cls_to_idx[labels[i]] for i in val_idx], dtype=np.int64)

        self.mean_ = np.mean(X_tr_raw, axis=0)
        self.std_ = np.where(np.std(X_tr_raw, axis=0) > 1e-6, np.std(X_tr_raw, axis=0), 1.0)
        X_tr = (X_tr_raw - self.mean_) / self.std_
        X_val = (X_val_raw - self.mean_) / self.std_

        self.W_ = np.zeros((X_tr.shape[1], n_classes), dtype=np.float64)
        self.b_ = np.zeros(n_classes, dtype=np.float64)

        y_onehot = np.zeros((len(y_tr), n_classes), dtype=np.float64)
        y_onehot[np.arange(len(y_tr)), y_tr] = 1.0

        m_W = np.zeros_like(self.W_)
        v_W = np.zeros_like(self.W_)
        m_b = np.zeros_like(self.b_)
        v_b = np.zeros_like(self.b_)
        beta1, beta2, eps = 0.9, 0.999, 1e-8

        best_val_loss = float("inf")
        best_W, best_b = self.W_.copy(), self.b_.copy()

        for step in range(1, epochs + 1):
            probs = _softmax(X_tr @ self.W_ + self.b_)
            diff = (probs - y_onehot) / float(len(y_tr))
            gW = X_tr.T @ diff + l2 * self.W_
            gb = np.sum(diff, axis=0)

            m_W = beta1 * m_W + (1.0 - beta1) * gW
            v_W = beta2 * v_W + (1.0 - beta2) * (gW * gW)
            m_b = beta1 * m_b + (1.0 - beta1) * gb
            v_b = beta2 * v_b + (1.0 - beta2) * (gb * gb)

            self.W_ -= lr * (m_W / (1.0 - beta1**step)) / (np.sqrt(v_W / (1.0 - beta2**step)) + eps)
            self.b_ -= lr * (m_b / (1.0 - beta1**step)) / (np.sqrt(v_b / (1.0 - beta2**step)) + eps)

            if step % 20 == 0 or step == epochs:
                vp = _softmax(X_val @ self.W_ + self.b_)
                vloss = -float(np.mean(np.log(np.clip(vp[np.arange(len(y_val)), y_val], 1e-12, 1.0))))
                if vloss <= best_val_loss:
                    best_val_loss = vloss
                    best_W, best_b = self.W_.copy(), self.b_.copy()

        self.W_, self.b_ = best_W, best_b
        val_logits = X_val @ self.W_ + self.b_
        val_raw = _softmax(val_logits, temperature=1.0)
        ece_before = compute_ece(val_raw, y_val)
        self.temperature_ = _optimize_temperature(val_logits, y_val)
        val_cal = _softmax(val_logits, temperature=self.temperature_)
        ece_after = compute_ece(val_cal, y_val)

        val_onehot = np.zeros((len(y_val), n_classes), dtype=np.float64)
        val_onehot[np.arange(len(y_val)), y_val] = 1.0
        brier = round(float(np.mean(np.sum((val_cal - val_onehot) ** 2, axis=1))), 6)

        tr_preds = np.argmax(X_tr @ self.W_ + self.b_, axis=1)
        val_preds = np.argmax(val_logits, axis=1)

        self.metrics_ = {
            "num_samples_total": int(len(labels)),
            "num_train": int(len(y_tr)),
            "num_val": int(len(y_val)),
            "num_classes": n_classes,
            "train_accuracy": round(float(np.mean(tr_preds == y_tr)), 4),
            "val_accuracy": round(float(np.mean(val_preds == y_val)), 4),
            "val_macro_f1": compute_macro_f1(y_val, val_preds, n_classes),
            "brier_score": brier,
            "ece_before_calibration": ece_before,
            "ece_after_calibration": ece_after,
            "temperature": self.temperature_,
        }
        return self.metrics_

    def predict_proba(self, feature_vec: Sequence[float]) -> Dict[str, float]:
        if not self.classes_:
            return {}
        x = (np.asarray(feature_vec, dtype=np.float64) - self.mean_) / self.std_
        logits = x @ self.W_ + self.b_
        probs = _softmax(logits[None, :], temperature=self.temperature_)[0]
        return {cls: round(float(p), 6) for cls, p in zip(self.classes_, probs)}

    def to_dict(self) -> Dict[str, Any]:
        return {
            "model_type": "NumpyFeatureSoftmaxClassifier",
            "feature_names": list(self.FEATURE_NAMES),
            "classes": self.classes_,
            "mean": np.round(self.mean_, 6).tolist(),
            "std": np.round(self.std_, 6).tolist(),
            "W": np.round(self.W_, 6).tolist(),
            "b": np.round(self.b_, 6).tolist(),
            "temperature": self.temperature_,
            "metrics": self.metrics_,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "NumpyFeatureSoftmaxClassifier":
        inst = cls()
        inst.classes_ = list(data["classes"])
        inst.mean_ = np.asarray(data["mean"], dtype=np.float64)
        inst.std_ = np.asarray(data["std"], dtype=np.float64)
        inst.W_ = np.asarray(data["W"], dtype=np.float64)
        inst.b_ = np.asarray(data["b"], dtype=np.float64)
        inst.temperature_ = float(data.get("temperature", 1.0))
        inst.metrics_ = dict(data.get("metrics", {}))
        return inst

    def save(self, path: str | Path) -> None:
        out = Path(path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(self.to_dict(), ensure_ascii=False), encoding="utf-8")

    @classmethod
    def load(cls, path: str | Path) -> "NumpyFeatureSoftmaxClassifier":
        return cls.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))
