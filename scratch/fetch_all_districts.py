import os
import json
import gzip
import time
import urllib.request
import pandas as pd

coords_path = r'C:\Users\rajch\Desktop\SEM 7\Dissertation\scratch\district_coords_29.csv'
era5_dir = r'C:\Users\rajch\Desktop\SEM 7\Dissertation\data\climate_cache\era5_hourly'
nasa_dir = r'C:\Users\rajch\Desktop\SEM 7\Dissertation\data\climate_cache\nasa_power'

os.makedirs(era5_dir, exist_ok=True)
os.makedirs(nasa_dir, exist_ok=True)

df = pd.read_csv(coords_path)

print(f"Starting fetch for {len(df)} districts...")

for idx, row in df.iterrows():
    d = row['district']
    s = row['state']
    lat = row['lat']
    lon = row['lon']
    slug = f"{d}_{s}".replace(' ', '_').lower()
    
    era5_file = os.path.join(era5_dir, f"{slug}.json.gz")
    nasa_file = os.path.join(nasa_dir, f"{slug}.json")
    
    # 1. Fetch ERA5 if not present
    if not os.path.exists(era5_file):
        era5_url = f"https://archive-api.open-meteo.com/v1/archive?latitude={lat}&longitude={lon}&start_date=1950-01-01&end_date=2025-12-31&hourly=temperature_2m,relative_humidity_2m,dew_point_2m&timezone=Asia%2FKolkata"
        success = False
        for attempt in range(4):
            try:
                req = urllib.request.Request(era5_url, headers={'User-Agent': 'ClimateResearch/1.0'})
                with urllib.request.urlopen(req, timeout=90) as resp:
                    raw = resp.read()
                    # Validate JSON before writing
                    test_obj = json.loads(raw.decode('utf-8'))
                    if 'hourly' in test_obj:
                        with gzip.open(era5_file, 'wb') as f:
                            f.write(raw)
                        success = True
                        break
                    else:
                        print(f"Invalid ERA5 response for {d}: {test_obj.get('reason', 'unknown')}")
            except Exception as e:
                print(f"Attempt {attempt+1} failed for ERA5 {d}: {e}")
                time.sleep(3 * (attempt + 1))
        if not success:
            print(f"FAILED to fetch ERA5 for {d}, {s}")
        time.sleep(1.5)
    else:
        # Already exists
        pass

    # 2. Fetch NASA POWER if not present
    if not os.path.exists(nasa_file):
        nasa_url = f"https://power.larc.nasa.gov/api/temporal/daily/point?parameters=T2M_MAX,RH2M,T2MWET&community=RE&longitude={lon}&latitude={lat}&start=19810101&end=20251231&format=JSON"
        success = False
        for attempt in range(4):
            try:
                req = urllib.request.Request(nasa_url, headers={'User-Agent': 'ClimateResearch/1.0'})
                with urllib.request.urlopen(req, timeout=90) as resp:
                    raw = resp.read()
                    data = json.loads(raw.decode('utf-8'))
                    if 'properties' in data:
                        with open(nasa_file, 'w', encoding='utf-8') as f:
                            json.dump(data, f)
                        success = True
                        break
                    else:
                        print(f"Invalid NASA response for {d}")
            except Exception as e:
                print(f"Attempt {attempt+1} failed for NASA {d}: {e}")
                time.sleep(3 * (attempt + 1))
        if not success:
            print(f"FAILED to fetch NASA POWER for {d}, {s}")
        time.sleep(1.0)
    
    print(f"[{idx+1}/{len(df)}] {d}, {s}: ERA5={'OK' if os.path.exists(era5_file) else 'MISSING'}, NASA={'OK' if os.path.exists(nasa_file) else 'MISSING'}")

print("All fetches finished!")
