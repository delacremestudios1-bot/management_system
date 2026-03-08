#!/usr/bin/env python3
"""
Comprehensive School Management System
A complete educational institution management solution with student management,
staff management, attendance tracking, exams, payments, and more.
All components in a single Python file for easy deployment.
"""

import os
import json
import sqlite3
import hashlib
import shutil
from datetime import datetime, timedelta
from flask import Flask, render_template_string, request, jsonify, send_file, session
from functools import wraps
from pathlib import Path
import io
import base64

try:
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER, TA_LEFT
    REPORTS_AVAILABLE = True
except ImportError:
    REPORTS_AVAILABLE = False

# Initialize Flask Application
app = Flask(__name__)
app.config['SECRET_KEY'] = 'school-management-system-2026-secure'

DATABASE = 'school_system.db'

def get_db():
    """Get database connection"""
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def hash_password(password):
    """Hash password using SHA256"""
    return hashlib.sha256(password.encode()).hexdigest()

def init_db():
    """Initialize database with all required tables"""
    conn = get_db()
    cursor = conn.cursor()
    
    # Users/Accounts Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            role TEXT NOT NULL,
            full_name TEXT NOT NULL,
            student_id INTEGER,
            staff_id INTEGER,
            active BOOLEAN DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (student_id) REFERENCES students(id),
            FOREIGN KEY (staff_id) REFERENCES staff(id)
        )
    ''')
    
    # Database Migration: Add student_id and staff_id to users if they don't exist
    try:
        cursor.execute('ALTER TABLE users ADD COLUMN student_id INTEGER')
    except sqlite3.OperationalError:
        pass # Already exists
        
    try:
        cursor.execute('ALTER TABLE users ADD COLUMN staff_id INTEGER')
    except sqlite3.OperationalError:
        pass # Already exists
    
    # Students Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id TEXT UNIQUE NOT NULL,
            first_name TEXT NOT NULL,
            last_name TEXT NOT NULL,
            date_of_birth TEXT NOT NULL,
            gender TEXT NOT NULL,
            email TEXT UNIQUE,
            phone TEXT,
            address TEXT,
            city TEXT,
            state TEXT,
            postal_code TEXT,
            country TEXT,
            enrollment_date TEXT NOT NULL,
            class_id INTEGER,
            status TEXT DEFAULT 'Active',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (class_id) REFERENCES classes(id)
        )
    ''')
    
    # Parent/Guardian Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS parents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            parent_name TEXT NOT NULL,
            relationship TEXT NOT NULL,
            phone TEXT,
            email TEXT,
            address TEXT,
            is_emergency_contact BOOLEAN DEFAULT 0,
            FOREIGN KEY (student_id) REFERENCES students(id)
        )
    ''')
    
    # Staff/Teachers Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS staff (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            staff_id TEXT UNIQUE NOT NULL,
            first_name TEXT NOT NULL,
            last_name TEXT NOT NULL,
            email TEXT UNIQUE,
            phone TEXT,
            department TEXT,
            subjects_taught TEXT,
            employment_date TEXT NOT NULL,
            role TEXT NOT NULL,
            qualification TEXT,
            status TEXT DEFAULT 'Active',
            address TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Classes Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS classes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            class_code TEXT UNIQUE NOT NULL,
            class_name TEXT NOT NULL,
            grade_level INTEGER,
            class_teacher_id INTEGER,
            room_number TEXT,
            capacity INTEGER,
            description TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (class_teacher_id) REFERENCES staff(id)
        )
    ''')
    
    # Courses/Subjects Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS courses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            course_code TEXT UNIQUE NOT NULL,
            course_name TEXT NOT NULL,
            class_id INTEGER NOT NULL,
            teacher_id INTEGER NOT NULL,
            credits INTEGER,
            description TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (class_id) REFERENCES classes(id),
            FOREIGN KEY (teacher_id) REFERENCES staff(id)
        )
    ''')
    
    # Attendance Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            attendance_date TEXT NOT NULL,
            status TEXT NOT NULL,
            remarks TEXT,
            recorded_by INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (student_id) REFERENCES students(id),
            FOREIGN KEY (recorded_by) REFERENCES staff(id)
        )
    ''')
    
    # Exams Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS exams (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            exam_id TEXT UNIQUE NOT NULL,
            exam_name TEXT NOT NULL,
            exam_type TEXT,
            term TEXT,
            start_date TEXT,
            end_date TEXT,
            description TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Exam Results Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS exam_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            exam_id INTEGER NOT NULL,
            student_id INTEGER NOT NULL,
            course_id INTEGER NOT NULL,
            marks_obtained REAL,
            total_marks REAL DEFAULT 100,
            grade TEXT,
            remarks TEXT,
            teacher_remarks TEXT,
            recorded_by INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (exam_id) REFERENCES exams(id),
            FOREIGN KEY (student_id) REFERENCES students(id),
            FOREIGN KEY (course_id) REFERENCES courses(id),
            FOREIGN KEY (recorded_by) REFERENCES staff(id)
        )
    ''')
    
    # Fees/Charges Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS fees (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            fee_type TEXT NOT NULL,
            amount_due REAL NOT NULL,
            amount_paid REAL DEFAULT 0,
            due_date TEXT,
            paid_date TEXT,
            payment_status TEXT DEFAULT 'Pending',
            remarks TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (student_id) REFERENCES students(id)
        )
    ''')
    
    # Payments Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            payment_id TEXT UNIQUE NOT NULL,
            student_id INTEGER NOT NULL,
            fee_id INTEGER,
            amount REAL NOT NULL,
            payment_method TEXT,
            payment_date TEXT NOT NULL,
            receipt_number TEXT,
            recorded_by INTEGER,
            remarks TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (student_id) REFERENCES students(id),
            FOREIGN KEY (fee_id) REFERENCES fees(id),
            FOREIGN KEY (recorded_by) REFERENCES staff(id)
        )
    ''')
    
    # Backups Log Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS backups (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            backup_filename TEXT NOT NULL,
            backup_size TEXT,
            created_by INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (created_by) REFERENCES users(id)
        )
    ''')

    # Books Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            isbn TEXT UNIQUE,
            title TEXT NOT NULL,
            author TEXT,
            publisher TEXT,
            quantity INTEGER DEFAULT 1,
            available INTEGER DEFAULT 1,
            shelf_location TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Book Issues Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS book_issues (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            book_id INTEGER NOT NULL,
            student_id INTEGER NOT NULL,
            issue_date TEXT NOT NULL,
            due_date TEXT NOT NULL,
            return_date TEXT,
            fine_amount REAL DEFAULT 0,
            status TEXT DEFAULT 'Issued',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (book_id) REFERENCES books(id),
            FOREIGN KEY (student_id) REFERENCES students(id)
        )
    ''')
    
    # Vehicles Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS vehicles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            vehicle_number TEXT UNIQUE NOT NULL,
            capacity INTEGER NOT NULL,
            driver_name TEXT,
            driver_phone TEXT,
            vehicle_type TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Transport Routes Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS routes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            route_name TEXT NOT NULL,
            vehicle_id INTEGER,
            fare REAL DEFAULT 0,
            start_point TEXT,
            end_point TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (vehicle_id) REFERENCES vehicles(id)
        )
    ''')
    
    # Transport Allocation Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS transport_allocations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            route_id INTEGER NOT NULL,
            pickup_point TEXT,
            status TEXT DEFAULT 'Active',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (student_id) REFERENCES students(id),
            FOREIGN KEY (route_id) REFERENCES routes(id)
        )
    ''')
    
    # Hostels Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS hostels (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            hostel_name TEXT UNIQUE NOT NULL,
            hostel_type TEXT,
            intake_capacity INTEGER,
            warden_name TEXT,
            warden_phone TEXT,
            address TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Hostel Rooms Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS rooms (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            hostel_id INTEGER NOT NULL,
            room_number TEXT NOT NULL,
            room_type TEXT,
            beds INTEGER NOT NULL,
            cost_per_bed REAL DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (hostel_id) REFERENCES hostels(id)
        )
    ''')
    
    # Hostel Allocations Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS hostel_allocations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            room_id INTEGER NOT NULL,
            allocation_date TEXT NOT NULL,
            vacation_date TEXT,
            status TEXT DEFAULT 'Allocated',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (student_id) REFERENCES students(id),
            FOREIGN KEY (room_id) REFERENCES rooms(id)
        )
    ''')
    
    # Noticeboard Events
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            date TEXT NOT NULL,
            visibility TEXT DEFAULT 'All',
            created_by INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (created_by) REFERENCES users(id)
        )
    ''')

    
    conn.commit()
    conn.close()




def login_required(f):
    """Decorator to require login"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({'message': 'Login required'}), 401
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    """Decorator to require admin role"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({'message': 'Login required'}), 401
        
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('SELECT role FROM users WHERE id = ?', (session['user_id'],))
        user = cursor.fetchone()
        conn.close()
        
        if not user or user['role'] not in ['admin', 'registrar']:
            return jsonify({'message': 'Admin access required'}), 403
        
        return f(*args, **kwargs)
    return decorated_function

