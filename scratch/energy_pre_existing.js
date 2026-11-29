/**
 * energy.js — Energy Layer Module for India AI Data Centre Dashboard
 * Handles state-level energy demand, firm-capacity headroom, and DISCOM choropleths
 * Tech stack: Plain vanilla JavaScript, Leaflet, no framework
 */

(function (window) {
  'use strict';

  // Explicit Reconciliation Lookup Table for GeoJSON state names (No fuzzy matching)
  const RECONCILIATION_MAP = {
    'Jammu & Kashmir': 'UT of J&K and Ladakh',
    'Arunanchal Pradesh': 'Arunachal Pradesh',
    'Andaman & Nicobar Island': 'Andaman & Nicobar'
  };

  // Excluded entities from spatial comparisons per protocol
  const EXCLUDED_ENTITIES = ['Andaman & Nicobar', 'Lakshadweep', 'DVC'];

  const EnergyLayer = {
    map: null,
    districtsLayer: null,
    geojsonData: null,
    energyData: null,
    activeOption: 1, // 1: Demand, 2: Firm Headroom, 3: Total incl RE (disabled), 4: DISCOM
    isEnergyActive: false,
    unmatchedStates: new Set(),

    // Initialize the module
    init: async function (map, districtsLayer, geojsonData) {
      this.map = map;
      this.districtsLayer = districtsLayer;
      this.geojsonData = geojsonData;

      this.injectHatchPattern();
      await this.loadData();
      this.setupControls();
      this.auditStateMatches();
    },

    // Inject SVG hatch pattern for private DISCOMs into Leaflet's SVG pane
    injectHatchPattern: function () {
      if (!this.map) return;
      const pane = this.map.getPanes ? this.map.getPanes().overlayPane : null;
      if (!pane) return;
      let svg = pane.querySelector('svg');
      if (!svg) {
        const container = document.getElementById('leaflet-map-container');
        if (container) svg = container.querySelector('svg');
      }
      if (!svg) {
        setTimeout(() => this.injectHatchPattern(), 200);
        return;
      }
      let defs = svg.querySelector('defs');
      if (!defs) {
        defs = document.createElementNS('http://www.w3.org/2000/svg', 'defs');
        svg.insertBefore(defs, svg.firstChild);
      }
      if (!defs.querySelector('#private-discom-hatch')) {
        const pattern = document.createElementNS('http://www.w3.org/2000/svg', 'pattern');
        pattern.setAttribute('id', 'private-discom-hatch');
        pattern.setAttribute('patternUnits', 'userSpaceOnUse');
        pattern.setAttribute('width', '10');
        pattern.setAttribute('height', '10');
        pattern.setAttribute('patternTransform', 'rotate(45)');

        const rect = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
        rect.setAttribute('width', '10');
        rect.setAttribute('height', '10');
        rect.setAttribute('fill', '#e0f2fe');
        rect.setAttribute('opacity', '0.7');
        pattern.appendChild(rect);

        const line = document.createElementNS('http://www.w3.org/2000/svg', 'line');
        line.setAttribute('x1', '0');
        line.setAttribute('y1', '0');
        line.setAttribute('x2', '0');
        line.setAttribute('y2', '10');
        line.setAttribute('stroke', '#0284c7');
        line.setAttribute('stroke-width', '2.5');
        pattern.appendChild(line);

        defs.appendChild(pattern);
      }
    },

    // Load energy_states.json with fallback to window.DATA_BUNDLE
    loadData: async function () {
      try {
        const res = await fetch('energy_states.json');
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();
        this.energyData = data.states || data;
        console.log('[EnergyLayer] Loaded energy_states.json via fetch():', Object.keys(this.energyData).length, 'states');
      } catch (err) {
        console.warn('[EnergyLayer] fetch("energy_states.json") failed, attempting fallback:', err.message);
        if (window.DATA_BUNDLE && window.DATA_BUNDLE.energyData) {
          const bundleData = window.DATA_BUNDLE.energyData;
          this.energyData = bundleData.states || bundleData;
          console.log('[EnergyLayer] Loaded energy data from local data_bundle.js fallback');
        } else {
          console.error('[EnergyLayer] No energy data available');
        }
      }
    },

    // Resolve GeoJSON state name to dataset state name
    resolveStateName: function (rawName) {
      if (!rawName) return null;
      const clean = rawName.trim();
      return RECONCILIATION_MAP[clean] || clean;
    },

    // Get state energy record
    getStateRecord: function (rawName) {
      if (!this.energyData) return null;
      const resolved = this.resolveStateName(rawName);
      return this.energyData[resolved] || null;
    },

    // Audit and log all GeoJSON state joins
    auditStateMatches: function () {
      if (!this.geojsonData || !this.energyData) return;
      this.unmatchedStates.clear();

      this.geojsonData.features.forEach(feat => {
        const rawState = feat.properties && feat.properties.state;
        const resolved = this.resolveStateName(rawState);
        if (!this.energyData[resolved]) {
          this.unmatchedStates.add(rawState);
        }
      });

      if (this.unmatchedStates.size > 0) {
        console.warn('[EnergyLayer] Unmatched GeoJSON state names:', Array.from(this.unmatchedStates));
        this.showUnmatchedBanner();
      } else {
        console.log('[EnergyLayer] Unmatched GeoJSON state names: None (0 misses). All 643 district polygons joined successfully.');
      }
    },

    // Display alert banner if any state name fails to join
    showUnmatchedBanner: function () {
      let banner = document.getElementById('energy-unmatched-banner');
      if (!banner) {
        banner = document.createElement('div');
        banner.id = 'energy-unmatched-banner';
        banner.className = 'energy-unmatched-banner';
        const mapContainer = document.getElementById('leaflet-map-container');
        if (mapContainer && mapContainer.parentNode) {
          mapContainer.parentNode.insertBefore(banner, mapContainer);
        }
      }
      banner.innerHTML = `
        <strong>Warning:</strong> The following GeoJSON state names failed to join with energy dataset: 
        <em>${Array.from(this.unmatchedStates).join(', ')}</em>
      `;
      banner.style.display = 'block';
    },

    // Setup UI event listeners
    setupControls: function () {
      const btnGw = document.getElementById('btn-layer-gw');
      const btnEnergy = document.getElementById('btn-layer-energy');
      const subnav = document.getElementById('energy-subnav');

      if (btnGw && btnEnergy) {
        btnGw.addEventListener('click', () => this.setMode(false));
        btnEnergy.addEventListener('click', () => this.setMode(true));
      }

      // Sub-option buttons
      const optButtons = document.querySelectorAll('.energy-opt-btn');
      optButtons.forEach(btn => {
        btn.addEventListener('click', (e) => {
          e.preventDefault();
          const opt = parseInt(btn.getAttribute('data-energy-opt'), 10);
          if (opt === 3) {
            // Disabled: Data not collected yet
            return;
          }
          this.setSubOption(opt);
        });
      });
    },

    // Switch between Groundwater (false) and Energy (true)
    setMode: function (isEnergy) {
      this.isEnergyActive = isEnergy;
      const btnGw = document.getElementById('btn-layer-gw');
      const btnEnergy = document.getElementById('btn-layer-energy');
      const subnav = document.getElementById('energy-subnav');
      const gwLegend = document.querySelector('.map-floating-legends .legend-card:first-child');
      // Energy legend now lives in its own right-side container (#energy-legend-container)
      const energyLegendContainer = document.getElementById('energy-legend-container');

      if (isEnergy) {
        if (btnGw) btnGw.classList.remove('active');
        if (btnEnergy) btnEnergy.classList.add('active');
        if (subnav) subnav.style.display = 'flex';
        if (gwLegend) gwLegend.style.display = 'none';
        if (energyLegendContainer) energyLegendContainer.style.display = 'flex';

        this.applyEnergyStyle();
        this.renderEnergyLegend();
      } else {
        if (btnEnergy) btnEnergy.classList.remove('active');
        if (btnGw) btnGw.classList.add('active');
        if (subnav) subnav.style.display = 'none';
        if (energyLegendContainer) energyLegendContainer.style.display = 'none';
        if (gwLegend) gwLegend.style.display = 'block';

        this.revertGroundwaterStyle();
      }
    },

    // Set active Energy sub-option (1, 2, 4)
    setSubOption: function (opt) {
      if (opt === 3) return;
      this.activeOption = opt;

      const optButtons = document.querySelectorAll('.energy-opt-btn');
      optButtons.forEach(btn => {
        const bOpt = parseInt(btn.getAttribute('data-energy-opt'), 10);
        if (bOpt === opt) {
          btn.classList.add('active');
          btn.setAttribute('aria-selected', 'true');
        } else {
          btn.classList.remove('active');
          btn.setAttribute('aria-selected', 'false');
        }
      });

      this.applyEnergyStyle();
      this.renderEnergyLegend();
    },

    // Get color and style for district feature under active energy option
    getFeatureStyle: function (feature) {
      const rawState = feature.properties && feature.properties.state;
      const resolvedState = this.resolveStateName(rawState);
      const st = this.getStateRecord(rawState);

      // Check for excluded territories
      if (EXCLUDED_ENTITIES.includes(resolvedState) || !st) {
        return {
          fillColor: '#cbd5e1', // Neutral gray
          weight: 0.8,
          opacity: 0.9,
          color: '#ffffff',
          fillOpacity: 0.65
        };
      }

      let fillColor = '#cbd5e1';
      let fillOpacity = 0.72;

      if (this.activeOption === 1) {
        // Option 1: Energy demand (peak_demand_MW)
        const peak = st.peak_demand_MW;
        if (typeof peak === 'number') {
          if (peak < 2000) fillColor = '#dbeafe'; // < 2,000 MW (Light blue)
          else if (peak < 6000) fillColor = '#93c5fd'; // 2,000 – 6,000 MW
          else if (peak < 15000) fillColor = '#3b82f6'; // 6,000 – 15,000 MW
          else if (peak < 25000) fillColor = '#1d4ed8'; // 15,000 – 25,000 MW
          else fillColor = '#1e1b4b'; // > 25,000 MW (Deep midnight navy)
        }
      } else if (this.activeOption === 2) {
        // Option 2: Demand vs Firm Capacity (supply_score 1 to 5)
        const score = st.supply_score;
        if (score === 1) fillColor = '#e0e7ff'; // >= +10% (Low risk - soft periwinkle)
        else if (score === 2) fillColor = '#a5b4fc'; // +3% to +10% (Lavender)
        else if (score === 3) fillColor = '#818cf8'; // -3% to +3% (Medium periwinkle-blue)
        else if (score === 4) fillColor = '#6366f1'; // -10% to -3% (Deep indigo)
        else if (score === 5) fillColor = '#3730a3'; // < -10% (Darkest violet / severe deficit)
      } else if (this.activeOption === 4) {
        // Option 4: DISCOM ratings
        const score = st.discom_score;
        const isVariant = (resolvedState === 'Delhi' || resolvedState === 'Odisha');

        if (isVariant) {
          // Private DISCOM variant: Hatched SVG pattern
          fillColor = 'url(#private-discom-hatch)';
          fillOpacity = 0.95;
        } else if (score === 1) fillColor = '#cffafe'; // Score >= 85 (Grade A+)
        else if (score === 2) fillColor = '#67e8f9'; // 65-85 (Grade A/B)
        else if (score === 3) fillColor = '#06b6d4'; // 50-65 (Grade B/B-)
        else if (score === 4) fillColor = '#0e7490'; // 35-50 (Grade C)
        else if (score === 5) fillColor = '#164e63'; // < 35 (Grade C-/D)
        else {
          // Non-evaluated / No state-owned DISCOM (9 non-DC states)
          fillColor = '#cbd5e1'; // Neutral gray
        }
      }

      return {
        fillColor: fillColor,
        weight: 0.8,
        opacity: 0.9,
        color: '#ffffff',
        fillOpacity: fillOpacity
      };
    },

    // Apply energy styling and hover tooltips to all polygons
    applyEnergyStyle: function () {
      if (!this.districtsLayer) return;
      this.injectHatchPattern();

      const self = this;
      this.districtsLayer.options.style = function (feat) {
        return self.getFeatureStyle(feat);
      };

      this.districtsLayer.eachLayer(layer => {
        const feat = layer.feature;
        const style = this.getFeatureStyle(feat);
        layer.setStyle(style);

        // Update hover tooltip for Energy view
        const tooltipHtml = this.generateTooltipHtml(feat.properties);
        layer.unbindTooltip();
        layer.bindTooltip(tooltipHtml, {
          sticky: true,
          opacity: 0.98,
          className: 'leaflet-custom-tooltip energy-tooltip'
        });
      });
    },

    // Revert to default Groundwater layer styling and tooltips
    revertGroundwaterStyle: function () {
      if (!this.districtsLayer || !window.MapView) return;

      const self = this;
      this.districtsLayer.options.style = function (feat) {
        const props = feat.properties || {};
        const color = props.color || window.MapView.getCategoryColor(props.category);
        return {
          fillColor: color,
          weight: 0.8,
          opacity: 0.9,
          color: '#ffffff',
          fillOpacity: 0.68
        };
      };

      this.districtsLayer.eachLayer(layer => {
        const props = layer.feature && layer.feature.properties || {};
        const color = props.color || window.MapView.getCategoryColor(props.category);

        layer.setStyle({
          fillColor: color,
          weight: 0.8,
          opacity: 0.9,
          color: '#ffffff',
          fillOpacity: 0.68
        });

        // Restore original groundwater tooltip
        const stageStr = props.stage_of_extraction_pct !== null && props.stage_of_extraction_pct !== undefined
          ? `${props.stage_of_extraction_pct}%`
          : 'Hilly / Unassessed (<70%)';

        const hostBadge = props.is_datacenter_host
          ? `<div style="font-size:10px; font-weight:700; color:#2563eb; text-transform:uppercase; margin-top:2px;">Data Centre Host (${props.dc_count} campuses)</div>`
          : '';

        layer.unbindTooltip();
        layer.bindTooltip(`
          <div style="font-family:'Inter', sans-serif;">
            <strong style="font-size:13px; font-family:'Bricolage Grotesque', sans-serif;">${props.district}</strong>
            <div style="font-size:11px; color:#666;">${props.state}</div>
            <div style="margin-top:4px; font-size:11px;">Extraction: <strong>${stageStr}</strong></div>
            <div style="font-size:11px; color:${props.color || '#2b9a66'}; font-weight:600;">${props.category_label || 'Safe'}</div>
            ${hostBadge}
          </div>
        `, { sticky: true, opacity: 0.98, className: 'leaflet-custom-tooltip' });
      });
    },

    // Generate Hover Card HTML for district in Energy Mode
    generateTooltipHtml: function (props) {
      if (!props) return '';
      const rawState = props.state;
      const resolvedState = this.resolveStateName(rawState);
      const districtName = props.district || 'District';
      const st = this.getStateRecord(rawState);

      const isHost = props.is_datacenter_host;
      const dcBadge = isHost
        ? `<div style="font-size:10px; font-weight:700; color:#2563eb; text-transform:uppercase; margin-top:3px;">
             Data Centre Host (${props.dc_count} campuses)
           </div>`
        : '';

      // Special private utility annotation for Mumbai Suburban and Gautam Buddha Nagar
      let localizedPrivateAlert = '';
      if (districtName === 'Mumbai Suburban' || districtName === 'Gautam Buddha Nagar') {
        const utilStr = districtName === 'Mumbai Suburban' ? 'AEML (Score 99.75, Grade A+)' : 'NPCL (Score 96.18, Grade A+)';
        localizedPrivateAlert = `
          <div style="margin-top:6px; padding:5px 7px; background:#eff6ff; border-left:3px solid #2563eb; border-radius:3px; font-size:10.5px; color:#1e40af; line-height:1.35;">
            <strong>District Alert:</strong> Served by private utility <em>${utilStr} [S]</em>. State-level DISCOM score overstates delivery risk here.
          </div>
        `;
      }

      if (!st || EXCLUDED_ENTITIES.includes(resolvedState)) {
        return `
          <div style="font-family:'Inter', sans-serif; min-width:180px;">
            <strong style="font-size:13px; font-family:'Bricolage Grotesque', sans-serif;">${districtName}</strong>
            <div style="font-size:11px; color:#64748b;">${rawState} <span class="state-data-badge">State-level data</span></div>
            <div style="margin-top:6px; font-size:11.5px; color:#64748b; font-style:italic;">
              ${EXCLUDED_ENTITIES.includes(resolvedState) ? 'Territory excluded from comparison [Protocol]' : 'Energy data not available'}
            </div>
            ${dcBadge}
          </div>
        `;
      }

      let contentHtml = '';

      if (this.activeOption === 1) {
        // Option 1: Energy demand (peak_demand_MW)
        const peak = typeof st.peak_demand_MW === 'number' ? st.peak_demand_MW.toLocaleString() : 'N/A';
        const met = typeof st.peak_met_MW === 'number' ? st.peak_met_MW.toLocaleString() : 'N/A';
        const notMet = typeof st.demand_not_met_MW === 'number' ? st.demand_not_met_MW.toLocaleString() : '0';
        const notMetPct = typeof st.demand_not_met_pct === 'number' ? st.demand_not_met_pct.toFixed(2) : '0.00';

        contentHtml = `
          <div style="margin-top:5px; font-size:11px;">
            <div>State Peak Demand: <strong>${peak} MW</strong> [S]</div>
            <div style="color:#64748b; font-size:10px;">(Apr 2025 to Feb 2026, CEA)</div>
            <div style="margin-top:3px;">Peak Met: <strong>${met} MW</strong></div>
            <div style="color:#64748b; font-size:10px;">Deficit: ${notMet} MW (${notMetPct}%)</div>
          </div>
        `;
      } else if (this.activeOption === 2) {
        // Option 2: Demand vs Firm Capacity (headroom_pct & supply_score)
        const firm = typeof st.firm_capacity_MW === 'number' ? st.firm_capacity_MW.toLocaleString() : 'N/A';
        const peak = typeof st.peak_demand_MW === 'number' ? st.peak_demand_MW.toLocaleString() : 'N/A';
        const met = typeof st.peak_met_MW === 'number' ? st.peak_met_MW.toLocaleString() : 'N/A';
        const headroom = typeof st.headroom_pct === 'number' ? (st.headroom_pct > 0 ? `+${st.headroom_pct.toFixed(2)}%` : `${st.headroom_pct.toFixed(2)}%`) : 'N/A';
        const score = st.supply_score !== null ? st.supply_score : 'N/A';
        const notMetPct = typeof st.demand_not_met_pct === 'number' ? `${st.demand_not_met_pct.toFixed(2)}%` : '0.00%';

        // Reference installed capacity
        const totalInst = typeof st.total_installed_capacity_MW === 'number' ? st.total_installed_capacity_MW.toLocaleString() : 'N/A';
        const resInst = typeof st.res_installed_capacity_MW === 'number' ? st.res_installed_capacity_MW.toLocaleString() : 'N/A';

        // Sensitivity max peak for 14 DC states
        let sensitivityHtml = '';
        if (st.data_centre_state === 'Yes' && typeof st.sensitivity_max_peak_MW === 'number') {
          const sensPeak = st.sensitivity_max_peak_MW.toLocaleString();
          const sensHeadroom = typeof st.sensitivity_max_headroom_pct === 'number' ? (st.sensitivity_max_headroom_pct > 0 ? `+${st.sensitivity_max_headroom_pct.toFixed(2)}%` : `${st.sensitivity_max_headroom_pct.toFixed(2)}%`) : 'N/A';
          const sensScore = st.sensitivity_max_supply_score;
          sensitivityHtml = `
            <div style="margin-top:5px; padding-top:4px; border-top:1px dashed #e2e8f0; font-size:10px; color:#475569;">
              <div><strong>Max-Peak Sensitivity:</strong> ${sensScore} of 5 (${sensHeadroom})</div>
              <div style="font-size:9.5px; color:#64748b; font-style:italic;">Peak: ${sensPeak} MW ("if highest peak used instead")</div>
            </div>
          `;
        }

        contentHtml = `
          <div style="margin-top:5px; font-size:11px; line-height:1.4;">
            <div>Supply Score: <strong style="color:#3730a3; font-size:12px;">Band ${score} of 5</strong> <span style="font-size:9.5px; color:#64748b;">[I: our choice]</span></div>
            <div>Firm Headroom: <strong>${headroom}</strong> (over peak)</div>
            <div style="margin-top:2px;">Firm Capacity: <strong>${firm} MW</strong></div>
            <div>Peak Demand: <strong>${peak} MW</strong></div>
            <div>Peak Met (instantaneous): <strong>${met} MW</strong></div>
            <div style="font-size:9.5px; color:#64748b; font-style:italic;">Instantaneous peak power, not energy in MU/GWh [S]</div>
            <div style="margin-top:4px; padding-top:3px; border-top:1px solid #f1f5f9; font-size:10px; color:#64748b;">
              <em>For reference (nameplate, not firm supply):</em><br>
              Total Installed: ${totalInst} MW | RE: ${resInst} MW
            </div>
            ${sensitivityHtml}
          </div>
        `;
      } else if (this.activeOption === 4) {
        // Option 4: DISCOM ratings
        const isVariant = (resolvedState === 'Delhi' || resolvedState === 'Odisha');
        const score = st.discom_score;
        const avgScore = typeof st.avg_discom_score === 'number' ? st.avg_discom_score.toFixed(2) : st.avg_discom_score;
        const discomsEvaluated = st.state_owned_discoms_evaluated || 'None';
        const otherDiscoms = st.other_discoms_and_power_departments || '';

        if (isVariant) {
          const varScore = st.discom_score_variant !== undefined && st.discom_score_variant !== null ? st.discom_score_variant : 'N/A';
          const varGradeScore = st.discom_score_variant_grade_based !== undefined && st.discom_score_variant_grade_based !== null ? st.discom_score_variant_grade_based : 'N/A';
          const isAvgNumeric = typeof st.avg_discom_score === 'number';
          const avgScoreHtml = isAvgNumeric ? `<div style="margin-top:3px;"><strong>Average of private DISCOMs:</strong> ${st.avg_discom_score.toFixed(2)} / 100</div>` : '';

          contentHtml = `
            <div style="margin-top:5px; font-size:11px; line-height:1.4;">
              <div style="color:#0284c7; font-weight:700;">Private-DISCOM Variant</div>
              <div style="font-size:10px; color:#64748b; margin-top:2px;">No state-owned DISCOM operates in this state [PFC 14th]</div>
              <div style="margin-top:4px; font-size:11px;">
                Variant Score: <strong>${varScore}</strong> (score-based) / <strong>${varGradeScore}</strong> (grade-based)
              </div>
              ${avgScoreHtml}
              <div style="font-size:9.5px; color:#475569; margin-top:4px; max-width:240px; word-break:break-word;">
                <em>Private Utilities:</em> ${otherDiscoms}
              </div>
            </div>
          `;
        } else if (score !== 'NOT AVAILABLE' && score !== null && score !== undefined) {
          contentHtml = `
            <div style="margin-top:5px; font-size:11px; line-height:1.4;">
              <div>DISCOM Score: <strong style="color:#0e7490; font-size:12px;">Band ${score} of 5</strong></div>
              <div>State-owned DISCOM Mean: <strong>${avgScore} / 100</strong> [S: PFC 14th]</div>
              <div style="margin-top:3px; font-size:10px; color:#64748b; max-width:230px;">
                <em>Evaluated:</em> ${discomsEvaluated}
              </div>
            </div>
          `;
        } else {
          contentHtml = `
            <div style="margin-top:5px; font-size:11px; color:#64748b; line-height:1.4;">
              <div>DISCOM Rating: <strong>Not Available</strong></div>
              <div style="font-size:10px;">No state-owned DISCOM evaluated in PFC 14th Integrated Rating</div>
            </div>
          `;
        }
      }

      return `
        <div style="font-family:'Inter', sans-serif; min-width:210px; max-width:280px;">
          <div style="display:flex; justify-content:space-between; align-items:baseline;">
            <strong style="font-size:13px; font-family:'Bricolage Grotesque', sans-serif;">${districtName}</strong>
            <span class="state-data-badge">State-level data</span>
          </div>
          <div style="font-size:11px; color:#64748b;">${rawState}</div>
          ${contentHtml}
          ${localizedPrivateAlert}
          ${dcBadge}
        </div>
      `;
    },

    // Render Dynamic Legend for Energy View
    renderEnergyLegend: function () {
      // FIX Issue 1: ensure the right-side container exists (created once, persists)
      let legendContainer = document.getElementById('energy-legend-container');
      if (!legendContainer) {
        legendContainer = document.createElement('div');
        legendContainer.id = 'energy-legend-container';
        // Insert into the map-view section so absolute positioning is relative to the map
        const mapSection = document.getElementById('map-view') ||
                           document.querySelector('.map-section') ||
                           document.querySelector('section.map-view') ||
                           document.body;
        mapSection.appendChild(legendContainer);
      }
      // Hide by default; setMode(true) will show it
      if (!this.isEnergyActive) {
        legendContainer.style.display = 'none';
      }

      let legendCard = document.getElementById('energy-legend-card');
      if (!legendCard) {
        legendCard = document.createElement('div');
        legendCard.id = 'energy-legend-card';
        legendCard.className = 'legend-card energy-legend';
        // Place card inside the right-side container, NOT inside .map-floating-legends
        legendContainer.appendChild(legendCard);
      }

      if (!this.isEnergyActive) {
        legendCard.style.display = 'none';
        return;
      }
      legendCard.style.display = 'block';

      let legendBodyHtml = '';

      if (this.activeOption === 1) {
        // Option 1 Legend: Energy Demand (MW)
        legendBodyHtml = `
          <div class="legend-title">
            <div style="display:flex; align-items:center; gap:6px;">
              <span style="display:inline-block; width:8px; height:8px; border-radius:50%; background:#1d4ed8;"></span>
              <span>Energy Demand (Peak MW)</span>
            </div>
            <span class="state-data-badge">State-level data</span>
          </div>
          <div class="legend-body">
            <div class="legend-subtitle">State peak electrical load, Apr 2025 to Feb 2026 (CEA)</div>
            <p class="legend-caption-text">Instantaneous peak power demand recorded across transmission grids.</p>
            
            <div class="legend-scale-energy">
              <div class="energy-legend-item"><span class="energy-swatch" style="background:#1e1b4b;"></span><span>&gt; 25,000 MW</span></div>
              <div class="energy-legend-item"><span class="energy-swatch" style="background:#1d4ed8;"></span><span>15,000 &ndash; 25,000 MW</span></div>
              <div class="energy-legend-item"><span class="energy-swatch" style="background:#3b82f6;"></span><span>6,000 &ndash; 15,000 MW</span></div>
              <div class="energy-legend-item"><span class="energy-swatch" style="background:#93c5fd;"></span><span>2,000 &ndash; 6,000 MW</span></div>
              <div class="energy-legend-item"><span class="energy-swatch" style="background:#dbeafe;"></span><span>&lt; 2,000 MW</span></div>
              <div class="energy-legend-item"><span class="energy-swatch" style="background:#cbd5e1;"></span><span>No data / Excluded</span></div>
            </div>

            <div class="legend-caveat-note">Display classes only; no values altered [I].</div>
            <div class="legend-source-text">Source: Central Electricity Authority (CEA) Executive Summary, Feb 2026, p. 39 [S].</div>

            <details class="how-to-read-box">
              <summary>How to read this &amp; caveats</summary>
              <div class="how-to-read-content">
                State-level aggregate only. Colors apply uniformly across all districts within each state. Does not represent district-level substations or local feeder headroom.
              </div>
            </details>
            <div class="legend-audit-note" style="margin-top:6px; font-size:9.5px; color:#64748b; border-top:1px dotted #cbd5e1; padding-top:4px;">
              State reconciliation misses: <strong>${this.unmatchedStates.size === 0 ? 'None (0 / 643)' : Array.from(this.unmatchedStates).join(', ')}</strong>
            </div>
          </div>
        `;
      } else if (this.activeOption === 2) {
        // Option 2 Legend: Demand vs Firm Capacity (Headroom)
        legendBodyHtml = `
          <div class="legend-title">
            <div style="display:flex; align-items:center; gap:6px;">
              <span style="display:inline-block; width:8px; height:8px; border-radius:50%; background:#6366f1;"></span>
              <span>Firm Headroom (Supply Score)</span>
            </div>
            <span class="state-data-badge">State-level data</span>
          </div>
          <div class="legend-body">
            <div class="legend-subtitle">Firm capacity minus peak demand as % of peak (CEA Feb 2026)</div>
            <p class="legend-caption-text">Tests if thermal, hydro, and nuclear firm supply can meet peak demand without intermittent renewables.</p>
            
            <div class="legend-scale-energy">
              <div class="energy-legend-item"><span class="energy-swatch" style="background:#e0e7ff;"></span><span>Band 1 (&ge; +10%)</span></div>
              <div class="energy-legend-item"><span class="energy-swatch" style="background:#a5b4fc;"></span><span>Band 2 (+3% to +10%)</span></div>
              <div class="energy-legend-item"><span class="energy-swatch" style="background:#818cf8;"></span><span>Band 3 (&minus;3% to +3%)</span></div>
              <div class="energy-legend-item"><span class="energy-swatch" style="background:#6366f1;"></span><span>Band 4 (&minus;10% to &minus;3%)</span></div>
              <div class="energy-legend-item"><span class="energy-swatch" style="background:#3730a3;"></span><span>Band 5 (&lt; &minus;10%)</span></div>
              <div class="energy-legend-item"><span class="energy-swatch" style="background:#cbd5e1;"></span><span>No data / Excluded</span></div>
            </div>

            <div class="legend-caveat-note">Score bands are researcher-defined [I], not an official standard.</div>
            <div class="legend-source-text">Source: CEA Executive Summary, Feb 2026 (pp. 21-26, 39) [S]. As-of: 28 Feb 2026.</div>

            <details class="how-to-read-box">
              <summary>How to read this &amp; caveats</summary>
              <div class="how-to-read-content">
                Firm capacity excludes wind, solar, and biomass. Peak met is instantaneous peak power (MW), not energy (MU/GWh). For data-centre states, sensitivity scores evaluate headroom if the highest seasonal peak load is used instead.
              </div>
            </details>
            <div class="legend-audit-note" style="margin-top:6px; font-size:9.5px; color:#64748b; border-top:1px dotted #cbd5e1; padding-top:4px;">
              State reconciliation misses: <strong>${this.unmatchedStates.size === 0 ? 'None (0 / 643)' : Array.from(this.unmatchedStates).join(', ')}</strong>
            </div>
          </div>
        `;
      } else if (this.activeOption === 4) {
        // Option 4 Legend: DISCOM Ratings (PFC 14th)
        legendBodyHtml = `
          <div class="legend-title">
            <div style="display:flex; align-items:center; gap:6px;">
              <span style="display:inline-block; width:8px; height:8px; border-radius:50%; background:#06b6d4;"></span>
              <span>DISCOM Delivery Ratings</span>
            </div>
            <span class="state-data-badge">State-level data</span>
          </div>
          <div class="legend-body">
            <div class="legend-subtitle">PFC 14th Integrated Rating of Power Distribution Utilities (FY25)</div>
            <p class="legend-caption-text">Mean financial and operational score of state-owned electricity distribution companies.</p>
            
            <div class="legend-scale-energy">
              <div class="energy-legend-item"><span class="energy-swatch" style="background:#cffafe;"></span><span>Score 1 (&ge; 85)</span></div>
              <div class="energy-legend-item"><span class="energy-swatch" style="background:#67e8f9;"></span><span>Score 2 (65 &ndash; 85)</span></div>
              <div class="energy-legend-item"><span class="energy-swatch" style="background:#06b6d4;"></span><span>Score 3 (50 &ndash; 65)</span></div>
              <div class="energy-legend-item"><span class="energy-swatch" style="background:#0e7490;"></span><span>Score 4 (35 &ndash; 50)</span></div>
              <div class="energy-legend-item"><span class="energy-swatch" style="background:#164e63;"></span><span>Score 5 (&lt; 35)</span></div>
              <div class="energy-legend-item"><span class="energy-swatch swatch-hatched"></span><span>Private-DISCOM variant (not state-owned)</span></div>
              <div class="energy-legend-item"><span class="energy-swatch" style="background:#cbd5e1;"></span><span>No state-owned DISCOM score (9 non-DC states)</span></div>
              <div class="energy-legend-item"><span class="energy-swatch" style="background:#94a3b8;"></span><span>Not applicable / excluded (A&amp;N, Lakshadweep, DVC)</span></div>
            </div>

            <div class="legend-source-text">Source: Power Finance Corporation (PFC) 14th Integrated Rating, FY2024-25 [S].</div>

            <details class="how-to-read-box">
              <summary>How to read this &amp; caveats</summary>
              <div class="how-to-read-content">
                <strong>Private DISCOMs:</strong> Delhi and Odisha have no state-owned DISCOMs; their scores represent private distribution utilities (hatched pattern).<br>
                <strong>Urban District Caveat:</strong> Mumbai Suburban and Gautam Buddha Nagar are served by A+ private utilities (AEML 99.75, NPCL 96.18 [S]); the state-level score overstates delivery risk in these districts.
              </div>
            </details>
            <div class="legend-audit-note" style="margin-top:6px; font-size:9.5px; color:#64748b; border-top:1px dotted #cbd5e1; padding-top:4px;">
              State reconciliation misses: <strong>${this.unmatchedStates.size === 0 ? 'None (0 / 643)' : Array.from(this.unmatchedStates).join(', ')}</strong>
            </div>
          </div>
        `;
      }

      legendCard.innerHTML = legendBodyHtml;
    }
  };

  window.EnergyLayer = EnergyLayer;
})(window);
