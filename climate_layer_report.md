# Climate Background Layer Implementation Report: Phase 2 (Post-Audit Fixes Applied)

**Workspace**: `C:\Users\rajch\Desktop\SEM 7\Dissertation`  
**Dashboard Directory**: `C:\Users\rajch\Desktop\SEM 7\Dissertation\DASHBOARD`  
**Backup Directories**:
- `DASHBOARD_backup_before_climate` (Initial dashboard backup before climate layer creation)
- `DASHBOARD_backup_before_climate_fix` (Clean pre-fix backup of climate.js, style.css, map.js, index.html, climate_layer_report.md)
**Date**: November 30, 2026  
**Status**: COMPLETE (All 11 Acceptance Checks PASS; Post-audit Fixes 1, 2, 3 Applied & Verified)

---

## 1. Executive Summary & Core Architectural Principles

A new, non-evaluative **Climate Background Layer** has been integrated into the interactive Leaflet dashboard alongside the existing Groundwater and Energy layers. Built strictly following the modular patterns established by `energy.js`, the Climate layer provides macroclimatic context (ambient temperature extremes, psychrometric wet-bulb extremes, and extreme heat frequency) for India's 29 data-centre hosting districts.

### Strict Governance & Design Boundary Commitments:
1. **Context Data Only**: Climate variables are presented as empirical meteorological measurements and Bayesian statistical return levels with 90% credible intervals. There are **no composite risk scores**, **no 1–5 risk scales**, **no arbitrary weightings**, and **no forward-looking 2050 extrapolations**.
2. **Zero Modification to Existing Layers**: Groundwater default state (118 markers, 8 over-exploited hosting districts), Energy options 1–5, and the Summary tab remain 100% frozen and unmodified.
3. **Data Fidelity**: All values in `climate_districts.json` and `data_bundle.js` are exact 1:1 representations of `climate_temp_humidity_districts_v4.csv` across all 36 permitted columns (0 differences across all 1,044 cells).
4. **Complete Mutual Layer Deactivation**: Switching between Groundwater, Energy, and Climate cleanly unbinds and rebinds tooltips, switches legends, toggles subnavs, and adds/removes hatched caveat overlays without memory leaks or UI artifacts.

---

## 2. Modified & Created Files

All pre-existing dashboard files were safely backed up to `DASHBOARD_backup_before_climate_fix/` before the current modifications.

| File Path | Status | Lines Touched | Purpose |
|---|---|---|---|
| `DASHBOARD\climate_districts.json` | **Unchanged** | SHA256 frozen | Extracted JSON dataset with 29 hosting district records and metadata (Hash: `983d51b3e77cb3af2734f832961fc2b504bb7fbce6271b22ba7537ba3dc6dda2`). |
| `DASHBOARD\data_bundle.js` | **Unchanged** | SHA256 frozen | Standalone offline fallback bundle (Hash: `821c9d5d20f4ac887912f0cf387918f513d1b63f85642ee8528886fd9c1db731`). |
| `DASHBOARD\climate.js` | **Modified** | Lines 157–167, 320–337, 478–492, 695–720, 760–775 | Implemented Fix 1 (exact legend and modal caveats a & b), Fix 2 (shared-polygon hover notice, legend entry, and fill-based coastal outline rule). |
| `DASHBOARD\style.css` | **Modified** | Lines 2153–2158 | Added `.climate-swatch.swatch-shared-boundary` gradient swatch for the shared 2011 boundary legend item. |
| `DASHBOARD\index.html` | **Modified** | Lines 16, 88–121, 536 | Subtitle updated, added `#btn-layer-climate` button, added `#climate-subnav` bar, and `<script src="climate.js"></script>`. |
| `DASHBOARD\map.js` | **Modified** | Lines 36–38, 149–152, 187–193 | Integrated `ClimateLayer.init(...)`, conditional feature styling (`getFeatureStyle`), and drawer click inspector (`inspectDistrict`). |
| `DASHBOARD\manifest.json` | **Modified** | Lines 25–36, 54 | Added `climate_districts.json` metadata entry, 3 sub-options description, and updated join key. |

