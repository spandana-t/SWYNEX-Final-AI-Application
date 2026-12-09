"""Downloadable PDF report generator using ReportLab."""

from __future__ import annotations

import io
from datetime import datetime
from typing import Any, Dict, List

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from src.analysis import analyze_student
from src.recommendations import generate_recommendations


def generate_student_pdf_report(
    student: Dict[str, Any],
    recommendations: List[str] | None = None,
) -> bytes:
    """Generate a styled PDF performance report for a single student and return bytes."""
    analyzed = student if "subject_breakdown" in student else analyze_student(student)
    recs = recommendations if recommendations is not None else generate_recommendations(analyzed)

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=0.65 * inch,
        leftMargin=0.65 * inch,
        topMargin=0.6 * inch,
        bottomMargin=0.6 * inch,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "SwynexTitle",
        parent=styles["Heading1"],
        fontSize=18,
        textColor=colors.HexColor("#1E3A8A"),
        spaceAfter=4,
    )
    subtitle_style = ParagraphStyle(
        "SwynexSubtitle",
        parent=styles["Normal"],
        fontSize=10,
        textColor=colors.HexColor("#6D28D9"),
        spaceAfter=14,
    )
    section_style = ParagraphStyle(
        "SwynexSection",
        parent=styles["Heading2"],
        fontSize=13,
        textColor=colors.HexColor("#1E40AF"),
        spaceBefore=12,
        spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "SwynexBody",
        parent=styles["Normal"],
        fontSize=10,
        leading=14,
        textColor=colors.HexColor("#1F2937"),
    )

    elements: List[Any] = []

    # Header
    elements.append(Paragraph("SWYNEX – AI Student Performance Analyzer", title_style))
    elements.append(
        Paragraph(
            f"Individual Academic Performance Report &nbsp;|&nbsp; Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            subtitle_style,
        )
    )

    # Student Details Table
    elements.append(Paragraph("Student Details", section_style))
    details_data = [
        ["Student Name", analyzed["name"], "Student ID", analyzed["student_id"]],
        ["Department", analyzed["department"], "Class / Year", analyzed["class_year"]],
        [
            "Classes Attended",
            f"{analyzed['attended_classes']} / {analyzed['total_classes']}",
            "Attendance %",
            f"{analyzed['attendance_percentage']:.2f}%",
        ],
    ]
    details_table = Table(details_data, colWidths=[1.35 * inch, 2.15 * inch, 1.35 * inch, 1.85 * inch])
    details_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#EDE9FE")),
                ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#EDE9FE")),
                ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#1E293B")),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9.5),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    elements.append(details_table)
    elements.append(Spacer(1, 10))

    # Summary Metrics Table
    elements.append(Paragraph("Performance Summary", section_style))
    summary_data = [
        ["Total Marks", "Overall Percentage", "Grade", "Performance Category"],
        [
            f"{analyzed['total_obtained']:.1f} / {analyzed['total_max']:.1f}",
            f"{analyzed['average_percentage']:.2f}%",
            analyzed["grade"],
            analyzed["performance_category"],
        ],
    ]
    summary_table = Table(summary_data, colWidths=[1.65 * inch, 1.65 * inch, 1.2 * inch, 2.2 * inch])
    summary_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E40AF")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("BACKGROUND", (0, 1), (-1, 1), colors.HexColor("#F5F3FF")),
                ("FONTNAME", (0, 1), (-1, 1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 10),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("PADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    elements.append(summary_table)
    elements.append(Spacer(1, 10))

    # Subject-wise Marks Table
    elements.append(Paragraph("Subject-wise Marks", section_style))
    subj_rows = [["Subject Name", "Marks Obtained", "Maximum Marks", "Percentage"]]
    for subj in analyzed["subject_breakdown"]:
        subj_rows.append(
            [
                subj["subject_name"],
                f"{subj['marks_obtained']:.1f}",
                f"{subj['total_marks']:.1f}",
                f"{subj['percentage']:.2f}%",
            ]
        )

    subj_table = Table(subj_rows, colWidths=[2.5 * inch, 1.4 * inch, 1.4 * inch, 1.4 * inch])
    subj_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#3B82F6")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("ALIGN", (1, 0), (-1, -1), "CENTER"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ("FONTSIZE", (0, 0), (-1, -1), 9.5),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    elements.append(subj_table)
    elements.append(Spacer(1, 12))

    # AI Recommendations
    elements.append(Paragraph("AI Personalized Recommendations", section_style))
    for idx, rec in enumerate(recs, start=1):
        elements.append(Paragraph(f"{idx}. {rec}", body_style))
        elements.append(Spacer(1, 4))

    doc.build(elements)
    buffer.seek(0)
    return buffer.getvalue()
