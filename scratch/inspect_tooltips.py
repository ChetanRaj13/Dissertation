import http.server
import socketserver
import threading
import time
from playwright.sync_api import sync_playwright

PORT = 8925
DIRECTORY = r'c:\Users\rajch\Desktop\SEM 7\Dissertation\DASHBOARD'
class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DIRECTORY, **kwargs)
    def log_message(self, *args):
        pass

httpd = socketserver.TCPServer(('127.0.0.1', PORT), Handler)
threading.Thread(target=httpd.serve_forever, daemon=True).start()

try:
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={'width': 1366, 'height': 850})
        page.goto(f'http://127.0.0.1:{PORT}/index.html', wait_until='networkidle')
        time.sleep(1.5)

        # 1. Gurugram tooltip content in GW view
        gw_tt = page.evaluate('''() => {
            const mv = window.MapView;
            let l = null;
            mv.districtsLayer.eachLayer(layer => {
                if (layer.feature && layer.feature.properties && layer.feature.properties.district === 'Gurugram') l = layer;
            });
            l.openTooltip();
            const el = document.querySelector('.leaflet-tooltip-pane .leaflet-custom-tooltip');
            return {
                text: el ? el.innerText : null,
                classes: el ? el.className : null,
                rect: el ? el.getBoundingClientRect() : null
            };
        }''')
        print('=== GURUGRAM GW TOOLTIP ===')
        print(gw_tt)

        # 2. Delhi tooltip content in DISCOM view
        page.click('#btn-layer-energy')
        page.click('[data-energy-opt="4"]')
        time.sleep(0.5)

        delhi_tt = page.evaluate('''() => {
            const el = window.EnergyLayer;
            let l = null;
            el.districtsLayer.eachLayer(layer => {
                if (layer.feature && layer.feature.properties && layer.feature.properties.state === 'Delhi') {
                    if (!l) l = layer;
                }
            });
            l.openTooltip();
            const tip = document.querySelector('.leaflet-tooltip-pane .leaflet-custom-tooltip.energy-tooltip');
            return {
                text: tip ? tip.innerText : null,
                classes: tip ? tip.className : null,
                rect: tip ? tip.getBoundingClientRect() : null
            };
        }''')
        print('\n=== DELHI DISCOM TOOLTIP ===')
        print(delhi_tt)

        browser.close()
finally:
    httpd.shutdown()
