"""High-priority survey and subdivision number extraction with bounding boxes."""

from __future__ import annotations

import re
import uuid
from typing import List, Tuple

from database.models import BoundingBox, PageResult, StatusIndicator, SurveyNumberMatch
from nlp.multilingual_processor import normalize_digits
from nlp.text_cleaner import repair_indic_pdf_spacing

# Matches single or comma/'and'-separated survey numbers after any English/Kannada/Hindi survey label
SURVEY_LIST_CONTEXT_RE = re.compile(
    r"(?i)(?:(?:old|new|re-?)?\s*(?:5|s)urve(?:y|v)\s*(?:n[0o]s?\.?|numbers?)(?:\s+and\s+sub[\-\s]?division)?|sy\.?\s*n[0o]s?\.?|(?<![A-Za-z.])s\.?\s*n[0o]s?\.?|"
    r"khasra\s*(?:n[0o]s?\.?|numbers?)?|ಸರ್(?:ವೆ|ವೇ)\s*(?:ನಂಬರ್|ನಂ\.?|ಸಂಖ್ಯೆ)|ಸ\.ನಂ\.?|सर्वे\s*(?:नं\.?|सं\.?|संख्या)|"
    r"खसरा\s*(?:नं\.?|सं\.?|संख्या)?|சர்வே\s*(?:எண்|நெ\.?)|புல\s*எண்|సర్వే\s*(?:నెం\.?|నంబర్)|"
    r"സർവേ\s*(?:നമ്പർ|നം\.?))[ \t]*[:\-]?[ \t\n]*"
    r"([0-9೦-೯०-९௦-௯౦-౯൦-൯]{1,5}(?:\s*/\s*[0-9೦-೯०-९௦-௯౦-౯൦-൯A-Za-z]{1,6})*"
    r"(?:\s*(?:,|&|\band\b|ಮತ್ತು|ಹಾಗೂ|और|மற்றும்|మరియు|ഉം)\s*[0-9೦-೯०-९௦-௯౦-౯൦-൯]{1,5}(?:\s*/\s*[0-9೦-೯०-९௦-௯౦-౯൦-൯A-Za-z]{1,6})*)*)"
)

INDIVIDUAL_SURVEY_ITEM_RE = re.compile(
    r"[0-9೦-೯०-९௦-௯౦-౯൦-൯]{1,5}(?:\s*/\s*[0-9೦-೯०-९௦-௯౦-౯൦-൯A-Za-z]{1,6})*"
)

STANDALONE_SURVEY_TOKEN_RE = re.compile(r"^[0-9]{1,5}/[0-9A-Za-z]{1,6}$")


def _find_matching_bboxes(raw_number: str, page: PageResult) -> Tuple[List[BoundingBox], float]:
    """Locate word token bounding boxes matching the extracted survey number."""
    target = normalize_digits(raw_number).replace(" ", "").lower()
    matched_boxes: List[BoundingBox] = []
    confs: List[float] = []

    for tok in page.words:
        tok_norm = normalize_digits(tok.text).strip(".,;:()[]{}").lower()
        if tok_norm == target or (len(target) >= 3 and target in tok_norm):
            matched_boxes.append(tok.bbox)
            confs.append(tok.confidence)

    # Also match split tokens like "125/" + "4"
    if not matched_boxes and len(page.words) >= 2:
        for i in range(len(page.words) - 1):
            pair = normalize_digits(page.words[i].text + page.words[i + 1].text).strip(".,;:()").lower()
            if target in pair:
                matched_boxes.extend([page.words[i].bbox, page.words[i + 1].bbox])
                confs.extend([page.words[i].confidence, page.words[i + 1].confidence])

    mean_conf = round(sum(confs) / len(confs), 2) if confs else page.mean_ocr_confidence
    return matched_boxes, mean_conf


def extract_survey_numbers(pages: List[PageResult]) -> List[SurveyNumberMatch]:
    """Extract survey and subdivision numbers across all pages with bounding boxes."""
    matches: List[SurveyNumberMatch] = []
    seen = set()

    for page in pages:
        text = repair_indic_pdf_spacing(page.raw_text or "")
        for m in SURVEY_LIST_CONTEXT_RE.finditer(text):
            list_group = m.group(1)
            start = max(0, m.start() - 30)
            end = min(len(text), m.end() + 45)
            snippet = re.sub(r"\s+", " ", text[start:end]).strip()

            for item_m in INDIVIDUAL_SURVEY_ITEM_RE.finditer(list_group):
                raw_num = item_m.group(0).strip()
                norm_num = re.sub(r"\s+", "", normalize_digits(raw_num))
                if not norm_num:
                    continue
                key = (page.page_number, norm_num.upper())
                if key in seen:
                    continue
                seen.add(key)

                subdivision = (
                    norm_num
                    if ("/" in norm_num and any(ch.isalpha() for ch in norm_num.split("/")[-1]))
                    else None
                )
                bboxes, conf = _find_matching_bboxes(raw_num, page)
                status = (
                    StatusIndicator.EXTRACTED_CHECKED
                    if conf >= 70.0
                    else StatusIndicator.REVIEW_REQUIRED
                )
                matches.append(
                    SurveyNumberMatch(
                        survey_id=f"sy_{uuid.uuid4().hex[:8]}",
                        raw_text=raw_num,
                        normalized_number=norm_num,
                        subdivision=subdivision,
                        page_number=page.page_number,
                        confidence=conf,
                        status=status,
                        bboxes=bboxes,
                        context_snippet=snippet,
                    )
                )

        # Fallback: scan individual slash-separated tokens if no labelled survey number appeared on page
        if not any(item.page_number == page.page_number for item in matches):
            raw_lower = text.lower()
            for tok in page.words:
                tok_clean = normalize_digits(tok.text).strip(".,;:()[]{}")
                if STANDALONE_SURVEY_TOKEN_RE.match(tok_clean):
                    parts = tok_clean.split("/")
                    if (parts[0].isdigit() and len(parts[0]) == 4 and int(parts[0]) >= 1900) or (
                        parts[-1].isdigit() and len(parts[-1]) == 4 and 1900 <= int(parts[-1]) <= 2099
                    ):
                        continue
                    idx_pos = raw_lower.find(tok_clean.lower())
                    if idx_pos >= 0:
                        pre_ctx = raw_lower[max(0, idx_pos - 35) : idx_pos]
                        if any(bad in pre_ctx for bad in ("book", "notary", "register", "kar/", "bar", "dated", "date", "mr/")):
                            continue
                    key = (page.page_number, tok_clean.upper())
                    if key in seen:
                        continue
                    seen.add(key)
                    matches.append(
                        SurveyNumberMatch(
                            survey_id=f"sy_{uuid.uuid4().hex[:8]}",
                            raw_text=tok.text.strip(".,;:()[]{}"),
                            normalized_number=tok_clean,
                            subdivision=tok_clean if any(c.isalpha() for c in parts[-1]) else None,
                            page_number=page.page_number,
                            confidence=tok.confidence,
                            status=StatusIndicator.REVIEW_REQUIRED,
                            bboxes=[tok.bbox],
                            context_snippet=f"Token match on page {page.page_number}: {tok.text}",
                        )
                    )

    return matches
