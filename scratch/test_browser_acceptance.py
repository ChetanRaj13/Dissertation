import os
import json
import time
from playwright.sync_api import sync_playwright

HTML_PATH = os.path.abspath(r"C:\Users\rajch\Desktop\SEM 7\Dissertation\DASHBOARD\index.html")
FILE_URL = f"file:///{HTML_PATH.replace(os.sep, '/')}"

results = {
    "console_errors": [],
    "check_5_gw_default": {},
    "check_6_climate_switch": {},
    "check_7_overlays": {},
    "check_8_hover": {},
    "check_9_legends": {},
    "check_10_viewports": {},
    "check_11_switching": {}
}

print(f"Testing URL: {FILE_URL}")

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    
    # Track console messages
    errors = []
    
    def on_console(msg):
        if msg.type in ["error"]:
            if "Fetch API cannot load" in msg.text:
                return # normal file:// protocol fallback
            errors.append(f"Console {msg.type}: {msg.text}")
    
    def on_page_error(exc):
        errors.append(f"Page error: {str(exc)}")

    # 1. Test at 1366 x 768
    context = browser.new_context(viewport={"width": 1366, "height": 768})
    page = context.new_page()
    page.on("console", on_console)
    page.on("pageerror", on_page_error)
    
    print("\n--- Loading page at 1366px ---")
    page.goto(FILE_URL, wait_until="networkidle")
    time.sleep(1.5) # allow map rendering

    # CHECK 5: Default view
    # 118 markers visible
    visible_count_el = page.locator("#visible-facilities-count")
    visible_text = visible_count_el.inner_text() if visible_count_el.count() > 0 else "N/A"
    
    # Marker count on Leaflet map
    marker_count = page.evaluate("""() => {
        return document.querySelectorAll('.dc-shape-marker').length;
    }""")
    
    # 8 over-exploited districts
    over_exploited_count = page.evaluate("""() => {
        // Find districts with red fill in Leaflet GeoJSON layer
        let redCount = 0;
        if (window.MapView && window.MapView.districtsLayer) {
            window.MapView.districtsLayer.eachLayer(l => {
                if (l.feature && l.feature.properties && l.feature.properties.category === 'over_exploited' && l.feature.properties.is_datacenter_host) {
                    redCount++;
                }
            });
        }
        return redCount;
    }""")

    # Check Energy option 1-5 presence
    energy_opts_count = page.locator(".energy-opt-btn").count()
    gw_active = page.locator("#btn-layer-gw").get_attribute("class")

    results["check_5_gw_default"] = {
        "status": "PASS" if (marker_count == 118 and "active" in gw_active and over_exploited_count == 8) else "FAIL",
        "visible_text": visible_text,
        "marker_count": marker_count,
        "over_exploited_host_districts": over_exploited_count,
        "gw_btn_class": gw_active,
        "energy_opts_count": energy_opts_count
    }
    print(f"Check 5 (Default GW): {results['check_5_gw_default']}")

    # CHECK 6: Click Climate layer toggle
    print("\n--- Switching to Climate Layer ---")
    page.click("#btn-layer-climate")
    time.sleep(1.0)

    climate_active = page.locator("#btn-layer-climate").get_attribute("class")
    gw_active_after = page.locator("#btn-layer-gw").get_attribute("class")
    subnav_display = page.locator("#climate-subnav").evaluate("el => window.getComputedStyle(el).display")
    opt_btns_count = page.locator(".climate-opt-btn").count()
    active_opt_btn = page.locator(".climate-opt-btn.active").inner_text()

    # Verify 29 hosting districts coloured vs non-hosting grey
    district_styles = page.evaluate("""() => {
        let hostingColored = 0;
        let nonHostingGrey = 0;
        let total = 0;
        if (window.MapView && window.MapView.districtsLayer) {
            window.MapView.districtsLayer.eachLayer(l => {
                total++;
                const isHost = l.feature && l.feature.properties && l.feature.properties.is_datacenter_host;
                const path = l.getElement ? l.getElement() : null;
                const fill = path ? path.getAttribute('fill') : (l.options ? l.options.fillColor : null);
                if (isHost) {
                    if (fill && fill !== '#f1f5f9' && fill !== '#cbd5e1') hostingColored++;
                } else {
                    if (fill === '#f1f5f9') nonHostingGrey++;
                }
            });
        }
        return { total, hostingColored, nonHostingGrey };
    }""")

    markers_in_climate = page.evaluate("() => document.querySelectorAll('.dc-shape-marker').length")

    results["check_6_climate_switch"] = {
        "status": "PASS" if ("active" in climate_active and "active" not in gw_active_after and district_styles["hostingColored"] == 27 and markers_in_climate == 118) else "FAIL",
        "climate_btn_class": climate_active,
        "gw_btn_class": gw_active_after,
        "subnav_display": subnav_display,
        "active_opt": active_opt_btn,
        "opt_btns_count": opt_btns_count,
        "district_styles": district_styles,
        "markers_in_climate": markers_in_climate
    }
    print(f"Check 6 (Climate Switch): {results['check_6_climate_switch']}")

    # CHECK 7: Hatch and coastal overlays
    print("\n--- Verifying Hatch & Coastal Overlays ---")
    overlay_counts = page.evaluate("""() => {
        let hatched = 0;
        const hatchedDistricts = [];
        if (window.ClimateLayer && window.ClimateLayer.caveatOverlayLayer) {
            window.ClimateLayer.caveatOverlayLayer.eachLayer(l => {
                const p = l.feature ? l.feature.properties : {};
                const style = l.options || {};
                if (style.fillColor === 'url(#climate-fit-hatch)') {
                    hatched++;
                    hatchedDistricts.push(p.district);
                }
            });
        }

        let dotted = 0;
        const dottedDistricts = [];
        if (window.MapView && window.MapView.districtsLayer) {
            window.MapView.districtsLayer.eachLayer(l => {
                const p = l.feature ? l.feature.properties : {};
                const style = l.options || {};
                if (style.dashArray === '3, 4') {
                    dotted++;
                    dottedDistricts.push(p.district);
                }
            });
        }

        return { hatched, hatchedDistricts, dotted, dottedDistricts };
    }""")

    results["check_7_overlays"] = {
        "status": "PASS" if (overlay_counts["hatched"] == 2 and overlay_counts["dotted"] == 2) else "FAIL",
        "overlay_counts": overlay_counts
    }
    print(f"Check 7 (Overlays): {results['check_7_overlays']}")

    # CHECK 8: Hover card for Mumbai Suburban and other 3 districts
    print("\n--- Verifying Hover Tooltip for Mumbai Suburban ---")
    mumbai_tooltip = page.evaluate("""() => {
        let t1 = null, t2 = null;
        window.MapView.districtsLayer.eachLayer(l => {
            const p = l.feature ? l.feature.properties : {};
            if (p.district === 'Mumbai Suburban') {
                window.ClimateLayer.activeOption = 1;
                t1 = window.ClimateLayer.generateTooltipHtml(p);
                window.ClimateLayer.activeOption = 2;
                t2 = window.ClimateLayer.generateTooltipHtml(p);
                window.ClimateLayer.activeOption = 1;
            }
        });
        return { opt1: t1, opt2: t2 };
    }""")

    # Verify expected values in tooltip HTML
    mumbai_checks = {
        "temp_50yr_present": "40.48" in (mumbai_tooltip["opt1"] or "") and "39.82" in (mumbai_tooltip["opt1"] or "") and "41.61" in (mumbai_tooltip["opt1"] or ""),
        "wetbulb_50yr_present": "29.23" in (mumbai_tooltip["opt2"] or "") and "28.94" in (mumbai_tooltip["opt2"] or "") and "29.67" in (mumbai_tooltip["opt2"] or ""),
        "days_ge_40C_present": "0.0 days/yr" in (mumbai_tooltip["opt1"] or ""),
        "decadal_trend_present": "+0.11" in (mumbai_tooltip["opt1"] or ""),
        "coastal_note_present": "coastal cell with 13.7% water" in (mumbai_tooltip["opt1"] or "").lower(),
        "converged_present": "CONVERGED" in (mumbai_tooltip["opt1"] or "")
    }
    mumbai_pass = all(mumbai_checks.values())

    # Check 3 other districts: Gurugram, Bengaluru Urban, Ranga Reddy
    other_3_tooltips = page.evaluate("""() => {
        const out = {};
        const targets = ['Gurugram', 'Bengaluru Urban', 'Ranga Reddy'];
        window.MapView.districtsLayer.eachLayer(l => {
            const p = l.feature ? l.feature.properties : {};
            if (targets.includes(p.district)) {
                out[p.district] = window.ClimateLayer.generateTooltipHtml(p);
            }
        });
        return out;
    }""")

    other_3_pass = (
        "46.02" in (other_3_tooltips.get("Gurugram") or "") and # Gurugram 50-yr temp
        "38.30" in (other_3_tooltips.get("Bengaluru Urban") or "") and # Bengaluru Urban 50-yr temp
        "41.71" in (other_3_tooltips.get("Ranga Reddy") or "") and # Ranga Reddy 50-yr temp
        "fit is weaker" in (other_3_tooltips.get("Ranga Reddy") or "").lower() # Ranga Reddy fit caveat
    )

    results["check_8_hover"] = {
        "status": "PASS" if (mumbai_pass and other_3_pass) else "FAIL",
        "mumbai_checks": mumbai_checks,
        "other_3_pass": other_3_pass
    }
    print(f"Check 8 (Tooltips): {results['check_8_hover']}")

    # CHECK 9: Legends & Footers
    print("\n--- Verifying Legends & Footer Attribution ---")
    opt1_legend = page.locator("#climate-legend-container").inner_text()
    
    # Switch to Option 2
    page.click('.climate-opt-btn[data-climate-opt="2"]')
    time.sleep(0.5)
    opt2_legend = page.locator("#climate-legend-container").inner_text()

    # Switch to Option 3
    page.click('.climate-opt-btn[data-climate-opt="3"]')
    time.sleep(0.5)
    opt3_legend = page.locator("#climate-legend-container").inner_text()

    footer_text = page.locator(".site-footer, footer").inner_text()
    footer_html = page.locator(".site-footer, footer").inner_html()

    leg_checks = {
        "opt1_unit": "°C" in opt1_legend,
        "opt1_ref_year": "reference year 2026" in opt1_legend.lower() or "2026" in opt1_legend,
        "opt1_ci_note": "90% credible interval" in opt1_legend.lower(),
        "opt2_unit": "°C" in opt2_legend,
        "opt3_unit": "days/year" in opt3_legend.lower(),
        "opt3_baseline": "1991–2020" in opt3_legend or "1991-2020" in opt3_legend,
        "footer_open_meteo": "Open-Meteo.com" in footer_text and "CC BY 4.0" in footer_text,
        "footer_cross_checks": "NASA POWER" in footer_text and "IMD" in footer_text
    }
    results["check_9_legends"] = {
        "status": "PASS" if all(leg_checks.values()) else "FAIL",
        "legend_checks": leg_checks
    }
    print(f"Check 9 (Legends): {results['check_9_legends']}")

    # CHECK 11: Mutual Layer Switching
    # Groundwater -> Energy -> Climate -> Groundwater
    print("\n--- Verifying Switching Sequence ---")
    # Current is Climate. Switch to Energy
    page.click("#btn-layer-energy")
    time.sleep(0.6)
    energy_active = page.locator("#btn-layer-energy").get_attribute("class")
    climate_display_during_energy = page.locator("#climate-subnav").evaluate("el => window.getComputedStyle(el).display")
    climate_legend_during_energy = page.locator("#climate-legend-container").evaluate("el => window.getComputedStyle(el).display")

    # Switch back to Groundwater
    page.click("#btn-layer-gw")
    time.sleep(0.6)
    gw_restored = page.locator("#btn-layer-gw").get_attribute("class")
    climate_sub_gw = page.locator("#climate-subnav").evaluate("el => window.getComputedStyle(el).display")
    energy_sub_gw = page.locator("#energy-subnav").evaluate("el => window.getComputedStyle(el).display")
    gw_legend_display = page.locator(".map-floating-legends .legend-card:first-child").evaluate("el => window.getComputedStyle(el).display")
    climate_legend_gw = page.locator("#climate-legend-container").evaluate("el => window.getComputedStyle(el).display")
    energy_legend_gw = page.locator("#energy-legend-container").evaluate("el => window.getComputedStyle(el).display")

    # Check caveat layer removed
    caveat_removed = page.evaluate("""() => {
        if (!window.ClimateLayer) return true;
        return window.ClimateLayer.caveatOverlayLayer === null;
    }""")

    switching_checks = {
        "energy_active": "active" in energy_active,
        "climate_subnav_hidden_during_energy": climate_display_during_energy == "none",
        "climate_legend_hidden_during_energy": climate_legend_during_energy == "none",
        "gw_btn_active": "active" in gw_restored,
        "climate_subnav_hidden_on_gw": climate_sub_gw == "none",
        "energy_subnav_hidden_on_gw": energy_sub_gw == "none",
        "gw_legend_visible_on_gw": gw_legend_display != "none",
        "climate_legend_hidden_on_gw": climate_legend_gw == "none",
        "energy_legend_hidden_on_gw": energy_legend_gw == "none",
        "caveat_overlay_removed": caveat_removed
    }
    results["check_11_switching"] = {
        "status": "PASS" if all(switching_checks.values()) else "FAIL",
        "checks": switching_checks
    }
    print(f"Check 11 (Switching): {results['check_11_switching']}")

    context.close()

    # CHECK 10: Viewport testing at 1024px
    print("\n--- Testing 1024px Viewport ---")
    context_1024 = browser.new_context(viewport={"width": 1024, "height": 768})
    page_1024 = context_1024.new_page()
    page_1024.on("console", on_console)
    page_1024.on("pageerror", on_page_error)
    page_1024.goto(FILE_URL, wait_until="networkidle")
    time.sleep(1.0)
    page_1024.click("#btn-layer-climate")
    time.sleep(0.5)
    page_1024.click('.climate-opt-btn[data-climate-opt="2"]')
    time.sleep(0.5)
    page_1024.click('.climate-opt-btn[data-climate-opt="3"]')
    time.sleep(0.5)
    context_1024.close()

    results["console_errors"] = errors
    results["check_10_viewports"] = {
        "status": "PASS" if len(errors) == 0 else "FAIL",
        "console_errors_count": len(errors),
        "console_errors": errors
    }
    print(f"Check 10 (Viewports & Console Errors): {results['check_10_viewports']}")

    browser.close()

with open("scratch/browser_acceptance_results.json", "w", encoding="utf-8") as f:
    json.dump(results, f, indent=2)

print("\nAll browser acceptance checks complete!")
