"""Tests for multilingual NER extraction and exact original text retention."""

from __future__ import annotations

from database.models import PageResult
from nlp.ner_extractor import extract_entities


def test_extract_entities_preserves_original_names_and_boundaries() -> None:
    page = PageResult(
        page_number=1,
        width=800,
        height=1100,
        raw_text=(
            "Registration No: BNG-2025-101\n"
            "Registration Date: 15-06-2025\n"
            "Seller: Ramesh Kumaar\n"
            "Buyer: Anita Sharma\n"
            "Previous Owner: Venkatappa Reddy\n"
            "Khata Number: KH-9988\n"
            "Property Extent: 1,200 sq. ft.\n"
            "Property Location: Yelahanka, Bengaluru\n"
            "North: 30 Feet Road\n"
            "South: Site No. 12\n"
            "Witness 1: Suresh Babu\n"
        ),
    )
    entities = extract_entities([page])
    by_type = {e.entity_type: e.original_value for e in entities}

    assert by_type["Seller"] == "Ramesh Kumaar"
    assert by_type["Buyer"] == "Anita Sharma"
    assert by_type["Previous owner"] == "Venkatappa Reddy"
    assert by_type["Khata number"] == "KH-9988"
    assert by_type["Registration number"] == "BNG-2025-101"
    assert by_type["Registration date"] == "15-06-2025"
    assert "1,200 sq. ft" in by_type["Property extent"]
    assert "Yelahanka, Bengaluru" in by_type["Property location"]
    assert by_type["Boundary (North)"] == "30 Feet Road"
    assert by_type["Witness"] == "Suresh Babu"


def test_extract_entities_from_natural_indian_deed_prose() -> None:
    prose = (
        "DEED OF ABSOLUTE SALE\n"
        "This Sale Deed is executed on 15th June 2025 BETWEEN Sri Ramesh Kumar, "
        "S/o Late Narayanappa, aged about 52 years, residing at Bengaluru "
        "(hereinafter called the VENDOR) AND Smt. Anita Sharma, W/o Rajesh Sharma, "
        "aged about 39 years, residing at Mysuru (hereinafter called the PURCHASER).\n"
        "Whereas the Vendor originally acquired the property from Sri Venkatappa Reddy "
        "vide Sale Deed dated 12-03-2010 for a sale consideration of Rs. 45,00,000/-.\n"
        "Schedule: Survey Nos. 125/4, 126/2A and 127/1 situated at Yelahanka, Bengaluru, "
        "measuring 30 x 40 ft bounded on the North by: 30 Feet Road.\n"
        "Later in clause 6, Ramesh Kumaar confirms possession.\n"
        "WITNESSES:\n"
        "1. Suresh Babu, S/o Mohan Rao\n"
        "2. Kavitha Rao\n"
    )
    page = PageResult(page_number=1, width=800, height=1100, raw_text=prose)
    entities = extract_entities([page])
    by_type_multi = {}
    for e in entities:
        by_type_multi.setdefault(e.entity_type, []).append(e.original_value)

    assert "Ramesh Kumar" in by_type_multi.get("Seller", [])
    assert "Anita Sharma" in by_type_multi.get("Buyer", [])
    assert "Venkatappa Reddy" in by_type_multi.get("Previous owner", [])
    assert "Suresh Babu" in by_type_multi.get("Witness", [])
    assert "Kavitha Rao" in by_type_multi.get("Witness", [])
    assert any("45,00,000" in v for v in by_type_multi.get("Sale consideration", []))
    assert any("30 x 40" in v for v in by_type_multi.get("Property extent", []))

    from nlp.spelling_checker import detect_spelling_and_field_errors
    from nlp.survey_extractor import extract_survey_numbers

    surveys = extract_survey_numbers([page])
    norms = [s.normalized_number for s in surveys]
    assert {"125/4", "126/2A", "127/1"}.issubset(set(norms))

    findings = detect_spelling_and_field_errors([page], entities, surveys)
    assert any(
        f.finding_type == "spelling_mismatch" and "Kumaar" in f.extracted_text
        for f in findings
    )


