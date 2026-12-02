"""Universal text cleaning & Indic PDF glyph-spacing repair across all 6 languages (EN/KN/HI/TA/TE/ML)."""

from __future__ import annotations

import re
import unicodedata
from typing import Dict, FrozenSet, Tuple

# Impossible consecutive duplicate Indic vowel signs / anusvara / visarga / virama
_DUP_INDIC_MARKS_RE = re.compile(
    r"([\u0901-\u0903\u093E-\u094D\u0C82\u0C83\u0CBE-\u0CCD\u0B82\u0BBE-\u0BCD\u0C01-\u0C03\u0C3E-\u0C4D\u0D02\u0D03\u0D3E-\u0D4D])\1+"
)


def clean_extracted_text(text: str) -> str:
    """Normalize line endings and Unicode NFC without altering spelling or scripts."""
    normalized = unicodedata.normalize("NFC", text or "")
    normalized = _DUP_INDIC_MARKS_RE.sub(r"\1", normalized)
    normalized = normalized.replace("\r\n", "\n").replace("\r", "\n")
    normalized = re.sub(r"[ \t]+", " ", normalized)
    normalized = re.sub(r"\n{3,}", "\n\n", normalized)
    return normalized.strip()


# Per-script Unicode ranges (excluding native digits) and real standalone 1-akshara words
_INDIC_SCRIPT_SPECS: Tuple[Tuple[str, str, str, str, str, FrozenSet[str], Tuple[str, str], FrozenSet[str]], ...] = (
    # (name, word_re, letter_range, virama, anusvara, standalone_words, honorific_pair, suffix_merge)
    (
        "kn",
        r"^[\u0C80-\u0CE5\u0CF0-\u0CFF]+$",
        "\u0C85-\u0CB9",
        "\u0CCD",
        "\u0C82",
        frozenset({"ಈ", "ಆ", "ಓ", "ಏ", "ಕೋಂ", "ಶ್ರೀಮತಿ", "ಶ್ರೀಯುತ", "ಮತ್ತು", "ಹಾಗೂ", "ರ"}),
        ("ಶ್ರೀ", "ಮತಿ"),
        frozenset({
            "ರರು", "ರರ", "ಗಳು", "ಗಳ", "ವರು", "ದವರು", "ಟಗಾರರು", "ದಿದಾರರು",
            "ದಣಿ", "ದಾರರ", "ತ್ತಾರೆ", "ತ್ತದೆ", "ಲ್ಲಿ", "ನ್ನು", "ಕ್ಕೆ", "ಗೆ", "ಯನ್ನು",
        }),
    ),
    (
        "hi",
        r"^[\u0900-\u0965\u0970-\u097F]+$",
        "\u0904-\u0939",
        "\u094D",
        "\u0902",
        frozenset({
            "का", "के", "की", "को", "में", "से", "पर", "ने", "है", "हैं", "था", "थी", "थे",
            "हूँ", "हो", "यह", "वह", "ये", "वे", "जो", "सो", "तो", "भी", "ही", "या", "न",
            "दो", "एक", "और", "एवं", "व", "स्व", "श्रीमती",
        }),
        ("श्री", "मती"),
        frozenset({"कर्ता", "दाता", "ग्राही", "वाले", "दारी", "पत्र", "नाम", "संख्या"}),
    ),
    (
        "ta",
        r"^[\u0B80-\u0BE5\u0BF0-\u0BFF]+$",
        "\u0B85-\u0BB9",
        "\u0BCD",
        "\u0B82",
        frozenset({"அ", "இ", "உ", "எ", "ஒ", "ஓ", "திருமதி", "மற்றும்", "ஆகிய"}),
        ("திரு", "மதி"),
        frozenset({"பவர்", "வர்கள்", "தாரர்", "களின்", "க்கு", "இல்", "ஆன"}),
    ),
    (
        "te",
        r"^[\u0C00-\u0C65\u0C70-\u0C7F]+$",
        "\u0C05-\u0C39",
        "\u0C4D",
        "\u0C02",
        frozenset({"ఈ", "ఆ", "ఓ", "ఏ", "శ్రీమతి", "మరియు", "గారు", "కు", "లో", "పై"}),
        ("శ్రీ", "మతి"),
        frozenset({"దారు", "దారులు", "వారు", "యొక్క", "కు", "లో", "నుండి"}),
    ),
    (
        "ml",
        r"^[\u0D00-\u0D65\u0D70-\u0D7F]+$",
        "\u0D05-\u0D39",
        "\u0D4D",
        "\u0D02",
        frozenset({"ഈ", "ആ", "ഓ", "ഏ", "ശ്രീമതി", "ഒപ്പം", "ആയ", "ഉം"}),
        ("ശ്രീ", "മതി"),
        frozenset({"ക്കാരൻ", "യാൾ", "കൾ", "യുടെ", "ക്ക്", "ഇൽ", "ൽ"}),
    ),
)