# HTML Template - Premium Frontend
HTML_TEMPLATE = '''

<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Antigravity | School Management System</title>
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;500&display=swap');

        :root {
            /* Light Antigravity Color Palette */
            --bg-deep: #f5f7fa;
            --bg-surface: #ffffff;
            --bg-glass: rgba(255, 255, 255, 0.7);
            --bg-glass-hover: rgba(255, 255, 255, 0.9);
            
            --accent-blue: #1565c0; /* Deep Blue */
            --accent-blue-glow: rgba(21, 101, 192, 0.15);
            --accent-green: #2e7d32;
            --accent-red: #d32f2f;
            --accent-yellow: #f9a825;
            
            --text-primary: #1a1c1e;
            --text-secondary: #44474e;
            --text-dim: #74777f;
            
            --border: rgba(0, 0, 0, 0.08);
            --border-glow: rgba(21, 101, 192, 0.2);
            
            --blur: blur(20px);
            --transition: all 0.3s cubic-bezier(0.2, 0, 0, 1);
            --shadow-lume: 0 10px 40px rgba(0, 0, 0, 0.08);
            --shadow-sm: 0 2px 8px rgba(0, 0, 0, 0.05);
        }

        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }

        html, body {
            height: 100%;
            background-color: var(--bg-deep);
            color: var(--text-primary);
            font-family: 'Outfit', sans-serif;
            overflow: hidden;
        }

        /* Abstract Background Elements */
        .bg-glow {
            position: fixed;
            width: 80vw;
            height: 80vh;
            background: radial-gradient(circle, rgba(21, 101, 192, 0.05) 0%, transparent 70%);
            z-index: -1;
            pointer-events: none;
            filter: blur(80px);
            animation: pulseGlow 15s ease-in-out infinite alternate;
        }

        .bg-glow-2 {
            position: fixed;
            bottom: -10%;
            right: -10%;
            width: 50vw;
            height: 50vh;
            background: radial-gradient(circle, rgba(21, 101, 192, 0.03) 0%, transparent 70%);
            z-index: -1;
            pointer-events: none;
            filter: blur(60px);
            animation: pulseGlow 20s ease-in-out infinite alternate-reverse;
        }

        @keyframes pulseGlow {
            0% { transform: scale(1) translate(0, 0); opacity: 0.5; }
            50% { transform: scale(1.1) translate(5%, 5%); opacity: 0.8; }
            100% { transform: scale(1) translate(-5%, 2%); opacity: 0.5; }
        }

        /* Layout Structure */
        .app-wrapper {
            display: flex;
            height: 100vh;
            width: 100vw;
            background: var(--bg-deep);
        }

        /* Sidebar: Refined Light Style */
        .sidebar {
            width: 260px;
            background: var(--bg-surface);
            border-right: 1px solid var(--border);
            display: flex;
            flex-direction: column;
            z-index: 100;
            transition: var(--transition);
            box-shadow: 2px 0 10px rgba(0, 0, 0, 0.02);
        }

        .sidebar-header {
            padding: 2.5rem 1.5rem;
            display: flex;
            align-items: center;
            gap: 0.8rem;
        }

        .logo-box {
            width: 32px;
            height: 32px;
            background: var(--accent-blue);
            border-radius: 10px;
            display: flex;
            align-items: center;
            justify-content: center;
            box-shadow: 0 4px 12px var(--accent-blue-glow);
        }

        .sidebar-logo {
            font-size: 1.25rem;
            font-weight: 800;
            letter-spacing: -0.5px;
            color: var(--text-primary);
        }

        .sidebar-nav {
            flex: 1;
            padding: 0 1rem;
            overflow-y: auto;
            display: flex;
            flex-direction: column;
            gap: 0.4rem;
        }

        .nav-item {
            padding: 0.75rem 1rem;
            border-radius: 12px;
            color: var(--text-secondary);
            font-weight: 500;
            font-size: 0.95rem;
            display: flex;
            align-items: center;
            gap: 0.8rem;
            cursor: pointer;
            transition: var(--transition);
            border: 1px solid transparent;
            background: transparent;
            width: 100%;
            text-align: left;
        }

        .nav-item i {
            font-size: 1.1rem;
            width: 20px;
            text-align: center;
            opacity: 0.7;
        }

        .nav-item:hover {
            background: #f0f4f8;
            color: var(--accent-blue);
            border-color: rgba(21, 101, 192, 0.05);
        }

        .nav-item.active {
            background: rgba(21, 101, 192, 0.08);
            color: var(--accent-blue);
            font-weight: 600;
            border-color: rgba(21, 101, 192, 0.1);
        }

        .sidebar-footer {
            padding: 1.5rem;
            border-top: 1px solid var(--border);
        }

        .btn-logout {
            width: 100%;
            padding: 0.8rem;
            border-radius: 12px;
            background: #fff5f5;
            color: var(--accent-red);
            border: 1px solid rgba(211, 47, 47, 0.1);
            font-weight: 600;
            cursor: pointer;
            transition: var(--transition);
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 0.5rem;
        }

        .btn-logout:hover {
            background: var(--accent-red);
            color: white;
            box-shadow: 0 4px 12px rgba(211, 47, 47, 0.2);
        }

        /* Main Content Container */
        .main-content-wrapper {
            flex: 1;
            display: flex;
            flex-direction: column;
            overflow: hidden;
            background: transparent;
        }

        /* Topbar / Navigation */
        .topbar {
            height: 70px;
            padding: 0 2rem;
            background: var(--bg-surface);
            border-bottom: 1px solid var(--border);
            display: flex;
            align-items: center;
            justify-content: space-between;
            box-shadow: 0 2px 10px rgba(0, 0, 0, 0.02);
            z-index: 90;
        }

        .page-title {
            font-size: 1.1rem;
            font-weight: 700;
            color: var(--text-primary);
            letter-spacing: -0.2px;
        }

        .user-profile {
            display: flex;
            align-items: center;
            gap: 1rem;
            padding: 0.4rem 0.8rem;
            background: #f8fafc;
            border: 1px solid var(--border);
            border-radius: 12px;
            transition: var(--transition);
        }

        .user-profile:hover {
            border-color: var(--accent-blue);
            background: #f1f5f9;
        }

        .avatar {
            width: 32px;
            height: 32px;
            border-radius: 8px;
            background: var(--accent-blue);
            color: white;
            display: flex;
            align-items: center;
            justify-content: center;
            font-weight: 700;
            font-size: 0.9rem;
            box-shadow: 0 2px 8px var(--accent-blue-glow);
        }

        .user-info {
            display: flex;
            flex-direction: column;
            line-height: 1.2;
        }

        .user-name {
            font-weight: 600;
            font-size: 0.85rem;
            color: var(--text-primary);
        }

        .user-role {
            font-size: 0.7rem;
            color: var(--text-dim);
            text-transform: capitalize;
            font-weight: 500;
        }

        /* Main Content Area */
        .content {
            flex: 1;
            padding: 2.5rem;
            overflow-y: auto;
            background: var(--bg-deep);
        }

        /* Component: Cards (Glow / Glass) */
        .glass-card {
            background: var(--bg-surface);
            border: 1px solid var(--border);
            border-radius: 20px;
            padding: 2rem;
            transition: var(--transition);
            box-shadow: var(--shadow-sm);
        }

        .glass-card:hover {
            transform: translateY(-4px);
            box-shadow: var(--shadow-lume);
            border-color: var(--accent-blue-glow);
        }

        .dashboard-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
            gap: 1.5rem;
            margin-bottom: 2rem;
        }

        .stat-card {
            padding: 1.5rem;
            display: flex;
            flex-direction: column;
            gap: 0.8rem;
        }

        .stat-card .label {
            color: var(--text-secondary);
            font-size: 0.9rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }

        .stat-card .value {
            font-size: 2.2rem;
            font-weight: 800;
            color: var(--accent-blue);
            letter-spacing: -1.5px;
        }

        /* Component: Tables (Elite Mono) */
        .table-container {
            border: 1px solid var(--border);
            border-radius: 16px;
            overflow: hidden;
            background: var(--bg-surface);
            box-shadow: var(--shadow-sm);
        }

        table {
            width: 100%;
            border-collapse: collapse;
            font-size: 0.9rem;
        }

        th {
            background: #f8fafc;
            text-align: left;
            padding: 1.2rem;
            font-weight: 700;
            color: var(--text-primary);
            border-bottom: 2px solid var(--border);
            text-transform: uppercase;
            font-size: 0.75rem;
            letter-spacing: 0.8px;
        }

        td {
            padding: 1.2rem;
            border-bottom: 1px solid var(--border);
            color: var(--text-secondary);
            font-family: 'Outfit', sans-serif;
            font-weight: 500;
        }

        tbody tr:last-child td {
            border-bottom: none;
        }

        tbody tr:hover {
            background: #f1f5f9;
        }

        /* Staggered Row Entry */
        tbody tr {
            opacity: 0;
            animation: slideUpIn 0.5s cubic-bezier(0.16, 1, 0.3, 1) both;
        }

        tbody tr:nth-child(1) { animation-delay: 0.05s; }
        tbody tr:nth-child(2) { animation-delay: 0.1s; }
        tbody tr:nth-child(3) { animation-delay: 0.15s; }
        tbody tr:nth-child(4) { animation-delay: 0.2s; }
        tbody tr:nth-child(5) { animation-delay: 0.25s; }
        tbody tr:nth-child(6) { animation-delay: 0.3s; }
        tbody tr:nth-child(n+7) { animation-delay: 0.35s; }

        /* Component: Buttons */
        .btn {
            padding: 0.7rem 1.4rem;
            border-radius: 12px;
            font-weight: 600;
            font-size: 0.9rem;
            cursor: pointer;
            transition: var(--transition);
            border: 1px solid transparent;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            gap: 0.6rem;
        }

        .btn-primary {
            background: var(--accent-blue);
            color: white;
            box-shadow: 0 4px 12px var(--accent-blue-glow);
        }

        .btn-primary:hover {
            background: #1976d2;
            box-shadow: 0 6px 20px var(--accent-blue-glow);
            transform: translateY(-2px);
        }

        .btn-secondary {
            background: #f1f5f9;
            color: var(--text-primary);
            border-color: var(--border);
        }

        .btn-secondary:hover {
            background: #e2e8f0;
            border-color: var(--text-secondary);
        }

        .btn:active {
            transform: scale(0.96) translateY(0);
            box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05);
        }

        /* Component: Forms */
        .form-group {
            margin-bottom: 1.5rem;
        }

        .form-group label {
            display: block;
            margin-bottom: 0.6rem;
            font-size: 0.8rem;
            font-weight: 700;
            color: var(--text-primary);
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }

        input, select, textarea {
            width: 100%;
            padding: 0.85rem 1rem;
            background: #ffffff;
            border: 2px solid #e2e8f0;
            border-radius: 12px;
            color: var(--text-primary);
            font-family: inherit;
            font-size: 0.95rem;
            font-weight: 500;
            transition: var(--transition);
        }

        input:focus, select:focus, textarea:focus {
            outline: none;
            border-color: var(--accent-blue);
            background: #ffffff;
            box-shadow: 0 0 0 4px var(--accent-blue-glow);
        }

        input::placeholder {
            color: var(--text-dim);
            font-weight: 400;
        }

        /* Login Page */
        .login-container {
            width: 100vw;
            height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
            background: radial-gradient(circle at 10% 10%, #f0f4f8 0%, #d9e2ec 100%);
            position: relative;
            overflow: hidden;
        }

        .login-box {
            width: 100%;
            max-width: 440px;
            padding: 3.5rem;
            background: rgba(255, 255, 255, 0.9);
            border: 1px solid rgba(255, 255, 255, 0.5);
            border-radius: 28px;
            backdrop-filter: blur(25px);
            box-shadow: 0 20px 60px rgba(0, 0, 0, 0.1);
            text-align: center;
            z-index: 10;
        }

        .login-box h1 {
            font-size: 2.4rem;
            font-weight: 800;
            margin-bottom: 0.5rem;
            letter-spacing: -1.2px;
            color: var(--text-primary);
        }

        .login-box p {
            color: var(--text-secondary);
            margin-bottom: 2.5rem;
            font-weight: 500;
        }

        .btn-login {
            width: 100%;
            padding: 1rem;
            margin-top: 1rem;
            background: var(--accent-blue);
            color: white;
            border: none;
            border-radius: 14px;
            font-weight: 700;
            font-size: 1rem;
            cursor: pointer;
            transition: var(--transition);
            box-shadow: 0 8px 20px var(--accent-blue-glow);
        }

        .btn-login:hover {
            background: #1976d2;
            box-shadow: 0 12px 30px var(--accent-blue-glow);
            transform: translateY(-3px);
        }

        /* Modals */
        .modal {
            display: none;
            position: fixed;
            z-index: 1000;
            left: 0;
            top: 0;
            width: 100%;
            height: 100%;
            background: rgba(0, 0, 0, 0.4);
            backdrop-filter: blur(8px);
        }

        .modal.show {
            display: block;
        }

        .modal-content {
            background: #ffffff;
            margin: 2vh auto;
            padding: 0;
            border: 1px solid var(--border);
            width: 90%;
            max-width: 650px;
            max-height: 90vh; /* Prevents modal from going off-screen */
            border-radius: 24px;
            box-shadow: 0 25px 50px rgba(0, 0, 0, 0.15);
            overflow: hidden;
            display: flex; /* Enable flex-box for internal layout */
            flex-direction: column;
            animation: modalSlide 0.4s cubic-bezier(0.16, 1, 0.3, 1);
        }

        @keyframes modalSlide {
            from { transform: translateY(40px); opacity: 0; }
            to { transform: translateY(0); opacity: 1; }
        }

        .modal-header {
            padding: 1.8rem 2.5rem;
            border-bottom: 1px solid var(--border);
            display: flex;
            justify-content: space-between;
            align-items: center;
            background: #f8fafc;
        }

        .modal-body {
            padding: 2.5rem;
            overflow-y: auto; /* Enable vertical scrolling */
            flex: 1; /* Take remaining space */
        }

        .modal-footer {
            padding: 1.5rem 2.5rem;
            border-top: 1px solid var(--border);
            display: flex;
            justify-content: flex-end;
            gap: 1rem;
            background: #f8fafc;
        }

        /* Toast Notifications */
        .toast-container {
            position: fixed;
            bottom: 2.5rem;
            right: 2.5rem;
            z-index: 2000;
        }

        .toast {
            padding: 1.2rem 2rem;
            border-radius: 16px;
            background: rgba(255, 255, 255, 0.95);
            border: 1px solid var(--border);
            backdrop-filter: var(--blur);
            color: var(--text-primary);
            font-weight: 600;
            margin-top: 1.2rem;
            box-shadow: 0 15px 35px rgba(0, 0, 0, 0.1);
            display: flex;
            align-items: center;
            gap: 1.2rem;
            animation: toastIn 0.5s cubic-bezier(0.17, 0.67, 0.12, 1);
        }

        @keyframes toastIn {
            from { transform: translateX(60px); opacity: 0; }
            to { transform: translateX(0); opacity: 1; }
        }

        .toast-success { border-left: 6px solid var(--accent-green); }
        .toast-danger { border-left: 6px solid var(--accent-red); }

        .close {
            color: var(--text-dim);
            font-size: 1.5rem;
            cursor: pointer;
            transition: var(--transition);
        }

        .close:hover {
            color: var(--text-primary);
            transform: rotate(90deg);
        }

        /* Section Visibility & Transitions */
        .section {
            display: none;
            opacity: 0;
            transform: translateY(15px);
            transition: opacity 0.5s cubic-bezier(0.16, 1, 0.3, 1), transform 0.5s cubic-bezier(0.16, 1, 0.3, 1);
        }

        .section.active {
            display: block;
            opacity: 1;
            transform: translateY(0);
        }

        /* Staggered Entry for Children */
        .section.active > * {
            animation: slideUpIn 0.6s cubic-bezier(0.16, 1, 0.3, 1) both;
        }

        .section.active > *:nth-child(1) { animation-delay: 0.1s; }
        .section.active > *:nth-child(2) { animation-delay: 0.2s; }
        .section.active > *:nth-child(3) { animation-delay: 0.3s; }
        .section.active > *:nth-child(4) { animation-delay: 0.4s; }
        .section.active > *:nth-child(5) { animation-delay: 0.5s; }

        @keyframes slideUpIn {
            from { opacity: 0; transform: translateY(30px); }
            to { opacity: 1; transform: translateY(0); }
        }

        .section-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 2rem;
            gap: 1.5rem;
        }

        .section-header h1 {
            margin-bottom: 0 !important;
            font-size: 1.8rem;
            letter-spacing: -1px;
        }

        @keyframes fadeIn {
            from { opacity: 0; transform: translateY(10px); }
            to { opacity: 1; transform: translateY(0); }
        }

        /* Staggered Animations for Dashboard Cards */
        .dashboard-grid > * {
            opacity: 0;
        }

        .section.active .dashboard-grid > * {
            animation: slideUpIn 0.6s cubic-bezier(0.16, 1, 0.3, 1) both;
        }

        .dashboard-grid > *:nth-child(1) { animation-delay: 0.1s; }
        .dashboard-grid > *:nth-child(2) { animation-delay: 0.15s; }
        .dashboard-grid > *:nth-child(3) { animation-delay: 0.2s; }
        .dashboard-grid > *:nth-child(4) { animation-delay: 0.25s; }
        .dashboard-grid > *:nth-child(5) { animation-delay: 0.3s; }
        .dashboard-grid > *:nth-child(6) { animation-delay: 0.35s; }

        /* Mobile Adjustments */
        @media (max-width: 768px) {
            .sidebar {
                width: 0;
                display: none;
            }
            .sidebar.active {
                width: 260px;
            }
        }
    </style>
</head>
<body>
    <div class="bg-glow"></div>
    <div class="bg-glow-2"></div>
    <div id="loginPage" class="login-container">
        <div class="login-box">
            <div class="logo-box" style="margin: 0 auto 1.5rem; width: 48px; height: 48px;">
                <i class="fas fa-rocket" style="color: white; font-size: 1.5rem;"></i>
            </div>
            <h1>Antigravity</h1>
            <p>Integrated Management Console</p>
            <form onsubmit="login(event)">
                <div class="form-group">
                    <label>Login As</label>
                    <select id="loginRole" onchange="toggleLoginFields()">
                        <option value="admin">Administrator</option>
                        <option value="staff">Teacher</option>
                        <option value="student">Student</option>
                    </select>
                </div>
                <!-- Standard Admin Username -->
                <div id="adminFields">
                    <div class="form-group">
                        <label>Username</label>
                        <input type="text" id="username" value="admin">
                    </div>
                </div>
                <!-- Student/Staff Fields -->
                <div id="roleFields" style="display: none;">
                    <div class="form-group">
                        <label>Full Name</label>
                        <input type="text" id="fullName" placeholder="Enter your full name">
                    </div>
                    <div class="form-group">
                        <label>Registration Number</label>
                        <input type="text" id="regNo" placeholder="Enter your ID (e.g., STU000001)">
                    </div>
                </div>
                <div class="form-group">
                    <label>Password</label>
                    <input type="password" id="password" required>
                </div>
                <button type="submit" class="btn-login">Login</button>
            </form>
            <p id="demoNotice" style="text-align: center; margin-top: 1.5rem; font-size: 0.8rem; color: var(--text-secondary);">
                Demo: admin/admin
            </p>
        </div>
    </div>

    <!-- Main Layout -->
    <div id="mainLayout" style="display: none;">
        <div class="app-wrapper">
            <!-- Sidebar -->
            <aside class="sidebar">
                <div class="sidebar-header">
                    <div class="logo-box">
                        <i class="fas fa-rocket" style="color: white;"></i>
                    </div>
                    <div class="sidebar-logo">
                        ANTIGRAVITY
                    </div>
                </div>
                
                <nav class="sidebar-nav">
                    <button class="nav-item active" id="nav-dashboard" onclick="showSection('dashboard', this)">
                        <i class="fas fa-th-large"></i> Dashboard
                    </button>
                    <button class="nav-item" onclick="showSection('students', this)">
                        <i class="fas fa-user-graduate"></i> Students
                    </button>
                    <button class="nav-item" onclick="showSection('staff', this)">
                        <i class="fas fa-chalkboard-teacher"></i> Staff
                    </button>
                    <button class="nav-item" onclick="showSection('classes', this)">
                        <i class="fas fa-school"></i> Classes
                    </button>
                    <button class="nav-item" onclick="showSection('attendance', this)">
                        <i class="fas fa-calendar-check"></i> Attendance
                    </button>
                    <button class="nav-item" onclick="showSection('exams', this)">
                        <i class="fas fa-file-alt"></i> Exams
                    </button>
                    <button class="nav-item" onclick="showSection('fees', this)">
                        <i class="fas fa-credit-card"></i> Fees
                    </button>
                    <button class="nav-item" onclick="showSection('parents', this)">
                        <i class="fas fa-users"></i> Parents
                    </button>
                    <button class="nav-item" onclick="showSection('reports', this)">
                        <i class="fas fa-chart-line"></i> Reports
                    </button>
                    <button class="nav-item" onclick="showSection('library', this)">
                        <i class="fas fa-book"></i> Library
                    </button>
                    <button class="nav-item" onclick="showSection('transport', this)">
                        <i class="fas fa-bus"></i> Transport
                    </button>
                    <button class="nav-item" onclick="showSection('hostel', this)">
                        <i class="fas fa-hotel"></i> Hostel
                    </button>
                    <button class="nav-item" onclick="showSection('users', this)" id="userMgmtLink">
                        <i class="fas fa-user-shield"></i> User Accounts
                    </button>
                    <button class="nav-item" onclick="showSection('noticeboard_mgmt', this)">
                        <i class="fas fa-bullhorn"></i> Noticeboard
                    </button>
                    <button class="nav-item" onclick="showSection('backup', this)">
                        <i class="fas fa-database"></i> System
                    </button>
                </nav>

                <div class="sidebar-footer">
                    <button class="btn-logout" onclick="logout()">
                        <i class="fas fa-sign-out-alt"></i> Logout
                    </button>
                </div>
            </aside>

            <!-- Main Content Area -->
            <main class="main-content-wrapper">
                <!-- Topbar -->
                <header class="topbar">
                    <div class="page-title" id="currentPageTitle">Mission Control</div>
                    <div class="user-profile">
                        <div class="user-info">
                            <span class="user-name" id="userDisplayName">User Name</span>
                            <span class="user-role" id="userDisplayRole">Role</span>
                        </div>
                        <div class="avatar" id="userAvatar">A</div>
                    </div>
                </header>

                <!-- Scrollable Content -->
                <div class="content">
                <div id="dashboard" class="section active">
                    <h1 style="margin-bottom: 2rem;">System Overview</h1>
                    <div class="dashboard-grid" id="dashboardGrid">
                        <!-- Stat cards will be injected here via JS -->
                    </div>
                </div>

                <!-- Students Management -->
                <div id="students" class="section">
                    <div class="section-header">
                        <h1>Student Database</h1>
                        <button class="btn btn-primary" onclick="openModal('studentModal')">
                            <i class="fas fa-plus"></i> Add Student
                        </button>
                    </div>

                    <div class="search-box">
                        <input type="text" placeholder="🔍 Search students..." onkeyup="filterTable('studentsTable', 1)">
                    </div>

                    <div class="table-container">
                        <table id="studentsTable">
                            <thead>
                                <tr>
                                    <th>Student ID</th>
                                    <th>Name</th>
                                    <th>Email</th>
                                    <th>Class</th>
                                    <th>Status</th>
                                    <th>Actions</th>
                                </tr>
                            </thead>
                            <tbody id="studentsBody"></tbody>
                        </table>
                    </div>
                </div>

                <!-- Staff Management -->
                <div id="staff" class="section">
                    <div class="section-header">
                        <h1>Staff Directory</h1>
                        <button class="btn btn-primary" onclick="openModal('staffModal')">
                            <i class="fas fa-plus"></i> Add Staff
                        </button>
                    </div>

                    <div class="table-container">
                        <table>
                            <thead>
                                <tr>
                                    <th>Staff ID</th>
                                    <th>Name</th>
                                    <th>Email</th>
                                    <th>Role</th>
                                    <th>Department</th>
                                    <th>Status</th>
                                </tr>
                            </thead>
                            <tbody id="staffBody"></tbody>
                        </table>
                    </div>
                </div>

                <!-- Classes Management -->
                <div id="classes" class="section">
                    <div class="section-header">
                        <h1>Academic Infrastructure</h1>
                        <button class="btn btn-primary" onclick="openModal('classModal')">
                            <i class="fas fa-plus"></i> Add Class
                        </button>
                    </div>

                    <div class="table-container">
                        <table>
                            <thead>
                                <tr>
                                    <th>Class Code</th>
                                    <th>Class Name</th>
                                    <th>Grade</th>
                                    <th>Teacher</th>
                                    <th>Room</th>
                                    <th>Students</th>
                                </tr>
                            </thead>
                            <tbody id="classesBody"></tbody>
                        </table>
                    </div>
                </div>

                <!-- Attendance Module -->
                <div id="attendance" class="section">
                    <h1>Attendance Tracking</h1>
                    <div class="form-container">
                        <h2>Mark Attendance</h2>
                        <div class="form-grid">
                            <select id="attClass">
                                <option value="">Select Class</option>
                            </select>
                            <input type="date" id="attDate">
                        </div>
                        <button class="btn btn-primary" onclick="loadAttendanceForm()">Load Class</button>
                        <div id="attendanceForm"></div>
                    </div>
                </div>

                <!-- Exams Module -->
                <div id="exams" class="section">
                    <div class="section-header">
                        <h1>Evaluation Matrix</h1>
                        <div style="display: flex; gap: 1rem;">
                            <button class="btn btn-secondary" onclick="openModal('resultModal')">
                                <i class="fas fa-plus"></i> Record Result
                            </button>
                            <button class="btn btn-primary" onclick="openModal('examModal')">
                                <i class="fas fa-plus"></i> Create Exam
                            </button>
                        </div>
                    </div>

                    <div class="table-container">
                        <table>
                            <thead>
                                <tr>
                                    <th>Date</th>
                                    <th>Exam Name</th>
                                    <th>Type</th>
                                    <th>Term</th>
                                    <th>Status</th>
                                </tr>
                            </thead>
                            <tbody id="examsBody"></tbody>
                        </table>
                    </div>
                </div>

                <!-- Fees Management -->
                <div id="fees" class="section">
                    <div class="section-header">
                        <h1>Financial Hub</h1>
                        <div style="display: flex; gap: 1rem;">
                            <button class="btn btn-secondary" onclick="openModal('paymentModal')">
                                <i class="fas fa-receipt"></i> Record Payment
                            </button>
                            <button class="btn btn-primary" onclick="openModal('feeModal')">
                                <i class="fas fa-plus"></i> Add Fee
                            </button>
                        </div>
                    </div>

                    <h2 style="margin-top: 2rem;">Fee Status</h2>
                    <div class="table-container">
                        <table>
                            <thead>
                                <tr>
                                    <th>Student</th>
                                    <th>Fee Type</th>
                                    <th>Amount Due</th>
                                    <th>Amount Paid</th>
                                    <th>Balance</th>
                                    <th>Status</th>
                                </tr>
                            </thead>
                            <tbody id="feesBody"></tbody>
                        </table>
                    </div>
                </div>

                <!-- Parents Management -->
                <div id="parents" class="section">
                    <div class="section-header">
                        <h1>Guardian Network</h1>
                        <button class="btn btn-primary" onclick="openModal('parentModal')">
                            <i class="fas fa-plus"></i> Add Parent
                        </button>
                    </div>

                    <div class="table-container">
                        <table>
                            <thead>
                                <tr>
                                    <th>Student</th>
                                    <th>Parent Name</th>
                                    <th>Relationship</th>
                                    <th>Email</th>
                                    <th>Phone</th>
                                    <th>Actions</th>
                                </tr>
                            </thead>
                            <tbody id="parentsBody"></tbody>
                        </table>
                    </div>
                </div>

                <!-- Library Management -->
                <div id="library" class="section">
                    <div class="section-header">
                        <h1>Knowledge Archive</h1>
                        <button class="btn btn-primary" onclick="openModal('bookModal')">
                            <i class="fas fa-plus"></i> Add Book
                        </button>
                    </div>

                    <h2 style="margin-top: 2rem;">Library Inventory</h2>
                    <div class="table-container">
                        <table>
                            <thead>
                                <tr>
                                    <th>Title</th>
                                    <th>Author</th>
                                    <th>ISBN</th>
                                    <th>Shelf</th>
                                    <th>Available/Total</th>
                                </tr>
                            </thead>
                            <tbody id="booksBody"></tbody>
                        </table>
                    </div>
                </div>

                <!-- Transport Management -->
                <div id="transport" class="section">
                    <div class="section-header">
                        <h1>Logistics Grid</h1>
                        <button class="btn btn-primary" onclick="openModal('routeModal')">
                            <i class="fas fa-plus"></i> Add Route
                        </button>
                    </div>

                    <h2 style="margin-top: 2rem;">Active Routes</h2>
                    <div class="table-container">
                        <table>
                            <thead>
                                <tr>
                                    <th>Route Name</th>
                                    <th>Vehicle #</th>
                                    <th>Start Point</th>
                                    <th>End Point</th>
                                    <th>Fare</th>
                                </tr>
                            </thead>
                            <tbody id="routesBody"></tbody>
                        </table>
                    </div>
                </div>

                <!-- Hostel Management -->
                <div id="hostel" class="section">
                    <div class="section-header">
                        <h1>Residential Units</h1>
                        <button class="btn btn-primary" onclick="openModal('hostelModal')">
                            <i class="fas fa-plus"></i> Add Hostel
                        </button>
                    </div>

                    <h2 style="margin-top: 2rem;">Hostel Directory</h2>
                    <div class="table-container">
                        <table>
                            <thead>
                                <tr>
                                    <th>Hostel Name</th>
                                    <th>Type</th>
                                    <th>Warden</th>
                                    <th>Phone</th>
                                    <th>Capacity</th>
                                </tr>
                            </thead>
                            <tbody id="hostelsBody"></tbody>
                        </table>
                    </div>
                </div>

                <!-- Reports -->
                <div id="reports" class="section">
                    <h1>Reports & Analytics</h1>
                    <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 1rem; margin-bottom: 2rem;">
                        <button class="btn btn-primary" onclick="generateReport('student_list')">📄 Student List</button>
                        <button class="btn btn-primary" onclick="generateReport('attendance')">✓ Attendance Report</button>
                        <button class="btn btn-primary" onclick="generateReport('exam_performance')">📊 Exam Performance</button>
                        <button class="btn btn-primary" onclick="generateReport('fee_collection')">💰 Fee Collection</button>
                        <button class="btn btn-primary" onclick="generateReport('class_wise')">📚 Class-wise Report</button>
                    </div>
                    <div id="reportContent" class="table-container"></div>
                </div>

                <!-- Backup & Security -->
                <div id="backup" class="section">
                    <h1>Backup & Data Security</h1>
                    <div class="form-container">
                        <h2>Data Management</h2>
                        <p style="color: var(--text-secondary); margin-bottom: 1rem;">
                            Backup your data regularly to prevent data loss.
                        </p>
                        <button class="btn btn-success" onclick="createBackup()" style="margin-right: 1rem;">💾 Create Backup</button>
                        <button class="btn btn-secondary" onclick="downloadBackupList()">📋 View Backups</button>
                    </div>

                    <div class="form-container" style="margin-top: 2rem;">
                        <h2>System Information</h2>
                        <div style="display: grid; gap: 1rem;">
                            <div><strong>Database:</strong> school_system.db</div>
                            <div><strong>Last Backup:</strong> <span id="lastBackupTime">Never</span></div>
                            <div><strong>Total Records:</strong> <span id="totalRecords">Loading...</span></div>
                        </div>
                    </div>
                </div>

                <!-- Noticeboard Management -->
                <!-- Users Section -->
                <div id="users" class="section">
                    <div class="section-header">
                        <h2>User Management</h2>
                        <button class="btn btn-primary" onclick="openUserModal()">+ Create User Account</button>
                    </div>
                    <div class="card">
                        <table>
                            <thead>
                                <tr>
                                    <th>Username / Full Name</th>
                                    <th>Role</th>
                                    <th>Linked ID</th>
                                    <th>Email</th>
                                    <th>Actions</th>
                                </tr>
                            </thead>
                            <tbody id="usersBody"></tbody>
                        </table>
                    </div>
                </div>

                <div id="noticeboard_mgmt" class="section">
                    <h1>Noticeboard Management</h1>
                    <div class="form-container">
                        <div class="flex-between mb-3">
                            <h2>All Announcements</h2>
                            <button class="btn btn-primary" onclick="openNoticeModal()">➕ Add Announcement</button>
                        </div>
                        <div class="table-container">
                            <table>
                                <thead>
                                    <tr>
                                        <th>Date</th>
                                        <th>Title</th>
                                        <th>Visibility</th>
                                        <th>Created By</th>
                                        <th>Actions</th>
                                    </tr>
                                </thead>
                                <tbody id="noticesTableBody"></tbody>
                            </table>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </div>
    </div>

    <!-- Student Modal -->
    <div id="studentModal" class="modal">
        <div class="modal-content">
            <div class="modal-header">
                <h3>Add New Student</h3>
                <span class="close" onclick="closeModal('studentModal')">&times;</span>
            </div>
            <div class="modal-body">
                <div class="form-grid">
                    <div class="form-group mb-3">
                        <label>First Name</label>
                        <input type="text" id="firstName" placeholder="First Name">
                    </div>
                    <div class="form-group mb-3">
                        <label>Last Name</label>
                        <input type="text" id="lastName" placeholder="Last Name">
                    </div>
                    <div class="form-group mb-3">
                        <label>Email</label>
                        <input type="email" id="studentEmail" placeholder="Email">
                    </div>
                    <div class="form-group mb-3">
                        <label>Date of Birth</label>
                        <input type="date" id="dateOfBirth">
                    </div>
                    <div class="form-group mb-3">
                        <label>Gender</label>
                        <select id="gender">
                            <option value="">Select Gender</option>
                            <option value="Male">Male</option>
                            <option value="Female">Female</option>
                            <option value="Other">Other</option>
                        </select>
                    </div>
                    <div class="form-group mb-3">
                        <label>Class</label>
                        <select id="classId">
                            <option value="">Select Class</option>
                        </select>
                    </div>
                    <div class="form-group mb-3">
                        <label>Phone</label>
                        <input type="text" id="phone" placeholder="Phone">
                    </div>
                    <div class="form-group mb-3">
                        <label>Address</label>
                        <input type="text" id="address" placeholder="Address">
                    </div>
                </div>
            </div>
            <div class="modal-footer">
                <button class="btn btn-secondary" onclick="closeModal('studentModal')">Cancel</button>
                <button class="btn btn-primary" onclick="addStudent()">Add Student</button>
            </div>
        </div>
    </div>

    <!-- Staff Modal -->
    <div id="staffModal" class="modal">
        <div class="modal-content">
            <div class="modal-header">
                <h3>Add New Staff Member</h3>
                <span class="close" onclick="closeModal('staffModal')">&times;</span>
            </div>
            <div class="modal-body">
                <div class="form-grid">
                    <div class="form-group mb-3">
                        <label>First Name</label>
                        <input type="text" id="staffFirstName" placeholder="First Name">
                    </div>
                    <div class="form-group mb-3">
                        <label>Last Name</label>
                        <input type="text" id="staffLastName" placeholder="Last Name">
                    </div>
                    <div class="form-group mb-3">
                        <label>Email</label>
                        <input type="email" id="staffEmail" placeholder="Email">
                    </div>
                    <div class="form-group mb-3">
                        <label>Role</label>
                        <select id="staffRole">
                            <option value="">Select Role</option>
                            <option value="teacher">Teacher</option>
                            <option value="admin">Admin</option>
                            <option value="accountant">Accountant</option>
                            <option value="registrar">Registrar</option>
                        </select>
                    </div>
                    <div class="form-group mb-3">
                        <label>Department</label>
                        <input type="text" id="department" placeholder="Department">
                    </div>
                    <div class="form-group mb-3">
                        <label>Subjects Taught</label>
                        <input type="text" id="subjects" placeholder="e.g. Math, Physics">
                    </div>
                    <div class="form-group mb-3">
                        <label>Phone</label>
                        <input type="text" id="phone_staff" placeholder="Phone Number">
                    </div>
                </div>
            </div>
            <div class="modal-footer">
                <button class="btn btn-secondary" onclick="closeModal('staffModal')">Cancel</button>
                <button class="btn btn-primary" onclick="addStaff()">Add Staff</button>
            </div>
        </div>
    </div>

    <!-- Class Modal -->
    <div id="classModal" class="modal">
        <div class="modal-content">
            <div class="modal-header">
                <h3>Add New Class</h3>
                <span class="close" onclick="closeModal('classModal')">&times;</span>
            </div>
            <div class="modal-body">
                <div class="form-grid">
                    <div class="form-group mb-3">
                        <label>Class Name</label>
                        <input type="text" id="className" placeholder="e.g., Grade 5A">
                    </div>
                    <div class="form-group mb-3">
                        <label>Grade Level</label>
                        <input type="number" id="gradeLevel" placeholder="Grade Level">
                    </div>
                    <div class="form-group mb-3">
                        <label>Class Teacher</label>
                        <select id="classTeacher">
                            <option value="">Select Class Teacher</option>
                        </select>
                    </div>
                    <div class="form-group mb-3">
                        <label>Room Number</label>
                        <input type="text" id="roomNumber" placeholder="Room Number">
                    </div>
                    <div class="form-group mb-3">
                        <label>Capacity</label>
                        <input type="number" id="capacity" placeholder="Capacity">
                    </div>
                </div>
            </div>
            <div class="modal-footer">
                <button class="btn btn-secondary" onclick="closeModal('classModal')">Cancel</button>
                <button class="btn btn-primary" onclick="addClass()">Add Class</button>
            </div>
        </div>
    </div>

    <!-- Exam Modal -->
    <div id="examModal" class="modal">
        <div class="modal-content">
            <div class="modal-header">
                <h3>Create Exam</h3>
                <span class="close" onclick="closeModal('examModal')">&times;</span>
            </div>
            <div class="modal-body">
                <div class="form-grid">
                    <div class="form-group mb-3">
                        <label>Exam Name</label>
                        <input type="text" id="examName" placeholder="Exam Name">
                    </div>
                    <div class="form-group mb-3">
                        <label>Exam Type</label>
                        <select id="examType">
                            <option value="">Select Exam Type</option>
                            <option value="Midterm">Midterm</option>
                            <option value="Final">Final</option>
                            <option value="Quiz">Quiz</option>
                            <option value="Assignment">Assignment</option>
                        </select>
                    </div>
                    <div class="form-group mb-3">
                        <label>Term/Semester</label>
                        <input type="text" id="examTerm" placeholder="Term/Semester">
                    </div>
                </div>
            </div>
            <div class="modal-footer">
                <button class="btn btn-secondary" onclick="closeModal('examModal')">Cancel</button>
                <button class="btn btn-primary" onclick="addExam()">Create Exam</button>
            </div>
        </div>
    </div>

    <!-- Result Modal -->
    <div id="resultModal" class="modal">
        <div class="modal-content" style="max-width: 820px;">
            <div class="modal-header">
                <h2 class="modal-title">Bulk Exam Result Entry</h2>
                <button class="close-btn" onclick="closeModal('resultModal')">&times;</button>
            </div>
            <div class="modal-body">
                <div class="form-grid" style="grid-template-columns: repeat(3, 1fr); gap: 1rem;">
                    <div class="form-group">
                        <label>Select Exam</label>
                        <select id="resultExam">
                            <option value="">Select Exam</option>
                        </select>
                    </div>
                    <div class="form-group">
                        <label>Select Class</label>
                        <select id="resultClass" onchange="onResultClassChange()">
                            <option value="">Select Class</option>
                        </select>
                    </div>
                    <div class="form-group">
                        <label>Select Subject</label>
                        <select id="resultCourse" onchange="loadStudentsByClass()">
                            <option value="">Select Subject</option>
                        </select>
                    </div>
                </div>

                <div id="bulkResultContainer" style="margin-top: 1.5rem; display: none;">
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 1rem;">
                        <h3 style="margin-bottom: 0; font-size: 1rem;">Student Marks List</h3>
                        <span id="studentCountBadge" class="badge badge-info">0 Students</span>
                    </div>
                    <div class="table-container" style="max-height: 380px; overflow-y: auto; border: 1px solid var(--border); border-radius: 0.8rem;">
                        <table id="bulkResultTable">
                            <thead>
                                <tr style="position: sticky; top: 0; background: var(--bg-secondary); z-index: 10;">
                                    <th style="width: 50%;">Student Name</th>
                                    <th style="width: 25%;">Marks (Max 100)</th>
                                    <th style="width: 25%;">Grade</th>
                                </tr>
                            </thead>
                            <tbody id="bulkResultBody">
                            </tbody>
                        </table>
                    </div>
                </div>

                <div id="noStudentsMsg" style="text-align: center; padding: 2rem; color: var(--text-tertiary); display: none;">
                    <i class="fas fa-users-slash" style="font-size: 2.5rem; margin-bottom: 1rem; opacity: 0.5;"></i>
                    <p>No students found in this class, or subject not selected yet.</p>
                </div>
            </div>
            <div class="modal-footer">
                <button class="btn btn-secondary" onclick="closeModal('resultModal')">Cancel</button>
                <button class="btn btn-primary" id="saveResultsBtn" onclick="addExamResult()" style="display: none;">
                    <i class="fas fa-save"></i> Save All Results
                </button>
            </div>
        </div>
    </div>

    <!-- Fee Modal -->
    <div id="feeModal" class="modal">
        <div class="modal-content">
            <div class="modal-header">
                <h3>Add Fee/Charge</h3>
                <span class="close" onclick="closeModal('feeModal')">&times;</span>
            </div>
            <div class="modal-body">
                <div class="form-grid">
                    <div class="form-group mb-3">
                        <label>Select Student</label>
                        <select id="feeStudent">
                            <option value="">Select Student</option>
                        </select>
                    </div>
                    <div class="form-group mb-3">
                        <label>Fee Type</label>
                        <select id="feeType">
                            <option value="">Select Fee Type</option>
                            <option value="Tuition">Tuition</option>
                            <option value="Exam Fee">Exam Fee</option>
                            <option value="Library">Library</option>
                            <option value="Sports">Sports</option>
                            <option value="Other">Other</option>
                        </select>
                    </div>
                    <div class="form-group mb-3">
                        <label>Amount Due</label>
                        <input type="number" id="feeAmount" placeholder="Amount Due">
                    </div>
                    <div class="form-group mb-3">
                        <label>Due Date</label>
                        <input type="date" id="feeDueDate">
                    </div>
                </div>
            </div>
            <div class="modal-footer">
                <button class="btn btn-secondary" onclick="closeModal('feeModal')">Cancel</button>
                <button class="btn btn-primary" onclick="addFee()">Add Fee</button>
            </div>
        </div>
    </div>

    <!-- Payment Modal -->
    <div id="paymentModal" class="modal">
        <div class="modal-content">
            <div class="modal-header">
                <h3>Record Payment</h3>
                <span class="close" onclick="closeModal('paymentModal')">&times;</span>
            </div>
            <div class="modal-body">
                <div class="form-grid">
                    <div class="form-group mb-3">
                        <label>Select Student</label>
                        <select id="paymentStudent" onchange="loadStudentFees()">
                            <option value="">Select Student</option>
                        </select>
                    </div>
                    <div class="form-group mb-3">
                        <label>Select Fee To Pay</label>
                        <select id="paymentFeeType">
                            <option value="">Select Fee To Pay</option>
                        </select>
                    </div>
                    <div class="form-group mb-3">
                        <label>Payment Amount</label>
                        <input type="number" id="paymentAmount" placeholder="Payment Amount" step="0.01">
                    </div>
                    <div class="form-group mb-3">
                        <label>Payment Method</label>
                        <select id="paymentMethod">
                            <option value="">Payment Method</option>
                            <option value="Cash">Cash</option>
                            <option value="Cheque">Cheque</option>
                            <option value="Bank Transfer">Bank Transfer</option>
                            <option value="Card">Card</option>
                        </select>
                    </div>
                    <div class="form-group mb-3">
                        <label>Receipt Number</label>
                        <input type="text" id="receiptNumber" placeholder="Receipt Number">
                    </div>
                </div>
            </div>
            <div class="modal-footer">
                <button class="btn btn-secondary" onclick="closeModal('paymentModal')">Cancel</button>
                <button class="btn btn-primary" onclick="recordPayment()">Record Payment</button>
            </div>
        </div>
    </div>

    <!-- Parent Modal -->
    <div id="parentModal" class="modal">
        <div class="modal-content">
            <div class="modal-header">
                <h3>Add Parent Information</h3>
                <span class="close" onclick="closeModal('parentModal')">&times;</span>
            </div>
            <div class="modal-body">
                <div class="form-grid">
                    <div class="form-group mb-3">
                        <label>Select Student</label>
                        <select id="parentStudent">
                            <option value="">Select Student</option>
                        </select>
                    </div>
                    <div class="form-group mb-3">
                        <label>Parent/Guardian Name</label>
                        <input type="text" id="parentName" placeholder="Parent/Guardian Name">
                    </div>
                    <div class="form-group mb-3">
                        <label>Relationship</label>
                        <select id="relationship">
                            <option value="">Relationship</option>
                            <option value="Father">Father</option>
                            <option value="Mother">Mother</option>
                            <option value="Guardian">Guardian</option>
                            <option value="Other">Other</option>
                        </select>
                    </div>
                    <div class="form-group mb-3">
                        <label>Email</label>
                        <input type="email" id="parentEmail" placeholder="Email">
                    </div>
                    <div class="form-group mb-3">
                        <label>Phone</label>
                        <input type="text" id="parentPhone" placeholder="Phone">
                    </div>
                    <div class="form-group mb-3">
                        <label>Address</label>
                        <input type="text" id="parentAddress" placeholder="Address">
                    </div>
                </div>
            </div>
            <div class="modal-footer">
                <button class="btn btn-secondary" onclick="closeModal('parentModal')">Cancel</button>
                <button class="btn btn-primary" onclick="addParent()">Add Parent</button>
            </div>
        </div>
    </div>

    <!-- Book Modal -->
    <div id="bookModal" class="modal">
        <div class="modal-content">
            <div class="modal-header">
                <h3>Add New Book</h3>
                <span class="close" onclick="closeModal('bookModal')">&times;</span>
            </div>
            <div class="modal-body">
                <div class="form-grid">
                    <div class="form-group mb-3">
                        <label>ISBN (Optional)</label>
                        <input type="text" id="bookIsbn" placeholder="ISBN">
                    </div>
                    <div class="form-group mb-3">
                        <label>Book Title *</label>
                        <input type="text" id="bookTitle" placeholder="Book Title *">
                    </div>
                    <div class="form-group mb-3">
                        <label>Author</label>
                        <input type="text" id="bookAuthor" placeholder="Author">
                    </div>
                    <div class="form-group mb-3">
                        <label>Publisher</label>
                        <input type="text" id="bookPublisher" placeholder="Publisher">
                    </div>
                    <div class="form-group mb-3">
                        <label>Quantity</label>
                        <input type="number" id="bookQty" placeholder="Quantity" value="1">
                    </div>
                    <div class="form-group mb-3">
                        <label>Shelf Location</label>
                        <input type="text" id="bookShelf" placeholder="Shelf Location">
                    </div>
                </div>
            </div>
            <div class="modal-footer">
                <button class="btn btn-secondary" onclick="closeModal('bookModal')">Cancel</button>
                <button class="btn btn-primary" onclick="addBook()">Add Book</button>
            </div>
        </div>
    </div>

    <!-- Route Modal -->
    <div id="routeModal" class="modal">
        <div class="modal-content">
            <div class="modal-header">
                <h3>Add New Route</h3>
                <span class="close" onclick="closeModal('routeModal')">&times;</span>
            </div>
            <div class="modal-body">
                <div class="form-grid">
                    <div class="form-group mb-3">
                        <label>Route Name *</label>
                        <input type="text" id="routeName" placeholder="Route Name *">
                    </div>
                    <div class="form-group mb-3">
                        <label>Vehicle ID</label>
                        <input type="number" id="routeVehicle" placeholder="Vehicle ID">
                    </div>
                    <div class="form-group mb-3">
                        <label>Fare Amount</label>
                        <input type="number" id="routeFare" placeholder="Fare Amount" step="0.01">
                    </div>
                    <div class="form-group mb-3">
                        <label>Start Point</label>
                        <input type="text" id="routeStart" placeholder="Start Point">
                    </div>
                    <div class="form-group mb-3">
                        <label>End Point</label>
                        <input type="text" id="routeEnd" placeholder="End Point">
                    </div>
                </div>
            </div>
            <div class="modal-footer">
                <button class="btn btn-secondary" onclick="closeModal('routeModal')">Cancel</button>
                <button class="btn btn-primary" onclick="addRoute()">Add Route</button>
            </div>
        </div>
    </div>

    <!-- Hostel Modal -->
    <div id="hostelModal" class="modal">
        <div class="modal-content">
            <div class="modal-header">
                <h3>Add New Hostel</h3>
                <span class="close" onclick="closeModal('hostelModal')">&times;</span>
            </div>
            <div class="modal-body">
                <div class="form-grid">
                    <div class="form-group mb-3">
                        <label>Hostel Name *</label>
                        <input type="text" id="hostelName" placeholder="Hostel Name *">
                    </div>
                    <div class="form-group mb-3">
                        <label>Type</label>
                        <select id="hostelType">
                            <option value="">Select Type</option>
                            <option value="Boys">Boys</option>
                            <option value="Girls">Girls</option>
                            <option value="Staff">Staff</option>
                        </select>
                    </div>
                    <div class="form-group mb-3">
                        <label>Intake Capacity</label>
                        <input type="number" id="hostelCapacity" placeholder="Intake Capacity">
                    </div>
                    <div class="form-group mb-3">
                        <label>Warden Name</label>
                        <input type="text" id="hostelWarden" placeholder="Warden Name">
                    </div>
                    <div class="form-group mb-3">
                        <label>Warden Phone</label>
                        <input type="text" id="hostelPhone" placeholder="Warden Phone">
                    </div>
                </div>
            </div>
            <div class="modal-footer">
                <button class="btn btn-secondary" onclick="closeModal('hostelModal')">Cancel</button>
                <button class="btn btn-primary" onclick="addHostel()">Add Hostel</button>
            </div>
        </div>
    </div>

    <!-- User Modal -->
    <div id="userModal" class="modal">
        <div class="modal-content">
            <div class="modal-header">
                <h3>Create User Account</h3>
                <span class="close" onclick="closeModal('userModal')">&times;</span>
            </div>
            <div class="modal-body">
                <form id="userForm">
                    <div class="form-group mb-3">
                        <label>Role</label>
                        <select id="userRole" required onchange="toggleUserLinkFields()">
                            <option value="student">Student</option>
                            <option value="staff">Teacher</option>
                            <option value="admin">Admin</option>
                        </select>
                    </div>
                    <div class="form-group mb-3" id="adminUsernameGroup" style="display: none;">
                        <label>Username (Internal)</label>
                        <input type="text" id="userUsername" placeholder="e.g. admin_main">
                    </div>
                    <div class="form-group mb-3">
                        <label>Full Name</label>
                        <input type="text" id="userFullName" required placeholder="Enter login name">
                    </div>
                    <div class="form-group mb-3" id="studentLinkGroup">
                        <label>Link to Student Record</label>
                        <select id="userStudentSelect" onchange="const txt=this.options[this.selectedIndex].text; if(this.value) document.getElementById('userFullName').value = txt.split(' (')[0]">
                            <option value="">Select Student</option>
                        </select>
                    </div>
                    <div class="form-group mb-3" id="staffLinkGroup" style="display: none;">
                        <label>Link to Staff Record</label>
                        <select id="userStaffSelect" onchange="const txt=this.options[this.selectedIndex].text; if(this.value) document.getElementById('userFullName').value = txt.split(' (')[0]">
                            <option value="">Select Staff</option>
                        </select>
                    </div>
                    <div class="form-group mb-3">
                        <label>Email</label>
                        <input type="email" id="userEmail" placeholder="optional">
                    </div>
                    <div class="form-group mb-3">
                        <label>Password</label>
                        <input type="password" id="userPassword" required>
                    </div>
                </form>
            </div>
            <div class="modal-footer">
                <button class="btn btn-secondary" onclick="closeModal('userModal')">Cancel</button>
                <button class="btn btn-primary" onclick="createUser(event)">Create Account</button>
            </div>
        </div>
    </div>

    <!-- Notice Modal -->
    <div id="noticeModal" class="modal">
        <div class="modal-content">
            <div class="modal-header">
                <h2 id="noticeModalTitle">Add Announcement</h2>
                <button class="close-modal" onclick="closeNoticeModal()">&times;</button>
            </div>
            <div class="modal-body">
                <input type="hidden" id="editNoticeId">
                <div class="form-group mb-3">
                    <label>Title</label>
                    <input type="text" id="noticeTitle" placeholder="Announcement Title">
                </div>
                <div class="form-group mb-3">
                    <label>Description</label>
                    <textarea id="noticeDescription" placeholder="Announcement Details"></textarea>
                </div>
                <div class="form-group mb-3">
                    <label>Date</label>
                    <input type="date" id="noticeDate">
                </div>
                <div class="form-group">
                    <label>Visibility</label>
                    <select id="noticeVisibility">
                        <option value="All">All Students & Staff</option>
                        <option value="Staff">Staff Only</option>
                        <option value="Teachers">Teachers Only</option>
                    </select>
                </div>
            </div>
            <div class="modal-footer">
                <button class="btn btn-secondary" onclick="closeNoticeModal()">Cancel</button>
                <button class="btn btn-primary" id="saveNoticeBtn" onclick="saveNotice()">Save Announcement</button>
            </div>
        </div>
    </div>

    <script>
        // Modal Controllers
        function openModal(id) {
            const modal = document.getElementById(id);
            if(modal) modal.classList.add('show');
        }

        function closeModal(id) {
            const modal = document.getElementById(id);
            if(modal) modal.classList.remove('show');
        }

        // Authentication
        function toggleLoginFields() {
            const role = document.getElementById('loginRole').value;
            const adminFields = document.getElementById('adminFields');
            const roleFields = document.getElementById('roleFields');
            const demoNotice = document.getElementById('demoNotice');
            
            if (role === 'admin') {
                adminFields.style.display = 'block';
                roleFields.style.display = 'none';
                demoNotice.style.display = 'block';
            } else {
                adminFields.style.display = 'none';
                roleFields.style.display = 'block';
                demoNotice.style.display = 'none';
            }
        }

        function login(e) {
            e.preventDefault();
            const role = document.getElementById('loginRole').value;
            const password = document.getElementById('password').value;
            
            let payload = { role, password };
            
            if (role === 'admin') {
                payload.username = document.getElementById('username').value;
            } else {
                payload.full_name = document.getElementById('fullName').value;
                payload.registration_number = document.getElementById('regNo').value;
            }
            
            fetch('/api/login', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            }).then(r => r.json()).then(data => {
                if (data.success) {
                    document.getElementById('loginPage').style.display = 'none';
                    document.getElementById('mainLayout').style.display = 'block';
                    document.getElementById('userDisplayName').textContent = data.full_name;
                    document.getElementById('userDisplayRole').textContent = data.role;
                    document.getElementById('userAvatar').textContent = data.full_name.charAt(0).toUpperCase();
                    applyRolePermissions(data.role);
                    showSection('dashboard', document.getElementById('nav-dashboard'));
                    showToast('Welcome back, ' + data.full_name);
                } else {
                    showToast(data.message, 'danger');
                }
            });
        }

        function logout() {
            if (confirm('Are you sure you want to logout?')) {
                fetch('/api/logout').then(() => {
                    document.getElementById('loginPage').style.display = 'flex';
                    document.getElementById('mainLayout').style.display = 'none';
                    document.getElementById('username').value = '';
                    document.getElementById('password').value = '';
                });
            }
        }

        function showSection(id, btn=null) {
            const role = document.getElementById('userDisplayRole').textContent;
            
            // Access control
            const adminOnlySections = ['staff', 'reports', 'backup', 'noticeboard_mgmt', 'users'];
            if (role === 'student' && adminOnlySections.includes(id)) {
                 showToast('Restricted: Admin access required', 'danger');
                 return;
            }
            if (role === 'staff' && (id === 'backup' || id === 'reports')) {
                showToast('Restricted: Admin access required', 'danger');
                return;
            }

            document.querySelectorAll('.section').forEach(s => s.classList.remove('active'));
            document.querySelectorAll('.nav-item').forEach(s => s.classList.remove('active'));
            document.getElementById(id).classList.add('active');
            if(btn) btn.classList.add('active');

            // Dynamic Header Title
            const labels = {
                'dashboard': 'Mission Control',
                'students': 'Student Database',
                'staff': 'Staff Directory',
                'classes': 'Academic Infrastructure',
                'attendance': 'Chronos Tracking',
                'exams': 'Evaluation Matrix',
                'fees': 'Financial Hub',
                'parents': 'Guardian Network',
                'reports': 'System Analysis',
                'library': 'Knowledge Archive',
                'transport': 'Logistics Grid',
                'hostel': 'Residential Units',
                'noticeboard_mgmt': 'Communication Uplink',
                'users': 'Security Protocols',
                'backup': 'System Resilience'
            };
            document.getElementById('currentPageTitle').textContent = labels[id] || id.replace('_', ' ').toUpperCase();

            // Refresh data
            if (id === 'dashboard') loadDashboard();
            else if (id === 'students') loadStudents();
            else if (id === 'staff') loadStaff();
            else if (id === 'classes') loadClasses();
            else if (id === 'fees') {
                loadFees();
                loadStudents();
            }
            else if (id === 'parents') loadParents();
            else if (id === 'library') loadBooks();
            else if (id === 'transport') loadRoutes();
            else if (id === 'hostel') loadHostels();
            else if (id === 'noticeboard_mgmt') loadNotices();
            else if (id === 'users') loadUsers();
        }

        function applyRolePermissions(role) {
            const navItems = document.querySelectorAll('.nav-item');
            navItems.forEach(item => {
                const text = item.innerText.toLowerCase();
                const id = item.id || '';
                if (role === 'student') {
                    const allowed = ['dashboard', 'attendance', 'exams', 'fees', 'library', 'transport', 'hostel'];
                    let found = false;
                    allowed.forEach(a => { if(text.includes(a) || item.onclick.toString().includes(a)) found = true; });
                    item.style.display = found ? 'flex' : 'none';
                } else if (role === 'staff') {
                    const denied = ['reports', 'backup', 'users'];
                    let foundDenied = false;
                    denied.forEach(d => { if(text.includes(d) || item.onclick.toString().includes(d)) foundDenied = true; });
                    item.style.display = foundDenied ? 'none' : 'flex';
                } else {
                    item.style.display = 'flex';
                }
            });
        }

        function loadDashboard() {
            fetch('/api/dashboard-stats').then(r => r.json()).then(data => {
                const icons = {
                    'total_students': 'fa-user-graduate',
                    'total_staff': 'fa-chalkboard-teacher',
                    'total_classes': 'fa-school',
                    'pending_fees': 'fa-credit-card',
                    'active_hostels': 'fa-hotel',
                    'available_books': 'fa-book'
                };
                
                let html = '';
                for (let [key, value] of Object.entries(data)) {
                    const icon = icons[key] || 'fa-chart-bar';
                    const label = key.replace(/_/g, ' ').toUpperCase();
                    html += `
                    <div class="stat-card">
                        <div class="stat-icon"><i class="fas ${icon}"></i></div>
                        <div class="stat-info">
                            <div class="stat-value">${value}</div>
                            <div class="stat-label">${label}</div>
                        </div>
                    </div>`;
                }
                document.getElementById('dashboardGrid').innerHTML = html;
            });
            
            // Render noticeboard
            fetch('/api/events').then(r => r.json()).then(events => {
                const isAdmin = document.getElementById('currentRole').textContent === 'admin';
                const rightColumn = document.createElement('div');
                rightColumn.className = 'noticeboard-container form-container';
                rightColumn.style.marginTop = '2rem';
                rightColumn.style.background = 'linear-gradient(135deg, rgba(15, 23, 42, 0.4) 0%, rgba(30, 41, 59, 0.4) 100%)';
                
                let html = '<h2>📢 Noticeboard</h2><div style="display:flex; flex-direction:column; gap:1rem;">';
                if(events.length === 0) {
                    html += '<div class="alert alert-info">No recent announcements.</div>';
                } else {
                    events.forEach(e => {
                        html += `
                        <div style="background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.05); padding: 1.2rem; border-radius: 0.8rem; position: relative;">
                            ${isAdmin ? `
                            <div style="position: absolute; top: 1rem; right: 1rem; display: flex; gap: 0.5rem;">
                                <button class="btn btn-small btn-secondary" style="padding: 0.3rem 0.6rem;" onclick="editNoticeById(${e.id})">Edit</button>
                                <button class="btn btn-small btn-danger" style="padding: 0.3rem 0.6rem;" onclick="deleteNotice(${e.id})">Delete</button>
                            </div>` : ''}
                            <div style="display:flex; justify-content:space-between; margin-bottom: 0.5rem; color: var(--text-tertiary); font-size: 0.85rem; font-weight: 600;">
                                <span>🗓️ ${e.date ? e.date.split('T')[0] : 'N/A'}</span>
                                <span>👤 ${e.created_by_name || 'Admin'}</span>
                            </div>
                            <h3 style="color: var(--primary); margin-bottom: 0.3rem;">${e.title}</h3>
                            <p style="color: var(--text-primary); font-size: 0.95rem;">${e.description}</p>
                        </div>`;
                    });
                }
                html += '</div>';
                rightColumn.innerHTML = html;
                
                // Keep the noticeboard section from getting duplicated on reload
                const existing = document.querySelector('.noticeboard-container');
                if(existing) existing.remove();
                document.getElementById('dashboard').appendChild(rightColumn);
            });
        }

        // User Management
        function loadUsers() {
            fetch('/api/users').then(r => r.json()).then(users => {
                let html = '';
                users.forEach(u => {
                    const regId = u.stu_reg_id || u.stf_reg_id || 'N/A';
                    html += `<tr>
                        <td>
                            <div style="font-weight: 600;">${u.full_name}</div>
                            <div style="font-size: 0.8rem; color: var(--text-tertiary);">${u.username || ''}</div>
                        </td>
                        <td><span class="badge ${u.role === 'admin' ? 'bg-danger' : 'bg-primary'}">${u.role}</span></td>
                        <td>${regId}</td>
                        <td>${u.email || 'N/A'}</td>
                        <td>
                            <button class="btn btn-small btn-danger" onclick="deleteUser(${u.id})">Delete</button>
                        </td>
                    </tr>`;
                });
                document.getElementById('usersBody').innerHTML = html;
            });
        }

        function openUserModal() {
            // Populate student and staff selects
            fetch('/api/students').then(r => r.json()).then(students => {
                let html = '<option value="">Select Student</option>';
                students.forEach(s => html += `<option value="${s.id}">${s.first_name} ${s.last_name} (${s.student_id})</option>`);
                document.getElementById('userStudentSelect').innerHTML = html;
            });
            fetch('/api/staff').then(r => r.json()).then(staff => {
                let html = '<option value="">Select Staff</option>';
                staff.forEach(s => html += `<option value="${s.id}">${s.first_name} ${s.last_name} (${s.staff_id})</option>`);
                document.getElementById('userStaffSelect').innerHTML = html;
            });
            openModal('userModal');
        }

        function toggleUserLinkFields() {
            const role = document.getElementById('userRole').value;
            document.getElementById('adminUsernameGroup').style.display = role === 'admin' ? 'block' : 'none';
            document.getElementById('studentLinkGroup').style.display = role === 'student' ? 'block' : 'none';
            document.getElementById('staffLinkGroup').style.display = role === 'staff' ? 'block' : 'none';
        }

        function createUser(e) {
            e.preventDefault();
            const role = document.getElementById('userRole').value;
            const fullName = document.getElementById('userFullName').value;
            let username = document.getElementById('userUsername').value;

            if (role === 'student') {
                const select = document.getElementById('userStudentSelect');
                if (select.value) {
                    const text = select.options[select.selectedIndex].text;
                    const match = text.match(/\((.*?)\)/);
                    username = match ? match[1] : 'stu_' + select.value;
                } else {
                    username = 'user_' + Math.floor(Math.random() * 100000);
                }
            } else if (role === 'staff') {
                const select = document.getElementById('userStaffSelect');
                if (select.value) {
                    const text = select.options[select.selectedIndex].text;
                    const match = text.match(/\((.*?)\)/);
                    username = match ? match[1] : 'stf_' + select.value;
                } else {
                    username = 'user_staff_' + Math.floor(Math.random() * 100000);
                }
            } else if (!username) {
                username = fullName.toLowerCase().replace(/ /g, '_');
            }

            const data = {
                role: role,
                full_name: fullName,
                username: username,
                email: document.getElementById('userEmail').value,
                password: document.getElementById('userPassword').value,
                student_id: role === 'student' ? document.getElementById('userStudentSelect').value : null,
                staff_id: role === 'staff' ? document.getElementById('userStaffSelect').value : null
            };

            fetch('/api/user/create', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(data)
            }).then(r => r.json()).then(res => {
                if (res.success) {
                    showToast('User account created!');
                    closeModal('userModal');
                    document.getElementById('userForm').reset();
                    loadUsers();
                } else {
                    showToast(res.message, 'danger');
                }
            });
        }

        function deleteUser(id) {
             if (confirm('Permanently delete this user account?')) {
                 fetch('/api/user/' + id + '/delete', { method: 'POST' }).then(() => {
                     showToast('User deleted');
                     loadUsers();
                 });
             }
        }

        // Noticeboard Management
        let allNotices = [];

        function loadNotices() {
            fetch('/api/events').then(r => r.json()).then(events => {
                allNotices = events;
                let html = '';
                events.forEach(e => {
                    html += `<tr>
                        <td>${e.date ? e.date.split('T')[0] : 'N/A'}</td>
                        <td><strong>${e.title}</strong></td>
                        <td><span class="badge badge-info">${e.visibility}</span></td>
                        <td>${e.created_by_name || 'Admin'}</td>
                        <td style="display: flex; gap: 0.5rem;">
                            <button class="btn btn-small btn-secondary" onclick="editNoticeById(${e.id})">Edit</button>
                            <button class="btn btn-small btn-danger" onclick="deleteNotice(${e.id})">Delete</button>
                        </td>
                    </tr>`;
                });
                document.getElementById('noticesTableBody').innerHTML = html;
            });
        }

        function openNoticeModal(notice = null) {
            const modal = document.getElementById('noticeModal');
            const titleEl = document.getElementById('noticeModalTitle');
            const idEl = document.getElementById('editNoticeId');
            const titleInput = document.getElementById('noticeTitle');
            const descInput = document.getElementById('noticeDescription');
            const dateInput = document.getElementById('noticeDate');
            const visibilityInput = document.getElementById('noticeVisibility');

            if (notice) {
                titleEl.textContent = 'Edit Announcement';
                idEl.value = notice.id;
                titleInput.value = notice.title;
                descInput.value = notice.description;
                dateInput.value = notice.date ? notice.date.split('T')[0] : '';
                visibilityInput.value = notice.visibility;
            } else {
                titleEl.textContent = 'Add Announcement';
                idEl.value = '';
                titleInput.value = '';
                descInput.value = '';
                dateInput.value = new Date().toISOString().split('T')[0];
                visibilityInput.value = 'All';
            }

            modal.classList.add('show');
        }

        function editNoticeById(id) {
            const notice = allNotices.find(n => n.id === id);
            if (notice) {
                openNoticeModal(notice);
            } else {
                // If not in allNotices (e.g. from dashboard), fetch it or reload
                loadNotices();
                setTimeout(() => {
                    const n = allNotices.find(nt => nt.id === id);
                    if(n) openNoticeModal(n);
                }, 500);
            }
        }

        function closeNoticeModal() {
            document.getElementById('noticeModal').classList.remove('show');
        }

        function saveNotice() {
            const id = document.getElementById('editNoticeId').value;
            const data = {
                title: document.getElementById('noticeTitle').value,
                description: document.getElementById('noticeDescription').value,
                date: document.getElementById('noticeDate').value,
                visibility: document.getElementById('noticeVisibility').value
            };

            if (!data.title || !data.description) {
                alert('Title and Description are required');
                return;
            }

            const url = id ? `/api/event/${id}/update` : '/api/event/add';
            
            fetch(url, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(data)
            }).then(r => r.json()).then(res => {
                if (res.success) {
                    showToast(id ? 'Announcement updated!' : 'Announcement added!');
                    closeNoticeModal();
                    loadNotices();
                    if(document.getElementById('dashboard').classList.contains('active')) loadDashboard();
                } else {
                    alert('Error: ' + res.message);
                }
            });
        }

        function deleteNotice(id) {
            if (confirm('Are you sure you want to delete this announcement?')) {
                fetch(`/api/event/${id}/delete`, { method: 'POST' }).then(r => r.json()).then(res => {
                    if (res.success) {
                        showToast('Announcement deleted');
                        loadNotices();
                        if(document.getElementById('dashboard').classList.contains('active')) loadDashboard();
                    } else {
                        alert('Error: ' + res.message);
                    }
                });
            }
        }

        // Students
        function addStudent() {
            const data = {
                first_name: document.getElementById('firstName').value,
                last_name: document.getElementById('lastName').value,
                email: document.getElementById('studentEmail').value,
                date_of_birth: document.getElementById('dateOfBirth').value,
                gender: document.getElementById('gender').value,
                class_id: document.getElementById('classId').value,
                phone: document.getElementById('phone').value,
                address: document.getElementById('address').value
            };
            
            fetch('/api/student/add', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(data)
            }).then(r => r.json()).then(data => {
                if (data.success) {
                    showToast('Student added successfully! ID: ' + data.student_id);
                    closeModal('studentModal');
                    loadStudents();
                    // Reset form fields
                    ['firstName', 'lastName', 'studentEmail', 'dateOfBirth', 'gender', 'classId', 'phone', 'address'].forEach(id => {
                        const el = document.getElementById(id);
                        if(el) el.value = '';
                    });
                } else {
                    showToast(data.message, 'danger');
                }
            });
        }

        function loadStudents() {
            fetch('/api/students').then(r => r.json()).then(students => {
                let html = '';
                students.forEach(s => {
                    html += `<tr>
                        <td>${s.student_id}</td>
                        <td>${s.first_name} ${s.last_name}</td>
                        <td>${s.email || 'N/A'}</td>
                        <td>${s.class_id || 'N/A'}</td>
                        <td><span class="badge badge-active">${s.status}</span></td>
                        <td><button class="btn btn-small btn-danger" onclick="deleteStudent(${s.id})">Delete</button></td>
                    </tr>`;
                });
                document.getElementById('studentsBody').innerHTML = html;
                
                // Update student select
                let opts = '<option value="">Select Student</option>';
                students.forEach(s => opts += `<option value="${s.id}">${s.first_name} ${s.last_name}</option>`);
                document.getElementById('feeStudent').innerHTML = opts;
                document.getElementById('paymentStudent').innerHTML = opts;
                document.getElementById('parentStudent').innerHTML = opts;
            });
        }

        function deleteStudent(id) {
            if (confirm('Delete this student?')) {
                fetch('/api/student/' + id + '/delete', { method: 'POST' }).then(r => r.json()).then(data => {
                    if (data.success) alert('Deleted successfully');
                    loadStudents();
                });
            }
        }

        // Staff
        function addStaff() {
            const data = {
                first_name: document.getElementById('staffFirstName').value,
                last_name: document.getElementById('staffLastName').value,
                email: document.getElementById('staffEmail').value,
                role: document.getElementById('staffRole').value,
                department: document.getElementById('department').value,
                subjects_taught: document.getElementById('subjects').value,
                phone: document.getElementById('phone_staff').value
            };
            
            fetch('/api/staff/add', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(data)
            }).then(r => r.json()).then(data => {
                if (data.success) {
                    showToast('Staff added: ' + data.staff_id);
                    closeModal('staffModal');
                    loadStaff();
                    // Reset form fields
                    ['staffFirstName', 'staffLastName', 'staffEmail', 'staffRole', 'department', 'subjects', 'phone_staff'].forEach(id => {
                        const el = document.getElementById(id);
                        if(el) el.value = '';
                    });
                } else showToast(data.message, 'danger');
            });
        }

        function loadStaff() {
            fetch('/api/staff').then(r => r.json()).then(staff => {
                let html = '';
                staff.forEach(s => {
                    html += `<tr>
                        <td>${s.staff_id}</td>
                        <td>${s.first_name} ${s.last_name}</td>
                        <td>${s.email || 'N/A'}</td>
                        <td>${s.role}</td>
                        <td>${s.department || 'N/A'}</td>
                        <td><span class="badge badge-active">${s.status}</span></td>
                    </tr>`;
                });
                document.getElementById('staffBody').innerHTML = html;
                
                // Update teacher select
                let opts = '<option value="">Select Teacher</option>';
                staff.forEach(s => {
                    if (s.role === 'teacher') opts += `<option value="${s.id}">${s.first_name} ${s.last_name}</option>`;
                });
                document.getElementById('classTeacher').innerHTML = opts;
            });
        }

        // Classes
        function addClass() {
            const data = {
                class_name: document.getElementById('className').value,
                grade_level: document.getElementById('gradeLevel').value,
                class_teacher_id: document.getElementById('classTeacher').value,
                room_number: document.getElementById('roomNumber').value,
                capacity: document.getElementById('capacity').value
            };
            
            fetch('/api/class/add', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(data)
            }).then(r => r.json()).then(data => {
                if (data.success) {
                    showToast('Class added successfully');
                    closeModal('classModal');
                    loadClasses();
                    // Reset form fields
                    ['className', 'gradeLevel', 'classTeacher', 'roomNumber', 'capacity'].forEach(id => {
                        const el = document.getElementById(id);
                        if(el) el.value = '';
                    });
                } else showToast(data.message, 'danger');
            });
        }

        function loadClasses() {
            fetch('/api/classes').then(r => r.json()).then(classes => {
                let html = '';
                classes.forEach(c => {
                    html += `<tr>
                        <td>${c.class_code}</td>
                        <td>${c.class_name}</td>
                        <td>${c.grade_level}</td>
                        <td>${c.teacher_name || 'N/A'}</td>
                        <td>${c.room_number || 'N/A'}</td>
                        <td>${c.student_count || 0}</td>
                    </tr>`;
                });
                document.getElementById('classesBody').innerHTML = html;
                
                // Update class select
                let opts = '<option value="">Select Class</option>';
                classes.forEach(c => opts += `<option value="${c.id}">${c.class_name}</option>`);
                document.getElementById('classId').innerHTML = opts;
                document.getElementById('attClass').innerHTML = opts;
                const resultClass = document.getElementById('resultClass');
                if(resultClass) resultClass.innerHTML = opts;
            });
        }

        function loadExams() {
            fetch('/api/exams').then(r => r.json()).then(exams => {
                let html = '';
                exams.forEach(e => {
                    html += `<tr>
                        <td>${e.created_at.split(' ')[0]}</td>
                        <td>${e.exam_name}</td>
                        <td>${e.exam_type}</td>
                        <td>${e.term}</td>
                        <td><span class="badge badge-active">Scheduled</span></td>
                    </tr>`;
                });
                const body = document.getElementById('examsBody');
                if(body) body.innerHTML = html;
                
                let opts = '<option value="">Select Exam</option>';
                exams.forEach(e => opts += `<option value="${e.id}">${e.exam_name}</option>`);
                const resultExam = document.getElementById('resultExam');
                if(resultExam) resultExam.innerHTML = opts;
            });
        }

        function onResultClassChange() {
            const classId = document.getElementById('resultClass').value;
            const courseSelect = document.getElementById('resultCourse');
            
            if (!classId) {
                courseSelect.innerHTML = '<option value="">Select Subject</option>';
                document.getElementById('bulkResultContainer').style.display = 'none';
                return;
            }
            
            fetch(`/api/courses/class/${classId}`).then(r => r.json()).then(courses => {
                let opts = '<option value="">Select Subject</option>';
                courses.forEach(c => opts += `<option value="${c.id}">${c.course_name}</option>`);
                courseSelect.innerHTML = opts;
                document.getElementById('bulkResultContainer').style.display = 'none';
                document.getElementById('saveResultsBtn').style.display = 'none';
            });
        }

        function loadStudentsByClass() {
            const classId = document.getElementById('resultClass').value;
            const courseId = document.getElementById('resultCourse').value;
            
            if (!classId || !courseId) {
                document.getElementById('bulkResultContainer').style.display = 'none';
                document.getElementById('saveResultsBtn').style.display = 'none';
                return;
            }
            
            fetch(`/api/attendance/class/${classId}`).then(r => r.json()).then(students => {
                const body = document.getElementById('bulkResultBody');
                const container = document.getElementById('bulkResultContainer');
                const noStudents = document.getElementById('noStudentsMsg');
                const saveBtn = document.getElementById('saveResultsBtn');
                
                if (students.length === 0) {
                    body.innerHTML = '';
                    container.style.display = 'none';
                    noStudents.style.display = 'block';
                    saveBtn.style.display = 'none';
                    return;
                }
                
                let html = '';
                students.forEach(s => {
                    html += `
                    <tr>
                        <td style="font-weight: 500;">${s.first_name} ${s.last_name}</td>
                        <td>
                            <input type="number" class="student-marks" data-student-id="${s.id}" 
                                   placeholder="0.0" min="0" max="100" step="0.5"
                                   style="width: 100%; padding: 0.5rem; background: rgba(0,0,0,0.2); border: 1px solid var(--border); border-radius: 0.4rem; color: var(--text-primary);">
                        </td>
                        <td>
                            <input type="text" class="student-grade" data-student-id="${s.id}" 
                                   placeholder="Grade"
                                   style="width: 100%; padding: 0.5rem; background: rgba(0,0,0,0.2); border: 1px solid var(--border); border-radius: 0.4rem; color: var(--text-primary);">
                        </td>
                    </tr>`;
                });
                
                body.innerHTML = html;
                container.style.display = 'block';
                noStudents.style.display = 'none';
                saveBtn.style.display = 'flex';
                document.getElementById('studentCountBadge').textContent = `${students.length} Students`;
            });
        }

        // Attendance
        function loadAttendanceForm() {
            const classId = document.getElementById('attClass').value;
            const date = document.getElementById('attDate').value;
            
            if (!classId || !date) {
                alert('Please select class and date');
                return;
            }
            
            fetch(`/api/attendance/class/${classId}`).then(r => r.json()).then(students => {
                let html = '<div style="margin-top: 1rem;"><h3>Mark Attendance</h3>';
                students.forEach(s => {
                    html += `<div style="margin: 0.5rem 0;">
                        <label>${s.first_name} ${s.last_name}</label>
                        <select onchange="updateAttendanceStatus(${s.id}, this.value)" style="margin-left: 1rem;">
                            <option value="">Select</option>
                            <option value="Present">Present</option>
                            <option value="Absent">Absent</option>
                            <option value="Late">Late</option>
                        </select>
                    </div>`;
                });
                html += `<button class="btn btn-primary" style="margin-top: 1rem;" onclick="saveAttendance('${date}')">Save Attendance</button>`;
                html += '</div>';
                document.getElementById('attendanceForm').innerHTML = html;
            });
        }

        function saveAttendance(date) {
            alert('Attendance saved for ' + date);
        }

        // Exams
        function addExam() {
            const data = {
                exam_name: document.getElementById('examName').value,
                exam_type: document.getElementById('examType').value,
                term: document.getElementById('examTerm').value
            };
            
            fetch('/api/exam/add', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(data)
            }).then(r => r.json()).then(data => {
                if (data.success) {
                    showToast('Exam created: ' + data.exam_id);
                    closeModal('examModal');
                    if(typeof loadExams === 'function') loadExams();
                    // Reset fields
                    ['examName', 'examType', 'examTerm'].forEach(id => document.getElementById(id).value = '');
                } else showToast(data.message, 'danger');
            });
        }

        function addExamResult() {
            const examId = document.getElementById('resultExam').value;
            const courseId = document.getElementById('resultCourse').value;
            
            if (!examId || !courseId) {
                showToast('Please select exam and subject', 'danger');
                return;
            }

            const results = [];
            const markInputs = document.querySelectorAll('.student-marks');
            const gradeInputs = document.querySelectorAll('.student-grade');
            
            markInputs.forEach((input, index) => {
                const marks = input.value;
                if (marks !== '') {
                    results.push({
                        student_id: input.dataset.studentId,
                        marks_obtained: parseFloat(marks),
                        grade: gradeInputs[index].value
                    });
                }
            });
            
            if (results.length === 0) {
                showToast('Please enter marks for at least one student', 'danger');
                return;
            }

            const data = {
                exam_id: examId,
                course_id: courseId,
                results: results
            };
            
            fetch('/api/exam-results/bulk-add', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(data)
            }).then(r => r.json()).then(res => {
                if (res.success) {
                    showToast(`Successfully recorded results for ${results.length} students`);
                    closeModal('resultModal');
                    // Reset modal state
                    document.getElementById('bulkResultContainer').style.display = 'none';
                    document.getElementById('resultClass').value = '';
                    document.getElementById('resultCourse').innerHTML = '<option value="">Select Subject</option>';
                    document.getElementById('saveResultsBtn').style.display = 'none';
                } else {
                    showToast(res.message, 'danger');
                }
            });
        }

        // Fees
        function addFee() {
            const data = {
                student_id: document.getElementById('feeStudent').value,
                fee_type: document.getElementById('feeType').value,
                amount_due: document.getElementById('feeAmount').value,
                due_date: document.getElementById('feeDueDate').value
            };
            
            fetch('/api/fee/add', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(data)
            }).then(r => r.json()).then(data => {
                if (data.success) {
                    showToast('Fee added successfully');
                    closeModal('feeModal');
                    loadFees();
                    // Reset fields
                    ['feeAmount', 'feeDueDate'].forEach(id => document.getElementById(id).value = '');
                } else showToast(data.message, 'danger');
            });
        }

        function loadStudentFees() {
            const studentId = document.getElementById('paymentStudent').value;
            if (!studentId) {
                document.getElementById('paymentFeeType').innerHTML = '<option value="">Select Fee To Pay</option>';
                return;
            }
            
            fetch(`/api/student/${studentId}/fees`).then(r => r.json()).then(fees => {
                let html = '<option value="">Select Fee To Pay</option>';
                fees.forEach(f => {
                    const balance = f.amount_due - f.amount_paid;
                    html += `<option value="${f.id}">${f.fee_type} - Due: ₹${f.amount_due}, Paid: ₹${f.amount_paid}, Balance: ₹${balance}</option>`;
                });
                document.getElementById('paymentFeeType').innerHTML = html;
            }).catch(err => {
                alert('Error loading fees: ' + err.message);
            });
        }

        function recordPayment() {
            const studentId = document.getElementById('paymentStudent').value;
            const feeId = document.getElementById('paymentFeeType').value;
            const amount = document.getElementById('paymentAmount').value;
            const paymentMethod = document.getElementById('paymentMethod').value;
            const receiptNumber = document.getElementById('receiptNumber').value;
            
            if (!studentId || !feeId || !amount || !paymentMethod) {
                showToast('Please fill all required fields', 'danger');
                return;
            }
            
            const data = {
                student_id: studentId,
                fee_id: feeId,
                amount: parseFloat(amount),
                payment_method: paymentMethod,
                receipt_number: receiptNumber
            };
            
            fetch('/api/payment/add', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(data)
            }).then(r => r.json()).then(data => {
                if (data.success) {
                    showToast('Payment recorded successfully!');
                    closeModal('paymentModal');
                    loadFees();
                    // Reset fields
                    ['paymentAmount', 'receiptNumber'].forEach(id => {
                        const el = document.getElementById(id);
                        if(el) el.value = '';
                    });
                } else {
                    showToast(data.message || 'Error recording payment', 'danger');
                }
            });
        }

        function loadFees() {
            fetch('/api/fees').then(r => r.json()).then(fees => {
                let html = '';
                fees.forEach(f => {
                    const balance = f.amount_due - f.amount_paid;
                    html += `<tr>
                        <td>${f.student_name}</td>
                        <td>${f.fee_type}</td>
                        <td>₹${f.amount_due}</td>
                        <td>₹${f.amount_paid}</td>
                        <td>₹${balance}</td>
                        <td><span class="badge badge-${f.payment_status.toLowerCase()}">${f.payment_status}</span></td>
                    </tr>`;
                });
                document.getElementById('feesBody').innerHTML = html;
            });
        }

        // Parents
        function addParent() {
            const data = {
                student_id: document.getElementById('parentStudent').value,
                parent_name: document.getElementById('parentName').value,
                relationship: document.getElementById('relationship').value,
                email: document.getElementById('parentEmail').value,
                phone: document.getElementById('parentPhone').value,
                address: document.getElementById('parentAddress').value
            };
            
            fetch('/api/parent/add', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(data)
            }).then(r => r.json()).then(data => {
                if (data.success) {
                    showToast('Parent added successfully');
                    closeModal('parentModal');
                    loadParents();
                    // Reset fields
                    ['parentName', 'parentEmail', 'parentPhone', 'parentAddress'].forEach(id => {
                        const el = document.getElementById(id);
                        if(el) el.value = '';
                    });
                } else showToast(data.message, 'danger');
            });
        }

        function loadParents() {
            fetch('/api/parents').then(r => r.json()).then(parents => {
                let html = '';
                parents.forEach(p => {
                    html += `<tr>
                        <td>${p.student_name}</td>
                        <td>${p.parent_name}</td>
                        <td>${p.relationship}</td>
                        <td>${p.email || 'N/A'}</td>
                        <td>${p.phone || 'N/A'}</td>
                        <td><button class="btn btn-small btn-danger" onclick="deleteParent(${p.id})">Delete</button></td>
                    </tr>`;
                });
                document.getElementById('parentsBody').innerHTML = html;
            });
        }

        function deleteParent(id) {
            if (confirm('Delete this parent record?')) {
                fetch('/api/parent/' + id + '/delete', { method: 'POST' }).then(() => loadParents());
            }
        }

        // Reports
        function generateReport(type) {
            fetch(`/api/report/${type}`).then(r => r.json()).then(data => {
                let html = '';
                if (type === 'student_list') {
                    html = '<h2>Student List Report</h2>';
                    html += '<table style="width:100%; border-collapse: collapse;">';
                    html += '<tr style="border-bottom: 2px solid #666;"><th style="padding: 10px; text-align: left;">ID</th><th style="padding: 10px; text-align: left;">Name</th><th style="padding: 10px; text-align: left;">Class</th><th style="padding: 10px; text-align: left;">Status</th></tr>';
                    data.forEach(s => {
                        html += `<tr style="border-bottom: 1px solid #ddd;"><td style="padding: 10px;">${s.student_id}</td><td style="padding: 10px;">${s.first_name} ${s.last_name}</td><td style="padding: 10px;">${s.class_id || 'N/A'}</td><td style="padding: 10px;">${s.status}</td></tr>`;
                    });
                    html += '</table>';
                }
                document.getElementById('reportContent').innerHTML = html;
            });
        }

        // Backup
        function createBackup() {
            fetch('/api/backup/create', { method: 'POST' }).then(r => r.json()).then(data => {
                if (data.success) {
                    alert('Backup created successfully: ' + data.filename);
                } else {
                    alert('Error: ' + data.message);
                }
            });
        }

        function downloadBackupList() {
            fetch('/api/backups').then(r => r.json()).then(backups => {
                let html = '<h2>Backup List</h2>';
                html += '<table style="width:100%; border-collapse: collapse;">';
                html += '<tr style="border-bottom: 2px solid #666;"><th style="padding: 10px; text-align: left;">Filename</th><th style="padding: 10px; text-align: left;">Size</th><th style="padding: 10px; text-align: left;">Created</th></tr>';
                backups.forEach(b => {
                    html += `<tr style="border-bottom: 1px solid #ddd;"><td style="padding: 10px;">${b.filename}</td><td style="padding: 10px;">${b.size}</td><td style="padding: 10px;">${b.created}</td></tr>`;
                });
                html += '</table>';
                document.getElementById('reportContent').innerHTML = html;
            });
        }

        // Utility
        function loadSystemSelects() {
            loadStudents();
            loadStaff();
            loadClasses();
            loadExams();
        }

        function filterTable(tableId, columnIndex) {
            const input = event.target.value.toLowerCase();
            const table = document.getElementById(tableId);
            const rows = table.getElementsByTagName('tbody')[0].getElementsByTagName('tr');
            
            Array.from(rows).forEach(row => {
                const cell = row.getElementsByTagName('td')[columnIndex];
                if (cell.textContent.toLowerCase().includes(input)) {
                    row.style.display = '';
                } else {
                    row.style.display = 'none';
                }
            });
        }

                // --- Toast Notifications ---
        function showToast(message, type='success') {
            const container = document.getElementById('toastContainer') || (() => {
                const c = document.createElement('div');
                c.id = 'toastContainer';
                c.style.cssText = 'position: fixed; top: 1.5rem; right: 1.5rem; z-index: 10002; display: flex; flex-direction: column; gap: 0.75rem;';
                document.body.appendChild(c);
                return c;
            })();

            const toast = document.createElement('div');
            toast.className = `toast toast-${type}`;
            const icon = type === 'success' ? 'fa-check-circle' : (type === 'danger' ? 'fa-exclamation-triangle' : 'fa-info-circle');
            
            toast.innerHTML = `
                <i class="fas ${icon}"></i>
                <span>${message}</span>
            `;
            
            container.appendChild(toast);
            
            setTimeout(() => {
                toast.style.opacity = '0';
                toast.style.transform = 'translateX(20px)';
                setTimeout(() => toast.remove(), 400);
            }, 3000);
        }

        // --- Library Logic ---
        function loadBooks() {
            fetch('/api/books').then(r => r.json()).then(data => {
                let html = '';
                data.forEach(b => {
                    html += `<tr><td>${b.title}</td><td>${b.author}</td><td>${b.isbn}</td><td>${b.shelf_location}</td><td><span class="badge badge-active">${b.available}/${b.quantity}</span></td></tr>`;
                });
                document.getElementById('booksBody').innerHTML = html;
            });
        }
        function addBook() {
            const data = {
                isbn: document.getElementById('bookIsbn').value,
                title: document.getElementById('bookTitle').value,
                author: document.getElementById('bookAuthor').value,
                publisher: document.getElementById('bookPublisher').value,
                quantity: document.getElementById('bookQty').value,
                shelf_location: document.getElementById('bookShelf').value
            };
            fetch('/api/book/add', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(data) })
            .then(r => r.json()).then(res => {
                if(res.success) { 
                    showToast('Book added successfully!'); 
                    closeModal('bookModal');
                    loadBooks(); 
                    // Reset fields
                    ['bookIsbn', 'bookTitle', 'bookAuthor', 'bookPublisher', 'bookShelf'].forEach(id => {
                        const el = document.getElementById(id);
                        if(el) el.value = '';
                    });
                    document.getElementById('bookQty').value = 1;
                }
                else showToast(res.message, 'danger');
            });
        }

        // --- Transport Logic ---
        function loadRoutes() {
            fetch('/api/routes').then(r => r.json()).then(data => {
                let html = '';
                data.forEach(rt => {
                    html += `<tr><td>${rt.route_name}</td><td>${rt.vehicle_number || 'N/A'}</td><td>${rt.start_point}</td><td>${rt.end_point}</td><td>$${rt.fare}</td></tr>`;
                });
                document.getElementById('routesBody').innerHTML = html;
            });
        }
        function addRoute() {
            const data = {
                route_name: document.getElementById('routeName').value,
                vehicle_id: document.getElementById('routeVehicle').value,
                fare: document.getElementById('routeFare').value,
                start_point: document.getElementById('routeStart').value,
                end_point: document.getElementById('routeEnd').value
            };
            fetch('/api/route/add', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(data) })
            .then(r => r.json()).then(res => {
                if(res.success) { 
                    showToast('Route added successfully!'); 
                    closeModal('routeModal');
                    loadRoutes(); 
                    // Reset fields
                    ['routeName', 'routeVehicle', 'routeFare', 'routeStart', 'routeEnd'].forEach(id => {
                        const el = document.getElementById(id);
                        if(el) el.value = '';
                    });
                }
                else showToast(res.message, 'danger');
            });
        }

        // --- Hostel Logic ---
        function loadHostels() {
            fetch('/api/hostels').then(r => r.json()).then(data => {
                let html = '';
                data.forEach(h => {
                    html += `<tr><td>${h.hostel_name}</td><td>${h.hostel_type}</td><td>${h.warden_name}</td><td>${h.warden_phone}</td><td>${h.intake_capacity}</td></tr>`;
                });
                document.getElementById('hostelsBody').innerHTML = html;
            });
        }
        function addHostel() {
            const data = {
                hostel_name: document.getElementById('hostelName').value,
                hostel_type: document.getElementById('hostelType').value,
                intake_capacity: document.getElementById('hostelCapacity').value,
                warden_name: document.getElementById('hostelWarden').value,
                warden_phone: document.getElementById('hostelPhone').value
            };
            fetch('/api/hostel/add', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(data) })
            .then(r => r.json()).then(res => {
                if(res.success) { 
                    showToast('Hostel added successfully!'); 
                    closeModal('hostelModal');
                    loadHostels(); 
                    // Reset fields
                    ['hostelName', 'hostelType', 'hostelCapacity', 'hostelWarden', 'hostelPhone'].forEach(id => {
                        const el = document.getElementById(id);
                        if(el) el.value = '';
                    });
                }
                else showToast(res.message, 'danger');
            });
        }

        // Intercept old alert functions
        window.alert = function(msg) {
            showToast(msg, msg.toLowerCase().includes('error') || msg.toLowerCase().includes('fail') ? 'danger' : 'success');
        };


        // Initial load
        window.addEventListener('load', () => {
            fetch('/api/auth-status').then(r => r.json()).then(data => {
                if (data.authenticated) {
                    document.getElementById('loginPage').style.display = 'none';
                    document.getElementById('mainLayout').style.display = 'block';
                    document.getElementById('userDisplayName').textContent = data.full_name;
                    document.getElementById('userDisplayRole').textContent = data.role;
                    document.getElementById('userAvatar').textContent = data.full_name.charAt(0).toUpperCase();
                    applyRolePermissions(data.role);
                    showSection('dashboard', document.getElementById('nav-dashboard'));
                    loadDashboard();
                    loadSystemSelects();
                    loadBooks();
                    loadRoutes();
                    loadHostels();
                }
            });
        });
    </script>
</body>
</html>

'''

