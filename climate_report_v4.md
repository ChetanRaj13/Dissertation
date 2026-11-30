# Technical Report: Regional Climate Context & Extreme Value Analysis for 29 Data-Centre Hosting Districts in India (Phase 1, Version 4.0)

**Date**: November 2026  
**Document Version**: 4.0 (Full Convergence Audit; Strict R-hat <= 1.01 Rule; Comprehensive NASA Cross-Check; Hypothesis-Framed Microclimates)  
**Scope**: Regional climate context (~10 km grid scale) across 29 data-centre hosting districts identified in `district_energy_matching_v3.csv`.

---

## 1. Executive Summary & Core Rules

This technical report establishes a historical temperature and humidity baseline (1950–2025) and non-stationary extreme value characterization (50-year return levels) for all 29 data-centre hosting districts in India.

> [!IMPORTANT]
> **Essential Context & Boundaries**:
> 1. **Context Data, Not a Risk Score**: This dataset provides regional atmospheric context (~10 km scale). It is strictly non-evaluative and must never be combined with energy scores, groundwater scores, or composite risk indices.
> 2. **Macroclimate vs Microclimate**: Reanalysis grid cells represent regional background conditions (~10 km resolution). They do not resolve urban heat islands (UHI), building canyons, or site-level microclimates, and must not be used as ASHRAE engineering design sizing values.
> 3. **No Forecasts**: All 50-year return levels for 2026 and 2050 reflect statistical extreme value theory (GEV with linear trend in location parameter). The 2050 figures are strictly linear-trend extrapolations and not dynamic climate forecasts.
> 4. **Strict Code Lineage**: Every statistic and metric reported originates directly from executed Python analysis (`scratch/run_full_v4_pipeline.py`).
> 5. **Clean Separation of Fallback Data**: Coarse 1.0° IMD gridded fallback values (~100 km cell, temperature only) are kept in separate dedicated columns and never mixed into ERA5-Land columns.

---

## 2. Dataset Status & Provenance

- **Total Hosting Districts**: 29
- **Completed ERA5-Land Hourly Districts**: **29 of 29** districts (100% complete).
- **Pending Districts**: **0 of 29** districts.
- **Data Completeness**: 76 complete historical years (1950–2025; 666,168 hourly records per district) across all 29 districts.
- **Attribution**: ERA5-Land reanalysis hourly meteorology provided by ECMWF via Open-Meteo.com under CC BY 4.0; NASA POWER MERRA-2 daily meteorology (1981–2025); IMD 1.0° daily gridded temperature (1951–2025; Nandi, Patel and Swain 2022, doi:10.5281/zenodo.7205414).

---

## 3. MCMC Convergence, Effective Sample Size & Goodness-of-Fit

### 3.1 Strict R-hat <= 1.01 Protocol & MCMC Architecture
In Version 4.0, the Gelman-Rubin convergence criterion is strictly enforced at $\hat{R} \le 1.01$ across all parameters:
- **MCMC Architecture**: 48 ensemble walkers running 10,000 steps per chain (2,500 burn-in, yielding 7,500 used steps per walker; total draws = 360,000) using `emcee`.
- **Steps Used Expansion**: 7,500 steps used represents a >3.4x expansion over the 2,200 steps used in v3, allowing thorough exploration of the parameter space.
- **R-hat Calculation**: Computed via `arviz.rhat()` directly on the walker chains across all four parameters $(\mu_0, \mu_1, \log\sigma, \xi)$ for both Temperature and Wet-Bulb fits.
- **Effective Sample Size (ESS)**: Computed from integrated autocorrelation time ($\tau_{\text{int}}$) via `emcee.get_autocorr_time(quiet=True)`: $\text{ESS}_{\text{eff}} = (N_{\text{used}} \times W) / \tau_{\text{int}}$. All fits comfortably exceed the required $\text{ESS} \ge 400$ threshold.
- **Classification Protocol**:
  - `CONVERGED`: $\hat{R} \le 1.01$, $\text{ESS} \ge 400$, and $r_{QQ} \ge 0.95$.
  - `MARGINAL`: $\hat{R} > 1.01$, $\text{ESS} \ge 400$, and $r_{QQ} \ge 0.95$.
  - `CONVERGED_POOR_FIT`: $\hat{R} \le 1.01$, $\text{ESS} \ge 400$, and $r_{QQ} < 0.95$.
  - `MARGINAL_POOR_FIT`: $\hat{R} > 1.01$, $\text{ESS} \ge 400$, and $r_{QQ} < 0.95$.
  - `NOT RELIABLE`: $\text{ESS} < 400$.

