import http.server
import socketserver
import threading
import time
import os
import sys
from playwright.sync_api import sync_playwright

PORT = 8899
DIRECTORY = r'c:\Users\rajch\Desktop\SEM 7\Dissertation\DASHBOARD'

class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DIRECTORY, **kwargs)
    def log_message(self, format, *args):
        pass # suppress server logs

httpd = socketserver.TCPServer(('127.0.0.1', PORT), Handler)
server_thread = threading.Thread(target=httpd.serve_forever, daemon=True)
server_thread.start()
print(f'HTTP server started on http://127.0.0.1:{PORT}')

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
        print(f'Navigating to {url}...')
        page.goto(url, wait_until='networkidle')
        time.sleep(2)

        print('--- Initial Page Load Completed ---')

        # Test Toggling to Energy
        print('Clicking Energy layer button (#btn-layer-energy)...')
        page.click('#btn-layer-energy')
        time.sleep(1)

        # Test Toggling Option 1
        print('Clicking Option 1 ([data-energy-opt="1"])...')
        page.click('[data-energy-opt="1"]')
        time.sleep(1)

        # Test Toggling Option 2
        print('Clicking Option 2 ([data-energy-opt="2"])...')
        page.click('[data-energy-opt="2"]')
        time.sleep(1)

        # Test Toggling Option 4
        print('Clicking Option 4 ([data-energy-opt="4"])...')
        page.click('[data-energy-opt="4"]')
        time.sleep(1)

        # Test Toggling back to Groundwater
        print('Clicking Groundwater button (#btn-layer-gw)...')
        page.click('#btn-layer-gw')
        time.sleep(1)

        # Switch back to Energy Option 2 or 4 to test hovers
        print('Clicking Energy layer button again...')
        page.click('#btn-layer-energy')
        time.sleep(0.5)

        # Test hover over districts
        # In Leaflet, districts are GeoJSON path elements with district properties.
        # Let's inspect how hover works in energy.js / map.js
        # In energy.js: districtsLayer.eachLayer(layer => { layer.on('mouseover', ...) })
        # We can trigger mouseover via page.evaluate or finding the SVG path!
        print('Testing hover via evaluating mouseover on district layers...')
        target_districts = ['Delhi', 'Odisha', 'Mumbai Suburban', 'Gautam Buddha Nagar']
        for target in target_districts:
            res = page.evaluate('''(targetName) => {
                if (!window.energyLayerInstance || !window.energyLayerInstance.districtsLayer) {
                    return { found: false, error: 'energyLayerInstance or districtsLayer not found' };
                }
                let targetLayer = null;
                window.energyLayerInstance.districtsLayer.eachLayer(layer => {
                    const props = layer.feature && layer.feature.properties;
                    if (props) {
                        const dist = props.district || props.district_name || props.NAME_2 || props.dtname;
                        const st = props.state || props.stname;
                        if (dist === targetName || st === targetName) {
                            targetLayer = layer;
                        }
                    }
                });
                if (targetLayer) {
                    // Trigger mouseover
                    targetLayer.fire('mouseover');
                    const tooltipText = targetLayer.getTooltip() ? targetLayer.getTooltip().getContent() : null;
                    return { found: true, tooltip: tooltipText };
                }
                return { found: false, message: 'District/State layer not found: ' + targetName };
            }''', target)
            print(f'Hover on {target}:', res)
            time.sleep(0.5)

        browser.close()
finally:
    httpd.shutdown()

print('\n================ CONSOLE LOGS ================')
for l in console_logs:
    print(l)

print('\n================ PAGE ERRORS ================')
if page_errors:
    for e in page_errors:
        print(e)
else:
    print('None! Zero page errors.')
