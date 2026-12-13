"""AI Resume Analyzer: PDF/DOCX/Text parsing, TF-IDF role matching, ATS scoring, and skill extraction."""

from __future__ import annotations

import io
import re
from typing import Any

from docx import Document
from pypdf import PdfReader
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.services.llm_service import generate_llm_response

ROLE_PROFILES: dict[str, dict[str, Any]] = {
    "Machine Learning Engineer": {
        "required_skills": [
            "python", "scikit-learn", "pandas", "numpy", "machine learning",
            "deep learning", "sql", "fastapi", "docker", "git",
        ],
        "bonus_skills": ["pytorch", "tensorflow", "nlp", "mlops", "kubernetes", "aws", "statistics"],
        "description": (
            "Design, train, evaluate, and deploy production machine learning and NLP models using Python, "
            "scikit-learn, PyTorch or TensorFlow, SQL, FastAPI REST services, Docker containers, MLOps pipelines, and Git."
        ),
    },
    "Full-Stack Developer": {
        "required_skills": [
            "javascript", "typescript", "react", "python", "node.js",
            "html", "css", "sql", "rest apis", "git",
        ],
        "bonus_skills": ["fastapi", "next.js", "docker", "tailwind", "postgresql", "testing", "ci/cd"],
        "description": (
            "Build scalable web applications end-to-end with React, TypeScript, HTML, CSS, Tailwind, "
            "Python FastAPI or Node.js REST APIs, PostgreSQL/SQL databases, automated testing, Docker, and Git CI/CD."
        ),
    },
    "Data Analyst": {
        "required_skills": [
            "sql", "python", "excel", "power bi", "tableau",
            "pandas", "statistics", "data visualization",
        ],
        "bonus_skills": ["a/b testing", "dbt", "numpy", "communication", "etl", "dashboards"],
        "description": (
            "Analyze product and business datasets using SQL, Python, Pandas, Excel, Power BI, Tableau, "
            "statistical hypothesis testing, A/B testing, ETL workflows, and executive data visualization dashboards."
        ),
    },
    "Cloud & DevOps Engineer": {
        "required_skills": [
            "linux", "docker", "kubernetes", "aws", "ci/cd",
            "git", "python", "terraform", "networking",
        ],
        "bonus_skills": ["azure", "gcp", "github actions", "prometheus", "ansible", "bash"],
        "description": (
            "Automate cloud infrastructure, container orchestration, and reliable deployments using AWS, Docker, "
            "Kubernetes, Terraform, Linux administration, CI/CD pipelines, GitHub Actions, Python/Bash scripting, and monitoring."
        ),
    },
    "Data Scientist": {
        "required_skills": [
            "python", "sql", "statistics", "machine learning", "pandas",
            "scikit-learn", "data visualization", "nlp",
        ],
        "bonus_skills": ["deep learning", "experimentation", "a/b testing", "spark", "pytorch", "bayesian"],
        "description": (
            "Uncover actionable insights and build predictive statistical and ML models using Python, SQL, Pandas, "
            "scikit-learn, NLP, A/B experimentation, feature engineering, and compelling stakeholder storytelling."
        ),
    },
}

ALL_KNOWN_SKILLS = sorted(
    {
        s
        for profile in ROLE_PROFILES.values()
        for s in (profile["required_skills"] + profile["bonus_skills"])
    }
    | {"java", "c++", "flask", "django", "mongodb", "redis", "spark", "airflow", "llm", "rag"}
)


def extract_text_from_upload(filename: str, content_bytes: bytes) -> str:
    """Extract plain text from uploaded PDF, DOCX, or TXT resume."""
    lower = filename.lower()
    if lower.endswith(".pdf"):
        reader = PdfReader(io.BytesIO(content_bytes))
        return "\n".join(page.extract_text() or "" for page in reader.pages).strip()
    if lower.endswith(".docx"):
        doc = Document(io.BytesIO(content_bytes))
        return "\n".join(p.text for p in doc.paragraphs).strip()
    return content_bytes.decode("utf-8", errors="ignore").strip()


SKILL_DISPLAY = {
    "sql": "SQL",
    "nlp": "NLP",
    "aws": "AWS",
    "gcp": "GCP",
    "git": "Git",
    "ci/cd": "CI/CD",
    "html": "HTML",
    "css": "CSS",
    "llm": "LLM",
    "rag": "RAG",
    "mlops": "MLOps",
    "fastapi": "FastAPI",
    "numpy": "NumPy",
    "pytorch": "PyTorch",
    "rest apis": "REST APIs",
    "power bi": "Power BI",
    "a/b testing": "A/B Testing",
    "c++": "C++",
    "dbt": "dbt",
}


def _format_skill(skill: str) -> str:
    return SKILL_DISPLAY.get(skill.lower(), skill.title())


def _extract_skills(text: str) -> list[str]:
    lower = text.lower()
    found = []
    for skill in ALL_KNOWN_SKILLS:
        pattern = r"(?<![a-z0-9])" + re.escape(skill) + r"(?![a-z0-9])"
        if re.search(pattern, lower):
            found.append(_format_skill(skill))
    return sorted(set(found))


