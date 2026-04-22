content = open('app.py', 'r').read()

mfa_routes = '''

@app.route('/mfa-verify', methods=['GET', 'POST'])
def mfa_verify():
    if 'mfa_pending_user_id' not in session:
        return redirect(url_for('login'))
    if request.method == 'POST':
        import time
        from utils.mfa import is_otp_valid
        entered = request.form.get('otp', '').strip()
        if is_otp_valid(session.get('mfa_otp'), session.get('mfa_otp_time'), entered):
            session['user_id'] = session.pop('mfa_pending_user_id')
            session['username'] = session.pop('mfa_username')
            session['role'] = session.pop('mfa_role')
            session['full_name'] = session.pop('mfa_full_name')
            session.pop('mfa_otp', None)
            session.pop('mfa_otp_time', None)
            if session['role'] == 'admin':
                return redirect(url_for('admin_dashboard'))
            return redirect(url_for('student_dashboard'))
        return render_template('mfa_verify.html', error='Invalid or expired OTP.')
    return render_template('mfa_verify.html')


@app.route('/mfa-resend')
def mfa_resend():
    if 'mfa_pending_user_id' not in session:
        return redirect(url_for('login'))
    import time
    from utils.mfa import generate_otp, send_otp_email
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


@app.route('/settings')
@login_required
def settings():
    cur = mysql.connection.cursor()
    cur.execute("SELECT email, mfa_enabled FROM users WHERE id=%s", (session['user_id'],))
    user = cur.fetchone()
    cur.close()
    return render_template('settings.html',
        email=user.get('email','') or '',
        mfa_enabled=bool(user.get('mfa_enabled', False)))


@app.route('/api/settings/update', methods=['POST'])
@login_required
def update_settings():
    data = request.get_json()
    email = data.get('email','').strip()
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
    import time
    from utils.mfa import generate_otp, send_otp_email
    otp = generate_otp()
    send_otp_email(user['email'], otp, session['full_name'])
    return jsonify({'success': True, 'message': 'OTP sent! Check terminal.'})
'''

old_login = """        if user and verify_password(password, user['password_hash']):
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['role'] = user['role']
            session['full_name'] = decrypt_data(user['full_name_enc'])
            if user['role'] == 'admin':
                return redirect(url_for('admin_dashboard'))
            return redirect(url_for('student_dashboard'))"""

new_login = """        if user and verify_password(password, user['password_hash']):
            if user.get('mfa_enabled') and user.get('email'):
                import time
                from utils.mfa import generate_otp, send_otp_email
                otp = generate_otp()
                session['mfa_pending_user_id'] = user['id']
                session['mfa_otp'] = otp
                session['mfa_otp_time'] = time.time()
                session['mfa_username'] = user['username']
                session['mfa_role'] = user['role']
                session['mfa_full_name'] = decrypt_data(user['full_name_enc'])
                send_otp_email(user['email'], otp, decrypt_data(user['full_name_enc']))
                return redirect(url_for('mfa_verify'))
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['role'] = user['role']
            session['full_name'] = decrypt_data(user['full_name_enc'])
            if user['role'] == 'admin':
                return redirect(url_for('admin_dashboard'))
            return redirect(url_for('student_dashboard'))"""

if old_login in content:
    content = content.replace(old_login, new_login)
    print('Login route patched!')
else:
    print('Login route NOT found - skipping')

if "def mfa_verify" not in content:
    content = content.replace("if __name__ == '__main__':", mfa_routes + "\nif __name__ == '__main__':")
    print('MFA routes added!')
else:
    print('MFA routes already exist')

open('app.py', 'w').write(content)
print('Done!')