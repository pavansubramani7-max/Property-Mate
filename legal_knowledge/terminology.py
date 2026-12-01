"""Curated multilingual explanations for Deeds, Khata types, and Property terminology."""

from __future__ import annotations

import re
from typing import Dict, List, Optional

from database.models import DeedAnalysis, ExtractedEntity, KhataAnalysis, PageResult
from document_rules import get_rules_for_category
from nlp.translator import translate_text

DEED_EXPLANATIONS: Dict[str, Dict[str, str]] = {
    "Sale Deed": {
        "en": "A Sale Deed is a registered legal document that records the transfer of ownership of property from a seller to a buyer, subject to applicable legal requirements.",
        "kn": "ಕ್ರಯ ಪತ್ರ (Sale Deed) ಎಂದರೆ ಮಾರಾಟಗಾರರಿಂದ ಖರೀದಿದಾರರಿಗೆ ಆಸ್ತಿಯ ಮಾಲೀಕತ್ವವನ್ನು ಕಾನೂನುಬದ್ಧವಾಗಿ ವರ್ಗಾಯಿಸುವ ನೋಂದಾಯಿತ ದಾಖಲೆಯಾಗಿದೆ.",
        "hi": "विक्रय विलेख (Sale Deed) एक पंजीकृत कानूनी दस्तावेज़ है जो विक्रेता से क्रेता को संपत्ति के स्वामित्व के हस्तांतरण को दर्ज करता है।",
    },
    "Mother Deed / Parent Deed": {
        "en": "A Mother Deed (Parent Deed) traces the previous ownership history of the property and shows how the current seller acquired title.",
        "kn": "ಮೂಲ ಪತ್ರ (Mother Deed) ಆಸ್ತಿಯ ಹಿಂದಿನ ಮಾಲೀಕತ್ವದ ಸರಪಳಿಯನ್ನು ತೋರಿಸುವ ಪ್ರಮುಖ ದಾಖಲೆಯಾಗಿದೆ.",
        "hi": "मूल विलेख (Mother Deed) संपत्ति के पिछले स्वामित्व के इतिहास और वर्तमान विक्रेता को मिले अधिकार की श्रृंखला को दर्शाता है।",
    },
    "Gift Deed": {
        "en": "A Gift Deed records the voluntary transfer of property ownership from a donor to a donee without monetary consideration.",
        "kn": "ದಾನ ಪತ್ರ (Gift Deed) ಹಣದ ಪ್ರತಿಫಲವಿಲ್ಲದೆ ಸ್ವಯಂಪ್ರೇರಣೆಯಿಂದ ಆಸ್ತಿಯನ್ನು ಉಡುಗೊರೆಯಾಗಿ ನೀಡುವ ನೋಂದಾಯಿತ ಪತ್ರವಾಗಿದೆ.",
        "hi": "दान पत्र (Gift Deed) बिना किसी मौद्रिक प्रतिफल के स्वेच्छा से संपत्ति के हस्तांतरण को दर्ज करने वाला दस्तावेज़ है।",
    },
    "Partition Deed": {
        "en": "A Partition Deed divides jointly held or ancestral property among co-owners and specifies each person's allotted share.",
        "kn": "ವಿಭಾಗ ಪತ್ರ (Partition Deed) ಕುಟುಂಬದ ಅಥವಾ ಜಂಟಿ ಆಸ್ತಿಯನ್ನು ಪಾಲುದಾರರ ನಡುವೆ ಹಂಚಿಕೆ ಮಾಡುವ ದಾಖಲೆಯಾಗಿದೆ.",
        "hi": "बंटवारा विलेख (Partition Deed) संयुक्त या पैतृक संपत्ति को सह-स्वामियों के बीच विभाजित करता है।",
    },
    "Release Deed": {
        "en": "A Release Deed records one co-owner or claimant formally relinquishing their share or claim in the property in favour of another.",
        "kn": "ಹಕ್ಕು ಬಿಡುಗಡೆ ಪತ್ರ (Release Deed) ಒಬ್ಬ ಪಾಲುದಾರರು ಆಸ್ತಿಯಲ್ಲಿನ ತಮ್ಮ ಹಕ್ಕನ್ನು ಇನ್ನೊಬ್ಬರಿಗೆ ಬಿಟ್ಟುಕೊಡುವ ದಾಖಲೆಯಾಗಿದೆ.",
        "hi": "हक त्याग विलेख (Release Deed) एक सह-स्वामी द्वारा संपत्ति में अपने हिस्से या दावे को दूसरे के पक्ष में छोड़ने का दस्तावेज़ है।",
    },
    "Agreement of Sale": {
        "en": "An Agreement of Sale records the buyer's and seller's agreed terms, price, and timeline before executing the final Sale Deed.",
        "kn": "ಕ್ರಯ ಕರಾರು ಪತ್ರ (Agreement of Sale) ಅಂತಿಮ ಕ್ರಯ ಪತ್ರ ನೋಂದಣಿಗೂ ಮುನ್ನ ಬೆಲೆ ಮತ್ತು ಷರತ್ತುಗಳನ್ನು ದಾಖಲಿಸುವ ಒಪ್ಪಂದವಾಗಿದೆ.",
        "hi": "विक्रय अनुबंध (Agreement of Sale) अंतिम विक्रय विलेख से पहले तय कीमत और शर्तों का समझौता है।",
    },
    "Encumbrance Certificate (EC)": {
        "en": "An Encumbrance Certificate (EC) is a Sub-Registrar record showing registered transactions or charges recorded for the searched period. It does not guarantee absence of unregistered claims.",
        "kn": "ಋಣಭಾರ ಪ್ರಮಾಣ ಪತ್ರ (EC) ನಿರ್ದಿಷ್ಟ ಅವಧಿಯಲ್ಲಿ ಆಸ್ತಿಯ ಮೇಲೆ ನೋಂದಾಯಿತ ವಹಿವಾಟುಗಳು ಅಥವಾ ಸಾಲದ ಹೊರೆಗಳಿವೆಯೇ ಎಂಬುದನ್ನು ತೋರಿಸುತ್ತದೆ.",
        "hi": "भार प्रमाण पत्र (EC) खोज अवधि के दौरान उप-पंजीयक कार्यालय में दर्ज पंजीकृत लेन-देन या ऋण भार को दर्शाता है।",
    },
    "RTC / Pahani": {
        "en": "RTC (Record of Rights, Tenancy and Crops / Pahani) is a revenue record describing survey number, land extent, cultivator, and ownership entries.",
        "kn": "ಪಹಣಿ / ಆರ್.ಟಿ.ಸಿ (RTC) ಕೃಷಿ ಅಥವಾ ಕಂದಾಯ ಭೂಮಿಯ ಸರ್ವೆ ಸಂಖ್ಯೆ, ವಿಸ್ತೀರ್ಣ ಮತ್ತು ಮಾಲೀಕರ ವಿವರಗಳನ್ನು ತೋರಿಸುವ ಕಂದಾಯ ದಾಖಲೆಯಾಗಿದೆ.",
        "hi": "आरटीसी / पहनी (RTC) राजस्व विभाग का अभिलेख है जिसमें खसरा/सर्वे संख्या, क्षेत्रफल और भूमि धारक का विवरण होता है।",
    },
}

