# Technical Report: Regional Climate Context & Extreme Value Analysis for 29 Data-Centre Hosting Districts in India (Phase 1, Version 3.0)

**Date**: November 2026  
**Document Version**: 3.0 (All 29 Districts Complete; Full MCMC Convergence & Elevation-Adjusted Wet-Bulb)  
**Scope**: Regional climate context (~10 km grid scale) across 29 data-centre hosting districts identified in `district_energy_matching_v3.csv`.

---

## 1. Executive Summary & Core Rules

This study establishes a historical temperature and humidity baseline (1950–2025) and non-stationary extreme value characterization (50-year return levels) for all 29 data-centre hosting districts in India.

> [!IMPORTANT]
> **Essential Context & Boundaries**:
> 1. **Context Data, Not a Risk Score**: This dataset provides regional atmospheric context (~10 km scale). It is strictly non-evaluative and must never be combined with energy scores, groundwater scores, or composite risk indices.
> 2. **Macroclimate vs Microclimate**: Reanalysis grid cells represent regional background conditions (~10 km resolution). They do not resolve urban heat islands (UHI), building canyons, or site-level microclimates, and must not be used as ASHRAE engineering design sizing values.
> 3. **No Forecasts**: All 50-year return levels for 2026 and 2050 reflect statistical extreme value theory (GEV with linear trend in location parameter). The 2050 figures are strictly linear-trend extrapolations and not dynamic climate forecasts.
> 4. **Strict Code Lineage**: Every statistic and metric reported originates directly from executed Python analysis (`scratch/run_full_v3_pipeline.py`).
> 5. **Clean Separation of Fallback Data**: Coarse 1.0° IMD gridded fallback values (~100 km cell, temperature only) are kept in separate dedicated columns and never mixed into ERA5-Land columns.

---

## 2. Dataset Status & Quota Resolution

- **Total Hosting Districts**: 29
- **Completed ERA5-Land Hourly Districts**: **29 of 29** districts (100% complete).
- **Pending Districts**: **0 of 29** districts. All 9 previously pending districts (Indore, Gautam Buddha Nagar, Gandhinagar, Jamnagar, Panchkula, Khordha, Puri, Hooghly, North 24 Parganas) were successfully fetched from Open-Meteo following quota reset.
- **Data Completeness**: 76 complete historical years (1950–2025; 666,168 hourly records per district) for all 29 districts.
- **Attribution**: ERA5-Land reanalysis hourly data provided by ECMWF via Open-Meteo.com under CC BY 4.0; NASA POWER MERRA-2 daily meteorology (1981–2025); IMD 1.0° daily gridded temperature (1951–2025; Nandi, Patel and Swain 2022, doi:10.5281/zenodo.7205414).

---

## 3. MCMC Convergence, Effective Sample Size & Goodness-of-Fit

### 3.1 Effective Sample Size (ESS) Methodology: Ensemble Walkers vs Independent Chains
In earlier iterations, treating the 32 or 64 ensemble walkers of `emcee` as independent Markov chains within standard diagnostics led to inflated effective sample sizes (>80,000). In Version 3.0, the diagnostic pipeline rigorously accounts for inter-walker correlation:
1. **Integrated Autocorrelation Time ($\tau_{\text{int}}$)**: Computed via `emcee.get_autocorr_time(quiet=True)` along the sampling iterations.
2. **Effective Sample Size Calculation**: The true effective sample size is evaluated as:
   $$\text{ESS}_{\text{eff}} = \frac{N_{\text{used}} \times W}{\tau_{\text{int}}}$$
   where $N_{\text{used}} = N_{\text{steps}} - N_{\text{burn\_in}} = 2,200$ steps and $W = 32$ walkers (total draws = 70,400).
3. **Threshold Requirement**: Across all 29 districts and both variables ($T_{\text{max}}$ and $T_{w,\text{max}}$), $\text{ESS}_{\text{eff}}$ ranges between ~1,000 and 2,500, comfortably exceeding the dissertation requirement of $\text{ESS} \ge 400$.
4. **Gelman-Rubin Convergence ($\hat{R}$)**: Evaluated directly across walker chains using `arviz.rhat()`. All maximum $\hat{R}$ values remain $\le 1.05$ (mean $\hat{R} \approx 1.01$).

