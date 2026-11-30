"""Central Model Registry tracking versions, methods, privacy constraints, and status."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Dict, List


@dataclass(frozen=True)
class ModelRegistryEntry:
    model_id: str
    component: str
    version: str
    method: str
    deployment_profile: str
    training_data_policy: str
    notes: str


MODEL_REGISTRY: List[ModelRegistryEntry] = [
    ModelRegistryEntry(
        model_id="vision_pipeline",
        component="Document Vision (Quality, Orientation, Stamp/Seal/Signature, Tables, dHash)",
        version="cv2-vision-v2.1",
        method="OpenCV Laplacian sharpness + HSV ink mask + morphological grid + 64-bit dHash",
        deployment_profile="Local CPU",
        training_data_policy="Zero training on user uploads; heuristic + deterministic geometry",
        notes="Stamp/seal/signature localization only; never claims visual authenticity.",
    ),
    ModelRegistryEntry(
        model_id="ocr_adapter",
        component="Text & Scanned OCR Extraction",
        version="PyMuPDF-2.2 / Tesseract-Adapter",
        method="Digital PDF text/word-box extraction + optional local Tesseract OCR fallback",
        deployment_profile="Local CPU",
        training_data_policy="Session-only temporary images; automatically purged on logout/expiry",
        notes="Supports EN, KN, HI, TA, TE, ML when local traineddata packs are installed.",
    ),
    ModelRegistryEntry(
        model_id="language_detector",
        component="6-Language & Romanized Identification",
        version="lang-id-numpy-softmax-v3.0",
        method="Unicode block density + trained NumPy L2 Softmax (char 2-4 grams, temp calibrated) + Romanized lexicon",
        deployment_profile="Local CPU (Zero-DLL NumPy + JSON weights)",
        training_data_policy="Trained strictly on internal curated synthetic multilingual corpus (zero eval overlap)",
        notes="Weights: models/language_detector_weights.json; detects pure and mixed-script Indian property records.",
    ),
    ModelRegistryEntry(
        model_id="document_classifier",
        component="Multilingual Document Category Classifier (28 types)",
        version="doc-cls-numpy-softmax-v3.0",
        method="Trained NumPy L2 Softmax (Word 1-2 + Char 3-5 TF-IDF, temperature calibrated) + weighted 6-language priors",
        deployment_profile="Local CPU (Zero-DLL NumPy + JSON weights)",
        training_data_policy="Trained on 594 curated synthetic multilingual property templates only (zero eval overlap)",
        notes="Weights: models/deed_classifier_weights.json; 5-fold CV & calibrated probability candidates.",
    ),
    ModelRegistryEntry(
        model_id="ner_extractor",
        component="Multilingual Property Entity & Schedule Extractor",
        version="ner-multilingual-v2.3",
        method="Labelled patterns with script-boundary guards, multi-line prose recitals, multi-column schedule parser",
        deployment_profile="Local CPU",
        training_data_policy="Preserves exact original text and never fabricates missing fields",
        notes="Includes Devanagari & SRO token boundary fixes; captures parties, relations, dates, extents, Khata/PID.",
    ),
    ModelRegistryEntry(
        model_id="survey_extractor",
        component="Survey & Subdivision Extractor with Green BBoxes",
        version="survey-bbox-v2.1",
        method="Multilingual context regex + word-box coordinate matcher + year/notary filter",
        deployment_profile="Local CPU",
        training_data_policy="Deterministic token & coordinate linking",
        notes="Excludes Notary/Book YYYY refs cleanly.",
    ),
    ModelRegistryEntry(
        model_id="discrepancy_engine",
        component="Property Discrepancy Classifier (6 standardized classes)",
        version="discrepancy-numpy-calibrated-v3.0",
        method="Boundary-aware normalization + RapidFuzz + calibrated NumPy 12-feature Softmax Classifier",
        deployment_profile="Local CPU (Zero-DLL NumPy + JSON weights)",
        training_data_policy="Trained on synthetic discrepancy comparison vectors; never asserts fraud, illegal ownership, or defective title",
        notes="Weights: models/discrepancy_classifier_weights.json; excludes neighbouring boundary plot surveys from property conflicts.",
    ),
    ModelRegistryEntry(
        model_id="evidence_validator",
        component="Citation & Evidence Grounding Validator",
        version="citation-validator-v1.0",
        method="Cross-checks every finding against doc filename, page bounds, and extracted snippet",
        deployment_profile="Local CPU",
        training_data_policy="Blocks unsupported findings from appearing as verified facts",
        notes="Runs prior to final session storage and PDF report generation.",
    ),
    ModelRegistryEntry(
        model_id="rag_retriever",
        component="Hybrid BM25 + TF-IDF Vector + KG Reranker Assistant",
        version="hybrid-bm25-vec-rag-v2.0",
        method="Evidence-aware page chunking + BM25 + cosine vector + Knowledge Graph entity rerank",
        deployment_profile="Local-first with configurable consent policy",
        training_data_policy="Zero external LLM calls unless user enables cloud consent",
        notes="Explains cited evidence; never invents facts or renders legal title opinions.",
    ),
    ModelRegistryEntry(
        model_id="integrity_screener",
        component="Cryptographic Digest, PDF Signature & Visual Anomaly Screening",
        version="integrity-sha256-pdf-v1.0",
        method="SHA-256 digest, PDF metadata/xref inspection, /ByteRange signature check, tile noise check",
        deployment_profile="Local CPU",
        training_data_policy="No document bytes written to persistent SQLite or logs",
        notes="Distinguishes screening signals from legal proof of tampering.",
    ),
    ModelRegistryEntry(
        model_id="mortgage_sec58",
        component="Section 58 TPA Mortgage Classification & 9-Stage Lifecycle Engine",
        version="mortgage-sec58-v1.0",
        method="Clause-level Transfer of Property Act Sec. 58(b)-(g) classifier + lifecycle rule engine",
        deployment_profile="Local CPU",
        training_data_policy="Deterministic legal rules; distinguishes principal from active balance",
        notes="Never infers active debt solely from missing release deed.",
    ),
    ModelRegistryEntry(
        model_id="domain_engines_12",
        component="12 Specialised Property Legal Domain Engines",
        version="legal-domain-engines-v1.0",
        method="Rule schemas across Ownership, Mortgage, EC, Sale, Gift, Partition, Lease, Easement, Litigation, Revenue, JDA, GPA",
        deployment_profile="Local CPU",
        training_data_policy="Feeds centrally into Property Knowledge Graph & Risk Index",
        notes="Non-advisory evidence extraction & statutory cross-referencing.",
    ),
    ModelRegistryEntry(
        model_id="risk_index_engine",
        component="Property Evidence Risk Index Engine",
        version="risk-index-v1.0",
        method="Weighted deterministic scoring (25/25/20/15/15) + critical finding override + dedup",
        deployment_profile="Local CPU",
        training_data_policy="Explainable arithmetic over verified findings; never LLM-invented",
        notes="Measures documentary evidence completeness & consistency; NEVER a title score.",
    ),
    ModelRegistryEntry(
        model_id="legit_ai_orchestrator",
        component="LEGIT AI 10-Stage Hybrid Intelligence & 4-Mode Reasoning Engine",
        version="legit-ai-v4.0",
        method="Intent classification + RBAC/Tenant Gate + BM25/TF-IDF/KG + Citation Validator + Configurable Provider",
        deployment_profile="Hybrid Local-First (opt-in Cloud Gemini/OpenAI/Anthropic or local Ollama)",
        training_data_policy="Zero external document transmission unless explicit session consent is granted",
        notes="Supports Grounded, Verified Research, General Intelligence, and Combined modes with calibrated confidence.",
    ),
]


def list_model_registry() -> List[Dict[str, str]]:
    """Return serializable registry metadata for UI, API, and audit views."""
    return [asdict(entry) for entry in MODEL_REGISTRY]


def get_model_version(model_id: str) -> str:
    for entry in MODEL_REGISTRY:
        if entry.model_id == model_id:
            return entry.version
    return "unknown"


def get_training_manifest() -> Dict[str, object]:
    """Load persisted training & calibration manifest from models/training_manifest.json if present."""
    import json
    from pathlib import Path

    manifest_path = Path(__file__).resolve().parent.parent / "models" / "training_manifest.json"
    if not manifest_path.exists():
        return {}
    try:
        return json.loads(manifest_path.read_text(encoding="utf-8"))
    except Exception:
        return {}
