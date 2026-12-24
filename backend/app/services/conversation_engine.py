"""Channel-Independent AI Sales Conversation Engine.

Orchestrates:
1. Bilingual entity & intent extraction.
2. Automatic lead profile updates (never re-asking already known facts).
3. Verified Sahahly Knowledge Base RAG retrieval.
4. Deterministic backend lead scoring.
5. Strict commercial/pricing & out-of-scope guardrails + Human Handoff.
6. LLM generation (Ollama / OpenAI-compatible) with natural grounded fallback.

Reusable across WEB_CHAT (live MVP) and VOICE (future channel).
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from sqlalchemy.orm import Session

from app.models import ChannelType, Conversation, Lead, LeadStatus, Message
from app.services.extractor import ExtractionResult, extract_from_message
from app.services.handoff_service import generate_sales_summary, trigger_human_handoff
from app.services.knowledge_base import RetrievedChunk, retrieve_relevant_chunks
from app.services.llm_provider import LLMProvider
from app.services.scoring_engine import apply_score_to_lead

logger = logging.getLogger(__name__)

INTENT_RANK = {"none": 0, "low": 1, "medium": 2, "high": 3}
URGENCY_RANK = {"none": 0, "low": 1, "medium": 2, "high": 3}


@dataclass
class TurnOutcome:
    teacher_message: Message
    assistant_message: Message | None
    handoff_triggered: bool
    llm_mode_used: str


def build_welcome_message(lead: Lead) -> str:
    name = lead.full_name.split()[0] if lead.full_name and lead.full_name.lower() != "website visitor" else ""
    if lead.preferred_language == "ar":
        greeting = f"أهلاً بك يا أستاذ {name}! " if name else "أهلاً بك! "
        return (
            f"{greeting}أنا المساعد الذكي لـ Sahahly — شريكك لإدارة التصحيح والتقارير ومتابعة الطلاب "
            "عشان تركز في التدريس وإحنا نساعدك في التشغيل اليومي.\n\n"
            "حابب أعرف أكتر عن شغلك: بتدرّس أي منهج ومادة، وعندك كام طالب تقريباً؟"
        )
    greeting = f"Welcome, {name}! " if name else "Welcome! "
    return (
        f"{greeting}I'm Sahahly's AI sales assistant. Sahahly helps teachers handle marking, "
        "student and parent reports, and class follow-up so you can focus on teaching.\n\n"
        "To guide you to the right fit, which curriculum and subject do you teach, and roughly how many students do you have?"
    )


def start_or_get_conversation(
    db: Session,
    lead: Lead,
    channel: str = ChannelType.WEB_CHAT.value,
    force_new: bool = False,
) -> Conversation:
    if not force_new:
        existing = (
            db.query(Conversation)
            .filter(Conversation.lead_id == lead.id, Conversation.channel == channel)
            .order_by(Conversation.id.desc())
            .first()
        )
        if existing:
            return existing

    conv = Conversation(
        lead_id=lead.id,
        channel=channel,
        language=lead.preferred_language or "ar",
        ai_paused=False,
        status="active",
    )
    db.add(conv)
    db.flush()

    welcome = Message(
        conversation_id=conv.id,
        sender_type="ai",
        content=build_welcome_message(lead),
        language=conv.language,
        rag_sources_json=json.dumps(
            [{"title": "About Sahahly — 360° Academic Operations Partner", "category": "Overview", "score": 1.0}],
            ensure_ascii=False,
        ),
    )
    db.add(welcome)
    if lead.lead_status == LeadStatus.NEW.value:
        lead.lead_status = LeadStatus.CONTACTED.value
    db.commit()
    db.refresh(conv)
    return conv


def _apply_extracted_updates(lead: Lead, ext: ExtractionResult) -> dict[str, object]:
    """Update Lead fields with newly discovered information without overwriting verified values."""
    applied: dict[str, object] = {}

    lead.preferred_language = ext.language

    if ext.curriculum and not lead.curriculum:
        lead.curriculum = ext.curriculum
        applied["curriculum"] = ext.curriculum
    elif ext.curriculum and lead.curriculum != ext.curriculum:
        lead.curriculum = ext.curriculum
        applied["curriculum"] = ext.curriculum

    if ext.subject:
        lead.subject = ext.subject
        applied["subject"] = ext.subject

    if ext.student_count is not None:
        lead.student_count = ext.student_count
        applied["student_count"] = ext.student_count

    if ext.current_lms:
        lead.current_lms = ext.current_lms
        applied["current_lms"] = ext.current_lms

    if ext.challenges:
        existing = lead.main_challenges or ""
        new_parts = [c for c in ext.challenges if c.lower() not in existing.lower()]
        if new_parts:
            lead.main_challenges = f"{existing}; {'; '.join(new_parts)}".strip("; ")
            applied["main_challenges"] = lead.main_challenges

    if ext.recommended_service:
        lead.recommended_service = ext.recommended_service
        applied["recommended_service"] = ext.recommended_service

    if ext.pricing_requested:
        lead.pricing_requested = True
        applied["pricing_requested"] = True

    if ext.human_requested:
        lead.human_requested = True
        applied["human_requested"] = True

    if ext.demo_interest:
        lead.demo_interest = True
        applied["demo_interest"] = True

    if ext.buying_intent_level and INTENT_RANK.get(ext.buying_intent_level, 0) > INTENT_RANK.get(
        lead.buying_intent_level, 0
    ):
        lead.buying_intent_level = ext.buying_intent_level
        applied["buying_intent_level"] = ext.buying_intent_level

    if ext.urgency_level and URGENCY_RANK.get(ext.urgency_level, 0) > URGENCY_RANK.get(lead.urgency_level, 0):
        lead.urgency_level = ext.urgency_level
        applied["urgency_level"] = ext.urgency_level

    if ext.objections:
        try:
            existing_obj = json.loads(lead.objections_json or "[]")
        except Exception:
            existing_obj = []
        changed = False
        for obj in ext.objections:
            if obj not in existing_obj:
                existing_obj.append(obj)
                changed = True
        if changed:
            lead.objections_json = json.dumps(existing_obj, ensure_ascii=False)
            applied["objections"] = ext.objections

    # Persist cumulative extracted facts for dashboard visibility
    try:
        facts = json.loads(lead.extracted_facts_json or "{}")
    except Exception:
        facts = {}
    for k, v in applied.items():
        facts[k] = v
    lead.extracted_facts_json = json.dumps(facts, ensure_ascii=False)
    return applied


def _pick_next_discovery_question(lead: Lead, lang: str) -> str:
    """Return ONE concise discovery question for a field not yet provided."""
    if not lead.curriculum or not lead.subject:
        return (
            "بتدرّس أي منهج ومادة حالياً؟"
            if lang == "ar"
            else "Which curriculum and subject are you currently teaching?"
        )
    if not lead.student_count:
        return (
            "عندك حوالي كام طالب في المجموعات بتاعتك؟"
            if lang == "ar"
            else "Roughly how many students are you teaching across your classes?"
        )
    if not lead.current_lms:
        return (
            "بتستخدم حالياً Google Classroom أو أي منصة LMS لاستلام الواجبات والامتحانات؟"
            if lang == "ar"
            else "Are you currently using Google Classroom or another LMS to collect homework and exams?"
        )
    if not lead.main_challenges:
        return (
            "إيه أكتر جزء بياخد منك وقت أو مجهود دلوقتي — التصحيح، ولا تقارير أولياء الأمور والمتابعة؟"
            if lang == "ar"
            else "What takes up the most time in your week right now — marking papers, or reporting and student follow-up?"
        )
    if lead.recommended_service in (None, "", "Undecided"):
        return (
            "تحب تدير التصحيح بنفسك أو مع مساعدينك باستخدام Teacher Tools، ولا تفضل فريق Sahahly يشيل عنك التصحيح والمتابعة في Managed Service؟"
            if lang == "ar"
            else "Would you prefer running correction yourself with Teacher Tools, or having Sahahly's team handle marking and follow-up via Managed Service?"
        )
    return (
        "تحب نرتّبلك ديمو سريع مع فريق Sahahly تشوف فيه الشغل عملي على نظام حصصك؟"
        if lang == "ar"
        else "Would you like to book a short demo with the Sahahly team to see how this fits your classes?"
    )


def _detect_handoff_reason(
    ext: ExtractionResult,
    chunks: list[RetrievedChunk],
    user_text: str,
) -> str | None:
    if ext.pricing_requested:
        return "Teacher asked about pricing / commercial packages (human sales control required)."
    if ext.human_requested:
        return "Teacher explicitly requested to speak with a human sales representative."
    if ext.demo_interest:
        return "Teacher expressed strong interest in scheduling a Sahahly demo."
    if ext.unsupported_question:
        return "Teacher asked a specialized commercial/technical question outside verified Knowledge Base."
    # If the teacher asked a direct question with zero relevant KB matches and no standard discovery fields
    is_question = ("?" in user_text or "؟" in user_text) and len(user_text.strip()) > 12
    if is_question and not chunks and not ext.extracted_fields_summary:
        return "Question could not be answered confidently from verified Sahahly Knowledge Base."
    return None


def _build_handoff_response(reason_type: str, lead: Lead, lang: str) -> str:
    service_note_ar = f"لـ {lead.recommended_service}" if lead.recommended_service != "Undecided" else "للمسار الأنسب لك"
    service_note_en = f"for {lead.recommended_service}" if lead.recommended_service != "Undecided" else "for your teaching setup"

    if reason_type == "pricing":
        if lang == "ar":
            return (
                f"الأسعار في Sahahly بتتحدد حسب عدد الطلاب ونوع الخدمة المختارة ({service_note_ar})، "
                "وفريق المبيعات بيأكدها في عرض مكتوب واضح بعد ما يفهم نظام حصصك ويعرضلك ديمو عملي.\n\n"
                "أنا سجلت كل بياناتك وجهّزت ملخص كامل لفريق المبيعات، وحوّلت المحادثة لممثل مبيعات من Sahahly هيتواصل معاك قريباً لتأكيد التفاصيل وترتيب الديمو."
            )
        return (
            f"Sahahly's pricing depends on your student count and the level of support you choose ({service_note_en}), "
            "and is confirmed by our human sales team in a written proposal after a short demo.\n\n"
            "I've saved your details and prepared a summary for our sales team. I've transferred this conversation to a Sahahly representative who will follow up with you shortly."
        )

    if reason_type == "human":
        if lang == "ar":
            return (
                "أكيد! حوّلت المحادثة حالاً لفريق المبيعات في Sahahly مع ملخص كامل عن بياناتك واحتياجاتك "
                "عشان ممثل المبيعات يكمل معاك مباشرة بدون ما تعيد أي تفاصيل."
            )
        return (
            "Of course! I've transferred this conversation to a Sahahly human sales representative along with a complete "
            "summary of your classes and requirements so they can assist you directly."
        )

    if reason_type == "demo":
        if lang == "ar":
            return (
                "ممتاز! يسعدنا جداً نرتّبلك ديمو عملي تشوف فيه تصحيح الورق والتقارير بنفسك.\n\n"
                "حوّلت طلبك وملخص بياناتك لفريق المبيعات في Sahahly، وممثل المبيعات هيكمل معاك حالاً لتأكيد الميعاد المناسب."
            )
        return (
            "Great! We'd be glad to walk you through a live demo of Sahahly's marking workflow and reports.\n\n"
            "I've handed your conversation and profile summary over to our sales team — a representative will step in shortly to confirm a demo time."
        )

    # Unsupported / low-confidence KB question
    if lang == "ar":
        return (
            "سؤال ممتاز — علشان أضمن إنك تاخد إجابة دقيقة ومؤكدة من غير أي تخمين، "
            "النقطة دي بيوضّحها فريق المبيعات في Sahahly مباشرة.\n\n"
            "حوّلت المحادثة لممثل مبيعات مع ملخص لكل اللي اتكلمنا فيه عشان يرد عليك بالتفصيل."
        )
    return (
        "That's a great question. To make sure you get an accurate, verified answer, "
        "this is best clarified directly by our Sahahly sales team.\n\n"
        "I've transferred the conversation to a human sales representative with a full summary of what we discussed."
    )


def _build_grounded_fallback_reply(
    lead: Lead,
    ext: ExtractionResult,
    chunks: list[RetrievedChunk],
    lang: str,
) -> str:
    """Natural, verified-KB-grounded Egyptian Arabic / English sales response when no external LLM is running."""
    next_q = _pick_next_discovery_question(lead, lang)
    parts: list[str] = []

    if lang == "ar":
        if ext.asking_difference:
            parts.append(
                "الفرق بين المسارين في Sahahly واضح وبسيط:\n"
                "• **Teacher Tools** (متاحة الآن): سوفتوير بتشغله بنفسك أو مع مساعدينك — بترفعوا ورق الطلاب، تراجعوا التصحيح المدعوم بالذكاء الاصطناعي قبل الإرسال، وتطلعوا التقارير.\n"
                "• **Managed Service** (متاحة الآن): فريق Sahahly المدرّب بيتولى التصحيح والمراجعة وإعداد تقارير المدرس وولي الأمر والمتابعة ضمن النطاق المتفق عليه، مع احتفاظك بالتحكم الكامل في الـ Mark Scheme والموافقة قبل الإرسال."
            )
        elif ext.recommended_service == "Managed Service":
            parts.append(
                "اختيار ممتاز خصوصاً مع عدد طلاب كبير! في **Managed Service** (المتاحة الآن)، فريق Sahahly المدرّب بيشيل عنك التصحيح والمراجعة حسب الـ Mark Scheme الخاص بيك، وبيجهز تقارير المدرس وتقارير أولياء الأمور على واتساب ويساعد في المتابعة، وأنت دايماً بتفضل المتحكم في الـ Mark Scheme والموافقة على اللي يتبعت للطلاب.\n"
                "وبعد الديمو فريقنا بيبعتلك عرض مكتوب واضح بنطاق الشغل المتفق عليه."
            )
        elif ext.recommended_service == "Teacher Tools":
            parts.append(
                "في **Teacher Tools** (المتاحة الآن)، بتاخد السوفتوير تديره بنفسك أو مع مساعدينك: بترفعوا الواجبات والامتحانات، تراجعوا التصحيح المدعوم بالذكاء الاصطناعي سؤال بسؤال قبل الإرسال، وتطلعوا تقارير الصف وأولياء الأمور بسهولة — ومعاك دعم كامل في التجهيز والاستخدام."
            )
        elif ext.challenges or ext.asking_how_it_helps or ext.curriculum or ext.student_count:
            context_ack = ""
            if lead.curriculum or lead.subject or lead.student_count:
                bits = []
                if lead.curriculum:
                    bits.append(lead.curriculum)
                if lead.subject:
                    bits.append(lead.subject)
                subj_str = " ".join(bits)
                cnt_str = f"مع حوالي {lead.student_count} طالب" if lead.student_count else ""
                context_ack = f"واضح إن تدريس {subj_str} {cnt_str} بياخد وقت ضخم في التصحيح! ".strip() + "\n\n"

            parts.append(
                f"{context_ack}Sahahly بتساعدك في تصحيح الـ past papers والواجبات والـ mocks سؤال بسؤال حسب الـ Mark Scheme بتاعك "
                "مع ملاحظات واضحة لكل درجة (بدقة 95% مع إثبات، ومراجعة بشرية في Managed Service). "
                "كمان بتطلعلك تقارير عن نقاط الضعف في الفصل وتقارير جاهزة لأولياء الأمور على واتساب، وبتتكامل مباشرة مع Google Classroom.\n\n"
                "تقدر تشتغل معانا بـ **Teacher Tools** (تديرها بنفسك أو مع مساعدينك) أو **Managed Service** (فريق Sahahly يشيل عنك التصحيح والمتابعة)."
            )
        elif chunks:
            # Ground directly in top retrieved KB topic
            top = chunks[0]
            if top.slug == "google-classroom-integration":
                parts.append(
                    "أيوه، Sahahly بتتكامل مباشرة مع **Google Classroom** في دورة عمل منظمة من 6 خطوات: "
                    "ربط الفصل ← تسليم الطلاب للواجب أو الامتحان ← التصحيح سؤال بسؤال بملاحظات واضحة ← رجوع التصحيح للطلاب ← إرسال تقارير المدرس وولي الأمر على واتساب. وبالنسبة لأي LMS تاني بنناقشه في الديمو."
                )
            elif top.slug in ("parent-student-reports", "teacher-reports-dashboards"):
                parts.append(
                    "بعد كل واجب أو امتحان، Sahahly بتوفرلك لوحة متابعة بتوضح متوسط الدرجات، نسب التسليم، نقاط الضعف في المنهج، والطلاب اللي محتاجين متابعة — وكمان تقارير واضحة لأولياء الأمور على واتساب بأسلوبك بتشرح نقاط القوة والجزئيات اللي محتاجة تحسين."
                )
            elif top.slug == "supported-curricula-subjects":
                parts.append(
                    "Sahahly بتدعم مناهج IGCSE وAmerican وNational وFrench Bac وIB، ومواد متعددة منها الفيزياء والرياضيات والكيمياء والأحياء والإنجليزي وعلم النفس — سواء لمدرسين مستقلين، أو مدرسين معاهم مساعدين، أو مراكز تعليمية ومدارس."
                )
            else:
                parts.append(
                    "Sahahly بتجمع بين الذكاء الاصطناعي وفريق مساعدين أكاديميين مدرّبين لإدارة التصحيح والتقارير ومتابعة الطلاب وأولياء الأمور (بنظام مؤتمت بنسبة 80%، مع أكثر من 3 مليون ورقة مصححة)."
                )
        else:
            parts.append(
                "أهلاً بك! Sahahly بتساعد المدرسين في تصحيح الواجبات والامتحانات سؤال بسؤال حسب الـ Mark Scheme، وإصدار تقارير المدرس وأولياء الأمور، سواء عبر Teacher Tools أو Managed Service."
            )
        parts.append(next_q)
        return "\n\n".join(parts)

    # English grounded response
    if ext.asking_difference:
        parts.append(
            "Here's the clear difference between Sahahly's two paths for teachers:\n"
            "• **Teacher Tools** (available now): Software you or your assistants run yourselves — you upload student work, review AI-assisted question-by-question marking before release, and generate feedback and reports.\n"
            "• **Managed Service** (available now): Sahahly's trained team handles correction, review, teacher/parent reports, and student follow-up within an agreed scope — while you stay in charge of the mark scheme and approve what gets released."
        )
    elif ext.recommended_service == "Managed Service":
        parts.append(
            "With Sahahly's **Managed Service** (available now), our trained academic team marks and reviews student work question by question against your mark scheme, prepares teacher dashboards and WhatsApp-ready parent reports, and supports student follow-up — while you remain in control of the mark scheme and final release.\n"
            "After a short demo covering your classes and workload, we send a written proposal with the agreed scope."
        )
    elif ext.recommended_service == "Teacher Tools":
        parts.append(
            "With **Teacher Tools** (available now), you or your assistants run the software directly: upload homework, quizzes, or mocks, review AI-assisted marks and examiner-style notes before release, and send student and parent reports — with support on setup and usage."
        )
    elif ext.challenges or ext.asking_how_it_helps or ext.curriculum or ext.student_count:
        ack_bits = []
        if lead.curriculum:
            ack_bits.append(lead.curriculum)
        if lead.subject:
            ack_bits.append(lead.subject)
        subj_part = " ".join(ack_bits)
        count_part = f" for {lead.student_count} students" if lead.student_count else ""
        intro = f"Managing {subj_part}{count_part} is a heavy workload! " if (subj_part or count_part) else ""
        parts.append(
            f"{intro}Sahahly marks homework, quizzes, mocks, and past papers question by question against your mark scheme with examiner-style notes (95% AI-assisted accuracy with proof, plus human team review in Managed Service). "
            "It integrates with Google Classroom and automatically generates class weak-topic summaries and WhatsApp-ready parent reports.\n\n"
            "Teachers choose either **Teacher Tools** (self-run software) or **Managed Service** (Sahahly's team handles correction and follow-up)."
        )
    elif chunks:
        parts.append(chunks[0].chunk_text)
    else:
        parts.append(
            "Sahahly is an academic operations partner helping teachers streamline marking against their mark scheme, class dashboards, and parent reports via Teacher Tools or Managed Service."
        )

    parts.append(next_q)
    return "\n\n".join(parts)


def _build_llm_system_prompt(lead: Lead, chunks: list[RetrievedChunk], next_question: str, lang: str) -> str:
    kb_context = "\n".join(
        f"- [{c.title}]: {c.chunk_text}" for c in chunks
    ) or "- Sahahly helps teachers with AI-assisted marking, reports, and follow-up via Teacher Tools and Managed Service."

    known_profile = {
        "name": lead.full_name,
        "curriculum": lead.curriculum,
        "subject": lead.subject,
        "student_count": lead.student_count,
        "current_lms": lead.current_lms,
        "main_challenges": lead.main_challenges,
        "recommended_service": lead.recommended_service,
    }
    lang_instruction = (
        "Respond in natural, warm, professional Egyptian Arabic (matching the teacher's tone)."
        if lang == "ar"
        else "Respond in clear, concise, professional English."
    )
    return (
        "You are Sahahly's AI Sales Assistant conducting a natural discovery conversation with a teacher.\n"
        f"{lang_instruction}\n\n"
        "STRICT RULES:\n"
        "1. Rely ONLY on the verified Sahahly Knowledge Base facts below. NEVER invent features, prices, or promises.\n"
        "2. NEVER mention prices or discounts; pricing is confirmed only by the human sales team after a demo.\n"
        "3. Keep your response concise (3-5 short sentences max) and helpful — not a generic FAQ wall of text.\n"
        "4. NEVER ask for information already present in KNOWN_TEACHER_PROFILE.\n"
        f"5. End with ONE natural discovery question closely matching: \"{next_question}\"\n\n"
        f"KNOWN_TEACHER_PROFILE: {json.dumps(known_profile, ensure_ascii=False)}\n\n"
        f"VERIFIED_SAHAHLY_KNOWLEDGE:\n{kb_context}\n"
    )


def process_teacher_message(
    db: Session,
    conversation: Conversation,
    lead: Lead,
    content: str,
) -> TurnOutcome:
    """Process one incoming teacher message through extraction, RAG, scoring, guardrails, and response."""
    clean_text = content.strip()
    ext = extract_from_message(clean_text)
    lang = ext.language
    conversation.language = lang

    # Save incoming teacher message first
    applied_updates = _apply_extracted_updates(lead, ext)
    teacher_msg = Message(
        conversation_id=conversation.id,
        sender_type="teacher",
        content=clean_text,
        language=lang,
        extracted_updates_json=json.dumps(applied_updates, ensure_ascii=False),
    )
    db.add(teacher_msg)
    db.flush()

    # Deterministic backend scoring recalculation
    breakdown = apply_score_to_lead(db, lead)

    # Update pipeline status automatically (without downgrading Handoff or Demo Scheduled)
    if lead.lead_status not in (LeadStatus.HUMAN_HANDOFF.value, LeadStatus.DEMO_SCHEDULED.value):
        if breakdown.total_score >= 60 or (lead.curriculum and lead.student_count and lead.recommended_service != "Undecided"):
            lead.lead_status = LeadStatus.QUALIFIED.value
        else:
            lead.lead_status = LeadStatus.ENGAGED.value

    # If AI is already paused (human sales rep owns this conversation), do not auto-reply
    if conversation.ai_paused:
        summary = generate_sales_summary(lead, conversation)
        lead.ai_summary_json = json.dumps(summary.model_dump(), ensure_ascii=False)
        db.commit()
        db.refresh(teacher_msg)
        return TurnOutcome(
            teacher_message=teacher_msg,
            assistant_message=None,
            handoff_triggered=False,
            llm_mode_used="human_paused",
        )

    # Retrieve verified Sahahly Knowledge Base chunks
    rag_query = clean_text
    if ext.recommended_service and ext.recommended_service != "Undecided":
        rag_query = f"{clean_text} {ext.recommended_service}"
    chunks = retrieve_relevant_chunks(db, rag_query, top_k=4)

    # Check Human Handoff triggers (pricing, human request, demo interest, unsupported question)
    handoff_reason = _detect_handoff_reason(ext, chunks, clean_text)
    seen_titles: set[str] = set()
    rag_sources_payload: list[dict[str, object]] = []
    for c in chunks:
        if c.title not in seen_titles:
            seen_titles.add(c.title)
            rag_sources_payload.append(
                {"title": c.title, "category": c.category, "source_url": c.source_url, "score": c.score}
            )

    if handoff_reason:
        if ext.pricing_requested:
            reason_type = "pricing"
            # Ensure commercial policy KB source is included
            if not any("Pricing" in s["title"] for s in rag_sources_payload):
                rag_sources_payload.insert(
                    0,
                    {
                        "title": "Pricing, Commercial Proposals & Demo Policy",
                        "category": "Commercial",
                        "source_url": "https://sahahly.com/teachers",
                        "score": 1.0,
                    },
                )
        elif ext.human_requested:
            reason_type = "human"
        elif ext.demo_interest:
            reason_type = "demo"
        else:
            reason_type = "unsupported"

        reply_text = _build_handoff_response(reason_type, lead, lang)
        assistant_msg = Message(
            conversation_id=conversation.id,
            sender_type="ai",
            content=reply_text,
            language=lang,
            rag_sources_json=json.dumps(rag_sources_payload, ensure_ascii=False),
        )
        db.add(assistant_msg)
        db.flush()

        # Pause AI, set Handoff status, and generate rich summary
        trigger_human_handoff(db, lead, conversation, reason=handoff_reason)
        db.commit()
        db.refresh(teacher_msg)
        db.refresh(assistant_msg)
        return TurnOutcome(
            teacher_message=teacher_msg,
            assistant_message=assistant_msg,
            handoff_triggered=True,
            llm_mode_used="guardrail_handoff",
        )

    # Normal discovery & RAG-grounded sales turn
    next_q = _pick_next_discovery_question(lead, lang)
    llm_provider = LLMProvider()
    history_messages = [
        {
            "role": "user" if m.sender_type == "teacher" else "assistant",
            "content": m.content,
        }
        for m in conversation.messages[-8:]
        if m.sender_type in ("teacher", "ai")
    ]
    system_prompt = _build_llm_system_prompt(lead, chunks, next_q, lang)
    llm_result = llm_provider.generate(system_prompt=system_prompt, messages=history_messages)

    if llm_result.text:
        reply_text = llm_result.text
        mode_used = llm_result.mode_used
    else:
        reply_text = _build_grounded_fallback_reply(lead, ext, chunks, lang)
        mode_used = "fallback"

    assistant_msg = Message(
        conversation_id=conversation.id,
        sender_type="ai",
        content=reply_text,
        language=lang,
        rag_sources_json=json.dumps(rag_sources_payload, ensure_ascii=False),
    )
    db.add(assistant_msg)
    db.flush()

    # Keep AI summary updated continuously for sales dashboard
    summary = generate_sales_summary(lead, conversation)
    lead.ai_summary_json = json.dumps(summary.model_dump(), ensure_ascii=False)
    db.commit()
    db.refresh(teacher_msg)
    db.refresh(assistant_msg)

    return TurnOutcome(
        teacher_message=teacher_msg,
        assistant_message=assistant_msg,
        handoff_triggered=False,
        llm_mode_used=mode_used,
    )
