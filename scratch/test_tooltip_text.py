import http.server, socketserver, threading, time, re
from playwright.sync_api import sync_playwright

PORT = 8925
DIRECTORY = r'c:\Users\rajch\Desktop\SEM 7\Dissertation\DASHBOARD'

class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DIRECTORY, **kwargs)
    def log_message(self, format, *args):
        pass

httpd = socketserver.TCPServer(('127.0.0.1', PORT), Handler)
threading.Thread(target=httpd.serve_forever, daemon=True).start()

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page()
    page.goto(f'http://127.0.0.1:{PORT}/index.html', wait_until='domcontentloaded')
    
    # Wait for EnergyLayer data
    page.wait_for_function('() => window.EnergyLayer && window.EnergyLayer.energyData !== null', timeout=10000)
    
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
    for st_name, basis in test_states:
        res = page.evaluate(f'''() => {{
            const el = window.EnergyLayer;
            el.activeOption = 5;
            el.activeOption5Basis = '{basis}';
            return el.generateTooltipHtml({{ state: '{st_name}', district: 'Test District', is_datacenter_host: true, dc_count: 5 }});
        }}''')
        clean = re.sub(r'<[^>]+>', ' ', res)
        clean = ' '.join(clean.split())
        print(f'{st_name} ({basis}): {clean}\n')
    browser.close()
    httpd.shutdown()
