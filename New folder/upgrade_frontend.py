import sys
file_path = "c:/Users/Classic Malik/Desktop/iiii/dumped_template.html"

with open(file_path, "r", encoding="utf-8") as f:
    html = f.read()

# Replace Header CSS
css_start = html.find("        /* Header Section */")
css_end = html.find("        /* Premium Login Page */")

if css_start == -1 or css_end == -1:
    print("Failed to find CSS markers.")
    sys.exit(1)

new_header_css = """        /* Application Wrapper */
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
            background: rgba(255, 255, 255, 0.8);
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
"""

html = html[:css_start] + new_header_css + html[css_end:]

# Next, replace HTML body
html_start = html.find('    <div id="mainLayout" style="display: none;">')
html_end = html.find('                <div id="dashboard" class="section active">')

if html_start == -1 or html_end == -1:
    print("Failed to find HTML layout markers.")
    sys.exit(1)

new_html_layout = """    <div id="mainLayout" style="display: none;">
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
"""

html = html[:html_start] + new_html_layout + html[html_end:]

# At the end of the file, we need an extra </div> to match app-wrapper
html = html.replace("        </div>\n    </div>\n\n    <script>", "        </div>\n    </div>\n    </div>\n\n    <script>")

# Fix JS logout function since we don't manipulate header/auth-info inputs the same way
html = html.replace("document.getElementById('currentAvatar').textContent = data.full_name.charAt(0).toUpperCase();", "")

# We need to add the avatar update logic to login function
login_js = """                    document.getElementById('currentUser').textContent = data.full_name;
                    document.getElementById('currentRole').textContent = data.role;
                    document.getElementById('currentAvatar').textContent = data.full_name.charAt(0).toUpperCase();"""
                    
html = html.replace("document.getElementById('currentRole').textContent = data.role;", login_js)

# Also auth-status logic
auth_js = """                    document.getElementById('currentUser').textContent = data.full_name;
                    document.getElementById('currentRole').textContent = data.role;
                    if(document.getElementById('currentAvatar')) document.getElementById('currentAvatar').textContent = data.full_name.charAt(0).toUpperCase();"""
html = html.replace("document.getElementById('currentRole').textContent = data.role;", auth_js)

# update showSection signature
html = html.replace("function showSection(id) {", "function showSection(id, btn=null) {")
html = html.replace("event.target.classList.add('active');", "if(btn) btn.classList.add('active');")


with open(file_path, "w", encoding="utf-8") as f:
    f.write(html)

print("done")
