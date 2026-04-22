from dotenv import load_dotenv
load_dotenv()
import os, cv2, numpy as np, base64, json, time
from flask import Flask, render_template, request, redirect, url_for, session, jsonify
from flask_mysqldb import MySQL
from functools import wraps
from datetime import datetime, date
from utils.encryption import encrypt_data, decrypt_data, hash_password, verify_password
from utils.face_recognition import FaceRecognitionEngine
from utils.liveness import LivenessDetector
from utils.mfa import generate_otp, send_otp_email, is_otp_valid

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'smartattend-secret-2026')
app.config['MYSQL_HOST'] = os.environ.get('MYSQL_HOST', 'localhost')
app.config['MYSQL_USER'] = os.environ.get('MYSQL_USER', 'root')
app.config['MYSQL_PASSWORD'] = os.environ.get('MYSQL_PASSWORD', '')
app.config['MYSQL_DB'] = os.environ.get('MYSQL_DB', 'smart_attendance')
app.config['MYSQL_CURSORCLASS'] = 'DictCursor'

mysql = MySQL(app)
face_engine = FaceRecognitionEngine()
liveness_detector = LivenessDetector()

def log_audit(action, details='', user_id=None, username=None):
    try:
        cur = mysql.connection.cursor()
        uid = user_id or session.get('user_id')
        uname = username or session.get('username', 'unknown')
        ip = request.remote_addr
        cur.execute("INSERT INTO audit_log (user_id, username, action, details, ip_address) VALUES (%s,%s,%s,%s,%s)",
                    (uid, uname, action, details, ip))
        mysql.connection.commit()
        cur.close()
    except:
        pass

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        if session.get('role') != 'admin':
            return jsonify({'error': 'Admin access required'}), 403
        return f(*args, **kwargs)
    return decorated

