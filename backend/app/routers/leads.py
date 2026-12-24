"""Lead Management API routes (CRUD, search/filter, CSV import, consent check)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Lead
from app.schemas import CSVImportResult, ConversationResponse, LeadCreate, LeadResponse, LeadUpdate
from app.services.lead_service import (
    can_engage_outbound,
    create_lead,
    import_leads_from_csv,
    list_leads,
    serialize_conversation,
    serialize_lead,
    update_lead,
)

router = APIRouter(prefix="/api/leads", tags=["Leads"])


@router.get("", response_model=list[LeadResponse])
def get_leads(
    search: str | None = Query(default=None),
    status: str | None = Query(default=None),
    temperature: str | None = Query(default=None),
    curriculum: str | None = Query(default=None),
    service: str | None = Query(default=None),
    handoff_only: bool = Query(default=False),
    db: Session = Depends(get_db),
):
    leads = list_leads(
        db,
        search=search,
        status=status,
        temperature=temperature,
        curriculum=curriculum,
        service=service,
        handoff_only=handoff_only,
    )
    return [serialize_lead(lead) for lead in leads]


@router.post("", response_model=LeadResponse, status_code=201)
def post_lead(payload: LeadCreate, db: Session = Depends(get_db)):
    lead = create_lead(db, payload, source="Manual")
    return serialize_lead(lead)


@router.post("/import-csv", response_model=CSVImportResult)
async def post_import_csv(file: UploadFile = File(...), db: Session = Depends(get_db)):
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Please upload a valid .csv file.")
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded CSV file is empty.")
    return import_leads_from_csv(db, content)


@router.get("/{lead_id}", response_model=LeadResponse)
def get_lead(lead_id: int, db: Session = Depends(get_db)):
    lead = db.get(Lead, lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found.")
    return serialize_lead(lead)


@router.patch("/{lead_id}", response_model=LeadResponse)
def patch_lead(lead_id: int, payload: LeadUpdate, db: Session = Depends(get_db)):
    lead = db.get(Lead, lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found.")
    updated = update_lead(db, lead, payload)
    return serialize_lead(updated)


@router.delete("/{lead_id}", status_code=204)
def delete_lead(lead_id: int, db: Session = Depends(get_db)):
    lead = db.get(Lead, lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found.")
    db.delete(lead)
    db.commit()


@router.get("/{lead_id}/conversations", response_model=list[ConversationResponse])
def get_lead_conversations(lead_id: int, db: Session = Depends(get_db)):
    lead = db.get(Lead, lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found.")
    return [serialize_conversation(c) for c in lead.conversations]


@router.get("/{lead_id}/consent-check")
def check_channel_consent(lead_id: int, channel: str = Query(...), db: Session = Depends(get_db)):
    lead = db.get(Lead, lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found.")
    allowed, reason = can_engage_outbound(lead, channel)
    return {"lead_id": lead.id, "channel": channel.upper(), "allowed": allowed, "reason": reason}
