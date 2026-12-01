"""Named Entity Recognition (NER) for Indian property documents (EN / KN / HI).

Supports labelled forms, English legal deed prose, Kannada deed/Khata/RTC/EC
prose (e.g. ಮಾರಾಟಗಾರರಾದ ಶ್ರೀ ..., ಖರೀದಿದಾರರಾದ ..., ಬರೆಸಿಕೊಟ್ಟವರು, ಬರೆಸಿಕೊಂಡವರು,
ತಂದೆ/ಬಿನ್/ಕೋಂ/ಪತ್ನಿ/ವಯಸ್ಸು/ವಾಸ), and Hindi prose.

Original extracted spelling is always preserved verbatim.
"""

from __future__ import annotations

import re
import uuid
from typing import List, Optional, Tuple

from database.models import BoundingBox, ExtractedEntity, PageResult, StatusIndicator
from nlp.text_cleaner import repair_indic_pdf_spacing

_NON_PERSON_PHRASES = {
    "the vendor",
    "the seller",
    "the buyer",
    "the purchaser",
    "the vendee",
    "the donor",
    "the donee",
    "the releasor",
    "the releasee",
    "the executant",
    "the claimant",
    "the first party",
    "the second party",
    "schedule property",
    "the schedule property",
    "above named",
    "witnesses",
    "witness",
    "nil",
    "none",
    "na",
    "n/a",
    "ಮಾರಾಟಗಾರರು",
    "ಖರೀದಿದಾರರು",
    "ಸಾಕ್ಷಿಗಳು",
    "ಬರೆಸಿಕೊಟ್ಟವರು",
    "ಬರೆಸಿಕೊಂಡವರು",
    "ಬರೆದುಕೊಟ್ಟವರು",
    "ಬರೆದುಕೊಂಡವರು",
    "ಪ್ರಥಮ ಪಕ್ಷ",
    "ದ್ವಿತೀಯ ಪಕ್ಷ",
    "ಕ್ರಯಕ್ಕೆ ಕೊಡುವವರು",
    "ಕ್ರಯಕ್ಕೆ ಪಡೆಯುವವರು",
    "ಕ್ರಯದಾರರು",
    "ವಿಕ್ರಯದಾರರು",
    "ರು",
    "ರ",
    "ಗಳು",
    "ದವರು",
    "ಅವರು",
    "ಇವರು",
    "विक्रेता",
    "क्रेता",
    "गवाह",
}

