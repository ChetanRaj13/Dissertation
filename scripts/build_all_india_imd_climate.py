"""
scripts/build_all_india_imd_climate.py
--------------------------------------
Computes non-stationary Bayesian GEV 50-year Tmax return levels (1951-2025, ref 2026),
1991-2020 mean annual max temperature, 1991-2020 mean days >= 40 C, and decadal trends
for all 616 non-hosting districts in india_districts.geojson using the cached official
IMD 1.0 deg daily gridded Tmax dataset (DATA/climate_cache/imd_grd/tmax/).

Outputs:
- DATA/CLIMATE/climate_all_india_imd_nonhosting_v1.csv (616 rows)
- DASHBOARD/climate_all_india.json (616 districts)

Keeps climate_temp_humidity_districts_v4.csv and DASHBOARD/climate_districts.json untouched.
"""

import os
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"
import json
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
import numpy as np
import pandas as pd
import imdlib as imd
from scipy.stats import t as t_dist
import emcee
import arviz as az
from shapely.geometry import shape

BASE_DIR = r"C:\Users\rajch\Desktop\SEM 7\Dissertation"
GEOJSON_PATH = os.path.join(BASE_DIR, "DASHBOARD", "india_districts.geojson")
HOST_JSON_PATH = os.path.join(BASE_DIR, "DASHBOARD", "climate_districts.json")
IMD_CACHE = os.path.join(BASE_DIR, "DATA", "climate_cache", "imd_grd")
OUT_CSV = os.path.join(BASE_DIR, "DATA", "CLIMATE", "climate_all_india_imd_nonhosting_v1.csv")
OUT_JSON = os.path.join(BASE_DIR, "DASHBOARD", "climate_all_india.json")

os.makedirs(os.path.dirname(OUT_CSV), exist_ok=True)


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


def fit_cell(args):
    cell_key, cell_lat, cell_lon, years_all, vals_all = args
    df = pd.DataFrame({"year": years_all, "tmax": vals_all})
    df = df[(df["tmax"] > -50.0) & (df["tmax"] < 65.0)]

    ann = df.groupby("year").agg(
        tmax_ann=("tmax", "max"),
        days40=("tmax", lambda x: int((x >= 40.0).sum())),
        n_days=("tmax", "count"),
    )
    ann = ann[ann["n_days"] >= 200]

    base = ann.loc[(ann.index >= 1991) & (ann.index <= 2020)]
    if len(base) == 0:
        base = ann
    mean_tmax = float(base["tmax_ann"].mean())
    mean_days40 = float(base["days40"].mean())

    yrs = ann.index.values.astype(float)
    y = ann["tmax_ann"].values.astype(float)

    t = yrs - 1950.0
    n = len(y)
    poly, cov = np.polyfit(t, y, 1, cov=True)
    slope = poly[0]
    se = np.sqrt(cov[0, 0])
    tc = t_dist.ppf(0.95, df=n - 2)
    t_tr = float(slope * 10.0)
    t_tr_p05 = float((slope - tc * se) * 10.0)
    t_tr_p95 = float((slope + tc * se) * 10.0)

    seed = 42 + cell_key[0] * 100 + cell_key[1]
    rng = np.random.default_rng(seed)
    mean_y = float(np.mean(y))
    std_y = float(max(np.std(y), 0.1))
    init_center = np.array([poly[1], np.clip(slope, -0.5, 0.5), np.log(0.78 * std_y), -0.1])
    n_walkers, n_steps, burn_in = 24, 1200, 500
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
    ess = az.ess(idata)
    rhat_max = float(max(float(rhat[v].values) for v in rhat.data_vars))
    ess_min = float(min(float(ess[v].values) for v in ess.data_vars))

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

    fit_status = "CONVERGED" if rhat_max <= 1.01 else ("MARGINAL" if rhat_max <= 1.05 else "CHECK_RHAT")

    return cell_key, {
        "imd_grid_lat": round(cell_lat, 2),
        "imd_grid_lon": round(cell_lon, 2),
        "mean_annual_max_temp_1991_2020_C": round(mean_tmax, 2),
        "mean_days_ge_40C_1991_2020": round(mean_days40, 2),
        "temp_trend_degC_per_decade": round(t_tr, 3),
        "temp_trend_p05": round(t_tr_p05, 3),
        "temp_trend_p95": round(t_tr_p95, 3),
        "temp_rl50_bayesian_median_C": round(float(np.median(rl50_d)), 2),
        "temp_rl50_bayesian_p05_C": round(float(np.percentile(rl50_d, 5)), 2),
        "temp_rl50_bayesian_p95_C": round(float(np.percentile(rl50_d, 95)), 2),
        "temp_rl50_bayesian_width_C": round(float(np.percentile(rl50_d, 95) - np.percentile(rl50_d, 5)), 2),
        "bayesian_rhat_max": round(rhat_max, 4),
        "bayesian_ess_eff": round(ess_min, 1),
        "fit_status": fit_status,
    }


