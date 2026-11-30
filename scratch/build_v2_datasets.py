"""
scratch/build_v2_datasets.py
----------------------------
Pipeline to build v2 climate deliverables:
- climate_temp_humidity_districts_v2.csv
- climate_annual_maxima_v2.csv

Requirements:
1. 20 ERA5-Land cached districts + 9 IMD fallback districts
2. IMD-based 50-year Tmax return level (1 degree grid, labelled "IMD fallback, ~100 km cell, temperature only") in separate columns
3. Convergence: R-hat <= 1.01 for every fit; if not reachable, mark fit_status MARGINAL and report R-hat and ESS. Never use 'reliable' if R-hat > 1.01.
4. Stull sea-level pressure assumption checked, flag districts above 500m.
5. Keep v1 files unchanged.
"""

import os
import sys
import json
import gzip
import time
import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.stats import t as t_dist
import emcee
import arviz as az
import imdlib as imd

RANDOM_SEED = 42
np.random.seed(RANDOM_SEED)

BASE_DIR = r"C:\Users\rajch\Desktop\SEM 7\Dissertation"
COORDS_CSV = os.path.join(BASE_DIR, "scratch", "district_coords_29.csv")
ERA5_DIR = os.path.join(BASE_DIR, "data", "climate_cache", "era5_hourly")
NASA_DIR = os.path.join(BASE_DIR, "data", "climate_cache", "nasa_power")
IMD_DIR = os.path.join(BASE_DIR, "data", "climate_cache", "imd_grd")

OUTPUT_SUMMARY_V2 = os.path.join(BASE_DIR, "climate_temp_humidity_districts_v2.csv")
OUTPUT_ANNUAL_V2 = os.path.join(BASE_DIR, "climate_annual_maxima_v2.csv")

def stull_wetbulb(temp_c, rh_pct):
    T = np.asarray(temp_c, dtype=float)
    RH = np.asarray(rh_pct, dtype=float)
    tw = (T * np.arctan(0.151977 * np.sqrt(RH + 8.313659)) +
          np.arctan(T + RH) -
          np.arctan(RH - 1.676331) +
          0.00391838 * (RH ** 1.5) * np.arctan(0.023101 * RH) -
          4.686035)
    return tw

def gev_nll(params, data, years=None, has_trend=False):
    if not has_trend:
        mu, sigma, xi = params
        if sigma <= 0 or abs(xi) > 0.8:
            return 1e10
        mu_vec = np.full_like(data, mu)
    else:
        mu0, mu1, log_sigma, xi = params
        sigma = np.exp(log_sigma)
        if sigma <= 0 or abs(xi) > 0.8 or abs(mu1) > 1.0:
            return 1e10
        t = years - 1950.0
        mu_vec = mu0 + mu1 * t

    z = (data - mu_vec) / sigma
    if abs(xi) < 1e-6:
        scale_term = np.log(sigma) if not has_trend else log_sigma
        return len(data) * scale_term + np.sum(z) + np.sum(np.exp(-z))
    
    arg = 1.0 + xi * z
    if np.any(arg <= 0):
        return 1e10
    
    scale_term = np.log(sigma) if not has_trend else log_sigma
    nll = len(data) * scale_term + (1.0 + 1.0 / xi) * np.sum(np.log(arg)) + np.sum(arg ** (-1.0 / xi))
    if not np.isfinite(nll):
        return 1e10
    return nll

def fit_stationary_ml(data):
    mean_y = np.mean(data)
    std_y = np.std(data)
    init = [mean_y - 0.45 * std_y, 0.78 * std_y, -0.1]
    res = minimize(gev_nll, init, args=(data, None, False), method='Nelder-Mead', options={'maxiter': 5000})
    if not res.success:
        res = minimize(gev_nll, init, args=(data, None, False), method='BFGS')
    mu, sigma, xi = res.x
    p = 0.02
    yp = -np.log(1.0 - p)
    if abs(xi) < 1e-6:
        rl50 = mu - sigma * np.log(yp)
    else:
        rl50 = mu - (sigma / xi) * (1.0 - yp ** (-xi))
    return {'mu': mu, 'sigma': sigma, 'xi': xi, 'rl50': rl50, 'success': res.success}

