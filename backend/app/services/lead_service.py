"""Lead Management service: CRUD, filtering, serialization, and safe CSV import."""

from __future__ import annotations

import csv
import io
import json
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.models import Conversation, Lead, LeadStatus, Message
from app.schemas import (
    CSVImportResult,
    ConversationResponse,
    HandoffSummaryData,
    LeadCreate,
    LeadResponse,
    LeadUpdate,
    MessageResponse,
    ScoreBreakdown,
)
from app.services.handoff_service import generate_sales_summary
from app.services.scoring_engine import apply_score_to_lead


def _safe_json_load(raw: str | None, default):
    if not raw:
        return default
    try:
        return json.loads(raw)
    except Exception:
        return default


def serialize_lead(lead: Lead) -> LeadResponse:
    score_data = _safe_json_load(lead.score_breakdown_json, None)
    summary_data = _safe_json_load(lead.ai_summary_json, None)
    return LeadResponse(
        id=lead.id,
        full_name=lead.full_name,
        phone_number=lead.phone_number,
        email=lead.email,
        curriculum=lead.curriculum,
        subject=lead.subject,
        student_count=lead.student_count,
        current_lms=lead.current_lms,
        main_challenges=lead.main_challenges,
        preferred_language=lead.preferred_language,
        lead_status=lead.lead_status,
        lead_score=lead.lead_score,
        lead_temperature=lead.lead_temperature,
        recommended_service=lead.recommended_service,
        buying_intent_level=lead.buying_intent_level,
        urgency_level=lead.urgency_level,
        demo_interest=lead.demo_interest,
        pricing_requested=lead.pricing_requested,
        human_requested=lead.human_requested,
        objections=_safe_json_load(lead.objections_json, []),
        score_breakdown=ScoreBreakdown(**score_data) if score_data else None,
        extracted_facts=_safe_json_load(lead.extracted_facts_json, {}),
        handoff_required=lead.handoff_required,
        handoff_reason=lead.handoff_reason,
        handoff_status=lead.handoff_status,
        assigned_rep=lead.assigned_rep,
        ai_summary=HandoffSummaryData(**summary_data) if summary_data else None,
        consent_web_chat=lead.consent_web_chat,
        consent_whatsapp=lead.consent_whatsapp,
        consent_voice=lead.consent_voice,
        consent_email=lead.consent_email,
        source=lead.source,
        is_demo=lead.is_demo,
        created_at=lead.created_at,
        updated_at=lead.updated_at,
    )


def serialize_message(msg: Message) -> MessageResponse:
    return MessageResponse(
        id=msg.id,
        conversation_id=msg.conversation_id,
        sender_type=msg.sender_type,
        content=msg.content,
        language=msg.language,
        rag_sources=_safe_json_load(msg.rag_sources_json, []),
        extracted_updates=_safe_json_load(msg.extracted_updates_json, {}),
        created_at=msg.created_at,
    )


def serialize_conversation(conv: Conversation) -> ConversationResponse:
    return ConversationResponse(
        id=conv.id,
        lead_id=conv.lead_id,
        channel=conv.channel,
        language=conv.language,
        ai_paused=conv.ai_paused,
        taken_over_by=conv.taken_over_by,
        status=conv.status,
        created_at=conv.created_at,
        updated_at=conv.updated_at,
        messages=[serialize_message(m) for m in conv.messages],
    )


def list_leads(
    db: Session,
    search: str | None = None,
    status: str | None = None,
    temperature: str | None = None,
    curriculum: str | None = None,
    service: str | None = None,
    handoff_only: bool = False,
) -> list[Lead]:
    query = db.query(Lead)
    if search:
        pattern = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Lead.full_name.ilike(pattern),
                Lead.phone_number.ilike(pattern),
                Lead.email.ilike(pattern),
                Lead.subject.ilike(pattern),
                Lead.curriculum.ilike(pattern),
                Lead.main_challenges.ilike(pattern),
            )
        )
    if status and status != "All":
        query = query.filter(Lead.lead_status == status)
    if temperature and temperature != "All":
        query = query.filter(Lead.lead_temperature == temperature)
    if curriculum and curriculum != "All":
        query = query.filter(Lead.curriculum.ilike(curriculum))
    if service and service != "All":
        query = query.filter(Lead.recommended_service == service)
    if handoff_only:
        query = query.filter(Lead.handoff_required.is_(True))
    return query.order_by(Lead.updated_at.desc(), Lead.id.desc()).all()


def create_lead(db: Session, payload: LeadCreate, source: str = "Manual") -> Lead:
    lead = Lead(
        full_name=payload.full_name.strip(),
        phone_number=payload.phone_number.strip(),
        email=payload.email.strip() if payload.email else None,
        curriculum=payload.curriculum.strip() if payload.curriculum else None,
        subject=payload.subject.strip() if payload.subject else None,
        student_count=payload.student_count,
        current_lms=payload.current_lms.strip() if payload.current_lms else None,
        main_challenges=payload.main_challenges.strip() if payload.main_challenges else None,
        preferred_language=payload.preferred_language if payload.preferred_language in ("ar", "en") else "ar",
        lead_status=payload.lead_status or LeadStatus.NEW.value,
        recommended_service=payload.recommended_service or "Undecided",
        consent_web_chat=payload.consent_web_chat,
        consent_whatsapp=payload.consent_whatsapp,
        consent_voice=payload.consent_voice,
        consent_email=payload.consent_email,
        source=source,
        is_demo=payload.is_demo,
    )
    if lead.recommended_service in ("Managed Service", "Teacher Tools", "Both"):
        lead.buying_intent_level = "medium"
    if lead.main_challenges:
        lead.urgency_level = "medium"

    db.add(lead)
    db.flush()
    apply_score_to_lead(db, lead)
    summary = generate_sales_summary(lead)
    lead.ai_summary_json = json.dumps(summary.model_dump(), ensure_ascii=False)
    db.commit()
    db.refresh(lead)
    return lead


