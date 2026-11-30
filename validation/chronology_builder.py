"""Ownership & transaction chronology builder from supplied property records."""

from __future__ import annotations

import re
from typing import List

from database.models import ChronologyEvent, DocumentAnalysisResult
from nlp.date_extractor import parse_date_safe


def _extract_evidence_excerpt(doc: DocumentAnalysisResult, page_num: int) -> str:
    """Gather concise verbatim evidence lines from the document page."""
    if not doc.pages:
        return ""
    page = next((p for p in doc.pages if p.page_number == page_num), doc.pages[0])
    lines = [re.sub(r"\s+", " ", ln).strip() for ln in (page.raw_text or "").splitlines() if ln.strip()]
    key_lines = [
        ln
        for ln in lines
        if any(
            kw in ln.lower()
            for kw in (
                "sale", "deed", "seller", "buyer", "vendor", "purchaser",
                "survey", "sy.", "reg", "dated", "consideration", "khata",
                "ಮಾರಾಟ", "ಖರೀದಿ", "ಸರ್ವೆ", "ನೋಂದಣಿ", "ದಿನಾಂಕ", "ಕ್ರಯ",
            )
        )
    ]
    chosen = (key_lines or lines)[:4]
    return " | ".join(chosen)[:420]


def build_chronology(documents: List[DocumentAnalysisResult]) -> List[ChronologyEvent]:
    """Assemble chronological transaction events strictly from supplied document evidence."""
    events: List[ChronologyEvent] = []
    for doc in documents:
        reg_date = next(
            (
                (e.corrected_value or e.original_value, e.page_number)
                for e in doc.entities
                if e.entity_type == "Registration date"
            ),
            None,
        )
        doc_date = next(
            (
                (e.corrected_value or e.original_value, e.page_number)
                for e in doc.entities
                if e.entity_type == "Document date"
            ),
            None,
        )
        cat_l = doc.selected_category.lower()
        if reg_date:
            date_val, page_num = reg_date
            date_role = "Registration Date"
        elif doc_date:
            date_val, page_num = doc_date
            if "khata" in cat_l:
                date_role = "Record Issue Date"
            elif "mutation" in cat_l or "rtc" in cat_l:
                date_role = "Mutation / Revenue Record Date"
            elif "affidavit" in cat_l:
                date_role = "Verification / Execution Date"
            else:
                date_role = "Execution Date"
        else:
            date_val, page_num = ("Date not stated", 1)
            date_role = "Date Unavailable"
        parsed = parse_date_safe(date_val) if date_val != "Date not stated" else None
        sort_key = parsed.strftime("%Y-%m-%d") if parsed else f"9999-99-99-{doc.filename}"

        sellers = [
            e.corrected_value or e.original_value
            for e in doc.entities
            if e.entity_type == "Seller"
        ]
        buyers = [
            e.corrected_value or e.original_value
            for e in doc.entities
            if e.entity_type == "Buyer"
        ]
        prev_owners = [
            e.corrected_value or e.original_value
            for e in doc.entities
            if e.entity_type == "Previous owner"
        ]
        reg_ref = next(
            (
                e.corrected_value or e.original_value
                for e in doc.entities
                if e.entity_type == "Registration number"
            ),
            None,
        )
        extent = next(
            (
                e.corrected_value or e.original_value
                for e in doc.entities
                if e.entity_type == "Property extent"
            ),
            None,
        )
        consideration = next(
            (
                e.corrected_value or e.original_value
                for e in doc.entities
                if e.entity_type == "Sale consideration"
            ),
            None,
        )
        parties = (
            f"{', '.join(sellers) or 'Unknown transferor'} -> {', '.join(buyers) or 'Unknown transferee'}"
            if (sellers or buyers)
            else "Parties not extracted"
        )
        if prev_owners:
            parties += f" (Previous owner: {', '.join(prev_owners)})"
        from nlp.spelling_checker import _is_boundary_neighbour_survey

        primary_surveys = [s for s in doc.survey_numbers if not _is_boundary_neighbour_survey(s)]
        survey_pool = primary_surveys or doc.survey_numbers
        seen_surveys: list[str] = []
        for s in survey_pool:
            if s.normalized_number not in seen_surveys:
                seen_surveys.append(s.normalized_number)
        surveys = ", ".join(seen_surveys[:6]) or "No survey no."
        details_bits = [f"{doc.selected_category} covering Survey {surveys}"]
        if extent:
            details_bits.append(f"Extent: {extent}")
        if consideration:
            details_bits.append(f"Amount: {consideration}")
        details_bits.append(f"Source language: {doc.primary_language}")

        events.append(
            ChronologyEvent(
                event_date=date_val,
                sort_key=sort_key,
                date_role=date_role,
                event_type=doc.selected_category,
                parties=parties,
                document_name=doc.filename,
                page_number=page_num,
                registration_ref=reg_ref,
                summary=". ".join(details_bits) + ".",
                evidence_excerpt=_extract_evidence_excerpt(doc, page_num),
                surveys_summary=surveys,
                source_language=doc.primary_language,
            )
        )

    events.sort(key=lambda ev: ev.sort_key)
    return events
