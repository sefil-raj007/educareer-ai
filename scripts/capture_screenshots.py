"""Start the EduCareer AI server locally, interact with all 7 modules, and capture 8 high-res PNG screenshots."""

from __future__ import annotations

import os
import sys
import threading
import time
from pathlib import Path

import httpx
import uvicorn
from playwright.sync_api import sync_playwright

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from app.main import app  # noqa: E402

SCREENSHOT_DIR = ROOT_DIR / "submission" / "screenshots"
SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)


def find_browser_executable() -> str:
    candidates = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    ]
    for path in candidates:
        if os.path.exists(path):
            return path
    raise FileNotFoundError("No Chromium-based browser (Edge/Chrome) found.")


def run_server(port: int) -> uvicorn.Server:
    config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning")
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()

    # Wait until /health responds
    for _ in range(40):
        try:
            r = httpx.get(f"http://127.0.0.1:{port}/health", timeout=1.0)
            if r.status_code == 200:
                return server
        except Exception:
            time.sleep(0.25)
    raise RuntimeError("Server failed to start within timeout.")


def capture_all() -> None:
    port = 8011
    server = run_server(port)
    base_url = f"http://127.0.0.1:{port}"
    browser_exe = find_browser_executable()

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                executable_path=browser_exe,
                headless=True,
                args=["--disable-gpu", "--no-sandbox"],
            )
            page = browser.new_page(viewport={"width": 1440, "height": 900}, device_scale_factor=1.5)
            page.goto(base_url, wait_until="networkidle")
            page.wait_for_timeout(1200)

            # 1. Executive Dashboard
            page.screenshot(path=str(SCREENSHOT_DIR / "01_executive_dashboard.png"), full_page=False)

            # 2. AI Admission Assistant
            page.click('button[data-tab="admissions"]')
            page.wait_for_timeout(600)
            page.click('#admission-form button[type="submit"]')
            page.fill("#adm-question", "What scholarships and cutoffs apply for B.Tech AI & Data Science?")
            page.click('#adm-chat-form button[type="submit"]')
            page.wait_for_timeout(900)
            page.screenshot(path=str(SCREENSHOT_DIR / "02_ai_admission_assistant.png"), full_page=False)

            # 3. Smart Student Management
            page.click('button[data-tab="students"]')
            page.wait_for_timeout(800)
            page.screenshot(path=str(SCREENSHOT_DIR / "03_smart_student_management.png"), full_page=False)

            # 4. Student Performance Prediction
            page.click('button[data-tab="performance"]')
            page.wait_for_timeout(500)
            page.click('#performance-form button[type="submit"]')
            page.wait_for_timeout(1000)
            page.screenshot(path=str(SCREENSHOT_DIR / "04_student_performance_prediction.png"), full_page=False)

            # 5. AI Resume Analyzer
            page.click('button[data-tab="resume"]')
            page.wait_for_timeout(500)
            page.click("#load-sample-resume-btn")
            page.click('#resume-form button[type="submit"]')
            page.wait_for_timeout(900)
            page.screenshot(path=str(SCREENSHOT_DIR / "05_ai_resume_analyzer.png"), full_page=False)

            # 6. Career Recommendation Engine
            page.click('button[data-tab="career"]')
            page.wait_for_timeout(500)
            page.click('#career-form button[type="submit"]')
            page.wait_for_timeout(1000)
            page.screenshot(path=str(SCREENSHOT_DIR / "06_career_recommendation_engine.png"), full_page=False)

            # 7. Personalized Learning Path Generator
            page.click('button[data-tab="learning"]')
            page.wait_for_timeout(800)
            page.screenshot(path=str(SCREENSHOT_DIR / "07_learning_path_generator.png"), full_page=False)

            # 8. AI Interview Preparation Assistant
            page.click('button[data-tab="interview"]')
            page.wait_for_timeout(600)
            page.click("#fill-sample-answer-btn")
            page.click('#interview-form button[type="submit"]')
            page.wait_for_timeout(900)
            page.screenshot(path=str(SCREENSHOT_DIR / "08_ai_interview_prep.png"), full_page=False)

            browser.close()
    finally:
        server.should_exit = True

    print("Saved 8 screenshots to:", SCREENSHOT_DIR)


if __name__ == "__main__":
    capture_all()