def update_lead(db: Session, lead: Lead, payload: LeadUpdate) -> Lead:
    updates = payload.model_dump(exclude_unset=True)
    for field_name, value in updates.items():
        setattr(lead, field_name, value)
    apply_score_to_lead(db, lead)
    latest_conv = lead.conversations[-1] if lead.conversations else None
    summary = generate_sales_summary(lead, latest_conv)
    lead.ai_summary_json = json.dumps(summary.model_dump(), ensure_ascii=False)
    db.commit()
    db.refresh(lead)
    return lead


def _parse_bool(val: str | None, default: bool = False) -> bool:
    if val is None or not str(val).strip():
        return default
    return str(val).strip().lower() in ("true", "1", "yes", "y")


def import_leads_from_csv(db: Session, csv_bytes: bytes) -> CSVImportResult:
    """Import teacher leads from CSV safely without triggering any outbound outreach."""
    try:
        decoded = csv_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        decoded = csv_bytes.decode("latin-1")

    reader = csv.DictReader(io.StringIO(decoded))
    if not reader.fieldnames:
        return CSVImportResult(
            imported_count=0,
            skipped_count=0,
            errors=["CSV file has no header row."],
            leads=[],
            notice="No leads imported. Automatic outreach is disabled.",
        )

    imported: list[LeadResponse] = []
    errors: list[str] = []
    skipped = 0

    for idx, raw_row in enumerate(reader, start=2):
        # Normalize keys to lowercase snake-ish matching
        row = {
            (k or "").strip().lower().replace(" ", "_"): (v or "").strip()
            for k, v in raw_row.items()
        }
        full_name = row.get("full_name") or row.get("name") or row.get("teacher_name") or ""
        phone = row.get("phone_number") or row.get("phone") or row.get("mobile") or ""
        if not full_name or not phone:
            skipped += 1
            errors.append(f"Row {idx}: missing required full_name or phone_number.")
            continue

        student_raw = row.get("student_count") or row.get("number_of_students") or row.get("students") or ""
        student_count: int | None = None
        if student_raw:
            digits = "".join(ch for ch in student_raw if ch.isdigit())
            if digits:
                student_count = int(digits)

        lang_raw = (row.get("preferred_language") or row.get("language") or "ar").lower()
        preferred_language = "en" if lang_raw.startswith("en") else "ar"

        payload = LeadCreate(
            full_name=full_name,
            phone_number=phone,
            email=row.get("email") or None,
            curriculum=row.get("curriculum") or None,
            subject=row.get("subject") or None,
            student_count=student_count,
            current_lms=row.get("current_lms") or row.get("lms") or None,
            main_challenges=row.get("main_challenges") or row.get("challenges") or None,
            preferred_language=preferred_language,
            lead_status=LeadStatus.NEW.value,
            recommended_service=row.get("recommended_service") or "Undecided",
            # Safety guardrail: imported leads NEVER have outbound WhatsApp/Voice consent by default
            consent_web_chat=_parse_bool(row.get("consent_web_chat"), default=True),
            consent_whatsapp=_parse_bool(row.get("consent_whatsapp"), default=False),
            consent_voice=_parse_bool(row.get("consent_voice"), default=False),
            consent_email=_parse_bool(row.get("consent_email"), default=False),
            is_demo=_parse_bool(row.get("is_demo"), default=True),
        )
        lead = create_lead(db, payload, source="CSV Import")
        imported.append(serialize_lead(lead))

    return CSVImportResult(
        imported_count=len(imported),
        skipped_count=skipped,
        errors=errors,
        leads=imported,
        notice=(
            "Leads imported safely in 'New' status. No automatic WhatsApp, voice, or email outreach "
            "was triggered (outbound channels remain blocked until channel consent is verified)."
        ),
    )


def can_engage_outbound(lead: Lead, channel: str) -> tuple[bool, str]:
    """Enforce per-channel consent guardrail before any outbound communication."""
    ch = channel.upper()
    if ch == "WEB_CHAT":
        return (lead.consent_web_chat, "Web Chat consent verified." if lead.consent_web_chat else "Web Chat consent missing.")
    if ch == "WHATSAPP":
        return (lead.consent_whatsapp, "WhatsApp consent verified." if lead.consent_whatsapp else "Blocked: WhatsApp consent not verified.")
    if ch == "VOICE":
        return (lead.consent_voice, "Voice consent verified." if lead.consent_voice else "Blocked: Voice consent not verified.")
    if ch == "EMAIL":
        return (lead.consent_email, "Email consent verified." if lead.consent_email else "Blocked: Email consent not verified.")
    return (False, f"Blocked: Unknown channel '{channel}'.")