# Explicit colon/dash labelled patterns across all 6 supported languages (EN / KN / HI / TA / TE / ML)
EXPLICIT_PATTERNS: List[Tuple[str, re.Pattern[str]]] = [
    (
        "Seller",
        re.compile(
            r"(?im)^[^\S\n]*(?:[0-9೧-೯०-९௦-௯౦-౯൦-൯]+[\.\)]\s*)?(?:seller|vendor|executant(?:\(s\))?|name\s+of\s+executant|first\s+party|donor|"
            r"transferor|assignor|mortgagor|borrower|"
            r"releasor|ಮಾರಾಟಗಾರ(?:ರು|ರ\s+ಹೆಸರು)?|ಕ್ರಯಕ್ಕೆ\s+ಕೊಡುವವರು|ಮಾರುವವರು|ಮಾರಾಟ\s+ಮಾಡುವವರು|"
            r"ವಿಕ್ರಯದಾರ(?:ರು)?|ವಿಕ್ರೇತ(?:ರು)?|ಬರೆಸಿಕೊಟ್ಟವರು|ಬರೆದುಕೊಟ್ಟವರು|ದಾನಿ|ದಾನ\s+ಕೊಡುವವರು|"
            r"ಬಿಡುಗಡೆದಾರ(?:ರು)?|ಹಕ್ಕು\s+ಬಿಡುಗಡೆದಾರ(?:ರು)?|"
            r"[1೧]ನೇ\s*ಪಾರ್ಟಿ|ಪ್ರಥಮ\s+ಪಕ್ಷ(?:ದವರು)?|"
            r"विक्रेता(?:\s+का\s+नाम)?|प्रथम\s+पक्ष(?:कार)?|दानकर्ता|निष्पादक|"
            r"விற்பனையாளர்|எழுதிக்கொடுப்பவர்|விற்பவர்|முதல்\s+தரப்பு|தானம்\s+கொடுப்பவர்|"
            r"విక్రేత|అమ్మకందారు|మొదటి\s+పక్షం|వ్రాసియిచ్చువారు|దాత|"
            r"വിൽപ്പനക്കാരൻ|വില്പനക്കാരൻ|എഴുതിക്കൊടുക്കുന്നയാൾ|ഒന്നാം\s+കക്ഷി|ദാതാവ്)"
            r"(?:[\s/]+(?:seller|vendor|executant(?:\(s\))?|first\s+party|transferor|donor|owner|name))?[ \t]*[:\-]+\s*([^\n]{2,140})"
        ),
    ),
    (
        "Buyer",
        re.compile(
            r"(?im)^[^\S\n]*(?:[0-9೧-೯०-९௦-௯౦-౯൦-൯]+[\.\)]\s*)?(?:buyer(?:\s+reference)?|purchaser|purchased\s+by|vendee|claimant(?:\(s\))?|second\s+party|donee|"
            r"transferee|assignee|allottee|mortgagee|lender|"
            r"releasee|deponent|declarant|certificate\s+holder|"
            r"ಖರೀದಿದಾರ(?:ರು|ರ\s+ಹೆಸರು)?|ಖರೀದಿಸಿದವರು|ಕೊಳ್ಳುವವರು|ಕ್ರಯದಾರ(?:ರು)?|ಕ್ರಯಗಾರ(?:ರು)?|"
            r"ಕ್ರಯಕ್ಕೆ\s+(?:ಪಡೆಯುವವರು|ತೆಗೆದುಕೊಳ್ಳುವವರು)|ಬರೆಸಿಕೊಂಡವರು|ಬರೆದುಕೊಂಡವರು|ದಾನಗ್ರಹಿ|ದಾನ\s+ಪಡೆಯುವವರು|"
            r"ಹಕ್ಕು\s+ಪಡೆಯುವವರು|[2೨]ನೇ\s*ಪಾರ್ಟಿ|ದ್ವಿತೀಯ\s+ಪಕ್ಷ(?:ದವರು)?|"
            r"क्रेता(?:\s+का\s+नाम)?|खरीदार|द्वितीय\s+पक्ष(?:कार)?|दानग्राही|दावेदार|"
            r"வாங்குபவர்|எழுதிவாங்குபவர்|கிரயம்\s+பெறுபவர்|இரண்டாம்\s+தரப்பு|தானம்\s+பெறுபவர்|"
            r"కొనుగోలుదారు(?:డు)?|రెండవ\s+పక్షం|వ్రాసిపుచ్చుకొనువారు|గ్రహీత|"
            r"വാങ്ങുന്നയാൾ|എഴുതിവാങ്ങുന്നയാൾ|രണ്ടാം\s+കക്ഷി|സ്വീകർത്താവ്)"
            r"(?:[\s/]+(?:buyer|purchaser|vendee|claimant(?:\(s\))?|second\s+party|transferee|allottee|owner|name))?[ \t]*[:\-]+\s*([^\n]{2,140})"
        ),
    ),
    (
        "Buyer",
        re.compile(
            r"(?im)^[^\S\n]*(?:[0-9೧-೯०-९௦-௯౦-౯൦-൯]+[\.\)]\s*)?(?:name\s+of\s+(?:the\s+)?owner|owner(?:'s)?\s+name|khatedar|kathedar|anubhavadar|"
            r"assessment\s+in\s+the\s+name\s+of|ಮಾಲೀಕರ\s+ಹೆಸರು|ಸ್ವತ್ತಿನ\s+ಮಾಲೀಕ(?:ರು|ರ\s+ಹೆಸರು)|"
            r"(?:ಹಾಲಿ\s+)?ಖಾತೆದಾರ(?:ರ\s+ಹೆಸರು|ರು)?|ಹಕ್ಕುದಾರ(?:ರ\s+ಹೆಸರು|ರು)?|ಅನುಭವದಾರ(?:ರ\s+ಹೆಸರು|ರು)?|"
            r"ಭೂ\s*ಮಾಲೀಕರು|ಅರ್ಜಿದಾರ(?:ರು|ರ\s+ಹೆಸರು)?|ಪ್ರಮಾಣಿಕ(?:ರು|ರ\s+ಹೆಸರು)?|"
            r"स्वामी\s+का\s+नाम|खातेदार|भूस्वामी|आवेदक|"
            r"உரிமையாளர்(?:\s+பெயர்)?|பட்டாதாரர்|விண்ணப்பதாரர்|"
            r"యజమాని(?:\s+పేరు)?|పట్టాదారు|హక్కుదారు|"
            r"ഉടമസ്ഥൻ|കൈവശക്കാരൻ|അപേക്ഷകൻ)(?:[ \t]*[:\-]+\s*|[ \t\n]+(?=(?:ಶ್ರೀ|श्री|திரு|శ్రీ|ശ്രീ|Sri|Smt|Mr|Mrs)))([^\n]{2,140})"
        ),
    ),
    (
        "Previous owner",
        re.compile(
            r"(?im)^[^\S\n]*(?:[0-9೧-೯०-९௦-௯౦-౯൦-൯]+[\.\)]\s*)?(?:previous\s+owner|prior\s+owner|predecessor\s+in\s+title|acquired\s+from|"
            r"ಹಿಂದಿನ\s+ಮಾಲೀಕ(?:ರು|ರ\s+ಹೆಸರು)?|ಹಿಂದಿನ\s+ಖಾತೆದಾರ(?:ರ\s+ಹೆಸರು|ರು)?|ಮೂಲ\s+ಮಾಲೀಕ(?:ರು|ರ\s+ಹೆಸರು)?|"
            r"ಪೂರ್ವ\s+ಮಾಲೀಕ(?:ರು)?|ಪೂರ್ವಾರ್ಜಿತ\s+ಮಾಲೀಕ(?:ರು)?|"
            r"पूर्व\s+स्वामी|पिछले\s+मालिक|"
            r"முந்தைய\s+உரிமையாளர்|முன்னாள்\s+உரிமையாளர்|"
            r"మునుపటి\s+యజమాని|పూర్వపు\s+యజమాని|"
            r"മുമ്പത്തെ\s+ഉടമ|പൂർവ്വ\s+ഉടമ)(?:[ \t]*[:\-]+\s*|[ \t\n]+(?=(?:ಶ್ರೀ|श्री|திரு|శ్రీ|ശ്രീ|Sri|Smt|Mr|Mrs)))([^\n]{2,140})"
        ),
    ),
    (
        "Witness",
        re.compile(
            r"(?im)^[^\S\n]*(?:[0-9೧-೯०-९௦-௯౦-౯൦-൯]+[\.\)]\s*)?(?:witness(?:es)?(?:\s*\d+)?|ಸಾಕ್ಷಿ(?:ದಾರರು|ಗಳು|ಗಳ\s+ಹೆಸರು)?(?:\s*[0-9೧-೯]+)?|"
            r"गवाह(?:ान)?(?:\s*[0-9०-९]+)?|साक्षी(?:\s*[0-9०-९]+)?|"
            r"சாட்சி(?:கள்)?(?:\s*[0-9௦-௯]+)?|"
            r"సాక్షి|సాక్షులు(?:\s*[0-9౦-౯]+)?|"
            r"സാക്ഷി(?:കൾ)?(?:\s*[0-9൦-൯]+)?)[ \t]*[:\-]+[ \t]*([^\n]{2,120})"
        ),
    ),
    (
        "Khata number",
        re.compile(
            r"(?im)(?:(?:e-?|a-?|b-?)?khata\s*(?:no\.?|number|id)|khatha\s*(?:no\.?|number)|pid\s*(?:no\.?|number)|"
            r"assessment\s*(?:no\.?|number)|(?:ಇ-?|ಎ-?|ಬಿ-?)?ಖಾತಾ\s*(?:ಸಂಖ್ಯೆ|ನಂ\.?)|"
            r"ಆಸ್ತಿ\s*(?:ಸಂಖ್ಯೆ|ಗುರುತಿನ\s*ಸಂಖ್ಯೆ)|ಪಿ\.ಐ\.ಡಿ\.?\s*(?:ಸಂಖ್ಯೆ|ನಂ\.?)?|"
            r"खाता\s*(?:संख्या|नं\.?))(?:\s*\([^)\n]{2,35}\))?[ \t]*[:\-]?[ \t\n]*([A-Za-z0-9/\-\u0C80-\u0CFF\u0900-\u097F]{2,40}(?:\s*/\s*[A-Za-z0-9/\-\u0C80-\u0CFF]+)?(?:\s*\([A-Za-z0-9/\-]{2,30}\))?)"
        ),
    ),
    (
        "Registration number",
        re.compile(
            r"(?im)(?<!\w)(?:certificate\s*(?:no\.?|number)|registration\s*(?:no\.?|number)|"
            r"registered\s+as\s+(?:document|doc\.?)\s*(?:no\.?|number)?|sale\s+deed\s*(?:no\.?|number)|"
            r"(?:document|doc\.?)\s*(?:no\.?|number)|notary\s+(?:book|reg\.?)\s*(?:no\.?|number)|"
            r"ಪ್ರಮಾಣಪತ್ರ\s*ಉಲ್ಲೇಖ\s*(?:ಸಂಖ್ಯೆ|ನಂ\.?)|ಉಲ್ಲೇಖ\s*(?:ಸಂಖ್ಯೆ|ನಂ\.?)|"
            r"ನೋಂದಣಿ\s*(?:ಸಂಖ್ಯೆ|ನಂ\.?)|ದಸ್ತಾವೇಜು\s*(?:ಸಂಖ್ಯೆ|ನಂ\.?)|ಪತ್ರ\s*ಸಂಖ್ಯೆ|ಪ್ರಮಾಣಪತ್ರ\s*(?:ಸಂಖ್ಯೆ|ನಂ\.?)|"
            r"पंजीकरण\s*(?:संख्या|नं\.?))[ \t]*[:\-]?[ \t]*([A-Z0-9][A-Za-z0-9/\-]{3,45})"
        ),
    ),
    (
        "Registration date",
        re.compile(
            r"(?im)(?:registration\s*date|date\s+of\s+registration|registered\s+on|"
            r"ನೋಂದಣಿ\s*ದಿನಾಂಕ|पंजीकरण\s*तिथि|பதிவு\s*தேதி|నమోదు\s*తేదీ)[ \t]*[:\-]?[ \t]*"
            r"([0-9೦-೯०-९௦-௯౦-౯]{1,2}[-/\.][0-9೦-೯०-९௦-௯౦-౯]{1,2}[-/\.][0-9೦-೯०-९௦-௯౦-౯]{2,4}|"
            r"[0-9೦-೯०-९௦-௯౦-౯]{4}[-/][0-9೦-೯०-९௦-௯౦-౯]{1,2}[-/][0-9೦-೯०-९௦-௯౦-౯]{1,2}|"
            r"\d{1,2}(?:st|nd|rd|th)?\s+(?:day\s+of\s+)?[A-Za-z]{3,9}[,\s]+\d{4})"
        ),
    ),
    (
        "Document date",
        re.compile(
            r"(?im)(?:document\s*date|issue\s*date|date\s+of\s+execution|executed\s+on|deed\s+dated|certificate\s+dated|dated|"
            r"ದಸ್ತಾವೇಜು\s*ದಿನಾಂಕ|ದಿನಾಂಕ|दस्तावेज़\s*तिथि|दिनांक)[ \t]*[:\-]?[ \t]*"
            r"([0-9೦-೯०-९௦-௯౦-౯]{1,2}[-/\.][0-9೦-೯०-९௦-௯౦-౯]{1,2}[-/\.][0-9೦-೯०-९௦-௯౦-౯]{2,4}|"
            r"[0-9೦-೯०-९௦-௯౦-౯]{4}[-/][0-9೦-೯०-९௦-௯౦-౯]{1,2}[-/][0-9೦-೯०-९௦-௯౦-౯]{1,2}|"
            r"\d{1,2}(?:st|nd|rd|th)?\s+(?:day\s+of\s+)?[A-Za-z]{3,9}[,\s]+\d{4})"
        ),
    ),
    (
        "Sub-registrar office",
        re.compile(
            r"(?im)(?<![A-Za-z\-])(?:sub[\-\s]?registrar(?:\s+office)?|office\s+of\s+the\s+sub[\-\s]?registrar|\bsro\b(?=[ \t]*[:\-])|"
            r"ಉಪ[\-\s]?ನೋಂದಣಿ\s*ಕಚೇರಿ|ಸಬ್[\-\s]?ರಿಜಿಸ್ಟ್ರಾರ್\s*ಕಚೇರಿ|उप[\-\s]?पंजीयक\s*कार्यालय)[ \t]*[:\-]?[ \t]*([^\n,;]{3,90})"
        ),
    ),
    (
        "Village",
        re.compile(
            r"(?im)\b(?:village|ಗ್ರಾಮ|ग्राम|கிராமம்|గ్రామం|വില്ലേജ്)[ \t]*[:\-][ \t]*([^\n,;]{2,60})"
        ),
    ),
    (
        "Taluk",
        re.compile(
            r"(?im)\b(?:taluk|taluka|tehsil|hobli|ತಾಲ್ಲೂಕು|ತಾಲೂಕು|ಹೋಬಳಿ|तहसील|तालुका|வட்டம்|మండలం|താലൂക്ക്)[ \t]*[:\-][ \t]*([^\n,;]{2,60})"
        ),
    ),
    (
        "District",
        re.compile(
            r"(?im)\b(?:district|ಜಿಲ್ಲೆ|जिला|மாவட்டம்|జిల్లా|ജില്ല)[ \t]*[:\-][ \t]*(?!\s*\d{5,6}\b)([^\n,;]{2,60})"
        ),
    ),
    (
        "Property extent",
        re.compile(
            r"(?im)(?:property\s+extent|total\s+extent|total\s+area|area|measuring|measurement|extent|stated\s+extent|ಒಟ್ಟು\s+ವಿಸ್ತೀರ್ಣ|ವಿಸ್ತೀರ್ಣ)[ \t]*[:\-\n]?[ \t]*(?:of\s+)?"
            r"([0-9೦-೯०-९,]+\.?[0-9೦-೯०-९]*\s*(?:acres?(?:\s+[0-9೦-೯.]+\s+guntas?)?|ಎಕರೆ(?:\s+[0-9೦-೯.]+\s+ಗುಂಟೆ)?|guntas?|ಗುಂಟೆ|cents?|hectares?|sq\.?\s*ft\.?|sq\.?\s*m\.?|square\s+feet|ಚದರ\s*ಅಡಿ|ಚ\.ಅಡಿ)"
            r"(?:\s*\([0-9೦-೯०-९,]+\.?[0-9೦-೯०-९]*\s*(?:sq\.?\s*ft\.?|square\s+feet|ಚದರ\s*ಅಡಿ)\))?|"
            r"[0-9೦-೯०-९.]+\s*(?:ft\.?|feet|ಅಡಿ|m)?\s*[xX×]\s*[0-9೦-೯०-९.]+\s*(?:ft\.?|feet|ಅಡಿ|m)?)"
        ),
    ),
    (
        "Sale consideration",
        re.compile(
            r"(?im)(?:sale\s+consideration|consideration\s+amount|total\s+consideration|market\s+value|"
            r"ಕ್ರಯದ\s+ಮೊತ್ತ|ಕ್ರಯದ\s+ಮೌಲ್ಯ|ಕ್ರಯ\s+ಮೌಲ್ಯ|ಮಾರಾಟ\s+ಮೌಲ್ಯ|ಪ್ರತಿಫಲ\s+ಮೊತ್ತ|ಮಾರಾಟ\s+ಬೆಲೆ|"
            r"ಪೂರ್ಣ\s+ಕ್ರಯದ\s+ಪ್ರತಿಫಲ(?:ವನ್ನು)?|ಒಟ್ಟು|विक्रय\s+प्रतिफल)[ \t]*(?:of|:|\-|ರೂ\.?)?[ \t\n]*"
            r"((?:Rs\.?|INR|₹|ರೂ\.?)\s*[0-9೦-೯०-९,]{4,}(?:\.\d{1,2})?(?:/-)?)"
        ),
    ),
    (
        "Property location",
        re.compile(
            r"(?im)(?:(?:property\s+location|situated\s+at|situated\s+in|village\s*/\s*locality|location|property\s+address|"
            r"ಆಸ್ತಿಯ\s+ಸ್ಥಳ(?:\s+ಮತ್ತು\s+ವಿಳಾಸ)?|ಆಸ್ತಿ\s+ವಿಳಾಸ)(?:[ \t]*[:\-][ \t]*|[ \t]*\n[ \t]*)|"
            r"(?:^[^\S\n]*|\|\s*)(?:address|location|ಸ್ಥಳ|ವಿಳಾಸ|पता|स्थान)[ \t]*[:\-][ \t]*)"
            r"(?!\s*(?:ಸಾಕ್ಷಿದಾರರ|signature|____))([^\n|]{3,160})"
        ),
    ),
    (
        "Property ID",
        re.compile(
            r"(?im)(?:property\s*(?:id|identification\s*(?:no\.?|number))|e-?swathu\s*id|pid\s*(?:no\.?|number|id)?|"
            r"ulpin|bhoomi\s*id|ಆಸ್ತಿ\s*ಗುರುತಿನ\s*ಸಂಖ್ಯೆ|ಇ-ಸ್ವತ್ತು\s*(?:ಸಂಖ್ಯೆ|ಐಡಿ)|"
            r"संपत्ति\s*(?:आईडी|पहचान\s*संख्या)|சொத்து\s*(?:அடையாள\s*எண்|ஐடி)|"
            r"ఆస్తి\s*గుర్తింపు\s*సంఖ్య|വസ്തു\s*ഐഡി)(?:\s*\([^)\n]{2,45}\))?[ \t]*[:\-]?[ \t\n]*([A-Z0-9][A-Za-z0-9/\-]{5,35})"
        ),
    ),
    (
        "Conversion order",
        re.compile(
            r"(?im)(?:conversion\s*order\s*(?:no\.?|number)?|dc\s*conversion\s*(?:no\.?|number)?|"
            r"ಭೂಪರಿವರ್ತನೆ\s*ಆದೇಶ\s*(?:ಸಂಖ್ಯೆ|ನಂ\.?)?|परिवर्तन\s*आदेश\s*(?:संख्या|नं\.?)?)[ \t]*[:\-]?[ \t\n]*"
            r"([A-Z0-9][A-Za-z0-9/()\-]{4,45})"
        ),
    ),
]

