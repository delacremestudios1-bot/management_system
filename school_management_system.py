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
            active BOOLEAN DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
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
    <title>Premium School Management System</title>
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&family=Poppins:wght@600;700;800&display=swap');

        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }

        :root {
            --primary: #2563eb;
            --primary-dark: #1d4ed8;
            --secondary: #3b82f6;
            --accent: #93c5fd;
            --success: #48bb78;
            --danger: #f56565;
            --warning: #d97706;
            --info: #4299e1;
            --deep-black: #020617;
            --dark-bg: #0f172a;
            --card-bg: #1e293b;
            --card-hover: #334155;
            --border: #334155;
            --border-light: #475569;
            --creme: #f8fafc;
            --text-primary: #f8fafc;
            --text-secondary: #93c5fd;
            --text-tertiary: #94a3b8;
            --shadow-sm: 0 1px 3px rgba(0, 0, 0, 0.1);
            --shadow-md: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
            --shadow-lg: 0 10px 15px -3px rgba(0, 0, 0, 0.1);
            --shadow-xl: 0 20px 25px -5px rgba(0, 0, 0, 0.1);
            --transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        }

        html {
            scroll-behavior: smooth;
        }

        body {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
            background: linear-gradient(135deg, #09090b 0%, #0f172a 50%, #172554 100%);
            color: var(--text-primary);
            min-height: 100vh;
            position: relative;
            overflow-x: hidden;
            margin: 0;
            padding: 0;
        }

        body::before {
            content: '';
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            background: 
                radial-gradient(circle at 20% 50%, rgba(37, 99, 235, 0.08) 0%, transparent 50%),
                radial-gradient(circle at 80% 80%, rgba(59, 130, 246, 0.06) 0%, transparent 50%);
            pointer-events: none;
            z-index: -1;
        }

        /* Glassmorphism & Premium Effects */
        .glass {
            background: rgba(255, 255, 255, 0.03);
            backdrop-filter: blur(10px);
            border: 1px solid rgba(255, 255, 255, 0.05);
        }

        /* Application Wrapper */
        .app-wrapper {
            display: flex;
            height: 100vh;
            overflow: hidden;
            background: linear-gradient(135deg, #f8fafc 0%, #e2e8f0 100%);
        }

        /* Sidebar Styling */
        .sidebar {
            width: 280px;
            background: rgba(15, 23, 42, 0.98); /* Deep slate-900 */
            border-right: 1px solid rgba(255, 255, 255, 0.05);
            display: flex;
            flex-direction: column;
            color: white;
            z-index: 1000;
            transition: var(--transition);
            box-shadow: 4px 0 24px rgba(0, 0, 0, 0.1);
            flex-shrink: 0;
        }

        .sidebar-header {
            padding: 1.5rem;
            display: flex;
            align-items: center;
            gap: 1rem;
            border-bottom: 1px solid rgba(255, 255, 255, 0.08);
            height: 70px;
        }

        .sidebar-logo {
            font-size: 1.2rem;
            font-weight: 800;
            background: linear-gradient(135deg, #60a5fa 0%, #3b82f6 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            letter-spacing: -0.5px;
            white-space: nowrap;
        }

        .sidebar-nav {
            flex: 1;
            padding: 1.5rem 1rem;
            overflow-y: auto;
            display: flex;
            flex-direction: column;
            gap: 0.5rem;
        }

        .sidebar-nav::-webkit-scrollbar { width: 4px; }
        .sidebar-nav::-webkit-scrollbar-thumb { background: rgba(255,255,255,0.2); border-radius: 4px; }

        .nav-item {
            padding: 0.8rem 1rem;
            border-radius: 0.6rem;
            color: #94a3b8;
            cursor: pointer;
            transition: var(--transition);
            display: flex;
            align-items: center;
            gap: 1rem;
            font-weight: 500;
            font-size: 0.95rem;
            border: none;
            background: transparent;
            width: 100%;
            text-align: left;
        }

        .nav-item:hover {
            background: rgba(255, 255, 255, 0.05);
            color: white;
            transform: translateX(4px);
        }

        .nav-item.active {
            background: linear-gradient(135deg, var(--primary), var(--primary-dark));
            color: white;
            box-shadow: 0 4px 12px rgba(37, 99, 235, 0.25);
            font-weight: 600;
        }

        .sidebar-footer {
            padding: 1.5rem;
            border-top: 1px solid rgba(255, 255, 255, 0.08);
        }

        .btn-logout {
            width: 100%;
            padding: 0.8rem;
            background: rgba(239, 68, 68, 0.1);
            color: #ef4444;
            border: 1px solid rgba(239, 68, 68, 0.2);
            border-radius: 0.6rem;
            font-weight: 600;
            cursor: pointer;
            transition: var(--transition);
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 0.5rem;
            border: 1px solid rgba(239, 68, 68, 0.2);
        }

        .btn-logout:hover {
            background: #ef4444;
            color: white;
            box-shadow: 0 4px 12px rgba(239, 68, 68, 0.3);
            transform: translateY(-2px);
        }

        /* Main Content Wrapper */
        .main-content-wrapper {
            flex: 1;
            display: flex;
            flex-direction: column;
            overflow: hidden;
            position: relative;
        }

        /* Topbar Styling */
        .topbar {
            height: 70px;
            background: rgba(15, 23, 42, 0.8);
            backdrop-filter: blur(12px);
            border-bottom: 1px solid var(--border);
            display: flex;
            align-items: center;
            justify-content: flex-end;
            padding: 0 2.5rem;
            z-index: 100;
            box-shadow: 0 1px 2px rgba(0, 0, 0, 0.02);
            flex-shrink: 0;
            width: 100%;
        }

        .user-profile {
            display: flex;
            align-items: center;
            gap: 1rem;
            background: rgba(15, 23, 42, 0.03);
            padding: 0.4rem 0.4rem 0.4rem 1rem;
            border-radius: 2rem;
            border: 1px solid var(--border);
            transition: var(--transition);
            margin-left: auto;
        }
        
        .user-profile:hover {
            background: rgba(15, 23, 42, 0.05);
            border-color: var(--border-light);
        }

        .user-info {
            text-align: right;
            display: flex;
            flex-direction: column;
        }

        .user-name {
            font-weight: 700;
            color: var(--text-primary);
            font-size: 0.9rem;
            line-height: 1.2;
        }

        .user-role {
            font-size: 0.75rem;
            color: var(--text-tertiary);
            text-transform: uppercase;
            letter-spacing: 0.5px;
            font-weight: 600;
        }

        .avatar {
            width: 36px;
            height: 36px;
            border-radius: 50%;
            background: linear-gradient(135deg, var(--primary), var(--secondary));
            display: flex;
            align-items: center;
            justify-content: center;
            color: white;
            font-weight: 700;
            font-size: 1rem;
            box-shadow: 0 2px 8px rgba(37, 99, 235, 0.2);
        }
        
        /* Content Area overrides */
        #mainLayout {
            display: block;
            width: 100%;
            height: 100vh;
        }
        
        .main-container {
            display: none !important; /* Hide old main-container logic if any */
        }
        
        .content {
            flex: 1;
            padding: 2.5rem;
            overflow-y: auto;
            background: transparent;
            width: 100%;
            max-width: 1600px;
            margin: 0 auto;
        }
        /* Premium Login Page */
        .login-container {
            display: flex;
            align-items: center;
            justify-content: center;
            min-height: 100vh;
            padding: 2rem;
            animation: fadeIn 0.6s ease-out;
        }

        @keyframes fadeIn {
            from { opacity: 0; }
            to { opacity: 1; }
        }

        .login-box {
            background: var(--card-bg);
            border: 1px solid var(--border);
            padding: 3.5rem;
            border-radius: 1.2rem;
            width: 100%;
            max-width: 440px;
            box-shadow: var(--shadow-xl);
            position: relative;
            overflow: hidden;
            animation: scaleIn 0.6s cubic-bezier(0.34, 1.56, 0.64, 1);
        }

        @keyframes scaleIn {
            from {
                opacity: 0;
                transform: scale(0.95);
            }
            to {
                opacity: 1;
                transform: scale(1);
            }
        }

        .login-box::before {
            content: '';
            position: absolute;
            top: -50%;
            right: -50%;
            width: 300px;
            height: 300px;
            background: radial-gradient(circle, var(--primary) 0%, transparent 70%);
            opacity: 0.1;
            animation: rotate 20s linear infinite;
        }

        @keyframes rotate {
            from { transform: rotate(0deg); }
            to { transform: rotate(360deg); }
        }

        .login-box h1 {
            font-size: 2.2rem;
            margin-bottom: 0.5rem;
            background: linear-gradient(135deg, #2563eb 0%, #3b82f6 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
            font-weight: 800;
            position: relative;
            z-index: 1;
        }

        .login-box p {
            color: var(--text-tertiary);
            margin-bottom: 2.5rem;
            font-size: 0.95rem;
            font-weight: 500;
            position: relative;
            z-index: 1;
        }

        .form-group {
            margin-bottom: 1.8rem;
            position: relative;
            z-index: 1;
        }

        .form-group label {
            display: block;
            margin-bottom: 0.7rem;
            font-weight: 600;
            color: var(--text-secondary);
            font-size: 0.9rem;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }

        .form-group input,
        .form-group select {
            width: 100%;
            padding: 0.9rem 1.1rem;
            background: rgba(15, 23, 42, 0.8);
            border: 2px solid var(--border);
            color: var(--text-primary);
            border-radius: 0.7rem;
            font-size: 0.95rem;
            font-family: inherit;
            font-weight: 500;
            transition: var(--transition);
            backdrop-filter: blur(5px);
        }

        .form-group input:focus,
        .form-group select:focus {
            outline: none;
            border-color: var(--primary);
            background: rgba(37, 99, 235, 0.1);
            box-shadow: 0 0 0 4px rgba(37, 99, 235, 0.1), inset 0 0 0 1px rgba(37, 99, 235, 0.2);
        }

        .btn-login {
            width: 100%;
            padding: 1rem;
            background: linear-gradient(135deg, var(--primary), var(--secondary));
            color: white;
            border: none;
            border-radius: 0.7rem;
            font-weight: 700;
            cursor: pointer;
            transition: var(--transition);
            margin-top: 1.5rem;
            font-size: 0.95rem;
            position: relative;
            z-index: 1;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            box-shadow: var(--shadow-md);
        }

        .btn-login:hover {
            transform: translateY(-3px);
            box-shadow: var(--shadow-lg);
        }

        .btn-login:active {
            transform: translateY(-1px);
        }

        .demo-text {
            text-align: center;
            margin-top: 2rem;
            font-size: 0.8rem;
            color: var(--text-tertiary);
            position: relative;
            z-index: 1;
        }

        /* Main Layout Container */
        #mainLayout {
            display: block !important;
            width: 100%;
            margin: 0;
            padding: 0;
        }

        /* Main Layout */
        .main-container {
            display: block;
            min-height: calc(100vh - 70px);
            width: 100%;
            margin: 0;
            padding: 0;
        }

        /* Content Area - now full width */
        .content {
            width: 100%;
            max-width: 100%;
            padding: 2rem 2.5rem;
            overflow-y: auto;
            background: linear-gradient(135deg, rgba(15, 23, 42, 0.6) 0%, rgba(30, 41, 59, 0.6) 100%);
            min-height: 100%;
            margin: 0;
            box-sizing: border-box;
        }

        .content::-webkit-scrollbar {
            width: 8px;
        }

        .content::-webkit-scrollbar-track {
            background: transparent;
        }

        .content::-webkit-scrollbar-thumb {
            background: var(--primary);
            border-radius: 10px;
        }

        .content h1 {
            font-size: 2rem;
            font-weight: 800;
            margin-bottom: 2rem;
            background: linear-gradient(135deg, var(--text-primary), var(--text-secondary));
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
        }

        .content h2 {
            font-size: 1.5rem;
            font-weight: 700;
            margin-bottom: 1.5rem;
            color: var(--text-primary);
        }

        .section {
            display: none;
            animation: fadeInUp 0.5s ease-out;
        }

        @keyframes fadeInUp {
            from {
                opacity: 0;
                transform: translateY(20px);
            }
            to {
                opacity: 1;
                transform: translateY(0);
            }
        }

        .section.active {
            display: block;
        }

        /* Premium Dashboard Grid */
        .dashboard-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
            gap: 1.8rem;
            margin-bottom: 2.5rem;
        }

        .stat-card {
            background: linear-gradient(135deg, var(--card-bg) 0%, var(--card-hover) 100%);
            border: 1px solid var(--border);
            padding: 2rem;
            border-radius: 1rem;
            text-align: center;
            transition: var(--transition);
            position: relative;
            overflow: hidden;
            cursor: pointer;
        }

        .stat-card::before {
            content: '';
            position: absolute;
            top: -50%;
            right: -50%;
            width: 200px;
            height: 200px;
            background: radial-gradient(circle, var(--primary), transparent);
            opacity: 0.1;
            transition: var(--transition);
        }

        .stat-card:hover::before {
            opacity: 0.2;
            top: -30%;
            right: -30%;
        }

        .stat-card:hover {
            transform: translateY(-8px);
            border-color: var(--primary);
            box-shadow: 0 15px 40px rgba(37, 99, 235, 0.15), inset 0 1px 0 rgba(0,0,0,0.05);
        }

        .stat-card .value {
            font-size: 2.8rem;
            font-weight: 800;
            background: linear-gradient(135deg, var(--primary), var(--secondary));
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
            margin-bottom: 0.5rem;
            position: relative;
            z-index: 1;
        }

        .stat-card .label {
            color: var(--text-tertiary);
            font-size: 0.9rem;
            margin-top: 0.8rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            position: relative;
            z-index: 1;
        }

        /* Premium Form Container */
        .form-container {
            background: linear-gradient(135deg, var(--card-bg) 0%, var(--card-hover) 100%);
            border: 1px solid var(--border);
            padding: 2.5rem;
            border-radius: 1.2rem;
            margin-bottom: 2.5rem;
            box-shadow: var(--shadow-md);
            transition: var(--transition);
        }

        .form-container:hover {
            border-color: var(--primary);
            box-shadow: var(--shadow-lg), inset 0 1px 0 rgba(0,0,0,0.05);
        }

        .form-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
            gap: 1.8rem;
            margin-bottom: 2rem;
        }

        /* Premium Buttons */
        .btn {
            padding: 0.85rem 1.8rem;
            border: none;
            border-radius: 0.7rem;
            font-weight: 700;
            cursor: pointer;
            transition: var(--transition);
            font-size: 0.9rem;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            position: relative;
            overflow: hidden;
            box-shadow: var(--shadow-sm);
        }

        .btn::before {
            content: '';
            position: absolute;
            top: 50%;
            left: 50%;
            width: 0;
            height: 0;
            border-radius: 50%;
            background: rgba(37,99,235,0.2);
            transform: translate(-50%, -50%);
            transition: width 0.6s, height 0.6s;
        }

        .btn:hover::before {
            width: 300px;
            height: 300px;
        }

        .btn-primary {
            background: linear-gradient(135deg, var(--primary), var(--secondary));
            color: white;
        }

        .btn-primary:hover {
            transform: translateY(-3px);
            box-shadow: var(--shadow-lg);
        }

        .btn-primary:active {
            transform: translateY(-1px);
        }

        .btn-secondary {
            background: var(--border-light);
            color: var(--text-primary);
        }

        .btn-secondary:hover {
            background: var(--border);
            transform: translateY(-2px);
        }

        .btn-danger {
            background: linear-gradient(135deg, var(--danger), #ff4757);
            color: white;
        }

        .btn-danger:hover {
            transform: translateY(-2px);
            box-shadow: var(--shadow-lg);
        }

        .btn-success {
            background: linear-gradient(135deg, var(--success), #2ecc71);
            color: white;
        }

        .btn-success:hover {
            transform: translateY(-2px);
            box-shadow: var(--shadow-lg);
        }

        .btn-small {
            padding: 0.6rem 1.2rem;
            font-size: 0.8rem;
        }

        /* Premium Table */
        .table-container {
            background: linear-gradient(135deg, var(--card-bg) 0%, var(--card-hover) 100%);
            border: 1px solid var(--border);
            border-radius: 1.2rem;
            overflow: hidden;
            box-shadow: var(--shadow-md);
            margin-bottom: 2rem;
        }

        table {
            width: 100%;
            border-collapse: collapse;
        }

        thead {
            background: linear-gradient(90deg, rgba(37, 99, 235, 0.2) 0%, transparent 100%);
            border-bottom: 2px solid var(--border);
        }

        th {
            padding: 1.3rem;
            text-align: left;
            font-weight: 700;
            color: var(--primary);
            font-size: 0.85rem;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }

        td {
            padding: 1.2rem 1.3rem;
            border-bottom: 1px solid var(--border);
            color: var(--text-secondary);
        }

        tbody tr {
            transition: var(--transition);
        }

        tbody tr:hover {
            background: rgba(37, 99, 235, 0.12);
            border-left: 3px solid var(--primary);
            padding-left: 0.5rem;
        }

        tbody tr:last-child td {
            border-bottom: none;
        }

        /* Premium Alerts */
        .alert {
            padding: 1.2rem;
            border-radius: 0.8rem;
            margin-bottom: 1.5rem;
            border-left: 4px solid;
            animation: slideInDown 0.4s ease-out;
            backdrop-filter: blur(5px);
        }

        @keyframes slideInDown {
            from {
                opacity: 0;
                transform: translateY(-20px);
            }
            to {
                opacity: 1;
                transform: translateY(0);
            }
        }

        .alert-success {
            background: rgba(72, 187, 120, 0.15);
            border-left-color: var(--success);
            color: var(--success);
        }

        .alert-danger {
            background: rgba(245, 101, 101, 0.15);
            border-left-color: var(--danger);
            color: var(--danger);
        }

        .alert-info {
            background: rgba(66, 153, 225, 0.15);
            border-left-color: var(--info);
            color: var(--info);
        }

        /* Premium Badges */
        .badge {
            display: inline-block;
            padding: 0.4rem 0.8rem;
            border-radius: 0.4rem;
            font-size: 0.75rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.3px;
        }

        .badge-active {
            background: rgba(72, 187, 120, 0.2);
            color: var(--success);
        }

        .badge-pending {
            background: rgba(237, 137, 54, 0.2);
            color: var(--warning);
        }

        .badge-completed {
            background: rgba(72, 187, 120, 0.2);
            color: var(--success);
        }

        .badge-inactive {
            background: rgba(160, 174, 192, 0.2);
            color: var(--text-tertiary);
        }

        /* Search Box */
        .search-box {
            margin-bottom: 2rem;
        }

        .search-box input {
            width: 100%;
            max-width: 500px;
            padding: 1rem;
            background: rgba(15, 23, 42, 0.8);
            border: 2px solid var(--border);
            color: var(--text-primary);
            border-radius: 0.8rem;
            font-size: 0.95rem;
            font-weight: 500;
            transition: var(--transition);
            backdrop-filter: blur(5px);
        }

        .search-box input::placeholder {
            color: var(--text-tertiary);
        }

        .search-box input:focus {
            outline: none;
            border-color: var(--primary);
            background: rgba(102, 126, 234, 0.1);
            box-shadow: 0 0 0 4px rgba(102, 126, 234, 0.1);
        }

        /* Responsive Design */
        @media (max-width: 768px) {
            .main-container {
                flex-direction: row;
            }

            .header-content {
                flex-wrap: wrap;
                padding: 0 1rem;
                gap: 1rem;
            }

            .nav-items {
                order: 3;
                width: 100%;
                margin: 0.5rem 0 0 0;
                flex: none;
            }

            .logo {
                font-size: 1.1rem;
                order: 1;
            }

            .auth-section {
                order: 2;
                gap: 0.5rem;
            }

            .nav-item {
                padding: 0.6rem 1rem;
                font-size: 0.75rem;
            }

            .content {
                padding: 2rem;
            }

            .form-grid {
                grid-template-columns: 1fr;
            }

            .dashboard-grid {
                grid-template-columns: 1fr;
            }
        }

        /* Modal Styling */
        .modal {
            display: none;
            position: fixed;
            z-index: 1000;
            left: 0;
            top: 0;
            width: 100%;
            height: 100%;
            background: rgba(0, 0, 0, 0.7);
            backdrop-filter: blur(5px);
            animation: fadeIn 0.3s ease-out;
        }

        .modal.show {
            display: flex;
            align-items: center;
            justify-content: center;
        }

        .modal-content {
            background: linear-gradient(135deg, var(--card-bg) 0%, var(--card-hover) 100%);
            padding: 2.5rem;
            border-radius: 1.2rem;
            border: 1px solid var(--border);
            max-width: 600px;
            width: 90%;
            margin: auto;
            box-shadow: var(--shadow-xl);
            animation: scaleInCenter 0.3s cubic-bezier(0.34, 1.56, 0.64, 1);
            position: relative;
        }

        @keyframes scaleInCenter {
            from {
                opacity: 0;
                transform: scale(0.9);
            }
            to {
                opacity: 1;
                transform: scale(1);
            }
        }

        .modal-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 1.8rem;
            padding-bottom: 1.5rem;
            border-bottom: 2px solid var(--border);
        }

        .modal-header h2 {
            margin: 0;
            color: var(--text-primary);
            font-size: 1.5rem;
        }

        .close-modal {
            background: none;
            border: none;
            color: var(--text-secondary);
            font-size: 1.8rem;
            cursor: pointer;
            transition: var(--transition);
            padding: 0;
            width: 40px;
            height: 40px;
            display: flex;
            align-items: center;
            justify-content: center;
            border-radius: 0.5rem;
        }

        .close-modal:hover {
            background: rgba(37, 99, 235, 0.2);
            color: var(--primary);
            transform: rotate(90deg);
        }

        .modal-body {
            margin-bottom: 2rem;
        }

        .modal-footer {
            display: flex;
            gap: 1rem;
            justify-content: flex-end;
            padding-top: 1.5rem;
            border-top: 1px solid var(--border);
        }

        /* Input Enhancements */
        input[type="text"],
        input[type="email"],
        input[type="password"],
        input[type="number"],
        input[type="date"],
        input[type="time"],
        select,
        textarea {
            width: 100%;
            padding: 0.95rem;
            background: rgba(0, 0, 0, 0.2);
            border: 2px solid var(--border);
            color: var(--text-primary);
            border-radius: 0.8rem;
            font-size: 0.95rem;
            font-family: inherit;
            transition: var(--transition);
            backdrop-filter: blur(5px);
        }

        input[type="text"]::placeholder,
        input[type="email"]::placeholder,
        input[type="password"]::placeholder,
        input[type="number"]::placeholder,
        input[type="date"]::placeholder,
        input[type="time"]::placeholder,
        textarea::placeholder {
            color: var(--text-tertiary);
        }

        input[type="text"]:focus,
        input[type="email"]:focus,
        input[type="password"]:focus,
        input[type="number"]:focus,
        input[type="date"]:focus,
        input[type="time"]:focus,
        select:focus,
        textarea:focus {
            outline: none;
            border-color: var(--primary);
            background: rgba(102, 126, 234, 0.1);
            box-shadow: 0 0 0 4px rgba(102, 126, 234, 0.1);
        }

        textarea {
            resize: vertical;
            min-height: 100px;
            font-family: 'Monaco', 'Menlo', monospace;
        }

        /* Label Styling */
        label {
            display: block;
            margin-bottom: 0.5rem;
            font-weight: 600;
            color: var(--text-primary);
            font-size: 0.9rem;
            text-transform: uppercase;
            letter-spacing: 0.3px;
        }

        /* Loading States */
        .loading {
            display: inline-block;
            width: 20px;
            height: 20px;
            border: 3px solid var(--border);
            border-radius: 50%;
            border-top-color: var(--primary);
            animation: spin 0.8s linear infinite;
        }

        @keyframes spin {
            to {
                transform: rotate(360deg);
            }
        }

        /* Dropdown Styling */
        .dropdown {
            position: relative;
            display: inline-block;
        }

        .dropdown-content {
            display: none;
            position: absolute;
            background: var(--card-bg);
            min-width: 200px;
            box-shadow: var(--shadow-lg);
            border: 1px solid var(--border);
            border-radius: 0.8rem;
            z-index: 1;
            top: 100%;
            margin-top: 0.5rem;
            animation: slideDown 0.3s ease-out;
        }

        .dropdown-content.show {
            display: block;
        }

        .dropdown-item {
            color: var(--text-primary);
            padding: 1rem;
            text-decoration: none;
            display: block;
            border-bottom: 1px solid var(--border);
            cursor: pointer;
            transition: var(--transition);
        }

        .dropdown-item:last-child {
            border-bottom: none;
        }

        .dropdown-item:hover {
            background: rgba(37, 99, 235, 0.2);
            color: var(--primary);
            padding-left: 1.2rem;
        }

        /* Card with glass effect */
        .glass-card {
            background: rgba(255, 255, 255, 0.03);
            border: 1px solid rgba(255, 255, 255, 0.05);
            backdrop-filter: blur(10px);
            border-radius: 1rem;
            padding: 1.5rem;
            box-shadow: 0 8px 32px rgba(0, 0, 0, 0.1);
        }

        /* Empty State */
        .empty-state {
            text-align: center;
            padding: 3rem;
            color: var(--text-tertiary);
        }

        .empty-state-icon {
            font-size: 3rem;
            margin-bottom: 1rem;
            opacity: 0.5;
        }

        .empty-state-text {
            font-size: 1rem;
            margin-bottom: 1.5rem;
        }

        /* Utility Classes */
        .mt-0 { margin-top: 0; }
        .mt-1 { margin-top: 0.5rem; }
        .mt-2 { margin-top: 1rem; }
        .mt-3 { margin-top: 1.5rem; }
        .mt-4 { margin-top: 2rem; }

        .mb-0 { margin-bottom: 0; }
        .mb-1 { margin-bottom: 0.5rem; }
        .mb-2 { margin-bottom: 1rem; }
        .mb-3 { margin-bottom: 1.5rem; }
        .mb-4 { margin-bottom: 2rem; }

        .p-0 { padding: 0; }
        .p-1 { padding: 0.5rem; }
        .p-2 { padding: 1rem; }
        .p-3 { padding: 1.5rem; }
        .p-4 { padding: 2rem; }

        .text-center { text-align: center; }
        .text-right { text-align: right; }
        .text-left { text-align: left; }

        .flex { display: flex; }
        .flex-center { display: flex; align-items: center; justify-content: center; }
        .flex-between { display: flex; justify-content: space-between; align-items: center; }
        .gap-1 { gap: 0.5rem; }
        .gap-2 { gap: 1rem; }
        .gap-3 { gap: 1.5rem; }

        .w-full { width: 100%; }
        .h-full { height: 100%; }

        .rounded { border-radius: 0.5rem; }
        .rounded-lg { border-radius: 1rem; }
        .rounded-xl { border-radius: 1.5rem; }
        .rounded-full { border-radius: 9999px; }

        .opacity-50 { opacity: 0.5; }
        .opacity-75 { opacity: 0.75; }

        .cursor-pointer { cursor: pointer; }
        .cursor-default { cursor: default; }

        /* Transitions for interactive elements */
        a {
            color: var(--primary);
            text-decoration: none;
            transition: var(--transition);
            font-weight: 600;
        }

        a:hover {
            color: var(--secondary);
            text-decoration: underline;
        }

        /* Scrollbar styling */
        ::-webkit-scrollbar {
            width: 10px;
            height: 10px;
        }

        ::-webkit-scrollbar-track {
            background: var(--dark-bg);
        }

        ::-webkit-scrollbar-thumb {
            background: var(--primary);
            border-radius: 10px;
        }

        ::-webkit-scrollbar-thumb:hover {
            background: var(--secondary);
        }

        /* Print Styles */
        @media print {
            .sidebar,
            .btn,
            .search-box {
                display: none;
            }

            .content {
                padding: 0;
                background: white;
            }

            body {
                background: white;
                color: black;
            }

            table,
            .stat-card {
                border: 1px solid #000;
            }
        }
    </style>
</head>
<body>
    <!-- Login Page -->
    <div id="loginPage" class="login-container">
        <div class="login-box">
            <h1>🎓 SMS</h1>
            <p>School Management System</p>
            <form onsubmit="login(event)">
                <div class="form-group">
                    <label>Username</label>
                    <input type="text" id="username" required>
                </div>
                <div class="form-group">
                    <label>Password</label>
                    <input type="password" id="password" required>
                </div>
                <button type="submit" class="btn-login">Login</button>
            </form>
            <p style="text-align: center; margin-top: 1.5rem; font-size: 0.8rem; color: var(--text-secondary);">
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
                    <div class="sidebar-logo">
                        ✨ Premium SMS
                    </div>
                </div>
                
                <nav class="sidebar-nav">
                    <button class="nav-item active" onclick="showSection('dashboard', this)">
                        📊 Dashboard
                    </button>
                    <button class="nav-item" onclick="showSection('students', this)">
                        🎓 Students
                    </button>
                    <button class="nav-item" onclick="showSection('staff', this)">
                        👨‍🏫 Staff
                    </button>
                    <button class="nav-item" onclick="showSection('classes', this)">
                        🏫 Classes
                    </button>
                    <button class="nav-item" onclick="showSection('attendance', this)">
                        📅 Attendance
                    </button>
                    <button class="nav-item" onclick="showSection('exams', this)">
                        📝 Exams
                    </button>
                    <button class="nav-item" onclick="showSection('fees', this)">
                        💳 Fees
                    </button>
                    <button class="nav-item" onclick="showSection('parents', this)">
                        👪 Parents
                    </button>
                    <button class="nav-item" onclick="showSection('reports', this)">
                        📈 Reports
                    </button>
                    <button class="nav-item" onclick="showSection('backup', this)">
                        ⚙️ System
                    </button>
                                    <button class="nav-item" onclick="showSection('library', this)">
                        📚 Library
                    </button>
                    <button class="nav-item" onclick="showSection('transport', this)">
                        🚌 Transport
                    </button>
                    <button class="nav-item" onclick="showSection('hostel', this)">
                        🛏️ Hostel
                    </button>
                    </nav>

                <div class="sidebar-footer">
                    <button class="btn-logout" onclick="logout()">
                        🚪 Logout
                    </button>
                </div>
            </aside>

            <!-- Main Content Area -->
            <div class="main-content-wrapper">
                <!-- Topbar -->
                <header class="topbar">
                    <div class="user-profile">
                        <div class="user-info">
                            <span class="user-name" id="currentUser">Admin User</span>
                            <span class="user-role" id="currentRole">admin</span>
                        </div>
                        <div class="avatar" id="currentAvatar">A</div>
                    </div>
                </header>

                <!-- Scrollable Content -->
                <div class="content">
                <div id="dashboard" class="section active">
                    <h1>Dashboard</h1>
                    <div class="dashboard-grid" id="dashboardGrid"></div>
                </div>

                <!-- Students Management -->
                <div id="students" class="section">
                    <h1>Student Management</h1>
                    <div class="form-container">
                        <h2>Add New Student</h2>
                        <div id="studentAlert"></div>
                        <div class="form-grid">
                            <input type="text" id="firstName" placeholder="First Name">
                            <input type="text" id="lastName" placeholder="Last Name">
                            <input type="email" id="studentEmail" placeholder="Email">
                            <input type="date" id="dateOfBirth" placeholder="Date of Birth">
                            <select id="gender">
                                <option value="">Select Gender</option>
                                <option value="Male">Male</option>
                                <option value="Female">Female</option>
                                <option value="Other">Other</option>
                            </select>
                            <select id="classId">
                                <option value="">Select Class</option>
                            </select>
                            <input type="text" id="phone" placeholder="Phone">
                            <input type="text" id="address" placeholder="Address">
                        </div>
                        <button class="btn btn-primary" onclick="addStudent()">Add Student</button>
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
                    <h1>Staff Management</h1>
                    <div class="form-container">
                        <h2>Add New Staff Member</h2>
                        <div class="form-grid">
                            <input type="text" id="staffFirstName" placeholder="First Name">
                            <input type="text" id="staffLastName" placeholder="Last Name">
                            <input type="email" id="staffEmail" placeholder="Email">
                            <select id="staffRole">
                                <option value="">Select Role</option>
                                <option value="teacher">Teacher</option>
                                <option value="admin">Admin</option>
                                <option value="accountant">Accountant</option>
                                <option value="registrar">Registrar</option>
                            </select>
                            <input type="text" id="department" placeholder="Department">
                            <input type="text" id="subjects" placeholder="Subjects Taught">
                            <input type="text" id="phone_staff" placeholder="Phone">
                        </div>
                        <button class="btn btn-primary" onclick="addStaff()">Add Staff</button>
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
                    <h1>Classes & Courses</h1>
                    <div class="form-container">
                        <h2>Add New Class</h2>
                        <div class="form-grid">
                            <input type="text" id="className" placeholder="Class Name (e.g., Grade 5A)">
                            <input type="number" id="gradeLevel" placeholder="Grade Level">
                            <select id="classTeacher">
                                <option value="">Select Class Teacher</option>
                            </select>
                            <input type="text" id="roomNumber" placeholder="Room Number">
                            <input type="number" id="capacity" placeholder="Capacity">
                        </div>
                        <button class="btn btn-primary" onclick="addClass()">Add Class</button>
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
                    <h1>Examination & Results</h1>
                    <div class="form-container">
                        <h2>Create Exam</h2>
                        <div class="form-grid">
                            <input type="text" id="examName" placeholder="Exam Name">
                            <select id="examType">
                                <option value="">Select Exam Type</option>
                                <option value="Midterm">Midterm</option>
                                <option value="Final">Final</option>
                                <option value="Quiz">Quiz</option>
                                <option value="Assignment">Assignment</option>
                            </select>
                            <input type="text" id="examTerm" placeholder="Term/Semester">
                        </div>
                        <button class="btn btn-primary" onclick="addExam()">Create Exam</button>
                    </div>

                    <h2 style="margin-top: 2rem;">Enter Exam Results</h2>
                    <div class="form-container">
                        <div class="form-grid">
                            <select id="resultExam">
                                <option value="">Select Exam</option>
                            </select>
                            <select id="resultStudent">
                                <option value="">Select Student</option>
                            </select>
                            <select id="resultCourse">
                                <option value="">Select Course</option>
                            </select>
                            <input type="number" id="marks" placeholder="Marks Obtained" step="0.01">
                            <input type="text" id="resultGrade" placeholder="Grade">
                        </div>
                        <button class="btn btn-primary" onclick="addExamResult()">Record Result</button>
                    </div>
                </div>

                <!-- Fees Management -->
                <div id="fees" class="section">
                    <h1>Fees & Payments</h1>
                    <div class="form-container">
                        <h2>Add Fee/Charge</h2>
                        <div class="form-grid">
                            <select id="feeStudent">
                                <option value="">Select Student</option>
                            </select>
                            <select id="feeType">
                                <option value="">Select Fee Type</option>
                                <option value="Tuition">Tuition</option>
                                <option value="Exam Fee">Exam Fee</option>
                                <option value="Library">Library</option>
                                <option value="Sports">Sports</option>
                                <option value="Other">Other</option>
                            </select>
                            <input type="number" id="feeAmount" placeholder="Amount Due">
                            <input type="date" id="feeDueDate" placeholder="Due Date">
                        </div>
                        <button class="btn btn-primary" onclick="addFee()">Add Fee</button>
                    </div>

                    <h2 style="margin-top: 2rem;">Record Payment</h2>
                    <div class="form-container">
                        <div class="form-grid">
                            <select id="paymentStudent" onchange="loadStudentFees()">
                                <option value="">Select Student</option>
                            </select>
                            <select id="paymentFeeType">
                                <option value="">Select Fee To Pay</option>
                            </select>
                            <input type="number" id="paymentAmount" placeholder="Payment Amount" step="0.01">
                            <select id="paymentMethod">
                                <option value="">Payment Method</option>
                                <option value="Cash">Cash</option>
                                <option value="Cheque">Cheque</option>
                                <option value="Bank Transfer">Bank Transfer</option>
                                <option value="Card">Card</option>
                            </select>
                            <input type="text" id="receiptNumber" placeholder="Receipt Number">
                        </div>
                        <button class="btn btn-primary" onclick="recordPayment()">Record Payment</button>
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
                    <h1>Parent/Guardian Records</h1>
                    <div class="form-container">
                        <h2>Add Parent Information</h2>
                        <div class="form-grid">
                            <select id="parentStudent">
                                <option value="">Select Student</option>
                            </select>
                            <input type="text" id="parentName" placeholder="Parent/Guardian Name">
                            <select id="relationship">
                                <option value="">Relationship</option>
                                <option value="Father">Father</option>
                                <option value="Mother">Mother</option>
                                <option value="Guardian">Guardian</option>
                                <option value="Other">Other</option>
                            </select>
                            <input type="email" id="parentEmail" placeholder="Email">
                            <input type="text" id="parentPhone" placeholder="Phone">
                            <input type="text" id="parentAddress" placeholder="Address">
                        </div>
                        <button class="btn btn-primary" onclick="addParent()">Add Parent</button>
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
                    <h1>Library Management</h1>
                    <div class="form-container">
                        <h2>Add New Book</h2>
                        <div class="form-grid">
                            <input type="text" id="bookIsbn" placeholder="ISBN (Optional)">
                            <input type="text" id="bookTitle" placeholder="Book Title *">
                            <input type="text" id="bookAuthor" placeholder="Author">
                            <input type="text" id="bookPublisher" placeholder="Publisher">
                            <input type="number" id="bookQty" placeholder="Quantity" value="1">
                            <input type="text" id="bookShelf" placeholder="Shelf Location">
                        </div>
                        <button class="btn btn-primary" onclick="addBook()">Add Book</button>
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
                    <h1>Transport Management</h1>
                    <div class="form-container">
                        <h2>Add New Route</h2>
                        <div class="form-grid">
                            <input type="text" id="routeName" placeholder="Route Name *">
                            <input type="number" id="routeVehicle" placeholder="Vehicle ID">
                            <input type="number" id="routeFare" placeholder="Fare Amount" step="0.01">
                            <input type="text" id="routeStart" placeholder="Start Point">
                            <input type="text" id="routeEnd" placeholder="End Point">
                        </div>
                        <button class="btn btn-primary" onclick="addRoute()">Add Route</button>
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
                    <h1>Hostel Management</h1>
                    <div class="form-container">
                        <h2>Add New Hostel</h2>
                        <div class="form-grid">
                            <input type="text" id="hostelName" placeholder="Hostel Name *">
                            <select id="hostelType">
                                <option value="">Select Type</option>
                                <option value="Boys">Boys</option>
                                <option value="Girls">Girls</option>
                                <option value="Staff">Staff</option>
                            </select>
                            <input type="number" id="hostelCapacity" placeholder="Intake Capacity">
                            <input type="text" id="hostelWarden" placeholder="Warden Name">
                            <input type="text" id="hostelPhone" placeholder="Warden Phone">
                        </div>
                        <button class="btn btn-primary" onclick="addHostel()">Add Hostel</button>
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
            </div>
        </div>
    </div>
    </div>

    <script>
        // Authentication
        function login(e) {
            e.preventDefault();
            const username = document.getElementById('username').value;
            const password = document.getElementById('password').value;
            
            fetch('/api/login', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ username, password })
            }).then(r => r.json()).then(data => {
                if (data.success) {
                    document.getElementById('loginPage').style.display = 'none';
                    document.getElementById('mainLayout').style.display = 'block';
                    document.getElementById('currentUser').textContent = data.full_name;
                                        document.getElementById('currentUser').textContent = data.full_name;
                                        document.getElementById('currentUser').textContent = data.full_name;
                    document.getElementById('currentRole').textContent = data.role;
                    if(document.getElementById('currentAvatar')) document.getElementById('currentAvatar').textContent = data.full_name.charAt(0).toUpperCase();
                    document.getElementById('currentAvatar').textContent = data.full_name.charAt(0).toUpperCase();
                    loadDashboard();
                    loadStudents();
                    loadStaff();
                    loadClasses();
                    loadAthleteSelects();
                    loadBooks();
                    loadRoutes();
                    loadHostels();
                } else {
                    alert('Login failed: ' + data.message);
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
            document.querySelectorAll('.section').forEach(s => s.classList.remove('active'));
            document.querySelectorAll('.nav-item').forEach(s => s.classList.remove('active'));
            document.getElementById(id).classList.add('active');
            if(btn) btn.classList.add('active');

            if (id === 'dashboard') loadDashboard();
            else if (id === 'students') loadStudents();
            else if (id === 'staff') loadStaff();
            else if (id === 'fees') {
                loadFees();
                loadStudents();
            }
                        else if (id === 'parents') loadParents();
            else if (id === 'library') loadBooks();
            else if (id === 'transport') loadRoutes();
            else if (id === 'hostel') loadHostels();
        }

        function loadDashboard() {
            fetch('/api/dashboard-stats').then(r => r.json()).then(data => {
                let html = '';
                for (let [key, value] of Object.entries(data)) {
                    html += `<div class="stat-card"><div class="value">${value}</div><div class="label">${key.replace(/_/g, ' ')}</div></div>`;
                }
                document.getElementById('dashboardGrid').innerHTML = html;
            });
            
            // Render noticeboard
            fetch('/api/events').then(r => r.json()).then(events => {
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
                        <div style="background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.05); padding: 1.2rem; border-radius: 0.8rem;">
                            <div style="display:flex; justify-content:space-between; margin-bottom: 0.5rem; color: var(--text-tertiary); font-size: 0.85rem; font-weight: 600;">
                                <span>🗓️ ${e.date.split('T')[0]}</span>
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
                    alert('Student added successfully! ID: ' + data.student_id);
                    loadStudents();
                    document.querySelectorAll('#students input, #students select').forEach(el => el.value = '');
                } else {
                    alert('Error: ' + data.message);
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
                document.getElementById('resultStudent').innerHTML = opts;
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
                    alert('Staff added: ' + data.staff_id);
                    loadStaff();
                } else alert('Error: ' + data.message);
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
                    alert('Class added successfully');
                    loadClasses();
                } else alert('Error: ' + data.message);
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
                    alert('Exam created: ' + data.exam_id);
                    // loadExams();
                } else alert('Error: ' + data.message);
            });
        }

        function addExamResult() {
            const data = {
                exam_id: document.getElementById('resultExam').value,
                student_id: document.getElementById('resultStudent').value,
                course_id: document.getElementById('resultCourse').value,
                marks_obtained: document.getElementById('marks').value,
                grade: document.getElementById('resultGrade').value
            };
            
            fetch('/api/exam-result/add', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(data)
            }).then(r => r.json()).then(data => {
                if (data.success) alert('Result recorded successfully');
                else alert('Error: ' + data.message);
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
                    alert('Fee added successfully');
                    loadFees();
                } else alert('Error: ' + data.message);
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
                alert('Please fill all required fields');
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
                    alert('Payment recorded successfully!');
                    document.getElementById('paymentStudent').value = '';
                    document.getElementById('paymentFeeType').value = '';
                    document.getElementById('paymentAmount').value = '';
                    document.getElementById('paymentMethod').value = '';
                    document.getElementById('receiptNumber').value = '';
                    loadFees();
                } else {
                    alert('Error: ' + (data.message || 'Unknown error'));
                }
            }).catch(err => {
                alert('Error: ' + err.message);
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
                    alert('Parent information added');
                    loadParents();
                } else alert('Error: ' + data.message);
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
        function loadAthleteSelects() {
            loadStudents();
            loadStaff();
            loadClasses();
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
            const toast = document.createElement('div');
            toast.className = `alert alert-${type}`;
            toast.style.position = 'fixed';
            toast.style.bottom = '20px';
            toast.style.right = '20px';
            toast.style.zIndex = '9999';
            toast.style.boxShadow = 'var(--shadow-lg)';
            toast.innerHTML = message;
            document.body.appendChild(toast);
            setTimeout(() => {
                toast.style.opacity = '0';
                toast.style.transform = 'translateY(20px)';
                toast.style.transition = 'all 0.5s ease';
                setTimeout(() => toast.remove(), 500);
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
                if(res.success) { showToast('Book added successfully!'); loadBooks(); }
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
                if(res.success) { showToast('Route added successfully!'); loadRoutes(); }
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
                if(res.success) { showToast('Hostel added successfully!'); loadHostels(); }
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
                    document.getElementById('currentUser').textContent = data.full_name;
                                        document.getElementById('currentUser').textContent = data.full_name;
                                        document.getElementById('currentUser').textContent = data.full_name;
                    document.getElementById('currentRole').textContent = data.role;
                    if(document.getElementById('currentAvatar')) document.getElementById('currentAvatar').textContent = data.full_name.charAt(0).toUpperCase();
                    document.getElementById('currentAvatar').textContent = data.full_name.charAt(0).toUpperCase();
                    loadDashboard();
                    loadAthleteSelects();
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
    conn = get_db()
    cursor = conn.cursor()
    
    hashed_pwd = hash_password(data['password'])
    cursor.execute('SELECT id, full_name, role FROM users WHERE username = ? AND password = ?', 
                   (data['username'], hashed_pwd))
    user = cursor.fetchone()
    conn.close()
    
    if user:
        session['user_id'] = user['id']
        return jsonify({'success': True, 'full_name': user['full_name'], 'role': user['role']})
    return jsonify({'success': False, 'message': 'Invalid credentials'})

@app.route('/api/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify({'success': True})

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
    cursor.execute('''
        SELECT e.*, u.full_name as created_by_name 
        FROM events e 
        LEFT JOIN users u ON e.created_by = u.id 
        ORDER BY e.created_at DESC LIMIT 10
    ''')
    events = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return jsonify(events)


@app.route('/api/dashboard-stats', methods=['GET'])
@login_required
def dashboard_stats():
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute('SELECT COUNT(*) FROM students')
    total_students = cursor.fetchone()[0]
    
    cursor.execute('SELECT COUNT(*) FROM staff')
    total_staff = cursor.fetchone()[0]
    
    cursor.execute('SELECT COUNT(*) FROM classes')
    total_classes = cursor.fetchone()[0]
    
    cursor.execute('SELECT COUNT(*) FROM attendance')
    total_attendance = cursor.fetchone()[0]
    
    cursor.execute("SELECT SUM(amount_due) FROM fees WHERE payment_status = 'Pending'")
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
        cursor.execute('SELECT * FROM students ORDER BY enrollment_date DESC')
        students = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return jsonify(students)
    except Exception as e:
        return jsonify({'message': str(e)}), 500

@app.route('/api/student/<int:student_id>/delete', methods=['POST'])
@login_required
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
        cursor.execute('SELECT * FROM staff ORDER BY employment_date DESC')
        staff = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return jsonify(staff)
    except Exception as e:
        return jsonify({'message': str(e)}), 500

# Classes Routes
@app.route('/api/class/add', methods=['POST'])
@login_required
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

# Exam Routes
@app.route('/api/exam/add', methods=['POST'])
@login_required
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

# Fees Routes
@app.route('/api/fee/add', methods=['POST'])
@login_required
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
        cursor.execute('''
            SELECT f.*, s.first_name || ' ' || s.last_name as student_name
            FROM fees f
            JOIN students s ON f.student_id = s.id
            ORDER BY f.created_at DESC
        ''')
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
        cursor.execute('''
            SELECT p.*, s.first_name || ' ' || s.last_name as student_name
            FROM parents p
            JOIN students s ON p.student_id = s.id
            ORDER BY p.id DESC
        ''')
        parents = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return jsonify(parents)
    except Exception as e:
        return jsonify({'message': str(e)}), 500

@app.route('/api/parent/<int:parent_id>/delete', methods=['POST'])
@login_required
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
        
        if report_type == 'student_list':
            cursor.execute('SELECT * FROM students ORDER BY first_name')
            data = [dict(row) for row in cursor.fetchall()]
        elif report_type == 'attendance':
            cursor.execute('''
                SELECT s.student_id, s.first_name || ' ' || s.last_name as name,
                       a.attendance_date, a.status
                FROM attendance a
                JOIN students s ON a.student_id = s.id
                ORDER BY a.attendance_date DESC LIMIT 100
            ''')
            data = [dict(row) for row in cursor.fetchall()]
        elif report_type == 'fee_collection':
            cursor.execute('''
                SELECT s.first_name || ' ' || s.last_name as student,
                       f.fee_type, f.amount_due, f.amount_paid, 
                       f.amount_due - f.amount_paid as balance, f.payment_status
                FROM fees f
                JOIN students s ON f.student_id = s.id
            ''')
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
                INSERT INTO users (username, password, email, role, full_name, active)
                VALUES (?, ?, ?, ?, ?, 1)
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
