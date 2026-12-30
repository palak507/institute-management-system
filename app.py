"""
Main Flask Application for Local Institute Management System
Runs 100% offline with SQLite3 database and local Bootstrap 5 UI.
"""

import os
import io
import datetime
import shutil
from functools import wraps
from flask import (
    Flask, render_template, request, redirect,
    url_for, session, flash, g, send_file, Response
)
from werkzeug.security import check_password_hash, generate_password_hash

import database
import db_ops
import utils

# Initialize Flask App
app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY") or os.urandom(24)
app.config["MAX_CONTENT_LENGTH"] = 32 * 1024 * 1024  # 32MB max file upload for backups

# Ensure database and tables exist at startup
database.init_db()


# ==========================================
# AUTHENTICATION & CONTEXT
# ==========================================

def login_required(f):
    """Decorator to enforce admin authentication on protected routes."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get("admin_logged_in"):
            flash("Please log in with administrator credentials to continue.", "warning")
            return redirect(url_for("login", next=request.url))
        return f(*args, **kwargs)
    return decorated_function


@app.before_request
def load_global_settings():
    """Load institute settings and make them globally accessible in templates via g.settings."""
    g.settings = db_ops.get_settings()
    g.today = datetime.date.today().isoformat()


@app.context_processor
def inject_template_globals():
    """Make common formatting helpers and globals available to all Jinja templates."""
    return {
        "format_currency": utils.format_currency,
        "number_to_words": utils.number_to_words_inr,
        "today": datetime.date.today().isoformat(),
        "now": datetime.datetime.now()
    }


# ==========================================
# AUTH ROUTES
# ==========================================

@app.route("/login", methods=["GET", "POST"])
def login():
    """Admin login with hashed password verification."""
    if session.get("admin_logged_in"):
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        admin = db_ops.get_admin_by_username(username)
        if admin and check_password_hash(admin["password_hash"], password):
            session.clear()
            session["admin_logged_in"] = True
            session["admin_id"] = admin["id"]
            session["admin_username"] = admin["username"]
            session["admin_name"] = admin["full_name"]
            flash(f"Welcome back, {admin['full_name']}!", "success")

            next_url = request.args.get("next")
            if next_url and not next_url.startswith("//"):
                return redirect(next_url)
            return redirect(url_for("dashboard"))
        else:
            flash("Invalid username or password. Please try again.", "danger")

    return render_template("login.html")


@app.route("/logout")
def logout():
    """Clear admin session and log out."""
    session.clear()
    flash("You have been safely logged out.", "info")
    return redirect(url_for("login"))


# ==========================================
# DASHBOARD
# ==========================================

@app.route("/")
@app.route("/dashboard")
@login_required
def dashboard():
    """Executive dashboard with metrics, graphs, recent payments, and defaulters."""
    metrics = db_ops.get_dashboard_metrics()
    return render_template("dashboard.html", metrics=metrics)


# ==========================================
# STUDENTS MANAGEMENT
# ==========================================

@app.route("/students")
@login_required
def students_list():
    """Student directory with multi-field search and filters."""
    query = request.args.get("q", "").strip()
    course_id = request.args.get("course_id")
    batch_id = request.args.get("batch_id")
    fee_status = request.args.get("fee_status")
    status_filter = request.args.get("status")

    students = db_ops.get_students(
        search_query=query,
        course_id=course_id,
        batch_id=batch_id,
        fee_status=fee_status,
        status_filter=status_filter
    )
    courses = db_ops.get_all_courses(active_only=False)
    batches = db_ops.get_all_batches(active_only=False)

    return render_template(
        "students/index.html",
        students=students,
        courses=courses,
        batches=batches
    )


@app.route("/students/add", methods=["GET", "POST"])
@login_required
def student_add():
    """New student admission form with auto roll number."""
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        roll_no = request.form.get("roll_no", "").strip()
        course_id = request.form.get("course_id")
        batch_id = request.form.get("batch_id")
        phone = request.form.get("phone", "").strip()
        guardian_name = request.form.get("guardian_name", "").strip()
        guardian_phone = request.form.get("guardian_phone", "").strip()
        admission_date = request.form.get("admission_date") or datetime.date.today().isoformat()
        email = request.form.get("email", "").strip()
        address = request.form.get("address", "").strip()
        discount = float(request.form.get("discount") or 0.0)
        total_fee = float(request.form.get("total_fee") or 0.0)
        status = request.form.get("status", "Active")
        notes = request.form.get("notes", "").strip()

        try:
            student_id = db_ops.add_student(
                name=name,
                roll_no=roll_no,
                course_id=course_id,
                batch_id=batch_id,
                phone=phone,
                guardian_name=guardian_name,
                admission_date=admission_date,
                guardian_phone=guardian_phone,
                email=email,
                address=address,
                discount=discount,
                total_fee=total_fee,
                status=status,
                notes=notes
            )
            flash(f"Student '{name}' admitted successfully with Roll No {roll_no}.", "success")
            # If user wants to immediately collect fee, redirect to fee_collect with student preselected
            return redirect(url_for("student_view", student_id=student_id))
        except Exception as e:
            flash(f"Error admitting student: {str(e)}", "danger")

    courses = db_ops.get_all_courses(active_only=True)
    batches = db_ops.get_all_batches(active_only=True)
    next_roll_no = db_ops.generate_next_roll_no()

    return render_template(
        "students/form.html",
        is_edit=False,
        courses=courses,
        batches=batches,
        next_roll_no=next_roll_no
    )


@app.route("/students/<int:student_id>/edit", methods=["GET", "POST"])
@login_required
def student_edit(student_id):
    """Edit student profile and academic details."""
    student = db_ops.get_student_by_id(student_id)
    if not student:
        flash("Student record not found.", "danger")
        return redirect(url_for("students_list"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        roll_no = request.form.get("roll_no", "").strip()
        course_id = request.form.get("course_id")
        batch_id = request.form.get("batch_id")
        phone = request.form.get("phone", "").strip()
        guardian_name = request.form.get("guardian_name", "").strip()
        guardian_phone = request.form.get("guardian_phone", "").strip()
        admission_date = request.form.get("admission_date")
        email = request.form.get("email", "").strip()
        address = request.form.get("address", "").strip()
        discount = float(request.form.get("discount") or 0.0)
        total_fee = float(request.form.get("total_fee") or 0.0)
        status = request.form.get("status", "Active")
        notes = request.form.get("notes", "").strip()

        try:
            db_ops.update_student(
                student_id=student_id,
                name=name,
                roll_no=roll_no,
                course_id=course_id,
                batch_id=batch_id,
                phone=phone,
                guardian_name=guardian_name,
                admission_date=admission_date,
                guardian_phone=guardian_phone,
                email=email,
                address=address,
                discount=discount,
                total_fee=total_fee,
                status=status,
                notes=notes
            )
            flash(f"Student '{name}' updated successfully.", "success")
            return redirect(url_for("student_view", student_id=student_id))
        except Exception as e:
            flash(f"Error updating student: {str(e)}", "danger")

    courses = db_ops.get_all_courses(active_only=False)
    batches = db_ops.get_all_batches(active_only=False)

    return render_template(
        "students/form.html",
        is_edit=True,
        student=student,
        courses=courses,
        batches=batches
    )


@app.route("/students/<int:student_id>/view")
@login_required
def student_view(student_id):
    """360-degree student view with full chronological payment ledger."""
    student = db_ops.get_student_by_id(student_id)
    if not student:
        flash("Student record not found.", "danger")
        return redirect(url_for("students_list"))

    ledger = db_ops.get_student_payments(student_id)
    return render_template("students/view.html", student=student, ledger=ledger)


@app.route("/students/<int:student_id>/delete", methods=["POST"])
@login_required
def student_delete(student_id):
    """Safely delete student if no payments exist."""
    success, message = db_ops.delete_student(student_id)
    if success:
        flash(message, "success")
    else:
        flash(message, "danger")
    return redirect(url_for("students_list"))


@app.route("/students/export/csv")
@login_required
def export_students_csv():
    """Export all students to CSV."""
    students = db_ops.get_students()
    headers = [
        "Roll No", "Name", "Course", "Batch", "Phone",
        "Guardian Name", "Guardian Phone", "Admission Date",
        "Total Fee (INR)", "Paid (INR)", "Pending Due (INR)", "Fee Status", "Status"
    ]
    rows = []
    for s in students:
        rows.append([
            s["roll_no"], s["name"], s["course_name"], s["batch_name"], s["phone"],
            s["guardian_name"], s["guardian_phone"] or "", s["admission_date"],
            s["total_fee"], s["total_paid"], s["pending_balance"],
            s["payment_status_text"], s["status"]
        ])
    csv_bytes = utils.export_to_csv(headers, rows, "students_list.csv")
    return Response(
        csv_bytes,
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=students_directory.csv"}
    )


# ==========================================
# COURSES & BATCHES MANAGEMENT
# ==========================================

@app.route("/courses")
@login_required
def courses_list():
    """List of all courses and batches with fees and student counts."""
    courses = db_ops.get_all_courses(active_only=False)
    batches = db_ops.get_all_batches(active_only=False)
    return render_template("courses/index.html", courses=courses, batches=batches)


@app.route("/courses/add", methods=["GET", "POST"])
@login_required
def course_add():
    """Add a new course."""
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        code = request.form.get("code", "").strip()
        duration = request.form.get("duration", "").strip()
        total_fee = request.form.get("total_fee", 0.0)
        description = request.form.get("description", "").strip()

        try:
            db_ops.add_course(name, code, duration, total_fee, description)
            flash(f"Course '{name}' created successfully.", "success")
            return redirect(url_for("courses_list"))
        except Exception as e:
            flash(f"Error adding course: {str(e)}", "danger")

    return render_template("courses/form.html", is_edit=False)


@app.route("/courses/<int:course_id>/edit", methods=["GET", "POST"])
@login_required
def course_edit(course_id):
    """Edit course details."""
    course = db_ops.get_course_by_id(course_id)
    if not course:
        flash("Course not found.", "danger")
        return redirect(url_for("courses_list"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        code = request.form.get("code", "").strip()
        duration = request.form.get("duration", "").strip()
        total_fee = request.form.get("total_fee", 0.0)
        description = request.form.get("description", "").strip()
        is_active = request.form.get("is_active", 1)

        try:
            db_ops.update_course(course_id, name, code, duration, total_fee, description, is_active)
            flash(f"Course '{name}' updated successfully.", "success")
            return redirect(url_for("courses_list"))
        except Exception as e:
            flash(f"Error updating course: {str(e)}", "danger")

    return render_template("courses/form.html", is_edit=True, course=course)


@app.route("/courses/<int:course_id>/delete", methods=["POST"])
@login_required
def course_delete(course_id):
    """Delete a course if no batches or students are linked."""
    success, message = db_ops.delete_course(course_id)
    if success:
        flash(message, "success")
    else:
        flash(message, "danger")
    return redirect(url_for("courses_list"))


@app.route("/batches/add", methods=["GET", "POST"])
@login_required
def batch_add():
    """Add a new batch under a course."""
    if request.method == "POST":
        course_id = request.form.get("course_id")
        name = request.form.get("name", "").strip()
        timing = request.form.get("timing", "").strip()
        start_date = request.form.get("start_date")
        fee_override = request.form.get("fee_override")

        try:
            db_ops.add_batch(course_id, name, start_date, timing, fee_override)
            flash(f"Batch '{name}' added successfully.", "success")
            return redirect(url_for("courses_list"))
        except Exception as e:
            flash(f"Error adding batch: {str(e)}", "danger")

    courses = db_ops.get_all_courses(active_only=True)
    return render_template("courses/batch_form.html", is_edit=False, courses=courses)


@app.route("/batches/<int:batch_id>/edit", methods=["GET", "POST"])
@login_required
def batch_edit(batch_id):
    """Edit batch details."""
    batch = db_ops.get_batch_by_id(batch_id)
    if not batch:
        flash("Batch not found.", "danger")
        return redirect(url_for("courses_list"))

    if request.method == "POST":
        course_id = request.form.get("course_id")
        name = request.form.get("name", "").strip()
        timing = request.form.get("timing", "").strip()
        start_date = request.form.get("start_date")
        fee_override = request.form.get("fee_override")
        is_active = request.form.get("is_active", 1)

        try:
            db_ops.update_batch(batch_id, course_id, name, start_date, timing, fee_override, is_active)
            flash(f"Batch '{name}' updated successfully.", "success")
            return redirect(url_for("courses_list"))
        except Exception as e:
            flash(f"Error updating batch: {str(e)}", "danger")

    courses = db_ops.get_all_courses(active_only=False)
    return render_template("courses/batch_form.html", is_edit=True, batch=batch, courses=courses)


@app.route("/batches/<int:batch_id>/delete", methods=["POST"])
@login_required
def batch_delete(batch_id):
    """Delete a batch if no students belong to it."""
    success, message = db_ops.delete_batch(batch_id)
    if success:
        flash(message, "success")
    else:
        flash(message, "danger")
    return redirect(url_for("courses_list"))


# ==========================================
# FEE COLLECTION & RECEIPTS
# ==========================================

@app.route("/fees/collect", methods=["GET", "POST"])
@login_required
def fee_collect():
    """Fee collection counter: records payment and redirects to printable receipt."""
    if request.method == "POST":
        student_id = request.form.get("student_id")
        amount = request.form.get("amount")
        payment_date = request.form.get("payment_date") or datetime.date.today().isoformat()
        payment_mode = request.form.get("payment_mode", "Cash")
        transaction_ref = request.form.get("transaction_ref", "").strip()
        remarks = request.form.get("remarks", "").strip()

        try:
            amount = float(amount)
            if amount <= 0:
                raise ValueError("Payment amount must be greater than zero.")

            payment_id, receipt_no = db_ops.record_payment(
                student_id=student_id,
                amount=amount,
                payment_date=payment_date,
                payment_mode=payment_mode,
                transaction_ref=transaction_ref,
                remarks=remarks,
                created_by=session.get("admin_name", "Admin")
            )
            flash(f"Payment of {g.settings['currency_symbol']} {amount:,.2f} recorded! Receipt {receipt_no} generated.", "success")
            return redirect(url_for("fee_receipt", payment_id=payment_id))
        except Exception as e:
            flash(f"Error recording fee payment: {str(e)}", "danger")

    students = db_ops.get_students(status_filter="Active")
    preselected_student_id = request.args.get("student_id", type=int)

    return render_template(
        "fees/collect.html",
        students=students,
        preselected_student_id=preselected_student_id
    )


@app.route("/fees/receipt/<int:payment_id>")
@login_required
def fee_receipt(payment_id):
    """
    Printable Fee Receipt:
    - Auto-numbered
    - A4 / Half-page switchable layout
    - Institute logo and name
    - Student details & Fee ledger
    - Amount in words
    - Print button with print-friendly CSS
    """
    payment = db_ops.get_payment_by_id(payment_id)
    if not payment:
        flash("Payment receipt not found.", "danger")
        return redirect(url_for("fee_history"))

    amount_in_words = utils.number_to_words_inr(payment["amount"])

    return render_template(
        "fees/receipt.html",
        payment=payment,
        amount_in_words=amount_in_words
    )


@app.route("/fees/history")
@login_required
def fee_history():
    """All fee payment transactions log with search, filters, and totals."""
    q = request.args.get("q", "").strip()
    from_date = request.args.get("from_date", "").strip()
    to_date = request.args.get("to_date", "").strip()
    mode = request.args.get("mode", "").strip()

    # Query payments with student info
    conn = database.get_db()
    query = """
        SELECT p.*, s.name as student_name, s.roll_no, c.name as course_name, b.name as batch_name
        FROM payments p
        JOIN students s ON p.student_id = s.id
        JOIN courses c ON s.course_id = c.id
        JOIN batches b ON s.batch_id = b.id
        WHERE 1=1
    """
    params = []

    if q:
        query += " AND (s.name LIKE ? OR s.roll_no LIKE ? OR p.receipt_no LIKE ? OR p.transaction_ref LIKE ?)"
        term = f"%{q}%"
        params.extend([term, term, term, term])

    if from_date:
        query += " AND p.payment_date >= ?"
        params.append(from_date)

    if to_date:
        query += " AND p.payment_date <= ?"
        params.append(to_date)

    if mode:
        query += " AND p.payment_mode = ?"
        params.append(mode)

    query += " ORDER BY p.id DESC"
    rows = conn.execute(query, params).fetchall()
    conn.close()

    payments = [dict(r) for r in rows]
    total_collected = sum(p["amount"] for p in payments)

    return render_template(
        "fees/history.html",
        payments=payments,
        total_collected=total_collected
    )


@app.route("/fees/payment/<int:payment_id>/delete", methods=["POST"])
@login_required
def payment_delete(payment_id):
    """Delete / void payment transaction."""
    success, message = db_ops.delete_payment(payment_id)
    if success:
        flash(message, "success")
    else:
        flash(message, "danger")
    return redirect(url_for("fee_history"))


# ==========================================
# REPORTS & EXPORTS
# ==========================================

@app.route("/reports/daily")
@login_required
def report_daily():
    """Daily / Date-range fee collection report with presets for Today, This Month, and Custom."""
    preset = request.args.get("preset")
    today = datetime.date.today().isoformat()
    month_start = datetime.date.today().replace(day=1).isoformat()

    if preset == "month":
        from_date = month_start
        to_date = today
    elif preset == "today":
        from_date = today
        to_date = today
    elif preset == "all":
        from_date = "2000-01-01"
        to_date = today
    else:
        from_date = request.args.get("from_date")
        to_date = request.args.get("to_date")

    mode = request.args.get("mode")
    report = db_ops.get_daily_collection_report(from_date, to_date, mode)
    return render_template("reports/daily.html", report=report, today=today, month_start=month_start, preset=preset)


@app.route("/reports/daily/export/csv")
@login_required
def export_daily_collection_csv():
    """Export daily collection report to CSV."""
    from_date = request.args.get("from_date")
    to_date = request.args.get("to_date")
    mode = request.args.get("mode")
    report = db_ops.get_daily_collection_report(from_date, to_date, mode)

    headers = ["Date", "Receipt No", "Roll No", "Student Name", "Phone", "Course", "Batch", "Mode", "Reference", "Remarks", "Amount (INR)"]
    rows = []
    for p in report["payments"]:
        rows.append([
            p["payment_date"], p["receipt_no"], p["roll_no"], p["student_name"],
            p["student_phone"], p["course_name"], p["batch_name"],
            p["payment_mode"], p["transaction_ref"] or "", p["remarks"] or "", p["amount"]
        ])
    csv_bytes = utils.export_to_csv(headers, rows, "collection_report.csv")
    return Response(
        csv_bytes,
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename=collections_{report['from_date']}_to_{report['to_date']}.csv"}
    )


@app.route("/reports/daily/export/excel")
@login_required
def export_daily_collection_excel():
    """Export daily collection report to Excel (.xlsx)."""
    from_date = request.args.get("from_date")
    to_date = request.args.get("to_date")
    mode = request.args.get("mode")
    report = db_ops.get_daily_collection_report(from_date, to_date, mode)

    headers = ["Date", "Receipt No", "Roll No", "Student Name", "Phone", "Course", "Batch", "Mode", "Reference", "Remarks", "Amount (INR)"]
    rows = []
    for p in report["payments"]:
        rows.append([
            p["payment_date"], p["receipt_no"], p["roll_no"], p["student_name"],
            p["student_phone"], p["course_name"], p["batch_name"],
            p["payment_mode"], p["transaction_ref"] or "", p["remarks"] or "", p["amount"]
        ])

    summary_rows = [
        ["", "", "", "", "", "", "", "", "", "TOTAL COLLECTED:", report["total_amount"]]
    ]
    title = f"Fee Collection Report ({report['from_date']} to {report['to_date']})"
    excel_bytes = utils.export_to_excel(title, headers, rows, "collections.xlsx", summary_rows)

    return Response(
        excel_bytes,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename=collections_{report['from_date']}_to_{report['to_date']}.xlsx"}
    )


@app.route("/reports/defaulters")
@login_required
def report_defaulters():
    """Fee defaulters list (students with pending balance)."""
    course_id = request.args.get("course_id")
    batch_id = request.args.get("batch_id")
    min_balance = request.args.get("min_balance", 1.0)

    report = db_ops.get_defaulters_report(course_id, batch_id, min_balance)
    courses = db_ops.get_all_courses()
    return render_template("reports/defaulters.html", report=report, courses=courses)


@app.route("/reports/defaulters/export/csv")
@login_required
def export_defaulters_csv():
    """Export defaulters list to CSV."""
    course_id = request.args.get("course_id")
    min_balance = request.args.get("min_balance", 1.0)
    report = db_ops.get_defaulters_report(course_id, None, min_balance)

    headers = ["Roll No", "Student Name", "Phone", "Guardian", "Guardian Phone", "Admission Date", "Course", "Batch", "Agreed Total Fee", "Total Paid", "Pending Balance Due", "Last Payment Date"]
    rows = []
    for d in report["defaulters"]:
        rows.append([
            d["roll_no"], d["student_name"], d["phone"], d["guardian_name"],
            d["guardian_phone"] or "", d["admission_date"], d["course_name"],
            d["batch_name"], d["total_fee"], d["total_paid"], d["pending_balance"],
            d["last_payment_date"] or "None"
        ])
    csv_bytes = utils.export_to_csv(headers, rows, "defaulters_list.csv")
    return Response(
        csv_bytes,
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=fee_defaulters_list.csv"}
    )


@app.route("/reports/defaulters/export/excel")
@login_required
def export_defaulters_excel():
    """Export defaulters list to Excel (.xlsx)."""
    course_id = request.args.get("course_id")
    min_balance = request.args.get("min_balance", 1.0)
    report = db_ops.get_defaulters_report(course_id, None, min_balance)

    headers = ["Roll No", "Student Name", "Phone", "Guardian", "Guardian Phone", "Admission Date", "Course", "Batch", "Agreed Total Fee", "Total Paid", "Pending Balance Due", "Last Payment Date"]
    rows = []
    for d in report["defaulters"]:
        rows.append([
            d["roll_no"], d["student_name"], d["phone"], d["guardian_name"],
            d["guardian_phone"] or "", d["admission_date"], d["course_name"],
            d["batch_name"], d["total_fee"], d["total_paid"], d["pending_balance"],
            d["last_payment_date"] or "None"
        ])

    summary_rows = [
        ["", "", "", "", "", "", "", "TOTAL PENDING DUE:", "", "", report["total_pending"], ""]
    ]
    title = "Fee Defaulters & Pending Dues Report"
    excel_bytes = utils.export_to_excel(title, headers, rows, "defaulters.xlsx", summary_rows)

    return Response(
        excel_bytes,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=fee_defaulters_list.xlsx"}
    )


@app.route("/reports/ledger")
@login_required
def report_ledger():
    """Student-wise financial statement and running balance ledger."""
    student_id = request.args.get("student_id", type=int)
    all_students = db_ops.get_students()
    selected_student = None
    ledger = []

    if student_id:
        selected_student = db_ops.get_student_by_id(student_id)
        if selected_student:
            ledger = db_ops.get_student_payments(student_id)

    return render_template(
        "reports/ledger.html",
        all_students=all_students,
        selected_student=selected_student,
        ledger=ledger
    )


@app.route("/reports/ledger/<int:student_id>/export/csv")
@login_required
def export_student_ledger_csv(student_id):
    """Export individual student ledger to CSV."""
    student = db_ops.get_student_by_id(student_id)
    if not student:
        flash("Student not found.", "danger")
        return redirect(url_for("report_ledger"))

    ledger = db_ops.get_student_payments(student_id)
    headers = ["Date", "Receipt No", "Mode", "Reference", "Remarks", "Amount Paid (INR)", "Cumulative Paid", "Balance Remaining"]
    rows = []
    for item in ledger:
        rows.append([
            item["payment_date"], item["receipt_no"], item["payment_mode"],
            item["transaction_ref"] or "", item["remarks"] or "",
            item["amount"], item["running_paid"], item["running_balance"]
        ])
    csv_bytes = utils.export_to_csv(headers, rows, f"ledger_{student['roll_no']}.csv")
    return Response(
        csv_bytes,
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename=ledger_{student['roll_no']}_{student['name'].replace(' ', '_')}.csv"}
    )


@app.route("/reports/ledger/<int:student_id>/export/excel")
@login_required
def export_student_ledger_excel(student_id):
    """Export individual student ledger to Excel (.xlsx)."""
    student = db_ops.get_student_by_id(student_id)
    if not student:
        flash("Student not found.", "danger")
        return redirect(url_for("report_ledger"))

    ledger = db_ops.get_student_payments(student_id)
    headers = ["Date", "Receipt No", "Mode", "Reference", "Remarks", "Amount Paid (INR)", "Cumulative Paid", "Balance Remaining"]
    rows = []
    for item in ledger:
        rows.append([
            item["payment_date"], item["receipt_no"], item["payment_mode"],
            item["transaction_ref"] or "", item["remarks"] or "",
            item["amount"], item["running_paid"], item["running_balance"]
        ])

    summary_rows = [
        ["", "", "", "", "TOTAL REALIZED:", student["total_paid"], "", student["pending_balance"]]
    ]
    title = f"Fee Ledger: {student['name']} ({student['roll_no']})"
    excel_bytes = utils.export_to_excel(title, headers, rows, "ledger.xlsx", summary_rows)

    return Response(
        excel_bytes,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename=ledger_{student['roll_no']}_{student['name'].replace(' ', '_')}.xlsx"}
    )


# ==========================================
# DATABASE BACKUP & RESTORE
# ==========================================

@app.route("/backup")
@login_required
def backup_page():
    """Backup management page: view archive, create snapshot, or restore."""
    os.makedirs(database.BACKUP_DIR, exist_ok=True)
    backups = []

    for fname in sorted(os.listdir(database.BACKUP_DIR), reverse=True):
        if fname.endswith(".db") or fname.endswith(".sqlite3"):
            fpath = os.path.join(database.BACKUP_DIR, fname)
            size_kb = os.path.getsize(fpath) / 1024
            size_str = f"{size_kb:.1f} KB" if size_kb < 1024 else f"{size_kb/1024:.2f} MB"
            mtime = datetime.datetime.fromtimestamp(os.path.getmtime(fpath)).strftime("%d-%b-%Y %I:%M %p")
            backups.append({
                "filename": fname,
                "size_str": size_str,
                "created_time": mtime
            })

    current_db_size = "0 KB"
    if os.path.exists(database.DB_PATH):
        c_size_kb = os.path.getsize(database.DB_PATH) / 1024
        current_db_size = f"{c_size_kb:.1f} KB" if c_size_kb < 1024 else f"{c_size_kb/1024:.2f} MB"

    return render_template("backup/index.html", backups=backups, current_db_size=current_db_size)


@app.route("/backup/download")
@login_required
def backup_download():
    """One-click instant database backup download."""
    try:
        backup_file_path, backup_filename = database.backup_database()
        return send_file(
            backup_file_path,
            as_attachment=True,
            download_name=backup_filename,
            mimetype="application/x-sqlite3"
        )
    except Exception as e:
        flash(f"Error creating database backup: {str(e)}", "danger")
        return redirect(url_for("backup_page"))


@app.route("/backup/download/<filename>")
@login_required
def backup_download_file(filename):
    """Download a specific archived backup file."""
    safe_filename = os.path.basename(filename)
    fpath = os.path.join(database.BACKUP_DIR, safe_filename)
    if os.path.exists(fpath):
        return send_file(
            fpath,
            as_attachment=True,
            download_name=safe_filename,
            mimetype="application/x-sqlite3"
        )
    flash("Backup file not found.", "danger")
    return redirect(url_for("backup_page"))


@app.route("/backup/restore", methods=["POST"])
@login_required
def backup_restore():
    """Restore database from an uploaded backup file."""
    if "backup_file" not in request.files:
        flash("No file was uploaded.", "danger")
        return redirect(url_for("backup_page"))

    file = request.files["backup_file"]
    if file.filename == "":
        flash("No backup file selected.", "danger")
        return redirect(url_for("backup_page"))

    if not (file.filename.endswith(".db") or file.filename.endswith(".sqlite3")):
        flash("Invalid file type. Only .db or .sqlite3 files are allowed.", "danger")
        return redirect(url_for("backup_page"))

    try:
        # First create an emergency snapshot of current database
        database.backup_database()

        # Temporarily save uploaded file
        temp_restore_path = os.path.join(database.BACKUP_DIR, "temp_restore.db")
        file.save(temp_restore_path)

        # Verify uploaded file is a valid SQLite DB
        import sqlite3
        test_conn = sqlite3.connect(temp_restore_path)
        test_cursor = test_conn.cursor()
        test_cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = [t[0] for t in test_cursor.fetchall()]
        test_conn.close()

        if "students" not in tables or "payments" not in tables:
            os.remove(temp_restore_path)
            flash("Uploaded file is not a valid Institute Management database snapshot.", "danger")
            return redirect(url_for("backup_page"))

        # Safely overwrite existing DB
        shutil.copy2(temp_restore_path, database.DB_PATH)
        os.remove(temp_restore_path)

        flash("Database restored successfully! All records have been updated.", "success")
        return redirect(url_for("dashboard"))
    except Exception as e:
        flash(f"Error restoring database: {str(e)}", "danger")
        return redirect(url_for("backup_page"))


# ==========================================
# SETTINGS & ADMIN PROFILE
# ==========================================

@app.route("/settings")
@login_required
def settings_page():
    """Institute settings and admin profile page."""
    return render_template("settings/index.html")


@app.route("/settings/save", methods=["POST"])
@login_required
def settings_save():
    """Update institute branding, receipt details, and terms."""
    institute_name = request.form.get("institute_name", "").strip()
    tagline = request.form.get("tagline", "").strip()
    address = request.form.get("address", "").strip()
    phone = request.form.get("phone", "").strip()
    email = request.form.get("email", "").strip()
    receipt_prefix = request.form.get("receipt_prefix", "REC").strip().upper()
    currency_symbol = request.form.get("currency_symbol", "₹").strip()
    terms_conditions = request.form.get("terms_conditions", "").strip()

    try:
        db_ops.update_settings(
            institute_name=institute_name,
            tagline=tagline,
            address=address,
            phone=phone,
            email=email,
            receipt_prefix=receipt_prefix,
            currency_symbol=currency_symbol,
            terms_conditions=terms_conditions
        )
        flash("Institute profile and receipt configurations saved successfully.", "success")
    except Exception as e:
        flash(f"Error saving settings: {str(e)}", "danger")

    return redirect(url_for("settings_page"))


@app.route("/settings/password", methods=["POST"])
@login_required
def settings_password():
    """Update admin password."""
    current_password = request.form.get("current_password", "")
    new_password = request.form.get("new_password", "")
    confirm_password = request.form.get("confirm_password", "")

    if new_password != confirm_password:
        flash("New passwords do not match. Please re-enter.", "danger")
        return redirect(url_for("settings_page"))

    if len(new_password) < 6:
        flash("New password must be at least 6 characters long.", "danger")
        return redirect(url_for("settings_page"))

    admin = db_ops.get_admin_by_username(session["admin_username"])
    if not admin or not check_password_hash(admin["password_hash"], current_password):
        flash("Current password is incorrect.", "danger")
        return redirect(url_for("settings_page"))

    new_hash = generate_password_hash(new_password)
    db_ops.update_admin_password(admin["id"], new_hash)
    flash("Password updated successfully. Use your new password on your next login.", "success")
    return redirect(url_for("settings_page"))


# ==========================================
# APPLICATION ENTRY POINT
# ==========================================

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print(f"\n============================================================")
    print(f"  Apex Institute Management System (Local & Offline Ready)")
    print(f"  Access locally at: http://127.0.0.1:{port}")
    print(f"  Default Admin: admin  |  Password: admin123")
    print(f"============================================================\n")
    app.run(host="127.0.0.1", port=port, debug=True)
