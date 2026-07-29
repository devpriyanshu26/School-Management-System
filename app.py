import os
from datetime import datetime, date
from functools import wraps

from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, send_from_directory
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.utils import secure_filename

from config import Config
from models import db, User, Class, Subject, Student, Mark, Attendance, Payment, Announcement, Curriculum

app = Flask(__name__)
app.config.from_object(Config)

db.init_app(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

def seed_admin():
    admin = User.query.filter_by(username='admin').first()
    if not admin:
        admin = User(
            username='admin',
            email='admin@sms.edu',
            role='admin',
            full_name='Principal',
            phone='0000000000'
        )
        admin.set_password('admin123')
        db.session.add(admin)
        db.session.commit()

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'admin':
            flash('Access denied')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

def teacher_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role not in ['admin', 'teacher']:
            flash('Access denied')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        role = request.form.get('role')

        user = User.query.filter_by(username=username).first()

        if user and user.check_password(password) and user.role == role:
            login_user(user)
            flash(f'Welcome back, {user.full_name}!')
            if user.role == 'admin':
                return redirect(url_for('admin_dashboard'))
            elif user.role == 'teacher':
                return redirect(url_for('teacher_dashboard'))
        else:
            student = Student.query.filter_by(admission_no=username).first()
            if student and student.check_password(password):
                session_user = User(
                    id=student.id,
                    username=student.admission_no,
                    role='student',
                    full_name=f"{student.first_name} {student.last_name}"
                )
                login_user(session_user)
                return redirect(url_for('student_dashboard'))
            flash('Invalid credentials')

    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))

# ==================== ADMIN ROUTES ====================

@app.route('/admin/dashboard')
@admin_required
def admin_dashboard():
    total_students = Student.query.count()
    total_teachers = User.query.filter_by(role='teacher').count()
    total_classes = Class.query.count()
    recent_payments = Payment.query.order_by(Payment.payment_date.desc()).limit(5).all()
    return render_template('admin/dashboard.html',
        total_students=total_students,
        total_teachers=total_teachers,
        total_classes=total_classes,
        recent_payments=recent_payments
    )

@app.route('/admin/teachers')
@admin_required
def admin_teachers():
    teachers = User.query.filter_by(role='teacher').all()
    return render_template('admin/teachers.html', teachers=teachers)

@app.route('/admin/teacher/add', methods=['GET', 'POST'])
@admin_required
def add_teacher():
    if request.method == 'POST':
        teacher = User(
            username=request.form['username'],
            email=request.form['email'],
            role='teacher',
            full_name=request.form['full_name'],
            phone=request.form['phone'],
            address=request.form.get('address', '')
        )
        teacher.set_password(request.form['password'])
        db.session.add(teacher)
        db.session.commit()
        flash('Teacher added successfully')
        return redirect(url_for('admin_teachers'))
    return render_template('admin/add_teacher.html')

@app.route('/admin/teacher/edit/<int:id>', methods=['GET', 'POST'])
@admin_required
def edit_teacher(id):
    teacher = User.query.get_or_404(id)
    if request.method == 'POST':
        teacher.full_name = request.form['full_name']
        teacher.email = request.form['email']
        teacher.phone = request.form['phone']
        teacher.address = request.form.get('address', '')
        if request.form.get('password'):
            teacher.set_password(request.form['password'])
        db.session.commit()
        flash('Teacher updated')
        return redirect(url_for('admin_teachers'))
    return render_template('admin/edit_teacher.html', teacher=teacher)

@app.route('/admin/teacher/delete/<int:id>')
@admin_required
def delete_teacher(id):
    teacher = User.query.get_or_404(id)
    db.session.delete(teacher)
    db.session.commit()
    flash('Teacher deleted')
    return redirect(url_for('admin_teachers'))

@app.route('/admin/classes')
@admin_required
def admin_classes():
    classes = Class.query.all()
    teachers = User.query.filter_by(role='teacher').all()
    return render_template('admin/classes.html', classes=classes, teachers=teachers)

