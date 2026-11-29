import csv, json

csv_path = r'c:\Users\rajch\Desktop\SEM 7\Dissertation\energy_scores_all_states_v3.csv'
json_path = r'c:\Users\rajch\Desktop\SEM 7\Dissertation\DASHBOARD\energy_states.json'
bundle_path = r'c:\Users\rajch\Desktop\SEM 7\Dissertation\DASHBOARD\data_bundle.js'

with open(csv_path, 'r', encoding='utf-8') as f:
    reader = csv.DictReader(f)
    csv_rows = list(reader)

states_dict = {}

for r in csv_rows:
    st_name = r['state']
    row_dict = {}
    for col, val in r.items():
        if val == '':
            row_dict[col] = None
        elif val == 'NOT AVAILABLE':
            row_dict[col] = 'NOT AVAILABLE'
        elif val in ('True', 'False'):
            # keep as in previous json ("True" / "False")
            row_dict[col] = val
        else:
            # Check if integer
            try:
                # If there is a dot, parse as float WITHOUT rounding
                if '.' in val:
                    row_dict[col] = float(val)
                else:
                    row_dict[col] = int(val)
            except ValueError:
                row_dict[col] = val
    states_dict[st_name] = row_dict

payload = {
    "metadata": {
        "description": "State-level energy scores, demand, headroom, and DISCOM ratings for India AI Data Centre analysis",
        "source": "energy_scores_all_states_v3.csv",
        "row_count": len(states_dict),
        "join_key": "state",
        "generated_at": "2026-11-29",
        "notes": "Firm capacity = total installed - wind/solar/biomass (as on 28 Feb 2026); peak demand = Apr 2025 to Feb 2026 (CEA). DISCOM scores from PFC 14th Integrated Rating."
    },
    "states": states_dict
}

# Write energy_states.json
with open(json_path, 'w', encoding='utf-8') as f:
    json.dump(payload, f, indent=2)

print('Wrote energy_states.json successfully.')

# Update data_bundle.js line 2
with open(bundle_path, 'r', encoding='utf-8') as f:
    bundle_lines = f.readlines()

new_line2 = 'if (window.DATA_BUNDLE) { window.DATA_BUNDLE.energyData = ' + json.dumps(payload) + '; }\n'
if len(bundle_lines) == 1:
    bundle_lines.append(new_line2)
else:
    bundle_lines[1] = new_line2

with open(bundle_path, 'w', encoding='utf-8') as f:
    f.writelines(bundle_lines)

print('Updated data_bundle.js successfully.')

# Now verify 36-row comparison
diffs = []
for r in csv_rows:
    st = r['state']
    jr = states_dict[st]
    for col, cv in r.items():
        jv = jr.get(col)
        # Check difference apart from empty string to null
        if cv == '' and jv is None:
            continue
        # Compare numeric vs string
        try:
            if float(cv) == float(jv):
                continue
        except (ValueError, TypeError):
            pass
        if str(cv) != str(jv):
            diffs.append((st, col, cv, jv))

print(f'Differences apart from empty string to null: {len(diffs)}')
if diffs:
    for d in diffs:
        print('Mismatch:', d)