def test_extract_entities_kannada_sale_deed_prose_and_typos() -> None:
    kannada_deed = (
        "ಕ್ರಯ ಪತ್ರ (Sale Deed)\n"
        "ದಿನಾಂಕ: ೧೫-೦೬-೨೦೨೫\n"
        "ನೋಂದಣಿ ಸಂಖ್ಯೆ: BNG-SR-2025-8821\n"
        "ಮಾರಾಟಗಾರರಾದ ಶ್ರೀ ರಮೇಶ್ ಕುಮಾರ್, ತಂದೆ ನಾರಾಯಣಪ್ಪ, ವಯಸ್ಸು ೫೨ ವರ್ಷ, ವಾಸ ಬೆಂಗಳೂರು ರವರು "
        "ಖರೀದಿದಾರರಾದ ಶ್ರೀಮತಿ ಅನಿತಾ ಶರ್ಮಾ, ಗಂಡ ರಾಜೇಶ್ ಶರ್ಮಾ, ವಯಸ್ಸು ೩೯ ವರ್ಷ, ವಾಸ ಮೈಸೂರು ರವರಿಗೆ ಬರೆಸಿಕೊಟ್ಟ ಕ್ರಯ ಪತ್ರ.\n"
        "ಸದರಿ ಆಸ್ತಿಯನ್ನು ಹಿಂದಿನ ಮಾಲೀಕರಾದ ಶ್ರೀ ವೆಂಕಟಪ್ಪ ರೆಡ್ಡಿ ರವರಿಂದ ಖರೀದಿಸಿದ ವಿವರ.\n"
        "ಷರತ್ತು ೪ ರಲ್ಲಿ ರಮೇಶ ಕುಮಾರ ಎಂದು ಬರೆಯಲಾಗಿದೆ.\n"
        "ಆಸ್ತಿ ವಿವರ: ಸರ್ವೇ ನಂ. ೧೨೫/೪ ಮತ್ತು ೧೨೬/೨A, ವಿಸ್ತೀರ್ಣ: ೧೨೦೦ ಚದರ ಅಡಿ\n"
        "ಖಾತಾ ಸಂಖ್ಯೆ: KH-4455\n"
        "ಪೂರ್ವಕ್ಕೆ: ರಸ್ತೆ\n"
        "ಉತ್ತರಕ್ಕೆ: ನಿವೇಶನ ಸಂಖ್ಯೆ ೧೨\n"
        "ಸಾಕ್ಷಿಗಳು:\n"
        "೧. ಶ್ರೀ ಸುರೇಶ್ ಬಾಬು\n"
        "೨. ಶ್ರೀಮತಿ ಕವಿತಾ ರಾವ್\n"
    )
    page = PageResult(page_number=1, width=800, height=1100, raw_text=kannada_deed)
    entities = extract_entities([page])
    by_type_multi = {}
    for e in entities:
        by_type_multi.setdefault(e.entity_type, []).append(e.original_value)

    assert "ರಮೇಶ್ ಕುಮಾರ್" in by_type_multi.get("Seller", [])
    assert "ಅನಿತಾ ಶರ್ಮಾ" in by_type_multi.get("Buyer", [])
    assert "ವೆಂಕಟಪ್ಪ ರೆಡ್ಡಿ" in by_type_multi.get("Previous owner", [])
    assert "ಸುರೇಶ್ ಬಾಬು" in by_type_multi.get("Witness", [])
    assert "ಕವಿತಾ ರಾವ್" in by_type_multi.get("Witness", [])
    assert "KH-4455" in by_type_multi.get("Khata number", [])
    assert "BNG-SR-2025-8821" in by_type_multi.get("Registration number", [])

    from nlp.spelling_checker import detect_spelling_and_field_errors
    from nlp.survey_extractor import extract_survey_numbers

    surveys = extract_survey_numbers([page])
    norms = {s.normalized_number for s in surveys}
    assert {"125/4", "126/2A"}.issubset(norms)

    findings = detect_spelling_and_field_errors([page], entities, surveys)
    assert any(
        f.finding_type == "spelling_mismatch" and "ರಮೇಶ ಕುಮಾರ" in f.extracted_text
        for f in findings
    )


