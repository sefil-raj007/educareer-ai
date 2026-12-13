"""Personalized Learning Path Generator: Prerequisite-ordered weekly roadmap + LLM enrichment."""

from __future__ import annotations

from typing import Any

from app.services.llm_service import generate_llm_response

CURRICULUM_TEMPLATES: dict[str, list[dict[str, Any]]] = {
    "Machine Learning Engineer": [
        {"title": "Python, NumPy & Data Engineering", "topics": ["Vectorized NumPy", "Pandas pipelines", "SQL joins & aggregations"], "project": "Automated Student Telemetry Cleaner"},
        {"title": "Supervised ML & Model Validation", "topics": ["Linear & Logistic Regression", "Random Forests & Gradient Boosting", "Cross-validation & ROC-AUC"], "project": "Student GPA & Retention Predictor"},
        {"title": "Applied NLP & Recommender Systems", "topics": ["Tokenization & TF-IDF", "Cosine similarity matching", "Feature extraction"], "project": "Resume-to-Job Semantic Matcher"},
        {"title": "Deep Learning & Neural Architectures", "topics": ["PyTorch tensors & autograd", "Embeddings & Transformers", "Fine-tuning fundamentals"], "project": "Course FAQ Semantic Assistant"},
        {"title": "FastAPI Inference & MLOps", "topics": ["FastAPI REST endpoints", "Model serialization & versioning", "Docker containers & CI checks"], "project": "Containerized ML Prediction API"},
        {"title": "System Design & Portfolio Capstone", "topics": ["Latency & caching", "Monitoring data drift", "Technical documentation"], "project": "End-to-End EduCareer Capstone"},
    ],
    "Full-Stack Developer": [
        {"title": "Modern JavaScript, TypeScript & UI", "topics": ["ES6+ async patterns", "TypeScript strict types", "Responsive Tailwind layouts"], "project": "Interactive Student Analytics UI"},
        {"title": "React Architecture & State Management", "topics": ["Hooks & component patterns", "Form validation", "API integration"], "project": "Multi-Module Career Portal Frontend"},
        {"title": "Backend APIs with FastAPI & SQL", "topics": ["RESTful routing & Pydantic", "SQLite/PostgreSQL schema design", "Auth & error handling"], "project": "Student CRUD & Admissions API"},
        {"title": "Testing, Security & Performance", "topics": ["Pytest & integration tests", "OWASP basics & .env secrets", "Query indexing"], "project": "Automated API Test Suite"},
        {"title": "Cloud Deployment & CI/CD", "topics": ["Docker Compose", "GitHub Actions workflows", "Static asset optimization"], "project": "Production-Ready Web Deployment"},
    ],
    "Data Analyst": [
        {"title": "Advanced SQL & Relational Modeling", "topics": ["Window functions", "CTEs & subqueries", "KPI cohort queries"], "project": "University Enrollment Funnel Analysis"},
        {"title": "Python & Pandas Exploratory Analysis", "topics": ["Data cleaning & imputation", "Groupby aggregations", "Outlier detection"], "project": "Academic Performance EDA Report"},
        {"title": "Statistics & A/B Experimentation", "topics": ["Hypothesis testing", "Confidence intervals", "Correlation vs causation"], "project": "Intervention Impact Study"},
        {"title": "BI Dashboards & Storytelling", "topics": ["Power BI / Tableau / Chart.js", "Executive KPI design", "Actionable recommendations"], "project": "Interactive Campus Leadership Dashboard"},
    ],
    "Cloud & DevOps Engineer": [
        {"title": "Linux, Networking & Shell Scripting", "topics": ["Permissions & systemd", "DNS, HTTP & TLS", "Bash & Python automation"], "project": "Server Health & Log Monitor"},
        {"title": "Containers & Docker Best Practices", "topics": ["Multi-stage Dockerfiles", "Docker Compose networks", "Image security"], "project": "Multi-Service App Containerization"},
        {"title": "CI/CD Pipelines & Infrastructure as Code", "topics": ["GitHub Actions", "Terraform fundamentals", "Secret management"], "project": "Zero-Downtime CI/CD Pipeline"},
        {"title": "Kubernetes & Observability", "topics": ["Pods, Deployments & Services", "Prometheus & Grafana", "Auto-scaling"], "project": "Managed Cluster Deployment"},
    ],
    "Data Scientist": [
        {"title": "Probability, Statistics & EDA", "topics": ["Distributions & Bayes theorem", "Pandas & Seaborn", "Missing data strategies"], "project": "Admission Equity & Trend Audit"},
        {"title": "Predictive Modeling & Feature Engineering", "topics": ["Scikit-learn pipelines", "Tree ensembles", "SHAP & feature importance"], "project": "Explainable Dropout Risk Engine"},
        {"title": "NLP & Unstructured Text Analytics", "topics": ["TF-IDF & topic modeling", "LLM prompt evaluation", "Semantic search"], "project": "Career Skill Taxonomy Miner"},
        {"title": "Experimentation & Decision Science", "topics": ["A/B test sizing", "Causal inference basics", "Stakeholder presentation"], "project": "Executive Model Impact Brief"},
    ],
}


async def generate_learning_path(
    student_name: str,
    target_role: str,
    current_level: str,
    weekly_hours: int,
    duration_weeks: int,
    known_skills: str = "",
) -> dict[str, Any]:
    """Generate a personalized week-by-week learning roadmap adapted to level and known skills."""
    modules = CURRICULUM_TEMPLATES.get(target_role, CURRICULUM_TEMPLATES["Machine Learning Engineer"])
    known_set = {s.strip().lower() for s in known_skills.split(",") if s.strip()}

    # Adapt starting depth based on current_level
    start_idx = 0
    if current_level.lower() == "advanced" and len(modules) > 2:
        start_idx = 1

    plan: list[dict[str, Any]] = []
    for week_num in range(1, duration_weeks + 1):
        mod = modules[(start_idx + week_num - 1) % len(modules)]
        cycle_note = "" if (start_idx + week_num - 1) < len(modules) else " (Applied Mastery Sprint)"
        filtered_topics = [
            t for t in mod["topics"]
            if not any(ks in t.lower() for ks in known_set)
        ] or mod["topics"]

        plan.append(
            {
                "week": week_num,
                "title": f"{mod['title']}{cycle_note}",
                "topics": filtered_topics,
                "project": mod["project"],
                "hours": weekly_hours,
                "completed": False,
            }
        )

    system_prompt = (
        "You are a technical mentor. Give a brief 2-sentence study strategy tip tailored to the learner's "
        "target role, level, and weekly hours."
    )
    user_prompt = (
        f"Learner: {student_name}, Role: {target_role}, Level: {current_level}, "
        f"Hours/week: {weekly_hours}, Weeks: {duration_weeks}, Known skills: {known_skills or 'None specified'}."
    )
    ai_tip, provider = await generate_llm_response(system_prompt, user_prompt, max_tokens=200)

    return {
        "student_name": student_name,
        "target_role": target_role,
        "current_level": current_level,
        "weekly_hours": weekly_hours,
        "duration_weeks": duration_weeks,
        "total_hours": weekly_hours * duration_weeks,
        "plan": plan,
        "mentor_tip": ai_tip
        or (
            f"Dedicate ~60% of your {weekly_hours} hrs/week to building each week's hands-on project and "
            f"40% to core theory. Document every milestone on GitHub to strengthen your {target_role} portfolio."
        ),
        "provider": provider,
    }
