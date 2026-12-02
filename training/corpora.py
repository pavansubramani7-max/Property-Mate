"""Multilingual training corpora & strict zero-leakage auditing for Property-Mate ML models.

All training templates use distinct names, survey numbers, registration codes, and phrasing
completely independent from `evaluation/benchmark_dataset.py`.
"""

from __future__ import annotations

import random
import re
from typing import Dict, List, Sequence, Tuple

import numpy as np


_CATEGORY_MULTILINGUAL_SEEDS: Dict[str, List[str]] = {
    "Sale Deed": [
        "DEED OF ABSOLUTE SALE executed between Vendor Sri Narasimha Murthy and Vendee Smt. Deepika Deshmukh for total sale consideration Rs. 88,00,000 under Section 54 Transfer of Property Act free from all encumbrances",
        "ABSOLUTE SALE DEED registered at SRO Yelahanka conveying Schedule Property bearing Sy No 144/2 measuring 2400 sq ft absolute title quiet enjoyment perpetual ownership",
        "CONVEYANCE DEED OF IMMOVABLE PROPERTY Vendor sells assigns transfers all right title interest unto Purchaser upon receipt of full consideration by RTGS demand draft",
        "ಶುದ್ಧ ಕ್ರಯ ಪತ್ರ ಮಾರಾಟಗಾರರಾದ ಶ್ರೀ ಕೆಂಪೇಗೌಡ ಇವರು ಖರೀದಿದಾರರಾದ ಶ್ರೀಮತಿ ಸುನೀತಾ ರವರಿಗೆ ರೂ ೬೨ ಲಕ್ಷ ಕ್ರಯದ ಮೊತ್ತಕ್ಕೆ ಸಂಪೂರ್ಣ ಹಕ್ಕು ಬಾಧ್ಯತೆಗಳೊಂದಿಗೆ ಮಾರಾಟ ಮಾಡಿರುವ ಕ್ರಯಪತ್ರ",
        "ಕ್ರಯ ಪತ್ರ ಉಪ ನೋಂದಣಿ ಕಚೇರಿ ಜಯನಗರ ಚೆಕ್ಕುಬಂದಿ ಪೂರ್ವ ಪಶ್ಚಿಮ ಉತ್ತರ ದಕ್ಷಿಣ ಕ್ರಯದ ಹಣ ಪಾವತಿ ಸ್ವೀಕೃತಿ",
        "विक्रय विलेख पंजीकृत बैनामा विक्रेता श्री हरीश तिवारी क्रेता श्रीमती पूजा वर्मा को प्रतिफल धनराशि प्राप्त कर पूर्ण स्वामित्व अंतरित किया गया संपत्ति अनुसूची",
        "விற்பனை பத்திரம் கிரய பத்திரம் விற்பனையாளர் திரு செந்தில் குமார் வாங்குபவர் திருமதி அனிதா முழு கிரயத் தொகை பெற்று உரிமை மாற்றம் செய்த பத்திரம்",
        "విక్రయ దస్తావేజు క్రయ పత్రము విక్రేత శ్రీ రామ్మోహన్ రావు కొనుగోలుదారు శ్రీమతి లత పూర్తి విక్రయ ధర చెల్లించి సంపూర్ణ హక్కులు బదిలీ",
        "വിൽപ്പന ആധാരം തീറാധാരം വിൽപ്പനക്കാരൻ ശ്രീ സുരേഷ് ബാബു വാങ്ങുന്നയാൾ ശ്രീമതി രമ്യ നായർ മുഴുവൻ വിലയും കൈപ്പറ്റി ഉടമസ്ഥാവകാശം കൈമാറി",
    ],
    "Mother Deed / Parent Deed": [
        "MOTHER DEED tracing prior root of title and chain of parent ownership derived from previous registered document of 1998 predecessor in title",
        "PARENT TITLE DEED prior conveyance tracing historical ownership root deed from original grantee devolution of title",
        "ಮೂಲ ಪತ್ರ ಪೂರ್ವಿಕರ ಆಸ್ತಿ ಪತ್ರ ಹಿಂದಿನ ಕ್ರಯ ಪತ್ರದಿಂದ ಬಂದ ಹಕ್ಕು ಮತ್ತು ಮೂಲ ದಾಖಲೆ ಸರಪಳಿ",
        "मूल स्वामित्व विलेख पूर्ववर्ती पंजीकृत दस्तावेज़ से प्राप्त ऐतिहासिक स्वत्वाधिकार श्रृंखला",
        "தாய் பத்திரம் மூலப் பத்திரம் முன்னாள் உரிமையாளரிடமிருந்து வந்த உரிமை சங்கிலி",
        "మాతృ దస్తావేజు పూర్వపు రిజిస్టర్డ్ డాక్యుమెంట్ ఆధారంగా వచ్చిన హక్కుల చరిత్ర",
        "തായ് ആധാരം മുൻകാല ഉടമസ്ഥാവകാശ രേഖയും കൈവശാവകാശ ചരിത്രവും",
    ],
    "Gift Deed": [
        "DEED OF GIFT executed by Donor father out of natural love and affection without any monetary consideration unto Donee daughter accepted possession Section 122 Transfer of Property Act",
        "REGISTERED GIFT SETTLEMENT DEED Hiba voluntary transfer without exchange of money natural love and affection accepted by donee",
        "ದಾನ ಪತ್ರ ದಾನಿ ಶ್ರೀಮತಿ ಶಾರದಮ್ಮ ಇವರು ದಾನಗ್ರಹೀತ ಮಗನಿಗೆ ಹಣದ ಪ್ರತಿಫಲವಿಲ್ಲದೆ ಪ್ರೀತಿ ವಾತ್ಸಲ್ಯದಿಂದ ಕೊಟ್ಟ ಉಡುಗೊರೆ ಪತ್ರ",
        "दान विलेख दाता ने स्वाभाविक प्रेम एवं स्नेह के कारण बिना किसी मौद्रिक प्रतिफल के आदाता को अचल संपत्ति दान स्वरूप प्रदान की",
        "தானப் பத்திரம் இனாம் செட்டில்மெண்ட் பத்திரம் எவ்வித பணப் பரிமாற்றமும் இன்றி இயற்கையான அன்பால் வழங்கப்பட்ட பத்திரம்",
        "దానపత్రము గిఫ్ట్ డీడ్ ఆర్థిక ప్రతిఫలం లేకుండా సహజమైన ప్రేమ ఆప్యాయతలతో బహుమతిగా ఇచ్చిన దస్తావేజు",
        "ദാനാധാരം ഇഷ്ടദാന ആധാരം പണം കൈമാറ്റമില്ലാതെ സ്നേഹവാത്സല്യത്താൽ കൈമാറിയ സ്വത്ത്",
    ],
    "Partition Deed": [
        "DEED OF FAMILY PARTITION dividing ancestral joint Hindu family immovable properties by metes and bounds into Schedule A Schedule B and Schedule C shares among coparceners",
        "REGISTERED PARTITION DEED allotting separate exclusive shares to co-owners legal heirs dividing joint family agricultural lands",
        "ವಿಭಾಗ ಪತ್ರ ಕುಟುಂಬದ ಜಂಟಿ ಆಸ್ತಿಯನ್ನು ವಾರಸುದಾರರ ನಡುವೆ ಎ ಬಿ ಸಿ ಅನುಸೂಚಿಯಂತೆ ಹಂಚಿಕೆ ಮಾಡಿಕೊಂಡ ಪಾಲು ವಿಭಾಗ ಪತ್ರ",
        "बंटवारा विलेख पैतृक संयुक्त परिवार की संपत्ति का सहदायिकों के बीच मेड़ और सीमा द्वारा विभाजन अनुसूची क ख",
        "பாகப் பிரிவினை பத்திரம் கூட்டு குடும்ப பூர்வீக சொத்தை வாரிசுதாரர்களுக்கு இடையே பாகம் பிரித்த பத்திரம்",
        "భాగ పంపిణీ దస్తావేజు ఉమ్మడి కుటుంబ ఆస్తులను వారసుల మధ్య సరిహద్దుల ప్రకారం పంచుకున్న విభజన పత్రం",
        "ഭാഗപത്രം കൂട്ടുകുടുംബ സ്വത്ത് അവകാശികൾക്കിടയിൽ അതിരുകൾ തിരിച്ച് വീതിച്ച ആധാരം",
    ],
    "Release Deed": [
        "DEED OF RELEASE RELINQUISHMENT where Releasor sister releases relinquishes all undivided share right title interest in favour of Releasee brother",
        "RELINQUISHMENT DEED giving up coparcenary claim in ancestral property absolutely in favour of co-sharer releasee",
        "ಹಕ್ಕು ಬಿಡುಗಡೆ ಪತ್ರ ಕುಟುಂಬದ ಆಸ್ತಿಯಲ್ಲಿರುವ ಪಾಲನ್ನು ಸಹೋದರಿಗೆ ಸಂಪೂರ್ಣವಾಗಿ ಬಿಟ್ಟುಕೊಟ್ಟ ಹಕ್ಕು ತ್ಯಾಗ ಪತ್ರ",
        "हक त्याग विलेख निर्मुक्ति विलेख सह-स्वामी ने पैतृक संपत्ति में अपना अविभाजित हिस्सा स्वेच्छा से छोड़ दिया",
        "விடுதலைப் பத்திரம் உரிமை விட்டுக்கொடுப்பு பத்திரம் பொது சொத்தில் உள்ள பங்கை விடுவித்த ஆவணம்",
        "హక్కు విడుదల దస్తావేజు ఉమ్మడి ఆస్తిలో తన వాటాను సహోదరుని పేరిట వదులుకున్న రిలీజ్ డీడ్",
        "ഒഴിയാധാരം അവകാശ വിടുതൽ ആധാരം കൂട്ടവകാശത്തിൽ നിന്നുള്ള ഓഹരി പൂർണ്ണമായി വിട്ടുകൊടുത്ത രേഖ",
    ],
    "Agreement of Sale": [
        "AGREEMENT OF SALE executory contract to sell property within 90 days upon payment of advance earnest money token amount balance payable at registration",
        "SALE AGREEMENT Memorandum of Understanding agreeing to execute registered sale deed upon clearance of title and obtaining khata",
        "ಕ್ರಯದ ಕರಾರು ಪತ್ರ ಮುಂಗಡ ಹಣ ನೀಡಿ ೯೦ ದಿನಗಳ ಒಳಗಾಗಿ ಶುದ್ಧ ಕ್ರಯಪತ್ರ ನೋಂದಾಯಿಸಿಕೊಳ್ಳಲು ಮಾಡಿಕೊಂಡ ಒಪ್ಪಂದ",
        "विक्रय अनुबंध इकरारनामा बयाना राशि प्राप्त कर निश्चित अवधि में विक्रय विलेख निष्पादित करने का करार",
        "விற்பனை ஒப்பந்தம் கிரய அக்ரிமெண்ட் முன்பணம் பெற்று குறிப்பிட்ட காலத்தில் பத்திரப்பதிவு செய்ய ஒப்பந்தம்",
        "విక్రయ ఒప్పందం సేల్ అగ్రిమెంట్ బయానా మొత్తం చెల్లించి రిజిస్ట్రేషన్ చేయించుకోవడానికి కుదుర్చుకున్న ఒప్పందం",
        "വിൽപ്പന കരാർ അഡ്വാൻസ് തുക കൈപ്പറ്റി നിശ്ചിത കാലാവധിയിൽ തീറാധാരം രജിസ്റ്റർ ചെയ്യാനുള്ള കരാർ",
    ],
    "Will Deed": [
        "LAST WILL AND TESTAMENT executed by Testator of sound disposing mind appointing Executor bequeathing self acquired residential property to legal beneficiaries after demise",
        "REGISTERED WILL testamentary disposition revoking all previous wills bequeathing movable and immovable assets to legatee",
        "ಮರಣ ಶಾಸನ ಉಯಿಲು ಪತ್ರ ಸ್ವಯಾರ್ಜಿತ ಆಸ್ತಿಯನ್ನು ಮರಣಾನಂತರ ವಾರಸುದಾರರಿಗೆ ಸೇರತಕ್ಕದ್ದೆಂದು ಬರೆದ ಅಂತಿಮ ಉಯಿಲು",
        "अंतिम वसीयत नामा वसीयतकर्ता ने स्वस्थ चित्त से मृत्यु के पश्चात स्वअर्जित संपत्ति उत्तराधिकारियों को प्रदान की",
        "உயில் சாசனம் உயில் எழுதுபவர் சுயநினைவுடன் தனது சுயசம்பாத்திய சொத்தை வாரிசுக்கு எழுதிய உயில்",
        "వీలునామా మరణ శాసనము తన స్వీయార్జిత ఆస్తిని తదనంతరం వారసులకు చెందేలా రాసిన వీలునామా",
        "വിൽപ്പത്രം മരണപത്രം സ്വയാർജ്ജിത സ്വത്ത് മരണശേഷം അവകാശികൾക്ക് ലഭിക്കുന്നതിനായി എഴുതിയ ഒസ്യത്ത്",
    ],
    "General Power of Attorney": [
        "GENERAL POWER OF ATTORNEY GPA nominating lawful attorney agent to appear before sub registrar sign execute deeds manage develop property",
        "IRREVOCABLE POWER OF ATTORNEY authorizing constituted attorney to apply for municipal sanctions represent before revenue courts",
        "ಸಾಮಾನ್ಯ ಅಧಿಕಾರ ಪತ್ರ ಜಿಪಿಎ ಆಸ್ತಿ ನಿರ್ವಹಣೆ ಹಾಗೂ ಕಚೇರಿ ವ್ಯವಹಾರಗಳಿಗೆ ಅಧಿಕೃತ ಪ್ರತಿನಿಧಿಯನ್ನು ನೇಮಿಸಿರುವ ಪತ್ರ",
        "सामान्य मुख्तारनामा जीपीए संपत्ति के प्रबंधन और पंजीयक कार्यालय में प्रतिनिधित्व हेतु अधिकृत प्रतिनिधि नियुक्ति",
        "பொது அதிகார பத்திரம் ஜிபிஏ சொத்தை நிர்வகிக்கவும் சார்பதிவாளர் அலுவலகத்தில் கையொப்பமிடவும் அதிகாரம் வழங்கல்",
        "జనరల్ పవర్ ఆఫ్ అటార్నీ జిపిఎ ఆస్తి నిర్వహణ మరియు రిజిస్ట్రేషన్ వ్యవహారాలకు ప్రతినిధిని నియమించిన పత్రం",
        "പവർ ഓഫ് അറ്റോർണി ജിപിഎ സ്വത്ത് കാര്യങ്ങൾ നടത്തുന്നതിനും രേഖകളിൽ ഒപ്പിടുന്നതിനും ചുമതലപ്പെടുത്തിയ അധികാരപത്രം",
    ],
    "Joint Development Agreement": [
        "JOINT DEVELOPMENT AGREEMENT JDA entered between Landowner and Developer Builder sharing 40 percent landowner built up area and 60 percent developer residential apartment complex",
        "DEVELOPMENT AGREEMENT with supplementary sharing agreement RERA apartment construction landowner developer ratio",
        "ಜಂಟಿ ಅಭಿವೃದ್ಧಿ ಒಪ್ಪಂದ ಜೆಡಿಎ ಭೂಮಾಲೀಕರು ಮತ್ತು ಬಿಲ್ಡರ್ ನಡುವೆ ಶೇಕಡಾ ೪೦-೬೦ ಅಪಾರ್ಟ್‌ಮೆಂಟ್ ಹಂಚಿಕೆ ಕರಾರು",
        "संयुक्त विकास अनुबंध जेडीए भूस्वामी और बिल्डर डेवलपर के मध्य निर्मित क्षेत्रफल साझा करने का करार",
        "கூட்டு மேம்பாட்டு ஒப்பந்தம் நில உரிமையாளர் மற்றும் பில்டர் இடையே கட்டிட பகிர்வு ஒப்பந்தம்",
        "జాయింట్ డెవలప్‌మెంట్ అగ్రిమెంట్ భూయజమాని మరియు బిల్డర్ మధ్య అపార్ట్‌మెంట్ నిర్మాణ వాటా ఒప్పందం",
        "സംയുക്ത വികസന കരാർ ഭൂവുടമയും ബിൽഡറും തമ്മിലുള്ള ഫ്ലാറ്റ് നിർമ്മാണ പങ്കാളിത്ത കരാർ",
    ],
    "A-Khata Certificate": [
        "BRUHAT BENGALURU MAHANAGARA PALIKE BBMP A-KHATA CERTIFICATE UTTARA PATRA assessment register confirming approved layout residential property tax paid",
        "A KHATA CERTIFICATE ISSUED BY MUNICIPAL CORPORATION SAS property identification PID valid building plan sanction",
        "ಬಿಬಿಎಂಪಿ ಎ ಖಾತಾ ಪ್ರಮಾಣಪತ್ರ ಉತ್ತರ ಪತ್ರ ಪಿಐಡಿ ಸಂಖ್ಯೆ ನಿಯಮಿತ ತೆರಿಗೆ ಪಾವತಿ ಮತ್ತು ಅನುಮೋದಿತ ನಿವೇಶನ",
        "नगर निगम ए खाता प्रमाणपत्र अनुमोदित लेआउट संपत्ति पहचान संख्या एवं नियमित कर निर्धारण रिकॉर्ड",
        "மாநகராட்சி ஏ பட்டா சான்றிதழ் அங்கீகரிக்கப்பட்ட மனை சொத்து வரி மதிப்பீட்டு பதிவு",
        "మున్సిపల్ ఎ ఖాతా సర్టిఫికెట్ ఆమోదిత లేఅవుట్ ఆస్తి పన్ను మదింపు ధృవీకరణ పత్రం",
        "മുനിസിപ്പൽ എ ഖാതാ സർട്ടിഫിക്കറ്റ് അംഗീകൃത പ്ലോട്ട് കെട്ടിട നികുതി വിലയിരുത്തൽ രേഖ",
    ],
    "B-Khata Certificate": [
        "BBMP B-KHATA EXTRACT REGISTER OF REVENUE SITES B-REGISTER Section 108A irregular unapproved revenue layout tax ledger",
        "B KHATA CERTIFICATE FORM B REGISTER non-converted revenue site entry pending betterment charges",
        "ಬಿ ಖಾತಾ ನಮೂನೆ ಬಿ ರಿಜಿಸ್ಟರ್ ಅನಧಿಕೃತ ಕಂದಾಯ ನಿವೇಶನ ತೆರಿಗೆ ವಹಿ ಅಭಿವೃದ್ಧಿ ಶುಲ್ಕ ಬಾಕಿ ದಾಖಲೆ",
        "बी खाता रजिस्टर अनियमित राजस्व भूखंड कर लेखा विवरण बेटरमेंट शुल्क लंबित",
        "பி பட்டா பி பதிவேடு அங்கீகாரமற்ற வருவாய் மனை வரிப் பதிவேடு",
        "బి ఖాతా రిజిస్టర్ అనధికారిక రెవెన్యూ ప్లాట్ పన్ను ఖాతా వివరాలు",
        "ബി ഖാതാ രജിസ്റ്റർ ക്രമപ്പെടുത്താത്ത റവന്യൂ പ്ലോട്ട് നികുതി രജിസ്റ്റർ",
    ],
    "E-Khata Certificate": [
        "E-KHATA DIGITAL KHATA FORM 9 AND FORM 11B e-Swathu Panchatantra e-Aasthi QR verified digital property record",
        "PANCHAYAT E-SWATHU E-KHATA CERTIFICATE online digital mutation PID verified QR code Karnataka eAasthi",
        "ಇ-ಖಾತಾ ಡಿಜಿಟಲ್ ಖಾತಾ ಇ-ಸ್ವತ್ತು ನಮೂನೆ ೯ ಮತ್ತು ೧೧ಬಿ ಗ್ರಾಮ ಪಂಚಾಯತಿ ಆನ್‌ಲೈನ್ ಆಸ್ತಿ ದಾಖಲೆ",
        "ई-खाता डिजिटल संपत्ति प्रमाणपत्र ऑनलाइन सत्यापित क्यूआर कोड ग्रामीण एवं शहरी रिकॉर्ड",
        "இ-பட்டா டிஜிட்டல் கணினி பட்டா ஆன்லைன் சரிபார்க்கப்பட்ட சொத்து ஆவணம்",
        "ఇ-ఖాతా డిజిటల్ ఆస్తి పత్రం ఆన్‌లైన్ ధృవీకరించబడిన డిజిటల్ ఖాతా",
        "ഇ-ഖാതാ ഡിജിറ്റൽ പ്രോപ്പർട്ടി സർട്ടിഫിക്കറ്റ് ഓൺലൈൻ ക്യുആർ പരിശോധിച്ച രേഖ",
    ],
    "Khata Extract": [
        "KHATA EXTRACT FORM EXTRACT ASSESSMENT REGISTER showing annual municipal tax valuation plinth area floor wise measurement owner column",
        "MUNICIPAL KHATA EXTRACT details of property dimensions east-west north-south measurements assessed value",
        "ಖಾತಾ ಉತಾರ ವಾರ್ಷಿಕ ತೆರಿಗೆ ಮೌಲ್ಯಮಾಪನ ಕಟ್ಟಡದ ವಿಸ್ತೀರ್ಣ ಮತ್ತು ಮಾಲೀಕರ ವಿವರಗಳನ್ನೊಳಗೊಂಡ ಖಾತಾ ನಕಲು",
        "खाता उद्धरण नगर निगम संपत्ति कर मूल्यांकन और माप विवरण पत्रक",
        "பட்டா சிட்டா நகல் சொத்து அளவீடு மற்றும் வருடாந்திர வரி விவரம்",
        "ఖాతా సారం ఆస్తి కొలతలు మరియు వార్షిక పన్ను మదింపు పట్టిక",
        "ഖാതാ എക്സ്ട്രാക്റ്റ് കെട്ടിട വിസ്തീർണ്ണവും വാർഷിക നികുതി വിലയിരുത്തലും",
    ],
    "Khata Transfer Records": [
        "KHATA TRANSFER ENDORSEMENT MUTATION ORDER transferring municipal khata assessment from vendor name to purchaser name",
        "APPLICATION AND ORDER FOR KHATA TRANSFER Sakala acknowledgement municipal katha change of khatedar",
        "ಖಾತಾ ವರ್ಗಾವಣೆ ಆದೇಶ ಹಿಂದಿನ ಮಾಲೀಕರ ಹೆಸರಿನಿಂದ ಖರೀದಿದಾರರ ಹೆಸರಿಗೆ ಖಾತಾ ಬದಲಾವಣೆ ಹಿಂಬರಹ",
        "खाता नामांतरण हस्तांतरण आदेश विक्रेता के नाम से क्रेता के नाम संपत्ति अभिलेख संशोधन",
        "பட்டா பெயர் மாற்றம் உத்தரவு பழைய உரிமையாளரிடமிருந்து புதிய வாங்குபவருக்கு மாற்றம்",
        "ఖాతా బదిలీ ఉత్తర్వు విక్రేత పేరు నుండి కొనుగోలుదారు పేరుకు ఖాతా మార్పిడి",
        "ഖാതാ കൈമാറ്റ ഉത്തരവ് മുൻ ഉടമയുടെ പേരിൽ നിന്ന് വാങ്ങുന്നയാളുടെ പേരിലേക്ക് മാറ്റിയ രേഖ",
    ],
    "Property Tax Receipts": [
        "PROPERTY TAX PAID RECEIPT SAS challan financial year 2024-25 receipt number acknowledgement municipal revenue cess paid",
        "TAX RECEIPT ONLINE PAYMENT ACKNOWLEDGEMENT BBMP property tax paid receipt no nil arrears",
        "ಆಸ್ತಿ ತೆರಿಗೆ ಪಾವತಿ ರಸೀದಿ ೨೦೨೪-೨೫ನೇ ಸಾಲಿನ ಕಂದಾಯ ಮತ್ತು ಸೆಸ್ ಪಾವತಿ ಚಲನ್",
        "संपत्ति कर भुगतान रसीद वित्तीय वर्ष नगर पालिका कर चालान बकाया शून्य",
        "சொத்து வரி செலுத்திய ரசீது நிதியாண்டு மாநகராட்சி வரி ரசீது",
        "ఆస్తి పన్ను చెల్లింపు రసీదు ఆర్థిక సంవత్సరం మున్సిపల్ పన్ను చలాన్",
        "വസ്തു നികുതി അടച്ച രസീത് സാമ്പത്തിക വർഷം മുനിസിപ്പൽ നികുതി ചലാൻ",
    ],
    "Encumbrance Certificate (EC)": [
        "ENCUMBRANCE CERTIFICATE DEPARTMENT OF STAMPS AND REGISTRATION period 01-04-2004 to 31-03-2025 showing registered transactions and nil prior charge",
        "KAVERI ONLINE ENCUMBRANCE CERTIFICATE search index II schedule of property buyer seller volume page doc no",
        "ಋಣಭಾರ ಪ್ರಮಾಣಪತ್ರ ಇಸಿ ನೋಂದಣಿ ಮತ್ತು ಮುದ್ರಾಂಕ ಇಲಾಖೆ ನಿಗದಿತ ಅವಧಿಯ ನೋಂದಾಯಿತ ವಹಿವಾಟುಗಳ ವಿವರ",
        "भार प्रमाणपत्र ईसी पंजीकरण एवं मुद्रांक विभाग संपत्ति पर लेनदेन एवं बंधक विवरण",
        "வில்லங்க சான்றிதழ் ஈசி பதிவுத் துறை குறிப்பிட்ட காலத்திற்கான பதிவு செய்யப்பட்ட பரிவர்த்தனைகள்",
        "ఎన్‌కంబరెన్స్ సర్టిఫికెట్ ఈసీ రిజిస్ట్రేషన్ శాఖ నిర్దిష్ట కాలంలోని ఆస్తి లావాదేవీల వివరాలు",
        "കുടിക്കട സർട്ടിഫിക്കറ്റ് ഇസി രജിസ്ട്രേഷൻ വകുപ്പ് നിശ്ചിത കാലയളവിലെ ഇടപാട് വിവരങ്ങൾ",
    ],
    "Form 15 EC": [
        "FORM NO 15 ENCUMBRANCE CERTIFICATE Rule 148 showing registered sale deeds mortgage MODT release entries chronological index",
        "EC FORM 15 WITH TRANSACTIONS entry 1 sale deed entry 2 memorandum of deposit of title deed entry 3 reconveyance",
        "ನಮೂನೆ ೧೫ ಋಣಭಾರ ಪತ್ರ ಕ್ರಯಪತ್ರ ಹಾಗೂ ಅಡಮಾನ ನೋಂದಣಿ ನಮೂದುಗಳನ್ನು ತೋರಿಸುವ ಇಸಿ ಫಾರಂ ೧೫",
        "प्रपत्र 15 भार प्रमाणपत्र पंजीकृत विक्रय एवं बंधक प्रविष्टियों का विवरण",
        "படிவம் 15 வில்லங்க சான்று பதிவு செய்யப்பட்ட கிரயம் மற்றும் அடமான பதிவுகள்",
        "ఫారం 15 ఎన్‌కంబరెన్స్ సర్టిఫికెట్ రిజిస్టర్డ్ అమ్మకం మరియు తనఖా ఎంట్రీల జాబితా",
        "ഫോം 15 കുടിക്കട സർട്ടിഫിക്കറ്റ് രജിസ്റ്റർ ചെയ്ത വിൽപ്പന പണയ ഇടപാടുകളുടെ പട്ടിക",
    ],
    "Form 16 EC": [
        "FORM NO 16 NIL ENCUMBRANCE CERTIFICATE Rule 148 certifying NIL encumbrances NIL transactions during the search period",
        "NIL EC FORM 16 sub registrar search certificate confirming no mortgage charge attachment recorded",
        "ನಮೂನೆ ೧೬ ಶೂನ್ಯ ಋಣಭಾರ ಪತ್ರ ಯಾವುದೇ ಋಣಭಾರ ಅಥವಾ ನೋಂದಾಯಿತ ವಹಿವಾಟುಗಳಿಲ್ಲದ ಫಾರಂ ೧೬",
        "प्रपत्र 16 शून्य भार प्रमाणपत्र जांच अवधि में कोई लेनदेन या बंधक दर्ज नहीं",
        "படிவம் 16 இன்மை வில்லங்க சான்றிதழ் தேடல் காலத்தில் எந்த பதிவும் இல்லை",
        "ఫారం 16 నిల్ ఎన్‌కంబరెన్స్ సర్టిఫికెట్ పరిశీలన కాలంలో ఎటువంటి లావాదేవీలు లేవు",
        "ഫോം 16 നിൽ കുടിക്കട സർട്ടിഫിക്കറ്റ് പരിശോധനാ കാലയളവിൽ ബാധ്യതകളൊന്നും ഇല്ല",
    ],
    "RTC / Pahani": [
        "RECORD OF RIGHTS TENANCY AND CROPS RTC PAHANI FORM 16 village taluk survey hissa khatedar pahanidar cultivable land crop details",
        "BHOOMI KARNATAKA RTC PAHANI UTHAR survey number extent dry wet garden kharab cultivator column",
        "ಪಹಣಿ ಪತ್ರ ಆರ್.ಟಿ.ಸಿ ಉತಾರ ಭೂಮಿ ತಂತ್ರಾಂಶ ಜಮೀನಿನ ಹಕ್ಕು ಮತ್ತು ಬೆಳೆ ವಿವರ ಖಾತೆದಾರರು ಅನುಭವದಾರರು",
        "खतौनी जमाबंदी अधिकार अभिलेख ग्राम तहसील खसरा संख्या भूमि क्षेत्रफल एवं फसल विवरण",
        "பட்டா சிட்டா அடங்கல் அ-பதிவேடு கிராமம் சர்வே எண் நில வகை மற்றும் சாகுபடி விவரம்",
        "అడంగల్ పహాణీ ఆర్.టి.సి భూమి హక్కుల రికార్డు గ్రామం సర్వే నంబర్ పంట వివరాలు",
        "അടങ്കൽ തണ്ടപ്പേർ ഭൂരേഖ സർവേ നമ്പർ കൃഷി ഭൂമി ഉടമസ്ഥാവകാശ വിവരം",
    ],
    "Mutation Register Extract": [
        "MUTATION REGISTER EXTRACT M.R. NO H4/2023-24 Bhoomi revenue mutation approval entry order khata transfer",
        "REVENUE MUTATION EXTRACT MR ENTRY Form 12 mutation register inheritance partition sale mutation",
        "ಮ್ಯುಟೇಶನ್ ರಿಜಿಸ್ಟರ್ ನಕಲು ಎಂ.ಆರ್. ಸಂಖ್ಯೆ ಕಂದಾಯ ಇಲಾಖೆ ಹಕ್ಕು ಬದಲಾವಣೆ ನೋಂದಣಿ ವಹಿ",
        "नामांतरण पंजी उद्धरण दाखिल खारिज आदेश संख्या राजस्व अभिलेख प्रविष्टि",
        "பட்டா மாறுதல் பதிவேடு நகல் வருவாய் துறை பெயர் மாற்ற உத்தரவு",
        "మ్యుటేషన్ రిజిస్టర్ నకలు రెవెన్యూ రికార్డు మార్పు ఉత్తర్వు",
        "പോക്കുവരവ് രജിസ്റ്റർ പകർപ്പ് റവന്യൂ മ്യൂട്ടേഷൻ ഉത്തരവ്",
    ],
    "Land Conversion Order": [
        "DEPUTY COMMISSIONER LAND CONVERSION ORDER Section 95 Karnataka Land Revenue Act NA non-agricultural residential conversion DC conversion",
        "OFFICIAL MEMORANDUM CONVERSION OF AGRICULTURAL LAND TO RESIDENTIAL USE NA order condition development fee paid",
        "ಭೂ ಪರಿವರ್ತನೆ ಆದೇಶ ಜಿಲ್ಲಾಧಿಕಾರಿಗಳ ಕಚೇರಿ ಕಲಂ ೯೫ ಕೃಷಿ ಜಮೀನನ್ನು ಕೃಷಿಯೇತರ ವಸತಿ ಉದ್ದೇಶಕ್ಕೆ ಪರಿವರ್ತಿಸಿದ ಆದೇಶ",
        "भूमि रूपांतरण आदेश कृषि भूमि से गैर-कृषि आवासीय उपयोग परिवर्तन आदेश",
        "நில மாற்ற உத்தரவு விவசாய நிலத்தை குடியிருப்பு பயன்பாட்டிற்கு மாற்றிய ஆணை",
        "భూ మార్పిడి ఉత్తర్వు నాలా కన్వర్షన్ వ్యవసాయ భూమిని నివాస భూమిగా మార్పు చేసిన ఆదేశం",
        "ഭൂമി തരംമാറ്റൽ ഉത്തരവ് കൃഷിഭൂമി കാർഷികേതര ആവശ്യത്തിന് മാറ്റിയ ഉത്തരവ്",
    ],
    "Occupancy Certificate": [
        "OCCUPANCY CERTIFICATE OC issued by Municipal Planning Authority confirming building constructed in accordance with sanctioned plan fit for occupation",
        "FINAL OCCUPANCY CERTIFICATE OC fire NOC lift certificate structural stability verified building ready for occupation",
        "ಸ್ವಾಧೀನಾನುಭವ ಪತ್ರ ಆಕ್ಯುಪೆನ್ಸಿ ಸರ್ಟಿಫಿಕೇಟ್ ಮಂಜೂರಾದ ನಕ್ಷೆಯಂತೆ ಕಟ್ಟಡ ನಿರ್ಮಾಣಗೊಂಡು ವಾಸಯೋಗ್ಯವಾಗಿದೆ ಎಂದು ಪ್ರಮಾಣಪತ್ರ",
        "अधिभोग प्रमाणपत्र ओसी स्वीकृत नक्शे के अनुसार भवन निर्माण पूर्ण एवं निवास योग्य प्रमाणपत्र",
        "குடியேற்ற சான்றிதழ் ஓசி அங்கீகரிக்கப்பட்ட வரைபடத்தின்படி கட்டிடம் முடிக்கப்பட்டு குடியேறத் தகுதியானது",
        "ఆక్యుపెన్సీ సర్టిఫికెట్ ఓసీ మంజూరు చేసిన ప్లాన్ ప్రకారం భవన నిర్మాణం పూర్తయి నివాసానికి సిద్ధం",
        "ഒക്യുപൻസി സർട്ടിഫിക്കറ്റ് അംഗീകൃത പ്ലാൻ പ്രകാരം കെട്ടിടം പൂർത്തിയായതായുള്ള സാക്ഷ്യപത്രം",
    ],
    "Completion Certificate": [
        "COMPLETION CERTIFICATE CC issued by licensed architect and town planning body certifying construction milestones completed per approved building plan",
        "BUILDING COMPLETION CERTIFICATE structural engineer certification all floors completed as per bye-laws",
        "ಕಟ್ಟಡ ಪೂರ್ಣಗೊಂಡ ಪ್ರಮಾಣಪತ್ರ ಅನುಮೋದಿತ ನಕ್ಷೆಯಂತೆ ನಿರ್ಮಾಣ ಕಾರ್ಯ ಪೂರ್ಣಗೊಂಡಿರುವ ದೃಢೀಕರಣ",
        "निर्माण पूर्णता प्रमाणपत्र अनुमोदित भवन निर्माण मानकों के अनुसार कार्य पूर्ण प्रमाणपत्र",
        "கட்டிட நிறைவு சான்றிதழ் அங்கீகரிக்கப்பட்ட திட்டப்படி கட்டுமானம் நிறைவடைந்த சான்று",
        "నిర్మాణ పూర్తి ధృవీకరణ పత్రం ఆమోదించిన నిబంధనల ప్రకారం భవన నిర్మాణం పూర్తయిన సర్టిఫికెట్",
        "നിർമ്മാണ പൂർത്തീകരണ സർട്ടിഫിക്കറ്റ് കെട്ടിട നിർമ്മാണം ചട്ടപ്രകാരം പൂർത്തിയായ രേഖ",
    ],
    "RERA Certificate": [
        "REAL ESTATE REGULATORY AUTHORITY RERA PROJECT REGISTRATION CERTIFICATE PRM KARNATAKA MAHARERA registration validity escrow account compliance",
        "RERA REGISTRATION CERTIFICATE under Section 5 Real Estate Regulation and Development Act 2016 promoter project code",
        "ರೇರಾ ನೋಂದಣಿ ಪ್ರಮಾಣಪತ್ರ ಕರ್ನಾಟಕ ರಿಯಲ್ ಎಸ್ಟೇಟ್ ನಿಯಂತ್ರಣ ಪ್ರಾಧಿಕಾರ ಯೋಜನೆ ನೋಂದಣಿ ಸಂಖ್ಯೆ",
        "रेरा पंजीकरण प्रमाणपत्र रियल एस्टेट नियामक प्राधिकरण परियोजना पंजीकरण संख्या",
        "ரேரா பதிவு சான்றிதழ் தமிழ்நாடு ரியல் எஸ்டேட் ஒழுங்குமுறை ஆணைய பதிவு எண்",
        "రెరా రిజిస్ట్రేషన్ సర్టిఫికెట్ రియల్ ఎస్టేట్ రెగ్యులేటరీ అథారిటీ ప్రాజెక్ట్ నమోదు",
        "റെറ രജിസ്ട്രേഷൻ സർട്ടിഫിക്കറ്റ് റിയൽ എസ്റ്റേറ്റ് റെഗുലേറ്ററി അതോറിറ്റി പ്രോജക്ട് രജിസ്ട്രേഷൻ",
    ],
    "Affidavit": [
        "SWORN AFFIDAVIT solemnly affirm and state on oath before Notary Public genealogical family tree legal heir declaration",
        "NOTARIZED AFFIDAVIT declarant deponent verification true and correct to best of knowledge and belief sworn before magistrate",
        "ಪ್ರಮಾಣ ಪತ್ರ ಅಫಿಡವಿಟ್ ನೋಟರಿ ಸಮಕ್ಷಮ ಪ್ರಮಾಣ ವಚನದ ಮೇಲೆ ವಂಶವೃಕ್ಷ ಹಾಗೂ ವಾರಸುದಾರರ ಘೋಷಣೆ",
        "शपथ पत्र नोटरी के समक्ष शपथ पूर्वक सत्य एवं सही घोषणा कानूनी वारिस विवरण",
        "சத்தியப்பிரமாணம் உறுதிமொழி பத்திரம் நோட்டரி முன் சத்தியம் செய்து அளித்த வாக்குமூலம்",
        "అఫిడవిట్ ప్రమాణ పత్రం నోటరీ సమక్షంలో ప్రమాణం చేసి ఇచ్చిన చట్టపరమైన ప్రకటన",
        "സത്യവാങ്മൂലം നോട്ടറി മുമ്പാകെ സത്യപ്രതിജ്ഞ ചെയ്ത് നൽകിയ പ്രസ്താവന",
    ],
    "NOC": [
        "NO OBJECTION CERTIFICATE NOC issued by Housing Society Bank Co-sharers Airport Authority confirming zero objection for sale transfer mortgage",
        "NOC NO OBJECTION LETTER society clear dues clearance no objection to register mortgage transfer flat",
        "ನಿರಾಕ್ಷೇಪಣಾ ಪ್ರಮಾಣಪತ್ರ ಎನ್.ಓ.ಸಿ ಬ್ಯಾಂಕ್ ಅಥವಾ ಸಂಘದಿಂದ ಆಸ್ತಿ ಮಾರಾಟ ವರ್ಗಾವಣೆಗೆ ಯಾವುದೇ ಆಕ್ಷೇಪಣೆ ಇಲ್ಲದ ಪತ್ರ",
        "अनापत्ति प्रमाणपत्र एनओसी बैंक सोसायटी द्वारा संपत्ति हस्तांतरण हेतु कोई आपत्ति नहीं प्रमाणपत्र",
        "தடையின்மை சான்றிதழ் என்ஓசி சொத்து விற்பனை அல்லது மாற்றத்திற்கு எவ்வித ஆட்சேபனையும் இல்லை",
        "నో అబ్జెక్షన్ సర్టిఫికెట్ ఎన్ఓసి ఆస్తి బదిలీ లేదా విక్రయానికి ఎటువంటి అభ్యంతరం లేదని ధృవీకరణ",
        "നിരാക്ഷേപ പത്രം എൻ.ഒ.സി സ്വത്ത് കൈമാറ്റത്തിന് യാതൊരു എതിർപ്പുമില്ലെന്ന സാക്ഷ്യപത്രം",
    ],
    "Indemnity Bond": [
        "INDEMNITY BOND indemnifier undertakes to indemnify and keep harmless the purchaser against future losses defective claim missing original document",
        "DEED OF INDEMNITY guaranteeing reimbursement against any undisclosed liability or lost title deed risk",
        "ನಷ್ಟ ಭರ್ತಿ ಬಾಂಡ್ ಮುಚ್ಚಳಿಕೆ ಪತ್ರ ಭವಿಷ್ಯದಲ್ಲಿ ಉಂಟಾಗಬಹುದಾದ ಯಾವುದೇ ಕಾನೂನು ಹಾನಿಗೆ ಪರಿಹಾರ ನೀಡುವ ಭರವಸೆ ಪತ್ರ",
        "क्षतिपूर्ति बंधपत्र क्षतिपूर्तिकर्ता भविष्य के किसी भी दावे या हानि से क्रेता को सुरक्षित रखने का वचन देता है",
        "நஷ்ட ஈடு பத்திரம் இழப்பீட்டுப் பத்திரம் எதிர்கால இழப்புகளுக்கு பாதுகாப்பு அளிக்கும் பத்திரம்",
        "నష్టపరిహార బాండ్ ఇండెమ్నిటీ బాండ్ భవిష్యత్తులో వచ్చే నష్టాలకు బాధ్యత వహిస్తూ రాసిన పత్రం",
        "നഷ്ടപരിഹാര ബോണ്ട് ഭാവിയിലെ ഏതെങ്കിലും നഷ്ടങ്ങളിൽ നിന്ന് വാങ്ങുന്നയാളെ സംരക്ഷിക്കുന്ന കരാർ",
    ],
    "Rental / Lease Agreement": [
        "RENTAL LEASE AGREEMENT TENANCY DEED executed between Lessor Landlord and Lessee Tenant monthly rent security deposit 11 months term lock-in notice period",
        "REGISTERED LEASE DEED commercial residential premises monthly lease rent escalation clause",
        "ಬಾಡಿಗೆ ಕರಾರು ಪತ್ರ ಲೀಸ್ ಅಗ್ರಿಮೆಂಟ್ ಮಾಲೀಕರು ಮತ್ತು ಬಾಡಿಗೆದಾರರ ನಡುವೆ ೧೧ ತಿಂಗಳ ಮಾಸಿಕ ಬಾಡಿಗೆ ಭದ್ರತಾ ಠೇವಣಿ ಒಪ್ಪಂದ",
        "किराया पट्टा अनुबंध मकान मालिक और किरायेदार के बीच मासिक किराया एवं सुरक्षा जमा राशि का करार",
        "வாடகை ஒப்பந்தம் குத்தகை பத்திரம் வீட்டு உரிமையாளர் மற்றும் வாடகைதாரர் மாத வாடகை முன்வைப்பு ஒப்பந்தம்",
        "అద్దె ఒప్పందం లీజు అగ్రిమెంట్ యజమాని మరియు అద్దెదారు మధ్య నెలవారీ అద్దె డిపాజిట్ ఒప్పందం",
        "വാടക കരാർ പാട്ടക്കരാർ ഉടമയും വാടകക്കാരനും തമ്മിലുള്ള പ്രതിമാസ വാടക സെക്യൂരിറ്റി നിക്ഷേപ കരാർ",
    ],
}