# Natural legal prose patterns (EN + Kannada + Hindi)
PROSE_PARTY_PATTERNS: List[Tuple[str, re.Pattern[str]]] = [
    # English: BETWEEN Sri Ramesh Kumar, S/o ... (hereinafter called the VENDOR)
    (
        "Seller",
        re.compile(
            r"(?is)(?:between|by)\s+(?:Sri\.?|Shri\.?|Smt\.?|Mr\.?|Mrs\.?|Ms\.?|Dr\.?)?\s*"
            r"([A-Z][A-Za-z.\s]{2,55}?)"
            r"(?=(?:,\s*(?:S/o|D/o|W/o|C/o|aged|son\s+of|daughter\s+of|wife\s+of|residing)|"
            r"\s*\(?\s*hereinafter\s+(?:called|referred\s+to)\s+as\s+(?:the\s+)?['\"]?(?:vendor|seller|first\s+party|donor|releasor|executant)))"
        ),
    ),
    # English: AND Smt. Anita Sharma, W/o ... (hereinafter called the PURCHASER)
    (
        "Buyer",
        re.compile(
            r"(?is)(?:\band\b|in\s+favour\s+of)\s+(?:Sri\.?|Shri\.?|Smt\.?|Mr\.?|Mrs\.?|Ms\.?|Dr\.?)?\s*"
            r"([A-Z][A-Za-z.\s]{2,55}?)"
            r"(?=(?:,\s*(?:S/o|D/o|W/o|C/o|aged|son\s+of|daughter\s+of|wife\s+of|residing)|"
            r"\s*\(?\s*hereinafter\s+(?:called|referred\s+to)\s+as\s+(?:the\s+)?['\"]?(?:purchaser|buyer|vendee|second\s+party|donee|releasee|claimant)))"
        ),
    ),
    (
        "Seller",
        re.compile(
            r"(?i)\b(?:executed|sold|conveyed|transferred)\s+by\s+(?:Sri\.?|Shri\.?|Smt\.?|Mr\.?|Mrs\.?|Ms\.?|Dr\.?)?\s*"
            r"([A-Z][A-Za-z.\s]{2,50}?)(?=\s*(?:,|S/o|D/o|W/o|aged|residing|in\s+favour\s+of|\bto\s+(?:Sri|Shri|Smt|Mr|Mrs|Ms|Dr|M/s|[A-Z][a-z]+)|\())"
        ),
    ),
    (
        "Buyer",
        re.compile(
            r"(?i)\b(?:in\s+favour\s+of|(?:executed|sold|conveyed|transferred)\s+by\s+[^\n]{3,90}?\s+to)\s+"
            r"(?:Sri\.?|Shri\.?|Smt\.?|Mr\.?|Mrs\.?|Ms\.?|Dr\.?)?\s*"
            r"([A-Z][A-Za-z.\s]{2,50}?)(?=\s*(?:,|S/o|D/o|W/o|aged|residing|for\s+a\s+sale|\bfor\s+(?:Rs\.?|INR|₹)|\(|herein))"
        ),
    ),
    # English table / stacked block header: "Seller / Vendor:\nSri Ramesh Kumar" or "Buyer / Purchaser\nSmt. Anita Sharma"
    (
        "Seller",
        re.compile(
            r"(?im)^[^\S\n]*(?:[0-9]+\.\s*)?(?:seller|vendor|first\s+party|executant|transferor)(?:[\s/]+(?:seller|vendor|first\s+party|name))?\s*[:\-]?\s*\n+"
            r"\s*(?:Sri\.?|Shri\.?|Smt\.?|Mr\.?|Mrs\.?|Ms\.?|Dr\.?)?\s*([A-Z][A-Za-z.\s]{2,60}?)"
            r"(?=\s*(?:,|\(|S/o|D/o|W/o|C/o|son\s+of|daughter\s+of|wife\s+of|aged|residing|\n|$))"
        ),
    ),
    (
        "Buyer",
        re.compile(
            r"(?im)^[^\S\n]*(?:[0-9]+\.\s*)?(?:buyer|purchaser|vendee|second\s+party|claimant|transferee)(?:[\s/]+(?:buyer|purchaser|second\s+party|name))?\s*[:\-]?\s*\n+"
            r"\s*(?:Sri\.?|Shri\.?|Smt\.?|Mr\.?|Mrs\.?|Ms\.?|Dr\.?)?\s*([A-Z][A-Za-z.\s]{2,60}?)"
            r"(?=\s*(?:,|\(|S/o|D/o|W/o|C/o|son\s+of|daughter\s+of|wife\s+of|aged|residing|\n|$))"
        ),
    ),
    (
        "Buyer",
        re.compile(
            r"(?im)^[^\S\n]*I,\s+(?:Sri\.?|Shri\.?|Smt\.?|Mr\.?|Mrs\.?|Ms\.?|Dr\.?)?\s*"
            r"([A-Z][A-Za-z.\s]{2,55}?)"
            r"(?=\s*(?:,\s*(?:S/o|D/o|W/o|C/o|son\s+of|daughter\s+of|wife\s+of|aged|residing)|\())"
        ),
    ),
    (
        "Previous owner",
        re.compile(
            r"(?i)(?:purchased|acquired|inherited|derived\s+title|obtained)\s+"
            r"(?:(?:the\s+)?(?:same|property|schedule\s+property|said\s+property|land|site|house|flat)\s+)?from\s+"
            r"(?:(?:its|the)\s+previous\s+owner\s+)?(?:Sri\.?|Shri\.?|Smt\.?|Mr\.?|Mrs\.?|Ms\.?|Dr\.?|Late)?\s*"
            r"([A-Z][A-Za-z.\s\n]{2,65}?)(?=\s*(?:,|vide|under|through|by|dated|for\s+a|\(|S/o|W/o|D/o))"
        ),
    ),
    (
        "Witness",
        re.compile(
            r"(?im)(?:identified\s+by\s*(?:\([^)]+\))?|sworn\s+(?:to\s+)?and\s+signed\s+before\s+me)\s*[:\-]?\s*\n?\s*"
            r"(?:Sri\.?|Shri\.?|Smt\.?|Mr\.?|Mrs\.?|Dr\.?)?\s*([A-Z][A-Za-z.\s]{2,55}?)(?=\s*(?:,|Advocate|Notary|\(|\n))"
        ),
    ),
    (
        "Previous owner",
        re.compile(
            r"(?i)(?:originally|previously)\s+(?:belonged\s+to|owned\s+by)\s+"
            r"(?:Sri\.?|Shri\.?|Smt\.?|Mr\.?|Mrs\.?|Ms\.?|Dr\.?|Late)?\s*"
            r"([A-Z][A-Za-z.\s]{2,50}?)(?=\s*(?:,|vide|under|who|dated|\n))"
        ),
    ),
    # Kannada header-then-next-line party block:
    # "೧. ಮಾರಾಟಗಾರರು (ಕ್ರಯಕ್ಕೆ ಕೊಡುವವರು / VENDOR)\nಶ್ರೀ ಕೆ. ಎಸ್. ನಾರಾಯಣಮೂರ್ತಿ, ತಂದೆ ..."
    (
        "Seller",
        re.compile(
            r"(?im)^[^\S\n]*(?:[0-9೧-೯]+[\.\)]\s*)?(?:ಮಾರಾಟಗಾರರು|ಕ್ರಯಕ್ಕೆ\s+ಕೊಡುವವರು|ಬರೆಸಿಕೊಟ್ಟವರು|ಬರೆದುಕೊಟ್ಟವರು|1ನೇ\s*ಪಾರ್ಟಿ|೧ನೇ\s*ಪಾರ್ಟಿ)[^\n]{0,60}\n+"
            r"\s*(?:(?:ಶ್ರೀಯುತ|ಶ್ರೀಮತಿ\.?|ಶ್ರೀ\.?|ಕುಮಾರಿ|ಡಾ\.?)\s+)?([A-Za-z\u0C80-\u0CFF.\s]{2,75}?)"
            r"(?=\s*(?:,|\(|ತಂದೆ|ಗಂಡ|ಪತ್ನಿ|ಧರ್ಮಪತ್ನಿ|ಮಗ|ಮಗಳು|ಪುತ್ರ|ಪುತ್ರಿ|ಬಿನ್|ಕೋಂ|ವಯಸ್ಸು|ಪ್ರಾಯ|ವಾಸ|\n))"
        ),
    ),
    (
        "Buyer",
        re.compile(
            r"(?im)^[^\S\n]*(?:[0-9೧-೯]+[\.\)]\s*)?(?:ಖರೀದಿದಾರರು|ಕ್ರಯಕ್ಕೆ\s+(?:ಪಡೆಯುವವರು|ತೆಗೆದುಕೊಳ್ಳುವವರು)|ಬರೆಸಿಕೊಂಡವರು|ಬರೆದುಕೊಂಡವರು|2ನೇ\s*ಪಾರ್ಟಿ|೨ನೇ\s*ಪಾರ್ಟಿ)[^\n]{0,60}\n+"
            r"\s*(?:(?:ಶ್ರೀಯುತ|ಶ್ರೀಮತಿ\.?|ಶ್ರೀ\.?|ಕುಮಾರಿ|ಡಾ\.?)\s+)?([A-Za-z\u0C80-\u0CFF.\s]{2,75}?)"
            r"(?=\s*(?:,|\(|ತಂದೆ|ಗಂಡ|ಪತ್ನಿ|ಧರ್ಮಪತ್ನಿ|ಮಗ|ಮಗಳು|ಪುತ್ರ|ಪುತ್ರಿ|ಬಿನ್|ಕೋಂ|ವಯಸ್ಸು|ಪ್ರಾಯ|ವಾಸ|\n))"
        ),
    ),
    # Kannada Affidavit Deponent & E-Khata current owner:
    (
        "Buyer",
        re.compile(
            r"(?:ನಾನು,?\s+|ಪ್ರಮಾಣಪತ್ರದಾರ(?:ಳಾದ|ರಾದ)\s+|ತೆರಿಗೆ\s+ವಹಿಯಲ್ಲಿ\s+)"
            r"(?:ಶ್ರೀಯುತ\s+|ಶ್ರೀಮತಿ\.?\s+|ಶ್ರೀ\.?\s+|ಕುಮಾರಿ\s+)([A-Za-z\u0C80-\u0CFF.\s]{2,65}?)"
            r"(?=\s*(?:,|\(|ಕೋಂ|ತಂದೆ|ಗಂಡ|ಪತ್ನಿ|ಮಗ|ಮಗಳು|ವಯಸ್ಸು|ಅವರ\s+ಹೆಸರನ್ನು|\n))"
        ),
    ),
    # Kannada Advocate / Notary Attestation:
    (
        "Witness",
        re.compile(
            r"(?:ಗುರುತಿಸಿದವರು\s*(?:\([^)]+\))?|ನನ್ನ\s+ಸಮಕ್ಷಮದಲ್ಲಿ\s+ಪ್ರಮಾಣೀಕರಿಸಿ\s+ಸಹಿ\s+ಮಾಡಲಾಗಿದೆ|ಕರಡು\s+ತಯಾರಿಸಿದವರು)\s*[:\-]\s*\n?\s*"
            r"(?:ಶ್ರೀಯುತ\s+|ಶ್ರೀಮತಿ\.?\s+|ಶ್ರೀ\.?\s+)?([A-Za-z\u0C80-\u0CFF.\s]{2,65}?)"
            r"(?=\s*(?:,|\(|ವಕೀಲರು|ನೋಟರಿ|ನಂ\.|\n|$))"
        ),
    ),
    # Kannada prose: require '-ರಾದ' OR an honorific (ಶ್ರೀ/ಶ್ರೀಮತಿ/...) so normal clauses like
    # "ಮಾರಾಟಗಾರರು ದೃಢೀಕರಿಸಿರುತ್ತಾರೆ" are never mistaken for party names
    (
        "Seller",
        re.compile(
            r"(?:(?:ಮಾರಾಟಗಾರರಾದ|ಕ್ರಯಕ್ಕೆ\s+ಕೊಡುವವರಾದ|ವಿಕ್ರಯದಾರರಾದ|ಬರೆಸಿಕೊಟ್ಟವರಾದ|ಬರೆದುಕೊಟ್ಟವರಾದ|ಪ್ರಥಮ\s+ಪಕ್ಷದವರಾದ)\s*(?:[:\-]+\s*)?"
            r"(?:(?:ಶ್ರೀಯುತ|ಶ್ರೀಮತಿ\.?|ಶ್ರೀ\.?|ಕುಮಾರಿ|ಡಾ\.?)\s+)?|"
            r"(?:ಮಾರಾಟಗಾರ(?:ರಾದ|ರು)(?!\u0C80-\u0CFF)|ಕ್ರಯಕ್ಕೆ\s+ಕೊಡುವವ(?:ರಾದ|ರು)|ವಿಕ್ರಯದಾರ(?:ರಾದ|ರು)?|ಬರೆಸಿಕೊಟ್ಟವ(?:ರಾದ|ರು)|ಬರೆದುಕೊಟ್ಟವ(?:ರಾದ|ರು)|ದಾನಿ(?:ಗಳಾದ)?|ಬಿಡುಗಡೆದಾರ(?:ರಾದ|ರು)?)\s*(?:[:\-]+\s*)?"
            r"(?:ಶ್ರೀಯುತ|ಶ್ರೀಮತಿ\.?|ಶ್ರೀ\.?|ಕುಮಾರಿ|ಡಾ\.?)\s+)([A-Za-z\u0C80-\u0CFF.\s]{2,75}?)"
            r"(?=\s*(?:,|\(|ತಂದೆ|ಗಂಡ|ಪತ್ನಿ|ಧರ್ಮಪತ್ನಿ|ಮಗ|ಮಗಳು|ಪುತ್ರ|ಪುತ್ರಿ|ಬಿನ್|ಕೋಂ|ಸ/ಆಫ್|ಬಿ/ಆಫ್|ವೈ/ಆಫ್|ಡಾ/ಆಫ್|S/o|W/o|D/o|"
            r"ವಯಸ್ಸು|ಪ್ರಾಯ|ವರ್ಷ|ವಾಸ|ಸಾಕಿನ್|ನಿವಾಸಿ|ರವರು|ರವರ|ಇವರು|ಇವರಿಗೆ|ಇವರಿಂದ|ಅವರು|ಅವರಿಗೆ|ಅವರ|\n))"
        ),
    ),
    # Kannada prose (single or multi-line bio): ಶ್ರೀ <Name>, ತಂದೆ/ಬಿನ್/ಕೋಂ/ಮಗ/ಪತ್ನಿ ... (ಮಾರಾಟಗಾರರು / 1ನೇ ಪಾರ್ಟಿ / ಬರೆಸಿಕೊಟ್ಟವರು)
    (
        "Seller",
        re.compile(
            r"(?:ಶ್ರೀಯುತ\s+|ಶ್ರೀಮತಿ\.?\s+|ಶ್ರೀ\.?\s+|ಕುಮಾರಿ\s+|ಡಾ\.?\s+)([A-Za-z\u0C80-\u0CFF.\s]{2,65}?)"
            r"(?:,|\s)+(?:ತಂದೆ|ಗಂಡ|ಪತ್ನಿ|ಧರ್ಮಪತ್ನಿ|ಮಗ|ಮಗಳು|ಪುತ್ರ|ಪುತ್ರಿ|ಬಿನ್|ಕೋಂ|ಸ/ಆಫ್|ಬಿ/ಆಫ್|ವಯಸ್ಸು|ಪ್ರಾಯ|S/o|W/o|D/o)"
            r"[\s\S]{0,280}?(?:ಮಾರಾಟಗಾರ|ಕ್ರಯಕ್ಕೆ\s+ಕೊಡುವ|ವಿಕ್ರಯದಾರ|ಬರೆಸಿಕೊಟ್ಟ|ಬರೆದುಕೊಟ್ಟ|[1೧]ನೇ\s*ಪಾರ್ಟಿ|ಪ್ರಥಮ\s+ಪಕ್ಷ|ದಾನಿ|ಬಿಡುಗಡೆದಾರ)"
        ),
    ),
    # Kannada prose: require '-ರಾದ' OR an honorific (ಶ್ರೀ/ಶ್ರೀಮತಿ/...) so normal clauses are never matched
    (
        "Buyer",
        re.compile(
            r"(?:(?:ಖರೀದಿದಾರರಾದ|ಕ್ರಯದಾರರಾದ|ಕ್ರಯಕ್ಕೆ\s+(?:ಪಡೆಯುವವರಾದ|ತೆಗೆದುಕೊಳ್ಳುವವರಾದ)|ಬರೆಸಿಕೊಂಡವರಾದ|ಬರೆದುಕೊಂಡವರಾದ|ದ್ವಿತೀಯ\s+ಪಕ್ಷದವರಾದ)\s*(?:[:\-]+\s*)?"
            r"(?:(?:ಶ್ರೀಯುತ|ಶ್ರೀಮತಿ\.?|ಶ್ರೀ\.?|ಕುಮಾರಿ|ಡಾ\.?)\s+)?|"
            r"(?:ಖರೀದಿದಾರ(?:ರಾದ|ರು)(?!\u0C80-\u0CFF)|ಕ್ರಯದಾರ(?:ರಾದ|ರು)?|ಕ್ರಯಕ್ಕೆ\s+(?:ಪಡೆಯುವವ(?:ರಾದ|ರು)|ತೆಗೆದುಕೊಳ್ಳುವವ(?:ರಾದ|ರು))|ಬರೆಸಿಕೊಂಡವ(?:ರಾದ|ರು)|ಬರೆದುಕೊಂಡವ(?:ರಾದ|ರು)|ದಾನಗ್ರಹಿ(?:ಗಳಾದ)?)\s*(?:[:\-]+\s*)?"
            r"(?:ಶ್ರೀಯುತ|ಶ್ರೀಮತಿ\.?|ಶ್ರೀ\.?|ಕುಮಾರಿ|ಡಾ\.?)\s+)([A-Za-z\u0C80-\u0CFF.\s]{2,75}?)"
            r"(?=\s*(?:,|\(|ತಂದೆ|ಗಂಡ|ಪತ್ನಿ|ಧರ್ಮಪತ್ನಿ|ಮಗ|ಮಗಳು|ಪುತ್ರ|ಪುತ್ರಿ|ಬಿನ್|ಕೋಂ|ಸ/ಆಫ್|ಬಿ/ಆಫ್|ವೈ/ಆಫ್|ಡಾ/ಆಫ್|S/o|W/o|D/o|"
            r"ವಯಸ್ಸು|ಪ್ರಾಯ|ವರ್ಷ|ವಾಸ|ಸಾಕಿನ್|ನಿವಾಸಿ|ರವರು|ರವರ|ಇವರು|ಇವರಿಗೆ|ಇವರಿಂದ|ಅವರು|ಅವರಿಗೆ|ಅವರ|\n))"
        ),
    ),
    # Kannada prose (single or multi-line bio): ಶ್ರೀ <Name>, ತಂದೆ/ಬಿನ್/ಕೋಂ/ಮಗ/ಪತ್ನಿ ... (ಖರೀದಿದಾರರು / 2ನೇ ಪಾರ್ಟಿ / ಬರೆಸಿಕೊಂಡವರು)
    (
        "Buyer",
        re.compile(
            r"(?:ಶ್ರೀಯುತ\s+|ಶ್ರೀಮತಿ\.?\s+|ಶ್ರೀ\.?\s+|ಕುಮಾರಿ\s+|ಡಾ\.?\s+)([A-Za-z\u0C80-\u0CFF.\s]{2,65}?)"
            r"(?:,|\s)+(?:ತಂದೆ|ಗಂಡ|ಪತ್ನಿ|ಧರ್ಮಪತ್ನಿ|ಮಗ|ಮಗಳು|ಪುತ್ರ|ಪುತ್ರಿ|ಬಿನ್|ಕೋಂ|ಸ/ಆಫ್|ಬಿ/ಆಫ್|ವಯಸ್ಸು|ಪ್ರಾಯ|S/o|W/o|D/o)"
            r"[\s\S]{0,280}?(?:ಖರೀದಿದಾರ|ಕ್ರಯದಾರ|ಕ್ರಯಕ್ಕೆ\s+(?:ಪಡೆಯುವ|ತೆಗೆದುಕೊಳ್ಳುವ)|ಬರೆಸಿಕೊಂಡ|ಬರೆದುಕೊಂಡ|[2೨]ನೇ\s*ಪಾರ್ಟಿ|ದ್ವಿತೀಯ\s+ಪಕ್ಷ|ದಾನಗ್ರಹಿ)"
        ),
    ),
    # Kannada previous owner: "ಮೂಲತಃ ಶ್ರೀ ... ಅವರಿಗೆ ಸೇರಿದ್ದು", "ದಿವಂಗತ ಶ್ರೀ ... ಅವರು ... ಖರೀದಿಸಿ", "ಹಿಂದಿನ ಮಾಲೀಕರಾದ ಶ್ರೀ ..."
    (
        "Previous owner",
        re.compile(
            r"(?:ಹಿಂದಿನ\s+ಮಾಲೀಕ(?:ರಾದ|ರು)?|ಮೂಲ\s+ಮಾಲೀಕ(?:ರಾದ|ರು)?|ಪೂರ್ವ\s+ಮಾಲೀಕ(?:ರಾದ|ರು)?|ಮೂಲತಃ)\s*(?:[:\-]+\s*)?"
            r"(?:(?:ಶ್ರೀಯುತ|ಶ್ರೀಮತಿ\.?|ಶ್ರೀ\.?|ಕುಮಾರಿ|ದಿವಂಗತ)\s+)?([A-Za-z\u0C80-\u0CFF.\s]{2,65}?)"
            r"(?=\s*(?:,|\(|ತಂದೆ|ಬಿನ್|ಕೋಂ|ಮಗ|ಮಗಳು|ರವರಿಂದ|ಅವರಿಂದ|ರವರು|ಅವರಿಗೆ|ಅವರು))"
        ),
    ),
    (
        "Previous owner",
        re.compile(
            r"(?:ತಂದೆಯವರಾದ|ಪೂರ್ವಜರಾದ)?\s*ದಿವಂಗತ\s+(?:ಶ್ರೀ\.?\s+|ಶ್ರೀಮತಿ\.?\s+)?([A-Za-z\u0C80-\u0CFF.\s]{2,60}?)\s+(?:ಅವರು|ರವರು)[\s\S]{0,140}?(?:ಖರೀದಿಸಿ|ಪಡೆದು)"
        ),
    ),
    (
        "Previous owner",
        re.compile(
            r"(?:ಶ್ರೀಯುತ|ಶ್ರೀಮತಿ\.?|ಶ್ರೀ\.?|ದಿವಂಗತ)\s+([A-Za-z\u0C80-\u0CFF.\s]{2,60}?)\s*(?:ರವರಿಂದ|ಇವರಿಂದ|ಅವರಿಂದ)\s*(?:ಖರೀದಿಸಿದ|ಪಡೆದ|ಬಂದ|ಕ್ರಯಕ್ಕೆ\s+ಪಡೆದ)"
        ),
    ),
    # Hindi prose (single & multi-line) — longer honorific श्रीमती before श्री
    (
        "Seller",
        re.compile(
            r"(?:विक्रेता|प्रथम\s+पक्ष(?:कार)?|निष्पादक|दानकर्ता)\s*(?:[:\-]+\s*)?(?:श्रीमती|श्री|सुश्री)?\s*([A-Za-z\u0900-\u097F.\s]{2,70}?)"
            r"(?=\s*(?:,|\(|पुत्र|पुत्री|पत्नी|आयु|उम्र|निवासी|को|द्वारा|\n))"
        ),
    ),
    (
        "Seller",
        re.compile(
            r"(?:श्रीमती|श्री|सुश्री)\s+([A-Za-z\u0900-\u097F.\s]{2,65}?)"
            r"(?:,|\s)+(?:पुत्र|पुत्री|पत्नी|आयु|उम्र)[\s\S]{0,200}?(?:\(\s*(?:इन्हें|जिन्हें)[^\n]{0,30}?)?(?:विक्रेता|प्रथम\s+पक्ष|निष्पादक|दानकर्ता)"
        ),
    ),
    (
        "Buyer",
        re.compile(
            r"(?:(?<![\u0900-\u097F])क्रेता|खरीदार|द्वितीय\s+पक्ष(?:कार)?|दानग्राही|दावेदार)\s*(?:[:\-]+\s*)?(?:श्रीमती|श्री|सुश्री)?\s*([A-Za-z\u0900-\u097F.\s]{2,70}?)"
            r"(?=\s*(?:,|\(|पुत्र|पुत्री|पत्नी|आयु|उम्र|निवासी|को|द्वारा|\n))"
        ),
    ),
    (
        "Buyer",
        re.compile(
            r"(?:श्रीमती|श्री|सुश्री)\s+([A-Za-z\u0900-\u097F.\s]{2,65}?)"
            r"(?:,|\s)+(?:पुत्र|पुत्री|पत्नी|आयु|उम्र)[\s\S]{0,200}?(?:\(\s*(?:इन्हें|जिन्हें)[^\n]{0,30}?)?(?:(?<![\u0900-\u097F])क्रेता|खरीदार|द्वितीय\s+पक्ष|दानग्राही)"
        ),
    ),
    (
        "Previous owner",
        re.compile(
            r"(?:पूर्व\s+स्वामी|पिछले\s+मालिक)\s*(?:[:\-]+\s*)?(?:श्रीमती|श्री|स्व\.)?\s*([A-Za-z\u0900-\u097F.\s]{2,65}?)"
            r"(?=\s*(?:,|\(|पुत्र|पुत्री|से|निवासी|\n))"
        ),
    ),
    # Tamil prose (single & multi-line) — திருமதி before திரு
    (
        "Seller",
        re.compile(
            r"(?:விற்பனையாளர்|எழுதிக்கொடுப்பவர்|விற்பவர்|முதல்\s+தரப்பு|தானம்\s+கொடுப்பவர்)\s*(?:ஆன\s*)?(?:[:\-]+\s*)?"
            r"(?:திருமதி\.?|திரு\.?|செல்வி\.?)?\s*([A-Za-z\u0B80-\u0BFF.\s]{2,75}?)"
            r"(?=\s*(?:,|\(|தந்தை|கணவர்|மகன்|மகள்|த/பெ|க/பெ|வயது|வசிக்கும்|அவர்கள்|\n))"
        ),
    ),
    (
        "Seller",
        re.compile(
            r"(?:திருமதி\.?|திரு\.?|செல்வி\.?)\s+([A-Za-z\u0B80-\u0BFF.\s]{2,65}?)"
            r"(?:,|\s)+(?:தந்தை|கணவர்|மகன்|மகள்|த/பெ|க/பெ|வயது)[\s\S]{0,220}?(?:விற்பனையாளர்|எழுதிக்கொடுப்பவர்|விற்பவர்|முதல்\s+தரப்பு|தானம்\s+கொடுப்பவர்)"
        ),
    ),
    (
        "Buyer",
        re.compile(
            r"(?:வாங்குபவர்|எழுதிவாங்குபவர்|கிரயம்\s+பெறுபவர்|இரண்டாம்\s+தரப்பு|தானம்\s+பெறுபவர்)\s*(?:ஆன\s*)?(?:[:\-]+\s*)?"
            r"(?:திருமதி\.?|திரு\.?|செல்வி\.?)?\s*([A-Za-z\u0B80-\u0BFF.\s]{2,75}?)"
            r"(?=\s*(?:,|\(|தந்தை|கணவர்|மகன்|மகள்|த/பெ|க/பெ|வயது|வசிக்கும்|அவர்கள்|\n))"
        ),
    ),
    (
        "Buyer",
        re.compile(
            r"(?:திருமதி\.?|திரு\.?|செல்வி\.?)\s+([A-Za-z\u0B80-\u0BFF.\s]{2,65}?)"
            r"(?:,|\s)+(?:தந்தை|கணவர்|மகன்|மகள்|த/பெ|க/பெ|வயது)[\s\S]{0,220}?(?:வாங்குபவர்|எழுதிவாங்குபவர்|கிரயம்\s+பெறுபவர்|இரண்டாம்\s+தரப்பு|தானம்\s+பெறுபவர்)"
        ),
    ),
    (
        "Previous owner",
        re.compile(
            r"(?:முந்தைய\s+உரிமையாளர்|முன்னாள்\s+உரிமையாளர்)\s*(?:ஆன\s*)?(?:[:\-]+\s*)?(?:திருமதி\.?|திரு\.?)?\s*([A-Za-z\u0B80-\u0BFF.\s]{2,65}?)"
            r"(?=\s*(?:,|\(|இடமிருந்து|அவர்களிடமிருந்து|\n))"
        ),
    ),
    # Telugu prose (single & multi-line) — require whitespace or dot after శ్రీమతి/శ్రీ so శ్రీనివాస is never truncated
    (
        "Seller",
        re.compile(
            r"(?:విక్రేత|అమ్మకందారు|మొదటి\s+పక్షం|వ్రాసియిచ్చువారు|దాత)\s*(?:అయిన\s*)?(?:[:\-]+\s*)?"
            r"(?:(?:శ్రీమతి\.?|శ్రీ\.)\s*|(?:శ్రీమతి|శ్రీ)\s+)?([A-Za-z\u0C00-\u0C7F.\s]{2,75}?)"
            r"(?=\s*(?:,|\(|తండ్రి|భర్త|కుమారుడు|కుమార్తె|వయస్సు|నివాసి|గారు|\n))"
        ),
    ),
    (
        "Seller",
        re.compile(
            r"(?:శ్రీమతి\.?\s+|శ్రీ\.?\s+)([A-Za-z\u0C00-\u0C7F.\s]{2,65}?)"
            r"(?:,|\s)+(?:తండ్రి|భర్త|కుమారుడు|కుమార్తె|వయస్సు)[\s\S]{0,220}?(?:విక్రేత|అమ్మకందారు|మొదటి\s+పక్షం|వ్రాసియిచ్చువారు|దాత)"
        ),
    ),
    (
        "Buyer",
        re.compile(
            r"(?:కొనుగోలుదారు(?:డు)?|రెండవ\s+పక్షం|వ్రాసిపుచ్చుకొనువారు|గ్రహీత)\s*(?:అయిన\s*)?(?:[:\-]+\s*)?"
            r"(?:(?:శ్రీమతి\.?|శ్రీ\.)\s*|(?:శ్రీమతి|శ్రీ)\s+)?([A-Za-z\u0C00-\u0C7F.\s]{2,75}?)"
            r"(?=\s*(?:,|\(|తండ్రి|భర్త|కుమారుడు|కుమార్తె|వయస్సు|నివాసి|గారు|\n))"
        ),
    ),
    (
        "Buyer",
        re.compile(
            r"(?:శ్రీమతి\.?\s+|శ్రీ\.?\s+)([A-Za-z\u0C00-\u0C7F.\s]{2,65}?)"
            r"(?:,|\s)+(?:తండ్రి|భర్త|కుమారుడు|కుమార్తె|వయస్సు)[\s\S]{0,220}?(?:కొనుగోలుదారు|రెండవ\s+పక్షం|వ్రాసిపుచ్చుకొనువారు|గ్రహీత)"
        ),
    ),
    (
        "Previous owner",
        re.compile(
            r"(?:మునుపటి\s+యజమాని|పూర్వపు\s+యజమాని)\s*(?:[:\-]+\s*)?(?:(?:శ్రీమతి\.?|శ్రీ\.)\s*|(?:శ్రీమతి|శ్రీ)\s+)?([A-Za-z\u0C00-\u0C7F.\s]{2,65}?)"
            r"(?=\s*(?:,|\(|గారి\s+నుండి|నుండి|\n))"
        ),
    ),
    # Malayalam prose (single & multi-line) — ശ്രീമതി before ശ്രീ
    (
        "Seller",
        re.compile(
            r"(?:വിൽപ്പനക്കാരൻ|വില്പനക്കാരൻ|എഴുതിക്കൊടുക്കുന്നയാൾ|ഒന്നാം\s+കക്ഷി|ദാതാവ്)\s*(?:ആയ\s*)?(?:[:\-]+\s*)?"
            r"(?:ശ്രീമതി\.?|ശ്രീ\.?)?\s*([A-Za-z\u0D00-\u0D7F.\s]{2,75}?)"
            r"(?=\s*(?:,|\(|പിതാവ്|ഭർത്താവ്|മകൻ|മകൾ|വയസ്സ്|താമസം|\n))"
        ),
    ),
    (
        "Seller",
        re.compile(
            r"(?:ശ്രീമതി\.?|ശ്രീ\.?)\s+([A-Za-z\u0D00-\u0D7F.\s]{2,65}?)"
            r"(?:,|\s)+(?:പിതാവ്|ഭർത്താവ്|മകൻ|മകൾ|വയസ്സ്)[\s\S]{0,220}?(?:വിൽപ്പനക്കാരൻ|വില്പനക്കാരൻ|എഴുതിക്കൊടുക്കുന്നയാൾ|ഒന്നാം\s+കക്ഷി|ദാതാവ്)"
        ),
    ),
    (
        "Buyer",
        re.compile(
            r"(?:വാങ്ങുന്നയാൾ|എഴുതിവാങ്ങുന്നയാൾ|രണ്ടാം\s+കക്ഷി|സ്വീകർത്താവ്)\s*(?:ആയ\s*)?(?:[:\-]+\s*)?"
            r"(?:ശ്രീമതി\.?|ശ്രീ\.?)?\s*([A-Za-z\u0D00-\u0D7F.\s]{2,75}?)"
            r"(?=\s*(?:,|\(|പിതാവ്|ഭർത്താവ്|മകൻ|മകൾ|വയസ്സ്|താമസം|\n))"
        ),
    ),
    (
        "Buyer",
        re.compile(
            r"(?:ശ്രീമതി\.?|ശ്രീ\.?)\s+([A-Za-z\u0D00-\u0D7F.\s]{2,65}?)"
            r"(?:,|\s)+(?:പിതാവ്|ഭർത്താവ്|മകൻ|മകൾ|വയസ്സ്)[\s\S]{0,220}?(?:വാങ്ങുന്നയാൾ|എഴുതിവാങ്ങുന്നയാൾ|രണ്ടാം\s+കക്ഷി|സ്വീകർത്താവ്)"
        ),
    ),
    (
        "Previous owner",
        re.compile(
            r"(?:മുമ്പത്തെ\s+ഉടമ|പൂർവ്വ\s+ഉടമ)\s*(?:[:\-]+\s*)?(?:ശ്രീമതി\.?|ശ്രീ\.?)?\s*([A-Za-z\u0D00-\u0D7F.\s]{2,65}?)"
            r"(?=\s*(?:,|\(|ൽ\s+നിന്നും|നിന്നും|\n))"
        ),
    ),
    # Role tag after name on same line across all 6 scripts: "Ramesh Kumar (Seller)" / "ರಮೇಶ್ ಕುಮಾರ್ (ಮಾರಾಟಗಾರರು)"
    (
        "Seller",
        re.compile(
            r"(?im)^[^\S\n]*(?:Sri\.?|Shri\.?|Smt\.?|Mr\.?|Mrs\.?|Ms\.?|Dr\.?|ಶ್ರೀಯುತ|ಶ್ರೀಮತಿ\.?|ಶ್ರೀ\.?|श्री|श्रीमती|திரு\.?|திருமதி\.?|శ్రీ|శ్రీమతి|ശ്രീ\.?|ശ്രീമതി\.?)?\s*"
            r"([A-Za-z\u0C80-\u0CFF\u0900-\u097F\u0B80-\u0BFF\u0C00-\u0C7F\u0D00-\u0D7F.\s]{2,55}?)\s*"
            r"(?:\(\s*(?:Seller|Vendor|Executant|Donor|Releasor|First\s+Party|ಮಾರಾಟಗಾರ(?:ರು)?|ಬರೆಸಿಕೊಟ್ಟವರು|ಬರೆದುಕೊಟ್ಟವರು|विक्रेता|விற்பனையாளர்|విక్రేత|വിൽപ്പനക്കാരൻ)\s*\))"
        ),
    ),
    (
        "Buyer",
        re.compile(
            r"(?im)^[^\S\n]*(?:Sri\.?|Shri\.?|Smt\.?|Mr\.?|Mrs\.?|Ms\.?|Dr\.?|ಶ್ರೀಯುತ|ಶ್ರೀಮತಿ\.?|ಶ್ರೀ\.?|श्री|श्रीमती|திரு\.?|திருமதி\.?|శ్రీ|శ్రీమతి|ശ്രീ\.?|ശ്രീമതി\.?)?\s*"
            r"([A-Za-z\u0C80-\u0CFF\u0900-\u097F\u0B80-\u0BFF\u0C00-\u0C7F\u0D00-\u0D7F.\s]{2,55}?)\s*"
            r"(?:\(\s*(?:Buyer|Purchaser|Vendee|Claimant|Donee|Releasee|Second\s+Party|ಖರೀದಿದಾರ(?:ರು)?|ಬರೆಸಿಕೊಂಡವರು|ಬರೆದುಕೊಂಡವರು|क्रेता|खरीदार|வாங்குபவர்|కొనుగోలుదారు|വാങ്ങുന്നയാൾ)\s*\))"
        ),
    ),
]

