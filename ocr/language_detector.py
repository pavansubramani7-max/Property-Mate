"""Hybrid Unicode Script + Character N-gram ML Language Identification (EN, KN, HI, TA, TE, ML)."""

from __future__ import annotations

import math
import re
from collections import Counter
from functools import lru_cache
from typing import Any, Dict, List, Tuple

_LANG_TRAINING_CORPUS: List[Tuple[str, str]] = [
    # English property corpus
    ("Deed of Absolute Sale executed between Seller and Buyer for Schedule Property boundaries north south east west", "English"),
    ("Encumbrance Certificate Form 15 search period nil encumbrance Sub-Registrar Office consideration amount paid", "English"),
    ("Municipal Khata Certificate and Assessment Register Extract Tax Paid Receipt Property Identification Number PID", "English"),
    ("Record of Rights Tenancy and Crops Survey Number Subdivision Extent Village Taluk District Karnataka", "English"),
    ("Gift Deed natural love and affection Donor transfers ownership rights to Donee without monetary consideration", "English"),
    ("Mother Deed parent chain of title prior conveyance indemnity clause Section 54 Transfer of Property Act", "English"),
    # Kannada property corpus
    ("ಶುದ್ಧ ಕ್ರಯ ಪತ್ರ ಮಾರಾಟಗಾರರು ಖರೀದಿದಾರರು ಸರ್ವೆ ನಂಬರ್ ಉಪವಿಭಾಗ ವಿಸ್ತೀರ್ಣ ಚತುರ್ದಿಕ್ಕು ಗ್ರಾಮ ತಾಲ್ಲೂಕು ಜಿಲ್ಲೆ", "Kannada"),
    ("ನೋಂದಣಿ ಸಂಖ್ಯೆ ಉಪ ನೋಂದಣಾಧಿಕಾರಿ ಕಚೇರಿ ಕ್ರಯದ ಮೊತ್ತ ಹಕ್ಕು ವರ್ಗಾವಣೆ ಹಿಂದಿನ ಮಾಲೀಕರು ಸಾಕ್ಷಿ ಸಹಿ", "Kannada"),
    ("ಖಾತಾ ಪ್ರಮಾಣ ಪತ್ರ ಬಿಬಿಎಂಪಿ ಕಂದಾಯ ಪಾವತಿ ರಸೀದಿ ಎ-ಖಾತಾ ಬಿ-ಖಾತಾ ಇ-ಖಾತಾ ವಾರ್ಡ್ ಸಂಖ್ಯೆ", "Kannada"),
    ("ಋಣಭಾರ ಪ್ರಮಾಣ ಪತ್ರ ಫಾರ್ಮ್ 15 ಫಾರ್ಮ್ 16 ಆಸ್ತಿಯ ಮೇಲಿನ ಸಾಲ ಅಡಮಾನ ಪರಿಶೀಲನೆ", "Kannada"),
    ("ಪಹಣಿ ಆರ್.ಟಿ.ಸಿ ಉತಾರ ಹಕ್ಕು ಬದಲಾವಣೆ ಖಾತಾ ಹಿಸ್ಸಾ ಭೂ ಪರಿವರ್ತನೆ ಆದೇಶ ಜಿಲ್ಲಾಧಿಕಾರಿ", "Kannada"),
    ("ದಾನ ಪತ್ರ ವಿಭಾಗ ಪತ್ರ ಹಕ್ಕು ಬಿಡುಗಡೆ ಪತ್ರ ಮರಣ ಶಾಸನ ಮುಖತ್ಯಾರನಾಮೆ ಬಾಡಿಗೆ ಕರಾರು", "Kannada"),
    # Hindi property corpus
    ("विक्रय विलेख बैनामा विक्रेता क्रेता खसरा संख्या सर्वे नंबर क्षेत्रफल चौहद्दी ग्राम तहसील जिला", "Hindi"),
    ("पंजीकरण संख्या उप निबंधक कार्यालय प्रतिफल राशि स्वामित्व हस्तांतरण पूर्व स्वामी गवाह", "Hindi"),
    ("खतौनी जमाबंदी खाता संख्या दाखिल खारिज नामांतरण भूमि उपयोग परिवर्तन आदेश", "Hindi"),
    ("भार प्रमाण पत्र एन्कम्ब्रेन्स सर्टिफिकेट फॉर्म 15 गिरवी ऋण मुक्त संपत्ति जांच", "Hindi"),
    ("दान पत्र बंटवारा नामा त्याग पत्र वसीयत मुख्तारनामा किराया अनुबंध पट्टा", "Hindi"),
    # Tamil property corpus
    ("விற்பனை பத்திரம் கிரய பத்திரம் விற்பனையாளர் வாங்குபவர் சர்வே எண் உட்பிரிவு பரப்பளவு எல்லைகள்", "Tamil"),
    ("பட்டா சிட்டா அடங்கல் நில அளவை எண் தாலுகா மாவட்டம் கிராமம் உரிமை மாற்றம்", "Tamil"),
    ("வில்லங்க சான்றிதழ் பதிவு எண் சார்பதிவாளர் அலுவலகம் கடன் சுமை இன்மை சான்று", "Tamil"),
    ("தான செட்டில்மெண்ட் பாகப்பிரிவினை பத்திரம் உயில் அதிகார பத்திரம் வாடகை ஒப்பந்தம்", "Tamil"),
    # Telugu property corpus
    ("విక్రయ దస్తావేజు క్రయ పత్రము విక్రేత కొనుగోలుదారు సర్వే నంబర్ సబ్ డివిజన్ విస్తీర్ణం హద్దులు", "Telugu"),
    ("నమోదు సంఖ్య సబ్ రిజిస్ట్రార్ కార్యాలయం ప్రతిఫలం పూర్వ యజమాని సాక్షులు", "Telugu"),
    ("పహాణీ అడంగల్ ఆర్వోఆర్ ఖాతా మ్యుటేషన్ గ్రామం మండలం జిల్లా", "Telugu"),
    ("ఎన్‌కంబరెన్స్ సర్టిఫికేట్ ఈసీ రుణ విముక్తి దాన పత్రము భాగ పంపిణీ పత్రము", "Telugu"),
    # Malayalam property corpus
    ("വിൽപ്പന ആധാരം തീറാധാരം വിൽപ്പനക്കാരൻ വാങ്ങുന്നയാൾ സർവേ നമ്പർ വിസ്തീർണ്ണം അതിരുകൾ", "Malayalam"),
    ("രജിസ്ട്രേഷൻ നമ്പർ സബ് രജിസ്ട്രാർ ഓഫീസ് പ്രതിഫലം മുൻ ഉടമസ്ഥൻ സാക്ഷികൾ", "Malayalam"),
    ("തണ്ടപ്പേർ പട്ടയം പോക്കുവരവ് അടങ്കൽ വില്ലേജ് താലൂക്ക് ജില്ല", "Malayalam"),
    ("കുടിക്കട സർട്ടിഫിക്കറ്റ് ബാധ്യത ഇല്ലാത്ത വസ്തു ദാനാധാരം ഭാഗപത്രം പാട്ടക്കരാർ", "Malayalam"),
]

