import os
import json
import pandas as pd
from playwright.sync_api import sync_playwright

HTML_PATH = os.path.abspath(r"C:\Users\rajch\Desktop\SEM 7\Dissertation\DASHBOARD\index.html")
FILE_URL = f"file:///{HTML_PATH.replace(os.sep, '/')}"

CSV_PATH = r"C:\Users\rajch\Desktop\SEM 7\Dissertation\climate_temp_humidity_districts_v4.csv"
df_csv = pd.read_csv(CSV_PATH)

# Classification functions based on climate.js BREAKS & left-open/right-closed rule (val <= max)
def classify_opt1(v):
    if v <= 40.0: return '< 40.0 °C'
    elif v <= 42.0: return '40.0 – 42.0 °C'
    elif v <= 44.0: return '42.0 – 44.0 °C'
    elif v <= 46.0: return '44.0 – 46.0 °C'
    else: return '≥ 46.0 °C'

def classify_opt2(v):
    if v <= 26.0: return '< 26.0 °C'
    elif v <= 28.0: return '26.0 – 28.0 °C'
    elif v <= 29.5: return '28.0 – 29.5 °C'
    elif v <= 30.5: return '29.5 – 30.5 °C'
    else: return '≥ 30.5 °C'

def classify_opt3(v):
    if v <= 0.0: return '0 days/year'
    elif v <= 5.0: return '0.1 – 5.0 days/year'
    elif v <= 10.0: return '5.0 – 10.0 days/year (empty)'
    elif v <= 20.0: return '10.0 – 20.0 days/year'
    else: return '≥ 20.0 days/year'

# Color to class label mapping directly from BREAKS in climate.js
COLOR_MAP = {
    1: {
        '#ffedd5': '< 40.0 °C',
        '#fdba74': '40.0 – 42.0 °C',
        '#fb923c': '42.0 – 44.0 °C',
        '#ea580c': '44.0 – 46.0 °C',
        '#9a3412': '≥ 46.0 °C'
    },
    2: {
        '#ccfbf1': '< 26.0 °C',
        '#5eead4': '26.0 – 28.0 °C',
        '#14b8a6': '28.0 – 29.5 °C',
        '#0f766e': '29.5 – 30.5 °C',
        '#134e4a': '≥ 30.5 °C'
    },
    3: {
        '#fef9c3': '0 days/year',
        '#fde047': '0.1 – 5.0 days/year',
        '#eab308': '5.0 – 10.0 days/year (empty)',
        '#ca8a04': '10.0 – 20.0 days/year',
        '#854d0e': '≥ 20.0 days/year'
    }
}

