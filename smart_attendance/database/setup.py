"""
database/setup.py
Run this once to initialize the database and create the default admin user.
Usage: python database/setup.py
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import MySQLdb
from utils.encryption import encrypt_data, hash_password

DB_CONFIG = {
    'host': os.environ.get('MYSQL_HOST', 'localhost'),
    'user': os.environ.get('MYSQL_USER', 'root'),
    'passwd': os.environ.get('MYSQL_PASSWORD', ''),
    'db': os.environ.get('MYSQL_DB', 'smart_attendance'),
    'charset': 'utf8mb4',
}

def run_schema():
    schema_path = os.path.join(os.path.dirname(__file__), 'schema.sql')
    # Connect without selecting DB first to allow CREATE DATABASE
    conn = MySQLdb.connect(
        host=DB_CONFIG['host'],
        user=DB_CONFIG['user'],
        passwd=DB_CONFIG['passwd'],
        charset=DB_CONFIG['charset']
    )
    cur = conn.cursor()
    with open(schema_path, 'r') as f:
        statements = [s.strip() for s in f.read().split(';') if s.strip()]
    for stmt in statements:
        try:
            cur.execute(stmt)
        except MySQLdb.Error as e:
            print(f"  [warn] {e}")
    conn.commit()
    cur.close()
    conn.close()
    print("[✓] Schema applied.")

def seed_admin():
    conn = MySQLdb.connect(**DB_CONFIG)
    cur = conn.cursor()
    cur.execute("SELECT id FROM users WHERE username='admin'")
    if cur.fetchone():
        print("[✓] Admin user already exists.")
        cur.close()
        conn.close()
        return

    admin_name_enc = encrypt_data('System Administrator')
    admin_pw_hash = hash_password('Admin@2026')
    cur.execute("""
        INSERT INTO users (username, password_hash, full_name_enc, reg_number, role, face_registered)
        VALUES ('admin', %s, %s, 'ADMIN-001', 'admin', FALSE)
    """, (admin_pw_hash, admin_name_enc))
    conn.commit()
    print("[✓] Admin user created — username: admin | password: Admin@2026")
    cur.close()
    conn.close()

def seed_demo_students():
    conn = MySQLdb.connect(**DB_CONFIG)
    cur = conn.cursor()
    students = [
        ('rohan', 'Student@123', 'Rohan Kumar', '2023BCSE07AED479'),
        ('vinod', 'Student@123', 'Vinod Biradar', '2023BCSE07AED506'),
        ('prasad', 'Student@123', 'H S Prasad', '2023BCSE07AED484'),
        ('bhanu', 'Student@123', 'Bhanu Prakash', '2023BCSE07AED091'),
    ]
    for username, password, full_name, reg in students:
        cur.execute("SELECT id FROM users WHERE username=%s", (username,))
        if cur.fetchone():
            continue
        cur.execute("""
            INSERT INTO users (username, password_hash, full_name_enc, reg_number, role, face_registered)
            VALUES (%s, %s, %s, %s, 'student', FALSE)
        """, (username, hash_password(password), encrypt_data(full_name), reg))
        print(f"  [✓] Student created: {username} / Student@123")
    conn.commit()
    cur.close()
    conn.close()

if __name__ == '__main__':
    print("Setting up Smart Attendance System database...")
    run_schema()
    seed_admin()
    print("\nCreating demo students...")
    seed_demo_students()
    print("\nSetup complete!")
    print("Admin login: admin / Admin@2026")
    print("Student login: rohan / Student@123  (and vinod, prasad, bhanu)")
