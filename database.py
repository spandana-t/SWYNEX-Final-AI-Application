"""SQLite database layer for SWYNEX – AI Student Performance Analyzer."""

from __future__ import annotations

import os
import sqlite3
from datetime import datetime
from typing import Any, Dict, List, Optional

DEFAULT_DB_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "swynex_students.db"
)


def _get_connection(db_path: str = DEFAULT_DB_PATH) -> sqlite3.Connection:
    """Create a SQLite connection with foreign keys enabled and Row factory."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(db_path: str = DEFAULT_DB_PATH) -> None:
    """Initialize SQLite tables for students, subject marks, and attendance."""
    conn = _get_connection(db_path)
    try:
        with conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS students (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    student_id TEXT UNIQUE NOT NULL,
                    name TEXT NOT NULL,
                    department TEXT NOT NULL,
                    class_year TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS subject_marks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    student_id TEXT NOT NULL,
                    subject_name TEXT NOT NULL,
                    marks_obtained REAL NOT NULL,
                    total_marks REAL NOT NULL,
                    FOREIGN KEY (student_id) REFERENCES students(student_id)
                        ON DELETE CASCADE ON UPDATE CASCADE
                );
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS attendance (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    student_id TEXT UNIQUE NOT NULL,
                    total_classes INTEGER NOT NULL,
                    attended_classes INTEGER NOT NULL,
                    FOREIGN KEY (student_id) REFERENCES students(student_id)
                        ON DELETE CASCADE ON UPDATE CASCADE
                );
                """
            )
    finally:
        conn.close()


def student_id_exists(
    student_id: str,
    db_path: str = DEFAULT_DB_PATH,
    exclude_student_id: Optional[str] = None,
) -> bool:
    """Check whether a student_id already exists (case-insensitive)."""
    cleaned = student_id.strip()
    if not cleaned:
        return False
    conn = _get_connection(db_path)
    try:
        if exclude_student_id:
            row = conn.execute(
                "SELECT 1 FROM students WHERE LOWER(student_id) = LOWER(?) AND LOWER(student_id) != LOWER(?);",
                (cleaned, exclude_student_id.strip()),
            ).fetchone()
        else:
            row = conn.execute(
                "SELECT 1 FROM students WHERE LOWER(student_id) = LOWER(?);",
                (cleaned,),
            ).fetchone()
        return row is not None
    finally:
        conn.close()


def add_student(
    student_id: str,
    name: str,
    department: str,
    class_year: str,
    subjects: List[Dict[str, Any]],
    total_classes: int,
    attended_classes: int,
    db_path: str = DEFAULT_DB_PATH,
) -> None:
    """Insert a new student record along with subject marks and attendance."""
    init_db(db_path)
    sid = student_id.strip()
    if student_id_exists(sid, db_path=db_path):
        raise ValueError(f"Student ID '{sid}' already exists. Student ID must be unique.")

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = _get_connection(db_path)
    try:
        with conn:
            conn.execute(
                """
                INSERT INTO students (student_id, name, department, class_year, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?);
                """,
                (sid, name.strip(), department.strip(), class_year.strip(), now, now),
            )
            for subj in subjects:
                conn.execute(
                    """
                    INSERT INTO subject_marks (student_id, subject_name, marks_obtained, total_marks)
                    VALUES (?, ?, ?, ?);
                    """,
                    (
                        sid,
                        str(subj["subject_name"]).strip(),
                        float(subj["marks_obtained"]),
                        float(subj["total_marks"]),
                    ),
                )
            conn.execute(
                """
                INSERT INTO attendance (student_id, total_classes, attended_classes)
                VALUES (?, ?, ?);
                """,
                (sid, int(total_classes), int(attended_classes)),
            )
    except sqlite3.IntegrityError as exc:
        raise ValueError(f"Database integrity error: {exc}") from exc
    finally:
        conn.close()