_ALL_6_SCRIPTS = r"A-Za-z\u0C80-\u0CFF\u0900-\u097F\u0B80-\u0BFF\u0C00-\u0C7F\u0D00-\u0D7F"

INLINE_ROLE_RE: List[Tuple[str, re.Pattern[str]]] = [
    (
        "Seller",
        re.compile(
            rf"(?i)(?<![A-Za-z\u0900-\u097F])(?:seller|vendor|executant|ಮಾರಾಟಗಾರ(?:ರಾದ|ರು)?|ವಿಕ್ರಯದಾರ(?:ರಾದ|ರು)?|ಬರೆಸಿಕೊಟ್ಟವ(?:ರಾದ|ರು)|ಬರೆದುಕೊಟ್ಟವ(?:ರಾದ|ರು)|ದಾನಿ|विक्रेता|விற்பனையாளர்|எழுதிக்கொடுப்பவர்|విక్రేత|വിൽപ്പനക്കാരൻ|വില്പനക്കാരൻ)[ \t]*[:\-]+[ \t]*"
            rf"([{_ALL_6_SCRIPTS}.\s]{{2,65}}?)(?=\s*(?:,|;|\n|\||\band\b|acquired|S/o|W/o|D/o|aged|residing|ತಂದೆ|ಗಂಡ|ಪತ್ನಿ|ಧರ್ಮಪತ್ನಿ|ಮಗ|ಮಗಳು|ಬಿನ್|ಕೋಂ|ವಯಸ್ಸು|ಪ್ರಾಯ|ವಾಸ|ನಿವಾಸಿ|ರವರು|ಇವರು|ಅವರು|पुत्र|पत्नी|आयु|निवासी|தந்தை|கணவர்|மகன்|மகள்|வயது|తండ్రి|భర్త|వయస్సు|గారు|പിതാവ്|ഭർത്താവ്|വയസ്സ്))"
        ),
    ),
    (
        "Buyer",
        re.compile(
            rf"(?i)(?<![A-Za-z\u0900-\u097F])(?:buyer|purchaser|vendee|claimant|ಖರೀದಿದಾರ(?:ರಾದ|ರು)?|ಖರೀದಿಸಿದವ(?:ರಾದ|ರು)|ಕ್ರಯದಾರ(?:ರಾದ|ರು)?|ಬರೆಸಿಕೊಂಡವ(?:ರಾದ|ರು)|ಬರೆದುಕೊಂಡವ(?:ರಾದ|ರು)|ದಾನಗ್ರಹಿ|(?<![\u0900-\u097F])क्रेता|खरीदार|வாங்குபவர்|எழுதிவாங்குபவர்|కొనుగోలుదారు(?:డు)?|വാങ്ങുന്നയാൾ|എഴുതിവാങ്ങുന്നയാൾ)[ \t]*[:\-]+[ \t]*"
            rf"([{_ALL_6_SCRIPTS}.\s]{{2,65}}?)(?=\s*(?:,|;|\n|\||\band\b|S/o|W/o|D/o|aged|residing|ತಂದೆ|ಗಂಡ|ಪತ್ನಿ|ಧರ್ಮಪತ್ನಿ|ಮಗ|ಮಗಳು|ಬಿನ್|ಕೋಂ|ವಯಸ್ಸು|ಪ್ರಾಯ|ವಾಸ|ನಿವಾಸಿ|ರವರು|ಇವರು|ಅವರು|पुत्र|पत्नी|आयु|निवासी|தந்தை|கணவர்|மகன்|மகள்|வயது|తండ్రి|భర్త|వయస్సు|గారు|പിതാവ്|ഭർത്താവ്|വയസ്സ്))"
        ),
    ),
    (
        "Previous owner",
        re.compile(
            rf"(?i)(?:previous\s+owner|prior\s+owner|ಹಿಂದಿನ\s+ಮಾಲೀಕ(?:ರಾದ|ರು)|ಹಿಂದಿನ\s+ಖಾತೆದಾರ(?:ರ\s+ಹೆಸರು|ರು)?[ \t]*[:\-]|ಮೂಲ\s+ಮಾಲೀಕ(?:ರಾದ|ರು)?|ಪೂರ್ವ\s+ಮಾಲೀಕ(?:ರಾದ|ರು)?|पूर्व\s+स्वामी|முந்தைய\s+உரிமையாளர்|మునుపటి\s+యజమాని|മുമ്പത്തെ\s+ഉടമ)[ \t]*[:\-]?[ \t]*"
            rf"([{_ALL_6_SCRIPTS}.\s]{{2,65}}?)(?=\s*(?:,|;|\n|\||\band\b|S/o|W/o|D/o|aged|who|vide|ತಂದೆ|ಬಿನ್|ಕೋಂ|ಮಗ|ಮಗಳು|ರವರು|ರವರಿಂದ|ಅವರಿಂದ|पुत्र|से|இடமிருந்து|గారి|ൽ))"
        ),
    ),
]

