"""Synthetic demo dataset seeder (clearly marked as demo data)."""

from __future__ import annotations

import json
from sqlalchemy.orm import Session

from app.models import ChannelType, Conversation, Lead, LeadStatus, Message
from app.services.handoff_service import generate_sales_summary, trigger_human_handoff
from app.services.scoring_engine import apply_score_to_lead


def seed_demo_leads(db: Session) -> None:
    """Seed realistic synthetic teacher leads so management can demo the full pipeline immediately."""
    if db.query(Lead).count() > 0:
        return

    # 1. Ahmed — Primary live demo persona (ready for fresh live AI Chat demo!)
    ahmed = Lead(
        full_name="Ahmed Hassan (Demo)",
        phone_number="+20 100 555 0101",
        email="ahmed.physics.demo@example.com",
        curriculum=None,  # Left blank intentionally so live AI chat extracts IGCSE, Physics, 200 students!
        subject=None,
        student_count=None,
        current_lms="Google Classroom",
        main_challenges=None,
        preferred_language="ar",
        lead_status=LeadStatus.NEW.value,
        recommended_service="Undecided",
        consent_web_chat=True,
        consent_whatsapp=False,
        consent_voice=False,
        consent_email=False,
        source="Demo",
        is_demo=True,
    )
    db.add(ahmed)
    db.flush()
    apply_score_to_lead(db, ahmed)
    ahmed.ai_summary_json = json.dumps(generate_sales_summary(ahmed).model_dump(), ensure_ascii=False)

    # 2. Salma El-Masry — Hot Lead in Pending Human Handoff (completed AI chat + asked pricing)
    salma = Lead(
        full_name="Salma El-Masry (Demo)",
        phone_number="+20 101 555 0102",
        email="salma.bio.demo@example.com",
        curriculum="IGCSE",
        subject="Biology",
        student_count=240,
        current_lms="Google Classroom",
        main_challenges="Marking past papers and mocks takes too much time; parents request monthly progress reports",
        preferred_language="en",
        lead_status=LeadStatus.HUMAN_HANDOFF.value,
        recommended_service="Managed Service",
        buying_intent_level="high",
        urgency_level="high",
        demo_interest=True,
        pricing_requested=True,
        objections_json=json.dumps(["Pricing / budget confirmation needed", "Accuracy and quality of AI marking"]),
        extracted_facts_json=json.dumps(
            {
                "curriculum": "IGCSE",
                "subject": "Biology",
                "student_count": 240,
                "current_lms": "Google Classroom",
                "recommended_service": "Managed Service",
                "pricing_requested": True,
            }
        ),
        consent_web_chat=True,
        consent_whatsapp=True,
        consent_voice=False,
        consent_email=True,
        source="Demo",
        is_demo=True,
    )
    db.add(salma)
    db.flush()
    apply_score_to_lead(db, salma)

    salma_conv = Conversation(
        lead_id=salma.id,
        channel=ChannelType.WEB_CHAT.value,
        language="en",
        ai_paused=True,
        status="handoff_pending",
    )
    db.add(salma_conv)
    db.flush()
    db.add_all(
        [
            Message(
                conversation_id=salma_conv.id,
                sender_type="ai",
                content="Welcome, Salma! I'm Sahahly's AI sales assistant. Which curriculum and subject do you teach, and roughly how many students do you have?",
                language="en",
            ),
            Message(
                conversation_id=salma_conv.id,
                sender_type="teacher",
                content="I teach IGCSE Biology to 240 students on Google Classroom. Marking mocks and sending parent updates takes all weekend. How accurate is Sahahly's marking?",
                language="en",
                extracted_updates_json=json.dumps(
                    {"curriculum": "IGCSE", "subject": "Biology", "student_count": 240, "current_lms": "Google Classroom"}
                ),
            ),
            Message(
                conversation_id=salma_conv.id,
                sender_type="ai",
                content="Sahahly marks mocks and homework question by question against your mark scheme with 95% AI-assisted accuracy with proof, and in Managed Service our trained team reviews every paper before you approve release — plus we prepare WhatsApp-ready parent reports. Would Managed Service or Teacher Tools fit your setup better?",
                language="en",
                rag_sources_json=json.dumps(
                    [
                        {"title": "Marking & Correction Workflows (Quizzes, Homework, Mocks, Past Papers)", "category": "Workflows", "score": 0.92},
                        {"title": "Managed Service — Full Operational Support by Sahahly Team", "category": "Services", "score": 0.88},
                    ]
                ),
            ),
            Message(
                conversation_id=salma_conv.id,
                sender_type="teacher",
                content="Managed Service sounds ideal! How much does it cost for 240 students and can we book a demo?",
                language="en",
                extracted_updates_json=json.dumps(
                    {"recommended_service": "Managed Service", "pricing_requested": True, "demo_interest": True}
                ),
            ),
            Message(
                conversation_id=salma_conv.id,
                sender_type="ai",
                content="Sahahly's pricing depends on your student count and chosen support level and is confirmed by our sales team in a written proposal after a short demo. I've transferred this conversation with your summary to a Sahahly representative who will reach out shortly.",
                language="en",
                rag_sources_json=json.dumps(
                    [{"title": "Pricing, Commercial Proposals & Demo Policy", "category": "Commercial", "score": 1.0}]
                ),
            ),
        ]
    )
    db.flush()
    trigger_human_handoff(
        db,
        salma,
        salma_conv,
        reason="Teacher asked about pricing for 240 students and requested a Managed Service demo.",
    )

    # 3. Kareem Nabil — Qualified Warm Lead
    kareem = Lead(
        full_name="Kareem Nabil (Demo)",
        phone_number="+20 102 555 0103",
        email="kareem.math.demo@example.com",
        curriculum="American",
        subject="Mathematics",
        student_count=120,
        current_lms="Google Classroom",
        main_challenges="Heavy homework and quiz workload with 2 assistants",
        preferred_language="ar",
        lead_status=LeadStatus.QUALIFIED.value,
        recommended_service="Teacher Tools",
        buying_intent_level="medium",
        urgency_level="medium",
        demo_interest=False,
        consent_web_chat=True,
        consent_whatsapp=False,
        consent_voice=False,
        consent_email=True,
        source="Demo",
        is_demo=True,
    )
    db.add(kareem)
    db.flush()
    apply_score_to_lead(db, kareem)
    kareem.ai_summary_json = json.dumps(generate_sales_summary(kareem).model_dump(), ensure_ascii=False)

    # 4. Mona Abdelrahman — Demo Scheduled (Hot)
    mona = Lead(
        full_name="Dr. Mona Abdelrahman (Demo)",
        phone_number="+20 111 555 0104",
        email="mona.chem.demo@example.com",
        curriculum="IB",
        subject="Chemistry",
        student_count=185,
        current_lms="Google Classroom",
        main_challenges="Marking past papers and detailed question-level feedback takes too much time",
        preferred_language="en",
        lead_status=LeadStatus.DEMO_SCHEDULED.value,
        recommended_service="Managed Service",
        buying_intent_level="high",
        urgency_level="high",
        demo_interest=True,
        pricing_requested=True,
        handoff_required=True,
        handoff_status="resolved",
        handoff_reason="Demo requested and confirmed by sales representative.",
        assigned_rep="Nour (Sales)",
        consent_web_chat=True,
        consent_whatsapp=True,
        consent_voice=True,
        consent_email=True,
        source="Demo",
        is_demo=True,
    )
    db.add(mona)
    db.flush()
    apply_score_to_lead(db, mona)
    mona.ai_summary_json = json.dumps(generate_sales_summary(mona).model_dump(), ensure_ascii=False)

    # 5. Youssef Tarek — Engaged Warm Lead
    youssef = Lead(
        full_name="Youssef Tarek (Demo)",
        phone_number="+20 122 555 0105",
        email="youssef.eng.demo@example.com",
        curriculum="National",
        subject="English",
        student_count=80,
        current_lms="WhatsApp / Manual",
        main_challenges="Parent communication and follow-up takes too long",
        preferred_language="ar",
        lead_status=LeadStatus.ENGAGED.value,
        recommended_service="Undecided",
        buying_intent_level="low",
        urgency_level="medium",
        consent_web_chat=True,
        consent_whatsapp=False,
        consent_voice=False,
        consent_email=False,
        source="Demo",
        is_demo=True,
    )
    db.add(youssef)
    db.flush()
    apply_score_to_lead(db, youssef)
    youssef.ai_summary_json = json.dumps(generate_sales_summary(youssef).model_dump(), ensure_ascii=False)

    # 6. Nadine Samir — Cold / New Waitlist Lead
    nadine = Lead(
        full_name="Nadine Samir (Demo)",
        phone_number="+20 155 555 0106",
        email="nadine.psych.demo@example.com",
        curriculum="French Bac",
        subject="Psychology",
        student_count=20,
        current_lms=None,
        main_challenges=None,
        preferred_language="en",
        lead_status=LeadStatus.CONTACTED.value,
        recommended_service="Undecided",
        buying_intent_level="none",
        urgency_level="none",
        consent_web_chat=True,
        consent_whatsapp=False,
        consent_voice=False,
        consent_email=False,
        source="Demo",
        is_demo=True,
    )
    db.add(nadine)
    db.flush()
    apply_score_to_lead(db, nadine)
    nadine.ai_summary_json = json.dumps(generate_sales_summary(nadine).model_dump(), ensure_ascii=False)

    db.commit()