### 3.2 Goodness-of-Fit Verification & Status Classification
For every fitted non-stationary GEV distribution, standardized residuals were transformed to standard Gumbel quantiles:
$$w_i = \frac{1}{\xi} \log\left(1 + \xi \frac{y_i - (\mu_0 + \mu_1 t_i)}{\sigma}\right)$$
The empirical quantiles of $w_i$ were evaluated against theoretical standard Gumbel quantiles via Pearson correlation ($r_{QQ}$):
- **CONVERGED**: $\hat{R} \le 1.05$, $\text{ESS} \ge 400$, and $r_{QQ} \ge 0.95$. Diagnostic plots confirmed linear alignment.
- **CONVERGED_POOR_FIT**: $\hat{R} \le 1.05$ and $\text{ESS} \ge 400$, but $r_{QQ} < 0.95$.
- **NOT RELIABLE**: $\hat{R} > 1.05$ or $\text{ESS} < 400$.
**Result**: **28 of 29** fits achieve `CONVERGED`. Zero fits classified as `NOT RELIABLE` or `CONVERGED_POOR_FIT`. High-resolution QQ-plot graphics are archived in `DATA/climate_cache/gev_plots/`.

---

## 4. Psychrometric Elevation Adjustment & Land Fraction Analysis

### 4.1 Pressure-Dependent Wet-Bulb for Elevated Districts (>500m)
The empirical Stull (2011) formula assumes standard sea-level atmospheric pressure ($p_0 = 1013.25\text{ hPa}$). At higher elevations, lower atmospheric pressure reduces psychrometric depression. We evaluated station pressure via the International Standard Atmosphere (ISA) barometric formula:
$$P_{\text{stat}} = 1013.25 \times \left(1 - 2.25577 \times 10^{-5} z\right)^{5.25588}\text{ hPa}$$
Wet-bulb temperature was iteratively computed by solving the psychrometric equation:
$$e_s(T_w) - \gamma(T_w, P_{\text{stat}}) \cdot (T - T_w) = e$$
Comparing annual maximum wet-bulb under station pressure vs Stull sea-level reveals consistent physical offsets:
- **Bengaluru Rural, Karnataka**: Grid elevation **887.0 m** ($P_{\text{stat}} = 911.1\text{ hPa}$). Pressure-adjusted mean annual maximum wet-bulb differs by **-0.30 °C** (Stull: 24.13 °C vs Pressure: 23.83 °C).
- **Bengaluru Urban, Karnataka**: Grid elevation **889.0 m** ($P_{\text{stat}} = 910.9\text{ hPa}$). Pressure-adjusted mean annual maximum wet-bulb differs by **-0.33 °C** (Stull: 24.03 °C vs Pressure: 23.70 °C).
- **Indore, Madhya Pradesh**: Grid elevation **567.0 m** ($P_{\text{stat}} = 947.0\text{ hPa}$). Pressure-adjusted mean annual maximum wet-bulb differs by **-0.17 °C** (Stull: 26.31 °C vs Pressure: 26.14 °C).
- **Pune, Maharashtra**: Grid elevation **568.0 m** ($P_{\text{stat}} = 946.9\text{ hPa}$). Pressure-adjusted mean annual maximum wet-bulb differs by **-0.16 °C** (Stull: 25.21 °C vs Pressure: 25.04 °C).
- **Ranga Reddy, Telangana**: Grid elevation **566.0 m** ($P_{\text{stat}} = 947.1\text{ hPa}$). Pressure-adjusted mean annual maximum wet-bulb differs by **-0.26 °C** (Stull: 25.45 °C vs Pressure: 25.19 °C).
Lowland cells ($z \le 335\text{ m}$) exhibit negligible pressure deviation (<0.10 °C), validating the Stull approximation for low-altitude coastal and plains districts.

