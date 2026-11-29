import http.server
import socketserver
import threading
import time
import os
import json
from playwright.sync_api import sync_playwright

PORT = 8930
DIRECTORY = r'c:\Users\rajch\Desktop\SEM 7\Dissertation\DASHBOARD'
SCRATCH_DIR = r'c:\Users\rajch\Desktop\SEM 7\Dissertation\scratch'

class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DIRECTORY, **kwargs)
    def log_message(self, format, *args):
        pass

def run():
    httpd = socketserver.TCPServer(('127.0.0.1', PORT), Handler)
    server_thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    server_thread.start()
    print(f"HTTP server running on http://127.0.0.1:{PORT}")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        for w, h, fname in [(1366, 850, 'screenshot_subnav_1366_new.png'), (1024, 768, 'screenshot_subnav_1024_new.png')]:
            ctx = browser.new_context(viewport={'width': w, 'height': h})
            page = ctx.new_page()
            page.goto(f'http://127.0.0.1:{PORT}/index.html', wait_until='domcontentloaded')
            page.wait_for_function('() => window.EnergyLayer && window.EnergyLayer.energyData !== null')
            time.sleep(1)

            # Switch to Energy Layer
            page.click('#btn-layer-energy')
            time.sleep(0.5)

            # Click Option 5
            page.click('[data-energy-opt="5"]')
            time.sleep(0.5)

            # Inspect elements
            info = page.evaluate('''() => {
                const subnav = document.getElementById('energy-subnav');
                const row1 = subnav.querySelector('.energy-options-group');
                const row2 = document.getElementById('energy-opt5-subgroup');
                const optBtns = Array.from(row1.querySelectorAll('.energy-opt-btn'));
                const basisBtns = Array.from(row2.querySelectorAll('.energy-opt-basis-btn'));
                
                return {
                    viewport: { width: window.innerWidth, height: window.innerHeight },
                    subnavRect: subnav.getBoundingClientRect(),
                    row1: {
                        rect: row1.getBoundingClientRect(),
                        scrollWidth: row1.scrollWidth,
                        clientWidth: row1.clientWidth,
                        needsScroll: row1.scrollWidth > row1.clientWidth
                    },
                    row2: {
                        rect: row2.getBoundingClientRect(),
                        scrollWidth: row2.scrollWidth,
                        clientWidth: row2.clientWidth,
                        needsScroll: row2.scrollWidth > row2.clientWidth,
                        display: window.getComputedStyle(row2).display
                    },
                    optButtons: optBtns.map(b => ({
                        text: b.innerText.replace(/\\s+/g, ' ').trim(),
                        rect: b.getBoundingClientRect()
                    })),
                    basisButtons: basisBtns.map(b => ({
                        text: b.innerText.replace(/\\s+/g, ' ').trim(),
                        rect: b.getBoundingClientRect()
                    }))
                };
            }''')

            print(f"\n=================== VIEWPORT {w}x{h} ===================")
            print("Row 1 (Main Options):")
            print(f"  Rect: x={info['row1']['rect']['x']:.1f}, y={info['row1']['rect']['y']:.1f}, width={info['row1']['rect']['width']:.1f}, height={info['row1']['rect']['height']:.1f}")
            print(f"  scrollWidth={info['row1']['scrollWidth']}, clientWidth={info['row1']['clientWidth']}, needsScroll={info['row1']['needsScroll']}")
            for b in info['optButtons']:
                r = b['rect']
                print(f"    - '{b['text']}': left={r['x']:.1f}, right={r['x']+r['width']:.1f}, width={r['width']:.1f}, top={r['y']:.1f}")

            print("Row 2 (Basis Toggles):")
            print(f"  Rect: x={info['row2']['rect']['x']:.1f}, y={info['row2']['rect']['y']:.1f}, width={info['row2']['rect']['width']:.1f}, height={info['row2']['rect']['height']:.1f}")
            print(f"  scrollWidth={info['row2']['scrollWidth']}, clientWidth={info['row2']['clientWidth']}, needsScroll={info['row2']['needsScroll']}")
            for b in info['basisButtons']:
                r = b['rect']
                print(f"    - '{b['text']}': left={r['x']:.1f}, right={r['x']+r['width']:.1f}, width={r['width']:.1f}, top={r['y']:.1f}")

            out_path = os.path.join(SCRATCH_DIR, fname)
            page.screenshot(path=out_path)
            print(f"Saved screenshot: {out_path}")
            ctx.close()

        # Capture Groundwater Default View
        ctx_gw = browser.new_context(viewport={'width': 1366, 'height': 850})
        page_gw = ctx_gw.new_page()
        page_gw.goto(f'http://127.0.0.1:{PORT}/index.html', wait_until='domcontentloaded')
        page_gw.wait_for_function('() => window.EnergyLayer && window.EnergyLayer.energyData !== null')
        time.sleep(1.5)
        
        gw_out_path = os.path.join(SCRATCH_DIR, 'screenshot_gw_default.png')
        page_gw.screenshot(path=gw_out_path)
        print(f"\nSaved Groundwater default view: {gw_out_path}")

        # Check default view features
        gw_active = page_gw.eval_on_selector('#btn-layer-gw', 'el => el.classList.contains("active")')
        energy_active = page_gw.eval_on_selector('#btn-layer-energy', 'el => el.classList.contains("active")')
        subnav_visible = page_gw.eval_on_selector('#energy-subnav', 'el => el.style.display !== "none"')
        marker_count = page_gw.evaluate('() => document.querySelectorAll(".leaflet-marker-pane .dc-marker").length')
        print(f"GW Active: {gw_active}, Energy Active: {energy_active}, Subnav Visible: {subnav_visible}, Markers: {marker_count}")
        
        ctx_gw.close()
        browser.close()
        httpd.shutdown()

if __name__ == '__main__':
    run()
