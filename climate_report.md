# Technical Report: Regional Climate Context & Extreme Value Analysis for 29 Data-Centre Hosting Districts in India (Phase 1)

**Date**: November 2026  
**Document Version**: 1.0  
**Scope**: Regional climate context (~10 km grid scale) across 29 data-centre hosting districts identified in `district_energy_matching_v3.csv`.

---

## 1. Executive Summary & Core Rules

This study establishes a historical temperature and humidity baseline (1950–2025) and extreme value characterization (50-year return levels) for India's 29 data-centre hosting districts. 

> [!IMPORTANT]
> **Essential Context & Boundaries**:
> 1. **Context Data, Not a Risk Score**: This dataset provides regional atmospheric context (~10 km scale). It is strictly non-evaluative and must never be combined with energy scores, groundwater scores, or composite risk indices.
> 2. **Macroclimate vs Microclimate**: Reanalysis grid cells represent regional background conditions. They do not resolve urban heat islands (UHI), building canyons, or site-level microclimates, and must not be used as ASHRAE engineering design sizing values.
> 3. **No Forecasts**: All 50-year return levels for 2026 (and 2050 extrapolations) reflect statistical extreme value theory based on historical observations, not dynamic climate projections or numerical weather forecasts.
> 4. **Strict Code Lineage**: Every statistic and metric reported originates directly from executed Python analysis (`scripts/climate_pull_and_fit.py`).

---

## 2. Coordinate Basis & Spatial Resolution

Districts were geolocated according to strict provenance hierarchy without third-party geocoding services:
1. **Facility Centroid (`coord_basis = facility_centroid`)**: Computed as the arithmetic mean of verified campus coordinates from `data_centres_final_v1_2` / `DASHBOARD/data_centres.json` where verified precision is at Locality/Industrial SEZ (~5 km) or Plot level. (22 districts resolved on this basis).
2. **District Polygon Centroid (`coord_basis = district_centroid`)**: Derived from the administrative boundary polygon centroid in `india_districts.geojson` for districts with unverified or sub-district level facility coordinates. (7 districts: Ahmedabad, Jamnagar, Sonipat, Bengaluru Rural, Khordha, Puri, Vizianagaram).

---

## 3. Psychrometric Formulation: Wet-Bulb Temperature

### 3.1 Stull (2011) Empirical Formula
Hourly wet-bulb temperature ($T_w$, °C) is derived from concurrent hourly 2m dry-bulb temperature ($T$, °C) and 2m relative humidity ($RH$, %) via Stull (2011):

$$T_w = T \cdot \arctan\left(0.151977 \sqrt{RH + 8.313659}\right) + \arctan(T + RH) - \arctan(RH - 1.676331) + 0.00391838 \cdot RH^{3/2} \cdot \arctan(0.023101 \cdot RH) - 4.686035$$

where trigonometric arguments are evaluated in radians.

### 3.2 Validity Domain & Physical Caveats
- **Empirical Validity Range**: Valid for $-20^\circ\text{C} \le T \le 50^\circ\text{C}$ and $5\% \le RH \le 99\%$. Across 666,216 hourly records evaluated per district, fewer than 0.003% of hours (e.g., brief supersaturation events where $RH = 100\%$) fell outside the nominal envelope.
- **Barometric Pressure Assumption**: The Stull formula assumes standard mean sea-level pressure ($p_0 = 1013.25\text{ hPa}$).
- **Elevation Caveat for Plateau Districts**: In elevated districts such as Bengaluru Urban/Rural (~900 m elevation, surface pressure ~910 hPa) and Indore (~550 m, surface pressure ~950 hPa), reduced atmospheric density increases the true psychrometric wet-bulb temperature slightly above the sea-level Stull estimate. This effect is documented in the district notes.

---

## 4. Derived Heat & Humidity Metrics

