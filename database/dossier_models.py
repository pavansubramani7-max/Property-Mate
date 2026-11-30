"""Structured Pydantic v2 data entities for the 25-Section Property Intelligence Dossier."""

from __future__ import annotations

from typing import Dict, List, Optional

from pydantic import BaseModel, Field

RISK_SEVERITY_LEVELS = ("CRITICAL", "HIGH", "MODERATE", "LOW", "INFORMATIONAL")

TWELVE_RISK_CATEGORIES = (
    "Title-chain risk",
    "Ownership risk",
    "Succession risk",
    "Encumbrance risk",
    "Litigation risk",
    "Financial risk",
    "Land-classification risk",
    "Regulatory risk",
    "Boundary risk",
    "Documentation risk",
    "Transaction risk",
    "Evidence reliability risk",
)

INVESTIGATION_OUTCOMES = (
    "DOCUMENTARY REVIEW COMPLETE — NO MATERIAL ISSUES IDENTIFIED IN THE REVIEWED MATERIAL.",
    "DOCUMENTARY REVIEW COMPLETE — ISSUES REQUIRE VERIFICATION.",
    "DOCUMENTARY REVIEW INCOMPLETE — CRITICAL EVIDENCE MISSING.",
    "DOCUMENTARY REVIEW INCOMPLETE — INSUFFICIENT SOURCE MATERIAL.",
)


class PropertyIdentifierRecord(BaseModel):
    field_name: str
    value: str = "Not available in supplied records"
    provenance: str = "Missing"  # Verified | Extracted | User-entered | Missing
    source_ref: str = "None"
    discrepancy_noted: bool = False


class ForensicDocumentProfile(BaseModel):
    doc_id: str
    filename: str
    category: str
    detected_category: str
    language: str
    page_count: int
    provenance_classification: str = "Unknown document provenance"
    execution_date: str = "Not available in supplied records"
    registration_date: str = "Not available in supplied records"
    registration_number: str = "Not available in supplied records"
    sub_registrar_office: str = "Not available in supplied records"
    parties_summary: str = "Not available in supplied records"
    extraction_status: str = "Processed"
    mean_ocr_confidence: float = 0.0
    missing_pages_indicator: str = "No missing page gaps detected in sequence"
    illegibility_indicator: str = "Readable"
    completeness_note: str = "Reviewed"
    sha256_hex: str = ""


class EntityProfile(BaseModel):
    entity_id: str
    name: str
    role: str
    role_group: str
    source_documents: List[str] = Field(default_factory=list)
    pages: List[int] = Field(default_factory=list)
    transaction_context: str = ""
    confidence: float = 0.85


class ChainOfTitleEvent(BaseModel):
    event_id: str
    sort_key: str
    previous_party: str
    new_party: str
    transaction_type: str
    execution_date: str
    registration_date: str
    document_number: str
    property_extent: str
    consideration: str
    supporting_document: str
    page_number: int = 1
    verification_status: str = "Extracted"
    notes: str = ""


class EvidenceRecord(BaseModel):
    evidence_id: str
    finding_id: str
    source_doc_id: str
    source_document: str
    doc_index: int = 0
    page_number: int = 1
    exact_passage: str
    related_entity: str = "Property Parcel"
    related_event: str = ""
    evidence_type: str = "Document Extract"
    extraction_confidence: float = 0.85
    verification_status: str = "Requires professional review"


class RiskAssessmentItem(BaseModel):
    risk_id: str
    risk_category: str
    severity: str = "INFORMATIONAL"  # CRITICAL | HIGH | MODERATE | LOW | INFORMATIONAL
    confidence: float = 0.80         # Separated cleanly from severity
    evidence_ids: List[str] = Field(default_factory=list)
    evidence_summary: str = ""
    explanation: str = ""
    potential_impact: str = ""
    recommended_action: str = ""
    responsible_authority: str = "Qualified Property Advocate / SRO"
    resolution_status: str = "Pending review"


class ExternalSearchRecord(BaseModel):
    source_authority: str
    search_date: str = "Not executed"
    search_parameters: str = "None"
    property_identifiers_used: str = "None"
    search_period: str = "N/A"
    search_result: str = "No external portal query executed in offline/session mode."
    retrieval_status: str = "Uploaded-document evidence only"
    limitations: str = "Automated web scraping of restricted govt portals is intentionally disabled."
    source_reference: str = "Manual official verification recommended"


class DossierSectionContent(BaseModel):
    section_number: int
    code: str
    title: str
    applicable: bool = True
    summary: str = ""
    key_points: List[str] = Field(default_factory=list)
    table_rows: List[Dict[str, object]] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    evidence_ids: List[str] = Field(default_factory=list)
