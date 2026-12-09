"""Student performance analysis, validation, grading, and dashboard aggregations."""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

PERFORMANCE_CATEGORIES = [
    "Excellent",
    "Very Good",
    "Good",
    "Average",
    "Needs Improvement",
]


def validate_student_input(
    student_id: str,
    name: str,
    department: str,
    class_year: str,
    subjects: List[Dict[str, Any]],
    total_classes: int,
    attended_classes: int,
) -> List[str]:
    """Validate all student form inputs and return a list of clear error messages."""
    errors: List[str] = []

    if not student_id or not str(student_id).strip():
        errors.append("Student ID is required.")
    if not name or not str(name).strip():
        errors.append("Student Name is required.")
    if not department or not str(department).strip():
        errors.append("Department is required.")
    if not class_year or not str(class_year).strip():
        errors.append("Class / Year is required.")

    if not subjects:
        errors.append("At least one subject is required.")
    else:
        seen_subjects = set()
        for idx, subj in enumerate(subjects, start=1):
            subj_name = str(subj.get("subject_name", "")).strip()
            if not subj_name:
                errors.append(f"Subject {idx} name cannot be empty.")
            else:
                norm_name = subj_name.lower()
                if norm_name in seen_subjects:
                    errors.append(f"Duplicate subject name '{subj_name}' is not allowed.")
                seen_subjects.add(norm_name)

            try:
                obtained = float(subj.get("marks_obtained", 0))
                maximum = float(subj.get("total_marks", 0))
            except (TypeError, ValueError):
                errors.append(f"Subject {idx} marks must be valid numbers.")
                continue

            if maximum <= 0:
                errors.append(
                    f"Total marks for '{subj_name or f'Subject {idx}'}' must be greater than 0."
                )
            if obtained < 0:
                errors.append(
                    f"Marks obtained for '{subj_name or f'Subject {idx}'}' cannot be negative."
                )
            if maximum > 0 and obtained > maximum:
                errors.append(
                    f"Marks obtained ({obtained}) cannot exceed total marks ({maximum}) for '{subj_name or f'Subject {idx}'}'."
                )

    if total_classes <= 0:
        errors.append("Total classes must be greater than 0.")
    if attended_classes < 0:
        errors.append("Attended classes cannot be negative.")
    if total_classes > 0 and attended_classes > total_classes:
        errors.append(
            f"Attended classes ({attended_classes}) cannot exceed total classes ({total_classes})."
        )

    return errors


