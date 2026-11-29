"""
scripts/climate_pull_and_fit.py
--------------------------------
Regional Climate Context Analysis for 29 Data-Centre Hosting Districts in India.
Phase 1: ERA5-Land hourly historical climate data, psychrometric wet-bulb derivation,
cross-validation with IMD 1.0° daily gridded data and NASA POWER MERRA-2 daily data,
and Extreme Value Analysis (GEV: Stationary ML, Non-Stationary Trend ML, and Bayesian MCMC).

Outputs:
- climate_temp_humidity_districts_v1.csv (29 rows)
- climate_annual_maxima_v1.csv (29 x 76 = 2,204 rows)

Authors: Climate Context Research Pipeline
License: MIT / CC BY 4.0 Attributions
"""

import os
import sys
import json
import gzip
import time
import urllib.request
import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.stats import t as t_dist
import emcee
import arviz as az
from shapely.geometry import shape

# Set reproducible random seed
RANDOM_SEED = 42
np.random.seed(RANDOM_SEED)

# ---------------------------------------------------------
# CONSTANTS & FILE PATHS
# ---------------------------------------------------------
BASE_DIR = r"C:\Users\rajch\Desktop\SEM 7\Dissertation"
SCRATCH_DIR = os.path.join(BASE_DIR, "scratch")
CACHE_DIR = os.path.join(BASE_DIR, "data", "climate_cache")
ERA5_CACHE = os.path.join(CACHE_DIR, "era5_hourly")
NASA_CACHE = os.path.join(CACHE_DIR, "nasa_power")
IMD_CACHE = os.path.join(CACHE_DIR, "imd_grd")

DISTRICTS_CSV = os.path.join(BASE_DIR, "district_energy_matching_v3.csv")
DC_JSON = os.path.join(BASE_DIR, "DASHBOARD", "data_centres.json")
GEOJSON_PATH = os.path.join(BASE_DIR, "DASHBOARD", "india_districts.geojson")

OUTPUT_SUMMARY_CSV = os.path.join(BASE_DIR, "climate_temp_humidity_districts_v1.csv")
OUTPUT_ANNUAL_CSV = os.path.join(BASE_DIR, "climate_annual_maxima_v1.csv")

os.makedirs(ERA5_CACHE, exist_ok=True)
os.makedirs(NASA_CACHE, exist_ok=True)
os.makedirs(IMD_CACHE, exist_ok=True)

# ---------------------------------------------------------
# 1. COORDINATE EXTRACTION PIPELINE
# ---------------------------------------------------------
def get_district_coordinates():
    """
    Extracts coordinates for the 29 hosting districts:
    - Facility centroid if verified coordinate exists at Locality/Plot precision (<= 5 km).
    - Otherwise district polygon centroid from india_districts.geojson.
    """
    dist_df = pd.read_csv(DISTRICTS_CSV)
    
    with open(DC_JSON, 'r', encoding='utf-8') as f:
        dcs = json.load(f)
        
    with open(GEOJSON_PATH, 'r', encoding='utf-8') as f:
        geojson = json.load(f)
        
    geo_centroids = {}
    for feat in geojson['features']:
        props = feat.get('properties', {})
        d_name = (props.get('district') or '').strip().lower()
        s_name = (props.get('state') or '').strip().lower()
        geom = shape(feat['geometry'])
        c = geom.centroid
        geo_centroids[(d_name, s_name)] = (c.y, c.x) # lat, lon

    records = []
    for _, r in dist_df.iterrows():
        d = r['district'].strip()
        s = r['state'].strip()
        
        matching = [dc for dc in dcs if dc.get('district', '').strip().lower() == d.lower() and
                    dc.get('state', '').strip().lower() == s.lower()]
        verified = [dc for dc in matching if dc.get('has_verified_coordinate') and dc.get('latitude') is not None]
        
        if len(verified) > 0:
            mean_lat = sum(dc['latitude'] for dc in verified) / len(verified)
            mean_lon = sum(dc['longitude'] for dc in verified) / len(verified)
            records.append({
                'district': d,
                'state': s,
                'lat': round(mean_lat, 6),
                'lon': round(mean_lon, 6),
                'coord_basis': 'facility_centroid',
                'facility_count': len(verified)
            })
        else:
            match = geo_centroids.get((d.lower(), s.lower()))
            if not match:
                cands = [v for k, v in geo_centroids.items() if k[0] == d.lower()]
                if cands:
                    match = cands[0]
            records.append({
                'district': d,
                'state': s,
                'lat': round(match[0], 6),
                'lon': round(match[1], 6),
                'coord_basis': 'district_centroid',
                'facility_count': 0
            })
    return pd.DataFrame(records)