@app.route('/admin/class/add', methods=['POST'])
@admin_required
def add_class():
    name = request.form['name']
    section = request.form.get('section', '')
    teacher_id = request.form.get('teacher_id')
    cls = Class(name=name, section=section, teacher_id=teacher_id)
    db.session.add(cls)
    db.session.commit()
    flash('Class added')
    return redirect(url_for('admin_classes'))

@app.route('/admin/class/edit/<int:id>', methods=['POST'])
@admin_required
def edit_class(id):
    cls = Class.query.get_or_404(id)
    cls.name = request.form['name']
    cls.section = request.form.get('section', '')
    cls.teacher_id = request.form.get('teacher_id')
    db.session.commit()
    flash('Class updated')
    return redirect(url_for('admin_classes'))

@app.route('/admin/class/delete/<int:id>')
@admin_required
def delete_class(id):
    cls = Class.query.get_or_404(id)
    db.session.delete(cls)
    db.session.commit()
    flash('Class deleted')
    return redirect(url_for('admin_classes'))

@app.route('/admin/subjects')
@admin_required
def admin_subjects():
    subjects = Subject.query.all()
    classes = Class.query.all()
    teachers = User.query.filter_by(role='teacher').all()
    return render_template('admin/subjects.html', subjects=subjects, classes=classes, teachers=teachers)

@app.route('/admin/subject/add', methods=['POST'])
@admin_required
def add_subject():
    subject = Subject(
        name=request.form['name'],
        code=request.form.get('code', ''),
        class_id=request.form.get('class_id'),
        teacher_id=request.form.get('teacher_id'),
        max_marks=request.form.get('max_marks', 100)
    )
    db.session.add(subject)
    db.session.commit()
    flash('Subject added')
    return redirect(url_for('admin_subjects'))

@app.route('/admin/subject/delete/<int:id>')
@admin_required
def delete_subject(id):
    subject = Subject.query.get_or_404(id)
    db.session.delete(subject)
    db.session.commit()
    flash('Subject deleted')
    return redirect(url_for('admin_subjects'))

@app.route('/admin/students')
@admin_required
def admin_students():
    students = Student.query.all()
    classes = Class.query.all()
    return render_template('admin/students.html', students=students, classes=classes)

@app.route('/admin/student/add', methods=['GET', 'POST'])
@admin_required
def add_student():
    if request.method == 'POST':
        student = Student(
            admission_no=request.form['admission_no'],
            first_name=request.form['first_name'],
            last_name=request.form['last_name'],
            dob=datetime.strptime(request.form['dob'], '%Y-%m-%d') if request.form.get('dob') else None,
            gender=request.form.get('gender'),
            father_name=request.form.get('father_name'),
            mother_name=request.form.get('mother_name'),
            phone=request.form.get('phone'),
            email=request.form.get('email'),
            address=request.form.get('address'),
            class_id=request.form.get('class_id')
        )
        student.set_password(request.form.get('password', 'student123'))
        db.session.add(student)
        db.session.commit()
        flash('Student added successfully')
        return redirect(url_for('admin_students'))
    classes = Class.query.all()
    return render_template('admin/add_student.html', classes=classes)

@app.route('/admin/student/edit/<int:id>', methods=['GET', 'POST'])
@admin_required
def edit_student(id):
    student = Student.query.get_or_404(id)
    if request.method == 'POST':
        student.first_name = request.form['first_name']
        student.last_name = request.form['last_name']
        student.dob = datetime.strptime(request.form['dob'], '%Y-%m-%d') if request.form.get('dob') else student.dob
        student.gender = request.form.get('gender')
        student.father_name = request.form.get('father_name')
        student.mother_name = request.form.get('mother_name')
        student.phone = request.form.get('phone')
        student.email = request.form.get('email')
        student.address = request.form.get('address')
        student.class_id = request.form.get('class_id')
        if request.form.get('password'):
            student.set_password(request.form['password'])
        db.session.commit()
        flash('Student updated')
        return redirect(url_for('admin_students'))
    classes = Class.query.all()
    return render_template('admin/edit_student.html', student=student, classes=classes)