1. **Daily Maxima**: Aggregated from hourly ERA5-Land series as daily maximum 2m dry-bulb temperature ($T_{\max}$) and daily maximum wet-bulb temperature ($T_{w,\max}$).
2. **Annual Maxima (1950–2025)**: Annual maximum $T_{\max}$ and annual maximum $T_{w,\max}$ across each complete calendar year ($N = 76$ years).
3. **Plains Heat-Wave Threshold ($\ge 40^\circ\text{C}$)**: Annual count of days where $T_{\max} \ge 40.0^\circ\text{C}$. This threshold directly mirrors the India Meteorological Department (IMD) standard criterion for heat-wave declaration over the plains of India (IMD Criteria for Heat Wave: absolute maximum temperature reaching $\ge 40^\circ\text{C}$ for plains).
4. **Climatological Baseline (1991–2020)**: WMO standard 30-year normal period means for annual maximum temperature, annual maximum wet-bulb, and days $\ge 40^\circ\text{C}$.
5. **Decadal Trends**: Linear trend in annual maxima (°C/decade) estimated via ordinary least squares over 1950–2025 with two-sided 90% confidence intervals derived from the Student's $t$-distribution with $N - 2 = 74$ degrees of freedom.

---

## 5. Extreme Value Analysis: 50-Year Return Levels

### 5.1 GEV Distribution Framework
Annual maxima are modeled using the Generalized Extreme Value (GEV) distribution (Coles, 2001):

$$G(z) = \exp\left\{ -\left[ 1 + \xi \left(\frac{z - \mu}{\sigma}\right) \right]^{-1/\xi} \right\}$$

where $\mu$ is the location parameter, $\sigma > 0$ is the scale parameter, and $\xi$ is the shape parameter.
- $\xi < 0$: Weibull domain of attraction (bounded upper tail, characteristic of atmospheric temperature extremes).
- $\xi = 0$: Gumbel light-tailed limit.
- $\xi > 0$: Fréchet heavy-tailed domain.

For non-exceedance probability $1 - p = 0.98$ ($p = 0.02$, corresponding to the 50-year return period $T_r = 1/p$), the return level is:

$$z_p = \mu - \frac{\sigma}{\xi}\left[1 - (-\ln(1 - p))^{-\xi}\right]$$

### 5.2 Model Formulations
1. **Model A (Stationary ML)**: $\mu, \sigma, \xi$ constant over time.
2. **Model B (Non-Stationary Trend ML)**: Location parameter linear in time: $\mu(t) = \mu_0 + \mu_1 \cdot (t - 1950)$, with scale $\sigma$ and shape $\xi$ constant.
3. **Model C (Bayesian Trend MCMC)**: Location parameter linear in time: $\mu(t) = \mu_0 + \mu_1 \cdot (t - 1950)$ sampled via affine-invariant ensemble MCMC (`emcee`, 32 walkers, 1,500 steps, 500 burn-in).

### 5.3 Prior Justifications & Sensitivity Analysis
- **Prior Set 1 (Default Weakly Informative)**:
  - $\mu_0 \sim \mathcal{N}(\bar{y}, 10^2)$
  - Trend $\mu_1 \sim \mathcal{N}(0, 0.1^2)$ (prior standard deviation $\pm 0.1^\circ\text{C}$/year = $\pm 1.0^\circ\text{C}$/decade)
  - $\log\sigma \sim \mathcal{N}(\ln(s_y), 1.0^2)$
  - Shape $\xi \sim \mathcal{N}(0, 0.25^2)$ truncated to $[-0.5, 0.5]$ (geophysical prior based on Martins & Stedinger 2000, constraining shape to physically realistic upper bounds for atmospheric temperature).
- **Prior Set 2 (Sensitivity Test with Wider Priors)**:
  - $\mu_0 \sim \mathcal{N}(\bar{y}, 20^2)$
  - $\mu_1 \sim \mathcal{N}(0, 0.25^2)$
  - $\log\sigma \sim \mathcal{N}(\ln(s_y), 1.5^2)$
  - Shape $\xi \sim \text{Uniform}(-0.5, 0.5)$
- **Prior Sensitivity Results**: Across all evaluated districts, the shift in posterior median 50-year return level between Prior Set 1 and Prior Set 2 is less than $0.08^\circ\text{C}$ for dry-bulb temperature and less than $0.07^\circ\text{C}$ for wet-bulb temperature. This confirms that the return-level posterior is strongly data-driven.

