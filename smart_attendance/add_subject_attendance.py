import MySQLdb
try:
    conn = MySQLdb.connect(host='localhost', user='root', passwd='Vinod@2005', db='smart_attendance', charset='utf8mb4')
    cur = conn.cursor()
    cur.execute('''CREATE TABLE IF NOT EXISTS subject_attendance (
        id INT AUTO_INCREMENT PRIMARY KEY,
        student_id INT NOT NULL,
        timetable_id INT NOT NULL,
        subject VARCHAR(100) NOT NULL,
        teacher VARCHAR(100) NOT NULL,
        date DATE NOT NULL,
        status VARCHAR(20) DEFAULT 'present',
        marked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        UNIQUE KEY unique_attendance (student_id, timetable_id, date)
    )''')
    conn.commit()
    cur.close()
    conn.close()
    print('Done! subject_attendance table created')
except Exception as e:
    print('ERROR:', e)