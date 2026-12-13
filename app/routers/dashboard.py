"""Dashboard analytics and ML model metrics endpoints."""

from __future__ import annotations

from fastapi import APIRouter

from app.config import settings
from app.database import db_session
from app.ml.train_models import get_model_metrics

router = APIRouter(prefix="/api", tags=["Dashboard"])


@router.get("/dashboard")
def get_dashboard_overview():
    with db_session() as conn:
        cur = conn.cursor()
        total_students = cur.execute("SELECT COUNT(*) FROM students").fetchone()[0]
        avg_gpa = cur.execute("SELECT ROUND(AVG(gpa), 2) FROM students").fetchone()[0] or 0.0
        avg_attendance = cur.execute("SELECT ROUND(AVG(attendance_pct), 1) FROM students").fetchone()[0] or 0.0
        high_risk = cur.execute("SELECT COUNT(*) FROM students WHERE risk_level = 'High Risk'").fetchone()[0]
        admissions_count = cur.execute("SELECT COUNT(*) FROM admission_inquiries").fetchone()[0]
        resumes_count = cur.execute("SELECT COUNT(*) FROM resume_analyses").fetchone()[0]
        paths_count = cur.execute("SELECT COUNT(*) FROM learning_paths").fetchone()[0]
        interviews_count = cur.execute("SELECT COUNT(*) FROM interview_sessions").fetchone()[0]

        dept_rows = cur.execute(
            "SELECT department, COUNT(*) as count, ROUND(AVG(gpa), 2) as avg_gpa "
            "FROM students GROUP BY department ORDER BY count DESC"
        ).fetchall()
        risk_rows = cur.execute(
            "SELECT risk_level, COUNT(*) as count FROM students GROUP BY risk_level"
        ).fetchall()

    metrics = get_model_metrics()

    return {
        "kpis": {
            "total_students": total_students,
            "avg_gpa": avg_gpa,
            "avg_attendance": avg_attendance,
            "high_risk_students": high_risk,
            "admissions_evaluated": admissions_count,
            "resumes_analyzed": resumes_count,
            "learning_paths": paths_count,
            "interview_sessions": interviews_count,
        },
        "department_breakdown": [dict(r) for r in dept_rows],
        "risk_distribution": [dict(r) for r in risk_rows],
        "llm_mode": settings.active_llm_provider,
        "model_metrics": metrics,
    }


@router.get("/models/metrics")
def get_models_info():
    return get_model_metrics()
