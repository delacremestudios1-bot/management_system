#!/usr/bin/env python3
"""
Advanced Student Registration System
A comprehensive, feature-rich student management system with a modern, responsive web interface.
All components packed into a single Python file for easy deployment.
"""

import os
import json
import sqlite3
from datetime import datetime
from flask import Flask, render_template_string, request, jsonify, send_file
from functools import wraps
from pathlib import Path
import io
import base64
from collections import Counter
try:
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from reportlab.lib.pagesizes import letter, A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak, Image as RLImage
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
    REPORTS_AVAILABLE = True
except ImportError:
    REPORTS_AVAILABLE = False

# Initialize Flask Application
app = Flask(__name__)
app.config['SECRET_KEY'] = 'advanced-student-registration-system-2026'

# Database Setup
DATABASE = 'students.db'

def get_db():
    """Get database connection"""
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initialize database with required tables"""
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id TEXT UNIQUE NOT NULL,
            first_name TEXT NOT NULL,
            last_name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            phone TEXT NOT NULL,
            date_of_birth TEXT NOT NULL,
            gender TEXT NOT NULL,
            address TEXT NOT NULL,
            city TEXT NOT NULL,
            state TEXT NOT NULL,
            zip_code TEXT NOT NULL,
            country TEXT NOT NULL,
            program TEXT NOT NULL,
            enrollment_date TEXT NOT NULL,
            gpa REAL DEFAULT 0.0,
            status TEXT DEFAULT 'Active',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS courses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id TEXT NOT NULL,
            course_name TEXT NOT NULL,
            course_code TEXT NOT NULL,
            credits INTEGER NOT NULL,
            grade TEXT,
            semester TEXT NOT NULL,
            FOREIGN KEY (student_id) REFERENCES students(student_id)
        )
    ''')
    
    conn.commit()
    conn.close()

# HTML Template - Modern, Responsive, Professional UI
HTML_TEMPLATE = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Advanced Student Registration System</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }

        :root {
            --primary-color: #6366f1;
            --secondary-color: #8b5cf6;
            --accent-color: #ec4899;
            --success-color: #10b981;
            --danger-color: #ef4444;
            --warning-color: #f59e0b;
            --dark-bg: #0f172a;
            --card-bg: #1e293b;
            --border-color: #334155;
            --text-primary: #f1f5f9;
            --text-secondary: #cbd5e1;
        }

        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%);
            color: var(--text-primary);
            min-height: 100vh;
            overflow-x: hidden;
        }

        /* Header/Navigation */
        .header {
            background: linear-gradient(135deg, var(--primary-color) 0%, var(--secondary-color) 100%);
            padding: 2rem 0;
            box-shadow: 0 10px 40px rgba(99, 102, 241, 0.3);
            position: sticky;
            top: 0;
            z-index: 1000;
        }

        .header-content {
            max-width: 1400px;
            margin: 0 auto;
            padding: 0 2rem;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }

        .logo {
            font-size: 1.8rem;
            font-weight: 700;
            letter-spacing: 1px;
            display: flex;
            align-items: center;
            gap: 0.5rem;
        }

        .nav-buttons {
            display: flex;
            gap: 1rem;
        }

        .nav-btn {
            background: rgba(255, 255, 255, 0.2);
            color: white;
            border: 2px solid rgba(255, 255, 255, 0.3);
            padding: 0.5rem 1.2rem;
            border-radius: 0.5rem;
            cursor: pointer;
            transition: all 0.3s ease;
            font-weight: 600;
        }

        .nav-btn:hover {
            background: rgba(255, 255, 255, 0.3);
            transform: translateY(-2px);
        }

        .nav-btn.active {
            background: white;
            color: var(--primary-color);
        }

        /* Main Container */
        .container {
            max-width: 1400px;
            margin: 2rem auto;
            padding: 0 2rem;
        }

        /* Sections */
        .section {
            display: none;
            animation: fadeIn 0.5s ease-in;
        }

        .section.active {
            display: block;
        }

        @keyframes fadeIn {
            from { opacity: 0; transform: translateY(10px); }
            to { opacity: 1; transform: translateY(0); }
        }

        /* Dashboard */
        .dashboard {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 1.5rem;
            margin-bottom: 2rem;
        }

        .stat-card {
            background: var(--card-bg);
            border: 1px solid var(--border-color);
            padding: 2rem;
            border-radius: 1rem;
            text-align: center;
            transition: all 0.3s ease;
            cursor: pointer;
        }

        .stat-card:hover {
            transform: translateY(-5px);
            border-color: var(--primary-color);
            box-shadow: 0 10px 30px rgba(99, 102, 241, 0.2);
        }

        .stat-card h3 {
            font-size: 0.9rem;
            color: var(--text-secondary);
            text-transform: uppercase;
            letter-spacing: 1px;
            margin-bottom: 1rem;
        }

        .stat-card .number {
            font-size: 2.5rem;
            font-weight: 700;
            background: linear-gradient(135deg, var(--primary-color), var(--secondary-color));
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
        }

        /* Forms */
        .form-container {
            background: var(--card-bg);
            border: 1px solid var(--border-color);
            padding: 2.5rem;
            border-radius: 1rem;
            box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
        }

        .form-container h2 {
            font-size: 1.8rem;
            margin-bottom: 1.5rem;
            background: linear-gradient(135deg, var(--primary-color), var(--secondary-color));
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
        }

        .form-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 1.5rem;
            margin-bottom: 1.5rem;
        }

        .form-group {
            display: flex;
            flex-direction: column;
        }

        .form-group label {
            font-weight: 600;
            margin-bottom: 0.5rem;
            color: var(--text-secondary);
            font-size: 0.9rem;
        }

        .form-group input,
        .form-group select,
        .form-group textarea {
            background: var(--dark-bg);
            border: 2px solid var(--border-color);
            color: var(--text-primary);
            padding: 0.75rem;
            border-radius: 0.5rem;
            font-size: 1rem;
            transition: all 0.3s ease;
            font-family: inherit;
        }

        .form-group input:focus,
        .form-group select:focus,
        .form-group textarea:focus {
            outline: none;
            border-color: var(--primary-color);
            box-shadow: 0 0 0 3px rgba(99, 102, 241, 0.1);
        }

        .form-group textarea {
            min-height: 100px;
            resize: vertical;
        }

        .form-buttons {
            display: flex;
            gap: 1rem;
            justify-content: flex-end;
            margin-top: 2rem;
            flex-wrap: wrap;
        }

        .btn {
            padding: 0.75rem 1.5rem;
            border: none;
            border-radius: 0.5rem;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.3s ease;
            font-size: 1rem;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }

        .btn-primary {
            background: linear-gradient(135deg, var(--primary-color), var(--secondary-color));
            color: white;
        }

        .btn-primary:hover {
            transform: translateY(-2px);
            box-shadow: 0 10px 30px rgba(99, 102, 241, 0.3);
        }

        .btn-secondary {
            background: var(--border-color);
            color: var(--text-primary);
        }

        .btn-secondary:hover {
            background: var(--border-color);
            transform: translateY(-2px);
        }

        .btn-danger {
            background: var(--danger-color);
            color: white;
        }

        .btn-danger:hover {
            background: #dc2626;
            transform: translateY(-2px);
        }

        .btn-success {
            background: var(--success-color);
            color: white;
        }

        .btn-success:hover {
            background: #059669;
            transform: translateY(-2px);
        }

        .btn-small {
            padding: 0.5rem 1rem;
            font-size: 0.85rem;
        }

        /* Tables */
        .table-container {
            background: var(--card-bg);
            border: 1px solid var(--border-color);
            border-radius: 1rem;
            overflow: hidden;
            box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
        }

        .search-box {
            padding: 1.5rem;
            border-bottom: 1px solid var(--border-color);
        }

        .search-box input {
            width: 100%;
            max-width: 500px;
            padding: 0.75rem;
            background: var(--dark-bg);
            border: 2px solid var(--border-color);
            color: var(--text-primary);
            border-radius: 0.5rem;
            font-size: 1rem;
        }

        .search-box input:focus {
            outline: none;
            border-color: var(--primary-color);
        }

        table {
            width: 100%;
            border-collapse: collapse;
        }

        thead {
            background: var(--dark-bg);
            border-bottom: 2px solid var(--border-color);
        }

        th {
            padding: 1.2rem;
            text-align: left;
            font-weight: 600;
            color: var(--text-secondary);
            font-size: 0.85rem;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }

        tbody tr {
            border-bottom: 1px solid var(--border-color);
            transition: all 0.3s ease;
        }

        tbody tr:hover {
            background: rgba(99, 102, 241, 0.1);
        }

        td {
            padding: 1rem 1.2rem;
            color: var(--text-primary);
        }

        .action-buttons {
            display: flex;
            gap: 0.5rem;
        }

        /* Modals */
        .modal {
            display: none;
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            background: rgba(0, 0, 0, 0.7);
            z-index: 2000;
            align-items: center;
            justify-content: center;
            animation: fadeIn 0.3s ease;
        }

        .modal.active {
            display: flex;
        }

        .modal-content {
            background: var(--card-bg);
            padding: 2rem;
            border-radius: 1rem;
            width: 90%;
            max-width: 600px;
            border: 1px solid var(--border-color);
            max-height: 90vh;
            overflow-y: auto;
        }

        .modal-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 1.5rem;
            border-bottom: 1px solid var(--border-color);
            padding-bottom: 1rem;
        }

        .modal-header h2 {
            font-size: 1.5rem;
        }

        .close-btn {
            background: none;
            border: none;
            font-size: 2rem;
            cursor: pointer;
            color: var(--text-secondary);
            transition: color 0.3s ease;
        }

        .close-btn:hover {
            color: var(--danger-color);
        }

        /* Alerts */
        .alert {
            padding: 1.2rem;
            border-radius: 0.5rem;
            margin-bottom: 1.5rem;
            border-left: 4px solid;
            animation: slideDown 0.3s ease;
        }

        @keyframes slideDown {
            from { transform: translateY(-20px); opacity: 0; }
            to { transform: translateY(0); opacity: 1; }
        }

        .alert-success {
            background: rgba(16, 185, 129, 0.1);
            border-left-color: var(--success-color);
            color: var(--success-color);
        }

        .alert-danger {
            background: rgba(239, 68, 68, 0.1);
            border-left-color: var(--danger-color);
            color: var(--danger-color);
        }

        .alert-info {
            background: rgba(99, 102, 241, 0.1);
            border-left-color: var(--primary-color);
            color: var(--primary-color);
        }

        /* Status Badge */
        .badge {
            display: inline-block;
            padding: 0.4rem 0.8rem;
            border-radius: 0.25rem;
            font-size: 0.8rem;
            font-weight: 600;
            text-transform: capitalize;
        }

        .badge-active {
            background: rgba(16, 185, 129, 0.2);
            color: var(--success-color);
        }

        .badge-inactive {
            background: rgba(239, 68, 68, 0.2);
            color: var(--danger-color);
        }

        /* Responsive */
        @media (max-width: 768px) {
            .header-content {
                flex-direction: column;
                gap: 1rem;
            }

            .nav-buttons {
                flex-wrap: wrap;
            }

            .form-grid {
                grid-template-columns: 1fr;
            }

            .dashboard {
                grid-template-columns: 1fr;
            }

            .modal-content {
                width: 95%;
            }

            table {
                font-size: 0.9rem;
            }

            td, th {
                padding: 0.75rem;
            }

            .action-buttons {
                flex-direction: column;
            }
        }

        /* Loading Spinner */
        .spinner {
            border: 3px solid rgba(99, 102, 241, 0.1);
            border-radius: 50%;
            border-top: 3px solid var(--primary-color);
            width: 30px;
            height: 30px;
            animation: spin 1s linear infinite;
            margin: 2rem auto;
        }

        @keyframes spin {
            to { transform: rotate(360deg); }
        }

        /* Empty State */
        .empty-state {
            text-align: center;
            padding: 3rem 2rem;
            color: var(--text-secondary);
        }

        .empty-state svg {
            width: 80px;
            height: 80px;
            margin-bottom: 1rem;
            opacity: 0.5;
        }

        /* Reports Section */
        .reports-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
            gap: 1.5rem;
            margin-bottom: 2rem;
        }

        .report-card {
            background: var(--card-bg);
            border: 2px solid var(--border-color);
            padding: 1.5rem;
            border-radius: 1rem;
            cursor: pointer;
            transition: all 0.3s ease;
        }

        .report-card:hover {
            border-color: var(--primary-color);
            box-shadow: 0 10px 30px rgba(99, 102, 241, 0.2);
            transform: translateY(-5px);
        }

        .report-card h3 {
            font-size: 1.3rem;
            margin-bottom: 0.5rem;
            color: var(--text-primary);
        }

        .report-card p {
            color: var(--text-secondary);
            font-size: 0.9rem;
            margin-bottom: 1rem;
        }

        .report-card .btn {
            width: 100%;
            text-align: center;
        }

        .chart-container {
            background: var(--card-bg);
            border: 1px solid var(--border-color);
            padding: 1.5rem;
            border-radius: 1rem;
            margin-bottom: 2rem;
        }

        .chart-container h3 {
            margin-bottom: 1rem;
            color: var(--text-secondary);
            font-size: 0.9rem;
            text-transform: uppercase;
        }

        .chart-img {
            width: 100%;
            max-width: 800px;
            border-radius: 0.5rem;
            margin: 1rem auto;
            display: block;
        }

        .report-stats {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 1rem;
            margin-bottom: 2rem;
        }

        .report-stat {
            background: var(--dark-bg);
            border: 1px solid var(--border-color);
            padding: 1.2rem;
            border-radius: 0.5rem;
            text-align: center;
        }

        .report-stat label {
            color: var(--text-secondary);
            font-size: 0.85rem;
            text-transform: uppercase;
            display: block;
            margin-bottom: 0.5rem;
        }

        .report-stat .value {
            color: var(--primary-color);
            font-size: 1.8rem;
            font-weight: 700;
        }

        .report-list {
            background: var(--card-bg);
            border: 1px solid var(--border-color);
            border-radius: 1rem;
            overflow: hidden;
        }

        .report-list-item {
            padding: 1rem;
            border-bottom: 1px solid var(--border-color);
            display: flex;
            justify-content: space-between;
            align-items: center;
        }

        .report-list-item:last-child {
            border-bottom: none;
        }

        .report-list-item label {
            color: var(--text-secondary);
        }

        .report-list-item .value {
            color: var(--primary-color);
            font-weight: 600;
        }
    </style>
</head>
<body>
    <!-- Header -->
    <header class="header">
        <div class="header-content">
            <div class="logo">
                <span>🎓</span>
                <span>Student Registration System</span>
            </div>
            <div class="nav-buttons">
                <button class="nav-btn active" onclick="showSection('dashboard')">Dashboard</button>
                <button class="nav-btn" onclick="showSection('register')">Register Student</button>
                <button class="nav-btn" onclick="showSection('students')">View Students</button>
                <button class="nav-btn" onclick="showSection('reports')">📊 Reports</button>
                <button class="nav-btn" onclick="exportData()">Export Data</button>
            </div>
        </div>
    </header>

    <!-- Main Container -->
    <div class="container">
        <!-- Dashboard Section -->
        <div id="dashboard" class="section active">
            <h1 style="margin-bottom: 2rem; font-size: 2rem;">Dashboard</h1>
            <div class="dashboard">
                <div class="stat-card">
                    <h3>Total Students</h3>
                    <div class="number" id="totalStudents">0</div>
                </div>
                <div class="stat-card">
                    <h3>Active Students</h3>
                    <div class="number" id="activeStudents">0</div>
                </div>
                <div class="stat-card">
                    <h3>Programs</h3>
                    <div class="number" id="totalPrograms">0</div>
                </div>
                <div class="stat-card">
                    <h3>Average GPA</h3>
                    <div class="number" id="avgGPA">0.0</div>
                </div>
            </div>
        </div>

        <!-- Registration Section -->
        <div id="register" class="section">
            <div class="form-container">
                <h2>📝 Student Registration Form</h2>
                <div id="alert-box"></div>
                <form id="registrationForm" onsubmit="submitRegistration(event)">
                    <div class="form-grid">
                        <div class="form-group">
                            <label for="firstName">First Name *</label>
                            <input type="text" id="firstName" required>
                        </div>
                        <div class="form-group">
                            <label for="lastName">Last Name *</label>
                            <input type="text" id="lastName" required>
                        </div>
                        <div class="form-group">
                            <label for="email">Email *</label>
                            <input type="email" id="email" required>
                        </div>
                        <div class="form-group">
                            <label for="phone">Phone Number *</label>
                            <input type="tel" id="phone" required>
                        </div>
                        <div class="form-group">
                            <label for="dob">Date of Birth *</label>
                            <input type="date" id="dob" required>
                        </div>
                        <div class="form-group">
                            <label for="gender">Gender *</label>
                            <select id="gender" required>
                                <option value="">Select Gender</option>
                                <option value="Male">Male</option>
                                <option value="Female">Female</option>
                                <option value="Other">Other</option>
                            </select>
                        </div>
                        <div class="form-group">
                            <label for="address">Street Address *</label>
                            <input type="text" id="address" required>
                        </div>
                        <div class="form-group">
                            <label for="city">City *</label>
                            <input type="text" id="city" required>
                        </div>
                        <div class="form-group">
                            <label for="state">State/Province *</label>
                            <input type="text" id="state" required>
                        </div>
                        <div class="form-group">
                            <label for="zipCode">Zip/Postal Code *</label>
                            <input type="text" id="zipCode" required>
                        </div>
                        <div class="form-group">
                            <label for="country">Country *</label>
                            <input type="text" id="country" required>
                        </div>
                        <div class="form-group">
                            <label for="program">Program *</label>
                            <select id="program" required>
                                <option value="">Select Program</option>
                                <option value="Bachelor of Science">Bachelor of Science</option>
                                <option value="Bachelor of Arts">Bachelor of Arts</option>
                                <option value="Master of Science">Master of Science</option>
                                <option value="Master of Business Administration">Master of Business Administration</option>
                                <option value="Diploma">Diploma</option>
                                <option value="Certificate">Certificate</option>
                            </select>
                        </div>
                    </div>
                    <div class="form-buttons">
                        <button type="reset" class="btn btn-secondary">Clear Form</button>
                        <button type="submit" class="btn btn-primary">Register Student</button>
                    </div>
                </form>
            </div>
        </div>

        <!-- Students Section -->
        <div id="students" class="section">
            <div class="table-container">
                <div class="search-box">
                    <input type="text" id="searchInput" placeholder="🔍 Search by name, email, or student ID..." onkeyup="filterStudents()">
                </div>
                <table id="studentsTable">
                    <thead>
                        <tr>
                            <th>Student ID</th>
                            <th>Name</th>
                            <th>Email</th>
                            <th>Phone</th>
                            <th>Program</th>
                            <th>GPA</th>
                            <th>Status</th>
                            <th>Actions</th>
                        </tr>
                    </thead>
                    <tbody id="studentsTableBody">
                    </tbody>
                </table>
            </div>
        </div>

        <!-- Reports Section -->
        <div id="reports" class="section">
            <h1 style="margin-bottom: 2rem; font-size: 2rem;">📊 Reports & Analytics</h1>
            
            <div class="reports-grid">
                <div class="report-card">
                    <h3>📈 Enrollment Report</h3>
                    <p>View student enrollment trends and statistics by program</p>
                    <button class="btn btn-primary" onclick="generateReport('enrollment')">Generate Report</button>
                </div>
                
                <div class="report-card">
                    <h3>🎓 Program Distribution</h3>
                    <p>Analyze student distribution across different programs</p>
                    <button class="btn btn-primary" onclick="generateReport('programs')">Generate Report</button>
                </div>
                
                <div class="report-card">
                    <h3>📊 GPA Analysis</h3>
                    <p>Statistical analysis of student GPA and academic performance</p>
                    <button class="btn btn-primary" onclick="generateReport('gpa')">Generate Report</button>
                </div>
                
                <div class="report-card">
                    <h3>👥 Demographic Report</h3>
                    <p>Student demographics including gender and location distribution</p>
                    <button class="btn btn-primary" onclick="generateReport('demographics')">Generate Report</button>
                </div>
                
                <div class="report-card">
                    <h3>✓ Status Report</h3>
                    <p>Overview of student enrollment status and statistics</p>
                    <button class="btn btn-primary" onclick="generateReport('status')">Generate Report</button>
                </div>
                
                <div class="report-card">
                    <h3>📄 PDF Export</h3>
                    <p>Generate a comprehensive PDF report of all data</p>
                    <button class="btn btn-primary" onclick="generatePDFReport()">Generate PDF</button>
                </div>
            </div>

            <div id="reportContent"></div>
        </div>
    </div>

    <!-- Edit Modal -->
    <div id="editModal" class="modal">
        <div class="modal-content">
            <div class="modal-header">
                <h2>Edit Student Details</h2>
                <button class="close-btn" onclick="closeModal('editModal')">&times;</button>
            </div>
            <form id="editForm" onsubmit="submitEdit(event)">
                <div class="form-grid">
                    <div class="form-group">
                        <label for="editFirstName">First Name</label>
                        <input type="text" id="editFirstName" required>
                    </div>
                    <div class="form-group">
                        <label for="editLastName">Last Name</label>
                        <input type="text" id="editLastName" required>
                    </div>
                    <div class="form-group">
                        <label for="editEmail">Email</label>
                        <input type="email" id="editEmail" required>
                    </div>
                    <div class="form-group">
                        <label for="editPhone">Phone</label>
                        <input type="tel" id="editPhone" required>
                    </div>
                    <div class="form-group">
                        <label for="editGPA">GPA</label>
                        <input type="number" id="editGPA" min="0" max="4" step="0.01">
                    </div>
                    <div class="form-group">
                        <label for="editStatus">Status</label>
                        <select id="editStatus" required>
                            <option value="Active">Active</option>
                            <option value="Inactive">Inactive</option>
                            <option value="Graduated">Graduated</option>
                            <option value="Suspended">Suspended</option>
                        </select>
                    </div>
                </div>
                <div class="form-buttons">
                    <button type="button" class="btn btn-secondary" onclick="closeModal('editModal')">Cancel</button>
                    <button type="submit" class="btn btn-primary">Save Changes</button>
                </div>
            </form>
        </div>
    </div>

    <script>
        let currentEditingStudentId = null;

        // Section Navigation
        function showSection(sectionId) {
            document.querySelectorAll('.section').forEach(s => s.classList.remove('active'));
            document.getElementById(sectionId).classList.add('active');
            
            document.querySelectorAll('.nav-btn').forEach(btn => btn.classList.remove('active'));
            event.target.classList.add('active');

            if (sectionId === 'students') {
                loadStudents();
            } else if (sectionId === 'dashboard') {
                loadDashboard();
            }
        }

        // Load Dashboard Stats
        async function loadDashboard() {
            try {
                const response = await fetch('/api/stats');
                const stats = await response.json();
                
                document.getElementById('totalStudents').textContent = stats.total_students;
                document.getElementById('activeStudents').textContent = stats.active_students;
                document.getElementById('totalPrograms').textContent = stats.total_programs;
                document.getElementById('avgGPA').textContent = stats.avg_gpa.toFixed(2);
            } catch (error) {
                console.error('Error loading dashboard:', error);
            }
        }

        // Submit Registration Form
        async function submitRegistration(e) {
            e.preventDefault();
            
            const formData = {
                first_name: document.getElementById('firstName').value,
                last_name: document.getElementById('lastName').value,
                email: document.getElementById('email').value,
                phone: document.getElementById('phone').value,
                date_of_birth: document.getElementById('dob').value,
                gender: document.getElementById('gender').value,
                address: document.getElementById('address').value,
                city: document.getElementById('city').value,
                state: document.getElementById('state').value,
                zip_code: document.getElementById('zipCode').value,
                country: document.getElementById('country').value,
                program: document.getElementById('program').value
            };

            try {
                const response = await fetch('/api/register', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(formData)
                });

                const result = await response.json();
                
                const alertBox = document.getElementById('alert-box');
                if (response.ok) {
                    alertBox.innerHTML = `<div class="alert alert-success">✓ Student registered successfully! Student ID: ${result.student_id}</div>`;
                    document.getElementById('registrationForm').reset();
                    setTimeout(() => alertBox.innerHTML = '', 5000);
                } else {
                    alertBox.innerHTML = `<div class="alert alert-danger">✗ ${result.message}</div>`;
                    setTimeout(() => alertBox.innerHTML = '', 5000);
                }
            } catch (error) {
                console.error('Error:', error);
                document.getElementById('alert-box').innerHTML = `<div class="alert alert-danger">✗ Error registering student</div>`;
            }
        }

        // Load Students
        async function loadStudents() {
            try {
                const response = await fetch('/api/students');
                const students = await response.json();
                
                const tableBody = document.getElementById('studentsTableBody');
                
                if (students.length === 0) {
                    tableBody.innerHTML = '<tr><td colspan="8" style="text-align: center; padding: 2rem;">No students registered yet</td></tr>';
                    return;
                }

                tableBody.innerHTML = students.map(student => `
                    <tr>
                        <td><strong>${student.student_id}</strong></td>
                        <td>${student.first_name} ${student.last_name}</td>
                        <td>${student.email}</td>
                        <td>${student.phone}</td>
                        <td>${student.program}</td>
                        <td>${student.gpa.toFixed(2)}</td>
                        <td><span class="badge badge-${student.status.toLowerCase()}">${student.status}</span></td>
                        <td>
                            <div class="action-buttons">
                                <button class="btn btn-small btn-primary" onclick="openEditModal(${student.id}, '${student.student_id}')">Edit</button>
                                <button class="btn btn-small btn-danger" onclick="deleteStudent(${student.id}, '${student.student_id}')">Delete</button>
                            </div>
                        </td>
                    </tr>
                `).join('');
            } catch (error) {
                console.error('Error:', error);
            }
        }

        // Filter Students
        function filterStudents() {
            const input = document.getElementById('searchInput').value.toLowerCase();
            const tableBody = document.getElementById('studentsTableBody');
            const rows = tableBody.getElementsByTagName('tr');

            Array.from(rows).forEach(row => {
                const text = row.textContent.toLowerCase();
                row.style.display = text.includes(input) ? '' : 'none';
            });
        }

        // Open Edit Modal
        async function openEditModal(id, studentId) {
            currentEditingStudentId = id;
            try {
                const response = await fetch(`/api/student/${studentId}`);
                const student = await response.json();
                
                document.getElementById('editFirstName').value = student.first_name;
                document.getElementById('editLastName').value = student.last_name;
                document.getElementById('editEmail').value = student.email;
                document.getElementById('editPhone').value = student.phone;
                document.getElementById('editGPA').value = student.gpa;
                document.getElementById('editStatus').value = student.status;
                
                document.getElementById('editModal').classList.add('active');
            } catch (error) {
                console.error('Error:', error);
            }
        }

        // Submit Edit
        async function submitEdit(e) {
            e.preventDefault();
            
            const editData = {
                first_name: document.getElementById('editFirstName').value,
                last_name: document.getElementById('editLastName').value,
                email: document.getElementById('editEmail').value,
                phone: document.getElementById('editPhone').value,
                gpa: parseFloat(document.getElementById('editGPA').value),
                status: document.getElementById('editStatus').value
            };

            try {
                const response = await fetch(`/api/student/${currentEditingStudentId}/update`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(editData)
                });

                if (response.ok) {
                    closeModal('editModal');
                    loadStudents();
                    alert('Student updated successfully!');
                }
            } catch (error) {
                console.error('Error:', error);
                alert('Error updating student');
            }
        }

        // Close Modal
        function closeModal(modalId) {
            document.getElementById(modalId).classList.remove('active');
        }

        // Delete Student
        async function deleteStudent(id, studentId) {
            if (confirm(`Are you sure you want to delete student ${studentId}?`)) {
                try {
                    const response = await fetch(`/api/student/${id}/delete`, { method: 'POST' });
                    if (response.ok) {
                        loadStudents();
                        alert('Student deleted successfully!');
                    }
                } catch (error) {
                    console.error('Error:', error);
                    alert('Error deleting student');
                }
            }
        }

        // Export Data
        async function exportData() {
            try {
                const response = await fetch('/api/export');
                const blob = await response.blob();
                const url = window.URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.href = url;
                a.download = `students_${new Date().toISOString().split('T')[0]}.json`;
                document.body.appendChild(a);
                a.click();
                window.URL.revokeObjectURL(url);
                document.body.removeChild(a);
            } catch (error) {
                console.error('Error:', error);
                alert('Error exporting data');
            }
        }

        // Report Generator Functions
        async function generateReport(reportType) {
            try {
                const response = await fetch(`/api/report/${reportType}`);
                const data = await response.json();
                displayReport(reportType, data);
            } catch (error) {
                console.error('Error:', error);
                alert('Error generating report');
            }
        }

        function displayReport(reportType, data) {
            const reportContent = document.getElementById('reportContent');
            
            let html = '';
            
            if (reportType === 'enrollment') {
                html = `
                    <div class="chart-container">
                        <h3>Enrollment Report</h3>
                        <div class="report-stats">
                            <div class="report-stat">
                                <label>Total Students</label>
                                <div class="value">${data.total_students}</div>
                            </div>
                            <div class="report-stat">
                                <label>Active Students</label>
                                <div class="value">${data.active_students}</div>
                            </div>
                            <div class="report-stat">
                                <label>Inactive Students</label>
                                <div class="value">${data.inactive_students}</div>
                            </div>
                            <div class="report-stat">
                                <label>Total Programs</label>
                                <div class="value">${data.total_programs}</div>
                            </div>
                        </div>
                        ${data.chart ? `<img src="data:image/png;base64,${data.chart}" class="chart-img">` : ''}
                    </div>
                `;
            } else if (reportType === 'programs') {
                html = `
                    <div class="chart-container">
                        <h3>Program Distribution Report</h3>
                        <div class="report-list">
                            ${data.programs.map(p => `
                                <div class="report-list-item">
                                    <label>${p.program}</label>
                                    <div class="value">${p.count} students</div>
                                </div>
                            `).join('')}
                        </div>
                        ${data.chart ? `<img src="data:image/png;base64,${data.chart}" class="chart-img">` : ''}
                    </div>
                `;
            } else if (reportType === 'gpa') {
                html = `
                    <div class="chart-container">
                        <h3>GPA Analysis Report</h3>
                        <div class="report-stats">
                            <div class="report-stat">
                                <label>Average GPA</label>
                                <div class="value">${data.avg_gpa}</div>
                            </div>
                            <div class="report-stat">
                                <label>Highest GPA</label>
                                <div class="value">${data.max_gpa}</div>
                            </div>
                            <div class="report-stat">
                                <label>Lowest GPA</label>
                                <div class="value">${data.min_gpa}</div>
                            </div>
                            <div class="report-stat">
                                <label>Students with 3.5+ GPA</label>
                                <div class="value">${data.high_achievers}</div>
                            </div>
                        </div>
                        ${data.chart ? `<img src="data:image/png;base64,${data.chart}" class="chart-img">` : ''}
                    </div>
                `;
            } else if (reportType === 'demographics') {
                html = `
                    <div class="chart-container">
                        <h3>Demographic Report</h3>
                        <div class="report-stats">
                            <div class="report-stat">
                                <label>Male Students</label>
                                <div class="value">${data.gender.Male || 0}</div>
                            </div>
                            <div class="report-stat">
                                <label>Female Students</label>
                                <div class="value">${data.gender.Female || 0}</div>
                            </div>
                            <div class="report-stat">
                                <label>Other</label>
                                <div class="value">${data.gender.Other || 0}</div>
                            </div>
                        </div>
                        <h3 style="margin-top: 2rem; margin-bottom: 1rem;">Top Countries</h3>
                        <div class="report-list">
                            ${data.top_countries.map(c => `
                                <div class="report-list-item">
                                    <label>${c.country}</label>
                                    <div class="value">${c.count} students</div>
                                </div>
                            `).join('')}
                        </div>
                        ${data.chart ? `<img src="data:image/png;base64,${data.chart}" class="chart-img">` : ''}
                    </div>
                `;
            } else if (reportType === 'status') {
                html = `
                    <div class="chart-container">
                        <h3>Status Report</h3>
                        <div class="report-list">
                            ${data.statuses.map(s => `
                                <div class="report-list-item">
                                    <label>${s.status}</label>
                                    <div class="value">${s.count} students</div>
                                </div>
                            `).join('')}
                        </div>
                        ${data.chart ? `<img src="data:image/png;base64,${data.chart}" class="chart-img">` : ''}
                    </div>
                `;
            }
            
            reportContent.innerHTML = html;
            
            // Add export button
            const exportBtn = document.createElement('button');
            exportBtn.className = 'btn btn-success';
            exportBtn.style.marginTop = '2rem';
            exportBtn.textContent = '⬇️ Export as PDF';
            exportBtn.onclick = () => generatePDFReport(reportType);
            reportContent.appendChild(exportBtn);
        }

        async function generatePDFReport(reportType = 'comprehensive') {
            try {
                const response = await fetch(`/api/report-pdf/${reportType}`, {
                    method: 'POST'
                });
                
                if (!response.ok) throw new Error('PDF generation failed');
                
                const blob = await response.blob();
                const url = window.URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.href = url;
                a.download = `report_${reportType}_${new Date().toISOString().split('T')[0]}.pdf`;
                document.body.appendChild(a);
                a.click();
                window.URL.revokeObjectURL(url);
                document.body.removeChild(a);
            } catch (error) {
                console.error('Error:', error);
                alert('Error generating PDF report');
            }
        }

        // Initial Load
        window.addEventListener('load', () => {
            loadDashboard();
        });

        // Close modal when clicking outside
        window.addEventListener('click', (e) => {
            if (e.target.id === 'editModal') {
                closeModal('editModal');
            }
        });
    </script>
</body>
</html>
'''

# Routes
@app.route('/')
def index():
    """Render main page"""
    return render_template_string(HTML_TEMPLATE)

@app.route('/api/register', methods=['POST'])
def register_student():
    """Register a new student"""
    try:
        data = request.json
        conn = get_db()
        cursor = conn.cursor()
        
        # Generate unique student ID
        cursor.execute('SELECT MAX(id) FROM students')
        max_id = cursor.fetchone()[0] or 0
        student_id = f"STU{str(max_id + 1).zfill(6)}"
        
        # Insert student
        cursor.execute('''
            INSERT INTO students 
            (student_id, first_name, last_name, email, phone, date_of_birth, gender, 
             address, city, state, zip_code, country, program, enrollment_date, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Active')
        ''', (
            student_id,
            data['first_name'],
            data['last_name'],
            data['email'],
            data['phone'],
            data['date_of_birth'],
            data['gender'],
            data['address'],
            data['city'],
            data['state'],
            data['zip_code'],
            data['country'],
            data['program'],
            datetime.now().strftime('%Y-%m-%d')
        ))
        
        conn.commit()
        conn.close()
        
        return jsonify({'success': True, 'student_id': student_id}), 200
    except sqlite3.IntegrityError as e:
        return jsonify({'message': 'Email already exists or duplicate entry'}), 400
    except Exception as e:
        return jsonify({'message': str(e)}), 500

@app.route('/api/students', methods=['GET'])
def get_students():
    """Get all students"""
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM students ORDER BY created_at DESC')
        students = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return jsonify(students), 200
    except Exception as e:
        return jsonify({'message': str(e)}), 500

@app.route('/api/student/<student_id>', methods=['GET'])
def get_student(student_id):
    """Get specific student"""
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM students WHERE student_id = ?', (student_id,))
        student = dict(cursor.fetchone())
        conn.close()
        return jsonify(student), 200
    except Exception as e:
        return jsonify({'message': str(e)}), 500

@app.route('/api/student/<int:student_id>/update', methods=['POST'])
def update_student(student_id):
    """Update student information"""
    try:
        data = request.json
        conn = get_db()
        cursor = conn.cursor()
        
        cursor.execute('''
            UPDATE students 
            SET first_name = ?, last_name = ?, email = ?, phone = ?, gpa = ?, status = ?, updated_at = ?
            WHERE id = ?
        ''', (
            data['first_name'],
            data['last_name'],
            data['email'],
            data['phone'],
            data['gpa'],
            data['status'],
            datetime.now(),
            student_id
        ))
        
        conn.commit()
        conn.close()
        
        return jsonify({'success': True}), 200
    except Exception as e:
        return jsonify({'message': str(e)}), 500

@app.route('/api/student/<int:student_id>/delete', methods=['POST'])
def delete_student(student_id):
    """Delete a student"""
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('DELETE FROM students WHERE id = ?', (student_id,))
        cursor.execute('DELETE FROM courses WHERE student_id IN (SELECT student_id FROM students WHERE id = ?)', (student_id,))
        conn.commit()
        conn.close()
        return jsonify({'success': True}), 200
    except Exception as e:
        return jsonify({'message': str(e)}), 500

@app.route('/api/stats', methods=['GET'])
def get_stats():
    """Get dashboard statistics"""
    try:
        conn = get_db()
        cursor = conn.cursor()
        
        cursor.execute('SELECT COUNT(*) FROM students')
        total_students = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(*) FROM students WHERE status = "Active"')
        active_students = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(DISTINCT program) FROM students')
        total_programs = cursor.fetchone()[0]
        
        cursor.execute('SELECT AVG(gpa) FROM students')
        avg_gpa = cursor.fetchone()[0] or 0.0
        
        conn.close()
        
        return jsonify({
            'total_students': total_students,
            'active_students': active_students,
            'total_programs': total_programs,
            'avg_gpa': avg_gpa
        }), 200
    except Exception as e:
        return jsonify({'message': str(e)}), 500

@app.route('/api/export', methods=['GET'])
def export_data():
    """Export all students data as JSON"""
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM students')
        students = [dict(row) for row in cursor.fetchall()]
        conn.close()
        
        json_data = json.dumps(students, indent=2)
        return send_file(
            io.BytesIO(json_data.encode()),
            mimetype='application/json',
            as_attachment=True,
            download_name=f'students_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json'
        )
    except Exception as e:
        return jsonify({'message': str(e)}), 500

@app.route('/api/report/<report_type>', methods=['GET'])
def get_report(report_type):
    """Generate report data"""
    try:
        conn = get_db()
        cursor = conn.cursor()
        
        report_data = {}
        
        if report_type == 'enrollment':
            cursor.execute('SELECT COUNT(*) FROM students')
            total = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM students WHERE status = 'Active'")
            active = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM students WHERE status != 'Active'")
            inactive = cursor.fetchone()[0]
            cursor.execute('SELECT COUNT(DISTINCT program) FROM students')
            programs = cursor.fetchone()[0]
            
            report_data = {
                'total_students': total,
                'active_students': active,
                'inactive_students': inactive,
                'total_programs': programs,
                'chart': generate_enrollment_chart() if REPORTS_AVAILABLE else None
            }
        
        elif report_type == 'programs':
            cursor.execute('SELECT program, COUNT(*) as count FROM students GROUP BY program ORDER BY count DESC')
            programs = [{'program': row[0], 'count': row[1]} for row in cursor.fetchall()]
            report_data = {
                'programs': programs,
                'chart': generate_program_chart(programs) if REPORTS_AVAILABLE else None
            }
        
        elif report_type == 'gpa':
            cursor.execute('SELECT AVG(gpa) FROM students WHERE gpa > 0')
            avg_gpa = cursor.fetchone()[0] or 0.0
            cursor.execute('SELECT MAX(gpa) FROM students')
            max_gpa = cursor.fetchone()[0] or 0.0
            cursor.execute('SELECT MIN(gpa) FROM students WHERE gpa > 0')
            min_gpa = cursor.fetchone()[0] or 0.0
            cursor.execute('SELECT COUNT(*) FROM students WHERE gpa >= 3.5')
            high_achievers = cursor.fetchone()[0]
            
            report_data = {
                'avg_gpa': f'{avg_gpa:.2f}',
                'max_gpa': f'{max_gpa:.2f}',
                'min_gpa': f'{min_gpa:.2f}',
                'high_achievers': high_achievers,
                'chart': generate_gpa_chart(avg_gpa, max_gpa, min_gpa) if REPORTS_AVAILABLE else None
            }
        
        elif report_type == 'demographics':
            cursor.execute('SELECT gender, COUNT(*) as count FROM students GROUP BY gender')
            gender_data = {}
            for row in cursor.fetchall():
                gender_data[row[0]] = row[1]
            
            cursor.execute('SELECT country, COUNT(*) as count FROM students GROUP BY country ORDER BY count DESC LIMIT 10')
            top_countries = [{'country': row[0], 'count': row[1]} for row in cursor.fetchall()]
            
            report_data = {
                'gender': gender_data,
                'top_countries': top_countries,
                'chart': generate_demographics_chart(gender_data) if REPORTS_AVAILABLE else None
            }
        
        elif report_type == 'status':
            cursor.execute('SELECT status, COUNT(*) as count FROM students GROUP BY status')
            statuses = [{'status': row[0], 'count': row[1]} for row in cursor.fetchall()]
            
            report_data = {
                'statuses': statuses,
                'chart': generate_status_chart(statuses) if REPORTS_AVAILABLE else None
            }
        
        conn.close()
        return jsonify(report_data), 200
    except Exception as e:
        return jsonify({'message': str(e)}), 500

@app.route('/api/report-pdf/<report_type>', methods=['POST'])
def generate_pdf_report(report_type):
    """Generate comprehensive PDF report"""
    try:
        if not REPORTS_AVAILABLE:
            return jsonify({'message': 'PDF generation not available. Install reportlab and matplotlib.'}), 400
        
        conn = get_db()
        cursor = conn.cursor()
        
        # Create PDF
        pdf_buffer = io.BytesIO()
        doc = SimpleDocTemplate(pdf_buffer, pagesize=letter,
                                rightMargin=72, leftMargin=72,
                                topMargin=72, bottomMargin=18)
        
        story = []
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#6366f1'),
            spaceAfter=30,
            alignment=TA_CENTER
        )
        
        # Title
        story.append(Paragraph("📊 Student Registration System Report", title_style))
        story.append(Spacer(1, 0.3*inch))
        story.append(Paragraph(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", styles['Normal']))
        story.append(Spacer(1, 0.5*inch))
        
        if report_type in ['comprehensive', 'enrollment']:
            # Summary Statistics
            cursor.execute('SELECT COUNT(*) FROM students')
            total = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM students WHERE status = 'Active'")
            active = cursor.fetchone()[0]
            cursor.execute('SELECT AVG(gpa) FROM students WHERE gpa > 0')
            avg_gpa = cursor.fetchone()[0] or 0.0
            
            story.append(Paragraph("Summary Statistics", styles['Heading2']))
            summary_data = [
                ['Metric', 'Value'],
                ['Total Students', str(total)],
                ['Active Students', str(active)],
                ['Average GPA', f'{avg_gpa:.2f}']
            ]
            summary_table = Table(summary_data)
            summary_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#6366f1')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 14),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            story.append(summary_table)
            story.append(Spacer(1, 0.5*inch))
        
        if report_type in ['comprehensive', 'programs']:
            # Program Distribution
            cursor.execute('SELECT program, COUNT(*) as count FROM students GROUP BY program ORDER BY count DESC')
            programs = cursor.fetchall()
            
            story.append(PageBreak())
            story.append(Paragraph("Program Distribution", styles['Heading2']))
            program_data = [['Program', 'Count']]
            for prog in programs:
                program_data.append([prog[0], str(prog[1])])
            
            program_table = Table(program_data)
            program_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#6366f1')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.lightgrey),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            story.append(program_table)
            story.append(Spacer(1, 0.5*inch))
        
        if report_type in ['comprehensive', 'status']:
            # Status Summary
            cursor.execute('SELECT status, COUNT(*) as count FROM students GROUP BY status')
            statuses = cursor.fetchall()
            
            story.append(PageBreak())
            story.append(Paragraph("Student Status Summary", styles['Heading2']))
            status_data = [['Status', 'Count']]
            for status in statuses:
                status_data.append([status[0], str(status[1])])
            
            status_table = Table(status_data)
            status_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#6366f1')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.lightgrey),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            story.append(status_table)
        
        conn.close()
        
        # Build PDF
        doc.build(story)
        pdf_buffer.seek(0)
        
        return send_file(
            pdf_buffer,
            mimetype='application/pdf',
            as_attachment=True,
            download_name=f'report_{report_type}_{datetime.now().strftime("%Y%m%d_%H%M%S")}.pdf'
        )
    except Exception as e:
        return jsonify({'message': str(e)}), 500

# Chart Generation Functions
def generate_enrollment_chart():
    """Generate enrollment statistics chart"""
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT status, COUNT(*) FROM students GROUP BY status")
        data = cursor.fetchall()
        conn.close()
        
        if not data:
            return None
        
        statuses = [row[0] for row in data]
        counts = [row[1] for row in data]
        
        plt.figure(figsize=(10, 6))
        colors_list = ['#10b981', '#ef4444', '#f59e0b', '#6366f1']
        plt.pie(counts, labels=statuses, autopct='%1.1f%%', startangle=90, colors=colors_list[:len(statuses)])
        plt.title('Student Enrollment by Status', fontsize=14, fontweight='bold')
        plt.tight_layout()
        
        img_buffer = io.BytesIO()
        plt.savefig(img_buffer, format='png', dpi=100, bbox_inches='tight')
        img_buffer.seek(0)
        plt.close()
        
        img_base64 = base64.b64encode(img_buffer.getvalue()).decode()
        return img_base64
    except:
        return None

def generate_program_chart(programs):
    """Generate program distribution chart"""
    try:
        if not programs:
            return None
        
        program_names = [p['program'] for p in programs]
        counts = [p['count'] for p in programs]
        
        plt.figure(figsize=(10, 6))
        plt.barh(program_names, counts, color='#6366f1')
        plt.xlabel('Number of Students', fontweight='bold')
        plt.title('Student Distribution by Program', fontsize=14, fontweight='bold')
        plt.tight_layout()
        
        img_buffer = io.BytesIO()
        plt.savefig(img_buffer, format='png', dpi=100, bbox_inches='tight')
        img_buffer.seek(0)
        plt.close()
        
        img_base64 = base64.b64encode(img_buffer.getvalue()).decode()
        return img_base64
    except:
        return None

def generate_gpa_chart(avg, max_val, min_val):
    """Generate GPA analysis chart"""
    try:
        plt.figure(figsize=(10, 6))
        values = [avg, max_val, min_val]
        labels = ['Average', 'Highest', 'Lowest']
        colors_list = ['#6366f1', '#10b981', '#ef4444']
        
        plt.bar(labels, values, color=colors_list)
        plt.ylabel('GPA', fontweight='bold')
        plt.title('GPA Statistics', fontsize=14, fontweight='bold')
        plt.ylim(0, 4.0)
        plt.tight_layout()
        
        img_buffer = io.BytesIO()
        plt.savefig(img_buffer, format='png', dpi=100, bbox_inches='tight')
        img_buffer.seek(0)
        plt.close()
        
        img_base64 = base64.b64encode(img_buffer.getvalue()).decode()
        return img_base64
    except:
        return None

def generate_demographics_chart(gender_data):
    """Generate demographics chart"""
    try:
        if not gender_data:
            return None
        
        genders = list(gender_data.keys())
        counts = list(gender_data.values())
        
        plt.figure(figsize=(10, 6))
        colors_list = ['#6366f1', '#ec4899', '#8b5cf6']
        plt.bar(genders, counts, color=colors_list[:len(genders)])
        plt.ylabel('Number of Students', fontweight='bold')
        plt.title('Student Demographics by Gender', fontsize=14, fontweight='bold')
        plt.tight_layout()
        
        img_buffer = io.BytesIO()
        plt.savefig(img_buffer, format='png', dpi=100, bbox_inches='tight')
        img_buffer.seek(0)
        plt.close()
        
        img_base64 = base64.b64encode(img_buffer.getvalue()).decode()
        return img_base64
    except:
        return None

def generate_status_chart(statuses):
    """Generate status chart"""
    try:
        if not statuses:
            return None
        
        status_names = [s['status'] for s in statuses]
        counts = [s['count'] for s in statuses]
        
        plt.figure(figsize=(10, 6))
        colors_list = ['#10b981', '#ef4444', '#f59e0b', '#6366f1']
        plt.pie(counts, labels=status_names, autopct='%1.1f%%', startangle=90, colors=colors_list[:len(statuses)])
        plt.title('Student Status Distribution', fontsize=14, fontweight='bold')
        plt.tight_layout()
        
        img_buffer = io.BytesIO()
        plt.savefig(img_buffer, format='png', dpi=100, bbox_inches='tight')
        img_buffer.seek(0)
        plt.close()
        
        img_base64 = base64.b64encode(img_buffer.getvalue()).decode()
        return img_base64
    except:
        return None

if __name__ == '__main__':
    # Initialize database
    init_db()
    
    # Run application
    print("\n" + "="*60)
    print("🎓 Advanced Student Registration System")
    print("="*60)
    print("\n✓ Starting server...")
    print("📌 Open your browser and go to: http://localhost:5000")
    print("\n⚙️  Features:")
    print("   • Advanced student registration")
    print("   • Real-time dashboard statistics")
    print("   • Student search and filtering")
    print("   • Edit/Update student information")
    print("   • Delete records")
    print("   • Data export (JSON)")
    print("   • Beautiful responsive UI")
    print("   • Mobile-friendly design")
    print("\n" + "="*60 + "\n")
    
    app.run(debug=True, host='localhost', port=5000)
