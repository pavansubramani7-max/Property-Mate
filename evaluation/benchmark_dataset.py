"""Independent held-out evaluation dataset covering EN, KN, HI, TA, TE, ML, multiple doc types & scan qualities."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List


@dataclass(frozen=True)
class EvaluationCase:
    case_id: str
    language: str
    document_type: str
    scan_quality: str  # "clean_digital" | "noisy_scan_sim"
    text: str
    reference_clean_text: str
    expected_entities: Dict[str, List[str]]
    expected_surveys: List[str]
    expect_discrepancy: bool = False


INDEPENDENT_EVAL_DATASET: List[EvaluationCase] = [
    EvaluationCase(
        case_id="eval_en_sale_clean",
        language="English",
        document_type="Sale Deed",
        scan_quality="clean_digital",
        text=(
            "DEED OF ABSOLUTE SALE\n"
            "Document Date: 08-03-2024\n"
            "Registration No: BLR-SRO-2024-9102\n"
            "Seller: Raghavendra Rao\n"
            "Buyer: Meenakshi Iyer\n"
            "Survey No. 42/3\n"
            "Property Extent: 1,500 sq. ft.\n"
            "Sale Consideration: Rs. 72,00,000/-\n"
            "Village: Hebbal\nDistrict: Bengaluru Urban\n"
            "North: 40 Feet Road\nSouth: Site No. 12\nEast: Survey No. 42/4\nWest: Park\n"
        ),
        reference_clean_text=(
            "DEED OF ABSOLUTE SALE Document Date: 08-03-2024 Registration No: BLR-SRO-2024-9102 "
            "Seller: Raghavendra Rao Buyer: Meenakshi Iyer Survey No. 42/3 Property Extent: 1,500 sq. ft. "
            "Sale Consideration: Rs. 72,00,000/- Village: Hebbal District: Bengaluru Urban "
            "North: 40 Feet Road South: Site No. 12 East: Survey No. 42/4 West: Park"
        ),
        expected_entities={"Seller": ["Raghavendra Rao"], "Buyer": ["Meenakshi Iyer"]},
        expected_surveys=["42/3"],
        expect_discrepancy=False,
    ),
    EvaluationCase(
        case_id="eval_en_ec_clean",
        language="English",
        document_type="Encumbrance Certificate (EC)",
        scan_quality="clean_digital",
        text=(
            "FORM NO. 15 CERTIFICATE OF ENCUMBRANCE ON PROPERTY\n"
            "Search Period: 01-01-2015 to 31-12-2024\n"
            "Registration No: MYS-EC-2024-558\n"
            "Survey No. 78/1B\n"
            "Village: Vijayanagara\nDistrict: Mysuru\n"
        ),
        reference_clean_text=(
            "FORM NO. 15 CERTIFICATE OF ENCUMBRANCE ON PROPERTY Search Period: 01-01-2015 to 31-12-2024 "
            "Registration No: MYS-EC-2024-558 Survey No. 78/1B Village: Vijayanagara District: Mysuru"
        ),
        expected_entities={"Registration number": ["MYS-EC-2024-558"]},
        expected_surveys=["78/1B"],
        expect_discrepancy=False,
    ),
    EvaluationCase(
        case_id="eval_en_khata_clean",
        language="English",
        document_type="A-Khata Certificate",
        scan_quality="clean_digital",
        text=(
            "BRUHAT BENGALURU MAHANAGARA PALIKE A-KHATA CERTIFICATE\n"
            "Khata No: BBMP-A-99812\n"
            "Name of the Owner: Harish Gowda\n"
            "Document Date: 19-07-2024\n"
            "Property Extent: 2,400 sq. ft.\n"
            "Survey No. 63/2\n"
        ),
        reference_clean_text=(
            "BRUHAT BENGALURU MAHANAGARA PALIKE A-KHATA CERTIFICATE Khata No: BBMP-A-99812 "
            "Name of the Owner: Harish Gowda Document Date: 19-07-2024 Property Extent: 2,400 sq. ft. Survey No. 63/2"
        ),
        expected_entities={"Buyer": ["Harish Gowda"], "Khata number": ["BBMP-A-99812"]},
        expected_surveys=["63/2"],
        expect_discrepancy=False,
    ),
    EvaluationCase(
        case_id="eval_kn_sale_clean",
        language="Kannada",
        document_type="Sale Deed",
        scan_quality="clean_digital",
        text=(
            "ಶುದ್ಧ ಕ್ರಯ ಪತ್ರ\n"
            "ದಸ್ತಾವೇಜು ದಿನಾಂಕ: ೧೦-೦೪-೨೦೨೪\n"
            "ಮಾರಾಟಗಾರರು: ಮಹೇಶ್ ಗೌಡ\n"
            "ಖರೀದಿದಾರರು: ಲಕ್ಷ್ಮಿ ದೇವಿ\n"
            "ಸರ್ವೆ ನಂ. ೮೮/೨\n"
            "ವಿಸ್ತೀರ್ಣ: ೧,೮೦೦ ಚ.ಅಡಿ\n"
            "ಕ್ರಯದ ಮೊತ್ತ: ರೂ. ೪೫,೦೦,೦೦೦/-\n"
            "ಗ್ರಾಮ: ಹೊಸೂರು\nಜಿಲ್ಲೆ: ತುಮಕೂರು\n"
        ),
        reference_clean_text=(
            "ಶುದ್ಧ ಕ್ರಯ ಪತ್ರ ದಸ್ತಾವೇಜು ದಿನಾಂಕ: ೧೦-೦೪-೨೦೨೪ ಮಾರಾಟಗಾರರು: ಮಹೇಶ್ ಗೌಡ "
            "ಖರೀದಿದಾರರು: ಲಕ್ಷ್ಮಿ ದೇವಿ ಸರ್ವೆ ನಂ. ೮೮/೨ ವಿಸ್ತೀರ್ಣ: ೧,೮೦೦ ಚ.ಅಡಿ "
            "ಕ್ರಯದ ಮೊತ್ತ: ರೂ. ೪೫,೦೦,೦೦೦/- ಗ್ರಾಮ: ಹೊಸೂರು ಜಿಲ್ಲೆ: ತುಮಕೂರು"
        ),
        expected_entities={"Seller": ["ಮಹೇಶ್ ಗೌಡ"], "Buyer": ["ಲಕ್ಷ್ಮಿ ದೇವಿ"]},
        expected_surveys=["88/2"],
        expect_discrepancy=False,
    ),
    EvaluationCase(
        case_id="eval_kn_rtc_clean",
        language="Kannada",
        document_type="RTC / Pahani",
        scan_quality="clean_digital",
        text=(
            "ಪಹಣಿ ಪತ್ರ ಆರ್.ಟಿ.ಸಿ ಉತಾರ\n"
            "ಗ್ರಾಮ: ನೆಲಮಂಗಲ\nತಾಲ್ಲೂಕು: ನೆಲಮಂಗಲ\nಜಿಲ್ಲೆ: ಬೆಂಗಳೂರು ಗ್ರಾಮಾಂತರ\n"
            "ಸರ್ವೆ ನಂ. ೩೪/೧\n"
            "ಖಾತೆದಾರರು: ಬಸವರಾಜ್ ಪಾಟೀಲ್\n"
            "ವಿಸ್ತೀರ್ಣ: ೨ ಎಕರೆ\n"
        ),
        reference_clean_text=(
            "ಪಹಣಿ ಪತ್ರ ಆರ್.ಟಿ.ಸಿ ಉತಾರ ಗ್ರಾಮ: ನೆಲಮಂಗಲ ತಾಲ್ಲೂಕು: ನೆಲಮಂಗಲ ಜಿಲ್ಲೆ: ಬೆಂಗಳೂರು ಗ್ರಾಮಾಂತರ "
            "ಸರ್ವೆ ನಂ. ೩೪/೧ ಖಾತೆದಾರರು: ಬಸವರಾಜ್ ಪಾಟೀಲ್ ವಿಸ್ತೀರ್ಣ: ೨ ಎಕರೆ"
        ),
        expected_entities={"Buyer": ["ಬಸವರಾಜ್ ಪಾಟೀಲ್"]},
        expected_surveys=["34/1"],
        expect_discrepancy=False,
    ),
    EvaluationCase(
        case_id="eval_hi_sale_clean",
        language="Hindi",
        document_type="Sale Deed",
        scan_quality="clean_digital",
        text=(
            "विक्रय विलेख बैनामा\n"
            "दस्तावेज़ तिथि: 18-02-2024\n"
            "विक्रेता: संजय शर्मा\n"
            "क्रेता: प्रिया गुप्ता\n"
            "खसरा सं. 52/3\n"
            "क्षेत्रफल: 1200 वर्ग फीट\n"
            "विक्रय प्रतिफल: रु. 55,00,000/-\n"
            "ग्राम: रामपुर\nतहसील: हवेली\nजिला: पुणे\n"
        ),
        reference_clean_text=(
            "विक्रय विलेख बैनामा दस्तावेज़ तिथि: 18-02-2024 विक्रेता: संजय शर्मा क्रेता: प्रिया गुप्ता "
            "खसरा सं. 52/3 क्षेत्रफल: 1200 वर्ग फीट विक्रय प्रतिफल: रु. 55,00,000/- ग्राम: रामपुर तहसील: हवेली जिला: पुणे"
        ),
        expected_entities={"Seller": ["संजय शर्मा"], "Buyer": ["प्रिया गुप्ता"]},
        expected_surveys=["52/3"],
        expect_discrepancy=False,
    ),
    EvaluationCase(
        case_id="eval_ta_sale_clean",
        language="Tamil",
        document_type="Sale Deed",
        scan_quality="clean_digital",
        text=(
            "விற்பனை பத்திரம் கிரய பத்திரம்\n"
            "பதிவு தேதி: 11-05-2024\n"
            "விற்பனையாளர்: கார்த்திக் சுப்பிரமணியன்\n"
            "வாங்குபவர்: திவ்யா நடராஜன்\n"
            "சர்வே எண்: 214/3\n"
            "கிராமம்: தாம்பரம்\nமாவட்டம்: செங்கல்பட்டு\n"
        ),
        reference_clean_text=(
            "விற்பனை பத்திரம் கிரய பத்திரம் பதிவு தேதி: 11-05-2024 விற்பனையாளர்: கார்த்திக் சுப்பிரமணியன் "
            "வாங்குபவர்: திவ்யா நடராஜன் சர்வே எண்: 214/3 கிராமம்: தாம்பரம் மாவட்டம்: செங்கல்பட்டு"
        ),
        expected_entities={"Seller": ["கார்த்திக் சுப்பிரமணியன்"], "Buyer": ["திவ்யா நடராஜன்"]},
        expected_surveys=["214/3"],
        expect_discrepancy=False,
    ),
    EvaluationCase(
        case_id="eval_te_sale_clean",
        language="Telugu",
        document_type="Sale Deed",
        scan_quality="clean_digital",
        text=(
            "విక్రయ దస్తావేజు క్రయ పత్రము\n"
            "నమోదు తేదీ: 22-06-2024\n"
            "విక్రేత: వెంకటేశ్వర రావు\n"
            "కొనుగోలుదారు: అనురాధ దేవి\n"
            "సర్వే నెం. 310/2A\n"
            "గ్రామం: మాదాపూర్\nజిల్లా: రంగారెడ్డి\n"
        ),
        reference_clean_text=(
            "విక్రయ దస్తావేజు క్రయ పత్రము నమోదు తేదీ: 22-06-2024 విక్రేత: వెంకటేశ్వర రావు "
            "కొనుగోలుదారు: అనురాధ దేవి సర్వే నెం. 310/2A గ్రామం: మాదాపూర్ జిల్లా: రంగారెడ్డి"
        ),
        expected_entities={"Seller": ["వెంకటేశ్వర రావు"], "Buyer": ["అనురాధ దేవి"]},
        expected_surveys=["310/2A"],
        expect_discrepancy=False,
    ),
    EvaluationCase(
        case_id="eval_ml_sale_clean",
        language="Malayalam",
        document_type="Sale Deed",
        scan_quality="clean_digital",
        text=(
            "വിൽപ്പന ആധാരം തീറാധാരം\n"
            "വിൽപ്പനക്കാരൻ: രാജേഷ് നായർ\n"
            "വാങ്ങുന്നയാൾ: മീര മേനോൻ\n"
            "സർവേ നമ്പർ: ൪൦൫/൨\n"
            "വില്ലേജ്: ഇടപ്പള്ളി\nജില്ല: എറണാകുളം\n"
        ),
        reference_clean_text=(
            "വിൽപ്പന ആധാരം തീറാധാരം വിൽപ്പനക്കാരൻ: രാജേഷ് നായർ വാങ്ങുന്നയാൾ: മീര മേനോൻ "
            "സർവേ നമ്പർ: ൪൦൫/൨ വില്ലേജ്: ഇടപ്പള്ളി ജില്ല: എറണാകുളം"
        ),
        expected_entities={"Seller": ["രാജേഷ് നായർ"], "Buyer": ["മീര മേനോൻ"]},
        expected_surveys=["405/2"],
        expect_discrepancy=False,
    ),
    EvaluationCase(
        case_id="eval_en_noisy_scan_sim",
        language="English",
        document_type="Gift Deed",
        scan_quality="noisy_scan_sim",
        text=(
            "GlFT DEED executed on 04-09-2024\n"
            "Donor: Aravind Menon\n"
            "Donee: Kavya Menon\n"
            "Survey No. 91/5\n"
            "natural love and affection without monetary considerat1on\n"
            "Seller: Aravind Menonn\n"
        ),
        reference_clean_text=(
            "GIFT DEED executed on 04-09-2024 Donor: Aravind Menon Donee: Kavya Menon "
            "Survey No. 91/5 natural love and affection without monetary consideration Seller: Aravind Menon"
        ),
        expected_entities={"Seller": ["Aravind Menon", "Aravind Menonn"], "Buyer": ["Kavya Menon"]},
        expected_surveys=["91/5"],
        expect_discrepancy=True,
    ),
    EvaluationCase(
        case_id="eval_en_partition_clean",
        language="English",
        document_type="Partition Deed",
        scan_quality="clean_digital",
        text=(
            "DEED OF FAMILY PARTITION\n"
            "Document Date: 14-08-2023\n"
            "Registration No: BNG-PART-2023-3104\n"
            "Joint ancestral property divided by metes and bounds into Schedule A and Schedule B\n"
            "Seller: Narayanan Swamy\n"
            "Buyer: Prakash Swamy\n"
            "Survey No. 112/7\n"
            "North: Road\nEast: Survey No. 112/8\n"
        ),
        reference_clean_text=(
            "DEED OF FAMILY PARTITION Document Date: 14-08-2023 Registration No: BNG-PART-2023-3104 "
            "Joint ancestral property divided by metes and bounds into Schedule A and Schedule B "
            "Seller: Narayanan Swamy Buyer: Prakash Swamy Survey No. 112/7 North: Road East: Survey No. 112/8"
        ),
        expected_entities={"Seller": ["Narayanan Swamy"], "Buyer": ["Prakash Swamy"]},
        expected_surveys=["112/7"],
        expect_discrepancy=False,
    ),
    EvaluationCase(
        case_id="eval_en_release_clean",
        language="English",
        document_type="Release Deed",
        scan_quality="clean_digital",
        text=(
            "DEED OF RELEASE AND RELINQUISHMENT\n"
            "Document Date: 03-11-2023\n"
            "Releasor: Shalini Nair\n"
            "Releasee: Vivek Nair\n"
            "releasing and relinquishing undivided coparcenary share right title and interest\n"
            "Survey No. 205/1\n"
        ),
        reference_clean_text=(
            "DEED OF RELEASE AND RELINQUISHMENT Document Date: 03-11-2023 Releasor: Shalini Nair "
            "Releasee: Vivek Nair releasing and relinquishing undivided coparcenary share right title and interest "
            "Survey No. 205/1"
        ),
        expected_entities={"Seller": ["Shalini Nair"], "Buyer": ["Vivek Nair"]},
        expected_surveys=["205/1"],
        expect_discrepancy=False,
    ),
    EvaluationCase(
        case_id="eval_en_agreement_clean",
        language="English",
        document_type="Agreement of Sale",
        scan_quality="clean_digital",
        text=(
            "AGREEMENT OF SALE\n"
            "Document Date: 21-01-2025\n"
            "Vendor: Deepak Kulkarni\n"
            "Purchaser: Sneha Joshi\n"
            "executory agreement to sell within 90 days earnest money paid balance at registration\n"
            "Survey No. 54/6\n"
        ),
        reference_clean_text=(
            "AGREEMENT OF SALE Document Date: 21-01-2025 Vendor: Deepak Kulkarni Purchaser: Sneha Joshi "
            "executory agreement to sell within 90 days earnest money paid balance at registration Survey No. 54/6"
        ),
        expected_entities={"Seller": ["Deepak Kulkarni"], "Buyer": ["Sneha Joshi"]},
        expected_surveys=["54/6"],
        expect_discrepancy=False,
    ),
    EvaluationCase(
        case_id="eval_en_mother_clean",
        language="English",
        document_type="Mother Deed / Parent Deed",
        scan_quality="clean_digital",
        text=(
            "MOTHER DEED AND PARENT TITLE RECORD\n"
            "Document Date: 12-06-2009\n"
            "Registration No: MYS-PAR-2009-1088\n"
            "Prior conveyance tracing root of title derived from original grantee and predecessor in title\n"
            "Seller: Venkatappa Setty\n"
            "Buyer: Mohan Rao\n"
            "Survey No. 19/4\n"
        ),
        reference_clean_text=(
            "MOTHER DEED AND PARENT TITLE RECORD Document Date: 12-06-2009 Registration No: MYS-PAR-2009-1088 "
            "Prior conveyance tracing root of title derived from original grantee and predecessor in title "
            "Seller: Venkatappa Setty Buyer: Mohan Rao Survey No. 19/4"
        ),
        expected_entities={"Seller": ["Venkatappa Setty"], "Buyer": ["Mohan Rao"]},
        expected_surveys=["19/4"],
        expect_discrepancy=False,
    ),
    EvaluationCase(
        case_id="eval_en_form16_clean",
        language="English",
        document_type="Form 16 EC",
        scan_quality="clean_digital",
        text=(
            "FORM NO. 16 NIL ENCUMBRANCE CERTIFICATE\n"
            "Rule 148 certifying NIL encumbrances and NIL transactions during search period\n"
            "Registration No: EC16-BLR-2025-774\n"
            "Survey No. 83/2\n"
            "Village: Kengeri\nDistrict: Bengaluru Urban\n"
        ),
        reference_clean_text=(
            "FORM NO. 16 NIL ENCUMBRANCE CERTIFICATE Rule 148 certifying NIL encumbrances and NIL transactions "
            "during search period Registration No: EC16-BLR-2025-774 Survey No. 83/2 Village: Kengeri District: Bengaluru Urban"
        ),
        expected_entities={"Registration number": ["EC16-BLR-2025-774"]},
        expected_surveys=["83/2"],
        expect_discrepancy=False,
    ),
    EvaluationCase(
        case_id="eval_en_ekhata_clean",
        language="English",
        document_type="E-Khata Certificate",
        scan_quality="clean_digital",
        text=(
            "E-KHATA DIGITAL KHATA CERTIFICATE FORM 9 AND FORM 11B\n"
            "e-Swathu Panchatantra e-Aasthi QR verified digital property record\n"
            "Khata No: EK-PANCH-44120\n"
            "Name of the Owner: Nitin Hegde\n"
            "Survey No. 129/3\n"
        ),
        reference_clean_text=(
            "E-KHATA DIGITAL KHATA CERTIFICATE FORM 9 AND FORM 11B e-Swathu Panchatantra e-Aasthi QR verified "
            "digital property record Khata No: EK-PANCH-44120 Name of the Owner: Nitin Hegde Survey No. 129/3"
        ),
        expected_entities={"Buyer": ["Nitin Hegde"], "Khata number": ["EK-PANCH-44120"]},
        expected_surveys=["129/3"],
        expect_discrepancy=False,
    ),
    EvaluationCase(
        case_id="eval_en_conversion_clean",
        language="English",
        document_type="Land Conversion Order",
        scan_quality="clean_digital",
        text=(
            "DEPUTY COMMISSIONER LAND CONVERSION ORDER\n"
            "Under Section 95 Karnataka Land Revenue Act converting agricultural land to non-agricultural residential use\n"
            "Document Date: 09-10-2022\n"
            "Name of the Owner: Geetha Kamath\n"
            "Survey No. 71/1\n"
            "Village: Bidadi\nDistrict: Ramanagara\n"
        ),
        reference_clean_text=(
            "DEPUTY COMMISSIONER LAND CONVERSION ORDER Under Section 95 Karnataka Land Revenue Act converting "
            "agricultural land to non-agricultural residential use Document Date: 09-10-2022 Name of the Owner: Geetha Kamath "
            "Survey No. 71/1 Village: Bidadi District: Ramanagara"
        ),
        expected_entities={"Buyer": ["Geetha Kamath"]},
        expected_surveys=["71/1"],
        expect_discrepancy=False,
    ),
    EvaluationCase(
        case_id="eval_en_jda_clean",
        language="English",
        document_type="Joint Development Agreement",
        scan_quality="clean_digital",
        text=(
            "JOINT DEVELOPMENT AGREEMENT\n"
            "Entered between Landowner and Developer Builder sharing 40 percent landowner and 60 percent developer built up area\n"
            "Document Date: 16-04-2024\n"
            "Seller: Siddharth Reddy\n"
            "Buyer: Skyline Builders Pvt Ltd\n"
            "Survey No. 156/2\n"
        ),
        reference_clean_text=(
            "JOINT DEVELOPMENT AGREEMENT Entered between Landowner and Developer Builder sharing 40 percent landowner "
            "and 60 percent developer built up area Document Date: 16-04-2024 Seller: Siddharth Reddy "
            "Buyer: Skyline Builders Pvt Ltd Survey No. 156/2"
        ),
        expected_entities={"Seller": ["Siddharth Reddy"], "Buyer": ["Skyline Builders Pvt Ltd"]},
        expected_surveys=["156/2"],
        expect_discrepancy=False,
    ),
    EvaluationCase(
        case_id="eval_en_lease_clean",
        language="English",
        document_type="Rental / Lease Agreement",
        scan_quality="clean_digital",
        text=(
            "RENTAL LEASE AGREEMENT\n"
            "Tenancy deed for 11 months with monthly rent Rs. 28,000 and refundable security deposit\n"
            "Document Date: 01-02-2025\n"
            "Seller: Varun Kapoor\n"
            "Buyer: Ritu Verma\n"
            "Survey No. 38/9\n"
        ),
        reference_clean_text=(
            "RENTAL LEASE AGREEMENT Tenancy deed for 11 months with monthly rent Rs. 28,000 and refundable security deposit "
            "Document Date: 01-02-2025 Seller: Varun Kapoor Buyer: Ritu Verma Survey No. 38/9"
        ),
        expected_entities={"Seller": ["Varun Kapoor"], "Buyer": ["Ritu Verma"]},
        expected_surveys=["38/9"],
        expect_discrepancy=False,
    ),
    EvaluationCase(
        case_id="eval_kn_gift_clean",
        language="Kannada",
        document_type="Gift Deed",
        scan_quality="clean_digital",
        text=(
            "ದಾನ ಪತ್ರ ನೋಂದಾಯಿತ ಉಡುಗೊರೆ ಪತ್ರ\n"
            "ದಸ್ತಾವೇಜು ದಿನಾಂಕ: ೧೫-೦೭-೨೦೨೪\n"
            "ಮಾರಾಟಗಾರರು: ಶಿವಕುಮಾರ್ ಭಟ್\n"
            "ಖರೀದಿದಾರರು: ಅನುಷಾ ಭಟ್\n"
            "ಸರ್ವೆ ನಂ. ೬೭/೪\n"
            "ಹಣದ ಪ್ರತಿಫಲವಿಲ್ಲದೆ ಪ್ರೀತಿ ವಾತ್ಸಲ್ಯದಿಂದ ಕೊಟ್ಟ ದಾನ ಪತ್ರ\n"
            "ಗ್ರಾಮ: ಶಿವಮೊಗ್ಗ\nಜಿಲ್ಲೆ: ಶಿವಮೊಗ್ಗ\n"
        ),
        reference_clean_text=(
            "ದಾನ ಪತ್ರ ನೋಂದಾಯಿತ ಉಡುಗೊರೆ ಪತ್ರ ದಸ್ತಾವೇಜು ದಿನಾಂಕ: ೧೫-೦೭-೨೦೨೪ ಮಾರಾಟಗಾರರು: ಶಿವಕುಮಾರ್ ಭಟ್ "
            "ಖರೀದಿದಾರರು: ಅನುಷಾ ಭಟ್ ಸರ್ವೆ ನಂ. ೬೭/೪ ಹಣದ ಪ್ರತಿಫಲವಿಲ್ಲದೆ ಪ್ರೀತಿ ವಾತ್ಸಲ್ಯದಿಂದ ಕೊಟ್ಟ ದಾನ ಪತ್ರ "
            "ಗ್ರಾಮ: ಶಿವಮೊಗ್ಗ ಜಿಲ್ಲೆ: ಶಿವಮೊಗ್ಗ"
        ),
        expected_entities={"Seller": ["ಶಿವಕುಮಾರ್ ಭಟ್"], "Buyer": ["ಅನುಷಾ ಭಟ್"]},
        expected_surveys=["67/4"],
        expect_discrepancy=False,
    ),
    EvaluationCase(
        case_id="eval_kn_ec_noisy",
        language="Kannada",
        document_type="Encumbrance Certificate (EC)",
        scan_quality="noisy_scan_sim",
        text=(
            "ಋಣಭಾರ ಪ್ರಮಾಣಪತ್ರ ಇಸಿ ನೋಂದಣಿ ಮತ್ತು ಮುದ್ರಾಂಕ ಇಲಾಖೆ\n"
            "ನೋಂದಣಿ ಸಂಖ್ಯೆ: EC-KA-2024-881\n"
            "ಸರ್ವೆ ನಂ. ೧೦೯/೨\n"
            "ಮಾರಾಟಗಾರರು: ಚಂದ್ರಶೇಖರ್ ರಾವ್\n"
            "ಗ್ರಾಮ: ದಾವಣಗೆರೆ\nಜಿಲ್ಲೆ: ದಾವಣಗೆರೆ\n"
        ),
        reference_clean_text=(
            "ಋಣಭಾರ ಪ್ರಮಾಣಪತ್ರ ಇಸಿ ನೋಂದಣಿ ಮತ್ತು ಮುದ್ರಾಂಕ ಇಲಾಖೆ ನೋಂದಣಿ ಸಂಖ್ಯೆ: EC-KA-2024-881 "
            "ಸರ್ವೆ ನಂ. ೧೦೯/೨ ಮಾರಾಟಗಾರರು: ಚಂದ್ರಶೇಖರ್ ರಾವ್ ಗ್ರಾಮ: ದಾವಣಗೆರೆ ಜಿಲ್ಲೆ: ದಾವಣಗೆರೆ"
        ),
        expected_entities={"Seller": ["ಚಂದ್ರಶೇಖರ್ ರಾವ್"]},
        expected_surveys=["109/2"],
        expect_discrepancy=False,
    ),
    EvaluationCase(
        case_id="eval_hi_partition_clean",
        language="Hindi",
        document_type="Partition Deed",
        scan_quality="clean_digital",
        text=(
            "बंटवारा विलेख पैतृक संयुक्त परिवार की संपत्ति विभाजन\n"
            "दस्तावेज़ तिथि: 20-09-2023\n"
            "विक्रेता: महेन्द्र सिंह\n"
            "क्रेता: विक्रम सिंह\n"
            "खसरा सं. 142/1\n"
            "ग्राम: सीहोर\nजिला: भोपाल\n"
        ),
        reference_clean_text=(
            "बंटवारा विलेख पैतृक संयुक्त परिवार की संपत्ति विभाजन दस्तावेज़ तिथि: 20-09-2023 "
            "विक्रेता: महेन्द्र सिंह क्रेता: विक्रम सिंह खसरा सं. 142/1 ग्राम: सीहोर जिला: भोपाल"
        ),
        expected_entities={"Seller": ["महेन्द्र सिंह"], "Buyer": ["विक्रम सिंह"]},
        expected_surveys=["142/1"],
        expect_discrepancy=False,
    ),
    EvaluationCase(
        case_id="eval_ta_ec_clean",
        language="Tamil",
        document_type="Encumbrance Certificate (EC)",
        scan_quality="clean_digital",
        text=(
            "வில்லங்க சான்றிதழ் ஈசி பதிவுத் துறை\n"
            "பதிவு தேதி: 14-11-2024\n"
            "சர்வே எண்: 318/4\n"
            "விற்பனையாளர்: முருகன் பழனி\n"
            "கிராமம்: மதுரவாயல்\nமாவட்டம்: சென்னை\n"
        ),
        reference_clean_text=(
            "வில்லங்க சான்றிதழ் ஈசி பதிவுத் துறை பதிவு தேதி: 14-11-2024 சர்வே எண்: 318/4 "
            "விற்பனையாளர்: முருகன் பழனி கிராமம்: மதுரவாயல் மாவட்டம்: சென்னை"
        ),
        expected_entities={"Seller": ["முருகன் பழனி"]},
        expected_surveys=["318/4"],
        expect_discrepancy=False,
    ),
    EvaluationCase(
        case_id="eval_te_rtc_clean",
        language="Telugu",
        document_type="RTC / Pahani",
        scan_quality="clean_digital",
        text=(
            "అడంగల్ పహాణీ ఆర్.టి.సి భూమి హక్కుల రికార్డు\n"
            "సర్వే నెం. 275/3\n"
            "కొనుగోలుదారు: శ్రీనివాస రెడ్డి\n"
            "గ్రామం: శంషాబాద్\nజిల్లా: రంగారెడ్డి\n"
        ),
        reference_clean_text=(
            "అడంగల్ పహాణీ ఆర్.టి.సి భూమి హక్కుల రికార్డు సర్వే నెం. 275/3 "
            "కొనుగోలుదారు: శ్రీనివాస రెడ్డి గ్రామం: శంషాబాద్ జిల్లా: రంగారెడ్డి"
        ),
        expected_entities={"Buyer": ["శ్రీనివాస రెడ్డి"]},
        expected_surveys=["275/3"],
        expect_discrepancy=False,
    ),
    EvaluationCase(
        case_id="eval_ml_gift_noisy",
        language="Malayalam",
        document_type="Gift Deed",
        scan_quality="noisy_scan_sim",
        text=(
            "ദാനാധാരം ഇഷ്ടദാന ആധാരം പണം കൈമാറ്റമില്ലാതെ സ്നേഹവാത്സല്യത്താൽ\n"
            "വിൽപ്പനക്കാരൻ: ഗോപിനാഥൻ പിള്ള\n"
            "വാങ്ങുന്നയാൾ: ലക്ഷ്മി പിള്ള\n"
            "സർവേ നമ്പർ: 512/1\n"
            "വില്ലേജ്: തൃക്കാക്കര\nജില്ല: എറണാകുളം\n"
        ),
        reference_clean_text=(
            "ദാനാധാരം ഇഷ്ടദാന ആധാരം പണം കൈമാറ്റമില്ലാതെ സ്നേഹവാത്സല്യത്താൽ "
            "വിൽപ്പനക്കാരൻ: ഗോപിനാഥൻ പിള്ള വാങ്ങുന്നയാൾ: ലക്ഷ്മി പിള്ള സർവേ നമ്പർ: 512/1 വില്ലേജ്: തൃക്കാക്കര ജില്ല: എറണാകുളം"
        ),
        expected_entities={"Seller": ["ഗോപിനാഥൻ പിള്ള"], "Buyer": ["ലക്ഷ്മി പിള്ള"]},
        expected_surveys=["512/1"],
        expect_discrepancy=False,
    ),
    EvaluationCase(
        case_id="eval_en_survey_conflict_pos",
        language="English",
        document_type="Sale Deed",
        scan_quality="noisy_scan_sim",
        text=(
            "DEED OF ABSOLUTE SALE\n"
            "Document Date: 05-05-2024\n"
            "Seller: Kiran Deshpande\n"
            "Buyer: Pooja Kulkarni\n"
            "Schedule property bearing Survey No. 66/2\n"
            "In clause 4 written as Survey No. 66/8 in same recital\n"
        ),
        reference_clean_text=(
            "DEED OF ABSOLUTE SALE Document Date: 05-05-2024 Seller: Kiran Deshpande Buyer: Pooja Kulkarni "
            "Schedule property bearing Survey No. 66/2 In clause 4 written as Survey No. 66/2 in same recital"
        ),
        expected_entities={"Seller": ["Kiran Deshpande"], "Buyer": ["Pooja Kulkarni"]},
        expected_surveys=["66/2", "66/8"],
        expect_discrepancy=True,
    ),
]
