"""
Database operations and query layer for Institute Management System.
Provides clean functions for CRUD operations on students, courses, batches,
fee payments, receipts, reports, and settings.
"""

import datetime
from database import get_db
from utils import generate_receipt_no


# ==========================================
# SETTINGS & ADMIN
# ==========================================

def get_settings():
    """Retrieve institute settings."""
    conn = get_db()
    row = conn.execute("SELECT * FROM settings WHERE id = 1").fetchone()
    conn.close()
    if row:
        return dict(row)
    return {
        "institute_name": "Apex Institute of Technology",
        "tagline": "Excellence in Education",
        "address": "City Center",
        "phone": "9876543210",
        "email": "info@institute.edu",
        "receipt_prefix": "REC",
        "currency_symbol": "₹",
        "terms_conditions": "Fees once paid are non-refundable."
    }


def update_settings(institute_name, tagline, address, phone, email, receipt_prefix, currency_symbol, terms_conditions):
    """Update institute settings."""
    conn = get_db()
    conn.execute("""
        UPDATE settings SET
            institute_name = ?, tagline = ?, address = ?, phone = ?,
            email = ?, receipt_prefix = ?, currency_symbol = ?,
            terms_conditions = ?, updated_at = CURRENT_TIMESTAMP
        WHERE id = 1
    """, (institute_name, tagline, address, phone, email, receipt_prefix, currency_symbol, terms_conditions))
    conn.commit()
    conn.close()


def get_admin_by_username(username):
    """Fetch admin by username."""
    conn = get_db()
    row = conn.execute("SELECT * FROM admins WHERE username = ?", (username,)).fetchone()
    conn.close()
    return dict(row) if row else None


def update_admin_password(admin_id, new_password_hash):
    """Update admin password hash."""
    conn = get_db()
    conn.execute("UPDATE admins SET password_hash = ? WHERE id = ?", (new_password_hash, admin_id))
    conn.commit()
    conn.close()


# ==========================================
# COURSES & BATCHES
# ==========================================