def main():
    t0 = time.time()
    print("Loading IMD 1.0 deg Tmax (1951-2025)...", flush=True)
    ds = imd.open_data("tmax", 1951, 2025, fn_format="yearwise", file_dir=IMD_CACHE).get_xarray()
    years_all = pd.to_datetime(ds["time"].values).year.values
    tmax_arr = ds["tmax"].values
    lats = ds["lat"].values
    lons = ds["lon"].values

    valid_cells = []
    for ilat in range(len(lats)):
        for ilon in range(len(lons)):
            col = tmax_arr[:, ilat, ilon]
            valid = col[(col > -50) & (col < 65)]
            if len(valid) > 20000:
                valid_cells.append((ilat, ilon, float(lats[ilat]), float(lons[ilon])))

    with open(GEOJSON_PATH, "r", encoding="utf-8") as f:
        gj = json.load(f)
    with open(HOST_JSON_PATH, "r", encoding="utf-8") as f:
        host = json.load(f)["districts"]

    covered = set()
    for _, rec in host.items():
        covered.add((
            (rec.get("gj_district_name") or rec.get("district") or "").strip().lower(),
            (rec.get("gj_state_name") or rec.get("state") or "").strip().lower(),
        ))

    non_hosting = []
    needed_cells = {}
    for feat in gj["features"]:
        p = feat.get("properties", {})
        d = (p.get("district") or "").strip()
        s = (p.get("state") or "").strip()
        if (d.lower(), s.lower()) in covered:
            continue
        geom = shape(feat["geometry"])
        pt = geom.centroid
        if not geom.contains(pt):
            pt = geom.representative_point()
        best = min(valid_cells, key=lambda vc: (vc[2] - pt.y) ** 2 + (vc[3] - pt.x) ** 2)
        ck = (best[0], best[1])
        needed_cells[ck] = (best[2], best[3])
        non_hosting.append({
            "district": d,
            "state": s,
            "lat": round(pt.y, 5),
            "lon": round(pt.x, 5),
            "cell_key": ck,
        })

    print(f"Non-hosting districts: {len(non_hosting)} mapped to {len(needed_cells)} IMD grid cells.", flush=True)

    tasks = []
    for ck, (clat, clon) in needed_cells.items():
        tasks.append((ck, clat, clon, years_all, tmax_arr[:, ck[0], ck[1]]))

    cell_results = {}
    with ProcessPoolExecutor(max_workers=4) as ex:
        futs = [ex.submit(fit_cell, t) for t in tasks]
        for k, fut in enumerate(as_completed(futs), 1):
            ck, res = fut.result()
            cell_results[ck] = res
            if k % 50 == 0 or k == len(tasks):
                print(f"  Fitted {k}/{len(tasks)} IMD cells ({time.time()-t0:.1f}s)", flush=True)

    rows = []
    out_dict = {}
    for item in non_hosting:
        cres = cell_results[item["cell_key"]]
        rec = {
            "district": item["district"],
            "state": item["state"],
            "lat": item["lat"],
            "lon": item["lon"],
            "data_source": "IMD 1.0 deg gridded Tmax (~100 km, 1951-2025)",
            "is_non_hosting": True,
            **cres,
        }
        rows.append(rec)
        key = f"{item['state'].lower().strip()}|{item['district'].lower().strip()}"
        out_dict[key] = rec

    df_out = pd.DataFrame(rows).sort_values(["state", "district"]).reset_index(drop=True)
    df_out.to_csv(OUT_CSV, index=False)
    print(f"Saved CSV: {OUT_CSV} ({len(df_out)} rows)")

    payload = {
        "metadata": {
            "description": "All 616 non-hosting Indian districts from IMD 1.0 deg gridded daily Tmax (1951-2025, Bayesian GEV ref 2026)",
            "source": "India Meteorological Department (IMD) 1.0 deg daily gridded Tmax (~100 km, temperature only)",
            "count": len(out_dict),
        },
        "districts": out_dict,
    }
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(payload, f)
    print(f"Saved JSON: {OUT_JSON} ({len(out_dict)} districts, {os.path.getsize(OUT_JSON)/1024:.1f} KB)")
    print(f"Done in {time.time()-t0:.1f}s")


if __name__ == "__main__":
    main()
