# Apex Institute Management System (Local & Offline)

A local web application built with **Flask** and **SQLite3** for educational institutes, academies, and training centers.

The application is engineered to operate **100% offline with zero internet access required**:
- Local Bootstrap 5.3.3 CSS & JS bundled in `static/`
- Local Bootstrap Icons font files (`.woff2`, `.woff`)
- Local Chart.js for interactive analytics
- Local SQLite database (`PRAGMA journal_mode=WAL` with foreign keys enabled)
- Clean vector institute logo in SVG format

---

## Key Features

1. **Admin Authentication & Security**:
   - Secure admin login using `werkzeug.security` password hashing (`scrypt`/`pbkdf2`).
   - Session-based protection for all administrative routes.
   - Profile & settings management with password change functionality.

2. **Student Management**:
   - Complete student directory with real-time multi-parameter search (by name, roll number, phone number, guardian name, or email).
   - Filter by course, batch, and fee status (*Pending Due*, *Unpaid*, *Partially Paid*, *Fully Paid*).
   - Automated roll number generator (e.g., `STU-2026-0001`).
   - Add, edit, delete, and view comprehensive 360-degree student profile.
   - Dynamic batch dropdown and tuition fee auto-calculation with scholarship/discount support.

3. **Courses & Batches Management**:
   - Configurable courses with course codes, program duration, standard fees, and descriptions.
   - Batch scheduling linked to parent courses (timings, start dates, and optional batch fee overrides).
   - Integrity protection: prevents deletion of courses/batches that have active student enrollments.

4. **Fee Collection & Partial Payments**:
   - Fast fee collection counter with live student ledger lookup.
   - Dynamic display of **Total Agreed Fee**, **Previously Paid Amount**, and **Pending Balance Due**.
   - Partial payments support: tracks running balances across installments.
   - Support for multiple payment modes: **Cash**, **UPI**, **Cheque**, **Bank Transfer (NEFT/IMPS)**, and **Card**.
   - Transaction/cheque reference tracking and installment remarks.

5. **Official Auto-Numbered Fee Receipts**:
   - Auto-generated receipt numbers (e.g., `REC-2026-0001`).
   - **Amount in Words** generated in Indian/English currency format (e.g., *"Rupees Fifteen Thousand Five Hundred Only"*).
   - High-definition institute branding: Institute name, SVG logo, address, contact phone, and email.
   - Dual-layout switcher:
     - **Full A4 Format**
     - **Half-Page (A5 Voucher) Format**
   - Clean, ink-friendly `@media print` CSS: hides navigation, topbar, buttons, and optimizes margins and borders for paper printing.
   - Official signature lines for Student/Depositor and Authorized Accounts Officer.

6. **Reports & Exports**:
   - **Daily Collection Report**: Filter by custom date ranges and payment modes, with automated mode-wise collection summaries (Cash, UPI, Cheque, Transfer).
   - **Defaulters List**: Instant overview of all students with outstanding balances, filterable by course and minimum due amount, with 1-click shortcut to collect fee.
   - **Student-Wise Ledger**: Full chronological financial statement for any student with running balances.
   - **One-Click Export**: Export reports and directories to **CSV** (UTF-8 BOM compatible with Excel) and styled native Excel workbooks (**`.xlsx`** with headers, borders, and column formatting).

7. **Executive Dashboard**:
   - Real-time KPI summary cards: Total Enrolled Students, Total Realized Collections, Outstanding Pending Fees, and Today's Collections.
   - Interactive monthly collection trend bar chart (last 6 months).
   - Payment modes distribution donut chart.
   - Recent collections feed with direct receipt printing shortcuts.

8. **One-Click Database Backup & Recovery**:
   - Instant live SQLite snapshot download via browser (`/backup/download`).
   - Zero-corruption SQLite online backup API (`conn.backup()`) with WAL checkpoints.
   - Automatic archive saved locally in `backups/` directory.
   - In-app database restore functionality from any uploaded `.db` snapshot.

