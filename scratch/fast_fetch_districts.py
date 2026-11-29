import os
import json
import gzip
import time
import urllib.request
import pandas as pd
from concurrent.futures import ThreadPoolExecutor

coords_path = r'C:\Users\rajch\Desktop\SEM 7\Dissertation\scratch\district_coords_29.csv'
era5_dir = r'C:\Users\rajch\Desktop\SEM 7\Dissertation\data\climate_cache\era5_hourly'
nasa_dir = r'C:\Users\rajch\Desktop\SEM 7\Dissertation\data\climate_cache\nasa_power'

os.makedirs(era5_dir, exist_ok=True)
os.makedirs(nasa_dir, exist_ok=True)

df = pd.read_csv(coords_path)

def process_district(row):
    d = row['district']
    s = row['state']
    lat = row['lat']
    lon = row['lon']
    slug = f"{d}_{s}".replace(' ', '_').lower()
    
    era5_file = os.path.join(era5_dir, f"{slug}.json.gz")
    nasa_file = os.path.join(nasa_dir, f"{slug}.json")
    
    # 1. ERA5
    if not os.path.exists(era5_file):
        era5_url = f"https://archive-api.open-meteo.com/v1/archive?latitude={lat}&longitude={lon}&start_date=1950-01-01&end_date=2025-12-31&hourly=temperature_2m,relative_humidity_2m,dew_point_2m&timezone=Asia%2FKolkata"
        for attempt in range(4):
            try:
                req = urllib.request.Request(era5_url, headers={'User-Agent': 'ClimateResearch/1.0'})
                with urllib.request.urlopen(req, timeout=90) as resp:
                    raw = resp.read()
                    test_obj = json.loads(raw.decode('utf-8'))
                    if 'hourly' in test_obj:
                        with gzip.open(era5_file, 'wb') as f:
                            f.write(raw)
                        break
            except Exception as e:
                time.sleep(2 * (attempt + 1))
    
    # 2. NASA POWER
    if not os.path.exists(nasa_file):
        nasa_url = f"https://power.larc.nasa.gov/api/temporal/daily/point?parameters=T2M_MAX,RH2M,T2MWET&community=RE&longitude={lon}&latitude={lat}&start=19810101&end=20251231&format=JSON"
        for attempt in range(4):
            try:
                req = urllib.request.Request(nasa_url, headers={'User-Agent': 'ClimateResearch/1.0'})
                with urllib.request.urlopen(req, timeout=90) as resp:
                    raw = resp.read()
                    data = json.loads(raw.decode('utf-8'))
                    if 'properties' in data:
                        with open(nasa_file, 'w', encoding='utf-8') as f:
                            json.dump(data, f)
                        break
            except Exception as e:
                time.sleep(2 * (attempt + 1))
    
    has_era = os.path.exists(era5_file)
    has_nasa = os.path.exists(nasa_file)
    print(f"Done: {d}, {s} (ERA5={has_era}, NASA={has_nasa})", flush=True)
    return d, has_era, has_nasa

print(f"Launching 3-thread fetch for {len(df)} districts...", flush=True)
with ThreadPoolExecutor(max_workers=3) as executor:
    futures = [executor.submit(process_district, row) for _, row in df.iterrows()]
    for f in futures:
        f.result()

print("All districts fetched successfully!", flush=True)
