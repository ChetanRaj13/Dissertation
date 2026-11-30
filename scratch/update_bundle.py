import json

bundle_path = r'C:\Users\rajch\Desktop\SEM 7\Dissertation\DASHBOARD\data_bundle.js'
with open(bundle_path, 'r', encoding='utf-8') as f:
    bundle_text = f.read()

# Load climate_districts.json
climate_json_path = r'C:\Users\rajch\Desktop\SEM 7\Dissertation\DASHBOARD\climate_districts.json'
with open(climate_json_path, 'r', encoding='utf-8') as f:
    climate_data = json.load(f)

climate_str = json.dumps(climate_data)
append_snippet = f"\nif (window.DATA_BUNDLE) {{ window.DATA_BUNDLE.climateData = {climate_str}; }}\n"

# Verify climateData is not already in bundle
if 'window.DATA_BUNDLE.climateData' in bundle_text:
    print('climateData already present in bundle_text, updating...')
    # replace up to next semicolon or end
    import re
    bundle_text = re.sub(r'if \(window\.DATA_BUNDLE\) \{ window\.DATA_BUNDLE\.climateData = .*?; \}', append_snippet.strip(), bundle_text, flags=re.DOTALL)
else:
    bundle_text = bundle_text.rstrip() + append_snippet

with open(bundle_path, 'w', encoding='utf-8') as f:
    f.write(bundle_text)

print(f"Updated data_bundle.js. Total size: {len(bundle_text)} characters.")