KHATA_DESCRIPTIONS: Dict[str, Dict[str, str]] = {
    "A-Khata": {
        "en": "A-Khata is a regular municipal property tax assessment record generally issued for properties that comply with applicable planning and building approvals.",
        "kn": "ಎ-ಖಾತಾ (A-Khata) ನಗರಸಭೆ/ಬಿಬಿಎಂಪಿ ನಿಯಮಗಳಿಗೆ ಅನುಗುಣವಾಗಿರುವ ಆಸ್ತಿಗಳಿಗೆ ನೀಡುವ ನಿಯಮಿತ ತೆರಿಗೆ ಮೌಲ್ಯಮಾಪನ ದಾಖಲೆಯಾಗಿದೆ.",
        "hi": "ए-खाता (A-Khata) नियमन और योजना मानदंडों का पालन करने वाली संपत्तियों के लिए जारी नियमित नगर निगम कर निर्धारण अभिलेख है।",
        "ta": "ஏ-காத்தா (A-Khata) என்பது திட்டமிடல் மற்றும் கட்டிட அனுமதி விதிமுறைகளுக்கு உட்பட்ட சொத்துக்களுக்கு வழங்கப்படும் வழக்கமான நகராட்சி சொத்து வரி மதிப்பீட்டுப் பதிவாகும்.",
        "te": "ఏ-ఖాతా (A-Khata) అనేది ప్రణాళిక మరియు భవన నిర్మాణ ఆమోద నిబంధనలకు అనుగుణంగా ఉన్న ఆస్తులకు జారీ చేయబడే సాధారణ పురపాలక ఆస్తి పన్ను మదింపు రికార్డు.",
        "ml": "എ-ഖാത (A-Khata) എന്നത് ആസൂത്രണവും കെട്ടിട നിർമ്മാണ അനുമതികളും പാലിക്കുന്ന വസ്തുക്കൾക്കായി നൽകുന്ന സാധാരണ നഗരസഭാ വസ്തു നികുതി നിർണ്ണയ രേഖയാണ്.",
    },
    "B-Khata": {
        "en": "B-Khata is a separate municipal register used to collect property tax for properties that may have pending land-conversion or layout/building approval regularisation.",
        "kn": "ಬಿ-ಖಾತಾ (B-Khata) ಭೂ ಪರಿವರ್ತನೆ ಅಥವಾ ಕಟ್ಟಡ ಅನುಮೋದನೆ ಬಾಕಿ ಇರುವ ಆಸ್ತಿಗಳಿಂದ ತೆರಿಗೆ ಸಂಗ್ರಹಿಸಲು ಬಳಸುವ ಪ್ರತ್ಯೇಕ ವಹಿಯಾಗಿದೆ.",
        "hi": "बी-खाता (B-Khata) उन संपत्तियों से कर संग्रह के लिए एक अलग नगर निगम रजिस्टर है जिनकी योजना या रूपांतरण स्वीकृति लंबित हो सकती है।",
        "ta": "பி-காத்தா (B-Khata) என்பது நில மாற்றம் அல்லது கட்டிட அனுமதி ஒழுங்குமுறைப்படுத்தல் நிலுவையில் உள்ள சொத்துக்களிலிருந்து சொத்து வரி வசூலிக்கப் பயன்படும் தனி நகராட்சி பதிவேடாகும்.",
        "te": "బి-ఖాతా (B-Khata) అనేది భూ మార్పిడి లేదా లేఅవుట్/భవన అనుమతి క్రమబద్ధీకరణ పెండింగ్‌లో ఉన్న ఆస్తుల నుండి పన్ను వసూలు చేయడానికి ఉపయోగించే ప్రత్యేక పురపాలక రిజిస్టర్.",
        "ml": "ബി-ഖാത (B-Khata) എന്നത് ഭൂമി പരിവർത്തനമോ കെട്ടിട നിർമ്മാണ അനുമതിയോ തീർപ്പുകൽപ്പിക്കാത്ത വസ്തുക്കളിൽ നിന്ന് നികുതി പിരിക്കാൻ ഉപയോഗിക്കുന്ന പ്രത്യേക നഗരസഭാ രജിസ്റ്ററാണ്.",
    },
    "E-Khata": {
        "en": "E-Khata is a digitally generated municipal Khata record linked to electronic assessment IDs and tax databases.",
        "kn": "ಇ-ಖಾತಾ (E-Khata) ಡಿಜಿಟಲ್ ರೂಪದಲ್ಲಿ ನೀಡಲಾಗುವ ವಿದ್ಯುನ್ಮಾನ ಆಸ್ತಿ ತೆರಿಗೆ ಖಾತಾ ದಾಖಲೆಯಾಗಿದೆ.",
        "hi": "ई-खाता (E-Khata) इलेक्ट्रॉनिक मूल्यांकन आईडी से जुड़ा डिजिटल रूप से जारी नगर निगम खाता अभिलेख है।",
        "ta": "இ-காத்தா (E-Khata) என்பது மின்னணு மதிப்பீட்டு அடையாள எண் மற்றும் வரி தரவுத்தளத்துடன் இணைக்கப்பட்ட டிஜிட்டல் நகராட்சி சொத்துப் பதிவாகும்.",
        "te": "ఇ-ఖాతా (E-Khata) అనేది ఎలక్ట్రానిక్ అసెస్‌మెంట్ ఐడి మరియు పన్ను డేటాబేస్‌తో అనుసంధానించబడిన డిజిటల్ పురపాలక ఖాతా రికార్డు.",
        "ml": "ഇ-ഖാത (E-Khata) എന്നത് ഇലക്ട്രോണിക് അസസ്മെന്റ് ഐഡിയുമായും നികുതി ഡാറ്റാബേസുമായും ബന്ധിപ്പിച്ചിട്ടുള്ള ഡിജിറ്റൽ നഗരസഭാ ഖാത രേഖയാണ്.",
    },
    "Khata Extract / Certificate / Transfer": {
        "en": "A Khata Certificate confirms municipal tax assessment in an owner's name, a Khata Extract provides property dimensions/assessment details, and Khata Transfer updates the tax register after ownership change.",
        "kn": "ಖಾತಾ ಪ್ರಮಾಣಪತ್ರ, ಖಾತಾ ಉದ್ಧೃತ ಮತ್ತು ಖಾತಾ ವರ್ಗಾವಣೆಗಳು ಪುರಸಭೆ ತೆರಿಗೆ ದಾಖಲೆಯನ್ನು ತೋರಿಸುತ್ತವೆ; ಇವು ಸ್ವತಃ ಮಾಲೀಕತ್ವದ ಮೂಲ ಹಕ್ಕು ಪತ್ರವಲ್ಲ.",
        "hi": "खाता प्रमाण पत्र, खाता उद्धरण और खाता हस्तांतरण नगर निगम कर रिकॉर्ड को दर्शाते हैं; ये स्वयं पूर्ण स्वामित्व विलेख नहीं हैं।",
        "ta": "காத்தா சான்றிதழ், காத்தா சுருக்கம் மற்றும் காத்தா மாற்றம் ஆகியவை நகராட்சி வரிப் பதிவை உறுதிப்படுத்துகின்றன; இவை தனியாக சொத்து உரிமைப் பத்திரமாகாது.",
        "te": "ఖాతా ధృవీకరణ పత్రం, ఖాతా సారం మరియు ఖాతా బదిలీ పురపాలక పన్ను రికార్డును సూచిస్తాయి; ఇవి స్వతహాగా ఆస్తి యాజమాన్య దస్తావేజులు కావు.",
        "ml": "ഖാത സർട്ടിഫിക്കറ്റ്, ഖാത എക്സ്ട്രാക്റ്റ്, ഖാത കൈമാറ്റം എന്നിവ നഗരസഭാ നികുതി രേഖകൾ കാണിക്കുന്നു; ഇവ സ്വയം ഉടമസ്ഥാവകാശ രേഖകളല്ല.",
    },
}