_LANGUAGE_SEEDS: Dict[str, List[str]] = {
    "English": [
        "DEED OF ABSOLUTE SALE executed between Vendor and Purchaser for Schedule Property situated at Bengaluru Urban District free from all encumbrances",
        "Whereas the Vendor is the sole and absolute owner seized and possessed of the immovable residential site measuring 2400 sq ft",
        "Encumbrance Certificate Form 15 issued by the Department of Stamps and Registration confirming recorded transactions",
        "Bounded on the East by 30 Feet Road West by Private Layout South by Site 44 North by Corner Plot",
        "Mother Deed traces unbroken devolution of title from registered partition deed and BBMP A-Khata endorsement",
        "Joint Development Agreement with 40:60 sharing ratio subject to RERA approval and Occupancy Certificate compliance",
        "Sworn Affidavit stating genealogical tree of deceased khatedar before Notary Public with witness attestation",
        "Memorandum of Deposit of Title Deeds confirming equitable mortgage under Section 58(f) Transfer of Property Act",
        "Indemnity Bond executed against loss of original parent sale deed while preserving certified Sub-Registrar copy",
        "Rental Lease Agreement for residential apartment for 11 months with refundable security deposit and 1 month notice",
        "Land Conversion Order under Section 95 converting agricultural land to residential non-agricultural use",
        "Property Tax Paid Receipt under Self Assessment Scheme confirming nil arrears for financial year 2024-25",
    ],
    "Kannada": [
        "ಶುದ್ಧ ಕ್ರಯ ಪತ್ರ ಮಾರಾಟಗಾರರಾದ ಶ್ರೀ ನರಸಿಂಹ ಮೂರ್ತಿ ಇವರು ಖರೀದಿದಾರರಾದ ಶ್ರೀಮತಿ ಕವಿತಾ ರವರಿಗೆ ರೂಪಾಯಿ ಕ್ರಯದ ಮೊತ್ತಕ್ಕೆ ಮಾರಾಟ ಮಾಡಿರುವ ಪತ್ರ",
        "ಪಹಣಿ ಪತ್ರ ಆರ್.ಟಿ.ಸಿ ಉತಾರ ಗ್ರಾಮ ಯಲಹಂಕ ತಾಲ್ಲೂಕು ಬೆಂಗಳೂರು ಉತ್ತರ ಜಿಲ್ಲೆ ಖಾತೆದಾರರ ಹೆಸರು ಮತ್ತು ಜಮೀನಿನ ವಿಸ್ತೀರ್ಣ",
        "ಬಿಬಿಎಂಪಿ ಇ-ಖಾತಾ ಪ್ರಮಾಣಪತ್ರ ಪಿಐಡಿ ಸಂಖ್ಯೆ ನಿಯಮಿತ ತೆರಿಗೆ ಪಾವತಿ ಹಾಗೂ ಅನುಮೋದಿತ ವಸತಿ ನಿವೇಶನ",
        "ಋಣಭಾರ ಪ್ರಮಾಣಪತ್ರ ನಮೂನೆ ೧೬ ನಿಗದಿತ ಅವಧಿಯಲ್ಲಿ ಯಾವುದೇ ಅಡಮಾನ ಅಥವಾ ಹೊಣೆಗಾರಿಕೆ ದಾಖಲಾಗಿಲ್ಲ",
        "ದಾನ ಪತ್ರ ಪ್ರೀತಿ ಮತ್ತು ವಾತ್ಸಲ್ಯದಿಂದ ಯಾವುದೇ ಹಣದ ಪ್ರತಿಫಲವಿಲ್ಲದೆ ಕುಟುಂಬ ಸದಸ್ಯರಿಗೆ ಬರೆದುಕೊಟ್ಟ ಉಡುಗೊರೆ ಪತ್ರ",
        "ವಿಭಾಗ ಪತ್ರ ಕುಟುಂಬದ ಪೂರ್ವಿಕರ ಆಸ್ತಿಯನ್ನು ವಾರಸುದಾರರ ನಡುವೆ ಪೂರ್ವ ಪಶ್ಚಿಮ ಉತ್ತರ ದಕ್ಷಿಣ ಚೆಕ್ಕುಬಂದಿ ಪ್ರಕಾರ ಹಂಚಿಕೆ",
        "ಹಕ್ಕು ಬಿಡುಗಡೆ ಪತ್ರ ಅವಿಭಕ್ತ ಕುಟುಂಬದ ಆಸ್ತಿಯಲ್ಲಿರುವ ಪಾಲನ್ನು ಸಂಪೂರ್ಣವಾಗಿ ಬಿಟ್ಟುಕೊಟ್ಟ ತ್ಯಾಗ ಪತ್ರ",
        "ಭೂ ಪರಿವರ್ತನೆ ಆದೇಶ ಜಿಲ್ಲಾಧಿಕಾರಿಗಳ ಕಚೇರಿಯಿಂದ ಕೃಷಿ ಭೂಮಿಯನ್ನು ವಸತಿ ಉದ್ದೇಶಕ್ಕಾಗಿ ಪರಿವರ್ತಿಸಿದ ಆದೇಶ",
        "ಸಾಮಾನ್ಯ ಅಧಿಕಾರ ಪತ್ರ ಜಿಪಿಎ ಉಪ ನೋಂದಣಿ ಕಚೇರಿ ವ್ಯವಹಾರಗಳಿಗೆ ಅಧಿಕೃತ ಪ್ರತಿನಿಧಿಯನ್ನು ನೇಮಿಸಿರುವ ಪತ್ರ",
        "ಬಾಡಿಗೆ ಕರಾರು ಪತ್ರ ಮಾಲೀಕರು ಮತ್ತು ಬಾಡಿಗೆದಾರರ ನಡುವೆ ಹನ್ನೊಂದು ತಿಂಗಳ ಬಾಡಿಗೆ ಒಪ್ಪಂದ",
    ],
    "Hindi": [
        "विक्रय विलेख बैनामा विक्रेता और क्रेता के मध्य अचल संपत्ति के पूर्ण स्वामित्व एवं आधिपत्य के अंतरण हेतु निष्पादित दस्तावेज़",
        "खतौनी अधिकार अभिलेख ग्राम तहसील जिला खसरा संख्या भूमि क्षेत्रफल तथा काश्तकार विवरण",
        "भार प्रमाणपत्र प्रपत्र 16 शून्य ऋण भार प्रमाणपत्र पंजीकरण एवं मुद्रांक विभाग द्वारा जारी",
        "दान विलेख दाता ने स्वाभाविक प्रेम के कारण बिना किसी मौद्रिक प्रतिफल के संपत्ति अंतरित की",
        "बंटवारा विलेख पैतृक संयुक्त परिवार की संपत्ति का सहदायिकों के बीच मेड़ सीमा सहित विभाजन",
        "हक त्याग विलेख निर्मुक्ति पत्र अचल संपत्ति में अपने अविभाजित हिस्से का स्वेच्छा से त्याग",
        "सामान्य मुख्तारनामा जीपीए संपत्ति प्रबंधन एवं पंजीयक कार्यालय में हस्ताक्षर करने हेतु अधिकृत",
        "भूमि रूपांतरण आदेश कृषि भूमि को गैर-कृषि आवासीय उपयोग में परिवर्तित करने का आधिकारिक आदेश",
        "अधिभोग प्रमाणपत्र एवं निर्माण पूर्णता प्रमाणपत्र स्वीकृत मानचित्र के अनुरूप भवन निर्माण",
        "संपत्ति कर भुगतान रसीद एवं अनापत्ति प्रमाणपत्र नगर निगम बकाया शून्य प्रमाणित",
    ],
    "Tamil": [
        "விற்பனை பத்திரம் கிரய பத்திரம் விற்பனையாளர் மற்றும் வாங்குபவர் இடையே முழு உரிமை மாற்றம் செய்யும் ஆவணம்",
        "வில்லங்க சான்றிதழ் படிவம் 15 பதிவுத் துறை குறிப்பிட்ட காலத்திற்கான பரிவர்த்தனை மற்றும் அடமான விவரம்",
        "பட்டா சிட்டா அடங்கல் அ-பதிவேடு கிராமம் வட்டம் மாவட்டம் சர்வே எண் நில வகை",
        "தானப் பத்திரம் எவ்வித பணப் பரிமாற்றமும் இன்றி இயற்கை அன்பினால் வழங்கப்பட்ட இனாம் செட்டில்மெண்ட்",
        "பாகப் பிரிவினை பத்திரம் பூர்வீக கூட்டு குடும்ப சொத்தை வாரிசுதாரர்களுக்கு இடையே பிரித்த பத்திரம்",
        "விடுதலைப் பத்திரம் பொது சொத்தில் உள்ள பங்கை முழுமையாக விட்டுக்கொடுத்த உரிமை விடுவிப்பு ஆவணம்",
        "பொது அதிகார பத்திரம் சார்பதிவாளர் அலுவலகத்தில் கையொப்பமிட நியமிக்கப்பட்ட அதிகார ஆவணம்",
        "நில மாற்ற உத்தரவு விவசாய நிலத்தை குடியிருப்பு பயன்பாட்டிற்கு மாற்றும் அரசு ஆணை",
        "குடியேற்ற சான்றிதழ் மற்றும் கட்டிட நிறைவு சான்றிதழ் அங்கீகரிக்கப்பட்ட வரைபடம்",
        "வாடகை ஒப்பந்தம் மாத வாடகை மற்றும் முன்வைப்புத் தொகைக்கான குத்தகை பத்திரம்",
    ],
    "Telugu": [
        "విక్రయ దస్తావేజు క్రయ పత్రము విక్రేత మరియు కొనుగోలుదారు మధ్య స్థిరాస్తి హక్కుల బదిలీ రిజిస్టర్డ్ పత్రం",
        "ఎన్‌కంబరెన్స్ సర్టిఫికెట్ ఈసీ రిజిస్ట్రేషన్ శాఖ ఫారం 15 అమ్మకం మరియు తనఖా లావాదేవీల జాబితా",
        "అడంగల్ పహాణీ ఆర్.టి.సి గ్రామం మండలం జిల్లా సర్వే నంబర్ భూమి విస్తీర్ణం సాగు వివరాలు",
        "దానపత్రము ఆర్థిక ప్రతిఫలం లేకుండా సహజమైన ప్రేమతో కుటుంబ సభ్యులకు రాసిచ్చిన గిఫ్ట్ డీడ్",
        "భాగ పంపిణీ దస్తావేజు పూర్వీకుల ఉమ్మడి ఆస్తిని వారసుల మధ్య హద్దుల ప్రకారం పంచిన పత్రం",
        "హక్కు విడుదల దస్తావేజు ఉమ్మడి ఆస్తిలో తన వాటాను సహోదరునికి వదులుకున్న రిలీజ్ డీడ్",
        "జనరల్ పవర్ ఆఫ్ అటార్నీ జిపిఎ ఆస్తి నిర్వహణ మరియు రిజిస్ట్రేషన్ వ్యవహారాలకు నియామకం",
        "భూ మార్పిడి ఉత్తర్వు వ్యవసాయ భూమిని నివాస ఉపయోగం కోసం నాలా కన్వర్షన్ చేసిన ఆదేశం",
        "ఆక్యుపెన్సీ సర్టిఫికెట్ ఓసీ మంజూరు చేసిన ప్లాన్ ప్రకారం భవన నిర్మాణం పూర్తయిన పత్రం",
        "అద్దె ఒప్పందం యజమాని మరియు అద్దెదారు మధ్య నెలవారీ అద్దె మరియు డిపాజిట్ కరారు",
    ],
    "Malayalam": [
        "വിൽപ്പന ആധാരം തീറാധാരം വിൽപ്പനക്കാരനും വാങ്ങുന്നയാളും തമ്മിൽ വസ്തുവിന്റെ പൂർണ്ണ ഉടമസ്ഥാവകാശം കൈമാറുന്ന രേഖ",
        "കുടിക്കട സർട്ടിഫിക്കറ്റ് ഫോം 16 രജിസ്ട്രേഷൻ വകുപ്പ് നിശ്ചിത കാലയളവിൽ ബാധ്യതകളൊന്നുമില്ലെന്ന് സാക്ഷ്യപ്പെടുത്തുന്നത്",
        "അടങ്കൽ തണ്ടപ്പേർ ഭൂരേഖ വില്ലേജ് താലൂക്ക് ജില്ല സർവേ നമ്പർ ഭൂമി വിസ്തീർണ്ണം",
        "ദാനാധാരം ഇഷ്ടദാന ആധാരം പണം കൈമാറ്റമില്ലാതെ സ്നേഹവാത്സല്യത്താൽ നൽകിയ വസ്തു രേഖ",
        "ഭാഗപത്രം കൂട്ടുകുടുംബ സ്വത്ത് അവകാശികൾക്കിടയിൽ അതിരുകൾ തിരിച്ച് വീതിച്ച പട്ടിക",
        "ഒഴിയാധാരം കൂട്ടവകാശത്തിൽ നിന്നുള്ള ഓഹരി പൂർണ്ണമായി വിട്ടുകൊടുത്ത അവകാശ വിടുതൽ ആധാരം",
        "പവർ ഓഫ് അറ്റോർണി സ്വത്ത് സംരക്ഷിക്കുന്നതിനും രേഖകളിൽ ഒപ്പിടുന്നതിനും ചുമതലപ്പെടുത്തിയ അധികാരപത്രം",
        "ഭൂമി തരംമാറ്റൽ ഉത്തരവ് കൃഷിഭൂമി കാർഷികേതര ആവശ്യത്തിന് മാറ്റിയ സർക്കാർ ഉത്തരവ്",
        "ഒക്യുപൻസി സർട്ടിഫിക്കറ്റ് അംഗീകൃത പ്ലാൻ പ്രകാരം കെട്ടിട നിർമ്മാണം പൂർത്തിയായതായുള്ള രേഖ",
        "വാടക കരാർ ഉടമയും വാടകക്കാരനും തമ്മിലുള്ള പതിനൊന്ന് മാസത്തെ പ്രതിമാസ വാടക കരാർ",
    ],
}