def _hydrate_student(conn: sqlite3.Connection, row: sqlite3.Row) -> Dict[str, Any]:
    """Build a complete student dictionary from a students table row."""
    sid = row["student_id"]
    subj_rows = conn.execute(
        """
        SELECT subject_name, marks_obtained, total_marks
        FROM subject_marks
        WHERE student_id = ?
        ORDER BY id ASC;
        """,
        (sid,),
    ).fetchall()
    att_row = conn.execute(
        "SELECT total_classes, attended_classes FROM attendance WHERE student_id = ?;",
        (sid,),
    ).fetchone()

    return {
        "id": row["id"],
        "student_id": sid,
        "name": row["name"],
        "department": row["department"],
        "class_year": row["class_year"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
        "subjects": [
            {
                "subject_name": s["subject_name"],
                "marks_obtained": float(s["marks_obtained"]),
                "total_marks": float(s["total_marks"]),
            }
            for s in subj_rows
        ],
        "total_classes": int(att_row["total_classes"]) if att_row else 0,
        "attended_classes": int(att_row["attended_classes"]) if att_row else 0,
    }


def get_all_students(db_path: str = DEFAULT_DB_PATH) -> List[Dict[str, Any]]:
    """Return all student records with marks and attendance, ordered by most recently updated."""
    init_db(db_path)
    conn = _get_connection(db_path)
    try:
        rows = conn.execute(
            "SELECT * FROM students ORDER BY updated_at DESC, id DESC;"
        ).fetchall()
        return [_hydrate_student(conn, r) for r in rows]
    finally:
        conn.close()


def get_student_by_id(
    student_id: str, db_path: str = DEFAULT_DB_PATH
) -> Optional[Dict[str, Any]]:
    """Return a single student record by student_id, or None if not found."""
    init_db(db_path)
    conn = _get_connection(db_path)
    try:
        row = conn.execute(
            "SELECT * FROM students WHERE LOWER(student_id) = LOWER(?);",
            (student_id.strip(),),
        ).fetchone()
        if row is None:
            return None
        return _hydrate_student(conn, row)
    finally:
        conn.close()


def search_students(query: str, db_path: str = DEFAULT_DB_PATH) -> List[Dict[str, Any]]:
    """Search students by student_id, name, department, or class_year."""
    init_db(db_path)
    q = f"%{query.strip()}%"
    if not query.strip():
        return get_all_students(db_path)
    conn = _get_connection(db_path)
    try:
        rows = conn.execute(
            """
            SELECT * FROM students
            WHERE student_id LIKE ?
               OR name LIKE ?
               OR department LIKE ?
               OR class_year LIKE ?
            ORDER BY updated_at DESC, id DESC;
            """,
            (q, q, q, q),
        ).fetchall()
        return [_hydrate_student(conn, r) for r in rows]
    finally:
        conn.close()


def update_student(
    original_student_id: str,
    new_student_id: str,
    name: str,
    department: str,
    class_year: str,
    subjects: List[Dict[str, Any]],
    total_classes: int,
    attended_classes: int,
    db_path: str = DEFAULT_DB_PATH,
) -> None:
    """Update an existing student's details, subject marks, and attendance."""
    init_db(db_path)
    orig_sid = original_student_id.strip()
    new_sid = new_student_id.strip()

    existing = get_student_by_id(orig_sid, db_path=db_path)
    if existing is None:
        raise ValueError(f"Student '{orig_sid}' not found.")

    if student_id_exists(new_sid, db_path=db_path, exclude_student_id=existing["student_id"]):
        raise ValueError(f"Student ID '{new_sid}' already exists. Student ID must be unique.")

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = _get_connection(db_path)
    try:
        with conn:
            conn.execute(
                """
                UPDATE students
                SET student_id = ?, name = ?, department = ?, class_year = ?, updated_at = ?
                WHERE student_id = ?;
                """,
                (
                    new_sid,
                    name.strip(),
                    department.strip(),
                    class_year.strip(),
                    now,
                    existing["student_id"],
                ),
            )
            conn.execute("DELETE FROM subject_marks WHERE student_id = ?;", (new_sid,))
            for subj in subjects:
                conn.execute(
                    """
                    INSERT INTO subject_marks (student_id, subject_name, marks_obtained, total_marks)
                    VALUES (?, ?, ?, ?);
                    """,
                    (
                        new_sid,
                        str(subj["subject_name"]).strip(),
                        float(subj["marks_obtained"]),
                        float(subj["total_marks"]),
                    ),
                )
            att_exists = conn.execute(
                "SELECT 1 FROM attendance WHERE student_id = ?;", (new_sid,)
            ).fetchone()
            if att_exists:
                conn.execute(
                    """
                    UPDATE attendance
                    SET total_classes = ?, attended_classes = ?
                    WHERE student_id = ?;
                    """,
                    (int(total_classes), int(attended_classes), new_sid),
                )
            else:
                conn.execute(
                    """
                    INSERT INTO attendance (student_id, total_classes, attended_classes)
                    VALUES (?, ?, ?);
                    """,
                    (new_sid, int(total_classes), int(attended_classes)),
                )
    except sqlite3.IntegrityError as exc:
        raise ValueError(f"Database integrity error: {exc}") from exc
    finally:
        conn.close()


def delete_student(student_id: str, db_path: str = DEFAULT_DB_PATH) -> bool:
    """Delete a student record and its cascading marks and attendance."""
    init_db(db_path)
    conn = _get_connection(db_path)
    try:
        with conn:
            cursor = conn.execute(
                "DELETE FROM students WHERE LOWER(student_id) = LOWER(?);",
                (student_id.strip(),),
            )
            return cursor.rowcount > 0
    finally:
        conn.close()


def get_student_count(db_path: str = DEFAULT_DB_PATH) -> int:
    """Return the total number of saved students."""
    init_db(db_path)
    conn = _get_connection(db_path)
    try:
        row = conn.execute("SELECT COUNT(*) AS cnt FROM students;").fetchone()
        return int(row["cnt"]) if row else 0
    finally:
        conn.close()