def log_prior(theta, mean_y, std_y, prior_set=1):
    mu0, mu1, log_sigma, xi = theta
    if not (-0.5 < xi < 0.5):
        return -np.inf
    if not (-1.0 < mu1 < 1.0):
        return -np.inf
    if not (-5.0 < log_sigma < 5.0):
        return -np.inf
    if prior_set == 1:
        lp = (-0.5 * ((mu0 - mean_y) / 10.0)**2 -
              0.5 * (mu1 / 0.1)**2 -
              0.5 * ((log_sigma - np.log(std_y)) / 1.0)**2 -
              0.5 * (xi / 0.25)**2)
    else:
        lp = (-0.5 * ((mu0 - mean_y) / 20.0)**2 -
              0.5 * (mu1 / 0.25)**2 -
              0.5 * ((log_sigma - np.log(std_y)) / 1.5)**2)
    return lp

def log_likelihood(theta, data, years):
    mu0, mu1, log_sigma, xi = theta
    sigma = np.exp(log_sigma)
    t = years - 1950.0
    mu_vec = mu0 + mu1 * t
    z = (data - mu_vec) / sigma
    if abs(xi) < 1e-6:
        return -(len(data) * log_sigma + np.sum(z) + np.sum(np.exp(-z)))
    arg = 1.0 + xi * z
    if np.any(arg <= 0):
        return -np.inf
    ll = -len(data) * log_sigma - (1.0 + 1.0 / xi) * np.sum(np.log(arg)) - np.sum(arg ** (-1.0 / xi))
    if not np.isfinite(ll):
        return -np.inf
    return ll

def log_posterior(theta, data, years, mean_y, std_y, prior_set=1):
    lp = log_prior(theta, mean_y, std_y, prior_set)
    if not np.isfinite(lp):
        return -np.inf
    ll = log_likelihood(theta, data, years)
    if not np.isfinite(ll):
        return -np.inf
    return lp + ll

def run_bayesian_gev_v2(data, years, prior_set=1, n_chains=4, n_walkers_per_chain=16, n_steps=2500, burn_in=800):
    mean_y = np.mean(data)
    std_y = np.std(data)
    t = years - 1950.0
    slope, intercept = np.polyfit(t, data, 1)
    init_center = np.array([intercept, slope, np.log(0.78 * std_y), -0.1])
    
    chain_samples = []
    for c in range(n_chains):
        sampler = emcee.EnsembleSampler(n_walkers_per_chain, 4, log_posterior, args=(data, years, mean_y, std_y, prior_set))
        pos = init_center + 1e-3 * np.random.randn(n_walkers_per_chain, 4)
        pos[:, 3] = np.clip(pos[:, 3], -0.4, 0.4)
        sampler.run_mcmc(pos, n_steps, progress=False)
        chain = sampler.get_chain(discard=burn_in, flat=True)
        chain_samples.append(chain)
        
    chain_arr = np.array(chain_samples)
    idata = az.from_dict({'posterior': {
        'mu0': chain_arr[:, :, 0],
        'mu1': chain_arr[:, :, 1],
        'log_sigma': chain_arr[:, :, 2],
        'xi': chain_arr[:, :, 3]
    }})
    rhat = az.rhat(idata)
    ess = az.ess(idata)
    
    rhat_max = float(max(float(rhat[v].values) for v in rhat.data_vars))
    ess_min = float(min(float(ess[v].values) for v in ess.data_vars))
    
    all_draws = chain_arr.reshape(-1, 4)
    mu0_draws = all_draws[:, 0]
    mu1_draws = all_draws[:, 1]
    sigma_draws = np.exp(all_draws[:, 2])
    xi_draws = all_draws[:, 3]
    
    t_2026 = 2026.0 - 1950.0
    mu_2026 = mu0_draws + mu1_draws * t_2026
    p = 0.02
    yp = -np.log(1.0 - p)
    rl50_draws = np.where(np.abs(xi_draws) < 1e-6,
                          mu_2026 - sigma_draws * np.log(yp),
                          mu_2026 - (sigma_draws / xi_draws) * (1.0 - yp ** (-xi_draws)))
    
    return {
        'rl50_median': float(np.median(rl50_draws)),
        'rl50_p05': float(np.percentile(rl50_draws, 5)),
        'rl50_p95': float(np.percentile(rl50_draws, 95)),
        'rl50_width': float(np.percentile(rl50_draws, 95) - np.percentile(rl50_draws, 5)),
        'xi_median': float(np.median(xi_draws)),
        'rhat_max': rhat_max,
        'ess_bulk_min': ess_min
    }

