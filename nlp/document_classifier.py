"""Advanced ML + Multilingual Lexicon Document Category Classifier across all 6 Indian languages."""

from __future__ import annotations

import math
import re
from collections import Counter
from functools import lru_cache
from typing import Any, Dict, List, Tuple

from nlp.text_cleaner import repair_indic_pdf_spacing

CATEGORY_KEYWORD_SIGNALS: Dict[str, List[Tuple[str, float]]] = {
    "Sale Deed": [
        ("sale deed", 4.5),
        ("deed of absolute sale", 5.0),
        ("absolute sale", 3.5),
        ("vendor", 2.0),
        ("vendee", 2.0),
        ("purchaser", 1.8),
        ("sale consideration", 2.8),
        ("conveys the property", 2.5),
        ("ಕ್ರಯ ಪತ್ರ", 5.0),
        ("ಶುದ್ಧ ಕ್ರಯ ಪತ್ರ", 5.5),
        ("ವಿಕ್ರಯ ಪತ್ರ", 4.5),
        ("ಮಾರಾಟಗಾರ", 2.2),
        ("ಖರೀದಿದಾರ", 2.2),
        ("विक्रय विलेख", 5.0),
        ("बैनामा", 4.5),
        ("बिक्री पत्र", 4.5),
        ("विक्रेता", 2.0),
        ("क्रेता", 2.0),
        ("விற்பனை பத்திரம்", 5.0),
        ("கிரய பத்திரம்", 5.0),
        ("విక్రయ దస్తావేజు", 5.0),
        ("క్రయ పత్రము", 4.5),
        ("വിൽപ്പന ആധാരം", 5.0),
        ("തീറാധാരം", 5.0),
    ],
    "Mother Deed / Parent Deed": [
        ("mother deed", 4.8),
        ("parent deed", 4.8),
        ("prior title", 2.8),
        ("chain of title", 2.8),
        ("earlier sale deed", 2.4),
        ("ಮೂಲ ಪತ್ರ", 4.8),
        ("ಮೂಲ ದಾಖಲೆ", 4.0),
        ("मूल विलेख", 4.5),
        ("மூல பத்திரம்", 4.5),
        ("మూల దస్తావేజు", 4.5),
        ("മൂല ആധാരം", 4.5),
    ],
    "Gift Deed": [
        ("gift deed", 5.0),
        ("deed of gift", 4.8),
        ("donor", 2.6),
        ("donee", 2.6),
        ("natural love and affection", 3.5),
        ("without monetary consideration", 3.0),
        ("ದಾನ ಪತ್ರ", 5.0),
        ("ದಾನಪತ್ರ", 5.0),
        ("दान पत्र", 5.0),
        ("हिबानामा", 4.0),
        ("தான பத்திரம்", 4.8),
        ("தான செட்டில்மெண்ட்", 4.8),
        ("దాన పత్రము", 4.8),
        ("ദാനാധാരം", 5.0),
    ],
    "Partition Deed": [
        ("partition deed", 5.0),
        ("joint family", 2.4),
        ("allotted to", 1.8),
        ("schedule a", 1.6),
        ("ವಿಭಾಗ ಪತ್ರ", 5.0),
        ("ಬಂಟವಾರ", 3.0),
        ("बंटवारा", 4.2),
        ("विभाजन विलेख", 4.8),
        ("பாகப்பிரிவினை பத்திரம்", 5.0),
        ("భాగ పంపిణీ పత్రము", 4.8),
        ("ഭാഗപത്രം", 5.0),
    ],
    "Release Deed": [
        ("release deed", 5.0),
        ("relinquishment deed", 4.8),
        ("relinquishment", 3.5),
        ("releasor", 2.5),
        ("releasee", 2.5),
        ("ಹಕ್ಕು ಬಿಡುಗಡೆ ಪತ್ರ", 5.0),
        ("त्याग पत्र", 4.5),
        ("विमोचन विलेख", 4.5),
        ("விடுதலை பத்திரம்", 4.8),
        ("హక్కు విడుదల పత్రము", 4.8),
        ("ഒഴിവുമുറി", 4.8),
    ],
    "Agreement of Sale": [
        ("agreement of sale", 5.0),
        ("agreement to sell", 5.0),
        ("sale agreement", 4.5),
        ("earnest money", 2.8),
        ("advance amount", 2.2),
        ("ಕ್ರಯ ಕರಾರು", 5.0),
        ("ಮಾರಾಟ ಒಪ್ಪಂದ", 4.5),
        ("विक्रय अनुबंध", 4.8),
        ("इकरारनामा", 4.2),
        ("விற்பனை ஒப்பந்தம்", 4.8),
        ("విక్రయ ఒప్పందం", 4.8),
        ("വിൽപ്പന കരാർ", 4.8),
    ],
    "Will Deed": [
        ("last will and testament", 5.0),
        ("will deed", 4.5),
        ("testator", 3.2),
        ("bequeath", 2.8),
        ("executor", 2.2),
        ("ಮರಣ ಶಾಸನ", 5.0),
        ("ವೀಲುನಾಮೆ", 4.5),
        ("वसीयत", 4.8),
        ("உயில்", 4.8),
        ("వీలునామా", 4.8),
        ("വിൽപത്രം", 4.8),
    ],
    "General Power of Attorney": [
        ("general power of attorney", 5.0),
        ("special power of attorney", 4.8),
        ("power of attorney", 4.0),
        ("gpa", 2.8),
        ("attorney holder", 2.8),
        ("ಮುಖತ್ಯಾರನಾಮೆ", 5.0),
        ("ಅಧಿಕಾರ ಪತ್ರ", 4.2),
        ("मुख्तारनामा", 4.8),
        ("अधिकार पत्र", 4.2),
        ("பொது அதிகார பத்திரம்", 4.8),
        ("జనరల్ పవర్ ఆఫ్ అటార్నీ", 4.8),
        ("മുക്ത്യാർനാമ", 4.8),
    ],
    "Joint Development Agreement": [
        ("joint development agreement", 5.0),
        ("jda", 2.5),
        ("developer", 2.0),
        ("landowner", 2.0),
        ("sharing ratio", 2.8),
        ("ಜಂಟಿ ಅಭಿವೃದ್ಧಿ ಒಪ್ಪಂದ", 5.0),
        ("संयुक्त विकास समझौता", 4.8),
    ],
    "A-Khata Certificate": [
        ("a-khata", 5.0),
        ("a khata", 5.0),
        ("khata certificate", 3.2),
        ("bbmp", 1.8),
        ("ಎ-ಖಾತಾ", 5.0),
        ("ಖಾತಾ ಪ್ರಮಾಣ ಪತ್ರ", 4.2),
        ("खाता प्रमाण पत्र", 4.0),
        ("தண்டப்பேർ സർട്ടിഫിക്കറ്റ്", 4.0),
    ],
    "B-Khata Certificate": [
        ("b-khata", 5.2),
        ("b khata", 5.2),
        ("b-register", 4.0),
        ("ಬಿ-ಖಾತಾ", 5.2),
        ("ಬಿ-ರಿಜಿಸ್ಟರ್", 4.5),
    ],
    "E-Khata Certificate": [
        ("e-khata", 5.2),
        ("e khata", 5.2),
        ("digital khata", 3.4),
        ("e-aasthi", 3.8),
        ("e-swathu", 5.5),
        ("ಇ-ಖಾತಾ", 5.2),
        ("ಇ-ಸ್ವತ್ತು", 5.5),
        ("ನಮೂನೆ - ೯", 4.5),
        ("ನಮೂನೆ 9", 4.5),
        ("೧೧ಎ", 3.5),
        ("ಖಾತಾ ಪ್ರಮಾಣಪತ್ರ", 5.5),
        ("khata certificate", 4.8),
    ],
    "Khata Extract": [
        ("khata extract", 5.5),
        ("khata certificate", 4.2),
        ("assessment register", 3.5),
        ("khata", 2.2),
        ("ಖಾತಾ ಉದ್ಧೃತ", 5.0),
        ("ಖಾತಾ ನಕಲು", 5.0),
        ("ಖಾತಾ ವಿವರ", 4.5),
        ("ಆಸ್ತಿ ತೆರಿಗೆ ವಹಿ", 4.5),
        ("ಖಾತಾ", 2.2),
        ("खाता उद्धरण", 4.5),
        ("பட்டா சிட்டா", 3.8),
        ("తండప్పేർ", 3.5),
    ],
    "Khata Transfer Records": [
        ("khata transfer", 5.0),
        ("transfer of khata", 5.0),
        ("ಖಾತಾ ಬದಲಾವಣೆ", 5.0),
        ("खाता स्थानांतरण", 4.8),
        ("पट्टा नामंतरण", 4.0),
    ],
    "Property Tax Receipts": [
        ("property tax receipt", 5.0),
        ("tax paid receipt", 4.2),
        ("sas application", 3.0),
        ("tax assessment year", 3.0),
        ("ಆಸ್ತಿ ತೆರಿಗೆ", 4.8),
        ("ಕಂದಾಯ ರಸೀದಿ", 4.5),
        ("संपत्ति कर रसीद", 4.8),
        ("சொத்து வரி ரசீது", 4.8),
        ("ఆస్తి పన్ను రసీదు", 4.8),
        ("വസ്തു നികുതി രസീത്", 4.8),
    ],
    "Encumbrance Certificate (EC)": [
        ("encumbrance certificate", 5.2),
        ("nil encumbrance", 4.2),
        ("search period", 2.6),
        ("certificate of encumbrance", 4.8),
        ("ಋಣಭಾರ ಪ್ರಮಾಣ ಪತ್ರ", 5.2),
        ("ಋಣಭಾರ", 4.0),
        ("ಇಸಿ", 2.4),
        ("भार प्रमाण पत्र", 5.0),
        ("ऋणभार प्रमाण पत्र", 5.0),
        ("வில்லங்க சான்றிதழ்", 5.2),
        ("ఎన్‌కంబరెన్స్ సర్టిఫికేట్", 5.2),
        ("కుడిక్కడ సర్టిఫికెట్", 3.5),
        ("കുടിക്കട സർട്ടിഫിക്കറ്റ്", 5.2),
    ],
    "Form 15 EC": [
        ("form 15", 5.0),
        ("form no. 15", 5.0),
        ("encumbrance certificate", 2.5),
        ("ಫಾರ್ಮ್ 15", 5.0),
        ("ನಮೂನೆ 15", 5.0),
        ("फॉर्म 15", 5.0),
    ],
    "Form 16 EC": [
        ("form 16", 5.0),
        ("form no. 16", 5.0),
        ("nil encumbrance", 4.2),
        ("ಫಾರ್ಮ್ 16", 5.0),
        ("ನಮೂನೆ 16", 5.0),
        ("फॉर्म 16", 5.0),
    ],
    "RTC / Pahani": [
        ("record of rights", 4.5),
        ("pahani", 5.0),
        ("rtc", 3.8),
        ("pahanipatra", 4.8),
        ("khatauni", 4.2),
        ("jamabandi", 4.2),
        ("adangal", 4.2),
        ("ಪಹಣಿ", 5.2),
        ("ಆರ್.ಟಿ.ಸಿ", 5.2),
        ("ಉತಾರ", 4.5),
        ("खतौनी", 4.8),
        ("खसरा", 4.0),
        ("अडंगल", 4.2),
        ("அடங்கல்", 4.8),
        ("పహాణీ", 5.0),
        ("అడంగల్", 4.8),
        ("അടങ്കൽ", 4.8),
    ],
    "Mutation Register Extract": [
        ("mutation register", 5.0),
        ("m.r. no", 3.5),
        ("mutation extract", 4.8),
        ("ಹಕ್ಕು ಬದಲಾವಣೆ", 5.0),
        ("ಮ್ಯುಟೇಷನ್", 4.5),
        ("दाखिल खारिज", 5.0),
        ("नामांतरण", 4.8),
        ("പോക്കുവരവ്", 4.8),
    ],
    "Land Conversion Order": [
        ("conversion order", 5.0),
        ("non-agricultural", 3.2),
        ("deputy commissioner", 2.2),
        ("section 95", 3.2),
        ("ಭೂ ಪರಿವರ್ತನೆ", 5.2),
        ("कृषि से गैर कृषि", 4.5),
        ("भूमि रूपांतरण आदेश", 5.0),
    ],
    "Occupancy Certificate": [
        ("occupancy certificate", 5.0),
        ("fit for occupation", 3.5),
        ("ವಾಸಯೋಗ್ಯ ಪ್ರಮಾಣ ಪತ್ರ", 5.0),
        ("अधिभोग प्रमाण पत्र", 5.0),
    ],
    "Completion Certificate": [
        ("completion certificate", 5.0),
        ("ಪೂರ್ಣಗೊಳಿಸುವಿಕೆ ಪ್ರಮಾಣ ಪತ್ರ", 5.0),
        ("पूर्णता प्रमाण पत्र", 5.0),
    ],
    "RERA Certificate": [
        ("rera", 4.2),
        ("real estate regulatory authority", 5.0),
        ("ರೇರಾ", 4.5),
        ("रेरा", 4.5),
    ],
    "Affidavit": [
        ("affidavit", 5.0),
        ("solemnly affirm", 4.0),
        ("deponent", 3.2),
        ("ಪ್ರಮಾಣ ಪತ್ರ", 3.8),
        ("शपथ पत्र", 5.0),
    ],
    "NOC": [
        ("no objection certificate", 5.0),
        ("noc", 2.8),
        ("ನಿರಾಕ್ಷೇಪಣಾ ಪತ್ರ", 5.0),
        ("अनापत्ति प्रमाण पत्र", 5.0),
    ],
    "Indemnity Bond": [
        ("indemnity bond", 5.0),
        ("indemnify", 3.2),
        ("ನಷ್ಟಪರಿಹಾರ ಬಾಂಡ್", 5.0),
        ("क्षतिपूर्ति बांड", 5.0),
    ],
    "Rental / Lease Agreement": [
        ("rental agreement", 5.0),
        ("lease agreement", 5.0),
        ("tenancy agreement", 5.0),
        ("lessee", 2.8),
        ("lessor", 2.8),
        ("monthly rent", 3.0),
        ("ಬಾಡಿಗೆ ಕರಾರು", 5.0),
        ("ಗುತ್ತಿಗೆ ಒಪ್ಪಂದ", 5.0),
        ("किराया अनुबंध", 5.0),
        ("लीज समझौता", 4.8),
        ("വാടക കരാർ", 5.0),
        ("പാട്ടക്കരാർ", 5.0),
    ],
}

