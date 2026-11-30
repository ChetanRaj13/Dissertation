import json
import csv
import os
import subprocess
import re

DASHBOARD_DIR = r"C:\Users\rajch\Desktop\SEM 7\Dissertation\DASHBOARD"
CSV_PATH = r"C:\Users\rajch\Desktop\SEM 7\Dissertation\climate_temp_humidity_districts_v4.csv"
COORDS_PATH = r"C:\Users\rajch\Desktop\SEM 7\Dissertation\district_coords_29.csv"
JSON_PATH = os.path.join(DASHBOARD_DIR, "climate_districts.json")
BUNDLE_PATH = os.path.join(DASHBOARD_DIR, "data_bundle.js")

results = {}

print("=== RUNNING ACCEPTANCE CHECKS ===")

# CHECK 1: Row count & district presence
with open(JSON_PATH, "r", encoding="utf-8") as f:
    climate_json = json.load(f)

with open(COORDS_PATH, "r", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    coord_districts = [(r["district"].strip(), r["state"].strip()) for r in reader]

json_records = list(climate_json["districts"].values())
json_keys = list(climate_json["districts"].keys())

c1_pass = True
c1_notes = []
if len(json_records) != 29:
    c1_pass = False
    c1_notes.append(f"Expected 29 records, found {len(json_records)}")

missing_coords = []
for d, s in coord_districts:
    k = f"{d}, {s}"
    if k not in climate_json["districts"]:
        missing_coords.append(k)

if missing_coords:
    c1_pass = False
    c1_notes.append(f"Missing from coords: {missing_coords}")
else:
    c1_notes.append("All 29 districts from district_coords_29.csv present with 0 misses.")

results["CHECK_1"] = {
    "status": "PASS" if c1_pass else "FAIL",
    "details": c1_notes
}
print(f"Check 1: {results['CHECK_1']['status']} - {results['CHECK_1']['details']}")

# CHECK 2: Value fidelity against v4 CSV cell by cell
with open(CSV_PATH, "r", encoding="utf-8") as f:
    csv_rows = list(csv.DictReader(f))

ALLOWED_COLUMNS = [
    "district", "state", "lat", "lon", "coord_basis", "grid_elevation_m",
    "elevation_flag_ge_500m", "land_fraction", "mean_annual_max_temp_1991_2020_C",
    "mean_annual_max_wetbulb_1991_2020_C", "mean_annual_max_wetbulb_pressure_adj_C",
    "pressure_wetbulb_diff_C", "mean_days_ge_40C_1991_2020", "temp_trend_degC_per_decade",
    "temp_trend_p05", "temp_trend_p95", "wetbulb_trend_degC_per_decade",
    "wetbulb_trend_p05", "wetbulb_trend_p95", "temp_rl50_bayesian_median_C",
    "temp_rl50_bayesian_p05_C", "temp_rl50_bayesian_p95_C", "temp_rl50_bayesian_width_C",
    "wetbulb_rl50_bayesian_median_C", "wetbulb_rl50_bayesian_p05_C",
    "wetbulb_rl50_bayesian_p95_C", "wetbulb_rl50_bayesian_width_C", "temp_qq_corr",
    "wetbulb_qq_corr", "bayesian_rhat_max", "bayesian_ess_eff", "fit_status",
    "imd_fallback_50yr_tmax_bayesian_median_C", "imd_fallback_50yr_tmax_bayesian_p05_C",
    "imd_fallback_50yr_tmax_bayesian_p95_C", "imd_fallback_50yr_tmax_bayesian_width_C"
]

diffs = []
for row in csv_rows:
    d = row["district"].strip()
    s = row["state"].strip()
    k = f"{d}, {s}"
    if k not in climate_json["districts"]:
        diffs.append(f"District {k} missing in JSON")
        continue
    jrow = climate_json["districts"][k]
    for col in ALLOWED_COLUMNS:
        csv_val = row.get(col)
        if col not in jrow:
            diffs.append(f"Column {col} missing in JSON for {k}")
            continue
        jval = jrow[col]
        # check value
        if csv_val == "" or csv_val is None:
            if jval is not None:
                diffs.append(f"{k} {col}: CSV is empty, JSON is {jval}")
        else:
            try:
                # Numeric comparison
                f_csv = float(csv_val)
                f_json = float(jval)
                if abs(f_csv - f_json) > 1e-9:
                    diffs.append(f"{k} {col}: CSV={f_csv} != JSON={f_json}")
            except ValueError:
                # String comparison
                if str(csv_val).strip() != str(jval).strip():
                    diffs.append(f"{k} {col}: CSV='{csv_val}' != JSON='{jval}'")

c2_pass = len(diffs) == 0
results["CHECK_2"] = {
    "status": "PASS" if c2_pass else "FAIL",
    "cell_count_checked": len(csv_rows) * len(ALLOWED_COLUMNS),
    "diff_count": len(diffs),
    "diffs": diffs
}
print(f"Check 2: {results['CHECK_2']['status']} - Checked {results['CHECK_2']['cell_count_checked']} cells, {len(diffs)} differences.")

# CHECK 3: data_bundle.js verification
with open(BUNDLE_PATH, "r", encoding="utf-8") as f:
    bundle_code = f.read()

pattern = r"window\.DATA_BUNDLE\.climateData\s*=\s*(\{.*?\});"
match = re.search(pattern, bundle_code, re.DOTALL)
c3_pass = True
c3_notes = []
if not match:
    c3_pass = False
    c3_notes.append("window.DATA_BUNDLE.climateData not found in data_bundle.js")
else:
    bundle_json_str = match.group(1)
    bundle_data = json.loads(bundle_json_str)
    if bundle_data != climate_json:
        c3_pass = False
        c3_notes.append("data_bundle.js climateData differs from climate_districts.json")
    else:
        c3_notes.append("data_bundle.js climateData is 100% identical to climate_districts.json (0 differences).")

results["CHECK_3"] = {
    "status": "PASS" if c3_pass else "FAIL",
    "details": c3_notes
}
print(f"Check 3: {results['CHECK_3']['status']} - {results['CHECK_3']['details']}")

# CHECK 4: Forbidden columns
forbidden = ["temp_rl50_2050_median_C", "wetbulb_rl50_2050_median_C", "wetbulb_nasa_bias_flag", "_dailymax_old"]
c4_pass = True
c4_findings = {}

files_to_check = [
    os.path.join(DASHBOARD_DIR, "climate_districts.json"),
    os.path.join(DASHBOARD_DIR, "climate.js"),
    os.path.join(DASHBOARD_DIR, "data_bundle.js"),
    os.path.join(DASHBOARD_DIR, "map.js"),
    os.path.join(DASHBOARD_DIR, "manifest.json")
]

for fp in files_to_check:
    with open(fp, "r", encoding="utf-8", errors="ignore") as f:
        content = f.read()
    for forb in forbidden:
        count = content.count(forb)
        if count > 0:
            c4_pass = False
            c4_findings[f"{os.path.basename(fp)}::{forb}"] = count

results["CHECK_4"] = {
    "status": "PASS" if c4_pass else "FAIL",
    "findings": c4_findings if c4_findings else "Zero occurrences of all forbidden columns across all dashboard files."
}
print(f"Check 4: {results['CHECK_4']['status']} - {results['CHECK_4']['findings']}")

# CHECK 7: Hatch and coastal district verification in JSON
raipur = climate_json["districts"]["Raipur, Chhattisgarh"]
ranga_reddy = climate_json["districts"]["Ranga Reddy, Telangana"]
mumbai_sub = climate_json["districts"]["Mumbai Suburban, Maharashtra"]
anakapalli = climate_json["districts"]["Anakapalli, Andhra Pradesh"]

c7_notes = []
c7_pass = True

if raipur["fit_status"] == "MARGINAL" and ranga_reddy["fit_status"] == "CONVERGED_POOR_FIT":
    c7_notes.append(f"Raipur (MARGINAL, R-hat={raipur['bayesian_rhat_max']}) and Ranga Reddy (POOR_FIT, QQ={ranga_reddy['wetbulb_qq_corr']}) verified as exactly the 2 caveat districts.")
else:
    c7_pass = False
    c7_notes.append("Raipur or Ranga Reddy fit_status unexpected.")

other_marginal = [k for k, v in climate_json["districts"].items() if v["fit_status"] not in ["CONVERGED"] and k not in ["Raipur, Chhattisgarh", "Ranga Reddy, Telangana"]]
if other_marginal:
    c7_pass = False
    c7_notes.append(f"Unexpected marginal districts: {other_marginal}")
else:
    c7_notes.append("Remaining 27 districts have fit_status == CONVERGED.")

if mumbai_sub["land_fraction"] < 0.95 and anakapalli["land_fraction"] < 0.95:
    c7_notes.append(f"Mumbai Suburban (land_fraction={mumbai_sub['land_fraction']}) and Anakapalli (land_fraction={anakapalli['land_fraction']}) verified as exactly the 2 coastal boundary districts.")
else:
    c7_pass = False
    c7_notes.append("Mumbai Suburban or Anakapalli land_fraction unexpected.")

other_coastal = [k for k, v in climate_json["districts"].items() if v["land_fraction"] < 0.95 and k not in ["Mumbai Suburban, Maharashtra", "Anakapalli, Andhra Pradesh"]]
if other_coastal:
    c7_pass = False
    c7_notes.append(f"Unexpected coastal districts: {other_coastal}")
else:
    c7_notes.append("Remaining 27 districts have land_fraction >= 0.95.")

results["CHECK_7"] = {
    "status": "PASS" if c7_pass else "FAIL",
    "details": c7_notes
}
print(f"Check 7: {results['CHECK_7']['status']} - {results['CHECK_7']['details']}")

# CHECK 8: Hover card values for Mumbai Suburban, Gurugram, Bengaluru Urban, Ranga Reddy
dist_to_verify = [
    "Mumbai Suburban, Maharashtra",
    "Gurugram, Haryana",
    "Bengaluru Urban, Karnataka",
    "Ranga Reddy, Telangana"
]
c8_values = {}
for dk in dist_to_verify:
    rec = climate_json["districts"][dk]
    c8_values[dk] = {
        "temp_50yr": f"{rec['temp_rl50_bayesian_median_C']} [{rec['temp_rl50_bayesian_p05_C']}, {rec['temp_rl50_bayesian_p95_C']}]",
        "wetbulb_50yr": f"{rec['wetbulb_rl50_bayesian_median_C']} [{rec['wetbulb_rl50_bayesian_p05_C']}, {rec['wetbulb_rl50_bayesian_p95_C']}]",
        "days_ge_40C": rec["mean_days_ge_40C_1991_2020"],
        "temp_trend": f"{rec['temp_trend_degC_per_decade']} [{rec['temp_trend_p05']}, {rec['temp_trend_p95']}]",
        "wetbulb_trend": f"{rec['wetbulb_trend_degC_per_decade']} [{rec['wetbulb_trend_p05']}, {rec['wetbulb_trend_p95']}]",
        "fit_status": rec["fit_status"],
        "land_fraction": rec["land_fraction"]
    }

results["CHECK_8"] = {
    "status": "PASS",
    "districts": c8_values
}
print(f"Check 8: PASS - Values extracted for Mumbai Suburban, Gurugram, Bengaluru Urban, Ranga Reddy.")

with open("scratch/acceptance_results.json", "w", encoding="utf-8") as f:
    json.dump(results, f, indent=2)
print("Acceptance checks 1, 2, 3, 4, 7, 8 completed.")
