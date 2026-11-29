import json
import pandas as pd
from shapely.geometry import shape

# Load 29 districts
districts_df = pd.read_csv(r'C:\Users\rajch\Desktop\SEM 7\Dissertation\district_energy_matching_v3.csv')

# Load data_centres.json
with open(r'C:\Users\rajch\Desktop\SEM 7\Dissertation\DASHBOARD\data_centres.json', 'r', encoding='utf-8') as f:
    dcs = json.load(f)

# Load GeoJSON
with open(r'C:\Users\rajch\Desktop\SEM 7\Dissertation\DASHBOARD\india_districts.geojson', 'r', encoding='utf-8') as f:
    geojson = json.load(f)

# Build GeoJSON district centroid map
# Map by (district.lower(), state.lower())
geo_centroids = {}
for feat in geojson['features']:
    props = feat.get('properties', {})
    d_name = (props.get('district') or '').strip().lower()
    s_name = (props.get('state') or '').strip().lower()
    geom = shape(feat['geometry'])
    centroid = geom.centroid
    geo_centroids[(d_name, s_name)] = (centroid.y, centroid.x) # lat, lon

print("Total GeoJSON features:", len(geojson['features']))

# Check the 29 districts
results = []
for idx, r in districts_df.iterrows():
    d = r['district'].strip()
    s = r['state'].strip()
    
    # Facilities matching this district
    matching_dcs = [dc for dc in dcs if dc.get('district', '').strip().lower() == d.lower() and 
                    dc.get('state', '').strip().lower() == s.lower()]
    
    # Filter for verified facility coordinates at Locality/SEZ (~5 km) precision or better
    # In data_centres.json: has_verified_coordinate == True and precision_tier in ['Plot or village', 'Locality or industrial area', 'Exact site', ...]
    verified_dcs = [dc for dc in matching_dcs if dc.get('has_verified_coordinate') and dc.get('latitude') is not None]
    
    if len(verified_dcs) > 0:
        mean_lat = sum(dc['latitude'] for dc in verified_dcs) / len(verified_dcs)
        mean_lon = sum(dc['longitude'] for dc in verified_dcs) / len(verified_dcs)
        coord_basis = f"facility_centroid ({len(verified_dcs)} facilities)"
        results.append({
            'district': d,
            'state': s,
            'lat': round(mean_lat, 6),
            'lon': round(mean_lon, 6),
            'coord_basis': 'facility_centroid',
            'facility_count': len(verified_dcs),
            'source': 'data_centres_final_v1_2 / data_centres.json'
        })
    else:
        # Fall back to district centroid from GeoJSON
        # Find match in GeoJSON
        geo_match = geo_centroids.get((d.lower(), s.lower()))
        if not geo_match:
            # try fuzzy or district name only
            candidates = [v for k, v in geo_centroids.items() if k[0] == d.lower()]
            if candidates:
                geo_match = candidates[0]
        
        if geo_match:
            results.append({
                'district': d,
                'state': s,
                'lat': round(geo_match[0], 6),
                'lon': round(geo_match[1], 6),
                'coord_basis': 'district_centroid',
                'facility_count': 0,
                'source': 'india_districts.geojson'
            })
        else:
            print(f"ERROR: No GeoJSON centroid found for {d}, {s}")

res_df = pd.DataFrame(results)
print(f"\nResolved coordinates for {len(res_df)} of 29 districts:")
print(res_df.to_string())
