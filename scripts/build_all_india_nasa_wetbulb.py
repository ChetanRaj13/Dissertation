"""
scripts/build_all_india_nasa_wetbulb.py
----------------------------------------
Fetches NASA POWER MERRA-2 daily T2M_MAX and T2MDEW (1981-2025) across the unique
0.5 x 0.625 deg grid cells covering all 616 non-hosting Indian districts, computes
daily max wet-bulb via Magnus RH(T2M_MAX, T2MDEW) + Stull (2011), fits non-stationary
Bayesian GEV (reference year 2026), and merges wet-bulb metrics into:
- DASHBOARD/climate_all_india.json
- DATA/CLIMATE/climate_all_india_imd_nasa_nonhosting_v1.csv

Keeps the 29 hosting districts (climate_districts.json / v4) 100% unchanged.
"""

import os
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"

import json
import gzip
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor, as_completed
import numpy as np
import pandas as pd
from scipy.stats import t as t_dist
import emcee
import arviz as az
from shapely.geometry import shape

BASE_DIR = r"C:\Users\rajch\Desktop\SEM 7\Dissertation"
GEOJSON_PATH = os.path.join(BASE_DIR, "DASHBOARD", "india_districts.geojson")
HOST_JSON_PATH = os.path.join(BASE_DIR, "DASHBOARD", "climate_districts.json")
ALL_INDIA_JSON = os.path.join(BASE_DIR, "DASHBOARD", "climate_all_india.json")
NASA_GRID_CACHE = os.path.join(BASE_DIR, "DATA", "climate_cache", "nasa_power_all_india")
OUT_CSV = os.path.join(BASE_DIR, "DATA", "CLIMATE", "climate_all_india_imd_nasa_nonhosting_v1.csv")

os.makedirs(NASA_GRID_CACHE, exist_ok=True)


def merra_snap(lat, lon):
    mlat = round(round(lat / 0.5) * 0.5, 3)
    mlon = round(round(lon / 0.625) * 0.625, 3)
    return (mlat, mlon)


def cell_cache_path(mlat, mlon):
    return os.path.join(NASA_GRID_CACHE, f"nasa_{mlat:.3f}_{mlon:.3f}.json.gz")


def fetch_nasa_cell(cell):
    mlat, mlon = cell
    cpath = cell_cache_path(mlat, mlon)
    if os.path.exists(cpath):
        return cell, True

    url = (
        f"https://power.larc.nasa.gov/api/temporal/daily/point?"
        f"parameters=T2M_MAX,T2MDEW&community=RE&longitude={mlon}&latitude={mlat}"
        f"&start=19810101&end=20251231&format=JSON"
    )
    delays = [3, 8, 18, 35]
    for attempt in range(len(delays) + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=45) as r:
                raw = json.loads(r.read().decode("utf-8"))
            with gzip.open(cpath, "wt", encoding="utf-8") as f:
                json.dump(raw, f)
            return cell, True
        except Exception as e:
            if attempt < len(delays):
                time.sleep(delays[attempt])
            else:
                return cell, str(e)


def log_prior(theta, mean_y, std_y):
    mu0, mu1, log_sigma, xi = theta
    if not (-0.5 < xi < 0.5):
        return -np.inf
    if not (-1.0 < mu1 < 1.0):
        return -np.inf
    if not (-5.0 < log_sigma < 5.0):
        return -np.inf
    return (
        -0.5 * ((mu0 - mean_y) / 10.0) ** 2
        - 0.5 * (mu1 / 0.1) ** 2
        - 0.5 * ((log_sigma - np.log(max(std_y, 1e-3))) / 1.0) ** 2
        - 0.5 * (xi / 0.25) ** 2
    )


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
    return ll if np.isfinite(ll) else -np.inf


def log_posterior(theta, data, years, mean_y, std_y):
    lp = log_prior(theta, mean_y, std_y)
    if not np.isfinite(lp):
        return -np.inf
    ll = log_likelihood(theta, data, years)
    if not np.isfinite(ll):
        return -np.inf
    return lp + ll