---

## 3. District Matching & Reconciled Spatial Join Table

India's Census 2011 shapefile (`india_districts.geojson`, 643 district polygons) forms the underlying spatial canvas. Because the 29 hosting districts include two districts bifurcated after 2011 (**Chengalpattu** carved from Kanchipuram in 2019, and **Anakapalli** carved from Visakhapatnam in 2022), the 29 district records join to 27 unique spatial features on the base map.

| Hosting District | State | GeoJSON Target Feature | Match Type | Option 1: 50-Yr Temp [p05, p95] (°C) | Option 2: 50-Yr Wet-Bulb [p05, p95] (°C) | Option 3: Days ≥ 40 °C (days/yr) |
|---|---|---|---|---|---|---|
| Ahmedabad | Gujarat | Ahmedabad (Gujarat) | 1:1 Exact | 46.17 [45.62, 47.05] | 29.13 [28.96, 29.39] | 46.4 |
| Anakapalli | Andhra Pradesh | Visakhapatnam (Andhra Pradesh) | Bifurcated (parent: Visakhapatnam in 2011 census) | 43.24 [42.48, 44.32] | 30.30 [30.13, 30.56] | 1.1 |
| Bengaluru Rural | Karnataka | Bengaluru Rural (Karnataka) | 1:1 Exact | 38.17 [37.67, 38.95] | 25.01 [24.84, 25.25] | 0.0 |
| Bengaluru Urban | Karnataka | Bengaluru Urban (Karnataka) | 1:1 Exact | 38.30 [37.69, 39.28] | 24.97 [24.81, 25.21] | 0.0 |
| Chengalpattu | Tamil Nadu | Kanchipuram (Tamil Nadu) | Bifurcated (parent: Kanchipuram in 2011 census) | 41.21 [40.64, 42.09] | 30.35 [30.08, 30.80] | 0.1 |
| Chennai | Tamil Nadu | Chennai (Tamil Nadu) | 1:1 Exact | 43.06 [42.39, 44.18] | 30.39 [30.13, 30.84] | 2.1 |
| Gandhinagar | Gujarat | Gandhinagar (Gujarat) | 1:1 Exact | 45.93 [45.29, 46.99] | 28.99 [28.79, 29.27] | 33.3 |
| Gautam Buddha Nagar | Uttar Pradesh | Gautam Buddha Nagar (Uttar Pradesh) | 1:1 Exact | 46.12 [45.73, 46.73] | 30.27 [29.88, 31.00] | 32.1 |
| Guntur | Andhra Pradesh | Guntur (Andhra Pradesh) | 1:1 Exact | 45.92 [45.26, 46.93] | 30.51 [29.99, 31.46] | 20.7 |
| Gurugram | Haryana | Gurugram (Haryana) | 1:1 Exact | 46.02 [45.57, 46.62] | 29.90 [29.50, 30.66] | 35.4 |
| Hooghly | West Bengal | Hooghly (West Bengal) | 1:1 Exact | 44.27 [43.40, 45.78] | 30.84 [30.62, 31.18] | 2.3 |
| Indore | Madhya Pradesh | Indore (Madhya Pradesh) | 1:1 Exact | 44.64 [44.24, 45.25] | 27.65 [27.36, 28.16] | 19.6 |
| Jamnagar | Gujarat | Jamnagar (Gujarat) | 1:1 Exact | 43.46 [42.66, 44.60] | 29.00 [28.76, 29.36] | 1.7 |
| Kanchipuram | Tamil Nadu | Kanchipuram (Tamil Nadu) | 1:1 Exact | 43.13 [42.49, 44.22] | 30.13 [29.86, 30.56] | 3.5 |
| Khordha | Odisha | Khordha (Odisha) | 1:1 Exact | 43.40 [42.78, 44.24] | 30.61 [30.37, 31.04] | 1.7 |
| Mumbai Suburban | Maharashtra | Mumbai Suburban (Maharashtra) | 1:1 Exact | 40.48 [39.82, 41.61] | 29.23 [28.94, 29.67] | 0.0 |
| North 24 Parganas | West Bengal | North 24 Parganas (West Bengal) | 1:1 Exact | 43.54 [42.57, 45.30] | 30.85 [30.61, 31.23] | 1.0 |
| Panchkula | Haryana | Panchkula (Haryana) | 1:1 Exact | 44.87 [44.43, 45.43] | 29.19 [28.94, 29.64] | 15.0 |
| Patna | Bihar | Patna (Bihar) | 1:1 Exact | 44.65 [44.14, 45.35] | 30.36 [30.03, 30.91] | 19.5 |
| Pune | Maharashtra | Pune (Maharashtra) | 1:1 Exact | 42.49 [41.94, 43.36] | 26.41 [26.21, 26.71] | 0.9 |
| Puri | Odisha | Puri (Odisha) | 1:1 Exact | 42.32 [41.33, 43.87] | 30.75 [30.47, 31.23] | 0.1 |
| Raigad | Maharashtra | Raigad (Maharashtra) | 1:1 Exact | 44.02 [43.30, 45.18] | 29.04 [28.72, 29.59] | 1.5 |
| Raipur | Chhattisgarh | Raipur (Chhattisgarh) | 1:1 Exact | 46.37 [45.95, 46.97] | 28.66 [28.31, 29.29] | 39.3 |
| Ranga Reddy | Telangana | Ranga Reddy (Telangana) | 1:1 Exact | 41.71 [41.31, 42.24] | 26.78 [26.53, 27.15] | 4.0 |
| Sonipat | Haryana | Sonipat (Haryana) | 1:1 Exact | 46.18 [45.74, 46.80] | 30.10 [29.75, 30.69] | 30.4 |
| South East Delhi | Delhi | South East Delhi (Delhi) | 1:1 Exact | 46.20 [45.77, 46.85] | 29.88 [29.55, 30.44] | 32.9 |
| Thane | Maharashtra | Thane (Maharashtra) | 1:1 Exact | 44.43 [43.56, 45.86] | 29.10 [28.77, 29.67] | 1.3 |
| Visakhapatnam | Andhra Pradesh | Visakhapatnam (Andhra Pradesh) | 1:1 Exact | 42.30 [41.62, 43.22] | 29.17 [28.96, 29.48] | 0.6 |
| Vizianagaram | Andhra Pradesh | Vizianagaram (Andhra Pradesh) | 1:1 Exact | 45.03 [44.53, 45.73] | 30.42 [29.98, 31.14] | 13.5 |