# ---------------------------------------------------------
# 2. STULL (2011) WET-BULB TEMPERATURE FORMULA
# ---------------------------------------------------------
def stull_wetbulb(temp_c, rh_pct):
    """
    Computes wet-bulb temperature (°C) using the empirical Stull (2011) formula.
    Valid range: -20°C to 50°C, 5% to 99% RH at standard sea-level pressure (1013.25 hPa).
    Note: Stull formula uses radians for trigonometric terms.
    """
    T = np.asarray(temp_c, dtype=float)
    RH = np.asarray(rh_pct, dtype=float)
    tw = (T * np.arctan(0.151977 * np.sqrt(RH + 8.313659)) +
          np.arctan(T + RH) -
          np.arctan(RH - 1.676331) +
          0.00391838 * (RH ** 1.5) * np.arctan(0.023101 * RH) -
          4.686035)
    return tw

# ---------------------------------------------------------
# 3. GEV LIKELIHOOD & ESTIMATION MODULES
# ---------------------------------------------------------
def gev_nll(params, data, years=None, has_trend=False):
    """
    Negative log-likelihood for GEV distribution under Coles (2001) convention:
    xi > 0: Frechet (heavy tailed)
    xi < 0: Weibull (bounded upper tail)
    xi = 0: Gumbel
    """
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
    """Fits stationary GEV via maximum likelihood."""
    mean_y = np.mean(data)
    std_y = np.std(data)
    init = [mean_y - 0.45 * std_y, 0.78 * std_y, -0.1]
    res = minimize(gev_nll, init, args=(data, None, False), method='Nelder-Mead', options={'maxiter': 5000})
    if not res.success:
        res = minimize(gev_nll, init, args=(data, None, False), method='BFGS')
    mu, sigma, xi = res.x
    p = 0.02 # 50-year return period
    yp = -np.log(1.0 - p)
    if abs(xi) < 1e-6:
        rl50 = mu - sigma * np.log(yp)
    else:
        rl50 = mu - (sigma / xi) * (1.0 - yp ** (-xi))
    return {'mu': mu, 'sigma': sigma, 'xi': xi, 'rl50': rl50, 'success': res.success}

def fit_trend_ml(data, years):
    """Fits non-stationary GEV with location parameter linear in year via ML."""
    mean_y = np.mean(data)
    std_y = np.std(data)
    t = years - 1950.0
    slope, intercept = np.polyfit(t, data, 1)
    init = [intercept, slope, np.log(0.78 * std_y), -0.1]
    res = minimize(gev_nll, init, args=(data, years, True), method='Nelder-Mead', options={'maxiter': 10000})
    mu0, mu1, log_sigma, xi = res.x
    sigma = np.exp(log_sigma)
    mu_2026 = mu0 + mu1 * (2026.0 - 1950.0)
    p = 0.02
    yp = -np.log(1.0 - p)
    if abs(xi) < 1e-6:
        rl50_2026 = mu_2026 - sigma * np.log(yp)
    else:
        rl50_2026 = mu_2026 - (sigma / xi) * (1.0 - yp ** (-xi))
    return {'mu0': mu0, 'mu1': mu1, 'sigma': sigma, 'xi': xi, 'rl50_2026': rl50_2026, 'success': res.success}

def log_prior(theta, mean_y, std_y, prior_set=1):
    mu0, mu1, log_sigma, xi = theta
    if not (-0.5 < xi < 0.5):
        return -np.inf
    if not (-1.0 < mu1 < 1.0):
        return -np.inf
    if not (-5.0 < log_sigma < 5.0):
        return -np.inf
    if prior_set == 1:
        # Default weakly informative: mu0 ~ N(mean, 10^2), mu1 ~ N(0, 0.1^2), log_sigma ~ N(ln(s), 1), xi ~ N(0, 0.25^2)
        lp = (-0.5 * ((mu0 - mean_y) / 10.0)**2 -
              0.5 * (mu1 / 0.1)**2 -
              0.5 * ((log_sigma - np.log(std_y)) / 1.0)**2 -
              0.5 * (xi / 0.25)**2)
    else:
        # Sensitivity wider prior set: mu0 ~ N(mean, 20^2), mu1 ~ N(0, 0.25^2), log_sigma ~ N(ln(s), 1.5), xi ~ Uniform(-0.5, 0.5)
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

