import subprocess, json

doc_id = '1emBefI0ZrpsrQTLw1qyaSh0qKNmhmtIeQieyQDNyIk4'

# 1. Delete range 15714 to 16804
res_del = subprocess.run([
    r'C:\Users\rajch\.gemini\bin\agy.exe', 'plugin-cli', 'gdocs', 'mutate', 'delete',
    '--tab', 't.0', '--confirm', doc_id, '15714', '16804'
], capture_output=True, text=True)
print('Delete Returncode:', res_del.returncode)

# 2. Text to insert with %% so cmd.exe produces literal %
entry_cli = (
    '[2026-11-29 | Chat: Energy v3 corrections & DC columns | Workstreams 4, 8] '
    'Correction to 2026-11-29 entry: nameplate headroom values are calculated, so tag them [I]; '
    'column name is sensitivity_max_supply_score_total_\u200bnameplate; key shifts are '
    'Maharashtra 4.9%% (Band 2) -> 97.9%% (Band 1) [I]; Rajasthan -9.8%% (Band 4) -> 215.4%% (Band 1) [I]; '
    'Bihar -6.4%% (Band 4) -> 1.1%% (Band 3) [I]; West Bengal -23.5%% -> -17.7%% and Delhi -18.5%% -> -12.5%% (both stay Band 5) [I]. '
    'Done: recounted dc_facility_count_it_basis (91 total) and dc_facility_count_facility_basis (27 total) from inventory to add up to '
    'dc_facility_count in every state (AP 7/8, TG 9/5) [I]; added dc_nested_subphase_count (AP=4, others=0) [S] and '
    'dc_campus_count (114 total) [I]; added dc_planned_facility_gross_mw (AP 5,372 MW) [S] and '
    'dc_planned_facility_gross_pct_of_state_peak (AP 39.8%%) [I] next to net columns; logged '
    'dc_planned_it_pct_of_state_peak and dc_planned_facility_net_pct_of_state_peak [I]. '
    'IT and facility MW separated [S].'
)

# Text without escaped %% for word count and markdown mirror
entry_md = entry_cli.replace('%%', '%').replace('\u200b', '')
words = entry_md.strip().split()
print('Word count:', len(words))
assert len(words) <= 150, f'Word count {len(words)} exceeds 150 words!'

res_ins = subprocess.run([
    r'C:\Users\rajch\.gemini\bin\agy.exe', 'plugin-cli', 'gdocs', 'mutate', 'insert',
    '--tab', 't.0', '--index', '15714', doc_id, entry_cli
], capture_output=True, text=True)
print('Insert Returncode:', res_ins.returncode)

# 3. Read tab t.0 and verify
res_read = subprocess.run([
    r'C:\Users\rajch\.gemini\bin\agy.exe', 'plugin-cli', 'gdocs', 'readonly', 'read-tab',
    doc_id, 't.0'
], capture_output=True, text=True)
lines = [l for l in res_read.stdout.splitlines() if l.strip()]
print('Verification - last line in t.0:')
print(lines[-1])

# 4. Update local scratch/shared_doc.md mirror
with open(r'C:\Users\rajch\Desktop\SEM 7\Dissertation\scratch\shared_doc.md', 'r', encoding='utf-8') as f:
    shared_content = f.read()

if '[2026-11-29 | Chat: Energy v3 corrections & DC columns | Workstreams 4, 8]' in shared_content:
    idx_start = shared_content.find('[2026-11-29 | Chat: Energy v3 corrections & DC columns | Workstreams 4, 8]')
    shared_content = shared_content[:idx_start].strip()

shared_content += '\n\n' + entry_md + '\n'
with open(r'C:\Users\rajch\Desktop\SEM 7\Dissertation\scratch\shared_doc.md', 'w', encoding='utf-8') as f:
    f.write(shared_content)
print('Updated scratch/shared_doc.md mirror successfully!')
