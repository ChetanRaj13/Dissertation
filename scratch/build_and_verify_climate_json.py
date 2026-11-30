import json
import pandas as pd
import numpy as np
from datetime import datetime

# 1. Load CSV
csv_path = r'C:\Users\rajch\Desktop\SEM 7\Dissertation\climate_temp_humidity_districts_v4.csv'
df_clim = pd.read_csv(csv_path)

# 2. Load GeoJSON for district matching
geojson_path = r'C:\Users\rajch\Desktop\SEM 7\Dissertation\DASHBOARD\india_districts.geojson'
with open(geojson_path, 'r', encoding='utf-8') as f:
    gj = json.load(f)

# Allowed columns strictly per prompt
allowed_cols = [
    'district', 'state', 'lat', 'lon', 'coord_basis', 'grid_elevation_m', 'elevation_flag_ge_500m', 'land_fraction',
    'mean_annual_max_temp_1991_2020_C', 'mean_annual_max_wetbulb_1991_2020_C', 'mean_annual_max_wetbulb_pressure_adj_C', 'pressure_wetbulb_diff_C',
    'mean_days_ge_40C_1991_2020', 'temp_trend_degC_per_decade', 'temp_trend_p05', 'temp_trend_p95',
    'wetbulb_trend_degC_per_decade', 'wetbulb_trend_p05', 'wetbulb_trend_p95',
    'temp_rl50_bayesian_median_C', 'temp_rl50_bayesian_p05_C', 'temp_rl50_bayesian_p95_C', 'temp_rl50_bayesian_width_C',
    'wetbulb_rl50_bayesian_median_C', 'wetbulb_rl50_bayesian_p05_C', 'wetbulb_rl50_bayesian_p95_C', 'wetbulb_rl50_bayesian_width_C',
    'temp_qq_corr', 'wetbulb_qq_corr', 'bayesian_rhat_max', 'bayesian_ess_eff', 'fit_status',
    'imd_fallback_50yr_tmax_bayesian_median_C', 'imd_fallback_50yr_tmax_bayesian_p05_C', 'imd_fallback_50yr_tmax_bayesian_p95_C', 'imd_fallback_50yr_tmax_bayesian_width_C'
]

# Forbidden columns check
forbidden_cols = [
    'temp_rl50_2050_median_C', 'wetbulb_rl50_2050_median_C', 'wetbulb_nasa_bias_flag'
]
# Any NASA bias/correlation column, any *_dailymax_old column, or any v5 column
for col in df_clim.columns:
    col_l = col.lower()
    if 'nasa' in col_l or 'dailymax_old' in col_l or '2050' in col_l:
        forbidden_cols.append(col)

forbidden_cols = list(set(forbidden_cols))
print(f"Verified forbidden columns ({len(forbidden_cols)} cols). None must appear.")

# Matching logic
records = {}
matching_rows = []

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
            
    if not matched_feat:
        raise ValueError(f"Could not match district: {c_dist}, {c_state}")
        
    gj_d_name = matched_feat['district']
    gj_s_name = matched_feat['state']
    
    matching_rows.append({
        'climate_district': c_dist,
        'climate_state': c_state,
        'gj_district_name': gj_d_name,
        'gj_state_name': gj_s_name,
        'rule': rule_applied,
        'matched': True
    })
    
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
            
    rec['gj_district_name'] = gj_d_name
    rec['gj_state_name'] = gj_s_name
    
    # Keyed by district + state
    key = f"{c_dist}, {c_state}"
    records[key] = rec

metadata = {
    "description": "Regional climate context (~10 km grid scale) across 29 data-centre hosting districts in India",
    "source_csv": "climate_temp_humidity_districts_v4.csv",
    "row_count": len(records),
    "generated_date": "2026-11-30",
    "attribution": "Weather data by Open-Meteo.com (ERA5-Land, ECMWF/Copernicus, CC BY 4.0). NASA POWER (MERRA-2) and IMD gridded temperature used as cross-checks.",
    "return_level_definition": "All return levels represent non-stationary Bayesian GEV posterior medians for 2026 with 90% equal-tailed credible intervals [p05, p95]. Model structure uses a non-stationary Generalized Extreme Value (GEV) distribution with a linear trend in location parameter: mu(t) = mu_0 + mu_1(t - 1950), with stationary scale sigma and shape xi. Return levels are evaluated at target reference year t = 2026.",
    "reference_year": 2026,
    "model_type": "Non-stationary GEV with linear trend in location parameter mu(t) = mu_0 + mu_1(t - 1950) and stationary scale sigma and shape xi",
    "historical_baseline_period": "1950-2025 (76 complete historical years)",
    "rules": [
        "Context data, not a risk score. Must never be combined with energy or water scores.",
        "Macroclimate (~10 km resolution) regional context, not site microclimate or engineering design values.",
        "No forecasts; 2050 values are linear-trend statistical extrapolations."
    ]
}

output_data = {
    "metadata": metadata,
    "districts": records
}

# Save climate_districts.json
out_json_path = r'C:\Users\rajch\Desktop\SEM 7\Dissertation\DASHBOARD\climate_districts.json'
with open(out_json_path, 'w', encoding='utf-8') as f:
    json.dump(output_data, f, indent=2)

print(f"Wrote {len(records)} records to {out_json_path}")

# VERIFICATION: Cell-level diff against CSV
diff_count = 0
for idx, row in df_clim.iterrows():
    c_dist = row['district']
    c_state = row['state']
    key = f"{c_dist}, {c_state}"
    rec = records[key]
    
    for col in allowed_cols:
        expected = row[col]
        actual = rec[col]
        
        # Compare
        if pd.isna(expected):
            if actual is not None:
                print(f"Diff in {key} [{col}]: expected None, got {actual}")
                diff_count += 1
        elif isinstance(expected, (float, np.floating)):
            if not np.isclose(expected, actual, rtol=1e-7, atol=1e-7):
                print(f"Diff in {key} [{col}]: expected {expected}, got {actual}")
                diff_count += 1
        else:
            if str(expected).strip() != str(actual).strip():
                print(f"Diff in {key} [{col}]: expected {expected}, got {actual}")
                diff_count += 1

print(f"Cell-level diff check: {diff_count} differences across all {len(df_clim) * len(allowed_cols)} cells.")

# Forbidden columns check in JSON
json_str = json.dumps(output_data)
forbidden_found = [c for c in forbidden_cols if f'"{c}"' in json_str]
print(f"Forbidden columns found in JSON: {forbidden_found}")

# Update data_bundle.js
bundle_path = r'C:\Users\rajch\Desktop\SEM 7\Dissertation\DASHBOARD\data_bundle.js'
with open(bundle_path, 'r', encoding='utf-8') as f:
    bundle_text = f.read()

prefix = 'if (window.DATA_BUNDLE) { window.DATA_BUNDLE.climateData = '
pos = bundle_text.find(prefix)
if pos == -1:
    pos = bundle_text.find('window.DATA_BUNDLE.climateData = ')
    if pos != -1:
        # find start of line
        sol = bundle_text.rfind('\n', 0, pos)
        pos = sol + 1 if sol != -1 else 0

if pos != -1:
    bundle_text = bundle_text[:pos] + prefix + json.dumps(output_data) + '; }\n'
else:
    bundle_text = bundle_text.rstrip() + '\n' + prefix + json.dumps(output_data) + '; }\n'

with open(bundle_path, 'w', encoding='utf-8') as f:
    f.write(bundle_text)

print(f"Updated data_bundle.js (length {len(bundle_text)} chars).")
