import sys

file_path = "c:/Users/Classic Malik/Desktop/iiii/school_management_system.py"
with open(file_path, "r", encoding="utf-8") as f:
    text = f.read()

search_str = "// Initial load"
if search_str not in text:
    print("Failed to find insertion point")
    sys.exit(1)

new_js = """        // --- Toast Notifications ---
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

"""

# Next we inject the new menu items to the sidebar
nav_search = "</nav>"
nav_inject = """                    <button class="nav-item" onclick="showSection('library', this)">
                        📚 Library
                    </button>
                    <button class="nav-item" onclick="showSection('transport', this)">
                        🚌 Transport
                    </button>
                    <button class="nav-item" onclick="showSection('hostel', this)">
                        🛏️ Hostel
                    </button>
                    """

text = text.replace(search_str, new_js + "\n        " + search_str)
text = text.replace(nav_search, nav_inject + nav_search)

# Add load hooks
text = text.replace("loadAthleteSelects();", "loadAthleteSelects();\n                    loadBooks();\n                    loadRoutes();\n                    loadHostels();")
# extend showSection logic
hook = """            else if (id === 'parents') loadParents();
            else if (id === 'library') loadBooks();
            else if (id === 'transport') loadRoutes();
            else if (id === 'hostel') loadHostels();"""
text = text.replace("else if (id === 'parents') loadParents();", hook)

with open(file_path, "w", encoding="utf-8") as f:
    f.write(text)

print("Done generating Javascript")