@app.route('/admin/student/delete/<int:id>')
@admin_required
def delete_student(id):
    student = Student.query.get_or_404(id)
    db.session.delete(student)
    db.session.commit()
    flash('Student deleted')
    return redirect(url_for('admin_students'))

@app.route('/admin/student/view/<int:id>')
@admin_required
def view_student(id):
    student = Student.query.get_or_404(id)
    marks = Mark.query.filter_by(student_id=id).all()
    attendance = Attendance.query.filter_by(student_id=id).all()
    payments = Payment.query.filter_by(student_id=id).all()
    return render_template('admin/view_student.html', student=student, marks=marks, attendance=attendance, payments=payments)

@app.route('/admin/attendance', methods=['GET', 'POST'])
@admin_required
def admin_attendance():
    classes = Class.query.all()
    students = []
    cls = None
    if request.method == 'POST':
        if 'mark_attendance' in request.form:
            for key, value in request.form.items():
                if key.startswith('status_'):
                    student_id = int(key.split('_')[1])
                    existing = Attendance.query.filter_by(
                        student_id=student_id,
                        date=date.today()
                    ).first()
                    if existing:
                        existing.status = value
                    else:
                        att = Attendance(
                            student_id=student_id,
                            date=date.today(),
                            status=value,
                            class_id=request.form.get('class_id', type=int)
                        )
                        db.session.add(att)
            db.session.commit()
            flash('Attendance marked')
        else:
            class_id = request.form.get('class_id', type=int)
            cls = Class.query.get(class_id)
            if cls:
                students = Student.query.filter_by(class_id=class_id).all()
    return render_template('admin/attendance.html', classes=classes, students=students, cls=cls)

@app.route('/admin/marks', methods=['GET', 'POST'])
@admin_required
def admin_marks():
    classes = Class.query.all()
    subjects = []
    students = []
    selected_class = None
    selected_subject = None

    if request.method == 'POST':
        selected_class = request.form.get('class_id')
        selected_subject = request.form.get('subject_id')
        exam_type = request.form.get('exam_type', 'Term 1')

        if 'save_marks' in request.form:
            for key, value in request.form.items():
                if key.startswith('marks_'):
                    parts = key.split('_')
                    student_id = int(parts[1])
                    subject_id = int(parts[2])
                    max_marks = request.form.get(f'max_{student_id}_{subject_id}', 100)
                    existing = Mark.query.filter_by(
                        student_id=student_id,
                        subject_id=subject_id,
                        exam_type=exam_type
                    ).first()
                    if existing:
                        existing.marks_obtained = float(value)
                        existing.max_marks = float(max_marks)
                    else:
                        mark = Mark(
                            student_id=student_id,
                            subject_id=subject_id,
                            exam_type=exam_type,
                            marks_obtained=float(value),
                            max_marks=float(max_marks)
                        )
                        db.session.add(mark)
            db.session.commit()
            flash('Marks saved')
        else:
            if selected_class:
                subjects = Subject.query.filter_by(class_id=selected_class).all()
                students = Student.query.filter_by(class_id=selected_class).all()

    return render_template('admin/marks.html', classes=classes, subjects=subjects,
        students=students, selected_class=selected_class, selected_subject=selected_subject)

