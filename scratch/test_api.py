import urllib.request
import json

lat = 22.685321
lon = 75.872235
url = f"https://archive-api.open-meteo.com/v1/archive?latitude={lat}&longitude={lon}&start_date=1950-01-01&end_date=2025-12-31&hourly=temperature_2m,relative_humidity_2m&timezone=Asia%2FKolkata"

req = urllib.request.Request(url, headers={'User-Agent': 'ClimateResearch/3.0'})
try:
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.loads(resp.read().decode('utf-8'))
        print("Success! Keys:", data.keys())
        print("Elevation:", data.get('elevation'))
        print("Hourly count:", len(data.get('hourly', {}).get('time', [])))
except urllib.error.HTTPError as e:
    print(f"HTTP Error {e.code}: {e.reason}")
    print("Headers:", dict(e.headers))
except Exception as e:
    print("Error:", e)
