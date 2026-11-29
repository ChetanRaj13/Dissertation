import numpy as np
import pandas as pd
from scipy.optimize import minimize
import emcee
import arviz as az

def gev_neg_log_lik(params, data, years=None, has_trend=False):
    """
    params: [mu, sigma, xi] if not has_trend
            [mu0, mu1, log_sigma, xi] if has_trend
    Coles (2001) convention:
    xi > 0 heavy tailed (Frechet)
    xi < 0 bounded upper tail (Weibull)
    xi = 0 Gumbel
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
    
    # Condition: 1 + xi * z > 0
    if abs(xi) < 1e-6:
        # Gumbel limit
        nll = len(data) * np.log(sigma) + np.sum(z) + np.sum(np.exp(-z))
        return nll
    
    arg = 1.0 + xi * z
    if np.any(arg <= 0):
        return 1e10
    
    nll = len(data) * np.log(sigma) + (1.0 + 1.0 / xi) * np.sum(np.log(arg)) + np.sum(arg ** (-1.0 / xi))
    if not np.isfinite(nll):
        return 1e10
    return nll

def fit_stationary_ml(data):
    # Initial guess
    mean_y = np.mean(data)
    std_y = np.std(data)
    init = [mean_y - 0.45 * std_y, 0.78 * std_y, -0.1]
    res = minimize(gev_neg_log_lik, init, args=(data, None, False), method='Nelder-Mead',
                   options={'maxiter': 5000})
    if not res.success:
        res = minimize(gev_neg_log_lik, init, args=(data, None, False), method='BFGS')
    mu, sigma, xi = res.x
    # 50-year return level (p = 0.02)
    p = 0.02
    yp = -np.log(1.0 - p)
    if abs(xi) < 1e-6:
        rl50 = mu - sigma * np.log(yp)
    else:
        rl50 = mu - (sigma / xi) * (1.0 - yp ** (-xi))
    return {'mu': mu, 'sigma': sigma, 'xi': xi, 'rl50': rl50, 'success': res.success}

def fit_trend_ml(data, years):
    mean_y = np.mean(data)
    std_y = np.std(data)
    t = years - 1950.0
    slope, intercept = np.polyfit(t, data, 1)
    init = [intercept, slope, np.log(0.78 * std_y), -0.1]
    res = minimize(gev_neg_log_lik, init, args=(data, years, True), method='Nelder-Mead',
                   options={'maxiter': 10000})
    mu0, mu1, log_sigma, xi = res.x
    sigma = np.exp(log_sigma)
    # 50-year return level for 2026 (t = 76)
    mu_2026 = mu0 + mu1 * (2026.0 - 1950.0)
    p = 0.02
    yp = -np.log(1.0 - p)
    if abs(xi) < 1e-6:
        rl50_2026 = mu_2026 - sigma * np.log(yp)
    else:
        rl50_2026 = mu_2026 - (sigma / xi) * (1.0 - yp ** (-xi))
    return {'mu0': mu0, 'mu1': mu1, 'sigma': sigma, 'xi': xi, 'rl50_2026': rl50_2026, 'success': res.success}

# Test on synthetic/Anakapalli data
print("Testing GEV functions...")
test_data = np.random.normal(40, 2, 76)
years = np.arange(1950, 2026)
stat = fit_stationary_ml(test_data)
print("Stationary ML:", stat)
trend = fit_trend_ml(test_data, years)
print("Trend ML:", trend)