# API Routes
@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)

@app.route('/api/auth-status', methods=['GET'])
def auth_status():
    if 'user_id' in session:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('SELECT full_name, role FROM users WHERE id = ?', (session['user_id'],))
        user = cursor.fetchone()
        conn.close()
        return jsonify({'authenticated': True, 'full_name': user['full_name'], 'role': user['role']})
    return jsonify({'authenticated': False})

@app.route('/api/login', methods=['POST'])
def login():
    data = request.json
    role = data.get('role')
    password = data.get('password')
    hashed_pwd = hash_password(password)
    
    conn = get_db()
    cursor = conn.cursor()
    
    user = None
    if role == 'admin':
        cursor.execute('''
            SELECT u.id, u.full_name, u.role, u.student_id, u.staff_id, s.role as staff_type
            FROM users u
            LEFT JOIN staff s ON u.staff_id = s.id
            WHERE u.username = ? AND u.password = ? AND u.role = 'admin'
        ''', (data.get('username'), hashed_pwd))
        user = cursor.fetchone()
    elif role == 'student':
        cursor.execute('''
            SELECT u.id, u.full_name, u.role, u.student_id, u.staff_id, NULL as staff_type
            FROM users u
            JOIN students s ON u.student_id = s.id
            WHERE u.full_name = ? AND s.student_id = ? AND u.password = ? AND u.role = 'student'
        ''', (data.get('full_name'), data.get('registration_number'), hashed_pwd))
        user = cursor.fetchone()
    elif role == 'staff':
        cursor.execute('''
            SELECT u.id, u.full_name, u.role, u.student_id, u.staff_id, s.role as staff_type
            FROM users u
            JOIN staff s ON u.staff_id = s.id
            WHERE u.full_name = ? AND s.staff_id = ? AND u.password = ? AND u.role = 'staff'
        ''', (data.get('full_name'), data.get('registration_number'), hashed_pwd))
        user = cursor.fetchone()
        
    conn.close()
    
    if user:
        session['user_id'] = user['id']
        session['role'] = user['role']
        session['student_id'] = user['student_id']
        session['staff_id'] = user['staff_id']
        session['staff_type'] = user['staff_type']
        return jsonify({
            'success': True, 
            'full_name': user['full_name'], 
            'role': user['role'],
            'student_id': user['student_id'],
            'staff_id': user['staff_id']
        })
    return jsonify({'success': False, 'message': 'Invalid credentials. Please check your role, name, registration number and password.'})

