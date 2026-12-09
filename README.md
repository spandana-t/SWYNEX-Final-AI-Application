# SWYNEX – AI Student Performance Analyzer

**SWYNEX Internship Task 4 Project**

A clean, modern, SQLite-backed Streamlit web application for manually managing student academic records, analyzing subject-wise performance, generating Scikit-learn ML performance predictions, producing personalized AI recommendations, comparing students with interactive Plotly charts, and exporting downloadable PDF reports.

---

## Features

- **Dashboard**: Real-time KPIs (Total Students, Average Marks, Average Attendance, Pass Percentage), Overall Performance Distribution chart, Subject-wise Performance chart, and Recent Student Records.
- **Add Student**: Manual entry form for student details, dynamic subject count, subject-wise marks, and attendance with full input validation and duplicate Student ID protection.
- **Student Performance Analysis**: Individual subject breakdown, total marks, average percentage, attendance percentage, grade, performance category, strongest subject, and weakest subject.
- **AI Grade Prediction**: Scikit-learn Random Forest regressor & classifier with an interactive What-If simulator. Clearly distinguishes sample training data from database-driven training data and avoids fake accuracy claims.
- **AI Recommendations**: Dynamic, personalized recommendations based on low subject marks, attendance percentage, subject gaps, and overall performance.
- **Student Comparison**: Multi-student comparison across average marks, attendance, grades, and subject-wise performance using interactive Plotly charts.
- **Student Records**: Search, view, edit, and delete saved student records with persistent SQLite storage.
- **Individual Report**: Preview and download a formatted PDF performance report using ReportLab.

---

## Technology Stack

- **Python**
- **Streamlit**
- **Pandas & NumPy**
- **Scikit-learn**
- **Plotly**
- **SQLite**
- **ReportLab**

---

## Project Structure

```text
SWYNEX-Final-AI-Application/
├── app.py                  # Main Streamlit multi-page application
├── database.py             # SQLite schema & CRUD operations
├── requirements.txt        # Python dependencies
├── README.md               # Project documentation
├── src/
│   ├── __init__.py
│   ├── analysis.py         # Validation, calculations, grading, dashboard metrics
│   ├── prediction.py       # Scikit-learn ML prediction & what-if simulator
│   ├── recommendations.py  # Personalized AI recommendation engine
│   └── report.py           # ReportLab PDF report generator
└── tests/
    └── test_app.py         # Automated unit & integration tests
```

---

## Setup & Run

1. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Run the Streamlit application**:
   ```bash
   streamlit run app.py
   ```

3. **Run automated tests**:
   ```bash
   python -m unittest discover -s tests -v
   ```
