import os
import json
import gzip
import time
import urllib.request
import pandas as pd

coords_path = r'district_coords_29.csv'
era5_dir = r'DATA/climate_cache/era5_hourly'
os.makedirs(era5_dir, exist_ok=True)

df = pd.read_csv(coords_path)
cached = set(f.replace('.json.gz', '') for f in os.listdir(era5_dir) if f.endswith('.json.gz'))

# Priority order specified:
# Priority: Indore, Gautam Buddha Nagar, Gandhinagar, then the rest.
priority_list = [
    'Indore',
    'Gautam Buddha Nagar',
    'Gandhinagar',
    'Jamnagar',
    'Panchkula',
    'Khordha',
    'Puri',
    'Hooghly',
    'North 24 Parganas'
]

targets = []
for p in priority_list:
    row = df[df['district'] == p]
    if len(row) > 0:
        r = row.iloc[0]
        slug = f"{r['district']}_{r['state']}".replace(' ', '_').lower()
        if slug not in cached:
            targets.append((r['district'], r['state'], r['lat'], r['lon'], slug))

print(f"Total missing districts to fetch: {len(targets)}", flush=True)
for t in targets:
    print(f" - {t[0]} ({t[1]}): lat={t[2]}, lon={t[3]} -> {t[4]}", flush=True)

for i, (d, s, lat, lon, slug) in enumerate(targets, 1):
    era5_file = os.path.join(era5_dir, f"{slug}.json.gz")
    if os.path.exists(era5_file):
        print(f"[{i}/{len(targets)}] Already exists: {d}, {s}", flush=True)
        continue
    
    url = f"https://archive-api.open-meteo.com/v1/archive?latitude={lat}&longitude={lon}&start_date=1950-01-01&end_date=2025-12-31&hourly=temperature_2m,relative_humidity_2m&timezone=Asia%2FKolkata"
    print(f"\n[{i}/{len(targets)}] Fetching {d}, {s}...", flush=True)
    
    max_retries = 5
    success = False
    
    for attempt in range(max_retries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'ClimateResearch/3.0'})
            t0 = time.time()
            with urllib.request.urlopen(req, timeout=120) as resp:
                raw = resp.read()
                elapsed = time.time() - t0
                data = json.loads(raw.decode('utf-8'))
                if 'hourly' in data and len(data['hourly'].get('time', [])) > 0:
                    with gzip.open(era5_file, 'wb') as f:
                        f.write(raw)
                    success = True
                    elev = data.get('elevation', 'N/A')
                    print(f"[{i}/{len(targets)}] SUCCESS: {d}, {s} (elevation: {elev}m, size: {os.path.getsize(era5_file)/1024:.1f} KB, time: {elapsed:.1f}s)", flush=True)
                    break
                else:
                    print(f"[{i}/{len(targets)}] Unexpected response format for {d}: {list(data.keys())}", flush=True)
        except urllib.error.HTTPError as e:
            if e.code == 429:
                retry_after = e.headers.get('Retry-After')
                reset_ts = e.headers.get('X-RateLimit-Reset')
                print(f"[{i}/{len(targets)}] HTTP 429 Rate Limited on {d}. Retry-After: {retry_after}s, Reset: {reset_ts}", flush=True)
                sleep_secs = int(retry_after) if retry_after else 60
                if sleep_secs <= 600:
                    print(f"Sleeping {sleep_secs + 10}s before retry...", flush=True)
                    time.sleep(sleep_secs + 10)
                else:
                    print(f"Long rate limit ({sleep_secs}s). Waiting...", flush=True)
                    time.sleep(sleep_secs + 10)
            else:
                print(f"[{i}/{len(targets)}] HTTP Error {e.code} for {d}: {e.reason}", flush=True)
                time.sleep(10)
        except Exception as e:
            print(f"[{i}/{len(targets)}] Error on {d} (attempt {attempt+1}): {e}", flush=True)
            time.sleep(10)
            
    if not success:
        print(f"Failed to download {d}, {s}. Halting.", flush=True)
        break
        
    # Polite delay between requests
    time.sleep(3.0)

cached_now = [f.replace('.json.gz', '') for f in os.listdir(era5_dir) if f.endswith('.json.gz')]
print(f"\nFetch script completed. Total cached ERA5: {len(cached_now)} of 29 districts.", flush=True)
