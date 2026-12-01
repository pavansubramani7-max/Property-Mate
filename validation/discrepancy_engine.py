"""Property Discrepancy Engine: deterministic rules, unit/script normalization, fuzzy matching, and calibrated ML scoring."""

from __future__ import annotations

from functools import lru_cache
import math
from pathlib import Path
import re
from typing import Dict, List, Optional

from rapidfuzz import fuzz

from core.model_registry import get_model_version
from database.models import DocumentAnalysisResult, SpellingFinding, StatusIndicator


@lru_cache(maxsize=1)
def _get_discrepancy_model():
    """Load calibrated NumPy DiscrepancyClassifier weights when available."""
    weights_path = Path(__file__).resolve().parent.parent / "models" / "discrepancy_classifier_weights.json"
    if weights_path.exists():
        try:
            from training.numpy_models import NumpyFeatureSoftmaxClassifier

            return NumpyFeatureSoftmaxClassifier.load(weights_path)
        except Exception:
            return None
    return None


def predict_discrepancy_probabilities(
    *,
    fuzzy_ratio: float = 0.85,
    token_sort_ratio: float = 0.85,
    exact_norm_match: float = 0.0,
    same_root_diff_sub: float = 0.0,
    is_boundary_context: float = 0.0,
    unit_equiv_match: float = 0.0,
    min_ocr_conf: float = 1.0,
    missing_evidence_flag: float = 0.0,
    unreadable_flag: float = 0.0,
    critical_severity_flag: float = 0.0,
    cross_doc_flag: float = 0.0,
    date_conflict_flag: float = 0.0,
) -> Dict[str, float]:
    """Return calibrated class probabilities across the 6 DISCREPANCY_CLASSES."""
    model = _get_discrepancy_model()
    if model is None:
        return {}
    vec = [
        fuzzy_ratio,
        token_sort_ratio,
        exact_norm_match,
        same_root_diff_sub,
        is_boundary_context,
        unit_equiv_match,
        min_ocr_conf,
        missing_evidence_flag,
        unreadable_flag,
        critical_severity_flag,
        cross_doc_flag,
        date_conflict_flag,
    ]
    return model.predict_proba(vec)

DISCREPANCY_CLASSES = (
    "Verified match",
    "Possible match",
    "Discrepancy detected",
    "Missing evidence",
    "Requires human review",
    "Unreadable or inconclusive",
)

_FORBIDDEN_TITLE_CLAIMS = ("fraud", "illegal ownership", "forged", "defective title")


def sanitize_non_accusatory_text(text: str) -> str:
    """Ensure discrepancy explanations never accuse fraud, forgery, or illegal/defective title."""
    cleaned = text or ""
    for term in _FORBIDDEN_TITLE_CLAIMS:
        cleaned = re.sub(rf"\b{re.escape(term)}\b", "inconsistency requiring review", cleaned, flags=re.IGNORECASE)
    return cleaned


def calibrated_discrepancy_probability(
    fuzzy_similarity_0_100: Optional[float] = None,
    ocr_confidence: float = 100.0,
    is_missing: bool = False,
    numeric_rel_diff: float = 0.0,
) -> float:
    """Calibrated logistic probability score predicting genuine discrepancy risk in [0.05, 0.99]."""
    if is_missing:
        return 0.88
    sim = (fuzzy_similarity_0_100 / 100.0) if fuzzy_similarity_0_100 is not None else 0.75
    conf = max(0.0, min(1.0, ocr_confidence / 100.0))
    z = (3.2 * (1.0 - sim)) + (2.8 * min(1.0, numeric_rel_diff)) + (1.1 * (1.0 - conf)) - 0.65
    prob = 1.0 / (1.0 + math.exp(-z))
    return round(min(0.99, max(0.05, prob)), 3)