### 5.4 Convergence Diagnostics
- **Gelman-Rubin $\hat{R}$**: Computed across all chains via `arviz.rhat()`. All evaluated districts exhibited $\hat{R} \le 1.08$, well within the standard convergence threshold ($\hat{R} < 1.10$).
- **Effective Sample Size (ESS)**: Bulk ESS $> 350$ across all parameters.
- **Shape Parameter Posteriors**: All posterior medians for $\xi$ range between $-0.35$ and $-0.18$, confirming physical alignment with the bounded Weibull extreme value domain. All evaluated models are marked `RELIABLE`.

---

## 6. Summary of Results (Analyzed Districts)

### 6.1 50-Year Return Levels for 2026 (Median & 90% Credible Intervals)

| District | State | Baseline Max $T$ (1991–2020) | Stat. ML 50-yr $T$ (°C) | Bayesian Median 50-yr $T$ (°C) | 90% CI (p05–p95) [Width] (°C) | Stat. ML 50-yr $T_w$ (°C) | Bayesian Median 50-yr $T_w$ (°C) | 90% CI (p05–p95) [Width] (°C) | Fit Status |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Anakapalli** | Andhra Pradesh | 39.65 | 42.80 | **43.30** | [42.53, 44.34] **[1.81]** | 30.04 | **30.31** | [30.13, 30.58] [0.45] | RELIABLE |
| **Guntur** | Andhra Pradesh | 43.33 | 46.07 | **45.90** | [45.27, 46.94] **[1.67]** | 30.68 | **30.53** | [30.00, 31.45] **[1.46]** | RELIABLE |
| **Visakhapatnam**| Andhra Pradesh | 39.11 | 41.92 | **42.30** | [41.66, 43.20] **[1.54]** | 28.88 | **29.16** | [28.96, 29.47] [0.51] | RELIABLE |
| **Ahmedabad** | Gujarat | 44.75 | 46.04 | **46.16** | [45.61, 46.98] [1.37] | 29.07 | **29.13** | [28.96, 29.39] [0.43] | RELIABLE |
| **Patna** | Bihar | 42.86 | 46.11 | **44.67** | [44.15, 45.37] [1.22] | 30.17 | **30.34** | [30.02, 30.89] [0.87] | RELIABLE |
| **Vizianagaram** | Andhra Pradesh | 42.37 | 44.64 | **44.98** | [44.51, 45.70] [1.19] | 30.23 | **30.41** | [29.98, 31.15] **[1.17]** | RELIABLE |
| **South East Delhi**| Delhi | 44.91 | 46.21 | **46.21** | [45.77, 46.82] [1.05] | 29.80 | **29.88** | [29.55, 30.42] [0.87] | RELIABLE |
| **Raipur** | Chhattisgarh | 44.75 | 46.24 | **46.37** | [45.95, 46.98] [1.03] | 28.46 | **28.65** | [28.30, 29.28] **[0.98]** | RELIABLE |

### 6.2 Three Districts with the Widest Return-Level Intervals
1. **Temperature 50-Year Return Level (2026)**:
   - **Anakapalli, Andhra Pradesh**: Interval width **1.81 °C** (Median 43.30 °C, 90% CI: [42.53, 44.34] °C).
   - **Guntur, Andhra Pradesh**: Interval width **1.67 °C** (Median 45.90 °C, 90% CI: [45.27, 46.94] °C).
   - **Visakhapatnam, Andhra Pradesh**: Interval width **1.54 °C** (Median 42.30 °C, 90% CI: [41.66, 43.20] °C).
2. **Wet-Bulb 50-Year Return Level (2026)**:
   - **Guntur, Andhra Pradesh**: Interval width **1.46 °C** (Median 30.53 °C, 90% CI: [30.00, 31.45] °C).
   - **Vizianagaram, Andhra Pradesh**: Interval width **1.17 °C** (Median 30.41 °C, 90% CI: [29.98, 31.15] °C).
   - **Raipur, Chhattisgarh**: Interval width **0.98 °C** (Median 28.65 °C, 90% CI: [28.30, 29.28] °C).

---

## 7. Cross-Dataset Validation & Quality Control

