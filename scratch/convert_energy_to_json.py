import json
import pandas as pd
import numpy as np

df = pd.read_csv('energy_scores_all_states_v2.csv')

def parse_val(v):
    if pd.isna(v):
        return None
    v_str = str(v).strip()
    if v_str in ['NOT AVAILABLE', 'NOT APPLICABLE', 'NA', 'None', 'nan']:
        return v_str
    try:
        if '.' in v_str:
            return round(float(v_str), 2)
        return int(v_str)
    except:
        return v_str

states_data = {}
for _, row in df.iterrows():
    st = str(row['state']).strip()
    st_dict = {}
    for col in df.columns:
        st_dict[col] = parse_val(row[col])
    states_data[st] = st_dict

output_obj = {
    "metadata": {
        "description": "State-level energy scores, demand, headroom, and DISCOM ratings for India AI Data Centre analysis",
        "source": "energy_scores_all_states_v2.csv",
        "row_count": len(df),
        "join_key": "state",
        "generated_at": "2026-11-28",
        "notes": "Firm capacity = total installed - wind/solar/biomass (as on 28 Feb 2026); peak demand = Apr 2025 to Feb 2026 (CEA). DISCOM scores from PFC 14th Integrated Rating."
    },
    "states": states_data
}

with open('DASHBOARD/energy_states.json', 'w', encoding='utf-8') as f:
    json.dump(output_obj, f, indent=2)

print(f"Successfully generated DASHBOARD/energy_states.json with {len(states_data)} states.")
