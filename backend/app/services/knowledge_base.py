"""Verified Sahahly Knowledge Base and lightweight modular RAG retrieval.

All built-in knowledge documents are strictly grounded in officially published
information from https://sahahly.com/ and https://sahahly.com/teachers.
No unverified features, prices, or promises are included.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from sqlalchemy.orm import Session

from app.models import KnowledgeDocument


VERIFIED_KNOWLEDGE_DOCUMENTS: list[dict[str, str]] = [
    {
        "slug": "about-sahahly",
        "title": "About Sahahly — 360° Academic Operations Partner",
        "category": "Overview",
        "source_url": "https://sahahly.com/",
        "keywords": "sahahly about overview operations assistants ai automation teachers schools",
        "content": (
            "Sahahly is a 360-degree academic operations partner for teachers and schools. "
            "Sahahly combines trained academic assistants (a dedicated team of 100 assistants), AI, and automation "
            "to manage correction, reports, student follow-up, parent communication, dashboards, and integrations "
            "with an 80% automated workflow. "
            "As of October 2026, Sahahly supports 75+ teachers, 5 schools, 50,000+ students and parents, "
            "has corrected 3,000,000+ papers across 5 countries, and brings 6+ years of teaching operations experience. "
            "Core promise: You teach — Sahahly runs everything around it."
        ),
    },
    {
        "slug": "teacher-tools",
        "title": "Teacher Tools — Self-Managed Software Workflow",
        "category": "Services",
        "source_url": "https://sahahly.com/teachers",
        "keywords": "teacher tools software self run assistants upload review release reports",
        "content": (
            "Teacher Tools is available now for independent teachers and teachers with their own assistants. "
            "Tagline: Your classes. Your control. "
            "Teacher Tools is software you run yourself to support correction, feedback, and reporting. "
            "You or your assistants upload student work, review AI-assisted marking results before release, "
            "and generate and send feedback and reports. "
            "Your own assistants can work inside the workflow with their own roles and review steps. "
            "Support covers setup and using the software. Next step to get started: Book a demo."
        ),
    },
    {
        "slug": "managed-service",
        "title": "Managed Service — Full Operational Support by Sahahly Team",
        "category": "Services",
        "source_url": "https://sahahly.com/teachers",
        "keywords": "managed service team correction review follow-up reports scope proposal",
        "content": (
            "Managed Service is available now for teachers who want to focus on teaching while Sahahly's team "
            "runs the operational follow-up. Tagline: Teach. We'll support the follow-up. "
            "With Managed Service, Sahahly's trained team corrects and reviews student work within an agreed scope, "
            "prepares teacher and parent reports, and supports student follow-up. "
            "The teacher stays in full control of the mark scheme and approves what gets released. "
            "To start with Managed Service, book a demo where the team reviews your classes, subjects, and workload "
            "and then sends a written proposal with the agreed scope."
        ),
    },
    {
        "slug": "marking-correction-workflows",
        "title": "Marking & Correction Workflows (Quizzes, Homework, Mocks, Past Papers)",
        "category": "Workflows",
        "source_url": "https://sahahly.com/teachers",
        "keywords": "marking correction past papers homework quizzes mocks mark scheme examiner notes accuracy",
        "content": (
            "Sahahly marks quizzes, homework, mocks, and exam papers question by question against the teacher's "
            "mark scheme, providing examiner-style notes explaining the reason for every mark rather than just a score. "
            "AI-assisted marking achieves 95% accuracy with proof, paired with human review before results are released "
            "in the Managed Service (or teacher/assistant review in Teacher Tools). "
            "Students receive detailed feedback per question along with a summary of what they need to work on, "
            "and teachers can easily edit corrected PDFs or ask their AI agent about any detail."
        ),
    },
    {
        "slug": "teacher-reports-dashboards",
        "title": "Teacher Reports, Class Dashboards & AI Teacher Assistant",
        "category": "Reporting",
        "source_url": "https://sahahly.com/teachers",
        "keywords": "teacher reports dashboard class averages weak topics at risk next lesson plan ai assistant",
        "content": (
            "After every assignment, Sahahly gives teachers clear class dashboards and actionable reports showing "
            "class averages, submission rates, weak topics/topic mastery, students at risk who need follow-up, "
            "and a concise next-lesson plan. "
            "Instead of digging through spreadsheets, teachers see who is missing work and which topics need re-teaching. "
            "Sahahly also includes an AI Teacher Assistant that lets teachers give plain-language instructions "
            "for marking, parent reports, identifying struggling students, or creating homework/exams — "
            "always displaying a plan and asking for approval before sending messages or changing accounts."
        ),
    },
    {
        "slug": "parent-student-reports",
        "title": "Parent & Student Reports via WhatsApp",
        "category": "Reporting",
        "source_url": "https://sahahly.com/teachers",
        "keywords": "parent reports student feedback whatsapp monthly report strengths areas improvement",
        "content": (
            "Sahahly generates clear student and parent reports — including per-assignment feedback and monthly "
            "parent reports — formatted cleanly for WhatsApp in a tone that sounds like the teacher. "
            "Each parent report includes submission status, grade, overall performance summary, student strengths, "
            "specific question-level areas for improvement, submission notes, and recommended next actions. "
            "This keeps parents informed without requiring long manual phone calls."
        ),
    },
    {
        "slug": "supported-curricula-subjects",
        "title": "Supported Curricula, Subjects & Working Models",
        "category": "Curricula",
        "source_url": "https://sahahly.com/teachers",
        "keywords": "curricula igcse american national french bac ib subjects maths physics biology chemistry english psychology",
        "content": (
            "Sahahly officially supports teachers across IGCSE, American, National, French Bac, and IB curricula. "
            "Demonstrated subjects on the platform include Mathematics, Physics, Biology, Chemistry, English, and Psychology. "
            "Sahahly works with independent teachers, teachers who already have assistants, and education centers or schools. "
            "Partner education centers include OG Hub, 51 Campus, Dynamic Center Kuwait, Centre IG Qatar, and Ignite Academy in KSA."
        ),
    },
    {
        "slug": "google-classroom-integration",
        "title": "Google Classroom & LMS Integration — 6-Step Automated Loop",
        "category": "Integrations",
        "source_url": "https://sahahly.com/",
        "keywords": "google classroom lms integration workflow loop submit automated",
        "content": (
            "Sahahly integrates directly with Google Classroom; other LMS platforms are discussed during the demo. "
            "The connected 6-step loop works as follows: "
            "1) Integrate Google Classroom or your LMS. "
            "2) Students submit homework or exams. "
            "3) Assignments are corrected with detailed question-level feedback (95% accuracy with proof). "
            "4) Corrected assignments are returned with grades and improvement summaries. "
            "5) Student, parent, teacher, and school reports are sent via WhatsApp. "
            "6) Teachers can ask their AI agent about any detail or edit corrected PDFs."
        ),
    },
    {
        "slug": "pricing-demo-commercial-policy",
        "title": "Pricing, Commercial Proposals & Demo Policy",
        "category": "Commercial",
        "source_url": "https://sahahly.com/teachers",
        "keywords": "pricing price cost fees discount package demo proposal sales team",
        "content": (
            "Sahahly does not publish fixed public prices. Pricing depends on the teacher's number of students "
            "and the level of support chosen (Teacher Tools vs Managed Service). "
            "Exact pricing, scope, and any commercial terms are confirmed exclusively by the Sahahly human sales team "
            "in a written proposal after understanding the teacher's classes and conducting a demo. "
            "The AI assistant must never invent prices, promise discounts, or make commercial commitments."
        ),
    },
]

# Bilingual concept expansion so Arabic questions accurately retrieve verified English KB chunks
BILINGUAL_SYNONYMS: dict[str, list[str]] = {
    "تصحيح": ["marking", "correction", "corrected", "mark", "scheme"],
    "بصحح": ["marking", "correction"],
    "التصحيح": ["marking", "correction"],
    "past": ["past", "papers", "mocks", "marking", "correction"],
    "papers": ["papers", "marking", "correction", "mocks"],
    "ورق": ["papers", "marking", "correction"],
    "امتحان": ["exam", "mocks", "quizzes", "marking"],
    "امتحانات": ["exams", "mocks", "quizzes", "marking"],
    "واجب": ["homework", "assignments", "marking"],
    "واجبات": ["homework", "assignments", "marking"],
    "وقت": ["automated", "workflow", "managed", "service", "marking"],
    "مجهود": ["managed", "service", "team", "assistants"],
    "تقارير": ["reports", "dashboard", "parent", "teacher"],
    "تقرير": ["report", "reports", "parent", "teacher"],
    "ولي": ["parent", "reports", "whatsapp"],
    "اولياء": ["parent", "reports", "whatsapp"],
    "الامور": ["parent", "reports", "whatsapp"],
    "واتساب": ["whatsapp", "parent", "reports"],
    "سعر": ["pricing", "price", "cost", "proposal", "demo"],
    "اسعار": ["pricing", "price", "cost", "proposal", "demo"],
    "الاسعار": ["pricing", "price", "cost", "proposal", "demo"],
    "تكلفه": ["pricing", "cost", "proposal"],
    "بكام": ["pricing", "cost", "proposal"],
    "خصم": ["pricing", "discount", "commercial", "sales"],
    "ادوات": ["teacher", "tools", "software"],
    "تولز": ["teacher", "tools", "software"],
    "خدمه": ["managed", "service", "team"],
    "مانجد": ["managed", "service", "team"],
    "فريق": ["managed", "service", "team", "assistants"],
    "مساعدين": ["assistants", "managed", "service", "teacher", "tools"],
    "جوجل": ["google", "classroom", "lms", "integration"],
    "كلاس": ["classroom", "google", "lms"],
    "كلاسروم": ["classroom", "google", "lms"],
    "منهج": ["curricula", "igcse", "american", "national", "ib", "french"],
    "مناهج": ["curricula", "igcse", "american", "national", "ib", "french"],
    "فيزياء": ["physics", "igcse", "subjects"],
    "فيزيا": ["physics", "igcse", "subjects"],
    "ماث": ["maths", "mathematics", "subjects"],
    "رياضيات": ["maths", "mathematics", "subjects"],
    "كيمياء": ["chemistry", "subjects"],
    "احياء": ["biology", "subjects"],
    "انجليزي": ["english", "subjects"],
    "ديمو": ["demo", "proposal", "sales"],
    "اجتماع": ["demo", "sales", "proposal"],
    "مكالمه": ["demo", "sales"],
    "ممثل": ["sales", "team", "demo"],
    "مبيعات": ["sales", "team", "demo"],
    "ساهلي": ["sahahly", "overview", "operations"],
    "صححلي": ["sahahly", "overview", "operations"],
}


def normalize_text(text: str) -> str:
    """Normalize English and Arabic text for reliable lightweight matching."""
    text = text.lower()
    # Remove Arabic diacritics
    text = re.sub(r"[\u064B-\u0652\u0670]", "", text)
    # Normalize common Arabic character variants
    text = (
        text.replace("أ", "ا")
        .replace("إ", "ا")
        .replace("آ", "ا")
        .replace("ة", "ه")
        .replace("ى", "ي")
        .replace("ئ", "ي")
        .replace("ؤ", "و")
    )
    return text


def tokenize(text: str, expand_synonyms: bool = False) -> list[str]:
    norm = normalize_text(text)
    raw_tokens = re.findall(r"[a-z0-9\u0600-\u06FF]+", norm)
    tokens: list[str] = []
    for tok in raw_tokens:
        if len(tok) < 2 and not tok.isdigit():
            continue
        tokens.append(tok)
        if expand_synonyms:
            # Strip Arabic definite article "ال" for lookup
            stripped = tok[2:] if tok.startswith("ال") and len(tok) > 3 else tok
            for key in (tok, stripped):
                if key in BILINGUAL_SYNONYMS:
                    tokens.extend(BILINGUAL_SYNONYMS[key])
    return tokens


def chunk_document(content: str, max_chars: int = 380) -> list[str]:
    """Split a knowledge document into sentence-aligned chunks."""
    sentences = re.split(r"(?<=[.!?؟])\s+", content.strip())
    chunks: list[str] = []
    current = ""
    for sentence in sentences:
        if not sentence:
            continue
        if len(current) + len(sentence) + 1 <= max_chars:
            current = f"{current} {sentence}".strip()
        else:
            if current:
                chunks.append(current)
            current = sentence
    if current:
        chunks.append(current)
    return chunks or [content.strip()]


@dataclass
class RetrievedChunk:
    doc_id: int
    slug: str
    title: str
    category: str
    source_url: str
    chunk_text: str
    score: float


def seed_knowledge_base(db: Session) -> None:
    """Ensure all verified Sahahly KB documents exist in the database."""
    existing_slugs = {
        row[0] for row in db.query(KnowledgeDocument.slug).all()
    }
    added = False
    for doc in VERIFIED_KNOWLEDGE_DOCUMENTS:
        if doc["slug"] not in existing_slugs:
            db.add(
                KnowledgeDocument(
                    slug=doc["slug"],
                    title=doc["title"],
                    category=doc["category"],
                    source_url=doc["source_url"],
                    content=doc["content"],
                    keywords=doc["keywords"],
                    verified=True,
                )
            )
            added = True
    if added:
        db.commit()


def retrieve_relevant_chunks(
    db: Session,
    query: str,
    top_k: int = 4,
    min_score: float = 0.08,
) -> list[RetrievedChunk]:
    """Modular TF-IDF-style bilingual retriever over chunked Knowledge Base documents."""
    docs = db.query(KnowledgeDocument).filter(KnowledgeDocument.verified.is_(True)).all()
    if not docs or not query.strip():
        return []

    query_tokens = tokenize(query, expand_synonyms=True)
    if not query_tokens:
        return []

    chunk_records: list[tuple[KnowledgeDocument, str, list[str]]] = []
    doc_freq: dict[str, int] = {}

    for doc in docs:
        chunks = chunk_document(doc.content)
        title_kw_tokens = tokenize(f"{doc.title} {doc.category} {doc.keywords}", expand_synonyms=False)
        for ch in chunks:
            ch_tokens = tokenize(ch, expand_synonyms=False) + title_kw_tokens
            chunk_records.append((doc, ch, ch_tokens))
            for tok in set(ch_tokens):
                doc_freq[tok] = doc_freq.get(tok, 0) + 1

    total_chunks = max(len(chunk_records), 1)
    unique_query_tokens = set(query_tokens)

    scored: list[RetrievedChunk] = []
    for doc, chunk_text, ch_tokens in chunk_records:
        if not ch_tokens:
            continue
        tf_counts: dict[str, int] = {}
        for tok in ch_tokens:
            tf_counts[tok] = tf_counts.get(tok, 0) + 1

        raw_score = 0.0
        matched = 0
        for q_tok in unique_query_tokens:
            if q_tok in tf_counts:
                matched += 1
                tf = 1.0 + math.log(tf_counts[q_tok])
                idf = math.log((total_chunks + 1) / (doc_freq.get(q_tok, 0) + 1)) + 1.0
                raw_score += tf * idf

        if matched == 0:
            continue

        # Normalize score into an intuitive 0..1 range
        norm_score = min(1.0, raw_score / (len(unique_query_tokens) * 2.2 + 2.5))
        if norm_score >= min_score:
            scored.append(
                RetrievedChunk(
                    doc_id=doc.id,
                    slug=doc.slug,
                    title=doc.title,
                    category=doc.category,
                    source_url=doc.source_url,
                    chunk_text=chunk_text,
                    score=round(norm_score, 3),
                )
            )

    scored.sort(key=lambda item: item.score, reverse=True)

    # Deduplicate by document slug while keeping best chunks
    results: list[RetrievedChunk] = []
    per_doc_count: dict[str, int] = {}
    for item in scored:
        if per_doc_count.get(item.slug, 0) >= 2:
            continue
        results.append(item)
        per_doc_count[item.slug] = per_doc_count.get(item.slug, 0) + 1
        if len(results) >= top_k:
            break
    return results