_COMPILED_SPECS = [
    (
        name,
        re.compile(word_pat),
        re.compile(f"[{letter_rng}]"),
        letter_rng,
        virama,
        anusvara,
        standalone,
        hon_pair,
        suffixes,
    )
    for name, word_pat, letter_rng, virama, anusvara, standalone, hon_pair, suffixes in _INDIC_SCRIPT_SPECS
]

_KN_BROKEN_WORD_SUBS = [
    (re.compile(r"ಮಾ\s*ರಾ\s*ಟ\s*ಗಾ\s*ರ\s*ರು"), "ಮಾರಾಟಗಾರರು"),
    (re.compile(r"ಮಾ\s*ರಾ\s*ಟ\s*ಗಾ\s*ರ\s*ರ"), "ಮಾರಾಟಗಾರರ"),
    (re.compile(r"ಖ\s*ರೀ\s*ದಿ\s*ದಾ\s*ರ\s*ರು"), "ಖರೀದಿದಾರರು"),
    (re.compile(r"ಖ\s*ರೀ\s*ದಿ\s*ದಾ\s*ರ\s*ರ"), "ಖರೀದಿದಾರರ"),
    (re.compile(r"ಸಾ\s*ಕ್ಷಿ\s*ದಾ\s*ರ\s*ರು"), "ಸಾಕ್ಷಿದಾರರು"),
    (re.compile(r"ಸಾ\s*ಕ್ಷಿ\s*ದಾ\s*ರ\s*ರ"), "ಸಾಕ್ಷಿದಾರರ"),
    (re.compile(r"ದ\s*ಸ್ತಾ\s*ವೇ\s*ಜು"), "ದಸ್ತಾವೇಜು"),
    (re.compile(r"ನೋಂ\s*ದ\s*ಣಿ"), "ನೋಂದಣಿ"),
    (re.compile(r"ದಿ\s*ನಾಂ\s*ಕ"), "ದಿನಾಂಕ"),
    (re.compile(r"ಸ\s*ರ್ವೆ\s+ನಂ\s*ಬ\s*ರ್"), "ಸರ್ವೆ ನಂಬರ್"),
    (re.compile(r"ಸ\s*ರ್ವೇ\s+ನಂ\s*ಬ\s*ರ್"), "ಸರ್ವೇ ನಂಬರ್"),
    (re.compile(r"ವಿ\s*ಭಾ\s*ಗ\s+ಪ\s*ತ್ರ"), "ವಿಭಾಗ ಪತ್ರ"),
    (re.compile(r"ಕ್ರ\s*ಯ\s+ಪ\s*ತ್ರ"), "ಕ್ರಯ ಪತ್ರ"),
    (re.compile(r"ಖಾ\s*ತಾ"), "ಖಾತಾ"),
    (re.compile(r"ಪ್ರ\s*ಮಾ\s*ಣ\s*ಪ\s*ತ್ರ"), "ಪ್ರಮಾಣಪತ್ರ"),
    (re.compile(r"ನ\s*ಮೂ\s*ನೆ"), "ನಮೂನೆ"),
    (re.compile(r"ಇ-ಸ್ವ\s*ತ್ತು"), "ಇ-ಸ್ವತ್ತು"),
    (re.compile(r"ಶ್ರೀ\s+ಮ\s*ತಿ"), "ಶ್ರೀಮತಿ"),
    (re.compile(r"ತಂ\s*ದೆ"), "ತಂದೆ"),
    (re.compile(r"ದಿ\s*ವಂ\s*ಗ\s*ತ"), "ದಿವಂಗತ"),
    (re.compile(r"ಮೂ\s*ಲ\s*ತಃ"), "ಮೂಲತಃ"),
    (re.compile(r"ಹೋ\s*ಬ\s*ಳಿ"), "ಹೋಬಳಿ"),
    (re.compile(r"ತಾ\s*ಲ್ಲೂ\s*ಕು"), "ತಾಲ್ಲೂಕು"),
    (re.compile(r"ಜಿ\s*ಲ್ಲೆ"), "ಜಿಲ್ಲೆ"),
    (re.compile(r"ಉಪ\s*ನೋಂ\s*ದ\s*ಣಿ"), "ಉಪನೋಂದಣಿ"),
    (re.compile(r"ನೋಂ\s*ದ\s*ಣಾ\s*ಧಿ\s*ಕಾ\s*ರಿ"), "ನೋಂದಣಾಧಿಕಾರಿ"),
]

