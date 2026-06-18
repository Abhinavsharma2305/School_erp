from flask import Flask, render_template, request, flash, session, redirect, url_for
from flask_mysqldb import MySQL
from werkzeug.security import check_password_hash, generate_password_hash
from config import Config
from datetime import date
import requests
import csv
from flask import Response
import csv
from werkzeug.security import generate_password_hash
import io
import csv
from io import StringIO
from flask import Response

app = Flask(__name__)

# Load configuration
app.config.from_object(Config)

# Initialize MySQL
mysql = MySQL(app)


@app.route('/', methods=['GET', 'POST'])
def login():

    if request.method == 'POST':

        username = request.form['username']
        password = request.form['password']

        cursor = mysql.connection.cursor()

        cursor.execute("""
            SELECT
                user_id,
                username,
                password,
                role
            FROM users
            WHERE username = %s
        """, (username,))

        user = cursor.fetchone()

        cursor.close()

        if user:

            stored_password = user[2]

            is_valid = False

            # Hashed Password
            if stored_password.startswith('scrypt:'):

                try:

                    is_valid = check_password_hash(
                        stored_password,
                        password
                    )

                except Exception:

                    is_valid = False

            # Plain Password
            else:

                is_valid = (
                    stored_password == password
                )

            if is_valid:

                session['user_id'] = user[0]
                session['username'] = user[1]
                session['role'] = user[3]

                if user[3] == 'admin':

                    return redirect(
                        url_for('admin_profile')
                    )

                elif user[3] == 'teacher':

                    return redirect(
                        url_for('teacher_profile')
                    )

                elif user[3] == 'student':

                    return redirect(
                        url_for('student_profile')
                    )

            else:

                flash("Invalid Password")

        else:

            flash("Username not found")

    return render_template('login.html')
@app.route('/admin/profile')
def admin_profile():

    if 'user_id' not in session:
        return redirect(url_for('login'))

    if session['role'] != 'admin':
        return render_template('403.html')

    return render_template(
        'admin/profile.html',
        username=session['username']
    )


@app.route('/admin/add_student', methods=['GET', 'POST'])
def add_student():

    if 'user_id' not in session:
        return redirect(url_for('login'))

    if session['role'] != 'admin':
        return render_template('403.html')

    if request.method == 'POST':

        full_name = request.form['full_name']
        email = request.form['email']
        phone = request.form['phone']
        class_name = request.form['class_name']
        section = request.form['section']
        address = request.form['address']
        username = request.form['username']
        password = request.form['password']

        cursor = mysql.connection.cursor()

        # Check username exists
        cursor.execute(
            "SELECT * FROM users WHERE username=%s",
            (username,)
        )

        existing_user = cursor.fetchone()

        if existing_user:

            flash("Username already exists!")

            cursor.close()

            return render_template('admin/add_student.html')

        # Insert into users table
        hashed_password = generate_password_hash(password)

        cursor.execute(
            """
            INSERT INTO users(username, password, role, status)
            VALUES(%s, %s, %s, %s)
            """,
            (
                username,
                hashed_password,
                'student',
                'active'
            )
        )

        mysql.connection.commit()

        user_id = cursor.lastrowid

        # Insert into students table
        cursor.execute(
            """
            INSERT INTO students(
                user_id,
                full_name,
                email,
                phone,
                address,
                class_name,
                section
            )
            VALUES(%s,%s,%s,%s,%s,%s,%s)
            """,
            (
                user_id,
                full_name,
                email,
                phone,
                address,
                class_name,
                section
            )
        )

        mysql.connection.commit()

        cursor.close()

        flash("Student added successfully!")

    return render_template('admin/add_student.html')

@app.route('/admin/view_students', methods=['GET', 'POST'])
def view_students():

    if 'user_id' not in session:
        return redirect(url_for('login'))

    if session['role'] != 'admin':
        return render_template('403.html')

    students = []

    if request.method == 'POST':

        class_name = request.form['class_name']
        section = request.form['section']

        cursor = mysql.connection.cursor()

        cursor.execute(
            """
            SELECT
                student_id,
                full_name,
                phone,
                email
            FROM students
            WHERE class_name = %s
            AND section = %s
            ORDER BY full_name
            """,
            (class_name, section)
        )

        students = cursor.fetchall()

        cursor.close()

    return render_template(
        'admin/view_students.html',
        students=students
    )

@app.route('/admin/add_teacher', methods=['GET', 'POST'])
def add_teacher():

    if 'user_id' not in session:
        return redirect(url_for('login'))

    if session['role'] != 'admin':
        return render_template('403.html')

    if request.method == 'POST':

        full_name = request.form['full_name']
        email = request.form['email']
        phone = request.form['phone']
        department = request.form['department']
        username = request.form['username']
        password = request.form['password']

        cursor = mysql.connection.cursor()

        # Check username exists
        cursor.execute(
            "SELECT * FROM users WHERE username=%s",
            (username,)
        )

        existing_user = cursor.fetchone()

        if existing_user:

            flash("Username already exists!")

            cursor.close()

            return render_template('admin/add_teacher.html')

        # Insert into users
        hashed_password = generate_password_hash(password)

        cursor.execute(
            """
            INSERT INTO users(username, password, role, status)
            VALUES(%s, %s, %s, %s)
            """,
            (
                username,
                hashed_password,
                'teacher',
                'active'
            )
        )

        mysql.connection.commit()

        user_id = cursor.lastrowid

        # Insert into teachers
        cursor.execute(
            """
            INSERT INTO teachers(
                user_id,
                full_name,
                email,
                phone,
                department
            )
            VALUES(%s,%s,%s,%s,%s)
            """,
            (
                user_id,
                full_name,
                email,
                phone,
                department
            )
        )

        mysql.connection.commit()

        cursor.close()

        flash("Teacher added successfully!")

    return render_template('admin/add_teacher.html')

@app.route('/admin/view_teachers', methods=['GET', 'POST'])
def view_teachers():

    if 'user_id' not in session:
        return redirect(url_for('login'))

    if session['role'] != 'admin':
        return render_template('403.html')

    teachers = []

    if request.method == 'POST':

        department = request.form['department']

        cursor = mysql.connection.cursor()

        cursor.execute(
            """
            SELECT
                teacher_id,
                full_name,
                phone,
                email
            FROM teachers
            WHERE department = %s
            ORDER BY full_name
            """,
            (department,)
        )

        teachers = cursor.fetchall()

        cursor.close()

    return render_template(
        'admin/view_teachers.html',
        teachers=teachers
    )

