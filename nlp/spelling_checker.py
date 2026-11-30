"""Spelling, OCR uncertainty, and format error detection."""

from __future__ import annotations

import re
import uuid
from typing import List

from rapidfuzz import fuzz

from database.models import (
    ExtractedEntity,
    PageResult,
    SpellingFinding,
    StatusIndicator,
    SurveyNumberMatch,
)
from nlp.date_extractor import extract_dates
from nlp.name_analyser import compare_entity_names
from utils.text_utils import normalize_name_token


def _find_token_bbox(text: str, pages: List[PageResult], page_number: int):
    target_tokens = [t.lower().strip(".,;:") for t in text.split() if len(t) > 2]
    for page in pages:
        if page.page_number != page_number:
            continue
        for tok in page.words:
            if tok.text.lower().strip(".,;:") in target_tokens:
                return tok.bbox
    return None


_COMPANY_SUFFIXES = frozenset({
    "pvt", "ltd", "llp", "corp", "inc", "co", "limited", "private",
    "enterprises", "properties", "developers", "realtors", "builders",
    "associates", "group", "solutions", "ventures", "holdings", "projects",
    "infrastructure", "constructions", "realty", "estates",
})


def _is_company_name(ref_parts: list[str]) -> bool:
    """Return True if the last token(s) indicate a corporate entity."""
    if len(ref_parts) >= 4:
        return True  # 4+ token names are almost always corporate
    if ref_parts and ref_parts[-1].lower() in _COMPANY_SUFFIXES:
        return True
    if len(ref_parts) >= 2 and ref_parts[-2].lower() in {"pvt", "private"}:
        return True
    return False


def _find_prose_name_typos(
    pages: List[PageResult],
    entities: List[ExtractedEntity],
) -> List[SpellingFinding]:
    """Compare extracted party names against nearby capitalized words in full document text."""
    findings: List[SpellingFinding] = []
    party_ents = [
        e for e in entities if e.entity_type in {"Seller", "Buyer", "Previous owner"}
    ]
    seen_pairs = set()

    for ent in party_ents:
        ref_norm = normalize_name_token(ent.original_value)
        ref_parts = ref_norm.split()
        if len(ref_parts) < 2:
            continue
        # Skip corporate/company names — multi-word company names produce many
        # partial two-word windows that spuriously match and cause false positives
        if _is_company_name(ref_parts):
            continue
        # Scan two-word windows across all 6 supported scripts (EN/KN/HI/TA/TE/ML)
        for page in pages:
            words = re.findall(r"[A-Za-z\u0C80-\u0CFF\u0900-\u097F\u0B80-\u0BFF\u0C00-\u0C7F\u0D00-\u0D7F]{2,}", page.raw_text or "")
            for i in range(len(words) - 1):
                cand = f"{words[i]} {words[i + 1]}"
                cand_norm = cand.lower()
                ref_nodot = re.sub(r"[.\s]+", " ", ref_norm).strip()
                cand_nodot = re.sub(r"[.\s]+", " ", cand_norm).strip()
                if cand_norm == ref_norm or cand_norm in ref_norm or cand_nodot == ref_nodot or cand_nodot in ref_nodot:
                    continue
                if cand_nodot.replace(" ", "") == ref_nodot.replace(" ", "") or cand_nodot.replace(" ", "") in ref_nodot.replace(" ", ""):
                    continue
                if words[i][0].isascii() and (words[i][0].islower() or words[i + 1][0].islower()):
                    continue
                score = fuzz.ratio(cand_norm, ref_norm)
                if 80 <= score < 100:
                    key = (ent.entity_type, ref_norm, cand_norm, page.page_number)
                    if key in seen_pairs:
                        continue
                    seen_pairs.add(key)
                    findings.append(
                        SpellingFinding(
                            finding_id=f"err_{uuid.uuid4().hex[:8]}",
                            field_name=f"{ent.entity_type} name (text occurrence)",
                            extracted_text=cand,
                            reference_text=ent.original_value,
                            suggested_correction=ent.original_value,
                            finding_type="spelling_mismatch",
                            severity=StatusIndicator.POTENTIAL_ERROR,
                            page_number=page.page_number,
                            explanation=(
                                f"Spelling '{cand}' on page {page.page_number} differs slightly ({score:.0f}% match) "
                                f"from {ent.entity_type} '{ent.original_value}'. Original text is preserved."
                            ),
                            bbox=_find_token_bbox(cand, pages, page.page_number),
                        )
                    )
    return findings


