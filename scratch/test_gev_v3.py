import os
import json
import gzip
import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.stats import pearsonr
import emcee
import arviz as az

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

def run_bayesian_gev_v3(data, years, prior_set=1, n_chains=4, n_walkers_per_chain=16, n_steps=3000, burn_in=1000):
    """
    Fits non-stationary trend GEV with MCMC.
    Computes:
    - Autocorrelation time tau_int from emcee
    - True ESS from tau_int (not inflating walkers as independent chains)
    - R-hat across 4 independent chains
    - Goodness of fit (QQ-correlation)
    """
    mean_y = np.mean(data)
    std_y = np.std(data)
    t = years - 1950.0
    slope, intercept = np.polyfit(t, data, 1)
    init_center = np.array([intercept, slope, np.log(0.78 * std_y), -0.1])
    
    chain_means = [] # For R-hat across independent chains
    all_draws = []
    tau_list = []
    
    for c in range(n_chains):
        sampler = emcee.EnsembleSampler(n_walkers_per_chain, 4, log_posterior, args=(data, years, mean_y, std_y, prior_set))
        pos = init_center + 1e-3 * np.random.randn(n_walkers_per_chain, 4)
        pos[:, 3] = np.clip(pos[:, 3], -0.4, 0.4)
        sampler.run_mcmc(pos, n_steps, progress=False)
        
        # Chain after burn-in
        chain = sampler.get_chain(discard=burn_in) # shape: (n_steps-burn_in, n_walkers, 4)
        # Walker-mean trace for chain c: shape (n_steps-burn_in, 4)
        chain_means.append(np.mean(chain, axis=1))
        
        flat_chain = sampler.get_chain(discard=burn_in, flat=True)
        all_draws.append(flat_chain)
        
        # Integrated autocorrelation time
        try:
            tau = sampler.get_autocorr_time(quiet=True)
            tau_list.append(tau)
        except Exception:
            tau_list.append(np.array([30.0, 30.0, 30.0, 30.0]))
            
    # Compute R-hat across the 4 independent chains (each represented by its ensemble mean trace)
    chain_arr = np.array(chain_means) # shape (4, n_steps-burn_in, 4)
    idata = az.from_dict({'posterior': {
        'mu0': chain_arr[:, :, 0],
        'mu1': chain_arr[:, :, 1],
        'log_sigma': chain_arr[:, :, 2],
        'xi': chain_arr[:, :, 3]
    }})
    rhat = az.rhat(idata)
    rhat_max = float(max(float(rhat[v].values) for v in rhat.data_vars))
    
    # Combined autocorrelation time & ESS
    avg_tau = np.mean(tau_list, axis=0) # shape (4,)
    tau_max = float(np.max(avg_tau))
    
    # Total samples collected after burn-in across all chains and walkers
    n_used_steps = n_steps - burn_in
    total_samples = n_chains * n_walkers_per_chain * n_used_steps
    # Effective sample size from autocorrelation time:
    # ESS = total_samples / tau_max
    ess_eff = float(total_samples / max(tau_max, 1.0))
    
    # Posterior parameter draws
    flat_all = np.vstack(all_draws)
    mu0_d = flat_all[:, 0]
    mu1_d = flat_all[:, 1]
    sig_d = np.exp(flat_all[:, 2])
    xi_d = flat_all[:, 3]
    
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
    # Coles (2001) non-stationary GEV diagnostic:
    # Transform observations y_i to standard Gumbel:
    # z_i = (1 / xi_med) * ln(1 + xi_med * (y_i - mu(t_i)) / sig_med)
    mu0_med = np.median(mu0_d)
    mu1_med = np.median(mu1_d)
    sig_med = np.median(sig_d)
    xi_med = np.median(xi_d)
    
    t_arr = years - 1950.0
    mu_trend = mu0_med + mu1_med * t_arr
    z_diff = (data - mu_trend) / sig_med
    
    # Gumbel reduced variates
    if abs(xi_med) < 1e-6:
        w_res = z_diff
    else:
        arg = np.maximum(1.0 + xi_med * z_diff, 1e-6)
        w_res = (1.0 / xi_med) * np.log(arg)
        
    w_sorted = np.sort(w_res)
    n_pts = len(data)
    emp_p = (np.arange(1, n_pts + 1) - 0.5) / n_pts
    theo_q = -np.log(-np.log(emp_p)) # Standard Gumbel quantile
    
    qq_corr, _ = pearsonr(w_sorted, theo_q)
    
    # Classify convergence status
    if rhat_max <= 1.05 and ess_eff >= 400:
        if qq_corr >= 0.95:
            status = "CONVERGED"
        else:
            status = "CONVERGED_POOR_FIT"
    else:
        status = "NOT RELIABLE"
        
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
        'qq_corr': float(qq_corr),
        'status': status
    }

# Test on Indore
fn = r'DATA/climate_cache/era5_hourly/indore_madhya_pradesh.json.gz'
with gzip.open(fn, 'rt') as f:
    d = json.load(f)
df_h = pd.DataFrame({
    'time': pd.to_datetime(d['hourly']['time']),
    'temp': d['hourly']['temperature_2m'],
    'rh': d['hourly']['relative_humidity_2m']
})
df_h['date'] = df_h['time'].dt.date
daily = df_h.groupby('date').agg({'temp': 'max'})
daily['year'] = pd.to_datetime(daily.index).year
ann = daily.groupby('year').max().loc[1950:2025]
years = ann.index.values
vals = ann['temp'].values

res = run_bayesian_gev_v3(vals, years)
print("Indore Test Results:")
for k, v in res.items():
    print(f" {k}: {v}")