@app.route('/admin/add_subject', methods=['GET', 'POST'])
def add_subject():

    if 'user_id' not in session:
        return redirect(url_for('login'))

    if session['role'] != 'admin':
        return render_template('403.html')

    if request.method == 'POST':

        subject_name = request.form['subject_name']
        class_name = request.form['class_name']

        cursor = mysql.connection.cursor()

        # Check duplicate subject for same class
        cursor.execute(
            """
            SELECT *
            FROM subjects
            WHERE subject_name=%s
            AND class_name=%s
            """,
            (subject_name, class_name)
        )

        existing_subject = cursor.fetchone()

        if existing_subject:

            flash("Subject already exists for this class!")

            cursor.close()

            return render_template('admin/add_subject.html')

        cursor.execute(
            """
            INSERT INTO subjects(subject_name, class_name)
            VALUES(%s, %s)
            """,
            (subject_name, class_name)
        )

        mysql.connection.commit()

        cursor.close()

        flash("Subject added successfully!")

    return render_template('admin/add_subject.html')
@app.route('/admin/view_subjects', methods=['GET', 'POST'])
def admin_view_subjects():

    if 'user_id' not in session:
        return redirect(url_for('login'))

    if session['role'] != 'admin':
        return render_template('403.html')

    cursor = mysql.connection.cursor()

    if request.method == 'POST':

        class_name = request.form['class_name']

        cursor.execute("""
            SELECT subject_id,
                   subject_name,
                   class_name
            FROM subjects
            WHERE class_name = %s
            ORDER BY subject_name
        """, (class_name,))

    else:

        cursor.execute("""
            SELECT subject_id,
                   subject_name,
                   class_name
            FROM subjects
            ORDER BY class_name, subject_name
        """)

    subjects = cursor.fetchall()

    cursor.close()

    return render_template(
        'admin/view_subjects.html',
        subjects=subjects
    )

@app.route('/admin/add_timetable', methods=['GET', 'POST'])
def add_timetable():

    if 'user_id' not in session:
        return redirect(url_for('login'))

    if session['role'] != 'admin':
        return render_template('403.html')

    cursor = mysql.connection.cursor()

    # Load subjects
    cursor.execute("""
        SELECT
            subject_id,
            subject_name,
            class_name
        FROM subjects
        ORDER BY class_name, subject_name
    """)

    subjects = cursor.fetchall()

    # Load teachers
    cursor.execute("""
        SELECT
            teacher_id,
            full_name
        FROM teachers
        ORDER BY full_name
    """)

    teachers = cursor.fetchall()

    if request.method == 'POST':

        class_name = request.form['class_name']
        section = request.form['section']
        subject_id = request.form['subject_id']
        teacher_id = request.form['teacher_id']
        day_of_week = request.form['day']
        start_time = request.form['start_time']
        end_time = request.form['end_time']

        # Teacher Conflict Check
        cursor.execute("""
            SELECT timetable_id
            FROM timetable
            WHERE teacher_id = %s
            AND day_of_week = %s
            AND (
                    (%s BETWEEN start_time AND end_time)
                    OR
                    (%s BETWEEN start_time AND end_time)
                    OR
                    (start_time BETWEEN %s AND %s)
                )
        """, (
            teacher_id,
            day_of_week,
            start_time,
            end_time,
            start_time,
            end_time
        ))

        teacher_conflict = cursor.fetchone()

        # Class Conflict Check
        cursor.execute("""
            SELECT timetable_id
            FROM timetable
            WHERE class_name = %s
            AND section = %s
            AND day_of_week = %s
            AND (
                    (%s BETWEEN start_time AND end_time)
                    OR
                    (%s BETWEEN start_time AND end_time)
                    OR
                    (start_time BETWEEN %s AND %s)
                )
        """, (
            class_name,
            section,
            day_of_week,
            start_time,
            end_time,
            start_time,
            end_time
        ))

        class_conflict = cursor.fetchone()

        if teacher_conflict:

            flash(
                "Teacher is already assigned during this time slot.",
                "danger"
            )

        elif class_conflict:

            flash(
                "This class already has a timetable entry during this time slot.",
                "danger"
            )

        else:

            cursor.execute("""
                INSERT INTO timetable
                (
                    class_name,
                    section,
                    subject_id,
                    teacher_id,
                    day_of_week,
                    start_time,
                    end_time
                )
                VALUES
                (%s,%s,%s,%s,%s,%s,%s)
            """, (
                class_name,
                section,
                subject_id,
                teacher_id,
                day_of_week,
                start_time,
                end_time
            ))

            mysql.connection.commit()

            flash(
                "Timetable added successfully!",
                "success"
            )

        return redirect(
            url_for('add_timetable')
        )

    cursor.close()

    return render_template(
        'admin/add_timetable.html',
        subjects=subjects,
        teachers=teachers
    )
@app.route('/admin/view_timetable', methods=['GET', 'POST'])
def view_timetable():

    if 'user_id' not in session:
        return redirect(url_for('login'))

    if session['role'] != 'admin':
        return render_template('403.html')

    timetable = []

    if request.method == 'POST':

        class_name = request.form['class_name']
        section = request.form['section']

        cursor = mysql.connection.cursor()

        cursor.execute("""
            SELECT
                t.day_of_week,
                s.subject_name,
                te.full_name,
                t.start_time,
                t.end_time
            FROM timetable t
            JOIN subjects s
                ON t.subject_id = s.subject_id
            JOIN teachers te
                ON t.teacher_id = te.teacher_id
            WHERE
                t.class_name = %s
                AND t.section = %s
            ORDER BY
                FIELD(
                    t.day_of_week,
                    'Monday',
                    'Tuesday',
                    'Wednesday',
                    'Thursday',
                    'Friday',
                    'Saturday'
                ),
                t.start_time
        """,
        (
            class_name,
            section
        ))

        timetable = cursor.fetchall()

        cursor.close()

    return render_template(
        'admin/view_timetable.html',
        timetable=timetable
    )

