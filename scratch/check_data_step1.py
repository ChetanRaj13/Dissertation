import json
import pandas as pd

# 1. energy_scores_all_states_v2.csv
df_energy = pd.read_csv('energy_scores_all_states_v2.csv')
print(f"=== energy_scores_all_states_v2.csv: {len(df_energy)} rows x {len(df_energy.columns)} columns ===")
print("Columns:")
for i, c in enumerate(df_energy.columns):
    print(f"  {i+1}. {c}")

# Check other local CSVs
for fn in ['water_scores_all_states_v2.csv', 'water_district_benchmark_v1.csv', 'district_energy_matching_v3.csv']:
    try:
        df = pd.read_csv(fn)
        print(f"\n=== {fn}: {len(df)} rows x {len(df.columns)} columns ===")
        print("Columns:", list(df.columns))
    except Exception as e:
        print(f"\n=== {fn}: Not found / Error: {e} ===")

# 2. GeoJSON inspection
with open('DASHBOARD/india_districts.geojson', 'r', encoding='utf-8') as f:
    geo = json.load(f)

print(f"\n=== GeoJSON Features: {len(geo['features'])} ===")
sample_props = geo['features'][0]['properties']
print("Sample feature properties:", sample_props)

# Collect all unique states in GeoJSON
state_key = None
for k in sample_props.keys():
    if k.lower() in ['st_nm', 'state', 'state_name', 'name_1']:
        state_key = k
        break

print(f"State key used in GeoJSON: {state_key}")
geojson_states = set()
for feat in geo['features']:
    props = feat.get('properties', {})
    s = props.get(state_key)
    if s:
        geojson_states.add(s)

print(f"\nTotal unique states in GeoJSON ({len(geojson_states)}):")
for s in sorted(list(geojson_states)):
    print(f"  '{s}'")

print(f"\nTotal unique states in energy_scores_all_states_v2.csv ({len(df_energy['state'].unique())}):")
for s in sorted(list(df_energy['state'].unique())):
    print(f"  '{s}'")
