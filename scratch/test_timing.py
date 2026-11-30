import time
import numpy as np
import pandas as pd
import gzip, json, emcee, arviz as az
from scipy.optimize import minimize
from scipy.stats import pearsonr

# Test optimized MCMC function
from build_v3_datasets import log_posterior

def test_fast_mcmc():
    fn = r'DATA/climate_cache/era5_hourly/indore_madhya_pradesh.json.gz'
    with gzip.open(fn, 'rt') as f:
        d = json.load(f)
    hourly = d['hourly']
    temp = np.array(hourly['temperature_2m'])
    dates = pd.to_datetime(hourly['time']).date
    df = pd.DataFrame({'date': dates, 'temp': temp})
    ann = df.groupby('date').max()
    ann['year'] = pd.to_datetime(ann.index).year
    ann = ann.groupby('year').max().loc[1950:2025]
    vals = ann['temp'].values
    years = ann.index.values

    t0 = time.time()
    n_chains = 4
    n_walkers = 8
    n_steps = 1500
    burn_in = 500
    
    mean_y = np.mean(vals)
    std_y = np.std(vals)
    t = years - 1950.0
    slope, intercept = np.polyfit(t, vals, 1)
    init_center = np.array([intercept, slope, np.log(0.78 * std_y), -0.1])
    
    chain_means = []
    all_draws = []
    tau_list = []
    for c in range(n_chains):
        sampler = emcee.EnsembleSampler(n_walkers, 4, log_posterior, args=(vals, years, mean_y, std_y, 1))
        pos = init_center + 1e-3 * np.random.randn(n_walkers, 4)
        pos[:, 3] = np.clip(pos[:, 3], -0.4, 0.4)
        sampler.run_mcmc(pos, n_steps, progress=False)
        chain = sampler.get_chain(discard=burn_in)
        chain_means.append(np.mean(chain, axis=1))
        all_draws.append(sampler.get_chain(discard=burn_in, flat=True))
        try:
            tau = sampler.get_autocorr_time(quiet=True)
            tau_list.append(tau)
        except Exception:
            tau_list.append(np.array([25.0, 25.0, 25.0, 25.0]))
            
    chain_arr = np.array(chain_means)
    idata = az.from_dict({'posterior': {
        'mu0': chain_arr[:, :, 0],
        'mu1': chain_arr[:, :, 1],
        'log_sigma': chain_arr[:, :, 2],
        'xi': chain_arr[:, :, 3]
    }})
    rhat = az.rhat(idata)
    rhat_max = float(max(float(rhat[v].values) for v in rhat.data_vars))
    avg_tau = np.mean(tau_list, axis=0)
    tau_max = float(np.max(avg_tau))
    total_samples = n_chains * n_walkers * (n_steps - burn_in)
    ess_eff = float(total_samples / max(tau_max, 1.0))
    elapsed = time.time() - t0
    
    print(f"Elapsed: {elapsed:.2f}s | R-hat: {rhat_max:.4f} | tau_max: {tau_max:.1f} | ESS_eff: {ess_eff:.0f}")

test_fast_mcmc()