@app.route('/admin/add_exam', methods=['GET', 'POST'])
def add_exam():

    if 'user_id' not in session:
        return redirect(url_for('login'))

    if session['role'] != 'admin':
        return render_template('403.html')

    if request.method == 'POST':

        exam_name = request.form['exam_name']

        cursor = mysql.connection.cursor()

        cursor.execute("""
            SELECT *
            FROM exams
            WHERE exam_name = %s
        """, (exam_name,))

        existing_exam = cursor.fetchone()

        if existing_exam:

            flash("Exam already exists!")

        else:

            cursor.execute("""
                INSERT INTO exams(exam_name)
                VALUES(%s)
            """, (exam_name,))

            mysql.connection.commit()

            flash("Exam added successfully!")

        cursor.close()

    return render_template('admin/add_exam.html')

@app.route('/admin/view_exam')
def view_exam():

    if 'user_id' not in session:
        return redirect(url_for('login'))

    if session['role'] != 'admin':
        return render_template('403.html')

    cursor = mysql.connection.cursor()

    cursor.execute("""
        SELECT exam_id, exam_name
        FROM exams
        ORDER BY exam_id
    """)

    exams = cursor.fetchall()

    cursor.close()

    return render_template(
        'admin/view_exam.html',
        exams=exams
    )

@app.route('/teacher/profile')
def teacher_profile():

    if 'user_id' not in session:
        return redirect(url_for('login'))

    if session['role'] != 'teacher':
        return render_template('403.html')

    cursor = mysql.connection.cursor()

    cursor.execute("""
        SELECT
            t.full_name,
            t.email,
            t.phone,
            t.department,
            u.username
        FROM teachers t
        JOIN users u
            ON t.user_id = u.user_id
        WHERE u.user_id = %s
    """,
    (session['user_id'],))

    teacher = cursor.fetchone()

    cursor.close()

    return render_template(
        'teacher/profile.html',
        teacher=teacher
    )

@app.route('/teacher/view_timetable')
def teacher_view_timetable():

    if 'user_id' not in session:
        return redirect(url_for('login'))

    if session['role'] != 'teacher':
        return render_template('403.html')

    cursor = mysql.connection.cursor()

    cursor.execute("""
        SELECT teacher_id
        FROM teachers
        WHERE user_id = %s
    """, (session['user_id'],))

    teacher = cursor.fetchone()

    teacher_id = teacher[0]

    cursor.execute("""
        SELECT
            t.day_of_week,
            t.class_name,
            t.section,
            s.subject_name,
            t.start_time,
            t.end_time
        FROM timetable t
        JOIN subjects s
            ON t.subject_id = s.subject_id
        WHERE t.teacher_id = %s
        ORDER BY
            FIELD(
                t.day_of_week,
                'Monday',
                'Tuesday',
                'Wednesday',
                'Thursday',
                'Friday',
                'Saturday'
            ),
            t.start_time
    """, (teacher_id,))

    timetable = cursor.fetchall()

    cursor.close()

    return render_template(
        'teacher/view_timetable.html',
        timetable=timetable
    )


@app.route('/teacher/view_subjects')
def teacher_view_subjects():

    if 'user_id' not in session:
        return redirect(url_for('login'))

    if session['role'] != 'teacher':
        return render_template('403.html')

    cursor = mysql.connection.cursor()

    cursor.execute("""
        SELECT teacher_id
        FROM teachers
        WHERE user_id = %s
    """, (session['user_id'],))

    teacher = cursor.fetchone()

    teacher_id = teacher[0]

    cursor.execute("""
        SELECT DISTINCT
            s.subject_name,
            t.class_name,
            t.section
        FROM timetable t
        JOIN subjects s
            ON t.subject_id = s.subject_id
        WHERE t.teacher_id = %s
        ORDER BY
            s.subject_name,
            t.class_name,
            t.section
    """, (teacher_id,))

    subjects = cursor.fetchall()

    cursor.close()

    return render_template(
        'teacher/view_subjects.html',
        subjects=subjects
    )


@app.route('/teacher/view_students', methods=['GET', 'POST'])
def teacher_view_students():

    if 'user_id' not in session:
        return redirect(url_for('login'))

    if session['role'] != 'teacher':
        return render_template('403.html')

    cursor = mysql.connection.cursor()

    # Get teacher_id
    cursor.execute("""
        SELECT teacher_id
        FROM teachers
        WHERE user_id = %s
    """, (session['user_id'],))

    teacher = cursor.fetchone()

    teacher_id = teacher[0]

    # Get teacher's assigned classes
    cursor.execute("""
        SELECT DISTINCT
            class_name,
            section
        FROM timetable
        WHERE teacher_id = %s
        ORDER BY class_name, section
    """, (teacher_id,))

    assigned_classes = cursor.fetchall()

    students = []

    if request.method == 'POST':

        class_name = request.form['class_name']
        section = request.form['section']

        cursor.execute("""
            SELECT
                student_id,
                full_name,
                phone,
                email
            FROM students
            WHERE class_name = %s
            AND section = %s
            ORDER BY full_name
        """, (class_name, section))

        students = cursor.fetchall()

    cursor.close()

    return render_template(
        'teacher/view_students.html',
        assigned_classes=assigned_classes,
        students=students
    )

from datetime import date


