"""SWYNEX – AI Student Performance Analyzer (Streamlit Application)."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from database import (
    add_student,
    delete_student,
    get_all_students,
    get_student_by_id,
    init_db,
    search_students,
    student_id_exists,
    update_student,
)
from src.analysis import (
    PERFORMANCE_CATEGORIES,
    analyze_student,
    compute_dashboard_metrics,
    validate_student_input,
)
from src.prediction import predict_student_performance, simulate_what_if_prediction
from src.recommendations import generate_recommendations
from src.report import generate_student_pdf_report

# ---------------------------------------------------------------------------
# Page Configuration & Theme Styling (Blue, White, Light-Purple)
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="SWYNEX – AI Student Performance Analyzer",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

init_db()

CUSTOM_CSS = """
<style>
    /* Main background & typography */
    .stApp {
        background: linear-gradient(180deg, #F8FAFC 0%, #F5F3FF 100%);
        color: #1E293B;
    }

    /* Sidebar styling */
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #1E3A8A 0%, #312E81 65%, #4C1D95 100%);
        color: #FFFFFF;
    }
    section[data-testid="stSidebar"] * {
        color: #F8FAFC !important;
    }
    section[data-testid="stSidebar"] .stRadio > div {
        gap: 0.35rem;
    }
    section[data-testid="stSidebar"] .stRadio label {
        background: rgba(255, 255, 255, 0.08);
        border-radius: 10px;
        padding: 0.55rem 0.85rem;
        border: 1px solid rgba(255, 255, 255, 0.12);
        transition: all 0.2s ease;
    }
    section[data-testid="stSidebar"] .stRadio label:hover {
        background: rgba(255, 255, 255, 0.18);
    }

    /* Header banner */
    .swynex-banner {
        background: linear-gradient(135deg, #1E40AF 0%, #3B82F6 55%, #8B5CF6 100%);
        padding: 1.4rem 1.8rem;
        border-radius: 16px;
        color: #FFFFFF;
        margin-bottom: 1.4rem;
        box-shadow: 0 8px 24px rgba(30, 64, 175, 0.16);
    }
    .swynex-banner h1 {
        margin: 0;
        font-size: 1.75rem;
        font-weight: 700;
        color: #FFFFFF;
    }
    .swynex-banner p {
        margin: 0.35rem 0 0 0;
        font-size: 0.96rem;
        color: #EDE9FE;
    }

    /* Metric / KPI cards */
    .kpi-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-top: 4px solid #3B82F6;
        border-radius: 14px;
        padding: 1.1rem 1.2rem;
        box-shadow: 0 4px 14px rgba(15, 23, 42, 0.05);
        margin-bottom: 0.75rem;
    }
    .kpi-card.purple {
        border-top-color: #8B5CF6;
    }
    .kpi-label {
        font-size: 0.84rem;
        font-weight: 600;
        color: #64748B;
        text-transform: uppercase;
        letter-spacing: 0.04em;
    }
    .kpi-value {
        font-size: 1.85rem;
        font-weight: 700;
        color: #1E3A8A;
        margin-top: 0.25rem;
    }
    .kpi-sub {
        font-size: 0.82rem;
        color: #6D28D9;
        margin-top: 0.15rem;
    }

    /* Clean content cards */
    .info-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 14px;
        padding: 1.25rem 1.4rem;
        box-shadow: 0 4px 14px rgba(15, 23, 42, 0.04);
        margin-bottom: 1rem;
    }

    /* Recommendation item */
    .rec-item {
        background: #F5F3FF;
        border-left: 4px solid #7C3AED;
        padding: 0.8rem 1rem;
        border-radius: 8px;
        margin-bottom: 0.6rem;
        color: #1E293B;
        font-size: 0.95rem;
    }

    /* Primary buttons */
    .stButton > button[kind="primary"], .stDownloadButton > button {
        background: linear-gradient(90deg, #2563EB 0%, #7C3AED 100%);
        color: #FFFFFF;
        border: none;
        border-radius: 10px;
        font-weight: 600;
    }
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

CATEGORY_COLORS = {
    "Excellent": "#2563EB",
    "Very Good": "#7C3AED",
    "Good": "#3B82F6",
    "Average": "#A78BFA",
    "Needs Improvement": "#EF4444",
}

PAGES = [
    "Dashboard",
    "Add Student",
    "Student Performance Analysis",
    "AI Grade Prediction",
    "AI Recommendations",
    "Student Comparison",
    "Student Records",
    "Individual Report",
]


def render_banner(title: str, subtitle: str) -> None:
    st.markdown(
        f"""
        <div class="swynex-banner">
            <h1>{title}</h1>
            <p>{subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_card(label: str, value: str, sub: str = "", purple: bool = False) -> None:
    cls = "kpi-card purple" if purple else "kpi-card"
    sub_html = f'<div class="kpi-sub">{sub}</div>' if sub else ""
    st.markdown(
        f"""
        <div class="{cls}">
            <div class="kpi-label">{label}</div>
            <div class="kpi-value">{value}</div>
            {sub_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def select_student_widget(students: list[dict], key_prefix: str) -> dict | None:
    """Reusable student selector displaying 'Name (Student ID)'."""
    if not students:
        return None
    options = {f"{s['name']} ({s['student_id']})": s["student_id"] for s in students}
    selected_label = st.selectbox(
        "Select Student (by Name or Student ID)",
        options=list(options.keys()),
        key=f"{key_prefix}_student_select",
    )
    selected_id = options[selected_label]
    return get_student_by_id(selected_id)


# ---------------------------------------------------------------------------
# Sidebar Navigation
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("## 🎓 SWYNEX")
    st.caption("AI Student Performance Analyzer")
    st.markdown("---")
    selected_page = st.radio(
        "Navigation",
        options=PAGES,
        label_visibility="collapsed",
    )
    st.markdown("---")
    total_saved = len(get_all_students())
    st.metric("Saved Students", total_saved)
    st.caption("Manual Entry • SQLite Storage • AI Insights")


# ---------------------------------------------------------------------------
# Page A: Dashboard
# ---------------------------------------------------------------------------
if selected_page == "Dashboard":
    render_banner(
        "SWYNEX – AI Student Performance Analyzer",
        "Real-time academic analytics, AI-assisted predictions, and personalized insights.",
    )

    students = get_all_students()
    metrics = compute_dashboard_metrics(students)

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_kpi_card("Total Students", str(metrics["total_students"]), "Stored in SQLite")
    with c2:
        render_kpi_card("Average Marks", f"{metrics['average_marks']:.2f}%", "Across all subjects", purple=True)
    with c3:
        render_kpi_card("Average Attendance", f"{metrics['average_attendance']:.2f}%", "Class participation")
    with c4:
        render_kpi_card("Pass Percentage", f"{metrics['pass_percentage']:.2f}%", "Threshold: 40%", purple=True)

    if metrics["total_students"] == 0:
        st.info(
            "No student records found in the database yet. Go to **Add Student** in the sidebar to enter your first student record."
        )
    else:
        col_left, col_right = st.columns(2)

        with col_left:
            st.subheader("Overall Performance Distribution")
            dist_df = pd.DataFrame(
                [
                    {"Category": cat, "Students": metrics["performance_distribution"].get(cat, 0)}
                    for cat in PERFORMANCE_CATEGORIES
                ]
            )
            fig_dist = px.pie(
                dist_df,
                names="Category",
                values="Students",
                hole=0.45,
                color="Category",
                color_discrete_map=CATEGORY_COLORS,
            )
            fig_dist.update_layout(
                margin=dict(t=20, b=20, l=10, r=10),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
            )
            st.plotly_chart(fig_dist, width="stretch")

        with col_right:
            st.subheader("Subject-wise Performance")
            subj_df = pd.DataFrame(metrics["subject_performance"])
            if not subj_df.empty:
                fig_subj = px.bar(
                    subj_df,
                    x="subject_name",
                    y="average_percentage",
                    text="average_percentage",
                    labels={
                        "subject_name": "Subject",
                        "average_percentage": "Average %",
                    },
                    color="average_percentage",
                    color_continuous_scale=["#8B5CF6", "#3B82F6", "#1E40AF"],
                )
                fig_subj.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
                fig_subj.update_layout(
                    yaxis_range=[0, 110],
                    coloraxis_showscale=False,
                    margin=dict(t=20, b=20, l=10, r=10),
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                )
                st.plotly_chart(fig_subj, width="stretch")
            else:
                st.info("No subject data available.")

        st.subheader("Recent Student Records")
        recent_rows = [
            {
                "Student ID": s["student_id"],
                "Name": s["name"],
                "Department": s["department"],
                "Class / Year": s["class_year"],
                "Average %": s["average_percentage"],
                "Attendance %": s["attendance_percentage"],
                "Grade": s["grade"],
                "Category": s["performance_category"],
            }
            for s in metrics["recent_students"]
        ]
        st.dataframe(pd.DataFrame(recent_rows), width="stretch", hide_index=True)


# ---------------------------------------------------------------------------
# Page B: Add Student
# ---------------------------------------------------------------------------
elif selected_page == "Add Student":
    render_banner(
        "Add New Student",
        "Manually enter student details, subject-wise marks, and attendance.",
    )

    if "add_form_nonce" not in st.session_state:
        st.session_state.add_form_nonce = 0

    nonce = st.session_state.add_form_nonce

    num_subjects = st.number_input(
        "Number of Subjects",
        min_value=1,
        max_value=12,
        value=5,
        step=1,
        key=f"add_num_subjects_{nonce}",
    )

    with st.form(key=f"add_student_form_{nonce}"):
        st.markdown("#### Student Information")
        col1, col2 = st.columns(2)
        with col1:
            student_name = st.text_input("Student Name *", placeholder="e.g., Aarav Sharma")
            department = st.text_input("Department *", placeholder="e.g., Computer Science")
        with col2:
            student_id = st.text_input("Student ID *", placeholder="e.g., SWX2026-001")
            class_year = st.text_input("Class / Year *", placeholder="e.g., 3rd Year / B.Tech")

        st.markdown("#### Attendance Details")
        acol1, acol2 = st.columns(2)
        with acol1:
            total_classes = st.number_input("Total Classes *", min_value=1, value=60, step=1)
        with acol2:
            attended_classes = st.number_input("Attended Classes *", min_value=0, value=50, step=1)

        st.markdown("#### Subject-wise Marks")
        subjects_input = []
        for idx in range(int(num_subjects)):
            sc1, sc2, sc3 = st.columns([2, 1, 1])
            with sc1:
                s_name = st.text_input(
                    f"Subject {idx + 1} Name *",
                    placeholder=f"e.g., Subject {idx + 1}",
                    key=f"add_subj_name_{nonce}_{idx}",
                )
            with sc2:
                s_obt = st.number_input(
                    f"Marks Obtained ({idx + 1})",
                    min_value=0.0,
                    value=0.0,
                    step=1.0,
                    key=f"add_subj_obt_{nonce}_{idx}",
                )
            with sc3:
                s_tot = st.number_input(
                    f"Total Marks ({idx + 1})",
                    min_value=1.0,
                    value=100.0,
                    step=1.0,
                    key=f"add_subj_tot_{nonce}_{idx}",
                )
            subjects_input.append(
                {
                    "subject_name": s_name,
                    "marks_obtained": s_obt,
                    "total_marks": s_tot,
                }
            )

        submitted = st.form_submit_button("Save Student", type="primary")

    if submitted:
        errors = validate_student_input(
            student_id=student_id,
            name=student_name,
            department=department,
            class_year=class_year,
            subjects=subjects_input,
            total_classes=int(total_classes),
            attended_classes=int(attended_classes),
        )
        if student_id.strip() and student_id_exists(student_id):
            errors.append(f"Student ID '{student_id.strip()}' already exists. Please use a unique ID.")

        if errors:
            for err in errors:
                st.error(err)
        else:
            try:
                add_student(
                    student_id=student_id,
                    name=student_name,
                    department=department,
                    class_year=class_year,
                    subjects=subjects_input,
                    total_classes=int(total_classes),
                    attended_classes=int(attended_classes),
                )
                st.success(
                    f"Student '{student_name.strip()}' (ID: {student_id.strip()}) saved successfully! "
                    "Dashboard and analytics have been updated."
                )
                st.session_state.add_form_nonce += 1
            except ValueError as exc:
                st.error(str(exc))


# ---------------------------------------------------------------------------
# Page C: Student Performance Analysis
# ---------------------------------------------------------------------------
elif selected_page == "Student Performance Analysis":
    render_banner(
        "Student Performance Analysis",
        "Detailed academic breakdown, subject strengths, and grading metrics.",
    )

    students = get_all_students()
    if not students:
        st.info("No students found. Please add a student first on the **Add Student** page.")
    else:
        selected = select_student_widget(students, "analysis")
        if selected:
            analyzed = analyze_student(selected)

            k1, k2, k3, k4 = st.columns(4)
            with k1:
                render_kpi_card(
                    "Total Marks",
                    f"{analyzed['total_obtained']:.1f} / {analyzed['total_max']:.1f}",
                )
            with k2:
                render_kpi_card(
                    "Average Percentage",
                    f"{analyzed['average_percentage']:.2f}%",
                    purple=True,
                )
            with k3:
                render_kpi_card(
                    "Attendance",
                    f"{analyzed['attendance_percentage']:.2f}%",
                    f"{analyzed['attended_classes']} / {analyzed['total_classes']} classes",
                )
            with k4:
                render_kpi_card(
                    "Grade & Category",
                    analyzed["grade"],
                    analyzed["performance_category"],
                    purple=True,
                )

            sc1, sc2 = st.columns(2)
            with sc1:
                strong = analyzed["strongest_subject"]
                if strong:
                    st.success(
                        f"**Strongest Subject:** {strong['subject_name']} ({strong['percentage']:.2f}%)"
                    )
            with sc2:
                weak = analyzed["weakest_subject"]
                if weak:
                    st.warning(
                        f"**Weakest Subject:** {weak['subject_name']} ({weak['percentage']:.2f}%)"
                    )

            st.subheader("Individual Subject Marks")
            subj_df = pd.DataFrame(analyzed["subject_breakdown"])
            col_tbl, col_chart = st.columns([1, 1.3])
            with col_tbl:
                display_df = subj_df.rename(
                    columns={
                        "subject_name": "Subject",
                        "marks_obtained": "Obtained",
                        "total_marks": "Maximum",
                        "percentage": "Percentage (%)",
                    }
                )
                st.dataframe(display_df, width="stretch", hide_index=True)

            with col_chart:
                fig = px.bar(
                    subj_df,
                    x="subject_name",
                    y="percentage",
                    text="percentage",
                    labels={"subject_name": "Subject", "percentage": "Score (%)"},
                    color="percentage",
                    color_continuous_scale=["#EF4444", "#8B5CF6", "#2563EB"],
                )
                fig.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
                fig.update_layout(
                    yaxis_range=[0, 110],
                    coloraxis_showscale=False,
                    margin=dict(t=20, b=20, l=10, r=10),
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                )
                st.plotly_chart(fig, width="stretch")


# ---------------------------------------------------------------------------
# Page D: AI Grade Prediction
# ---------------------------------------------------------------------------
elif selected_page == "AI Grade Prediction":
    render_banner(
        "AI Grade Prediction",
        "Scikit-learn Random Forest model for expected academic performance.",
    )

    students = get_all_students()
    if not students:
        st.info("No students found. Please add a student first to run AI predictions.")
    else:
        selected = select_student_widget(students, "predict")
        if selected:
            analyzed = analyze_student(selected)
            prediction = predict_student_performance(analyzed, students)

            if prediction["data_source"] == "sample":
                st.warning(f"**Sample-Data Mode:** {prediction['source_notice']}")
            else:
                st.info(f"**Database-Trained Mode:** {prediction['source_notice']}")

            p1, p2, p3 = st.columns(3)
            with p1:
                render_kpi_card(
                    "Predicted Score",
                    f"{prediction['predicted_percentage']:.2f}%",
                    f"Current: {analyzed['average_percentage']:.2f}%",
                )
            with p2:
                render_kpi_card(
                    "Expected Grade",
                    prediction["predicted_grade"],
                    f"Current Grade: {analyzed['grade']}",
                    purple=True,
                )
            with p3:
                render_kpi_card(
                    "Expected Category",
                    prediction["predicted_category"],
                    f"Training profiles: {prediction['training_count']}",
                )

            st.markdown("---")
            st.subheader("What-If Performance Simulator")
            st.caption(
                "Adjust hypothetical average marks and attendance to observe how the ML model's expectation responds."
            )
            w1, w2 = st.columns(2)
            with w1:
                sim_marks = st.slider(
                    "Simulated Average Marks (%)",
                    min_value=0.0,
                    max_value=100.0,
                    value=float(analyzed["average_percentage"]),
                    step=1.0,
                )
            with w2:
                sim_att = st.slider(
                    "Simulated Attendance (%)",
                    min_value=0.0,
                    max_value=100.0,
                    value=float(analyzed["attendance_percentage"]),
                    step=1.0,
                )

            min_s = analyzed["weakest_subject"]["percentage"] if analyzed["weakest_subject"] else sim_marks
            max_s = analyzed["strongest_subject"]["percentage"] if analyzed["strongest_subject"] else sim_marks
            sim_res = simulate_what_if_prediction(
                simulated_avg_marks=sim_marks,
                simulated_attendance=sim_att,
                min_subject_pct=min(sim_marks, min_s),
                max_subject_pct=max(sim_marks, max_s),
                all_students=students,
            )
            st.info(
                f"**Simulated Outcome:** Expected Score **{sim_res['predicted_percentage']:.2f}%** | "
                f"Expected Grade **{sim_res['predicted_grade']}** | "
                f"Category **{sim_res['predicted_category']}**"
            )


# ---------------------------------------------------------------------------
# Page E: AI Recommendations
# ---------------------------------------------------------------------------
elif selected_page == "AI Recommendations":
    render_banner(
        "AI Personalized Recommendations",
        "Actionable study and attendance guidance tailored to each student's actual data.",
    )

    students = get_all_students()
    if not students:
        st.info("No students found. Please add a student first to view recommendations.")
    else:
        selected = select_student_widget(students, "recs")
        if selected:
            analyzed = analyze_student(selected)
            recs = generate_recommendations(analyzed)

            c1, c2, c3 = st.columns(3)
            with c1:
                render_kpi_card("Student", analyzed["name"], f"ID: {analyzed['student_id']}")
            with c2:
                render_kpi_card(
                    "Overall Score",
                    f"{analyzed['average_percentage']:.2f}%",
                    analyzed["performance_category"],
                    purple=True,
                )
            with c3:
                render_kpi_card(
                    "Attendance",
                    f"{analyzed['attendance_percentage']:.2f}%",
                    f"Grade: {analyzed['grade']}",
                )

            st.subheader("Personalized Action Plan")
            for idx, rec in enumerate(recs, start=1):
                st.markdown(
                    f'<div class="rec-item"><strong>{idx}.</strong> {rec}</div>',
                    unsafe_allow_html=True,
                )


# ---------------------------------------------------------------------------
# Page F: Student Comparison
# ---------------------------------------------------------------------------
elif selected_page == "Student Comparison":
    render_banner(
        "Student Comparison",
        "Compare marks, attendance, grades, and subject-wise performance across multiple students.",
    )

    students = get_all_students()
    if len(students) < 2:
        st.info(
            "At least **2 saved students** are required for comparison. Please add more students on the **Add Student** page."
        )
    else:
        options = {f"{s['name']} ({s['student_id']})": s["student_id"] for s in students}
        default_selection = list(options.keys())[:2]
        selected_labels = st.multiselect(
            "Select 2 or more students to compare",
            options=list(options.keys()),
            default=default_selection,
        )

        if len(selected_labels) < 2:
            st.warning("Please select at least 2 students to display comparison charts.")
        else:
            selected_students = [
                analyze_student(get_student_by_id(options[lbl])) for lbl in selected_labels
            ]

            comp_rows = [
                {
                    "Student ID": s["student_id"],
                    "Name": s["name"],
                    "Average Marks (%)": s["average_percentage"],
                    "Attendance (%)": s["attendance_percentage"],
                    "Grade": s["grade"],
                    "Category": s["performance_category"],
                }
                for s in selected_students
            ]
            st.subheader("Summary Comparison")
            st.dataframe(pd.DataFrame(comp_rows), width="stretch", hide_index=True)

            # Grouped bar: Average Marks vs Attendance
            fig_ov = go.Figure()
            names = [f"{s['name']} ({s['student_id']})" for s in selected_students]
            fig_ov.add_trace(
                go.Bar(
                    name="Average Marks (%)",
                    x=names,
                    y=[s["average_percentage"] for s in selected_students],
                    marker_color="#2563EB",
                )
            )
            fig_ov.add_trace(
                go.Bar(
                    name="Attendance (%)",
                    x=names,
                    y=[s["attendance_percentage"] for s in selected_students],
                    marker_color="#8B5CF6",
                )
            )
            fig_ov.update_layout(
                barmode="group",
                yaxis_range=[0, 105],
                title="Overall Marks vs Attendance",
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
            )
            st.plotly_chart(fig_ov, width="stretch")

            # Subject-wise comparison
            subj_records = []
            for s in selected_students:
                label = f"{s['name']} ({s['student_id']})"
                for subj in s["subject_breakdown"]:
                    subj_records.append(
                        {
                            "Student": label,
                            "Subject": subj["subject_name"],
                            "Percentage": subj["percentage"],
                        }
                    )
            if subj_records:
                st.subheader("Subject-wise Comparison")
                fig_sub = px.bar(
                    pd.DataFrame(subj_records),
                    x="Subject",
                    y="Percentage",
                    color="Student",
                    barmode="group",
                    color_discrete_sequence=["#2563EB", "#7C3AED", "#0EA5E9", "#A855F7", "#1E40AF"],
                )
                fig_sub.update_layout(
                    yaxis_range=[0, 105],
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                )
                st.plotly_chart(fig_sub, width="stretch")


# ---------------------------------------------------------------------------
# Page G: Student Records
# ---------------------------------------------------------------------------
elif selected_page == "Student Records":
    render_banner(
        "Student Records",
        "Search, view, edit, or delete saved student records in SQLite.",
    )

    search_query = st.text_input(
        "Search Students",
        placeholder="Search by Student ID, Name, Department, or Class/Year...",
    )
    records = search_students(search_query) if search_query.strip() else get_all_students()

    if not records:
        st.info("No matching student records found.")
    else:
        st.caption(f"Showing {len(records)} student record(s)")
        for student in records:
            analyzed = analyze_student(student)
            sid = analyzed["student_id"]
            with st.container():
                col_info, col_view, col_edit, col_del = st.columns([4.5, 1, 1, 1])
                with col_info:
                    st.markdown(
                        f"**{analyzed['name']}** (`{sid}`) — {analyzed['department']} | {analyzed['class_year']}  \n"
                        f"Score: **{analyzed['average_percentage']:.2f}%** (Grade **{analyzed['grade']}**, {analyzed['performance_category']}) | "
                        f"Attendance: **{analyzed['attendance_percentage']:.2f}%**"
                    )
                with col_view:
                    if st.button("View", key=f"btn_view_{sid}"):
                        st.session_state[f"view_open_{sid}"] = not st.session_state.get(
                            f"view_open_{sid}", False
                        )
                        st.session_state[f"edit_open_{sid}"] = False
                with col_edit:
                    if st.button("Edit", key=f"btn_edit_{sid}"):
                        st.session_state[f"edit_open_{sid}"] = not st.session_state.get(
                            f"edit_open_{sid}", False
                        )
                        st.session_state[f"view_open_{sid}"] = False
                with col_del:
                    if st.button("Delete", key=f"btn_del_{sid}"):
                        st.session_state[f"confirm_del_{sid}"] = True

                # View Panel
                if st.session_state.get(f"view_open_{sid}", False):
                    with st.expander(f"Details for {analyzed['name']} ({sid})", expanded=True):
                        st.write(
                            f"**Total Marks:** {analyzed['total_obtained']:.1f} / {analyzed['total_max']:.1f} | "
                            f"**Attendance:** {analyzed['attended_classes']} / {analyzed['total_classes']} classes"
                        )
                        st.dataframe(
                            pd.DataFrame(analyzed["subject_breakdown"]),
                            width="stretch",
                            hide_index=True,
                        )

                # Delete Confirmation
                if st.session_state.get(f"confirm_del_{sid}", False):
                    st.warning(f"Are you sure you want to delete **{analyzed['name']} ({sid})**?")
                    dc1, dc2, _ = st.columns([1.2, 1, 4])
                    with dc1:
                        if st.button("Confirm Delete", key=f"confirm_yes_{sid}", type="primary"):
                            delete_student(sid)
                            st.session_state.pop(f"confirm_del_{sid}", None)
                            st.success(f"Deleted student '{sid}'.")
                            st.rerun()
                    with dc2:
                        if st.button("Cancel", key=f"confirm_no_{sid}"):
                            st.session_state[f"confirm_del_{sid}"] = False
                            st.rerun()

                # Edit Panel
                if st.session_state.get(f"edit_open_{sid}", False):
                    with st.expander(f"Edit {analyzed['name']} ({sid})", expanded=True):
                        edit_num_subj = st.number_input(
                            "Number of Subjects",
                            min_value=1,
                            max_value=12,
                            value=max(1, len(student["subjects"])),
                            step=1,
                            key=f"edit_num_subj_{sid}",
                        )
                        with st.form(key=f"edit_form_{sid}"):
                            ec1, ec2 = st.columns(2)
                            with ec1:
                                e_name = st.text_input("Student Name *", value=student["name"])
                                e_dept = st.text_input("Department *", value=student["department"])
                            with ec2:
                                e_sid = st.text_input("Student ID *", value=student["student_id"])
                                e_year = st.text_input("Class / Year *", value=student["class_year"])

                            ea1, ea2 = st.columns(2)
                            with ea1:
                                e_tot_cls = st.number_input(
                                    "Total Classes *",
                                    min_value=1,
                                    value=max(1, int(student["total_classes"])),
                                    step=1,
                                )
                            with ea2:
                                e_att_cls = st.number_input(
                                    "Attended Classes *",
                                    min_value=0,
                                    value=int(student["attended_classes"]),
                                    step=1,
                                )

                            edited_subjects = []
                            existing_subjs = student["subjects"]
                            for i in range(int(edit_num_subj)):
                                def_subj = (
                                    existing_subjs[i]
                                    if i < len(existing_subjs)
                                    else {"subject_name": "", "marks_obtained": 0.0, "total_marks": 100.0}
                                )
                                sc1, sc2, sc3 = st.columns([2, 1, 1])
                                with sc1:
                                    es_name = st.text_input(
                                        f"Subject {i + 1} Name *",
                                        value=def_subj["subject_name"],
                                        key=f"e_sname_{sid}_{i}",
                                    )
                                with sc2:
                                    es_obt = st.number_input(
                                        f"Obtained ({i + 1})",
                                        min_value=0.0,
                                        value=float(def_subj["marks_obtained"]),
                                        step=1.0,
                                        key=f"e_sobt_{sid}_{i}",
                                    )
                                with sc3:
                                    es_tot = st.number_input(
                                        f"Total ({i + 1})",
                                        min_value=1.0,
                                        value=max(1.0, float(def_subj["total_marks"])),
                                        step=1.0,
                                        key=f"e_stot_{sid}_{i}",
                                    )
                                edited_subjects.append(
                                    {
                                        "subject_name": es_name,
                                        "marks_obtained": es_obt,
                                        "total_marks": es_tot,
                                    }
                                )

                            sc_save, sc_cancel = st.columns([1.2, 4])
                            with sc_save:
                                save_edit = st.form_submit_button("Save Changes", type="primary")
                            with sc_cancel:
                                cancel_edit = st.form_submit_button("Cancel")

                        if cancel_edit:
                            st.session_state[f"edit_open_{sid}"] = False
                            st.rerun()

                        if save_edit:
                            errs = validate_student_input(
                                student_id=e_sid,
                                name=e_name,
                                department=e_dept,
                                class_year=e_year,
                                subjects=edited_subjects,
                                total_classes=int(e_tot_cls),
                                attended_classes=int(e_att_cls),
                            )
                            if e_sid.strip() and student_id_exists(
                                e_sid, exclude_student_id=student["student_id"]
                            ):
                                errs.append(
                                    f"Student ID '{e_sid.strip()}' already belongs to another student."
                                )
                            if errs:
                                for err in errs:
                                    st.error(err)
                            else:
                                try:
                                    update_student(
                                        original_student_id=student["student_id"],
                                        new_student_id=e_sid,
                                        name=e_name,
                                        department=e_dept,
                                        class_year=e_year,
                                        subjects=edited_subjects,
                                        total_classes=int(e_tot_cls),
                                        attended_classes=int(e_att_cls),
                                    )
                                    st.session_state[f"edit_open_{sid}"] = False
                                    st.success(f"Updated record for '{e_name.strip()}'!")
                                    st.rerun()
                                except ValueError as exc:
                                    st.error(str(exc))

                st.markdown("---")


# ---------------------------------------------------------------------------
# Page H: Individual Report
# ---------------------------------------------------------------------------
elif selected_page == "Individual Report":
    render_banner(
        "Individual Student Report",
        "Preview and download a comprehensive PDF performance report.",
    )

    students = get_all_students()
    if not students:
        st.info("No students found. Please add a student first to generate a PDF report.")
    else:
        selected = select_student_widget(students, "report")
        if selected:
            analyzed = analyze_student(selected)
            recs = generate_recommendations(analyzed)
            pdf_bytes = generate_student_pdf_report(analyzed, recommendations=recs)

            st.subheader("Report Preview")
            r1, r2, r3, r4 = st.columns(4)
            with r1:
                render_kpi_card("Student", analyzed["name"], f"ID: {analyzed['student_id']}")
            with r2:
                render_kpi_card("Total %", f"{analyzed['average_percentage']:.2f}%", purple=True)
            with r3:
                render_kpi_card("Attendance", f"{analyzed['attendance_percentage']:.2f}%")
            with r4:
                render_kpi_card(
                    "Grade",
                    analyzed["grade"],
                    analyzed["performance_category"],
                    purple=True,
                )

            st.markdown("#### Subject-wise Marks")
            st.dataframe(
                pd.DataFrame(analyzed["subject_breakdown"]),
                width="stretch",
                hide_index=True,
            )

            st.markdown("#### AI Recommendations")
            for idx, rec in enumerate(recs, start=1):
                st.write(f"{idx}. {rec}")

            st.download_button(
                label="Download PDF Report",
                data=pdf_bytes,
                file_name=f"SWYNEX_Report_{analyzed['student_id']}.pdf",
                mime="application/pdf",
                type="primary",
            )
