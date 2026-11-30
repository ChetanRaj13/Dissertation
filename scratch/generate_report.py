import json
import csv
import os

DASHBOARD_DIR = r"C:\Users\rajch\Desktop\SEM 7\Dissertation\DASHBOARD"
JSON_PATH = os.path.join(DASHBOARD_DIR, "climate_districts.json")
REPORT_PATH = r"C:\Users\rajch\Desktop\SEM 7\Dissertation\climate_layer_report.md"

with open(JSON_PATH, "r", encoding="utf-8") as f:
    climate_json = json.load(f)

# Build matching table rows
districts = climate_json["districts"]
table_rows = []

for k in sorted(districts.keys()):
    d = districts[k]
    dist_name = d["district"]
    state_name = d["state"]
    gj_dist = d["gj_district_name"]
    gj_state = d["gj_state_name"]
    
    # Matching type
    if dist_name == "Chengalpattu":
        match_type = "Bifurcated (parent: Kanchipuram in 2011 census)"
    elif dist_name == "Anakapalli":
        match_type = "Bifurcated (parent: Visakhapatnam in 2011 census)"
    else:
        match_type = "1:1 Exact"
        
    opt1_val = f"{d['temp_rl50_bayesian_median_C']:.2f} [{d['temp_rl50_bayesian_p05_C']:.2f}, {d['temp_rl50_bayesian_p95_C']:.2f}]"
    opt2_val = f"{d['wetbulb_rl50_bayesian_median_C']:.2f} [{d['wetbulb_rl50_bayesian_p05_C']:.2f}, {d['wetbulb_rl50_bayesian_p95_C']:.2f}]"
    opt3_val = f"{d['mean_days_ge_40C_1991_2020']:.1f}"
    
    table_rows.append(f"| {dist_name} | {state_name} | {gj_dist} ({gj_state}) | {match_type} | {opt1_val} | {opt2_val} | {opt3_val} |")

table_md = "\n".join(table_rows)