**Audit Summary**: Across all 29 districts:
- `CONVERGED`: 27 districts
- `MARGINAL`: 1 districts
- `CONVERGED_POOR_FIT`: 1 districts
- Districts with R-hat > 1.01: Raipur
- Districts with r_QQ < 0.95: Ranga Reddy

---

## 4. Psychrometric Elevation Adjustment & Coastal Topography Hypotheses

### 4.1 Pressure-Dependent Wet-Bulb for Elevated Districts (>500m)
The Stull (2011) empirical formulation assumes standard sea-level pressure ($p_0 = 1013.25\text{ hPa}$). In elevated districts, reduced station pressure lowers the psychrometric constant $\gamma$, which increases psychrometric depression and results in true wet-bulb temperatures being lower than sea-level Stull estimates:
- **Bengaluru Rural, Karnataka**: Grid elevation **887.0 m** ($P_{\text{stat}} = 911.1\text{ hPa}$). Pressure-adjusted mean annual maximum wet-bulb differs by **-0.30 °C** (Stull: 24.13 °C vs Pressure: 23.83 °C).
- **Bengaluru Urban, Karnataka**: Grid elevation **889.0 m** ($P_{\text{stat}} = 910.9\text{ hPa}$). Pressure-adjusted mean annual maximum wet-bulb differs by **-0.33 °C** (Stull: 24.03 °C vs Pressure: 23.70 °C).
- **Indore, Madhya Pradesh**: Grid elevation **567.0 m** ($P_{\text{stat}} = 947.0\text{ hPa}$). Pressure-adjusted mean annual maximum wet-bulb differs by **-0.17 °C** (Stull: 26.31 °C vs Pressure: 26.14 °C).
- **Pune, Maharashtra**: Grid elevation **568.0 m** ($P_{\text{stat}} = 946.9\text{ hPa}$). Pressure-adjusted mean annual maximum wet-bulb differs by **-0.16 °C** (Stull: 25.21 °C vs Pressure: 25.04 °C).
- **Ranga Reddy, Telangana**: Grid elevation **566.0 m** ($P_{\text{stat}} = 947.1\text{ hPa}$). Pressure-adjusted mean annual maximum wet-bulb differs by **-0.26 °C** (Stull: 25.45 °C vs Pressure: 25.19 °C).
Lowland cells ($z \le 335\text{ m}$) exhibit negligible pressure deviation (<0.10 °C), validating the Stull sea-level approximation for coastal and plains districts.

### 4.2 Hypotheses on Topographic and Microclimate Contrasts: Mumbai Suburban vs Thane vs Raigad
> [!NOTE]
> **Caveat on Cell Averaging & Land Fractions**: The ERA5-Land grid cell for Mumbai Suburban is centered on coastal terrain with a **land fraction of 86.3%** (13.7% open water). Furthermore, ERA5 daily maximum temperature runs **2.45 °C below NASA MERRA-2** in this cell. Therefore, the 50-year return level for Mumbai Suburban is likely an underestimate of actual conditions in dense, inland urban building canyons.
1. **Mumbai Suburban** (Elevation: 18.0 m; Land Fraction: 86.3%): 50-year return level is **40.48 °C** (90% CI: [39.82, 41.61] °C). **Hypothesis (unverified)**: Marine boundary layer advection and daytime sea-breeze ventilation moderate peak daytime temperatures, though open-water contamination in the 0.1° cell dampens extreme values.
2. **Thane** (Elevation: 61.0 m; Land Fraction: 100.0%): 50-year return level is **44.43 °C** (90% CI: [43.56, 45.86] °C; **+3.95 °C** vs Mumbai Suburban). **Hypothesis (unverified)**: Orographic shielding by the Parsik Hill range attenuates maritime ventilation, causing thermal stagnation and enhanced solar heating over the contiguous urban landmass.
3. **Raigad** (Elevation: 33.0 m; Land Fraction: 100.0%): 50-year return level is **44.02 °C** (90% CI: [43.30, 45.18] °C; **+3.54 °C** vs Mumbai Suburban). **Hypothesis (unverified)**: Situated on the interior Konkan plain at the foot of the Western Ghats (Sahyadri escarpment), adiabatic compression from downslope foehn-type winds during pre-monsoon heat spells intensifies peak extremes.