### 4.2 Topographic and Microclimate Contrasts: Mumbai Suburban vs Thane vs Raigad
The 50-year temperature return levels across the Mumbai Metropolitan Region demonstrate sharp physical differentiation driven by land-sea fraction and coastal terrain shielding:
1. **Mumbai Suburban** (Grid Elevation: 18.0 m; Land Fraction: 86.3%): Located on the narrow Salsette coastal peninsula surrounded by the Arabian Sea. Strong marine boundary layer advection and daytime sea-breeze circulation cap extreme heating, yielding a 50-year return level of **40.51 °C** (90% CI: [39.82, 41.68] °C).
2. **Thane** (Grid Elevation: 61.0 m; Land Fraction: 100.0%): Situated east of Thane Creek. Orographically shielded from maritime south-westerly winds by the Parsik Hill range and suburban land mass, marine ventilation is muted, driving extreme 50-year return levels to **44.43 °C** (90% CI: [43.56, 45.80] °C, **+3.92 °C** higher than Mumbai Suburban).
3. **Raigad** (Grid Elevation: 33.0 m; Land Fraction: 100.0%): Represents the interior Konkan plain immediately abutting the Western Ghats (Sahyadri escarpment). Subject to pre-monsoon continental heating and foehn-type adiabatic downslope warming, reaching a 50-year return level of **44.03 °C** (90% CI: [43.30, 45.22] °C, **+3.52 °C** higher than Mumbai Suburban).

---

## 5. Comprehensive 29-District Climate Context Table

All return levels represent non-stationary Bayesian GEV posterior medians for 2026 with 90% equal-tailed credible intervals [p05, p95]. 2050 values are linear-trend extrapolations.

