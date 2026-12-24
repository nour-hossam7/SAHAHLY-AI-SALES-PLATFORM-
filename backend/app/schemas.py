"""Pydantic request and response schemas for Sahahly AI Sales Platform."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field


class ScoreFactor(BaseModel):
    factor: str
    points: int
    max_points: int
    reason: str


class ScoreBreakdown(BaseModel):
    total_score: int
    classification: str  # Hot | Warm | Cold
    factors: list[ScoreFactor] = Field(default_factory=list)
    explanation: str = ""


class HandoffSummaryData(BaseModel):
    teacher_profile: dict[str, Any] = Field(default_factory=dict)
    curriculum_and_subject: str = ""
    student_count: int | None = None
    main_challenges: str = ""
    interested_service: str = ""
    buying_intent: str = ""
    questions_and_objections: list[str] = Field(default_factory=list)
    lead_score: int = 0
    lead_classification: str = "Cold"
    handoff_reason: str = ""
    recommended_next_action: str = ""


class LeadCreate(BaseModel):
    full_name: str = Field(..., min_length=1, max_length=160)
    phone_number: str = Field(..., min_length=3, max_length=50)
    email: str | None = None
    curriculum: str | None = None
    subject: str | None = None
    student_count: int | None = Field(default=None, ge=0, le=50000)
    current_lms: str | None = None
    main_challenges: str | None = None
    preferred_language: str = "ar"
    lead_status: str = "New"
    recommended_service: str = "Undecided"
    consent_web_chat: bool = True
    consent_whatsapp: bool = False
    consent_voice: bool = False
    consent_email: bool = False
    is_demo: bool = False


class LeadUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=1, max_length=160)
    phone_number: str | None = Field(default=None, min_length=3, max_length=50)
    email: str | None = None
    curriculum: str | None = None
    subject: str | None = None
    student_count: int | None = Field(default=None, ge=0, le=50000)
    current_lms: str | None = None
    main_challenges: str | None = None
    preferred_language: str | None = None
    lead_status: str | None = None
    recommended_service: str | None = None
    consent_web_chat: bool | None = None
    consent_whatsapp: bool | None = None
    consent_voice: bool | None = None
    consent_email: bool | None = None
    assigned_rep: str | None = None


class LeadResponse(BaseModel):
    id: int
    full_name: str
    phone_number: str
    email: str | None
    curriculum: str | None
    subject: str | None
    student_count: int | None
    current_lms: str | None
    main_challenges: str | None
    preferred_language: str
    lead_status: str
    lead_score: int
    lead_temperature: str
    recommended_service: str
    buying_intent_level: str
    urgency_level: str
    demo_interest: bool
    pricing_requested: bool
    human_requested: bool
    objections: list[str] = Field(default_factory=list)
    score_breakdown: ScoreBreakdown | None = None
    extracted_facts: dict[str, Any] = Field(default_factory=dict)
    handoff_required: bool
    handoff_reason: str | None
    handoff_status: str
    assigned_rep: str | None
    ai_summary: HandoffSummaryData | None = None
    consent_web_chat: bool
    consent_whatsapp: bool
    consent_voice: bool
    consent_email: bool
    source: str
    is_demo: bool
    created_at: datetime
    updated_at: datetime


class CSVImportResult(BaseModel):
    imported_count: int
    skipped_count: int
    errors: list[str] = Field(default_factory=list)
    leads: list[LeadResponse] = Field(default_factory=list)
    notice: str


class MessageResponse(BaseModel):
    id: int
    conversation_id: int
    sender_type: str
    content: str
    language: str
    rag_sources: list[dict[str, Any]] = Field(default_factory=list)
    extracted_updates: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime


class ConversationResponse(BaseModel):
    id: int
    lead_id: int
    channel: str
    language: str
    ai_paused: bool
    taken_over_by: str | None
    status: str
    created_at: datetime
    updated_at: datetime
    messages: list[MessageResponse] = Field(default_factory=list)


class StartConversationRequest(BaseModel):
    lead_id: int | None = None
    teacher_name: str | None = None
    phone_number: str | None = None
    preferred_language: str = "ar"
    channel: str = "WEB_CHAT"


class SendChatMessageRequest(BaseModel):
    conversation_id: int
    content: str = Field(..., min_length=1, max_length=4000)


class SendChatMessageResponse(BaseModel):
    conversation: ConversationResponse
    lead: LeadResponse
    teacher_message: MessageResponse
    assistant_message: MessageResponse | None = None
    handoff_triggered: bool = False
    llm_mode_used: str = "fallback"


class TakeoverRequest(BaseModel):
    rep_name: str = Field(..., min_length=1, max_length=120)


class AgentMessageRequest(BaseModel):
    rep_name: str = Field(..., min_length=1, max_length=120)
    content: str = Field(..., min_length=1, max_length=4000)


class KnowledgeDocCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    category: str = Field(..., min_length=2, max_length=80)
    source_url: str = "https://sahahly.com/"
    content: str = Field(..., min_length=10)
    keywords: str = ""
    verified: bool = True


class KnowledgeDocResponse(BaseModel):
    id: int
    slug: str
    title: str
    category: str
    source_url: str
    content: str
    keywords: str
    verified: bool
    chunk_count: int
    updated_at: datetime


class KnowledgeSearchResult(BaseModel):
    doc_id: int
    title: str
    category: str
    source_url: str
    chunk_text: str
    score: float


class ScoringConfigUpdate(BaseModel):
    hot_threshold: int = Field(default=70, ge=40, le=95)
    warm_threshold: int = Field(default=40, ge=10, le=80)
    weight_business_need: int = Field(default=20, ge=0, le=50)
    weight_student_count: int = Field(default=25, ge=0, le=50)
    weight_buying_intent: int = Field(default=20, ge=0, le=50)
    weight_urgency: int = Field(default=10, ge=0, le=50)
    weight_service_fit: int = Field(default=15, ge=0, le=50)
    weight_demo_interest: int = Field(default=10, ge=0, le=50)


class ScoringConfigResponse(ScoringConfigUpdate):
    id: int
    updated_at: datetime


class DashboardOverviewResponse(BaseModel):
    total_leads: int
    hot_leads: int
    warm_leads: int
    cold_leads: int
    qualified_leads: int
    pending_handoffs: int
    pipeline_counts: dict[str, int]
    recent_leads: list[LeadResponse]
    llm_status: dict[str, Any]
    channels: list[dict[str, Any]]
