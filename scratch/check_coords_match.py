import pandas as pd
import json

districts_df = pd.read_csv(r'C:\Users\rajch\Desktop\SEM 7\Dissertation\district_energy_matching_v3.csv')
dc_df = pd.read_csv(r'C:\Users\rajch\Desktop\files to upload\data_centres_final_v1_2.csv')

with open(r'C:\Users\rajch\Desktop\SEM 7\Dissertation\DASHBOARD\india_districts.geojson', 'r', encoding='utf-8') as f:
    geojson = json.load(f)

# Build geojson lookup
geo_districts = {}
for feat in geojson['features']:
    props = feat.get('properties', {})
    d_name = props.get('district') or props.get('district_name') or props.get('NAME_2')
    st_name = props.get('state') or props.get('state_name') or props.get('NAME_1')
    if d_name:
        geo_districts[(d_name.strip().lower(), st_name.strip().lower() if st_name else '')] = feat

print(f"Total districts in matching v3: {len(districts_df)}")

for idx, r in districts_df.iterrows():
    d = r['district'].strip()
    st = r['state'].strip()
    
    matches = dc_df[(dc_df['district'].fillna('').str.strip().str.lower() == d.lower()) & 
                    (dc_df['state'].fillna('').str.strip().str.lower() == st.lower())]
    if len(matches) == 0:
        # try district only
        matches = dc_df[dc_df['district'].fillna('').str.strip().str.lower() == d.lower()]
    
    good_prec = matches[matches['location_precision'].isin(['Plot or village', 'Locality or industrial area'])]
    valid_coords = good_prec.dropna(subset=['latitude', 'longitude'])
    
    in_geo = any(k[0] == d.lower() for k in geo_districts.keys())
    print(f"{d:25s} | {st:16s} | DCs: {len(matches):2d} | Good Prec: {len(good_prec):2d} | Valid Lat/Lon: {len(valid_coords):2d} | In GeoJSON: {in_geo}")
