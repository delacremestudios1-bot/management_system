import sys

file_path = "c:/Users/Classic Malik/Desktop/iiii/school_management_system.py"
with open(file_path, "r", encoding="utf-8") as f:
    text = f.read()

search_str = "<!-- Reports -->"
if search_str not in text:
    print("Failed to find insertion point")
    sys.exit(1)

new_sections = """                <!-- Library Management -->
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
"""

text = text.replace(search_str, new_sections + "\n                " + search_str)

with open(file_path, "w", encoding="utf-8") as f:
    f.write(text)

print("Done generating sections")
