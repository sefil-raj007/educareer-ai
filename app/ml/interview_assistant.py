"""AI Interview Preparation Assistant: Role-specific questions & NLP/STAR answer evaluator."""

from __future__ import annotations

import random
import re
from typing import Any

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.services.llm_service import generate_llm_response

QUESTION_BANK: dict[str, list[dict[str, Any]]] = {
    "Machine Learning Engineer": [
        {
            "difficulty": "Beginner",
            "question": "What is overfitting, and what practical techniques do you use to prevent it in tree-based and neural models?",
            "ideal_concepts": ["regularization", "cross validation", "dropout", "early stopping", "max_depth", "generalization", "test set", "variance"],
            "sample_points": "Explain train vs. test generalization gap, k-fold cross-validation, pruning/max_depth in trees, and L1/L2 or dropout in neural networks.",
        },
        {
            "difficulty": "Intermediate",
            "question": "How do you handle class imbalance in a student dropout prediction dataset, and which evaluation metrics do you prioritize?",
            "ideal_concepts": ["class_weight", "smote", "stratified", "f1", "precision", "recall", "roc", "pr-auc", "threshold"],
            "sample_points": "Use stratified splits, class_weight='balanced' or SMOTE oversampling, and evaluate F1, Recall, and PR-AUC rather than accuracy alone.",
        },
        {
            "difficulty": "Advanced",
            "question": "How would you design a low-latency ML inference pipeline in FastAPI that monitors data drift in production?",
            "ideal_concepts": ["joblib", "startup", "async", "latency", "drift", "logging", "docker", "caching", "monitoring"],
            "sample_points": "Pre-load serialized models on app startup, validate schemas with Pydantic, log feature distributions for drift detection, and containerize with health checks.",
        },
    ],
    "Full-Stack Developer": [
        {
            "difficulty": "Beginner",
            "question": "Explain the difference between REST API status codes 200, 201, 400, 401, and 404 with real examples.",
            "ideal_concepts": ["ok", "created", "validation", "unauthorized", "not found", "client", "resource", "http"],
            "sample_points": "200 OK for successful reads, 201 Created after POST resource creation, 400 Bad Request for validation errors, 401 Unauthorized, 404 Not Found.",
        },
        {
            "difficulty": "Intermediate",
            "question": "How do you prevent SQL injection and secure sensitive API keys in a web application?",
            "ideal_concepts": ["parameterized", "prepared", "orm", "env", "gitignore", "validation", "sanitize", "secret"],
            "sample_points": "Use parameterized SQL queries/ORMs, validate inputs via schemas, store secrets in .env outside Git, and provide .env.example.",
        },
        {
            "difficulty": "Advanced",
            "question": "How would you optimize a slow dashboard page that aggregates thousands of student records and renders multiple charts?",
            "ideal_concepts": ["indexing", "pagination", "caching", "aggregation", "sql", "async", "debouncing", "lazy"],
            "sample_points": "Add DB indexes, compute aggregations in SQL rather than Python loops, paginate tables, cache summary metrics, and lazy-load secondary views.",
        },
    ],
    "Data Analyst": [
        {
            "difficulty": "Beginner",
            "question": "When would you use a LEFT JOIN versus an INNER JOIN when analyzing student enrollments and exam scores?",
            "ideal_concepts": ["matching", "null", "unmatched", "all rows", "left table", "retention", "missing"],
            "sample_points": "INNER JOIN keeps only students with matching exam records; LEFT JOIN preserves all enrolled students even if exam scores are NULL.",
        },
        {
            "difficulty": "Intermediate",
            "question": "How do you design an A/B test to measure whether an AI study reminder improves assignment completion rates?",
            "ideal_concepts": ["hypothesis", "control", "treatment", "random", "sample size", "p-value", "significance", "metric"],
            "sample_points": "Define null/alternative hypotheses, randomize students into control/treatment groups, calculate sample size, and test statistical significance.",
        },
        {
            "difficulty": "Advanced",
            "question": "Describe how you investigate a sudden 15% drop in weekly active student logins across a learning portal.",
            "ideal_concepts": ["segment", "cohort", "funnel", "device", "regression", "bug", "seasonality", "root cause"],
            "sample_points": "Verify tracking integrity first, segment by cohort/department/device, check release logs or academic calendar seasonality, and quantify impact.",
        },
    ],
    "Behavioral & HR": [
        {
            "difficulty": "Intermediate",
            "question": "Tell me about a challenging technical problem or team conflict you resolved using the STAR method.",
            "ideal_concepts": ["situation", "task", "action", "result", "learned", "metric", "collaborated", "deadline"],
            "sample_points": "Structure clearly with Situation, Task, specific personal Actions taken, and quantifiable Results achieved.",
        },
    ],
}


