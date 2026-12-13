"""AI Admission Assistant API routes."""

from __future__ import annotations

from datetime import datetime
from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.database import db_session
from app.ml.admission_model import PROGRAMS, answer_admission_query, evaluate_admission

router = APIRouter(prefix="/api/admissions", tags=["Admissions"])


class AdmissionPredictRequest(BaseModel):
    applicant_name: str = Field(..., min_length=2)
    email: str = Field(default="applicant@educareer.edu")
    program_applied: str = Field(...)
    high_school_pct: float = Field(..., ge=30, le=100)
    entrance_score: float = Field(..., ge=0, le=100)
    extracurricular_score: float = Field(..., ge=1, le=10)
    sop_score: float = Field(..., ge=1, le=10)
    projects_count: int = Field(default=2, ge=0, le=20)


class AdmissionQueryRequest(BaseModel):
    question: str = Field(..., min_length=3)
    program_applied: str = Field(default="")


@router.get("/programs")
def list_programs():
    return {"programs": PROGRAMS}


@router.get("/inquiries")
def list_inquiries():
    with db_session() as conn:
        rows = conn.execute(
            "SELECT * FROM admission_inquiries ORDER BY id DESC LIMIT 20"
        ).fetchall()
    return {"inquiries": [dict(r) for r in rows]}


@router.post("/predict")
def predict_admission(req: AdmissionPredictRequest):
    result = evaluate_admission(
        program_applied=req.program_applied,
        high_school_pct=req.high_school_pct,
        entrance_score=req.entrance_score,
        extracurricular_score=req.extracurricular_score,
        sop_score=req.sop_score,
        projects_count=req.projects_count,
    )
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with db_session() as conn:
        conn.execute(
            """
            INSERT INTO admission_inquiries (
                applicant_name, email, program_applied, high_school_pct,
                entrance_score, extracurricular_score, sop_score,
                predicted_probability, status, notes, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                req.applicant_name,
                req.email,
                req.program_applied,
                req.high_school_pct,
                req.entrance_score,
                req.extracurricular_score,
                req.sop_score,
                result["predicted_probability"],
                result["status"],
                result["recommendations"][0],
                now_str,
            ),
        )
    return result


@router.post("/ask")
async def ask_counselor(req: AdmissionQueryRequest):
    return await answer_admission_query(req.question, req.program_applied)
