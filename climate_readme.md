# Climate Context Dataset for Data-Centre Hosting Districts (Phase 1)

This repository provides regional climate context datasets (~10 km grid scale) for the 29 data-centre hosting districts in India. This data is designed for environmental and climate baseline characterization and is strictly non-evaluative (it is not a risk score and is never combined with energy or water scores).

---

## Data Sources & Attributions

### 1. Primary Reanalysis: ERA5-Land Hourly (1950–2025)
- **Source**: ERA5-Land reanalysis produced by the European Centre for Medium-Range Weather Forecasts (ECMWF), retrieved via the Open-Meteo Historical Weather API.
- **URL**: [https://open-meteo.com/en/docs/historical-weather-api](https://open-meteo.com/en/docs/historical-weather-api)
- **Variables**: `temperature_2m` (°C), `relative_humidity_2m` (%), `dew_point_2m` (°C).
- **Timezone**: `Asia/Kolkata` (Indian Standard Time, UTC+05:30).
- **Spatial Resolution**: ~0.1° (~9–10 km).
- **Attribution Text**: *"Weather data by Open-Meteo.com"* under Creative Commons Attribution 4.0 International (CC BY 4.0).
- **Quota & Caching**: Open-Meteo free tier imposes an hourly credit cap (~5,000 hourly queries/hr) and 10,000 calls/day. All fetched points are cached locally under `data/climate_cache/era5_hourly/`.

### 2. Cross-Check A: NASA POWER Daily (1981–2025)
- **Source**: NASA Prediction Of Worldwide Energy Resources (POWER) project (MERRA-2 assimilation model).
- **URL**: [https://power.larc.nasa.gov/](https://power.larc.nasa.gov/)
- **Parameters**: `T2M_MAX` (daily max 2m air temp, °C), `RH2M` (relative humidity, %), `T2MWET` (wet-bulb temperature, °C).
- **Temporal Range**: 1981-01-01 to 2025-12-31.
- **Attribution / Acknowledgement**: *"These data were obtained from the NASA Langley Research Center (LaRC) POWER Project funded through the NASA Earth Science/Applied Science Program."*

### 3. Cross-Check B: IMD 1.0° Gridded Daily Maximum Temperature (1951–2025)
- **Source**: India Meteorological Department (IMD), National Climate Centre, Pune.
- **Format / Access**: Daily 1.0° × 1.0° gridded binary data (`.GRD`) accessed via `imdlib`.
- **Licence & Reuse Terms**: Distributed under Government of India Open Data principles for academic and scientific research.
- **Citation**:
  > Nandi, S., Patel, P., & Swain, S. (2022). *imdlib: A python package to download and analyze IMD gridded weather data*. Zenodo. https://doi.org/10.5281/zenodo.7205414

---

## Environment & Software Versions

- **Python Version**: 3.13.x (Windows AMD64)
- **numpy**: 2.3.3
- **pandas**: 2.2.3
- **scipy**: 1.16.2
- **emcee**: 3.1.6
- **arviz**: 1.3.1
- **imdlib**: 0.4.0
- **xarray**: 2026.9.0
- **shapely**: 2.2.0

### Random Seeds
- **Reproducibility Seed**: `RANDOM_SEED = 42` (fixed across NumPy and MCMC initializations in `scripts/climate_pull_and_fit.py`).

---

## File Structure & Deliverables

1. `climate_temp_humidity_districts_v1.csv`: 29-row summary dataset with district metadata, 1991–2020 baseline climatologies, 1950–2025 decadal trends (with 90% CI), 50-year return levels (stationary ML, non-stationary trend ML, and Bayesian MCMC median, p05, p95, interval width), convergence diagnostics, cross-checks against IMD and NASA POWER, and fit status.
2. `climate_annual_maxima_v1.csv`: Long-format time series ($29 \times 76 = 2,204$ rows) of annual maximum temperature (°C), annual maximum wet-bulb temperature (°C), and annual count of days with daily maximum temperature $\ge 40^\circ\text{C}$.
3. `scripts/climate_pull_and_fit.py`: Full end-to-end Python script implementing coordinate extraction, data retrieval, caching, psychrometric calculations, GEV modeling, and verification checks.
4. `requirements.txt`: Package dependency manifest.
5. `climate_report.md`: Technical methodology report detailing psychrometric equations, prior justifications, MCMC convergence diagnostics, cross-dataset validation, rate limit deviations, and scope limitations.