BOUNDARY_RE = re.compile(
    r"(?im)(?:^[ \t]*(?:ಚಕ್ಕುಬಂದಿ\s*[—:\-–]+\s*|ಗಡಿ\s*[—:\-–]+\s*|bounded\s+(?:on\s+the\s+)?|on\s+the\s+)?|\|\s*|;\s*|on\s+the\s+|bounded\s+on\s+the\s+)"
    r"(North|South|East|West|ಉತ್ತರಕ್ಕೆ|ಉತ್ತರ|ದಕ್ಷಿಣಕ್ಕೆ|ದಕ್ಷಿಣ|ಪೂರ್ವಕ್ಕೆ|ಪೂರ್ವ|ಪಶ್ಚಿಮಕ್ಕೆ|ಪಶ್ಚಿಮ|"
    r"उत्तर|दक्षिण|पूर्व|पश्चिम|கிழக்கு|மேற்கு|வடக்கு|தெற்கு|తూర్పు|పడమర|ఉత్తరం|దక్షిణం|കിഴക്ക്|പടിഞ്ഞാറ്|വടക്ക്|തെക്ക്)"
    r"(?:\s*\([^)\n]{2,25}\)|\s+by)?(?:[ \t]*[:\-][ \t]*|[ \t]*\n[ \t]*)"
    r"([^\n;|]{2,95}?)(?=\s*(?:\||;|$|\n|\b(?:North|South|East|West)\s*[:\-]))"
)