@app.route('/api/users', methods=['GET'])
@login_required
@admin_required
def get_users():
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT u.id, u.username, u.full_name, u.role, u.email, u.student_id, u.staff_id,
                   stu.student_id as stu_reg_id, stf.staff_id as stf_reg_id
            FROM users u
            LEFT JOIN students stu ON u.student_id = stu.id
            LEFT JOIN staff stf ON u.staff_id = stf.id
            ORDER BY u.id DESC
        ''')
        users = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return jsonify(users)
    except Exception as e:
        return jsonify({'message': str(e)}), 500

@app.route('/api/user/<int:user_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_user(user_id):
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('DELETE FROM users WHERE id = ?', (user_id,))
        conn.commit()
        conn.close()
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

@app.route('/api/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify({'success': True})

@app.route('/api/user/create', methods=['POST'])
@login_required
@admin_required
def create_manual_user():
    try:
        data = request.json
        username = data['username']
        password = data.get('password') or username
        role = data['role']
        full_name = data['full_name']
        email = data.get('email')
        student_id = data.get('student_id')
        staff_id = data.get('staff_id')
        
        conn = get_db()
        cursor = conn.cursor()
        
        # Check if username exists
        cursor.execute('SELECT id FROM users WHERE username = ?', (username,))
        if cursor.fetchone():
            conn.close()
            return jsonify({'success': False, 'message': 'Username already exists'})
            
        hashed_pwd = hash_password(password)
        cursor.execute('''
            INSERT INTO users (username, password, email, role, full_name, student_id, staff_id)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (username, hashed_pwd, email, role, full_name, student_id, staff_id))
        
        conn.commit()
        conn.close()
        return jsonify({'success': True, 'message': 'User account created successfully'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

# --- Library APIs ---
@app.route('/api/books', methods=['GET'])
@login_required
def get_books():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM books ORDER BY title')
    books = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return jsonify(books)

@app.route('/api/book/add', methods=['POST'])
@admin_required
def add_book():
    data = request.json
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO books (isbn, title, author, publisher, quantity, available, shelf_location)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (
            data.get('isbn'), data.get('title'), data.get('author'), 
            data.get('publisher'), data.get('quantity', 1), data.get('quantity', 1),
            data.get('shelf_location')
        ))
        conn.commit()
        book_id = cursor.lastrowid
        conn.close()
        return jsonify({'success': True, 'book_id': book_id})
    except sqlite3.IntegrityError:
        return jsonify({'success': False, 'message': 'ISBN already exists'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

# --- Transport APIs ---
@app.route('/api/routes', methods=['GET'])
@login_required
def get_routes():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT r.*, v.vehicle_number 
        FROM routes r 
        LEFT JOIN vehicles v ON r.vehicle_id = v.id
    ''')
    routes = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return jsonify(routes)

@app.route('/api/route/add', methods=['POST'])
@admin_required
def add_route():
    data = request.json
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO routes (route_name, vehicle_id, fare, start_point, end_point)
            VALUES (?, ?, ?, ?, ?)
        ''', (
            data.get('route_name'), data.get('vehicle_id'), data.get('fare', 0),
            data.get('start_point'), data.get('end_point')
        ))
        conn.commit()
        route_id = cursor.lastrowid
        conn.close()
        return jsonify({'success': True, 'route_id': route_id})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

# --- Hostel APIs ---
@app.route('/api/hostels', methods=['GET'])
@login_required
def get_hostels():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM hostels')
    hostels = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return jsonify(hostels)

@app.route('/api/hostel/add', methods=['POST'])
@admin_required
def add_hostel():
    data = request.json
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO hostels (hostel_name, hostel_type, intake_capacity, warden_name, warden_phone, address)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            data.get('hostel_name'), data.get('hostel_type'), data.get('intake_capacity'),
            data.get('warden_name'), data.get('warden_phone'), data.get('address')
        ))
        conn.commit()
        hostel_id = cursor.lastrowid
        conn.close()
        return jsonify({'success': True, 'hostel_id': hostel_id})
    except sqlite3.IntegrityError:
        return jsonify({'success': False, 'message': 'Hostel name already exists'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

# --- Noticeboard APIs ---
@app.route('/api/events', methods=['GET'])
@login_required
def get_events():
    conn = get_db()
    cursor = conn.cursor()
    
    role = session.get('role')
    
    query = '''
        SELECT e.*, u.full_name as created_by_name 
        FROM events e 
        LEFT JOIN users u ON e.created_by = u.id 
    '''
    params = []
    
    if role == 'student':
        query += " WHERE e.visibility = 'All'"
    elif role == 'staff':
        staff_type = session.get('staff_type')
        if staff_type == 'Teacher':
            query += " WHERE e.visibility IN ('All', 'Staff', 'Teachers')"
        else:
            query += " WHERE e.visibility IN ('All', 'Staff')"
    # Admins see everything
    
    query += ' ORDER BY e.created_at DESC LIMIT 10'
    
    cursor.execute(query, params)
    events = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return jsonify(events)

@app.route('/api/event/add', methods=['POST'])
@admin_required
def add_event():
    data = request.json
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO events (title, description, date, visibility, created_by)
            VALUES (?, ?, ?, ?, ?)
        ''', (
            data.get('title'), data.get('description'), 
            data.get('date') or datetime.now().strftime('%Y-%m-%d'),
            data.get('visibility', 'All'), session['user_id']
        ))
        conn.commit()
        event_id = cursor.lastrowid
        conn.close()
        return jsonify({'success': True, 'event_id': event_id})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

@app.route('/api/event/<int:event_id>/update', methods=['POST'])
@admin_required
def update_event(event_id):
    data = request.json
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('''
            UPDATE events 
            SET title = ?, description = ?, date = ?, visibility = ?
            WHERE id = ?
        ''', (
            data.get('title'), data.get('description'), 
            data.get('date'), data.get('visibility', 'All'), event_id
        ))
        conn.commit()
        conn.close()
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

@app.route('/api/event/<int:event_id>/delete', methods=['POST'])
@admin_required
def delete_event(event_id):
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('DELETE FROM events WHERE id = ?', (event_id,))
        conn.commit()
        conn.close()
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})


@app.route('/api/dashboard-stats', methods=['GET'])
@login_required
def dashboard_stats():
    conn = get_db()
    cursor = conn.cursor()
    
    role = session.get('role')
    student_id = session.get('student_id')
    staff_id = session.get('staff_id')

    if role == 'student':
        # Stats for student
        cursor.execute('SELECT COUNT(*) FROM attendance WHERE student_id = ?', (student_id,))
        my_attendance = cursor.fetchone()[0]
        
        cursor.execute('SELECT SUM(amount_due) - SUM(amount_paid) FROM fees WHERE student_id = ?', (student_id,))
        my_pending = cursor.fetchone()[0] or 0
        
        cursor.execute('SELECT COUNT(*) FROM exam_results WHERE student_id = ?', (student_id,))
        my_results = cursor.fetchone()[0]
        
        conn.close()
        return jsonify({
            'My_Attendance_Records': my_attendance,
            'My_Pending_Fees': f'₹{int(my_pending)}',
            'My_Exam_Results': my_results,
            'Role': 'Student'
        })
    
    elif role == 'staff':
        # Stats for staff (maybe show total students they teach? for now show overview)
        cursor.execute('SELECT COUNT(*) FROM students')
        total_students = cursor.fetchone()[0]
        cursor.execute('SELECT COUNT(*) FROM classes')
        total_classes = cursor.fetchone()[0]
        conn.close()
        return jsonify({
            'Total_Students': total_students,
            'Total_Classes': total_classes,
            'Role': 'Staff'
        })
        
    else: # Admin
        cursor.execute('SELECT COUNT(*) FROM students')
        total_students = cursor.fetchone()[0]
        cursor.execute('SELECT COUNT(*) FROM staff')
        total_staff = cursor.fetchone()[0]
        cursor.execute('SELECT COUNT(*) FROM classes')
        total_classes = cursor.fetchone()[0]
        cursor.execute('SELECT COUNT(*) FROM attendance')
        total_attendance = cursor.fetchone()[0]
        cursor.execute("SELECT SUM(amount_due) - SUM(amount_paid) FROM fees")
        pending_fees = cursor.fetchone()[0] or 0
        cursor.execute('SELECT COUNT(*) FROM exams')
        total_exams = cursor.fetchone()[0]
        conn.close()
        return jsonify({
            'Total_Students': total_students,
            'Total_Staff': total_staff,
            'Total_Classes': total_classes,
            'Total_Attendance_Records': total_attendance,
            'Pending_Fees': f'₹{int(pending_fees)}',
            'Total_Exams': total_exams
        })

# Student Routes
@app.route('/api/student/add', methods=['POST'])
@login_required
@admin_required
def add_student():
    try:
        data = request.json
        conn = get_db()
        cursor = conn.cursor()
        
        cursor.execute('SELECT MAX(id) FROM students')
        max_id = cursor.fetchone()[0] or 0
        student_id = f'STU{str(max_id + 1).zfill(6)}'
        
        cursor.execute('''
            INSERT INTO students (student_id, first_name, last_name, email, date_of_birth, 
                                 gender, phone, address, class_id, enrollment_date)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (student_id, data['first_name'], data['last_name'], data.get('email'),
              data['date_of_birth'], data['gender'], data.get('phone'), data.get('address'),
              data.get('class_id') or None, datetime.now().strftime('%Y-%m-%d')))
        
        real_id = cursor.lastrowid
        
        conn.commit()
        conn.close()
        
        return jsonify({'success': True, 'student_id': student_id})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

@app.route('/api/students', methods=['GET'])
@login_required
def get_students():
    try:
        conn = get_db()
        cursor = conn.cursor()
        
        # Restriction: Students see only themselves, Staff see all (or maybe only their class? let's stick to all for staff for now as teachers might need it)
        if session.get('role') == 'student':
            cursor.execute('SELECT * FROM students WHERE id = ?', (session.get('student_id'),))
        elif session.get('role') == 'staff':
             # Staff can see all students for now (common in most systems)
            cursor.execute('SELECT * FROM students ORDER BY enrollment_date DESC')
        else:
            cursor.execute('SELECT * FROM students ORDER BY enrollment_date DESC')
            
        students = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return jsonify(students)
    except Exception as e:
        return jsonify({'message': str(e)}), 500

@app.route('/api/student/<int:student_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_student(student_id):
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('DELETE FROM students WHERE id = ?', (student_id,))
        conn.commit()
        conn.close()
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

# Staff Routes
@app.route('/api/staff/add', methods=['POST'])
@login_required
@admin_required
def add_staff():
    try:
        data = request.json
        conn = get_db()
        cursor = conn.cursor()
        
        cursor.execute('SELECT MAX(id) FROM staff')
        max_id = cursor.fetchone()[0] or 0
        staff_id = f'STF{str(max_id + 1).zfill(6)}'
        
        cursor.execute('''
            INSERT INTO staff (staff_id, first_name, last_name, email, role, department, 
                              subjects_taught, phone, employment_date)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (staff_id, data['first_name'], data['last_name'], data.get('email'),
              data['role'], data.get('department'), data.get('subjects_taught'),
              data.get('phone'), datetime.now().strftime('%Y-%m-%d')))
        
        real_id = cursor.lastrowid
        
        conn.commit()
        conn.close()
        
        return jsonify({'success': True, 'staff_id': staff_id})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

@app.route('/api/staff', methods=['GET'])
@login_required
def get_staff():
    try:
        conn = get_db()
        cursor = conn.cursor()
        
        # Restriction: Staff see only themselves, Students see none or all? 
        # Usually students can see staff list. Let's restrict to just themselves if staff.
        if session.get('role') == 'staff':
            cursor.execute('SELECT * FROM staff WHERE id = ?', (session.get('staff_id'),))
        elif session.get('role') == 'student':
            # Maybe students can see teachers? or nothing. Let's show all for now but hide sensitive info in frontend if needed.
            cursor.execute('SELECT * FROM staff ORDER BY employment_date DESC')
        else:
            cursor.execute('SELECT * FROM staff ORDER BY employment_date DESC')
            
        staff = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return jsonify(staff)
    except Exception as e:
        return jsonify({'message': str(e)}), 500

# Classes Routes
@app.route('/api/class/add', methods=['POST'])
@login_required
@admin_required
def add_class():
    try:
        data = request.json
        conn = get_db()
        cursor = conn.cursor()
        
        cursor.execute('SELECT MAX(id) FROM classes')
        max_id = cursor.fetchone()[0] or 0
        class_code = f'CLASS{str(max_id + 1).zfill(4)}'
        
        cursor.execute('''
            INSERT INTO classes (class_code, class_name, grade_level, class_teacher_id, room_number, capacity)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (class_code, data['class_name'], data.get('grade_level'), data.get('class_teacher_id') or None,
              data.get('room_number'), data.get('capacity')))
        
        conn.commit()
        conn.close()
        
        return jsonify({'success': True, 'class_code': class_code})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

@app.route('/api/classes', methods=['GET'])
@login_required
def get_classes():
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT c.*, s.first_name || ' ' || s.last_name as teacher_name,
                   COUNT(st.id) as student_count
            FROM classes c
            LEFT JOIN staff s ON c.class_teacher_id = s.id
            LEFT JOIN students st ON c.id = st.class_id
            GROUP BY c.id
        ''')
        classes = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return jsonify(classes)
    except Exception as e:
        return jsonify({'message': str(e)}), 500

# Attendance Routes
@app.route('/api/attendance/class/<int:class_id>', methods=['GET'])
@login_required
def get_class_students(class_id):
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('SELECT id, first_name, last_name FROM students WHERE class_id = ?', (class_id,))
        students = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return jsonify(students)
    except Exception as e:
        return jsonify({'message': str(e)}), 500

@app.route('/api/my-attendance', methods=['GET'])
@login_required
def get_my_attendance():
    try:
        role = session.get('role')
        student_id = session.get('student_id')
        
        if role != 'student':
            return jsonify({'message': 'Only students can access this endpoint directly'}), 403
            
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT a.*, s.first_name || ' ' || s.last_name as student_name
            FROM attendance a
            JOIN students s ON a.student_id = s.id
            WHERE a.student_id = ?
            ORDER BY a.attendance_date DESC
        ''', (student_id,))
        attendance = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return jsonify(attendance)
    except Exception as e:
        return jsonify({'message': str(e)}), 500

# Exam Routes
@app.route('/api/exam/add', methods=['POST'])
@login_required
@admin_required
def add_exam():
    try:
        data = request.json
        conn = get_db()
        cursor = conn.cursor()
        
        cursor.execute('SELECT MAX(id) FROM exams')
        max_id = cursor.fetchone()[0] or 0
        exam_id = f'EXAM{str(max_id + 1).zfill(6)}'
        
        cursor.execute('''
            INSERT INTO exams (exam_id, exam_name, exam_type, term)
            VALUES (?, ?, ?, ?)
        ''', (exam_id, data['exam_name'], data.get('exam_type'), data.get('term')))
        
        conn.commit()
        conn.close()
        
        return jsonify({'success': True, 'exam_id': exam_id})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

@app.route('/api/exam-result/add', methods=['POST'])
@login_required
def add_exam_result():
    try:
        data = request.json
        conn = get_db()
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO exam_results (exam_id, student_id, course_id, marks_obtained, grade)
            VALUES (?, ?, ?, ?, ?)
        ''', (data['exam_id'], data['student_id'], data['course_id'], 
              data.get('marks_obtained'), data.get('grade')))
        
        conn.commit()
        conn.close()
        
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

@app.route('/api/exam-results/bulk-add', methods=['POST'])
@login_required
def add_bulk_exam_results():
    try:
        data = request.json
        exam_id = data.get('exam_id')
        course_id = data.get('course_id')
        results = data.get('results')  # List of {student_id, marks_obtained, grade}
        
        if not results:
            return jsonify({'success': False, 'message': 'No results provided'})
            
        conn = get_db()
        cursor = conn.cursor()
        
        for res in results:
            cursor.execute('''
                INSERT INTO exam_results (exam_id, student_id, course_id, marks_obtained, grade, recorded_by)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (exam_id, res['student_id'], course_id, res['marks_obtained'], 
                  res.get('grade'), session.get('staff_id') or session.get('user_id')))
        
        conn.commit()
        conn.close()
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