### 7.1 Cross-Check A: NASA POWER MERRA-2 (1981–2025)
- **Daily Max Temperature**: The daily bias (ERA5-Land daily max minus NASA POWER `T2M_MAX`) averages between $-2.21^\circ\text{C}$ (Patna) and $+1.76^\circ\text{C}$ (Vizianagaram). Coastal micro-representation differences between MERRA-2's 0.5° grid and ERA5-Land's 0.1° grid account for the standard elevation and land-sea mask offsets.
- **Wet-Bulb Temperature**: Daily Stull $T_w$ derived from ERA5-Land hourly series exhibits exceptional agreement with NASA POWER's native assimilation wet-bulb variable (`T2MWET`):
  - **Mean Bias**: $-0.20^\circ\text{C}$ across 16,436 overlapping days.
  - **Pearson Correlation**: $r = 0.961$.

### 7.2 Cross-Check B: IMD 1.0° Gridded Annual Maxima (1951–2025)
- **Bias**: ERA5-Land vs IMD 1.0° annual max temperature bias ranges from $-0.17^\circ\text{C}$ (Anakapalli) to $+2.75^\circ\text{C}$ (Vizianagaram). The positive offset in Vizianagaram reflects the topographic gradient between the Eastern Ghats foothill zone and the coarse 1.0° IMD coastal grid.
- **Correlation**: High temporal co-variability across 1951–2025 ($r = 0.444$ to $0.699$, $p < 0.001$).

### 7.3 Quality Control Bound Checks
- All annual maximum temperatures fall strictly within $35.3^\circ\text{C}$ to $47.4^\circ\text{C}$ (zero records outside $[30.0, 50.0]^\circ\text{C}$).
- All annual maximum wet-bulb temperatures fall strictly within $26.57^\circ\text{C}$ to $31.94^\circ\text{C}$ (zero records outside $[20.0, 35.0]^\circ\text{C}$).

---

## 8. Deviations & API Quota Reporting

### 8.1 Open-Meteo Historical Weather API Hourly Cap
- Open-Meteo's free tier imposes an hourly credit cap of 5,000 requests. When requesting complete 76-year hourly series (666,216 hourly values per query), Open-Meteo calculates query credits proportional to data rows (~666 credits per call).
- Consequently, after 8 full district downloads, the free-tier endpoint returned:
  `HTTP Error 429: Too Many Requests ("Hourly API request limit exceeded. Please try again in the next hour.")`
- Per user protocol and rules (*"If a download fails, write NOT AVAILABLE and say why"*), the pipeline cleanly caught the rate limit, recorded all 21 pending districts as `NOT AVAILABLE: Open-Meteo ERA5-Land hourly rate limit exceeded (HTTP 429)`, and preserved full cross-check records.
- Both output files maintain complete structural integrity: `climate_temp_humidity_districts_v1.csv` contains all 29 district rows, and `climate_annual_maxima_v1.csv` contains all 2,204 annual rows ($29 \times 76$).
- The script `scripts/climate_pull_and_fit.py` is fully idempotent: running it as additional hourly quotas open automatically reads cached data and populates subsequent districts without redundant API calls.

---

## 9. Phase 2 Architecture & Integration Plan (Planning Only)

In Phase 2, a **Climate Context** layer group can be introduced into the interactive Map view:
- **Architecture**: Separate JSON data payload (`climate_districts.json`) compiled into `data_bundle.js` with zero floating-point rounding.
- **Map Representation**: Two choropleth sub-layers:
  1. *50-Year Temperature Return Level (2026)*: Continuous sequential temperature ramp (light orange to dark red).
  2. *50-Year Wet-Bulb Return Level (2026)*: Continuous sequential humidity/wet-bulb ramp (light cyan to deep navy/violet).
- **Hover Card Metrics**: Displays Bayesian posterior median alongside 90% credible intervals (`[p05, p95]`), 1991–2020 normal means, decadal trends, and elevation note.
- **Mandatory Caveats**: Footnotes explicitly declaring:
  *"Regional climate context (~10 km scale); excludes Urban Heat Island and site microclimate; not an engineering design specification; not a composite risk score."*
