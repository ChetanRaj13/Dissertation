import json
import pandas as pd

df_energy = pd.read_csv('energy_scores_all_states_v2.csv')
energy_states = set(df_energy['state'].unique())

with open('DASHBOARD/india_districts.geojson', 'r', encoding='utf-8') as f:
    geo = json.load(f)

# Reconcile map
reconcile_map = {
    'Jammu & Kashmir': 'UT of J&K and Ladakh',
    'Arunanchal Pradesh': 'Arunachal Pradesh',
    'Andaman & Nicobar Island': 'Andaman & Nicobar'
}

unmatched_geojson_states = set()
unmatched_districts = []
matched_features = 0

for feat in geo['features']:
    props = feat['properties']
    raw_st = props.get('state')
    mapped_st = reconcile_map.get(raw_st, raw_st)
    if mapped_st in energy_states:
        matched_features += 1
    else:
        unmatched_geojson_states.add(raw_st)
        unmatched_districts.append((props.get('district'), raw_st))

print(f"Total features: {len(geo['features'])}, Matched: {matched_features}, Unmatched: {len(unmatched_districts)}")
print("Unmatched raw GeoJSON states:", unmatched_geojson_states)

# Now check which states in energy_scores_all_states_v2 fail to join to ANY feature in GeoJSON
matched_energy_states = set()
for feat in geo['features']:
    raw_st = feat['properties'].get('state')
    mapped_st = reconcile_map.get(raw_st, raw_st)
    if mapped_st in energy_states:
        matched_energy_states.add(mapped_st)

unmatched_energy_states = energy_states - matched_energy_states
print("States in energy_scores_all_states_v2 that have NO match in GeoJSON:", unmatched_energy_states)
