# School Management System (SMS)

A comprehensive web-based school management system built with Flask. Manage students, teachers, classes, attendance, marks, payments, announcements, and curriculum all in one place.

## Features

### Admin Panel
- **Dashboard** - Real-time stats for students, teachers, classes, and recent payments
- **Teacher Management** - Add, edit, delete teacher accounts
- **Student Management** - Add, edit, delete, and view detailed student profiles
- **Class Management** - Create and manage classes with assigned class teachers
- **Subject Management** - Add subjects linked to classes and teachers
- **Attendance System** - Mark daily attendance per class (Present/Absent)
- **Marks Management** - Record exam marks by subject and exam type (Term 1, Term 2, etc.)
- **Payment/Fee Management** - Record fees, generate receipts, track payment status
- **Announcements** - Post and manage notices for students, teachers, or all
- **Curriculum Upload** - Upload syllabus/curriculum files for each class
- **Principal Message** - Edit and publish principal's message

### Teacher Panel
- View assigned classes and subjects
- Mark daily attendance
- Record and manage student marks

### Student Panel
- View personal marks with subject-wise breakdown and overall percentage
- View attendance record with present/absent counts
- View fee payments and download receipts
- Download curriculum/syllabus files
- Generate printable report card

### Public Pages
- Home page with school overview
- About page
- Principal's message
- Public announcements/notices

## Inbuilt Credentials

| Role | Username | Password |
|------|----------|----------|
| Admin | `admin` | `admin123` |
| Student | *(Admission No.)* | `student123` *(default)* |

- Admin login: Select "Admin / Principal" role
- Student login: Use Admission Number as username, select "Student" role
- Teachers: Created by admin with custom username/password

## Tech Stack

- **Backend:** Python Flask
- **Database:** SQLite (SQLAlchemy ORM)
- **Frontend:** HTML5, CSS3, JavaScript
- **Authentication:** Flask-Login with password hashing

## Installation

1. Clone the repository:
   ```bash
   git clone https://github.com/devpriyanshu26/School-Management-System.git
   cd School-Management-System
   ```

2. Create and activate virtual environment:
   ```bash
   python -m venv venv
   venv\Scripts\activate   # Windows
   source venv/bin/activate  # Linux/Mac
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Run the application:
   ```bash
   python app.py
   ```

5. Open your browser and go to `http://localhost:5000`

The admin account (`admin` / `admin123`) is seeded automatically on first run.

## Default Config

- Secret Key: `sms-secret-key-2026`
- Database: SQLite (`instance/school.db`)
- Upload Folder: `uploads/`
- Max Upload Size: 16MB