_BOUNDARY_SURVEY_CONTEXT_RE = re.compile(
    r"(?i)(?:\b(?:north|south|east|west|bounded\s+by|boundary|abutting|adjacent\s+to)\b|"
    r"ಉತ್ತರ(?:ಕ್ಕೆ)?|ದಕ್ಷಿಣ(?:ಕ್ಕೆ)?|ಪೂರ್ವ(?:ಕ್ಕೆ)?|ಪಶ್ಚಿಮ(?:ಕ್ಕೆ)?|ಚೆಕ್ಕುಬಂದಿ|ಗಡಿ|"
    r"उत्तर|दक्षिण|पूर्व|पश्चिम|चौहद्दी|सीमा|"
    r"கிழக்கு|மேற்கு|வடக்கு|தெற்கு|எல்லை|"
    r"తూర్పు|పడమర|ఉత్తరం|దక్షిణం|హద్దు|"
    r"കിഴക്ക്|പടിഞ്ഞാറ്|വടക്ക്|തെക്ക്|അതിർത്തി)"
    r"(?:\s*\([^)\n]{1,20}\))?[\s:\-]{0,16}(?:old|new|re-?)?\s*(?:survey|sy\.?|s\.?|khasra|ಸರ್(?:ವೆ|ವೇ)\s*(?:ನಂಬರ್|ನಂ\.?|ಸಂಖ್ಯೆ)?|ಸ\.ನಂ\.?|सर्वे|खसरा|சர்வே|సర్వే|സർവേ)"
)


def _is_boundary_neighbour_survey(sy: SurveyNumberMatch) -> bool:
    """Return True if a survey match appears inside a schedule boundary (neighbouring plot)."""
    ctx = sy.context_snippet or ""
    if not ctx:
        return False
    idx = ctx.find(sy.raw_text)
    prefix = ctx[:idx] if idx != -1 else ctx
    return bool(_BOUNDARY_SURVEY_CONTEXT_RE.search(prefix))


