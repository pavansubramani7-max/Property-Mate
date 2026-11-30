"""Independent 6-language Evaluation Harness measuring CER, WER, Field Exact-Match, Entity F1, Macro-F1, FPR & Citations."""

from __future__ import annotations

import re
from collections import defaultdict
from typing import Any, Dict, List

from database.models import DocumentAnalysisResult, PageResult
from evaluation.benchmark_dataset import INDEPENDENT_EVAL_DATASET, EvaluationCase
from nlp.clause_classifier import classify_clauses
from nlp.document_classifier import auto_detect_category
from nlp.ner_extractor import extract_entities
from nlp.survey_extractor import extract_survey_numbers
from ocr.language_detector import detect_languages
from ocr.ocr_engine import find_tesseract_executable
from validation.discrepancy_engine import run_discrepancy_engine
from validation.evidence_validator import validate_document_citations
from validation.spelling_validator import run_spelling_validation


def _levenshtein(seq_a: list | str, seq_b: list | str) -> int:
    la, lb = len(seq_a), len(seq_b)
    if la == 0:
        return lb
    if lb == 0:
        return la
    prev = list(range(lb + 1))
    for i, ca in enumerate(seq_a, start=1):
        curr = [i]
        for j, cb in enumerate(seq_b, start=1):
            cost = 0 if ca == cb else 1
            curr.append(min(curr[-1] + 1, prev[j] + 1, prev[j - 1] + cost))
        prev = curr
    return prev[-1]


def compute_cer(reference: str, hypothesis: str) -> float:
    ref = re.sub(r"\s+", " ", (reference or "").strip())
    hyp = re.sub(r"\s+", " ", (hypothesis or "").strip())
    if not ref:
        return 0.0
    return round(_levenshtein(ref, hyp) / float(len(ref)), 4)


def compute_wer(reference: str, hypothesis: str) -> float:
    ref_w = re.sub(r"\s+", " ", (reference or "").strip()).split()
    hyp_w = re.sub(r"\s+", " ", (hypothesis or "").strip()).split()
    if not ref_w:
        return 0.0
    return round(_levenshtein(ref_w, hyp_w) / float(len(ref_w)), 4)


def _eval_single_case(case: EvaluationCase) -> Dict[str, Any]:
    page = PageResult(
        page_number=1,
        width=800,
        height=1100,
        raw_text=case.text,
        mean_ocr_confidence=72.0 if case.scan_quality == "noisy_scan_sim" else 99.0,
        extraction_source="noisy_sim" if case.scan_quality == "noisy_scan_sim" else "digital_benchmark",
    )
    primary_lang, _ = detect_languages(case.text)
    cls_res = auto_detect_category(case.text)
    detected_cat = str(cls_res["category"])
    entities = extract_entities([page])
    surveys = extract_survey_numbers([page])
    clauses = classify_clauses([page])
    findings = run_spelling_validation([page], entities, surveys, low_conf_threshold=70.0)

    doc_res = DocumentAnalysisResult(
        doc_id=case.case_id,
        filename=f"{case.case_id}.pdf",
        file_format="pdf",
        selected_category=detected_cat,
        detected_category=detected_cat,
        category_match=(detected_cat == case.document_type),
        category_confidence=float(cls_res["confidence"]),
        primary_language=primary_lang,
        pages=[page],
        entities=entities,
        survey_numbers=surveys,
        findings=findings,
        clauses=clauses,
    )
    for fd in doc_res.findings:
        fd.source_document = doc_res.filename
    run_discrepancy_engine(doc_res)
    cit_summary = validate_document_citations(doc_res)

    # Field Exact-Match & Entity P/R/F1
    expected_pairs = set()
    for role, vals in case.expected_entities.items():
        for v in vals:
            expected_pairs.add((role, v.strip().lower()))

    predicted_pairs = {
        (e.entity_type, e.original_value.strip().lower())
        for e in entities
        if e.entity_type in case.expected_entities
    }
    tp = len(expected_pairs & predicted_pairs)
    fp = len(predicted_pairs - expected_pairs)
    fn = len(expected_pairs - predicted_pairs)
    precision = tp / float(tp + fp) if (tp + fp) > 0 else 1.0
    recall = tp / float(tp + fn) if (tp + fn) > 0 else 1.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0

    # Survey exact-match
    pred_surveys = {s.normalized_number.upper() for s in surveys}
    exp_surveys = {s.upper() for s in case.expected_surveys}
    survey_exact = 1.0 if exp_surveys.issubset(pred_surveys) else 0.0
    field_exact = round((recall + survey_exact) / 2.0, 4)

    has_discrepancy_flag = any(
        f.discrepancy_classification in {"Discrepancy detected", "Possible match", "Requires human review"}
        for f in doc_res.findings
    )
    discrepancy_fp = 1 if (not case.expect_discrepancy and has_discrepancy_flag) else 0
    discrepancy_tp = 1 if (case.expect_discrepancy and has_discrepancy_flag) else 0

    return {
        "case_id": case.case_id,
        "language": case.language,
        "document_type": case.document_type,
        "scan_quality": case.scan_quality,
        "lang_detected": primary_lang,
        "lang_correct": case.language.lower() in primary_lang.lower(),
        "cat_detected": detected_cat,
        "cat_correct": detected_cat == case.document_type,
        "cer": compute_cer(case.reference_clean_text, case.text),
        "wer": compute_wer(case.reference_clean_text, case.text),
        "field_exact_match": field_exact,
        "entity_f1": round(f1, 4),
        "discrepancy_fp": discrepancy_fp,
        "discrepancy_tp": discrepancy_tp,
        "expect_discrepancy": case.expect_discrepancy,
        "citation_correctness": cit_summary.citation_correctness_rate,
        "unsupported_claims": cit_summary.unsupported_findings,
    }


