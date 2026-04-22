# 🎓 Smart Attendance System
### CNN-Based Facial Recognition | AES Encryption | RBAC | Flask + MySQL

> **ASAC Design Project 2026 — Team 07**  
> Guided by Dr. Smitha Rajagopal

---

## 📋 Project Overview

A **Secure Smart Attendance System** that integrates:
- 🧠 **CNN-based facial recognition** (SSD-ResNet10 + OpenFace embeddings)
- 🛡️ **Liveness detection** (anti-spoofing: prevents photo/video attacks)
- 🔐 **AES-256-CBC encryption** for all biometric and personal data
- 🔑 **Role-Based Access Control** (Admin / Student roles)
- 🗃️ **MySQL** secure database with audit logging
- 🌐 **Flask backend** REST API + Jinja2 frontend

---

## 🏗️ Project Structure

```
smart_attendance/
├── app.py                    # Main Flask application
├── requirements.txt          # Python dependencies
├── .env.example              # Environment variable template
│
├── utils/
│   ├── encryption.py         # AES-256 + bcrypt
│   ├── face_recognition.py   # CNN face detection & embeddings
│   └── liveness.py           # Anti-spoofing liveness detection
│
├── models/
│   ├── download_models.py    # Model download script
│   ├── deploy.prototxt       # (downloaded) SSD face detector config
│   ├── res10_300x300_...     # (downloaded) SSD face detector weights
│   └── openface_nn4.small2.v1.t7  # (downloaded) FaceNet-style embedder
│
├── database/
│   ├── schema.sql            # MySQL schema + tables
│   └── setup.py              # DB init + seed script
│
├── templates/
│   ├── base.html             # Shared layout + sidebar
│   ├── login.html            # Login page
│   ├── admin_dashboard.html  # Admin overview
│   ├── admin_students.html   # Student management
│   ├── admin_attendance.html # Attendance records
│   ├── admin_recognize.html  # Live recognition panel
│   ├── student_dashboard.html
│   ├── register_face.html    # Face enrollment
│   └── mark_attendance.html  # Self-mark attendance
│
└── static/
    └── uploads/              # Encrypted face embeddings (.npy)
```

---

## ⚙️ Setup Instructions

### 1. Prerequisites

```bash
Python 3.10+
MySQL 8.0+
pip
```

### 2. Clone & Install

```bash
git clone <your-repo>
cd smart_attendance

pip install -r requirements.txt
```

### 3. Configure Environment

```bash
cp .env.example .env
# Edit .env with your MySQL credentials and secret keys
```

### 4. Download ML Models

```bash
python models/download_models.py
```

This downloads:
- SSD-ResNet10 face detector (Caffe model, ~10 MB)
- OpenFace FaceNet-style embedding model (~23 MB)

### 5. Initialize Database

```bash
# Make sure MySQL is running, then:
python database/setup.py
```

This creates the `smart_attendance` database, all tables, the admin user, and 4 demo students.

### 6. Run the Application

```bash
python app.py
# OR
flask run
```

Visit: **http://localhost:5000**

---

## 👤 Default Accounts

| Role    | Username | Password      |
|---------|----------|---------------|
| Admin   | `admin`  | `Admin@2026`  |
| Student | `rohan`  | `Student@123` |
| Student | `vinod`  | `Student@123` |
| Student | `prasad` | `Student@123` |
| Student | `bhanu`  | `Student@123` |

---

## 🔐 Security Architecture

### AES-256-CBC Encryption
All sensitive data (full names, facial embeddings) is encrypted before storage using AES-256-CBC with a randomly generated IV per encryption operation.

```python
# Example — from utils/encryption.py
encrypted = encrypt_data("Rohan Kumar")
decrypted = decrypt_data(encrypted)  # "Rohan Kumar"
```

### Liveness Detection
The `LivenessDetector` uses 4 signals to distinguish real faces from spoofing attempts:
1. **Laplacian variance** — printed photos are blurrier
2. **LBP texture analysis** — real skin has richer texture
3. **Skin color HSV check** — validates natural skin tone distribution
4. **Gradient richness** — real faces have more gradient variance

### Face Recognition Pipeline
```
Camera Frame
    → Face Detection (SSD-ResNet10)
    → Face ROI Extraction
    → Embedding Extraction (OpenFace 128-d)
    → L2-normalized Cosine Similarity
    → Threshold at 0.55 confidence
    → Attendance recorded (encrypted)
```

### Role-Based Access Control
| Feature | Admin | Student |
|---------|-------|---------|
| Dashboard (admin) | ✅ | ❌ |
| Manage students | ✅ | ❌ |
| View all attendance | ✅ | ❌ |
| Live recognition panel | ✅ | ❌ |
| Personal dashboard | ❌ | ✅ |
| Register own face | ❌ | ✅ |
| Mark own attendance | ❌ | ✅ |

---

## 📡 API Endpoints

| Method | Endpoint | Access | Description |
|--------|----------|--------|-------------|
| GET/POST | `/login` | Public | Authentication |
| GET | `/logout` | Auth | Sign out |
| GET | `/admin` | Admin | Dashboard |
| GET | `/admin/students` | Admin | Student list |
| POST | `/admin/students/add` | Admin | Add student |
| DELETE | `/admin/students/delete/<id>` | Admin | Remove student |
| GET | `/admin/attendance` | Admin | Attendance records |
| GET | `/admin/recognize` | Admin | Live recognition page |
| POST | `/api/admin/recognize` | Admin | Recognize face (JSON) |
| GET | `/student` | Student | Personal dashboard |
| GET | `/register-face` | Student | Face registration page |
| POST | `/api/register-face` | Student | Submit face images |
| GET | `/mark-attendance` | Student | Attendance page |
| POST | `/api/mark-attendance` | Student | Mark attendance (JSON) |

---

## 🚀 Future Enhancements

- [ ] Mobile application (React Native / Flutter)
- [ ] Multi-camera support for large lecture halls
- [ ] Blockchain-based tamper-proof attendance ledger
- [ ] AI analytics dashboard for performance tracking
- [ ] Cloud-native deployment (AWS ECS / GCP Cloud Run)
- [ ] Email/SMS notifications for absentees
- [ ] Face re-enrollment management

---

## 🛠️ Technology Stack

| Layer | Technology |
|-------|-----------|
| Frontend | HTML5, CSS3, Vanilla JS |
| Backend | Python 3.10, Flask 3.0 |
| ML/CV | OpenCV 4.10, OpenFace (FaceNet), SSD-ResNet10 |
| Database | MySQL 8.0 |
| Encryption | AES-256-CBC (cryptography), bcrypt |
| Deployment | Gunicorn + Nginx (production) |

---

*Smart Attendance System — ASAC Design Project 2026, Team 07*
