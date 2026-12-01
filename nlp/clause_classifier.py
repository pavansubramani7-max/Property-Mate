"""Property-Clause-Classifier for review assistance (non-advisory)."""

from __future__ import annotations

import re
import uuid
from typing import List, Tuple

from database.models import ClauseMatch, PageResult
from utils.text_utils import extract_clean_sentence

CLAUSE_SPECS: List[Tuple[str, re.Pattern[str], str]] = [
    (
        "Transfer / Conveyance Clause",
        re.compile(r"(?i)\b(?:hereby\s+convey|transfers?\s+and\s+assigns?|absolute\s+sale|grant\s+and\s+convey|ಕ್ರಯಕ್ಕೆ\s+ಕೊಟ್ಟಿರುತ್ತಾರೆ)\b"),
        "Records the operative transfer of ownership/interest from transferor to transferee.",
    ),
    (
        "Consideration Clause",
        re.compile(r"(?i)\b(?:sale\s+consideration|consideration\s+amount|paid\s+in\s+full|receipt\s+whereof|ಕ್ರಯದ\s+ಮೊತ್ತ)\b"),
        "States the monetary consideration agreed and whether receipt is acknowledged.",
    ),
    (
        "Possession Clause",
        re.compile(r"(?i)\b(?:vacant\s+possession|physical\s+possession|handed\s+over\s+possession|delivered\s+possession|ಸ್ವಾಧೀನ)\b"),
        "Clarifies when physical or constructive possession of the property passes to the buyer.",
    ),
    (
        "Boundaries & Schedule Clause",
        re.compile(r"(?i)\b(?:schedule\s+(?:of\s+)?property|bounded\s+on\s+the|ಚತುರ್ದಿಕ್ಕು|ಚಕ್ಕುಬಂದಿ)\b"),
        "Defines the survey boundaries, extent, and physical limits of the property.",
    ),
    (
        "Easement / Right of Way Clause",
        re.compile(r"(?i)\b(?:easement|right\s+of\s+way|common\s+passage|access\s+road|ingress\s+and\s+egress)\b"),
        "Describes shared access roads, passage rights, or utility easements affecting use.",
    ),
    (
        "Mortgage / Encumbrance Reference",
        re.compile(r"(?i)\b(?:free\s+from\s+all\s+encumbrances|mortgage|hypothecation|charge|lien|ಋಣಭಾರ)\b"),
        "Indicates whether the property is declared free of charges or references an existing mortgage/lien.",
    ),
    (
        "Indemnity Clause",
        re.compile(r"(?i)\b(?:indemnify|indemnity|keep\s+harmless|defect\s+in\s+title)\b"),
        "States the seller's undertaking to compensate the buyer for prior title defects or undisclosed claims.",
    ),
    (
        "Restriction / Covenant Clause",
        re.compile(r"(?i)\b(?:shall\s+not\s+alienate|subject\s+to\s+condition|restriction|covenant|prohibited)\b"),
        "Flags restrictive conditions or covenants limiting transfer, construction, or land use.",
    ),
    (
        "Termination / Cancellation Clause",
        re.compile(r"(?i)\b(?:termination|cancellation|rescind|revocation|forfeit)\b"),
        "Describes conditions under which an agreement or power may be cancelled or terminated.",
    ),
    (
        "Litigation / Suit / Court Dispute",
        re.compile(
            r"(?i)(?:\b(?:o\.?s\.?\s*no\.?\s*\d+|r\.?a\.?\s*no\.?\s*\d+|w\.?p\.?\s*no\.?\s*\d+|civil\s+suit|"
            r"pending\s+(?:suit|litigation|case|dispute|appeal)|partition\s+suit|title\s+dispute|lis\s+pendens|suit\s+claim)\b|"
            r"ದಾವೆ\s*(?:ಸಂಖ್ಯೆ|ನಂ\.?)?|ನ್ಯಾಯಾಲಯದ\s*ಪ್ರಕರಣ|मुकदमा|न्यायालय\s*प्रकरण|வழக்கு|దావా|കേസ്)"
        ),
        "Identifies active or referenced civil suits, partition disputes, lis pendens, or court proceedings requiring eCourts verification.",
    ),
    (
        "Injunction / Stay / Attachment Order",
        re.compile(
            r"(?i)(?:\b(?:injunction(?:\s+granted)?|status\s+quo|stay\s+order|attachment\s+order|caveat\s+petition|"
            r"demolition\s+notice|encroachment\s+notice|show[\-\s]cause\s+notice|court\s+order)\b|"
            r"ತಡೆಯಾಜ್ಞೆ|ನಿಷೇಧಾಜ್ಞೆ|निषेधाज्ञा|स्थगन\s*आदेश|தடை\s*உத்தரவு|స్టే\s*ఆర్డర్)"
        ),
        "Flags judicial injunction/stay/attachment orders or statutory demolition/encroachment notices.",
    ),
    (
        "Acquisition / Government Restriction Notice",
        re.compile(
            r"(?i)(?:\b(?:preliminary\s+notification|final\s+notification|land\s+acquisition|kiadb|b[\-\s]?khata\s+without\s+conversion|"
            r"gomal\s+land|kharab\s+land|ptcl\s+(?:act|restriction)|assigned\s+land|section\s+79[ab])\b|"
            r"ಭೂಸ್ವಾಧೀನ|ಅಧಿಸೂಚನೆ|ಸರ್ಕಾರಿ\s*ಜಮೀನು|भूमि\s*अधिग्रहण|सरकारी\s*भूमि)"
        ),
        "Flags potential public acquisition notifications or statutory land-use/grant restrictions requiring official verification.",
    ),
]


def classify_clauses(pages: List[PageResult]) -> List[ClauseMatch]:
    """Identify key property clauses with source page and evidence snippets."""
    clauses: List[ClauseMatch] = []
    seen = set()

    for page in pages:
        text = page.raw_text or ""
        for clause_type, pattern, explanation in CLAUSE_SPECS:
            for m in pattern.finditer(text):
                snippet = extract_clean_sentence(text, m.start(), m.end(), max_len=320)
                if not snippet:
                    continue
                key = (clause_type, page.page_number, snippet.lower())
                if key in seen:
                    continue
                seen.add(key)
                clauses.append(
                    ClauseMatch(
                        clause_id=f"cls_{uuid.uuid4().hex[:8]}",
                        clause_type=clause_type,
                        page_number=page.page_number,
                        snippet=snippet,
                        explanation=explanation,
                        confidence=0.88,
                        requires_review=True,
                    )
                )
    return clauses
