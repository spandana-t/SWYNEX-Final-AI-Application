"""Personalized AI recommendation engine based on marks, attendance, and subject gaps."""

from __future__ import annotations

from typing import Any, Dict, List

from src.analysis import analyze_student


def generate_recommendations(student: Dict[str, Any]) -> List[str]:
    """Generate personalized, actionable recommendations from a student's actual data."""
    analyzed = student if "subject_breakdown" in student else analyze_student(student)
    recommendations: List[str] = []

    att = float(analyzed["attendance_percentage"])
    avg = float(analyzed["average_percentage"])
    category = analyzed["performance_category"]
    breakdown = analyzed.get("subject_breakdown", [])
    weakest = analyzed.get("weakest_subject")
    strongest = analyzed.get("strongest_subject")

    # 1. Attendance-based recommendations
    if att < 60.0:
        recommendations.append(
            f"Urgent: Increase attendance immediately (currently {att:.1f}%, well below the 75% target)."
        )
    elif att < 75.0:
        recommendations.append(
            f"Increase attendance from {att:.1f}% to at least 75% to stay on track with coursework."
        )
    elif att >= 90.0:
        recommendations.append(
            f"Excellent attendance ({att:.1f}%)—keep up your consistent class participation."
        )
    else:
        recommendations.append(
            f"Attendance is satisfactory ({att:.1f}%); aim for 85%+ for stronger exam readiness."
        )

    # 2. Subject-specific low-mark recommendations
    low_subjects = [s for s in breakdown if s["percentage"] < 50.0]
    moderate_subjects = [s for s in breakdown if 50.0 <= s["percentage"] < 65.0]

    for subj in low_subjects:
        recommendations.append(
            f"Improve {subj['subject_name']} practice urgently (scored {subj['percentage']:.1f}%)."
        )

    for subj in moderate_subjects[:2]:
        recommendations.append(
            f"Focus on {subj['subject_name']} ({subj['percentage']:.1f}%) with targeted revision and practice problems."
        )

    # 3. Weakest vs strongest subject gap
    if weakest and strongest and weakest["subject_name"] != strongest["subject_name"]:
        gap = strongest["percentage"] - weakest["percentage"]
        if gap >= 20.0 and weakest not in low_subjects:
            recommendations.append(
                f"Bridge the {gap:.1f}% gap between {strongest['subject_name']} ({strongest['percentage']:.1f}%) "
                f"and {weakest['subject_name']} ({weakest['percentage']:.1f}%)."
            )

    # 4. Overall academic performance recommendations
    if category == "Needs Improvement":
        recommendations.append(
            f"Overall score is {avg:.1f}% ({category}). Build a structured daily study timetable and schedule faculty doubt-clearing sessions."
        )
    elif category == "Average":
        recommendations.append(
            f"Overall score is {avg:.1f}% ({category}). Review foundational concepts weekly and solve past question papers."
        )
    elif category == "Good":
        recommendations.append(
            f"Solid performance ({avg:.1f}% – {category}). Prioritize weaker topics to reach the Very Good tier."
        )
    elif category == "Very Good":
        recommendations.append(
            f"Strong academic standing ({avg:.1f}% – {category}). Maintain consistent study habits and aim for 85%+."
        )
    else:  # Excellent
        recommendations.append(
            f"Outstanding performance ({avg:.1f}% – {category}). Maintain consistent study habits and explore advanced projects or peer mentoring."
        )

    return recommendations