@app.route('/teacher/attendance', methods=['GET', 'POST'])
def mark_attendance():

    if 'user_id' not in session:
        return redirect(url_for('login'))

    if session['role'] != 'teacher':
        return render_template('403.html')

    cursor = mysql.connection.cursor()

    # Get teacher_id
    cursor.execute("""
        SELECT teacher_id
        FROM teachers
        WHERE user_id = %s
    """, (session['user_id'],))

    teacher = cursor.fetchone()

    teacher_id = teacher[0]

    # Get teacher assigned classes and subjects
    cursor.execute("""
        SELECT DISTINCT
            t.class_name,
            t.section,
            s.subject_id,
            s.subject_name
        FROM timetable t
        JOIN subjects s
            ON t.subject_id = s.subject_id
        WHERE t.teacher_id = %s
        ORDER BY
            t.class_name,
            t.section,
            s.subject_name
    """, (teacher_id,))

    assignments = cursor.fetchall()

    students = []

    if request.method == 'POST':

        # Load Students
        if 'load_students' in request.form:

            class_name = request.form['class_name']
            section = request.form['section']
            subject_id = request.form['subject_id']

            cursor.execute("""
                SELECT
                    student_id,
                    full_name
                FROM students
                WHERE class_name = %s
                AND section = %s
                ORDER BY full_name
            """, (class_name, section))

            students = cursor.fetchall()

            return render_template(
                'teacher/attendance.html',
                assignments=assignments,
                students=students,
                selected_class=class_name,
                selected_section=section,
                selected_subject=subject_id
            )

        # Save Attendance
        elif 'save_attendance' in request.form:

            class_name = request.form['class_name']
            section = request.form['section']
            subject_id = request.form['subject_id']

            today = date.today()

            student_ids = request.form.getlist('student_id')

            for student_id in student_ids:

                status = request.form.get(
                    f'status_{student_id}'
                )

                try:

                    cursor.execute("""
                        INSERT INTO attendance
                        (
                            student_id,
                            teacher_id,
                            subject_id,
                            class_name,
                            section,
                            attendance_date,
                            status
                        )
                        VALUES
                        (
                            %s,
                            %s,
                            %s,
                            %s,
                            %s,
                            %s,
                            %s
                        )
                    """,
                    (
                        student_id,
                        teacher_id,
                        subject_id,
                        class_name,
                        section,
                        today,
                        status
                    ))

                except Exception:
                    pass

            mysql.connection.commit()

            flash(
                "Attendance saved successfully!"
            )

    cursor.close()

    return render_template(
        'teacher/attendance.html',
        assignments=assignments,
        students=students
    )

@app.route('/teacher/add_marks', methods=['GET', 'POST'])
def add_marks():

    if 'user_id' not in session:
        return redirect(url_for('login'))

    if session['role'] != 'teacher':
        return render_template('403.html')

    cursor = mysql.connection.cursor()

    # Get teacher_id
    cursor.execute("""
        SELECT teacher_id
        FROM teachers
        WHERE user_id = %s
    """, (session['user_id'],))

    teacher = cursor.fetchone()

    teacher_id = teacher[0]

    # Load assignments from timetable
    cursor.execute("""
        SELECT DISTINCT
            t.class_name,
            t.section,
            t.subject_id,
            s.subject_name
        FROM timetable t
        JOIN subjects s
            ON t.subject_id = s.subject_id
        WHERE t.teacher_id = %s
    """, (teacher_id,))

    assignments = cursor.fetchall()

    # Load exams
    cursor.execute("""
        SELECT
            exam_id,
            exam_name,
            maximum_marks
        FROM exams
    """)

    exams = cursor.fetchall()

    students = []
    selected_exam = None
    selected_assignment = None
    selected_exam_id = None

    if request.method == 'POST':

        action = request.form.get('action', 'load')

        assignment = request.form['assignment']
        exam_id = request.form['exam_id']

        selected_assignment = assignment
        selected_exam_id = exam_id

        class_name, section, subject_id = assignment.split('|')

        # Save Marks
        if action == 'save':

            cursor.execute("""
                SELECT maximum_marks
                FROM exams
                WHERE exam_id = %s
            """, (exam_id,))

            maximum_marks = cursor.fetchone()[0]

            cursor.execute("""
                SELECT student_id
                FROM students
                WHERE class_name = %s
                  AND section = %s
            """, (class_name, section))

            student_ids = cursor.fetchall()

            for student in student_ids:

                student_id = student[0]

                marks = float(
                    request.form[f'marks_{student_id}']
                )

                if marks < 0 or marks > maximum_marks:

                    flash(
                        f'Invalid marks for Student ID {student_id}'
                    )

                    continue

                cursor.execute("""
                    SELECT mark_id
                    FROM marks
                    WHERE student_id = %s
                      AND subject_id = %s
                      AND exam_id = %s
                """, (
                    student_id,
                    subject_id,
                    exam_id
                ))

                existing = cursor.fetchone()

                if existing:

                    cursor.execute("""
                        UPDATE marks
                        SET marks = %s
                        WHERE mark_id = %s
                    """, (
                        marks,
                        existing[0]
                    ))

                else:

                    cursor.execute("""
                        INSERT INTO marks
                        (
                            student_id,
                            teacher_id,
                            subject_id,
                            class_name,
                            section,
                            exam_id,
                            marks
                        )
                        VALUES
                        (%s,%s,%s,%s,%s,%s,%s)
                    """, (
                        student_id,
                        teacher_id,
                        subject_id,
                        class_name,
                        section,
                        exam_id,
                        marks
                    ))

            mysql.connection.commit()

            flash("Marks saved successfully!")

        # Get exam details
        cursor.execute("""
            SELECT
                exam_name,
                maximum_marks
            FROM exams
            WHERE exam_id = %s
        """, (exam_id,))

        selected_exam = cursor.fetchone()

        # Load students with existing marks
        cursor.execute("""
            SELECT
                s.student_id,
                s.full_name,
                m.marks
            FROM students s

            LEFT JOIN marks m
                ON s.student_id = m.student_id
               AND m.subject_id = %s
               AND m.exam_id = %s

            WHERE s.class_name = %s
              AND s.section = %s

            ORDER BY s.full_name
        """, (
            subject_id,
            exam_id,
            class_name,
            section
        ))

        students = cursor.fetchall()

    cursor.close()

    return render_template(
        'teacher/marks.html',
        assignments=assignments,
        exams=exams,
        students=students,
        selected_exam=selected_exam,
        selected_assignment=selected_assignment,
        selected_exam_id=selected_exam_id
    )
@app.route('/student/profile')
def student_profile():

    # Check if user is logged in
    if 'user_id' not in session:
        return redirect(url_for('login'))

    # Check if logged in user is a student
    if session['role'] != 'student':
        return render_template('403.html')

    cursor = mysql.connection.cursor()

    # Get student details using logged in user's ID
    cursor.execute("""
        SELECT
            full_name,
            email,
            phone,
            address,
            class_name,
            section
        FROM students
        WHERE user_id = %s
    """, (session['user_id'],))

    student = cursor.fetchone()

    cursor.close()

    return render_template(
        'student/profile.html',
        student=student
    )

