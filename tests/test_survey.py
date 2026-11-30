"""Tests for high-priority survey and subdivision extraction with bounding boxes."""

from __future__ import annotations

from database.models import BoundingBox, PageResult, WordToken
from nlp.survey_extractor import extract_survey_numbers


def test_extract_survey_numbers_multilingual_and_bboxes() -> None:
    tokens = [
        WordToken(text="Survey", page_number=1, bbox=BoundingBox(x=10, y=10, width=40, height=14, page_number=1)),
        WordToken(text="No.", page_number=1, bbox=BoundingBox(x=55, y=10, width=20, height=14, page_number=1)),
        WordToken(text="125/4", page_number=1, bbox=BoundingBox(x=80, y=10, width=40, height=14, page_number=1)),
        WordToken(text="126/2A", page_number=1, bbox=BoundingBox(x=150, y=10, width=48, height=14, page_number=1)),
    ]
    page1 = PageResult(
        page_number=1,
        width=800,
        height=1100,
        raw_text="Schedule: Survey No. 125/4 and Sy. No. 126/2A situated in Bengaluru.",
        words=tokens,
    )
    page2 = PageResult(
        page_number=2,
        width=800,
        height=1100,
        raw_text="ಕನ್ನಡ ವಿವರ: ಸರ್ವೆ ನಂ. ೧೨೭/೧ ಮತ್ತು खसरा सं. 45/2B",
        words=[],
    )

    surveys = extract_survey_numbers([page1, page2])
    norms = [s.normalized_number for s in surveys]

    assert "125/4" in norms
    assert "126/2A" in norms
    assert "127/1" in norms
    assert "45/2B" in norms

    sy_125 = next(s for s in surveys if s.normalized_number == "125/4")
    assert len(sy_125.bboxes) == 1
    assert sy_125.bboxes[0].x == 80
    sy_126 = next(s for s in surveys if s.normalized_number == "126/2A")
    assert sy_126.subdivision == "126/2A"
