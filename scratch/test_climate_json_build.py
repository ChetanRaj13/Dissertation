import json
import pandas as pd
import numpy as np

# Load climate v4
csv_path = r'C:\Users\rajch\Desktop\SEM 7\Dissertation\climate_temp_humidity_districts_v4.csv'
df_clim = pd.read_csv(csv_path)

# GeoJSON
geojson_path = r'C:\Users\rajch\Desktop\SEM 7\Dissertation\DASHBOARD\india_districts.geojson'
with open(geojson_path, 'r', encoding='utf-8') as f:
    gj = json.load(f)

# Allowed columns
allowed_cols = [
    'district', 'state', 'lat', 'lon', 'coord_basis', 'grid_elevation_m', 'elevation_flag_ge_500m', 'land_fraction',
    'mean_annual_max_temp_1991_2020_C', 'mean_annual_max_wetbulb_1991_2020_C', 'mean_annual_max_wetbulb_pressure_adj_C', 'pressure_wetbulb_diff_C',
    'mean_days_ge_40C_1991_2020', 'temp_trend_degC_per_decade', 'temp_trend_p05', 'temp_trend_p95',
    'wetbulb_trend_degC_per_decade', 'wetbulb_trend_p05', 'wetbulb_trend_p95',
    'temp_rl50_bayesian_median_C', 'temp_rl50_bayesian_p05_C', 'temp_rl50_bayesian_p95_C', 'temp_rl50_bayesian_width_C',
    'wetbulb_rl50_bayesian_median_C', 'wetbulb_rl50_bayesian_p05_C', 'wetbulb_rl50_bayesian_p95_C', 'wetbulb_rl50_bayesian_width_C',
    'temp_qq_corr', 'wetbulb_qq_corr', 'bayesian_rhat_max', 'bayesian_ess_eff', 'fit_status',
    'imd_fallback_50yr_tmax_bayesian_median_C', 'imd_fallback_50yr_tmax_bayesian_p05_C', 'imd_fallback_50yr_tmax_bayesian_p95_C', 'imd_fallback_label'
]

records = {}
matching_table = []

for idx, row in df_clim.iterrows():
    c_dist = row['district']
    c_state = row['state']
    
    target_dist = c_dist
    target_state = c_state
    rule_applied = "Exact match"
    
    if c_dist.lower() == 'anakapalli' and c_state.lower() == 'andhra pradesh':
        target_dist = 'Visakhapatnam'
        rule_applied = "Bifurcated from Visakhapatnam in 2022; matched to Visakhapatnam polygon"
    elif c_dist.lower() == 'chengalpattu' and c_state.lower() == 'tamil nadu':
        target_dist = 'Kanchipuram'
        rule_applied = "Bifurcated from Kanchipuram in 2019; matched to Kanchipuram polygon"
        
    matched_feat = None
    for f in gj['features']:
        p = f['properties']
        p_dist = (p.get('district') or '').strip().lower()
        p_state = (p.get('state') or '').strip().lower()
        p_orig_d = (p.get('original_district') or '').strip().lower()
        p_orig_s = (p.get('original_state') or '').strip().lower()
        
        if (p_dist == target_dist.lower() and p_state == target_state.lower()) or \
           (p_orig_d == target_dist.lower() and (p_state == target_state.lower() or p_orig_s == target_state.lower())):
            matched_feat = p
            break
            
    if matched_feat:
        gj_d_name = matched_feat['district']
        gj_s_name = matched_feat['state']
        matching_table.append({
            'climate_district': c_dist,
            'climate_state': c_state,
            'gj_district_name': gj_d_name,
            'gj_state_name': gj_s_name,
            'rule': rule_applied,
            'matched': True
        })
    else:
        matching_table.append({
            'climate_district': c_dist,
            'climate_state': c_state,
            'gj_district_name': None,
            'gj_state_name': None,
            'rule': "MISS",
            'matched': False
        })
        
    key = f"{c_dist}, {c_state}"
    rec = {}
    for col in allowed_cols:
        val = row[col]
        if pd.isna(val):
            rec[col] = None
        elif isinstance(val, (np.floating, float)):
            rec[col] = float(val)
        elif isinstance(val, (np.integer, int)):
            rec[col] = int(val)
        elif isinstance(val, (np.bool_, bool)):
            rec[col] = bool(val)
        else:
            rec[col] = str(val)
            
    rec['gj_district_name'] = gj_d_name if matched_feat else None
    rec['gj_state_name'] = gj_s_name if matched_feat else None
    records[key] = rec

total_matched = sum(1 for m in matching_table if m['matched'])
total_missed = sum(1 for m in matching_table if not m['matched'])

print(f"Total processed: {len(matching_table)}, Matched: {total_matched}, Missed: {total_missed}")
print(pd.DataFrame(matching_table).to_string())