@app.route('/student/view_subjects')
def student_view_subjects():

    if 'user_id' not in session:
        return redirect(url_for('login'))

    if session['role'] != 'student':
        return render_template('403.html')

    cursor = mysql.connection.cursor()

    # Get student's class
    cursor.execute("""
        SELECT class_name
        FROM students
        WHERE user_id = %s
    """, (session['user_id'],))

    student = cursor.fetchone()

    class_name = student[0]

    # Get subjects of that class
    cursor.execute("""
        SELECT
            subject_id,
            subject_name
        FROM subjects
        WHERE class_name = %s
        ORDER BY subject_name
    """, (class_name,))

    subjects = cursor.fetchall()

    cursor.close()

    return render_template(
        'student/subjects.html',
        subjects=subjects,
        class_name=class_name
    )

@app.route('/student/teachers')
def student_view_teachers():

    if 'user_id' not in session:
        return redirect(url_for('login'))

    if session['role'] != 'student':
        return render_template('403.html')

    cursor = mysql.connection.cursor()

    # Get student's class and section
    cursor.execute("""
        SELECT class_name, section
        FROM students
        WHERE user_id = %s
    """, (session['user_id'],))

    student = cursor.fetchone()

    class_name = student[0]
    section = student[1]

    # Get teachers assigned to that class and section
    cursor.execute("""
        SELECT DISTINCT
            t.full_name,
            t.department,
            s.subject_name
        FROM timetable tt
        JOIN teachers t
            ON tt.teacher_id = t.teacher_id
        JOIN subjects s
            ON tt.subject_id = s.subject_id
        WHERE
            tt.class_name = %s
            AND tt.section = %s
        ORDER BY
            t.full_name
    """, (class_name, section))

    teachers = cursor.fetchall()

    cursor.close()

    return render_template(
        'student/teachers.html',
        teachers=teachers,
        class_name=class_name,
        section=section
    )

@app.route('/student/view_timetable')
def student_view_timetable():

    if 'user_id' not in session:
        return redirect(url_for('login'))

    if session['role'] != 'student':
        return render_template('403.html')

    cursor = mysql.connection.cursor()

    # Get student's class and section
    cursor.execute("""
        SELECT class_name, section
        FROM students
        WHERE user_id = %s
    """, (session['user_id'],))

    student = cursor.fetchone()

    class_name = student[0]
    section = student[1]

    # Get timetable
    cursor.execute("""
        SELECT
            t.day_of_week,
            s.subject_name,
            te.full_name,
            t.start_time,
            t.end_time
        FROM timetable t
        JOIN subjects s
            ON t.subject_id = s.subject_id
        JOIN teachers te
            ON t.teacher_id = te.teacher_id
        WHERE
            t.class_name = %s
            AND t.section = %s
        ORDER BY
            FIELD(
                t.day_of_week,
                'Monday',
                'Tuesday',
                'Wednesday',
                'Thursday',
                'Friday',
                'Saturday'
            ),
            t.start_time
    """, (class_name, section))

    timetable = cursor.fetchall()

    cursor.close()

    return render_template(
        'student/timetable.html',
        timetable=timetable,
        class_name=class_name,
        section=section
    )

@app.route('/student/view_marks', methods=['GET', 'POST'])
def student_view_marks():

    if 'user_id' not in session:
        return redirect(url_for('login'))

    if session['role'] != 'student':
        return render_template('403.html')

    cursor = mysql.connection.cursor()

    # Get student_id
    cursor.execute("""
        SELECT student_id
        FROM students
        WHERE user_id = %s
    """, (session['user_id'],))

    student = cursor.fetchone()

    student_id = student[0]

    # Load exams
    cursor.execute("""
        SELECT exam_id,
               exam_name
        FROM exams
    """)

    exams = cursor.fetchall()

    marks = []
    selected_exam = None
    total_obtained = 0
    total_maximum = 0

    if request.method == 'POST':

        exam_id = request.form['exam_id']

        selected_exam = exam_id

        cursor.execute("""
            SELECT
                s.subject_name,
                m.marks,
                e.maximum_marks
            FROM marks m

            JOIN subjects s
                ON m.subject_id = s.subject_id

            JOIN exams e
                ON m.exam_id = e.exam_id

            WHERE m.student_id = %s
              AND m.exam_id = %s

            ORDER BY s.subject_name
        """, (student_id, exam_id))

        marks = cursor.fetchall()

        for row in marks:

            total_obtained += float(row[1])
            total_maximum += float(row[2])

    cursor.close()

    return render_template(
        'student/marks.html',
        exams=exams,
        marks=marks,
        selected_exam=selected_exam,
        total_obtained=total_obtained,
        total_maximum=total_maximum
    )

@app.route('/student/view_attendance')
def student_view_attendance():

    if 'user_id' not in session:
        return redirect(url_for('login'))

    if session['role'] != 'student':
        return render_template('403.html')

    cursor = mysql.connection.cursor()

    cursor.execute("""
        SELECT student_id
        FROM students
        WHERE user_id = %s
    """, (session['user_id'],))

    student = cursor.fetchone()

    student_id = student[0]

    cursor.execute("""
        SELECT
            a.attendance_date,
            s.subject_name,
            a.status
        FROM attendance a
        JOIN subjects s
            ON a.subject_id = s.subject_id
        WHERE a.student_id = %s
        ORDER BY a.attendance_date DESC
    """, (student_id,))

    attendance = cursor.fetchall()

    cursor.close()

    return render_template(
        'student/attendance.html',
        attendance_records=attendance
    )

@app.route('/logout')
def logout():

    session.clear()

    response = redirect(url_for('login'))

    response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '0'

    return response

