"""AI Admission Assistant: ML admission probability prediction + AI counseling Q&A."""

from __future__ import annotations

from functools import lru_cache
from typing import Any

import joblib
import pandas as pd

from app.config import settings
from app.ml.train_models import ADMISSION_FEATURES, train_all_models
from app.services.llm_service import generate_llm_response

PROGRAMS: dict[str, dict[str, Any]] = {
    "B.Tech AI & Data Science": {
        "competitiveness": 3.0,
        "min_high_school_pct": 80.0,
        "min_entrance": 75.0,
        "annual_fee_usd": 4200,
        "duration": "4 Years",
        "highlights": "Deep Learning, NLP, MLOps, Capstone Industry Labs",
    },
    "B.Tech Computer Science": {
        "competitiveness": 3.0,
        "min_high_school_pct": 78.0,
        "min_entrance": 72.0,
        "annual_fee_usd": 4000,
        "duration": "4 Years",
        "highlights": "Algorithms, Distributed Systems, Full-Stack & Cloud Engineering",
    },
    "B.Tech Information Technology": {
        "competitiveness": 2.0,
        "min_high_school_pct": 70.0,
        "min_entrance": 62.0,
        "annual_fee_usd": 3600,
        "duration": "4 Years",
        "highlights": "Cloud DevOps, Cybersecurity, Enterprise Web Architectures",
    },
    "M.Sc Data Analytics": {
        "competitiveness": 2.0,
        "min_high_school_pct": 75.0,
        "min_entrance": 70.0,
        "annual_fee_usd": 4500,
        "duration": "2 Years",
        "highlights": "Applied Statistics, BI Dashboards, Predictive Modeling",
    },
    "MBA Business Analytics": {
        "competitiveness": 2.0,
        "min_high_school_pct": 72.0,
        "min_entrance": 68.0,
        "annual_fee_usd": 4800,
        "duration": "2 Years",
        "highlights": "Product Strategy, Financial Analytics, Growth Optimization",
    },
}


@lru_cache(maxsize=1)
def _load_admission_model():
    train_all_models(force=False)
    return joblib.load(settings.models_dir / "admission_classifier.joblib")


def evaluate_admission(
    program_applied: str,
    high_school_pct: float,
    entrance_score: float,
    extracurricular_score: float,
    sop_score: float,
    projects_count: int,
) -> dict[str, Any]:
    """Predict admission probability, scholarship tier, and personalized recommendations."""
    prog_info = PROGRAMS.get(program_applied, list(PROGRAMS.values())[0])
    competitiveness = prog_info["competitiveness"]

    model = _load_admission_model()
    X = pd.DataFrame(
        [
            {
                "high_school_pct": high_school_pct,
                "entrance_score": entrance_score,
                "extracurricular_score": extracurricular_score,
                "sop_score": sop_score,
                "projects_count": projects_count,
                "program_competitiveness": competitiveness,
            }
        ],
        columns=ADMISSION_FEATURES,
    )
    prob = float(model.predict_proba(X)[0][1]) * 100.0
    prob = round(max(4.0, min(98.5, prob)), 1)

    if prob >= 85.0:
        status = "Strong Fit / Scholarship Eligible"
        scholarship = "Merit Scholarship Tier 1 (Up to 40% tuition waiver)"
    elif prob >= 70.0:
        status = "Strong Fit / Likely Admit"
        scholarship = "Merit Scholarship Tier 2 (Up to 20% tuition waiver)"
    elif prob >= 52.0:
        status = "Competitive / Shortlisted"
        scholarship = "Eligible for Need-Based Financial Aid"
    else:
        status = "Waitlist / Bridge Program"
        scholarship = "Recommended Academic Bridge Track"

    recommendations = []
    if high_school_pct < prog_info["min_high_school_pct"]:
        recommendations.append(
            f"High school score ({high_school_pct}%) is below the typical benchmark ({prog_info['min_high_school_pct']}%). Highlight strong entrance & project outcomes."
        )
    if entrance_score < prog_info["min_entrance"]:
        recommendations.append(
            f"Retaking or boosting the entrance exam above {prog_info['min_entrance']} can increase admission odds significantly."
        )
    if sop_score < 8.0:
        recommendations.append("Strengthen your Statement of Purpose with concrete project metrics and career clarity.")
    if projects_count < 2:
        recommendations.append("Add 1-2 GitHub portfolio projects aligned with the target program.")
    if not recommendations:
        recommendations.append("Your academic and portfolio profile exceeds program benchmarks. Proceed with priority application.")

    return {
        "program_applied": program_applied,
        "predicted_probability": prob,
        "status": status,
        "scholarship_tier": scholarship,
        "program_details": prog_info,
        "recommendations": recommendations,
    }