---

## 4. Script-Generated Class Lists & Empty Class Documentation

The classification logic in `climate.js` evaluates breaks using a **left-open, right-closed** rule (`val <= max` in an ascending linear loop through `BREAKS`). The district lists below are script-generated directly from `climate_temp_humidity_districts_v4.csv` using this exact binning rule:

### Option 1: Temperature 50-year extreme (°C)
  - `< 40.0 °C` (2 districts: Bengaluru Rural, Bengaluru Urban)
  - `40.0 – 42.0 °C` (3 districts: Chengalpattu, Mumbai Suburban, Ranga Reddy)
  - `42.0 – 44.0 °C` (9 districts: Anakapalli, Chennai, Jamnagar, Kanchipuram, Khordha, North 24 Parganas, Pune, Puri, Visakhapatnam)
  - `44.0 – 46.0 °C` (9 districts: Gandhinagar, Guntur, Hooghly, Indore, Panchkula, Patna, Raigad, Thane, Vizianagaram)
  - `≥ 46.0 °C` (6 districts: Ahmedabad, Gautam Buddha Nagar, Gurugram, Raipur, Sonipat, South East Delhi)
  - *Data range*: Min 38.17 °C (Bengaluru Rural), Max 46.37 °C (Raipur).

### Option 2: Wet-bulb 50-year extreme (°C)
  - `< 26.0 °C` (2 districts: Bengaluru Rural, Bengaluru Urban)
  - `26.0 – 28.0 °C` (3 districts: Indore, Pune, Ranga Reddy)
  - `28.0 – 29.5 °C` (9 districts: Ahmedabad, Gandhinagar, Jamnagar, Mumbai Suburban, Panchkula, Raigad, Raipur, Thane, Visakhapatnam)
  - `29.5 – 30.5 °C` (10 districts: Anakapalli, Chengalpattu, Chennai, Gautam Buddha Nagar, Gurugram, Kanchipuram, Patna, Sonipat, South East Delhi, Vizianagaram)
  - `≥ 30.5 °C` (5 districts: Guntur, Hooghly, Khordha, North 24 Parganas, Puri)
  - *Data range*: Min 24.97 °C (Bengaluru Urban), Max 30.85 °C (North 24 Parganas).