@app.route('/admin/export_students', methods=['GET', 'POST'])
def export_students():

    if 'user_id' not in session:
        return redirect(url_for('login'))

    if session['role'] != 'admin':
        return render_template('403.html')

    cursor = mysql.connection.cursor()

    if request.method == 'POST':

        class_name = request.form['class_name']
        section = request.form['section']

        cursor.execute("""
            SELECT
                student_id,
                full_name,
                email,
                phone,
                class_name,
                section
            FROM students
            WHERE class_name = %s
              AND section = %s
            ORDER BY full_name
        """, (class_name, section))

        students = cursor.fetchall()

        cursor.close()

        output = StringIO()

        writer = csv.writer(output)

        writer.writerow([
            'Student ID',
            'Full Name',
            'Email',
            'Phone',
            'Class',
            'Section'
        ])

        for student in students:
            writer.writerow(student)

        response = Response(
            output.getvalue(),
            mimetype='text/csv'
        )

        response.headers[
            'Content-Disposition'
        ] = (
            f'attachment; filename=students_{class_name}_{section}.csv'
        )

        return response

    cursor.execute("""
        SELECT DISTINCT class_name
        FROM students
        ORDER BY class_name
    """)

    classes = cursor.fetchall()

    cursor.close()

    return render_template(
        'admin/export_students.html',
        classes=classes
    )

@app.route('/admin/import_students', methods=['GET', 'POST'])
def import_students():

    if 'user_id' not in session:
        return redirect(url_for('login'))

    if session['role'] != 'admin':
        return render_template('403.html')

    if request.method == 'POST':

        file = request.files['csv_file']

        if file.filename == '':

            flash('Please select a CSV file.', 'danger')

            return redirect(url_for('import_students'))

        if not file.filename.endswith('.csv'):

            flash('Only CSV files are allowed.', 'danger')

            return redirect(url_for('import_students'))

        stream = io.StringIO(
            file.stream.read().decode("UTF-8"),
            newline=None
        )

        csv_input = csv.DictReader(stream)

        cursor = mysql.connection.cursor()

        imported = 0
        skipped = 0

        for row in csv_input:

            username = row['username'].strip()
            password = row['password'].strip()
            full_name = row['full_name'].strip()
            email = row['email'].strip()
            phone = row['phone'].strip()
            address = row['address'].strip()
            class_name = row['class_name'].strip()
            section = row['section'].strip()

            # Check duplicate username
            cursor.execute("""
                SELECT user_id
                FROM users
                WHERE username = %s
            """, (username,))

            existing_user = cursor.fetchone()

            if existing_user:

                skipped += 1
                continue

            hashed_password = generate_password_hash(password)

            # Insert user
            cursor.execute("""
                INSERT INTO users
                (
                    username,
                    password,
                    role
                )
                VALUES
                (%s, %s, %s)
            """, (
                username,
                hashed_password,
                'student'
            ))

            user_id = cursor.lastrowid

            # Insert student
            cursor.execute("""
                INSERT INTO students
                (
                    user_id,
                    full_name,
                    email,
                    phone,
                    address,
                    class_name,
                    section
                )
                VALUES
                (%s,%s,%s,%s,%s,%s,%s)
            """, (
                user_id,
                full_name,
                email,
                phone,
                address,
                class_name,
                section
            ))

            imported += 1

        mysql.connection.commit()

        cursor.close()

        flash(
            f'{imported} students imported successfully. '
            f'{skipped} skipped.',
            'success'
        )

        return redirect(url_for('import_students'))

    return render_template(
        'admin/import_students.html'
    )


@app.route('/admin/export_teachers', methods=['GET', 'POST'])
def export_teachers():

    if 'user_id' not in session:
        return redirect(url_for('login'))

    if session['role'] != 'admin':
        return render_template('403.html')

    cursor = mysql.connection.cursor()

    if request.method == 'POST':

        department = request.form['department']

        cursor.execute("""
            SELECT
                teacher_id,
                full_name,
                email,
                phone,
                department
            FROM teachers
            WHERE department = %s
            ORDER BY full_name
        """, (department,))

        teachers = cursor.fetchall()

        cursor.close()

        output = io.StringIO()

        writer = csv.writer(output)

        writer.writerow([
            'Teacher ID',
            'Full Name',
            'Email',
            'Phone',
            'Department'
        ])

        writer.writerows(teachers)

        response = Response(
            output.getvalue(),
            mimetype='text/csv'
        )

        response.headers[
            'Content-Disposition'
        ] = (
            f'attachment; '
            f'filename=teachers_{department}.csv'
        )

        return response

    cursor.execute("""
        SELECT DISTINCT department
        FROM teachers
        ORDER BY department
    """)

    departments = cursor.fetchall()

    cursor.close()

    return render_template(
        'admin/export_teachers.html',
        departments=departments
    )

@app.route('/admin/import_teachers', methods=['GET', 'POST'])
def import_teachers():

    if 'user_id' not in session:
        return redirect(url_for('login'))

    if session['role'] != 'admin':
        return render_template('403.html')

    if request.method == 'POST':

        file = request.files['csv_file']

        if file.filename == '':

            flash('Please select a CSV file.', 'danger')

            return redirect(url_for('import_teachers'))

        if not file.filename.endswith('.csv'):

            flash('Only CSV files are allowed.', 'danger')

            return redirect(url_for('import_teachers'))

        stream = io.StringIO(
            file.stream.read().decode("UTF-8"),
            newline=None
        )

        csv_input = csv.DictReader(stream)

        cursor = mysql.connection.cursor()

        imported = 0
        skipped = 0

        for row in csv_input:

            username = row['username'].strip()
            password = row['password'].strip()
            full_name = row['full_name'].strip()
            email = row['email'].strip()
            phone = row['phone'].strip()
            department = row['department'].strip()

            # Check duplicate username
            cursor.execute("""
                SELECT user_id
                FROM users
                WHERE username = %s
            """, (username,))

            existing_user = cursor.fetchone()

            if existing_user:

                skipped += 1
                continue

            hashed_password = generate_password_hash(password)

            # Insert into users table
            cursor.execute("""
                INSERT INTO users
                (
                    username,
                    password,
                    role
                )
                VALUES
                (%s, %s, %s)
            """, (
                username,
                hashed_password,
                'teacher'
            ))

            user_id = cursor.lastrowid

            # Insert into teachers table
            cursor.execute("""
                INSERT INTO teachers
                (
                    user_id,
                    full_name,
                    email,
                    phone,
                    department
                )
                VALUES
                (%s, %s, %s, %s, %s)
            """, (
                user_id,
                full_name,
                email,
                phone,
                department
            ))

            imported += 1

        mysql.connection.commit()

        cursor.close()

        flash(
            f'{imported} teachers imported successfully. '
            f'{skipped} skipped.',
            'success'
        )

        return redirect(url_for('import_teachers'))

    return render_template(
        'admin/import_teachers.html'
    )

