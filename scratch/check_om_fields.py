import urllib.request
import json

# Check Open-Meteo options or variables
url = "https://archive-api.open-meteo.com/v1/archive?latitude=19.102&longitude=72.888&start_date=2020-01-01&end_date=2020-01-02&hourly=temperature_2m&timezone=Asia%2FKolkata"
req = urllib.request.Request(url, headers={'User-Agent': 'ClimateResearch/3.0'})
try:
    with urllib.request.urlopen(req, timeout=30) as resp:
        d = json.loads(resp.read().decode('utf-8'))
        print(d.keys())
        print("Elevation:", d.get('elevation'))
except Exception as e:
    print(e)