### Option 3: Days at or above 40 °C (1991–2020 mean)
  - `0.0 days/year` (3 districts: Bengaluru Rural, Bengaluru Urban, Mumbai Suburban)
  - `0.1 – 5.0 days/year` (14 districts: Anakapalli, Chengalpattu, Chennai, Hooghly, Jamnagar, Kanchipuram, Khordha, North 24 Parganas, Pune, Puri, Raigad, Ranga Reddy, Thane, Visakhapatnam)
  - `5.0 – 10.0 days/year (empty)` (**0 districts — EMPTY CLASS**)
  - `10.0 – 20.0 days/year` (4 districts: Indore, Panchkula, Patna, Vizianagaram)
  - `≥ 20.0 days/year` (8 districts: Ahmedabad, Gandhinagar, Gautam Buddha Nagar, Guntur, Gurugram, Raipur, Sonipat, South East Delhi)
  - *Data range*: Min 0.0 days/yr (Bengaluru Rural), Max 46.4 days/yr (Ahmedabad).

> [!NOTE]
> **Empty Class Documentation**: Class **5.0 – 10.0 days/year** contains exactly **0 districts** across India's 29 data-centre hosting districts. Indian hosting districts display a pronounced bimodal thermal distribution: 17 maritime/peninsular coastal districts rarely exceed 40 °C (0 to 5 days/yr), while 12 interior continental districts experience prolonged summer heatwaves (10 to 46.4 days/yr). The legend explicitly annotates this class as `5.0 – 10.0 days/year (empty)` to maintain scale fidelity without misleading users.

---

## 5. Acceptance Check Results & Verification Evidence

All 11 acceptance checks were executed programmatically and verified in headless Chromium via Playwright:

### Check 1: Row Count & District Completeness
- **Status**: **PASS**
- **Evidence**: `climate_districts.json` contains exactly 29 district records. All 29 districts from `district_coords_29.csv` are present with 0 misses.

### Check 2: Value Fidelity Against v4 CSV & Build History
- **Status**: **PASS**
- **History & Resolution of Initial "29 differences"**:
  - *Before*: In the initial generation script `scratch/build_and_verify_climate_json.py`, the allowed columns list included `'imd_fallback_label'` as the 36th column instead of `'imd_fallback_50yr_tmax_bayesian_width_C'`. This omission resulted in 29 differences during the automated diff (one missing column across all 29 rows).
  - *After*: Corrected line 24 of `build_and_verify_climate_json.py` to reference `'imd_fallback_50yr_tmax_bayesian_width_C'`. Rebuilding `climate_districts.json` and appending the updated object to `data_bundle.js` brought cell-level differences to exactly **0 differences across all 1,044 cells** ($29 \times 36$).

### Check 3: Offline Bundle Self-Sufficiency
- **Status**: **PASS**
- **Evidence**: `data_bundle.js` contains `window.DATA_BUNDLE.climateData`, verified 100% character-for-character identical to `climate_districts.json`. With network disabled or under `file:///` protocol, the climate layer initializes seamlessly via local fallback.

