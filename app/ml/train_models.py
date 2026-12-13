"""Synthetic dataset generator and scikit-learn model training pipeline."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor, RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    mean_absolute_error,
    r2_score,
    roc_auc_score,
    root_mean_squared_error,
)
from sklearn.model_selection import train_test_split

from app.config import settings

PERFORMANCE_FEATURES = [
    "attendance_pct",
    "study_hours_per_week",
    "assignments_completed_pct",
    "coding_hours_per_week",
    "previous_gpa",
    "projects_count",
    "backlogs",
    "extracurricular_hours",
]

ADMISSION_FEATURES = [
    "high_school_pct",
    "entrance_score",
    "extracurricular_score",
    "sop_score",
    "projects_count",
    "program_competitiveness",
]


def generate_student_performance_dataset(n_samples: int = 1500, seed: int = 42) -> pd.DataFrame:
    """Create a realistic synthetic dataset for student GPA & academic risk prediction."""
    rng = np.random.default_rng(seed)
    attendance = np.clip(rng.normal(81.0, 11.5, n_samples), 42.0, 100.0)
    study_hours = np.clip(rng.normal(14.5, 5.8, n_samples), 2.0, 35.0)
    assignments = np.clip(rng.normal(79.0, 14.0, n_samples), 30.0, 100.0)
    coding_hours = np.clip(rng.normal(8.5, 4.8, n_samples), 0.0, 28.0)
    previous_gpa = np.clip(rng.normal(7.45, 1.05, n_samples), 4.2, 9.9)
    projects = rng.integers(0, 7, n_samples)
    backlogs = np.where(
        (attendance < 68) | (assignments < 60),
        rng.integers(1, 4, n_samples),
        np.where(rng.random(n_samples) < 0.12, 1, 0),
    )
    extracurricular = np.clip(rng.normal(4.5, 2.5, n_samples), 0.0, 15.0)

    noise = rng.normal(0.0, 0.24, n_samples)
    final_gpa = (
        0.48 * previous_gpa
        + 0.021 * attendance
        + 0.042 * study_hours
        + 0.014 * assignments
        + 0.020 * coding_hours
        + 0.095 * projects
        - 0.36 * backlogs
        + 0.015 * extracurricular
        + 0.55
        + noise
    )
    final_gpa = np.round(np.clip(final_gpa, 4.0, 10.0), 2)

    risk_label = np.where(
        (final_gpa < 6.5) | (attendance < 68.0) | (backlogs >= 2),
        "High Risk",
        np.where((final_gpa < 7.6) | (attendance < 78.0) | (backlogs == 1), "Moderate Risk", "On Track"),
    )

    df = pd.DataFrame(
        {
            "attendance_pct": np.round(attendance, 1),
            "study_hours_per_week": np.round(study_hours, 1),
            "assignments_completed_pct": np.round(assignments, 1),
            "coding_hours_per_week": np.round(coding_hours, 1),
            "previous_gpa": np.round(previous_gpa, 2),
            "projects_count": projects,
            "backlogs": backlogs,
            "extracurricular_hours": np.round(extracurricular, 1),
            "final_gpa": final_gpa,
            "risk_label": risk_label,
        }
    )
    return df


def generate_admission_dataset(n_samples: int = 1200, seed: int = 99) -> pd.DataFrame:
    """Create a realistic synthetic dataset for university program admission prediction."""
    rng = np.random.default_rng(seed)
    high_school_pct = np.clip(rng.normal(82.0, 9.5, n_samples), 52.0, 99.5)
    entrance_score = np.clip(rng.normal(77.0, 12.0, n_samples), 35.0, 100.0)
    extracurricular_score = np.clip(rng.normal(7.2, 1.6, n_samples), 2.0, 10.0)
    sop_score = np.clip(rng.normal(7.5, 1.4, n_samples), 3.0, 10.0)
    projects_count = rng.integers(0, 6, n_samples)
    program_comp = rng.choice([1.0, 2.0, 3.0], size=n_samples, p=[0.25, 0.45, 0.30])

    # Latent admission score
    logit = (
        0.13 * (high_school_pct - 78.0)
        + 0.15 * (entrance_score - 74.0)
        + 0.42 * (extracurricular_score - 6.5)
        + 0.48 * (sop_score - 7.0)
        + 0.35 * projects_count
        - 0.85 * (program_comp - 1.5)
        + rng.normal(0.0, 0.75, n_samples)
    )
    prob = 1.0 / (1.0 + np.exp(-logit))
    admitted = (prob >= 0.52).astype(int)

    return pd.DataFrame(
        {
            "high_school_pct": np.round(high_school_pct, 1),
            "entrance_score": np.round(entrance_score, 1),
            "extracurricular_score": np.round(extracurricular_score, 1),
            "sop_score": np.round(sop_score, 1),
            "projects_count": projects_count,
            "program_competitiveness": program_comp,
            "admitted": admitted,
        }
    )


def train_all_models(force: bool = False) -> dict[str, Any]:
    """Train all ML models if artifacts do not exist or force=True, returning metrics."""
    metrics_path = settings.models_dir / "model_metrics.json"
    gpa_model_path = settings.models_dir / "performance_gpa_regressor.joblib"
    risk_model_path = settings.models_dir / "performance_risk_classifier.joblib"
    adm_model_path = settings.models_dir / "admission_classifier.joblib"

    if (
        not force
        and metrics_path.exists()
        and gpa_model_path.exists()
        and risk_model_path.exists()
        and adm_model_path.exists()
    ):
        return json.loads(metrics_path.read_text(encoding="utf-8"))

    # 1. Generate and save datasets
    perf_df = generate_student_performance_dataset()
    adm_df = generate_admission_dataset()
    perf_csv = settings.data_dir / "student_performance_dataset.csv"
    adm_csv = settings.data_dir / "admission_dataset.csv"
    perf_df.to_csv(perf_csv, index=False)
    adm_df.to_csv(adm_csv, index=False)

    # 2. Train Student Performance GPA Regressor
    X_perf = perf_df[PERFORMANCE_FEATURES]
    y_gpa = perf_df["final_gpa"]
    y_risk = perf_df["risk_label"]

    X_train_p, X_test_p, y_gpa_train, y_gpa_test, y_risk_train, y_risk_test = train_test_split(
        X_perf, y_gpa, y_risk, test_size=0.2, random_state=42, stratify=y_risk
    )

    gpa_model = GradientBoostingRegressor(
        n_estimators=180,
        learning_rate=0.06,
        max_depth=4,
        random_state=42,
    )
    gpa_model.fit(X_train_p, y_gpa_train)
    gpa_preds = gpa_model.predict(X_test_p)

    # 3. Train Student Risk Classifier
    risk_model = RandomForestClassifier(
        n_estimators=180,
        max_depth=10,
        class_weight="balanced",
        random_state=42,
    )
    risk_model.fit(X_train_p, y_risk_train)
    risk_preds = risk_model.predict(X_test_p)

    # 4. Train Admission Probability Classifier
    X_adm = adm_df[ADMISSION_FEATURES]
    y_adm = adm_df["admitted"]
    X_train_a, X_test_a, y_adm_train, y_adm_test = train_test_split(
        X_adm, y_adm, test_size=0.2, random_state=42, stratify=y_adm
    )
    adm_model = RandomForestClassifier(
        n_estimators=160,
        max_depth=8,
        class_weight="balanced",
        random_state=42,
    )
    adm_model.fit(X_train_a, y_adm_train)
    adm_preds = adm_model.predict(X_test_a)
    adm_probs = adm_model.predict_proba(X_test_a)[:, 1]

    # Persist models
    joblib.dump(gpa_model, gpa_model_path)
    joblib.dump(risk_model, risk_model_path)
    joblib.dump(adm_model, adm_model_path)

    gpa_importances = {
        feat: round(float(imp), 4)
        for feat, imp in sorted(
            zip(PERFORMANCE_FEATURES, gpa_model.feature_importances_),
            key=lambda x: x[1],
            reverse=True,
        )
    }
    adm_importances = {
        feat: round(float(imp), 4)
        for feat, imp in sorted(
            zip(ADMISSION_FEATURES, adm_model.feature_importances_),
            key=lambda x: x[1],
            reverse=True,
        )
    }

    metrics = {
        "trained_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "datasets": {
            "student_performance": {
                "file": str(perf_csv.name),
                "rows": int(len(perf_df)),
                "train_rows": int(len(X_train_p)),
                "test_rows": int(len(X_test_p)),
                "features": PERFORMANCE_FEATURES,
                "class_distribution": perf_df["risk_label"].value_counts().to_dict(),
            },
            "admission": {
                "file": str(adm_csv.name),
                "rows": int(len(adm_df)),
                "train_rows": int(len(X_train_a)),
                "test_rows": int(len(X_test_a)),
                "features": ADMISSION_FEATURES,
                "acceptance_rate_pct": round(float(adm_df["admitted"].mean() * 100), 2),
            },
        },
        "models": {
            "gpa_regressor": {
                "algorithm": "GradientBoostingRegressor (scikit-learn)",
                "r2_score": round(float(r2_score(y_gpa_test, gpa_preds)), 4),
                "rmse": round(float(root_mean_squared_error(y_gpa_test, gpa_preds)), 4),
                "mae": round(float(mean_absolute_error(y_gpa_test, gpa_preds)), 4),
                "feature_importances": gpa_importances,
            },
            "risk_classifier": {
                "algorithm": "RandomForestClassifier (scikit-learn)",
                "accuracy_pct": round(float(accuracy_score(y_risk_test, risk_preds) * 100), 2),
                "f1_weighted": round(float(f1_score(y_risk_test, risk_preds, average="weighted")), 4),
                "classes": list(risk_model.classes_),
            },
            "admission_classifier": {
                "algorithm": "RandomForestClassifier (scikit-learn)",
                "accuracy_pct": round(float(accuracy_score(y_adm_test, adm_preds) * 100), 2),
                "f1_score": round(float(f1_score(y_adm_test, adm_preds)), 4),
                "roc_auc": round(float(roc_auc_score(y_adm_test, adm_probs)), 4),
                "feature_importances": adm_importances,
            },
        },
    }

    metrics_path.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    return metrics


def get_model_metrics() -> dict[str, Any]:
    return train_all_models(force=False)
