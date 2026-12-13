"""Generate System Architecture Diagram and 12-section Project Documentation (DOCX + PDF)."""

from __future__ import annotations

import base64
import json
import os
import subprocess
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.patches as patches
import matplotlib.pyplot as plt
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

DOCS_DIR = ROOT_DIR / "docs"
DOCS_DIR.mkdir(parents=True, exist_ok=True)
SCREENSHOT_DIR = ROOT_DIR / "submission" / "screenshots"
METRICS_PATH = ROOT_DIR / "models" / "model_metrics.json"
ARCH_IMG_PATH = DOCS_DIR / "system_architecture.png"


def generate_architecture_diagram() -> Path:
    """Create a clean layered system architecture diagram PNG using Matplotlib."""
    fig, ax = plt.subplots(figsize=(11, 6.2), dpi=200)
    ax.set_xlim(0, 11)
    ax.set_ylim(0, 6.2)
    ax.axis("off")
    fig.patch.set_facecolor("#F8FAFC")

    def draw_box(x, y, w, h, title, subtitle, bg, border, title_color="#0F172A"):
        box = patches.FancyBboxPatch(
            (x, y), w, h,
            boxstyle="round,pad=0.08,rounding_size=0.14",
            facecolor=bg, edgecolor=border, linewidth=1.6,
        )
        ax.add_patch(box)
        ax.text(x + w / 2, y + h * 0.64, title, ha="center", va="center", fontsize=9.5, fontweight="bold", color=title_color)
        ax.text(x + w / 2, y + h * 0.30, subtitle, ha="center", va="center", fontsize=7.6, color="#334155")

    ax.text(5.5, 5.88, "EduCareer AI — Layered System Architecture", ha="center", va="center", fontsize=13.5, fontweight="bold", color="#0F172A")

    # Layer 1: Presentation
    draw_box(0.5, 4.75, 10.0, 0.8, "Presentation Layer (Responsive Web SPA)", "HTML5  •  Tailwind CSS  •  Vanilla ES6+  •  Chart.js 4.4  •  8 Interactive Module Views", "#EFF6FF", "#2563EB", "#1E3A8A")

    # Layer 2: API Gateway
    draw_box(0.5, 3.55, 10.0, 0.78, "API & Orchestration Layer (FastAPI + Pydantic v2)", "/api/dashboard   •   /api/admissions   •   /api/students   •   /api/performance   •   /api/resume   •   /api/career   •   /api/learning   •   /api/interview", "#ECFEFF", "#0891B2", "#164E63")

    # Layer 3: AI/ML Engines
    draw_box(0.5, 1.85, 3.1, 1.25, "Predictive ML Engine", "GradientBoosting (GPA)\nRandomForest (Risk & Admit)\njoblib Model Artifacts", "#F0FDF4", "#16A34A", "#14532D")
    draw_box(3.95, 1.85, 3.1, 1.25, "NLP & Matching Engine", "TF-IDF Vectorizer + Cosine\nPDF/DOCX Skill Extractor\nATS & Rubric Scorer", "#F5F3FF", "#7C3AED", "#4C1D95")
    draw_box(7.4, 1.85, 3.1, 1.25, "Hybrid LLM Service", "Google Gemini / OpenAI\nAsync httpx Client\nDeterministic Local Fallback", "#FFF7ED", "#EA580C", "#7C2D12")

    # Layer 4: Data & Persistence
    draw_box(0.5, 0.35, 4.8, 0.95, "Relational Persistence (SQLite)", "educareer.db: students, admission_inquiries,\nlearning_paths, interview_sessions, resume_analyses", "#F1F5F9", "#475569", "#0F172A")
    draw_box(5.7, 0.35, 4.8, 0.95, "Datasets & Model Registry", "student_performance_dataset.csv (1,500 rows)\nadmission_dataset.csv (1,200 rows) + model_metrics.json", "#F1F5F9", "#475569", "#0F172A")

    # Arrows
    arrow_kw = dict(arrowstyle="-|>,head_width=0.22,head_length=0.3", lw=1.4, color="#475569")
    ax.annotate("", xy=(5.5, 4.38), xytext=(5.5, 4.72), arrowprops=arrow_kw)
    ax.annotate("", xy=(2.05, 3.15), xytext=(3.0, 3.52), arrowprops=arrow_kw)
    ax.annotate("", xy=(5.5, 3.15), xytext=(5.5, 3.52), arrowprops=arrow_kw)
    ax.annotate("", xy=(8.95, 3.15), xytext=(8.0, 3.52), arrowprops=arrow_kw)
    ax.annotate("", xy=(2.9, 1.35), xytext=(2.4, 1.82), arrowprops=arrow_kw)
    ax.annotate("", xy=(4.5, 1.35), xytext=(5.2, 1.82), arrowprops=arrow_kw)
    ax.annotate("", xy=(7.8, 1.35), xytext=(2.6, 1.82), arrowprops=arrow_kw)

    plt.tight_layout()
    plt.savefig(ARCH_IMG_PATH, dpi=200, bbox_inches="tight")
    plt.close(fig)
    return ARCH_IMG_PATH