def test_extract_entities_kannada_multiline_and_variants() -> None:
    """Real-world Kannada deed variants: multiline bio, ಬರೆದುಕೊಟ್ಟವರು, ಇವರಿಂದ/ಇವರಿಗೆ, ಪ್ರಾಯ, ಸಾಕ್ಷಿಗಳು:-."""
    deed_a = (
        "ಶುದ್ಧ ಕ್ರಯ ಪತ್ರ\n"
        "ಬರೆದುಕೊಟ್ಟವರು:\n"
        "ಶ್ರೀಯುತ ಮಹೇಶ್ ಗೌಡ, ತಂದೆ ಶಿವಪ್ಪ ಗೌಡ, ಪ್ರಾಯ ೪೮ ವರ್ಷ,\n"
        "ವಾಸ ಯಲಹಂಕ, ಬೆಂಗಳೂರು (ಇನ್ನು ಮುಂದೆ 1ನೇ ಪಾರ್ಟಿ ಮಾರಾಟಗಾರರು)\n"
        "ಬರೆದುಕೊಂಡವರು:\n"
        "ಶ್ರೀಮತಿ ಲಕ್ಷ್ಮೀ ದೇವಿ, ಧರ್ಮಪತ್ನಿ ರಾಜಣ್ಣ, ಪ್ರಾಯ ೩೬ ವರ್ಷ,\n"
        "ವಾಸ ಜಯನಗರ, ಬೆಂಗಳೂರು (ಇನ್ನು ಮುಂದೆ 2ನೇ ಪಾರ್ಟಿ ಖರೀದಿದಾರರು)\n"
        "ಮೂಲ ಮಾಲೀಕರು: ದಿವಂಗತ ಶ್ರೀ ಕೃಷ್ಣಪ್ಪ\n"
        "ಸಾಕ್ಷಿಗಳು:-\n\n"
        "೧) ಸಾಕ್ಷಿ ೧: ಶ್ರೀ ನಾಗರಾಜ್\n"
        "೨) ಶ್ರೀ ಪ್ರಕಾಶ್ ಕುಮಾರ್\n"
    )
    page_a = PageResult(page_number=1, width=800, height=1100, raw_text=deed_a)
    ents_a = extract_entities([page_a])
    by_a = {}
    for e in ents_a:
        by_a.setdefault(e.entity_type, []).append(e.original_value)

    assert "ಮಹೇಶ್ ಗೌಡ" in by_a.get("Seller", []), f"Got Sellers: {by_a.get('Seller')}"
    assert "ಲಕ್ಷ್ಮೀ ದೇವಿ" in by_a.get("Buyer", []), f"Got Buyers: {by_a.get('Buyer')}"
    assert "ಕೃಷ್ಣಪ್ಪ" in by_a.get("Previous owner", []), f"Got Prev: {by_a.get('Previous owner')}"
    assert "ನಾಗರಾಜ್" in by_a.get("Witness", []), f"Got Witnesses: {by_a.get('Witness')}"
    assert "ಪ್ರಕಾಶ್ ಕುಮಾರ್" in by_a.get("Witness", []), f"Got Witnesses: {by_a.get('Witness')}"

    # Test fallback ಇವರಿಂದ / ಇವರಿಗೆ without explicit ಮಾರಾಟಗಾರ/ಖರೀದಿದಾರ keywords
    deed_b = (
        "ಕ್ರಯ ಪತ್ರ\n"
        "ಶ್ರೀಯುತ ಬಸವರಾಜ್ ಪಾಟೀಲ್, ತಂದೆ ಚನ್ನಪ್ಪ ಪಾಟೀಲ್, ವಾಸ ಹುಬ್ಬಳ್ಳಿ ಇವರಿಂದ\n"
        "ಶ್ರೀಮತಿ ಸುನೀತಾ ಕುಲಕರ್ಣಿ, ಗಂಡ ಅಶೋಕ್ ಕುಲಕರ್ಣಿ, ವಾಸ ಧಾರವಾಡ ಇವರಿಗೆ ಬರೆಸಿಕೊಟ್ಟ ಪತ್ರ.\n"
    )
    page_b = PageResult(page_number=1, width=800, height=1100, raw_text=deed_b)
    ents_b = extract_entities([page_b])
    by_b = {}
    for e in ents_b:
        by_b.setdefault(e.entity_type, []).append(e.original_value)

    assert "ಬಸವರಾಜ್ ಪಾಟೀಲ್" in by_b.get("Seller", []), f"Got Sellers: {by_b.get('Seller')}"
    assert "ಸುನೀತಾ ಕುಲಕರ್ಣಿ" in by_b.get("Buyer", []), f"Got Buyers: {by_b.get('Buyer')}"


