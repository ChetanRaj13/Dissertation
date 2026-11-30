import os
import json
import gzip
import time
import urllib.request
import pandas as pd

coords_path = r'C:\Users\rajch\Desktop\SEM 7\Dissertation\scratch\district_coords_29.csv'
era5_dir = r'C:\Users\rajch\Desktop\SEM 7\Dissertation\data\climate_cache\era5_hourly'
os.makedirs(era5_dir, exist_ok=True)

df = pd.read_csv(coords_path)
cached = set(f.replace('.json.gz', '') for f in os.listdir(era5_dir))

priority_list = [
    'Mumbai Suburban', 'Thane', 'Raigad', 'Pune',
    'Chennai', 'Chengalpattu', 'Kanchipuram',
    'Bengaluru Urban', 'Bengaluru Rural',
    'Ranga Reddy', 'Gurugram', 'Sonipat',
    'Gautam Buddha Nagar', 'Indore'
]

remaining = []
for idx, r in df.iterrows():
    d = r['district']
    s = r['state']
    slug = f"{d}_{s}".replace(' ', '_').lower()
    if slug not in cached:
        remaining.append((d, s, r['lat'], r['lon'], slug))

def get_priority(item):
    d = item[0]
    if d in priority_list:
        return priority_list.index(d)
    return len(priority_list) + 10

remaining_sorted = sorted(remaining, key=get_priority)

print(f"Starting sequential download for {len(remaining_sorted)} remaining districts...", flush=True)

for i, (d, s, lat, lon, slug) in enumerate(remaining_sorted, 1):
    era5_file = os.path.join(era5_dir, f"{slug}.json.gz")
    if os.path.exists(era5_file):
        print(f"[{i}/{len(remaining_sorted)}] Already cached: {d}, {s}", flush=True)
        continue
    
    url = f"https://archive-api.open-meteo.com/v1/archive?latitude={lat}&longitude={lon}&start_date=1950-01-01&end_date=2025-12-31&hourly=temperature_2m,relative_humidity_2m&timezone=Asia%2FKolkata"
    
    max_retries = 5
    success = False
    
    for attempt in range(max_retries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'ClimateResearch/2.0'})
            with urllib.request.urlopen(req, timeout=120) as resp:
                raw = resp.read()
                data = json.loads(raw.decode('utf-8'))
                if 'hourly' in data:
                    with gzip.open(era5_file, 'wb') as f:
                        f.write(raw)
                    success = True
                    print(f"[{i}/{len(remaining_sorted)}] Successfully downloaded and cached: {d}, {s} (size: {os.path.getsize(era5_file)/1024:.1f} KB)", flush=True)
                    break
                else:
                    print(f"[{i}/{len(remaining_sorted)}] Unexpected response format for {d}: {data.keys()}", flush=True)
        except urllib.error.HTTPError as e:
            if e.code == 429:
                retry_after = e.headers.get('Retry-After')
                reset_ts = e.headers.get('X-RateLimit-Reset')
                print(f"[{i}/{len(remaining_sorted)}] HTTP 429 Rate Limited on {d}. Retry-After: {retry_after}s, Reset: {reset_ts}", flush=True)
                sleep_secs = int(retry_after) if retry_after else 60
                # If sleep_secs is reasonable, sleep and retry
                if sleep_secs <= 300:
                    print(f"Sleeping {sleep_secs + 5}s before retry...", flush=True)
                    time.sleep(sleep_secs + 5)
                else:
                    print(f"Hourly cap blocking ({sleep_secs}s remaining). Stopping sequential loop.", flush=True)
                    break
            else:
                print(f"[{i}/{len(remaining_sorted)}] HTTP Error {e.code} for {d}: {e.reason}", flush=True)
                time.sleep(5)
        except Exception as e:
            print(f"[{i}/{len(remaining_sorted)}] Error on {d} (attempt {attempt+1}): {e}", flush=True)
            time.sleep(5)
            
    if not success:
        print(f"Failed to download {d}, {s}. Check rate limit.", flush=True)
        # Check if rate limited and broken out
        if not os.path.exists(era5_file):
            print("Stopping further downloads due to rate limit.", flush=True)
            break
            
    # Polite delay between requests (2.5s)
    time.sleep(2.5)

current_cached = [f.replace('.json.gz', '') for f in os.listdir(era5_dir)]
print(f"\nFetch phase ended. Total cached now: {len(current_cached)} of 29 districts.", flush=True)