LEGAL_GLOSSARY: List[Dict[str, str]] = [
    {
        "term": "Encumbrance",
        "en": "Any registered loan, mortgage, court attachment, or financial claim recorded against the property.",
        "kn": "ಆಸ್ತಿಯ ಮೇಲೆ ಇರುವ ಸಾಲ, ಅಡಮಾನ ಅಥವಾ ಕಾನೂನು ಹೊರೆ.",
        "hi": "संपत्ति पर दर्ज कोई ऋण, बंधक या कानूनी भार।",
    },
    {
        "term": "Consideration",
        "en": "The agreed price or value paid by the buyer to the seller for transferring the property.",
        "kn": "ಆಸ್ತಿ ಖರೀದಿಗಾಗಿ ಖರೀದಿದಾರರು ಮಾರಾಟಗಾರರಿಗೆ ಪಾವತಿಸುವ ಒಪ್ಪಿತ ಬೆಲೆ.",
        "hi": "संपत्ति हस्तांतरण के लिए क्रेता द्वारा विक्रेता को दिया गया तय मूल्य।",
    },
    {
        "term": "Indemnity",
        "en": "A promise by the seller to compensate the buyer if an undisclosed prior claim or title defect causes loss.",
        "kn": "ಹಿಂದಿನ ಹಕ್ಕು ದೋಷದಿಂದ ನಷ್ಟವಾದರೆ ಮಾರಾಟಗಾರರು ಪರಿಹಾರ ನೀಡುವ ಭರವಸೆ.",
        "hi": "यदि किसी पुराने विवाद या स्वामित्व दोष से नुकसान हो तो विक्रेता द्वारा भरपाई का वचन।",
    },
    {
        "term": "Mutation",
        "en": "Updating government revenue or municipal records (RTC/Khata) to reflect the new owner's name after a transfer.",
        "kn": "ಆಸ್ತಿ ವರ್ಗಾವಣೆಯ ನಂತರ ಕಂದಾಯ ಅಥವಾ ಪುರಸಭೆ ದಾಖಲೆಗಳಲ್ಲಿ ಹೊಸ ಮಾಲೀಕರ ಹೆಸರನ್ನು ನಮೂದಿಸುವ ಪ್ರಕ್ರಿಯೆ.",
        "hi": "संपत्ति हस्तांतरण के बाद राजस्व या नगर निगम अभिलेखों में नए मालिक का नाम दर्ज करने की प्रक्रिया।",
    },
    {
        "term": "Conveyance",
        "en": "The formal legal transfer of property title from one person to another through a written deed.",
        "kn": "ಲಿಖಿತ ಪತ್ರದ ಮೂಲಕ ಆಸ್ತಿಯ ಮಾಲೀಕತ್ವದ ಹಕ್ಕನ್ನು ವರ್ಗಾಯಿಸುವ ಕಾನೂನು ಕ್ರಿಯೆ.",
        "hi": "लिखित विलेख के माध्यम से संपत्ति के स्वामित्व का कानूनी हस्तांतरण।",
    },
    {
        "term": "Mortgage",
        "en": "Using immovable property as security for a loan until the borrowed amount is repaid.",
        "kn": "ಸಾಲಕ್ಕೆ ಭದ್ರತೆಯಾಗಿ ಸ್ಥಿರ ಆಸ್ತಿಯನ್ನು ಅಡಮಾನ ಇಡುವುದು.",
        "hi": "ऋण की सुरक्षा के रूप में अचल संपत्ति को गिरवी या बंधक रखना।",
    },
    {
        "term": "Schedule",
        "en": "The section of a deed describing the exact survey number, location, area, and four boundaries of the property.",
        "kn": "ಆಸ್ತಿಯ ಸರ್ವೆ ಸಂಖ್ಯೆ, ವಿಸ್ತೀರ್ಣ ಮತ್ತು ಚತುರ್ದಿಕ್ಕುಗಳ ಗಡಿಗಳನ್ನು ವಿವರಿಸುವ ಪತ್ರದ ಭಾಗ.",
        "hi": "विलेख का वह भाग जो संपत्ति की सर्वे संख्या, क्षेत्रफल और चारों सीमाओं का विवरण देता है।",
    },
]