_ROMANIZED_MARKERS: Dict[str, Tuple[str, ...]] = {
    "Kannada": ("kraya patra", "maratagararu", "kharididararu", "pahani", "chaturdikku", "bhuparivartane", "hobli", "taluku"),
    "Hindi": ("bainama", "vikray", "khatauni", "khasra", "dakhil kharij", "chauhaddi", "tehsil", "mukhtarnama"),
    "Tamil": ("kiraya pathiram", "patta chitta", "villangam", "adangal", "sarpadhivalar"),
    "Telugu": ("vikraya dastaveju", "adangal", "mandal", "pahani"),
    "Malayalam": ("theeradharam", "thandaper", "pokkuvaravu", "kudikkada"),
}


def _char_ngrams(text: str, min_n: int = 2, max_n: int = 4) -> Counter[str]:
    counts: Counter[str] = Counter()
    for token in re.findall(r"\w+", text.lower()):
        padded = f" {token} "
        L = len(padded)
        for n in range(min_n, max_n + 1):
            for i in range(L - n + 1):
                counts[padded[i : i + n]] += 1
    return counts


class _CharNgramNaiveBayes:
    """Zero-DLL pure-Python TF-IDF-weighted Character N-Gram Naive Bayes classifier."""

    def __init__(self, alpha: float = 0.25) -> None:
        self.alpha = alpha
        self.classes_: List[str] = []
        self.idf: Dict[str, float] = {}
        self.log_likelihood: Dict[str, Dict[str, float]] = {}
        self.unknown_log: Dict[str, float] = {}

    def fit(self, texts: List[str], labels: List[str]) -> "_CharNgramNaiveBayes":
        n_docs = len(texts)
        df: Counter[str] = Counter()
        doc_grams = [_char_ngrams(t) for t in texts]
        for g in doc_grams:
            for feat in g:
                df[feat] += 1
        vocab = set(df.keys())
        self.idf = {f: math.log((1.0 + n_docs) / (1.0 + c)) + 1.0 for f, c in df.items()}

        by_class: Dict[str, Counter[str]] = {}
        for g, lbl in zip(doc_grams, labels):
            cls_c = by_class.setdefault(lbl, Counter())
            for feat, cnt in g.items():
                cls_c[feat] += (1.0 + math.log(cnt)) * self.idf[feat]

        self.classes_ = sorted(by_class.keys())
        v_size = max(1, len(vocab))
        for cls in self.classes_:
            total = sum(by_class[cls].values())
            denom = total + self.alpha * v_size
            self.unknown_log[cls] = math.log(self.alpha / denom)
            self.log_likelihood[cls] = {
                feat: math.log((weight + self.alpha) / denom)
                for feat, weight in by_class[cls].items()
            }
        return self

    def predict_proba(self, text: str) -> Dict[str, float]:
        grams = _char_ngrams(text)
        raw_log: Dict[str, float] = {}
        for cls in self.classes_:
            score = 0.0
            ll = self.log_likelihood[cls]
            unk = self.unknown_log[cls]
            for feat, cnt in grams.items():
                if feat in self.idf:
                    w = (1.0 + math.log(cnt)) * self.idf[feat]
                    score += w * ll.get(feat, unk)
            raw_log[cls] = score
        max_l = max(raw_log.values(), default=0.0)
        exps = {c: math.exp(max(-40.0, min(0.0, v - max_l))) for c, v in raw_log.items()}
        tot = sum(exps.values()) or 1.0
        return {c: round(v / tot, 4) for c, v in exps.items()}


