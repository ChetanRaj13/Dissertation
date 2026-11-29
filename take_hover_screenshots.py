import http.server
import socketserver
import threading
import time
import os
import shutil
from PIL import Image
from playwright.sync_api import sync_playwright

PORT = 8920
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

gw_shot = os.path.join(ARTIFACT_DIR, 'screenshot_gw_gurugram.png')
delhi_shot = os.path.join(ARTIFACT_DIR, 'screenshot_discom_delhi.png')
gw_shot_local = os.path.join(DIRECTORY, 'screenshot_gw_gurugram.png')
delhi_shot_local = os.path.join(DIRECTORY, 'screenshot_discom_delhi.png')

try:
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={'width': 1366, 'height': 850})
        page = context.new_page()

        url = f'http://127.0.0.1:{PORT}/index.html'
        print(f'Navigating to {url}...')
        page.goto(url, wait_until='networkidle')
        time.sleep(2)

        # 1. GROUNDWATER VIEW: Hover on Gurugram
        print('Triggering hover on Gurugram in Groundwater mode...')
        gw_hover_res = page.evaluate('''() => {
            const mv = window.MapView;
            let targetLayer = null;
            mv.districtsLayer.eachLayer(l => {
                const p = l.feature && l.feature.properties;
                if (p && (p.district === 'Gurugram' || p.district_name === 'Gurugram')) {
                    targetLayer = l;
                }
            });
            if (targetLayer) {
                // Leaflet tooltip open
                targetLayer.openTooltip();
                // Get center latlng and zoom map near it to get a great view
                const bounds = targetLayer.getBounds();
                mv.map.fitBounds(bounds, { maxZoom: 8, animate: false });
                targetLayer.openTooltip();
                return { found: true, props: targetLayer.feature.properties };
            }
            return { found: false };
        }''')
        print('GW Hover result:', gw_hover_res)
        time.sleep(1)
        page.screenshot(path=gw_shot)
        shutil.copyfile(gw_shot, gw_shot_local)
        print('Saved Groundwater Gurugram screenshot to:', gw_shot)

        # Reset map view
        page.evaluate('() => window.MapView.map.setView([22.5, 82.5], 4.5)')
        time.sleep(0.5)

        # 2. DISCOM VIEW: Switch to Energy Option 4 and hover on Delhi
        print('Switching to Energy Option 4...')
        page.click('#btn-layer-energy')
        time.sleep(0.5)
        page.click('[data-energy-opt="4"]')
        time.sleep(0.5)

        print('Triggering hover on Delhi in DISCOM mode...')
        delhi_hover_res = page.evaluate('''() => {
            const el = window.EnergyLayer;
            let targetLayer = null;
            el.districtsLayer.eachLayer(l => {
                const p = l.feature && l.feature.properties;
                if (p && (p.state === 'Delhi' || p.district === 'South East Delhi' || p.district === 'North')) {
                    if (!targetLayer) targetLayer = l;
                }
            });
            if (targetLayer) {
                const bounds = targetLayer.getBounds();
                el.map.fitBounds(bounds, { maxZoom: 8, animate: false });
                targetLayer.openTooltip();
                return { found: true, props: targetLayer.feature.properties };
            }
            return { found: false };
        }''')
        print('Delhi Hover result:', delhi_hover_res)
        time.sleep(1)
        page.screenshot(path=delhi_shot)
        shutil.copyfile(delhi_shot, delhi_shot_local)
        print('Saved DISCOM Delhi screenshot to:', delhi_shot)

        browser.close()
finally:
    httpd.shutdown()

print('Screenshots generated successfully.')
