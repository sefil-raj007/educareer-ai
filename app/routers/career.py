"""Career Recommendation Engine API routes."""

from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.ml.career_engine import recommend_careers

router = APIRouter(prefix="/api/career", tags=["Career"])


class CareerRecommendRequest(BaseModel):
    skills: str = Field(..., min_length=2)
    interests: str = Field(default="AI Systems, Analytics")
    department: str = Field(default="Computer Science")
    gpa: float = Field(default=7.8, ge=0.0, le=10.0)
    projects_count: int = Field(default=2, ge=0, le=20)
    internships_count: int = Field(default=0, ge=0, le=10)


@router.post("/recommend")
def get_career_recommendations(req: CareerRecommendRequest):
    recommendations = recommend_careers(
        skills_text=req.skills,
        interests_text=req.interests,
        department=req.department,
        gpa=req.gpa,
        projects_count=req.projects_count,
        internships_count=req.internships_count,
    )
    return {"recommendations": recommendations}
