import os
import sqlite3
from datetime import date

DEFAULT_DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "attendance.db")


def get_db_connection(db_path=None):
    target_path = db_path or os.environ.get("DATABASE_PATH", DEFAULT_DB_PATH)
    os.makedirs(os.path.dirname(target_path), exist_ok=True)
    conn = sqlite3.connect(target_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(db_path=None):
    conn = get_db_connection(db_path)
    with conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                roll_no TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                department TEXT NOT NULL,
                semester TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS attendance (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL,
                attendance_date TEXT NOT NULL,
                status TEXT NOT NULL CHECK(status IN ('Present', 'Absent')),
                UNIQUE(student_id, attendance_date),
                FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE
            )
        """)
    conn.close()


def get_all_students_with_stats(db_path=None):
    conn = get_db_connection(db_path)
    query = """
        SELECT
            s.id,
            s.roll_no,
            s.name,
            s.department,
            s.semester,
            COUNT(a.id) AS total_classes,
            SUM(CASE WHEN a.status = 'Present' THEN 1 ELSE 0 END) AS present_classes
        FROM students s
        LEFT JOIN attendance a ON s.id = a.student_id
        GROUP BY s.id
        ORDER BY s.roll_no ASC
    """
    rows = conn.execute(query).fetchall()
    conn.close()

    students = []
    for row in rows:
        total = row["total_classes"] or 0
        present = row["present_classes"] or 0
        percentage = round((present / total) * 100, 1) if total > 0 else 0.0
        students.append({
            "id": row["id"],
            "roll_no": row["roll_no"],
            "name": row["name"],
            "department": row["department"],
            "semester": row["semester"],
            "total_classes": total,
            "present_classes": present,
            "percentage": percentage,
        })
    return students


def get_attendance_by_date(selected_date=None, db_path=None):
    target_date = selected_date or date.today().isoformat()
    conn = get_db_connection(db_path)
    query = """
        SELECT
            s.id,
            s.roll_no,
            s.name,
            s.department,
            COALESCE(a.status, 'Not Marked') AS status
        FROM students s
        LEFT JOIN attendance a
            ON s.id = a.student_id AND a.attendance_date = ?
        ORDER BY s.roll_no ASC
    """
    rows = conn.execute(query, (target_date,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_attendance_history(db_path=None):
    conn = get_db_connection(db_path)
    query = """
        SELECT
            a.attendance_date,
            COUNT(a.id) AS total_marked,
            SUM(CASE WHEN a.status = 'Present' THEN 1 ELSE 0 END) AS present_count,
            SUM(CASE WHEN a.status = 'Absent' THEN 1 ELSE 0 END) AS absent_count
        FROM attendance a
        GROUP BY a.attendance_date
        ORDER BY a.attendance_date DESC
    """
    rows = conn.execute(query).fetchall()
    conn.close()
    return [dict(r) for r in rows]
