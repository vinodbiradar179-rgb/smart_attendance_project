import MySQLdb
conn = MySQLdb.connect(host='localhost', user='root', passwd='Vinod@2005', db='smart_attendance', charset='utf8mb4')
cur = conn.cursor()
cur.execute('DROP TABLE IF EXISTS audit_log')
cur.execute('''CREATE TABLE audit_log (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    username VARCHAR(80),
    action VARCHAR(100),
    details VARCHAR(255),
    ip_address VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)''')
cur.execute("INSERT INTO audit_log (username, action, details, ip_address) VALUES ('admin', 'LOGIN_SUCCESS', 'Role: admin', '127.0.0.1')")
conn.commit()
cur.close()
conn.close()
print('Done!')