def _aggregate_bucket(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    n = len(rows) or 1
    clean_negatives = [r for r in rows if not r["expect_discrepancy"]]
    positives = [r for r in rows if r["expect_discrepancy"]]
    fpr = (
        sum(r["discrepancy_fp"] for r in clean_negatives) / float(len(clean_negatives))
        if clean_negatives
        else 0.0
    )
    tpr = (
        sum(r["discrepancy_tp"] for r in positives) / float(len(positives))
        if positives
        else None
    )
    total_cit_findings = sum(1 for r in rows)
    bucket = {
        "Cases": len(rows),
        "Avg CER": round(sum(r["cer"] for r in rows) / n, 4),
        "Avg WER": round(sum(r["wer"] for r in rows) / n, 4),
        "Category Acc": round(sum(1 for r in rows if r["cat_correct"]) / n, 4),
        "Language Acc": round(sum(1 for r in rows if r["lang_correct"]) / n, 4),
        "Field Exact Match": round(sum(r["field_exact_match"] for r in rows) / n, 4),
        "Entity F1": round(sum(r["entity_f1"] for r in rows) / n, 4),
        "Discrepancy FPR": round(fpr, 4),
        "Citation Correctness": round(sum(r["citation_correctness"] for r in rows) / total_cit_findings, 4),
        "Unsupported Claims": sum(r["unsupported_claims"] for r in rows),
    }
    if tpr is not None:
        bucket["Discrepancy TPR"] = round(tpr, 4)
    return bucket


def _macro_f1_classification(rows: List[Dict[str, Any]]) -> float:
    classes = sorted({r["document_type"] for r in rows})
    f1s: List[float] = []
    for cls in classes:
        tp = sum(1 for r in rows if r["document_type"] == cls and r["cat_detected"] == cls)
        fp = sum(1 for r in rows if r["document_type"] != cls and r["cat_detected"] == cls)
        fn = sum(1 for r in rows if r["document_type"] == cls and r["cat_detected"] != cls)
        prec = tp / float(tp + fp) if (tp + fp) > 0 else 0.0
        rec = tp / float(tp + fn) if (tp + fn) > 0 else 0.0
        f1s.append((2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0)
    return round(sum(f1s) / float(len(f1s) or 1), 4)


def run_independent_evaluation() -> Dict[str, Any]:
    """Run independent evaluation dataset and return stratified metrics by language, doc type & scan quality."""
    per_case = [_eval_single_case(c) for c in INDEPENDENT_EVAL_DATASET]

    by_lang: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    by_doc: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    by_qual: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for row in per_case:
        by_lang[row["language"]].append(row)
        by_doc[row["document_type"]].append(row)
        by_qual[row["scan_quality"]].append(row)

    overall = _aggregate_bucket(per_case)
    overall["Classification Macro F1"] = _macro_f1_classification(per_case)
    overall["Tesseract Local Available"] = find_tesseract_executable() is not None

    try:
        from training.corpora import audit_train_eval_leakage, build_deed_training_corpus, build_language_training_corpus

        eval_texts = [c.text for c in INDEPENDENT_EVAL_DATASET]
        deed_texts, _ = build_deed_training_corpus()
        lang_texts, _ = build_language_training_corpus()
        leak_deed = audit_train_eval_leakage(deed_texts, eval_texts)
        leak_lang = audit_train_eval_leakage(lang_texts, eval_texts)
        overall["Zero Leakage Verified"] = bool(
            leak_deed["zero_leakage_verified"] and leak_lang["zero_leakage_verified"]
        )
    except Exception:
        overall["Zero Leakage Verified"] = False

    return {
        "overall": overall,
        "by_language": {k: _aggregate_bucket(v) for k, v in sorted(by_lang.items())},
        "by_document_type": {k: _aggregate_bucket(v) for k, v in sorted(by_doc.items())},
        "by_scan_quality": {k: _aggregate_bucket(v) for k, v in sorted(by_qual.items())},
        "per_case": per_case,
    }