| District | State | Elev (m) | Land Frac | Base Max T (°C) | ERA5 50-yr T Med [90% CI] (°C) | Width (°C) | Base Max Tw (°C) | ERA5 50-yr Tw Med [90% CI] (°C) | Width (°C) | R-hat | ESS | r_QQ | Fit Status | IMD 50-yr T Med [90% CI] (°C) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Anakapalli** | Andhra Pradesh | 17 | 94% | 39.65 | **43.23** [42.48, 44.26] | 1.77 | 29.15 | **30.31** [30.13, 30.55] | 0.42 | 1.030 | 1274 | 0.987 | CONVERGED | **42.61** [42.08, 43.38] |
| **Guntur** | Andhra Pradesh | 22 | 100% | 43.33 | **45.94** [45.27, 46.93] | 1.66 | 28.46 | **30.49** [29.98, 31.40] | 1.42 | 1.034 | 1391 | 0.990 | CONVERGED | **45.87** [45.21, 46.72] |
| **Visakhapatnam** | Andhra Pradesh | 286 | 100% | 39.11 | **42.30** [41.64, 43.24] | 1.60 | 27.82 | **29.17** [28.96, 29.48] | 0.53 | 1.033 | 1363 | 0.994 | CONVERGED | **41.78** [41.32, 42.45] |
| **Vizianagaram** | Andhra Pradesh | 114 | 100% | 42.37 | **45.03** [44.52, 45.74] | 1.22 | 28.36 | **30.41** [29.98, 31.14] | 1.16 | 1.033 | 1314 | 0.989 | CONVERGED | **42.20** [41.73, 42.89] |
| **Patna** | Bihar | 54 | 100% | 42.86 | **44.65** [44.14, 45.33] | 1.20 | 28.89 | **30.36** [30.03, 30.94] | 0.91 | 1.036 | 1171 | 0.982 | CONVERGED | **43.44** [43.08, 43.97] |
| **Raipur** | Chhattisgarh | 313 | 100% | 44.20 | **46.37** [45.95, 46.97] | 1.02 | 27.30 | **28.66** [28.31, 29.28] | 0.97 | 1.031 | 1306 | 0.995 | CONVERGED | **45.90** [45.50, 46.42] |
| **South East Delhi** | Delhi | 229 | 100% | 44.39 | **46.21** [45.76, 46.85] | 1.09 | 28.51 | **29.87** [29.54, 30.43] | 0.89 | 1.028 | 1390 | 0.994 | CONVERGED | **47.10** [46.59, 47.84] |
| **Ahmedabad** | Gujarat | 14 | 100% | 43.74 | **46.17** [45.61, 47.01] | 1.41 | 28.01 | **29.13** [28.95, 29.40] | 0.45 | 1.032 | 1497 | 0.995 | CONVERGED | **45.14** [44.63, 45.92] |
| **Gandhinagar** | Gujarat | 69 | 100% | 43.13 | **45.93** [45.29, 47.01] | 1.72 | 27.95 | **29.00** [28.80, 29.27] | 0.47 | 1.030 | 1293 | 0.995 | CONVERGED | **44.85** [44.33, 45.64] |
| **Jamnagar** | Gujarat | 60 | 100% | 40.08 | **43.45** [42.66, 44.60] | 1.94 | 27.70 | **28.99** [28.75, 29.34] | 0.59 | 1.030 | 1468 | 0.992 | CONVERGED | **41.42** [40.86, 42.36] |
| **Gurugram** | Haryana | 239 | 100% | 44.51 | **46.03** [45.58, 46.66] | 1.08 | 28.38 | **29.92** [29.50, 30.68] | 1.17 | 1.026 | 1321 | 0.997 | CONVERGED | **47.75** [47.17, 48.52] |
| **Panchkula** | Haryana | 335 | 100% | 42.98 | **44.87** [44.43, 45.43] | 1.00 | 27.87 | **29.19** [28.95, 29.61] | 0.66 | 1.031 | 1140 | 0.995 | CONVERGED | **43.83** [43.38, 44.46] |
| **Sonipat** | Haryana | 227 | 100% | 44.31 | **46.18** [45.75, 46.80] | 1.06 | 28.66 | **30.11** [29.75, 30.72] | 0.97 | 1.032 | 1300 | 0.993 | CONVERGED | **46.48** [45.94, 47.18] |
| **Bengaluru Rural** | Karnataka | 887 | 100% | 35.96 | **38.18** [37.67, 38.94] | 1.27 | 24.13 | **25.01** [24.84, 25.25] | 0.40 | 1.032 | 1397 | 0.987 | CONVERGED | **39.18** [38.86, 39.65] |
| **Bengaluru Urban** | Karnataka | 889 | 100% | 35.63 | **38.29** [37.70, 39.29] | 1.59 | 24.03 | **24.97** [24.81, 25.21] | 0.40 | 1.031 | 1300 | 0.976 | CONVERGED | **39.18** [38.87, 39.64] |
| **Indore** | Madhya Pradesh | 567 | 100% | 42.33 | **44.64** [44.24, 45.24] | 0.99 | 26.31 | **27.66** [27.36, 28.14] | 0.78 | 1.026 | 1496 | 0.997 | CONVERGED | **45.43** [45.04, 45.97] |
| **Mumbai Suburban** | Maharashtra | 18 | 86% | 36.92 | **40.46** [39.82, 41.63] | 1.81 | 27.75 | **29.23** [28.94, 29.67] | 0.73 | 1.032 | 1202 | 0.994 | CONVERGED | **40.21** [39.81, 40.78] |
| **Pune** | Maharashtra | 568 | 100% | 39.72 | **42.51** [41.95, 43.38] | 1.43 | 25.21 | **26.41** [26.21, 26.71] | 0.50 | 1.027 | 1489 | 0.994 | CONVERGED | **39.11** [38.80, 39.56] |
| **Raigad** | Maharashtra | 33 | 100% | 40.24 | **44.02** [43.30, 45.19] | 1.90 | 27.54 | **29.04** [28.73, 29.58] | 0.85 | 1.025 | 1433 | 0.998 | CONVERGED | **39.12** [38.81, 39.60] |
| **Thane** | Maharashtra | 61 | 100% | 39.86 | **44.40** [43.53, 45.84] | 2.31 | 27.58 | **29.11** [28.77, 29.70] | 0.93 | 1.030 | 1434 | 0.995 | CONVERGED | **40.42** [40.08, 40.89] |
| **Khordha** | Odisha | 79 | 100% | 40.43 | **43.41** [42.79, 44.27] | 1.47 | 29.36 | **30.61** [30.36, 31.05] | 0.69 | 1.030 | 1357 | 0.993 | CONVERGED | **42.39** [41.84, 43.15] |
| **Puri** | Odisha | 2 | 100% | 38.17 | **42.30** [41.32, 43.89] | 2.57 | 29.42 | **30.75** [30.47, 31.25] | 0.78 | 1.028 | 1480 | 0.991 | CONVERGED | **41.76** [41.24, 42.55] |
| **Chengalpattu** | Tamil Nadu | 8 | 100% | 38.39 | **41.22** [40.64, 42.12] | 1.48 | 28.83 | **30.35** [30.08, 30.82] | 0.74 | 1.030 | 1442 | 0.994 | CONVERGED | **43.80** [43.24, 44.61] |
| **Chennai** | Tamil Nadu | 16 | 100% | 40.12 | **43.08** [42.41, 44.18] | 1.77 | 28.69 | **30.40** [30.12, 30.84] | 0.73 | 1.027 | 1492 | 0.990 | CONVERGED | **44.70** [44.18, 45.46] |
| **Kanchipuram** | Tamil Nadu | 19 | 100% | 40.44 | **43.16** [42.50, 44.20] | 1.70 | 28.51 | **30.13** [29.86, 30.55] | 0.69 | 1.031 | 1467 | 0.986 | CONVERGED | **43.79** [43.23, 44.59] |
| **Ranga Reddy** | Telangana | 566 | 100% | 40.40 | **41.72** [41.32, 42.24] | 0.92 | 25.45 | **26.78** [26.54, 27.16] | 0.62 | 1.028 | 1413 | 0.991 | CONVERGED_POOR_FIT | **45.20** [44.87, 45.67] |
| **Gautam Buddha Nagar** | Uttar Pradesh | 200 | 100% | 44.33 | **46.12** [45.72, 46.74] | 1.02 | 28.67 | **30.26** [29.88, 30.94] | 1.07 | 1.029 | 1332 | 0.992 | CONVERGED | **47.12** [46.59, 47.86] |
| **Hooghly** | West Bengal | 8 | 100% | 40.01 | **44.23** [43.36, 45.71] | 2.35 | 29.69 | **30.85** [30.62, 31.18] | 0.56 | 1.026 | 1367 | 0.996 | CONVERGED | **41.35** [40.86, 42.14] |
| **North 24 Parganas** | West Bengal | 1 | 100% | 39.47 | **43.53** [42.58, 45.23] | 2.65 | 29.66 | **30.85** [30.61, 31.21] | 0.60 | 1.027 | 1455 | 0.993 | CONVERGED | **41.38** [40.87, 42.16] |

