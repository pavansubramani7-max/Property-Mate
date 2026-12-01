"""Collects page-specific bounding boxes across all extracted main event & entity categories."""

from __future__ import annotations

import re
from typing import Dict, List, Optional, Set, Tuple

from database.models import BoundingBox, DocumentAnalysisResult, PageResult, StatusIndicator
from nlp.date_extractor import extract_dates

EVENT_BUCKET_META: Dict[str, Dict[str, object]] = {
    "survey": {"label": "Survey Numbers", "hex": "#10B981", "rgb": (16, 185, 129)},
    "parties": {"label": "Parties & Ownership", "hex": "#D4AF37", "rgb": (212, 175, 55)},
    "dates_events": {"label": "Dates & Timeline Events", "hex": "#A855F7", "rgb": (168, 85, 247)},
    "financial": {"label": "Financial & Mortgage", "hex": "#06B6D4", "rgb": (6, 182, 212)},
    "registration_location": {"label": "Khata / Reg. / Boundaries", "hex": "#3B82F6", "rgb": (59, 130, 246)},
    "error": {"label": "Discrepancy Flags", "hex": "#EF4444", "rgb": (239, 68, 68)},
    "uncertain": {"label": "Low OCR Confidence", "hex": "#F59E0B", "rgb": (245, 158, 11)},
}


def _norm_tok(s: str) -> str:
    return re.sub(r"[^\w\u0C80-\u0CFF\u0900-\u097F\u0B80-\u0BFF\u0C00-\u0C7F\u0D00-\u0D7F/.-]+", "", (s or "").lower()).strip()


def _merge_line_boxes(boxes: List[BoundingBox], page_num: int) -> List[BoundingBox]:
    """Merge adjacent tokens on the same text baseline into clean phrase underlines/boxes."""
    if not boxes:
        return []
    ordered = sorted(boxes, key=lambda b: (round(b.y / 14), b.x))
    merged: List[BoundingBox] = []
    cur = ordered[0].model_copy()
    for b in ordered[1:]:
        same_line = abs(b.y - cur.y) <= max(14, cur.height)
        close_x = (b.x - (cur.x + cur.width)) <= 36
        if same_line and close_x:
            new_x0 = min(cur.x, b.x)
            new_y0 = min(cur.y, b.y)
            new_x1 = max(cur.x + cur.width, b.x + b.width)
            new_y1 = max(cur.y + cur.height, b.y + b.height)
            cur = BoundingBox(
                x=new_x0,
                y=new_y0,
                width=max(4, new_x1 - new_x0),
                height=max(4, new_y1 - new_y0),
                page_number=page_num,
            )
        else:
            merged.append(cur)
            cur = b.model_copy()
    merged.append(cur)
    return merged


def _locate_phrase_bboxes(page: PageResult, phrase: str) -> List[BoundingBox]:
    """Locate bounding boxes for an extracted phrase inside PageResult.words."""
    if not page.words or not phrase or len(phrase.strip()) < 2:
        return []
    parts = [p for p in (_norm_tok(w) for w in re.split(r"[\s,;:|]+", phrase)) if len(p) >= 2]
    if not parts:
        return []

    tokens = page.words
    tok_norms = [_norm_tok(w.text) for w in tokens]
    matched: List[BoundingBox] = []

    # Try exact contiguous multi-token window first
    if len(parts) >= 2:
        plen = len(parts)
        for i in range(len(tokens) - plen + 1):
            window = tok_norms[i : i + plen]
            if all(parts[k] in window[k] or window[k] in parts[k] for k in range(plen)):
                matched.extend(tokens[i + k].bbox for k in range(plen))
        if matched:
            return _merge_line_boxes(matched, page.page_number)

    # Fallback: match distinctive tokens (>=3 chars or containing digits) on the same line
    key_parts = [p for p in parts if len(p) >= 3 or any(ch.isdigit() for ch in p)]
    if not key_parts:
        key_parts = parts[:2]
    for tok, tn in zip(tokens, tok_norms):
        if not tn:
            continue
        if any(kp == tn or (len(kp) >= 4 and kp in tn) for kp in key_parts):
            matched.append(tok.bbox)
    return _merge_line_boxes(matched[:10], page.page_number)


