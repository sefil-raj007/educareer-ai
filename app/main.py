"""Main FastAPI application entry point for EduCareer AI."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.database import init_db
from app.ml.train_models import train_all_models
from app.routers import (
    admissions,
    career,
    dashboard,
    interview,
    learning,
    performance,
    resume,
    students,
)

APP_DIR = Path(__file__).resolve().parent


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    train_all_models(force=False)
    yield


app = FastAPI(
    title=settings.app_name,
    description="AI-Powered Education & Career Intelligence Platform",
    version="1.0.0",
    lifespan=lifespan,
)

app.mount("/static", StaticFiles(directory=APP_DIR / "static"), name="static")

app.include_router(dashboard.router)
app.include_router(admissions.router)
app.include_router(students.router)
app.include_router(performance.router)
app.include_router(resume.router)
app.include_router(career.router)
app.include_router(learning.router)
app.include_router(interview.router)


@app.get("/", include_in_schema=False)
def serve_index():
    return FileResponse(APP_DIR / "templates" / "index.html")


@app.get("/health")
def health_check():
    return {"status": "ok", "app": settings.app_name, "llm_mode": settings.active_llm_provider}