def _set_cell_bg(cell, hex_color: str) -> None:
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def _add_table(doc: Document, headers: list[str], rows: list[list[str]]) -> None:
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"
    for idx, h in enumerate(headers):
        cell = table.rows[0].cells[idx]
        _set_cell_bg(cell, "1E3A8A")
        p = cell.paragraphs[0]
        run = p.add_run(h)
        run.bold = True
        run.font.size = Pt(9.5)
        run.font.color.rgb = RGBColor(255, 255, 255)
    for r_idx, row in enumerate(rows):
        bg = "F8FAFC" if r_idx % 2 == 1 else "FFFFFF"
        for c_idx, val in enumerate(row):
            cell = table.rows[r_idx + 1].cells[c_idx]
            _set_cell_bg(cell, bg)
            p = cell.paragraphs[0]
            run = p.add_run(str(val))
            run.font.size = Pt(9)
    doc.add_paragraph()


def _add_heading(doc: Document, num: str, title: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.space_after = Pt(4)
    r1 = p.add_run(f"{num}  ")
    r1.bold = True
    r1.font.size = Pt(13)
    r1.font.color.rgb = RGBColor(13, 148, 136)
    r2 = p.add_run(title)
    r2.bold = True
    r2.font.size = Pt(13.5)
    r2.font.color.rgb = RGBColor(15, 23, 42)


def build_sections_data(metrics: dict) -> dict:
    gpa_m = metrics["models"]["gpa_regressor"]
    risk_m = metrics["models"]["risk_classifier"]
    adm_m = metrics["models"]["admission_classifier"]
    ds_perf = metrics["datasets"]["student_performance"]
    ds_adm = metrics["datasets"]["admission"]
    return {"gpa_m": gpa_m, "risk_m": risk_m, "adm_m": adm_m, "ds_perf": ds_perf, "ds_adm": ds_adm}


def generate_docx(metrics: dict) -> Path:
    d = build_sections_data(metrics)
    doc = Document()
    for sec in doc.sections:
        sec.top_margin = Inches(0.75)
        sec.bottom_margin = Inches(0.75)
        sec.left_margin = Inches(0.8)
        sec.right_margin = Inches(0.8)

    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(10.5)

    # Cover Header
    title_p = doc.add_paragraph()
    title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_sub = title_p.add_run("PROBLEM STATEMENT 01  •  PROJECT DOCUMENTATION\n")
    r_sub.bold = True
    r_sub.font.size = Pt(10)
    r_sub.font.color.rgb = RGBColor(13, 148, 136)

    r_title = title_p.add_run("EduCareer AI\n")
    r_title.bold = True
    r_title.font.size = Pt(24)
    r_title.font.color.rgb = RGBColor(15, 23, 42)

    r_desc = title_p.add_run("AI-Powered Education & Career Intelligence Platform\n")
    r_desc.font.size = Pt(13)
    r_desc.font.color.rgb = RGBColor(37, 99, 235)

    meta_p = doc.add_paragraph()
    meta_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    meta_r = meta_p.add_run(
        f"Tech Stack: FastAPI • scikit-learn • TF-IDF NLP • SQLite • Tailwind CSS • Chart.js\n"
        f"Models Trained: {metrics['trained_at']}  |  Hybrid Mode: Local ML + Optional Gemini / OpenAI API"
    )
    meta_r.font.size = Pt(9.5)
    meta_r.font.color.rgb = RGBColor(100, 116, 139)

    # 01 Project Overview
    _add_heading(doc, "01", "Project Overview")
    doc.add_paragraph(
        "EduCareer AI is an end-to-end, full-stack intelligent platform that bridges university academic operations "
        "with student career readiness. Rather than forcing students and faculty to juggle disconnected spreadsheets, "
        "admission portals, resume checkers, and interview prep tools, EduCareer AI unifies seven AI-driven modules "
        "inside a single cohesive web application backed by real scikit-learn predictive models, TF-IDF semantic "
        "matching, SQLite persistence, and optional Google Gemini / OpenAI LLM augmentation."
    )

    # 02 Problem Statement
    _add_heading(doc, "02", "Problem Statement")
    doc.add_paragraph(
        "Problem Statement 01 — AI-Powered Education & Career Intelligence Platform calls for an integrated solution "
        "covering the complete student lifecycle from admission to job placement across seven core capabilities:"
    )
    for item in [
        "AI Admission Assistant: Automated eligibility scoring, scholarship assessment, and applicant Q&A.",
        "Smart Student Management: Centralized academic records, attendance tracking, and cohort risk flagging.",
        "Student Performance Prediction: Early identification of at-risk learners and GPA forecasting.",
        "AI Resume Analyzer: Automated ATS audit, skill extraction, and role alignment scoring.",
        "Career Recommendation Engine: Data-driven matching of skills, GPA, and interests to industry roles.",
        "Personalized Learning Path Generator: Structured, week-by-week upskilling roadmaps with progress tracking.",
        "AI Interview Preparation Assistant: Role-specific mock interviews with automated rubric evaluation.",
    ]:
        doc.add_paragraph(item, style="List Bullet")

    # 03 Proposed Solution
    _add_heading(doc, "03", "Proposed Solution")
    doc.add_paragraph(
        "We engineered a modular FastAPI + scikit-learn platform featuring a dual-mode intelligence engine. "
        "All predictive analytics (GPA regression, dropout risk classification, admission scoring) and NLP tasks "
        "(TF-IDF resume-to-role similarity, skill-gap extraction, interview concept rubric scoring) run 100% locally "
        "with zero external dependencies or API fees. When a GEMINI_API_KEY or OPENAI_API_KEY is supplied in .env, "
        "the unified LLM service seamlessly enriches admission counseling, resume bullet critiques, study coaching, "
        "and mock interview feedback while automatically falling back to deterministic local engines if offline."
    )

    # 04 System Architecture
    _add_heading(doc, "04", "System Architecture")
    doc.add_paragraph(
        "The platform follows a clean four-layer architecture separating the browser SPA, REST API routing & validation, "
        "machine learning / NLP inference engines, and SQLite / artifact storage:"
    )
    if ARCH_IMG_PATH.exists():
        p_img = doc.add_paragraph()
        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_img.add_run().add_picture(str(ARCH_IMG_PATH), width=Inches(6.5))

    # 05 Technologies and Tools Used
    _add_heading(doc, "05", "Technologies and Tools Used")
    _add_table(
        doc,
        ["Layer", "Technology / Library", "Purpose in EduCareer AI"],
        [
            ["Backend API", "Python 3.12, FastAPI 0.115, Uvicorn, Pydantic v2", "Async REST APIs, schema validation, OpenAPI/Swagger docs"],
            ["Machine Learning", "scikit-learn 1.6, NumPy 2.2, Pandas 2.2, joblib", "GradientBoostingRegressor, RandomForestClassifier, TF-IDF"],
            ["Document Parsing", "pypdf 5.1, python-docx 1.1", "PDF/DOCX resume text extraction and automated documentation"],
            ["Database", "SQLite 3 (educareer.db)", "ACID persistence for students, admissions, resumes, paths, interviews"],
            ["Frontend UI", "HTML5, Tailwind CSS, Vanilla ES6+, Chart.js 4.4", "Responsive multi-module SPA with interactive charts"],
            ["LLM Integration", "httpx 0.28, python-dotenv 1.0", "Optional Google Gemini / OpenAI REST calls via .env config"],
        ],
    )

    # 06 Implementation Methodology
    _add_heading(doc, "06", "Implementation Methodology")
    doc.add_paragraph(
        "Development followed an iterative, test-driven modular methodology: "
        "(1) Schema & Seed Design — designed five relational SQLite tables in app/database.py and seeded 45 realistic "
        "multi-department student profiles plus sample admissions, resumes, learning paths, and interview sessions; "
        "(2) ML Pipeline — built app/ml/train_models.py to generate calibrated synthetic datasets, train and evaluate "
        "models on 80/20 stratified holdouts, and serialize joblib artifacts; "
        "(3) Modular Routers — isolated each of the 7 capabilities into dedicated FastAPI routers under app/routers/; "
        "(4) Interactive SPA & Verification — built a unified Tailwind/Chart.js frontend and verified all endpoints with "
        "end-to-end TestClient smoke tests (tests/test_api.py)."
    )

    # 07 AI/ML Model Details
    _add_heading(doc, "07", "AI/ML Model Details")
    _add_table(
        doc,
        ["Model", "Algorithm", "Holdout Evaluation Metrics", "Key Predictors"],
        [
            [
                "GPA Predictor",
                d["gpa_m"]["algorithm"],
                f"R² = {d['gpa_m']['r2_score']}, RMSE = {d['gpa_m']['rmse']}, MAE = {d['gpa_m']['mae']}",
                ", ".join(list(d["gpa_m"]["feature_importances"].keys())[:4]),
            ],
            [
                "Academic Risk Classifier",
                d["risk_m"]["algorithm"],
                f"Accuracy = {d['risk_m']['accuracy_pct']}%, Weighted F1 = {d['risk_m']['f1_weighted']}",
                "Attendance, Previous GPA, Assignments, Backlogs",
            ],
            [
                "Admission Classifier",
                d["adm_m"]["algorithm"],
                f"Accuracy = {d['adm_m']['accuracy_pct']}%, F1 = {d['adm_m']['f1_score']}, ROC-AUC = {d['adm_m']['roc_auc']}",
                ", ".join(list(d["adm_m"]["feature_importances"].keys())[:4]),
            ],
            [
                "Resume & Career NLP",
                "TfidfVectorizer (1-2 ngrams) + Cosine Similarity",
                "Deterministic lexical + semantic scoring + section audit",
                "Core/bonus skill overlap, quantified impact metrics, GPA",
            ],
        ],
    )

    # 08 Dataset Information
    _add_heading(doc, "08", "Dataset Information")
    _add_table(
        doc,
        ["Dataset File", "Total Rows", "Train / Test Split", "Features & Target"],
        [
            [
                d["ds_perf"]["file"],
                str(d["ds_perf"]["rows"]),
                f"{d['ds_perf']['train_rows']} / {d['ds_perf']['test_rows']} (stratified 80/20)",
                "8 academic & engagement features -> final_gpa (continuous) & risk_label (3 classes)",
            ],
            [
                d["ds_adm"]["file"],
                str(d["ds_adm"]["rows"]),
                f"{d['ds_adm']['train_rows']} / {d['ds_adm']['test_rows']} (stratified 80/20)",
                f"6 applicant features -> admitted (binary; acceptance rate {d['ds_adm']['acceptance_rate_pct']}%)",
            ],
            [
                "educareer.db (SQLite)",
                "45 students + operational logs",
                "Live transactional store",
                "Students, admission_inquiries, resume_analyses, learning_paths, interview_sessions",
            ],
        ],
    )

    # 09 API Integrations
    _add_heading(doc, "09", "API Integrations")
    _add_table(
        doc,
        ["Endpoint", "Method", "Description"],
        [
            ["/api/dashboard, /api/models/metrics", "GET", "Institutional KPIs, cohort charts, and live ML evaluation metrics"],
            ["/api/admissions/predict, /api/admissions/ask", "POST", "Admission probability prediction and AI Counselor Q&A"],
            ["/api/students, /api/students/{id}", "GET, POST, DELETE", "Search, filter, enroll, and remove student records"],
            ["/api/performance/predict", "POST", "Final GPA forecast, risk probabilities, and intervention plan"],
            ["/api/resume/analyze", "POST", "Multipart PDF/DOCX/TXT upload or text ATS & role-match audit"],
            ["/api/career/recommend", "POST", "Ranked career paths with salary, outlook, and skill gaps"],
            ["/api/learning/generate, .../milestone", "POST, PATCH", "Weekly roadmap generation and persisted milestone toggles"],
            ["/api/interview/question, .../evaluate", "GET, POST", "Role/difficulty question fetch and NLP rubric answer scoring"],
        ],
    )
    doc.add_paragraph(
        "External LLM Integration: app/services/llm_service.py integrates Google Gemini (generativelanguage.googleapis.com) "
        "and OpenAI (api.openai.com/v1/chat/completions) via async httpx calls configured strictly through .env "
        "(.env.example provided; no secrets committed)."
    )

    # 10 Screenshots of the Application
    _add_heading(doc, "10", "Screenshots of the Application")
    doc.add_paragraph("Below are live screenshots captured from the running EduCareer AI web application:")
    captions = [
        ("01_executive_dashboard.png", "Figure 1: Executive Dashboard — Institutional KPIs, Department Cohort Chart, Risk Doughnut & ML Benchmarks"),
        ("02_ai_admission_assistant.png", "Figure 2: AI Admission Assistant — Probability Predictor, Scholarship Tier & AI Counselor Q&A"),
        ("03_smart_student_management.png", "Figure 3: Smart Student Management — Searchable Directory, Filters & Automated Risk Flags"),
        ("04_student_performance_prediction.png", "Figure 4: Student Performance Prediction — GPA Forecasting, Risk Probabilities & Feature Importances"),
        ("05_ai_resume_analyzer.png", "Figure 5: AI Resume Analyzer — ATS Score, Role Match, Extracted vs. Missing Skills & AI Feedback"),
        ("06_career_recommendation_engine.png", "Figure 6: Career Recommendation Engine — Ranked Career Cards & Compatibility Comparison Chart"),
        ("07_learning_path_generator.png", "Figure 7: Personalized Learning Path Generator — Adaptive Weekly Roadmap & Persisted Milestones"),
        ("08_ai_interview_prep.png", "Figure 8: AI Interview Preparation Assistant — Mock Prompt, Rubric Scores & Practice History"),
    ]
    for fname, cap in captions:
        img_path = SCREENSHOT_DIR / fname
        if img_path.exists():
            p_i = doc.add_paragraph()
            p_i.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p_i.add_run().add_picture(str(img_path), width=Inches(6.4))
            p_c = doc.add_paragraph(cap)
            p_c.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p_c.runs[0].italic = True
            p_c.runs[0].font.size = Pt(9)
            p_c.runs[0].font.color.rgb = RGBColor(71, 85, 105)

    # 11 Challenges Faced
    _add_heading(doc, "11", "Challenges Faced")
    for ch in [
        "Offline-First Reliability vs. LLM Richness: Designing every AI workflow so judges and evaluators get instant, accurate responses without requiring paid API keys, while still supporting Gemini/OpenAI upgrades via .env.",
        "Heterogeneous Resume Formats: Normalizing inconsistent formatting across PDF, DOCX, and plain-text resumes while avoiding false negatives on multi-word technical skills (e.g., 'Machine Learning', 'Power BI').",
        "Calibrating Synthetic Training Data: Ensuring realistic correlations between attendance, study hours, backlogs, and GPA so GradientBoosting feature importances align with real educational domain intuition.",
        "Unified UX Across 7 Complex Workflows: Organizing 7 distinct analytical modules into an uncluttered single-page workspace with fast chart transitions and SQLite state persistence.",
    ]:
        doc.add_paragraph(ch, style="List Bullet")

    # 12 Future Enhancements
    _add_heading(doc, "12", "Future Enhancements")
    for fe in [
        "LMS & ERP Connectors: Live OAuth sync with Canvas, Moodle, and Google Classroom for automated attendance and grade ingestion.",
        "Vector Database RAG Counseling: Index university handbooks and live job-board postings in Chroma/FAISS for grounded semantic Q&A.",
        "Voice & Video Mock Interviews: Add WebRTC + speech-to-text fluency, pacing, and confidence analytics.",
        "Role-Based Multi-Tenant Portal: Separate Student, Faculty Mentor, and Placement Officer workspaces with institutional SSO.",
    ]:
        doc.add_paragraph(fe, style="List Bullet")

    docx_path = DOCS_DIR / "EduCareer_AI_Documentation.docx"
    doc.save(docx_path)
    return docx_path


def _img_data_uri(path: Path) -> str:
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{b64}"


def generate_pdf_via_edge(metrics: dict) -> Path:
    """Render a print-styled 12-section HTML document and convert to crisp PDF via Edge headless."""
    d = build_sections_data(metrics)
    arch_uri = _img_data_uri(ARCH_IMG_PATH) if ARCH_IMG_PATH.exists() else ""

    captions = [
        ("01_executive_dashboard.png", "Figure 1: Executive Dashboard — Institutional KPIs, Department Cohort Chart, Risk Doughnut & ML Benchmarks"),
        ("02_ai_admission_assistant.png", "Figure 2: AI Admission Assistant — Probability Predictor, Scholarship Tier & AI Counselor Q&A"),
        ("03_smart_student_management.png", "Figure 3: Smart Student Management — Searchable Directory, Filters & Automated Risk Flags"),
        ("04_student_performance_prediction.png", "Figure 4: Student Performance Prediction — GPA Forecasting, Risk Probabilities & Feature Importances"),
        ("05_ai_resume_analyzer.png", "Figure 5: AI Resume Analyzer — ATS Score, Role Match, Extracted vs. Missing Skills & AI Feedback"),
        ("06_career_recommendation_engine.png", "Figure 6: Career Recommendation Engine — Ranked Career Cards & Compatibility Comparison Chart"),
        ("07_learning_path_generator.png", "Figure 7: Personalized Learning Path Generator — Adaptive Weekly Roadmap & Persisted Milestones"),
        ("08_ai_interview_prep.png", "Figure 8: AI Interview Preparation Assistant — Mock Prompt, Rubric Scores & Practice History"),
    ]
    figs_html = ""
    for fname, cap in captions:
        p = SCREENSHOT_DIR / fname
        if p.exists():
            figs_html += f"""
            <div class="figure-block">
              <img src="{_img_data_uri(p)}" alt="{cap}" />
              <div class="caption">{cap}</div>
            </div>"""

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<style>
  @page {{ size: A4; margin: 16mm 16mm 16mm 16mm; }}
  body {{ font-family: 'Segoe UI', Arial, sans-serif; color: #0f172a; line-height: 1.5; font-size: 10.5pt; margin: 0; }}
  .cover {{ text-align: center; padding: 22px 16px; border-bottom: 2px solid #e2e8f0; margin-bottom: 18px; background: linear-gradient(135deg, #f0fdfa, #eff6ff); border-radius: 10px; }}
  .badge {{ display: inline-block; font-size: 8.5pt; font-weight: 700; color: #0d9488; letter-spacing: 0.08em; text-transform: uppercase; }}
  h1 {{ font-size: 24pt; margin: 6px 0 4px; color: #0f172a; }}
  .subtitle {{ font-size: 12pt; color: #1d4ed8; font-weight: 600; margin-bottom: 8px; }}
  .meta {{ font-size: 8.8pt; color: #475569; }}
  h2 {{ font-size: 13pt; color: #0f172a; border-bottom: 1.5px solid #cbd5e1; padding-bottom: 4px; margin-top: 18px; page-break-after: avoid; }}
  h2 span {{ color: #0d9488; margin-right: 6px; }}
  table {{ width: 100%; border-collapse: collapse; margin: 10px 0 14px; font-size: 9pt; page-break-inside: avoid; }}
  th {{ background: #1e3a8a; color: #fff; text-align: left; padding: 6px 8px; }}
  td {{ border: 1px solid #cbd5e1; padding: 6px 8px; vertical-align: top; }}
  tr:nth-child(even) td {{ background: #f8fafc; }}
  ul {{ margin: 6px 0 12px 18px; }}
  li {{ margin-bottom: 4px; }}
  .figure-block {{ text-align: center; margin: 12px 0 16px; page-break-inside: avoid; }}
  .figure-block img {{ max-width: 100%; border: 1px solid #cbd5e1; border-radius: 6px; }}
  .caption {{ font-size: 8.5pt; font-style: italic; color: #475569; margin-top: 4px; }}
</style>
</head>
<body>
  <div class="cover">
    <div class="badge">Problem Statement 01 • Project Documentation</div>
    <h1>EduCareer AI</h1>
    <div class="subtitle">AI-Powered Education &amp; Career Intelligence Platform</div>
    <div class="meta">Tech Stack: FastAPI • scikit-learn • TF-IDF NLP • SQLite • Tailwind CSS • Chart.js<br/>Models Trained: {metrics['trained_at']} | Hybrid Mode: Local ML + Optional Gemini / OpenAI API</div>
  </div>

  <h2><span>01</span> Project Overview</h2>
  <p>EduCareer AI is an end-to-end, full-stack intelligent platform that bridges university academic operations with student career readiness. It unifies seven AI-driven workflows inside a cohesive web application backed by real scikit-learn predictive models, TF-IDF semantic matching, SQLite persistence, and optional Google Gemini / OpenAI LLM augmentation.</p>

  <h2><span>02</span> Problem Statement</h2>
  <p>Problem Statement 01 — AI-Powered Education &amp; Career Intelligence Platform requires an integrated solution covering the entire student lifecycle across seven capabilities:</p>
  <ul>
    <li><strong>AI Admission Assistant:</strong> Automated eligibility scoring, scholarship assessment, and applicant Q&amp;A.</li>
    <li><strong>Smart Student Management:</strong> Centralized academic records, attendance tracking, and cohort risk flagging.</li>
    <li><strong>Student Performance Prediction:</strong> Early identification of at-risk learners and GPA forecasting.</li>
    <li><strong>AI Resume Analyzer:</strong> Automated ATS audit, skill extraction, and role alignment scoring.</li>
    <li><strong>Career Recommendation Engine:</strong> Data-driven matching of skills, GPA, and interests to industry roles.</li>
    <li><strong>Personalized Learning Path Generator:</strong> Structured week-by-week upskilling roadmaps with progress tracking.</li>
    <li><strong>AI Interview Preparation Assistant:</strong> Role-specific mock interviews with automated rubric evaluation.</li>
  </ul>

  <h2><span>03</span> Proposed Solution</h2>
  <p>We engineered a modular FastAPI + scikit-learn platform featuring a dual-mode intelligence engine. All predictive analytics (GPA regression, dropout risk classification, admission scoring) and NLP tasks (TF-IDF resume-to-role similarity, skill-gap extraction, interview concept rubric scoring) run 100% locally with zero external API dependencies. When a <code>GEMINI_API_KEY</code> or <code>OPENAI_API_KEY</code> is supplied in <code>.env</code>, the unified LLM service enriches counseling, resume critiques, and interview feedback, automatically falling back to local engines offline.</p>

  <h2><span>04</span> System Architecture</h2>
  <p>The platform uses a clean four-layer architecture separating the browser SPA, REST API routing &amp; validation, ML/NLP inference engines, and SQLite/model persistence:</p>
  <div class="figure-block"><img src="{arch_uri}" alt="System Architecture" /><div class="caption">EduCareer AI Layered System Architecture</div></div>

  <h2><span>05</span> Technologies and Tools Used</h2>
  <table>
    <tr><th>Layer</th><th>Technology / Library</th><th>Purpose in EduCareer AI</th></tr>
    <tr><td>Backend API</td><td>Python 3.12, FastAPI 0.115, Uvicorn, Pydantic v2</td><td>Async REST APIs, schema validation, OpenAPI/Swagger docs</td></tr>
    <tr><td>Machine Learning</td><td>scikit-learn 1.6, NumPy 2.2, Pandas 2.2, joblib</td><td>GradientBoostingRegressor, RandomForestClassifier, TF-IDF</td></tr>
    <tr><td>Document Parsing</td><td>pypdf 5.1, python-docx 1.1</td><td>PDF/DOCX resume text extraction &amp; DOCX report builder</td></tr>
    <tr><td>Database</td><td>SQLite 3 (educareer.db)</td><td>ACID persistence for students, admissions, resumes, paths, interviews</td></tr>
    <tr><td>Frontend UI</td><td>HTML5, Tailwind CSS, ES6+ JS, Chart.js 4.4</td><td>Responsive multi-module SPA with interactive charts</td></tr>
    <tr><td>LLM Integration</td><td>httpx 0.28, python-dotenv 1.0</td><td>Optional Google Gemini / OpenAI REST calls via .env</td></tr>
  </table>

  <h2><span>06</span> Implementation Methodology</h2>
  <p>Development followed a modular, test-driven methodology: (1) Relational SQLite schema design &amp; realistic 45-student cohort seeding in <code>app/database.py</code>; (2) Synthetic calibration dataset generation and stratified 80/20 ML training in <code>app/ml/train_models.py</code>; (3) Dedicated FastAPI routers under <code>app/routers/</code>; (4) Interactive Tailwind + Chart.js frontend verified end-to-end via <code>tests/test_api.py</code>.</p>

  <h2><span>07</span> AI/ML Model Details</h2>
  <table>
    <tr><th>Model</th><th>Algorithm</th><th>Holdout Evaluation Metrics</th><th>Key Predictors</th></tr>
    <tr><td>GPA Predictor</td><td>{d['gpa_m']['algorithm']}</td><td>R² = {d['gpa_m']['r2_score']}, RMSE = {d['gpa_m']['rmse']}, MAE = {d['gpa_m']['mae']}</td><td>{', '.join(list(d['gpa_m']['feature_importances'].keys())[:4])}</td></tr>
    <tr><td>Academic Risk Classifier</td><td>{d['risk_m']['algorithm']}</td><td>Accuracy = {d['risk_m']['accuracy_pct']}%, Weighted F1 = {d['risk_m']['f1_weighted']}</td><td>Attendance, Previous GPA, Assignments, Backlogs</td></tr>
    <tr><td>Admission Classifier</td><td>{d['adm_m']['algorithm']}</td><td>Accuracy = {d['adm_m']['accuracy_pct']}%, F1 = {d['adm_m']['f1_score']}, ROC-AUC = {d['adm_m']['roc_auc']}</td><td>{', '.join(list(d['adm_m']['feature_importances'].keys())[:4])}</td></tr>
    <tr><td>Resume &amp; Career NLP</td><td>TfidfVectorizer (1-2 ngrams) + Cosine</td><td>Lexical + semantic alignment &amp; ATS audit</td><td>Core/bonus skill overlap, quantified metrics, GPA</td></tr>
  </table>

  <h2><span>08</span> Dataset Information</h2>
  <table>
    <tr><th>Dataset File</th><th>Total Rows</th><th>Train / Test Split</th><th>Features &amp; Target</th></tr>
    <tr><td>{d['ds_perf']['file']}</td><td>{d['ds_perf']['rows']}</td><td>{d['ds_perf']['train_rows']} / {d['ds_perf']['test_rows']} (stratified 80/20)</td><td>8 academic/engagement features → final_gpa &amp; risk_label (3 classes)</td></tr>
    <tr><td>{d['ds_adm']['file']}</td><td>{d['ds_adm']['rows']}</td><td>{d['ds_adm']['train_rows']} / {d['ds_adm']['test_rows']} (stratified 80/20)</td><td>6 applicant features → admitted (binary; {d['ds_adm']['acceptance_rate_pct']}% admit rate)</td></tr>
    <tr><td>educareer.db (SQLite)</td><td>45 students + operational logs</td><td>Live transactional store</td><td>students, admission_inquiries, resume_analyses, learning_paths, interview_sessions</td></tr>
  </table>

  <h2><span>09</span> API Integrations</h2>
  <table>
    <tr><th>Endpoint</th><th>Method</th><th>Description</th></tr>
    <tr><td>/api/dashboard, /api/models/metrics</td><td>GET</td><td>Institutional KPIs, cohort charts, and live ML benchmarks</td></tr>
    <tr><td>/api/admissions/predict, /api/admissions/ask</td><td>POST</td><td>Admission probability prediction and AI Counselor Q&amp;A</td></tr>
    <tr><td>/api/students, /api/students/{{id}}</td><td>GET, POST, DELETE</td><td>Search, filter, enroll, and remove student records</td></tr>
    <tr><td>/api/performance/predict</td><td>POST</td><td>Final GPA forecast, risk probabilities, and intervention plan</td></tr>
    <tr><td>/api/resume/analyze</td><td>POST</td><td>Multipart PDF/DOCX/TXT upload or text ATS &amp; role-match audit</td></tr>
    <tr><td>/api/career/recommend</td><td>POST</td><td>Ranked career paths with salary, outlook, and skill gaps</td></tr>
    <tr><td>/api/learning/generate, .../milestone</td><td>POST, PATCH</td><td>Weekly roadmap generation and persisted milestone toggles</td></tr>
    <tr><td>/api/interview/question, .../evaluate</td><td>GET, POST</td><td>Role/difficulty question fetch and NLP rubric answer scoring</td></tr>
  </table>
  <p>External LLM Integration: <code>app/services/llm_service.py</code> supports Google Gemini and OpenAI REST APIs via async <code>httpx</code> configured through <code>.env</code> (<code>.env.example</code> included; no keys committed).</p>

  <h2><span>10</span> Screenshots of the Application</h2>
  {figs_html}

  <h2><span>11</span> Challenges Faced</h2>
  <ul>
    <li><strong>Offline-First Reliability vs. LLM Richness:</strong> Ensuring instant, accurate responses without paid API keys while supporting optional Gemini/OpenAI upgrades.</li>
    <li><strong>Heterogeneous Resume Formats:</strong> Normalizing PDF, DOCX, and plain-text layouts while accurately detecting multi-word skills (e.g., Machine Learning, Power BI).</li>
    <li><strong>Calibrating Synthetic Training Data:</strong> Aligning attendance, study hours, backlogs, and GPA distributions with real educational intuition.</li>
    <li><strong>Unified UX Across 7 Modules:</strong> Organizing 7 distinct workflows into a crisp, responsive single-page workspace.</li>
  </ul>

  <h2><span>12</span> Future Enhancements</h2>
  <ul>
    <li><strong>LMS &amp; ERP Connectors:</strong> Live OAuth sync with Canvas, Moodle, and Google Classroom for automated grade/attendance ingestion.</li>
    <li><strong>Vector Database RAG Counseling:</strong> Index university handbooks and live job postings in Chroma/FAISS for grounded Q&amp;A.</li>
    <li><strong>Voice &amp; Video Mock Interviews:</strong> WebRTC + speech-to-text pacing, fluency, and confidence scoring.</li>
    <li><strong>Multi-Tenant RBAC Portal:</strong> Separate Student, Faculty Mentor, and Placement Officer roles with institutional SSO.</li>
  </ul>
</body>
</html>"""

    html_path = DOCS_DIR / "_doc_print.html"
    pdf_path = DOCS_DIR / "EduCareer_AI_Documentation.pdf"
    html_path.write_text(html, encoding="utf-8")

    edge_candidates = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    ]
    browser = next((p for p in edge_candidates if os.path.exists(p)), None)
    if not browser:
        raise FileNotFoundError("Edge/Chrome executable not found for PDF export.")

    subprocess.run(
        [
            browser,
            "--headless",
            "--disable-gpu",
            "--no-pdf-header-footer",
            f"--print-to-pdf={pdf_path}",
            html_path.as_uri(),
        ],
        check=True,
    )
    html_path.unlink(missing_ok=True)
    return pdf_path


def main() -> None:
    metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    generate_architecture_diagram()
    docx_path = generate_docx(metrics)
    pdf_path = generate_pdf_via_edge(metrics)
    print(f"Generated DOCX: {docx_path} ({docx_path.stat().st_size / 1024:.1f} KB)")
    print(f"Generated PDF:  {pdf_path} ({pdf_path.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