@app.route('/admin/payments', methods=['GET', 'POST'])
@admin_required
def admin_payments():
    students = Student.query.all()
    payments = Payment.query.order_by(Payment.payment_date.desc()).all()
    if request.method == 'POST':
        student_id = request.form.get('student_id')
        payment = Payment(
            student_id=student_id,
            fee_type=request.form['fee_type'],
            amount=request.form.get('amount', type=float),
            paid_amount=request.form.get('paid_amount', type=float),
            due_date=datetime.strptime(request.form['due_date'], '%Y-%m-%d') if request.form.get('due_date') else None,
            status=request.form.get('status', 'Paid'),
            receipt_no=f"RCP-{datetime.now().strftime('%Y%m%d%H%M%S')}-{student_id}",
            payment_mode=request.form.get('payment_mode', 'Cash'),
            remark=request.form.get('remark', '')
        )
        db.session.add(payment)
        db.session.commit()
        flash('Payment recorded')
        return redirect(url_for('admin_payments'))
    return render_template('admin/payments.html', students=students, payments=payments)

@app.route('/admin/payment/receipt/<int:id>')
@admin_required
def payment_receipt(id):
    payment = Payment.query.get_or_404(id)
    return render_template('admin/payment_receipt.html', payment=payment)

@app.route('/admin/announcements', methods=['GET', 'POST'])
@admin_required
def admin_announcements():
    if request.method == 'POST':
        announcement = Announcement(
            title=request.form['title'],
            content=request.form['content'],
            target=request.form.get('target', 'all'),
            posted_by=current_user.id
        )
        db.session.add(announcement)
        db.session.commit()
        flash('Announcement posted')
        return redirect(url_for('admin_announcements'))
    announcements = Announcement.query.order_by(Announcement.posted_at.desc()).all()
    return render_template('admin/announcements.html', announcements=announcements)

@app.route('/admin/announcement/delete/<int:id>')
@admin_required
def delete_announcement(id):
    ann = Announcement.query.get_or_404(id)
    db.session.delete(ann)
    db.session.commit()
    flash('Announcement deleted')
    return redirect(url_for('admin_announcements'))

@app.route('/admin/curriculum', methods=['GET', 'POST'])
@admin_required
def admin_curriculum():
    if request.method == 'POST':
        file = request.files.get('file')
        filename = None
        if file and file.filename:
            filename = secure_filename(file.filename)
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
        curriculum = Curriculum(
            title=request.form['title'],
            description=request.form.get('description', ''),
            file_path=filename,
            class_id=request.form.get('class_id'),
            uploaded_by=current_user.id
        )
        db.session.add(curriculum)
        db.session.commit()
        flash('Curriculum uploaded')
        return redirect(url_for('admin_curriculum'))
    curricula = Curriculum.query.order_by(Curriculum.uploaded_at.desc()).all()
    classes = Class.query.all()
    return render_template('admin/curriculum.html', curricula=curricula, classes=classes)

@app.route('/admin/principal-message', methods=['GET', 'POST'])
@admin_required
def admin_principal_message():
    if request.method == 'POST':
        message = request.form.get('message', '').strip()
        with open(os.path.join(app.root_path, 'principal_message.txt'), 'w') as f:
            f.write(message)
        flash('Principal message updated')
        return redirect(url_for('admin_principal_message'))
    message = ''
    try:
        with open(os.path.join(app.root_path, 'principal_message.txt'), 'r') as f:
            message = f.read()
    except FileNotFoundError:
        pass
    return render_template('admin/principal_message.html', message=message)

# ==================== TEACHER ROUTES ====================

@app.route('/teacher/dashboard')
@login_required
def teacher_dashboard():
    if current_user.role != 'teacher':
        flash('Access denied')
        return redirect(url_for('login'))
    classes = Class.query.filter_by(teacher_id=current_user.id).all()
    subjects = Subject.query.filter_by(teacher_id=current_user.id).all()
    return render_template('teacher/dashboard.html', classes=classes, subjects=subjects)

