import http.server
import socketserver
import threading
import time
import os
import json
import shutil
from playwright.sync_api import sync_playwright

PORT = 8915
DIRECTORY = r'c:\Users\rajch\Desktop\SEM 7\Dissertation\DASHBOARD'
ARTIFACT_DIR = r'C:\Users\rajch\.gemini\antigravity\brain\60b4b337-321d-4d5d-b7cd-316c4a2669f2'
os.makedirs(ARTIFACT_DIR, exist_ok=True)

class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DIRECTORY, **kwargs)
    def log_message(self, format, *args):
        pass

httpd = socketserver.TCPServer(('127.0.0.1', PORT), Handler)
server_thread = threading.Thread(target=httpd.serve_forever, daemon=True)
server_thread.start()

try:
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        # 1. TEST MOBILE WIDTH (375x667)
        mobile_ctx = browser.new_context(viewport={'width': 375, 'height': 667})
        m_page = mobile_ctx.new_page()
        print('Navigating mobile page...')
        m_page.goto(f'http://127.0.0.1:{PORT}/index.html', wait_until='domcontentloaded')
        time.sleep(2)
        
        # Switch to energy
        m_page.evaluate('() => window.EnergyLayer.setMode(true)')
        time.sleep(1)

        subnav_metrics = m_page.evaluate('''() => {
            const el = document.getElementById('energy-subnav');
            const style = window.getComputedStyle(el);
            return {
                clientWidth: el.clientWidth,
                scrollWidth: el.scrollWidth,
                overflowX: style.overflowX,
                canScrollHorizontal: el.scrollWidth > el.clientWidth && (style.overflowX === 'auto' || style.overflowX === 'scroll')
            };
        }''')
        print('Mobile Subnav Metrics:', subnav_metrics)

        mobile_shot = os.path.join(ARTIFACT_DIR, 'screenshot_mobile_subnav.png')
        m_page.screenshot(path=mobile_shot)
        shutil.copyfile(mobile_shot, os.path.join(DIRECTORY, 'screenshot_mobile_subnav.png'))
        print('Saved mobile subnav screenshot to:', mobile_shot)
        mobile_ctx.close()

        # 2. TEST DESKTOP (1366x850)
        desk_ctx = browser.new_context(viewport={'width': 1366, 'height': 850})
        page = desk_ctx.new_page()
        print('Navigating desktop page...')
        page.goto(f'http://127.0.0.1:{PORT}/index.html', wait_until='domcontentloaded')
        time.sleep(2)

        # Check Default Groundwater
        gw_active = page.eval_on_selector('#btn-layer-gw', 'el => el.classList.contains("active")')
        marker_count = page.evaluate('() => document.querySelectorAll(".leaflet-marker-pane .dc-marker").length')
        print(f'Default View - GW Active: {gw_active}, Markers count: {marker_count}')

        # Switch to Energy Layer
        page.evaluate('() => window.EnergyLayer.setMode(true)')
        time.sleep(1)

        # TEST OPTION 3 (Demand vs Total Capacity incl. Renewables)
        page.evaluate('() => window.EnergyLayer.setSubOption(3)')
        time.sleep(1)
        opt3_shot = os.path.join(ARTIFACT_DIR, 'screenshot_option3.png')
        page.screenshot(path=opt3_shot)
        shutil.copyfile(opt3_shot, os.path.join(DIRECTORY, 'screenshot_option3.png'))
        print('Saved Option 3 screenshot to:', opt3_shot)

        opt3_styles = page.evaluate('''() => {
            const el = window.EnergyLayer;
            const res = {};
            ['Maharashtra', 'Rajasthan', 'West Bengal', 'Delhi', 'Bihar', 'Andhra Pradesh'].forEach(st => {
                let found = null;
                el.districtsLayer.eachLayer(l => {
                    const p = l.feature && l.feature.properties;
                    if (p && p.state === st && !found) {
                        found = {
                            state: st,
                            fillColor: l._path ? l._path.getAttribute('fill') : null,
                            supply_score_total: el.energyData[st].supply_score_total_nameplate,
                            headroom_total: el.energyData[st].headroom_total_pct
                        };
                    }
                });
                res[st] = found;
            });
            return res;
        }''')
        print('Option 3 Layer Styles:', opt3_styles)

        # TEST OPTION 5 (Planned DC Load as % of Peak - IT Basis)
        page.evaluate('() => { window.EnergyLayer.setSubOption(5); window.EnergyLayer.setOption5Basis("it"); }')
        time.sleep(1)
        opt5_it_shot = os.path.join(ARTIFACT_DIR, 'screenshot_option5_it.png')
        page.screenshot(path=opt5_it_shot)
        shutil.copyfile(opt5_it_shot, os.path.join(DIRECTORY, 'screenshot_option5_it.png'))
        print('Saved Option 5 IT screenshot to:', opt5_it_shot)

        # TEST OPTION 5 (Facility Basis)
        page.evaluate('() => window.EnergyLayer.setOption5Basis("facility")')
        time.sleep(1)
        opt5_fac_shot = os.path.join(ARTIFACT_DIR, 'screenshot_option5_facility.png')
        page.screenshot(path=opt5_fac_shot)
        shutil.copyfile(opt5_fac_shot, os.path.join(DIRECTORY, 'screenshot_option5_facility.png'))
        print('Saved Option 5 Facility screenshot to:', opt5_fac_shot)

        opt5_check = page.evaluate('''() => {
            const el = window.EnergyLayer;
            const res = { it: {}, facility: {} };

            // Check IT basis
            el.setOption5Basis('it');
            ['Andhra Pradesh', 'Maharashtra', 'Madhya Pradesh', 'Chhattisgarh', 'Odisha', 'Rajasthan'].forEach(st => {
                let found = null;
                el.districtsLayer.eachLayer(l => {
                    const p = l.feature && l.feature.properties;
                    if (p && p.state === st && !found) {
                        found = {
                            fill: l._path ? l._path.getAttribute('fill') : null,
                            it_mw: el.energyData[st].dc_planned_it_mw,
                            it_pct: el.energyData[st].dc_planned_it_pct_of_state_peak,
                            it_count: el.energyData[st].dc_facility_count_it_basis
                        };
                    }
                });
                res.it[st] = found;
            });

            // Check Facility basis
            el.setOption5Basis('facility');
            ['Andhra Pradesh', 'Maharashtra', 'Karnataka', 'Delhi', 'Odisha', 'Rajasthan'].forEach(st => {
                let found = null;
                el.districtsLayer.eachLayer(l => {
                    const p = l.feature && l.feature.properties;
                    if (p && p.state === st && !found) {
                        found = {
                            fill: l._path ? l._path.getAttribute('fill') : null,
                            fac_mw: el.energyData[st].dc_planned_facility_mw_net,
                            fac_pct: el.energyData[st].dc_planned_facility_net_pct_of_state_peak,
                            fac_count: el.energyData[st].dc_facility_count_facility_basis
                        };
                    }
                });
                res.facility[st] = found;
            });

            return res;
        }''')
        print('Option 5 Layer Inspection:', opt5_check)

        tt_test = page.evaluate('''() => {
            const el = window.EnergyLayer;
            el.setSubOption(3);
            const tt_opt3_ap = el.generateTooltipHtml({ state: 'Andhra Pradesh', district: 'Visakhapatnam' });
            const tt_opt3_mh = el.generateTooltipHtml({ state: 'Maharashtra', district: 'Mumbai' });

            el.setSubOption(5);
            el.setOption5Basis('it');
            const tt_opt5_it_odisha = el.generateTooltipHtml({ state: 'Odisha', district: 'Khordha' });
            const tt_opt5_it_mp = el.generateTooltipHtml({ state: 'Madhya Pradesh', district: 'Indore' });

            el.setOption5Basis('facility');
            const tt_opt5_fac_ap = el.generateTooltipHtml({ state: 'Andhra Pradesh', district: 'Visakhapatnam' });
            const tt_opt5_fac_ka = el.generateTooltipHtml({ state: 'Karnataka', district: 'Bengaluru Urban' });

            return {
                tt_opt3_ap,
                tt_opt3_mh,
                tt_opt5_it_odisha,
                tt_opt5_it_mp,
                tt_opt5_fac_ap,
                tt_opt5_fac_ka
            };
        }''')

        print('\n--- TOOLTIP CHECKS ---')
        print('ODISHA IT BASIS TOOLTIP (Check 0 planned MW line):')
        print(tt_test['tt_opt5_it_odisha'])
        print('\nANDHRA PRADESH FACILITY BASIS TOOLTIP (Check Gross vs Net):')
        print(tt_test['tt_opt5_fac_ap'])
        print('\nKARNATAKA FACILITY BASIS TOOLTIP (Check No Records on basis):')
        print(tt_test['tt_opt5_fac_ka'])

        desk_ctx.close()
        browser.close()
finally:
    httpd.shutdown()

print('\nTesting script finished successfully.')