def get_page_annotations(
    doc: DocumentAnalysisResult,
    page_number: int,
    low_conf_threshold: float = 70.0,
) -> Dict[str, List[BoundingBox]]:
    """Return multi-color event & entity bounding boxes for a specific page."""
    buckets: Dict[str, List[BoundingBox]] = {k: [] for k in EVENT_BUCKET_META}
    seen_coords: Set[tuple] = set()

    def _add(bucket: str, boxes: List[BoundingBox]) -> None:
        for b in boxes:
            key = (bucket, round(b.x / 4), round(b.y / 4), round(b.width / 6))
            if key not in seen_coords:
                seen_coords.add(key)
                buckets[bucket].append(b)

    page_obj = next((p for p in doc.pages if p.page_number == page_number), None)

    # 1. Survey numbers (Green)
    for sy in doc.survey_numbers:
        if sy.page_number == page_number:
            if sy.bboxes:
                _add("survey", sy.bboxes)
            elif page_obj:
                _add("survey", _locate_phrase_bboxes(page_obj, sy.normalized_number))

    # 2. All extracted entities mapped to distinct visual event colors
    for ent in doc.entities:
        if ent.page_number != page_number:
            continue
        et = ent.entity_type.lower()
        val = (ent.corrected_value or ent.original_value or "").strip()
        if not val:
            continue
        if any(k in et for k in ("seller", "buyer", "previous", "witness", "owner", "party", "officer")):
            bucket = "parties"
        elif any(k in et for k in ("date", "execution", "registration date")):
            bucket = "dates_events"
        elif any(k in et for k in ("consideration", "amount", "guidance", "stamp", "principal", "mortgage", "tax")):
            bucket = "financial"
        else:
            bucket = "registration_location"

        if ent.bbox is not None:
            _add(bucket, [ent.bbox])
        elif page_obj:
            _add(bucket, _locate_phrase_bboxes(page_obj, val))

    # 3. Chronological / Historical dates extracted anywhere on the page (Violet)
    if page_obj:
        for raw_d, parsed in extract_dates(page_obj.raw_text or ""):
            if parsed is not None:
                _add("dates_events", _locate_phrase_bboxes(page_obj, raw_d))

    # 4. Flagged discrepancies / errors (Red) & Low OCR confidence (Amber)
    for finding in doc.findings:
        if finding.page_number != page_number or finding.resolution == "rejected":
            continue
        f_boxes = [finding.bbox] if finding.bbox is not None else (
            _locate_phrase_bboxes(page_obj, finding.extracted_text) if page_obj else []
        )
        if not f_boxes:
            continue
        if finding.finding_type == "ocr_uncertainty":
            _add("uncertain", f_boxes)
        elif finding.severity in (StatusIndicator.POTENTIAL_ERROR, StatusIndicator.REVIEW_REQUIRED):
            _add("error", f_boxes)

    if page_obj and page_obj.extraction_source == "tesseract":
        for tok in page_obj.words:
            if tok.confidence < low_conf_threshold and len(tok.text) > 2:
                _add("uncertain", [tok.bbox])

    return buckets


def get_semantic_page_annotations(
    doc: DocumentAnalysisResult,
    page_number: int,
    low_conf_threshold: float = 70.0,
) -> Dict[str, List[BoundingBox]]:
    """Map document annotations cleanly into the 4-color Synchronised Viewer scheme.

    - Green  ('selected'): Reserved dynamically for the user's selected extracted item(s)
    - Red    ('discrepancy'): Potential discrepancies & mismatches
    - Yellow ('uncertain'): Uncertain or review-required fields / low OCR confidence
    - Blue   ('context'): Contextual document entities, dates, surveys & legal clauses
    """
    raw = get_page_annotations(doc, page_number, low_conf_threshold=low_conf_threshold)
    context_boxes: List[BoundingBox] = []
    for k in ("survey", "parties", "dates_events", "financial", "registration_location"):
        context_boxes.extend(raw.get(k, []))
    return {
        "selected": [],
        "discrepancy": list(raw.get("error", [])),
        "uncertain": list(raw.get("uncertain", [])),
        "context": context_boxes,
    }


def resolve_field_highlights(
    doc: DocumentAnalysisResult,
    *,
    page_number: int = 1,
    target_text: str = "",
    entity_id: str = "",
    survey_id: str = "",
    finding_id: str = "",
    clause_id: str = "",
) -> Tuple[int, List[BoundingBox], str]:
    """Locate exact coordinates for a selected field on a page without ever guessing unrelated text.

    Returns (resolved_page_number, matched_boxes, coordinate_status) where
    coordinate_status is 'exact' when coordinates exist or 'unavailable' otherwise.
    """
    pg_num = max(1, min(int(page_number or 1), max(1, doc.page_count)))
    page_obj = next((p for p in doc.pages if p.page_number == pg_num), None)
    boxes: List[BoundingBox] = []

    if survey_id:
        sy = next((s for s in doc.survey_numbers if s.survey_id == survey_id), None)
        if sy:
            pg_num = sy.page_number
            page_obj = next((p for p in doc.pages if p.page_number == pg_num), page_obj)
            if sy.bboxes:
                boxes.extend(sy.bboxes)
            elif page_obj and sy.normalized_number:
                boxes.extend(_locate_phrase_bboxes(page_obj, sy.normalized_number))

    if entity_id and not boxes:
        ent = next((e for e in doc.entities if e.entity_id == entity_id), None)
        if ent:
            pg_num = ent.page_number
            page_obj = next((p for p in doc.pages if p.page_number == pg_num), page_obj)
            if ent.bbox is not None:
                boxes.append(ent.bbox)
            elif page_obj:
                val = (ent.corrected_value or ent.original_value or "").strip()
                if val:
                    boxes.extend(_locate_phrase_bboxes(page_obj, val))

    if finding_id and not boxes:
        fnd = next((f for f in doc.findings if f.finding_id == finding_id), None)
        if fnd:
            pg_num = fnd.page_number
            page_obj = next((p for p in doc.pages if p.page_number == pg_num), page_obj)
            if fnd.bbox is not None:
                boxes.append(fnd.bbox)
            elif page_obj and fnd.extracted_text:
                boxes.extend(_locate_phrase_bboxes(page_obj, fnd.extracted_text))

    if clause_id and not boxes:
        cl = next((c for c in doc.clauses if c.clause_id == clause_id), None)
        if cl:
            pg_num = cl.page_number
            page_obj = next((p for p in doc.pages if p.page_number == pg_num), page_obj)
            if cl.bbox is not None:
                boxes.append(cl.bbox)
            elif page_obj and cl.snippet:
                boxes.extend(_locate_phrase_bboxes(page_obj, cl.snippet[:90]))

    if not boxes and page_obj and target_text.strip():
        boxes.extend(_locate_phrase_bboxes(page_obj, target_text.strip()))

    coord_status = "exact" if boxes else "unavailable"
    return pg_num, boxes, coord_status