---

## 5. Comprehensive 29-District Climate Context Table (v4)

All return levels represent non-stationary Bayesian GEV posterior medians for 2026 with 90% equal-tailed credible intervals [p05, p95]. 2050 values are linear-trend extrapolations.

| District | State | Elev (m) | Land Frac | Base Max T (°C) | ERA5 50-yr T Med [90% CI] (°C) | Width (°C) | R-hat (T) | Base Max Tw (°C) | ERA5 50-yr Tw Med [90% CI] (°C) | Width (°C) | R-hat (Tw) | ESS | r_QQ (min) | Fit Status | IMD 50-yr T Med [90% CI] (°C) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Anakapalli** | Andhra Pradesh | 17 | 94% | 39.65 | **43.24** [42.48, 44.32] | 1.83 | 1.0078 | 29.15 | **30.30** [30.13, 30.56] | 0.44 | 1.0069 | 6820 | 0.987 | `CONVERGED` | **42.62** [42.08, 43.39] |
| **Guntur** | Andhra Pradesh | 22 | 100% | 43.33 | **45.92** [45.26, 46.93] | 1.67 | 1.0085 | 28.46 | **30.51** [29.99, 31.46] | 1.47 | 1.0083 | 7249 | 0.990 | `CONVERGED` | **45.87** [45.21, 46.69] |
| **Visakhapatnam** | Andhra Pradesh | 286 | 100% | 39.11 | **42.30** [41.62, 43.22] | 1.61 | 1.0072 | 27.82 | **29.17** [28.96, 29.48] | 0.52 | 1.0069 | 6870 | 0.993 | `CONVERGED` | **41.77** [41.31, 42.43] |
| **Vizianagaram** | Andhra Pradesh | 114 | 100% | 42.37 | **45.03** [44.53, 45.73] | 1.20 | 1.0092 | 28.36 | **30.42** [29.98, 31.14] | 1.16 | 1.0067 | 6925 | 0.989 | `CONVERGED` | **42.21** [41.73, 42.92] |
| **Patna** | Bihar | 54 | 100% | 42.86 | **44.65** [44.14, 45.35] | 1.21 | 1.0091 | 28.89 | **30.36** [30.03, 30.91] | 0.88 | 1.0080 | 5307 | 0.982 | `CONVERGED` | **43.43** [43.08, 43.96] |
| **Raipur** | Chhattisgarh | 313 | 100% | 44.20 | **46.37** [45.95, 46.97] | 1.02 | 1.0102 | 27.30 | **28.66** [28.31, 29.29] | 0.98 | 1.0061 | 5540 | 0.993 | `MARGINAL` | **45.91** [45.52, 46.43] |
| **South East Delhi** | Delhi | 229 | 100% | 44.39 | **46.20** [45.77, 46.85] | 1.09 | 1.0075 | 28.51 | **29.88** [29.55, 30.44] | 0.89 | 1.0081 | 6840 | 0.985 | `CONVERGED` | **47.11** [46.59, 47.85] |
| **Ahmedabad** | Gujarat | 14 | 100% | 43.74 | **46.17** [45.62, 47.05] | 1.42 | 1.0069 | 28.01 | **29.13** [28.96, 29.39] | 0.43 | 1.0082 | 7151 | 0.992 | `CONVERGED` | **45.12** [44.61, 45.88] |
| **Gandhinagar** | Gujarat | 69 | 100% | 43.13 | **45.93** [45.29, 46.99] | 1.69 | 1.0069 | 27.95 | **28.99** [28.79, 29.27] | 0.48 | 1.0080 | 6705 | 0.989 | `CONVERGED` | **44.85** [44.32, 45.63] |
| **Jamnagar** | Gujarat | 60 | 100% | 40.08 | **43.46** [42.66, 44.60] | 1.94 | 1.0073 | 27.70 | **29.00** [28.76, 29.36] | 0.60 | 1.0093 | 7369 | 0.992 | `CONVERGED` | **41.43** [40.87, 42.35] |
| **Gurugram** | Haryana | 239 | 100% | 44.51 | **46.02** [45.57, 46.62] | 1.05 | 1.0078 | 28.38 | **29.90** [29.50, 30.66] | 1.16 | 1.0071 | 7003 | 0.996 | `CONVERGED` | **47.73** [47.18, 48.49] |
| **Panchkula** | Haryana | 335 | 100% | 42.98 | **44.87** [44.43, 45.43] | 1.00 | 1.0080 | 27.87 | **29.19** [28.94, 29.64] | 0.69 | 1.0089 | 6301 | 0.983 | `CONVERGED` | **43.83** [43.38, 44.47] |
| **Sonipat** | Haryana | 227 | 100% | 44.31 | **46.18** [45.74, 46.80] | 1.06 | 1.0086 | 28.66 | **30.10** [29.75, 30.69] | 0.94 | 1.0081 | 6875 | 0.993 | `CONVERGED` | **46.49** [45.94, 47.18] |
| **Bengaluru Rural** | Karnataka | 887 | 100% | 35.96 | **38.17** [37.67, 38.95] | 1.28 | 1.0077 | 24.13 | **25.01** [24.84, 25.25] | 0.40 | 1.0081 | 7318 | 0.987 | `CONVERGED` | **39.18** [38.86, 39.65] |
| **Bengaluru Urban** | Karnataka | 889 | 100% | 35.63 | **38.30** [37.69, 39.28] | 1.59 | 1.0084 | 24.03 | **24.97** [24.81, 25.21] | 0.40 | 1.0070 | 7143 | 0.977 | `CONVERGED` | **39.18** [38.86, 39.65] |
| **Indore** | Madhya Pradesh | 567 | 100% | 42.33 | **44.64** [44.24, 45.25] | 1.01 | 1.0075 | 26.31 | **27.65** [27.36, 28.16] | 0.80 | 1.0078 | 7100 | 0.991 | `CONVERGED` | **45.43** [45.04, 45.95] |
| **Mumbai Suburban** | Maharashtra | 18 | 86% | 36.92 | **40.48** [39.82, 41.61] | 1.79 | 1.0079 | 27.75 | **29.23** [28.94, 29.67] | 0.74 | 1.0076 | 7228 | 0.990 | `CONVERGED` | **40.22** [39.82, 40.80] |
| **Pune** | Maharashtra | 568 | 100% | 39.72 | **42.49** [41.94, 43.36] | 1.42 | 1.0068 | 25.21 | **26.41** [26.21, 26.71] | 0.49 | 1.0079 | 6867 | 0.994 | `CONVERGED` | **39.12** [38.80, 39.59] |
| **Raigad** | Maharashtra | 33 | 100% | 40.24 | **44.02** [43.30, 45.18] | 1.88 | 1.0088 | 27.54 | **29.04** [28.72, 29.59] | 0.87 | 1.0063 | 7246 | 0.981 | `CONVERGED` | **39.12** [38.81, 39.59] |
| **Thane** | Maharashtra | 61 | 100% | 39.86 | **44.43** [43.56, 45.86] | 2.30 | 1.0058 | 27.58 | **29.10** [28.77, 29.67] | 0.90 | 1.0073 | 7402 | 0.990 | `CONVERGED` | **40.40** [40.07, 40.88] |
| **Khordha** | Odisha | 79 | 100% | 40.43 | **43.40** [42.78, 44.24] | 1.46 | 1.0071 | 29.36 | **30.61** [30.37, 31.04] | 0.67 | 1.0068 | 6312 | 0.992 | `CONVERGED` | **42.36** [41.83, 43.13] |
| **Puri** | Odisha | 2 | 100% | 38.17 | **42.32** [41.33, 43.87] | 2.54 | 1.0071 | 29.42 | **30.75** [30.47, 31.23] | 0.76 | 1.0080 | 7181 | 0.991 | `CONVERGED` | **41.76** [41.24, 42.59] |
| **Chengalpattu** | Tamil Nadu | 8 | 100% | 38.39 | **41.21** [40.64, 42.09] | 1.45 | 1.0081 | 28.83 | **30.35** [30.08, 30.80] | 0.72 | 1.0065 | 6951 | 0.979 | `CONVERGED` | **43.79** [43.23, 44.58] |
| **Chennai** | Tamil Nadu | 16 | 100% | 40.12 | **43.06** [42.39, 44.18] | 1.79 | 1.0069 | 28.69 | **30.39** [30.13, 30.84] | 0.71 | 1.0072 | 7272 | 0.989 | `CONVERGED` | **44.70** [44.17, 45.44] |
| **Kanchipuram** | Tamil Nadu | 19 | 100% | 40.44 | **43.13** [42.49, 44.22] | 1.73 | 1.0074 | 28.51 | **30.13** [29.86, 30.56] | 0.69 | 1.0064 | 6807 | 0.986 | `CONVERGED` | **43.80** [43.25, 44.58] |
| **Ranga Reddy** | Telangana | 566 | 100% | 40.40 | **41.71** [41.31, 42.24] | 0.93 | 1.0070 | 25.45 | **26.78** [26.53, 27.15] | 0.62 | 1.0083 | 6594 | 0.941 | `CONVERGED_POOR_FIT` | **45.19** [44.86, 45.66] |
| **Gautam Buddha Nagar** | Uttar Pradesh | 200 | 100% | 44.33 | **46.12** [45.73, 46.73] | 1.01 | 1.0084 | 28.67 | **30.27** [29.88, 31.00] | 1.13 | 1.0069 | 6938 | 0.988 | `CONVERGED` | **47.12** [46.59, 47.85] |
| **Hooghly** | West Bengal | 8 | 100% | 40.01 | **44.27** [43.40, 45.78] | 2.38 | 1.0086 | 29.69 | **30.84** [30.62, 31.18] | 0.56 | 1.0068 | 6656 | 0.995 | `CONVERGED` | **41.36** [40.86, 42.15] |
| **North 24 Parganas** | West Bengal | 1 | 100% | 39.47 | **43.54** [42.57, 45.30] | 2.73 | 1.0091 | 29.66 | **30.85** [30.61, 31.23] | 0.62 | 1.0068 | 6834 | 0.993 | `CONVERGED` | **41.36** [40.86, 42.15] |

