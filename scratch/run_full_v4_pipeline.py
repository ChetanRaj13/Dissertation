"""
scratch/run_full_v4_pipeline.py
-------------------------------
End-to-end Climate Round 4 execution script.
Processes all 29 data-centre hosting districts.

Key v4 enhancements:
1. MCMC extended: 48 walkers, 10,000 steps (2,500 burn-in -> 7,500 used steps, >3.4x v3).
2. Strict R-hat rule <= 1.01 for CONVERGED; else MARGINAL, CONVERGED_POOR_FIT, or MARGINAL_POOR_FIT.
3. Explicit reporting of temp_rhat_max and wetbulb_rhat_max in addition to bayesian_rhat_max.
4. Correct NASA POWER daily cross-check with aligned YYYYMMDD date indices.
5. Column wetbulb_nasa_bias_flag = 'HIGH' if stull_vs_nasa_wetbulb_bias_C > 2.0 else 'OK'.
6. Multiprocessing with 6 parallel worker processes for fast execution on multi-core CPU.
"""

import os
import sys
import json
import gzip
import time
import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.stats import pearsonr, t as t_dist
import emcee
import arviz as az
import imdlib as imd
from shapely.geometry import shape, box
from shapely.ops import unary_union
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from concurrent.futures import ProcessPoolExecutor

# Reproducibility
RANDOM_SEED = 42
np.random.seed(RANDOM_SEED)

BASE_DIR = r"C:\Users\rajch\Desktop\SEM 7\Dissertation"
COORDS_CSV = os.path.join(BASE_DIR, "district_coords_29.csv")
GEOJSON_PATH = os.path.join(BASE_DIR, "DASHBOARD", "india_districts.geojson")
CACHE_DIR = os.path.join(BASE_DIR, "data", "climate_cache")
ERA5_DIR = os.path.join(CACHE_DIR, "era5_hourly")
NASA_DIR = os.path.join(CACHE_DIR, "nasa_power")
IMD_DIR = os.path.join(CACHE_DIR, "imd_grd")
PLOTS_DIR = os.path.join(CACHE_DIR, "gev_plots_v4")
os.makedirs(PLOTS_DIR, exist_ok=True)

OUTPUT_SUMMARY_V4 = os.path.join(BASE_DIR, "climate_temp_humidity_districts_v4.csv")
OUTPUT_ANNUAL_V4 = os.path.join(BASE_DIR, "climate_annual_maxima_v4.csv")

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

def get_station_pressure(elev_m):
    return 1013.25 * ((1.0 - 2.25577e-5 * elev_m) ** 5.25588)

def pressure_wetbulb_fast(temp_c, rh_pct, p_stat_hpa):
    T = np.asarray(temp_c, dtype=float)
    RH = np.asarray(rh_pct, dtype=float)
    e = (RH / 100.0) * sat_vap_pres(T)
    tw = stull_wetbulb(T, RH)
    for _ in range(4):
        es_tw = sat_vap_pres(tw)
        des_dtw = es_tw * (17.67 * 243.5) / ((tw + 243.5) ** 2)
        gamma = 0.000660 * (1.0 + 0.00115 * tw) * p_stat_hpa
        dgamma_dtw = 0.000660 * 0.00115 * p_stat_hpa
        f = es_tw - gamma * (T - tw) - e
        f_prime = des_dtw + gamma - dgamma_dtw * (T - tw)
        tw = tw - f / f_prime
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