def fit_wetbulb_cell(args):
    idx_seed, cell = args
    mlat, mlon = cell
    cpath = cell_cache_path(mlat, mlon)
    with gzip.open(cpath, "rt", encoding="utf-8") as f:
        d = json.load(f)

    pm = d["properties"]["parameter"]
    s_t = pd.Series(pm["T2M_MAX"], dtype=float)
    s_td = pd.Series(pm["T2MDEW"], dtype=float)
    mask = (s_t > -90.0) & (s_td > -90.0)
    T = s_t[mask].values
    Td = s_td[mask].values
    dates = pd.to_datetime(s_t[mask].index)

    rh = 100.0 * np.exp((17.625 * Td) / (243.04 + Td)) / np.exp((17.625 * T) / (243.04 + T))
    rh = np.clip(rh, 5.0, 99.0)
    tw = (
        T * np.arctan(0.151977 * np.sqrt(rh + 8.313659))
        + np.arctan(T + rh)
        - np.arctan(rh - 1.676331)
        + 0.00391838 * (rh ** 1.5) * np.arctan(0.023101 * rh)
        - 4.686035
    )

    df = pd.DataFrame({"yr": dates.year, "tw": tw})
    ann = df.groupby("yr").agg(tw_max=("tw", "max"), n=("tw", "count"))
    ann = ann[ann["n"] >= 200]

    base = ann.loc[(ann.index >= 1991) & (ann.index <= 2020)]
    if len(base) == 0:
        base = ann
    mean_tw = float(base["tw_max"].mean())

    yrs = ann.index.values.astype(float)
    y = ann["tw_max"].values.astype(float)

    t = yrs - 1950.0
    poly, cov = np.polyfit(t, y, 1, cov=True)
    slope = poly[0]
    se = np.sqrt(cov[0, 0])
    tc = t_dist.ppf(0.95, df=len(y) - 2)

    rng = np.random.default_rng(42 + idx_seed)
    mean_y = float(np.mean(y))
    std_y = float(max(np.std(y), 0.1))
    init_center = np.array([poly[1], np.clip(slope, -0.5, 0.5), np.log(0.78 * std_y), -0.1])
    n_walkers, n_steps, burn_in = 24, 1000, 400
    pos = init_center + 1e-3 * rng.standard_normal((n_walkers, 4))
    pos[:, 3] = np.clip(pos[:, 3], -0.4, 0.4)
    pos[:, 1] = np.clip(pos[:, 1], -0.8, 0.8)

    sampler = emcee.EnsembleSampler(n_walkers, 4, log_posterior, args=(y, yrs, mean_y, std_y))
    sampler.run_mcmc(pos, n_steps, progress=False)

    chain = sampler.get_chain(discard=burn_in)
    chain_t = np.transpose(chain, (1, 0, 2))
    idata = az.from_dict({
        "posterior": {
            "mu0": chain_t[:, :, 0],
            "mu1": chain_t[:, :, 1],
            "log_sigma": chain_t[:, :, 2],
            "xi": chain_t[:, :, 3],
        }
    })
    rhat = az.rhat(idata)
    rhat_max = float(max(float(rhat[v].values) for v in rhat.data_vars))

    samples = sampler.get_chain(discard=burn_in, flat=True)
    mu0_d, mu1_d, sig_d, xi_d = samples[:, 0], samples[:, 1], np.exp(samples[:, 2]), samples[:, 3]
    mu_2026 = mu0_d + mu1_d * (2026.0 - 1950.0)
    yp = -np.log(0.98)
    rl50_d = np.where(
        np.abs(xi_d) < 1e-6,
        mu_2026 - sig_d * np.log(yp),
        mu_2026 - (sig_d / xi_d) * (1.0 - yp ** (-xi_d)),
    )
    rl50_d = rl50_d[np.isfinite(rl50_d)]

    return cell, {
        "nasa_grid_lat": mlat,
        "nasa_grid_lon": mlon,
        "mean_annual_max_wetbulb_1991_2020_C": round(mean_tw, 2),
        "wetbulb_trend_degC_per_decade": round(float(slope * 10.0), 3),
        "wetbulb_trend_p05": round(float((slope - tc * se) * 10.0), 3),
        "wetbulb_trend_p95": round(float((slope + tc * se) * 10.0), 3),
        "wetbulb_rl50_bayesian_median_C": round(float(np.median(rl50_d)), 2),
        "wetbulb_rl50_bayesian_p05_C": round(float(np.percentile(rl50_d, 5)), 2),
        "wetbulb_rl50_bayesian_p95_C": round(float(np.percentile(rl50_d, 95)), 2),
        "wetbulb_rl50_bayesian_width_C": round(float(np.percentile(rl50_d, 95) - np.percentile(rl50_d, 5)), 2),
        "wetbulb_rhat_max": round(rhat_max, 4),
    }