@app.route('/teacher/attendance', methods=['GET', 'POST'])
@login_required
def teacher_attendance():
    if current_user.role != 'teacher':
        flash('Access denied')
        return redirect(url_for('login'))
    classes = Class.query.filter_by(teacher_id=current_user.id).all()
    students = []
    cls = None
    if request.method == 'POST':
        if 'mark_attendance' in request.form:
            for key, value in request.form.items():
                if key.startswith('status_'):
                    student_id = int(key.split('_')[1])
                    existing = Attendance.query.filter_by(
                        student_id=student_id,
                        date=date.today()
                    ).first()
                    if existing:
                        existing.status = value
                    else:
                        att = Attendance(
                            student_id=student_id,
                            date=date.today(),
                            status=value,
                            class_id=request.form.get('class_id', type=int)
                        )
                        db.session.add(att)
            db.session.commit()
            flash('Attendance marked')
        else:
            class_id = request.form.get('class_id', type=int)
            cls = Class.query.get(class_id)
            if cls:
                students = Student.query.filter_by(class_id=class_id).all()
    return render_template('teacher/attendance.html', classes=classes, students=students, cls=cls)

@app.route('/teacher/marks', methods=['GET', 'POST'])
@login_required
def teacher_marks():
    if current_user.role != 'teacher':
        flash('Access denied')
        return redirect(url_for('login'))
    subjects = Subject.query.filter_by(teacher_id=current_user.id).all()
    classes = Class.query.all()
    students = []

    if request.method == 'POST':
        selected_subject = request.form.get('subject_id')
        exam_type = request.form.get('exam_type', 'Term 1')

        if 'save_marks' in request.form:
            for key, value in request.form.items():
                if key.startswith('marks_'):
                    parts = key.split('_')
                    student_id = int(parts[1])
                    subject_id = int(parts[2])
                    max_marks = request.form.get(f'max_{student_id}_{subject_id}', 100)
                    existing = Mark.query.filter_by(
                        student_id=student_id,
                        subject_id=subject_id,
                        exam_type=exam_type
                    ).first()
                    if existing:
                        existing.marks_obtained = float(value)
                        existing.max_marks = float(max_marks)
                    else:
                        mark = Mark(
                            student_id=student_id,
                            subject_id=subject_id,
                            exam_type=exam_type,
                            marks_obtained=float(value),
                            max_marks=float(max_marks)
                        )
                        db.session.add(mark)
            db.session.commit()
            flash('Marks saved')
        else:
            if selected_subject:
                sub = Subject.query.get(selected_subject)
                if sub:
                    students = Student.query.filter_by(class_id=sub.class_id).all()

    return render_template('teacher/marks.html', subjects=subjects, classes=classes,
        students=students)

# ==================== STUDENT ROUTES ====================

@app.route('/student/dashboard')
@login_required
def student_dashboard():
    student = Student.query.get(current_user.id)
    if not student:
        flash('Student not found')
        return redirect(url_for('login'))
    marks = Mark.query.filter_by(student_id=student.id).all()
    attendance = Attendance.query.filter_by(student_id=student.id).all()
    payments = Payment.query.filter_by(student_id=student.id).all()
    announcements = Announcement.query.filter_by(target='all', is_active=True).order_by(Announcement.posted_at.desc()).limit(5).all()
    return render_template('student/dashboard.html',
        student=student, marks=marks, attendance=attendance,
        payments=payments, announcements=announcements)

@app.route('/student/marks')
@login_required
def student_marks():
    student = Student.query.get(current_user.id)
    if not student:
        flash('Student not found')
        return redirect(url_for('login'))
    marks = Mark.query.filter_by(student_id=student.id).all()

    subject_totals = {}
    for mark in marks:
        key = mark.subject.name
        if key not in subject_totals:
            subject_totals[key] = {'obtained': 0, 'max': 0, 'count': 0}
        subject_totals[key]['obtained'] += mark.marks_obtained
        subject_totals[key]['max'] += mark.max_marks
        subject_totals[key]['count'] += 1

    total_obtained = sum(v['obtained'] for v in subject_totals.values())
    total_max = sum(v['max'] for v in subject_totals.values())
    percentage = (total_obtained / total_max * 100) if total_max > 0 else 0

    return render_template('student/marks.html',
        student=student, marks=marks, subject_totals=subject_totals,
        total_obtained=total_obtained, total_max=total_max, percentage=percentage)