VILLAGE_PROSE_RE = re.compile(
    r"(?i)\b(?:situated\s+at|situated\s+in|village[,/\s]+hobli[,/\s]+taluk[ \t\n:]*)\s*"
    r"([A-Za-z\s]{2,45}?)\s+Village,\s*([A-Za-z\s\n]{2,35}?)\s+Hobli,\s*"
    r"([A-Za-z\s]{2,35}?)\s+Taluk(?:,\s*([A-Za-z\s]{2,35}?)\s+District)?"
)

WITNESS_BLOCK_RE = re.compile(
    r"(?is)(?:witness(?:es|\s+attestation)?|ಸಾಕ್ಷಿ(?:ದಾರರ\s+ದೃಢೀಕರಣ|ದಾರರು|ಗಳು|ಗಳ\s+ಹೆಸರು)?|गवाह(?:ान)?|साक्षी|சாட்சி(?:கள்)?|సాక్షులు|సాక్షి|സാക്ഷികൾ|സാക്ഷി)[^\n]{0,40}\n+((?:[ \t]*(?:[0-9೧-೯०-९௦-௯౦-౯൦-൯]+[\.\)]?\s*)?[^\n]{2,180}\n?){1,8})"
)


_DUP_SIGNS_RE = re.compile(
    r"([\u0901-\u0903\u093E-\u094D\u0C82\u0C83\u0CBE-\u0CCD\u0B82\u0BBE-\u0BCD\u0C01-\u0C03\u0C3E-\u0C4D\u0D02\u0D03\u0D3E-\u0D4D])\1+"
)


