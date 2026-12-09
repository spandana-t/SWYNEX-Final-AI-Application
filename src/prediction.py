"""Machine Learning grade & performance prediction using Scikit-learn."""

from __future__ import annotations

from typing import Any, Dict, List

import numpy as np
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor

from src.analysis import analyze_student, assign_grade, categorize_performance

MIN_REAL_RECORDS_FOR_TRAINING = 10


def _build_sample_training_data() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Create illustrative sample training data for initial ML predictions.

    Features: [average_percentage, attendance_percentage, min_subject_pct, max_subject_pct]
    Targets: expected_final_percentage (float), performance_category (str)
    """
    rng = np.random.default_rng(42)
    n_samples = 60
    avg_marks = rng.uniform(25, 98, n_samples)
    attendance = np.clip(avg_marks * 0.7 + rng.uniform(10, 35, n_samples), 30, 100)
    min_subj = np.clip(avg_marks - rng.uniform(5, 22, n_samples), 10, 100)
    max_subj = np.clip(avg_marks + rng.uniform(3, 15, n_samples), 20, 100)

    # Expected final score blends current marks, attendance consistency, and subject balance
    expected_score = np.clip(
        0.78 * avg_marks + 0.16 * attendance + 0.06 * min_subj,
        0,
        100,
    )
    categories = np.array([categorize_performance(float(score)) for score in expected_score])
    features = np.column_stack([avg_marks, attendance, min_subj, max_subj])
    return features, expected_score, categories


def _extract_features(analyzed_student: Dict[str, Any]) -> np.ndarray:
    """Extract numeric ML feature vector from an analyzed student dict."""
    breakdown = analyzed_student.get("subject_breakdown", [])
    if breakdown:
        pcts = [float(s["percentage"]) for s in breakdown]
        min_pct = min(pcts)
        max_pct = max(pcts)
    else:
        min_pct = float(analyzed_student["average_percentage"])
        max_pct = float(analyzed_student["average_percentage"])

    return np.array(
        [
            [
                float(analyzed_student["average_percentage"]),
                float(analyzed_student["attendance_percentage"]),
                min_pct,
                max_pct,
            ]
        ],
        dtype=float,
    )


def predict_student_performance(
    target_student: Dict[str, Any],
    all_students: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Predict expected performance using Scikit-learn.

    Clearly distinguishes between sample-data training mode and real-database training mode,
    and avoids reporting fake accuracy metrics.
    """
    analyzed_target = (
        target_student
        if "subject_breakdown" in target_student
        else analyze_student(target_student)
    )
    analyzed_all = [
        s if "subject_breakdown" in s else analyze_student(s) for s in all_students
    ]

    use_real_data = False
    if len(analyzed_all) >= MIN_REAL_RECORDS_FOR_TRAINING:
        real_cats = {s["performance_category"] for s in analyzed_all}
        if len(real_cats) >= 2:
            use_real_data = True

    if use_real_data:
        X_train = np.vstack([_extract_features(s) for s in analyzed_all])
        y_reg = np.array([float(s["average_percentage"]) for s in analyzed_all])
        y_clf = np.array([s["performance_category"] for s in analyzed_all])
        data_source = "real"
        training_count = len(analyzed_all)
        source_notice = (
            f"Trained on {training_count} real student records from the SQLite database. "
            "Predictions are illustrative guidance based on entered records, not a scientific guarantee."
        )
    else:
        X_train, y_reg, y_clf = _build_sample_training_data()
        data_source = "sample"
        training_count = len(X_train)
        source_notice = (
            f"Trained on {training_count} illustrative sample student profiles because fewer than "
            f"{MIN_REAL_RECORDS_FOR_TRAINING} diverse real student records exist in the database. "
            "Add more students to enable database-driven training."
        )

    regressor = RandomForestRegressor(n_estimators=80, random_state=42)
    regressor.fit(X_train, y_reg)

    classifier = RandomForestClassifier(n_estimators=80, random_state=42)
    classifier.fit(X_train, y_clf)

    X_target = _extract_features(analyzed_target)
    predicted_score = round(float(np.clip(regressor.predict(X_target)[0], 0.0, 100.0)), 2)
    predicted_category = str(classifier.predict(X_target)[0])
    predicted_grade = assign_grade(predicted_score)

    return {
        "predicted_percentage": predicted_score,
        "predicted_grade": predicted_grade,
        "predicted_category": predicted_category,
        "data_source": data_source,
        "training_count": training_count,
        "source_notice": source_notice,
    }


def simulate_what_if_prediction(
    simulated_avg_marks: float,
    simulated_attendance: float,
    min_subject_pct: float,
    max_subject_pct: float,
    all_students: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Run a what-if prediction with hypothetical marks and attendance."""
    pseudo_student = {
        "average_percentage": float(simulated_avg_marks),
        "attendance_percentage": float(simulated_attendance),
        "subject_breakdown": [
            {"subject_name": "Min", "percentage": float(min_subject_pct)},
            {"subject_name": "Max", "percentage": float(max_subject_pct)},
        ],
    }
    return predict_student_performance(pseudo_student, all_students)