@app.route('/')
def index():
    if 'user_id' in session:
        if session.get('role') == 'admin':
            return redirect(url_for('admin_dashboard'))
        return redirect(url_for('student_dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        cur = mysql.connection.cursor()
        cur.execute("SELECT * FROM users WHERE username = %s", (username,))
        user = cur.fetchone()
        cur.close()
        if user and verify_password(password, user['password_hash']):
            if user.get('mfa_enabled') and user.get('email'):
                otp = generate_otp()
                session['mfa_pending_user_id'] = user['id']
                session['mfa_otp'] = otp
                session['mfa_otp_time'] = time.time()
                session['mfa_username'] = user['username']
                session['mfa_role'] = user['role']
                session['mfa_full_name'] = decrypt_data(user['full_name_enc'])
                send_otp_email(user['email'], otp, decrypt_data(user['full_name_enc']))
                log_audit('MFA_LOGIN_ATTEMPT', 'OTP sent', user['id'], user['username'])
                return redirect(url_for('mfa_verify'))
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['role'] = user['role']
            session['full_name'] = decrypt_data(user['full_name_enc'])
            log_audit('LOGIN_SUCCESS', f'Role: {user["role"]}', user['id'], user['username'])
            if user['role'] == 'admin':
                return redirect(url_for('admin_dashboard'))
            return redirect(url_for('student_dashboard'))
        log_audit('LOGIN_FAILED', 'Invalid credentials', username=username)
        return render_template('login.html', error='Invalid credentials')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    reason = request.args.get('reason', '')
    if reason == 'timeout':
        return redirect(url_for('login') + '?msg=timeout')
    return redirect(url_for('login'))

@app.route('/mfa-verify', methods=['GET', 'POST'])
def mfa_verify():
    if 'mfa_pending_user_id' not in session:
        return redirect(url_for('login'))
    if request.method == 'POST':
        entered = request.form.get('otp', '').strip()
        if is_otp_valid(session.get('mfa_otp'), session.get('mfa_otp_time'), entered):
            session['user_id'] = session.pop('mfa_pending_user_id')
            session['username'] = session.pop('mfa_username')
            session['role'] = session.pop('mfa_role')
            session['full_name'] = session.pop('mfa_full_name')
            session.pop('mfa_otp', None)
            session.pop('mfa_otp_time', None)
            log_audit('MFA_LOGIN_SUCCESS', 'OTP verified')
            if session['role'] == 'admin':
                return redirect(url_for('admin_dashboard'))
            return redirect(url_for('student_dashboard'))
        return render_template('mfa_verify.html', error='Invalid or expired OTP.')
    return render_template('mfa_verify.html')

@app.route('/mfa-resend')
def mfa_resend():
    if 'mfa_pending_user_id' not in session:
        return redirect(url_for('login'))
    cur = mysql.connection.cursor()
    cur.execute("SELECT email, full_name_enc FROM users WHERE id=%s", (session['mfa_pending_user_id'],))
    user = cur.fetchone()
    cur.close()
    if user:
        otp = generate_otp()
        session['mfa_otp'] = otp
        session['mfa_otp_time'] = time.time()
        send_otp_email(user['email'], otp, decrypt_data(user['full_name_enc']))
    return redirect(url_for('mfa_verify'))

@app.route('/admin')
@admin_required
def admin_dashboard():
    cur = mysql.connection.cursor()
    cur.execute("SELECT COUNT(*) as total FROM users WHERE role='student'")
    total_students = cur.fetchone()['total']
    today = date.today().isoformat()
    cur.execute("SELECT COUNT(DISTINCT student_id) as present FROM attendance WHERE date=%s AND status='present'", (today,))
    present_today = cur.fetchone()['present']
    cur.execute("SELECT COUNT(*) as total FROM attendance WHERE date=%s", (today,))
    total_today = cur.fetchone()['total']
    cur.execute("""
        SELECT u.username, u.reg_number, a.time_in, a.status
        FROM attendance a JOIN users u ON a.student_id = u.id
        WHERE a.date = %s ORDER BY a.time_in DESC LIMIT 10
    """, (today,))
    recent_attendance = cur.fetchall()
    cur.execute("""
        SELECT a.date, COUNT(DISTINCT a.student_id) as count
        FROM attendance a WHERE a.date >= DATE_SUB(CURDATE(), INTERVAL 7 DAY)
        GROUP BY a.date ORDER BY a.date
    """)
    weekly_data = cur.fetchall()
    cur.execute("SELECT COUNT(*) as cnt FROM audit_log WHERE action='LOGIN_FAILED' AND DATE(created_at)=CURDATE()")
    failed_logins_today = cur.fetchone()['cnt']
    cur.execute("SELECT COUNT(*) as cnt FROM audit_log WHERE action='PASSWORD_CHANGED' AND DATE(created_at)=CURDATE()")
    password_changes_today = cur.fetchone()['cnt']
    cur.execute("SELECT COUNT(*) as cnt FROM audit_log WHERE action='MFA_LOGIN_ATTEMPT' AND DATE(created_at)=CURDATE()")
    mfa_attempts_today = cur.fetchone()['cnt']
    cur.close()
    attendance_rate = round((present_today / total_students * 100) if total_students > 0 else 0, 1)
    return render_template('admin_dashboard.html',
        total_students=total_students, present_today=present_today,
        attendance_rate=attendance_rate, recent_attendance=recent_attendance,
        weekly_data=json.dumps([{'date': str(r['date']), 'count': r['count']} for r in weekly_data]),
        failed_logins_today=failed_logins_today,
        password_changes_today=password_changes_today,
        mfa_attempts_today=mfa_attempts_today)

@app.route('/admin/students')
@admin_required
def admin_students():
    cur = mysql.connection.cursor()
    cur.execute("""
        SELECT u.id, u.username, u.reg_number, u.full_name_enc, u.face_registered,
               COUNT(a.id) as total_attendance
        FROM users u LEFT JOIN attendance a ON u.id = a.student_id
        WHERE u.role = 'student' GROUP BY u.id ORDER BY u.username
    """)
    students_raw = cur.fetchall()
    cur.close()
    students = [{'id': s['id'], 'username': s['username'], 'reg_number': s['reg_number'],
        'full_name': decrypt_data(s['full_name_enc']), 'face_registered': s['face_registered'],
        'total_attendance': s['total_attendance']} for s in students_raw]
    return render_template('admin_students.html', students=students)

@app.route('/admin/students/add', methods=['POST'])
@admin_required
def add_student():
    data = request.get_json()
    username = data.get('username', '').strip()
    full_name = data.get('full_name', '').strip()
    reg_number = data.get('reg_number', '').strip()
    password = data.get('password', '')
    if not all([username, full_name, reg_number, password]):
        return jsonify({'success': False, 'error': 'All fields required'})
    cur = mysql.connection.cursor()
    cur.execute("SELECT id FROM users WHERE username=%s OR reg_number=%s", (username, reg_number))
    if cur.fetchone():
        cur.close()
        return jsonify({'success': False, 'error': 'Username or registration number already exists'})
    cur.execute("""INSERT INTO users (username, password_hash, full_name_enc, reg_number, role, face_registered)
        VALUES (%s, %s, %s, %s, 'student', FALSE)""",
        (username, hash_password(password), encrypt_data(full_name), reg_number))
    mysql.connection.commit()
    cur.close()
    return jsonify({'success': True})

@app.route('/admin/students/delete/<int:student_id>', methods=['DELETE'])
@admin_required
def delete_student(student_id):
    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM attendance WHERE student_id=%s", (student_id,))
    cur.execute("DELETE FROM users WHERE id=%s AND role='student'", (student_id,))
    mysql.connection.commit()
    cur.close()
    face_file = os.path.join('static/uploads', f'face_{student_id}.npy')
    if os.path.exists(face_file):
        os.remove(face_file)
    return jsonify({'success': True})

@app.route('/admin/attendance')
@admin_required
def admin_attendance():
    date_filter = request.args.get('date', date.today().isoformat())
    cur = mysql.connection.cursor()
    cur.execute("""
        SELECT u.username, u.reg_number, u.full_name_enc, a.time_in, a.status, a.confidence
        FROM attendance a JOIN users u ON a.student_id = u.id
        WHERE a.date = %s ORDER BY a.time_in DESC
    """, (date_filter,))
    records_raw = cur.fetchall()
    cur.close()
    records = [{'username': r['username'], 'reg_number': r['reg_number'],
        'full_name': decrypt_data(r['full_name_enc']), 'time_in': str(r['time_in']),
        'status': r['status'], 'confidence': r['confidence']} for r in records_raw]
    return render_template('admin_attendance.html', records=records, date_filter=date_filter)

@app.route('/admin/recognize')
@admin_required
def admin_recognize_page():
    return render_template('admin_recognize.html')

@app.route('/api/admin/recognize', methods=['POST'])
@admin_required
def admin_recognize():
    data = request.get_json()
    img_b64 = data.get('image', '')
    if not img_b64:
        return jsonify({'success': False, 'error': 'No image'})
    img_data = base64.b64decode(img_b64.split(',')[1])
    nparr = np.frombuffer(img_data, np.uint8)
    frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    is_live, _ = liveness_detector.check(frame)
    if not is_live:
        return jsonify({'success': False, 'error': 'Liveness check failed'})
    live_embedding = face_engine.get_embedding(frame)
    if live_embedding is None:
        return jsonify({'success': False, 'error': 'No face detected'})
    cur = mysql.connection.cursor()
    cur.execute("SELECT id, username, reg_number, full_name_enc FROM users WHERE role='student' AND face_registered=TRUE")
    students = cur.fetchall()
    best_match = None
    best_confidence = 0.0
    for student in students:
        face_file = os.path.join('static/uploads', f'face_{student["id"]}.npy')
        if not os.path.exists(face_file):
            continue
        reg_emb = np.load(face_file)
        conf = face_engine.compare_embeddings(live_embedding, reg_emb)
        if conf > best_confidence:
            best_confidence = conf
            best_match = student
    if best_match is None or best_confidence < 0.75:
        cur.close()
        return jsonify({'success': False, 'error': 'No matching student found'})
    today = date.today().isoformat()
    cur.execute("SELECT id FROM attendance WHERE student_id=%s AND date=%s", (best_match['id'], today))
    already_marked = cur.fetchone()
    if not already_marked:
        now = datetime.now().time()
        cur.execute("""INSERT INTO attendance (student_id, date, time_in, status, confidence)
            VALUES (%s, %s, %s, 'present', %s)""",
            (best_match['id'], today, now, round(best_confidence * 100, 2)))
        mysql.connection.commit()
    cur.close()
    return jsonify({'success': True, 'name': decrypt_data(best_match['full_name_enc']),
        'reg_number': best_match['reg_number'], 'confidence': f'{best_confidence:.0%}',
        'already_marked': bool(already_marked)})

@app.route('/student')
@login_required
def student_dashboard():
    if session.get('role') == 'admin':
        return redirect(url_for('admin_dashboard'))
    cur = mysql.connection.cursor()
    cur.execute("""SELECT date, time_in, status, confidence FROM attendance
        WHERE student_id = %s ORDER BY date DESC, time_in DESC LIMIT 30""", (session['user_id'],))
    records = cur.fetchall()
    cur.execute("SELECT face_registered, reg_number FROM users WHERE id=%s", (session['user_id'],))
    user = cur.fetchone()
    cur.execute("""SELECT COUNT(*) as cnt FROM attendance
        WHERE student_id=%s AND MONTH(date)=MONTH(CURDATE()) AND YEAR(date)=YEAR(CURDATE())""",
        (session['user_id'],))
    this_month = cur.fetchone()['cnt']
    cur.close()
    total = len(records)
    present = sum(1 for r in records if r['status'] == 'present')
    rate = round((present / total * 100) if total > 0 else 0, 1)
    return render_template('student_dashboard.html',
        records=records, total=total, present=present,
        rate=rate, face_registered=user['face_registered'],
        reg_number=user['reg_number'], this_month=this_month)

@app.route('/register-face')
@login_required
def register_face_page():
    cur = mysql.connection.cursor()
    cur.execute("SELECT face_registered FROM users WHERE id=%s", (session['user_id'],))
    user = cur.fetchone()
    cur.close()
    return render_template('register_face.html', face_registered=user['face_registered'])

@app.route('/api/register-face', methods=['POST'])
@login_required
def register_face():
    data = request.get_json()
    images_b64 = data.get('images', [])
    profile_photo_b64 = data.get('profile_photo', '')
    if len(images_b64) < 5:
        return jsonify({'success': False, 'error': 'Please capture at least 5 images'})
    embeddings = []
    for img_b64 in images_b64:
        img_data = base64.b64decode(img_b64.split(',')[1])
        nparr = np.frombuffer(img_data, np.uint8)
        frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        emb = face_engine.get_embedding(frame)
        if emb is not None:
            embeddings.append(emb)
    if len(embeddings) < 3:
        return jsonify({'success': False, 'error': 'Could not detect face clearly. Try better lighting.'})
    mean_embedding = np.mean(embeddings, axis=0)
    save_path = os.path.join('static/uploads', f'face_{session["user_id"]}.npy')
    np.save(save_path, mean_embedding)
    # Save profile photo
    if profile_photo_b64:
        try:
            photo_data = base64.b64decode(profile_photo_b64.split(',')[1])
            photo_path = os.path.join('static/uploads', f'photo_{session["user_id"]}.jpg')
            with open(photo_path, 'wb') as f:
                f.write(photo_data)
        except:
            pass
    cur = mysql.connection.cursor()
    cur.execute("UPDATE users SET face_registered=TRUE WHERE id=%s", (session['user_id'],))
    mysql.connection.commit()
    cur.close()
    return jsonify({'success': True, 'message': 'Face registered successfully!'})

@app.route('/mark-attendance')
@login_required
def mark_attendance_page():
    return render_template('mark_attendance.html')

@app.route('/api/mark-attendance', methods=['POST'])
@login_required
def mark_attendance():
    data = request.get_json()
    img_b64 = data.get('image', '')
    if not img_b64:
        return jsonify({'success': False, 'error': 'No image provided'})
    img_data = base64.b64decode(img_b64.split(',')[1])
    nparr = np.frombuffer(img_data, np.uint8)
    frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    is_live, _ = liveness_detector.check(frame)
    if not is_live:
        return jsonify({'success': False, 'error': 'Liveness check failed. Use a live face.'})
    live_embedding = face_engine.get_embedding(frame)
    if live_embedding is None:
        return jsonify({'success': False, 'error': 'No face detected.'})
    face_file = os.path.join('static/uploads', f'face_{session["user_id"]}.npy')
    if not os.path.exists(face_file):
        return jsonify({'success': False, 'error': 'Face not registered yet.'})
    registered_embedding = np.load(face_file)
    confidence = face_engine.compare_embeddings(live_embedding, registered_embedding)
    if confidence < 0.75:
        return jsonify({'success': False, 'error': f'Face not recognized ({confidence:.0%}). Try again.'})
    today = date.today().isoformat()
    cur = mysql.connection.cursor()
    cur.execute("SELECT id FROM attendance WHERE student_id=%s AND date=%s", (session['user_id'], today))
    if cur.fetchone():
        cur.close()
        return jsonify({'success': False, 'error': 'Attendance already marked for today.'})
    now = datetime.now().time()
    cur.execute("""INSERT INTO attendance (student_id, date, time_in, status, confidence)
        VALUES (%s, %s, %s, 'present', %s)""",
        (session['user_id'], today, now, round(confidence * 100, 2)))
    mysql.connection.commit()
    cur.close()
    return jsonify({'success': True, 'message': 'Attendance marked!',
        'confidence': f'{confidence:.0%}', 'time': datetime.now().strftime('%H:%M:%S')})

@app.route('/settings')
@login_required
def settings():
    cur = mysql.connection.cursor()
    cur.execute("SELECT email, mfa_enabled FROM users WHERE id=%s", (session['user_id'],))
    user = cur.fetchone()
    cur.close()
    return render_template('settings.html',
        email=user.get('email', '') or '',
        mfa_enabled=bool(user.get('mfa_enabled', False)))

@app.route('/api/settings/update', methods=['POST'])
@login_required
def update_settings():
    data = request.get_json()
    email = data.get('email', '').strip()
    mfa_enabled = data.get('mfa_enabled', False)
    if mfa_enabled and not email:
        return jsonify({'success': False, 'error': 'Email required to enable MFA'})
    cur = mysql.connection.cursor()
    cur.execute("UPDATE users SET email=%s, mfa_enabled=%s WHERE id=%s",
                (email, mfa_enabled, session['user_id']))
    mysql.connection.commit()
    cur.close()
    return jsonify({'success': True})

@app.route('/api/settings/test-otp', methods=['POST'])
@login_required
def test_otp():
    cur = mysql.connection.cursor()
    cur.execute("SELECT email FROM users WHERE id=%s", (session['user_id'],))
    user = cur.fetchone()
    cur.close()
    if not user or not user.get('email'):
        return jsonify({'success': False, 'error': 'No email set'})
    otp = generate_otp()
    send_otp_email(user['email'], otp, session['full_name'])
    return jsonify({'success': True, 'message': 'OTP sent! Check terminal.'})

@app.route('/change-password', methods=['GET', 'POST'])
@login_required
def change_password():
    if request.method == 'POST':
        current = request.form.get('current_password', '')
        new_pass = request.form.get('new_password', '')
        confirm = request.form.get('confirm_password', '')
        cur = mysql.connection.cursor()
        cur.execute("SELECT password_hash FROM users WHERE id=%s", (session['user_id'],))
        user = cur.fetchone()
        if not verify_password(current, user['password_hash']):
            cur.close()
            return render_template('change_password.html', error='Current password is incorrect')
        if len(new_pass) < 6:
            cur.close()
            return render_template('change_password.html', error='New password must be at least 6 characters')
        if new_pass != confirm:
            cur.close()
            return render_template('change_password.html', error='Passwords do not match')
        cur.execute("UPDATE users SET password_hash=%s WHERE id=%s", (hash_password(new_pass), session['user_id']))
        mysql.connection.commit()
        cur.close()
        log_audit('PASSWORD_CHANGED', 'Password updated successfully')
        return render_template('change_password.html', success='Password changed successfully!')
    return render_template('change_password.html')

@app.route('/admin/audit-log')
@admin_required
def audit_log():
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM audit_log ORDER BY created_at DESC LIMIT 200")
    logs = cur.fetchall()
    cur.close()
    return render_template('audit_log.html', logs=logs)

@app.route('/timetable')
@login_required
def timetable():
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM timetable ORDER BY FIELD(day,'Monday','Tuesday','Wednesday','Thursday','Friday'), period")
    rows = cur.fetchall()
    cur.close()
    days = ['Monday','Tuesday','Wednesday','Thursday','Friday']
    timetable_data = {day: [] for day in days}
    for row in rows:
        timetable_data[row['day']].append(row)
    today = datetime.now().strftime('%A')
    return render_template('timetable.html', timetable_data=timetable_data, days=days, today=today)

@app.route('/admin/timetable')
@admin_required
def admin_timetable():
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM timetable ORDER BY FIELD(day,'Monday','Tuesday','Wednesday','Thursday','Friday'), period")
    rows = cur.fetchall()
    cur.close()
    days = ['Monday','Tuesday','Wednesday','Thursday','Friday']
    timetable_data = {day: [] for day in days}
    for row in rows:
        timetable_data[row['day']].append(row)
    today = datetime.now().strftime('%A')
    return render_template('admin_timetable.html', timetable_data=timetable_data, days=days, today=today)

@app.route('/api/timetable/add', methods=['POST'])
@admin_required
def add_timetable_slot():
    data = request.get_json()
    cur = mysql.connection.cursor()
    cur.execute("""INSERT INTO timetable (day, period, time_start, time_end, subject, teacher, room)
        VALUES (%s,%s,%s,%s,%s,%s,%s)""",
        (data['day'], data['period'], data['time_start'], data['time_end'],
         data['subject'], data['teacher'], data['room']))
    mysql.connection.commit()
    cur.close()
    return jsonify({'success': True})

@app.route('/api/timetable/delete/<int:slot_id>', methods=['DELETE'])
@admin_required
def delete_timetable_slot(slot_id):
    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM timetable WHERE id=%s", (slot_id,))
    mysql.connection.commit()
    cur.close()
    return jsonify({'success': True})

@app.route('/mark-subject-attendance', methods=['GET'])
@login_required
def mark_subject_attendance_page():
    if session.get('role') == 'admin':
        return redirect(url_for('admin_dashboard'))
    cur = mysql.connection.cursor()
    today = datetime.now().strftime('%A')
    today_date = date.today().isoformat()
    cur.execute("""SELECT t.*,
        CASE WHEN sa.id IS NOT NULL THEN 1 ELSE 0 END as marked
        FROM timetable t
        LEFT JOIN subject_attendance sa ON sa.timetable_id=t.id
        AND sa.student_id=%s AND sa.date=%s
        WHERE t.day=%s
        ORDER BY t.period""", (session['user_id'], today_date, today))
    periods = cur.fetchall()
    cur.close()
    return render_template('mark_subject_attendance.html', periods=periods, today=today, today_date=today_date)

@app.route('/api/mark-subject-attendance', methods=['POST'])
@login_required
def mark_subject_attendance():
    data = request.get_json()
    timetable_id = data.get('timetable_id')
    img_b64 = data.get('image', '')
    if not img_b64:
        return jsonify({'success': False, 'error': 'No image provided'})
    today_date = date.today().isoformat()
    cur = mysql.connection.cursor()
    cur.execute("SELECT id FROM subject_attendance WHERE student_id=%s AND timetable_id=%s AND date=%s",
                (session['user_id'], timetable_id, today_date))
    if cur.fetchone():
        cur.close()
        return jsonify({'success': False, 'error': 'Already marked for this period'})
    img_data = base64.b64decode(img_b64.split(',')[1])
    nparr = np.frombuffer(img_data, np.uint8)
    frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    is_live, _ = liveness_detector.check(frame)
    if not is_live:
        return jsonify({'success': False, 'error': 'Liveness check failed.'})
    live_embedding = face_engine.get_embedding(frame)
    if live_embedding is None:
        return jsonify({'success': False, 'error': 'No face detected.'})
    face_file = os.path.join('static/uploads', f'face_{session["user_id"]}.npy')
    if not os.path.exists(face_file):
        return jsonify({'success': False, 'error': 'Face not registered yet.'})
    registered_embedding = np.load(face_file)
    confidence = face_engine.compare_embeddings(live_embedding, registered_embedding)
    if confidence < 0.75:
        return jsonify({'success': False, 'error': f'Face not recognized ({confidence:.0%}). Try again.'})
    cur.execute("SELECT * FROM timetable WHERE id=%s", (timetable_id,))
    slot = cur.fetchone()
    if not slot:
        cur.close()
        return jsonify({'success': False, 'error': 'Invalid period'})
    cur.execute("""INSERT INTO subject_attendance (student_id, timetable_id, subject, teacher, date, status)
        VALUES (%s,%s,%s,%s,%s,'present')""",
        (session['user_id'], timetable_id, slot['subject'], slot['teacher'], today_date))
    mysql.connection.commit()
    cur.close()
    return jsonify({'success': True, 'message': f'Attendance marked for {slot["subject"]}!',
        'confidence': f'{confidence:.0%}'})

@app.route('/admin/subject-attendance')
@admin_required
def admin_subject_attendance():
    cur = mysql.connection.cursor()
    cur.execute("""SELECT subject, COUNT(*) as total_marked,
        COUNT(DISTINCT student_id) as unique_students,
        COUNT(DISTINCT date) as total_days
        FROM subject_attendance GROUP BY subject ORDER BY subject""")
    subject_summary = cur.fetchall()
    date_filter = request.args.get('date', date.today().isoformat())
    cur.execute("""SELECT sa.subject, sa.teacher, sa.date, sa.marked_at,
        u.username, u.reg_number, u.full_name_enc
        FROM subject_attendance sa
        JOIN users u ON sa.student_id = u.id
        WHERE sa.date=%s ORDER BY sa.marked_at DESC""", (date_filter,))
    records_raw = cur.fetchall()
    cur.close()
    records = [{'subject': r['subject'], 'teacher': r['teacher'],
        'date': str(r['date']), 'marked_at': str(r['marked_at']),
        'username': r['username'], 'reg_number': r['reg_number'],
        'full_name': decrypt_data(r['full_name_enc'])} for r in records_raw]
    return render_template('admin_subject_attendance.html',
        subject_summary=subject_summary, records=records, date_filter=date_filter)

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
