import json
import pandas as pd
from shapely.geometry import shape, box
from shapely.ops import unary_union

coords_path = r'district_coords_29.csv'
geojson_path = r'DASHBOARD/india_districts.geojson'

df_coords = pd.read_csv(coords_path)
with open(geojson_path, 'r', encoding='utf-8') as f:
    gj = json.load(f)

# Build unified land polygon from all features in india_districts.geojson
geoms = []
for feat in gj['features']:
    try:
        g = shape(feat['geometry'])
        if g.is_valid:
            geoms.append(g)
        else:
            geoms.append(g.buffer(0))
    except Exception:
        pass

india_land = unary_union(geoms)
print("India land geometry unioned successfully.")

results = []
for idx, r in df_coords.iterrows():
    d = r['district']
    s = r['state']
    lat = r['lat']
    lon = r['lon']
    
    # 0.1 x 0.1 degree box around cell center
    cell = box(lon - 0.05, lat - 0.05, lon + 0.05, lat + 0.05)
    cell_area = cell.area
    
    inter = cell.intersection(india_land)
    inter_area = inter.area
    frac = min(1.0, max(0.0, inter_area / cell_area))
    results.append({'district': d, 'state': s, 'lat': lat, 'lon': lon, 'land_fraction': round(frac, 3)})

res_df = pd.DataFrame(results)
print(res_df.to_string())