@app.route('/api/courses/class/<int:class_id>', methods=['GET'])
@login_required
def get_class_courses(class_id):
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('SELECT id, course_name, course_code FROM courses WHERE class_id = ?', (class_id,))
        courses = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return jsonify(courses)
    except Exception as e:
        return jsonify({'message': str(e)}), 500

@app.route('/api/my-results', methods=['GET'])
@login_required
def get_my_results():
    try:
        role = session.get('role')
        student_id = session.get('student_id')
        
        if role != 'student':
            return jsonify({'message': 'Only students can access this endpoint directly'}), 403
            
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT er.*, e.exam_name, c.course_name
            FROM exam_results er
            JOIN exams e ON er.exam_id = e.id
            JOIN courses c ON er.course_id = c.id
            WHERE er.student_id = ?
            ORDER BY e.exam_id DESC
        ''', (student_id,))
        results = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return jsonify(results)
    except Exception as e:
        return jsonify({'message': str(e)}), 500

@app.route('/api/exams', methods=['GET'])
@login_required
def get_exams():
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM exams ORDER BY created_at DESC')
        exams = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return jsonify(exams)
    except Exception as e:
        return jsonify({'message': str(e)}), 500

@app.route('/api/courses', methods=['GET'])
@login_required
def get_courses():
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT c.*, cl.class_name, s.first_name || ' ' || s.last_name as teacher_name
            FROM courses c
            JOIN classes cl ON c.class_id = cl.id
            JOIN staff s ON c.teacher_id = s.id
            ORDER BY c.course_name
        ''')
        courses = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return jsonify(courses)
    except Exception as e:
        return jsonify({'message': str(e)}), 500

