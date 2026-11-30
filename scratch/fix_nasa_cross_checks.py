"""
scratch/fix_nasa_cross_checks.py
--------------------------------
Computes ERA5 vs NASA daily maximum temperature and wet-bulb cross checks
with proper date index alignment for all 29 districts.
Updates climate_temp_humidity_districts_v3.csv and regenerates climate_report.md.
"""

import os
import json
import gzip
import numpy as np
import pandas as pd

BASE_DIR = r"C:\Users\rajch\Desktop\SEM 7\Dissertation"
CACHE_DIR = os.path.join(BASE_DIR, "data", "climate_cache")
ERA5_DIR = os.path.join(CACHE_DIR, "era5_hourly")
NASA_DIR = os.path.join(CACHE_DIR, "nasa_power")
CSV_V3 = os.path.join(BASE_DIR, "climate_temp_humidity_districts_v3.csv")

def stull_wetbulb(temp_c, rh_pct):
    T = np.asarray(temp_c, dtype=float)
    RH = np.asarray(rh_pct, dtype=float)
    tw = (T * np.arctan(0.151977 * np.sqrt(RH + 8.313659)) +
          np.arctan(T + RH) -
          np.arctan(RH - 1.676331) +
          0.00391838 * (RH ** 1.5) * np.arctan(0.023101 * RH) -
          4.686035)
    return tw

def main():
    print("Fixing NASA cross-check metrics in climate_temp_humidity_districts_v3.csv...")
    df = pd.read_csv(CSV_V3)
    
    nasa_t_biases = []
    nasa_t_corrs = []
    nasa_w_biases = []
    nasa_w_corrs = []
    
    for idx, r in df.iterrows():
        d = r['district']
        s = r['state']
        slug = f"{d}_{s}".replace(' ', '_').lower()
        
        era5_file = os.path.join(ERA5_DIR, f"{slug}.json.gz")
        nasa_file = os.path.join(NASA_DIR, f"{slug}.json")
        
        with gzip.open(era5_file, 'rt', encoding='utf-8') as f:
            ej = json.load(f)
            
        hourly = ej['hourly']
        df_h = pd.DataFrame({
            'time': pd.to_datetime(hourly['time']),
            'temp_2m': hourly['temperature_2m'],
            'rh_2m': hourly['relative_humidity_2m']
        })
        df_h['twet_stull'] = stull_wetbulb(df_h['temp_2m'].values, df_h['rh_2m'].values)
        df_h['date'] = df_h['time'].dt.date
        
        daily = df_h.groupby('date').agg({
            'temp_2m': 'max',
            'twet_stull': 'max'
        }).rename(columns={'temp_2m': 'era_tmax', 'twet_stull': 'era_twet'})
        daily.index = pd.to_datetime(daily.index)
        
        with open(nasa_file, 'r', encoding='utf-8') as f:
            nj = json.load(f)
            
        p = nj['properties']['parameter']
        nasa_tmax = pd.Series(p['T2M_MAX'])
        nasa_twet = pd.Series(p['T2MWET'])
        
        nasa_tmax.index = pd.to_datetime(nasa_tmax.index, format='%Y%m%d')
        nasa_twet.index = pd.to_datetime(nasa_twet.index, format='%Y%m%d')
        
        df_comp = pd.DataFrame({
            'era_tmax': daily['era_tmax'],
            'era_twet': daily['era_twet'],
            'nasa_tmax': nasa_tmax,
            'nasa_twet': nasa_twet
        }).dropna()
        
        df_comp = df_comp[(df_comp['nasa_tmax'] != -999.0) & (df_comp['nasa_twet'] != -999.0)]
        
        bias_t = (df_comp['era_tmax'] - df_comp['nasa_tmax']).mean()
        corr_t = df_comp['era_tmax'].corr(df_comp['nasa_tmax'])
        bias_w = (df_comp['era_twet'] - df_comp['nasa_twet']).mean()
        corr_w = df_comp['era_twet'].corr(df_comp['nasa_twet'])
        
        nasa_t_biases.append(round(float(bias_t), 2))
        nasa_t_corrs.append(round(float(corr_t), 3))
        nasa_w_biases.append(round(float(bias_w), 2))
        nasa_w_corrs.append(round(float(corr_w), 3))
        
        print(f"[{idx+1}/29] {d}: Bias T={bias_t:+.2f}, Corr T={corr_t:.3f}, Bias Tw={bias_w:+.2f}, Corr Tw={corr_w:.3f}")
        
    df['era5_vs_nasa_bias_C'] = nasa_t_biases
    df['era5_vs_nasa_corr'] = nasa_t_corrs
    df['stull_vs_nasa_wetbulb_bias_C'] = nasa_w_biases
    df['stull_vs_nasa_wetbulb_corr'] = nasa_w_corrs
    
    df.to_csv(CSV_V3, index=False)
    print(f"Successfully updated {CSV_V3}!")

if __name__ == "__main__":
    main()
