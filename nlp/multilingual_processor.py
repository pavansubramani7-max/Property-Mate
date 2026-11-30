"""Hybrid 6-language normalization (English, Kannada, Hindi, Tamil, Telugu, Malayalam)."""

from __future__ import annotations

from typing import Dict

MULTILINGUAL_LABEL_HINTS: Dict[str, str] = {
    # Kannada
    "ಮಾರಾಟಗಾರ": "Seller",
    "ಮಾರಾಟಗಾರರು": "Seller",
    "ಖರೀದಿದಾರ": "Buyer",
    "ಖರೀದಿದಾರರು": "Buyer",
    "ಸರ್ವೆ ನಂ": "Survey number",
    "ಸ.ನಂ": "Survey number",
    "ಖಾತಾ": "Khata",
    # Hindi
    "विक्रेता": "Seller",
    "क्रेता": "Buyer",
    "खरीदार": "Buyer",
    "सर्वे नंबर": "Survey number",
    "खसरा": "Survey number",
    "खाता": "Khata",
    # Tamil
    "விற்பனையாளர்": "Seller",
    "வாங்குபவர்": "Buyer",
    "சர்வே எண்": "Survey number",
    "பட்டா": "Patta / Khata",
    # Telugu
    "విక్రేత": "Seller",
    "కొనుగోలుదారు": "Buyer",
    "సర్వే నంబర్": "Survey number",
    "ఖాతా": "Khata",
    # Malayalam
    "വിൽപ്പനക്കാരൻ": "Seller",
    "വാങ്ങുന്നയാൾ": "Buyer",
    "സർവേ നമ്പർ": "Survey number",
    "തണ്ടപ്പേർ": "Khata / Thandaper",
}


def normalize_digits(text: str) -> str:
    """Convert Kannada, Devanagari, Tamil, Telugu, and Malayalam numerals to ASCII digits."""
    script_zeros = (
        ord("೦"),  # Kannada
        ord("०"),  # Devanagari (Hindi)
        ord("௦"),  # Tamil
        ord("౦"),  # Telugu
        ord("൦"),  # Malayalam
    )
    chars = []
    for ch in text:
        code = ord(ch)
        mapped = False
        for zero in script_zeros:
            if zero <= code <= zero + 9:
                chars.append(str(code - zero))
                mapped = True
                break
        if not mapped:
            chars.append(ch)
    return "".join(chars)


def detect_multilingual_hints(text: str) -> Dict[str, bool]:
    lowered = (text or "").lower()
    return {
        hint: (hint.lower() in lowered)
        for hint in MULTILINGUAL_LABEL_HINTS
        if hint.lower() in lowered
    }
