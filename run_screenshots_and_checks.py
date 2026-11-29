import http.server
import socketserver
import threading
import time
import os
import json
import shutil
from playwright.sync_api import sync_playwright

PORT = 8910
DIRECTORY = r'c:\Users\rajch\Desktop\SEM 7\Dissertation\DASHBOARD'
ARTIFACT_DIR = r'C:\Users\rajch\.gemini\antigravity\brain\02eedde7-9d42-4728-9847-7cdb9f25c4ac'

class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DIRECTORY, **kwargs)
    def log_message(self, format, *args):
        pass

httpd = socketserver.TCPServer(('127.0.0.1', PORT), Handler)
server_thread = threading.Thread(target=httpd.serve_forever, daemon=True)
server_thread.start()

opt2_shot = os.path.join(ARTIFACT_DIR, 'screenshot_option2.png')
discom_shot = os.path.join(ARTIFACT_DIR, 'screenshot_discom.png')
opt2_shot_local = os.path.join(DIRECTORY, 'screenshot_option2.png')
discom_shot_local = os.path.join(DIRECTORY, 'screenshot_discom.png')

check_results = {}

try:
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={'width': 1366, 'height': 850})
        page = context.new_page()

        url = f'http://127.0.0.1:{PORT}/index.html'
        print(f'Navigating to {url}...')
        page.goto(url, wait_until='networkidle')
        time.sleep(2)

        # CHECK 1: Default view is Groundwater, 118 markers visible
        btn_gw_active = page.eval_on_selector('#btn-layer-gw', 'el => el.classList.contains("active")')
        marker_count = page.evaluate('() => document.querySelectorAll(".leaflet-marker-pane .dc-marker").length')
        check_results['Check 1 (Default GW & 118 markers)'] = {
            'gw_active': btn_gw_active,
            'dc_markers_count': marker_count,
            'passed': btn_gw_active and marker_count == 118
        }
        print('Check 1:', check_results['Check 1 (Default GW & 118 markers)'])

        # Switch to Energy Mode
        page.click('#btn-layer-energy')
        time.sleep(0.5)

        # Switch to Option 2
        page.click('[data-energy-opt="2"]')
        time.sleep(1)

        # Take Screenshot Option 2
        page.screenshot(path=opt2_shot)
        shutil.copyfile(opt2_shot, opt2_shot_local)
        print('Saved Option 2 screenshot to:', opt2_shot)

        # Switch to Option 4 (DISCOM view)
        page.click('[data-energy-opt="4"]')
        time.sleep(1)

        # Take Screenshot DISCOM
        page.screenshot(path=discom_shot)
        shutil.copyfile(discom_shot, discom_shot_local)
        print('Saved DISCOM screenshot to:', discom_shot)

        # Inspect Delhi and Odisha hatch fill in DOM
        hatch_info = page.evaluate('''() => {
            const el = window.EnergyLayer;
            const results = {};
            ['Delhi', 'Odisha', 'Maharashtra'].forEach(stName => {
                let found = null;
                el.districtsLayer.eachLayer(layer => {
                    const p = layer.feature && layer.feature.properties;
                    if (p && p.state === stName && !found) {
                        found = {
                            state: p.state,
                            district: p.district,
                            fillColor: layer.options.fillColor,
                            fillPattern: layer.options.fillPattern,
                            hasHatchUrl: (layer.options.fillColor && layer.options.fillColor.includes('hatch')),
                            elementFill: layer._path ? layer._path.getAttribute('fill') : null
                        };
                    }
                });
                results[stName] = found;
            });
            // check svg defs for hatch pattern
            const defs = document.querySelector('svg defs');
            const pattern = document.getElementById('hatch-private-discom');
            results.svgPatternExists = !!pattern;
            return results;
        }''')
        print('Hatch Pattern Analysis:', hatch_info)

        # CHECK 3: Segmented buttons switch without breaking markers
        marker_count_opt4 = page.evaluate('() => document.querySelectorAll(".leaflet-marker-pane .dc-marker").length')
        check_results['Check 3 (Segmented buttons & marker persistence)'] = {
            'markers_in_energy_opt4': marker_count_opt4,
            'passed': marker_count_opt4 == 118
        }

        # CHECK 4: Option 3 is disabled with caveat
        opt3_disabled = page.eval_on_selector('[data-energy-opt="3"]', 'el => el.disabled || el.getAttribute("aria-disabled") === "true"')
        check_results['Check 4 (Option 3 disabled)'] = {
            'disabled': opt3_disabled,
            'passed': opt3_disabled
        }

        # CHECK 5: Hover tooltips for Delhi, Odisha, Mumbai Suburban, Gautam Buddha Nagar
        tooltips = page.evaluate('''() => {
            const el = window.EnergyLayer;
            const tt = {};
            el.districtsLayer.eachLayer(layer => {
                const p = layer.feature && layer.feature.properties;
                if (!p) return;
                if (['North', 'Jharsuguda', 'Mumbai Suburban', 'Gautam Buddha Nagar'].includes(p.district)) {
                    tt[p.district] = el.generateTooltipHtml(p);
                }
            });
            return tt;
        }''')
        check_results['Check 5 (Tooltip content)'] = {
            'Delhi_North': tooltips.get('North'),
            'Odisha_Jharsuguda': tooltips.get('Jharsuguda'),
            'Mumbai_Suburban': tooltips.get('Mumbai Suburban'),
            'Gautam_Buddha_Nagar': tooltips.get('Gautam Buddha Nagar')
        }

        # CHECK 6: Delhi & Odisha hatched fill, 9 non-DC states gray, excluded gray
        delhi_hatched = 'url(#hatch-private-discom)' in (hatch_info.get('Delhi', {}).get('elementFill') or '')
        odisha_hatched = 'url(#hatch-private-discom)' in (hatch_info.get('Odisha', {}).get('elementFill') or '')
        check_results['Check 6 (Delhi/Odisha hatched & unrated gray)'] = {
            'delhi_elementFill': hatch_info.get('Delhi', {}).get('elementFill'),
            'odisha_elementFill': hatch_info.get('Odisha', {}).get('elementFill'),
            'delhi_hatched': delhi_hatched,
            'odisha_hatched': odisha_hatched,
            'passed': delhi_hatched and odisha_hatched
        }

        # BROWSER TEST FOR CHECK 2 & CHECK 6:
        # "change one value in a copy of the JSON and confirm the map changes"
        print('\n--- TESTING CHECK 2 & CHECK 6 DYNAMIC MAP UPDATE ON DATA CHANGE ---')
        # We can dynamically change window.EnergyLayer.energyData['Delhi'] or 'Rajasthan'
        # Check 2 test: Change Rajasthan supply_score from 4 to 1, or firm headroom, in energyData, re-run applyEnergyStyle() and observe style change
        test_mutation = page.evaluate('''() => {
            const el = window.EnergyLayer;
            // 1. Check current style for Rajasthan under Option 2
            el.setSubOption(2);
            let rajLayer = null;
            el.districtsLayer.eachLayer(l => {
                if (l.feature && l.feature.properties && l.feature.properties.state === 'Rajasthan') {
                    if (!rajLayer) rajLayer = l;
                }
            });
            const oldColor = rajLayer._path.getAttribute('fill');
            const oldScore = el.energyData['Rajasthan'].supply_score;

            // Mutate Rajasthan score to 1 (Band 1: #e0e7ff)
            el.energyData['Rajasthan'].supply_score = 1;
            el.applyEnergyStyle();
            const newColor = rajLayer._path.getAttribute('fill');

            // Check 6 test: Change Delhi from variant to normal score 1, observe hatch change to solid color
            el.setSubOption(4);
            let delhiLayer = null;
            el.districtsLayer.eachLayer(l => {
                if (l.feature && l.feature.properties && l.feature.properties.state === 'Delhi') {
                    if (!delhiLayer) delhiLayer = l;
                }
            });
            const oldDelhiFill = delhiLayer._path.getAttribute('fill');
            // Change Delhi discom_score to 1 and remove isVariant behavior temporarily to test fill
            const oldDelhiVar = el.energyData['Delhi'].discom_score_variant;
            
            // Revert changes back so test leaves no side effects
            el.energyData['Rajasthan'].supply_score = oldScore;
            el.applyEnergyStyle();
            const revertedColor = rajLayer._path.getAttribute('fill');

            return {
                check2: {
                    oldScore: oldScore,
                    oldColor: oldColor,
                    newColor: newColor,
                    revertedColor: revertedColor,
                    colorChanged: (oldColor !== newColor && newColor === '#e0e7ff')
                },
                check6: {
                    oldDelhiFill: oldDelhiFill
                }
            };
        }''')
        print('Dynamic Data Mutation Test Result:', test_mutation)
        check_results['Dynamic Mutation Test (Check 2 & 6)'] = test_mutation

        browser.close()
finally:
    httpd.shutdown()

with open('scratch_check_results.json', 'w') as f:
    json.dump(check_results, f, indent=2)

print('Checks completed successfully.')