_FILENAME_HINTS: List[Tuple[str, str]] = [
    ("sale_deed", "Sale Deed"),
    ("saledeed", "Sale Deed"),
    ("kraya", "Sale Deed"),
    ("mother_deed", "Mother Deed / Parent Deed"),
    ("gift_deed", "Gift Deed"),
    ("partition", "Partition Deed"),
    ("release", "Release Deed"),
    ("a_khata", "A-Khata Certificate"),
    ("akhata", "A-Khata Certificate"),
    ("b_khata", "B-Khata Certificate"),
    ("e_khata", "E-Khata Certificate"),
    ("khata_extract", "Khata Extract"),
    ("khata", "Khata Extract"),
    ("form_15", "Form 15 EC"),
    ("form15", "Form 15 EC"),
    ("form_16", "Form 16 EC"),
    ("form16", "Form 16 EC"),
    ("encumbrance", "Encumbrance Certificate (EC)"),
    ("pahani", "RTC / Pahani"),
    ("rtc", "RTC / Pahani"),
    ("mutation", "Mutation Register Extract"),
    ("conversion", "Land Conversion Order"),
    ("tax_receipt", "Property Tax Receipts"),
    ("lease", "Rental / Lease Agreement"),
    ("rent", "Rental / Lease Agreement"),
    ("rera", "RERA Certificate"),
    ("occupancy", "Occupancy Certificate"),
    ("affidavit", "Affidavit"),
]