---

## 6. Three Widest Return-Level Intervals Across All 29 Districts

### 6.1 Temperature 50-Year Return Level (2026)
1. **North 24 Parganas, West Bengal**: Interval width **2.73 °C** (Posterior Median: 43.54 °C, 90% CI: [42.57, 45.30] °C).
2. **Puri, Odisha**: Interval width **2.54 °C** (Posterior Median: 42.32 °C, 90% CI: [41.33, 43.87] °C).
3. **Hooghly, West Bengal**: Interval width **2.38 °C** (Posterior Median: 44.27 °C, 90% CI: [43.40, 45.78] °C).

### 6.2 Wet-Bulb Temperature 50-Year Return Level (2026)
1. **Guntur, Andhra Pradesh**: Interval width **1.47 °C** (Posterior Median: 30.51 °C, 90% CI: [29.99, 31.46] °C).
2. **Vizianagaram, Andhra Pradesh**: Interval width **1.16 °C** (Posterior Median: 30.42 °C, 90% CI: [29.98, 31.14] °C).
3. **Gurugram, Haryana**: Interval width **1.16 °C** (Posterior Median: 29.90 °C, 90% CI: [29.50, 30.66] °C).

---

## 7. NASA POWER Cross-Check & Psychrometric Discrepancy Analysis

