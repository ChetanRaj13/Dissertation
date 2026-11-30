import os
import pandas as pd

era5_dir = r'DATA/climate_cache/era5_hourly'
coords_path = r'district_coords_29.csv'
df = pd.read_csv(coords_path)
cached = set(f.replace('.json.gz', '') for f in os.listdir(era5_dir) if f.endswith('.json.gz'))

print(f"Total cached ERA5 files: {len(cached)} / {len(df)}")
missing = []
for idx, r in df.iterrows():
    d = r['district']
    s = r['state']
    slug = f"{d}_{s}".replace(' ', '_').lower()
    if slug in cached:
        print(f"  [CACHED] {d}, {s}")
    else:
        print(f"  [MISSING] {d}, {s}")
        missing.append((d, s, r['lat'], r['lon'], slug))

print(f"\nMissing districts ({len(missing)}):")
for m in missing:
    print(f" - {m[0]} ({m[1]})")
