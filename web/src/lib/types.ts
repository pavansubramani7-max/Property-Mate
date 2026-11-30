export type AnswerMode =
  | "Property-Mate Grounded Mode"
  | "Verified Research Mode"
  | "General Intelligence Mode"
  | "Combined Intelligence Mode";

export type PurchaseRecommendation =
  | "PROCEED"
  | "PROCEED WITH CAUTION"
  | "DO NOT PROCEED"
  | "INSUFFICIENT EVIDENCE";

export interface AuthUser {
  username: string;
  full_name: string;
  role: string;
  role_label: string;
  organisation: string;
  capabilities: string[];
}

export interface CitationItem {
  evidence_id: string;
  document_title: string;
  page_number: number;
  exact_passage: string;
  relevance_score?: number;
  confidence: number;
}

export interface ExternalLinkItem {
  title: string;
  url: string;
  note: string;
}

export interface SuitabilityDeduction {
  pillar: string;
  points_deducted: number;
  severity: string;
  reason: string;
  source: string;
}

export interface SuitabilityOverride {
  code: string;
  reason: string;
  source: string;
}

export interface SuitabilityResult {
  suitability_score: number;
  raw_weighted_score: number;
  recommendation: PurchaseRecommendation | string;
  weights: Record<string, number>;
  pillar_scores: Record<string, number>;
  deduction_ledger: SuitabilityDeduction[];
  critical_overrides: SuitabilityOverride[];
  positive_findings: string[];
  negative_findings: string[];
  evidence_coverage_pct: number;
  verified_finding_count: number;
  unverified_finding_count: number;
  critical_alerts_count: number;
  missing_document_count: number;
  score_calculation_explanation: string;
  conditions_before_token: string[];
  conditions_before_registration: string[];
}

export interface GeoFinding {
  feature_name: string;
  feature_kind: string;
  lat?: number;
  lon?: number;
  distance_meters: number | null;
  screening_band_m?: number;
  within_screening_band?: boolean;
  source_dataset: string;
  dataset_update_date: string;
  verification_status: string;
  risk_relevance: string;
  applicable_regulation_if_verified: string;
  required_next_action: string;
}

export interface GovernmentPortalRecord {
  portal_id: string;
  portal_name: string;
  jurisdiction: string;
  records_covered: string;
  official_source_url: string;
  access_mode: string;
  api_available: boolean;
  verification_status: string;
  dataset_date: string;
  accessed_at_utc: string;
  provenance: string;
  honest_disclosure: string;
}

export interface GeospatialResult {
  provider: string;
  dataset_name: string;
  dataset_update_date: string;
  gis_available: boolean;
  evaluated_at_utc: string;
  screening_bands_meters: Record<string, number>;
  screening_disclaimer: string;
  coordinates: {
    found: boolean;
    lat: number | null;
    lon: number | null;
    validation_status: string;
    warning?: string;
    source_document: string;
    page_number: number;
    raw_match?: string;
    boundary_disclaimer?: string;
  };
  geospatial_findings: GeoFinding[];
  document_environmental_signals: {
    signal_category: string;
    title: string;
    matched_term: string;
    snippet: string;
    source_document: string;
    page_number: number;
    verification_status: string;
    required_next_action: string;
  }[];
  government_integrations: GovernmentPortalRecord[];
  coordinate_vs_survey_note: string;
}

export interface RiskItem {
  risk_id?: string;
  risk_category?: string;
  category?: string;
  severity: string;
  confidence: number;
  explanation: string;
  recommended_action?: string;
  evidence_summary?: string;
}

export interface ChronologyEvent {
  event_id: string;
  event_date: string;
  event_category: string;
  event_date_type?: string;
  description?: string;
  source_document: string;
  source_page: number;
  verification_status: string;
}

