"""Curated Indian property law Act & Section reference database."""

from __future__ import annotations

from typing import Dict

# Keyed by (canonical_act_key, section_number)
STATUTORY_PROVISIONS: Dict[tuple[str, str], Dict[str, str]] = {
    ("transfer of property act", "54"): {
        "act": "Transfer of Property Act, 1882",
        "meaning": (
            "Section 54 defines 'Sale' as transfer of ownership in exchange for a price paid or "
            "promised. For tangible immovable property valued at Rs. 100 or more, transfer can "
            "be made only through a registered instrument."
        ),
        "reason": "Appears in Sale Deeds and Agreements of Sale to state the legal basis of property transfer.",
        "kn": "ಆಸ್ತಿ ಹಸ್ತಾಂತರ ಕಾಯ್ದೆ, 1882 ರ ಸೆಕ್ಷನ್ 54: ಬೆಲೆಗೆ ಪ್ರತಿಯಾಗಿ ಸ್ಥಿರ ಆಸ್ತಿಯ ಮಾಲೀಕತ್ವವನ್ನು ನೋಂದಾಯಿತ ಪತ್ರದ ಮೂಲಕ ವರ್ಗಾಯಿಸುವುದನ್ನು ವಿವರಿಸುತ್ತದೆ.",
        "hi": "संपत्ति अंतरण अधिनियम, 1882 की धारा 54: मूल्य के बदले अचल संपत्ति के स्वामित्व के पंजीकृत विलेख द्वारा हस्तांतरण को परिभाषित करती है।",
    },
    ("transfer of property act", "58"): {
        "act": "Transfer of Property Act, 1882",
        "meaning": (
            "Section 58 defines types of mortgages (simple mortgage, mortgage by deposit of title deeds, etc.) "
            "where an interest in immovable property is transferred to secure a loan."
        ),
        "reason": "Appears in loan, mortgage, or Encumbrance Certificate entries indicating a charge on the property.",
        "kn": "ಸೆಕ್ಷನ್ 58 ಸಾಲದ ಭದ್ರತೆಗಾಗಿ ಆಸ್ತಿಯ ಮೇಲೆ ಇರುವ ಅಡಮಾನದ (ಮಾರ್ಟ್‌ಗೇಜ್) ಪ್ರಕಾರಗಳನ್ನು ವಿವರಿಸುತ್ತದೆ.",
        "hi": "धारा 58 ऋण की सुरक्षा के लिए संपत्ति पर रखे जाने वाले बंधक (मॉर्गेज) के प्रकारों को परिभाषित करती है।",
    },
    ("transfer of property act", "122"): {
        "act": "Transfer of Property Act, 1882",
        "meaning": (
            "Section 122 defines a 'Gift' as the voluntary transfer of existing movable or immovable "
            "property made without monetary consideration and accepted by or on behalf of the donee."
        ),
        "reason": "Appears in Gift Deeds to confirm voluntary transfer and acceptance.",
        "kn": "ಸೆಕ್ಷನ್ 122 ಹಣಕಾಸಿನ ಪ್ರತಿಫಲವಿಲ್ಲದೆ ಸ್ವಯಂಪ್ರೇರಣೆಯಿಂದ ಮಾಡುವ ದಾನ ಪತ್ರವನ್ನು ವಿವರಿಸುತ್ತದೆ.",
        "hi": "धारा 122 बिना किसी धनराशि के स्वेच्छा से किए गए संपत्ति के दान (गिफ्ट) को परिभाषित करती है।",
    },
    ("registration act", "17"): {
        "act": "Registration Act, 1908",
        "meaning": (
            "Section 17 lists documents whose registration is compulsory, including instruments that "
            "create, declare, assign, limit, or extinguish rights in immovable property worth Rs. 100 or more."
        ),
        "reason": "Explains why the deed must be registered at the Sub-Registrar office to be legally effective.",
        "kn": "ನೋಂದಣಿ ಕಾಯ್ದೆ, 1908 ರ ಸೆಕ್ಷನ್ 17: ಸ್ಥಿರ ಆಸ್ತಿ ವರ್ಗಾವಣೆ ಪತ್ರಗಳ ಕಡ್ಡಾಯ ನೋಂದಣಿಯನ್ನು ವಿವರಿಸುತ್ತದೆ.",
        "hi": "पंजीकरण अधिनियम, 1908 की धारा 17: अचल संपत्ति से जुड़े दस्तावेजों के अनिवार्य पंजीकरण का नियम बताती है।",
    },
    ("registration act", "49"): {
        "act": "Registration Act, 1908",
        "meaning": (
            "Section 49 states that a document required to be registered under Section 17 cannot affect "
            "immovable property or be received as primary evidence of the transaction unless registered."
        ),
        "reason": "Highlights the legal consequence of non-registration of property deeds.",
        "kn": "ಸೆಕ್ಷನ್ 49: ಕಡ್ಡಾಯವಾಗಿ ನೋಂದಾಯಿಸಬೇಕಾದ ಪತ್ರವು ನೋಂದಣಿಯಾಗದಿದ್ದರೆ ಆಸ್ತಿ ಹಕ್ಕು ಸಾಬೀತುಪಡಿಸಲು ಬಳಸಲಾಗುವುದಿಲ್ಲ.",
        "hi": "धारा 49: अनिवार्य पंजीकरण वाले दस्तावेज बिना पंजीकरण के संपत्ति अधिकार के मुख्य प्रमाण के रूप में मान्य नहीं होते।",
    },
    ("karnataka land revenue act", "95"): {
        "act": "Karnataka Land Revenue Act, 1964",
        "meaning": (
            "Section 95 governs conversion of agricultural land for non-agricultural (residential, "
            "commercial, or industrial) use with prior permission from the Deputy Commissioner."
        ),
        "reason": "Appears in Land Conversion Orders (DC Conversion) and residential layout approvals.",
        "kn": "ಕರ್ನಾಟಕ ಭೂ ಕಂದಾಯ ಕಾಯ್ದೆ, 1964 ರ ಸೆಕ್ಷನ್ 95: ಕೃಷಿ ಭೂಮಿಯನ್ನು ಕೃಷಿಯೇತರ ಉದ್ದೇಶಕ್ಕೆ ಪರಿವರ್ತಿಸುವ (DC Conversion) ನಿಯಮವನ್ನು ವಿವರಿಸುತ್ತದೆ.",
        "hi": "कर्नाटक भूमि राजस्व अधिनियम, 1964 की धारा 95: कृषि भूमि को गैर-कृषि उपयोग में बदलने की अनुमति से संबंधित है।",
    },
    ("karnataka stamp act", "33"): {
        "act": "Karnataka Stamp Act, 1957",
        "meaning": (
            "Section 33 empowers authorities to examine and impound instruments that are not duly stamped "
            "as required by law."
        ),
        "reason": "Relates to verifying adequate stamp duty payment on deeds and agreements.",
        "kn": "ಕರ್ನಾಟಕ ಮುದ್ರಾಂಕ ಕಾಯ್ದೆ, 1957 ರ ಸೆಕ್ಷನ್ 33: ಸರಿಯಾದ ಮುದ್ರಾಂಕ ಶುಲ್ಕ ಪಾವತಿಸದ ಪತ್ರಗಳನ್ನು ತಡೆಹಿಡಿಯುವ ಅಧಿಕಾರವನ್ನು ವಿವರಿಸುತ್ತದೆ.",
        "hi": "कर्नाटक स्टाम्प अधिनियम, 1957 की धारा 33: कम स्टाम्प शुल्क वाले दस्तावेजों की जांच और जब्ती के अधिकार से संबंधित है।",
    },
    ("rera", "3"): {
        "act": "Real Estate (Regulation and Development) Act, 2016 (RERA)",
        "meaning": (
            "Section 3 prohibits promoters from advertising, marketing, booking, or selling apartments/plots "
            "in an eligible real estate project without prior RERA registration."
        ),
        "reason": "Appears in project approvals, RERA certificates, and builder Agreements of Sale.",
        "kn": "ರೇರಾ ಕಾಯ್ದೆ 2016 ರ ಸೆಕ್ಷನ್ 3: ಯೋಜನೆಯನ್ನು ರೇರಾದಲ್ಲಿ ನೋಂದಾಯಿಸದೆ ಮಾರಾಟ ಅಥವಾ ಪ್ರಚಾರ ಮಾಡುವಂತಿಲ್ಲ.",
        "hi": "रेरा अधिनियम 2016 की धारा 3: बिना रेरा पंजीकरण के किसी पात्र रियल एस्टेट प्रोजेक्ट की बिक्री या विज्ञापन पर रोक लगाती है।",
    },
}

ACT_ALIASES: Dict[str, str] = {
    "transfer of property act": "transfer of property act",
    "t.p. act": "transfer of property act",
    "tp act": "transfer of property act",
    "registration act": "registration act",
    "indian registration act": "registration act",
    "karnataka land revenue act": "karnataka land revenue act",
    "klr act": "karnataka land revenue act",
    "karnataka stamp act": "karnataka stamp act",
    "indian stamp act": "karnataka stamp act",
    "rera": "rera",
    "real estate (regulation and development) act": "rera",
}
