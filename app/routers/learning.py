"""Personalized Learning Path Generator API routes."""

from __future__ import annotations

import json
from datetime import datetime
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.database import db_session
from app.ml.learning_path import generate_learning_path

router = APIRouter(prefix="/api/learning", tags=["Learning Path"])


class LearningPathRequest(BaseModel):
    student_name: str = Field(default="Learner", min_length=2)
    target_role: str = Field(...)
    current_level: str = Field(default="Intermediate")
    weekly_hours: int = Field(default=10, ge=2, le=45)
    duration_weeks: int = Field(default=4, ge=2, le=12)
    known_skills: str = Field(default="")


class MilestoneToggleRequest(BaseModel):
    week: int = Field(..., ge=1)
    completed: bool


@router.get("/paths")
def list_learning_paths():
    with db_session() as conn:
        rows = conn.execute("SELECT * FROM learning_paths ORDER BY id DESC LIMIT 12").fetchall()
    paths = []
    for r in rows:
        item = dict(r)
        item["plan"] = json.loads(item.pop("plan_json"))
        paths.append(item)
    return {"paths": paths}


@router.post("/generate")
async def create_learning_path(req: LearningPathRequest):
    generated = await generate_learning_path(
        student_name=req.student_name,
        target_role=req.target_role,
        current_level=req.current_level,
        weekly_hours=req.weekly_hours,
        duration_weeks=req.duration_weeks,
        known_skills=req.known_skills,
    )
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with db_session() as conn:
        cur = conn.execute(
            """
            INSERT INTO learning_paths (
                student_name, target_role, current_level, weekly_hours,
                duration_weeks, plan_json, progress_pct, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                req.student_name,
                req.target_role,
                req.current_level,
                req.weekly_hours,
                req.duration_weeks,
                json.dumps(generated["plan"]),
                0.0,
                now_str,
            ),
        )
        generated["id"] = cur.lastrowid
        generated["progress_pct"] = 0.0
    return generated


@router.patch("/paths/{path_id}/milestone")
def toggle_milestone(path_id: int, req: MilestoneToggleRequest):
    with db_session() as conn:
        row = conn.execute("SELECT * FROM learning_paths WHERE id = ?", (path_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Learning path not found")
        plan = json.loads(row["plan_json"])
        for item in plan:
            if item["week"] == req.week:
                item["completed"] = req.completed
        completed_count = sum(1 for p in plan if p.get("completed"))
        progress_pct = round(100.0 * completed_count / max(1, len(plan)), 1)
        conn.execute(
            "UPDATE learning_paths SET plan_json = ?, progress_pct = ? WHERE id = ?",
            (json.dumps(plan), progress_pct, path_id),
        )
    return {"id": path_id, "plan": plan, "progress_pct": progress_pct}
