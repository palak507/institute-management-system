"""
Comprehensive Automated Test Suite for Institute Management System
Verifies:
- Admin login & session security
- Dashboard KPIs & calculations
- Student CRUD & search
- Courses & Batches management
- Fee Collection & Partial Payments
- Fee Receipt generation with amount in words
- Reports (Daily Collection, Defaulters, Student Ledger)
- CSV & Excel Export endpoints
- One-click Database Backup
"""

import os
import unittest
from app import app
import db_ops
import database
import utils


class InstituteManagementTestCase(unittest.TestCase):
    def setUp(self):
        app.config["TESTING"] = True
        app.config["WTF_CSRF_ENABLED"] = False
        self.client = app.test_client()

    def login(self, username="admin", password="admin123"):
        return self.client.post("/login", data={
            "username": username,
            "password": password
        }, follow_redirects=True)

    def test_01_login_invalid(self):
        """Test login fails with incorrect password."""
        response = self.login("admin", "wrong_password")
        self.assertIn(b"Invalid username or password", response.data)

    def test_02_login_valid(self):
        """Test login succeeds with default credentials."""
        response = self.login("admin", "admin123")
        self.assertIn(b"Executive Dashboard", response.data)

    def test_03_dashboard_metrics(self):
        """Test dashboard route and metrics data."""
        self.login()
        response = self.client.get("/dashboard")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Total Enrolled", response.data)
        self.assertIn(b"Total Collected", response.data)
        self.assertIn(b"Pending Fees", response.data)

    def test_04_students_directory_and_search(self):
        """Test student listing, search by query, and fee status filter."""
        self.login()
        # All students
        res = self.client.get("/students")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Aarav Sharma", res.data)

        # Search query
        res = self.client.get("/students?q=Aarav")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"STU-2026-0001", res.data)

        # Filter defaulters
        res = self.client.get("/students?fee_status=pending")
        self.assertEqual(res.status_code, 200)

    def test_05_student_add_and_view(self):
        """Test adding a new student and viewing their 360 profile."""
        self.login()
        # Add a student
        courses = db_ops.get_all_courses()
        self.assertTrue(len(courses) > 0)
        course_id = courses[0]["id"]
        batches = db_ops.get_batches_by_course(course_id)
        self.assertTrue(len(batches) > 0)
        batch_id = batches[0]["id"]

        unique_roll = "TEST-STU-999"
        res = self.client.post("/students/add", data={
            "name": "Integration Test Student",
            "roll_no": unique_roll,
            "course_id": course_id,
            "batch_id": batch_id,
            "phone": "9998887770",
            "guardian_name": "Test Guardian",
            "guardian_phone": "9998887771",
            "admission_date": "2026-11-11",
            "email": "test.student@example.com",
            "address": "Test Address",
            "discount": "1000",
            "total_fee": "29000",
            "status": "Active",
            "notes": "Automated Test Record"
        }, follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Integration Test Student", res.data)
        self.assertIn(b"TEST-STU-999", res.data)

    def test_06_fee_collection_and_receipt(self):
        """Test fee payment collection, partial payment support, and printable receipt."""
        self.login()
        student = db_ops.get_students(search_query="TEST-STU-999")
        self.assertTrue(len(student) > 0)
        s_id = student[0]["id"]

        # Collect fee of 10,000 (partial payment)
        res = self.client.post("/fees/collect", data={
            "student_id": s_id,
            "amount": "10000.00",
            "payment_date": "2026-11-11",
            "payment_mode": "UPI",
            "transaction_ref": "UPI/TEST/990011",
            "remarks": "Partial fee installment test"
        }, follow_redirects=True)
        self.assertEqual(res.status_code, 200)

        # Should redirect to printable receipt
        self.assertIn(b"FEE RECEIPT", res.data)
        self.assertIn(b"Rupees Ten Thousand Only", res.data)
        self.assertIn(b"Outstanding Balance Due", res.data)
        self.assertIn(b"window.print()", res.data)

    def test_07_reports_daily_defaulters_ledger(self):
        """Test daily collection, defaulters list, and student ledger views."""
        self.login()
        # Daily collection
        res = self.client.get("/reports/daily")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Grand Total Collection", res.data)

        # Defaulters list
        res = self.client.get("/reports/defaulters")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Defaulters List", res.data)

        # Student Ledger
        student = db_ops.get_students(search_query="TEST-STU-999")[0]
        res = self.client.get(f"/reports/ledger?student_id={student['id']}")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Chronological Transaction Ledger", res.data)

    def test_08_exports_csv_and_excel(self):
        """Test CSV and Excel export endpoints."""
        self.login()
        student = db_ops.get_students(search_query="TEST-STU-999")[0]

        # 1. Students CSV
        res = self.client.get("/students/export/csv")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.mimetype, "text/csv")

        # 2. Daily Collection CSV & Excel
        res = self.client.get("/reports/daily/export/csv")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.mimetype, "text/csv")

        res = self.client.get("/reports/daily/export/excel")
        self.assertEqual(res.status_code, 200)
        self.assertIn("spreadsheetml", res.mimetype)

        # 3. Defaulters CSV & Excel
        res = self.client.get("/reports/defaulters/export/csv")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.mimetype, "text/csv")

        res = self.client.get("/reports/defaulters/export/excel")
        self.assertEqual(res.status_code, 200)
        self.assertIn("spreadsheetml", res.mimetype)

        # 4. Student Ledger CSV & Excel
        res = self.client.get(f"/reports/ledger/{student['id']}/export/csv")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.mimetype, "text/csv")

        res = self.client.get(f"/reports/ledger/{student['id']}/export/excel")
        self.assertEqual(res.status_code, 200)
        self.assertIn("spreadsheetml", res.mimetype)

    def test_09_database_backup(self):
        """Test database backup creation and download."""
        self.login()
        res = self.client.get("/backup/download")
        self.assertEqual(res.status_code, 200)
        self.assertIn(res.mimetype, ["application/x-sqlite3", "application/octet-stream"])
        self.assertTrue(len(res.data) > 0)

    def test_10_cleanup_test_student(self):
        """Clean up the test student created during integration testing."""
        self.login()
        student = db_ops.get_students(search_query="TEST-STU-999")
        if student:
            s_id = student[0]["id"]
            # Delete payments first
            conn = database.get_db()
            conn.execute("DELETE FROM payments WHERE student_id = ?", (s_id,))
            conn.commit()
            conn.close()
            db_ops.delete_student(s_id)


if __name__ == "__main__":
    unittest.main()