def test_extract_entities_and_classify_all_remaining_languages() -> None:
    """Verify Seller/Buyer/Previous owner/Witness NER & classification in HI, TA, TE, ML."""
    from nlp.document_classifier import classify_document

    samples = [
        (
            "Hindi",
            "Sale Deed",
            (
                "विक्रय विलेख (Sale Deed)\n"
                "विक्रेता श्री सुरेश शर्मा, पुत्र श्री मोहन लाल, आयु 50 वर्ष, निवासी जयपुर\n"
                "क्रेता श्रीमती मीना गुप्ता, पत्नी श्री राजेश गुप्ता, आयु 38 वर्ष, निवासी जयपुर\n"
                "पूर्व स्वामी: श्री हरिश्चंद्र वर्मा\n"
                "गवाह:\n"
                "1. श्री अनिल कुमार\n"
                "2. श्री विजय सिंह\n"
            ),
            "सुरेश शर्मा",
            "मीना गुप्ता",
            "हरिश्चंद्र वर्मा",
            "अनिल कुमार",
        ),
        (
            "Tamil",
            "Sale Deed",
            (
                "விற்பனை பத்திரம்\n"
                "விற்பனையாளர் திரு. கார்த்திக் சுந்தர், தந்தை சுந்தரமூர்த்தி, வயது 45, வசிக்கும் சென்னை\n"
                "வாங்குபவர் திருமதி. பிரியா நாதன், கணவர் நாதன், வயது 36, வசிக்கும் மதுரை\n"
                "முந்தைய உரிமையாளர்: திரு. வேலுசாமி\n"
                "சாட்சிகள்:\n"
                "1. திரு. முருகன்\n"
            ),
            "கார்த்திக் சுந்தர்",
            "பிரியா நாதன்",
            "வேலுசாமி",
            "முருகன்",
        ),
        (
            "Telugu",
            "Sale Deed",
            (
                "విక్రయ దస్తావేజు\n"
                "విక్రేత శ్రీ రమేష్ బాబు, తండ్రి వెంకయ్య, వయస్సు 51, నివాసి హైదరాబాద్\n"
                "కొనుగోలుదారు శ్రీమతి లక్ష్మి ప్రసన్న, భర్త శ్రీనివాస్, వయస్సు 40, నివాసి విజయవాడ\n"
                "మునుపటి యజమాని: శ్రీ సత్యనారాయణ\n"
                "సాక్షులు:\n"
                "1. శ్రీ కిరణ్ కుమార్\n"
            ),
            "రమేష్ బాబు",
            "లక్ష్మి ప్రసన్న",
            "సత్యనారాయణ",
            "కిరణ్ కుమార్",
        ),
        (
            "Malayalam",
            "Sale Deed",
            (
                "വിൽപ്പന ആധാരം\n"
                "വിൽപ്പനക്കാരൻ ശ്രീ. രാജീവ് നായർ, പിതാവ് ഗോപാലൻ നായർ, വയസ്സ് 49, താമസം കൊച്ചി\n"
                "വാങ്ങുന്നയാൾ ശ്രീമതി. അഞ്ജലി മേനോൻ, ഭർത്താവ് സുരേഷ് മേനോൻ, വയസ്സ് 37, താമസം തൃശ്ശൂർ\n"
                "മുമ്പത്തെ ഉടമ: ശ്രീ. മാധവൻ പിള്ള\n"
                "സാക്ഷികൾ:\n"
                "1. ശ്രീ. വിനോദ് കുമാർ\n"
            ),
            "രാജീവ് നായർ",
            "അഞ്ജലി മേനോൻ",
            "മാധവൻ പിള്ള",
            "വിനോദ് കുമാർ",
        ),
    ]

    for lang_name, expected_cat, text, exp_seller, exp_buyer, exp_prev, exp_witness in samples:
        page = PageResult(page_number=1, width=800, height=1100, raw_text=text)
        ents = extract_entities([page])
        by_type = {}
        for e in ents:
            by_type.setdefault(e.entity_type, []).append(e.original_value)

        assert exp_seller in by_type.get("Seller", []), f"[{lang_name}] Seller missing: {by_type}"
        assert exp_buyer in by_type.get("Buyer", []), f"[{lang_name}] Buyer missing: {by_type}"
        assert exp_prev in by_type.get("Previous owner", []), f"[{lang_name}] Prev owner missing: {by_type}"
        assert exp_witness in by_type.get("Witness", []), f"[{lang_name}] Witness missing: {by_type}"

        cls_res = classify_document(text, "")
        pred_cat = cls_res[0] if isinstance(cls_res, tuple) else cls_res.predicted_category
        assert pred_cat == expected_cat, (
            f"[{lang_name}] Expected '{expected_cat}', got '{pred_cat}'"
        )