def get_interview_question(target_role: str, difficulty: str = "Intermediate") -> dict[str, Any]:
    """Return a targeted interview question for the selected role and difficulty."""
    pool = QUESTION_BANK.get(target_role, QUESTION_BANK["Machine Learning Engineer"])
    matches = [q for q in pool if q["difficulty"].lower() == difficulty.lower()]
    chosen = random.choice(matches or pool)
    return {
        "target_role": target_role,
        "difficulty": chosen["difficulty"],
        "question": chosen["question"],
    }


async def evaluate_interview_answer(
    target_role: str,
    difficulty: str,
    question: str,
    answer: str,
) -> dict[str, Any]:
    """Evaluate a candidate answer using concept coverage, TF-IDF alignment, STAR cues, and optional LLM."""
    pool = QUESTION_BANK.get(target_role, QUESTION_BANK["Machine Learning Engineer"])
    ref = next((q for q in pool if q["question"] == question), pool[0])

    cleaned = re.sub(r"\s+", " ", answer).strip()
    words = cleaned.split()
    word_count = len(words)
    lower = cleaned.lower()

    concepts = ref["ideal_concepts"]
    matched_concepts = [c for c in concepts if c in lower]
    missing_concepts = [c for c in concepts if c not in lower]
    concept_ratio = len(matched_concepts) / max(1, len(concepts))

    # Semantic alignment via TF-IDF against reference answer
    vec = TfidfVectorizer(stop_words="english")
    mat = vec.fit_transform([cleaned, ref["sample_points"] + " " + " ".join(concepts)])
    sim = float(cosine_similarity(mat[0:1], mat[1:2])[0][0])

    # Structure & depth scoring
    length_score = min(1.0, word_count / 45.0)
    structure_cues = sum(1 for cue in ["because", "for example", "first", "result", "however", "therefore", "using"] if cue in lower)
    clarity_score = round(min(96.0, max(35.0, 52.0 + 28.0 * length_score + 6.0 * min(3, structure_cues))), 1)
    technical_depth = round(min(97.0, max(30.0, 35.0 + 48.0 * concept_ratio + 25.0 * min(1.0, sim * 1.8))), 1)
    relevance = round(min(97.0, max(40.0, 48.0 + 45.0 * min(1.0, sim * 2.0) + 12.0 * concept_ratio)), 1)

    overall_score = round(0.45 * technical_depth + 0.30 * relevance + 0.25 * clarity_score, 1)
    if word_count < 12:
        overall_score = min(overall_score, 42.0)

    strengths = []
    if matched_concepts:
        strengths.append(f"Covered key concepts: {', '.join(matched_concepts[:5])}.")
    if word_count >= 35:
        strengths.append("Provided a structured, sufficiently detailed explanation.")
    if not strengths:
        strengths.append("Concise starting point; expand with concrete technical specifics.")

    improvements = []
    if missing_concepts:
        improvements.append(f"Incorporate missing technical terms/ideas: {', '.join(missing_concepts[:4])}.")
    if word_count < 30:
        improvements.append("Aim for 45-90 words with a concrete project example or measurable outcome.")
    if not improvements:
        improvements.append("Add a real-world tradeoff or production edge case to elevate your answer to senior level.")

    system_prompt = (
        "You are a senior technical interviewer. Evaluate the candidate's answer briefly: "
        "give 2 strengths, 2 improvements, and a crisp 2-sentence model answer."
    )
    user_prompt = f"Role: {target_role} ({difficulty})\nQuestion: {question}\nCandidate Answer: {cleaned}"
    llm_feedback, provider = await generate_llm_response(system_prompt, user_prompt, max_tokens=350)

    return {
        "score": overall_score,
        "technical_depth": technical_depth,
        "clarity": clarity_score,
        "relevance": relevance,
        "matched_concepts": matched_concepts,
        "missing_concepts": missing_concepts[:5],
        "strengths": strengths,
        "improvements": improvements,
        "ideal_outline": ref["sample_points"],
        "ai_feedback": llm_feedback
        or f"Coach Summary ({overall_score}/100): {strengths[0]} Next step: {improvements[0]}",
        "provider": provider,
    }