@app.route('/student/attendance')
@login_required
def student_attendance():
    student = Student.query.get(current_user.id)
    if not student:
        flash('Student not found')
        return redirect(url_for('login'))
    attendance = Attendance.query.filter_by(student_id=student.id).order_by(Attendance.date.desc()).all()
    present = sum(1 for a in attendance if a.status == 'Present')
    absent = sum(1 for a in attendance if a.status == 'Absent')
    return render_template('student/attendance.html',
        student=student, attendance=attendance, present=present, absent=absent)

@app.route('/student/report-card')
@login_required
def student_report_card():
    student = Student.query.get(current_user.id)
    if not student:
        flash('Student not found')
        return redirect(url_for('login'))
    marks = Mark.query.filter_by(student_id=student.id).all()

    subjects_data = {}
    for mark in marks:
        if mark.subject.name not in subjects_data:
            subjects_data[mark.subject.name] = {
                'max_marks': mark.max_marks,
                'marks_obtained': 0,
                'exams': []
            }
        subjects_data[mark.subject.name]['marks_obtained'] += mark.marks_obtained
        subjects_data[mark.subject.name]['exams'].append({
            'exam_type': mark.exam_type,
            'marks_obtained': mark.marks_obtained,
            'max_marks': mark.max_marks,
            'percentage': (mark.marks_obtained / mark.max_marks * 100) if mark.max_marks > 0 else 0
        })

    total_obtained = sum(v['marks_obtained'] for v in subjects_data.values())
    total_max = sum(v['max_marks'] for v in subjects_data.values())
    percentage = (total_obtained / total_max * 100) if total_max > 0 else 0

    attendance = Attendance.query.filter_by(student_id=student.id).all()
    present_count = sum(1 for a in attendance if a.status == 'Present')
    total_days = len(attendance) or 1
    attendance_pct = (present_count / total_days * 100)

    return render_template('student/report_card.html',
        student=student, subjects_data=subjects_data,
        total_obtained=total_obtained, total_max=total_max,
        percentage=percentage, attendance_pct=attendance_pct)

@app.route('/student/payments')
@login_required
def student_payments():
    student = Student.query.get(current_user.id)
    if not student:
        flash('Student not found')
        return redirect(url_for('login'))
    payments = Payment.query.filter_by(student_id=student.id).order_by(Payment.payment_date.desc()).all()
    return render_template('student/payments.html', student=student, payments=payments)

@app.route('/student/payment/receipt/<int:id>')
@login_required
def student_payment_receipt(id):
    payment = Payment.query.get_or_404(id)
    return render_template('student/payment_receipt.html', payment=payment)

@app.route('/student/curriculum')
@login_required
def student_curriculum():
    student = Student.query.get(current_user.id)
    if not student:
        flash('Student not found')
        return redirect(url_for('login'))
    curricula = Curriculum.query.filter_by(class_id=student.class_id).order_by(Curriculum.uploaded_at.desc()).all()
    return render_template('student/curriculum.html', student=student, curricula=curricula)

@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

# ==================== PUBLIC ROUTES ====================

@app.route('/principal-message')
def principal_message():
    message = ''
    try:
        with open(os.path.join(app.root_path, 'principal_message.txt'), 'r') as f:
            message = f.read()
    except FileNotFoundError:
        pass
    try:
        principal = User.query.filter_by(role='admin').first()
    except:
        principal = None
    return render_template('principal_message.html', message=message, principal=principal)

@app.route('/announcements')
def view_announcements():
    announcements = Announcement.query.filter_by(is_active=True).order_by(Announcement.posted_at.desc()).all()
    return render_template('announcements.html', announcements=announcements)

@app.route('/about')
def about():
    return render_template('about.html')

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        seed_admin()
    app.run(host='0.0.0.0', port=5000, debug=True)
