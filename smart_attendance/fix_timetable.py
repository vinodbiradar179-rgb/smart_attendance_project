import MySQLdb
try:
    conn = MySQLdb.connect(host='localhost', user='root', passwd='Vinod@2005', db='smart_attendance', charset='utf8mb4')
    cur = conn.cursor()
    cur.execute('DROP TABLE IF EXISTS timetable')
    cur.execute('''CREATE TABLE timetable (
        id INT AUTO_INCREMENT PRIMARY KEY,
        day VARCHAR(10) NOT NULL,
        period INT NOT NULL,
        time_start VARCHAR(10) NOT NULL,
        time_end VARCHAR(10) NOT NULL,
        subject VARCHAR(100) NOT NULL,
        teacher VARCHAR(100) NOT NULL,
        room VARCHAR(50) NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    slots = [
        ('Monday',1,'09:00','09:55','Data Structures','Dr. Sharma','CS-101'),
        ('Monday',2,'10:00','10:55','Computer Networks','Prof. Rao','CS-102'),
        ('Monday',3,'11:00','11:55','Machine Learning','Dr. Smitha','CS-103'),
        ('Monday',4,'12:00','12:55','Operating Systems','Prof. Kumar','CS-104'),
        ('Monday',5,'14:00','14:55','Web Technologies','Dr. Nair','CS-105'),
        ('Tuesday',1,'09:00','09:55','Machine Learning','Dr. Smitha','CS-103'),
        ('Tuesday',2,'10:00','10:55','Data Structures','Dr. Sharma','CS-101'),
        ('Tuesday',3,'11:00','11:55','Computer Networks','Prof. Rao','CS-102'),
        ('Tuesday',4,'12:00','12:55','Web Technologies','Dr. Nair','CS-105'),
        ('Tuesday',5,'14:00','14:55','Operating Systems','Prof. Kumar','CS-104'),
        ('Wednesday',1,'09:00','09:55','Operating Systems','Prof. Kumar','CS-104'),
        ('Wednesday',2,'10:00','10:55','Machine Learning','Dr. Smitha','CS-103'),
        ('Wednesday',3,'11:00','11:55','Web Technologies','Dr. Nair','CS-105'),
        ('Wednesday',4,'12:00','12:55','Data Structures','Dr. Sharma','CS-101'),
        ('Wednesday',5,'14:00','14:55','Computer Networks','Prof. Rao','CS-102'),
        ('Thursday',1,'09:00','09:55','Computer Networks','Prof. Rao','CS-102'),
        ('Thursday',2,'10:00','10:55','Operating Systems','Prof. Kumar','CS-104'),
        ('Thursday',3,'11:00','11:55','Data Structures','Dr. Sharma','CS-101'),
        ('Thursday',4,'12:00','12:55','Machine Learning','Dr. Smitha','CS-103'),
        ('Thursday',5,'14:00','14:55','Web Technologies','Dr. Nair','CS-105'),
        ('Friday',1,'09:00','09:55','Web Technologies','Dr. Nair','CS-105'),
        ('Friday',2,'10:00','10:55','Data Structures','Dr. Sharma','CS-101'),
        ('Friday',3,'11:00','11:55','Operating Systems','Prof. Kumar','CS-104'),
        ('Friday',4,'12:00','12:55','Computer Networks','Prof. Rao','CS-102'),
        ('Friday',5,'14:00','14:55','Machine Learning','Dr. Smitha','CS-103'),
    ]
    cur.executemany("INSERT INTO timetable (day, period, time_start, time_end, subject, teacher, room) VALUES (%s,%s,%s,%s,%s,%s,%s)", slots)
    conn.commit()
    cur.close()
    conn.close()
    print('Done! Timetable created with', len(slots), 'slots')
except Exception as e:
    print('ERROR:', e)