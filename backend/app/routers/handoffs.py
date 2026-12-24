"""Human Handoff API routes for sales representatives."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import ChannelType, Lead, LeadStatus
from app.schemas import AgentMessageRequest, TakeoverRequest
from app.services.conversation_engine import start_or_get_conversation
from app.services.handoff_service import (
    mark_demo_scheduled,
    send_human_agent_message,
    takeover_conversation,
)
from app.services.lead_service import serialize_conversation, serialize_lead, serialize_message

router = APIRouter(prefix="/api/handoffs", tags=["Human Handoffs"])


@router.get("", response_model=list[dict])
def list_handoffs(db: Session = Depends(get_db)):
    leads = (
        db.query(Lead)
        .filter(Lead.handoff_required.is_(True))
        .order_by(Lead.updated_at.desc(), Lead.id.desc())
        .all()
    )
    items: list[dict] = []
    for lead in leads:
        latest_conv = lead.conversations[-1] if lead.conversations else None
        items.append(
            {
                "lead": serialize_lead(lead).model_dump(),
                "conversation": serialize_conversation(latest_conv).model_dump() if latest_conv else None,
            }
        )
    return items


@router.post("/{lead_id}/takeover", response_model=dict)
def post_takeover(lead_id: int, payload: TakeoverRequest, db: Session = Depends(get_db)):
    lead = db.get(Lead, lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found.")
    conv = lead.conversations[-1] if lead.conversations else start_or_get_conversation(db, lead, ChannelType.WEB_CHAT.value)
    updated_conv = takeover_conversation(db, lead, conv, payload.rep_name)
    db.refresh(lead)
    return {
        "lead": serialize_lead(lead).model_dump(),
        "conversation": serialize_conversation(updated_conv).model_dump(),
    }


@router.post("/{lead_id}/message", response_model=dict)
def post_human_agent_message(lead_id: int, payload: AgentMessageRequest, db: Session = Depends(get_db)):
    lead = db.get(Lead, lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found.")
    conv = lead.conversations[-1] if lead.conversations else start_or_get_conversation(db, lead, ChannelType.WEB_CHAT.value)
    msg = send_human_agent_message(db, lead, conv, payload.rep_name, payload.content)
    db.refresh(lead)
    db.refresh(conv)
    return {
        "message": serialize_message(msg).model_dump(),
        "conversation": serialize_conversation(conv).model_dump(),
        "lead": serialize_lead(lead).model_dump(),
    }


@router.post("/{lead_id}/schedule-demo", response_model=dict)
def post_schedule_demo(lead_id: int, payload: TakeoverRequest | None = None, db: Session = Depends(get_db)):
    lead = db.get(Lead, lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found.")
    conv = lead.conversations[-1] if lead.conversations else None
    rep_name = payload.rep_name if payload else lead.assigned_rep
    updated_lead = mark_demo_scheduled(db, lead, conv, rep_name=rep_name)
    return {
        "lead": serialize_lead(updated_lead).model_dump(),
        "conversation": serialize_conversation(conv).model_dump() if conv else None,
    }


@router.post("/{lead_id}/resume-ai", response_model=dict)
def post_resume_ai(lead_id: int, db: Session = Depends(get_db)):
    lead = db.get(Lead, lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found.")
    conv = lead.conversations[-1] if lead.conversations else None
    if conv:
        conv.ai_paused = False
        conv.status = "active"
    lead.handoff_status = "resolved"
    if lead.lead_status == LeadStatus.HUMAN_HANDOFF.value:
        lead.lead_status = LeadStatus.ENGAGED.value
    db.commit()
    db.refresh(lead)
    return {
        "lead": serialize_lead(lead).model_dump(),
        "conversation": serialize_conversation(conv).model_dump() if conv else None,
    }
