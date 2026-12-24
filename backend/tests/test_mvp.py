"""Automated end-to-end tests for Sahahly AI Sales Platform MVP backend."""

from __future__ import annotations

import os
import sys
from pathlib import Path

# Use an isolated test SQLite DB before importing app modules
TEST_DB = Path("/tmp/test_sahahly_sales_mvp.db")
if TEST_DB.exists():
    TEST_DB.unlink()

os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB}"
os.environ["LLM_PROVIDER"] = "fallback"
os.environ["SEED_DEMO_DATA"] = "true"

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from fastapi.testclient import TestClient  # noqa: E402
from app.main import app  # noqa: E402


def test_full_mvp_workflow():
    with TestClient(app) as client:
        # 1. Health & seeded overview
        health = client.get("/api/health")
        assert health.status_code == 200
        assert health.json()["status"] == "ok"

        overview = client.get("/api/dashboard/overview")
        assert overview.status_code == 200
        ov_data = overview.json()
        assert ov_data["total_leads"] >= 6
        assert ov_data["pending_handoffs"] >= 1
        assert "New" in ov_data["pipeline_counts"]
        assert "Demo Scheduled" in ov_data["pipeline_counts"]

        # 2. Manual lead creation & edit
        create_resp = client.post(
            "/api/leads",
            json={
                "full_name": "Omar Khaled",
                "phone_number": "+20 100 111 2222",
                "email": "omar@example.com",
                "curriculum": "IGCSE",
                "subject": "Mathematics",
                "student_count": 110,
                "current_lms": "Google Classroom",
                "main_challenges": "Marking homework takes too long",
                "preferred_language": "en",
            },
        )
        assert create_resp.status_code == 201
        created = create_resp.json()
        assert created["full_name"] == "Omar Khaled"
        assert created["lead_score"] > 0
        assert created["score_breakdown"]["total_score"] == created["lead_score"]

        patch_resp = client.patch(
            f"/api/leads/{created['id']}",
            json={"recommended_service": "Teacher Tools", "student_count": 150},
        )
        assert patch_resp.status_code == 200
        assert patch_resp.json()["student_count"] == 150
        assert patch_resp.json()["recommended_service"] == "Teacher Tools"

        # 3. Consent guardrail check: outbound WhatsApp & Voice must be blocked by default
        wa_check = client.get(f"/api/leads/{created['id']}/consent-check?channel=WHATSAPP")
        assert wa_check.status_code == 200
        assert wa_check.json()["allowed"] is False

        voice_check = client.get(f"/api/leads/{created['id']}/consent-check?channel=VOICE")
        assert voice_check.status_code == 200
        assert voice_check.json()["allowed"] is False

        # 4. Safe CSV import (must not auto-contact or set WhatsApp consent)
        csv_content = (
            "full_name,phone_number,curriculum,subject,student_count,preferred_language\n"
            "Dina Adel,+20 112 333 4444,IB,Chemistry,130,en\n"
        )
        csv_resp = client.post(
            "/api/leads/import-csv",
            files={"file": ("teachers.csv", csv_content.encode("utf-8"), "text/csv")},
        )
        assert csv_resp.status_code == 200
        csv_data = csv_resp.json()
        assert csv_data["imported_count"] == 1
        imported_lead = csv_data["leads"][0]
        assert imported_lead["lead_status"] == "New"
        assert imported_lead["consent_whatsapp"] is False
        assert imported_lead["consent_voice"] is False

        # 5. Knowledge Base & bilingual RAG retrieval
        kb_list = client.get("/api/knowledge")
        assert kb_list.status_code == 200
        assert len(kb_list.json()) >= 8

        rag_ar = client.get("/api/knowledge/search", params={"q": "تصحيح past papers و Google Classroom"})
        assert rag_ar.status_code == 200
        assert len(rag_ar.json()) >= 1

        # 6. Full Ahmed Arabic Demo Scenario (live conversation engine)
        demo_init = client.post("/api/chat/demo-scenario/ahmed")
        assert demo_init.status_code == 200
        conv_id = demo_init.json()["conversation"]["id"]
        ahmed_id = demo_init.json()["lead"]["id"]

        # Turn 1: Introduces IGCSE Physics, 200 students, past papers pain point
        turn1 = client.post(
            "/api/chat/message",
            json={
                "conversation_id": conv_id,
                "content": "أنا مدرس IGCSE Physics وعندي حوالي 200 طالب. تصحيح الـ past papers بياخد مني وقت كبير. إزاي Sahahly ممكن تساعدني؟",
            },
        )
        assert turn1.status_code == 200
        t1 = turn1.json()
        assert t1["lead"]["curriculum"] == "IGCSE"
        assert t1["lead"]["subject"] == "Physics"
        assert t1["lead"]["student_count"] == 200
        assert t1["assistant_message"]["language"] == "ar"
        assert len(t1["assistant_message"]["rag_sources"]) >= 1
        assert t1["handoff_triggered"] is False
        # Must NOT re-ask about curriculum/subject/students already provided
        assert "بتدرّس أي منهج" not in t1["assistant_message"]["content"]
        assert "عندك حوالي كام طالب" not in t1["assistant_message"]["content"]

        # Turn 2: Expresses interest in Managed Service
        turn2 = client.post(
            "/api/chat/message",
            json={
                "conversation_id": conv_id,
                "content": "أنا مهتم أعرف أكتر عن Managed Service.",
            },
        )
        assert turn2.status_code == 200
        t2 = turn2.json()
        assert t2["lead"]["recommended_service"] == "Managed Service"
        assert t2["lead"]["lead_score"] >= t1["lead"]["lead_score"]
        assert "Managed Service" in t2["assistant_message"]["content"]
        assert t2["handoff_triggered"] is False

        # Turn 3: Asks about pricing -> Pricing Guardrail + Hot Score + Human Handoff!
        turn3 = client.post(
            "/api/chat/message",
            json={
                "conversation_id": conv_id,
                "content": "ممكن أعرف الأسعار؟",
            },
        )
        assert turn3.status_code == 200
        t3 = turn3.json()
        assert t3["handoff_triggered"] is True
        assert t3["conversation"]["ai_paused"] is True
        assert t3["lead"]["handoff_required"] is True
        assert t3["lead"]["lead_status"] == "Human Handoff"
        assert t3["lead"]["lead_score"] >= 70
        assert t3["lead"]["lead_temperature"] == "Hot"
        assert t3["lead"]["ai_summary"] is not None
        assert t3["lead"]["ai_summary"]["student_count"] == 200
        # Never invent numeric prices (no currency amounts)
        reply_text = t3["assistant_message"]["content"]
        assert "$" not in reply_text and "EGP" not in reply_text
        assert "فريق المبيعات" in reply_text

        # Turn 4 while AI paused: teacher sends follow-up, AI must stay silent
        turn4 = client.post(
            "/api/chat/message",
            json={"conversation_id": conv_id, "content": "تمام منتظر تواصلكم."},
        )
        assert turn4.status_code == 200
        assert turn4.json()["assistant_message"] is None

        # 7. Human Sales Rep sees Ahmed in Handoffs, takes over, replies, and schedules demo
        handoffs = client.get("/api/handoffs")
        assert handoffs.status_code == 200
        handoff_ids = [item["lead"]["id"] for item in handoffs.json()]
        assert ahmed_id in handoff_ids

        takeover = client.post(f"/api/handoffs/{ahmed_id}/takeover", json={"rep_name": "Nour"})
        assert takeover.status_code == 200
        assert takeover.json()["conversation"]["taken_over_by"] == "Nour"

        rep_msg = client.post(
            f"/api/handoffs/{ahmed_id}/message",
            json={"rep_name": "Nour", "content": "أهلاً أستاذ أحمد، أنا نور من فريق Sahahly. متاح يوم الأحد الساعة 6 مساءً للديمو؟"},
        )
        assert rep_msg.status_code == 200
        assert rep_msg.json()["message"]["sender_type"] == "human_agent"

        sched = client.post(f"/api/handoffs/{ahmed_id}/schedule-demo", json={"rep_name": "Nour"})
        assert sched.status_code == 200
        assert sched.json()["lead"]["lead_status"] == "Demo Scheduled"

        # 8. English conversation test
        en_start = client.post(
            "/api/chat/conversations",
            json={"teacher_name": "Sarah", "phone_number": "+20 100 999 8888", "preferred_language": "en"},
        )
        assert en_start.status_code == 200
        en_conv_id = en_start.json()["conversation"]["id"]

        en_turn = client.post(
            "/api/chat/message",
            json={
                "conversation_id": en_conv_id,
                "content": "What is the difference between Teacher Tools and Managed Service? I teach IB Physics to 90 students.",
            },
        )
        assert en_turn.status_code == 200
        en_data = en_turn.json()
        assert en_data["assistant_message"]["language"] == "en"
        assert "Teacher Tools" in en_data["assistant_message"]["content"]
        assert "Managed Service" in en_data["assistant_message"]["content"]
        assert en_data["lead"]["curriculum"] == "IB"
        assert en_data["lead"]["subject"] == "Physics"
        assert en_data["lead"]["student_count"] == 90

        # 9. Configurable scoring update & recalculation
        cfg_resp = client.put(
            "/api/settings/scoring",
            json={
                "hot_threshold": 65,
                "warm_threshold": 35,
                "weight_business_need": 20,
                "weight_student_count": 25,
                "weight_buying_intent": 20,
                "weight_urgency": 10,
                "weight_service_fit": 15,
                "weight_demo_interest": 10,
            },
        )
        assert cfg_resp.status_code == 200
        assert cfg_resp.json()["hot_threshold"] == 65
