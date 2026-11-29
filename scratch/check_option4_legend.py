import http.server, socketserver, threading, time
from playwright.sync_api import sync_playwright

PORT = 8948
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
    page.click('#btn-layer-energy')
    page.click('[data-energy-opt="4"]')
    time.sleep(0.5)
    
    text = page.evaluate('() => document.querySelector("#energy-legend-card .how-to-read-content").textContent')
    print('=== OPTION 4 HOW TO READ BOX ===')
    print(text)
    browser.close()
httpd.shutdown()