_INDIC_CHAR_SPLIT_RE = re.compile(r"([\u0900-\u0D7F])(?![\u0900-\u0D7F]{0}(?:[\u093E-\u094D\u0BBE-\u0BCD\u0C3E-\u0C4D\u0CBE-\u0CCD\u0D3E-\u0D4D\u0902\u0903\u0C82\u0C83]))([\u0905-\u0939\u0B85-\u0BB9\u0C05-\u0C39\u0C85-\u0CB9\u0D05-\u0D39])")


def _break_indic_spacing(text: str, rng: random.Random, prob: float = 0.35) -> str:
    """Simulate broken mid-word Indic syllable splits commonly emitted by noisy PDF/Tesseract scans."""
    out: List[str] = []
    for tok in text.split():
        if len(tok) >= 4 and any(0x0900 <= ord(c) <= 0x0D7F for c in tok) and rng.random() < prob:
            broken = _INDIC_CHAR_SPLIT_RE.sub(lambda m: f"{m.group(1)} {m.group(2)}", tok)
            out.append(broken)
        else:
            out.append(tok)
    return " ".join(out)


def _simulate_ocr_noise(text: str, rng: random.Random, *, level: str = "medium") -> str:
    """Create realistic mild-to-heavy degraded-scan text augmentations across English & Indic scripts."""
    out = text
    swaps = [
        ("0", "O"), ("1", "l"), ("I", "1"), ("5", "S"), ("rn", "m"),
        ("cl", "d"), ("vv", "w"), (":", " "), (",", " "),
    ]
    swap_prob = 0.68 if level == "heavy" else 0.45
    max_repl = 3 if level == "heavy" else 1
    for src, dst in swaps:
        if src in out and rng.random() < swap_prob:
            out = out.replace(src, dst, max_repl)
    if level == "heavy":
        out = _break_indic_spacing(out, rng, prob=0.45)
        speckles = ["|", "~", "_", "..", "#"]
        words = out.split()
        noised_words: List[str] = []
        for w in words:
            if len(w) >= 8 and rng.random() < 0.14 and w.isascii():
                mid = len(w) // 2
                w = w[:mid] + "-\n" + w[mid:]
            noised_words.append(w)
            if rng.random() < 0.08:
                noised_words.append(rng.choice(speckles))
        out = " ".join(noised_words)
    if rng.random() < (0.75 if level == "heavy" else 0.5):
        out = out.replace(".", "")
    return re.sub(r"[ \t]+", " ", out).strip()