def run_bayesian_gev(data, years, prior_set=1, n_walkers=32, n_steps=1500, burn_in=500):
    """
    Fits non-stationary trend GEV using MCMC ensemble sampling (emcee).
    Returns posterior summary, 50-year return levels (2026, 2050), R-hat, and ESS.
    """
    mean_y = np.mean(data)
    std_y = np.std(data)
    t = years - 1950.0
    slope, intercept = np.polyfit(t, data, 1)
    init_center = np.array([intercept, slope, np.log(0.78 * std_y), -0.1])
    ndim = 4
    pos = init_center + 1e-3 * np.random.randn(n_walkers, ndim)
    pos[:, 3] = np.clip(pos[:, 3], -0.4, 0.4)
    sampler = emcee.EnsembleSampler(n_walkers, ndim, log_posterior, args=(data, years, mean_y, std_y, prior_set))
    sampler.run_mcmc(pos, n_steps, progress=False)
    
    chain = sampler.get_chain(discard=burn_in)
    chain_t = np.transpose(chain, (1, 0, 2))
    posterior_dict = {
        'mu0': chain_t[:, :, 0],
        'mu1': chain_t[:, :, 1],
        'log_sigma': chain_t[:, :, 2],
        'xi': chain_t[:, :, 3]
    }
    idata = az.from_dict({'posterior': posterior_dict})
    rhat = az.rhat(idata)
    ess = az.ess(idata)
    
    samples = sampler.get_chain(discard=burn_in, flat=True)
    mu0_draws = samples[:, 0]
    mu1_draws = samples[:, 1]
    sigma_draws = np.exp(samples[:, 2])
    xi_draws = samples[:, 3]
    
    t_2026 = 2026.0 - 1950.0
    mu_2026 = mu0_draws + mu1_draws * t_2026
    p = 0.02
    yp = -np.log(1.0 - p)
    rl50_draws = np.where(np.abs(xi_draws) < 1e-6,
                          mu_2026 - sigma_draws * np.log(yp),
                          mu_2026 - (sigma_draws / xi_draws) * (1.0 - yp ** (-xi_draws)))
    
    t_2050 = 2050.0 - 1950.0
    mu_2050 = mu0_draws + mu1_draws * t_2050
    rl50_2050_draws = np.where(np.abs(xi_draws) < 1e-6,
                               mu_2050 - sigma_draws * np.log(yp),
                               mu_2050 - (sigma_draws / xi_draws) * (1.0 - yp ** (-xi_draws)))
    
    res = {
        'rl50_median': float(np.median(rl50_draws)),
        'rl50_p05': float(np.percentile(rl50_draws, 5)),
        'rl50_p95': float(np.percentile(rl50_draws, 95)),
        'rl50_width': float(np.percentile(rl50_draws, 95) - np.percentile(rl50_draws, 5)),
        'rl50_2050_median': float(np.median(rl50_2050_draws)),
        'rl50_2050_p05': float(np.percentile(rl50_2050_draws, 5)),
        'rl50_2050_p95': float(np.percentile(rl50_2050_draws, 95)),
        'xi_median': float(np.median(xi_draws)),
        'xi_mean': float(np.mean(xi_draws)),
        'rhat_max': float(max(float(rhat[v].values) for v in rhat.data_vars)),
        'ess_bulk_min': float(min(float(ess[v].values) for v in ess.data_vars)),
        'prior_set': prior_set
    }
    return res

def compute_trend_per_decade(years, values):
    """Calculates linear trend (°C/decade) and two-sided 90% confidence interval."""
    t = years - 1950.0
    n = len(values)
    poly, cov = np.polyfit(t, values, 1, cov=True)
    slope = poly[0]
    slope_se = np.sqrt(cov[0, 0])
    t_crit = t_dist.ppf(0.95, df=n - 2)
    slope_low = slope - t_crit * slope_se
    slope_high = slope + t_crit * slope_se
    return slope * 10.0, slope_low * 10.0, slope_high * 10.0

