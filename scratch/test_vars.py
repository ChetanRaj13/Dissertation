import urllib.request
import json

# Check if Open-Meteo supports surface_pressure, soil variables, or if there's any land_sea_mask
# In Open-Meteo ERA5-Land archive API, what variables are available?
test_vars = [
    "temperature_2m",
    "relative_humidity_2m",
    "surface_pressure"
]
url = f"https://archive-api.open-meteo.com/v1/archive?latitude=19.1&longitude=72.9&start_date=2020-01-01&end_date=2020-01-01&hourly={','.join(test_vars)}"
try:
    with urllib.request.urlopen(url) as resp:
        d = json.loads(resp.read().decode('utf-8'))
        print("Success with variables:", d.get('hourly', {}).keys())
except urllib.error.HTTPError as e:
    print("HTTP Error:", e.code, e.read().decode('utf-8'))