def get_all_courses(active_only=False):
    """List all courses with batch count and student count."""
    conn = get_db()
    query = """
        SELECT c.*,
            (SELECT COUNT(*) FROM batches b WHERE b.course_id = c.id) as batch_count,
            (SELECT COUNT(*) FROM students s WHERE s.course_id = c.id) as student_count
        FROM courses c
    """
    if active_only:
        query += " WHERE c.is_active = 1"
    query += " ORDER BY c.name ASC"
    rows = conn.execute(query).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_course_by_id(course_id):
    """Fetch single course by ID."""
    conn = get_db()
    row = conn.execute("SELECT * FROM courses WHERE id = ?", (course_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def add_course(name, code, duration, total_fee, description=""):
    """Insert a new course."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO courses (name, code, duration, total_fee, description, is_active)
        VALUES (?, ?, ?, ?, ?, 1)
    """, (name.strip(), code.strip().upper(), duration.strip(), float(total_fee), description.strip()))
    conn.commit()
    course_id = cursor.lastrowid
    conn.close()
    return course_id


def update_course(course_id, name, code, duration, total_fee, description="", is_active=1):
    """Update an existing course."""
    conn = get_db()
    conn.execute("""
        UPDATE courses SET
            name = ?, code = ?, duration = ?, total_fee = ?,
            description = ?, is_active = ?
        WHERE id = ?
    """, (name.strip(), code.strip().upper(), duration.strip(), float(total_fee), description.strip(), int(is_active), course_id))
    conn.commit()
    conn.close()


def delete_course(course_id):
    """Delete a course if no batches or students are linked to it."""
    conn = get_db()
    students_count = conn.execute("SELECT COUNT(*) FROM students WHERE course_id = ?", (course_id,)).fetchone()[0]
    if students_count > 0:
        conn.close()
        return False, f"Cannot delete: {students_count} student(s) enrolled in this course."
    
    batches_count = conn.execute("SELECT COUNT(*) FROM batches WHERE course_id = ?", (course_id,)).fetchone()[0]
    if batches_count > 0:
        conn.close()
        return False, f"Cannot delete: {batches_count} batch(es) exist for this course. Delete or reassign batches first."

    conn.execute("DELETE FROM courses WHERE id = ?", (course_id,))
    conn.commit()
    conn.close()
    return True, "Course deleted successfully."


def get_batches_by_course(course_id, active_only=False):
    """List batches for a specific course."""
    conn = get_db()
    query = """
        SELECT b.*,
            (SELECT COUNT(*) FROM students s WHERE s.batch_id = b.id) as student_count
        FROM batches b
        WHERE b.course_id = ?
    """
    if active_only:
        query += " AND b.is_active = 1"
    query += " ORDER BY b.name ASC"
    rows = conn.execute(query, (course_id,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_all_batches(active_only=False):
    """List all batches with course details."""
    conn = get_db()
    query = """
        SELECT b.*, c.name as course_name, c.code as course_code, c.total_fee as course_fee,
            (SELECT COUNT(*) FROM students s WHERE s.batch_id = b.id) as student_count
        FROM batches b
        JOIN courses c ON b.course_id = c.id
    """
    if active_only:
        query += " WHERE b.is_active = 1"
    query += " ORDER BY c.name ASC, b.name ASC"
    rows = conn.execute(query).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_batch_by_id(batch_id):
    """Fetch single batch by ID."""
    conn = get_db()
    row = conn.execute("""
        SELECT b.*, c.name as course_name, c.code as course_code, c.total_fee as course_fee
        FROM batches b
        JOIN courses c ON b.course_id = c.id
        WHERE b.id = ?
    """, (batch_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def add_batch(course_id, name, start_date=None, timing=None, fee_override=None):
    """Insert a new batch."""
    conn = get_db()
    cursor = conn.cursor()
    fee = float(fee_override) if fee_override not in (None, "") else None
    cursor.execute("""
        INSERT INTO batches (course_id, name, start_date, timing, fee_override, is_active)
        VALUES (?, ?, ?, ?, ?, 1)
    """, (course_id, name.strip(), start_date, timing, fee))
    conn.commit()
    batch_id = cursor.lastrowid
    conn.close()
    return batch_id


def update_batch(batch_id, course_id, name, start_date=None, timing=None, fee_override=None, is_active=1):
    """Update a batch."""
    conn = get_db()
    fee = float(fee_override) if fee_override not in (None, "") else None
    conn.execute("""
        UPDATE batches SET
            course_id = ?, name = ?, start_date = ?, timing = ?,
            fee_override = ?, is_active = ?
        WHERE id = ?
    """, (course_id, name.strip(), start_date, timing, fee, int(is_active), batch_id))
    conn.commit()
    conn.close()


def delete_batch(batch_id):
    """Delete a batch if no students belong to it."""
    conn = get_db()
    students_count = conn.execute("SELECT COUNT(*) FROM students WHERE batch_id = ?", (batch_id,)).fetchone()[0]
    if students_count > 0:
        conn.close()
        return False, f"Cannot delete: {students_count} student(s) are assigned to this batch."

    conn.execute("DELETE FROM batches WHERE id = ?", (batch_id,))
    conn.commit()
    conn.close()
    return True, "Batch deleted successfully."


# ==========================================
# STUDENTS MANAGEMENT
# ==========================================

def generate_next_roll_no():
    """Generates next roll number like STU-2026-0001."""
    year = datetime.datetime.now().year
    prefix = f"STU-{year}-"
    conn = get_db()
    cursor = conn.cursor()
    # Find max existing sequence for current year
    cursor.execute("""
        SELECT roll_no FROM students
        WHERE roll_no LIKE ?
        ORDER BY id DESC LIMIT 1
    """, (f"{prefix}%",))
    row = cursor.fetchone()
    conn.close()

    if row and row['roll_no']:
        last_roll = row['roll_no']
        try:
            last_seq = int(last_roll.split("-")[-1])
            next_seq = last_seq + 1
        except (ValueError, IndexError):
            next_seq = 1
    else:
        next_seq = 1

    return f"{prefix}{next_seq:04d}"


def get_students(search_query=None, course_id=None, batch_id=None, fee_status=None, status_filter=None):
    """
    Search and filter students with fee calculations:
    total_fee, total_paid, pending_balance, payment_status
    """
    conn = get_db()
    query = """
        SELECT 
            s.*,
            c.name as course_name,
            c.code as course_code,
            b.name as batch_name,
            COALESCE(p.total_paid, 0) as total_paid,
            (s.total_fee - COALESCE(p.total_paid, 0)) as pending_balance,
            COALESCE(p.payment_count, 0) as payment_count,
            p.last_payment_date
        FROM students s
        JOIN courses c ON s.course_id = c.id
        JOIN batches b ON s.batch_id = b.id
        LEFT JOIN (
            SELECT 
                student_id,
                SUM(amount) as total_paid,
                COUNT(*) as payment_count,
                MAX(payment_date) as last_payment_date
            FROM payments
            GROUP BY student_id
        ) p ON s.id = p.student_id
        WHERE 1=1
    """
    params = []

    if search_query:
        search_term = f"%{search_query.strip()}%"
        query += """ AND (
            s.name LIKE ? OR 
            s.roll_no LIKE ? OR 
            s.phone LIKE ? OR 
            s.guardian_name LIKE ? OR 
            s.guardian_phone LIKE ? OR
            s.email LIKE ?
        )"""
        params.extend([search_term] * 6)

    if course_id:
        query += " AND s.course_id = ?"
        params.append(course_id)

    if batch_id:
        query += " AND s.batch_id = ?"
        params.append(batch_id)

    if status_filter:
        query += " AND s.status = ?"
        params.append(status_filter)

    # Fee status filtering
    if fee_status == "paid":
        query += " AND (s.total_fee - COALESCE(p.total_paid, 0)) <= 0"
    elif fee_status == "partial":
        query += " AND COALESCE(p.total_paid, 0) > 0 AND (s.total_fee - COALESCE(p.total_paid, 0)) > 0"
    elif fee_status == "unpaid":
        query += " AND COALESCE(p.total_paid, 0) = 0"
    elif fee_status == "pending":
        query += " AND (s.total_fee - COALESCE(p.total_paid, 0)) > 0"

    query += " ORDER BY s.id DESC"
    rows = conn.execute(query, params).fetchall()
    conn.close()

    result = []
    for r in rows:
        item = dict(r)
        # Compute display badge status
        pending = item['pending_balance']
        paid = item['total_paid']
        if paid <= 0:
            item['payment_badge'] = 'danger'
            item['payment_status_text'] = 'Unpaid'
        elif pending > 0:
            item['payment_badge'] = 'warning'
            item['payment_status_text'] = 'Partial'
        elif pending == 0:
            item['payment_badge'] = 'success'
            item['payment_status_text'] = 'Fully Paid'
        else:
            item['payment_badge'] = 'info'
            item['payment_status_text'] = 'Overpaid / Advance'
        result.append(item)

    return result


def get_student_by_id(student_id):
    """Retrieve full student record with course, batch, and fee calculations."""
    conn = get_db()
    query = """
        SELECT 
            s.*,
            c.name as course_name,
            c.code as course_code,
            c.duration as course_duration,
            b.name as batch_name,
            b.timing as batch_timing,
            COALESCE(p.total_paid, 0) as total_paid,
            (s.total_fee - COALESCE(p.total_paid, 0)) as pending_balance,
            COALESCE(p.payment_count, 0) as payment_count,
            p.last_payment_date
        FROM students s
        JOIN courses c ON s.course_id = c.id
        JOIN batches b ON s.batch_id = b.id
        LEFT JOIN (
            SELECT 
                student_id,
                SUM(amount) as total_paid,
                COUNT(*) as payment_count,
                MAX(payment_date) as last_payment_date
            FROM payments
            GROUP BY student_id
        ) p ON s.id = p.student_id
        WHERE s.id = ?
    """
    row = conn.execute(query, (student_id,)).fetchone()
    conn.close()
    if not row:
        return None

    item = dict(row)
    pending = item['pending_balance']
    paid = item['total_paid']
    if paid <= 0:
        item['payment_badge'] = 'danger'
        item['payment_status_text'] = 'Unpaid'
    elif pending > 0:
        item['payment_badge'] = 'warning'
        item['payment_status_text'] = 'Partial'
    elif pending == 0:
        item['payment_badge'] = 'success'
        item['payment_status_text'] = 'Fully Paid'
    else:
        item['payment_badge'] = 'info'
        item['payment_status_text'] = 'Overpaid / Advance'

    return item


def add_student(name, roll_no, course_id, batch_id, phone, guardian_name,
                admission_date, guardian_phone=None, email=None, address=None,
                discount=0.0, total_fee=None, status="Active", notes=None):
    """Add a new student."""
    conn = get_db()
    cursor = conn.cursor()

    # Determine default total fee if not provided
    if total_fee is None or str(total_fee).strip() == "":
        batch_fee = cursor.execute("SELECT fee_override FROM batches WHERE id = ?", (batch_id,)).fetchone()
        if batch_fee and batch_fee['fee_override']:
            base_fee = float(batch_fee['fee_override'])
        else:
            c_fee = cursor.execute("SELECT total_fee FROM courses WHERE id = ?", (course_id,)).fetchone()
            base_fee = float(c_fee['total_fee']) if c_fee else 0.0
        disc = float(discount or 0.0)
        final_fee = max(base_fee - disc, 0.0)
    else:
        final_fee = float(total_fee)

    cursor.execute("""
        INSERT INTO students (
            name, roll_no, course_id, batch_id, phone, guardian_name,
            guardian_phone, admission_date, email, address, discount,
            total_fee, status, notes
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        name.strip(), roll_no.strip(), course_id, batch_id, phone.strip(),
        guardian_name.strip(), guardian_phone.strip() if guardian_phone else "",
        admission_date, email.strip() if email else "", address.strip() if address else "",
        float(discount or 0.0), final_fee, status, notes.strip() if notes else ""
    ))
    conn.commit()
    student_id = cursor.lastrowid
    conn.close()
    return student_id


def update_student(student_id, name, roll_no, course_id, batch_id, phone, guardian_name,
                   admission_date, guardian_phone=None, email=None, address=None,
                   discount=0.0, total_fee=None, status="Active", notes=None):
    """Update student profile and fee allocation."""
    conn = get_db()
    conn.execute("""
        UPDATE students SET
            name = ?, roll_no = ?, course_id = ?, batch_id = ?,
            phone = ?, guardian_name = ?, guardian_phone = ?,
            admission_date = ?, email = ?, address = ?,
            discount = ?, total_fee = ?, status = ?, notes = ?
        WHERE id = ?
    """, (
        name.strip(), roll_no.strip(), course_id, batch_id,
        phone.strip(), guardian_name.strip(), guardian_phone.strip() if guardian_phone else "",
        admission_date, email.strip() if email else "", address.strip() if address else "",
        float(discount or 0.0), float(total_fee), status, notes.strip() if notes else "",
        student_id
    ))
    conn.commit()
    conn.close()


def delete_student(student_id):
    """Delete a student. If payments exist, delete or fail safely."""
    conn = get_db()
    payments_count = conn.execute("SELECT COUNT(*) FROM payments WHERE student_id = ?", (student_id,)).fetchone()[0]
    if payments_count > 0:
        conn.close()
        return False, f"Cannot delete student: {payments_count} fee payment(s) are recorded for this student. Delete payments first or mark student as 'Dropped'."

    conn.execute("DELETE FROM students WHERE id = ?", (student_id,))
    conn.commit()
    conn.close()
    return True, "Student deleted successfully."


# ==========================================
# FEE PAYMENTS & RECEIPTS
# ==========================================

def get_next_receipt_number():
    """Generate the next unique receipt number according to settings."""
    settings = get_settings()
    prefix = settings.get("receipt_prefix", "REC")
    conn = get_db()
    # Count total payments + 1
    row = conn.execute("SELECT MAX(id) FROM payments").fetchone()
    conn.close()
    next_id = (row[0] or 0) + 1
    return generate_receipt_no(next_id, prefix)


def record_payment(student_id, amount, payment_date, payment_mode, transaction_ref="", remarks="", created_by="Admin"):
    """
    Record a fee payment and auto-generate an official receipt number.
    Returns (receipt_id, receipt_no).
    """
    conn = get_db()
    cursor = conn.cursor()

    receipt_no = get_next_receipt_number()
    # Check if receipt_no already collision (rare, but ensure uniqueness)
    exists = cursor.execute("SELECT id FROM payments WHERE receipt_no = ?", (receipt_no,)).fetchone()
    if exists:
        # Append timestamp suffix
        receipt_no = f"{receipt_no}-{int(datetime.datetime.now().timestamp()) % 1000}"

    cursor.execute("""
        INSERT INTO payments (
            receipt_no, student_id, amount, payment_date, payment_mode,
            transaction_ref, remarks, created_by
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        receipt_no, student_id, float(amount), payment_date,
        payment_mode, transaction_ref.strip() if transaction_ref else "",
        remarks.strip() if remarks else "", created_by
    ))
    conn.commit()
    payment_id = cursor.lastrowid
    conn.close()
    return payment_id, receipt_no


def get_payment_by_id(payment_id):
    """Retrieve payment details along with student and course metadata."""
    conn = get_db()
    query = """
        SELECT 
            p.*,
            s.name as student_name,
            s.roll_no,
            s.phone as student_phone,
            s.guardian_name,
            s.guardian_phone,
            s.admission_date,
            s.address as student_address,
            s.total_fee as course_agreed_fee,
            c.name as course_name,
            c.code as course_code,
            c.duration as course_duration,
            b.name as batch_name,
            b.timing as batch_timing
        FROM payments p
        JOIN students s ON p.student_id = s.id
        JOIN courses c ON s.course_id = c.id
        JOIN batches b ON s.batch_id = b.id
        WHERE p.id = ?
    """
    row = conn.execute(query, (payment_id,)).fetchone()
    conn.close()
    if not row:
        return None

    payment = dict(row)
    # Calculate ledger state at the time of this payment
    conn = get_db()
    # Payments strictly before this one
    prior_paid_row = conn.execute("""
        SELECT COALESCE(SUM(amount), 0) FROM payments
        WHERE student_id = ? AND (payment_date < ? OR (payment_date = ? AND id < ?))
    """, (payment['student_id'], payment['payment_date'], payment['payment_date'], payment['id'])).fetchone()
    conn.close()

    prior_paid = prior_paid_row[0] if prior_paid_row else 0.0
    payment['prior_paid'] = prior_paid
    payment['cumulative_paid'] = prior_paid + payment['amount']
    payment['balance_after'] = max(payment['course_agreed_fee'] - payment['cumulative_paid'], 0.0)
    return payment


def get_payment_by_receipt_no(receipt_no):
    """Retrieve payment by its official receipt number."""
    conn = get_db()
    row = conn.execute("SELECT id FROM payments WHERE receipt_no = ?", (receipt_no,)).fetchone()
    conn.close()
    if row:
        return get_payment_by_id(row['id'])
    return None


def delete_payment(payment_id):
    """Delete a payment transaction."""
    conn = get_db()
    conn.execute("DELETE FROM payments WHERE id = ?", (payment_id,))
    conn.commit()
    conn.close()
    return True, "Payment deleted successfully."


def get_student_payments(student_id):
    """
    Chronological ledger of all payments for a student,
    including running balance after each payment.
    """
    student = get_student_by_id(student_id)
    if not student:
        return []

    conn = get_db()
    rows = conn.execute("""
        SELECT * FROM payments
        WHERE student_id = ?
        ORDER BY payment_date ASC, id ASC
    """, (student_id,)).fetchall()
    conn.close()

    total_fee = student['total_fee']
    running_paid = 0.0
    ledger = []

    for r in rows:
        item = dict(r)
        running_paid += item['amount']
        item['running_paid'] = running_paid
        item['running_balance'] = max(total_fee - running_paid, 0.0)
        ledger.append(item)

    return ledger


# ==========================================
# REPORTS & DASHBOARD
# ==========================================

def get_dashboard_metrics():
    """
    Aggregates high-level metrics for dashboard cards and visual breakdown.
    """
    conn = get_db()
    today = datetime.date.today().isoformat()
    month_start = datetime.date.today().replace(day=1).isoformat()

    # Total students
    total_students = conn.execute("SELECT COUNT(*) FROM students").fetchone()[0]

    # Total fee expected
    total_fee_expected = conn.execute("SELECT COALESCE(SUM(total_fee), 0) FROM students").fetchone()[0]

    # Total fee collected
    total_fee_collected = conn.execute("SELECT COALESCE(SUM(amount), 0) FROM payments").fetchone()[0]

    # Total pending balance
    total_pending = max(total_fee_expected - total_fee_collected, 0.0)

    # Today's collection
    today_collected = conn.execute("SELECT COALESCE(SUM(amount), 0) FROM payments WHERE payment_date = ?", (today,)).fetchone()[0]
    today_count = conn.execute("SELECT COUNT(*) FROM payments WHERE payment_date = ?", (today,)).fetchone()[0]

    # This month's collection
    month_name = datetime.date.today().strftime("%B %Y")
    month_collected = conn.execute("SELECT COALESCE(SUM(amount), 0) FROM payments WHERE payment_date >= ?", (month_start,)).fetchone()[0]
    month_count = conn.execute("SELECT COUNT(*) FROM payments WHERE payment_date >= ?", (month_start,)).fetchone()[0]

    # Active courses
    active_courses = conn.execute("SELECT COUNT(*) FROM courses WHERE is_active = 1").fetchone()[0]

    # Defaulters count (students with pending > 0)
    defaulters_count = conn.execute("""
        SELECT COUNT(*) FROM students s
        LEFT JOIN (SELECT student_id, SUM(amount) as paid FROM payments GROUP BY student_id) p
        ON s.id = p.student_id
        WHERE (s.total_fee - COALESCE(p.paid, 0)) > 0
    """).fetchone()[0]

    # Payment mode breakdown
    modes_data = conn.execute("""
        SELECT payment_mode, COUNT(*) as count, COALESCE(SUM(amount), 0) as total
        FROM payments
        GROUP BY payment_mode
        ORDER BY total DESC
    """).fetchall()

    # Recent 8 payments (all time)
    recent_payments = conn.execute("""
        SELECT p.*, s.name as student_name, s.roll_no, c.name as course_name
        FROM payments p
        JOIN students s ON p.student_id = s.id
        JOIN courses c ON s.course_id = c.id
        ORDER BY p.id DESC LIMIT 8
    """).fetchall()

    # This month's recent payments
    month_payments = conn.execute("""
        SELECT p.*, s.name as student_name, s.roll_no, c.name as course_name
        FROM payments p
        JOIN students s ON p.student_id = s.id
        JOIN courses c ON s.course_id = c.id
        WHERE p.payment_date >= ?
        ORDER BY p.id DESC LIMIT 8
    """, (month_start,)).fetchall()

    # Today's payments
    today_payments = conn.execute("""
        SELECT p.*, s.name as student_name, s.roll_no, c.name as course_name
        FROM payments p
        JOIN students s ON p.student_id = s.id
        JOIN courses c ON s.course_id = c.id
        WHERE p.payment_date = ?
        ORDER BY p.id DESC LIMIT 8
    """, (today,)).fetchall()

    # Monthly collection trend for the last 6 months
    monthly_trend = conn.execute("""
        SELECT strftime('%Y-%m', payment_date) as ym, COALESCE(SUM(amount), 0) as total
        FROM payments
        WHERE payment_date >= date('now', '-6 months')
        GROUP BY ym
        ORDER BY ym ASC
    """).fetchall()

    # Course-wise student distribution
    course_dist = conn.execute("""
        SELECT c.name, COUNT(s.id) as student_count, COALESCE(SUM(s.total_fee), 0) as total_fee
        FROM courses c
        LEFT JOIN students s ON c.id = s.course_id
        GROUP BY c.id
        ORDER BY student_count DESC
    """).fetchall()

    conn.close()

    return {
        "total_students": total_students,
        "total_fee_expected": total_fee_expected,
        "total_fee_collected": total_fee_collected,
        "total_pending": total_pending,
        "today_collected": today_collected,
        "today_count": today_count,
        "month_collected": month_collected,
        "month_count": month_count,
        "month_name": month_name,
        "month_start": month_start,
        "active_courses": active_courses,
        "defaulters_count": defaulters_count,
        "modes_breakdown": [dict(m) for m in modes_data],
        "recent_payments": [dict(rp) for rp in recent_payments],
        "month_payments": [dict(mp) for mp in month_payments],
        "today_payments": [dict(tp) for tp in today_payments],
        "monthly_trend": [dict(mt) for mt in monthly_trend],
        "course_dist": [dict(cd) for cd in course_dist]
    }


def get_daily_collection_report(from_date=None, to_date=None, mode=None):
    """
    Fetches payments in date range with mode summary.
    """
    if not from_date:
        from_date = datetime.date.today().isoformat()
    if not to_date:
        to_date = from_date

    conn = get_db()
    query = """
        SELECT 
            p.*,
            s.name as student_name,
            s.roll_no,
            s.phone as student_phone,
            c.name as course_name,
            b.name as batch_name
        FROM payments p
        JOIN students s ON p.student_id = s.id
        JOIN courses c ON s.course_id = c.id
        JOIN batches b ON s.batch_id = b.id
        WHERE p.payment_date BETWEEN ? AND ?
    """
    params = [from_date, to_date]

    if mode and mode != "all":
        query += " AND p.payment_mode = ?"
        params.append(mode)

    query += " ORDER BY p.payment_date DESC, p.id DESC"
    rows = conn.execute(query, params).fetchall()

    # Summary by mode
    sum_query = """
        SELECT payment_mode, COUNT(*) as tx_count, COALESCE(SUM(amount), 0) as total
        FROM payments
        WHERE payment_date BETWEEN ? AND ?
    """
    sum_params = [from_date, to_date]
    if mode and mode != "all":
        sum_query += " AND payment_mode = ?"
        sum_params.append(mode)
    sum_query += " GROUP BY payment_mode"

    mode_summaries = conn.execute(sum_query, sum_params).fetchall()
    conn.close()

    total_amount = sum(r['amount'] for r in rows)

    return {
        "from_date": from_date,
        "to_date": to_date,
        "mode_filter": mode or "all",
        "payments": [dict(r) for r in rows],
        "mode_summaries": [dict(ms) for ms in mode_summaries],
        "total_amount": total_amount,
        "total_count": len(rows)
    }


def get_defaulters_report(course_id=None, batch_id=None, min_balance=1.0):
    """
    Fetches all students with outstanding pending fee balance.
    """
    conn = get_db()
    query = """
        SELECT 
            s.id as student_id,
            s.roll_no,
            s.name as student_name,
            s.phone,
            s.guardian_name,
            s.guardian_phone,
            s.admission_date,
            s.total_fee,
            c.name as course_name,
            b.name as batch_name,
            COALESCE(p.paid, 0) as total_paid,
            (s.total_fee - COALESCE(p.paid, 0)) as pending_balance,
            p.last_payment_date
        FROM students s
        JOIN courses c ON s.course_id = c.id
        JOIN batches b ON s.batch_id = b.id
        LEFT JOIN (
            SELECT 
                student_id, 
                SUM(amount) as paid,
                MAX(payment_date) as last_payment_date
            FROM payments 
            GROUP BY student_id
        ) p ON s.id = p.student_id
        WHERE (s.total_fee - COALESCE(p.paid, 0)) >= ?
    """
    params = [float(min_balance or 1.0)]

    if course_id:
        query += " AND s.course_id = ?"
        params.append(course_id)

    if batch_id:
        query += " AND s.batch_id = ?"
        params.append(batch_id)

    query += " ORDER BY pending_balance DESC, s.name ASC"
    rows = conn.execute(query, params).fetchall()
    conn.close()

    total_pending = sum(r['pending_balance'] for r in rows)
    total_expected = sum(r['total_fee'] for r in rows)
    total_paid = sum(r['total_paid'] for r in rows)

    return {
        "defaulters": [dict(r) for r in rows],
        "count": len(rows),
        "total_pending": total_pending,
        "total_expected": total_expected,
        "total_paid": total_paid
    }
