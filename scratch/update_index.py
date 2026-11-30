import re

index_path = r'C:\Users\rajch\Desktop\SEM 7\Dissertation\DASHBOARD\index.html'
with open(index_path, 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Update subtitle
old_sub = '<div class="brand-subtitle">Groundwater Stress & Capacity Assessment Across 29 Hosting Districts</div>'
new_sub = '<div class="brand-subtitle">Groundwater Stress, Energy & Regional Climate Assessment Across 29 Hosting Districts</div>'
assert old_sub in content, "Subtitle not found"
content = content.replace(old_sub, new_sub)

# 2. Add Climate button
energy_btn_target = """            <button class="layer-switch-btn" id="btn-layer-energy" data-layer="energy">
              <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"></polygon></svg>
              Energy
            </button>"""

climate_btn_snippet = """            <button class="layer-switch-btn" id="btn-layer-energy" data-layer="energy">
              <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"></polygon></svg>
              Energy
            </button>
            <button class="layer-switch-btn" id="btn-layer-climate" data-layer="climate">
              <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M14 14.76V3.5a2.5 2.5 0 0 0-5 0v11.26a4.5 4.5 0 1 0 5 0z"></path></svg>
              Climate
            </button>"""

assert energy_btn_target in content, "Energy button target not found"
content = content.replace(energy_btn_target, climate_btn_snippet)

# 3. Add Climate subnav
subnav_target = """        <!-- Option 5 Sub-basis toggle buttons (shown only when Option 5 is active) -->
        <div class="energy-opt5-subgroup" id="energy-opt5-subgroup" style="display: none;" role="tablist" aria-label="Option 5 Basis">
          <button class="energy-opt-basis-btn active" data-energy-basis="it" id="opt-basis-it" role="tab" aria-selected="true">
            IT-load basis
          </button>
          <button class="energy-opt-basis-btn" data-energy-basis="facility" id="opt-basis-facility" role="tab" aria-selected="false">
            Facility-load basis (net)
          </button>
        </div>
      </div>"""

climate_subnav_snippet = """        <!-- Option 5 Sub-basis toggle buttons (shown only when Option 5 is active) -->
        <div class="energy-opt5-subgroup" id="energy-opt5-subgroup" style="display: none;" role="tablist" aria-label="Option 5 Basis">
          <button class="energy-opt-basis-btn active" data-energy-basis="it" id="opt-basis-it" role="tab" aria-selected="true">
            IT-load basis
          </button>
          <button class="energy-opt-basis-btn" data-energy-basis="facility" id="opt-basis-facility" role="tab" aria-selected="false">
            Facility-load basis (net)
          </button>
        </div>
      </div>

      <!-- Climate Layer Sub-navigation (Visible only when Climate layer is active) -->
      <div class="climate-subnav-bar" id="climate-subnav" style="display: none;">
        <div class="climate-options-group" role="tablist" aria-label="Climate Sub-options">
          <button class="climate-opt-btn active" data-climate-opt="1" role="tab" aria-selected="true" id="opt-climate-1">
            <span class="opt-num">1</span> Temperature: 50-year extreme (°C)
          </button>
          <button class="climate-opt-btn" data-climate-opt="2" role="tab" aria-selected="false" id="opt-climate-2">
            <span class="opt-num">2</span> Wet-bulb: 50-year extreme (°C)
          </button>
          <button class="climate-opt-btn" data-climate-opt="3" role="tab" aria-selected="false" id="opt-climate-3">
            <span class="opt-num">3</span> Days at or above 40 °C (1991–2020 mean)
          </button>
        </div>
      </div>"""

assert subnav_target in content, "Subnav target not found"
content = content.replace(subnav_target, climate_subnav_snippet)

# 4. Add climate.js script tag
script_target = '<script src="energy.js"></script>'
script_snippet = '<script src="energy.js"></script>\n  <script src="climate.js"></script>'
assert script_target in content, "Script target not found"
content = content.replace(script_target, script_snippet)

with open(index_path, 'w', encoding='utf-8') as f:
    f.write(content)

print("Successfully updated index.html")
