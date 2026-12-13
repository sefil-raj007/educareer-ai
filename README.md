# EduCareer AI — AI-Powered Education & Career Intelligence Platform

**Problem Statement 01:** AI-Powered Education & Career Intelligence Platform

EduCareer AI is a full-stack academic analytics and career readiness platform built with **FastAPI**, **scikit-learn**, **SQLite**, **Tailwind CSS**, and **Chart.js**. It unifies seven core AI-powered workflows into a single institutional and student-facing web portal, running seamlessly offline with local ML/NLP models while supporting optional **Google Gemini** or **OpenAI** LLM enrichment via `.env`.

---

## Core Modules Implemented

1. **Executive Dashboard** — Institutional KPIs, department GPA/cohort visualization, academic risk segmentation, and live ML evaluation benchmarks.
2. **AI Admission Assistant** — `RandomForestClassifier` trained on 1,200 applicant profiles to predict admission probability and scholarship eligibility, paired with an AI Admission Counselor Q&A assistant.
3. **Smart Student Management** — Searchable & filterable student directory with full CRUD operations, automated risk flagging, and SQLite persistence.
4. **Student Performance Prediction** — `GradientBoostingRegressor` (Final GPA forecasting) + `RandomForestClassifier` (academic risk classification) with feature-importance explainability and early intervention recommendations.
5. **AI Resume Analyzer** — Supports `.pdf`, `.docx`, `.txt` uploads or pasted text; performs section auditing, skill extraction, TF-IDF role matching, ATS scoring, and actionable resume critique.
6. **Career Recommendation Engine** — Multi-factor TF-IDF vector similarity + skill overlap + GPA readiness ranking across 6 industry career tracks with salary and growth outlooks.
7. **Personalized Learning Path Generator** — Generates adaptive week-by-week upskilling curricula tailored to target role, level, and weekly hours, with interactive milestone progress saved in SQLite.
8. **AI Interview Preparation Assistant** — Role- and difficulty-based mock interview studio with concept-coverage + TF-IDF rubric scoring (Technical Depth, Clarity, Relevance) and session history.

---

## Project Structure

```text
educareer-ai/
├── app/
│   ├── config.py                   # Environment config & LLM provider detection
│   ├── database.py                 # SQLite schema & realistic synthetic cohort seeding
│   ├── main.py                     # FastAPI app entry point & lifespan hooks
│   ├── ml/
│   │   ├── train_models.py         # Synthetic dataset generation & sklearn training pipeline
│   │   ├── admission_model.py      # Admission predictor & counseling Q&A
│   │   ├── performance_model.py    # GPA regressor & risk classifier inference
│   │   ├── resume_analyzer.py      # PDF/DOCX parser, TF-IDF & ATS scoring
│   │   ├── career_engine.py        # Multi-factor career matcher
│   │   ├── learning_path.py        # Adaptive weekly roadmap generator
│   │   └── interview_assistant.py  # Mock interview question bank & rubric evaluator
│   ├── routers/                    # Modular REST API routers for all modules
│   ├── services/
│   │   └── llm_service.py          # Optional Gemini / OpenAI client with offline fallback
│   ├── static/                     # CSS & interactive Chart.js SPA frontend
│   └── templates/index.html        # Main UI template
├── data/                           # Generated CSV datasets & SQLite database
├── docs/                           # Project documentation (DOCX & PDF)
├── models/                         # Serialized joblib models & model_metrics.json
├── scripts/
│   ├── capture_screenshots.py      # Automated headless browser screenshot capture
│   └── generate_docs.py            # Architecture diagram & 12-section DOCX/PDF builder
├── submission/screenshots/         # 8 submission-ready PNG screenshots
├── tests/test_api.py               # End-to-end API smoke test suite
├── .env.example                    # Safe environment variable template
├── .gitignore
├── requirements.txt
└── run.py
```

---

## How to Run Locally

### 1. Clone & Configure Environment
```bash
git clone https://github.com/<your-username>/educareer-ai.git
cd educareer-ai
cp .env.example .env
```
> **Note:** Leave `LLM_PROVIDER=offline` to run 100% locally with zero API keys, or add your `GEMINI_API_KEY` / `OPENAI_API_KEY` in `.env` (never commit `.env`).

### 2. Create Virtual Environment & Install Dependencies
```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
```

### 3. Start the Application
```bash
python run.py
```
On first launch, `run.py` automatically:
- Initializes the SQLite database (`data/educareer.db`) with 45 realistic seeded students and sample records.
- Generates synthetic training datasets (`data/student_performance_dataset.csv`, `data/admission_dataset.csv`) and trains/evaluates the three `scikit-learn` models (`models/`).

Open **http://127.0.0.1:8000** in your browser (interactive Swagger API docs at **http://127.0.0.1:8000/docs**).

### 4. Run Automated Tests
```bash
python tests/test_api.py
```