_ANY_INDIC_RE = re.compile(r"[\u0900-\u097F\u0B80-\u0BFF\u0C00-\u0C7F\u0C80-\u0CFF\u0D00-\u0D7F]")


def _count_indic_aksharas(tok: str, base_re: re.Pattern[str], virama: str) -> int:
    base = 0
    i = 0
    n = len(tok)
    while i < n:
        if base_re.match(tok[i]):
            base += 1
            while i + 2 < n and tok[i + 1] == virama and base_re.match(tok[i + 2]):
                i += 2
        i += 1
    return base


def _repair_script_line(line: str, spec) -> str:
    name, word_re, has_letter_re, letter_rng, virama, anusvara, standalone, hon_pair, suffixes = spec
    base_re = re.compile(f"[{letter_rng}]")
    hon_a, hon_b = hon_pair

    tokens = line.split(" ")
    script_tokens = [t for t in tokens if has_letter_re.search(t)]
    if len(script_tokens) >= 3:
        one_ak = sum(
            1
            for t in script_tokens
            if _count_indic_aksharas(t, base_re, virama) <= 1
            and t not in standalone
            and t not in hon_pair
            and not re.search(r"[.,;:()\[\]/\-]", t)
        )
        if one_ak >= 2 and (one_ak / len(script_tokens)) >= 0.25:
            out: list[str] = []
            i = 0
            while i < len(tokens):
                cur = tokens[i]
                if not cur:
                    i += 1
                    continue
                if i + 1 < len(tokens):
                    nxt = tokens[i + 1]
                    nxt_bare = re.sub(r"[.,;:!?)]+$", "", nxt)
                    if word_re.match(cur) and word_re.match(nxt_bare):
                        cur_ak = _count_indic_aksharas(cur, base_re, virama)
                        nxt_ak = _count_indic_aksharas(nxt_bare, base_re, virama)
                        if cur in standalone:
                            pass
                        elif cur in hon_pair and not (cur == hon_a and nxt_bare == hon_b):
                            pass
                        elif cur == hon_a and nxt_bare == hon_b:
                            out.append(cur + nxt)
                            i += 2
                            continue
                        elif nxt_bare in hon_pair:
                            # Never merge a preceding fragment forward into an honorific (श्री / ಶ್ರೀ / திரு / శ్రీ / ശ്രീ)
                            # Instead, if `cur` is a 2+ akshara stem and `nxt` wasn't merged, leave honorific separate
                            pass
                        elif (
                            cur_ak <= 1
                            or (name == "kn" and cur.endswith(anusvara) and cur not in {"ಕೋಂ", "ನಂ", "ಸಂ"})
                            or (nxt_ak <= 1 and nxt_bare.endswith(virama))
                            or nxt_bare in suffixes
                        ):
                            tokens[i + 1] = cur + nxt
                            i += 1
                            continue
                        elif nxt_ak <= 1 and nxt_bare not in standalone and (
                            i + 2 >= len(tokens)
                            or tokens[i + 2] in hon_pair
                            or not word_re.match(re.sub(r"[.,;:!?)]+$", "", tokens[i + 2]))
                        ):
                            tokens[i + 1] = cur + nxt
                            i += 1
                            continue
                out.append(cur)
                i += 1
            line = " ".join(out)
            if hon_a and hon_b:
                line = line.replace(f"{hon_a} {hon_b}", f"{hon_a}{hon_b}")

    if name == "kn" and has_letter_re.search(line):
        for pat, repl in _KN_BROKEN_WORD_SUBS:
            line = pat.sub(repl, line)
    return line


