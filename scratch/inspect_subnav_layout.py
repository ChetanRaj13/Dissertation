import http.server, socketserver, threading, time, json
from playwright.sync_api import sync_playwright

PORT = 8927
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
    
    for w, h in [(1366, 850), (1024, 768)]:
        page = browser.new_page(viewport={'width': w, 'height': h})
        page.goto(f'http://127.0.0.1:{PORT}/index.html', wait_until='domcontentloaded')
        page.wait_for_function('() => window.EnergyLayer && window.EnergyLayer.energyData !== null')
        page.click('#btn-layer-energy')
        page.click('[data-energy-opt="5"]')
        time.sleep(0.5)
        
        info = page.evaluate('''() => {
            const bar = document.getElementById('energy-subnav');
            const btns = Array.from(bar.querySelectorAll('.energy-opt-btn, .energy-opt-basis-btn'));
            return {
                barRect: bar.getBoundingClientRect(),
                barScroll: { scrollWidth: bar.scrollWidth, clientWidth: bar.clientWidth, scrollLeft: bar.scrollLeft },
                buttons: btns.map(b => ({
                    text: b.innerText.replace(/\\s+/g, ' ').trim(),
                    className: b.className,
                    rect: b.getBoundingClientRect()
                }))
            };
        }''')
        print(f"=== WIDTH {w}px ===")
        print("Bar rect:", info['barRect'])
        print("Bar scroll:", info['barScroll'])
        for b in info['buttons']:
            r = b['rect']
            print(f"  Button '{b['text']}': left={r['x']:.1f}, right={r['x']+r['width']:.1f}, width={r['width']:.1f}, top={r['y']:.1f}")
        page.close()
    browser.close()
    httpd.shutdown()
