import sys
import re

file_path = "c:/Users/Classic Malik/Desktop/iiii/school_management_system.py"
with open(file_path, "r", encoding="utf-8") as f:
    text = f.read()

idx_start = text.find("# --- Library APIs ---")
if idx_start == -1: sys.exit(1)

idx_end = text.find("def login_required(f):")
if idx_end == -1: sys.exit(1)

block = text[idx_start:idx_end].strip()

# remove the block
text = text[:idx_start] + "\n\n" + text[idx_end:]

insert_target = "@app.route('/api/dashboard-stats', methods=['GET'])"
idx_insert = text.find(insert_target)

if idx_insert == -1: sys.exit(1)

text = text[:idx_insert] + block + "\n\n\n" + text[idx_insert:]

with open(file_path, "w", encoding="utf-8") as f:
    f.write(text)

print("Done moving APIs")