def repair_indic_pdf_spacing(text: str) -> str:
    """Heal broken mid-word syllable spaces and duplicate combining marks from PDF glyph extraction."""
    if not text:
        return ""
    cleaned = _DUP_INDIC_MARKS_RE.sub(r"\1", unicodedata.normalize("NFC", text))
    cleaned = cleaned.replace("\u200b", "")
    if not _ANY_INDIC_RE.search(cleaned):
        return cleaned
    out_lines: list[str] = []
    for ln in cleaned.splitlines():
        if _ANY_INDIC_RE.search(ln):
            for spec in _COMPILED_SPECS:
                if spec[2].search(ln):
                    ln = _repair_script_line(ln, spec)
        out_lines.append(ln)
    return "\n".join(out_lines)


def reflow_pdf_paragraphs(text: str) -> str:
    """Join accidental soft line-wraps in extracted PDF text while preserving headings & lists."""
    lines = (text or "").splitlines()
    if not lines:
        return ""
    rebuilt: list[str] = []
    buf = ""
    heading_re = re.compile(r"^(?:\d+[\.\)]\s|[•\-*]\s|[A-Z][A-Za-z\s/]{2,30}:|\[|Page\s+\d+)")
    for raw_ln in lines:
        ln = raw_ln.strip()
        if not ln:
            if buf:
                rebuilt.append(buf)
                buf = ""
            continue
        if not buf:
            buf = ln
            continue
        if heading_re.match(ln) or buf.endswith((".", ":", ";", "|", "]", ")")):
            rebuilt.append(buf)
            buf = ln
        elif buf.endswith("-"):
            # Preserve hyphen in wrapped codes/registration numbers (e.g. KNG-1-04829-2023-\n24)
            if re.search(r"[A-Za-z0-9]-$", buf) and re.match(r"^[0-9A-Za-z]+", ln):
                buf += ln
            else:
                buf = buf[:-1] + ln
        else:
            buf += " " + ln
    if buf:
        rebuilt.append(buf)
    return "\n".join(rebuilt)


_OCR_NOISE_ARTIFACT_RE = re.compile(r"[|~^_`¢§°]+")
_OCR_MULTI_PUNCT_RE = re.compile(r"(?:\.{4,}|-{3,}|={3,}|_{3,})")
_OCR_WRAP_HYPHEN_RE = re.compile(r"(?<=[A-Za-z])-\s*\n\s*(?=[A-Za-z])")
_OCR_DOMAIN_FIXES: Tuple[Tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\b(?:5|S)a[l1]e\s+(?:0|O|D)ee(?:d|c|l)\b", re.IGNORECASE), "Sale Deed"),
    (re.compile(r"\b(?:0|O)eed\b", re.IGNORECASE), "Deed"),
    (re.compile(r"\b(?:5|S)urve(?:y|v)\b", re.IGNORECASE), "Survey"),
    (re.compile(r"\bSy\.?\s*N[0o]\.?", re.IGNORECASE), "Sy. No."),
    (re.compile(r"\bKh(?:a|4)t(?:a|4)\b", re.IGNORECASE), "Khata"),
    (re.compile(r"\bEncumbr[a@]nce\b", re.IGNORECASE), "Encumbrance"),
    (re.compile(r"\bCert[i1l]f[i1l]cate\b", re.IGNORECASE), "Certificate"),
    (re.compile(r"\bReg[i1l]str[a@]t[i1l][o0]n\b", re.IGNORECASE), "Registration"),
    (re.compile(r"\bP[a@]rt[i1l]t[i1l][o0]n\b", re.IGNORECASE), "Partition"),
    (re.compile(r"\bM[o0]rtg[a@]ge\b", re.IGNORECASE), "Mortgage"),
    (re.compile(r"\b(?:R5|Rs)\.?\s*(?=[0-9])", re.IGNORECASE), "Rs. "),
)


def normalize_ocr_noise(text: str) -> str:
    """Repair common scan/OCR noise and Indic spacing for internal ML classification & matching."""
    if not text:
        return ""
    cleaned = repair_indic_pdf_spacing(text)
    cleaned = _OCR_WRAP_HYPHEN_RE.sub("", cleaned)
    cleaned = _OCR_MULTI_PUNCT_RE.sub(" ", cleaned)
    cleaned = _OCR_NOISE_ARTIFACT_RE.sub(" ", cleaned)
    for pat, repl in _OCR_DOMAIN_FIXES:
        cleaned = pat.sub(repl, cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()