### 7.1 Cross-Check Summary Across All 29 Districts
Across all 29 data-centre hosting districts, daily comparisons between ERA5-Land Stull wet-bulb and NASA POWER MERRA-2 `T2MWET` (1981–2025; 16,436 days) yield:
- **Wet-Bulb Bias (Stull - NASA)**: Min = **-0.20 °C**, Mean = **+1.22 °C**, Max = **+3.04 °C**.
- **Wet-Bulb Correlation (r)**: Min = **0.931**, Mean = **0.957**, Max = **0.980**.
- **Temperature Bias (ERA5 - NASA Tmax)**: Min = **-2.80 °C**, Mean = **-1.17 °C**, Max = **+1.76 °C**.
- **Temperature Correlation (r)**: Min = **0.787**, Mean = **0.905**, Max = **0.972**.

### 7.2 Districts with Substantial Psychrometric Divergence (>2.5 °C)
Stull wet-bulb temperature is substantially warmer than NASA POWER MERRA-2 `T2MWET` by more than **2.5 °C** in five districts:
- **Sonipat, Haryana**: Stull vs NASA Tw Bias = **+3.04 °C** (Correlation $r = 0.970$; Flag = `HIGH`)
- **Gautam Buddha Nagar, Uttar Pradesh**: Stull vs NASA Tw Bias = **+2.92 °C** (Correlation $r = 0.972$; Flag = `HIGH`)
- **Gurugram, Haryana**: Stull vs NASA Tw Bias = **+2.82 °C** (Correlation $r = 0.973$; Flag = `HIGH`)
- **Panchkula, Haryana**: Stull vs NASA Tw Bias = **+2.81 °C** (Correlation $r = 0.969$; Flag = `HIGH`)
- **Vizianagaram, Andhra Pradesh**: Stull vs NASA Tw Bias = **+2.76 °C** (Correlation $r = 0.945$; Flag = `HIGH`)
- **South East Delhi, Delhi**: Stull vs NASA Tw Bias = **+2.71 °C** (Correlation $r = 0.973$; Flag = `HIGH`)