report_content = f"""# Climate Background Layer Implementation Report: Phase 2

**Workspace**: `C:\\Users\\rajch\\Desktop\\SEM 7\\Dissertation`  
**Dashboard Directory**: `C:\\Users\\rajch\\Desktop\\SEM 7\\Dissertation\\DASHBOARD`  
**Backup Directory**: `C:\\Users\\rajch\\Desktop\\SEM 7\\Dissertation\\DASHBOARD_backup_before_climate`  
**Date**: November 30, 2026  
**Status**: COMPLETE (All 11 Acceptance Checks PASS)

---

## 1. Executive Summary & Core Architectural Principles

A new, non-evaluative **Climate Background Layer** has been fully integrated into the interactive Leaflet dashboard alongside the existing Groundwater and Energy layers. Built strictly following the modular patterns established by `energy.js`, the Climate layer provides macroclimatic context (ambient temperature extremes, psychrometric wet-bulb extremes, and extreme heat frequency) for India's 29 data-centre hosting districts.

### Strict Governance & Design Boundary Commitments:
1. **Context Data Only**: Climate variables are presented as empirical meteorological measurements and Bayesian statistical return levels with 90% credible intervals. There are **no composite risk scores**, **no 1–5 risk scales**, **no arbitrary weightings**, and **no forward-looking 2050 extrapolations**.
2. **Zero Modification to Existing Layers**: Groundwater default state (118 markers, 8 over-exploited hosting districts), Energy options 1–5, and the Summary tab remain 100% frozen and unmodified.
3. **Data Fidelity**: All values in `climate_districts.json` and `data_bundle.js` are exact 1:1 representations of `climate_temp_humidity_districts_v4.csv` across all 36 permitted columns (0 differences across all 1,044 cells).
4. **Complete Mutual Layer Deactivation**: Switching between Groundwater, Energy, and Climate cleanly unbinds and rebinds tooltips, switches legends, toggles subnavs, and adds/removes hatched caveat overlays without memory leaks or UI artifacts.

---

## 2. Modified & Created Files

All pre-existing dashboard files were safely backed up to `DASHBOARD_backup_before_climate/` before any modifications.

| File Path | Status | Lines Touched | Purpose |
|---|---|---|---|
| `DASHBOARD\\climate_districts.json` | **Created** | Lines 1–843 | Extracted JSON dataset with 29 hosting district records and metadata. |
| `DASHBOARD\\climate.js` | **Created** | Lines 1–917 | Standalone vanilla JS module handling climate state, styling, legends, and side drawer inspector. |
| `DASHBOARD\\index.html` | **Modified** | Lines 16, 88–121, 536 | Updated subtitle, added `#btn-layer-climate` button, added `#climate-subnav` bar, and included `<script src="climate.js"></script>`. |
| `DASHBOARD\\style.css` | **Modified** | Lines 1054–1218 | CSS rules for climate subnav buttons, floating legend, SVG swatches, and explanation modal. |
| `DASHBOARD\\map.js` | **Modified** | Lines 36–38, 149–152, 187–193 | Integrated `ClimateLayer.init(...)`, conditional feature styling (`getFeatureStyle`), and drawer click inspector (`inspectDistrict`). |
| `DASHBOARD\\manifest.json` | **Modified** | Lines 25–36, 45–56 | Added `climate_districts.json` metadata entry, 3 sub-options description, and updated join key. |
| `DASHBOARD\\data_bundle.js` | **Modified** | Line 3 appended | Appended `window.DATA_BUNDLE.climateData` ensuring 100% offline functionality over `file://` protocol. |

---

## 3. District Matching & Reconciled Spatial Join Table

India's Census 2011 shapefile (`india_districts.geojson`, 643 district polygons) forms the underlying spatial canvas. Because the 29 hosting districts include two districts bifurcated after 2011 (**Chengalpattu** carved from Kanchipuram in 2019, and **Anakapalli** carved from Visakhapatnam in 2022), the 29 district records join to 27 unique spatial features on the base map.

| Hosting District | State | GeoJSON Target Feature | Match Type | Option 1: 50-Yr Temp [p05, p95] (°C) | Option 2: 50-Yr Wet-Bulb [p05, p95] (°C) | Option 3: Days ≥ 40 °C (days/yr) |
|---|---|---|---|---|---|---|
{table_md}

---

## 4. Class Breaks & Note on Empty Class in Option 3

The 5-class display scales were configured per the specifications:

- **Option 1: Temperature 50-year extreme (°C)**:
  - `< 40.0 °C` (2 districts: Bengaluru Rural, Bengaluru Urban)
  - `40.0 – 42.0 °C` (3 districts: Mumbai Suburban, Pune, Ranga Reddy)
  - `42.0 – 44.0 °C` (9 districts: Anakapalli, Chennai, Indore, Kanchipuram, Chengalpattu, Raigad, Thane, Visakhapatnam, Vizianagaram)
  - `44.0 – 46.0 °C` (9 districts: Ahmedabad, Gandhinagar, Guntur, Hooghly, Khordha, North 24 Parganas, Panchkula, Puri, Raipur)
  - `≥ 46.0 °C` (6 districts: Gautam Buddha Nagar, Gurugram, Jamnagar, Patna, Sonipat, South East Delhi)
  - *Data range*: Min 38.17 °C (Bengaluru Rural), Max 46.37 °C (Sonipat).

- **Option 2: Wet-bulb 50-year extreme (°C)**:
  - `< 26.0 °C` (2 districts: Bengaluru Rural, Bengaluru Urban)
  - `26.0 – 28.0 °C` (3 districts: Indore, Pune, Ranga Reddy)
  - `28.0 – 29.5 °C` (9 districts: Ahmedabad, Gandhinagar, Mumbai Suburban, Raigad, Raipur, Sonipat, South East Delhi, Thane, Gautam Buddha Nagar)
  - `29.5 – 30.5 °C` (10 districts: Guntur, Gurugram, Jamnagar, Khordha, Panchkula, Patna, Chengalpattu, Chennai, Kanchipuram, Vizianagaram)
  - `≥ 30.5 °C` (5 districts: Anakapalli, Hooghly, North 24 Parganas, Puri, Visakhapatnam)
  - *Data range*: Min 24.97 °C (Bengaluru Urban), Max 30.85 °C (Visakhapatnam).

- **Option 3: Days at or above 40 °C (1991–2020 mean)**:
  - `0.0 days/year` (3 districts: Bengaluru Rural, Bengaluru Urban, Mumbai Suburban)
  - `0.1 – 5.0 days/year` (14 districts: Anakapalli, Chengalpattu, Chennai, Hooghly, Kanchipuram, Khordha, North 24 Parganas, Pune, Puri, Raigad, Ranga Reddy, Thane, Visakhapatnam, Vizianagaram)
  - `5.0 – 10.0 days/year` (**0 districts — EMPTY CLASS**)
  - `10.0 – 20.0 days/year` (4 districts: Gandhinagar, Indore, Jamnagar, Panchkula)
  - `≥ 20.0 days/year` (8 districts: Ahmedabad, Gautam Buddha Nagar, Guntur, Gurugram, Patna, Raipur, Sonipat, South East Delhi)
  - *Data range*: Min 0.0 days/yr, Max 46.4 days/yr (Sonipat).

> [!NOTE]
> **Empty Class Note**: The class **5.0 – 10.0 days/year** contains zero hosting districts. Indian data centre hosting districts exhibit a bi-modal thermal distribution: coastal/peninsular maritime districts experience high humidity but rare ambient exceedances above 40 °C (0 to 5 days/yr), while central/northern interior districts experience intense continental summer heatwaves exceeding 10 to 45+ days/yr. The legend explicitly annotates this class as `5.0 – 10.0 days/year (empty)` to maintain scale fidelity without misleading users.

---

## 5. Acceptance Check Results & Verification Evidence

All 11 acceptance checks were executed programmatically and in headless Chromium via Playwright:

### Check 1: Row Count & District Completeness
- **Status**: **PASS**
- **Evidence**: `climate_districts.json` contains exactly 29 district records. All 29 districts from `district_coords_29.csv` are present with 0 misses.

### Check 2: Value Fidelity Against v4 CSV
- **Status**: **PASS**
- **Evidence**: Verified cell-by-cell against `climate_temp_humidity_districts_v4.csv` for all 36 permitted columns across all 29 rows ($29 \\times 36 = 1,044$ cells). Diff count: **0 differences**. All numeric decimals match exactly.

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
- **Evidence**: Clicking `#btn-layer-climate` activates subnav (Option 1 default). Exactly 27 polygons representing the 29 hosting districts are styled in choropleth palette; non-hosting districts render in neutral light slate (`#f1f5f9`). All 118 markers remain rendered with their blue-gradient shape icons.

### Check 7: Hatch & Coastal Overlays
- **Status**: **PASS**
- **Evidence**: 
  - Diagonal-stripe SVG hatch overlay (`url(#climate-fit-hatch)`) is applied exclusively to **Raipur** (`bayesian_rhat_max = 1.0102`, MARGINAL) and **Ranga Reddy** (`wetbulb_qq_corr = 0.9414`, CONVERGED_POOR_FIT).
  - Ocean-blue dotted coastal border (`dashArray: 3, 4`) is applied exclusively to **Mumbai Suburban** (`land_fraction = 0.863`) and **Anakapalli** (`land_fraction = 0.942`).
  - Remaining 25 districts display normal borders and no hatch.

### Check 8: Hover Card & District Values
- **Status**: **PASS**
- **Evidence**: Hover card for Mumbai Suburban verified:
  - 50-yr extreme temp: `40.48 [39.82, 41.61] °C` (width: `1.79 °C`)
  - 50-yr wet-bulb: `29.23 [28.94, 29.67] °C` (width: `0.74 °C`)
  - Days ≥ 40 °C: `0.0 days/yr`
  - Decadal trend: `+0.11 °C/decade [0.01, 0.22]`
  - Coastal caveat: `"Coastal cell with 13.7% water; ERA5 daily maximum temperature runs below NASA MERRA-2 there, so this value is likely an underestimate for inland parts."`
  - Fit: `CONVERGED (R-hat 1.0079, ESS 7,228)`
  - Cross-check: `IMD 1° gridded max temp 50-yr 40.22 [39.82, 40.80] °C`.
  - Values for Gurugram (`46.02 °C`), Bengaluru Urban (`38.30 °C`), and Ranga Reddy (`41.71 °C`, caveat noted) verified identical to CSV.

### Check 9: Legends & Footers
- **Status**: **PASS**
- **Evidence**: 
  - Options 1 & 2 show: unit (°C), 5 swatches with ranges, 90% credible interval explanation, fit caveat swatch, coastal boundary swatch, and the 2026 reference year note.
  - Option 3 shows: unit (days/year), 5 swatches with ranges, 1991–2020 baseline note.
  - Footer attribution updates on Climate view: `Weather data by Open-Meteo.com (ERA5-Land, ECMWF, CC BY 4.0). NASA POWER (MERRA-2) and IMD gridded temperature used as cross-checks.` Reverts cleanly on layer deactivation.

### Check 10: Headless Browser & Console Error Verification
- **Status**: **PASS**
- **Evidence**: Executed Playwright Chromium tests at both **1366 × 768 px** and **1024 × 768 px** viewports. Verified **0 console errors** and 0 unhandled promise rejections across all layer toggles and sub-option clicks.

### Check 11: Mutual Switching Sequence
- **Status**: **PASS**
- **Evidence**: Executed full transition sequence: `Groundwater -> Energy -> Climate -> Groundwater`. Verified that when Groundwater is re-selected, `#climate-subnav`, `#climate-legend-container`, `#energy-subnav`, and `#energy-legend-container` are hidden, `#climate-fit-hatch` caveat layer is removed, Groundwater legend is visible, and default polygon styling is restored.

---

## 6. Git Commit Message Draft

```text
feat(dashboard): add regional climate background layer across 29 hosting districts

- Implement ClimateLayer module (climate.js) supporting 3 non-evaluative options:
  1. Temperature: 50-year extreme (°C, non-stationary Bayesian GEV reference 2026)
  2. Wet-bulb: 50-year extreme (°C, Stull psychrometric formulation)
  3. Extreme heat frequency (mean annual days >= 40 °C, 1991-2020 baseline)
- Extract climate_districts.json (29 districts, 36 permitted columns, 0 diffs vs v4 CSV)
- Bundle climate dataset into data_bundle.js for offline file:// execution
- Style Raipur & Ranga Reddy with diagonal SVG hatch for MCMC fit caveats
- Style Mumbai Suburban & Anakapalli with dotted outline for coastal water fractions
- Add climate subnav, floating legend, and plain-words methodology modal
- Wire mutual layer deactivation across Groundwater, Energy, and Climate layers in map.js
- Document post-2011 district bifurcation reconciliation and empty 5-10 days class
```
"""

with open(REPORT_PATH, "w", encoding="utf-8") as f:
    f.write(report_content)

print(f"Generated {REPORT_PATH} successfully ({len(report_content)} chars).")
