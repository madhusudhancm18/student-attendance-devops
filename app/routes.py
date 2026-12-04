import csv
import io
import sqlite3
from datetime import date
from functools import wraps
from flask import (
    Blueprint,
    Response,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from app.models import (
    get_all_students_with_stats,
    get_attendance_by_date,
    get_attendance_history,
    get_db_connection,
)

main_bp = Blueprint("main", __name__)

TEACHER_USERNAME = "teacher"
TEACHER_PASSWORD = "password123"


def login_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if "teacher" not in session:
            return redirect(url_for("main.login"))
        return view(*args, **kwargs)
    return wrapped_view


@main_bp.route("/health")
def health():
    return {"status": "healthy"}, 200


@main_bp.route("/", methods=["GET", "POST"])
@main_bp.route("/login", methods=["GET", "POST"])
def login():
    if "teacher" in session:
        return redirect(url_for("main.dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()

        if username == TEACHER_USERNAME and password == TEACHER_PASSWORD:
            session["teacher"] = username
            flash("Welcome back! Logged in successfully.", "success")
            return redirect(url_for("main.dashboard"))
        flash("Invalid username or password.", "danger")

    return render_template("login.html")


@main_bp.route("/logout")
def logout():
    session.clear()
    flash("Logged out successfully.", "info")
    return redirect(url_for("main.login"))


@main_bp.route("/dashboard")
@login_required
def dashboard():
    db_path = current_app.config.get("DATABASE_PATH")
    students = get_all_students_with_stats(db_path)
    today_str = date.today().isoformat()
    today_records = get_attendance_by_date(today_str, db_path)

    total_students = len(students)
    present_today = sum(1 for r in today_records if r["status"] == "Present")
    absent_today = sum(1 for r in today_records if r["status"] == "Absent")
    low_attendance = [s for s in students if s["total_classes"] > 0 and s["percentage"] < 75.0]

    return render_template(
        "dashboard.html",
        students=students,
        total_students=total_students,
        present_today=present_today,
        absent_today=absent_today,
        low_attendance_count=len(low_attendance),
        today=today_str,
    )


@main_bp.route("/students", methods=["GET", "POST"])
@login_required
def students():
    db_path = current_app.config.get("DATABASE_PATH")
    if request.method == "POST":
        roll_no = request.form.get("roll_no", "").strip().upper()
        name = request.form.get("name", "").strip()
        department = request.form.get("department", "").strip()
        semester = request.form.get("semester", "").strip()

        if not (roll_no and name and department and semester):
            flash("All student fields are required.", "danger")
        else:
            conn = get_db_connection(db_path)
            try:
                with conn:
                    conn.execute(
                        "INSERT INTO students (roll_no, name, department, semester) VALUES (?, ?, ?, ?)",
                        (roll_no, name, department, semester),
                    )
                flash(f"Student {name} ({roll_no}) added.", "success")
            except sqlite3.IntegrityError:
                flash(f"Roll Number {roll_no} already exists.", "danger")
            finally:
                conn.close()
        return redirect(url_for("main.students"))

    student_list = get_all_students_with_stats(db_path)
    return render_template("students.html", students=student_list)


@main_bp.route("/students/edit/<int:student_id>", methods=["POST"])
@login_required
def edit_student(student_id):
    db_path = current_app.config.get("DATABASE_PATH")
    roll_no = request.form.get("roll_no", "").strip().upper()
    name = request.form.get("name", "").strip()
    department = request.form.get("department", "").strip()
    semester = request.form.get("semester", "").strip()

    conn = get_db_connection(db_path)
    try:
        with conn:
            conn.execute(
                """
                UPDATE students
                SET roll_no = ?, name = ?, department = ?, semester = ?
                WHERE id = ?
                """,
                (roll_no, name, department, semester, student_id),
            )
        flash("Student details updated.", "success")
    except sqlite3.IntegrityError:
        flash("Duplicate Roll Number cannot be saved.", "danger")
    finally:
        conn.close()

    return redirect(url_for("main.students"))


@main_bp.route("/students/delete/<int:student_id>", methods=["POST"])
@login_required
def delete_student(student_id):
    db_path = current_app.config.get("DATABASE_PATH")
    conn = get_db_connection(db_path)
    with conn:
        conn.execute("DELETE FROM students WHERE id = ?", (student_id,))
    conn.close()
    flash("Student deleted.", "info")
    return redirect(url_for("main.students"))


@main_bp.route("/attendance", methods=["GET", "POST"])
@login_required
def mark_attendance():
    db_path = current_app.config.get("DATABASE_PATH")
    selected_date = request.values.get("date") or date.today().isoformat()

    if request.method == "POST":
        student_list = get_all_students_with_stats(db_path)
        conn = get_db_connection(db_path)
        with conn:
            for student in student_list:
                status = request.form.get(f"status_{student['id']}")
                if status in ("Present", "Absent"):
                    conn.execute(
                        """
                        INSERT INTO attendance (student_id, attendance_date, status)
                        VALUES (?, ?, ?)
                        ON CONFLICT(student_id, attendance_date)
                        DO UPDATE SET status = excluded.status
                        """,
                        (student["id"], selected_date, status),
                    )
        conn.close()
        flash(f"Attendance saved for {selected_date}.", "success")
        return redirect(url_for("main.mark_attendance", date=selected_date))

    records = get_attendance_by_date(selected_date, db_path)
    return render_template("attendance.html", records=records, selected_date=selected_date)


@main_bp.route("/reports")
@login_required
def reports():
    db_path = current_app.config.get("DATABASE_PATH")
    students_stats = get_all_students_with_stats(db_path)
    history = get_attendance_history(db_path)
    return render_template("reports.html", students=students_stats, history=history)


@main_bp.route("/reports/export")
@login_required
def export_csv():
    db_path = current_app.config.get("DATABASE_PATH")
    students_stats = get_all_students_with_stats(db_path)

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Roll No", "Name", "Department", "Semester", "Present", "Total Classes", "Attendance %"])
    for s in students_stats:
        writer.writerow([
            s["roll_no"],
            s["name"],
            s["department"],
            s["semester"],
            s["present_classes"],
            s["total_classes"],
            f"{s['percentage']}%",
        ])

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=attendance_report.csv"},
    )
