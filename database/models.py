"""Pydantic domain models for the unified Property-Mate platform."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

from pydantic import BaseModel, Field


class StatusIndicator(str, Enum):
    """Visual verification status badges defined in the specification."""

    EXTRACTED_CHECKED = "checked"  # ✓ Extracted and checked
    POTENTIAL_ERROR = "error"  # ✕ Potential error
    REVIEW_REQUIRED = "review"  # ⚠ Review required
    EXPLANATION = "info"  # ⓘ Explanation


class UserRole(str, Enum):
    USER = "user"  # Legacy alias for customer
    ADMIN = "admin"  # Legacy alias for platform_admin
    CUSTOMER = "customer"
    LAWYER = "lawyer"
    CONSULTANT = "consultant"
    BUILDER = "builder"
    ENTERPRISE_ADMIN = "enterprise_admin"
    PLATFORM_ADMIN = "platform_admin"


class UserRecord(BaseModel):
    id: int
    username: str
    full_name: str
    email: str = ""
    role: UserRole
    organisation: str = "Personal"
    is_active: bool = True
    created_at: str


class AppSettingsRecord(BaseModel):
    key: str
    value: str
    description: str = ""
    updated_at: str


class DocumentCategoryInfo(BaseModel):
    name: str
    group: str
    description: str
    is_active: bool = True


class BoundingBox(BaseModel):
    """Pixel coordinates on the rendered page image."""

    x: int
    y: int
    width: int
    height: int
    page_number: int = 1


class WordToken(BaseModel):
    """Single word/token extracted via PDF text layer or OCR."""

    text: str
    page_number: int
    bbox: BoundingBox
    confidence: float = 100.0
    source: str = "pdf_text"  # "pdf_text" | "tesseract" | "paddleocr" | "arjunaocr"


class ExtractedEntity(BaseModel):
    """Extracted entity retaining exact original text and full provenance."""

    entity_id: str
    entity_type: str
    original_value: str
    normalized_value: Optional[str] = None
    corrected_value: Optional[str] = None
    correction_status: str = "original"  # "original" | "accepted" | "rejected" | "edited" | "escalated" | "manual_added"
    page_number: int = 1
    confidence: float = 100.0
    status: StatusIndicator = StatusIndicator.EXTRACTED_CHECKED
    bbox: Optional[BoundingBox] = None
    context_snippet: str = ""
    source_document: str = ""
    extraction_method: str = "ner_regex_prose"
    model_version: str = "ner-multilingual-v2.2"
    evidence_verified: bool = True


class SurveyNumberMatch(BaseModel):
    """Survey or subdivision number detected and tied to bounding boxes and provenance."""

    survey_id: str
    raw_text: str
    normalized_number: str
    subdivision: Optional[str] = None
    page_number: int
    confidence: float = 100.0
    status: StatusIndicator = StatusIndicator.EXTRACTED_CHECKED
    bboxes: List[BoundingBox] = Field(default_factory=list)
    context_snippet: str = ""
    extraction_method: str = "survey_context_bbox"
    model_version: str = "survey-bbox-v2.1"
    evidence_verified: bool = True


class SpellingFinding(BaseModel):
    """Discrepancy, spelling, missing-evidence, or consistency finding with calibrated class."""

    finding_id: str
    field_name: str
    extracted_text: str
    reference_text: Optional[str] = None
    suggested_correction: Optional[str] = None
    finding_type: str
    severity: StatusIndicator = StatusIndicator.REVIEW_REQUIRED
    page_number: int = 1
    explanation: str = ""
    bbox: Optional[BoundingBox] = None
    resolution: str = "pending"  # "pending" | "accepted" | "rejected" | "escalated"
    source_document: str = ""
    lawyer_status: str = "unreviewed"  # "unreviewed" | "accepted" | "confirmed" | "rejected" | "corrected" | "escalated"
    lawyer_comment: str = ""
    discrepancy_classification: str = "Requires human review"
    calibrated_confidence: float = 0.85
    extraction_method: str = "deterministic_fuzzy_calibrated"
    model_version: str = "discrepancy-calibrated-v2.0"
    evidence_verified: bool = True


class ClauseMatch(BaseModel):
    """Classified clause detected in a property document for review assistance."""

    clause_id: str
    clause_type: str
    page_number: int
    snippet: str
    explanation: str
    confidence: float = 0.85
    requires_review: bool = True
    bbox: Optional[BoundingBox] = None
    extraction_method: str = "clause_pattern_classifier"
    model_version: str = "clause-cls-v2.0"


class LegalSectionMatch(BaseModel):
    """Statutory section explanation strictly tied to detected Act context."""

    section_number: str
    act_name: Optional[str] = None
    surrounding_text: str
    plain_english_meaning: str
    reason_in_document: str
    kannada_explanation: Optional[str] = None
    hindi_explanation: Optional[str] = None
    tamil_explanation: Optional[str] = None
    telugu_explanation: Optional[str] = None
    malayalam_explanation: Optional[str] = None
    page_number: int = 1
    confidence_note: str = ""


class KhataAnalysis(BaseModel):
    """Khata type recognition and legal distinction summary."""

    khata_type_detected: Optional[str] = None
    khata_number: Optional[str] = None
    explanation: str = ""
    kannada_explanation: Optional[str] = None
    hindi_explanation: Optional[str] = None
    tamil_explanation: Optional[str] = None
    telugu_explanation: Optional[str] = None
    malayalam_explanation: Optional[str] = None
    critical_rule_note: str = (
        "A Khata entry by itself does not establish clear ownership or prove that "
        "all planning and land-use requirements have been satisfied."
    )


class DeedAnalysis(BaseModel):
    """Deed classification and structured summary."""

    deed_type: str
    purpose_explanation: str
    kannada_explanation: Optional[str] = None
    hindi_explanation: Optional[str] = None
    tamil_explanation: Optional[str] = None
    telugu_explanation: Optional[str] = None
    malayalam_explanation: Optional[str] = None
    important_clauses: List[str] = Field(default_factory=list)
    rights_and_obligations: List[str] = Field(default_factory=list)
    found_details_summary: Dict[str, str] = Field(default_factory=dict)


class VisualRegion(BaseModel):
    """Detected visual region (stamp, seal, signature, handwriting, table, block)."""

    region_type: str  # "stamp" | "seal" | "signature" | "handwriting_candidate" | "table" | "heading" | "paragraph"
    page_number: int = 1
    bbox: BoundingBox
    confidence: float = 0.75
    note: str = "Visual detection only — does not establish authenticity."


class PageVisionSummary(BaseModel):
    """Image quality, orientation, layout, tables, and visual region telemetry for one page."""

    quality_score: float = 85.0
    blur_variance: float = 0.0
    brightness: float = 128.0
    contrast: float = 40.0
    orientation_angle_deg: float = 0.0
    is_low_quality: bool = False
    duplicate_of_page: Optional[int] = None
    duplicate_similarity: float = 0.0
    perceptual_hash: str = ""
    reading_order_blocks: List[str] = Field(default_factory=list)
    extracted_tables: List[List[List[str]]] = Field(default_factory=list)
    regions: List[VisualRegion] = Field(default_factory=list)
    handwriting_density: float = 0.0


class DocumentIntegrityReport(BaseModel):
    """Integrity screening metadata, SHA-256 digest, digital signatures, and anomaly flags."""

    sha256_hex: str = ""
    file_size_bytes: int = 0
    pdf_metadata: Dict[str, str] = Field(default_factory=dict)
    signature_fields_present: bool = False
    signature_validation_status: str = "Not checked"
    duplicate_pages: List[Tuple[int, int, float]] = Field(default_factory=list)
    visual_anomaly_score: float = 0.0
    visual_anomalies: List[str] = Field(default_factory=list)
    disclaimer: str = (
        "Integrity screening reports checksums, metadata, signature-field inspection, "
        "and experimental visual anomaly signals only; it is NOT proof of tampering or forgery."
    )


class CitationValidationSummary(BaseModel):
    """Citation audit summary verifying every finding traces cleanly to source evidence."""

    total_findings: int = 0
    verified_citations: int = 0
    unsupported_findings: int = 0
    citation_correctness_rate: float = 1.0
    flagged_unsupported_ids: List[str] = Field(default_factory=list)


class PageResult(BaseModel):
    """Extracted text, script info, word boxes, and vision telemetry for one page."""

    page_number: int
    width: int
    height: int
    raw_text: str
    detected_languages: List[str] = Field(default_factory=list)
    mean_ocr_confidence: float = 100.0
    extraction_source: str = "pdf_text"
    ocr_engine_version: str = "PyMuPDF-2.2"
    words: List[WordToken] = Field(default_factory=list)
    image_path: Optional[str] = None
    vision: Optional[PageVisionSummary] = None


class MortgageAnalysis(BaseModel):
    """Flagship Section 58 Transfer of Property Act Mortgage Lifecycle & Risk Model."""

    is_mortgage_related: bool = False
    mortgage_types_detected: List[str] = Field(default_factory=list)  # Simple, Conditional Sale, Usufructuary, English, MODT, Anomalous
    instrument_types_detected: List[str] = Field(default_factory=list)  # Mortgage Deed, MODT, No-Dues, Reconveyance, SARFAESI, etc.
    mortgagor: str = ""
    mortgagee: str = ""
    borrower: str = ""
    guarantor: str = ""
    secured_property_ref: str = ""
    original_principal_secured: str = ""
    interest_terms: str = ""
    repayment_and_redemption: str = ""
    default_and_enforcement: str = ""
    lifecycle_stages_present: List[str] = Field(default_factory=list)
    closure_or_release_evidence: str = "Not established from uploaded files"
    status_note: str = (
        "Absence of a uploaded release deed does not confirm active debt; a No-Dues letter alone does not replace registered reconveyance."
    )
    confidence: float = 0.0
    model_version: str = "mortgage-sec58-v1.0"


class DomainEngineFinding(BaseModel):
    """Output of one of the 12 Specialised Legal Intelligence Engines."""

    engine_name: str
    applicable: bool = False
    summary: str = ""
    extracted_signals: List[str] = Field(default_factory=list)
    statutory_references: List[str] = Field(default_factory=list)
    validation_notes: List[str] = Field(default_factory=list)
    confidence: float = 0.0
    model_version: str = "legal-domain-engines-v1.0"


class RiskFactorItem(BaseModel):
    """Explainable evidence-linked item contributing to the Property Evidence Risk Index."""

    risk_id: str
    category: str  # Ownership evidence | Mortgage and encumbrance evidence | Property identity and boundaries | Document consistency | Missing evidence
    severity: str  # Critical | High | Moderate | Low
    score_contribution: float
    finding: str
    evidence_reference: str
    document_id: str = ""
    page: int = 1
    explanation: str = ""
    confidence: float = 0.85
    verification_status: str = "Requires professional review"
    recommended_action: str = ""


class PropertyEvidenceRiskIndex(BaseModel):
    """Deterministic, explainable Property Evidence Risk Index (NOT a legal title guarantee)."""

    overall_score: float = 0.0  # 0-100
    risk_band: str = "Low evidence risk"
    category_scores: Dict[str, float] = Field(default_factory=dict)
    category_weights: Dict[str, float] = Field(
        default_factory=lambda: {
            "Ownership evidence": 0.25,
            "Mortgage and encumbrance evidence": 0.25,
            "Property identity and boundaries": 0.20,
            "Document consistency": 0.15,
            "Missing evidence": 0.15,
        }
    )
    critical_override_applied: bool = False
    critical_override_reason: str = ""
    factors: List[RiskFactorItem] = Field(default_factory=list)
    model_version: str = "risk-index-v1.0"
    disclaimer: str = (
        "Property Evidence Risk Index evaluates documentary completeness and internal consistency only. "
        "It is NOT a legal opinion or guaranteed title score."
    )


class DocumentAnalysisResult(BaseModel):
    """Complete temporary in-memory analysis for a single uploaded document."""

    doc_id: str
    filename: str
    file_format: str
    selected_category: str
    detected_category: str
    category_match: bool
    category_confidence: float
    category_confirmed: bool = True
    primary_language: str = "English"
    detected_languages: List[str] = Field(default_factory=list)
    page_count: int = 1
    pages: List[PageResult] = Field(default_factory=list)
    entities: List[ExtractedEntity] = Field(default_factory=list)
    survey_numbers: List[SurveyNumberMatch] = Field(default_factory=list)
    findings: List[SpellingFinding] = Field(default_factory=list)
    clauses: List[ClauseMatch] = Field(default_factory=list)
    deed_analysis: Optional[DeedAnalysis] = None
    khata_analysis: Optional[KhataAnalysis] = None
    legal_sections: List[LegalSectionMatch] = Field(default_factory=list)
    missing_mandatory_fields: List[str] = Field(default_factory=list)
    review_items: List[str] = Field(default_factory=list)
    integrity: Optional[DocumentIntegrityReport] = None
    citation_audit: Optional[CitationValidationSummary] = None
    mortgage_analysis: Optional[MortgageAnalysis] = None
    domain_engines: List[DomainEngineFinding] = Field(default_factory=list)
    analyzed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class CrossDocumentFinding(BaseModel):
    """Consistency check result across multiple related documents."""

    identifier_type: str
    values_by_document: Dict[str, List[str]]
    status: StatusIndicator
    summary: str
    classification: str = "Requires human review"
    confidence: float = 0.88
    evidence_links: List[Dict[str, Any]] = Field(default_factory=list)
    conflicting_values_preserved: bool = True


class KnowledgeGraphNode(BaseModel):
    node_id: str
    node_type: str  # Property | Person | Document | SurveyNumber | KhataRecord | RegistrationRef
    label: str
    source_document: str
    page_number: int = 1


class KnowledgeGraphEdge(BaseModel):
    source_id: str
    target_id: str
    relation: str  # SELLER_OF | BUYER_OF | PREVIOUS_OWNER_IN | CONCERNS_SURVEY | REFERENCES_DOC | HAS_KHATA
    source_document: str
    page_number: int = 1
    evidence_snippet: str = ""


class ChronologyEvent(BaseModel):
    event_date: str
    sort_key: str
    date_role: str = "Execution / Document Date"  # Execution | Registration | Effective | Mutation | Record Issue | Event Described | Verification / Notary
    event_type: str
    parties: str
    document_name: str
    page_number: int = 1
    registration_ref: Optional[str] = None
    summary: str = ""
    evidence_excerpt: str = ""
    surveys_summary: str = ""
    source_language: str = "English"


class PropertyKnowledgeGraph(BaseModel):
    nodes: List[KnowledgeGraphNode] = Field(default_factory=list)
    edges: List[KnowledgeGraphEdge] = Field(default_factory=list)
    chronology: List[ChronologyEvent] = Field(default_factory=list)
    missing_recommended_docs: List[str] = Field(default_factory=list)
    buyer_questions: List[str] = Field(default_factory=list)


class SessionVerificationResult(BaseModel):
    """Container for one or more documents analysed in the active property workspace."""

    session_id: str
    owner_username: str
    workspace_id: str = "default"
    workspace_name: str = "Active Property Workspace"
    preferred_language: str = "English"
    documents_related: Optional[bool] = None
    relationship_warning: Optional[str] = None
    documents: List[DocumentAnalysisResult] = Field(default_factory=list)
    cross_document_findings: List[CrossDocumentFinding] = Field(default_factory=list)
    knowledge_graph: Optional[PropertyKnowledgeGraph] = None
    risk_index: Optional[PropertyEvidenceRiskIndex] = None


class PropertyWorkspaceRecord(BaseModel):
    id: str
    owner_username: str
    organisation: str
    property_name: str
    location_hint: str = ""
    client_name: str = ""
    project_name: str = ""
    status: str = "Active"
    created_at: str


class ClientProfileRecord(BaseModel):
    id: str
    owner_username: str
    client_name: str
    contact_info: str = ""
    notes: str = ""
    created_at: str


class LawyerReviewRecord(BaseModel):
    id: str
    workspace_id: str
    reviewer_username: str
    finding_id: str
    ai_finding_summary: str
    lawyer_decision: str  # Accepted | Confirmed | Corrected | Rejected | Escalated
    lawyer_comment: str
    original_prediction: str = ""
    corrected_value: str = ""
    extraction_source: str = ""
    training_consent: bool = False
    report_version: int = 1
    created_at: str


class AuditLogRecord(BaseModel):
    id: int
    timestamp: str
    username: str
    role: str
    action: str
    workspace_id: str = ""
    details: str = ""
    prev_hash: str = ""
    entry_hash: str = ""