def main():
    t0 = time.time()
    with open(ALL_INDIA_JSON, "r", encoding="utf-8") as f:
        payload = json.load(f)
    all_dist = payload["districts"]

    unique_cells = sorted({merra_snap(rec["lat"], rec["lon"]) for rec in all_dist.values()})
    print(f"Non-hosting records in JSON: {len(all_dist)} | Unique MERRA-2 cells: {len(unique_cells)}", flush=True)

    # Stage 1: Fetch missing MERRA-2 cells concurrently
    to_fetch = [c for c in unique_cells if not os.path.exists(cell_cache_path(*c))]
    print(f"Already cached: {len(unique_cells)-len(to_fetch)} | To fetch: {len(to_fetch)}", flush=True)

    failed = []
    if to_fetch:
        with ThreadPoolExecutor(max_workers=6) as ex:
            futs = [ex.submit(fetch_nasa_cell, c) for c in to_fetch]
            for k, fut in enumerate(as_completed(futs), 1):
                c, status = fut.result()
                if status is not True:
                    failed.append((c, status))
                if k % 50 == 0 or k == len(to_fetch):
                    print(f"  Fetched {k}/{len(to_fetch)} ({time.time()-t0:.1f}s) | failed={len(failed)}", flush=True)

    if failed:
        raise RuntimeError(f"Failed fetching {len(failed)} NASA POWER cells: {failed[:5]}")

    # Stage 2: Fit Bayesian GEV wet-bulb in parallel
    print("Stage 2: Fitting Bayesian GEV wet-bulb across MERRA-2 cells...", flush=True)
    t_fit = time.time()
    cell_results = {}
    with ProcessPoolExecutor(max_workers=4) as ex:
        futs = [ex.submit(fit_wetbulb_cell, (i, c)) for i, c in enumerate(unique_cells)]
        for k, fut in enumerate(as_completed(futs), 1):
            c, res = fut.result()
            cell_results[c] = res
            if k % 100 == 0 or k == len(unique_cells):
                print(f"  Fitted {k}/{len(unique_cells)} ({time.time()-t_fit:.1f}s)", flush=True)

    # Merge into all_dist JSON + CSV
    for key, rec in all_dist.items():
        c = merra_snap(rec["lat"], rec["lon"])
        rec.update(cell_results[c])
        rec["wetbulb_source"] = "NASA POWER MERRA-2 daily Stull(T2M_MAX, T2MDEW), 1981-2025 (~50 km)"

    payload["metadata"]["wetbulb_source"] = "NASA POWER MERRA-2 (~50 km, 1981-2025, Stull Tmax/Tdew Bayesian GEV ref 2026)"
    with open(ALL_INDIA_JSON, "w", encoding="utf-8") as f:
        json.dump(payload, f)

    df_out = pd.DataFrame(list(all_dist.values())).sort_values(["state", "district"]).reset_index(drop=True)
    df_out.to_csv(OUT_CSV, index=False)
    print(f"Updated {ALL_INDIA_JSON} ({os.path.getsize(ALL_INDIA_JSON)/1024:.1f} KB) and saved {OUT_CSV} in {time.time()-t0:.1f}s")


if __name__ == "__main__":
    main()
