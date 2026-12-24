import type {
  Conversation,
  CSVImportResult,
  DashboardOverview,
  HandoffItem,
  KnowledgeDoc,
  KnowledgeSearchResult,
  Lead,
  ScoringConfig,
} from "./types";

// Default to same-origin `/api/*` (proxied by Next.js to FastAPI on 127.0.0.1:8000).
// Set NEXT_PUBLIC_API_URL only if calling a separate cross-origin backend directly.
const API_BASE = (process.env.NEXT_PUBLIC_API_URL || "").replace(/\/$/, "");

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: {
      ...(options?.body instanceof FormData ? {} : { "Content-Type": "application/json" }),
      ...(options?.headers || {}),
    },
    cache: "no-store",
  });

  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const errBody = await res.json();
      if (errBody?.detail) {
        detail = typeof errBody.detail === "string" ? errBody.detail : JSON.stringify(errBody.detail);
      }
    } catch {
      // ignore JSON parse failure
    }
    throw new Error(detail);
  }

  if (res.status === 204) {
    return undefined as T;
  }
  return res.json() as Promise<T>;
}

export const api = {
  getOverview: () => request<DashboardOverview>("/api/dashboard/overview"),

  listLeads: (params?: {
    search?: string;
    status?: string;
    temperature?: string;
    curriculum?: string;
    service?: string;
  }) => {
    const qs = new URLSearchParams();
    if (params?.search) qs.set("search", params.search);
    if (params?.status && params.status !== "All") qs.set("status", params.status);
    if (params?.temperature && params.temperature !== "All") qs.set("temperature", params.temperature);
    if (params?.curriculum && params.curriculum !== "All") qs.set("curriculum", params.curriculum);
    if (params?.service && params.service !== "All") qs.set("service", params.service);
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    return request<Lead[]>(`/api/leads${suffix}`);
  },

  getLead: (leadId: number) => request<Lead>(`/api/leads/${leadId}`),

  createLead: (payload: Partial<Lead> & { full_name: string; phone_number: string }) =>
    request<Lead>("/api/leads", { method: "POST", body: JSON.stringify(payload) }),

  updateLead: (leadId: number, payload: Partial<Lead>) =>
    request<Lead>(`/api/leads/${leadId}`, { method: "PATCH", body: JSON.stringify(payload) }),

  deleteLead: (leadId: number) => request<void>(`/api/leads/${leadId}`, { method: "DELETE" }),

  getLeadConversations: (leadId: number) =>
    request<Conversation[]>(`/api/leads/${leadId}/conversations`),

  importLeadsCSV: (file: File) => {
    const form = new FormData();
    form.append("file", file);
    return request<CSVImportResult>("/api/leads/import-csv", {
      method: "POST",
      body: form,
    });
  },

  startConversation: (payload: {
    lead_id?: number;
    teacher_name?: string;
    phone_number?: string;
    preferred_language?: string;
    channel?: string;
  }) =>
    request<{ conversation: Conversation; lead: Lead }>("/api/chat/conversations", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  sendChatMessage: (conversationId: number, content: string) =>
    request<{
      conversation: Conversation;
      lead: Lead;
      handoff_triggered: boolean;
      llm_mode_used: string;
    }>("/api/chat/message", {
      method: "POST",
      body: JSON.stringify({ conversation_id: conversationId, content }),
    }),

  launchAhmedDemo: () =>
    request<{ conversation: Conversation; lead: Lead; suggested_steps: string[] }>(
      "/api/chat/demo-scenario/ahmed",
      { method: "POST" }
    ),

  listHandoffs: () => request<HandoffItem[]>("/api/handoffs"),

  takeoverHandoff: (leadId: number, repName: string) =>
    request<{ lead: Lead; conversation: Conversation }>(`/api/handoffs/${leadId}/takeover`, {
      method: "POST",
      body: JSON.stringify({ rep_name: repName }),
    }),

  sendHumanReply: (leadId: number, repName: string, content: string) =>
    request<{ lead: Lead; conversation: Conversation }>(`/api/handoffs/${leadId}/message`, {
      method: "POST",
      body: JSON.stringify({ rep_name: repName, content }),
    }),

  scheduleDemo: (leadId: number, repName?: string) =>
    request<{ lead: Lead; conversation: Conversation | null }>(`/api/handoffs/${leadId}/schedule-demo`, {
      method: "POST",
      body: JSON.stringify({ rep_name: repName || "Sales Rep" }),
    }),

  resumeAI: (leadId: number) =>
    request<{ lead: Lead; conversation: Conversation | null }>(`/api/handoffs/${leadId}/resume-ai`, {
      method: "POST",
    }),

  listKnowledge: () => request<KnowledgeDoc[]>("/api/knowledge"),

  createKnowledge: (payload: {
    title: string;
    category: string;
    source_url: string;
    content: string;
    keywords: string;
  }) =>
    request<KnowledgeDoc>("/api/knowledge", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  deleteKnowledge: (docId: number) =>
    request<void>(`/api/knowledge/${docId}`, { method: "DELETE" }),

  searchKnowledge: (query: string) =>
    request<KnowledgeSearchResult[]>(`/api/knowledge/search?q=${encodeURIComponent(query)}`),

  getScoringConfig: () => request<ScoringConfig>("/api/settings/scoring"),

  updateScoringConfig: (payload: Omit<ScoringConfig, "id" | "updated_at">) =>
    request<ScoringConfig>("/api/settings/scoring", {
      method: "PUT",
      body: JSON.stringify(payload),
    }),
};
