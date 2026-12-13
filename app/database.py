"""SQLite database connection, schema management, and initial synthetic seeding."""

from __future__ import annotations

import json
import random
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta
from typing import Iterator

from app.config import settings


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(settings.database_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


@contextmanager
def db_session() -> Iterator[sqlite3.Connection]:
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    """Create tables if missing and seed initial realistic records if empty."""
    with db_session() as conn:
        cur = conn.cursor()
        cur.executescript(
            """
            CREATE TABLE IF NOT EXISTS students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_code TEXT UNIQUE NOT NULL,
                full_name TEXT NOT NULL,
                email TEXT NOT NULL,
                department TEXT NOT NULL,
                semester INTEGER NOT NULL,
                gpa REAL NOT NULL,
                attendance_pct REAL NOT NULL,
                study_hours_per_week REAL NOT NULL,
                assignments_completed_pct REAL NOT NULL,
                coding_hours_per_week REAL NOT NULL,
                projects_count INTEGER NOT NULL,
                internships_count INTEGER NOT NULL,
                backlogs INTEGER NOT NULL DEFAULT 0,
                skills TEXT NOT NULL,
                interests TEXT NOT NULL,
                target_role TEXT NOT NULL,
                risk_level TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS admission_inquiries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                applicant_name TEXT NOT NULL,
                email TEXT NOT NULL,
                program_applied TEXT NOT NULL,
                high_school_pct REAL NOT NULL,
                entrance_score REAL NOT NULL,
                extracurricular_score REAL NOT NULL,
                sop_score REAL NOT NULL,
                predicted_probability REAL NOT NULL,
                status TEXT NOT NULL,
                notes TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS learning_paths (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_name TEXT NOT NULL,
                target_role TEXT NOT NULL,
                current_level TEXT NOT NULL,
                weekly_hours INTEGER NOT NULL,
                duration_weeks INTEGER NOT NULL,
                plan_json TEXT NOT NULL,
                progress_pct REAL NOT NULL DEFAULT 0.0,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS interview_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                candidate_name TEXT NOT NULL,
                target_role TEXT NOT NULL,
                difficulty TEXT NOT NULL,
                question TEXT NOT NULL,
                answer TEXT NOT NULL,
                score REAL NOT NULL,
                feedback_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS resume_analyses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                candidate_name TEXT NOT NULL,
                target_role TEXT NOT NULL,
                filename TEXT NOT NULL,
                ats_score REAL NOT NULL,
                role_match_score REAL NOT NULL,
                extracted_skills TEXT NOT NULL,
                missing_skills TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            """
        )

        count = cur.execute("SELECT COUNT(*) FROM students").fetchone()[0]
        if count == 0:
            _seed_data(cur)


def _seed_data(cur: sqlite3.Cursor) -> None:
    rng = random.Random(42)

    first_names = [
        "Aarav", "Ananya", "Rohan", "Priya", "Vikram", "Sneha", "Karthik", "Meera",
        "Arjun", "Divya", "Siddharth", "Neha", "Aditya", "Kavya", "Nikhil", "Pooja",
        "Rahul", "Ishita", "Varun", "Shreya", "Pranav", "Tanvi", "Harsh", "Riya",
        "Dev", "Nandini", "Akash", "Swati", "Kunal", "Bhavna", "Manish", "Sakshi",
        "Tarun", "Aditi", "Yash", "Aishwarya", "Gaurav", "kritika", "Deepak", "Simran",
        "Surya", "Lavanya", "Mohit", "Pallavi", "Rishabh",
    ]
    last_names = [
        "Sharma", "Patel", "Reddy", "Iyer", "Nair", "Verma", "Gupta", "Mehta",
        "Kulkarni", "Joshi", "Singh", "Rao", "Desai", "Bhat", "Menon", "Kapoor",
    ]
    dept_profiles = [
        ("Computer Science", "Python, SQL, FastAPI, React, Git, Docker, Data Structures", "AI Systems, Web Engineering", "Full-Stack Developer"),
        ("AI & Data Science", "Python, Machine Learning, Pandas, Scikit-Learn, SQL, TensorFlow, Statistics", "Machine Learning, NLP, Analytics", "Machine Learning Engineer"),
        ("Information Technology", "Java, Python, Cloud Computing, AWS, SQL, Linux, REST APIs", "Cloud Architecture, DevOps", "Cloud & DevOps Engineer"),
        ("Electronics & Comm.", "C++, Embedded C, Python, IoT, Signal Processing, MATLAB", "Embedded AI, Robotics", "Data Analyst"),
        ("Business Analytics", "SQL, Excel, Power BI, Tableau, Python, Statistics, Communication", "Product Analytics, Strategy", "Business & Data Analyst"),
    ]

    now = datetime.now()
    for idx in range(45):
        fname = first_names[idx].capitalize()
        lname = last_names[idx % len(last_names)]
        full_name = f"{fname} {lname}"
        email = f"{fname.lower()}.{lname.lower()}{idx+1}@educareer.edu"
        dept, base_skills, interests, target_role = dept_profiles[idx % len(dept_profiles)]
        semester = rng.randint(2, 8)
        attendance = round(rng.uniform(60.0, 98.0), 1)
        study_hrs = round(rng.uniform(6.0, 28.0), 1)
        assign_pct = round(rng.uniform(56.0, 100.0), 1)
        coding_hrs = round(rng.uniform(2.0, 20.0), 1)
        projects = rng.randint(1, 6)
        internships = rng.randint(0, 2) if semester >= 5 else 0
        backlogs = 0 if (attendance >= 74 and assign_pct >= 70) else rng.randint(1, 2)

        # Realistic GPA derived from engagement factors
        raw_gpa = (
            4.3
            + 0.024 * attendance
            + 0.062 * study_hrs
            + 0.015 * assign_pct
            + 0.03 * coding_hrs
            + 0.12 * projects
            - 0.65 * backlogs
            + rng.uniform(-0.30, 0.30)
        )
        gpa = round(max(4.8, min(9.85, raw_gpa)), 2)

        if gpa < 6.8 or attendance < 68.0 or backlogs >= 2:
            risk = "High Risk"
        elif gpa < 7.7 or attendance < 76.0 or backlogs == 1:
            risk = "Moderate Risk"
        else:
            risk = "On Track"

        skill_list = [s.strip() for s in base_skills.split(",")]
        chosen_skills = ", ".join(skill_list[: rng.randint(4, len(skill_list))])
        created = (now - timedelta(days=rng.randint(1, 90))).strftime("%Y-%m-%d %H:%M:%S")

        cur.execute(
            """
            INSERT INTO students (
                student_code, full_name, email, department, semester, gpa,
                attendance_pct, study_hours_per_week, assignments_completed_pct,
                coding_hours_per_week, projects_count, internships_count, backlogs,
                skills, interests, target_role, risk_level, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                f"EDU-{2026001 + idx}",
                full_name,
                email,
                dept,
                semester,
                gpa,
                attendance,
                study_hrs,
                assign_pct,
                coding_hrs,
                projects,
                internships,
                backlogs,
                chosen_skills,
                interests,
                target_role,
                risk,
                created,
            ),
        )

    # Seed admission inquiries
    admissions_seed = [
        ("Riya Deshmukh", "riya.d@mail.com", "B.Tech AI & Data Science", 92.4, 88.0, 8.5, 9.0, 91.2, "Strong Fit / Likely Admit", "Excellent quantitative aptitude and coding portfolio."),
        ("Kabir Malhotra", "kabir.m@mail.com", "B.Tech Computer Science", 86.0, 81.5, 7.0, 8.0, 78.4, "Competitive / Shortlisted", "Solid academic record; recommended interview round."),
        ("Tanisha Bose", "tanisha.b@mail.com", "M.Sc Data Analytics", 89.5, 84.0, 8.0, 8.8, 86.7, "Strong Fit / Likely Admit", "Strong statistical background and internship experience."),
        ("Omkar Kulkarni", "omkar.k@mail.com", "B.Tech Information Technology", 74.2, 68.0, 6.5, 7.2, 54.6, "Waitlist / Bridge Program", "Suggested foundational math & Python prep module."),
        ("Zoya Khan", "zoya.k@mail.com", "MBA Business Analytics", 91.0, 86.5, 9.0, 9.2, 93.5, "Strong Fit / Scholarship Eligible", "Merit scholarship tier 1 recommended."),
        ("Harshvardhan Rao", "harsh.r@mail.com", "B.Tech Computer Science", 79.8, 75.0, 7.5, 7.5, 67.8, "Competitive / Under Review", "Balanced profile; verify project documentation."),
    ]
    for row in admissions_seed:
        cur.execute(
            """
            INSERT INTO admission_inquiries (
                applicant_name, email, program_applied, high_school_pct,
                entrance_score, extracurricular_score, sop_score,
                predicted_probability, status, notes, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (*row, now.strftime("%Y-%m-%d %H:%M:%S")),
        )

    # Seed sample resume analyses
    resumes_seed = [
        ("Ananya Patel", "Machine Learning Engineer", "ananya_patel_cv.pdf", 84.5, 81.0, "Python, Scikit-Learn, Pandas, SQL, FastAPI, Git", "Docker, MLOps, Kubernetes"),
        ("Rohan Reddy", "Full-Stack Developer", "rohan_reddy_resume.docx", 78.0, 75.5, "React, JavaScript, Python, REST APIs, SQL", "TypeScript, Docker, CI/CD, Testing"),
        ("Sneha Nair", "Data Analyst", "sneha_nair_cv.pdf", 88.2, 86.0, "SQL, Python, Power BI, Tableau, Excel, Statistics", "A/B Testing, dbt"),
    ]
    for row in resumes_seed:
        cur.execute(
            """
            INSERT INTO resume_analyses (
                candidate_name, target_role, filename, ats_score,
                role_match_score, extracted_skills, missing_skills, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (*row, now.strftime("%Y-%m-%d %H:%M:%S")),
        )

    # Seed sample learning path
    sample_plan = [
        {"week": 1, "title": "Python & Statistical Foundations", "topics": ["NumPy vectorization", "Pandas data wrangling", "Probability & distributions"], "project": "EDA Notebook on Student Retention Dataset", "hours": 10, "completed": True},
        {"week": 2, "title": "Supervised ML & Evaluation", "topics": ["Linear/Logistic Regression", "Random Forests & Gradient Boosting", "Cross-validation & ROC-AUC"], "project": "Student GPA & Dropout Predictor", "hours": 10, "completed": True},
        {"week": 3, "title": "NLP & Vector Representations", "topics": ["Text preprocessing", "TF-IDF & Cosine Similarity", "Skill extraction pipelines"], "project": "Resume-to-Job Matcher Engine", "hours": 10, "completed": False},
        {"week": 4, "title": "FastAPI Deployment & MLOps", "topics": ["FastAPI REST endpoints", "Model serialization with joblib", "Dockerizing ML microservices"], "project": "Deploy End-to-End Inference API", "hours": 10, "completed": False},
    ]
    cur.execute(
        """
        INSERT INTO learning_paths (
            student_name, target_role, current_level, weekly_hours,
            duration_weeks, plan_json, progress_pct, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            "Ananya Patel",
            "Machine Learning Engineer",
            "Intermediate",
            10,
            4,
            json.dumps(sample_plan),
            50.0,
            now.strftime("%Y-%m-%d %H:%M:%S"),
        ),
    )

    # Seed sample interview sessions
    interview_seed = [
        (
            "Aarav Sharma",
            "Machine Learning Engineer",
            "Intermediate",
            "How do you handle class imbalance in a student dropout prediction dataset, and which evaluation metrics do you prioritize?",
            "I use stratified train-test splits, SMOTE or class_weight='balanced', and evaluate using F1-score, Precision-Recall AUC, and recall on the minority at-risk class rather than raw accuracy.",
            88.5,
            json.dumps({
                "technical_depth": 90,
                "clarity": 87,
                "relevance": 89,
                "strengths": ["Addressed stratified splitting", "Mentioned class_weight and PR-AUC/F1 instead of accuracy"],
                "improvements": ["Mention threshold tuning based on intervention cost"]
            }),
        ),
        (
            "Priya Iyer",
            "Full-Stack Developer",
            "Intermediate",
            "Explain how you design a REST API in FastAPI that remains responsive when running ML inference.",
            "I validate inputs with Pydantic, keep models pre-loaded in memory at startup instead of per request, and offload heavy tasks to async workers or background queues.",
            85.0,
            json.dumps({
                "technical_depth": 86,
                "clarity": 85,
                "relevance": 84,
                "strengths": ["Correctly noted model pre-loading and Pydantic validation", "Mentioned background queues"],
                "improvements": ["Discuss response caching and threadpool execution for CPU-bound sync models"]
            }),
        ),
    ]
    for row in interview_seed:
        cur.execute(
            """
            INSERT INTO interview_sessions (
                candidate_name, target_role, difficulty, question,
                answer, score, feedback_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (*row, now.strftime("%Y-%m-%d %H:%M:%S")),
        )