---

## Default Login Credentials

| Role | Username | Password |
|---|---|---|
| **Administrator** | `admin` | `admin123` |

*(Credentials can be changed anytime under **Institute Settings &rarr; Change Admin Password**)*

---

## Installation & Run Instructions

### Prerequisites
- Python 3.10+ (tested and compatible with Python 3.14)
- Web browser (Chrome, Edge, Firefox, Brave, Safari)

### Quick Start (Windows)
You can simply double-click `run.bat` or run via terminal:

```powershell
# 1. Install dependencies (only required on first setup)
python -m pip install -r requirements.txt

# 2. Run the application
python app.py
```

Open your browser and navigate to:
```
http://127.0.0.1:5000
```

---

## Seeding Sample Realistic Data

The repository includes a dedicated database seeder (`seed.py`) with pre-populated, realistic data:
- 5 comprehensive courses (Full Stack Development, Data Science & AI, Python, UI/UX, Cloud DevOps)
- 9 morning, evening, and weekend batches
- 10 realistic students across various payment states (Fully Paid, Partially Paid, and Unpaid Defaulters)
- Multiple payment transactions across Cash, UPI, Cheque, and Bank Transfer

To re-seed or reset sample data anytime:
```powershell
python seed.py
```

---

## Automated Test Suite

An automated test suite (`test_app.py`) verifies all 10 core application modules:
```powershell
python test_app.py
```

---

## Project Structure

```
INS_MANAGEMENT/
├── app.py                 # Main Flask application with routes and controllers
├── database.py            # SQLite connection helper, WAL mode, safe backup API
├── db_ops.py              # Query layer: Students, Courses, Batches, Fees, Reports
├── utils.py               # Number to words, currency formatting, CSV & Excel exports
├── seed.py                # Database seeder with realistic sample records
├── test_app.py            # Automated test suite (10 test cases)
├── requirements.txt       # Project dependencies
├── run.bat                # Windows 1-click launcher
├── institute.db           # SQLite database file
├── backups/               # Automated timestamped database snapshots
├── static/
│   ├── css/
│   │   ├── bootstrap.min.css         # Local offline Bootstrap 5.3.3
│   │   ├── bootstrap-icons.min.css   # Local offline Bootstrap Icons
│   │   ├── custom.css                # App styles, sidebar & print-friendly CSS
│   │   └── fonts/                    # Offline icon font files (.woff2, .woff)
│   ├── js/
│   │   ├── bootstrap.bundle.min.js   # Local offline Bootstrap JS
│   │   ├── chart.umd.min.js          # Local offline Chart.js
│   │   └── main.js                   # Client-side dynamic fee calculations & print handler
│   └── images/
│       └── logo.svg                  # Vector institute crest & emblem
└── templates/
    ├── base.html                     # Master layout with offline sidebar & navbar
    ├── login.html                    # Admin login page
    ├── dashboard.html                # Metrics, graphs, recent payments, quick actions
    ├── students/
    │   ├── index.html                # Searchable student directory with fee badges
    │   ├── form.html                 # Admission & edit student form
    │   └── view.html                 # 360-degree profile & fee payment ledger
    ├── courses/
    │   ├── index.html                # Course & batch directory
    │   ├── form.html                 # Add/Edit course
    │   └── batch_form.html           # Add/Edit batch schedule
    ├── fees/
    │   ├── collect.html              # Live fee payment collection counter
    │   ├── receipt.html              # Auto-numbered printable receipt (A4 / Half-page)
    │   └── history.html              # Payment receipts log & audit trail
    ├── reports/
    │   ├── daily.html                # Daily / date-range collection report
    │   ├── defaulters.html           # Defaulters list with quick collect shortcut
    │   └── ledger.html               # Searchable student statement report
    ├── backup/
    │   └── index.html                # 1-Click backup & snapshot restore interface
    └── settings/
        └── index.html                # Institute profile, receipt letterhead & password
```

---

## License
MIT License. Built for local institutional management.
