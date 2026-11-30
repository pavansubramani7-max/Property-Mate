"""Evidence Intelligence & Citation Grounding Validator."""

from __future__ import annotations

from typing import Dict, List

from database.models import (
    CitationValidationSummary,
    DocumentAnalysisResult,
    SessionVerificationResult,
    StatusIndicator,
)


def validate_document_citations(doc: DocumentAnalysisResult) -> CitationValidationSummary:
    """Validate that every finding references a valid page, document, method, model, and text."""
    page_texts = {p.page_number: (p.raw_text or "").lower() for p in doc.pages}
    page_count = max(1, doc.page_count or len(doc.pages) or 1)
    entity_vals = {
        (e.corrected_value or e.original_value or "").lower()
        for e in doc.entities
    }
    survey_vals = {s.normalized_number.lower() for s in doc.survey_numbers}

    verified = 0
    unsupported: List[str] = []

    for fd in doc.findings:
        doc_ok = not fd.source_document or fd.source_document == doc.filename
        page_ok = 1 <= fd.page_number <= page_count
        method_ok = bool(fd.extraction_method and fd.model_version)
        expl_ok = bool((fd.explanation or "").strip())

        ext_l = (fd.extracted_text or "").strip().lower()
        # Non-textual systemic findings (missing mandatory field / category mismatch / unreadable page)
        if fd.finding_type in {"missing_field", "missing_evidence", "category_mismatch", "ocr_low_confidence", "survey_discrepancy"}:
            text_ok = True
        else:
            pg_raw = page_texts.get(fd.page_number, "")
            text_ok = bool(
                ext_l
                and (
                    ext_l in pg_raw
                    or any(ext_l in ev or ev in ext_l for ev in entity_vals if ev)
                    or ext_l in survey_vals
                )
            )

        is_supported = doc_ok and page_ok and method_ok and expl_ok and text_ok
        fd.evidence_verified = is_supported
        if is_supported:
            verified += 1
        else:
            unsupported.append(fd.finding_id)
            fd.severity = StatusIndicator.REVIEW_REQUIRED
            fd.discrepancy_classification = "Unreadable or inconclusive"

    total = len(doc.findings)
    rate = round(verified / float(total), 4) if total > 0 else 1.0
    summary = CitationValidationSummary(
        total_findings=total,
        verified_citations=verified,
        unsupported_findings=len(unsupported),
        citation_correctness_rate=rate,
        flagged_unsupported_ids=unsupported,
    )
    doc.citation_audit = summary
    return summary


def validate_session_citations(session_res: SessionVerificationResult) -> Dict[str, CitationValidationSummary]:
    """Validate citations across every document before storing results or rendering PDFs."""
    return {doc.filename: validate_document_citations(doc) for doc in session_res.documents}
