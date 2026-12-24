"""Database models for Sahahly AI Sales Platform MVP."""

from __future__ import annotations

import enum
from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class LeadStatus(str, enum.Enum):
    NEW = "New"
    CONTACTED = "Contacted"
    ENGAGED = "Engaged"
    QUALIFIED = "Qualified"
    HUMAN_HANDOFF = "Human Handoff"
    DEMO_SCHEDULED = "Demo Scheduled"


class LeadTemperature(str, enum.Enum):
    HOT = "Hot"
    WARM = "Warm"
    COLD = "Cold"


class ChannelType(str, enum.Enum):
    WEB_CHAT = "WEB_CHAT"
    VOICE = "VOICE"


class RecommendedService(str, enum.Enum):
    TEACHER_TOOLS = "Teacher Tools"
    MANAGED_SERVICE = "Managed Service"
    BOTH = "Both"
    UNDECIDED = "Undecided"


class Lead(Base):
    __tablename__ = "leads"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    full_name: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    phone_number: Mapped[str] = mapped_column(String(50), nullable=False)
    email: Mapped[str | None] = mapped_column(String(160), nullable=True)

    curriculum: Mapped[str | None] = mapped_column(String(80), nullable=True, index=True)
    subject: Mapped[str | None] = mapped_column(String(100), nullable=True)
    student_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    current_lms: Mapped[str | None] = mapped_column(String(120), nullable=True)
    main_challenges: Mapped[str | None] = mapped_column(Text, nullable=True)
    preferred_language: Mapped[str] = mapped_column(String(16), default="ar")  # "ar" | "en"

    lead_status: Mapped[str] = mapped_column(String(40), default=LeadStatus.NEW.value, index=True)
    lead_score: Mapped[int] = mapped_column(Integer, default=0, index=True)
    lead_temperature: Mapped[str] = mapped_column(String(20), default=LeadTemperature.COLD.value, index=True)
    recommended_service: Mapped[str] = mapped_column(String(40), default=RecommendedService.UNDECIDED.value)

    # Qualification signals captured during conversation
    buying_intent_level: Mapped[str] = mapped_column(String(20), default="none")  # none | low | medium | high
    urgency_level: Mapped[str] = mapped_column(String(20), default="none")  # none | low | medium | high
    demo_interest: Mapped[bool] = mapped_column(Boolean, default=False)
    pricing_requested: Mapped[bool] = mapped_column(Boolean, default=False)
    human_requested: Mapped[bool] = mapped_column(Boolean, default=False)
    objections_json: Mapped[str] = mapped_column(Text, default="[]")
    score_breakdown_json: Mapped[str] = mapped_column(Text, default="{}")
    extracted_facts_json: Mapped[str] = mapped_column(Text, default="{}")

    # Handoff & AI Summary
    handoff_required: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    handoff_reason: Mapped[str | None] = mapped_column(String(255), nullable=True)
    handoff_status: Mapped[str] = mapped_column(
        String(40), default="none"
    )  # none | pending | taken_over | resolved
    assigned_rep: Mapped[str | None] = mapped_column(String(120), nullable=True)
    ai_summary_json: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Channel-specific consent guardrails (blocks unconsented outbound engagement)
    consent_web_chat: Mapped[bool] = mapped_column(Boolean, default=True)
    consent_whatsapp: Mapped[bool] = mapped_column(Boolean, default=False)
    consent_voice: Mapped[bool] = mapped_column(Boolean, default=False)
    consent_email: Mapped[bool] = mapped_column(Boolean, default=False)
    source: Mapped[str] = mapped_column(String(60), default="Manual")  # Manual | CSV Import | Web Chat | Demo
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    conversations: Mapped[list[Conversation]] = relationship(
        "Conversation", back_populates="lead", cascade="all, delete-orphan"
    )


class Conversation(Base):
    __tablename__ = "conversations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    lead_id: Mapped[int] = mapped_column(ForeignKey("leads.id", ondelete="CASCADE"), index=True)
    channel: Mapped[str] = mapped_column(String(24), default=ChannelType.WEB_CHAT.value)
    language: Mapped[str] = mapped_column(String(16), default="ar")
    ai_paused: Mapped[bool] = mapped_column(Boolean, default=False)
    taken_over_by: Mapped[str | None] = mapped_column(String(120), nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="active")  # active | handoff_pending | human_active | closed
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    lead: Mapped[Lead] = relationship("Lead", back_populates="conversations")
    messages: Mapped[list[Message]] = relationship(
        "Message", back_populates="conversation", cascade="all, delete-orphan", order_by="Message.id"
    )


class Message(Base):
    __tablename__ = "messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    conversation_id: Mapped[int] = mapped_column(ForeignKey("conversations.id", ondelete="CASCADE"), index=True)
    sender_type: Mapped[str] = mapped_column(String(24), nullable=False)  # teacher | ai | human_agent | system
    content: Mapped[str] = mapped_column(Text, nullable=False)
    language: Mapped[str] = mapped_column(String(16), default="ar")
    rag_sources_json: Mapped[str] = mapped_column(Text, default="[]")
    extracted_updates_json: Mapped[str] = mapped_column(Text, default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    conversation: Mapped[Conversation] = relationship("Conversation", back_populates="messages")


class KnowledgeDocument(Base):
    __tablename__ = "knowledge_documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    slug: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    category: Mapped[str] = mapped_column(String(80), nullable=False)
    source_url: Mapped[str] = mapped_column(String(255), default="https://sahahly.com/")
    content: Mapped[str] = mapped_column(Text, nullable=False)
    keywords: Mapped[str] = mapped_column(Text, default="")
    verified: Mapped[bool] = mapped_column(Boolean, default=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)


class ScoringConfig(Base):
    __tablename__ = "scoring_configs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    hot_threshold: Mapped[int] = mapped_column(Integer, default=70)
    warm_threshold: Mapped[int] = mapped_column(Integer, default=40)
    weight_business_need: Mapped[int] = mapped_column(Integer, default=20)
    weight_student_count: Mapped[int] = mapped_column(Integer, default=25)
    weight_buying_intent: Mapped[int] = mapped_column(Integer, default=20)
    weight_urgency: Mapped[int] = mapped_column(Integer, default=10)
    weight_service_fit: Mapped[int] = mapped_column(Integer, default=15)
    weight_demo_interest: Mapped[int] = mapped_column(Integer, default=10)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)