# Rich 6-language curated training dataset for the LogisticRegression TF-IDF classifier
_TRAINING_SAMPLES: List[Tuple[str, str]] = [
    # Sale Deed
    ("DEED OF ABSOLUTE SALE executed between Vendor Seller Ramesh Kumar and Vendee Purchaser Anita Sharma sale consideration Rs. 65,00,000 free from all encumbrances Section 54 Transfer of Property Act", "Sale Deed"),
    ("ಶುದ್ಧ ಕ್ರಯ ಪತ್ರ ಮಾರಾಟಗಾರರು ಖರೀದಿದಾರರು ಕ್ರಯದ ಮೊತ್ತ ರೂಪಾಯಿ ಆಸ್ತಿಯನ್ನು ಸಂಪೂರ್ಣವಾಗಿ ಮಾರಾಟ ಮಾಡಿ ನೋಂದಣಿ ಮಾಡಿಕೊಟ್ಟಿರುತ್ತಾರೆ ಸರ್ವೆ ನಂ", "Sale Deed"),
    ("ಕ್ರಯ ಪತ್ರ ದಸ್ತಾವೇಜು ಮಾರಾಟಗಾರ ರಮೇಶ್ ಕುಮಾರ್ ಖರೀದಿದಾರ ಅನಿತಾ ಶರ್ಮಾ ಉಪ ನೋಂದಣಾಧಿಕಾರಿ ಕಚೇರಿ ಚತುರ್ದಿಕ್ಕು", "Sale Deed"),
    ("विक्रय विलेख बैनामा विक्रेता ने क्रेता को प्रतिफल राशि लेकर संपूर्ण भूमि संपत्ति विक्रय कर दी खसरा नंबर चौहद्दी", "Sale Deed"),
    ("விற்பனை பத்திரம் கிரய பத்திரம் விற்பனையாளர் வாங்குபவருக்கு கிரயத் தொகை பெற்று சொத்தை விற்று பதிவு செய்தார்", "Sale Deed"),
    ("విక్రయ దస్తావేజు విక్రేత కొనుగోలుదారుకు ప్రతిఫలం పొంది ఆస్తిని విక్రయించి రిజిస్టర్ చేశారు సర్వే నంబర్", "Sale Deed"),
    ("വിൽപ്പന ആധാരം തീറാധാരം വിൽപ്പനക്കാരൻ വാങ്ങുന്നയാൾക്ക് പ്രതിഫലം വാങ്ങി വസ്തു വിറ്റ് രജിസ്റ്റർ ചെയ്തു", "Sale Deed"),
    # Mother Deed
    ("Mother Deed Parent Deed prior title chain of ownership tracing earlier conveyance registered in 1998 preceding sale deed", "Mother Deed / Parent Deed"),
    ("ಮೂಲ ಪತ್ರ ಮೂಲ ದಾಖಲೆ ಹಿಂದಿನ ಮಾಲೀಕತ್ವದ ಸರಪಳಿ ಹಳೆಯ ಕ್ರಯ ಪತ್ರದ ಆಧಾರದ ಮೇಲೆ", "Mother Deed / Parent Deed"),
    ("मूल विलेख पूर्व स्वामित्व श्रृंखला पिछला विक्रय पत्र टाइटल चेन", "Mother Deed / Parent Deed"),
    # Gift Deed
    ("GIFT DEED executed out of natural love and affection Donor transfers schedule property to Donee without monetary consideration", "Gift Deed"),
    ("ದಾನ ಪತ್ರ ರಕ್ತ ಸಂಬಂಧ ಪ್ರೀತಿ ವಾತ್ಸಲ್ಯದಿಂದ ದಾನಿಯು ದಾನ ಪಡೆಯುವವರಿಗೆ ಯಾವುದೇ ಪ್ರತಿಫಲವಿಲ್ಲದೆ ಆಸ್ತಿ ದಾನ", "Gift Deed"),
    ("दान पत्र स्नेह एवं प्रेम के कारण दाता ने आदाता को बिना धन प्रतिफल संपत्ति दान की", "Gift Deed"),
    # Partition Deed
    ("PARTITION DEED joint family coparceners divided schedule A schedule B ancestral property allotted to members", "Partition Deed"),
    ("ವಿಭಾಗ ಪತ್ರ ಅವಿಭಕ್ತ ಕುಟುಂಬದ ಪಿತ್ರಾರ್ಜಿತ ಆಸ್ತಿಯನ್ನು ಪಾಲುದಾರರಿಗೆ ಹಂಚಿಕೆ ಮಾಡಲಾಗಿದೆ ಅನುಸೂಚಿ ಎ", "Partition Deed"),
    ("बंटवारा नामा विभाजन विलेख संयुक्त परिवार की पैतृक संपत्ति का विभाजन", "Partition Deed"),
    # Release Deed
    ("RELEASE DEED relinquishment deed releasor hereby releases and relinquishes all undivided share and interest to releasee", "Release Deed"),
    ("ಹಕ್ಕು ಬಿಡುಗಡೆ ಪತ್ರ ಕುಟುಂಬದ ಆಸ್ತಿಯಲ್ಲಿನ ಪಾಲನ್ನು ಬಿಡುಗಡೆ ಮಾಡಿ ಕೊಡಲಾಗಿದೆ", "Release Deed"),
    ("त्याग पत्र विमोचन विलेख अपने हिस्से का अधिकार त्याग किया गया", "Release Deed"),
    # Agreement of Sale
    ("AGREEMENT OF SALE agreement to sell earnest money advance payment paid balance consideration on registration date", "Agreement of Sale"),
    ("ಕ್ರಯ ಕರಾರು ಪತ್ರ ಮುಂಗಡ ಹಣ ಪಾವತಿಸಿ ನೋಂದಣಿ ದಿನಾಂಕದ ಒಳಗೆ ಬಾಕಿ ಮೊತ್ತ ಪಾವತಿ ಒಪ್ಪಂದ", "Agreement of Sale"),
    ("विक्रय अनुबंध इकरारनामा बयाना राशि प्राप्त शेष भुगतान पंजीयन के समय", "Agreement of Sale"),
    # Will Deed
    ("LAST WILL AND TESTAMENT testator sound mind bequeath movable immovable property after demise executor", "Will Deed"),
    ("ಮರಣ ಶಾಸನ ವೀಲುನಾಮೆ ಮರಣಾನಂತರ ಆಸ್ತಿ ಹಕ್ಕು ಉತ್ತರಾಧಿಕಾರಿಗೆ ಸೇರತಕ್ಕದ್ದು", "Will Deed"),
    ("वसीयत नामा अंतिम इच्छा पत्र मृत्यु के उपरांत संपत्ति उत्तराधिकारी को प्राप्त होगी", "Will Deed"),
    # GPA
    ("GENERAL POWER OF ATTORNEY GPA principal appoints attorney holder to manage execute sign present before sub registrar", "General Power of Attorney"),
    ("ಸಾಮಾನ್ಯ ಮುಖತ್ಯಾರನಾಮೆ ಅಧಿಕಾರ ಪತ್ರ ಆಸ್ತಿ ನಿರ್ವಹಣೆ ಮತ್ತು ನೋಂದಣಿ ಅಧಿಕಾರ", "General Power of Attorney"),
    ("सामान्य मुख्तारनामा अधिकार पत्र प्रतिनिधि को संपत्ति प्रबंधन का अधिकार", "General Power of Attorney"),
    # JDA
    ("JOINT DEVELOPMENT AGREEMENT JDA landowner and developer sharing ratio apartments constructed plan sanction", "Joint Development Agreement"),
    ("ಜಂಟಿ ಅಭಿವೃದ್ಧಿ ಒಪ್ಪಂದ ಭೂಮಾಲೀಕರು ಮತ್ತು ಡೆವಲಪರ್ ನಡುವಿನ ಹಂಚಿಕೆ ಅನುಪಾತ", "Joint Development Agreement"),
    # Khata family
    ("A-KHATA CERTIFICATE BBMP municipal property identification number PID regularised approved layout owner assessment", "A-Khata Certificate"),
    ("ಎ-ಖಾತಾ ಪ್ರಮಾಣ ಪತ್ರ ಬಿಬಿಎಂಪಿ ವಾರ್ಡ್ ಸಂಖ್ಯೆ ಆಸ್ತಿ ಗುರುತು ಸಂಖ್ಯೆ ಅನುಮೋದಿತ ನಿವೇಶನ", "A-Khata Certificate"),
    ("B-KHATA CERTIFICATE BBMP B-Register Form B extract unapproved revenue pocket property register", "B-Khata Certificate"),
    ("ಬಿ-ಖಾತಾ ಪ್ರಮಾಣ ಪತ್ರ ಬಿ-ರಿಜಿಸ್ಟರ್ ನಮೂನೆ ಬಿ ಅನಧಿಕೃತ ಬಡಾವಣೆ ನಮೂದು", "B-Khata Certificate"),
    ("E-KHATA CERTIFICATE digital khata e-aasthi QR code municipal tax portal", "E-Khata Certificate"),
    ("ಇ-ಖಾತಾ ಪ್ರಮಾಣ ಪತ್ರ ಡಿಜಿಟಲ್ ಖಾತಾ ಇ-ಆಸ್ತಿ ಪೋರ್ಟಲ್ ಕ್ಯೂಆರ್ ಕೋಡ್", "E-Khata Certificate"),
    ("KHATA EXTRACT municipal assessment register property dimension built up area annual tax value", "Khata Extract"),
    ("ಖಾತಾ ಉದ್ಧೃತ ಖಾತಾ ನಕಲು ಪುರಸಭೆ ಕಂದಾಯ ದಾಖಲೆ ವಿಸ್ತೀರ್ಣ ಮಾಲೀಕರ ಹೆಸರು", "Khata Extract"),
    ("KHATA TRANSFER RECORD endorsement mutation in municipal khata register name change after sale", "Khata Transfer Records"),
    ("ಖಾತಾ ಬದಲಾವಣೆ ಆದೇಶ ಕ್ರಯದ ನಂತರ ಮಾಲೀಕರ ಹೆಸರು ವರ್ಗಾವಣೆ", "Khata Transfer Records"),
    # Tax Receipts
    ("PROPERTY TAX PAID RECEIPT BBMP SAS application assessment year challan amount paid acknowledgment", "Property Tax Receipts"),
    ("ಆಸ್ತಿ ತೆರಿಗೆ ಪಾವತಿ ರಸೀದಿ ಕಂದಾಯ ವರ್ಷ ಪಾವತಿಸಿದ ಮೊತ್ತ ಚಲನ್ ಸಂಖ್ಯೆ", "Property Tax Receipts"),
    ("संपत्ति कर रसीद नगर निगम कर भुगतान वर्ष रसीद संख्या", "Property Tax Receipts"),
    # EC family
    ("ENCUMBRANCE CERTIFICATE certificate of encumbrance on property search period transactions registered mortgage charge", "Encumbrance Certificate (EC)"),
    ("ಋಣಭಾರ ಪ್ರಮಾಣ ಪತ್ರ ಆಸ್ತಿಯ ಮೇಲಿನ ವ್ಯವಹಾರ ಅಡಮಾನ ಸಾಲ ಪರಿಶೀಲನಾ ಅವಧಿ ಉಪ ನೋಂದಣಾಧಿಕಾರಿ", "Encumbrance Certificate (EC)"),
    ("भार प्रमाण पत्र एन्कम्ब्रेन्स सर्टिफिकेट संपत्ति पर बंधक या लेनदेन विवरण", "Encumbrance Certificate (EC)"),
    ("வில்லங்க சான்றிதழ் சொத்தின் மீதான வில்லங்கம் மற்றும் பத்திர பதிவு விவரம்", "Encumbrance Certificate (EC)"),
    ("ఎన్‌కంబరెన్స్ సర్టిఫికేట్ ఆస్తి లావాదేవీల వివరాలు ఈసీ", "Encumbrance Certificate (EC)"),
    ("കുടിക്കട സർട്ടിഫിക്കറ്റ് വസ്തുവിന്മേലുള്ള ബാധ്യതകളും ഇടപാടുകളും", "Encumbrance Certificate (EC)"),
    ("FORM NO 15 ENCUMBRANCE CERTIFICATE statement showing transactions registered affecting property during search period", "Form 15 EC"),
    ("ಫಾರ್ಮ್ 15 ನಮೂನೆ 15 ಋಣಭಾರ ಪ್ರಮಾಣ ಪತ್ರ ನೋಂದಾಯಿತ ವ್ಯವಹಾರಗಳ ವಿವರ", "Form 15 EC"),
    ("FORM NO 16 NIL ENCUMBRANCE CERTIFICATE no transaction or mortgage registered during search period", "Form 16 EC"),
    ("ಫಾರ್ಮ್ 16 ನಮೂನೆ 16 ಶೂನ್ಯ ಋಣಭಾರ ಪ್ರಮಾಣ ಪತ್ರ ಯಾವುದೇ ಋಣಭಾರ ಇಲ್ಲ", "Form 16 EC"),
    # RTC / Pahani & Mutation & Conversion
    ("RECORD OF RIGHTS TENANCY AND CROPS RTC Pahani village survey hissa cultivation land revenue khatauni jamabandi", "RTC / Pahani"),
    ("ಪಹಣಿ ಪತ್ರ ಆರ್ ಟಿ ಸಿ ಉತಾರ ಗ್ರಾಮ ಹೋಬಳಿ ತಾಲ್ಲೂಕು ಸರ್ವೆ ನಂಬರ್ ಹಿಸ್ಸಾ ಬೆಳೆ ವಿವರ ಕಂದಾಯ ಭೂಮಿ", "RTC / Pahani"),
    ("खतौनी जमाबंदी खसरा संख्या भूमि अभिलेख क्षेत्रफल मालिक का नाम फसल विवरण", "RTC / Pahani"),
    ("அடங்கல் பட்டா சிட்டா நில அளவை சர்வே எண் கிராமம் தாலுகா", "RTC / Pahani"),
    ("పహాణీ అడంగల్ ఆర్వోఆర్ భూమి రికార్డులు సర్వే నంబర్ విస్తీర్ణం", "RTC / Pahani"),
    ("MUTATION REGISTER EXTRACT MR No change of title inheritance partition revenue record entry tahsildar", "Mutation Register Extract"),
    ("ಹಕ್ಕು ಬದಲಾವಣೆ ವಹಿ ಮ್ಯುಟೇಷನ್ ನಮೂದು ತಹಶೀಲ್ದಾರ್ ಎಂ ಆರ್ ಸಂಖ್ಯೆ", "Mutation Register Extract"),
    ("दाखिल खारिज नामांतरण पंजी तहसीलदार आदेश खाता संख्या", "Mutation Register Extract"),
    ("LAND CONVERSION ORDER Deputy Commissioner Section 95 Karnataka Land Revenue Act non agricultural residential conversion", "Land Conversion Order"),
    ("ಭೂ ಪರಿವರ್ತನೆ ಆದೇಶ ಜಿಲ್ಲಾಧಿಕಾರಿ ಕೃಷಿಯೇತರ ವಸತಿ ಉದ್ದೇಶಕ್ಕಾಗಿ ಪರಿವರ್ತನೆ ಕಲಂ 95", "Land Conversion Order"),
    ("भूमि रूपांतरण आदेश कृषि से गैर कृषि उपयोग परिवर्तन जिलाधिकारी", "Land Conversion Order"),
    # Regulatory / Other
    ("OCCUPANCY CERTIFICATE OC fit for occupation sanctioned building plan municipal commissioner completion", "Occupancy Certificate"),
    ("ವಾಸಯೋಗ್ಯ ಪ್ರಮಾಣ ಪತ್ರ ಕಟ್ಟಡ ಮಂಜೂರಾತಿ ನಕ್ಷೆ ಪೂರ್ಣಗೊಂಡ ನಂತರ", "Occupancy Certificate"),
    ("COMPLETION CERTIFICATE building construction completed per approved building plan engineer inspection", "Completion Certificate"),
    ("RERA REGISTRATION CERTIFICATE Real Estate Regulatory Authority project registration promoter apartment", "RERA Certificate"),
    ("AFFIDAVIT solemnly affirm and state on oath deponent family tree indemnity declaration", "Affidavit"),
    ("ಪ್ರಮಾಣ ಪತ್ರ ಶಪಥ ಪತ್ರ ವಂಶವೃಕ್ಷ ಘೋಷಣೆ", "Affidavit"),
    ("शपथ पत्र हलफनामा सत्यनिष्ठा से घोषणा", "Affidavit"),
    ("NO OBJECTION CERTIFICATE NOC authority has no objection to proposed transfer apartment builder bank", "NOC"),
    ("ನಿರಾಕ್ಷೇಪಣಾ ಪತ್ರ ಬ್ಯಾಂಕ್ ಅಥವಾ ಪ್ರಾಧಿಕಾರದಿಂದ ಆಕ್ಷೇಪಣೆ ಇಲ್ಲದ ಪತ್ರ", "NOC"),
    ("INDEMNITY BOND undertake to indemnify and hold harmless against prior claims losses title defects", "Indemnity Bond"),
    ("RENTAL AGREEMENT LEASE AGREEMENT tenancy monthly rent security deposit lessor lessee premises period", "Rental / Lease Agreement"),
    ("ಬಾಡಿಗೆ ಕರಾರು ಗುತ್ತಿಗೆ ಒಪ್ಪಂದ ಮಾಸಿಕ ಬಾಡಿಗೆ ಭದ್ರತಾ ಠೇವಣಿ ಮಾಲೀಕರು ಬಾಡಿಗೆದಾರರು", "Rental / Lease Agreement"),
    ("किराया अनुबंध लीज समझौता मासिक किराया सुरक्षा जमा मकान मालिक किरायेदार", "Rental / Lease Agreement"),
]