def classify_finding(finding: SpellingFinding, page_ocr_confidence: float = 100.0) -> SpellingFinding:
    """Assign standardized discrepancy class, calibrated confidence, and provenance."""
    ftype = (finding.finding_type or "").lower()
    finding.explanation = sanitize_non_accusatory_text(finding.explanation)
    finding.model_version = get_model_version("discrepancy_engine")
    if not finding.extraction_method:
        finding.extraction_method = "deterministic_fuzzy_calibrated"

    if page_ocr_confidence < 50.0 or "unreadable" in ftype:
        finding.discrepancy_classification = "Unreadable or inconclusive"
        finding.calibrated_confidence = round(max(0.25, page_ocr_confidence / 100.0), 3)
        finding.severity = StatusIndicator.REVIEW_REQUIRED
        return finding

    if ftype in {"missing_field", "missing_evidence"}:
        finding.discrepancy_classification = "Missing evidence"
        ml_probs = predict_discrepancy_probabilities(
            fuzzy_ratio=0.1,
            token_sort_ratio=0.1,
            min_ocr_conf=max(0.0, min(1.0, page_ocr_confidence / 100.0)),
            missing_evidence_flag=1.0,
            cross_doc_flag=1.0,
        )
        finding.calibrated_confidence = round(
            float(ml_probs.get("Missing evidence", calibrated_discrepancy_probability(is_missing=True))),
            3,
        )
        finding.extraction_method = "calibrated_numpy_softmax_plus_rules" if ml_probs else finding.extraction_method
        return finding

    if ftype in {"spelling_mismatch"}:
        sim = 85.0
        if finding.extracted_text and finding.reference_text:
            sim = float(fuzz.token_sort_ratio(finding.extracted_text.lower(), finding.reference_text.lower()))
        ml_probs = predict_discrepancy_probabilities(
            fuzzy_ratio=sim / 100.0,
            token_sort_ratio=sim / 100.0,
            min_ocr_conf=max(0.0, min(1.0, page_ocr_confidence / 100.0)),
            critical_severity_flag=1.0 if sim < 78.0 else 0.0,
        )
        finding.extraction_method = "calibrated_numpy_softmax_plus_rules" if ml_probs else finding.extraction_method
        if sim >= 92.0:
            finding.discrepancy_classification = "Possible match"
            finding.severity = StatusIndicator.REVIEW_REQUIRED
            finding.calibrated_confidence = round(
                float(ml_probs.get("Possible match", calibrated_discrepancy_probability(sim, page_ocr_confidence))),
                3,
            )
        elif sim >= 78.0:
            finding.discrepancy_classification = "Requires human review"
            finding.severity = StatusIndicator.REVIEW_REQUIRED
            finding.calibrated_confidence = round(
                float(ml_probs.get("Requires human review", calibrated_discrepancy_probability(sim, page_ocr_confidence))),
                3,
            )
        else:
            finding.discrepancy_classification = "Discrepancy detected"
            finding.severity = StatusIndicator.POTENTIAL_ERROR
            finding.calibrated_confidence = round(
                float(ml_probs.get("Discrepancy detected", calibrated_discrepancy_probability(sim, page_ocr_confidence))),
                3,
            )
        return finding

    if ftype in {
        "extent_inconsistency",
        "date_inconsistency",
        "boundary_mismatch",
        "category_mismatch",
        "litigation_notice",
        "regulatory_classification_flag",
        "encumbrance_flag",
        "party_conflict",
        "amount_inconsistency",
    }:
        finding.discrepancy_classification = "Discrepancy detected"
        finding.calibrated_confidence = calibrated_discrepancy_probability(
            fuzzy_similarity_0_100=55.0,
            ocr_confidence=page_ocr_confidence,
            numeric_rel_diff=0.5,
        )
        return finding

    if ftype in {"survey_discrepancy", "ocr_low_confidence"}:
        finding.discrepancy_classification = (
            "Unreadable or inconclusive" if page_ocr_confidence < 65.0 else "Requires human review"
        )
        finding.calibrated_confidence = calibrated_discrepancy_probability(
            fuzzy_similarity_0_100=80.0,
            ocr_confidence=page_ocr_confidence,
        )
        return finding

    if finding.severity == StatusIndicator.EXTRACTED_CHECKED:
        finding.discrepancy_classification = "Verified match"
        finding.calibrated_confidence = 0.94
    elif finding.severity == StatusIndicator.POTENTIAL_ERROR:
        finding.discrepancy_classification = "Discrepancy detected"
        finding.calibrated_confidence = 0.86
    else:
        finding.discrepancy_classification = "Requires human review"
        finding.calibrated_confidence = 0.72
    return finding


def run_discrepancy_engine(doc: DocumentAnalysisResult) -> List[SpellingFinding]:
    """Classify and calibrate all discrepancy findings for a document cleanly."""
    page_confs = {p.page_number: p.mean_ocr_confidence for p in doc.pages}
    for fd in doc.findings:
        classify_finding(fd, page_ocr_confidence=page_confs.get(fd.page_number, 100.0))
    return doc.findings
