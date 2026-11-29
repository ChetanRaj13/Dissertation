import os
import re

files_to_check = [
    'DASHBOARD/energy.js',
    'DASHBOARD/map.js',
    'DASHBOARD/dashboard.js',
    'DASHBOARD/app.js',
    'DASHBOARD/index.html'
]

forbidden_patterns = [
    r'planned_it_mw\s*\+\s*planned_facility_mw',
    r'dc_planned_it_mw\s*\+\s*dc_planned_facility_mw',
    r'operational_it_mw\s*\+\s*operational_facility_mw',
    r'it_mw\s*\+\s*facility_mw',
    r'facility_mw\s*\+\s*it_mw',
    r'planned_it\s*\+\s*planned_facility'
]

found = False
for fpath in files_to_check:
    if not os.path.exists(fpath):
        continue
    with open(fpath, encoding='utf-8') as f:
        content = f.read()
    for pat in forbidden_patterns:
        matches = re.findall(pat, content, re.IGNORECASE)
        if matches:
            print(f"FOUND forbidden addition in {fpath}: {matches}")
            found = True

if not found:
    print("PASS: No addition of IT load and facility MW found in dashboard codebase.")
