"""AI Sales Chat API routes (channel-independent conversation engine)."""

from __future__ import annotations

import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import ChannelType, Conversation, Lead, LeadStatus
from app.schemas import (
    ConversationResponse,
    LeadCreate,
    LeadResponse,
    SendChatMessageRequest,
    SendChatMessageResponse,
    StartConversationRequest,
)
from app.services.conversation_engine import process_teacher_message, start_or_get_conversation
from app.services.handoff_service import generate_sales_summary
from app.services.lead_service import (
    create_lead,
    serialize_conversation,
    serialize_lead,
    serialize_message,
)
from app.services.scoring_engine import apply_score_to_lead

router = APIRouter(prefix="/api/chat", tags=["AI Sales Chat"])


@router.post("/conversations", response_model=dict)
def post_start_conversation(payload: StartConversationRequest, db: Session = Depends(get_db)):
    channel = payload.channel.upper()
    if channel == ChannelType.VOICE.value:
        raise HTTPException(
            status_code=400,
            detail="VOICE channel is modeled for future expansion; WEB_CHAT is the active MVP channel.",
        )

    lead: Lead | None = None
    if payload.lead_id:
        lead = db.get(Lead, payload.lead_id)
        if not lead:
            raise HTTPException(status_code=404, detail="Lead not found.")
    else:
        lead_payload = LeadCreate(
            full_name=(payload.teacher_name or "Website Teacher").strip(),
            phone_number=(payload.phone_number or "+20 100 000 0000").strip(),
            preferred_language=payload.preferred_language if payload.preferred_language in ("ar", "en") else "ar",
            consent_web_chat=True,
            is_demo=False,
        )
        lead = create_lead(db, lead_payload, source="Web Chat")

    conv = start_or_get_conversation(db, lead, channel=ChannelType.WEB_CHAT.value)
    return {
        "conversation": serialize_conversation(conv).model_dump(),
        "lead": serialize_lead(lead).model_dump(),
    }


@router.get("/conversations/{conversation_id}", response_model=dict)
def get_conversation(conversation_id: int, db: Session = Depends(get_db)):
    conv = db.get(Conversation, conversation_id)
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return {
        "conversation": serialize_conversation(conv).model_dump(),
        "lead": serialize_lead(conv.lead).model_dump(),
    }


@router.post("/message", response_model=SendChatMessageResponse)
def post_chat_message(payload: SendChatMessageRequest, db: Session = Depends(get_db)):
    conv = db.get(Conversation, payload.conversation_id)
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    lead = conv.lead
    outcome = process_teacher_message(db, conv, lead, payload.content)
    db.refresh(conv)
    db.refresh(lead)
    return SendChatMessageResponse(
        conversation=serialize_conversation(conv),
        lead=serialize_lead(lead),
        teacher_message=serialize_message(outcome.teacher_message),
        assistant_message=serialize_message(outcome.assistant_message) if outcome.assistant_message else None,
        handoff_triggered=outcome.handoff_triggered,
        llm_mode_used=outcome.llm_mode_used,
    )


@router.post("/demo-scenario/ahmed", response_model=dict)
def reset_and_load_ahmed_demo(db: Session = Depends(get_db)):
    """Reset the synthetic Ahmed demo lead so presenters can replay the live AI chat cleanly."""
    ahmed = db.query(Lead).filter(Lead.full_name.ilike("Ahmed Hassan%")).first()
    if not ahmed:
        ahmed = Lead(
            full_name="Ahmed Hassan (Demo)",
            phone_number="+20 100 555 0101",
            email="ahmed.physics.demo@example.com",
            source="Demo",
            is_demo=True,
        )
        db.add(ahmed)
        db.flush()

    # Clear prior demo conversations on Ahmed so live demo starts fresh
    for old_conv in list(ahmed.conversations):
        db.delete(old_conv)
    db.flush()

    ahmed.curriculum = None
    ahmed.subject = None
    ahmed.student_count = None
    ahmed.current_lms = "Google Classroom"
    ahmed.main_challenges = None
    ahmed.preferred_language = "ar"
    ahmed.lead_status = LeadStatus.NEW.value
    ahmed.recommended_service = "Undecided"
    ahmed.buying_intent_level = "none"
    ahmed.urgency_level = "none"
    ahmed.demo_interest = False
    ahmed.pricing_requested = False
    ahmed.human_requested = False
    ahmed.objections_json = "[]"
    ahmed.extracted_facts_json = "{}"
    ahmed.handoff_required = False
    ahmed.handoff_reason = None
    ahmed.handoff_status = "none"
    ahmed.assigned_rep = None

    apply_score_to_lead(db, ahmed)
    ahmed.ai_summary_json = json.dumps(generate_sales_summary(ahmed).model_dump(), ensure_ascii=False)
    db.flush()

    conv = start_or_get_conversation(db, ahmed, channel=ChannelType.WEB_CHAT.value, force_new=True)
    db.refresh(ahmed)
    return {
        "conversation": serialize_conversation(conv).model_dump(),
        "lead": serialize_lead(ahmed).model_dump(),
        "suggested_steps": [
            "أنا مدرس IGCSE Physics وعندي حوالي 200 طالب. تصحيح الـ past papers بياخد مني وقت كبير. إزاي Sahahly ممكن تساعدني؟",
            "أنا مهتم أعرف أكتر عن Managed Service.",
            "ممكن أعرف الأسعار؟",
        ],
    }