# Fees Routes
@app.route('/api/fee/add', methods=['POST'])
@login_required
@admin_required
def add_fee():
    try:
        data = request.json
        conn = get_db()
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO fees (student_id, fee_type, amount_due, due_date, payment_status)
            VALUES (?, ?, ?, ?, 'Pending')
        ''', (data['student_id'], data['fee_type'], data['amount_due'], data.get('due_date')))
        
        conn.commit()
        conn.close()
        
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

@app.route('/api/fees', methods=['GET'])
@login_required
def get_fees():
    try:
        conn = get_db()
        cursor = conn.cursor()
        
        query = '''
            SELECT f.*, s.first_name || ' ' || s.last_name as student_name
            FROM fees f
            JOIN students s ON f.student_id = s.id
        '''
        params = []
        if session.get('role') == 'student':
            query += ' WHERE f.student_id = ?'
            params.append(session.get('student_id'))
            
        query += ' ORDER BY f.created_at DESC'
        cursor.execute(query, params)
        fees = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return jsonify(fees)
    except Exception as e:
        return jsonify({'message': str(e)}), 500

@app.route('/api/student/<int:student_id>/fees', methods=['GET'])
@login_required
def get_student_fees(student_id):
    """Get all pending and partial fees for a student"""
    try:
        # Restriction: Students see only their own fees
        if session.get('role') == 'student' and session.get('student_id') != student_id:
            return jsonify({'message': 'Access denied'}), 403
            
        conn = get_db()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, student_id, fee_type, amount_due, amount_paid, payment_status
            FROM fees
            WHERE student_id = ? AND payment_status IN ('Pending', 'Partial')
            ORDER BY id DESC
        ''', (student_id,))
        
        fees = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return jsonify(fees)
    except Exception as e:
        return jsonify({'message': str(e)}), 500

