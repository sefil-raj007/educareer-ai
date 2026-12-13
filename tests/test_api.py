"""End-to-end API smoke tests for EduCareer AI using FastAPI TestClient."""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

from fastapi.testclient import TestClient

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

# Use an isolated temporary database so smoke tests never pollute production data
_tmp_db = Path(tempfile.gettempdir()) / "educareer_test_smoke.db"
if _tmp_db.exists():
    _tmp_db.unlink()
os.environ["DATABASE_PATH"] = str(_tmp_db)

from app.main import app  # noqa: E402


def run_tests() -> None:
    with TestClient(app) as client:
        # Health & Dashboard
        r = client.get("/health")
        assert r.status_code == 200 and r.json()["status"] == "ok"

        r = client.get("/api/dashboard")
        assert r.status_code == 200
        dash = r.json()
        assert dash["kpis"]["total_students"] >= 45

        # 1. Admission Assistant
        r = client.post(
            "/api/admissions/predict",
            json={
                "applicant_name": "Test Applicant",
                "program_applied": "B.Tech AI & Data Science",
                "high_school_pct": 90.0,
                "entrance_score": 86.0,
                "extracurricular_score": 8.0,
                "sop_score": 8.5,
                "projects_count": 3,
            },
        )
        assert r.status_code == 200
        assert 0 <= r.json()["predicted_probability"] <= 100

        r = client.post(
            "/api/admissions/ask",
            json={"question": "What are the scholarship tiers?", "program_applied": "B.Tech AI & Data Science"},
        )
        assert r.status_code == 200 and len(r.json()["answer"]) > 20

        # 2. Student Management CRUD
        r = client.post(
            "/api/students",
            json={
                "full_name": "Smoke Test Student",
                "email": "smoke@educareer.edu",
                "department": "Computer Science",
                "semester": 5,
                "gpa": 8.4,
                "attendance_pct": 89.0,
            },
        )
        assert r.status_code == 201
        created_id = r.json()["student"]["id"]
        assert client.delete(f"/api/students/{created_id}").status_code == 200

        # 3. Performance Prediction
        r = client.post(
            "/api/performance/predict",
            json={
                "attendance_pct": 86.0,
                "study_hours_per_week": 16.0,
                "assignments_completed_pct": 90.0,
                "coding_hours_per_week": 12.0,
                "previous_gpa": 8.1,
                "projects_count": 3,
                "backlogs": 0,
                "extracurricular_hours": 4.0,
            },
        )
        assert r.status_code == 200
        assert 4.0 <= r.json()["predicted_gpa"] <= 10.0

        # 4. Resume Analyzer
        r = client.post(
            "/api/resume/analyze",
            data={
                "candidate_name": "Smoke Candidate",
                "target_role": "Machine Learning Engineer",
                "resume_text": "Python Scikit-Learn Pandas SQL FastAPI Git Machine Learning Projects Improved accuracy by 25% Education B.Tech",
            },
        )
        assert r.status_code == 200
        assert r.json()["ats_score"] > 0

        # 5. Career Recommendation
        r = client.post(
            "/api/career/recommend",
            json={"skills": "Python, SQL, Scikit-Learn, Pandas", "interests": "Machine Learning", "gpa": 8.5},
        )
        assert r.status_code == 200 and len(r.json()["recommendations"]) == 6

        # 6. Learning Path Generator
        r = client.post(
            "/api/learning/generate",
            json={
                "student_name": "Smoke Learner",
                "target_role": "Machine Learning Engineer",
                "current_level": "Intermediate",
                "weekly_hours": 10,
                "duration_weeks": 4,
            },
        )
        assert r.status_code == 200
        path_id = r.json()["id"]
        r = client.patch(f"/api/learning/paths/{path_id}/milestone", json={"week": 1, "completed": True})
        assert r.status_code == 200 and r.json()["progress_pct"] == 25.0

        # 7. Interview Assistant
        q = client.get("/api/interview/question?target_role=Machine%20Learning%20Engineer&difficulty=Intermediate").json()
        r = client.post(
            "/api/interview/evaluate",
            json={
                "candidate_name": "Smoke Candidate",
                "target_role": "Machine Learning Engineer",
                "difficulty": q["difficulty"],
                "question": q["question"],
                "answer": "I use stratified splits, class_weight='balanced', SMOTE, and evaluate F1, precision, recall, and PR-AUC.",
            },
        )
        assert r.status_code == 200 and r.json()["score"] > 40

    print("ALL API SMOKE TESTS PASSED SUCCESSFULLY!")


if __name__ == "__main__":
    run_tests()