def _clean_person_name(raw: str) -> str:
    """Trim honorifics/trailing biographical clauses while preserving exact name spelling."""
    val = _DUP_SIGNS_RE.sub(r"\1", raw or "")
    val = re.sub(r"\s+", " ", val).strip(" .,:;-()")
    # Strip leftover grammatical prefixes and stacked honorifics across all 6 languages
    val = re.sub(r"^(?:ರಾದ|ಆದ|ರವರಾದ|ಆಯಿನ|ആയ|ஆன)\s+", "", val)
    val = re.sub(
        r"^(?:(?:Sri\.?|Shri\.?|Smt\.?|Mr\.?|Mrs\.?|Ms\.?|Dr\.?|Late|"
        r"ಶ್ರೀಯುತ|ಶ್ರೀಮತಿ\.?|ಶ್ರೀ\.?|ಕುಮಾರಿ|ದಿವಂಗತ|"
        r"श्रीमती|श्री|सुश्री|स्व\.?|"
        r"திருமதி\.?|திரு\.?|செல்வி\.?|"
        r"శ్రీమతి\.?|శ్రీ\.?|"
        r"ശ്രീമതി\.?|ശ്രീ\.?)\s+)+",
        "",
        val,
        flags=re.IGNORECASE,
    )
    # Cut at common English/Kannada/Hindi/Tamil/Telugu/Malayalam biographical/deed reference tails
    val = re.split(
        r"\s*(?:,\s*(?:S/o|D/o|W/o|C/o|son\s+of|daughter\s+of|wife\s+of|aged|residing|r/o|permanent|"
        r"ತಂದೆ|ಗಂಡ|ಪತ್ನಿ|ಧರ್ಮಪತ್ನಿ|ಮಗ|ಮಗಳು|ಪುತ್ರ|ಪುತ್ರಿ|ಬಿನ್|ಕೋಂ|ಸ/ಆಫ್|ಬಿ/ಆಫ್|ವೈ/ಆಫ್|ಡಾ/ಆಫ್|ವಯಸ್ಸು|ಪ್ರಾಯ|ವರ್ಷ|ವಾಸ|ಸಾಕಿನ್|ನಿವಾಸಿ|"
        r"पुत्र|पुत्री|पत्नी|आयु|उम्र|निवासी|"
        r"தந்தை|கணவர்|மகன்|மகள்|த/பெ|க/பெ|வயது|வசிக்கும்|"
        r"తండ్రి|భర్త|కుమారుడు|కుమార్తె|వయస్సు|నివాసి|"
        r"പിതാവ്|ഭർത്താവ്|മകൻ|മകൾ|വയസ്സ്|താമസം)|"
        r"\(\s*(?:hereinafter|ಇನ್ನು\s+ಮುಂದೆ|under|vide|through|Mother\s+Deed|Sale\s+Deed|S/o|W/o|D/o|ತಂದೆ|ಗಂಡ|ಪತ್ನಿ|ಧರ್ಮಪತ್ನಿ|ಬಿನ್|ಕೋಂ)|\baged\s+about\b|\bresiding\s+at\b|\bS/o\b|\bW/o\b|\bD/o\b|\b(?:under|vide)\s+(?:Registered|Mother|Sale|Gift)\b|"
        r"\s+(?:ತಂದೆ|ಗಂಡ|ಪತ್ನಿ|ಧರ್ಮಪತ್ನಿ|ಮಗ|ಮಗಳು|ಪುತ್ರ|ಪುತ್ರಿ|ಬಿನ್|ಕೋಂ|ಸ/ಆಫ್|ಬಿ/ಆಫ್|ವಯಸ್ಸು|ಪ್ರಾಯ|ವಾಸ|ಸಾಕಿನ್|ನಿವಾಸಿ|ರವರು|ರವರ|ಇವರು|ಇವರಿಗೆ|ಇವರಿಂದ|ಅವರು|ಅವರಿಗೆ|ಅವರ|ರವರಿಂದ|"
        r"पुत्र|पुत्री|पत्नी|आयु|उम्र|निवासी|தந்தை|கணவர்|மகன்|மகள்|வயது|வசிக்கும்|அவர்கள்|తండ్రి|భర్త|వయస్సు|గారు|പിതാവ്|ഭർത്താവ്|വയസ്സ്|താമസം)\b)",
        val,
        maxsplit=1,
        flags=re.IGNORECASE,
    )[0]
    val = re.sub(r"\s+", " ", val).strip(" .,:;-()")
    return val


def _is_valid_person_name(name: str) -> bool:
    if not name or len(name) < 2 or len(name) > 75:
        return False
    lowered = name.lower().strip()
    if lowered in _NON_PERSON_PHRASES:
        return False
    if re.fullmatch(r"[\d\W_]+", name):
        return False
    bad_terms = (
        "hereinafter", "schedule property", "signature", "thumb impression", "ಸಹಿ",
        "recital", "root of title", "verification", "bhoomi rtc", "zero loans",
        "attachments", "encumbrance", "a-khata", "affidavit", "to be filled",
        "cleanly vested", "with zero", "under bhoomi", "revenue", "department",
    )
    if any(bad in lowered for bad in bad_terms):
        return False
    words = [w for w in name.split() if w]
    has_ascii_upper = any("A" <= ch <= "Z" for ch in name)
    has_ascii_lower = any("a" <= ch <= "z" for ch in name)
    if len(words) >= 3 and has_ascii_upper and not has_ascii_lower and any(len(w) > 3 for w in words):
        return False
    if len(words) >= 6:
        return False
    return True


def _locate_bbox_for_value(value: str, page: PageResult) -> Tuple[Optional[BoundingBox], float]:
    words = [w.strip(".,;:()").lower() for w in value.split() if len(w.strip(".,;:()")) >= 2]
    if not words:
        return None, page.mean_ocr_confidence
    for tok in page.words:
        if tok.text.strip(".,;:()").lower() == words[0]:
            return tok.bbox, tok.confidence
    return None, page.mean_ocr_confidence


def _append_entity(
    entities: List[ExtractedEntity],
    seen: set,
    entity_type: str,
    raw_val: str,
    page: PageResult,
    snippet: str,
) -> None:
    if entity_type in {"Seller", "Buyer", "Previous owner", "Witness"}:
        cleaned = _clean_person_name(raw_val)
        if not _is_valid_person_name(cleaned):
            return
    else:
        cleaned = _DUP_SIGNS_RE.sub(r"\1", raw_val or "")
        cleaned = re.sub(r"\s+", " ", cleaned).strip(" .,:;")
        if not cleaned.endswith("/-"):
            cleaned = cleaned.rstrip("-")
        cleaned = cleaned.strip()
        if not cleaned or len(cleaned) < 2:
            return
        if entity_type.startswith("Boundary (") and (
            cleaned.lower() in {"to be filled later", "to be filled later by layout promoter", "nil", "-"}
            or cleaned.lower().startswith("with ")
            or "easement rights" in cleaned.lower()
        ):
            return

    dedup_key = (entity_type, cleaned.lower(), page.page_number)
    if dedup_key in seen:
        return
    # Never classify the exact same person as both Seller and Buyer on the same page
    if entity_type == "Buyer" and ("Seller", cleaned.lower(), page.page_number) in seen:
        return
    if entity_type == "Seller" and ("Buyer", cleaned.lower(), page.page_number) in seen:
        return
    seen.add(dedup_key)

    bbox, conf = _locate_bbox_for_value(cleaned, page)
    status = StatusIndicator.EXTRACTED_CHECKED if conf >= 70.0 else StatusIndicator.REVIEW_REQUIRED
    entities.append(
        ExtractedEntity(
            entity_id=f"ent_{uuid.uuid4().hex[:8]}",
            entity_type=entity_type,
            original_value=cleaned,
            normalized_value=cleaned.lower(),
            page_number=page.page_number,
            confidence=conf,
            status=status,
            bbox=bbox,
            context_snippet=snippet,
        )
    )


def _heal_pdf_line_wraps(text: str) -> str:
    """Join soft PDF line wraps inside parenthetical labels, hyphenated IDs, and mid-word Indic breaks."""
    if not text:
        return ""
    text = _DUP_SIGNS_RE.sub(r"\1", text)
    # 1. Unclosed parenthetical label wrapped across newline: (PID / E-Swathu\nID)
    text = re.sub(r"\(([^()\n]{2,40})\n([^()\n]{1,25})\)", r"(\1 \2)", text)
    # 2. Hyphenated reference / registration codes wrapped across newline: 2023-\n24
    text = re.sub(r"([A-Za-z0-9]-)\n([0-9A-Za-z])", r"\1\2", text)
    # 3. Genuine mid-word Indic syllable wraps (never consume East/West/North/South boundary words!)
    text = re.sub(r"([\u0C80-\u0CFF]{1,2})\n(ಬಳಿ|ಷ|ಟರಿ|ಗಳು|ಯಲ್ಲಿ)(?![\u0C80-\u0CFF])", r"\1\2", text)
    # 3b. Multi-word village/locality wrapped cleanly across newline before ಗ್ರಾಮ
    text = re.sub(r"([\u0C80-\u0CFF]{3,22})\n(ಅಗ್ರಹಾರ|ಪುರ|ಪುರಂ|ಹಳ್ಳಿ|ನಗರ|ಪಾಳ್ಯ|ಕೊಪ್ಪಲು|ಬಡಾವಣೆ)(?=\s+ಗ್ರಾಮ)", r"\1 \2", text)
    # 4. Broken initials + surname wrapped across newline (e.g. "ಶ್ರೀ ಕೆ. ಎಸ್.\nನಾರಾಯಣಮೂರ್ತಿ")
    text = re.sub(
        r"((?:ಶ್ರೀಯುತ|ಶ್ರೀಮತಿ\.?|ಶ್ರೀ\.?|Sri\.?|Shri\.?|Smt\.?|Mr\.?|Mrs\.?)\s+(?:[A-Za-z\u0C80-\u0CFF\u0900-\u097F\u0B80-\u0BFF\u0C00-\u0C7F\u0D00-\u0D7F]{1,4}\.\s*)+)\n"
        r"([A-Za-z\u0C80-\u0CFF\u0900-\u097F\u0B80-\u0BFF\u0C00-\u0C7F\u0D00-\u0D7F]{3,40})",
        r"\1 \2",
        text,
    )
    return text


