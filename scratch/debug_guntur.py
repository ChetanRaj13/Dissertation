import gzip, json, emcee, numpy as np, pandas as pd, arviz as az
from scipy.optimize import minimize
from scipy.stats import pearsonr

import sys
sys.path.append('scratch')
from run_full_v3_pipeline import run_bayesian_gev_v3, stull_wetbulb, get_station_pressure, pressure_wetbulb_fast

fn = r'DATA/climate_cache/era5_hourly/guntur_andhra_pradesh.json.gz'
with gzip.open(fn, 'rt') as f:
    d = json.load(f)
hourly = d['hourly']
df_h = pd.DataFrame({'time': pd.to_datetime(hourly['time']), 'temp': hourly['temperature_2m'], 'rh': hourly['relative_humidity_2m']})
df_h['twet'] = stull_wetbulb(df_h['temp'].values, df_h['rh'].values)
df_h['date'] = df_h['time'].dt.date
daily = df_h.groupby('date').agg({'temp': 'max', 'twet': 'max'})
daily['year'] = pd.to_datetime(daily.index).year
ann = daily.groupby('year').max().loc[1950:2025]
years = ann.index.values

t_res = run_bayesian_gev_v3(ann['temp'].values, years, "Guntur", "Temp")
w_res = run_bayesian_gev_v3(ann['twet'].values, years, "Guntur", "Wet")

print("Guntur Temp:")
for k in ['rhat_max', 'tau_int_max', 'ess_eff', 'qq_corr', 'status']:
    print(f"  {k}: {t_res[k]}")
print("Guntur Wet:")
for k in ['rhat_max', 'tau_int_max', 'ess_eff', 'qq_corr', 'status']:
    print(f"  {k}: {w_res[k]}")