def _check_sections(text: str) -> dict[str, bool]:
    lower = text.lower()
    return {
        "Contact / Header": bool(re.search(r"(@|linkedin|github|\+?\d[\d\s\-]{7,})", lower)),
        "Education": any(k in lower for k in ["education", "b.tech", "bachelor", "master", "university", "gpa", "cgpa"]),
        "Technical Skills": any(k in lower for k in ["skills", "technologies", "tech stack", "tools"]),
        "Projects": any(k in lower for k in ["project", "built", "developed", "github"]),
        "Experience / Internships": any(k in lower for k in ["experience", "intern", "employment", "work history"]),
    }


async def analyze_resume(
    resume_text: str,
    target_role: str,
    candidate_name: str = "Candidate",
) -> dict[str, Any]:
    """Run TF-IDF similarity, ATS audit, skill gap detection, and optional LLM bullet feedback."""
    profile = ROLE_PROFILES.get(target_role, list(ROLE_PROFILES.values())[0])
    cleaned = re.sub(r"\s+", " ", resume_text).strip()
    words = cleaned.split()
    word_count = len(words)

    extracted = _extract_skills(cleaned)
    extracted_lower = {s.lower() for s in extracted}

    required_lower = [s.lower() for s in profile["required_skills"]]
    bonus_lower = [s.lower() for s in profile["bonus_skills"]]

    matched_required = [s for s in required_lower if s in extracted_lower]
    missing_required = [_format_skill(s) for s in required_lower if s not in extracted_lower]
    matched_bonus = [s for s in bonus_lower if s in extracted_lower]

    # TF-IDF cosine similarity between resume and role profile description + skill set
    role_corpus_doc = profile["description"] + " " + " ".join(required_lower * 2 + bonus_lower)
    vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
    tfidf = vectorizer.fit_transform([cleaned, role_corpus_doc])
    tfidf_sim = float(cosine_similarity(tfidf[0:1], tfidf[1:2])[0][0])

    # Quantifiable metrics check (numbers, %, $, x)
    metric_hits = len(re.findall(r"(\d+%|\$\d+|\d+x|\b\d{2,}\+?)", cleaned.lower()))
    sections = _check_sections(cleaned)
    section_score = sum(sections.values()) / len(sections)

    req_coverage = len(matched_required) / max(1, len(required_lower))
    bonus_coverage = len(matched_bonus) / max(1, len(bonus_lower))
    length_score = 1.0 if 180 <= word_count <= 850 else (0.75 if word_count >= 90 else 0.45)
    impact_score = min(1.0, metric_hits / 4.0)

    ats_score = round(
        min(
            98.0,
            max(
                22.0,
                100.0 * (0.35 * section_score + 0.30 * req_coverage + 0.20 * impact_score + 0.15 * length_score),
            ),
        ),
        1,
    )
    role_match_score = round(
        min(
            98.0,
            max(
                18.0,
                100.0 * (0.60 * req_coverage + 0.20 * min(1.0, bonus_coverage * 2.0) + 0.20 * min(1.0, tfidf_sim * 2.5)),
            ),
        ),
        1,
    )

    suggestions = []
    if missing_required:
        suggestions.append(f"Add or demonstrate missing core skills for {target_role}: {', '.join(missing_required[:5])}.")
    if metric_hits < 3:
        suggestions.append("Quantify project achievements with numbers (e.g., 'Reduced inference latency by 35%' or 'Achieved 91% F1-score').")
    for sec, present in sections.items():
        if not present:
            suggestions.append(f"Include a dedicated '{sec}' section to pass automated ATS parsers.")
    if word_count < 180:
        suggestions.append("Expand bullet points with technical architecture, tools used, and measurable outcomes (target 300-650 words).")
    if not suggestions:
        suggestions.append("Strong ATS structure and keyword alignment! Tailor your top 3 bullets to the specific job description.")

    # Optional LLM deep critique
    system_prompt = (
        "You are an expert technical recruiter and ATS resume coach. Provide 3 concise, high-impact "
        "improvements and 1 rewritten example bullet point tailored to the target role."
    )
    user_prompt = f"Target Role: {target_role}\nMissing Skills: {missing_required}\nResume:\n{cleaned[:3000]}"
    llm_feedback, provider = await generate_llm_response(system_prompt, user_prompt, max_tokens=380)

    return {
        "candidate_name": candidate_name,
        "target_role": target_role,
        "word_count": word_count,
        "ats_score": ats_score,
        "role_match_score": role_match_score,
        "tfidf_similarity": round(tfidf_sim, 3),
        "quantified_metrics_found": metric_hits,
        "sections_detected": sections,
        "extracted_skills": extracted,
        "missing_skills": missing_required,
        "suggestions": suggestions,
        "ai_critique": llm_feedback
        or (
            f"Local NLP Audit: Matched {len(matched_required)}/{len(required_lower)} core competencies for {target_role}. "
            f"Prioritize adding {', '.join(missing_required[:3]) if missing_required else 'quantified impact metrics'} "
            "and strong action verbs (Architected, Engineered, Optimized, Deployed)."
        ),
        "provider": provider,
    }