async def answer_admission_query(question: str, program_applied: str = "") -> dict[str, Any]:
    """Answer prospective student queries via optional LLM or structured admissions knowledge base."""
    program_context = "\n".join(
        f"- {name}: Min HS {info['min_high_school_pct']}%, Min Entrance {info['min_entrance']}, "
        f"Duration {info['duration']}, Fee ${info['annual_fee_usd']}/yr, Focus: {info['highlights']}"
        for name, info in PROGRAMS.items()
    )
    system_prompt = (
        "You are an AI University Admission Counselor for EduCareer AI. Give concise, helpful, accurate guidance "
        "using the following program catalog:\n" + program_context
    )
    user_prompt = f"Program of interest: {program_applied or 'General'}\nApplicant question: {question}"

    llm_answer, provider = await generate_llm_response(system_prompt, user_prompt, max_tokens=450)
    if llm_answer:
        return {"answer": llm_answer, "provider": provider}

    # Structured intelligent fallback
    q = question.lower()
    if any(k in q for k in ["scholarship", "fee", "tuition", "aid", "cost"]):
        answer = (
            "Tuition ranges from $3,600/yr (B.Tech IT) to $4,800/yr (MBA Business Analytics). "
            "Applicants with predicted admission probability >= 85% qualify for Merit Tier 1 (up to 40% waiver), "
            "and >= 70% qualify for Merit Tier 2 (up to 20% waiver), alongside need-based aid."
        )
    elif any(k in q for k in ["eligibility", "cutoff", "criteria", "score", "gpa", "requirement"]):
        if program_applied in PROGRAMS:
            p = PROGRAMS[program_applied]
            answer = (
                f"For {program_applied}, competitive applicants typically have >= {p['min_high_school_pct']}% "
                f"high-school marks, >= {p['min_entrance']} entrance score, a strong Statement of Purpose, and "
                f"hands-on project experience. Core highlights: {p['highlights']}."
            )
        else:
            answer = (
                "General eligibility requires 70-80%+ high-school marks and 62-75+ entrance scores depending on program competitiveness. "
                "B.Tech AI & Data Science and B.Tech CS are the most selective tiers."
            )
    elif any(k in q for k in ["sop", "essay", "statement", "document", "interview"]):
        answer = (
            "A winning SOP clearly connects your past academic/coding projects, your motivation for the chosen track, "
            "and your 3-year career goal. Include measurable outcomes (e.g., accuracy, users, GitHub links) and transcripts."
        )
    elif any(k in q for k in ["deadline", "intake", "when", "timeline"]):
        answer = (
            "Primary Fall intake applications are open with Priority Round closing March 31 and Regular Round closing May 31. "
            "Early applicants receive faster scholarship evaluations within 10 business days."
        )
    else:
        target = program_applied if program_applied in PROGRAMS else "B.Tech AI & Data Science"
        p = PROGRAMS[target]
        answer = (
            f"EduCareer University offers programs including {', '.join(PROGRAMS.keys())}. "
            f"For {target} ({p['duration']}, ${p['annual_fee_usd']}/yr), we evaluate high school performance, "
            f"entrance score, extracurriculars, SOP quality, and practical projects holistically using our AI Admission Predictor."
        )

    return {"answer": answer, "provider": provider}