sent_a = "Regional context at about 10 km (ERA5-Land grid). Not site microclimate. Not for engineering design values."
sent_b = "Class breaks are display classes, not risk scores. 50-year values are model estimates with wide uncertainty."
sent_risk = "Never combine with water or energy risk scores."

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 1366, "height": 768})
    page.goto(FILE_URL, wait_until="networkidle")
    page.wait_for_timeout(1000)

    # Switch to Climate layer
    page.click("#btn-layer-climate")
    page.wait_for_timeout(500)

    print("\n================ FIX 1 VERIFICATION ================")
    # Print legend text for Options 1, 2, and 3 and check sentences (a) and (b)
    for opt in [1, 2, 3]:
        page.click(f'.climate-opt-btn[data-climate-opt="{opt}"]')
        page.wait_for_timeout(400)
        leg_text = page.locator("#climate-legend-container").inner_text()
        leg_html = page.locator("#climate-legend-container").inner_html()
        
        has_a = sent_a in leg_text
        has_b = sent_b in leg_text
        has_risk = sent_risk in leg_text
        
        status = "PASS" if (has_a and has_b and has_risk) else "FAIL"
        print(f"Option {opt} Legend Caveats Check: {status}")
        print(f"  Sentence (a) present: {has_a}")
        print(f"  Sentence (b) present: {has_b}")
        print(f"  Sentence (risk) present: {has_risk}")
        print(f"--- Option {opt} Legend HTML snippet ---")
        note_snippet = page.evaluate("""() => {
            return document.querySelector('#climate-legend-container .legend-caveat-note')?.outerHTML;
        }""")
        print(note_snippet)

    # Check (i) modal text
    page.click("#btn-climate-info")
    page.wait_for_timeout(300)
    modal_text = page.locator("#climate-info-modal").inner_text()
    modal_has_a = sent_a in modal_text
    print(f"\n(i) Modal Explanation Sentence (a) Check: {'PASS' if modal_has_a else 'FAIL'}")
    print(f"  Sentence (a) in modal: {modal_has_a}")
    page.click("#btn-climate-info-close")
    page.wait_for_timeout(200)

    print("\n================ FIX 2 VERIFICATION ================")
    # Check shared boundary legend item
    leg_shared_item = page.locator("#climate-legend-container .swatch-shared-boundary").count()
    shared_leg_text = page.locator("#climate-legend-container").inner_text()
    has_shared_entry = "Shared 2011 boundary: two hosting districts in one polygon" in shared_leg_text
    print(f"Shared boundary legend entry present: {has_shared_entry} (swatch count: {leg_shared_item})")

    # Check hover cards for Kanchipuram and Visakhapatnam
    page.click('.climate-opt-btn[data-climate-opt="1"]')
    page.wait_for_timeout(300)

    shared_cards = page.evaluate("""() => {
        const out = {};
        window.MapView.districtsLayer.eachLayer(l => {
            const p = l.feature ? l.feature.properties : {};
            if (p.district === 'Kanchipuram' || p.district === 'Visakhapatnam') {
                out[p.district] = window.ClimateLayer.generateTooltipHtml(p);
            }
        });
        return out;
    }""")

    for d_name, card_html in shared_cards.items():
        first_line_expected = f"Shared 2011 boundary: this polygon covers two hosting districts. Colour shows {d_name}."
        has_first_line = first_line_expected in card_html
        print(f"\nHover card for {d_name} shared notice check: {'PASS' if has_first_line else 'FAIL'}")
        print(f"  Expected first line: '{first_line_expected}'")
        print(f"  Found in HTML: {has_first_line}")
        # Check both districts shown
        if d_name == 'Kanchipuram':
            print(f"  Shows Kanchipuram: {'Kanchipuram' in card_html}, Shows Chengalpattu: {'Chengalpattu' in card_html}")
        else:
            print(f"  Shows Visakhapatnam: {'Visakhapatnam' in card_html}, Shows Anakapalli: {'Anakapalli' in card_html}")

    # Check 27 polygon styles: fill district, value, and outline style
    print("\n--- Inspecting All 27 Polygons for Outline & Dotted Coastal Caveat ---")
    polygon_details = page.evaluate("""() => {
        const list = [];
        window.MapView.districtsLayer.eachLayer(l => {
            const p = l.feature ? l.feature.properties : {};
            const records = window.ClimateLayer.getDistrictRecords(p.district, p.state);
            if (records.length > 0) {
                const primary = window.ClimateLayer.getPrimaryRecord(p.district, p.state) || records[0];
                const style = window.ClimateLayer.getFeatureStyle(l.feature);
                list.push({
                    geo_district: p.district,
                    geo_state: p.state,
                    fill_district: primary.district,
                    land_fraction: primary.land_fraction,
                    opt1_val: primary.temp_rl50_bayesian_median_C,
                    opt2_val: primary.wetbulb_rl50_bayesian_median_C,
                    opt3_val: primary.mean_days_ge_40C_1991_2020,
                    stroke_color: style.color,
                    weight: style.weight,
                    dashArray: style.dashArray || 'none',
                    is_dotted: style.dashArray === '3, 4'
                });
            }
        });
        return list;
    }""")

    print(f"Total coloured hosting polygons: {len(polygon_details)}")
    dotted_polygons = [p for p in polygon_details if p['is_dotted']]
    print(f"Polygons with dotted coastal outline ({len(dotted_polygons)}):")
    for dp in dotted_polygons:
        print(f"  -> {dp['geo_district']} (fill district: {dp['fill_district']}, land_fraction: {dp['land_fraction']}, dashArray: {dp['dashArray']})")
    
    only_mumbai_dotted = (len(dotted_polygons) == 1 and dotted_polygons[0]['geo_district'] == 'Mumbai Suburban')
    print(f"Confirmation: Only Mumbai Suburban has dotted outline: {'PASS' if only_mumbai_dotted else 'FAIL'}")

    print("\nFull table of all 27 polygons:")
    for i, p_info in enumerate(polygon_details, 1):
        print(f" {i:2d}. Polygon: {p_info['geo_district']:<20} | Fill: {p_info['fill_district']:<20} | LandFrac: {p_info['land_fraction']:<5} | Outline: {p_info['dashArray']:<6} | Wt: {p_info['weight']}")

    print("\n================ FIX 3 VERIFICATION ================")
    # Print displayed class from running page for each coloured polygon for Opt 1, 2, 3
    # Compare with CSV-based class of the fill district
    for opt_num, opt_name, classify_func in [
        (1, 'Option 1 (Temperature 50-year extreme)', classify_opt1),
        (2, 'Option 2 (Wet-bulb 50-year extreme)', classify_opt2),
        (3, 'Option 3 (Days >= 40 °C)', classify_opt3)
    ]:
        page.click(f'.climate-opt-btn[data-climate-opt="{opt_num}"]')
        page.wait_for_timeout(400)

        page_classes = page.evaluate(f"""() => {{
            const res = [];
            window.MapView.districtsLayer.eachLayer(l => {{
                const p = l.feature ? l.feature.properties : {{}};
                const records = window.ClimateLayer.getDistrictRecords(p.district, p.state);
                if (records.length > 0) {{
                    const primary = window.ClimateLayer.getPrimaryRecord(p.district, p.state) || records[0];
                    const style = window.ClimateLayer.getFeatureStyle(l.feature);
                    res.push({{
                        geo_district: p.district,
                        fill_district: primary.district,
                        fill_color: style.fillColor
                    }});
                }}
            }});
            return res;
        }}""")

        mismatches = []
        for item in page_classes:
            f_dist = item['fill_district']
            # Find row in CSV
            csv_row = df_csv[df_csv['district'] == f_dist].iloc[0]
            col_name = 'temp_rl50_bayesian_median_C' if opt_num == 1 else ('wetbulb_rl50_bayesian_median_C' if opt_num == 2 else 'mean_days_ge_40C_1991_2020')
            csv_val = csv_row[col_name]
            expected_class = classify_func(csv_val)
            
            # Map fill color from page to class
            displayed_class = COLOR_MAP[opt_num].get(item['fill_color'], 'UNKNOWN')
            if displayed_class != expected_class:
                mismatches.append(f"{f_dist}: displayed '{displayed_class}' ({item['fill_color']}) != expected '{expected_class}' (val={csv_val})")

        print(f"\n{opt_name} Running Page vs CSV Class Comparison:")
        print(f"  Polygons checked: {len(page_classes)}")
        print(f"  Mismatches: {len(mismatches)}")
        if mismatches:
            for m in mismatches:
                print(f"    MISMATCH: {m}")
        else:
            print("  Result: PASS (0 mismatches across all 27 polygons)")

    browser.close()
