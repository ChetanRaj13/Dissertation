import json
import gzip
import os
import numpy as np
import pandas as pd
from scipy.optimize import brentq

def stull_wetbulb(temp_c, rh_pct):
    T = np.asarray(temp_c, dtype=float)
    RH = np.asarray(rh_pct, dtype=float)
    tw = (T * np.arctan(0.151977 * np.sqrt(RH + 8.313659)) +
          np.arctan(T + RH) -
          np.arctan(RH - 1.676331) +
          0.00391838 * (RH ** 1.5) * np.arctan(0.023101 * RH) -
          4.686035)
    return tw

def sat_vap_pres(T_c):
    return 6.112 * np.exp((17.67 * T_c) / (T_c + 243.5))

def pressure_wetbulb_vec(T_c, RH_pct, P_hPa):
    """
    Vectorized / fast psychrometric wet-bulb calculation at station pressure P_hPa.
    Uses standard Magnus-Tetens + psychrometric formula:
    e = e_s(Tw) - 0.000660 * (1 + 0.00115 * Tw) * P * (T - Tw)
    """
    T = np.asarray(T_c, dtype=float)
    RH = np.asarray(rh_pct, dtype=float)
    e = (RH / 100.0) * sat_vap_pres(T)
    
    # Fast Newton-Raphson starting from Stull
    tw = stull_wetbulb(T, RH)
    for _ in range(3):
        es_tw = sat_vap_pres(tw)
        des_dtw = es_tw * (17.67 * 243.5) / ((tw + 243.5) ** 2)
        gamma = 0.000660 * (1.0 + 0.00115 * tw) * P_hPa
        dgamma_dtw = 0.000660 * 0.00115 * P_hPa
        f = es_tw - gamma * (T - tw) - e
        f_prime = des_dtw + gamma - dgamma_dtw * (T - tw)
        tw = tw - f / f_prime
    return tw

era5_dir = r'DATA/climate_cache/era5_hourly'
target_districts = [
    ('bengaluru_rural_karnataka', 'Bengaluru Rural', 887.0),
    ('bengaluru_urban_karnataka', 'Bengaluru Urban', 889.0),
    ('pune_maharashtra', 'Pune', 568.0),
    ('ranga_reddy_telangana', 'Ranga Reddy', 566.0),
    ('indore_madhya_pradesh', 'Indore', 567.0)
]

results = []
for slug, name, exp_elev in target_districts:
    fn = os.path.join(era5_dir, f"{slug}.json.gz")
    with gzip.open(fn, 'rt', encoding='utf-8') as f:
        d = json.load(f)
    elev = float(d.get('elevation', exp_elev))
    p_stat = 1013.25 * ((1.0 - 2.25577e-5 * elev) ** 5.25588)
    
    hourly = d['hourly']
    temp = np.array(hourly['temperature_2m'])
    rh = np.array(hourly['relative_humidity_2m'])
    time_arr = pd.to_datetime(hourly['time'])
    
    tw_stull = stull_wetbulb(temp, rh)
    
    # Compute pressure-adjusted wet-bulb
    # To test vectorized Newton-Raphson:
    T = temp
    RH = rh
    e = (RH / 100.0) * sat_vap_pres(T)
    tw = stull_wetbulb(T, RH)
    for _ in range(4):
        es_tw = sat_vap_pres(tw)
        des_dtw = es_tw * (17.67 * 243.5) / ((tw + 243.5) ** 2)
        gamma = 0.000660 * (1.0 + 0.00115 * tw) * p_stat
        dgamma_dtw = 0.000660 * 0.00115 * p_stat
        f = es_tw - gamma * (T - tw) - e
        f_prime = des_dtw + gamma - dgamma_dtw * (T - tw)
        tw = tw - f / f_prime
    tw_pressure = tw
    
    diff_hourly = tw_pressure - tw_stull
    
    # Daily max comparison
    df_h = pd.DataFrame({'date': time_arr.date, 'tw_stull': tw_stull, 'tw_press': tw_pressure})
    df_daily = df_h.groupby('date').max()
    df_daily['year'] = pd.to_datetime(df_daily.index).year
    df_ann = df_daily.groupby('year').max()
    
    ann_diff = df_ann['tw_press'] - df_ann['tw_stull']
    
    results.append({
        'district': name,
        'elevation_m': elev,
        'station_pressure_hPa': round(p_stat, 1),
        'mean_hourly_diff_C': round(float(np.mean(diff_hourly)), 3),
        'max_hourly_diff_C': round(float(np.max(diff_hourly)), 3),
        'min_hourly_diff_C': round(float(np.min(diff_hourly)), 3),
        'mean_annual_max_stull_C': round(float(df_ann['tw_stull'].loc[1991:2020].mean()), 2),
        'mean_annual_max_press_C': round(float(df_ann['tw_press'].loc[1991:2020].mean()), 2),
        'mean_annual_max_diff_C': round(float(ann_diff.loc[1991:2020].mean()), 3)
    })

res_df = pd.DataFrame(results)
print(res_df.to_string())
