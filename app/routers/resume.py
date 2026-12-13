"""AI Resume Analyzer API routes."""

from __future__ import annotations

from datetime import datetime
from typing import Optional
from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from app.database import db_session
from app.ml.resume_analyzer import ROLE_PROFILES, analyze_resume, extract_text_from_upload

router = APIRouter(prefix="/api/resume", tags=["Resume"])


@router.get("/roles")
def list_target_roles():
    return {"roles": list(ROLE_PROFILES.keys())}


@router.get("/history")
def list_resume_history():
    with db_session() as conn:
        rows = conn.execute("SELECT * FROM resume_analyses ORDER BY id DESC LIMIT 15").fetchall()
    return {"history": [dict(r) for r in rows]}


@router.post("/analyze")
async def analyze_resume_endpoint(
    target_role: str = Form(...),
    candidate_name: str = Form(default="Candidate"),
    resume_text: Optional[str] = Form(default=None),
    file: Optional[UploadFile] = File(default=None),
):
    filename = "pasted_resume.txt"
    extracted_text = (resume_text or "").strip()

    if file is not None and file.filename:
        filename = file.filename
        raw = await file.read()
        file_text = extract_text_from_upload(file.filename, raw)
        if file_text:
            extracted_text = file_text

    if len(extracted_text) < 25:
        raise HTTPException(
            status_code=400,
            detail="Please paste resume text (at least 25 characters) or upload a readable PDF/DOCX/TXT file.",
        )

    result = await analyze_resume(extracted_text, target_role, candidate_name)
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with db_session() as conn:
        conn.execute(
            """
            INSERT INTO resume_analyses (
                candidate_name, target_role, filename, ats_score,
                role_match_score, extracted_skills, missing_skills, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                candidate_name,
                target_role,
                filename,
                result["ats_score"],
                result["role_match_score"],
                ", ".join(result["extracted_skills"]),
                ", ".join(result["missing_skills"]),
                now_str,
            ),
        )
    result["filename"] = filename
    return result
