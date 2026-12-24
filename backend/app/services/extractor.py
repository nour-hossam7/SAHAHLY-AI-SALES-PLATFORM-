"""Bilingual (Egyptian Arabic & English) lead information and intent extractor.

Extracts structured teacher attributes, buying signals, objections, and handoff
triggers from each message without relying on unpredictable LLM formatting.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from app.services.knowledge_base import normalize_text


CURRICULUM_PATTERNS: list[tuple[str, list[str]]] = [
    ("IGCSE", [r"\bigcse\b", r"\big\b", r"\bcambridge\b", r"\bedexcel\b", r"اي\s*جي", r"كامبريدج", r"اديكسل"]),
    ("IB", [r"\bib\b", r"international baccalaureate", r"اي\s*بي"]),
    ("American", [r"\bamerican\b", r"\bsat\b", r"\bact\b", r"\best\b", r"\bap\b", r"امريكان", r"امريكي", r"دبلومه"]),
    ("French Bac", [r"french\s*bac", r"\bbac\b", r"بكالوريا\s*فرنسي", r"فرنش"]),
    ("National", [r"\bnational\b", r"ثانويه\s*عامه", r"ثانوي", r"منهج\s*مصري", r"ناشونال", r"حكومي"]),
]

SUBJECT_PATTERNS: list[tuple[str, list[str]]] = [
    ("Physics", [r"\bphysics\b", r"فيزياء", r"فيزيا"]),
    ("Mathematics", [r"\bmath(?:s|ematics)?\b", r"ماث", r"رياضيات", r"رياضه"]),
    ("Chemistry", [r"\bchemistry\b", r"\bchem\b", r"كيمياء", r"كيميا"]),
    ("Biology", [r"\bbiology\b", r"\bbio\b", r"احياء", r"بيولوجي"]),
    ("English", [r"\benglish\b", r"انجليزي", r"انجلش", r"لغه\s*انجليزيه"]),
    ("Psychology", [r"\bpsychology\b", r"علم\s*نفس", r"سيكولوجي"]),
    ("Computer Science", [r"computer\s*science", r"\bict\b", r"\bcs\b", r"كمبيوتر"]),
    ("Arabic", [r"\barabic\b", r"عربي", r"لغه\s*عربيه"]),
    ("Business", [r"\bbusiness\b", r"\beconomics\b", r"بيزنس", r"اقتصاد"]),
    ("Accounting", [r"\baccounting\b", r"محاسبه"]),
]

LMS_PATTERNS: list[tuple[str, list[str]]] = [
    ("Google Classroom", [r"google\s*classroom", r"جوجل\s*كلاس", r"كلاس\s*روم", r"كلاسروم"]),
    ("Moodle", [r"\bmoodle\b", r"مودل"]),
    ("Canvas", [r"\bcanvas\b", r"كانفاس"]),
    ("Microsoft Teams", [r"microsoft\s*teams", r"\bteams\b", r"تيمز"]),
    ("WhatsApp / Manual", [r"whatsapp\s*groups?", r"جروبات\s*واتساب", r"يدوي", r"manual", r"spreadsheets?", r"اكسيل", r"excel"]),
]

CHALLENGE_PATTERNS: list[tuple[str, list[str]]] = [
    ("Marking past papers and exams takes too much time", [r"past\s*papers?", r"تصحيح", r"بصحح", r"marking", r"grading", r"correction", r"ورق", r"امتحانات"]),
    ("Heavy homework and quiz workload", [r"homework", r"quizzes?", r"mocks?", r"واجب", r"واجبات", r"كويز", r"ضغط", r"مجهود"]),
    ("Parent communication and follow-up takes too long", [r"parents?", r"ولي\s*امر", r"اولياء\s*الامور", r"متابعه", r"follow[\s-]?up", r"تقارير"]),
    ("Tracking weak topics and missing submissions", [r"weak\s*topics?", r"missing\s*work", r"at\s*risk", r"غياب", r"مستوي\s*الطلاب", r"نقاط\s*ضعف"]),
]

PRICING_PATTERNS = [
    r"\bpric(?:e|es|ing)\b",
    r"\bcost\b",
    r"\bfees?\b",
    r"\bdiscount\b",
    r"\bpackage\b",
    r"\bsubscription\b",
    r"\bhow\s+much\b",
    r"سعر",
    r"اسعار",
    r"الاسعار",
    r"بكام",
    r"تكلفه",
    r"التكلفه",
    r"اشتراك",
    r"باقات",
    r"خصم",
    r"خصومات",
]

HUMAN_REQUEST_PATTERNS = [
    r"\bhuman\b",
    r"sales\s*(?:rep|team|person|representative|agent)",
    r"talk\s*to\s*(?:someone|a\s*person|sales)",
    r"speak\s*(?:with|to)\s*(?:someone|sales|human)",
    r"call\s*me",
    r"ممثل\s*مبيعات",
    r"حد\s*من\s*المبيعات",
    r"فريق\s*المبيعات",
    r"اكلم\s*حد",
    r"اتكلم\s*مع\s*حد",
    r"شخص\s*حقيقي",
    r"كلموني",
    r"تواصل\s*معايا",
]

DEMO_PATTERNS = [
    r"\bdemo\b",
    r"book\s*a\s*(?:demo|meeting|call)",
    r"schedule\s*a\s*(?:demo|meeting|call)",
    r"see\s*it\s*in\s*action",
    r"ديمو",
    r"عرض\s*تجريبي",
    r"احجز\s*ديمو",
    r"ميتنج",
    r"اجتماع",
    r"ميعاد",
    r"نجرب",
    r"تجربه",
]

URGENCY_HIGH_PATTERNS = [
    r"\burgent\b",
    r"\basap\b",
    r"this\s*week",
    r"next\s*week",
    r"right\s*now",
    r"immediately",
    r"exams?\s*(?:soon|coming|next)",
    r"مضغوط",
    r"مستعجل",
    r"فورا",
    r"الاسبوع\s*ده",
    r"الاسبوع\s*الجاي",
    r"الامتحانات\s*قربت",
    r"محتاج\s*ابدا\s*دلوقتي",
    r"وقت\s*كبير",
    r"بياخد\s*مني\s*وقت",
    r"too\s*much\s*time",
    r"overwhelmed",
]

OBJECTION_PATTERNS: list[tuple[str, list[str]]] = [
    ("Pricing / budget confirmation needed", PRICING_PATTERNS),
    ("Accuracy and quality of AI marking", [r"accura", r"trust", r"دقه", r"دقيق", r"غلط", r"mistakes?", r"مراجعه"]),
    ("Compatibility with existing assistants or workflow", [r"my\s*assistants?", r"مساعدين", r"اسيستنت", r"existing\s*workflow"]),
    ("LMS / Google Classroom compatibility", [r"integrat", r"compatible", r"متوافق", r"تكامل", r"ربط"]),
    ("Time to onboard or setup", [r"setup", r"onboarding", r"تجهيز", r"وقت\s*عشان\s*نبدا"]),
]

UNSUPPORTED_TOPIC_PATTERNS = [
    r"\bapi\s*documentation\b",
    r"\bcustom\s*sla\b",
    r"\bcontract\s*terms\b",
    r"\brefund\s*policy\b",
    r"\bon[\s-]?premise\b",
    r"\bwhite[\s-]?label\b",
    r"\bserver\s*location\b",
    r"عقد\s*سنوي",
    r"استرداد",
    r"سيرفر\s*خاص",
    r"وايت\s*ليبل",
]

ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")


@dataclass
class ExtractionResult:
    language: str = "en"
    curriculum: str | None = None
    subject: str | None = None
    student_count: int | None = None
    current_lms: str | None = None
    challenges: list[str] = field(default_factory=list)
    recommended_service: str | None = None
    pricing_requested: bool = False
    human_requested: bool = False
    demo_interest: bool = False
    urgency_level: str | None = None
    buying_intent_level: str | None = None
    objections: list[str] = field(default_factory=list)
    unsupported_question: bool = False
    asking_difference: bool = False
    asking_how_it_helps: bool = False
    extracted_fields_summary: dict[str, object] = field(default_factory=dict)


def detect_language(text: str) -> str:
    arabic_chars = len(re.findall(r"[\u0600-\u06FF]", text))
    latin_chars = len(re.findall(r"[A-Za-z]", text))
    if arabic_chars >= 3 or (arabic_chars > 0 and arabic_chars >= latin_chars * 0.25):
        return "ar"
    return "en"


def _extract_student_count(text: str) -> int | None:
    converted = text.translate(ARABIC_DIGITS)
    norm = normalize_text(converted)
    patterns = [
        r"(?:حوالي|تقريبا|عندي|معايا|around|about|roughly|approx\.?|nearly|over|more than)?\s*(\d{1,4})\s*\+?\s*(?:students?|pupils?|learners?|طالب|طلاب|طلبه|تلميذ)",
        r"(?:students?|عدد\s*الطلاب|الطلبه)\s*(?:is|are|:|=|حوالي|تقريبا)?\s*(\d{1,4})",
    ]
    for pat in patterns:
        match = re.search(pat, norm)
        if match:
            val = int(match.group(1))
            if 1 <= val <= 10000:
                return val
    # Handle short direct numeric reply like "200" or "حوالي 150"
    short_match = re.fullmatch(r"\s*(?:حوالي|تقريبا|about|around)?\s*(\d{1,4})\s*\+?\s*", norm)
    if short_match:
        val = int(short_match.group(1))
        if 5 <= val <= 5000:
            return val
    return None


def extract_from_message(text: str) -> ExtractionResult:
    """Extract teacher attributes, signals, and triggers from a single message."""
    res = ExtractionResult()
    res.language = detect_language(text)
    norm = normalize_text(text.translate(ARABIC_DIGITS))

    # Curriculum
    for label, patterns in CURRICULUM_PATTERNS:
        if any(re.search(pat, norm) for pat in patterns):
            res.curriculum = label
            res.extracted_fields_summary["curriculum"] = label
            break

    # Subject
    for label, patterns in SUBJECT_PATTERNS:
        if any(re.search(pat, norm) for pat in patterns):
            res.subject = label
            res.extracted_fields_summary["subject"] = label
            break

    # Student count
    count = _extract_student_count(text)
    if count is not None:
        res.student_count = count
        res.extracted_fields_summary["student_count"] = count

    # Current LMS
    for label, patterns in LMS_PATTERNS:
        if any(re.search(pat, norm) for pat in patterns):
            res.current_lms = label
            res.extracted_fields_summary["current_lms"] = label
            break

    # Main challenges
    for label, patterns in CHALLENGE_PATTERNS:
        if any(re.search(pat, norm) for pat in patterns):
            res.challenges.append(label)
    if res.challenges:
        res.extracted_fields_summary["main_challenges"] = "; ".join(res.challenges)

    # Service interest
    wants_managed = bool(re.search(r"managed\s*service|مانجد|خدمه\s*مداره|فريق\s*يصحح|تصححولي|فريق\s*ساهلي|فريقكم", norm))
    wants_tools = bool(re.search(r"teacher\s*tools|ادوات\s*المدرس|السوفتوير|البرنامج\s*بنفسي|تيتشر\s*تولز", norm))
    if wants_managed and wants_tools:
        if re.search(r"difference|compare|فرق|الفرق|مقارنه|versus|\bvs\b", norm):
            res.asking_difference = True
        else:
            res.recommended_service = "Both"
            res.extracted_fields_summary["recommended_service"] = "Both"
    elif wants_managed:
        res.recommended_service = "Managed Service"
        res.extracted_fields_summary["recommended_service"] = "Managed Service"
    elif wants_tools:
        res.recommended_service = "Teacher Tools"
        res.extracted_fields_summary["recommended_service"] = "Teacher Tools"

    if re.search(r"difference|compare|فرق|الفرق|مقارنه|versus|\bvs\b", norm):
        res.asking_difference = True

    if re.search(r"how\s*can\s*sahahly|how\s*does\s*it\s*work|ممكن\s*تساعد|ازاي\s*ساهلي|ازاي\s*sahahly|تساعدني", norm):
        res.asking_how_it_helps = True

    # Pricing, Human, Demo triggers
    if any(re.search(pat, norm) for pat in PRICING_PATTERNS):
        res.pricing_requested = True
        res.extracted_fields_summary["pricing_requested"] = True

    if any(re.search(pat, norm) for pat in HUMAN_REQUEST_PATTERNS):
        res.human_requested = True
        res.extracted_fields_summary["human_requested"] = True

    if any(re.search(pat, norm) for pat in DEMO_PATTERNS):
        res.demo_interest = True
        res.extracted_fields_summary["demo_interest"] = True

    if any(re.search(pat, norm) for pat in UNSUPPORTED_TOPIC_PATTERNS):
        res.unsupported_question = True

    # Urgency
    if any(re.search(pat, norm) for pat in URGENCY_HIGH_PATTERNS):
        res.urgency_level = "high"
    elif res.challenges:
        res.urgency_level = "medium"

    # Buying intent
    if res.pricing_requested or res.demo_interest or res.human_requested:
        res.buying_intent_level = "high"
    elif res.recommended_service or re.search(r"interested|مهتم|عايز\s*اعرف\s*اكتر|tell\s*me\s*more|start|ابدا", norm):
        res.buying_intent_level = "medium"
    elif res.asking_how_it_helps or res.asking_difference or res.challenges:
        res.buying_intent_level = "low"

    # Objections / questions
    for label, patterns in OBJECTION_PATTERNS:
        if any(re.search(pat, norm) for pat in patterns):
            res.objections.append(label)

    return res
