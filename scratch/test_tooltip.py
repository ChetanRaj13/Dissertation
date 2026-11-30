import os
from playwright.sync_api import sync_playwright

HTML_PATH = os.path.abspath(r"C:\Users\rajch\Desktop\SEM 7\Dissertation\DASHBOARD\index.html")
FILE_URL = f"file:///{HTML_PATH.replace(os.sep, '/')}"

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page()
    page.goto(FILE_URL)
    page.wait_for_timeout(1000)
    page.click("#btn-layer-climate")
    page.wait_for_timeout(500)
    
    html = page.evaluate("""() => {
        let t = null;
        window.MapView.districtsLayer.eachLayer(l => {
            if (l.feature?.properties?.district === 'Mumbai Suburban') {
                t = window.ClimateLayer.generateTooltipHtml(l.feature.properties);
            }
        });
        return t;
    }""")
    print("Mumbai Tooltip HTML:\n", html)
    browser.close()
