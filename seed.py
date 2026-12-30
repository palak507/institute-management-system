"""
Seed database with exactly ONE clean sample entry for production deployment:
- Default Admin account ('admin' / 'admin123')
- Default Institute Settings
- 1 Sample Course
- 1 Sample Batch
- 1 Sample Student
- 1 Sample Fee Payment & Official Receipt
"""

import os
import datetime
from database import init_db, get_db
import db_ops
from werkzeug.security import generate_password_hash


def reset_and_seed_single_entry():
    print("Resetting database tables...")
    conn = get_db()
    cursor = conn.cursor()

    # Clear previous operational data
    cursor.execute("DELETE FROM payments")
    cursor.execute("DELETE FROM students")
    cursor.execute("DELETE FROM batches")
    cursor.execute("DELETE FROM courses")
    cursor.execute("DELETE FROM sqlite_sequence WHERE name IN ('payments', 'students', 'batches', 'courses')")
    conn.commit()
    conn.close()

    # Re-initialize basic tables, admin, and settings if needed
    init_db()

    print("Adding 1 Sample Course & 1 Sample Batch...")
    course_id = db_ops.add_course(
        name="Full Stack Web Development",
        code="FSD-101",
        duration="6 Months",
        total_fee=25000.0,
        description="Comprehensive programming bootcamp covering HTML/CSS, JavaScript, Python, Flask, and SQLite."
    )

    batch_id = db_ops.add_batch(
        course_id=course_id,
        name="Morning Batch A (09:00 AM - 11:00 AM)",
        start_date=datetime.date.today().isoformat(),
        timing="09:00 AM - 11:00 AM",
        fee_override=None
    )

    print("Adding 1 Sample Student...")
    student_id = db_ops.add_student(
        name="Aarav Sharma",
        roll_no="STU-2026-0001",
        course_id=course_id,
        batch_id=batch_id,
        phone="9876543210",
        guardian_name="Ramesh Sharma (Father)",
        guardian_phone="9876543200",
        admission_date=datetime.date.today().isoformat(),
        email="aarav.sharma@example.com",
        address="102 Sector 15, City Center",
        discount=0.0,
        total_fee=25000.0,
        status="Active",
        notes="Sample student record for demonstration"
    )

    print("Adding 1 Sample Fee Payment...")
    payment_id, receipt_no = db_ops.record_payment(
        student_id=student_id,
        amount=10000.0,
        payment_date=datetime.date.today().isoformat(),
        payment_mode="UPI",
        transaction_ref="UPI/SAMPLE/100234",
        remarks="1st Installment at Admission",
        created_by="Admin"
    )

    print(f"Database ready with exactly ONE sample entry!")
    print(f"- Course: Full Stack Web Development (Total Fee: INR 25,000)")
    print(f"- Student: Aarav Sharma (Roll No: STU-2026-0001)")
    print(f"- Payment: INR 10,000 via UPI (Receipt: {receipt_no})")
    print(f"- Pending Balance: INR 15,000")


if __name__ == "__main__":
    reset_and_seed_single_entry()
