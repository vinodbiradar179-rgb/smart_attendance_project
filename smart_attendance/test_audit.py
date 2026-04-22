import MySQLdb
conn = MySQLdb.connect(host='localhost', user='root', passwd='Vinod@2005', db='smart_attendance', charset='utf8mb4')
cur = conn.cursor()
cur.execute("INSERT INTO audit_log (username, action, details, ip_address) VALUES ('admin', 'LOGIN_SUCCESS', 'Role: admin', '127.0.0.1')")
conn.commit()
print('Done!')