def test_universal_broken_pdf_spacing_and_table_cells_all_scripts() -> None:
    """Verify repair_indic_pdf_spacing & table-cell extraction across EN/KN/HI/TA/TE/ML."""
    from nlp.survey_extractor import extract_survey_numbers
    from nlp.text_cleaner import clean_extracted_text, repair_indic_pdf_spacing

    # 1. Duplicate Indic combining marks & broken Kannada syllable spacing
    kn_broken = clean_extracted_text("ನೋಂಂದಣಿ ದಿನಾಂ ಕ: 14/08/2023\nಶ್ರೀ ಮತಿ ರೇ ವತಿ ವೆಂಂ ಕಟೇ ಶ್\nಸರ್ವೆ ನಂ ಬರ್\n118/2A")
    kn_repaired = repair_indic_pdf_spacing(kn_broken)
    assert "ನೋಂದಣಿ" in kn_repaired
    assert "ದಿನಾಂಕ" in kn_repaired
    assert "ಶ್ರೀಮತಿ" in kn_repaired

    # 2. Broken Hindi & Tamil & Telugu & Malayalam syllable spacing
    hi_repaired = repair_indic_pdf_spacing("वि क्रे ता श्री म ती मी ना गु प्ता , नि वा सी ज य पु र")
    assert "विक्रेता" in hi_repaired
    assert "श्रीमती" in hi_repaired

    # 3. Survey number table-cell newline across all 6 scripts
    for label in [
        "Survey Number\n118/2A",
        "ಸರ್ವೆ ನಂಬರ್\n118/2A",
        "सर्वे संख्या\n118/2A",
        "சர்வே எண்\n118/2A",
        "సర్వే నంబర్\n118/2A",
        "സർവേ നമ്പർ\n118/2A",
    ]:
        survs = extract_survey_numbers([PageResult(page_number=1, width=800, height=1100, raw_text=label)])
        assert any(s.normalized_number == "118/2A" for s in survs), f"Missed survey in: {label!r}"