@app.route('/admin/export_subjects', methods=['GET', 'POST'])
def export_subjects():

    if 'user_id' not in session:
        return redirect(url_for('login'))

    if session['role'] != 'admin':
        return render_template('403.html')

    cursor = mysql.connection.cursor()

    if request.method == 'POST':

        class_name = request.form['class_name']

        cursor.execute("""
            SELECT
                subject_id,
                subject_name,
                class_name
            FROM subjects
            WHERE class_name = %s
            ORDER BY subject_name
        """, (class_name,))

        subjects = cursor.fetchall()

        output = io.StringIO()

        writer = csv.writer(output)

        writer.writerow([
            'Subject ID',
            'Subject Name',
            'Class'
        ])

        writer.writerows(subjects)

        response = Response(
            output.getvalue(),
            mimetype='text/csv'
        )

        response.headers[
            'Content-Disposition'
        ] = (
            f'attachment; '
            f'filename=subjects_class_{class_name}.csv'
        )

        cursor.close()

        return response

    cursor.execute("""
        SELECT DISTINCT class_name
        FROM subjects
        ORDER BY class_name
    """)

    classes = cursor.fetchall()

    cursor.close()

    return render_template(
        'admin/export_subjects.html',
        classes=classes
    )

@app.route('/admin/import_subjects', methods=['GET', 'POST'])
def import_subjects():

    if 'user_id' not in session:
        return redirect(url_for('login'))

    if session['role'] != 'admin':
        return render_template('403.html')

    if request.method == 'POST':

        file = request.files['csv_file']

        if file.filename == '':

            flash('Please select a CSV file.', 'danger')

            return redirect(url_for('import_subjects'))

        stream = io.StringIO(
            file.stream.read().decode("UTF-8"),
            newline=None
        )

        csv_input = csv.DictReader(stream)

        cursor = mysql.connection.cursor()

        imported = 0
        skipped = 0

        for row in csv_input:

            subject_name = row['subject_name'].strip()
            class_name = row['class_name'].strip()

            cursor.execute("""
                SELECT subject_id
                FROM subjects
                WHERE subject_name = %s
                  AND class_name = %s
            """, (
                subject_name,
                class_name
            ))

            existing = cursor.fetchone()

            if existing:

                skipped += 1
                continue

            cursor.execute("""
                INSERT INTO subjects
                (
                    subject_name,
                    class_name
                )
                VALUES
                (%s, %s)
            """, (
                subject_name,
                class_name
            ))

            imported += 1

        mysql.connection.commit()

        cursor.close()

        flash(
            f'{imported} subjects imported successfully. '
            f'{skipped} skipped.',
            'success'
        )

        return redirect(
            url_for('import_subjects')
        )

    return render_template(
        'admin/import_subjects.html'
    )

@app.route('/admin/export_timetable', methods=['GET', 'POST'])
def export_timetable():

    if 'user_id' not in session:
        return redirect(url_for('login'))

    if session['role'] != 'admin':
        return render_template('403.html')

    cursor = mysql.connection.cursor()

    if request.method == 'POST':

        class_name = request.form['class_name']
        section = request.form['section']

        cursor.execute("""
            SELECT
                t.day_of_week,
                t.start_time,
                t.end_time,
                s.subject_name,
                tr.full_name
            FROM timetable t
            JOIN subjects s
                ON t.subject_id = s.subject_id
            JOIN teachers tr
                ON t.teacher_id = tr.teacher_id
            WHERE t.class_name = %s
              AND t.section = %s
            ORDER BY
                FIELD(
                    t.day_of_week,
                    'Monday',
                    'Tuesday',
                    'Wednesday',
                    'Thursday',
                    'Friday',
                    'Saturday'
                ),
                t.start_time
        """, (class_name, section))

        timetable = cursor.fetchall()

        output = io.StringIO()

        writer = csv.writer(output)

        writer.writerow([
            'Day',
            'Start Time',
            'End Time',
            'Subject',
            'Teacher'
        ])

        writer.writerows(timetable)

        response = Response(
            output.getvalue(),
            mimetype='text/csv'
        )

        response.headers[
            'Content-Disposition'
        ] = (
            f'attachment; '
            f'filename=timetable_{class_name}_{section}.csv'
        )

        cursor.close()

        return response

    cursor.execute("""
        SELECT DISTINCT
            class_name,
            section
        FROM timetable
        ORDER BY class_name, section
    """)

    classes = cursor.fetchall()

    cursor.close()

    return render_template(
        'admin/export_timetable.html',
        classes=classes
    )