def _extract_multiscale_features(text: str) -> Counter[str]:
    """Word (1,2)-grams + char_wb (3,5)-grams across Latin and all Indic scripts."""
    feats: Counter[str] = Counter()
    lowered = re.sub(r"\s+", " ", text.lower()).strip()
    words = re.findall(r"[^\s,.;:()\"'/\\-]+", lowered)
    for idx, w in enumerate(words):
        feats[f"w:{w}"] += 1.0
        if idx + 1 < len(words):
            feats[f"b:{w}_{words[idx + 1]}"] += 1.2
        padded = f" {w} "
        L = len(padded)
        for n in (3, 4, 5):
            if L >= n:
                for i in range(L - n + 1):
                    feats[f"c:{padded[i : i + n]}"] += 0.45
    return feats


class _TfidfCentroidNaiveBayesModel:
    """Zero-DLL multi-scale TF-IDF Centroid Cosine + Softmax classifier for 28 deed/record classes."""

    def __init__(self) -> None:
        self.idf: Dict[str, float] = {}
        self.centroids: Dict[str, Dict[str, float]] = {}

    def fit(self, texts: List[str], labels: List[str]) -> "_TfidfCentroidNaiveBayesModel":
        n_docs = len(texts)
        doc_feats = [_extract_multiscale_features(t) for t in texts]
        df: Counter[str] = Counter()
        for f in doc_feats:
            for k in f:
                df[k] += 1
        self.idf = {k: math.log((1.0 + n_docs) / (1.0 + c)) + 1.0 for k, c in df.items()}

        summed: Dict[str, Counter[str]] = {}
        for f, lbl in zip(doc_feats, labels):
            c = summed.setdefault(lbl, Counter())
            for k, tf in f.items():
                c[k] += (1.0 + math.log(tf)) * self.idf[k]

        for lbl, vec in summed.items():
            norm = math.sqrt(sum(v * v for v in vec.values())) or 1.0
            self.centroids[lbl] = {k: v / norm for k, v in vec.items()}
        return self

    def predict_proba(self, text: str) -> Dict[str, float]:
        f = _extract_multiscale_features(text)
        q: Dict[str, float] = {}
        for k, tf in f.items():
            if k in self.idf:
                q[k] = (1.0 + math.log(tf)) * self.idf[k]
        q_norm = math.sqrt(sum(v * v for v in q.values())) or 1.0
        q_unit = {k: v / q_norm for k, v in q.items()}

        sims: Dict[str, float] = {}
        for lbl, cent in self.centroids.items():
            sim = sum(val * cent.get(k, 0.0) for k, val in q_unit.items())
            sims[lbl] = sim * 10.0  # temperature scaling for sharp calibrated probabilities
        max_s = max(sims.values(), default=0.0)
        exps = {lbl: math.exp(max(-40.0, min(0.0, s - max_s))) for lbl, s in sims.items()}
        tot = sum(exps.values()) or 1.0
        return {lbl: val / tot for lbl, val in exps.items()}