def test_khata_table_multiline_receipt_and_boundary_survey_accuracy() -> None:
    """PDF table-cell newlines, wrapped Indic words, receipt codes, and boundary surveys."""
    from nlp.date_extractor import extract_dates
    from nlp.spelling_checker import detect_spelling_and_field_errors
    from nlp.survey_extractor import extract_survey_numbers

    khata_text = (
        "ಖಾತಾ ಪ್ರಮಾಣಪತ್ರ (KHATA CERTIFICATE)\n"
        "ವಿತರಣಾ ದಿನಾಂಕ: 28/09/2023\n"
        "ಆಸ್ತಿ ಗುರುತಿನ ಸಂಖ್ಯೆ (PID / E-Swathu\nID)\n"
        "150200401900208412\n"
        "ಖಾತಾ ಸಂಖ್ಯೆ (Khata Number)\n"
        "೪೧೮ / ೧೧೮-೨ಬಿ (418/118-2B)\n"
        "ಹಾಲಿ ಖಾತೆದಾರರ ಹೆಸರು\n"
        "ಶ್ರೀಮತಿ ರೇವತಿ ವೆಂಕಟೇಶ್ (ಕೋಂ ಬಿ. ಆರ್. ವೆಂಕಟೇಶ್)\n"
        "ಹಿಂದಿನ ಖಾತೆದಾರರ ಹೆಸರು\n"
        "ಶ್ರೀ ಕೆ. ಎಸ್. ನಾರಾಯಣ ಮೂರ್ತಿ (ತಂದೆ ದಿ. ಕೆ. ಸೀತಾರಾಮಯ್ಯ)\n"
        "ಸರ್ವೆ ನಂಬರ್ 118/2B\n"
        "ಆಸ್ತಿಯ ಸ್ಥಳ ಮತ್ತು ವಿಳಾಸ\n"
        "ಮಲ್ಲಸಂದ್ರ ಅಗ್ರಹಾರ ಗ್ರಾಮ, ಕೆಂಗೇರಿ ಹೋ\n"
        "ಬಳಿ, ಬೆಂಗಳೂರು ದಕ್ಷಿಣ ತಾಲ್ಲೂಕು\n"
        "ಭೂಪರಿವರ್ತನೆ ಆದೇಶ ಸಂಖ್ಯೆ\n"
        "ALN(S)SR/214/2018-19, ದಿನಾಂಕ: 22/11/2018\n"
        "ಚಕ್ಕುಬಂದಿ — ಪಶ್ಚಿಮಕ್ಕೆ (West) ಸರ್ವೆ ನಂಬರ್ 118/1 ರ ಜಮೀನು\n"
        "ರಶೀದಿ ಸಂಖ್ಯೆ: RCPT/20-21/1042 (14/06/2020)\n"
    )
    page = PageResult(page_number=1, width=800, height=1100, raw_text=khata_text)
    ents = extract_entities([page])
    by_type = {}
    for e in ents:
        by_type.setdefault(e.entity_type, []).append(e.original_value)

    assert any("ರೇವತಿ ವೆಂಕಟೇಶ್" in v for v in by_type.get("Buyer", [])), by_type
    assert any("ನಾರಾಯಣ ಮೂರ್ತಿ" in v for v in by_type.get("Previous owner", [])), by_type
    assert any("418/118-2B" in v for v in by_type.get("Khata number", [])), by_type
    assert "150200401900208412" in by_type.get("Property ID", []), by_type
    assert "ALN(S)SR/214/2018-19" in by_type.get("Conversion order", []), by_type
    assert any("ಕೆಂಗೇರಿ ಹೋಬಳಿ" in v for v in by_type.get("Property location", [])), by_type

    # Mixed-separator receipt code RCPT/20-21/1042 must NOT be parsed as a date
    raw_dates = [raw for raw, _ in extract_dates(khata_text)]
    assert "20-21/1042" not in raw_dates, f"Receipt code leaked into dates: {raw_dates}"
    assert "28/09/2023" in raw_dates
    assert "14/06/2020" in raw_dates

    surveys = extract_survey_numbers([page])
    findings = detect_spelling_and_field_errors([page], ents, surveys)
    assert not any(f.finding_type == "date_inconsistency" for f in findings), findings


def test_ec_compound_and_stacked_buyer_seller_snapshot() -> None:
    """Verify Seller & Buyer extraction from EC clauses, compound labels, and stacked PDF tables."""
    from core.summary_builder import build_executive_property_summary
    from database.models import DocumentAnalysisResult, SessionVerificationResult

    stacked_text = (
        "1. Seller / Vendor\n"
        "Sri Raghavendra Rao, S/o Narayana Rao\n"
        "2. Purchaser / Buyer\n"
        "Smt. Lakshmi Devi, W/o Mohan Rao\n"
    )
    stacked_page = PageResult(page_number=1, width=800, height=1100, raw_text=stacked_text)
    ents_stack = extract_entities([stacked_page])
    assert any("Raghavendra Rao" in e.original_value for e in ents_stack if e.entity_type == "Seller"), ents_stack
    assert any("Lakshmi Devi" in e.original_value for e in ents_stack if e.entity_type == "Buyer"), ents_stack

    ec_text = (
        "FORM 15 ENCUMBRANCE CERTIFICATE\n"
        "Entry 2 (14-03-2025): Sale Deed BLR-E-8841-2025 executed by Smt. Lakshmi Devi to Sri Vikramaditya Sharma for Rs. 1,25,00,000/-.\n"
    )
    ec_page = PageResult(page_number=1, width=800, height=1100, raw_text=ec_text)
    ents_ec = extract_entities([ec_page])
    assert any("Lakshmi Devi" in e.original_value for e in ents_ec if e.entity_type == "Seller"), ents_ec
    assert any("Vikramaditya Sharma" in e.original_value for e in ents_ec if e.entity_type == "Buyer"), ents_ec

    mother_doc = DocumentAnalysisResult(
        doc_id="m1",
        filename="mother.pdf",
        file_format="pdf",
        page_count=1,
        pages=[stacked_page],
        selected_category="Mother Deed",
        detected_category="Mother Deed",
        category_confidence=0.95,
        category_match=True,
        primary_language="English",
        entities=ents_stack,
    )
    sale_doc = DocumentAnalysisResult(
        doc_id="s1",
        filename="sale.pdf",
        file_format="pdf",
        page_count=1,
        pages=[ec_page],
        selected_category="Sale Deed",
        detected_category="Sale Deed",
        category_confidence=0.95,
        category_match=True,
        primary_language="English",
        entities=ents_ec,
    )
    sess = SessionVerificationResult(
        session_id="snap_test",
        workspace_id="w1",
        workspace_name="w1",
        owner_username="demo",
        documents=[mother_doc, sale_doc],
    )
    ex = build_executive_property_summary(sess)
    assert "Vikramaditya Sharma" in ex["current_buyer"]
    assert "Lakshmi Devi" not in ex["current_buyer"]
    assert "Lakshmi Devi" in ex["current_seller"]