def build_deed_training_corpus(seed: int = 42) -> Tuple[List[str], List[str]]:
    """Generate ~1,380+ balanced clean + noisy-OCR multilingual training samples across 28 categories."""
    rng = random.Random(seed)
    texts: List[str] = []
    labels: List[str] = []

    boilerplate_prefixes = [
        "",
        "Document Summary Schedule A Property Verified ",
        "Sub Registrar Office Index Extract ",
        "Property Record Verification Page 1 ",
        "Certified Revenue Department Record ",
        "Urban Municipal Assessment Folio ",
        "SCAN COPY STAMP PAID FOLIO 19 ",
    ]
    noise_suffixes = [
        " Survey Ref 118/4 Area 2100 Sq Ft District Hassan",
        " Reg Doc 4192/2023-24 Book I Page 42",
        " East 30ft Road West Site 99 North Park South Plot 14",
        " Verified Taluk Office Entry Ref 2024",
        " Schedule B Measurement 40x60 Feet Clear",
        " TRUE COPY ATTESTED SCAN PAGE",
        "",
    ]

    for category, seeds in _CATEGORY_MULTILINGUAL_SEEDS.items():
        for base in seeds:
            texts.append(base)
            labels.append(category)

            # 6 diverse context + medium/heavy noisy OCR augmented variants per seed
            for idx in range(6):
                pref = boilerplate_prefixes[(idx + len(base)) % len(boilerplate_prefixes)]
                suff = noise_suffixes[(idx + len(category)) % len(noise_suffixes)]
                core = base
                if idx == 4:
                    # Partial / cropped scan retaining 65% of words
                    ws = base.split()
                    core = " ".join(ws[: max(4, int(len(ws) * 0.68))])
                elif idx == 5:
                    core = base.upper() if base.isascii() else base
                variant = f"{pref}{core}{suff}".strip()
                if idx in {1, 3}:
                    variant = _simulate_ocr_noise(variant, rng, level="medium")
                elif idx in {2, 4}:
                    variant = _simulate_ocr_noise(variant, rng, level="heavy")
                texts.append(variant)
                labels.append(category)

    return texts, labels


