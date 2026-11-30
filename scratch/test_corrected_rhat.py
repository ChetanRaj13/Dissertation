import gzip, json, emcee, numpy as np, pandas as pd, arviz as az
from scipy.optimize import minimize
from scipy.stats import pearsonr

import sys
sys.path.append('scratch')
from run_full_v3_pipeline import stull_wetbulb, log_posterior

def run_test_fit(d_name, slug):
    fn = f'DATA/climate_cache/era5_hourly/{slug}.json.gz'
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

    for var_name, vals in [('Temp', ann['temp'].values), ('WetBulb', ann['twet'].values)]:
        mean_y = np.mean(vals)
        std_y = np.std(vals)
        t = years - 1950.0
        slope, intercept = np.polyfit(t, vals, 1)
        init_center = np.array([intercept, slope, np.log(0.78 * std_y), -0.1])
        
        n_walkers = 32
        n_steps = 2500
        burn_in = 700
        sampler = emcee.EnsembleSampler(n_walkers, 4, log_posterior, args=(vals, years, mean_y, std_y, 1))
        pos = init_center + 1e-3 * np.random.randn(n_walkers, 4)
        pos[:, 3] = np.clip(pos[:, 3], -0.4, 0.4)
        sampler.run_mcmc(pos, n_steps, progress=False)
        
        chain = sampler.get_chain(discard=burn_in) # shape: (1800, 32, 4)
        az_chain = np.transpose(chain, (1, 0, 2)) # shape: (32, 1800, 4)
        idata = az.from_dict({'posterior': {
            'mu0': az_chain[:, :, 0],
            'mu1': az_chain[:, :, 1],
            'log_sigma': az_chain[:, :, 2],
            'xi': az_chain[:, :, 3]
        }})
        rhat = az.rhat(idata)
        rhat_max = float(max(float(rhat[v].values) for v in rhat.data_vars))
        
        tau = sampler.get_autocorr_time(quiet=True)
        tau_max = float(np.max(tau))
        n_used = n_steps - burn_in
        total_samples = n_walkers * n_used
        ess_eff = float(total_samples / max(tau_max, 1.0))
        
        # Goodness of fit
        flat_draws = sampler.get_chain(discard=burn_in, flat=True)
        mu0_med = float(np.median(flat_draws[:, 0]))
        mu1_med = float(np.median(flat_draws[:, 1]))
        sig_med = float(np.median(np.exp(flat_draws[:, 2])))
        xi_med = float(np.median(flat_draws[:, 3]))
        
        t_arr = years - 1950.0
        z_diff = (vals - (mu0_med + mu1_med * t_arr)) / sig_med
        arg = np.maximum(1.0 + xi_med * z_diff, 1e-6)
        w_res = (1.0 / xi_med) * np.log(arg)
        w_sorted = np.sort(w_res)
        n_pts = len(vals)
        emp_p = (np.arange(1, n_pts + 1) - 0.5) / n_pts
        theo_q = -np.log(-np.log(emp_p))
        qq_corr, _ = pearsonr(w_sorted, theo_q)
        
        status = "CONVERGED" if (rhat_max <= 1.05 and ess_eff >= 400 and qq_corr >= 0.95) else ("CONVERGED_POOR_FIT" if (rhat_max <= 1.05 and ess_eff >= 400) else "NOT RELIABLE")
        print(f"{d_name} {var_name:7s} | R-hat: {rhat_max:.4f} | tau: {tau_max:4.1f} | ESS: {ess_eff:5.0f} | r_QQ: {qq_corr:.4f} | Status: {status}")

run_test_fit("Guntur", "guntur_andhra_pradesh")
run_test_fit("Visakhapatnam", "visakhapatnam_andhra_pradesh")
run_test_fit("Vizianagaram", "vizianagaram_andhra_pradesh")
