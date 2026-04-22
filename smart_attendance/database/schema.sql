-- ============================================================
-- Smart Attendance System - MySQL Database Schema
-- Run: mysql -u root -p < database/schema.sql
-- ============================================================

CREATE DATABASE IF NOT EXISTS smart_attendance
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE smart_attendance;

-- ─── Users Table ─────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS users (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    username        VARCHAR(80)  NOT NULL UNIQUE,
    password_hash   VARCHAR(255) NOT NULL,
    full_name_enc   TEXT         NOT NULL,          -- AES-256 encrypted
    reg_number      VARCHAR(50)  NOT NULL UNIQUE,
    role            ENUM('admin', 'student') NOT NULL DEFAULT 'student',
    face_registered BOOLEAN NOT NULL DEFAULT FALSE,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_role (role),
    INDEX idx_reg  (reg_number)
) ENGINE=InnoDB;

-- ─── Attendance Table ─────────────────────────────────────────
CREATE TABLE IF NOT EXISTS attendance (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    student_id  INT          NOT NULL,
    date        DATE         NOT NULL,
    time_in     TIME         NOT NULL,
    status      ENUM('present', 'absent', 'late') NOT NULL DEFAULT 'present',
    confidence  DECIMAL(5,2) DEFAULT NULL,          -- Recognition confidence %
    marked_by   ENUM('self', 'admin') DEFAULT 'self',
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_student_date (student_id, date),
    FOREIGN KEY (student_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_date       (date),
    INDEX idx_student    (student_id),
    INDEX idx_status     (status)
) ENGINE=InnoDB;

-- ─── Audit Log Table ──────────────────────────────────────────
CREATE TABLE IF NOT EXISTS audit_log (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    user_id     INT          NOT NULL,
    action      VARCHAR(100) NOT NULL,
    details     TEXT,
    ip_address  VARCHAR(45),
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_user   (user_id),
    INDEX idx_action (action)
) ENGINE=InnoDB;

-- ─── Seed: Default Admin Account ─────────────────────────────
-- Password: Admin@2026 (bcrypt hash — change in production!)
INSERT IGNORE INTO users (username, password_hash, full_name_enc, reg_number, role, face_registered)
VALUES (
    'admin',
    '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMqJqhCangelBLhSuXyLcF5a5S',
    -- full_name_enc below is AES-256-CBC encrypted "System Administrator"
    -- This placeholder will be replaced by setup.py
    'PLACEHOLDER_ENCRYPTED_NAME',
    'ADMIN-001',
    'admin',
    FALSE
);
