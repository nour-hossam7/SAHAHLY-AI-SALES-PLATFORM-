"""Dashboard overview, scoring settings, and health API routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Lead, LeadStatus, LeadTemperature
from app.schemas import DashboardOverviewResponse, ScoringConfigResponse, ScoringConfigUpdate
from app.services.lead_service import serialize_lead
from app.services.llm_provider import LLMProvider
from app.services.scoring_engine import apply_score_to_lead, get_or_create_scoring_config

router = APIRouter(prefix="/api", tags=["Dashboard & Settings"])

PIPELINE_STAGES = [
    LeadStatus.NEW.value,
    LeadStatus.CONTACTED.value,
    LeadStatus.ENGAGED.value,
    LeadStatus.QUALIFIED.value,
    LeadStatus.HUMAN_HANDOFF.value,
    LeadStatus.DEMO_SCHEDULED.value,
]


@router.get("/health")
def health_check():
    return {"status": "ok", "service": "sahahly-ai-sales-platform"}


@router.get("/dashboard/overview", response_model=DashboardOverviewResponse)
def get_dashboard_overview(db: Session = Depends(get_db)):
    leads = db.query(Lead).order_by(Lead.updated_at.desc(), Lead.id.desc()).all()
    pipeline_counts = {stage: 0 for stage in PIPELINE_STAGES}

    hot = warm = cold = qualified = pending_handoffs = 0
    for lead in leads:
        if lead.lead_status in pipeline_counts:
            pipeline_counts[lead.lead_status] += 1
        if lead.lead_temperature == LeadTemperature.HOT.value:
            hot += 1
        elif lead.lead_temperature == LeadTemperature.WARM.value:
            warm += 1
        else:
            cold += 1

        if lead.lead_status in (
            LeadStatus.QUALIFIED.value,
            LeadStatus.HUMAN_HANDOFF.value,
            LeadStatus.DEMO_SCHEDULED.value,
        ):
            qualified += 1

        if lead.handoff_required and lead.handoff_status in ("pending", "taken_over"):
            pending_handoffs += 1

    llm_status = LLMProvider().get_status()
    channels = [
        {
            "id": "WEB_CHAT",
            "name": "Website AI Sales Chat",
            "status": "Active (MVP)",
            "operational": True,
            "description": "Live bilingual Arabic & English qualification channel with RAG and human takeover.",
        },
        {
            "id": "VOICE",
            "name": "AI Voice Assistant",
            "status": "Planned (Future Phase)",
            "operational": False,
            "description": "Channel-independent backend ready; telephony/SIP/STT/TTS intentionally deferred from MVP.",
        },
        {
            "id": "WHATSAPP",
            "name": "WhatsApp Business API",
            "status": "Planned (Future Phase)",
            "operational": False,
            "description": "Deferred from MVP. Outbound engagement blocked until channel consent and official API approval.",
        },
    ]

    return DashboardOverviewResponse(
        total_leads=len(leads),
        hot_leads=hot,
        warm_leads=warm,
        cold_leads=cold,
        qualified_leads=qualified,
        pending_handoffs=pending_handoffs,
        pipeline_counts=pipeline_counts,
        recent_leads=[serialize_lead(l) for l in leads[:8]],
        llm_status=llm_status,
        channels=channels,
    )


@router.get("/settings/scoring", response_model=ScoringConfigResponse)
def get_scoring_settings(db: Session = Depends(get_db)):
    cfg = get_or_create_scoring_config(db)
    return ScoringConfigResponse(
        id=cfg.id,
        hot_threshold=cfg.hot_threshold,
        warm_threshold=cfg.warm_threshold,
        weight_business_need=cfg.weight_business_need,
        weight_student_count=cfg.weight_student_count,
        weight_buying_intent=cfg.weight_buying_intent,
        weight_urgency=cfg.weight_urgency,
        weight_service_fit=cfg.weight_service_fit,
        weight_demo_interest=cfg.weight_demo_interest,
        updated_at=cfg.updated_at,
    )


@router.put("/settings/scoring", response_model=ScoringConfigResponse)
def update_scoring_settings(payload: ScoringConfigUpdate, db: Session = Depends(get_db)):
    if payload.warm_threshold >= payload.hot_threshold:
        raise HTTPException(status_code=400, detail="Warm threshold must be lower than Hot threshold.")

    cfg = get_or_create_scoring_config(db)
    for field_name, val in payload.model_dump().items():
        setattr(cfg, field_name, val)
    db.flush()

    # Deterministically rescore all existing leads immediately when thresholds/weights change
    for lead in db.query(Lead).all():
        apply_score_to_lead(db, lead)

    db.commit()
    db.refresh(cfg)
    return ScoringConfigResponse(
        id=cfg.id,
        hot_threshold=cfg.hot_threshold,
        warm_threshold=cfg.warm_threshold,
        weight_business_need=cfg.weight_business_need,
        weight_student_count=cfg.weight_student_count,
        weight_buying_intent=cfg.weight_buying_intent,
        weight_urgency=cfg.weight_urgency,
        weight_service_fit=cfg.weight_service_fit,
        weight_demo_interest=cfg.weight_demo_interest,
        updated_at=cfg.updated_at,
    )