**Known Reasons and Verification Status**:
1. **MERRA-2 Underestimation of Peak Diurnal Extremes (Unverified Hypothesis)**: MERRA-2 assimilates synoptic observations at coarse spatial resolution (~0.5° × 0.625°), smoothing extreme afternoon heat and boundary layer humidity peaks. Consequently, NASA daily maximum wet-bulb runs structurally lower than hourly reanalysis.
2. **Stull Empirical Approximation Error (Unverified Hypothesis)**: The Stull (2011) equation is an empirical polynomial fit calibrated against psychrometric tables under mid-latitude conditions. At extreme continental heat combined with pre-monsoon advection (high temperature and moderate RH in northern India plains), Stull's polynomial formula may overpredict psychrometric depression relative to full thermodynamic balance equations.
3. **Operational Flag**: A dedicated column `wetbulb_nasa_bias_flag` is set to `'HIGH'` for districts where bias exceeds 2.0 °C (10 districts), alerting downstream analysts not to treat the Stull figure as absolute engineering design truth.

### 7.3 Data Pipeline Bug Correction (`fix_nasa_cross_checks.py`)
In the initial Version 3.0 run, the cross-check table reported `+nan` for NASA comparisons across all 29 districts. Investigation revealed an index type mismatch:
- **Cause**: ERA5 daily maxima used a `pd.DatetimeIndex` (Timestamp objects), whereas NASA POWER JSON returned dictionary keys formatted as date strings `YYYYMMDD` (e.g. `'19810101'`). Direct DataFrame joining without parsing the string keys resulted in zero matching dates upon `.dropna()`.
- **Correction**: In `fix_nasa_cross_checks.py` (and incorporated natively into v4), NASA keys were explicitly converted via `pd.to_datetime(nasa_tmax.index, format='%Y%m%d')`, restoring complete temporal intersection (1981–2025; 16,436 days per district).

### 7.4 Complete 29-District NASA Cross-Check Table (Sorted by Wet-Bulb Bias)

