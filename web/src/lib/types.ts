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

export interface ErrorFindingItem {
  "Finding ID": string;
  Document: string;
  Page: number | string;
  Field: string;
  Severity?: string;
  Extracted: string;
  Reference?: string;
  Classification: string;
  Confidence?: number;
  Resolution?: string;
  Explanation: string;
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
    statutory_costs?: {
      consideration_inr?: number;
      state?: string;
      stamp_duty_inr?: number;
      registration_fee_inr?: number;
      tds_194ia_inr?: number;
      tds_applicable?: boolean;
      estimated_total_govt_outflow_inr?: number;
      statutory_basis?: string;
      notes?: string[];
    };
    timeline_forensics?: {
      span_summary?: string;
      chain_svg?: string;
      timestamps?: Record<string, unknown>[];
      milestones?: {
        step: number;
        date: string;
        event_type: string;
        parties: string;
        document: string;
        page: number;
        gap_label: string;
        summary: string;
        sha256_prefix?: string;
      }[];
    };
    executive_summary?: {
      property_identity?: string;
      current_buyer?: string;
      current_seller?: string;
      owners_buyers?: string;
      sellers_previous?: string;
      property_extent?: string;
      full_location?: string;
      khata_pid?: string;
      consideration_amount?: string;
      encumbrance_status?: string;
    };
    property_identity_profile?: { Field: string; Value: string; Status?: string; Source?: string }[];
    sections?: DossierSection[];
    sections_10?: DossierSection[];
    suitability?: SuitabilityResult;
    temporal_analysis?: {
      anomalies: { anomaly_type: string; severity: string; summary: string; source_documents: string[] }[];
      anomaly_counts_by_type: Record<string, number>;
    };
    all_findings?: ErrorFindingItem[];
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