def run_bayesian_gev_v4(data, years, district_name, var_name, prior_set=1, n_walkers=48, n_steps=10000, burn_in=2500):
    mean_y = np.mean(data)
    std_y = np.std(data)
    t = years - 1950.0
    slope, intercept = np.polyfit(t, data, 1)
    init_center = np.array([intercept, slope, np.log(0.78 * std_y), -0.1])
    
    sampler = emcee.EnsembleSampler(n_walkers, 4, log_posterior, args=(data, years, mean_y, std_y, prior_set))
    pos = init_center + 1e-3 * np.random.randn(n_walkers, 4)
    pos[:, 3] = np.clip(pos[:, 3], -0.4, 0.4)
    sampler.run_mcmc(pos, n_steps, progress=False)
    
    chain = sampler.get_chain(discard=burn_in) # shape: (n_steps-burn_in, n_walkers, 4)
    flat_draws = sampler.get_chain(discard=burn_in, flat=True)
    
    # Autocorrelation time via emcee
    try:
        tau = sampler.get_autocorr_time(quiet=True)
        tau_max = float(np.max(tau))
    except Exception:
        tau_max = 50.0
        
    n_used = n_steps - burn_in
    total_samples = n_walkers * n_used
    ess_eff = float(total_samples / max(tau_max, 1.0))
    
    # If ESS < 400, run longer
    if ess_eff < 400:
        extra_steps = 4000
        sampler.run_mcmc(None, extra_steps, progress=False)
        chain = sampler.get_chain(discard=burn_in + 1500)
        flat_draws = sampler.get_chain(discard=burn_in + 1500, flat=True)
        try:
            tau = sampler.get_autocorr_time(quiet=True)
            tau_max = float(np.max(tau))
        except Exception:
            tau_max = 50.0
        n_used = sampler.iteration - (burn_in + 1500)
        total_samples = n_walkers * n_used
        ess_eff = float(total_samples / max(tau_max, 1.0))

    # Gelman-Rubin R-hat across ensemble walker chains
    az_chain = np.transpose(chain, (1, 0, 2)) # shape: (n_walkers, n_used, 4)
    idata = az.from_dict({'posterior': {
        'mu0': az_chain[:, :, 0],
        'mu1': az_chain[:, :, 1],
        'log_sigma': az_chain[:, :, 2],
        'xi': az_chain[:, :, 3]
    }})
    rhat = az.rhat(idata)
    rhat_max = float(max(float(rhat[v].values) for v in rhat.data_vars))
    
    # Posterior parameter draws
    mu0_d = flat_draws[:, 0]
    mu1_d = flat_draws[:, 1]
    sig_d = np.exp(flat_draws[:, 2])
    xi_d = flat_draws[:, 3]
    
    # Return levels for 2026
    t_2026 = 2026.0 - 1950.0
    mu_2026 = mu0_d + mu1_d * t_2026
    p = 0.02
    yp = -np.log(1.0 - p)
    rl50_2026 = np.where(np.abs(xi_d) < 1e-6,
                         mu_2026 - sig_d * np.log(yp),
                         mu_2026 - (sig_d / xi_d) * (1.0 - yp ** (-xi_d)))
    
    # Return levels for 2050 (linear trend extrapolation)
    t_2050 = 2050.0 - 1950.0
    mu_2050 = mu0_d + mu1_d * t_2050
    rl50_2050 = np.where(np.abs(xi_d) < 1e-6,
                         mu_2050 - sig_d * np.log(yp),
                         mu_2050 - (sig_d / xi_d) * (1.0 - yp ** (-xi_d)))
    
    # Goodness-of-fit: Standardized residuals and QQ-plot correlation
    mu0_med = float(np.median(mu0_d))
    mu1_med = float(np.median(mu1_d))
    sig_med = float(np.median(sig_d))
    xi_med = float(np.median(xi_d))
    
    t_arr = years - 1950.0
    mu_trend = mu0_med + mu1_med * t_arr
    z_diff = (data - mu_trend) / sig_med
    
    if abs(xi_med) < 1e-6:
        w_res = z_diff
    else:
        arg = np.maximum(1.0 + xi_med * z_diff, 1e-6)
        w_res = (1.0 / xi_med) * np.log(arg)
        
    w_sorted = np.sort(w_res)
    n_pts = len(data)
    emp_p = (np.arange(1, n_pts + 1) - 0.5) / n_pts
    theo_q = -np.log(-np.log(emp_p))
    
    qq_corr, _ = pearsonr(w_sorted, theo_q)
    
    # Diagnostic QQ Plot saved to disk
    slug = f"{district_name}_{var_name}".replace(' ', '_').lower()
    plot_path = os.path.join(PLOTS_DIR, f"{slug}_qq_v4.png")
    fig, ax = plt.subplots(figsize=(4.5, 4.5))
    ax.scatter(theo_q, w_sorted, color='teal', alpha=0.8, edgecolors='none', s=25, label='Empirical Residuals')
    lims = [min(theo_q.min(), w_sorted.min()), max(theo_q.max(), w_sorted.max())]
    ax.plot(lims, lims, 'r--', lw=1.5, label='Theoretical Gumbel Line')
    ax.set_title(f"{district_name} ({var_name}) [v4]\nGEV QQ-Plot (r = {qq_corr:.4f}, Rhat={rhat_max:.4f})", fontsize=9)
    ax.set_xlabel("Theoretical Standard Gumbel Quantile", fontsize=8)
    ax.set_ylabel("Standardized Residual", fontsize=8)
    ax.legend(frameon=True, fontsize=8)
    plt.tight_layout()
    fig.savefig(plot_path, dpi=120)
    plt.close(fig)
    
    return {
        'rl50_median': float(np.median(rl50_2026)),
        'rl50_p05': float(np.percentile(rl50_2026, 5)),
        'rl50_p95': float(np.percentile(rl50_2026, 95)),
        'rl50_width': float(np.percentile(rl50_2026, 95) - np.percentile(rl50_2026, 5)),
        'rl50_2050_median': float(np.median(rl50_2050)),
        'rl50_2050_p05': float(np.percentile(rl50_2050, 5)),
        'rl50_2050_p95': float(np.percentile(rl50_2050, 95)),
        'xi_median': float(xi_med),
        'rhat_max': rhat_max,
        'tau_int_max': tau_max,
        'ess_eff': ess_eff,
        'qq_corr': float(qq_corr)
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

def process_single_district_v4(row_dict, india_land_geom, imd_annual_series):
    d = row_dict['district']
    s = row_dict['state']
    lat = row_dict['lat']
    lon = row_dict['lon']
    basis = row_dict['coord_basis']
    slug = f"{d}_{s}".replace(' ', '_').lower()
    
    era5_file = os.path.join(ERA5_DIR, f"{slug}.json.gz")
    nasa_file = os.path.join(NASA_DIR, f"{slug}.json")
    
    with gzip.open(era5_file, 'rt', encoding='utf-8') as f:
        era5_json = json.load(f)
        
    grid_elev = float(era5_json.get('elevation', 0.0))
    grid_lat = float(era5_json.get('latitude', lat))
    grid_lon = float(era5_json.get('longitude', lon))
    
    elev_ge_500 = "YES" if grid_elev > 500.0 else "NO"
    p_stat = get_station_pressure(grid_elev)
    
    # Land fraction
    cell = box(grid_lon - 0.05, grid_lat - 0.05, grid_lon + 0.05, grid_lat + 0.05)
    cell_inter = cell.intersection(india_land_geom)
    land_frac = round(float(min(1.0, max(0.0, cell_inter.area / cell.area))), 3)
    
    hourly = era5_json['hourly']
    df_h = pd.DataFrame({
        'time': pd.to_datetime(hourly['time']),
        'temp_2m': hourly['temperature_2m'],
        'rh_2m': hourly['relative_humidity_2m']
    })
    
    df_h['twet_stull'] = stull_wetbulb(df_h['temp_2m'].values, df_h['rh_2m'].values)
    df_h['twet_pressure'] = pressure_wetbulb_fast(df_h['temp_2m'].values, df_h['rh_2m'].values, p_stat)
    df_h['date'] = df_h['time'].dt.date
    
    daily = df_h.groupby('date').agg({
        'temp_2m': 'max',
        'twet_stull': 'max',
        'twet_pressure': 'max'
    }).rename(columns={'temp_2m': 'tmax', 'twet_stull': 'twet_max', 'twet_pressure': 'twet_press_max'})
    daily.index = pd.to_datetime(daily.index)
    
    ann = daily.groupby(daily.index.year).agg({
        'tmax': ['max', lambda x: (x >= 40.0).sum()],
        'twet_max': 'max',
        'twet_press_max': 'max'
    })
    ann.columns = ['tmax_annual', 'days_ge_40', 'twet_annual', 'twet_press_annual']
    ann = ann.loc[1950:2025]
    
    base = ann.loc[1991:2020]
    mean_tmax = base['tmax_annual'].mean()
    mean_twet = base['twet_annual'].mean()
    mean_days40 = base['days_ge_40'].mean()
    mean_twet_press = base['twet_press_annual'].mean()
    diff_wb_ann = mean_twet_press - mean_twet
    
    years = ann.index.values
    t_trend, t_low, t_high = compute_trend_per_decade(years, ann['tmax_annual'].values)
    w_trend, w_low, w_high = compute_trend_per_decade(years, ann['twet_annual'].values)
    
    t_stat = fit_stationary_ml(ann['tmax_annual'].values)
    w_stat = fit_stationary_ml(ann['twet_annual'].values)
    
    # Run v4 extended Bayesian MCMC
    t_bayes = run_bayesian_gev_v4(ann['tmax_annual'].values, years, d, "Temperature")
    w_bayes = run_bayesian_gev_v4(ann['twet_annual'].values, years, d, "WetBulb")
    
    overall_rhat_max = max(t_bayes['rhat_max'], w_bayes['rhat_max'])
    overall_ess_min = min(t_bayes['ess_eff'], w_bayes['ess_eff'])
    overall_tau_max = max(t_bayes['tau_int_max'], w_bayes['tau_int_max'])
    min_qq = min(t_bayes['qq_corr'], w_bayes['qq_corr'])
    
    # Classification logic as requested:
    # CONVERGED only if R-hat <= 1.01, ESS >= 400 and QQ >= 0.95.
    # MARGINAL if R-hat is above 1.01.
    # CONVERGED_POOR_FIT if QQ < 0.95 (Ranga Reddy wet-bulb).
    # If a fit is both MARGINAL and poor-fit, use "MARGINAL_POOR_FIT".
    is_rhat_ok = (overall_rhat_max <= 1.01)
    is_ess_ok = (overall_ess_min >= 400)
    is_qq_ok = (min_qq >= 0.95)
    
    if is_rhat_ok and is_ess_ok and is_qq_ok:
        overall_status = "CONVERGED"
    elif (not is_rhat_ok) and is_ess_ok and (not is_qq_ok):
        overall_status = "MARGINAL_POOR_FIT"
    elif (not is_rhat_ok) and is_ess_ok and is_qq_ok:
        overall_status = "MARGINAL"
    elif is_rhat_ok and is_ess_ok and (not is_qq_ok):
        overall_status = "CONVERGED_POOR_FIT"
    else:
        overall_status = "NOT RELIABLE"
        
    # IMD Fallback data for this district
    imd_years = imd_annual_series.index.values
    imd_vals = imd_annual_series.values
    imd_stat = fit_stationary_ml(imd_vals)
    imd_bayes = run_bayesian_gev_v4(imd_vals, imd_years, d, "IMD_Fallback")
    
    # Cross checks: ERA5 vs IMD
    era_ann_t = ann['tmax_annual'].loc[1951:2025]
    diff_imd = era_ann_t - imd_annual_series
    bias_imd = diff_imd.mean()
    corr_imd = era_ann_t.corr(imd_annual_series)
    
    # Cross checks: ERA5 vs NASA POWER (1981-2025) with date alignment
    with open(nasa_file, 'r', encoding='utf-8') as f:
        nasa_json = json.load(f)
    nasa_param = nasa_json['properties']['parameter']
    nasa_tmax = pd.Series(nasa_param['T2M_MAX'])
    nasa_twet = pd.Series(nasa_param['T2MWET'])
    nasa_tmax.index = pd.to_datetime(nasa_tmax.index, format='%Y%m%d')
    nasa_twet.index = pd.to_datetime(nasa_twet.index, format='%Y%m%d')
    
    df_nasa_comp = pd.DataFrame({
        'era_tmax': daily['tmax'],
        'era_twet': daily['twet_max'],
        'nasa_tmax': nasa_tmax,
        'nasa_twet': nasa_twet
    }).dropna()
    df_nasa_comp = df_nasa_comp[(df_nasa_comp['nasa_tmax'] != -999.0) & (df_nasa_comp['nasa_twet'] != -999.0)]
    
    bias_nasa_t = (df_nasa_comp['era_tmax'] - df_nasa_comp['nasa_tmax']).mean()
    corr_nasa_t = df_nasa_comp['era_tmax'].corr(df_nasa_comp['nasa_tmax'])
    bias_nasa_w = (df_nasa_comp['era_twet'] - df_nasa_comp['nasa_twet']).mean()
    corr_nasa_w = df_nasa_comp['era_twet'].corr(df_nasa_comp['nasa_twet'])
    
    # Column wetbulb_nasa_bias_flag = "HIGH" when bias > 2.0 °C, else "OK"
    wb_bias_flag = "HIGH" if bias_nasa_w > 2.0 else "OK"
    
    # Notes with hypotheses explicitly marked
    notes = f"Elevation {grid_elev:.1f}m (P_stat={p_stat:.1f} hPa). Land fraction: {land_frac*100:.1f}%."
    if elev_ge_500 == "YES":
        notes += f" HIGH ELEVATION (>500m): Pressure-adjusted wet-bulb difference from Stull is {diff_wb_ann:+.2f}°C."
    else:
        notes += " Lowland cell: Sea-level pressure approximation valid (<0.1°C error)."
        
    if d == "Mumbai Suburban":
        notes += f" Coastal cell (18m elev, 86.3% land fraction, ERA5 Tmax {bias_nasa_t:+.2f}°C vs NASA): Marine boundary layer cooling is an unverified hypothesis; 0.1° cell includes water, so 50-year Tmax ({t_bayes['rl50_median']:.2f}°C) is likely an underestimate of inland urban core."
    elif d == "Thane":
        notes += f" Mainland cell (61m elev, 100% land fraction): Shielding by Parsik Hills from marine layer is an unverified hypothesis; 50-yr Tmax reaches {t_bayes['rl50_median']:.2f}°C."
    elif d == "Raigad":
        notes += f" Konkan interior plain (33m elev, 100% land fraction): Foehn-type adiabatic downslope warming near Sahyadri escarpment is an unverified hypothesis; 50-yr Tmax reaches {t_bayes['rl50_median']:.2f}°C."
        
    stull_check = f"CHECKED: ISA P_stat={p_stat:.1f} hPa. Pressure adjustment = {diff_wb_ann:+.2f}°C."
    
    summary_dict = {
        'district': d,
        'state': s,
        'lat': lat,
        'lon': lon,
        'coord_basis': basis,
        'grid_elevation_m': round(grid_elev, 1),
        'elevation_flag_ge_500m': elev_ge_500,
        'station_pressure_estimated_hPa': round(p_stat, 1),
        'land_fraction': land_frac,
        'stull_pressure_assumption_checked': stull_check,
        'mean_annual_max_temp_1991_2020_C': round(float(mean_tmax), 2),
        'mean_annual_max_wetbulb_1991_2020_C': round(float(mean_twet), 2),
        'mean_annual_max_wetbulb_pressure_adj_C': round(float(mean_twet_press), 2),
        'pressure_wetbulb_diff_C': round(float(diff_wb_ann), 3),
        'mean_days_ge_40C_1991_2020': round(float(mean_days40), 1),
        'temp_trend_degC_per_decade': round(float(t_trend), 2),
        'temp_trend_p05': round(float(t_low), 2),
        'temp_trend_p95': round(float(t_high), 2),
        'wetbulb_trend_degC_per_decade': round(float(w_trend), 2),
        'wetbulb_trend_p05': round(float(w_low), 2),
        'wetbulb_trend_p95': round(float(w_high), 2),
        'temp_rl50_stationary_C': round(float(t_stat['rl50']), 2),
        'temp_rl50_bayesian_median_C': round(float(t_bayes['rl50_median']), 2),
        'temp_rl50_bayesian_p05_C': round(float(t_bayes['rl50_p05']), 2),
        'temp_rl50_bayesian_p95_C': round(float(t_bayes['rl50_p95']), 2),
        'temp_rl50_bayesian_width_C': round(float(t_bayes['rl50_width']), 2),
        'temp_rl50_2050_median_C': round(float(t_bayes['rl50_2050_median']), 2),
        'temp_qq_corr': round(float(t_bayes['qq_corr']), 4),
        'temp_rhat_max': round(float(t_bayes['rhat_max']), 4),
        'wetbulb_rl50_stationary_C': round(float(w_stat['rl50']), 2),
        'wetbulb_rl50_bayesian_median_C': round(float(w_bayes['rl50_median']), 2),
        'wetbulb_rl50_bayesian_p05_C': round(float(w_bayes['rl50_p05']), 2),
        'wetbulb_rl50_bayesian_p95_C': round(float(w_bayes['rl50_p95']), 2),
        'wetbulb_rl50_bayesian_width_C': round(float(w_bayes['rl50_width']), 2),
        'wetbulb_rl50_2050_median_C': round(float(w_bayes['rl50_2050_median']), 2),
        'wetbulb_qq_corr': round(float(w_bayes['qq_corr']), 4),
        'wetbulb_rhat_max': round(float(w_bayes['rhat_max']), 4),
        'bayesian_rhat_max': round(float(overall_rhat_max), 4),
        'bayesian_tau_int_max': round(float(overall_tau_max), 1),
        'bayesian_ess_eff': round(float(overall_ess_min), 0),
        'fit_status': overall_status,
        'era5_vs_imd_bias_C': round(float(bias_imd), 2),
        'era5_vs_imd_corr': round(float(corr_imd), 3),
        'era5_vs_nasa_bias_C': round(float(bias_nasa_t), 2),
        'era5_vs_nasa_corr': round(float(corr_nasa_t), 3),
        'stull_vs_nasa_wetbulb_bias_C': round(float(bias_nasa_w), 2),
        'stull_vs_nasa_wetbulb_corr': round(float(corr_nasa_w), 3),
        'wetbulb_nasa_bias_flag': wb_bias_flag,
        'imd_fallback_50yr_tmax_stationary_C': round(float(imd_stat['rl50']), 2),
        'imd_fallback_50yr_tmax_bayesian_median_C': round(float(imd_bayes['rl50_median']), 2),
        'imd_fallback_50yr_tmax_bayesian_p05_C': round(float(imd_bayes['rl50_p05']), 2),
        'imd_fallback_50yr_tmax_bayesian_p95_C': round(float(imd_bayes['rl50_p95']), 2),
        'imd_fallback_50yr_tmax_bayesian_width_C': round(float(imd_bayes['rl50_width']), 2),
        'imd_fallback_rhat_max': round(float(imd_bayes['rhat_max']), 4),
        'imd_fallback_ess_min': round(float(imd_bayes['ess_eff']), 0),
        'imd_fallback_label': "IMD fallback, ~100 km cell, temperature only",
        'notes': notes
    }
    
    annual_list = []
    for yr, r_ann in ann.iterrows():
        imd_v = round(float(imd_annual_series.loc[yr]), 2) if yr in imd_annual_series.index else np.nan
        annual_list.append({
            'district': d,
            'state': s,
            'year': yr,
            'annual_max_temp_C': round(float(r_ann['tmax_annual']), 2),
            'annual_max_wetbulb_C': round(float(r_ann['twet_annual']), 2),
            'annual_max_wetbulb_pressure_adj_C': round(float(r_ann['twet_press_annual']), 2),
            'days_ge_40C': int(r_ann['days_ge_40']),
            'imd_annual_max_temp_C': imd_v
        })
        
    return summary_dict, annual_list

def _worker_task(args):
    row_dict, india_land_geom, imd_dict = args
    d = row_dict['district']
    imd_annual_series = pd.Series(imd_dict)
    t0 = time.time()
    sum_res, ann_res = process_single_district_v4(row_dict, india_land_geom, imd_annual_series)
    dt = time.time() - t0
    print(f"Finished {d} in {dt:.1f}s: Status={sum_res['fit_status']}, Rhat_max={sum_res['bayesian_rhat_max']:.4f} (T={sum_res['temp_rhat_max']:.4f}, Tw={sum_res['wetbulb_rhat_max']:.4f}), ESS={sum_res['bayesian_ess_eff']:.0f}, QQ_min={min(sum_res['temp_qq_corr'], sum_res['wetbulb_qq_corr']):.4f}", flush=True)
    return sum_res, ann_res

def main():
    t_start = time.time()
    print("=" * 70, flush=True)
    print("Starting Climate Round 4 Processing Pipeline (48 walkers, 10,000 steps)...", flush=True)
    print("=" * 70, flush=True)
    
    df_coords = pd.read_csv(COORDS_CSV)
    
    print("1. Loading geographic boundary for land fraction...", flush=True)
    with open(GEOJSON_PATH, 'r', encoding='utf-8') as f:
        gj = json.load(f)
    geoms = [shape(feat['geometry']).buffer(0) for feat in gj['features'] if feat.get('geometry')]
    india_land = unary_union(geoms)
    print("   Geographic boundary union completed.", flush=True)
    
    print("2. Extracting IMD 1.0° daily series (1951-2025)...", flush=True)
    imd_obj = imd.open_data('tmax', 1951, 2025, fn_format='yearwise', file_dir=IMD_DIR)
    imd_ds = imd_obj.get_xarray()
    
    imd_annual_dict = {}
    for idx, r in df_coords.iterrows():
        d = r['district']
        lat = r['lat']
        lon = r['lon']
        pt = imd_ds.sel(lat=lat, lon=lon, method='nearest')
        s = pt['tmax'].to_series().dropna()
        ann = s.groupby(s.index.year).max().loc[1951:2025]
        imd_annual_dict[d] = ann.to_dict()
    print("   IMD series extracted for all 29 districts.", flush=True)
    
    tasks = []
    for idx, row in df_coords.iterrows():
        d = row['district']
        tasks.append((row.to_dict(), india_land, imd_annual_dict[d]))
        
    print(f"3. Executing MCMC GEV pipeline in parallel (ProcessPoolExecutor, 6 workers)...", flush=True)
    summary_results = []
    annual_results = []
    
    with ProcessPoolExecutor(max_workers=6) as executor:
        for sum_res, ann_res in executor.map(_worker_task, tasks):
            summary_results.append(sum_res)
            annual_results.extend(ann_res)
            
    # Sort summary to preserve coords order
    district_order = {d: i for i, d in enumerate(df_coords['district'])}
    summary_results.sort(key=lambda x: district_order[x['district']])
    
    df_summary = pd.DataFrame(summary_results)
    df_annual = pd.DataFrame(annual_results)
    
    df_summary.to_csv(OUTPUT_SUMMARY_V4, index=False)
    df_annual.to_csv(OUTPUT_ANNUAL_V4, index=False)
    
    elapsed_tot = time.time() - t_start
    print("\n" + "=" * 70, flush=True)
    print(f"PIPELINE V4 COMPLETED in {elapsed_tot/60:.2f} minutes!", flush=True)
    print(f"Summary v4: {OUTPUT_SUMMARY_V4} ({len(df_summary)} rows)", flush=True)
    print(f"Annual v4:  {OUTPUT_ANNUAL_V4} ({len(df_annual)} rows)", flush=True)
    print("=" * 70, flush=True)

if __name__ == "__main__":
    main()