# ---------------------------------------------------------
# 4. MAIN ORCHESTRATION PIPELINE
# ---------------------------------------------------------
def main():
    print("=== Regional Climate Context Pipeline (Phase 1) ===")
    
    # 1. District Coordinates
    coords_df = get_district_coordinates()
    print(f"Loaded {len(coords_df)} districts.")
    
    # 2. Load IMD 1.0° Gridded Tmax (1951-2025)
    import imdlib as imd
    print("Loading IMD 1.0° daily gridded dataset (1951-2025)...")
    imd_obj = imd.open_data('tmax', 1951, 2025, fn_format='yearwise', file_dir=IMD_CACHE)
    imd_ds = imd_obj.get_xarray()
    
    summary_rows = []
    annual_long_rows = []
    
    for idx, row in coords_df.iterrows():
        d = row['district']
        s = row['state']
        lat = row['lat']
        lon = row['lon']
        basis = row['coord_basis']
        slug = f"{d}_{s}".replace(' ', '_').lower()
        
        era5_file = os.path.join(ERA5_CACHE, f"{slug}.json.gz")
        nasa_file = os.path.join(NASA_CACHE, f"{slug}.json")
        
        if not os.path.exists(era5_file):
            print(f"[{idx+1}/29] {d}, {s}: ERA5-Land cached file not found (Open-Meteo HTTP 429 quota)")
            summary_rows.append({
                'district': d,
                'state': s,
                'lat': lat,
                'lon': lon,
                'coord_basis': basis,
                'grid_elevation_m': 'NOT AVAILABLE',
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
                'fit_status': 'NOT AVAILABLE: Open-Meteo ERA5-Land hourly rate limit exceeded (HTTP 429)',
                'era5_vs_imd_bias_C': 'NOT AVAILABLE',
                'era5_vs_imd_corr': 'NOT AVAILABLE',
                'era5_vs_nasa_bias_C': 'NOT AVAILABLE',
                'notes': 'Open-Meteo free tier hourly rate limit reached (HTTP 429). IMD and NASA POWER data cached.'
            })
            for yr in range(1950, 2026):
                annual_long_rows.append({
                    'district': d,
                    'year': yr,
                    'annual_max_temp_C': 'NOT AVAILABLE',
                    'annual_max_wetbulb_C': 'NOT AVAILABLE',
                    'days_ge_40C': 'NOT AVAILABLE'
                })
            continue

        print(f"[{idx+1}/29] Processing {d}, {s}...")
        with gzip.open(era5_file, 'rt', encoding='utf-8') as f:
            era5_json = json.load(f)
            
        elevation = era5_json.get('elevation', np.nan)
        hourly = era5_json['hourly']
        df_h = pd.DataFrame({
            'time': pd.to_datetime(hourly['time']),
            'temp_2m': hourly['temperature_2m'],
            'rh_2m': hourly['relative_humidity_2m']
        })
        
        # Calculate wet-bulb temperature via Stull (2011)
        df_h['twet'] = stull_wetbulb(df_h['temp_2m'], df_h['rh_2m'])
        df_h['date'] = df_h['time'].dt.date
        
        # Daily aggregation
        daily = df_h.groupby('date').agg({
            'temp_2m': 'max',
            'twet': 'max'
        }).rename(columns={'temp_2m': 'tmax', 'twet': 'twet_max'})
        daily.index = pd.to_datetime(daily.index)
        
        # Annual maxima 1950-2025
        ann = daily.groupby(daily.index.year).agg({
            'tmax': ['max', lambda x: (x >= 40.0).sum()],
            'twet_max': 'max'
        })
        ann.columns = ['tmax_annual', 'days_ge_40', 'twet_annual']
        
        for yr, r_yr in ann.iterrows():
            annual_long_rows.append({
                'district': d,
                'year': yr,
                'annual_max_temp_C': round(float(r_yr['tmax_annual']), 2),
                'annual_max_wetbulb_C': round(float(r_yr['twet_annual']), 2),
                'days_ge_40C': int(r_yr['days_ge_40'])
            })
            
        # 1991-2020 Baseline means
        base = ann.loc[1991:2020]
        mean_tmax = base['tmax_annual'].mean()
        mean_twet = base['twet_annual'].mean()
        mean_days40 = base['days_ge_40'].mean()
        
        # Decadal trends 1950-2025 with 90% CI
        years = ann.index.values
        t_trend, t_low, t_high = compute_trend_per_decade(years, ann['tmax_annual'].values)
        w_trend, w_low, w_high = compute_trend_per_decade(years, ann['twet_annual'].values)
        
        # GEV fits: Temperature
        t_stat = fit_stationary_ml(ann['tmax_annual'].values)
        t_bayes1 = run_bayesian_gev(ann['tmax_annual'].values, years, prior_set=1)
        t_bayes2 = run_bayesian_gev(ann['tmax_annual'].values, years, prior_set=2)
        
        # GEV fits: Wet-bulb
        w_stat = fit_stationary_ml(ann['twet_annual'].values)
        w_bayes1 = run_bayesian_gev(ann['twet_annual'].values, years, prior_set=1)
        w_bayes2 = run_bayesian_gev(ann['twet_annual'].values, years, prior_set=2)
        
        # Reliability check
        fit_status = "RELIABLE"
        if abs(t_bayes1['xi_median']) > 0.5 or abs(w_bayes1['xi_median']) > 0.5:
            fit_status = "NOT RELIABLE: shape parameter outside [-0.5, 0.5]"
        elif t_bayes1['rhat_max'] > 1.10 or w_bayes1['rhat_max'] > 1.10:
            fit_status = "NOT RELIABLE: R-hat > 1.10"
            
        # Cross-check B: IMD 1.0° daily Tmax (1951-2025)
        pt_imd = imd_ds.sel(lat=lat, lon=lon, method='nearest')
        imd_s = pt_imd['tmax'].to_series().dropna()
        imd_ann = imd_s.groupby(imd_s.index.year).max().loc[1951:2025]
        era_ann_t = ann['tmax_annual'].loc[1951:2025]
        bias_imd = (era_ann_t - imd_ann).mean()
        corr_imd = era_ann_t.corr(imd_ann)
        
        # Cross-check A: NASA POWER daily Tmax (1981-2025)
        with open(nasa_file, 'r', encoding='utf-8') as f:
            nasa_json = json.load(f)
        nasa_tmax_dict = nasa_json['properties']['parameter']['T2M_MAX']
        nasa_tmax_s = pd.Series(nasa_tmax_dict)
        nasa_tmax_s.index = pd.to_datetime(nasa_tmax_s.index)
        nasa_tmax_s = nasa_tmax_s[nasa_tmax_s != -999.0]
        overlap_days = pd.DataFrame({'era': daily['tmax'], 'nasa': nasa_tmax_s}).dropna()
        bias_nasa = (overlap_days['era'] - overlap_days['nasa']).mean()
        
        notes = f"Prior shift: T={abs(t_bayes1['rl50_median']-t_bayes2['rl50_median']):.2f}C, W={abs(w_bayes1['rl50_median']-w_bayes2['rl50_median']):.2f}C. Elevation {elevation}m."
        if elevation > 500:
            notes += " High elevation: true wet-bulb slightly exceeds sea-level Stull approximation."
            
        summary_rows.append({
            'district': d,
            'state': s,
            'lat': lat,
            'lon': lon,
            'coord_basis': basis,
            'grid_elevation_m': round(float(elevation), 1),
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
            'temp_rl50_bayesian_median_C': round(float(t_bayes1['rl50_median']), 2),
            'temp_rl50_bayesian_p05_C': round(float(t_bayes1['rl50_p05']), 2),
            'temp_rl50_bayesian_p95_C': round(float(t_bayes1['rl50_p95']), 2),
            'temp_rl50_bayesian_width_C': round(float(t_bayes1['rl50_width']), 2),
            'wetbulb_rl50_stationary_C': round(float(w_stat['rl50']), 2),
            'wetbulb_rl50_bayesian_median_C': round(float(w_bayes1['rl50_median']), 2),
            'wetbulb_rl50_bayesian_p05_C': round(float(w_bayes1['rl50_p05']), 2),
            'wetbulb_rl50_bayesian_p95_C': round(float(w_bayes1['rl50_p95']), 2),
            'wetbulb_rl50_bayesian_width_C': round(float(w_bayes1['rl50_width']), 2),
            'fit_status': fit_status,
            'era5_vs_imd_bias_C': round(float(bias_imd), 2),
            'era5_vs_imd_corr': round(float(corr_imd), 3),
            'era5_vs_nasa_bias_C': round(float(bias_nasa), 2),
            'notes': notes
        })

    # Save CSV outputs
    df_sum = pd.DataFrame(summary_rows)
    df_sum.to_csv(OUTPUT_SUMMARY_CSV, index=False)
    print(f"Saved {OUTPUT_SUMMARY_CSV} ({len(df_sum)} rows)")
    
    df_ann = pd.DataFrame(annual_long_rows)
    df_ann.to_csv(OUTPUT_ANNUAL_CSV, index=False)
    print(f"Saved {OUTPUT_ANNUAL_CSV} ({len(df_ann)} rows)")
    print("Execution complete.")

if __name__ == '__main__':
    main()