@lru_cache(maxsize=1)
def _get_language_model():
    """Load pre-trained calibrated NumPy LanguageDetector weights, with graceful inline fallback."""
    from pathlib import Path

    weights_path = Path(__file__).resolve().parent.parent / "models" / "language_detector_weights.json"
    if weights_path.exists():
        try:
            from training.numpy_models import NumpyTfidfLinearClassifier

            return NumpyTfidfLinearClassifier.load(weights_path)
        except Exception:
            pass
    texts = [t for t, _ in _LANG_TRAINING_CORPUS]
    labels = [lbl for _, lbl in _LANG_TRAINING_CORPUS]
    return _CharNgramNaiveBayes(alpha=0.25).fit(texts, labels)


def detect_languages_detailed(text: str) -> Dict[str, Any]:
    """Identify primary language, mixed scripts, script shares, and ML probabilities."""
    if not text or not text.strip():
        return {
            "primary": "English",
            "languages": ["English"],
            "confidence": 0.5,
            "script_shares": {"English": 1.0},
            "ml_scores": {"English": 1.0},
            "is_mixed": False,
        }

    counts: Dict[str, int] = {
        "English": 0,
        "Kannada": 0,
        "Hindi": 0,
        "Tamil": 0,
        "Telugu": 0,
        "Malayalam": 0,
    }
    for ch in text:
        code = ord(ch)
        if 0x0C80 <= code <= 0x0CFF:
            counts["Kannada"] += 1
        elif 0x0900 <= code <= 0x097F:
            counts["Hindi"] += 1
        elif 0x0B80 <= code <= 0x0BFF:
            counts["Tamil"] += 1
        elif 0x0C00 <= code <= 0x0C7F:
            counts["Telugu"] += 1
        elif 0x0D00 <= code <= 0x0D7F:
            counts["Malayalam"] += 1
        elif ("a" <= ch <= "z") or ("A" <= ch <= "Z"):
            counts["English"] += 1

    total_alpha = sum(counts.values()) or 1
    script_shares = {k: round(v / total_alpha, 4) for k, v in counts.items() if v > 0}

    model = _get_language_model()
    ml_scores = model.predict_proba(text[:6000])

    # Combine script character thresholds with Romanized hint boost
    detected: List[str] = []
    if counts["English"] >= 10:
        detected.append("English")
    for indic_lang in ("Kannada", "Hindi", "Tamil", "Telugu", "Malayalam"):
        if counts[indic_lang] >= 5:
            detected.append(indic_lang)

    lowered = text.lower()
    if counts["English"] >= 10 and len(detected) == 1:
        for lang_name, markers in _ROMANIZED_MARKERS.items():
            hits = sum(1 for m in markers if m in lowered)
            if hits >= 2 and lang_name not in detected:
                detected.append(f"{lang_name} (Romanized)")

    if not detected:
        ml_best = max(ml_scores, key=ml_scores.get)
        detected = [ml_best]
        primary = ml_best
    else:
        base_langs = [d.replace(" (Romanized)", "") for d in detected]
        primary = max(
            base_langs,
            key=lambda lg: counts.get(lg, 0) + (ml_scores.get(lg, 0.0) * 15),
        )
        if len(base_langs) > 1:
            primary = f"Mixed ({' + '.join(base_langs)})"

    top_conf = round(max(script_shares.values(), default=ml_scores.get(primary, 0.85)), 2)
    return {
        "primary": primary,
        "languages": detected,
        "confidence": min(0.99, max(0.55, top_conf)),
        "script_shares": script_shares,
        "ml_scores": ml_scores,
        "is_mixed": len(detected) > 1,
    }


def detect_languages(text: str) -> Tuple[str, List[str]]:
    """Detect scripts and languages present across EN, KN, HI, TA, TE, and ML."""
    info = detect_languages_detailed(text)
    return info["primary"], info["languages"]