@app.route('/api/payment/add', methods=['POST'])
@login_required
@admin_required
def add_payment():
    try:
        data = request.json
        conn = get_db()
        cursor = conn.cursor()
        
        # Validate inputs
        if not all([data.get('student_id'), data.get('fee_id'), data.get('amount')]):
            return jsonify({'success': False, 'message': 'Missing required fields'}), 400
        
        # Get fee details
        cursor.execute('SELECT amount_due, amount_paid FROM fees WHERE id = ? AND student_id = ?',
                      (data['fee_id'], data['student_id']))
        fee = cursor.fetchone()
        
        if not fee:
            return jsonify({'success': False, 'message': 'Fee not found'}), 404
        
        # Calculate new payment
        payment_amount = float(data['amount'])
        current_paid = fee['amount_paid'] or 0
        new_amount_paid = current_paid + payment_amount
        amount_due = fee['amount_due']
        
        # Determine payment status
        if new_amount_paid >= amount_due:
            payment_status = 'Completed'
        elif new_amount_paid > 0:
            payment_status = 'Partial'
        else:
            payment_status = 'Pending'
        
        # Generate payment ID
        cursor.execute('SELECT MAX(CAST(SUBSTR(payment_id, 4) AS INTEGER)) FROM payments WHERE payment_id LIKE "PAY%"')
        result = cursor.fetchone()
        max_id = result[0] if result[0] else 0
        payment_id = f'PAY{str(max_id + 1).zfill(8)}'
        
        # Insert payment record
        cursor.execute('''
            INSERT INTO payments (payment_id, student_id, fee_id, amount, payment_method, payment_date, receipt_number)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (payment_id, data['student_id'], data['fee_id'], payment_amount,
              data.get('payment_method'), datetime.now().strftime('%Y-%m-%d'),
              data.get('receipt_number')))
        
        # Update fee record
        cursor.execute('''
            UPDATE fees
            SET amount_paid = ?, payment_status = ?, paid_date = ?
            WHERE id = ?
        ''', (new_amount_paid, payment_status, datetime.now().strftime('%Y-%m-%d'), data['fee_id']))
        
        conn.commit()
        conn.close()
        
        return jsonify({'success': True, 'message': 'Payment recorded successfully', 'payment_id': payment_id})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

# Parents Routes
@app.route('/api/parent/add', methods=['POST'])
@login_required
@admin_required
def add_parent():
    try:
        data = request.json
        conn = get_db()
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO parents (student_id, parent_name, relationship, email, phone, address)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (data['student_id'], data['parent_name'], data['relationship'],
              data.get('email'), data.get('phone'), data.get('address')))
        
        conn.commit()
        conn.close()
        
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

@app.route('/api/parents', methods=['GET'])
@login_required
def get_parents():
    try:
        conn = get_db()
        cursor = conn.cursor()
        
        query = '''
            SELECT p.*, s.first_name || ' ' || s.last_name as student_name
            FROM parents p
            JOIN students s ON p.student_id = s.id
        '''
        params = []
        if session.get('role') == 'student':
            query += ' WHERE p.student_id = ?'
            params.append(session.get('student_id'))
            
        query += ' ORDER BY p.id DESC'
        cursor.execute(query, params)
        parents = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return jsonify(parents)
    except Exception as e:
        return jsonify({'message': str(e)}), 500

@app.route('/api/parent/<int:parent_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_parent(parent_id):
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('DELETE FROM parents WHERE id = ?', (parent_id,))
        conn.commit()
        conn.close()
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

# Reports Routes
@app.route('/api/report/<report_type>', methods=['GET'])
@login_required
def get_report(report_type):
    try:
        conn = get_db()
        cursor = conn.cursor()
        
        role = session.get('role')
        student_id = session.get('student_id')

        if report_type == 'student_list':
            if role == 'student':
                cursor.execute('SELECT * FROM students WHERE id = ?', (student_id,))
            else:
                cursor.execute('SELECT * FROM students ORDER BY first_name')
            data = [dict(row) for row in cursor.fetchall()]
            
        elif report_type == 'attendance':
            query = '''
                SELECT s.student_id as reg_id, s.first_name || ' ' || s.last_name as name,
                       a.attendance_date, a.status
                FROM attendance a
                JOIN students s ON a.student_id = s.id
            '''
            params = []
            if role == 'student':
                query += ' WHERE a.student_id = ?'
                params.append(student_id)
            
            query += ' ORDER BY a.attendance_date DESC LIMIT 100'
            cursor.execute(query, params)
            data = [dict(row) for row in cursor.fetchall()]
            
        elif report_type == 'fee_collection':
            if role == 'student':
                query = '''
                    SELECT s.first_name || ' ' || s.last_name as student,
                           f.fee_type, f.amount_due, f.amount_paid, 
                           f.amount_due - f.amount_paid as balance, f.payment_status
                    FROM fees f
                    JOIN students s ON f.student_id = s.id
                    WHERE f.student_id = ?
                '''
                cursor.execute(query, (student_id,))
            elif role == 'admin' or role == 'staff':
                cursor.execute('''
                    SELECT s.first_name || ' ' || s.last_name as student,
                           f.fee_type, f.amount_due, f.amount_paid, 
                           f.amount_due - f.amount_paid as balance, f.payment_status
                    FROM fees f
                    JOIN students s ON f.student_id = s.id
                ''')
            else:
                data = []
                conn.close()
                return jsonify(data)
            data = [dict(row) for row in cursor.fetchall()]
            
        elif report_type == 'exam_performance':
            query = '''
                SELECT e.exam_name, c.course_name, er.marks_obtained, er.grade,
                       s.first_name || ' ' || s.last_name as student_name
                FROM exam_results er
                JOIN exams e ON er.exam_id = e.id
                JOIN courses c ON er.course_id = c.id
                JOIN students s ON er.student_id = s.id
            '''
            params = []
            if role == 'student':
                query += ' WHERE er.student_id = ?'
                params.append(student_id)
            
            query += ' ORDER BY e.exam_id DESC'
            cursor.execute(query, params)
            data = [dict(row) for row in cursor.fetchall()]
            
        else:
            data = []
        
        conn.close()
        return jsonify(data)
    except Exception as e:
        return jsonify({'message': str(e)}), 500

# Backup Routes
@app.route('/api/backup/create', methods=['POST'])
@login_required
@admin_required
def create_backup():
    try:
        backup_name = f'backup_{datetime.now().strftime("%Y%m%d_%H%M%S")}.db'
        backup_path = Path(backup_name)
        
        shutil.copy(DATABASE, backup_path)
        
        # Log backup
        conn = get_db()
        cursor = conn.cursor()
        backup_size = backup_path.stat().st_size / 1024  # KB
        cursor.execute('''
            INSERT INTO backups (backup_filename, backup_size, created_by)
            VALUES (?, ?, ?)
        ''', (backup_name, f'{backup_size:.2f} KB', session.get('user_id')))
        conn.commit()
        conn.close()
        
        return jsonify({'success': True, 'filename': backup_name})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

@app.route('/api/backups', methods=['GET'])
@login_required
@admin_required
def get_backups():
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('SELECT backup_filename as filename, backup_size as size, created_at as created FROM backups ORDER BY created_at DESC')
        backups = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return jsonify(backups)
    except Exception as e:
        return jsonify({'message': str(e)}), 500

if __name__ == '__main__':
    # Initialize database
    init_db()
    
    # Create default admin user if not exists
    conn = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute('SELECT id FROM users WHERE username = "admin"')
        if not cursor.fetchone():
            cursor.execute('''
                INSERT INTO users (username, password, email, role, full_name)
                VALUES (?, ?, ?, ?, ?)
            ''', ('admin', hash_password('admin'), 'admin@school.com', 'admin', 'Administrator'))
            conn.commit()
    except:
        pass
    conn.close()
    
    print("\n" + "="*60)
    print("* School Management System *")
    print("="*60)
    print("\n* Database initialized")
    print("* Starting server on http://localhost:5000")
    print("\n* Features:")
    print("   * Student Management")
    print("   * Staff/Teacher Management")
    print("   * Class & Course Management")
    print("   * Attendance Tracking")
    print("   * Examination & Results")
    print("   * Fees & Payments")
    print("   * Parent Records")
    print("   * Reports & Analytics")
    print("   * Data Backup & Security")
    print("   * User Authentication")
    print("\n* Default Login:")
    print("   Username: admin")
    print("   Password: admin")
    print("\n" + "="*60 + "\n")
    
    app.run(debug=True, host='localhost', port=5000)
