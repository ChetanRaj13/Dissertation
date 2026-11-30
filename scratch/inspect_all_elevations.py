import json
import gzip
import os
import pandas as pd
from shapely.geometry import shape, box, Point
from shapely.ops import unary_union

coords_path = r'district_coords_29.csv'
era5_dir = r'DATA/climate_cache/era5_hourly'
geojson_path = r'DASHBOARD/india_districts.geojson'

df_coords = pd.read_csv(coords_path)

with open(geojson_path, 'r', encoding='utf-8') as f:
    gj = json.load(f)

# Collect all district geometries
geoms = []
for feat in gj['features']:
    try:
        g = shape(feat['geometry'])
        if not g.is_valid:
            g = g.buffer(0)
        geoms.append(g)
    except Exception:
        pass
india_union = unary_union(geoms)

print("District, State, Elevation, Cell Center, Land Fraction:")
for idx, r in df_coords.iterrows():
    d = r['district']
    s = r['state']
    slug = f"{d}_{s}".replace(' ', '_').lower()
    fn = os.path.join(era5_dir, f"{slug}.json.gz")
    with gzip.open(fn, 'rt', encoding='utf-8') as gz:
        data = json.load(gz)
    elev = float(data.get('elevation', 0.0))
    lat = float(data.get('latitude', r['lat']))
    lon = float(data.get('longitude', r['lon']))
    
    # 0.1 deg cell around Open-Meteo grid point
    # Open-Meteo ERA5-Land resolution is 0.1 deg
    cell = box(lon - 0.05, lat - 0.05, lon + 0.05, lat + 0.05)
    inter = cell.intersection(india_union)
    frac = inter.area / cell.area
    print(f" {d:20s} | {s:15s} | elev={elev:5.1f}m | grid=({lat:.2f},{lon:.2f}) | land_frac={frac:.3f}")
