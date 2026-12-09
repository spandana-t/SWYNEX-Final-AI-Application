"""Automated test suite for SWYNEX – AI Student Performance Analyzer."""

from __future__ import annotations

import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from database import (
    add_student,
    delete_student,
    get_all_students,
    get_student_by_id,
    get_student_count,
    init_db,
    search_students,
    update_student,
)
from src.analysis import (
    analyze_student,
    assign_grade,
    calculate_attendance_percentage,
    calculate_marks_summary,
    categorize_performance,
    compute_dashboard_metrics,
    validate_student_input,
)
from src.prediction import predict_student_performance
from src.recommendations import generate_recommendations
from src.report import generate_student_pdf_report


class TestSwynexApp(unittest.TestCase):
    """End-to-end unit and integration tests for SWYNEX."""

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "test_swynex.db")
        init_db(self.db_path)

        self.sample_subjects = [
            {"subject_name": "Mathematics", "marks_obtained": 88, "total_marks": 100},
            {"subject_name": "Physics", "marks_obtained": 76, "total_marks": 100},
            {"subject_name": "Computer Science", "marks_obtained": 94, "total_marks": 100},
        ]

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_empty_database_handling(self) -> None:
        students = get_all_students(self.db_path)
        self.assertEqual(students, [])
        self.assertEqual(get_student_count(self.db_path), 0)

        metrics = compute_dashboard_metrics(students)
        self.assertEqual(metrics["total_students"], 0)
        self.assertEqual(metrics["average_marks"], 0.0)
        self.assertEqual(metrics["average_attendance"], 0.0)
        self.assertEqual(metrics["pass_percentage"], 0.0)
        self.assertEqual(metrics["subject_performance"], [])
        self.assertEqual(metrics["recent_students"], [])

    def test_add_student_and_persistence(self) -> None:
        add_student(
            student_id="SWX001",
            name="Aarav Sharma",
            department="Computer Science",
            class_year="3rd Year",
            subjects=self.sample_subjects,
            total_classes=60,
            attended_classes=54,
            db_path=self.db_path,
        )
        # Re-read from disk to verify SQLite persistence
        fetched = get_student_by_id("SWX001", db_path=self.db_path)
        self.assertIsNotNone(fetched)
        self.assertEqual(fetched["name"], "Aarav Sharma")
        self.assertEqual(len(fetched["subjects"]), 3)
        self.assertEqual(fetched["attended_classes"], 54)
        self.assertEqual(fetched["total_classes"], 60)

    def test_duplicate_student_id_validation(self) -> None:
        add_student(
            student_id="SWX001",
            name="Aarav Sharma",
            department="CS",
            class_year="3rd Year",
            subjects=self.sample_subjects,
            total_classes=50,
            attended_classes=45,
            db_path=self.db_path,
        )
        with self.assertRaises(ValueError):
            add_student(
                student_id="swx001",
                name="Duplicate User",
                department="CS",
                class_year="3rd Year",
                subjects=self.sample_subjects,
                total_classes=50,
                attended_classes=40,
                db_path=self.db_path,
            )

    def test_edit_student_record(self) -> None:
        add_student(
            student_id="SWX002",
            name="Priya Nair",
            department="IT",
            class_year="2nd Year",
            subjects=self.sample_subjects,
            total_classes=50,
            attended_classes=40,
            db_path=self.db_path,
        )
        updated_subjects = [
            {"subject_name": "Mathematics", "marks_obtained": 95, "total_marks": 100},
            {"subject_name": "Physics", "marks_obtained": 90, "total_marks": 100},
        ]
        update_student(
            original_student_id="SWX002",
            new_student_id="SWX002-U",
            name="Priya Nair Updated",
            department="AI & DS",
            class_year="3rd Year",
            subjects=updated_subjects,
            total_classes=60,
            attended_classes=57,
            db_path=self.db_path,
        )
        self.assertIsNone(get_student_by_id("SWX002", db_path=self.db_path))
        updated = get_student_by_id("SWX002-U", db_path=self.db_path)
        self.assertIsNotNone(updated)
        self.assertEqual(updated["name"], "Priya Nair Updated")
        self.assertEqual(len(updated["subjects"]), 2)
        self.assertEqual(updated["attended_classes"], 57)

    def test_delete_student_record(self) -> None:
        add_student(
            student_id="SWX003",
            name="Rohan Verma",
            department="ECE",
            class_year="1st Year",
            subjects=self.sample_subjects,
            total_classes=40,
            attended_classes=30,
            db_path=self.db_path,
        )
        self.assertTrue(delete_student("SWX003", db_path=self.db_path))
        self.assertIsNone(get_student_by_id("SWX003", db_path=self.db_path))
        self.assertEqual(get_student_count(self.db_path), 0)

    def test_search_students(self) -> None:
        add_student(
            student_id="SWX010",
            name="Meera Patel",
            department="Data Science",
            class_year="4th Year",
            subjects=self.sample_subjects,
            total_classes=50,
            attended_classes=48,
            db_path=self.db_path,
        )
        results = search_students("Meera", db_path=self.db_path)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["student_id"], "SWX010")

    def test_input_validation_errors(self) -> None:
        errs = validate_student_input(
            student_id="",
            name="",
            department="CS",
            class_year="1st",
            subjects=[
                {"subject_name": "Math", "marks_obtained": -5, "total_marks": 100},
                {"subject_name": "Science", "marks_obtained": 110, "total_marks": 100},
            ],
            total_classes=40,
            attended_classes=45,
        )
        self.assertTrue(any("Student ID" in e for e in errs))
        self.assertTrue(any("Student Name" in e for e in errs))
        self.assertTrue(any("negative" in e for e in errs))
        self.assertTrue(any("exceed total marks" in e for e in errs))
        self.assertTrue(any("exceed total classes" in e for e in errs))

    def test_marks_and_attendance_calculations(self) -> None:
        summary = calculate_marks_summary(self.sample_subjects)
        self.assertEqual(summary["total_obtained"], 258.0)
        self.assertEqual(summary["total_max"], 300.0)
        self.assertEqual(summary["average_percentage"], 86.0)
        self.assertEqual(summary["strongest_subject"]["subject_name"], "Computer Science")
        self.assertEqual(summary["weakest_subject"]["subject_name"], "Physics")

        self.assertEqual(calculate_attendance_percentage(45, 60), 75.0)
        self.assertEqual(calculate_attendance_percentage(0, 0), 0.0)

    def test_grade_assignment_and_categorization(self) -> None:
        self.assertEqual(assign_grade(95), "A+")
        self.assertEqual(assign_grade(82), "A")
        self.assertEqual(assign_grade(72), "B+")
        self.assertEqual(assign_grade(63), "B")
        self.assertEqual(assign_grade(52), "C")
        self.assertEqual(assign_grade(42), "D")
        self.assertEqual(assign_grade(35), "F")

        self.assertEqual(categorize_performance(90), "Excellent")
        self.assertEqual(categorize_performance(78), "Very Good")
        self.assertEqual(categorize_performance(65), "Good")
        self.assertEqual(categorize_performance(50), "Average")
        self.assertEqual(categorize_performance(30), "Needs Improvement")

    def test_ai_recommendations_change_with_data(self) -> None:
        weak_student = {
            "student_id": "W1",
            "name": "Weak Student",
            "department": "CS",
            "class_year": "1st",
            "subjects": [
                {"subject_name": "Mathematics", "marks_obtained": 32, "total_marks": 100},
                {"subject_name": "English", "marks_obtained": 72, "total_marks": 100},
            ],
            "total_classes": 50,
            "attended_classes": 25,
        }
        strong_student = {
            "student_id": "S1",
            "name": "Strong Student",
            "department": "CS",
            "class_year": "1st",
            "subjects": [
                {"subject_name": "Mathematics", "marks_obtained": 92, "total_marks": 100},
                {"subject_name": "English", "marks_obtained": 89, "total_marks": 100},
            ],
            "total_classes": 50,
            "attended_classes": 48,
        }
        weak_recs = generate_recommendations(weak_student)
        strong_recs = generate_recommendations(strong_student)

        self.assertTrue(any("Mathematics" in r for r in weak_recs))
        self.assertTrue(any("attendance" in r.lower() for r in weak_recs))
        self.assertNotEqual(weak_recs, strong_recs)

    def test_ml_prediction_and_pdf_report(self) -> None:
        add_student(
            student_id="SWX100",
            name="Karan Mehta",
            department="Mechanical",
            class_year="3rd Year",
            subjects=self.sample_subjects,
            total_classes=50,
            attended_classes=44,
            db_path=self.db_path,
        )
        students = get_all_students(self.db_path)
        analyzed = analyze_student(students[0])
        pred = predict_student_performance(analyzed, students)
        self.assertEqual(pred["data_source"], "sample")
        self.assertGreaterEqual(pred["predicted_percentage"], 0.0)
        self.assertLessEqual(pred["predicted_percentage"], 100.0)

        pdf_bytes = generate_student_pdf_report(analyzed)
        self.assertTrue(pdf_bytes.startswith(b"%PDF"))
        self.assertGreater(len(pdf_bytes), 1000)


if __name__ == "__main__":
    unittest.main(verbosity=2)
