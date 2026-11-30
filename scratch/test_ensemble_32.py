import time
import numpy as np
import pandas as pd
import gzip, json, emcee, arviz as az
from scipy.optimize import minimize
from scipy.stats import pearsonr

import sys
sys.path.append('scratch')
from build_v3_datasets import log_posterior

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
n_walkers = 32
n_steps = 2500
burn_in = 700

mean_y = np.mean(vals)
std_y = np.std(vals)
t = years - 1950.0
slope, intercept = np.polyfit(t, vals, 1)
init_center = np.array([intercept, slope, np.log(0.78 * std_y), -0.1])

sampler = emcee.EnsembleSampler(n_walkers, 4, log_posterior, args=(vals, years, mean_y, std_y, 1))
pos = init_center + 1e-3 * np.random.randn(n_walkers, 4)
pos[:, 3] = np.clip(pos[:, 3], -0.4, 0.4)
sampler.run_mcmc(pos, n_steps, progress=False)

chain = sampler.get_chain(discard=burn_in) # shape: (1800, 32, 4)
tau = sampler.get_autocorr_time(quiet=True)
tau_max = float(np.max(tau))

# Compute R-hat by splitting the ensemble into 4 groups of 8 walkers (or half-chains)
# ArviZ split-R-hat:
# Transpose to (n_chains=4, n_steps=1800, ndim=4) by grouping walkers
groups = np.split(chain, 4, axis=1) # 4 groups of shape (1800, 8, 4)
chain_4 = np.array([np.mean(g, axis=1) for g in groups]) # shape (4, 1800, 4)

idata = az.from_dict({'posterior': {
    'mu0': chain_4[:, :, 0],
    'mu1': chain_4[:, :, 1],
    'log_sigma': chain_4[:, :, 2],
    'xi': chain_4[:, :, 3]
}})
rhat = az.rhat(idata)
rhat_max = float(max(float(rhat[v].values) for v in rhat.data_vars))

n_used = n_steps - burn_in
total_samples = n_walkers * n_used
ess_eff = float(total_samples / max(tau_max, 1.0))
elapsed = time.time() - t0

print(f"Elapsed: {elapsed:.2f}s | R-hat: {rhat_max:.4f} | tau_max: {tau_max:.1f} | N/tau: {n_used/tau_max:.1f} | ESS_eff: {ess_eff:.0f}")
