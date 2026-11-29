import subprocess

doc_id = '1emBefI0ZrpsrQTLw1qyaSh0qKNmhmtIeQieyQDNyIk4'

entry = (
    "\n\n[2026-11-28 | Chat: Energy toggle polish | Workstream 8] "
    "Done: regenerated energy_states.json and data_bundle.js from energy_scores_all_states_v2.csv with zero rounding (0 diffs) [S]; "
    "updated Delhi/Odisha DISCOM tooltip to show score-based (2/2) and grade-based (4/2) variants without fallback [S]; "
    "removed qualitative descriptors from legends [I]; verified hatched fill on Delhi and Odisha in headless Chromium [S]. | "
    "Files: energy_states.json, data_bundle.js, energy.js. | "
    "Numbers: mva_per_peak_mw restored to 3 decimals [S]; 0 numbers rescored. | "
    "Decisions: letter grades removed from DISCOM legend as DATA HANDOFF defines only score bands [I]; "
    "# and * identified from PFC 14th pp. 31/33 as regulatory asset disincentive and ACS-ARR gap overrides [S]. | "
    "Conflicts: previous entry Conflicts line was wrong (CORE 3 item 5 was not touched) [I]. | "
    "Open issues: Option 3 has no data; matrix CSVs not used; Safe band wording (under 70% vs 70% or below) open; qualitative labels removed."
)

res = subprocess.run(['gdocs.cmd', 'mutate', 'insert', doc_id, entry, '--index', '13781', '--tab', 't.0'], capture_output=True, text=True)
print('STDOUT:', res.stdout)
print('STDERR:', res.stderr)

res_read = subprocess.run(['gdocs.cmd', 'readonly', 'read-tab', doc_id, 't.0'], capture_output=True, text=True)
print('Present in t.0?', 'Energy toggle polish' in res_read.stdout)
for l in res_read.stdout.splitlines()[-10:]:
    print(l)