export interface VisualPayload {
  suitability_breakdown?: {
    score: number;
    recommendation: string;
    pillar_scores: Record<string, number>;
    weights: Record<string, number>;
    deductions: SuitabilityDeduction[];
    critical_overrides: SuitabilityOverride[];
  };
  geospatial_map?: {
    coordinates: GeospatialResult["coordinates"];
    findings: GeoFinding[];
    dataset_name: string;
    dataset_update_date: string;
  };
  chronology_timeline?: ChronologyEvent[];
  financial_breakdown?: {
    type: string;
    title: string;
    series: { label: string; value: number }[];
  };
  dossier_summary?: {
    investigation_id: string;
    outcome: string;
    property_classification: string;
    sections_count: number;
    completeness: Record<string, number | boolean>;
  };
}

export interface LegitQueryResult {
  answer_mode: AnswerMode;
  intent: string;
  language: string;
  translation_quality?: {
    target_code: string;
    purity_ratio: number;
    confidence_score: number;
    passed_99_threshold: boolean;
  };
  markdown_answer: string;
  extracted_facts: string[];
  inferences: string[];
  citations: CitationItem[];
  external_links: ExternalLinkItem[];
  contradiction_warnings: string[];
  missing_warnings: string[];
  uncertainty_note: string;
  calibrated_confidence: number;
  evidence_coverage: number;
  visual_payload: VisualPayload;
  follow_up_questions: string[];
  provider_used: string;
  processing_location: string;
  external_ai_consent: boolean;
}

export interface Conversation {
  id: string;
  owner_username: string;
  workspace_id: string;
  title: string;
  answer_mode: AnswerMode;
  language: string;
  external_ai_consent: number;
  pinned_investigation_id: string;
  retention_days: number;
  created_at: string;
  updated_at: string;
}

export interface ConversationMessage {
  id: string;
  conversation_id: string;
  role: "user" | "assistant";
  content: string;
  answer_mode: string;
  intent: string;
  citations: CitationItem[];
  confidence: number;
  evidence_coverage: number;
  facts: string[];
  inferences: string[];
  warnings: string[];
  follow_ups: string[];
  visual_payload: VisualPayload;
  provider_used: string;
  created_at: string;
}

export interface DossierSection {
  section_number: number;
  code: string;
  title: string;
  applicable: boolean;
  summary: string;
  key_points: string[];
  table_rows: Record<string, unknown>[];
  warnings: string[];
}

export interface InvestigationRecord {
  id: string;
  investigation_id: string;
  title: string;
  property_classification: string;
  outcome: string;
  risk_score: number;
  created_at: string;
  summary: Record<string, unknown>;
  dossier?: {
    investigation_id: string;
    dossier_outcome: string;
    property_classification: string;
    state_regime: string;
    sections?: DossierSection[];
    sections_10?: DossierSection[];
    suitability?: SuitabilityResult;
    geospatial?: GeospatialResult;
    temporal_analysis?: {
      anomalies: { anomaly_type: string; severity: string; summary: string; source_documents: string[] }[];
      anomaly_counts_by_type: Record<string, number>;
    };
    forensic_docs?: Record<string, unknown>[];
    advocate_checklist?: string[];
    twelve_risk_items: RiskItem[];
    events: ChronologyEvent[];
    evidence_records: Record<string, unknown>[];
    missing_records: string[];
    external_searches: Record<string, unknown>[];
    completeness_metrics: Record<string, number | boolean>;
  };
  events?: ChronologyEvent[];
}

export interface ModelRegistryItem {
  model_id: string;
  model_name: string;
  component: string;
  architecture: string;
  checkpoint: string;
  model_version: string;
  validation_accuracy: number | null;
  macro_f1: number | null;
  runtime_status: string;
  dependencies_satisfied: boolean;
  supported_languages: string[];
  notes: string;
}

export interface InvestigationJob {
  id: string;
  status: "PENDING" | "RUNNING" | "COMPLETED" | "FAILED";
  progress_pct: number;
  stage_label: string;
  investigation_id: string;
  error_message: string;
  created_at: string;
  updated_at: string;
}
