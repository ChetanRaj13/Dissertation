import numpy as np
import emcee
import arviz as az
from scipy.optimize import minimize

def log_prior(theta, mean_y, std_y, prior_set=1):
    mu0, mu1, log_sigma, xi = theta
    if not (-0.5 < xi < 0.5):
        return -np.inf
    if not (-1.0 < mu1 < 1.0):
        return -np.inf
    if not (log_sigma > -5.0 and log_sigma < 5.0):
        return -np.inf
    
    if prior_set == 1:
        # Default weakly informative
        lp = (-0.5 * ((mu0 - mean_y) / 10.0)**2 -
              0.5 * (mu1 / 0.1)**2 -
              0.5 * ((log_sigma - np.log(std_y)) / 1.0)**2 -
              0.5 * (xi / 0.25)**2)
    else:
        # Sensitivity: wider priors
        lp = (-0.5 * ((mu0 - mean_y) / 20.0)**2 -
              0.5 * (mu1 / 0.25)**2 -
              0.5 * ((log_sigma - np.log(std_y)) / 1.5)**2)
        # Uniform on xi is constant
    return lp

def log_likelihood(theta, data, years):
    mu0, mu1, log_sigma, xi = theta
    sigma = np.exp(log_sigma)
    t = years - 1950.0
    mu_vec = mu0 + mu1 * t
    z = (data - mu_vec) / sigma
    
    if abs(xi) < 1e-6:
        nll = len(data) * log_sigma + np.sum(z) + np.sum(np.exp(-z))
        return -nll
    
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

def run_bayesian_gev(data, years, prior_set=1, n_walkers=32, n_steps=1200, burn_in=400):
    mean_y = np.mean(data)
    std_y = np.std(data)
    
    # ML estimate for initial center
    t = years - 1950.0
    slope, intercept = np.polyfit(t, data, 1)
    init_center = np.array([intercept, slope, np.log(0.78 * std_y), -0.1])
    
    # Initialize walkers around init_center
    ndim = 4
    pos = init_center + 1e-3 * np.random.randn(n_walkers, ndim)
    # Ensure xi in (-0.5, 0.5)
    pos[:, 3] = np.clip(pos[:, 3], -0.4, 0.4)
    
    sampler = emcee.EnsembleSampler(n_walkers, ndim, log_posterior, 
                                    args=(data, years, mean_y, std_y, prior_set))
    sampler.run_mcmc(pos, n_steps, progress=False)
    
    # Discard burn-in
    samples = sampler.get_chain(discard=burn_in, flat=True) # shape (N, 4)
    chain = sampler.get_chain(discard=burn_in) # shape (steps, walkers, 4)
    
    # Diagnostics using arviz
    chain = sampler.get_chain(discard=burn_in) # shape (steps, walkers, 4)
    chain_t = np.transpose(chain, (1, 0, 2)) # shape (walkers, steps, 4)
    posterior_dict = {
        'mu0': chain_t[:, :, 0],
        'mu1': chain_t[:, :, 1],
        'log_sigma': chain_t[:, :, 2],
        'xi': chain_t[:, :, 3]
    }
    idata = az.from_dict({'posterior': posterior_dict})
    rhat = az.rhat(idata)
    ess = az.ess(idata)
    
    # Compute 50-year return level for 2026 (t = 76) and 2050 (t = 100) for each draw
    mu0_draws = samples[:, 0]
    mu1_draws = samples[:, 1]
    sigma_draws = np.exp(samples[:, 2])
    xi_draws = samples[:, 3]
    
    t_2026 = 2026.0 - 1950.0
    mu_2026 = mu0_draws + mu1_draws * t_2026
    
    p = 0.02
    yp = -np.log(1.0 - p)
    
    # Compute rl50 for each draw
    # If xi is very small, use Gumbel limit
    rl50_draws = np.where(np.abs(xi_draws) < 1e-6,
                          mu_2026 - sigma_draws * np.log(yp),
                          mu_2026 - (sigma_draws / xi_draws) * (1.0 - yp ** (-xi_draws)))
    
    # 2050 extrapolation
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
        'xi_p05': float(np.percentile(xi_draws, 5)),
        'xi_p95': float(np.percentile(xi_draws, 95)),
        'rhat_max': float(max(float(rhat[v].values) for v in rhat.data_vars)),
        'ess_bulk_min': float(min(float(ess[v].values) for v in ess.data_vars)),
        'prior_set': prior_set
    }
    return res

if __name__ == '__main__':
    np.random.seed(42)
    test_data = np.random.normal(40, 2, 76)
    years = np.arange(1950, 2026)
    
    print("Running Bayesian GEV Prior Set 1...")
    res1 = run_bayesian_gev(test_data, years, prior_set=1)
    print("Prior Set 1:", res1)
    
    print("\nRunning Bayesian GEV Prior Set 2 (Sensitivity)...")
    res2 = run_bayesian_gev(test_data, years, prior_set=2)
    print("Prior Set 2:", res2)
    print(f"Shift in median RL50: {abs(res1['rl50_median'] - res2['rl50_median']):.3f} C")
