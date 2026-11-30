"""High-level report generator interface."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from database.models import LawyerReviewRecord, SessionVerificationResult
from reporting.pdf_builder import build_pdf_report_bytes


def generate_pdf_report(
    session_res: SessionVerificationResult,
    report_mode: str = "Full Translated Report",
    report_version: int = 1,
    lawyer_reviews: Optional[List[LawyerReviewRecord]] = None,
    translate_numerals: bool = True,
    use_neural_translation: bool = True,
    translate_everything: bool = True,
    dossier: Optional[Dict[str, Any]] = None,
    selected_sections: Optional[List[int]] = None,
) -> bytes:
    """Generate Black & Gold multilingual PDF dossier bytes in memory without retaining server copy."""
    return build_pdf_report_bytes(
        session_res=session_res,
        report_mode=report_mode,
        report_version=report_version,
        lawyer_reviews=lawyer_reviews,
        translate_numerals=translate_numerals,
        use_neural_translation=use_neural_translation,
        translate_everything=translate_everything,
        dossier=dossier,
        selected_sections=selected_sections,
    )
