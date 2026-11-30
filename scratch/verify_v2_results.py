import pandas as pd
import numpy as np

v2_sum = pd.read_csv(r'C:\Users\rajch\Desktop\SEM 7\Dissertation\climate_temp_humidity_districts_v2.csv')
v2_ann = pd.read_csv(r'C:\Users\rajch\Desktop\SEM 7\Dissertation\climate_annual_maxima_v2.csv')

print('v2_sum rows:', len(v2_sum), 'cols:', len(v2_sum.columns))
print('v2_ann rows:', len(v2_ann), 'cols:', len(v2_ann.columns))

era5_df = v2_sum[v2_sum['mean_annual_max_temp_1991_2020_C'] != 'NOT AVAILABLE'].copy()
missing_df = v2_sum[v2_sum['mean_annual_max_temp_1991_2020_C'] == 'NOT AVAILABLE'].copy()

print('ERA5 available count:', len(era5_df))
print('Pending count:', len(missing_df))
print('Pending districts:', missing_df['district'].tolist())

print('\n--- Convergence Metrics ---')
print('Max ERA5 R-hat:', era5_df['bayesian_rhat_max'].astype(float).max())
print('Min ERA5 ESS:', era5_df['bayesian_ess_bulk_min'].astype(float).min())
print('Max IMD R-hat:', v2_sum['imd_fallback_rhat_max'].astype(float).max())
print('Min IMD ESS:', v2_sum['imd_fallback_ess_min'].astype(float).min())
print('Fit statuses:', era5_df['fit_status'].unique())

print('\n--- Widest Temperature 50-year Return Level Intervals (ERA5) ---')
era5_df['temp_rl50_bayesian_width_C'] = era5_df['temp_rl50_bayesian_width_C'].astype(float)
t_sorted = era5_df.sort_values(by='temp_rl50_bayesian_width_C', ascending=False)
for idx, r in t_sorted.head(3).iterrows():
    print(f"{r['district']}, {r['state']}: width={r['temp_rl50_bayesian_width_C']} C, median={r['temp_rl50_bayesian_median_C']} C, CI=[{r['temp_rl50_bayesian_p05_C']}, {r['temp_rl50_bayesian_p95_C']}]")

print('\n--- Widest Wet-Bulb 50-year Return Level Intervals (ERA5) ---')
era5_df['wetbulb_rl50_bayesian_width_C'] = era5_df['wetbulb_rl50_bayesian_width_C'].astype(float)
w_sorted = era5_df.sort_values(by='wetbulb_rl50_bayesian_width_C', ascending=False)
for idx, r in w_sorted.head(3).iterrows():
    print(f"{r['district']}, {r['state']}: width={r['wetbulb_rl50_bayesian_width_C']} C, median={r['wetbulb_rl50_bayesian_median_C']} C, CI=[{r['wetbulb_rl50_bayesian_p05_C']}, {r['wetbulb_rl50_bayesian_p95_C']}]")

print('\n--- Widest IMD Fallback Temperature Intervals (across all 29 districts) ---')
v2_sum['imd_fallback_50yr_tmax_bayesian_width_C'] = v2_sum['imd_fallback_50yr_tmax_bayesian_width_C'].astype(float)
imd_sorted = v2_sum.sort_values(by='imd_fallback_50yr_tmax_bayesian_width_C', ascending=False)
for idx, r in imd_sorted.head(3).iterrows():
    print(f"{r['district']}, {r['state']}: IMD width={r['imd_fallback_50yr_tmax_bayesian_width_C']} C, median={r['imd_fallback_50yr_tmax_bayesian_median_C']} C, CI=[{r['imd_fallback_50yr_tmax_bayesian_p05_C']}, {r['imd_fallback_50yr_tmax_bayesian_p95_C']}]")

print('\n--- Elevation Flags (>500m) ---')
elev_500 = era5_df[era5_df['elevation_flag_ge_500m'] == 'YES']
for idx, r in elev_500.iterrows():
    print(f"{r['district']}, {r['state']}: elev={r['grid_elevation_m']} m")