def test_kannada_pdf_duplicate_marks_wrapped_initials_boundaries_and_witnesses() -> None:
    """Verify healing of duplicate Indic marks, wrapped initials, all 4 stacked boundaries, and witness blocks."""
    raw_kn_deed = (
        "ನೋಂಂದಣಿ ದಿನಾಂಕ: 14/08/2023\n"
        "ಕ್ರಯದ ಮೌಲ್ಯ: ₹ 80,00,000/-\n"
        "ಬೆಂಂಗಳೂರು ನಗರ ಜಿಲ್ಲೆ, ಬೆಂಂಗಳೂರು ದಕ್ಷಿಣ ತಾಲ್ಲೂಕು, ಕೆಂಗೇರಿ ಉಪನೋಂಂದಣಾಧಿಕಾರಿಗಳ ವ್ಯಾಪ್ತಿಯಲ್ಲಿ\n"
        "೧. ಮಾರಾಟಗಾರರು (ಕ್ರಯಕ್ಕೆ ಕೊಡುವವರು / VENDOR)\n"
        "ಶ್ರೀ ಕೆ. ಎಸ್.\n"
        "ನಾರಾಯಣಮೂರ್ತಿ, ತಂದೆ ದಿವಂಗತ ಕೆ. ಸೀತಾರಾಮಯ್ಯ\n"
        "೨. ಖರೀದಿದಾರರು (ಕ್ರಯಕ್ಕೆ ತೆಗೆದುಕೊಳ್ಳುವವರು / PURCHASER)\n"
        "ಶ್ರೀಮತಿ ರೇವತಿ ವೆಂಂಕಟೇಶ್, ಕೋಂಂ ಶ್ರೀ ಬಿ. ಆರ್. ವೆಂಕಟೇಶ್\n"
        "ಮಲ್ಲಸಂದ್ರ ಅಗ್ರಹಾರ ಗ್ರಾಮ, ಕೆಂಗೇರಿ ಹೋ\nಬಳಿ\n"
        "ಪೂರ್ವಕ್ಕೆ (East)\n"
        "30 ಅಡಿ ಅಗಲದ ಗ್ರಾಮ ಪಂಚಾಯತಿ ರಸ್ತೆ\n"
        "ಪಶ್ಚಿಮಕ್ಕೆ (West)\n"
        "ಸರ್ವೆ ನಂಬರ್ 118/1 ರ ಶ್ರೀ ಎಂ. ಜಗದೀಶ್ ಅವರ ಜಮೀನು\n"
        "ಉತ್ತರಕ್ಕೆ (North)\n"
        "ಸರ್ವೆ ನಂಬರ್ 117 ರ ರಾಜಕಾಲುವೆ ಮೀಸಲು ಪ್ರದೇಶ\n"
        "ದಕ್ಷಿಣಕ್ಕೆ (South)\n"
        "ಸರ್ವೆ ನಂಬರ್ 118/2B ರ ಶ್ರೀಮತಿ ಸುಮತಿ ದೇವಿ ಅವರ ನಿವೇಶನ\n"
        "೮. ಸಾಕ್ಷಿದಾರರ ದೃಢೀಕರಣ (WITNESS ATTESTATION)\n"
        "ಕ್ರ.ಸಂ.\n"
        "ಸಾಕ್ಷಿದಾರರ ಪೂರ್ಣ ಹೆಸರು ಮತ್ತು ವಿಳಾಸ\n"
        "ಸಾಕ್ಷಿದಾರರ ಸಹಿ\n"
        "೧\n"
        "ಶ್ರೀ ಎಚ್. ಆರ್. ಪ್ರಕಾಶ್, ತಂದೆ ದಿವಂಗತ ರಾಮಕೃಷ್ಣಯ್ಯ\n"
        "೨\n"
        "ಶ್ರೀಮತಿ ವೀಣಾ ಮಂಜುನಾಥ್, ಕೋಂಂ ಮಂಜುನಾಥ್ ಬಿ. ಎನ್.\n"
    )
    p1 = PageResult(page_number=1, width=800, height=1100, raw_text=raw_kn_deed)
    ents = extract_entities([p1])
    by_type = {}
    for e in ents:
        by_type.setdefault(e.entity_type, []).append(e.original_value)

    assert "ಕೆ. ಎಸ್. ನಾರಾಯಣಮೂರ್ತಿ" in by_type.get("Seller", []), by_type
    assert "ರೇವತಿ ವೆಂಕಟೇಶ್" in by_type.get("Buyer", []), by_type
    assert "14/08/2023" in by_type.get("Registration date", []), by_type
    assert "₹ 80,00,000/-" in by_type.get("Sale consideration", []), by_type
    assert "ಬೆಂಗಳೂರು ನಗರ" in by_type.get("District", []), by_type
    assert "ಬೆಂಗಳೂರು ದಕ್ಷಿಣ" in by_type.get("Taluk", []), by_type
    assert "ಮಲ್ಲಸಂದ್ರ ಅಗ್ರಹಾರ" in by_type.get("Village", []), by_type
    assert "ಕೆಂಗೇರಿ" in by_type.get("Sub-registrar office", []), by_type
    assert "ಎಚ್. ಆರ್. ಪ್ರಕಾಶ್" in by_type.get("Witness", []), by_type
    assert "ವೀಣಾ ಮಂಜುನಾಥ್" in by_type.get("Witness", []), by_type
    assert "ಸಾಕ್ಷಿದಾರರ ಸಹಿ" not in " ".join(by_type.get("Property location", []))
    assert by_type.get("Boundary (ಪೂರ್ವಕ್ಕೆ)") == ["30 ಅಡಿ ಅಗಲದ ಗ್ರಾಮ ಪಂಚಾಯತಿ ರಸ್ತೆ"], by_type
    assert any("118/1" in b for b in by_type.get("Boundary (ಪಶ್ಚಿಮಕ್ಕೆ)", [])), by_type
    assert any("117" in b for b in by_type.get("Boundary (ಉತ್ತರಕ್ಕೆ)", [])), by_type
    assert any("118/2B" in b for b in by_type.get("Boundary (ದಕ್ಷಿಣಕ್ಕೆ)", [])), by_type

    khata_en = PageResult(
        page_number=1,
        width=800,
        height=1100,
        raw_text=(
            "Owner Name: Arjun Deshmukh\n"
            "Buyer Reference: Meera Krishnan\n"
            "Previous Owner: Prabhakar Nair (under Registered Mother Deed BLR-1992)\n"
            "Sale Consideration: Rs. 1,25,00,000/-\n"
            "Witness 1: Raghavendra Rao | Witness 2: Sunitha Menon\n"
        ),
    )
    ents_en = extract_entities([khata_en])
    by_en = {}
    for e in ents_en:
        by_en.setdefault(e.entity_type, []).append(e.original_value)
    assert by_en.get("Buyer") == ["Meera Krishnan"], by_en
    assert by_en.get("Seller") == ["Arjun Deshmukh"], by_en
    assert by_en.get("Previous owner") == ["Prabhakar Nair"], by_en
    assert by_en.get("Sale consideration") == ["Rs. 1,25,00,000/-"], by_en
    assert set(by_en.get("Witness", [])) == {"Raghavendra Rao", "Sunitha Menon"}, by_en