def detect_spelling_and_field_errors(
    pages: List[PageResult],
    entities: List[ExtractedEntity],
    survey_numbers: List[SurveyNumberMatch],
    low_conf_threshold: float = 70.0,
) -> List[SpellingFinding]:
    """Identify name spelling mismatches, OCR uncertainty, suspicious formats, and date anomalies."""
    findings: List[SpellingFinding] = []
    seen_keys = set()

    # 1. Cross-field name spelling differences (e.g., Ramesh Kumar vs Ramesh Kumaar)
    for ent_a, ent_b, score in compare_entity_names(entities):
        k = ("mismatch", ent_b.original_value.lower(), ent_b.page_number)
        if k in seen_keys:
            continue
        seen_keys.add(k)
        findings.append(
            SpellingFinding(
                finding_id=f"err_{uuid.uuid4().hex[:8]}",
                field_name=f"{ent_b.entity_type} name",
                extracted_text=ent_b.original_value,
                reference_text=ent_a.original_value,
                suggested_correction=ent_a.original_value,
                finding_type="spelling_mismatch",
                severity=StatusIndicator.POTENTIAL_ERROR,
                page_number=ent_b.page_number,
                explanation=(
                    f"Possible spelling difference ({score:.0f}% match) compared with "
                    f"'{ent_a.original_value}' on page {ent_a.page_number}. Original text is preserved."
                ),
                bbox=ent_b.bbox or _find_token_bbox(ent_b.original_value, pages, ent_b.page_number),
            )
        )

    # 1b. Prose-level name spelling scan
    for f in _find_prose_name_typos(pages, entities):
        k = ("mismatch", f.extracted_text.lower(), f.page_number)
        if k not in seen_keys:
            seen_keys.add(k)
            findings.append(f)

    # 2. Survey number discrepancy across pages/occurrences (excluding neighbouring plot boundaries)
    distinct_surveys = {}
    for sy in survey_numbers:
        if _is_boundary_neighbour_survey(sy):
            continue
        distinct_surveys.setdefault(sy.normalized_number.upper(), []).append(sy)
    if len(distinct_surveys) > 1:
        ordered = list(distinct_surveys.items())
        ref_num, ref_items = ordered[0]
        for other_num, other_items in ordered[1:]:
            if ref_num != other_num:
                sample = other_items[0]
                same_base = ref_num.split("/")[0] == other_num.split("/")[0]
                findings.append(
                    SpellingFinding(
                        finding_id=f"err_{uuid.uuid4().hex[:8]}",
                        field_name="Survey number",
                        extracted_text=sample.raw_text,
                        reference_text=ref_items[0].raw_text,
                        suggested_correction=None,
                        finding_type="survey_discrepancy",
                        severity=StatusIndicator.REVIEW_REQUIRED if same_base else StatusIndicator.POTENTIAL_ERROR,
                        page_number=sample.page_number,
                        explanation=(
                            f"Multiple subdivision/survey variants share base '{ref_num.split('/')[0]}' "
                            f"({ref_num} vs {other_num}). Verify whether both belong to the property schedule."
                            if same_base
                            else f"Distinct survey numbers detected within document ({ref_num} vs {other_num}). Verify that no typographical error or mismatched schedule occurred."
                        ),
                        bbox=sample.bboxes[0] if sample.bboxes else None,
                    )
                )

    # 3. Suspicious survey number format
    for sy in survey_numbers:
        if not re.match(r"^[0-9]{1,5}(?:/[0-9A-Za-z]{1,6})*$", sy.normalized_number):
            findings.append(
                SpellingFinding(
                    finding_id=f"err_{uuid.uuid4().hex[:8]}",
                    field_name="Survey number format",
                    extracted_text=sy.raw_text,
                    reference_text=None,
                    suggested_correction=None,
                    finding_type="survey_discrepancy",
                    severity=StatusIndicator.REVIEW_REQUIRED,
                    page_number=sy.page_number,
                    explanation="Unusual survey number characters detected; verify against original page.",
                    bbox=sy.bboxes[0] if sy.bboxes else None,
                )
            )

    # 4. Inconsistent or unparseable dates
    for page in pages:
        for raw_dt, parsed_dt in extract_dates(page.raw_text):
            if parsed_dt is None:
                findings.append(
                    SpellingFinding(
                        finding_id=f"err_{uuid.uuid4().hex[:8]}",
                        field_name="Date value",
                        extracted_text=raw_dt,
                        reference_text=None,
                        suggested_correction=None,
                        finding_type="date_inconsistency",
                        severity=StatusIndicator.REVIEW_REQUIRED,
                        page_number=page.page_number,
                        explanation=f"Date '{raw_dt}' could not be parsed cleanly; check for OCR/typo.",
                        bbox=_find_token_bbox(raw_dt, pages, page.page_number),
                    )
                )

    # 5. OCR uncertainty (distinct from document spelling errors)
    for page in pages:
        if page.extraction_source == "tesseract":
            low_tokens = [w for w in page.words if w.confidence < low_conf_threshold and len(w.text) > 2]
            for tok in low_tokens[:12]:
                findings.append(
                    SpellingFinding(
                        finding_id=f"ocr_{uuid.uuid4().hex[:8]}",
                        field_name="OCR uncertain token",
                        extracted_text=tok.text,
                        reference_text=None,
                        suggested_correction=None,
                        finding_type="ocr_uncertainty",
                        severity=StatusIndicator.REVIEW_REQUIRED,
                        page_number=page.page_number,
                        explanation=(
                            f"Low OCR recognition confidence ({tok.confidence:.0f}%). "
                            "May be scan noise rather than a document typo."
                        ),
                        bbox=tok.bbox,
                    )
                )

    return findings
