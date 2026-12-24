"""Deterministic, explainable Lead Scoring Engine (0-100).

Scores are strictly calculated by backend business logic using configurable
criteria and thresholds — never invented by the LLM.
"""

from __future__ import annotations

import json
from sqlalchemy.orm import Session

from app.models import Lead, LeadTemperature, ScoringConfig
from app.schemas import ScoreBreakdown, ScoreFactor

SUPPORTED_CURRICULA = {"igcse", "american", "national", "french bac", "ib"}


def get_or_create_scoring_config(db: Session) -> ScoringConfig:
    config = db.query(ScoringConfig).first()
    if not config:
        config = ScoringConfig(
            hot_threshold=70,
            warm_threshold=40,
            weight_business_need=20,
            weight_student_count=25,
            weight_buying_intent=20,
            weight_urgency=10,
            weight_service_fit=15,
            weight_demo_interest=10,
        )
        db.add(config)
        db.commit()
        db.refresh(config)
    return config


def calculate_lead_score(lead: Lead, config: ScoringConfig) -> ScoreBreakdown:
    """Deterministically score a lead from 0 to 100 with transparent factor breakdown."""
    factors: list[ScoreFactor] = []

    # 1. Business Need / Pain Point
    max_need = config.weight_business_need
    challenges_text = (lead.main_challenges or "").lower()
    if any(k in challenges_text for k in ("past paper", "marking", "grading", "correction", "time", "تصحيح", "ورق", "ضغط")):
        need_pts = max_need
        need_reason = "Clear high-effort marking/correction pain point aligned with Sahahly's core workflow."
    elif challenges_text.strip():
        need_pts = round(max_need * 0.65)
        need_reason = "Stated teaching operations challenge (reporting, homework, or follow-up)."
    else:
        need_pts = 0
        need_reason = "No specific operational challenge captured yet."
    factors.append(ScoreFactor(factor="Business Need", points=need_pts, max_points=max_need, reason=need_reason))

    # 2. Number of Students
    max_students = config.weight_student_count
    sc = lead.student_count
    if sc is None or sc <= 0:
        student_pts = 0
        student_reason = "Student count not yet provided."
    elif sc >= 200:
        student_pts = max_students
        student_reason = f"High student volume ({sc} students — 200+ tier, strong operational ROI)."
    elif sc >= 101:
        student_pts = round(max_students * 0.80)
        student_reason = f"Substantial student volume ({sc} students — 101–200 tier)."
    elif sc >= 51:
        student_pts = round(max_students * 0.56)
        student_reason = f"Mid-sized student base ({sc} students — 51–100 tier)."
    elif sc >= 25:
        student_pts = round(max_students * 0.32)
        student_reason = f"Growing student base ({sc} students — 25–50 tier)."
    else:
        student_pts = round(max_students * 0.16)
        student_reason = f"Small class size ({sc} students — under 25 tier)."
    factors.append(
        ScoreFactor(factor="Number of Students", points=student_pts, max_points=max_students, reason=student_reason)
    )

    # 3. Buying Intent
    max_intent = config.weight_buying_intent
    intent = (lead.buying_intent_level or "none").lower()
    if lead.pricing_requested or lead.human_requested or intent == "high":
        intent_pts = max_intent
        intent_reason = "High buying intent (asked about pricing, demo, or speaking with sales)."
    elif intent == "medium":
        intent_pts = round(max_intent * 0.65)
        intent_reason = "Medium buying intent (expressed interest in a specific Sahahly service)."
    elif intent == "low":
        intent_pts = round(max_intent * 0.30)
        intent_reason = "Early exploratory interest in how Sahahly works."
    else:
        intent_pts = 0
        intent_reason = "No active buying intent detected yet."
    factors.append(ScoreFactor(factor="Buying Intent", points=intent_pts, max_points=max_intent, reason=intent_reason))

    # 4. Urgency
    max_urgency = config.weight_urgency
    urgency = (lead.urgency_level or "none").lower()
    if urgency == "high":
        urgency_pts = max_urgency
        urgency_reason = "High urgency (active workload pain or immediate need mentioned)."
    elif urgency == "medium":
        urgency_pts = round(max_urgency * 0.50)
        urgency_reason = "Moderate urgency based on current class workload."
    else:
        urgency_pts = 0
        urgency_reason = "No immediate timeline or urgency indicated."
    factors.append(ScoreFactor(factor="Urgency", points=urgency_pts, max_points=max_urgency, reason=urgency_reason))

    # 5. Service Fit (Curriculum + LMS + Service clarity)
    max_fit = config.weight_service_fit
    fit_ratio = 0.0
    fit_notes: list[str] = []
    if (lead.curriculum or "").strip().lower() in SUPPORTED_CURRICULA:
        fit_ratio += 0.40
        fit_notes.append(f"supported curriculum ({lead.curriculum})")
    elif (lead.curriculum or "").strip():
        fit_ratio += 0.20
        fit_notes.append(f"curriculum ({lead.curriculum})")

    if lead.recommended_service in ("Managed Service", "Teacher Tools", "Both"):
        fit_ratio += 0.35
        fit_notes.append(f"clear interest in {lead.recommended_service}")

    if lead.current_lms:
        if "google classroom" in lead.current_lms.lower():
            fit_ratio += 0.25
            fit_notes.append("uses Google Classroom (direct integration)")
        else:
            fit_ratio += 0.15
            fit_notes.append(f"current workflow: {lead.current_lms}")

    fit_pts = min(max_fit, round(max_fit * fit_ratio))
    fit_reason = ", ".join(fit_notes).capitalize() + "." if fit_notes else "Service fit details not yet collected."
    factors.append(ScoreFactor(factor="Service Fit", points=fit_pts, max_points=max_fit, reason=fit_reason))

    # 6. Demo Interest
    max_demo = config.weight_demo_interest
    if lead.demo_interest or lead.pricing_requested or lead.human_requested:
        demo_pts = max_demo
        demo_reason = "Ready for sales demo / commercial discussion."
    else:
        demo_pts = 0
        demo_reason = "Has not yet requested a demo or sales consultation."
    factors.append(ScoreFactor(factor="Demo Interest", points=demo_pts, max_points=max_demo, reason=demo_reason))

    raw_total = sum(f.points for f in factors)
    max_possible = sum(f.max_points for f in factors)
    total_score = round((raw_total / max_possible) * 100) if max_possible > 0 else 0
    total_score = max(0, min(100, total_score))

    if total_score >= config.hot_threshold:
        classification = LeadTemperature.HOT.value
    elif total_score >= config.warm_threshold:
        classification = LeadTemperature.WARM.value
    else:
        classification = LeadTemperature.COLD.value

    top_contributors = sorted(
        [f for f in factors if f.points > 0],
        key=lambda f: f.points,
        reverse=True,
    )[:3]
    if top_contributors:
        highlights = ", ".join(f"{f.factor} ({f.points}/{f.max_points})" for f in top_contributors)
        explanation = (
            f"Scored {total_score}/100 ({classification} — demo thresholds: Hot ≥{config.hot_threshold}, "
            f"Warm ≥{config.warm_threshold}). Driven mainly by {highlights}."
        )
    else:
        explanation = (
            f"Scored {total_score}/100 ({classification}). More discovery details are needed to qualify this teacher."
        )

    return ScoreBreakdown(
        total_score=total_score,
        classification=classification,
        factors=factors,
        explanation=explanation,
    )


def apply_score_to_lead(db: Session, lead: Lead) -> ScoreBreakdown:
    """Recalculate and persist deterministic score & breakdown on a Lead."""
    config = get_or_create_scoring_config(db)
    breakdown = calculate_lead_score(lead, config)
    lead.lead_score = breakdown.total_score
    lead.lead_temperature = breakdown.classification
    lead.score_breakdown_json = json.dumps(breakdown.model_dump(), ensure_ascii=False)
    return breakdown