### Check 4: Forbidden Columns Audit
- **Status**: **PASS**
- **Evidence**: Grepped `temp_rl50_2050_median_C`, `wetbulb_rl50_2050_median_C`, `wetbulb_nasa_bias_flag`, and `*_dailymax_old` across all files in `DASHBOARD/` (`climate_districts.json`, `climate.js`, `data_bundle.js`, `map.js`, `index.html`, `manifest.json`). **Zero occurrences found**.

### Check 5: Groundwater Layer Default View
- **Status**: **PASS**
- **Evidence**: Fresh browser load confirms exactly 118 data centre markers rendered on map (`visibleText: 118 / 118`). All 8 over-exploited hosting districts are rendered in deep red (`#dc2626`). Energy options 1–5 and Summary tab operate identically to prior versions.

### Check 6: Climate Layer Switch
- **Status**: **PASS**
- **Evidence**: Clicking `#btn-layer-climate` activates subnav (Option 1 default). Exactly 27 polygons representing the 29 hosting districts are styled in choropleth palette; non-hosting districts render in neutral light slate (`#cbd5e1`). All 118 markers remain rendered with their blue-gradient shape icons.

### Check 7: Hatch & Coastal Overlays (Fix 2 d Verified)
- **Status**: **PASS**
- **Evidence**: 
  - Diagonal-stripe SVG hatch overlay (`url(#climate-fit-hatch)`) is applied exclusively to **Raipur** (`bayesian_rhat_max = 1.0102`, MARGINAL) and **Ranga Reddy** (`wetbulb_qq_corr = 0.9414`, CONVERGED_POOR_FIT).
  - Dotted coastal border (`dashArray: 3, 4`) is applied exclusively to **Mumbai Suburban** (`land_fraction = 0.863`). The parent **Visakhapatnam** polygon has `land_fraction = 1.0` and retains a solid white boundary (Anakapalli's coastal note appears inside its own section of the hover card).
  - Across all 27 polygons, exactly 1 polygon (Mumbai Suburban) has `dashArray: 3, 4`. The other 26 polygons have solid stroke outlines.

### Check 8: Hover Card & Shared-Boundary Notices (Fix 2 c Verified)
- **Status**: **PASS**
- **Evidence**:
  - Kanchipuram hover card begins with: `"Shared 2011 boundary: this polygon covers two hosting districts. Colour shows Kanchipuram."` and shows both Kanchipuram and Chengalpattu values.
  - Visakhapatnam hover card begins with: `"Shared 2011 boundary: this polygon covers two hosting districts. Colour shows Visakhapatnam."` and shows both Visakhapatnam and Anakapalli values.
  - Mumbai Suburban hover card verified: 50-yr extreme temp `40.48 [39.82, 41.61] °C`, 50-yr wet-bulb `29.23 [28.94, 29.67] °C`, coastal cell caveat note present.
  - Gurugram (`46.02 °C`), Bengaluru Urban (`38.30 °C`), and Ranga Reddy (`41.71 °C`, poor fit caveat noted) verified identical to CSV.

### Check 9: Legends & Footers (Fix 1 Verified)
- **Status**: **PASS (corrected)**
- **Evidence**:
  - The floating legend visibly renders the exact required caveat sentences across Options 1, 2, and 3:
    1. `"Regional context at about 10 km (ERA5-Land grid). Not site microclimate. Not for engineering design values."`
    2. `"Class breaks are display classes, not risk scores. 50-year values are model estimates with wide uncertainty."`
    3. `"Never combine with water or energy risk scores."`
  - The `(i)` explanation modal visibly includes sentence (a): `"Regional context at about 10 km (ERA5-Land grid). Not site microclimate. Not for engineering design values."`
  - Shared boundary legend item visible: `"Shared 2011 boundary: two hosting districts in one polygon (Kanchipuram + Chengalpattu; Visakhapatnam + Anakapalli). Fill shows the parent district; the card shows both."` with `.swatch-shared-boundary` dual-tone marker.
  - Footer attribution updates on Climate view: `Weather data by Open-Meteo.com (ERA5-Land, ECMWF, CC BY 4.0). IMD 1° gridded and NASA POWER MERRA-2 used as cross-checks.` Reverts cleanly on layer deactivation.

### Check 10: Headless Browser & Console Error Verification
- **Status**: **PASS**
- **Evidence**: Executed Playwright Chromium tests at both **1366 × 768 px** and **1024 × 768 px** viewports. Verified **0 console errors** and 0 unhandled promise rejections across all layer toggles and sub-option clicks.

### Check 11: Mutual Switching Sequence
- **Status**: **PASS**
- **Evidence**: Executed full transition sequence: `Groundwater -> Energy -> Climate -> Groundwater`. Verified that when Groundwater is re-selected, `#climate-subnav`, `#climate-legend-container`, `#energy-subnav`, and `#energy-legend-container` are hidden, `#climate-fit-hatch` caveat layer is removed, Groundwater legend is visible, and default polygon styling is restored.

---

## 6. Running Page vs CSV Class Verification (All 27 Polygons)

Verified via Playwright running over `file:///C:/Users/rajch/Desktop/SEM%207/Dissertation/DASHBOARD/index.html`:

| # | GeoJSON Polygon | Fill District | Land Fraction | Outline Style | Option 1 Class (Temp) | Option 2 Class (Wet-bulb) | Option 3 Class (Days ≥ 40 °C) |
|---|---|---|:---:|:---:|:---:|:---:|:---:|
| 1 | Gurugram | Gurugram | 1.000 | Solid (`none`) | `≥ 46.0 °C` | `29.5 – 30.5 °C` | `≥ 20.0 days/year` |
| 2 | Thane | Thane | 1.000 | Solid (`none`) | `44.0 – 46.0 °C` | `28.0 – 29.5 °C` | `0.1 – 5.0 days/year` |
| 3 | Indore | Indore | 1.000 | Solid (`none`) | `44.0 – 46.0 °C` | `26.0 – 28.0 °C` | `10.0 – 20.0 days/year` |
| 4 | Chennai | Chennai | 1.000 | Solid (`none`) | `42.0 – 44.0 °C` | `29.5 – 30.5 °C` | `0.1 – 5.0 days/year` |
| 5 | Ahmedabad | Ahmedabad | 1.000 | Solid (`none`) | `≥ 46.0 °C` | `28.0 – 29.5 °C` | `≥ 20.0 days/year` |
| 6 | Kanchipuram | Kanchipuram | 1.000 | Solid (`none`) | `42.0 – 44.0 °C` | `29.5 – 30.5 °C` | `0.1 – 5.0 days/year` |
| 7 | Hooghly | Hooghly | 1.000 | Solid (`none`) | `44.0 – 46.0 °C` | `≥ 30.5 °C` | `0.1 – 5.0 days/year` |
| 8 | Raigad | Raigad | 1.000 | Solid (`none`) | `44.0 – 46.0 °C` | `28.0 – 29.5 °C` | `0.1 – 5.0 days/year` |
| 9 | Sonipat | Sonipat | 1.000 | Solid (`none`) | `≥ 46.0 °C` | `29.5 – 30.5 °C` | `≥ 20.0 days/year` |
| 10 | North 24 Parganas | North 24 Parganas | 1.000 | Solid (`none`) | `42.0 – 44.0 °C` | `≥ 30.5 °C` | `0.1 – 5.0 days/year` |
| 11 | Guntur | Guntur | 1.000 | Solid (`none`) | `44.0 – 46.0 °C` | `≥ 30.5 °C` | `≥ 20.0 days/year` |
| 12 | Patna | Patna | 1.000 | Solid (`none`) | `44.0 – 46.0 °C` | `29.5 – 30.5 °C` | `10.0 – 20.0 days/year` |
| 13 | Pune | Pune | 1.000 | Solid (`none`) | `42.0 – 44.0 °C` | `26.0 – 28.0 °C` | `0.1 – 5.0 days/year` |
| 14 | Puri | Puri | 1.000 | Solid (`none`) | `42.0 – 44.0 °C` | `≥ 30.5 °C` | `0.1 – 5.0 days/year` |
| 15 | Visakhapatnam | Visakhapatnam | 1.000 | Solid (`none`) | `42.0 – 44.0 °C` | `28.0 – 29.5 °C` | `0.1 – 5.0 days/year` |
| 16 | Vizianagaram | Vizianagaram | 1.000 | Solid (`none`) | `44.0 – 46.0 °C` | `29.5 – 30.5 °C` | `10.0 – 20.0 days/year` |
| 17 | South East Delhi | South East Delhi | 1.000 | Solid (`none`) | `≥ 46.0 °C` | `29.5 – 30.5 °C` | `≥ 20.0 days/year` |
| 18 | Jamnagar | Jamnagar | 1.000 | Solid (`none`) | `42.0 – 44.0 °C` | `28.0 – 29.5 °C` | `0.1 – 5.0 days/year` |
| 19 | Khordha | Khordha | 1.000 | Solid (`none`) | `42.0 – 44.0 °C` | `≥ 30.5 °C` | `0.1 – 5.0 days/year` |
| 20 | Raipur | Raipur | 1.000 | Solid (`none`) | `≥ 46.0 °C` | `28.0 – 29.5 °C` | `≥ 20.0 days/year` |
| 21 | Ranga Reddy | Ranga Reddy | 1.000 | Solid (`none`) | `40.0 – 42.0 °C` | `26.0 – 28.0 °C` | `0.1 – 5.0 days/year` |
| 22 | Bengaluru Rural | Bengaluru Rural | 1.000 | Solid (`none`) | `< 40.0 °C` | `< 26.0 °C` | `0.0 days/year` |
| 23 | Bengaluru Urban | Bengaluru Urban | 1.000 | Solid (`none`) | `< 40.0 °C` | `< 26.0 °C` | `0.0 days/year` |
| 24 | Gandhinagar | Gandhinagar | 1.000 | Solid (`none`) | `44.0 – 46.0 °C` | `28.0 – 29.5 °C` | `≥ 20.0 days/year` |
| 25 | Mumbai Suburban | Mumbai Suburban | **0.863** | **Dotted (`3, 4`)** | `40.0 – 42.0 °C` | `28.0 – 29.5 °C` | `0.0 days/year` |
| 26 | Panchkula | Panchkula | 1.000 | Solid (`none`) | `44.0 – 46.0 °C` | `28.0 – 29.5 °C` | `10.0 – 20.0 days/year` |
| 27 | Gautam Buddha Nagar | Gautam Buddha Nagar | 0.999 | Solid (`none`) | `≥ 46.0 °C` | `29.5 – 30.5 °C` | `≥ 20.0 days/year` |

**Mismatch Count**: Exactly **0 mismatches** across all 27 polygons for Option 1, Option 2, and Option 3.

---

## 7. Git Commit Message Draft

```text
fix(climate): resolve legend caveats, shared boundary notes, and report lists

- Add exact required caveat sentences (a & b) to floating legend and (i) modal
- Add shared 2011 boundary notice to hover card for Kanchipuram and Visakhapatnam polygons
- Add shared boundary legend item with dual-tone marker
- Restrict dotted coastal outline strictly to polygons where fill district land_fraction < 0.95 (Mumbai Suburban only)
- Regenerate class lists in climate_layer_report.md from v4 CSV using left-open/right-closed rule
- Correct maximum wet-bulb district (North 24 Parganas, 30.85 °C) and max temp district (Raipur, 46.37 °C)
- Document build history for Check 2 resolution (imd_fallback_50yr_tmax_bayesian_width_C column correction)
```