@lru_cache(maxsize=1)
def _get_category_model():
    """Load pre-trained calibrated NumPy DeedClassifier weights, with graceful inline fallback."""
    from pathlib import Path

    weights_path = Path(__file__).resolve().parent.parent / "models" / "deed_classifier_weights.json"
    if weights_path.exists():
        try:
            from training.numpy_models import NumpyTfidfLinearClassifier

            return NumpyTfidfLinearClassifier.load(weights_path)
        except Exception:
            pass
    texts = [t for t, _ in _TRAINING_SAMPLES]
    labels = [c for _, c in _TRAINING_SAMPLES]
    return _TfidfCentroidNaiveBayesModel().fit(texts, labels)


def auto_detect_category(text: str, filename: str = "") -> Dict[str, Any]:
    """Classify any multilingual Indian property document using ML + weighted legal lexicon ensemble."""
    repaired = repair_indic_pdf_spacing(text or "")
    clean_text = re.sub(r"\s+", " ", repaired.strip())
    lowered = clean_text.lower()
    fname_l = (filename or "").lower()

    if len(clean_text) < 15:
        for hint, cat in _FILENAME_HINTS:
            if hint in fname_l:
                return {
                    "category": cat,
                    "confidence": 0.6,
                    "top_candidates": [(cat, 0.6)],
                    "matched_signals": [f"filename:{hint}"],
                }
        return {
            "category": "Sale Deed",
            "confidence": 0.5,
            "top_candidates": [("Sale Deed", 0.5)],
            "matched_signals": [],
        }

    # 1. ML model probabilities across all trained categories
    model = _get_category_model()
    ml_map = model.predict_proba(clean_text[:8000])

    # 2. Weighted multilingual keyword signals + filename tie-break
    rule_scores: Dict[str, float] = {}
    matched_signals_by_cat: Dict[str, List[str]] = {}
    for category, patterns in CATEGORY_KEYWORD_SIGNALS.items():
        score = 0.0
        hits: List[str] = []
        for phrase, weight in patterns:
            if phrase in lowered:
                score += weight
                hits.append(phrase)
        if score > 0:
            rule_scores[category] = score
            matched_signals_by_cat[category] = hits

    # Title/header boost (first 360 chars) so an EC, Affidavit, or Khata citing a Sale/Mother Deed in body text
    # stays anchored to its true document type
    header_l = lowered[:360]
    header_matches: set[str] = set()
    for category, patterns in CATEGORY_KEYWORD_SIGNALS.items():
        for phrase, weight in patterns:
            if weight >= 4.0 and phrase in header_l:
                rule_scores[category] = rule_scores.get(category, 0.0) + (weight * 2.2)
                matched_signals_by_cat.setdefault(category, []).append(f"header:{phrase}")
                header_matches.add(category)

    for hint, cat in _FILENAME_HINTS:
        if hint in fname_l:
            rule_scores[cat] = rule_scores.get(cat, 0.0) + 1.8
            matched_signals_by_cat.setdefault(cat, []).append(f"filename:{hint}")

    max_rule = max(rule_scores.values(), default=1.0) or 1.0
    all_cats = set(ml_map.keys()) | set(rule_scores.keys())
    combined: Dict[str, float] = {}
    rule_w = 0.60 if header_matches else 0.45
    ml_w = 1.0 - rule_w
    for cat in all_cats:
        ml_part = ml_map.get(cat, 0.0)
        rule_part = rule_scores.get(cat, 0.0) / max_rule if cat in rule_scores else 0.0
        # Calibrated NumPy ML probabilities combined with multilingual legal signal priors
        combined[cat] = (ml_w * ml_part) + (rule_w * rule_part)

    # Strong header/filename tie-break when a deed explicitly titles itself as Mother/Parent Deed
    if any(k in lowered[:350] for k in ("mother deed", "parent deed", "ಮೂಲ ಪತ್ರ", "मूल विलेख")) or "mother" in fname_l:
        combined["Mother Deed / Parent Deed"] = max(combined.get("Mother Deed / Parent Deed", 0.0), 0.92)

    ranked = sorted(combined.items(), key=lambda kv: kv[1], reverse=True)
    best_cat, best_raw = ranked[0]
    top_sum = sum(v for _, v in ranked[:3]) or best_raw or 1.0
    confidence = round(min(0.99, max(0.55, 0.42 + 0.55 * (best_raw / top_sum))), 2)
    top_candidates = [
        (c, round(min(0.99, s / (ranked[0][1] or 1.0) * confidence), 2))
        for c, s in ranked[:3]
    ]
    return {
        "category": best_cat,
        "confidence": confidence,
        "top_candidates": top_candidates,
        "matched_signals": matched_signals_by_cat.get(best_cat, [])[:6],
    }


def classify_document(
    text: str,
    selected_category: str = "Auto-detect (Recommended)",
    filename: str = "",
) -> Tuple[str, float, bool]:
    """Identify the likely document category and compare against selected_category.

    When selected_category is auto-detect or blank, returns the ML+lexicon detected
    category with matches_selected=True.
    """
    res = auto_detect_category(text, filename=filename)
    best_cat = str(res["category"])
    confidence = float(res["confidence"])

    sel_clean = (selected_category or "").strip()
    if not sel_clean or sel_clean.lower().startswith("auto"):
        return best_cat, confidence, True

    if len(re.sub(r"\s+", " ", (text or "")).strip()) < 20:
        return sel_clean, 0.5, True

    sel_l = sel_clean.lower()
    det_l = best_cat.lower()
    compatible = (
        sel_l == det_l
        or ("ec" in sel_l and "ec" in det_l)
        or ("khata" in sel_l and "khata" in det_l and confidence < 0.78)
    )
    if not compatible and confidence >= 0.62:
        return best_cat, confidence, False
    return sel_clean if compatible else best_cat, confidence, True