@app.route('/admin/import_timetable', methods=['GET', 'POST'])
def import_timetable():

    if 'user_id' not in session:
        return redirect(url_for('login'))

    if session['role'] != 'admin':
        return render_template('403.html')

    if request.method == 'POST':

        file = request.files['csv_file']

        if file.filename == '':

            flash('Please select a CSV file.', 'danger')

            return redirect(url_for('import_timetable'))

        if not file.filename.endswith('.csv'):

            flash('Only CSV files are allowed.', 'danger')

            return redirect(url_for('import_timetable'))

        stream = io.StringIO(
            file.stream.read().decode("UTF-8"),
            newline=None
        )

        csv_input = csv.DictReader(stream)

        cursor = mysql.connection.cursor()

        imported = 0
        skipped = 0

        for row in csv_input:

            class_name = row['class_name'].strip()
            section = row['section'].strip()
            subject_name = row['subject_name'].strip()
            teacher_name = row['teacher_name'].strip()
            day = row['day'].strip()
            start_time = row['start_time'].strip()
            end_time = row['end_time'].strip()

            # Subject lookup
            cursor.execute("""
                SELECT subject_id
                FROM subjects
                WHERE subject_name = %s
                  AND class_name = %s
            """, (
                subject_name,
                class_name
            ))

            subject = cursor.fetchone()

            if not subject:

                skipped += 1
                continue

            subject_id = subject[0]

            # Teacher lookup
            cursor.execute("""
                SELECT teacher_id
                FROM teachers
                WHERE full_name = %s
            """, (teacher_name,))

            teacher = cursor.fetchone()

            if not teacher:

                skipped += 1
                continue

            teacher_id = teacher[0]

            # Teacher conflict
            cursor.execute("""
                SELECT timetable_id
                FROM timetable
                WHERE teacher_id = %s
                  AND day = %s
                  AND (
                        (%s < end_time)
                        AND
                        (%s > start_time)
                      )
            """, (
                teacher_id,
                day,
                start_time,
                end_time
            ))

            if cursor.fetchone():

                skipped += 1
                continue

            # Class conflict
            cursor.execute("""
                SELECT timetable_id
                FROM timetable
                WHERE class_name = %s
                  AND section = %s
                  AND day = %s
                  AND (
                        (%s < end_time)
                        AND
                        (%s > start_time)
                      )
            """, (
                class_name,
                section,
                day,
                start_time,
                end_time
            ))

            if cursor.fetchone():

                skipped += 1
                continue

            # Insert timetable
            cursor.execute("""
                INSERT INTO timetable
                (
                    class_name,
                    section,
                    subject_id,
                    teacher_id,
                    day,
                    start_time,
                    end_time
                )
                VALUES
                (%s,%s,%s,%s,%s,%s,%s)
            """, (
                class_name,
                section,
                subject_id,
                teacher_id,
                day,
                start_time,
                end_time
            ))

            imported += 1

        mysql.connection.commit()

        cursor.close()

        flash(
            f'{imported} timetable records imported successfully. '
            f'{skipped} skipped.',
            'success'
        )

        return redirect(
            url_for('import_timetable')
        )

    return render_template(
        'admin/import_timetable.html'
    )

@app.route('/admin/export_marks', methods=['GET', 'POST'])
def export_marks():

    if 'user_id' not in session:
        return redirect(url_for('login'))

    if session['role'] != 'admin':
        return render_template('403.html')

    cursor = mysql.connection.cursor()

    if request.method == 'POST':

        class_name = request.form['class_name']
        section = request.form['section']
        exam_id = request.form['exam_id']

        cursor.execute("""
            SELECT
                st.full_name,
                sub.subject_name,
                e.exam_name,
                m.marks,
                e.maximum_marks
            FROM marks m
            JOIN students st
                ON m.student_id = st.student_id
            JOIN subjects sub
                ON m.subject_id = sub.subject_id
            JOIN exams e
                ON m.exam_id = e.exam_id
            WHERE st.class_name = %s
              AND st.section = %s
              AND m.exam_id = %s
            ORDER BY st.full_name, sub.subject_name
        """, (
            class_name,
            section,
            exam_id
        ))

        marks = cursor.fetchall()

        output = io.StringIO()

        writer = csv.writer(output)

        writer.writerow([
            'Student Name',
            'Subject',
            'Exam',
            'Marks Obtained',
            'Maximum Marks'
        ])

        writer.writerows(marks)

        response = Response(
            output.getvalue(),
            mimetype='text/csv'
        )

        response.headers[
            'Content-Disposition'
        ] = (
            f'attachment; '
            f'filename=marks_{class_name}_{section}.csv'
        )

        cursor.close()

        return response

    cursor.execute("""
        SELECT DISTINCT class_name
        FROM students
        ORDER BY class_name
    """)

    classes = cursor.fetchall()

    cursor.execute("""
        SELECT exam_id,
               exam_name
        FROM exams
    """)

    exams = cursor.fetchall()

    cursor.close()

    return render_template(
        'admin/export_marks.html',
        classes=classes,
        exams=exams
    )

@app.route('/admin/import_marks', methods=['GET', 'POST'])
def import_marks():

    if 'user_id' not in session:
        return redirect(url_for('login'))

    if session['role'] != 'admin':
        return render_template('403.html')

    if request.method == 'POST':

        file = request.files['csv_file']

        stream = io.StringIO(
            file.stream.read().decode("UTF-8"),
            newline=None
        )

        csv_input = csv.DictReader(stream)

        cursor = mysql.connection.cursor()

        imported = 0
        skipped = 0

        for row in csv_input:

            student_name = row['student_name'].strip()
            subject_name = row['subject_name'].strip()
            exam_name = row['exam_name'].strip()

            marks_obtained = int(
                row['marks_obtained']
            )

            # Student
            cursor.execute("""
                SELECT student_id
                FROM students
                WHERE full_name = %s
            """, (student_name,))

            student = cursor.fetchone()

            if not student:

                skipped += 1
                continue

            student_id = student[0]

            # Subject
            cursor.execute("""
                SELECT subject_id
                FROM subjects
                WHERE subject_name = %s
            """, (subject_name,))

            subject = cursor.fetchone()

            if not subject:

                skipped += 1
                continue

            subject_id = subject[0]

            # Exam
            cursor.execute("""
                SELECT exam_id,
                       maximum_marks
                FROM exams
                WHERE exam_name = %s
            """, (exam_name,))

            exam = cursor.fetchone()

            if not exam:

                skipped += 1
                continue

            exam_id = exam[0]
            maximum_marks = exam[1]

            # Validation
            if marks_obtained > maximum_marks:

                skipped += 1
                continue

            # Prevent duplicates
            cursor.execute("""
                SELECT mark_id
                FROM marks
                WHERE student_id = %s
                  AND subject_id = %s
                  AND exam_id = %s
            """, (
                student_id,
                subject_id,
                exam_id
            ))

            if cursor.fetchone():

                skipped += 1
                continue

            # Insert
            cursor.execute("""
                INSERT INTO marks
                (
                    student_id,
                    subject_id,
                    exam_id,
                    marks_obtained
                )
                VALUES
                (%s,%s,%s,%s)
            """, (
                student_id,
                subject_id,
                exam_id,
                marks_obtained
            ))

            imported += 1

        mysql.connection.commit()

        cursor.close()

        flash(
            f'{imported} marks imported successfully. '
            f'{skipped} skipped.',
            'success'
        )

        return redirect(
            url_for('import_marks')
        )

    return render_template(
        'admin/import_marks.html'
    )
if __name__ == '__main__':
    app.run(debug=True)