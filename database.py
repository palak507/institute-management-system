"""
Database management for Institute Management System:
- SQLite connection management
- Schema definition and table creation
- Default admin and settings initialization
- Safe backup utilities
"""

import os
import sqlite3
import datetime
from werkzeug.security import generate_password_hash

DB_NAME = "institute.db"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, DB_NAME)
BACKUP_DIR = os.path.join(BASE_DIR, "backups")


def get_db():
    """Returns a SQLite connection with row factory and foreign keys enabled."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    return conn


def init_db():
    """Initializes SQLite database tables and default admin/settings."""
    os.makedirs(BACKUP_DIR, exist_ok=True)
    conn = get_db()
    cursor = conn.cursor()

    # 1. Admin Users Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS admins (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        full_name TEXT NOT NULL,
        role TEXT DEFAULT 'Admin',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    # 2. Institute Settings Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS settings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        institute_name TEXT NOT NULL,
        tagline TEXT,
        address TEXT,
        phone TEXT,
        email TEXT,
        receipt_prefix TEXT DEFAULT 'REC',
        currency_symbol TEXT DEFAULT '₹',
        terms_conditions TEXT,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    # 3. Courses Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS courses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        code TEXT UNIQUE NOT NULL,
        duration TEXT,
        total_fee REAL NOT NULL DEFAULT 0.0,
        description TEXT,
        is_active INTEGER DEFAULT 1,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    # 4. Batches Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS batches (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        course_id INTEGER NOT NULL,
        name TEXT NOT NULL,
        start_date TEXT,
        timing TEXT,
        fee_override REAL,
        is_active INTEGER DEFAULT 1,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (course_id) REFERENCES courses (id) ON DELETE RESTRICT
    )
    """)

    # 5. Students Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS students (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        roll_no TEXT UNIQUE NOT NULL,
        name TEXT NOT NULL,
        course_id INTEGER NOT NULL,
        batch_id INTEGER NOT NULL,
        phone TEXT NOT NULL,
        guardian_name TEXT NOT NULL,
        guardian_phone TEXT,
        admission_date TEXT NOT NULL,
        email TEXT,
        address TEXT,
        discount REAL DEFAULT 0.0,
        total_fee REAL NOT NULL,
        status TEXT DEFAULT 'Active',
        notes TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (course_id) REFERENCES courses (id) ON DELETE RESTRICT,
        FOREIGN KEY (batch_id) REFERENCES batches (id) ON DELETE RESTRICT
    )
    """)

    # 6. Payments Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS payments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        receipt_no TEXT UNIQUE NOT NULL,
        student_id INTEGER NOT NULL,
        amount REAL NOT NULL,
        payment_date TEXT NOT NULL,
        payment_mode TEXT NOT NULL,
        transaction_ref TEXT,
        remarks TEXT,
        created_by TEXT DEFAULT 'Admin',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (student_id) REFERENCES students (id) ON DELETE RESTRICT
    )
    """)

    # Check and insert default admin if none exists
    cursor.execute("SELECT id FROM admins WHERE username = 'admin'")
    if not cursor.fetchone():
        hashed = generate_password_hash("admin123")
        cursor.execute("""
            INSERT INTO admins (username, password_hash, full_name, role)
            VALUES (?, ?, ?, ?)
        """, ("admin", hashed, "Institute Administrator", "Super Admin"))

    # Check and insert default settings if none exists
    cursor.execute("SELECT id FROM settings WHERE id = 1")
    if not cursor.fetchone():
        cursor.execute("""
            INSERT INTO settings (id, institute_name, tagline, address, phone, email, receipt_prefix, currency_symbol, terms_conditions)
            VALUES (1, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            "Apex Institute of Technology & Management",
            "Excellence in Technical & Professional Education",
            "Plot 104, Knowledge Boulevard, Sector 62, Metro Corridor",
            "+91 98765 43210 / +91 120 4567890",
            "admissions@apexinstitute.edu.in",
            "REC",
            "₹",
            "1. Fee once paid is non-refundable and non-transferable under any circumstances.\n2. Please retain this original receipt for student identity and exam clearance.\n3. Cheque / Demand Draft payments are subject to actual bank realization."
        ))

    conn.commit()
    conn.close()


def backup_database():
    """
    Creates a timestamped snapshot of the SQLite database.
    Returns the absolute path to the backup file and filename.
    """
    os.makedirs(BACKUP_DIR, exist_ok=True)
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_filename = f"institute_backup_{timestamp}.db"
    backup_file_path = os.path.join(BACKUP_DIR, backup_filename)

    # Use SQLite's safe backup API to ensure zero corruption even during concurrent writes
    src_conn = get_db()
    # Checkpoint WAL first
    src_conn.execute("PRAGMA wal_checkpoint(FULL)")
    dest_conn = sqlite3.connect(backup_file_path)
    with dest_conn:
        src_conn.backup(dest_conn, pages=100)
    dest_conn.close()
    src_conn.close()

    return backup_file_path, backup_filename
