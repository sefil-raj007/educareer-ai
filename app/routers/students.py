"""Smart Student Management CRUD API routes."""

from __future__ import annotations

from datetime import datetime
from typing import Optional
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from app.database import db_session

router = APIRouter(prefix="/api/students", tags=["Students"])


class StudentCreate(BaseModel):
    full_name: str = Field(..., min_length=2)
    email: str = Field(...)
    department: str = Field(...)
    semester: int = Field(..., ge=1, le=8)
    gpa: float = Field(..., ge=0.0, le=10.0)
    attendance_pct: float = Field(..., ge=0.0, le=100.0)
    study_hours_per_week: float = Field(default=14.0, ge=0.0, le=60.0)
    assignments_completed_pct: float = Field(default=82.0, ge=0.0, le=100.0)
    coding_hours_per_week: float = Field(default=8.0, ge=0.0, le=50.0)
    projects_count: int = Field(default=2, ge=0, le=20)
    internships_count: int = Field(default=0, ge=0, le=10)
    backlogs: int = Field(default=0, ge=0, le=15)
    skills: str = Field(default="Python, SQL, Git")
    interests: str = Field(default="Software Engineering")
    target_role: str = Field(default="Full-Stack Developer")


def _compute_risk(gpa: float, attendance: float, backlogs: int) -> str:
    if gpa < 6.5 or attendance < 70.0 or backlogs >= 2:
        return "High Risk"
    if gpa < 7.6 or attendance < 80.0 or backlogs == 1:
        return "Moderate Risk"
    return "On Track"


@router.get("")
def list_students(
    search: Optional[str] = Query(default=None),
    department: Optional[str] = Query(default=None),
    risk_level: Optional[str] = Query(default=None),
):
    query = "SELECT * FROM students WHERE 1=1"
    params: list[object] = []
    if search:
        query += " AND (full_name LIKE ? OR student_code LIKE ? OR skills LIKE ? OR target_role LIKE ?)"
        like = f"%{search}%"
        params.extend([like, like, like, like])
    if department and department != "All":
        query += " AND department = ?"
        params.append(department)
    if risk_level and risk_level != "All":
        query += " AND risk_level = ?"
        params.append(risk_level)

    query += " ORDER BY id DESC"
    with db_session() as conn:
        rows = conn.execute(query, params).fetchall()
    return {"students": [dict(r) for r in rows]}


@router.post("", status_code=201)
def create_student(payload: StudentCreate):
    risk = _compute_risk(payload.gpa, payload.attendance_pct, payload.backlogs)
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with db_session() as conn:
        max_id = conn.execute("SELECT COALESCE(MAX(id), 0) FROM students").fetchone()[0]
        code = f"EDU-{2026001 + max_id}"
        cur = conn.execute(
            """
            INSERT INTO students (
                student_code, full_name, email, department, semester, gpa,
                attendance_pct, study_hours_per_week, assignments_completed_pct,
                coding_hours_per_week, projects_count, internships_count, backlogs,
                skills, interests, target_role, risk_level, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                code,
                payload.full_name,
                payload.email,
                payload.department,
                payload.semester,
                payload.gpa,
                payload.attendance_pct,
                payload.study_hours_per_week,
                payload.assignments_completed_pct,
                payload.coding_hours_per_week,
                payload.projects_count,
                payload.internships_count,
                payload.backlogs,
                payload.skills,
                payload.interests,
                payload.target_role,
                risk,
                now_str,
            ),
        )
        new_row = conn.execute("SELECT * FROM students WHERE id = ?", (cur.lastrowid,)).fetchone()
    return {"student": dict(new_row)}


@router.delete("/{student_id}")
def delete_student(student_id: int):
    with db_session() as conn:
        cur = conn.execute("DELETE FROM students WHERE id = ?", (student_id,))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Student not found")
    return {"deleted": True, "id": student_id}