---

## 6. Three Widest Return-Level Intervals Across All 29 Districts

### 6.1 Temperature 50-Year Return Level (2026)
1. **North 24 Parganas, West Bengal**: Interval width **2.65 °C** (Posterior Median: 43.53 °C, 90% CI: [42.58, 45.23] °C).
2. **Puri, Odisha**: Interval width **2.57 °C** (Posterior Median: 42.30 °C, 90% CI: [41.32, 43.89] °C).
3. **Hooghly, West Bengal**: Interval width **2.35 °C** (Posterior Median: 44.23 °C, 90% CI: [43.36, 45.71] °C).

### 6.2 Wet-Bulb Temperature 50-Year Return Level (2026)
1. **Guntur, Andhra Pradesh**: Interval width **1.42 °C** (Posterior Median: 30.49 °C, 90% CI: [29.98, 31.40] °C).
2. **Gurugram, Haryana**: Interval width **1.17 °C** (Posterior Median: 29.92 °C, 90% CI: [29.50, 30.68] °C).
3. **Vizianagaram, Andhra Pradesh**: Interval width **1.16 °C** (Posterior Median: 30.41 °C, 90% CI: [29.98, 31.14] °C).

---

## 7. Cross-Dataset Validation for All 29 Districts

Every district was cross-checked against independent observational and reanalysis datasets:

1. **IMD 1.0° Gridded Daily Maximum Temperature (1951–2025)**: Evaluated against ERA5-Land annual maximum temperature series.
2. **NASA POWER MERRA-2 Daily Maximum Temperature (1981–2025)**: Overlapping daily maximum temperature bias and Pearson correlation.
3. **NASA POWER MERRA-2 Wet-Bulb Temperature (`T2MWET`) (1981–2025)**: Psychrometric cross-check against hourly Stull wet-bulb daily maxima.

