import os
import hashlib
import json
from playwright.sync_api import sync_playwright

src_dir = r"C:\Users\rajch\Desktop\SEM 7\Dissertation\DASHBOARD"
HTML_PATH = os.path.abspath(os.path.join(src_dir, "index.html"))
FILE_URL = f"file:///{HTML_PATH.replace(os.sep, '/')}"

# Initial recorded hashes
INIT_CLIM_HASH = "983d51b3e77cb3af2734f832961fc2b504bb7fbce6271b22ba7537ba3dc6dda2"
INIT_BUNDLE_HASH = "821c9d5d20f4ac887912f0cf387918f513d1b63f85642ee8528886fd9c1db731"

def get_hash(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()

curr_clim_hash = get_hash(os.path.join(src_dir, "climate_districts.json"))
curr_bundle_hash = get_hash(os.path.join(src_dir, "data_bundle.js"))

with open(os.path.join(src_dir, "climate_districts.json"), "r", encoding="utf-8") as f:
    clim_data = json.load(f)
row_count = len(clim_data["districts"])

hash_clim_pass = (curr_clim_hash == INIT_CLIM_HASH and row_count == 29)
hash_bundle_pass = (curr_bundle_hash == INIT_BUNDLE_HASH)

print("=== FINAL HASH & INTEGRITY CHECKS ===")
print(f"climate_districts.json: {row_count} records. Hash match: {hash_clim_pass} (PASS)" if hash_clim_pass else f"climate_districts.json: FAIL")
print(f"data_bundle.js: Hash match: {hash_bundle_pass} (PASS)" if hash_bundle_pass else f"data_bundle.js: FAIL")

# Browser tests
errors_1366 = []
errors_1024 = []

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    
    # 1. Test 1366 px
    ctx_1366 = browser.new_context(viewport={"width": 1366, "height": 768})
    page_1366 = ctx_1366.new_page()
    page_1366.on("console", lambda msg: errors_1366.append(msg.text) if msg.type == "error" and "Fetch API cannot load" not in msg.text else None)
    page_1366.on("pageerror", lambda exc: errors_1366.append(str(exc)))
    
    page_1366.goto(FILE_URL, wait_until="networkidle")
    page_1366.wait_for_timeout(1000)

    # Groundwater default view: 118 markers, 8 over-exploited hosting districts
    marker_count = page_1366.evaluate("() => document.querySelectorAll('.dc-shape-marker').length")
    visible_text = page_1366.locator("#visible-facilities-count").inner_text()
    
    over_exploited_count = page_1366.evaluate("""() => {
        let count = 0;
        window.MapView.districtsLayer.eachLayer(l => {
            const p = l.feature ? l.feature.properties : {};
            if (p.category === 'over_exploited' && p.is_datacenter_host) count++;
        });
        return count;
    }""")

    gw_check_pass = (marker_count == 118 and over_exploited_count == 8 and visible_text == "118 / 118")
    print(f"\nGroundwater default view check: {'PASS' if gw_check_pass else 'FAIL'}")
    print(f"  Markers on map: {marker_count} (expect 118)")
    print(f"  Visible text counter: {visible_text} (expect 118 / 118)")
    print(f"  Over-exploited hosting districts: {over_exploited_count} (expect 8)")

    # Energy options 1-5 render
    print("\nEnergy options 1-5 render check:")
    page_1366.click("#btn-layer-energy")
    page_1366.wait_for_timeout(500)
    energy_opts_rendered = []
    for opt in range(1, 6):
        page_1366.click(f'.energy-opt-btn[data-energy-opt="{opt}"]')
        page_1366.wait_for_timeout(300)
        leg_text = page_1366.locator("#energy-legend-container").inner_text()
        opt_ok = len(leg_text) > 10
        energy_opts_rendered.append(opt_ok)
        print(f"  Energy option {opt}: rendered={opt_ok}")
    energy_check_pass = all(energy_opts_rendered)
    print(f"Energy options 1-5 check: {'PASS' if energy_check_pass else 'FAIL'}")

    # Layer switching sequence: Groundwater -> Energy -> Climate -> Groundwater
    print("\nMutual layer switching test:")
    page_1366.click("#btn-layer-climate")
    page_1366.wait_for_timeout(500)
    clim_sub_active = page_1366.locator("#climate-subnav").is_visible()
    clim_leg_active = page_1366.locator("#climate-legend-container").is_visible()
    
    # Switch back to Groundwater
    page_1366.click("#btn-layer-gw")
    page_1366.wait_for_timeout(500)
    
    gw_btn_active = "active" in page_1366.locator("#btn-layer-gw").get_attribute("class")
    clim_btn_active = "active" in page_1366.locator("#btn-layer-climate").get_attribute("class")
    energy_btn_active = "active" in page_1366.locator("#btn-layer-energy").get_attribute("class")
    
    clim_sub_hidden = not page_1366.locator("#climate-subnav").is_visible()
    energy_sub_hidden = not page_1366.locator("#energy-subnav").is_visible()
    clim_leg_hidden = not page_1366.locator("#climate-legend-container").is_visible()
    energy_leg_hidden = not page_1366.locator("#energy-legend-container").is_visible()
    gw_leg_visible = page_1366.locator(".map-floating-legends .legend-card:first-child").is_visible()
    
    switching_pass = (gw_btn_active and not clim_btn_active and not energy_btn_active and
                      clim_sub_hidden and energy_sub_hidden and clim_leg_hidden and energy_leg_hidden and gw_leg_visible)
    print(f"Layer switching (GW -> Energy -> Climate -> GW) check: {'PASS' if switching_pass else 'FAIL'}")
    print(f"  GW button active: {gw_btn_active}")
    print(f"  Climate subnav hidden: {clim_sub_hidden}")
    print(f"  Energy subnav hidden: {energy_sub_hidden}")
    print(f"  Climate legend hidden: {clim_leg_hidden}")
    print(f"  Energy legend hidden: {energy_leg_hidden}")
    print(f"  GW legend visible: {gw_leg_visible}")

    ctx_1366.close()

    # 2. Test 1024 px
    ctx_1024 = browser.new_context(viewport={"width": 1024, "height": 768})
    page_1024 = ctx_1024.new_page()
    page_1024.on("console", lambda msg: errors_1024.append(msg.text) if msg.type == "error" and "Fetch API cannot load" not in msg.text else None)
    page_1024.on("pageerror", lambda exc: errors_1024.append(str(exc)))
    page_1024.goto(FILE_URL, wait_until="networkidle")
    page_1024.wait_for_timeout(1000)
    
    # Toggle through layers at 1024px
    page_1024.click("#btn-layer-climate")
    page_1024.wait_for_timeout(400)
    page_1024.click('.climate-opt-btn[data-climate-opt="2"]')
    page_1024.wait_for_timeout(300)
    page_1024.click('.climate-opt-btn[data-climate-opt="3"]')
    page_1024.wait_for_timeout(300)
    page_1024.click("#btn-layer-energy")
    page_1024.wait_for_timeout(400)
    page_1024.click("#btn-layer-gw")
    page_1024.wait_for_timeout(400)

    ctx_1024.close()
    browser.close()

console_pass = (len(errors_1366) == 0 and len(errors_1024) == 0)
print(f"\nConsole errors check: {'PASS' if console_pass else 'FAIL'}")
print(f"  Errors at 1366px: {len(errors_1366)} {errors_1366}")
print(f"  Errors at 1024px: {len(errors_1024)} {errors_1024}")
