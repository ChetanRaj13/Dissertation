import http.server
import socketserver
import threading
import time
import os
import sys
import re
from playwright.sync_api import sync_playwright

PORT = 8899
DIRECTORY = r'c:\Users\rajch\Desktop\SEM 7\Dissertation\DASHBOARD'

class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DIRECTORY, **kwargs)
    def log_message(self, format, *args):
        pass

httpd = socketserver.TCPServer(('127.0.0.1', PORT), Handler)
server_thread = threading.Thread(target=httpd.serve_forever, daemon=True)
server_thread.start()

console_logs = []
page_errors = []

try:
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={'width': 1280, 'height': 800})
        page = context.new_page()

        page.on('console', lambda msg: console_logs.append(f'[{msg.type.upper()}] {msg.text}'))
        page.on('pageerror', lambda err: page_errors.append(f'[PAGE ERROR] {err}'))

        url = f'http://127.0.0.1:{PORT}/index.html'
        page.goto(url, wait_until='networkidle')
        time.sleep(2)

        # 1. Test Toggle Groundwater
        page.click('#btn-layer-gw')
        time.sleep(0.5)

        # 2. Test Toggle Energy Mode
        page.click('#btn-layer-energy')
        time.sleep(0.5)

        # 3. Test Toggle Options 1, 2, 4
        for opt in [1, 2, 4]:
            page.click(f'[data-energy-opt="{opt}"]')
            time.sleep(0.5)

        # 4. Hover tests on Delhi, Odisha, Mumbai Suburban, Gautam Buddha Nagar
        target_districts = ['Delhi', 'Odisha', 'Mumbai Suburban', 'Gautam Buddha Nagar']
        hover_results = {}

        for opt in [1, 2, 4]:
            page.click(f'[data-energy-opt="{opt}"]')
            time.sleep(0.3)
            hover_results[f'Energy Option {opt}'] = {}

            for target in target_districts:
                res = page.evaluate('''(targetName) => {
                    const el = window.EnergyLayer;
                    if (!el || !el.districtsLayer) {
                        return { found: false, error: 'EnergyLayer or districtsLayer missing' };
                    }
                    let matchedLayer = null;
                    el.districtsLayer.eachLayer(layer => {
                        const p = layer.feature && layer.feature.properties;
                        if (p) {
                            const dName = (p.district || p.district_name || '').toLowerCase();
                            const sName = (p.state || '').toLowerCase();
                            const tLower = targetName.toLowerCase();
                            if (dName === tLower || sName === tLower || dName.includes(tLower) || sName.includes(tLower)) {
                                if (!matchedLayer) matchedLayer = layer;
                            }
                        }
                    });
                    if (matchedLayer) {
                        // simulate mouseover
                        matchedLayer.fire('mouseover');
                        const tooltipHtml = el.generateTooltipHtml(matchedLayer.feature.properties);
                        return {
                            found: true,
                            featureProps: matchedLayer.feature.properties,
                            tooltipHtml: tooltipHtml
                        };
                    }
                    return { found: false };
                }''', target)
                hover_results[f'Energy Option {opt}'][target] = res

        # Also test hover in Groundwater mode
        page.click('#btn-layer-gw')
        time.sleep(0.3)
        hover_results['Groundwater Mode'] = {}
        for target in target_districts:
            res = page.evaluate('''(targetName) => {
                const mapview = window.MapView;
                if (!mapview || !mapview.districtsLayer) {
                    return { found: false, error: 'MapView missing' };
                }
                let matchedLayer = null;
                mapview.districtsLayer.eachLayer(layer => {
                    const p = layer.feature && layer.feature.properties;
                    if (p) {
                        const dName = (p.district || p.district_name || '').toLowerCase();
                        const sName = (p.state || '').toLowerCase();
                        const tLower = targetName.toLowerCase();
                        if (dName === tLower || sName === tLower || dName.includes(tLower) || sName.includes(tLower)) {
                            if (!matchedLayer) matchedLayer = layer;
                        }
                    }
                });
                if (matchedLayer) {
                    matchedLayer.fire('mouseover');
                    return { found: true, district: matchedLayer.feature.properties.district, state: matchedLayer.feature.properties.state };
                }
                return { found: false };
            }''', target)
            hover_results['Groundwater Mode'][target] = res

        browser.close()
finally:
    httpd.shutdown()

print('\n================ HOVER RESULTS ================')
for mode, dists in hover_results.items():
    print(f'\n--- {mode} ---')
    for d, r in dists.items():
        found = r.get('found')
        if found:
            props = r.get('featureProps') or r
            print(f'  {d}: FOUND (district: {props.get("district")}, state: {props.get("state")})')
            if 'tooltipHtml' in r:
                snippet = r['tooltipHtml'].replace('\n', ' ').strip()
                snippet = re.sub(' +', ' ', snippet)
                print(f'    Tooltip snippet: {snippet[:180]}...')
        else:
            print(f'  {d}: NOT FOUND ({r})')

print('\n================ CONSOLE LOGS ================')
for l in console_logs:
    print(l)

print('\n================ PAGE ERRORS ================')
if page_errors:
    for e in page_errors:
        print(e)
else:
    print('None! Zero page errors.')
