"""Career Recommendation Engine: Multi-factor TF-IDF + Academic/Skill/Interest Matching."""

from __future__ import annotations

from typing import Any

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

CAREER_CATALOG: list[dict[str, Any]] = [
    {
        "role": "Machine Learning Engineer",
        "domain": "AI & Engineering",
        "min_gpa": 7.4,
        "salary_range": "$95,000 - $145,000",
        "growth_outlook": "+26% (Very High)",
        "core_skills": ["python", "scikit-learn", "machine learning", "pandas", "sql", "fastapi", "docker", "git"],
        "keywords": "ai machine learning neural networks mlops deployment models predictive nlp python",
        "summary": "Builds, optimizes, and deploys production ML models and intelligent inference APIs.",
    },
    {
        "role": "Data Scientist",
        "domain": "Analytics & AI",
        "min_gpa": 7.5,
        "salary_range": "$92,000 - $140,000",
        "growth_outlook": "+22% (Very High)",
        "core_skills": ["python", "statistics", "sql", "machine learning", "pandas", "data visualization", "nlp"],
        "keywords": "statistics experimentation analytics predictive modeling hypotheses research python data",
        "summary": "Transforms complex datasets into predictive insights, experiments, and strategic decisions.",
    },
    {
        "role": "Full-Stack Developer",
        "domain": "Software Engineering",
        "min_gpa": 6.8,
        "salary_range": "$82,000 - $130,000",
        "growth_outlook": "+17% (High)",
        "core_skills": ["javascript", "react", "python", "sql", "rest apis", "html", "css", "git"],
        "keywords": "web engineering frontend backend react apis ui databases scalable software",
        "summary": "Designs responsive user interfaces, backend APIs, and scalable cloud-ready web platforms.",
    },
    {
        "role": "Data Analyst",
        "domain": "Business & Data",
        "min_gpa": 6.5,
        "salary_range": "$68,000 - $105,000",
        "growth_outlook": "+19% (High)",
        "core_skills": ["sql", "excel", "power bi", "tableau", "python", "statistics", "communication"],
        "keywords": "bi dashboards reporting kpis sql visualization business intelligence insights",
        "summary": "Turns operational data into interactive BI dashboards, KPI tracking, and executive reports.",
    },
    {
        "role": "Cloud & DevOps Engineer",
        "domain": "Cloud Infrastructure",
        "min_gpa": 7.0,
        "salary_range": "$90,000 - $138,000",
        "growth_outlook": "+21% (Very High)",
        "core_skills": ["linux", "docker", "kubernetes", "aws", "ci/cd", "git", "python", "terraform"],
        "keywords": "cloud infrastructure aws automation containers kubernetes ci/cd reliability devops",
        "summary": "Automates cloud deployments, container orchestration, observability, and CI/CD pipelines.",
    },
    {
        "role": "AI Product & Strategy Analyst",
        "domain": "Product & Management",
        "min_gpa": 7.2,
        "salary_range": "$85,000 - $132,000",
        "growth_outlook": "+18% (High)",
        "core_skills": ["sql", "python", "communication", "statistics", "power bi", "product analytics"],
        "keywords": "product strategy roadmap user analytics growth business ai metrics leadership",
        "summary": "Bridges engineering, AI capabilities, and user needs to ship high-impact digital products.",
    },
]


def recommend_careers(
    skills_text: str,
    interests_text: str,
    department: str,
    gpa: float,
    projects_count: int = 2,
    internships_count: int = 0,
) -> list[dict[str, Any]]:
    """Rank career paths using TF-IDF similarity, skill overlap, and academic readiness."""
    student_skills = {s.strip().lower() for s in skills_text.split(",") if s.strip()}
    student_profile_doc = f"{department} {skills_text} {interests_text}".lower()

    docs = [student_profile_doc] + [
        f"{c['role']} {c['domain']} {' '.join(c['core_skills'])} {c['keywords']}".lower()
        for c in CAREER_CATALOG
    ]
    vec = TfidfVectorizer(stop_words="english")
    matrix = vec.fit_transform(docs)
    sims = cosine_similarity(matrix[0:1], matrix[1:])[0]

    ranked = []
    for idx, career in enumerate(CAREER_CATALOG):
        core = career["core_skills"]
        matched = [s for s in core if any(s in st or st in s for st in student_skills)]
        missing = [s for s in core if s not in matched]

        skill_ratio = len(matched) / max(1, len(core))
        gpa_factor = min(1.0, gpa / max(6.5, career["min_gpa"]))
        exp_factor = min(1.0, 0.4 + 0.15 * projects_count + 0.2 * internships_count)
        semantic_sim = float(sims[idx])

        match_pct = round(
            min(
                98.0,
                max(
                    24.0,
                    100.0 * (0.42 * skill_ratio + 0.28 * min(1.0, semantic_sim * 2.2) + 0.18 * gpa_factor + 0.12 * exp_factor),
                ),
            ),
            1,
        )

        ranked.append(
            {
                "role": career["role"],
                "domain": career["domain"],
                "match_score": match_pct,
                "salary_range": career["salary_range"],
                "growth_outlook": career["growth_outlook"],
                "summary": career["summary"],
                "matched_skills": [s.title() if len(s) > 3 else s.upper() for s in matched],
                "missing_skills": [s.title() if len(s) > 3 else s.upper() for s in missing],
                "gpa_ready": gpa >= career["min_gpa"],
                "min_recommended_gpa": career["min_gpa"],
            }
        )

    ranked.sort(key=lambda x: x["match_score"], reverse=True)
    return ranked