def extract_entities(pages: List[PageResult]) -> List[ExtractedEntity]:
    """Extract property parties, registration, financial, and schedule attributes."""
    entities: List[ExtractedEntity] = []
    seen: set = set()

    for page in pages:
        text = _heal_pdf_line_wraps(repair_indic_pdf_spacing(page.raw_text or ""))
        if not text.strip():
            continue

        # 1. Explicit labelled fields
        for entity_type, pattern in EXPLICIT_PATTERNS:
            for m in pattern.finditer(text):
                start = max(0, m.start() - 20)
                end = min(len(text), m.end() + 25)
                snippet = re.sub(r"\s+", " ", text[start:end]).strip()
                raw_hit = m.group(1)
                eff_type = entity_type
                if (
                    entity_type == "Buyer"
                    and re.match(r"^\s*(?:name\s+of\s+(?:the\s+)?owner|owner(?:'s)?\s+name|khatedar|ಮಾಲೀಕರ|ಖಾತೆದಾರ)", m.group(0), re.I)
                    and any(e.page_number == page.page_number and e.entity_type == "Buyer" for e in entities)
                    and not any(e.page_number == page.page_number and e.entity_type == "Seller" for e in entities)
                ):
                    eff_type = "Seller"
                if eff_type == "Witness" and ("|" in raw_hit or re.search(r"(?i)\bwitness\s*\d+\s*[:\-]", raw_hit)):
                    parts = re.split(r"\s*\|\s*|\s+(?=(?:witness|ಸಾಕ್ಷಿ)\s*[0-9೧-೯]+\s*[:\-])", raw_hit, flags=re.IGNORECASE)
                    for part in parts:
                        part = re.sub(r"^(?:witness|ಸಾಕ್ಷಿ)\s*[0-9೧-೯]+\s*[:\-]\s*", "", part, flags=re.IGNORECASE).strip()
                        if part:
                            _append_entity(entities, seen, eff_type, part, page, snippet)
                else:
                    _append_entity(entities, seen, eff_type, raw_hit, page, snippet)

        # 2. Natural legal prose party recitals (EN + KN + HI + TA + TE + ML)
        _OPPOSITE_SELLER_RE = re.compile(r"(?i)(?:ಖರೀದಿದಾರ|ಕ್ರಯದಾರ|ಬರೆಸಿಕೊಂಡ|purchaser|\bbuyer\b|(?<![\u0900-\u097F])क्रेता|खरीदार|வாங்குபவர்|எழுதிவாங்குபவர்|కొనుగోలుదారు|വാങ്ങുന്നയാൾ|എഴുതിവാങ്ങുന്നയാൾ)")
        _OPPOSITE_BUYER_RE = re.compile(r"(?i)(?:ಮಾರಾಟಗಾರ|ವಿಕ್ರಯದಾರ|ಬರೆಸಿಕೊಟ್ಟ|vendor|\bseller\b|विक्रेता|விற்பனையாளர்|எழுதிக்கொடுப்பவர்|విక్రేత|വിൽപ്പനക്കാരൻ|വില്പനക്കാരൻ)")
        for entity_type, pattern in PROSE_PARTY_PATTERNS:
            for m in pattern.finditer(text):
                matched_span = m.group(0)
                if entity_type == "Seller" and _OPPOSITE_SELLER_RE.search(matched_span[:-15]):
                    continue
                if entity_type == "Buyer" and _OPPOSITE_BUYER_RE.search(matched_span[:-15]):
                    continue
                start = max(0, m.start() - 15)
                end = min(len(text), m.end() + 30)
                snippet = re.sub(r"\s+", " ", text[start:end]).strip()
                _append_entity(entities, seen, entity_type, m.group(1), page, snippet)

        # 3. Inline role markers inside clauses
        for entity_type, pattern in INLINE_ROLE_RE:
            for m in pattern.finditer(text):
                start = max(0, m.start() - 20)
                end = min(len(text), m.end() + 20)
                snippet = re.sub(r"\s+", " ", text[start:end]).strip()
                _append_entity(entities, seen, entity_type, m.group(1), page, snippet)

        # 4. Multi-line WITNESSES / ಸಾಕ್ಷಿಗಳು block
        for wm in WITNESS_BLOCK_RE.finditer(text):
            block = wm.group(1)
            for line in block.splitlines():
                raw_ln = line.strip()
                if not raw_ln:
                    continue
                # Stop if block runs into an English ALL-CAPS section header (e.g. "ROOT OF TITLE & REVENUE VERIFICATION RECITALS")
                if raw_ln == raw_ln.upper() and len(raw_ln) >= 8 and any("A" <= ch <= "Z" for ch in raw_ln) and not any("a" <= ch <= "z" for ch in raw_ln):
                    break
                line_clean = re.sub(r"^\s*[0-9೧-೯०-९௦-௯౦-౯൦-൯]+(?:[\.\)]\s*|\s+)", "", raw_ln).strip()
                line_clean = re.sub(
                    r"^(?:witness|ಸಾಕ್ಷಿ(?:ದಾರರು)?|गवाह|साक्षी|சாட்சி|సాక్షి|സാക്ഷി)(?:\s*[0-9೧-೯०-९௦-௯౦-౯൦-൯]+)?\s*[:\-]+\s*",
                    "",
                    line_clean,
                    flags=re.IGNORECASE,
                ).strip()
                if not line_clean or ":" in line_clean[:12]:
                    continue
                if re.match(r"^(?:signature|date|place|sub-registrar|sl\.?\s*no|ಕ್ರ\.?\s*ಸಂ|ಸಾಕ್ಷಿದಾರರ\s+ಪೂರ್ಣ|ಸಹಿ|ದಿನಾಂಕ|ಸ್ಥಳ|हस्ताक्षर|दिनांक|கையொப்பம்|సంతకం|ഒപ്പ്)", line_clean, re.I):
                    continue
                _append_entity(entities, seen, "Witness", line_clean, page, line_clean)

        # 4b. Kannada fallback: if Seller or Buyer is still missing on this page, check for "ಶ್ರೀ ... ತಂದೆ/ಬಿನ್/ಮಗ/ಪತ್ನಿ ... ಇವರಿಂದ / ಇವರಿಗೆ"
        has_seller = any(e.page_number == page.page_number and e.entity_type == "Seller" for e in entities)
        has_buyer = any(e.page_number == page.page_number and e.entity_type == "Buyer" for e in entities)
        if (not has_seller or not has_buyer) and re.search(r"[\u0C80-\u0CFF]", text):
            kn_bio_pat = re.compile(
                r"(?:ಶ್ರೀಯುತ|ಶ್ರೀಮತಿ\.?|ಶ್ರೀ\.?|ಕುಮಾರಿ|ಡಾ\.?)\s+([A-Za-z\u0C80-\u0CFF.\s]{2,65}?)"
                r"(?:,|\s)+(?:ತಂದೆ|ಗಂಡ|ಪತ್ನಿ|ಧರ್ಮಪತ್ನಿ|ಮಗ|ಮಗಳು|ಪುತ್ರ|ಪುತ್ರಿ|ಬಿನ್|ಕೋಂ|ಸ/ಆಫ್|ಬಿ/ಆಫ್|ವಯಸ್ಸು|ಪ್ರಾಯ)"
                r"([\s\S]{0,220}?)(?=(?:\n\s*\n|ಇವರಿಂದ|ಇವರಿಗೆ|ಇವರ|ಅವರಿಂದ|ಅವರಿಗೆ|$))"
            )
            for km in kn_bio_pat.finditer(text):
                tail = text[km.end(): km.end() + 25]
                role = "Seller" if re.match(r"\s*(?:ಇವರಿಂದ|ಅವರಿಂದ)", tail) else (
                    "Buyer" if re.match(r"\s*(?:ಇವರಿಗೆ|ಅವರಿಗೆ)", tail) else None
                )
                if role == "Seller" and has_seller:
                    continue
                if role == "Buyer" and has_buyer:
                    continue
                if role:
                    snippet = re.sub(r"\s+", " ", text[max(0, km.start() - 10): min(len(text), km.end() + 20)]).strip()
                    _append_entity(entities, seen, role, km.group(1), page, snippet)

        # 5. North / South / East / West boundaries (EN / KN / HI)
        for bm in BOUNDARY_RE.finditer(text):
            direction = bm.group(1).strip()
            boundary_val = re.sub(r"\s+", " ", bm.group(2)).strip()
            if boundary_val and not boundary_val.lower().startswith(("taluk", "district", "india", "hobli")):
                _append_entity(
                    entities,
                    seen,
                    f"Boundary ({direction})",
                    boundary_val,
                    page,
                    re.sub(r"\s+", " ", bm.group(0)).strip(),
                )

        # 6. Multi-column / prose Village, Hobli, Taluk, District + Indian suffix revenue labels
        for vm in VILLAGE_PROSE_RE.finditer(text):
            v_val = re.sub(r"\s+", " ", vm.group(1)).strip()
            t_val = re.sub(r"\s+", " ", vm.group(3)).strip()
            d_val = re.sub(r"\s+", " ", vm.group(4) or "").strip()
            if v_val:
                _append_entity(entities, seen, "Village", v_val, page, vm.group(0)[:100])
            if t_val:
                _append_entity(entities, seen, "Taluk", f"{t_val} Taluk", page, vm.group(0)[:100])
            if d_val:
                _append_entity(entities, seen, "District", f"{d_val} District", page, vm.group(0)[:100])

        # 6b. Kannada/Indic suffix-first District, Taluk, Village, Sub-Registrar Office
        _KN_LOC_PATS = (
            ("District", re.compile(r"([\u0C80-\u0CFF][A-Za-z\u0C80-\u0CFF. \t]{2,34}?)[ \t]+ಜಿಲ್ಲೆ(?=[ \t\n,;]|$)")),
            ("Taluk", re.compile(r"([\u0C80-\u0CFF][A-Za-z\u0C80-\u0CFF. \t]{2,34}?)[ \t]+(?:ತಾಲ್ಲೂಕು|ತಾಲೂಕು)(?=[ \t\n,;]|$)")),
            ("Village", re.compile(r"([\u0C80-\u0CFF][A-Za-z\u0C80-\u0CFF. \t]{2,40}?)[ \t]+ಗ್ರಾಮ(?=[ \t\n,;]|ದ\b|$)")),
            ("Sub-registrar office", re.compile(r"([\u0C80-\u0CFF][A-Za-z\u0C80-\u0CFF. \t]{2,34}?)[ \t]+ಉಪ[\- \t]?ನೋಂದಣಾಧಿಕಾರಿಗಳ(?:\s+(?:ಕಛೇರಿ|ಕಚೇರಿ|ವ್ಯಾಪ್ತಿ))?")),
        )
        for loc_role, loc_pat in _KN_LOC_PATS:
            if any(e.entity_type == loc_role for e in entities):
                continue
            for lm in loc_pat.finditer(text):
                cand = re.sub(r"\s+", " ", lm.group(1)).strip(" ,.-")
                # Trim leading prose prepositions/conjunctions (e.g. "ಷೆಡ್ಯೂಲ್‌ನಲ್ಲಿ ವಿವರಿಸಿರುವ ಬೆಂಗಳೂರು ನಗರ")
                cand = re.split(r"[,;]", cand)[-1].strip()
                cand = re.split(r"(?:ವಿವರಿಸಿರುವ|ಒಳಪಡುವ|ಸೇರಿದ|ಮೇಲ್ಕಂಡ)\s+", cand)[-1].strip()
                cand = re.sub(r"^(?:ಮತ್ತು|ಹಾಗೂ|ರಂದು|ಆದ|ಈ|ಕೆಳಕಂಡ|ಸದರಿ)\s+", "", cand).strip()
                if 2 <= len(cand) <= 45 and not any(b in cand for b in ("ಹೋಬಳಿ", "ವಿಷಯ", "ಪತ್ರ", "ಸಂಬಂಧಿಸಿದ")):
                    _append_entity(entities, seen, loc_role, cand, page, lm.group(0)[:100])
                    break

    return entities
