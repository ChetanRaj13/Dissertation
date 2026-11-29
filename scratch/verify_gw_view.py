import http.server, socketserver, threading, time
from playwright.sync_api import sync_playwright

PORT = 8938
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
    page = browser.new_page(viewport={'width': 1366, 'height': 850})
    page.goto(f'http://127.0.0.1:{PORT}/index.html', wait_until='networkidle')
    time.sleep(2)
    
    count = page.evaluate('() => document.querySelectorAll(".dc-shape-marker").length')
    print('DC Shape Markers count:', count)
    
    # Check over-exploited red polygons
    oe_count = page.evaluate('''() => {
        let redCount = 0;
        document.querySelectorAll('.leaflet-overlay-pane path').forEach(p => {
            if (p.getAttribute('fill') === '#dc2626') redCount++;
        });
        return redCount;
    }''')
    print('Over-exploited red polygons rendered:', oe_count)

    out_path = r'C:\Users\rajch\Desktop\SEM 7\Dissertation\scratch\screenshot_gw_rendered.png'
    page.screenshot(path=out_path)
    print('Saved screenshot to:', out_path)
    browser.close()

httpd.shutdown()
