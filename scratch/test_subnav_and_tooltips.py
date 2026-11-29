import http.server
import socketserver
import threading
import time
import os
import json
from playwright.sync_api import sync_playwright

PORT = 8922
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

        # ----------------- 1366 px Width -----------------
        context_1366 = browser.new_context(viewport={'width': 1366, 'height': 850})
        page_1366 = context_1366.new_page()
        page_1366.goto(f'http://127.0.0.1:{PORT}/index.html', wait_until='domcontentloaded')
        time.sleep(2)

        # Activate Energy Layer
        page_1366.click('#btn-layer-energy')
        time.sleep(0.5)

        # Click Option 5
        page_1366.click('[data-energy-opt="5"]')
        time.sleep(0.5)

        # Subnav metrics at 1366px
        metrics_1366 = page_1366.evaluate('''() => {
            const bar = document.getElementById('energy-subnav');
            const rect = bar ? bar.getBoundingClientRect() : null;
            return {
                scrollWidth: bar.scrollWidth,
                clientWidth: bar.clientWidth,
                offsetWidth: bar.offsetWidth,
                hasOverflow: bar.scrollWidth > bar.clientWidth,
                top: rect ? rect.top : null,
                left: rect ? rect.left : null,
                width: rect ? rect.width : null,
                height: rect ? rect.height : null,
                buttons: Array.from(bar.querySelectorAll('.energy-opt-btn, .energy-opt-basis-btn')).map(b => ({
                    text: b.innerText.replace(/\\s+/g, ' ').trim(),
                    active: b.classList.contains('active'),
                    rect: b.getBoundingClientRect()
                }))
            };
        }''')
        print("=== 1366px Subnav Metrics ===")
        print("scrollWidth:", metrics_1366['scrollWidth'], "clientWidth:", metrics_1366['clientWidth'], "hasOverflow:", metrics_1366['hasOverflow'])
        print("Subnav box:", f"top={metrics_1366['top']}, left={metrics_1366['left']}, width={metrics_1366['width']}, height={metrics_1366['height']}")
        print("Buttons count:", len(metrics_1366['buttons']))

        shot_1366 = os.path.join(SCRATCH_DIR, 'screenshot_subnav_1366.png')
        page_1366.screenshot(path=shot_1366)
        print(f"Captured {shot_1366}")

        # Check Tooltip outputs for Gujarat, Delhi, Bihar, UP, MP, MH, Odisha, AP
        test_states = [
            ('Gujarat', 'it'),
            ('Gujarat', 'facility'),
            ('Delhi', 'it'),
            ('Bihar', 'it'),
            ('Uttar Pradesh', 'it'),
            ('Uttar Pradesh', 'facility'),
            ('Madhya Pradesh', 'facility'),
            ('Maharashtra', 'it'),
            ('Maharashtra', 'facility'),
            ('Odisha', 'it'),
            ('Odisha', 'facility'),
            ('Andhra Pradesh', 'facility')
        ]

        print("\n=== OPTION 5 TOOLTIP EVALUATIONS ===")
        for st_name, basis in test_states:
            tooltip_html = page_1366.evaluate(f'''() => {{
                const el = window.EnergyLayer;
                el.activeOption5Basis = '{basis}';
                const st = el.getStateRecord('{st_name}');
                return el.generateTooltipHtml('{st_name}', st);
            }}''')
            lines = [l.strip() for l in tooltip_html.split('\\n') if 'Planned Load:' in l or 'Planned Facility Load' in l or 'Planned IT Load' in l or '0 planned MW' in l or 'No records on' in l]
            print(f"[{st_name} - {basis}]:", " | ".join(lines))

        page_1366.close()

        # ----------------- 1024 px Width -----------------
        context_1024 = browser.new_context(viewport={'width': 1024, 'height': 768})
        page_1024 = context_1024.new_page()
        page_1024.goto(f'http://127.0.0.1:{PORT}/index.html', wait_until='domcontentloaded')
        time.sleep(2)

        # Activate Energy Layer
        page_1024.click('#btn-layer-energy')
        time.sleep(0.5)

        # Click Option 5
        page_1024.click('[data-energy-opt="5"]')
        time.sleep(0.5)

        # Subnav metrics at 1024px
        metrics_1024 = page_1024.evaluate('''() => {
            const bar = document.getElementById('energy-subnav');
            const rect = bar ? bar.getBoundingClientRect() : null;
            return {
                scrollWidth: bar.scrollWidth,
                clientWidth: bar.clientWidth,
                offsetWidth: bar.offsetWidth,
                hasOverflow: bar.scrollWidth > bar.clientWidth,
                top: rect ? rect.top : null,
                left: rect ? rect.left : null,
                width: rect ? rect.width : null,
                height: rect ? rect.height : null,
                buttons: Array.from(bar.querySelectorAll('.energy-opt-btn, .energy-opt-basis-btn')).map(b => ({
                    text: b.innerText.replace(/\\s+/g, ' ').trim(),
                    active: b.classList.contains('active'),
                    rect: b.getBoundingClientRect()
                }))
            };
        }''')
        print("\n=== 1024px Subnav Metrics ===")
        print("scrollWidth:", metrics_1024['scrollWidth'], "clientWidth:", metrics_1024['clientWidth'], "hasOverflow:", metrics_1024['hasOverflow'])
        print("Subnav box:", f"top={metrics_1024['top']}, left={metrics_1024['left']}, width={metrics_1024['width']}, height={metrics_1024['height']}")
        print("Buttons count:", len(metrics_1024['buttons']))

        shot_1024 = os.path.join(SCRATCH_DIR, 'screenshot_subnav_1024.png')
        page_1024.screenshot(path=shot_1024)
        print(f"Captured {shot_1024}")

        page_1024.close()
        browser.close()
        httpd.shutdown()

if __name__ == '__main__':
    run()