| District | State | Stull vs NASA Tw Bias (°C) | Tw Corr (r) | Bias Flag (>2.0°C) | ERA5 vs NASA Tmax Bias (°C) | Tmax Corr (r) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **Sonipat** | Haryana | **+3.04** | 0.970 | `HIGH` | -2.80 | 0.968 |
| **Gautam Buddha Nagar** | Uttar Pradesh | **+2.92** | 0.972 | `HIGH` | -2.52 | 0.965 |
| **Gurugram** | Haryana | **+2.82** | 0.973 | `HIGH` | -2.48 | 0.972 |
| **Panchkula** | Haryana | **+2.81** | 0.969 | `HIGH` | -2.27 | 0.953 |
| **Vizianagaram** | Andhra Pradesh | **+2.76** | 0.945 | `HIGH` | +1.76 | 0.882 |
| **South East Delhi** | Delhi | **+2.71** | 0.973 | `HIGH` | -2.49 | 0.966 |
| **Patna** | Bihar | **+2.23** | 0.970 | `HIGH` | -2.21 | 0.937 |
| **Gandhinagar** | Gujarat | **+1.94** | 0.966 | `OK` | -2.35 | 0.935 |
| **Mumbai Suburban** | Maharashtra | **+1.44** | 0.942 | `OK` | -2.45 | 0.787 |
| **Raipur** | Chhattisgarh | **+1.39** | 0.949 | `OK` | -0.60 | 0.946 |
| **Pune** | Maharashtra | **+1.35** | 0.944 | `OK` | -0.33 | 0.928 |
| **North 24 Parganas** | West Bengal | **+1.29** | 0.978 | `OK` | -1.08 | 0.878 |
| **Ahmedabad** | Gujarat | **+1.25** | 0.968 | `OK` | -0.99 | 0.933 |
| **Hooghly** | West Bengal | **+1.24** | 0.979 | `OK` | -0.81 | 0.905 |
| **Indore** | Madhya Pradesh | **+1.13** | 0.960 | `OK` | -2.48 | 0.946 |
| **Thane** | Maharashtra | **+0.96** | 0.956 | `OK` | -1.15 | 0.859 |
| **Raigad** | Maharashtra | **+0.87** | 0.950 | `OK` | -1.02 | 0.885 |
| **Puri** | Odisha | **+0.71** | 0.966 | `OK` | -0.20 | 0.870 |
| **Ranga Reddy** | Telangana | **+0.64** | 0.933 | `OK` | -1.43 | 0.915 |
| **Bengaluru Rural** | Karnataka | **+0.44** | 0.931 | `OK` | -1.69 | 0.881 |
| **Visakhapatnam** | Andhra Pradesh | **+0.38** | 0.952 | `OK` | -1.32 | 0.843 |
| **Khordha** | Odisha | **+0.37** | 0.965 | `OK` | +0.12 | 0.904 |
| **Bengaluru Urban** | Karnataka | **+0.35** | 0.934 | `OK` | -1.81 | 0.876 |
| **Guntur** | Andhra Pradesh | **+0.33** | 0.936 | `OK` | -0.82 | 0.871 |
| **Chengalpattu** | Tamil Nadu | **+0.28** | 0.950 | `OK` | -0.91 | 0.859 |
| **Chennai** | Tamil Nadu | **+0.06** | 0.946 | `OK` | -0.09 | 0.891 |
| **Kanchipuram** | Tamil Nadu | **+0.05** | 0.944 | `OK` | +0.06 | 0.886 |
| **Jamnagar** | Gujarat | **-0.07** | 0.980 | `OK` | -0.04 | 0.934 |
| **Anakapalli** | Andhra Pradesh | **-0.20** | 0.961 | `OK` | +0.48 | 0.866 |

---

## 8. IMD Fallback Model Specification & Credible Intervals

- **Model Structure**: The IMD gridded fallback uses a non-stationary Generalized Extreme Value (GEV) distribution with a linear trend in location parameter: $\mu(t) = \mu_0 + \mu_1 (t - 1950)$, with stationary scale $\sigma$ and shape $\xi$.
- **Evaluation Target**: Return levels are evaluated at target year $t = 2026$ (and extrapolated to $2050$ under the linear trend assumption).
- **Interval Method**: Full Bayesian inference using Markov Chain Monte Carlo (`emcee`, 48 walkers, 10,000 steps, 2,500 burn-in) with weakly informative Gaussian priors on $(\mu_0, \mu_1, \log\sigma, \xi)$.
- **Credible Intervals**: Evaluated as equal-tailed 90% Bayesian credible intervals $[p_{05}, p_{95}]$ directly from the posterior predictive return level distribution.
- **MCMC Diagnostics for IMD Fallback**: Across all 29 districts, maximum R-hat for IMD fallback fits is **1.0094** (all <= 1.01), and minimum bulk ESS is **5336** (well above 400).
- **Spatial Resolution Note**: IMD cells represent a ~1.0° (~100 km) spatial average and reflect daily maximum air temperature without wet-bulb calculations. They serve as an upper-bound synoptic verification benchmark and are never blended with the 0.1° (~10 km) ERA5-Land series.