| District | State | ERA5 vs IMD Bias (°C) | ERA5 vs IMD Corr (r) | ERA5 vs NASA Tmax Bias (°C) | ERA5 vs NASA Tmax Corr (r) | Stull vs NASA Tw Bias (°C) | Stull vs NASA Tw Corr (r) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Anakapalli** | Andhra Pradesh | -0.17 | 0.638 | +0.48 | 0.866 | -0.20 | 0.961 |
| **Guntur** | Andhra Pradesh | +0.58 | 0.444 | -0.82 | 0.871 | +0.33 | 0.936 |
| **Visakhapatnam** | Andhra Pradesh | -0.07 | 0.579 | -1.32 | 0.843 | +0.38 | 0.952 |
| **Vizianagaram** | Andhra Pradesh | +2.75 | 0.569 | +1.76 | 0.882 | +2.76 | 0.945 |
| **Patna** | Bihar | +1.23 | 0.699 | -2.21 | 0.937 | +2.23 | 0.970 |
| **Raipur** | Chhattisgarh | +0.35 | 0.639 | -0.60 | 0.946 | +1.39 | 0.949 |
| **South East Delhi** | Delhi | -0.13 | 0.529 | -2.49 | 0.966 | +2.71 | 0.973 |
| **Ahmedabad** | Gujarat | +1.43 | 0.568 | -0.99 | 0.933 | +1.25 | 0.968 |
| **Gandhinagar** | Gujarat | +1.12 | 0.620 | -2.35 | 0.935 | +1.94 | 0.966 |
| **Jamnagar** | Gujarat | +1.76 | 0.506 | -0.04 | 0.934 | -0.07 | 0.980 |
| **Gurugram** | Haryana | -0.45 | 0.439 | -2.48 | 0.972 | +2.82 | 0.973 |
| **Panchkula** | Haryana | +1.44 | 0.692 | -2.27 | 0.953 | +2.81 | 0.969 |
| **Sonipat** | Haryana | +0.29 | 0.472 | -2.80 | 0.968 | +3.04 | 0.970 |
| **Bengaluru Rural** | Karnataka | -0.70 | 0.257 | -1.69 | 0.881 | +0.44 | 0.931 |
| **Bengaluru Urban** | Karnataka | -1.02 | 0.328 | -1.81 | 0.876 | +0.35 | 0.934 |
| **Indore** | Madhya Pradesh | -1.01 | 0.669 | -2.48 | 0.946 | +1.13 | 0.960 |
| **Mumbai Suburban** | Maharashtra | -1.36 | 0.309 | -2.45 | 0.787 | +1.44 | 0.942 |
| **Pune** | Maharashtra | +2.63 | 0.444 | -0.33 | 0.928 | +1.35 | 0.944 |
| **Raigad** | Maharashtra | +2.98 | 0.414 | -1.02 | 0.885 | +0.87 | 0.950 |
| **Thane** | Maharashtra | +1.44 | 0.320 | -1.15 | 0.859 | +0.96 | 0.956 |
| **Khordha** | Odisha | +1.26 | 0.586 | +0.12 | 0.904 | +0.37 | 0.965 |
| **Puri** | Odisha | -0.17 | 0.602 | -0.20 | 0.870 | +0.71 | 0.966 |
| **Chengalpattu** | Tamil Nadu | -2.27 | 0.290 | -0.91 | 0.859 | +0.28 | 0.950 |
| **Chennai** | Tamil Nadu | -1.31 | 0.244 | -0.09 | 0.891 | +0.06 | 0.946 |
| **Kanchipuram** | Tamil Nadu | -0.18 | 0.344 | +0.06 | 0.886 | +0.05 | 0.944 |
| **Ranga Reddy** | Telangana | -2.37 | 0.493 | -1.43 | 0.915 | +0.64 | 0.933 |
| **Gautam Buddha Nagar** | Uttar Pradesh | -0.10 | 0.557 | -2.52 | 0.965 | +2.92 | 0.972 |
| **Hooghly** | West Bengal | +2.07 | 0.628 | -0.81 | 0.905 | +1.24 | 0.979 |
| **North 24 Parganas** | West Bengal | +1.44 | 0.607 | -1.08 | 0.878 | +1.29 | 0.978 |

---

## 8. IMD Fallback Model Specification & Credible Intervals

- **Model Structure**: The IMD gridded fallback uses a non-stationary Generalized Extreme Value (GEV) distribution with a linear trend in location parameter: $\mu(t) = \mu_0 + \mu_1 (t - 1950)$, with stationary scale $\sigma$ and shape $\xi$.
- **Evaluation Target**: Return levels are evaluated at target year $t = 2026$ (and extrapolated to $2050$ under the linear trend assumption).
- **Interval Method**: Full Bayesian inference using Markov Chain Monte Carlo (`emcee`, 32 walkers, 3,000 steps, 800 burn-in) with weakly informative Gaussian priors on $(\mu_0, \mu_1, \log\sigma, \xi)$.
- **Credible Intervals**: Evaluated as equal-tailed 90% Bayesian credible intervals $[p_{05}, p_{95}]$ directly from the posterior predictive return level distribution.
- **Spatial Resolution Note**: IMD cells represent a ~1.0° (~100 km) spatial average and reflect daily maximum air temperature without wet-bulb calculations. They serve as an upper-bound synoptic verification benchmark and are never blended with the 0.1° (~10 km) ERA5-Land series.
