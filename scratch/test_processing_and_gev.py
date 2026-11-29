import os
import json
import gzip
import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.stats import genextreme

def stull_wetbulb(temp_c, rh_pct):
    """
    Stull (2011) formula for wet-bulb temperature (deg C).
    temp_c: temperature in deg C
    rh_pct: relative humidity in % (e.g. 50 for 50%)
    Angles in radians.
    Valid range: -20 to 50 C, 5% to 99% RH, sea-level pressure (1013.25 hPa).
    """
    T = np.asarray(temp_c, dtype=float)
    RH = np.asarray(rh_pct, dtype=float)
    
    tw = (T * np.arctan(0.151977 * np.sqrt(RH + 8.313659)) +
          np.arctan(T + RH) -
          np.arctan(RH - 1.676331) +
          0.00391838 * (RH ** 1.5) * np.arctan(0.023101 * RH) -
          4.686035)
    return tw

# Load Anakapalli test data
era5_file = r'C:\Users\rajch\Desktop\SEM 7\Dissertation\data\climate_cache\era5_hourly\anakapalli_andhra_pradesh.json.gz'
with gzip.open(era5_file, 'rt', encoding='utf-8') as f:
    era5_data = json.load(f)

elevation = era5_data.get('elevation')
hourly = era5_data['hourly']
df_hourly = pd.DataFrame({
    'time': pd.to_datetime(hourly['time']),
    'temp_2m': hourly['temperature_2m'],
    'rh_2m': hourly['relative_humidity_2m'],
    'dew_point_2m': hourly['dew_point_2m']
})

print(f"Hourly rows: {len(df_hourly)}, Elevation: {elevation} m")
print(f"Temp range: {df_hourly['temp_2m'].min():.1f} to {df_hourly['temp_2m'].max():.1f} C")
print(f"RH range: {df_hourly['rh_2m'].min():.1f} to {df_hourly['rh_2m'].max():.1f} %")

# Check out of range hours
out_of_range = ((df_hourly['temp_2m'] < -20) | (df_hourly['temp_2m'] > 50) | 
                (df_hourly['rh_2m'] < 5) | (df_hourly['rh_2m'] > 99))
print(f"Hours outside Stull validity range: {out_of_range.sum()} ({out_of_range.sum()/len(df_hourly)*100:.3f}%)")

# Compute wet-bulb
df_hourly['wetbulb_c'] = stull_wetbulb(df_hourly['temp_2m'], df_hourly['rh_2m'])

# Daily aggregation
df_hourly['date'] = df_hourly['time'].dt.date
daily = df_hourly.groupby('date').agg({
    'temp_2m': 'max',
    'wetbulb_c': 'max'
}).rename(columns={'temp_2m': 'tmax', 'wetbulb_c': 'twet_max'})
daily.index = pd.to_datetime(daily.index)

# Annual maxima (1950-2025)
annual = daily.groupby(daily.index.year).agg({
    'tmax': ['max', lambda s: (s >= 40.0).sum()],
    'twet_max': 'max'
})
annual.columns = ['annual_max_temp', 'days_ge_40', 'annual_max_wetbulb']
print("\nSample Annual Maxima (last 5 years):")
print(annual.tail())

# 1991-2020 baseline means
base = annual.loc[1991:2020]
print(f"\n1991-2020 Mean Tmax: {base['annual_max_temp'].mean():.2f} C")
print(f"1991-2020 Mean Twet: {base['annual_max_wetbulb'].mean():.2f} C")
print(f"1991-2020 Mean Days >= 40C: {base['days_ge_40'].mean():.2f} days/yr")

# Load NASA POWER to cross-check T2MWET
nasa_file = r'C:\Users\rajch\Desktop\SEM 7\Dissertation\data\climate_cache\nasa_power\anakapalli_andhra_pradesh.json'
with open(nasa_file, 'r', encoding='utf-8') as f:
    nasa_data = json.load(f)

nasa_t2mwet = pd.Series(nasa_data['properties']['parameter']['T2MWET'])
nasa_t2mwet.index = pd.to_datetime(nasa_t2mwet.index)
nasa_t2mwet = nasa_t2mwet[nasa_t2mwet != -999.0]

# Compare daily twet_max with NASA T2MWET on overlapping days (1981-2025)
overlap = pd.DataFrame({'era5_twet': daily['twet_max'], 'nasa_twet': nasa_t2mwet}).dropna()
diff = overlap['era5_twet'] - overlap['nasa_twet']
corr = overlap['era5_twet'].corr(overlap['nasa_twet'])
print(f"\nStull Twet vs NASA POWER T2MWET (1981-2025, N={len(overlap)}):")
print(f"Mean Difference: {diff.mean():.2f} C, Std: {diff.std():.2f} C, Correlation: {corr:.3f}")