def calculate_marks_summary(subjects: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Compute total marks, overall percentage, and strongest/weakest subjects."""
    if not subjects:
        return {
            "total_obtained": 0.0,
            "total_max": 0.0,
            "average_percentage": 0.0,
            "subject_breakdown": [],
            "strongest_subject": None,
            "weakest_subject": None,
        }

    breakdown: List[Dict[str, Any]] = []
    total_obtained = 0.0
    total_max = 0.0

    for subj in subjects:
        obtained = float(subj["marks_obtained"])
        maximum = float(subj["total_marks"])
        pct = round((obtained / maximum) * 100.0, 2) if maximum > 0 else 0.0
        total_obtained += obtained
        total_max += maximum
        breakdown.append(
            {
                "subject_name": subj["subject_name"],
                "marks_obtained": round(obtained, 2),
                "total_marks": round(maximum, 2),
                "percentage": pct,
            }
        )

    avg_pct = round((total_obtained / total_max) * 100.0, 2) if total_max > 0 else 0.0
    strongest = max(breakdown, key=lambda x: x["percentage"])
    weakest = min(breakdown, key=lambda x: x["percentage"])

    return {
        "total_obtained": round(total_obtained, 2),
        "total_max": round(total_max, 2),
        "average_percentage": avg_pct,
        "subject_breakdown": breakdown,
        "strongest_subject": strongest,
        "weakest_subject": weakest,
    }


def calculate_attendance_percentage(attended_classes: int, total_classes: int) -> float:
    """Compute attendance percentage safely."""
    if total_classes <= 0:
        return 0.0
    return round((attended_classes / total_classes) * 100.0, 2)


def assign_grade(percentage: float) -> str:
    """Assign a letter grade from an overall percentage."""
    if percentage >= 90:
        return "A+"
    if percentage >= 80:
        return "A"
    if percentage >= 70:
        return "B+"
    if percentage >= 60:
        return "B"
    if percentage >= 50:
        return "C"
    if percentage >= 40:
        return "D"
    return "F"


def categorize_performance(percentage: float) -> str:
    """Map an overall percentage to one of the five performance categories."""
    if percentage >= 85:
        return "Excellent"
    if percentage >= 75:
        return "Very Good"
    if percentage >= 60:
        return "Good"
    if percentage >= 45:
        return "Average"
    return "Needs Improvement"


def is_passing(percentage: float, pass_threshold: float = 40.0) -> bool:
    """Determine if a student passes based on overall percentage."""
    return percentage >= pass_threshold


def analyze_student(student: Dict[str, Any]) -> Dict[str, Any]:
    """Return a full performance analysis dictionary for a student record."""
    marks_summary = calculate_marks_summary(student.get("subjects", []))
    avg_pct = marks_summary["average_percentage"]
    att_pct = calculate_attendance_percentage(
        int(student.get("attended_classes", 0)),
        int(student.get("total_classes", 0)),
    )
    grade = assign_grade(avg_pct)
    category = categorize_performance(avg_pct)

    return {
        **student,
        "total_obtained": marks_summary["total_obtained"],
        "total_max": marks_summary["total_max"],
        "average_percentage": avg_pct,
        "attendance_percentage": att_pct,
        "grade": grade,
        "performance_category": category,
        "passed": is_passing(avg_pct),
        "strongest_subject": marks_summary["strongest_subject"],
        "weakest_subject": marks_summary["weakest_subject"],
        "subject_breakdown": marks_summary["subject_breakdown"],
    }


def compute_dashboard_metrics(students: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Compute all dashboard KPIs and chart datasets from database records."""
    if not students:
        return {
            "total_students": 0,
            "average_marks": 0.0,
            "average_attendance": 0.0,
            "pass_percentage": 0.0,
            "performance_distribution": {cat: 0 for cat in PERFORMANCE_CATEGORIES},
            "subject_performance": [],
            "recent_students": [],
            "analyzed_students": [],
        }

    analyzed = [analyze_student(s) for s in students]
    total_students = len(analyzed)
    avg_marks = round(sum(s["average_percentage"] for s in analyzed) / total_students, 2)
    avg_attendance = round(
        sum(s["attendance_percentage"] for s in analyzed) / total_students, 2
    )
    passed_count = sum(1 for s in analyzed if s["passed"])
    pass_pct = round((passed_count / total_students) * 100.0, 2)

    dist = {cat: 0 for cat in PERFORMANCE_CATEGORIES}
    subject_totals: Dict[str, Tuple[float, int]] = {}

    for s in analyzed:
        dist[s["performance_category"]] = dist.get(s["performance_category"], 0) + 1
        for subj in s["subject_breakdown"]:
            name = subj["subject_name"]
            curr_sum, curr_cnt = subject_totals.get(name, (0.0, 0))
            subject_totals[name] = (curr_sum + subj["percentage"], curr_cnt + 1)

    subject_perf = [
        {
            "subject_name": name,
            "average_percentage": round(total / cnt, 2),
            "student_count": cnt,
        }
        for name, (total, cnt) in sorted(subject_totals.items(), key=lambda x: x[0].lower())
    ]

    return {
        "total_students": total_students,
        "average_marks": avg_marks,
        "average_attendance": avg_attendance,
        "pass_percentage": pass_pct,
        "performance_distribution": dist,
        "subject_performance": subject_perf,
        "recent_students": analyzed[:5],
        "analyzed_students": analyzed,
    }
