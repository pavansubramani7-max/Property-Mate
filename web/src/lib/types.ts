export type AnswerMode =
  | "Property-Mate Grounded Mode"
  | "Verified Research Mode"
  | "General Intelligence Mode"
  | "Combined Intelligence Mode";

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

export interface GraphNode {
  id: string;
  label: string;
  category: string;
  document?: string;
  page?: number;
}

export interface GraphEdge {
  source: string;
  target: string;
  relation: string;
  document?: string;
  page?: number;
}

export interface RiskItem {
  risk_id?: string;
  risk_category?: string;
  category?: string;
  severity: string;
  confidence: number;
  explanation: string;
  recommended_action?: string;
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
  ownership_graph?: { nodes: GraphNode[]; edges: GraphEdge[] };
  risk_heatmap?: RiskItem[];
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

export interface FeasibilityResult {
  buy_score: number;
  verdict: string;
  verdict_band: "IDEAL" | "CONDITIONAL" | "NOT_FEASIBLE" | string;
  ml_model_confidence: number;
  sub_scores: Record<string, number>;
  coordinates: {
    found: boolean;
    lat: number | null;
    lon: number | null;
    provenance: string;
    source_document: string;
    page_number: number;
    raw_match?: string;
  };
  nearest_water_features: {
    name: string;
    kind: string;
    lat: number;
    lon: number;
    buffer_alert_m: number;
    severity: string;
    distance_meters: number;
  }[];
  alerts: {
    category: string;
    severity: string;
    title: string;
    message: string;
    source_document: string;
    page_number: number;
    distance_meters?: number;
  }[];
  lake_alert_active: boolean;
  drain_alert_active: boolean;
  govt_alert_active: boolean;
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
    sections_7?: DossierSection[];
    sections_27: DossierSection[];
    feasibility?: FeasibilityResult;
    twelve_risk_items: RiskItem[];
    events: ChronologyEvent[];
    evidence_records: Record<string, unknown>[];
    missing_records: string[];
    external_searches: Record<string, unknown>[];
    completeness_metrics: Record<string, number | boolean>;
  };
  events?: ChronologyEvent[];
  graphs?: {
    nodes: GraphNode[];
    edges: GraphEdge[];
    risk_heatmap: RiskItem[];
  };
}