def detect_legal_terms_in_document(pages: List[PageResult]) -> List[Dict[str, str]]:
    """Return glossary entries for legal terms actually appearing in the uploaded document."""
    full_text = "\n".join(p.raw_text for p in pages).lower()
    return [entry for entry in LEGAL_GLOSSARY if entry["term"].lower() in full_text]


def build_deed_analysis(
    category: str,
    pages: List[PageResult],
    entities: List[ExtractedEntity],
) -> DeedAnalysis:
    full_text = "\n".join(p.raw_text for p in pages).lower()
    rules = get_rules_for_category(category)

    exp = DEED_EXPLANATIONS.get(
        category,
        {
            "en": f"{category} is a property-related legal or administrative record. Review the extracted parties, survey details, and dates carefully against original records.",
            "kn": f"{category} ಆಸ್ತಿಗೆ ಸಂಬಂಧಿಸಿದ ಪ್ರಮುಖ ದಾಖಲೆಯಾಗಿದೆ. ಇದರಲ್ಲಿರುವ ಹೆಸರುಗಳು, ಸರ್ವೆ ಸಂಖ್ಯೆ ಮತ್ತು ದಿನಾಂಕಗಳನ್ನು ಮೂಲ ದಾಖಲೆಯೊಂದಿಗೆ ಪರಿಶೀಲಿಸಿ.",
            "hi": f"{category} संपत्ति से जुड़ा एक महत्वपूर्ण दस्तावेज़ है। इसमें दर्ज नाम, सर्वे संख्या और तिथियों का मूल रिकॉर्ड से मिलान करें।",
        },
    )

    found_clauses: List[str] = []
    for keyword, meaning in getattr(rules, "IMPORTANT_CLAUSE_KEYWORDS", []):
        if keyword in full_text:
            found_clauses.append(f"{keyword.title()}: {meaning}")
    if not found_clauses:
        found_clauses.append("Standard clauses were not explicitly matched by keyword; review full document text.")

    found_summary: Dict[str, str] = {}
    for ent in entities:
        val = ent.corrected_value or ent.original_value
        found_summary.setdefault(ent.entity_type, val)

    ta_exp, _ = translate_text(exp["en"], "தமிழ் (Tamil)")
    te_exp, _ = translate_text(exp["en"], "తెలుగు (Telugu)")
    ml_exp, _ = translate_text(exp["en"], "മലയാളം (Malayalam)")
    return DeedAnalysis(
        deed_type=category,
        purpose_explanation=exp["en"],
        kannada_explanation=exp["kn"],
        hindi_explanation=exp["hi"],
        tamil_explanation=ta_exp,
        telugu_explanation=te_exp,
        malayalam_explanation=ml_exp,
        important_clauses=found_clauses,
        rights_and_obligations=list(getattr(rules, "RIGHTS_AND_OBLIGATIONS", [])),
        found_details_summary=found_summary,
    )


