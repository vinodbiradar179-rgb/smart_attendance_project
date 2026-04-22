import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import MySQLdb

conn = MySQLdb.connect(
    host='localhost', user='root',
    passwd=os.environ.get('MYSQL_PASSWORD', ''),
    db='smart_attendance', charset='utf8mb4'
)
cur = conn.cursor()
try:
    cur.execute("ALTER TABLE users ADD COLUMN email VARCHAR(255) DEFAULT NULL")
    print("[OK] email column added")
except:
    print("[~] email column already exists")
try:
    cur.execute("ALTER TABLE users ADD COLUMN mfa_enabled BOOLEAN NOT NULL DEFAULT FALSE")
    print("[OK] mfa_enabled column added")
except:
    print("[~] mfa_enabled column already exists")
conn.commit()
cur.close()
conn.close()
print("Done!")