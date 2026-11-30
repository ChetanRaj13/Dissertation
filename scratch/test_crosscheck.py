import json
import gzip
import os
import pandas as pd
import numpy as np

coords_path = r'district_coords_29.csv'
era5_dir = r'DATA/climate_cache/era5_hourly'
nasa_dir = r'DATA/climate_cache/nasa_power'

# Test on 1 district: Chennai
slug = 'chennai_tamil_nadu'
era_fn = os.path.join(era5_dir, f"{slug}.json.gz")
nasa_fn = os.path.join(nasa_dir, f"{slug}.json")

with gzip.open(era_fn, 'rt') as f:
    era_data = json.load(f)
with open(nasa_fn, 'r') as f:
    nasa_data = json.load(f)

# Hourly to daily for ERA5
df_era_h = pd.DataFrame({
    'time': pd.to_datetime(era_data['hourly']['time']),
    'temp': era_data['hourly']['temperature_2m'],
    'rh': era_data['hourly']['relative_humidity_2m']
})
# Stull wet-bulb
T = df_era_h['temp'].values
RH = df_era_h['rh'].values
tw = (T * np.arctan(0.151977 * np.sqrt(RH + 8.313659)) +
      np.arctan(T + RH) -
      np.arctan(RH - 1.676331) +
      0.00391838 * (RH ** 1.5) * np.arctan(0.023101 * RH) -
      4.686035)
df_era_h['twet'] = tw
df_era_h['date'] = df_era_h['time'].dt.strftime('%Y%m%d')

era_daily = df_era_h.groupby('date').agg({'temp': 'max', 'twet': 'max'})

# NASA daily
nasa_param = nasa_data['properties']['parameter']
nasa_tmax = pd.Series(nasa_param['T2M_MAX'])
nasa_twet = pd.Series(nasa_param['T2MWET'])

merged = pd.DataFrame({
    'era_tmax': era_daily['temp'],
    'era_twet': era_daily['twet'],
    'nasa_tmax': nasa_tmax,
    'nasa_twet': nasa_twet
}).dropna()
merged = merged[(merged['nasa_tmax'] != -999.0) & (merged['nasa_twet'] != -999.0)]

print("Overlap count:", len(merged))
bias_t = (merged['era_tmax'] - merged['nasa_tmax']).mean()
corr_t = merged['era_tmax'].corr(merged['nasa_tmax'])
bias_w = (merged['era_twet'] - merged['nasa_twet']).mean()
corr_w = merged['era_twet'].corr(merged['nasa_twet'])

print(f"ERA5 vs NASA Tmax: bias = {bias_t:+.2f}°C, corr = {corr_t:.3f}")
print(f"Stull vs NASA Wetbulb: bias = {bias_w:+.2f}°C, corr = {corr_w:.3f}")
