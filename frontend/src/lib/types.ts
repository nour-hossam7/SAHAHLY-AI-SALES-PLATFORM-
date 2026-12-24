export type UILang = "en" | "ar";

export type NavSection =
  | "overview"
  | "leads"
  | "chat"
  | "handoffs"
  | "knowledge"
  | "settings";

export interface ScoreFactor {
  factor: string;
  points: number;
  max_points: number;
  reason: string;
}

export interface ScoreBreakdown {
  total_score: number;
  classification: "Hot" | "Warm" | "Cold" | string;
  factors: ScoreFactor[];
  explanation: string;
}

export interface HandoffSummaryData {
  teacher_profile: {
    name?: string;
    phone?: string;
    email?: string;
    preferred_language?: string;
    current_lms?: string;
    is_demo?: boolean;
  };
  curriculum_and_subject: string;
  student_count: number | null;
  main_challenges: string;
  interested_service: string;
  buying_intent: string;
  questions_and_objections: string[];
  lead_score: number;
  lead_classification: string;
  handoff_reason: string;
  recommended_next_action: string;
}

export interface Lead {
  id: number;
  full_name: string;
  phone_number: string;
  email: string | null;
  curriculum: string | null;
  subject: string | null;
  student_count: number | null;
  current_lms: string | null;
  main_challenges: string | null;
  preferred_language: "ar" | "en" | string;
  lead_status: string;
  lead_score: number;
  lead_temperature: "Hot" | "Warm" | "Cold" | string;
  recommended_service: string;
  buying_intent_level: string;
  urgency_level: string;
  demo_interest: boolean;
  pricing_requested: boolean;
  human_requested: boolean;
  objections: string[];
  score_breakdown: ScoreBreakdown | null;
  extracted_facts: Record<string, unknown>;
  handoff_required: boolean;
  handoff_reason: string | null;
  handoff_status: string;
  assigned_rep: string | null;
  ai_summary: HandoffSummaryData | null;
  consent_web_chat: boolean;
  consent_whatsapp: boolean;
  consent_voice: boolean;
  consent_email: boolean;
  source: string;
  is_demo: boolean;
  created_at: string;
  updated_at: string;
}

export interface RAGSource {
  title: string;
  category: string;
  source_url?: string;
  score: number;
}

export interface ChatMessage {
  id: number;
  conversation_id: number;
  sender_type: "teacher" | "ai" | "human_agent" | "system" | string;
  content: string;
  language: string;
  rag_sources: RAGSource[];
  extracted_updates: Record<string, unknown>;
  created_at: string;
}

export interface Conversation {
  id: number;
  lead_id: number;
  channel: string;
  language: string;
  ai_paused: boolean;
  taken_over_by: string | null;
  status: string;
  created_at: string;
  updated_at: string;
  messages: ChatMessage[];
}

export interface HandoffItem {
  lead: Lead;
  conversation: Conversation | null;
}

export interface KnowledgeDoc {
  id: number;
  slug: string;
  title: string;
  category: string;
  source_url: string;
  content: string;
  keywords: string;
  verified: boolean;
  chunk_count: number;
  updated_at: string;
}

export interface KnowledgeSearchResult {
  doc_id: number;
  title: string;
  category: string;
  source_url: string;
  chunk_text: string;
  score: number;
}

export interface ScoringConfig {
  id: number;
  hot_threshold: number;
  warm_threshold: number;
  weight_business_need: number;
  weight_student_count: number;
  weight_buying_intent: number;
  weight_urgency: number;
  weight_service_fit: number;
  weight_demo_interest: number;
  updated_at: string;
}

export interface DashboardOverview {
  total_leads: number;
  hot_leads: number;
  warm_leads: number;
  cold_leads: number;
  qualified_leads: number;
  pending_handoffs: number;
  pipeline_counts: Record<string, number>;
  recent_leads: Lead[];
  llm_status: {
    configured_provider: string;
    active_mode: string;
    ollama_url: string;
    ollama_model: string;
    ollama_reachable: boolean;
    external_configured: boolean;
    external_model: string | null;
    fallback_available: boolean;
  };
  channels: {
    id: string;
    name: string;
    status: string;
    operational: boolean;
    description: string;
  }[];
}

export interface CSVImportResult {
  imported_count: number;
  skipped_count: number;
  errors: string[];
  leads: Lead[];
  notice: string;
}