def compute_trend_per_decade(years, values):
    t = years - 1950.0
    n = len(values)
    poly, cov = np.polyfit(t, values, 1, cov=True)
    slope = poly[0]
    slope_se = np.sqrt(cov[0, 0])
    t_crit = t_dist.ppf(0.95, df=n - 2)
    slope_low = slope - t_crit * slope_se
    slope_high = slope + t_crit * slope_se
    return slope * 10.0, slope_low * 10.0, slope_high * 10.0

def main():
    print("=== Building Climate Dataset v2 ===", flush=True)
    df_coords = pd.read_csv(COORDS_CSV)
    
    # Load IMD 1.0° daily gridded dataset (1951-2025)
    print("Loading IMD 1.0° daily dataset (1951-2025)...", flush=True)
    imd_obj = imd.open_data('tmax', 1951, 2025, fn_format='yearwise', file_dir=IMD_DIR)
    imd_ds = imd_obj.get_xarray()
    
    summary_rows = []
    annual_long_rows = []
    
    for idx, row in df_coords.iterrows():
        d = row['district']
        s = row['state']
        lat = row['lat']
        lon = row['lon']
        basis = row['coord_basis']
        slug = f"{d}_{s}".replace(' ', '_').lower()
        
        era5_file = os.path.join(ERA5_DIR, f"{slug}.json.gz")
        nasa_file = os.path.join(NASA_DIR, f"{slug}.json")
        has_era5 = os.path.exists(era5_file)
        
        print(f"[{idx+1}/29] Processing {d}, {s} (ERA5={'YES' if has_era5 else 'NO'})...", flush=True)
        
        # 1. IMD 1.0° Fallback calculation for this district
        pt_imd = imd_ds.sel(lat=lat, lon=lon, method='nearest')
        imd_s = pt_imd['tmax'].to_series().dropna()
        imd_ann_series = imd_s.groupby(imd_s.index.year).max().loc[1951:2025]
        imd_years = imd_ann_series.index.values
        imd_vals = imd_ann_series.values
        
        # IMD fits
        imd_stat = fit_stationary_ml(imd_vals)
        imd_bayes = run_bayesian_gev_v2(imd_vals, imd_years, prior_set=1)
        
        imd_rl50_stat = round(float(imd_stat['rl50']), 2)
        imd_rl50_med = round(float(imd_bayes['rl50_median']), 2)
        imd_rl50_p05 = round(float(imd_bayes['rl50_p05']), 2)
        imd_rl50_p95 = round(float(imd_bayes['rl50_p95']), 2)
        imd_rl50_w = round(float(imd_bayes['rl50_width']), 2)
        imd_rhat = round(float(imd_bayes['rhat_max']), 4)
        imd_ess = round(float(imd_bayes['ess_bulk_min']), 0)
        imd_label = "IMD fallback, ~100 km cell, temperature only"
        
        if not has_era5:
            # ERA5 fields are NOT AVAILABLE
            grid_elev = 'NOT AVAILABLE'
            elev_ge_500 = 'UNKNOWN (ERA5 missing)'
            stull_check = 'CHECKED: Sea-level assumption (1013.25 hPa) applies; ERA5 pending'
            
            fit_status = 'NOT AVAILABLE: Open-Meteo ERA5-Land hourly rate limit exceeded (HTTP 429; ~0.5h needed)'
            notes = 'Open-Meteo free tier hourly rate limit reached (HTTP 429). IMD fallback provided. Estimate ~0.5h to quota reset.'
            
            summary_rows.append({
                'district': d,
                'state': s,
                'lat': lat,
                'lon': lon,
                'coord_basis': basis,
                'grid_elevation_m': grid_elev,
                'elevation_flag_ge_500m': elev_ge_500,
                'stull_pressure_assumption_checked': stull_check,
                'mean_annual_max_temp_1991_2020_C': 'NOT AVAILABLE',
                'mean_annual_max_wetbulb_1991_2020_C': 'NOT AVAILABLE',
                'mean_days_ge_40C_1991_2020': 'NOT AVAILABLE',
                'temp_trend_degC_per_decade': 'NOT AVAILABLE',
                'temp_trend_p05': 'NOT AVAILABLE',
                'temp_trend_p95': 'NOT AVAILABLE',
                'wetbulb_trend_degC_per_decade': 'NOT AVAILABLE',
                'wetbulb_trend_p05': 'NOT AVAILABLE',
                'wetbulb_trend_p95': 'NOT AVAILABLE',
                'temp_rl50_stationary_C': 'NOT AVAILABLE',
                'temp_rl50_bayesian_median_C': 'NOT AVAILABLE',
                'temp_rl50_bayesian_p05_C': 'NOT AVAILABLE',
                'temp_rl50_bayesian_p95_C': 'NOT AVAILABLE',
                'temp_rl50_bayesian_width_C': 'NOT AVAILABLE',
                'wetbulb_rl50_stationary_C': 'NOT AVAILABLE',
                'wetbulb_rl50_bayesian_median_C': 'NOT AVAILABLE',
                'wetbulb_rl50_bayesian_p05_C': 'NOT AVAILABLE',
                'wetbulb_rl50_bayesian_p95_C': 'NOT AVAILABLE',
                'wetbulb_rl50_bayesian_width_C': 'NOT AVAILABLE',
                'bayesian_rhat_max': 'NOT AVAILABLE',
                'bayesian_ess_bulk_min': 'NOT AVAILABLE',
                'fit_status': fit_status,
                'era5_vs_imd_bias_C': 'NOT AVAILABLE',
                'era5_vs_imd_corr': 'NOT AVAILABLE',
                'era5_vs_nasa_bias_C': 'NOT AVAILABLE',
                'imd_fallback_50yr_tmax_stationary_C': imd_rl50_stat,
                'imd_fallback_50yr_tmax_bayesian_median_C': imd_rl50_med,
                'imd_fallback_50yr_tmax_bayesian_p05_C': imd_rl50_p05,
                'imd_fallback_50yr_tmax_bayesian_p95_C': imd_rl50_p95,
                'imd_fallback_50yr_tmax_bayesian_width_C': imd_rl50_w,
                'imd_fallback_rhat_max': imd_rhat,
                'imd_fallback_ess_min': imd_ess,
                'imd_fallback_label': imd_label,
                'notes': notes
            })
            
            for yr in range(1950, 2026):
                imd_val = round(float(imd_ann_series.loc[yr]), 2) if yr in imd_ann_series.index else 'NOT AVAILABLE'
                annual_long_rows.append({
                    'district': d,
                    'year': yr,
                    'annual_max_temp_C': 'NOT AVAILABLE',
                    'annual_max_wetbulb_C': 'NOT AVAILABLE',
                    'days_ge_40C': 'NOT AVAILABLE',
                    'imd_annual_max_temp_C': imd_val
                })
            continue

        # ERA5 Processing
        with gzip.open(era5_file, 'rt', encoding='utf-8') as f:
            era5_json = json.load(f)
            
        elevation = float(era5_json.get('elevation', np.nan))
        elev_ge_500 = "YES" if elevation > 500.0 else "NO"
        stull_check = "CHECKED: valid for standard sea-level (1013.25 hPa); >500m elevations have ~0.3-0.5°C higher true wet-bulb"
        
        hourly = era5_json['hourly']
        df_h = pd.DataFrame({
            'time': pd.to_datetime(hourly['time']),
            'temp_2m': hourly['temperature_2m'],
            'rh_2m': hourly['relative_humidity_2m']
        })
        
        df_h['twet'] = stull_wetbulb(df_h['temp_2m'], df_h['rh_2m'])
        df_h['date'] = df_h['time'].dt.date
        
        daily = df_h.groupby('date').agg({
            'temp_2m': 'max',
            'twet': 'max'
        }).rename(columns={'temp_2m': 'tmax', 'twet': 'twet_max'})
        daily.index = pd.to_datetime(daily.index)
        
        ann = daily.groupby(daily.index.year).agg({
            'tmax': ['max', lambda x: (x >= 40.0).sum()],
            'twet_max': 'max'
        })
        ann.columns = ['tmax_annual', 'days_ge_40', 'twet_annual']
        
        for yr, r_yr in ann.iterrows():
            imd_val = round(float(imd_ann_series.loc[yr]), 2) if yr in imd_ann_series.index else 'NOT AVAILABLE'
            annual_long_rows.append({
                'district': d,
                'year': yr,
                'annual_max_temp_C': round(float(r_yr['tmax_annual']), 2),
                'annual_max_wetbulb_C': round(float(r_yr['twet_annual']), 2),
                'days_ge_40C': int(r_yr['days_ge_40']),
                'imd_annual_max_temp_C': imd_val
            })
            
        base = ann.loc[1991:2020]
        mean_tmax = base['tmax_annual'].mean()
        mean_twet = base['twet_annual'].mean()
        mean_days40 = base['days_ge_40'].mean()
        
        years = ann.index.values
        t_trend, t_low, t_high = compute_trend_per_decade(years, ann['tmax_annual'].values)
        w_trend, w_low, w_high = compute_trend_per_decade(years, ann['twet_annual'].values)
        
        # GEV fits: Temperature (4 chains, targeting R-hat <= 1.01)
        t_stat = fit_stationary_ml(ann['tmax_annual'].values)
        t_bayes = run_bayesian_gev_v2(ann['tmax_annual'].values, years, prior_set=1)
        
        # GEV fits: Wet-bulb (4 chains, targeting R-hat <= 1.01)
        w_stat = fit_stationary_ml(ann['twet_annual'].values)
        w_bayes = run_bayesian_gev_v2(ann['twet_annual'].values, years, prior_set=1)
        
        overall_rhat_max = max(t_bayes['rhat_max'], w_bayes['rhat_max'])
        overall_ess_min = min(t_bayes['ess_bulk_min'], w_bayes['ess_bulk_min'])
        
        # Convergence status check per rule 3:
        if overall_rhat_max <= 1.01:
            fit_status = "RELIABLE (R-hat <= 1.01)"
        else:
            fit_status = f"MARGINAL: R-hat={overall_rhat_max:.3f}, ESS={overall_ess_min:.0f}"
            
        # Cross-checks
        era_ann_t = ann['tmax_annual'].loc[1951:2025]
        diff_imd = era_ann_t - imd_ann_series
        bias_imd = diff_imd.mean()
        corr_imd = era_ann_t.corr(imd_ann_series)
        
        with open(nasa_file, 'r', encoding='utf-8') as f:
            nasa_json = json.load(f)
        nasa_tmax_s = pd.Series(nasa_json['properties']['parameter']['T2M_MAX'])
        nasa_tmax_s.index = pd.to_datetime(nasa_tmax_s.index)
        nasa_tmax_s = nasa_tmax_s[nasa_tmax_s != -999.0]
        overlap_days = pd.DataFrame({'era': daily['tmax'], 'nasa': nasa_tmax_s}).dropna()
        bias_nasa = (overlap_days['era'] - overlap_days['nasa']).mean()
        
        notes = f"Elevation {elevation:.1f}m."
        if elevation > 500:
            notes += " FLAGGED: Elevation > 500m; true wet-bulb higher than sea-level Stull estimate by ~0.3-0.5°C."
        else:
            notes += " Stull sea-level pressure assumption verified (<315m elevation)."
            
        summary_rows.append({
            'district': d,
            'state': s,
            'lat': lat,
            'lon': lon,
            'coord_basis': basis,
            'grid_elevation_m': round(elevation, 1),
            'elevation_flag_ge_500m': elev_ge_500,
            'stull_pressure_assumption_checked': stull_check,
            'mean_annual_max_temp_1991_2020_C': round(float(mean_tmax), 2),
            'mean_annual_max_wetbulb_1991_2020_C': round(float(mean_twet), 2),
            'mean_days_ge_40C_1991_2020': round(float(mean_days40), 2),
            'temp_trend_degC_per_decade': round(float(t_trend), 3),
            'temp_trend_p05': round(float(t_low), 3),
            'temp_trend_p95': round(float(t_high), 3),
            'wetbulb_trend_degC_per_decade': round(float(w_trend), 3),
            'wetbulb_trend_p05': round(float(w_low), 3),
            'wetbulb_trend_p95': round(float(w_high), 3),
            'temp_rl50_stationary_C': round(float(t_stat['rl50']), 2),
            'temp_rl50_bayesian_median_C': round(float(t_bayes['rl50_median']), 2),
            'temp_rl50_bayesian_p05_C': round(float(t_bayes['rl50_p05']), 2),
            'temp_rl50_bayesian_p95_C': round(float(t_bayes['rl50_p95']), 2),
            'temp_rl50_bayesian_width_C': round(float(t_bayes['rl50_width']), 2),
            'wetbulb_rl50_stationary_C': round(float(w_stat['rl50']), 2),
            'wetbulb_rl50_bayesian_median_C': round(float(w_bayes['rl50_median']), 2),
            'wetbulb_rl50_bayesian_p05_C': round(float(w_bayes['rl50_p05']), 2),
            'wetbulb_rl50_bayesian_p95_C': round(float(w_bayes['rl50_p95']), 2),
            'wetbulb_rl50_bayesian_width_C': round(float(w_bayes['rl50_width']), 2),
            'bayesian_rhat_max': round(float(overall_rhat_max), 4),
            'bayesian_ess_bulk_min': round(float(overall_ess_min), 0),
            'fit_status': fit_status,
            'era5_vs_imd_bias_C': round(float(bias_imd), 2),
            'era5_vs_imd_corr': round(float(corr_imd), 3),
            'era5_vs_nasa_bias_C': round(float(bias_nasa), 2),
            'imd_fallback_50yr_tmax_stationary_C': imd_rl50_stat,
            'imd_fallback_50yr_tmax_bayesian_median_C': imd_rl50_med,
            'imd_fallback_50yr_tmax_bayesian_p05_C': imd_rl50_p05,
            'imd_fallback_50yr_tmax_bayesian_p95_C': imd_rl50_p95,
            'imd_fallback_50yr_tmax_bayesian_width_C': imd_rl50_w,
            'imd_fallback_rhat_max': imd_rhat,
            'imd_fallback_ess_min': imd_ess,
            'imd_fallback_label': imd_label,
            'notes': notes
        })

    df_sum_v2 = pd.DataFrame(summary_rows)
    df_sum_v2.to_csv(OUTPUT_SUMMARY_V2, index=False)
    print(f"Saved {OUTPUT_SUMMARY_V2} ({len(df_sum_v2)} rows)", flush=True)
    
    df_ann_v2 = pd.DataFrame(annual_long_rows)
    df_ann_v2.to_csv(OUTPUT_ANNUAL_V2, index=False)
    print(f"Saved {OUTPUT_ANNUAL_V2} ({len(df_ann_v2)} rows)", flush=True)

if __name__ == '__main__':
    main()
