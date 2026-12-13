"""AI Interview Preparation Assistant API routes."""

from __future__ import annotations

import json
from datetime import datetime
from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.database import db_session
from app.ml.interview_assistant import (
    QUESTION_BANK,
    evaluate_interview_answer,
    get_interview_question,
)

router = APIRouter(prefix="/api/interview", tags=["Interview"])


class InterviewEvaluateRequest(BaseModel):
    candidate_name: str = Field(default="Candidate", min_length=2)
    target_role: str = Field(...)
    difficulty: str = Field(default="Intermediate")
    question: str = Field(..., min_length=5)
    answer: str = Field(..., min_length=5)


@router.get("/roles")
def list_interview_roles():
    return {"roles": list(QUESTION_BANK.keys())}


@router.get("/question")
def fetch_question(target_role: str = "Machine Learning Engineer", difficulty: str = "Intermediate"):
    return get_interview_question(target_role, difficulty)


@router.get("/history")
def list_interview_history():
    with db_session() as conn:
        rows = conn.execute("SELECT * FROM interview_sessions ORDER BY id DESC LIMIT 12").fetchall()
    sessions = []
    for r in rows:
        item = dict(r)
        item["feedback"] = json.loads(item.pop("feedback_json"))
        sessions.append(item)
    return {"sessions": sessions}


@router.post("/evaluate")
async def evaluate_answer(req: InterviewEvaluateRequest):
    evaluation = await evaluate_interview_answer(
        target_role=req.target_role,
        difficulty=req.difficulty,
        question=req.question,
        answer=req.answer,
    )
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    feedback_payload = {
        "technical_depth": evaluation["technical_depth"],
        "clarity": evaluation["clarity"],
        "relevance": evaluation["relevance"],
        "strengths": evaluation["strengths"],
        "improvements": evaluation["improvements"],
    }
    with db_session() as conn:
        conn.execute(
            """
            INSERT INTO interview_sessions (
                candidate_name, target_role, difficulty, question,
                answer, score, feedback_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                req.candidate_name,
                req.target_role,
                req.difficulty,
                req.question,
                req.answer,
                evaluation["score"],
                json.dumps(feedback_payload),
                now_str,
            ),
        )
    return evaluation
