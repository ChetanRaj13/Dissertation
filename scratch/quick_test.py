import os
from playwright.sync_api import sync_playwright

HTML_PATH = os.path.abspath(r"C:\Users\rajch\Desktop\SEM 7\Dissertation\DASHBOARD\index.html")
FILE_URL = f"file:///{HTML_PATH.replace(os.sep, '/')}"

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page()
    page.on('console', lambda msg: print(f"CONSOLE {msg.type}: {msg.text}"))
    page.on('pageerror', lambda exc: print(f"PAGE ERROR: {exc}"))
    page.goto(FILE_URL)
    page.wait_for_timeout(2000)
    
    info = page.evaluate("""() => {
        return {
            hasMapView: !!window.MapView,
            hasMap: !!(window.MapView && window.MapView.map),
            markersLayerCount: window.MapView.markersLayer ? window.MapView.markersLayer.getLayers().length : null,
            districtsLayerCount: window.MapView.districtsLayer ? window.MapView.districtsLayer.getLayers().length : null,
            domMarkers: document.querySelectorAll('.dc-shape-marker').length,
            visibleText: document.getElementById('visible-facilities-count')?.textContent
        };
    }""")
    print(info)
    browser.close()