def build_khata_analysis(
    category: str,
    pages: List[PageResult],
    entities: List[ExtractedEntity],
) -> Optional[KhataAnalysis]:
    full_text = "\n".join(p.raw_text for p in pages).lower()
    eff_text = re.sub(r"(?:without\s+(?:any\s+)?|no\s+|free\s+from\s+|not\s+(?:a\s+)?)b[\-\s]?khata", "", full_text)
    khata_num = next(
        ((e.corrected_value or e.original_value) for e in entities if e.entity_type == "Khata number"),
        None,
    )

    detected_type: Optional[str] = None
    if "b-khata" in eff_text or "b khata" in eff_text or "b-khata" in category.lower():
        detected_type = "B-Khata"
    elif "e-khata" in eff_text or "e khata" in eff_text or "e-khata" in category.lower():
        detected_type = "E-Khata"
    elif "a-khata" in eff_text or "a khata" in eff_text or "a-khata" in category.lower():
        detected_type = "A-Khata"
    elif "khata" in category.lower() or "khata" in eff_text or "ಖಾತಾ" in eff_text:
        detected_type = "Khata Extract / Certificate / Transfer"

    if detected_type is None and khata_num is None:
        return None

    desc_key = detected_type or "Khata Extract / Certificate / Transfer"
    desc = KHATA_DESCRIPTIONS[desc_key]
    ta_exp = desc.get("ta") or translate_text(desc["en"], "தமிழ் (Tamil)")[0]
    te_exp = desc.get("te") or translate_text(desc["en"], "తెలుగు (Telugu)")[0]
    ml_exp = desc.get("ml") or translate_text(desc["en"], "മലയാളം (Malayalam)")[0]
    return KhataAnalysis(
        khata_type_detected=detected_type,
        khata_number=khata_num,
        explanation=desc["en"],
        kannada_explanation=desc["kn"],
        hindi_explanation=desc["hi"],
        tamil_explanation=ta_exp,
        telugu_explanation=te_exp,
        malayalam_explanation=ml_exp,
    )