def build_language_training_corpus(seed: int = 42) -> Tuple[List[str], List[str]]:
    """Generate ~360+ clean, partial, mixed-header & heavily noisy scan samples across all 6 languages."""
    rng = random.Random(seed)
    texts: List[str] = []
    labels: List[str] = []

    for lang, seeds in _LANGUAGE_SEEDS.items():
        for s in seeds:
            texts.append(s)
            labels.append(lang)
            words = s.split()
            if len(words) >= 6:
                texts.append(" ".join(words[: max(5, len(words) // 2)]))
                labels.append(lang)
            texts.append(_simulate_ocr_noise(s, rng, level="medium") + " No. 118/2")
            labels.append(lang)
            texts.append(_simulate_ocr_noise(s, rng, level="heavy") + " | Sy 44/3")
            labels.append(lang)
            if lang != "English":
                # Code-mixed stamp/SRO English header + noisy Indic body (real-world Indian deed scan pattern)
                texts.append("STAMP DUTY RS 500 DOC NO 912/24 " + _simulate_ocr_noise(s, rng, level="heavy"))
                labels.append(lang)
            else:
                texts.append(_simulate_ocr_noise(s.upper(), rng, level="heavy"))
                labels.append(lang)

    return texts, labels


def build_discrepancy_training_corpus(seed: int = 42) -> Tuple[np.ndarray, List[str]]:
    """Generate 720 calibrated feature samples across all 6 DISCREPANCY_CLASSES (including noisy OCR bounds).

    Feature order matches `NumpyFeatureSoftmaxClassifier.FEATURE_NAMES`:
      0: fuzzy_ratio (0..1)
      1: token_sort_ratio (0..1)
      2: exact_norm_match (0/1)
      3: same_root_diff_sub (0/1)
      4: is_boundary_context (0/1)
      5: unit_equiv_match (0/1)
      6: min_ocr_conf (0..1)
      7: missing_evidence_flag (0/1)
      8: unreadable_flag (0/1)
      9: critical_severity_flag (0/1)
     10: cross_doc_flag (0/1)
     11: date_conflict_flag (0/1)
    """
    rng = np.random.default_rng(seed)
    rows: List[List[float]] = []
    labels: List[str] = []

    def add_samples(cls_name: str, count: int, generator) -> None:
        for _ in range(count):
            rows.append(generator())
            labels.append(cls_name)

    # 1. Verified match: exact match, unit conversion match, or adjacent boundary neighbour survey (even moderate OCR conf >= 0.72)
    add_samples(
        "Verified match",
        140,
        lambda: [
            float(rng.uniform(0.94, 1.0)),
            float(rng.uniform(0.94, 1.0)),
            float(rng.choice([1.0, 1.0, 0.0])),
            float(rng.choice([0.0, 0.0, 1.0])),
            1.0 if rng.random() < 0.35 else 0.0,
            1.0 if rng.random() < 0.3 else 0.0,
            float(rng.uniform(0.76, 1.0)),
            0.0,
            0.0,
            0.0,
            float(rng.choice([0.0, 1.0])),
            0.0,
        ],
    )

    # 2. Possible match: minor middle-initial / soft transliteration / light OCR typo difference
    add_samples(
        "Possible match",
        120,
        lambda: [
            float(rng.uniform(0.84, 0.94)),
            float(rng.uniform(0.85, 0.96)),
            0.0,
            0.0,
            0.0,
            0.0,
            float(rng.uniform(0.74, 0.99)),
            0.0,
            0.0,
            0.0,
            1.0 if rng.random() < 0.6 else 0.0,
            0.0,
        ],
    )

    # 3. Discrepancy detected: material survey conflict (non-boundary), name mismatch, or date/area conflict
    add_samples(
        "Discrepancy detected",
        140,
        lambda: [
            float(rng.uniform(0.35, 0.89)),
            float(rng.uniform(0.42, 0.90)),
            0.0,
            1.0 if rng.random() < 0.45 else 0.0,
            0.0,
            0.0,
            float(rng.uniform(0.70, 1.0)),
            0.0,
            0.0,
            1.0,
            1.0 if rng.random() < 0.7 else 0.0,
            1.0 if rng.random() < 0.35 else 0.0,
        ],
    )

    # 4. Missing evidence: missing EC/MODT/Release/Parent deed link
    add_samples(
        "Missing evidence",
        110,
        lambda: [
            float(rng.uniform(0.0, 0.42)),
            float(rng.uniform(0.0, 0.42)),
            0.0,
            0.0,
            0.0,
            0.0,
            float(rng.uniform(0.70, 1.0)),
            1.0,
            0.0,
            1.0 if rng.random() < 0.5 else 0.0,
            1.0,
            0.0,
        ],
    )

    # 5. Requires human review: ambiguous mid-range similarity or moderate-to-noisy OCR uncertainty (0.63..0.82)
    add_samples(
        "Requires human review",
        110,
        lambda: [
            float(rng.uniform(0.68, 0.85)),
            float(rng.uniform(0.70, 0.86)),
            0.0,
            0.0,
            0.0,
            0.0,
            float(rng.uniform(0.63, 0.82)),
            0.0,
            0.0,
            0.0,
            1.0 if rng.random() < 0.55 else 0.0,
            1.0 if rng.random() < 0.25 else 0.0,
        ],
    )

    # 6. Unreadable or inconclusive: severely degraded OCR confidence (< 0.62)
    add_samples(
        "Unreadable or inconclusive",
        100,
        lambda: [
            float(rng.uniform(0.15, 0.82)),
            float(rng.uniform(0.20, 0.84)),
            0.0,
            0.0,
            0.0,
            0.0,
            float(rng.uniform(0.12, 0.62)),
            0.0,
            1.0,
            0.0,
            0.0,
            0.0,
        ],
    )

    return np.array(rows, dtype=np.float64), labels


def audit_train_eval_leakage(
    train_texts: Sequence[str],
    eval_texts: Sequence[str],
    *,
    jaccard_threshold: float = 0.85,
) -> Dict[str, object]:
    """Verify zero exact or near-duplicate overlap between training and held-out evaluation texts."""
    def _norm(s: str) -> str:
        return re.sub(r"\s+", " ", re.sub(r"[^\w\u0900-\u0DFF\s]", " ", s.lower())).strip()

    def _shingles(s: str) -> set[str]:
        toks = _norm(s).split()
        if len(toks) < 3:
            return set(toks)
        return {" ".join(toks[i : i + 3]) for i in range(len(toks) - 2)}

    norm_train = {_norm(t) for t in train_texts}
    train_shingles = [_shingles(t) for t in train_texts]

    exact_hits = 0
    near_hits = 0
    flagged_pairs: List[Tuple[int, float]] = []

    for e_idx, et in enumerate(eval_texts):
        en = _norm(et)
        if en in norm_train:
            exact_hits += 1
            flagged_pairs.append((e_idx, 1.0))
            continue
        es = _shingles(et)
        if not es:
            continue
        max_j = 0.0
        for ts in train_shingles:
            if not ts:
                continue
            inter = len(es & ts)
            if inter == 0:
                continue
            j = inter / float(len(es | ts))
            if j > max_j:
                max_j = j
        if max_j >= jaccard_threshold:
            near_hits += 1
            flagged_pairs.append((e_idx, round(max_j, 4)))

    return {
        "train_count": len(train_texts),
        "eval_count": len(eval_texts),
        "exact_overlap": exact_hits,
        "near_duplicate_overlap": near_hits,
        "jaccard_threshold": jaccard_threshold,
        "zero_leakage_verified": (exact_hits == 0 and near_hits == 0),
        "flagged_eval_indices": flagged_pairs,
    }
