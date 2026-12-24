"""Human Handoff service: detection, AI pause, summary generation, and rep takeover."""

from __future__ import annotations

import json
from sqlalchemy.orm import Session

from app.models import Conversation, Lead, LeadStatus, Message
from app.schemas import HandoffSummaryData


def generate_sales_summary(lead: Lead, conversation: Conversation | None = None) -> HandoffSummaryData:
    """Generate a structured, actionable sales handoff summary from verified lead & chat data."""
    try:
        objections = json.loads(lead.objections_json or "[]")
    except Exception:
        objections = []

    teacher_questions: list[str] = list(objections)
    if conversation:
        for msg in conversation.messages:
            if msg.sender_type == "teacher" and ("?" in msg.content or "؟" in msg.content):
                snippet = msg.content.strip()
                if len(snippet) > 140:
                    snippet = snippet[:137] + "..."
                if snippet not in teacher_questions:
                    teacher_questions.append(snippet)

    curriculum_subject = " — ".join(
        part for part in [lead.curriculum or "Not specified", lead.subject or "Not specified"]
    )

    if lead.pricing_requested:
        next_action = (
            f"Contact {lead.full_name} to schedule a tailored demo for {lead.recommended_service} "
            "and prepare a written scope & pricing proposal."
        )
    elif lead.demo_interest:
        next_action = f"Confirm a demo slot with {lead.full_name} and walk through their class workflow."
    elif lead.human_requested:
        next_action = f"Reach out directly to {lead.full_name} as requested to answer commercial/setup questions."
    else:
        next_action = f"Review {lead.full_name}'s open question and follow up with accurate Sahahly team guidance."

    intent_label = {
        "high": "High — ready for demo / commercial discussion",
        "medium": "Medium — actively exploring Sahahly services",
        "low": "Low — early discovery",
        "none": "Exploratory",
    }.get((lead.buying_intent_level or "none").lower(), "Exploratory")

    return HandoffSummaryData(
        teacher_profile={
            "name": lead.full_name,
            "phone": lead.phone_number,
            "email": lead.email or "Not provided",
            "preferred_language": "Arabic" if lead.preferred_language == "ar" else "English",
            "current_lms": lead.current_lms or "Not specified",
            "is_demo": lead.is_demo,
        },
        curriculum_and_subject=curriculum_subject,
        student_count=lead.student_count,
        main_challenges=lead.main_challenges or "Not specified yet",
        interested_service=lead.recommended_service or "Undecided",
        buying_intent=intent_label,
        questions_and_objections=teacher_questions[:6],
        lead_score=lead.lead_score,
        lead_classification=lead.lead_temperature,
        handoff_reason=lead.handoff_reason or "Qualified for human sales follow-up",
        recommended_next_action=next_action,
    )


def trigger_human_handoff(
    db: Session,
    lead: Lead,
    conversation: Conversation,
    reason: str,
) -> HandoffSummaryData:
    """Flag lead for human handoff, pause AI replies, and persist structured summary."""
    lead.handoff_required = True
    lead.handoff_reason = reason
    if lead.handoff_status == "none":
        lead.handoff_status = "pending"
    if lead.lead_status != LeadStatus.DEMO_SCHEDULED.value:
        lead.lead_status = LeadStatus.HUMAN_HANDOFF.value

    conversation.ai_paused = True
    if conversation.status == "active":
        conversation.status = "handoff_pending"

    summary = generate_sales_summary(lead, conversation)
    lead.ai_summary_json = json.dumps(summary.model_dump(), ensure_ascii=False)
    db.flush()
    return summary


def takeover_conversation(
    db: Session,
    lead: Lead,
    conversation: Conversation,
    rep_name: str,
) -> Conversation:
    """Assign a human sales representative and take over the paused conversation."""
    lead.assigned_rep = rep_name.strip()
    lead.handoff_status = "taken_over"
    lead.handoff_required = True
    conversation.ai_paused = True
    conversation.taken_over_by = rep_name.strip()
    conversation.status = "human_active"

    system_notice = Message(
        conversation_id=conversation.id,
        sender_type="system",
        content=f"Sales representative {rep_name.strip()} joined the conversation.",
        language=conversation.language,
    )
    db.add(system_notice)
    db.commit()
    db.refresh(conversation)
    return conversation


def send_human_agent_message(
    db: Session,
    lead: Lead,
    conversation: Conversation,
    rep_name: str,
    content: str,
) -> Message:
    """Send a reply from a human sales rep into the teacher's active conversation."""
    if not conversation.taken_over_by:
        lead.assigned_rep = rep_name.strip()
        lead.handoff_status = "taken_over"
        conversation.taken_over_by = rep_name.strip()
    conversation.ai_paused = True
    conversation.status = "human_active"

    msg = Message(
        conversation_id=conversation.id,
        sender_type="human_agent",
        content=content.strip(),
        language=conversation.language,
    )
    db.add(msg)
    db.commit()
    db.refresh(msg)
    return msg


def mark_demo_scheduled(db: Session, lead: Lead, conversation: Conversation | None, rep_name: str | None = None) -> Lead:
    """Advance lead to Demo Scheduled and resolve pending handoff."""
    lead.lead_status = LeadStatus.DEMO_SCHEDULED.value
    lead.handoff_status = "resolved"
    lead.demo_interest = True
    if rep_name:
        lead.assigned_rep = rep_name.strip()
    if conversation:
        conversation.status = "human_active"
        notice = Message(
            conversation_id=conversation.id,
            sender_type="system",
            content=f"Lead status updated to Demo Scheduled{f' by {rep_name}' if rep_name else ''}.",
            language=conversation.language,
        )
        db.add(notice)
    summary = generate_sales_summary(lead, conversation)
    lead.ai_summary_json = json.dumps(summary.model_dump(), ensure_ascii=False)
    db.commit()
    db.refresh(lead)
    return lead
