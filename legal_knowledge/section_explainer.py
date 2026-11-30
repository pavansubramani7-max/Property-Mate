"""Strict statutory section detection and plain-language explanation.

Safety rule from specification:
"The system must not invent a law or assign an Act based on a section number alone."
"""

from __future__ import annotations

import re
from typing import List, Optional

from database.models import LegalSectionMatch, PageResult
from legal_knowledge.act_reference import ACT_ALIASES, STATUTORY_PROVISIONS
from nlp.translator import translate_text

SECTION_RE = re.compile(
    r"(?i)\b(?:section|sec\.?|u/s)\s+(\d{1,3}[A-Za-z]?)\b"
)


def _detect_act_in_context(snippet: str) -> Optional[str]:
    lowered = snippet.lower()
    for alias, canonical in ACT_ALIASES.items():
        if alias in lowered:
            return canonical
    return None


def _extract_sentence_around(text: str, start_pos: int, end_pos: int) -> str:
    """Extract the enclosing sentence/clause so an Act from a prior sentence is not misattributed."""
    left_bound = max(text.rfind(".", 0, start_pos), text.rfind("\n", 0, start_pos), text.rfind(";", 0, start_pos))
    sent_start = 0 if left_bound == -1 else left_bound + 1

    right_candidates = [pos for pos in (text.find(".", end_pos), text.find("\n", end_pos), text.find(";", end_pos)) if pos != -1]
    sent_end = min(right_candidates) if right_candidates else len(text)
    return re.sub(r"\s+", " ", text[sent_start:sent_end]).strip()


def extract_and_explain_legal_sections(pages: List[PageResult]) -> List[LegalSectionMatch]:
    """Detect section numbers, look for explicit Act context, and explain without guessing."""
    results: List[LegalSectionMatch] = []
    seen = set()

    for page in pages:
        text = page.raw_text or ""
        for m in SECTION_RE.finditer(text):
            sec_num = m.group(1).strip()
            clause = _extract_sentence_around(text, m.start(), m.end())
            start = max(0, m.start() - 80)
            end = min(len(text), m.end() + 120)
            surrounding = re.sub(r"\s+", " ", text[start:end]).strip()
            canonical_act = _detect_act_in_context(clause)

            dedup_key = (sec_num.upper(), canonical_act or "UNSPECIFIED", page.page_number)
            if dedup_key in seen:
                continue
            seen.add(dedup_key)

            if canonical_act and (canonical_act, sec_num.upper()) in STATUTORY_PROVISIONS:
                entry = STATUTORY_PROVISIONS[(canonical_act, sec_num.upper())]
                ta_exp, _ = translate_text(entry["meaning"], "தமிழ் (Tamil)")
                te_exp, _ = translate_text(entry["meaning"], "తెలుగు (Telugu)")
                ml_exp, _ = translate_text(entry["meaning"], "മലയാളം (Malayalam)")
                results.append(
                    LegalSectionMatch(
                        section_number=sec_num,
                        act_name=entry["act"],
                        surrounding_text=surrounding,
                        plain_english_meaning=entry["meaning"],
                        reason_in_document=entry["reason"],
                        kannada_explanation=entry.get("kn"),
                        hindi_explanation=entry.get("hi"),
                        tamil_explanation=ta_exp,
                        telugu_explanation=te_exp,
                        malayalam_explanation=ml_exp,
                        page_number=page.page_number,
                        confidence_note="Act explicitly detected in surrounding document text.",
                    )
                )
            elif canonical_act:
                meaning_en = (
                    f"Section {sec_num} of {canonical_act.title()} is referenced here. "
                    "Detailed curated commentary for this specific section is not yet in the local knowledge base."
                )
                ta_exp, _ = translate_text(meaning_en, "தமிழ் (Tamil)")
                te_exp, _ = translate_text(meaning_en, "తెలుగు (Telugu)")
                ml_exp, _ = translate_text(meaning_en, "മലയാളം (Malayalam)")
                results.append(
                    LegalSectionMatch(
                        section_number=sec_num,
                        act_name=canonical_act.title(),
                        surrounding_text=surrounding,
                        plain_english_meaning=meaning_en,
                        reason_in_document="Referenced directly in the document clause shown above.",
                        kannada_explanation=(
                            f"ಈ ದಾಖಲೆಯಲ್ಲಿ {canonical_act.title()} ನ ಸೆಕ್ಷನ್ {sec_num} ಅನ್ನು ಉಲ್ಲೇಖಿಸಲಾಗಿದೆ. "
                            "ನಿಖರವಾದ ಕಾನೂನು ಅರ್ಥಕ್ಕಾಗಿ ವಕೀಲರೊಂದಿಗೆ ಪರಿಶೀಲಿಸಿ."
                        ),
                        hindi_explanation=(
                            f"इस दस्तावेज़ में {canonical_act.title()} की धारा {sec_num} का उल्लेख है। "
                            "सटीक कानूनी व्याख्या के लिए अधिवक्ता से परामर्श करें।"
                        ),
                        tamil_explanation=ta_exp,
                        telugu_explanation=te_exp,
                        malayalam_explanation=ml_exp,
                        page_number=page.page_number,
                        confidence_note="Act name found in context; section outside curated subset.",
                    )
                )
            else:
                # Never invent or assign an Act from a section number alone!
                bare_en = (
                    f"Section {sec_num} is mentioned, but no specific Act name appears in the "
                    "surrounding text. Property-Mate does not guess an Act from a section number alone."
                )
                ta_exp, _ = translate_text(bare_en, "தமிழ் (Tamil)")
                te_exp, _ = translate_text(bare_en, "తెలుగు (Telugu)")
                ml_exp, _ = translate_text(bare_en, "മലയാളം (Malayalam)")
                results.append(
                    LegalSectionMatch(
                        section_number=sec_num,
                        act_name=None,
                        surrounding_text=surrounding,
                        plain_english_meaning=bare_en,
                        reason_in_document="Review the full paragraph or preceding pages to identify the applicable Act.",
                        kannada_explanation=(
                            f"ಸೆಕ್ಷನ್ {sec_num} ಉಲ್ಲೇಖಿಸಲಾಗಿದೆ, ಆದರೆ ಸಂಬಂಧಿಸಿದ ಕಾಯ್ದೆಯ ಹೆಸರು ಹತ್ತಿರದ ಪಠ್ಯದಲ್ಲಿ ಸ್ಪಷ್ಟವಾಗಿಲ್ಲ."
                        ),
                        hindi_explanation=(
                            f"धारा {sec_num} का उल्लेख है, लेकिन संबंधित अधिनियम का नाम आसपास के पाठ में स्पष्ट नहीं है।"
                        ),
                        tamil_explanation=ta_exp,
                        telugu_explanation=te_exp,
                        malayalam_explanation=ml_exp,
                        page_number=page.page_number,
                        confidence_note="Act not specified near citation; review required.",
                    )
                )

    return results
