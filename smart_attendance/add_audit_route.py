content = open('app.py').read()

route = """
@app.route('/admin/audit-log')
@admin_required
def audit_log():
    cur = mysql.connection.cursor()
    cur.execute('SELECT * FROM audit_log ORDER BY created_at DESC LIMIT 200')
    logs = cur.fetchall()
    cur.close()
    return render_template('audit_log.html', logs=logs)

"""

content = content.replace("if __name__ == '__main__':", route + "if __name__ == '__main__':")
open('app.py', 'w').write(content)
print('Done!')