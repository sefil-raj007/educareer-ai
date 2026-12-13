"""Student Performance Prediction API routes."""

from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.ml.performance_model import predict_student_performance

router = APIRouter(prefix="/api/performance", tags=["Performance"])


class PerformancePredictRequest(BaseModel):
    attendance_pct: float = Field(..., ge=0, le=100)
    study_hours_per_week: float = Field(..., ge=0, le=60)
    assignments_completed_pct: float = Field(..., ge=0, le=100)
    coding_hours_per_week: float = Field(..., ge=0, le=50)
    previous_gpa: float = Field(..., ge=0, le=10)
    projects_count: int = Field(..., ge=0, le=20)
    backlogs: int = Field(..., ge=0, le=15)
    extracurricular_hours: float = Field(default=4.0, ge=0, le=30)


@router.post("/predict")
def predict_performance(req: PerformancePredictRequest):
    return predict_student_performance(**req.model_dump())
