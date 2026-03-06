import sys

file_path = "c:/Users/Classic Malik/Desktop/iiii/school_management_system.py"
with open(file_path, "r", encoding="utf-8") as f:
    text = f.read()

search_str = """        function loadDashboard() {
            fetch('/api/dashboard-stats').then(r => r.json()).then(data => {
                let html = '';
                for (let [key, value] of Object.entries(data)) {
                    html += `<div class="stat-card"><div class="value">${value}</div><div class="label">${key.replace(/_/g, ' ')}</div></div>`;
                }
                document.getElementById('dashboardGrid').innerHTML = html;
            });
        }"""

if search_str not in text:
    print("Failed to find loadDashboard")
    sys.exit(1)


new_dashboard = """        function loadDashboard() {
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
        }"""

text = text.replace(search_str, new_dashboard)

# Also update the python API side to return stats for the new tables
api_str = """@app.route('/api/dashboard-stats', methods=['GET'])
@login_required
def dashboard_stats():
    conn = get_db()
    cursor = conn.cursor()
    
    stats = {}
    
    cursor.execute('SELECT COUNT(*) FROM students')
    stats['total_students'] = cursor.fetchone()[0]
    
    cursor.execute('SELECT COUNT(*) FROM staff')
    stats['total_staff'] = cursor.fetchone()[0]
    
    cursor.execute('SELECT COUNT(*) FROM classes')
    stats['total_classes'] = cursor.fetchone()[0]
    
    cursor.execute('SELECT COUNT(*) FROM courses')
    stats['total_courses'] = cursor.fetchone()[0]"""

new_api = """@app.route('/api/dashboard-stats', methods=['GET'])
@login_required
def dashboard_stats():
    conn = get_db()
    cursor = conn.cursor()
    
    stats = {}
    
    cursor.execute('SELECT COUNT(*) FROM students')
    stats['total_students'] = cursor.fetchone()[0]
    
    cursor.execute('SELECT COUNT(*) FROM staff')
    stats['total_staff'] = cursor.fetchone()[0]
    
    cursor.execute('SELECT COUNT(*) FROM books')
    stats['total_books'] = cursor.fetchone()[0]
    
    cursor.execute('SELECT COUNT(*) FROM vehicles')
    stats['transport_fleet'] = cursor.fetchone()[0]"""

text = text.replace(api_str, new_api)


with open(file_path, "w", encoding="utf-8") as f:
    f.write(text)

print("Done attaching dashboard enhancements")
