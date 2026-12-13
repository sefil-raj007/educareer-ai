"""Student Performance Prediction: GPA regression + Academic Risk classification."""

from __future__ import annotations

from functools import lru_cache
from typing import Any

import joblib
import pandas as pd

from app.config import settings
from app.ml.train_models import PERFORMANCE_FEATURES, get_model_metrics, train_all_models


@lru_cache(maxsize=1)
def _load_performance_models():
    train_all_models(force=False)
    gpa_model = joblib.load(settings.models_dir / "performance_gpa_regressor.joblib")
    risk_model = joblib.load(settings.models_dir / "performance_risk_classifier.joblib")
    return gpa_model, risk_model


def predict_student_performance(
    attendance_pct: float,
    study_hours_per_week: float,
    assignments_completed_pct: float,
    coding_hours_per_week: float,
    previous_gpa: float,
    projects_count: int,
    backlogs: int,
    extracurricular_hours: float,
) -> dict[str, Any]:
    """Predict expected final GPA, risk category, class probabilities, and action plan."""
    gpa_model, risk_model = _load_performance_models()
    X = pd.DataFrame(
        [
            {
                "attendance_pct": attendance_pct,
                "study_hours_per_week": study_hours_per_week,
                "assignments_completed_pct": assignments_completed_pct,
                "coding_hours_per_week": coding_hours_per_week,
                "previous_gpa": previous_gpa,
                "projects_count": projects_count,
                "backlogs": backlogs,
                "extracurricular_hours": extracurricular_hours,
            }
        ],
        columns=PERFORMANCE_FEATURES,
    )

    predicted_gpa = round(float(max(4.0, min(10.0, gpa_model.predict(X)[0]))), 2)
    risk_label = str(risk_model.predict(X)[0])
    probs_raw = risk_model.predict_proba(X)[0]
    risk_probabilities = {
        str(cls): round(float(prob) * 100.0, 1)
        for cls, prob in zip(risk_model.classes_, probs_raw)
    }

    if predicted_gpa >= 8.5:
        grade_band = "Distinction (A+)"
    elif predicted_gpa >= 7.5:
        grade_band = "First Class (A)"
    elif predicted_gpa >= 6.5:
        grade_band = "Upper Second (B)"
    else:
        grade_band = "Needs Support (C)"

    interventions = []
    if attendance_pct < 75.0:
        interventions.append(f"Attendance is {attendance_pct}% (<75%). Increasing attendance to 85%+ yields ~0.25 GPA gain.")
    if study_hours_per_week < 12.0:
        interventions.append("Increase structured weekly study blocks from current hours to 14-16 hrs/week.")
    if assignments_completed_pct < 75.0:
        interventions.append("Prioritize on-time lab & assignment submissions to eliminate continuous assessment losses.")
    if backlogs > 0:
        interventions.append(f"Schedule faculty mentoring to clear {backlogs} active backlog(s) before mid-term.")
    if projects_count < 2:
        interventions.append("Build at least 2 applied domain projects to boost practical scores and employability.")
    if not interventions:
        interventions.append("Strong academic momentum! Maintain study cadence and target research/capstone leadership.")

    metrics = get_model_metrics()
    feature_importances = metrics["models"]["gpa_regressor"]["feature_importances"]

    return {
        "predicted_gpa": predicted_gpa,
        "grade_band": grade_band,
        "risk_level": risk_label,
        "risk_probabilities": risk_probabilities,
        "gpa_delta": round(predicted_gpa - previous_gpa, 2),
        "feature_importances": feature_importances,
        "interventions": interventions,
    }
