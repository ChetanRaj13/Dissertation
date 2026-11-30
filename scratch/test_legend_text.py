import os
from playwright.sync_api import sync_playwright

HTML_PATH = os.path.abspath(r"C:\Users\rajch\Desktop\SEM 7\Dissertation\DASHBOARD\index.html")
FILE_URL = f"file:///{HTML_PATH.replace(os.sep, '/')}"

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page()
    page.goto(FILE_URL)
    page.wait_for_timeout(1000)
    page.click('#btn-layer-climate')
    page.wait_for_timeout(500)
    print("--- OPTION 1 LEGEND TEXT ---")
    print(page.locator('#climate-legend-container').inner_text())
    
    page.click('.climate-opt-btn[data-climate-opt="3"]')
    page.wait_for_timeout(500)
    print("--- OPTION 3 LEGEND TEXT ---")
    print(page.locator('#climate-legend-container').inner_text())
    browser.close()
