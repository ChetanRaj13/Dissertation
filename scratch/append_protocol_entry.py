import subprocess
import json

doc_id = '1emBefI0ZrpsrQTLw1qyaSh0qKNmhmtIeQieyQDNyIk4'
agy_exe = r'C:\Users\rajch\.gemini\bin\agy.exe'

entry = """[2026-11-29 | Chat: DC load percentages 3-decimal precision | Workstreams 4, 8] Done: recomputed dc_planned_it_pct_of_state_peak, dc_planned_facility_net_pct_of_state_peak, and dc_planned_facility_gross_pct_of_state_peak to 3 decimal places across all 14 DC states [I]; regenerated energy_states.json and data_bundle.js with zero rounding (0 diffs on all 55 other columns) [S]. | Files created/changed: energy_scores_all_states_v3.csv (root, DATA/ENERGY), energy_states.json, data_bundle.js. | Numbers changed (old -> new): Gujarat IT 0.0% -> 0.035%, Net/Gross 1.6% -> 1.580% [I]; Delhi IT 0.1% -> 0.120%, Net/Gross 0.0% -> 0.000% [I]; Bihar IT 0.1% -> 0.135%, Net/Gross 0.0% -> 0.000% [I]; Uttar Pradesh IT 1.2% -> 1.190%, Net/Gross 0.2% -> 0.229% [I]; Madhya Pradesh IT 0.0% -> 0.000%, Net/Gross 0.4% -> 0.402% [I]. | Decisions and why: stored 3-decimal precision to expose sub-1% fractional loads [I]. | Conflicts touched: none. | Open issues / next step: none."""

words = entry.split()
print("Word count:", len(words))
has_hidden = any(ord(c) in (0x200b, 0x200c, 0x200d, 0xfeff) for c in entry)
print("Has hidden characters:", has_hidden)
assert len(words) <= 150
assert not has_hidden

# 1. Append locally to scratch/shared_doc.md
with open(r'C:\Users\rajch\Desktop\SEM 7\Dissertation\scratch\shared_doc.md', 'a', encoding='utf-8') as f:
    f.write(f"\n\n{entry}")
print("Appended to scratch/shared_doc.md.")

# 2. Get current end index in Google Doc
read_cmd = [agy_exe, 'plugin-cli', 'gdocs', 'readonly', 'dump-body', doc_id]
data = json.loads(subprocess.check_output(read_cmd, encoding='utf-8'))
last_el = data['content'][-1]
end_idx = last_el.get('endIndex') - 1
print(f"Target insertion index: {end_idx}")

# 3. Insert using gdocs.cmd with % escaped as %%
text_to_insert = f"\n\n{entry}".replace('%', '%%')
cmd = ['gdocs.cmd', 'mutate', 'insert', doc_id, text_to_insert, '--index', str(end_idx)]
res = subprocess.run(cmd, capture_output=True, text=True, shell=True)
print("STDOUT:", res.stdout)
print("STDERR:", res.stderr)
print("Exit code:", res.returncode)

# 4. Verify in dump-body
data2 = json.loads(subprocess.check_output(read_cmd, encoding='utf-8'))
last_el2 = data2['content'][-1]
text_check = ''.join(run.get('textRun', {}).get('content', '') for run in last_el2['paragraph']['elements']).strip()
print("\n--- VERIFYING INSERTED TEXT IN GOOGLE DOC ---")
print(text_check)
print("\nWord count in doc:", len(text_check.split()))
print("All % preserved:", text_check.count('%') == entry.count('%'))
print("Matches entry exactly:", text_check == entry)
