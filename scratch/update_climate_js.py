import re

climate_js_path = r'C:\Users\rajch\Desktop\SEM 7\Dissertation\DASHBOARD\climate.js'
with open(climate_js_path, 'r', encoding='utf-8') as f:
    code = f.read()

inspect_district_method = """
    // Inspect District in side drawer for Climate Mode
    inspectDistrict: function (props) {
      const panel = document.getElementById('map-inspector');
      const title = document.getElementById('inspector-title');
      const subtitle = document.getElementById('inspector-subtitle');
      const content = document.getElementById('inspector-content');

      if (!panel || !title || !content) return;

      const records = this.getDistrictRecords(props.district, props.state);

      if (records.length === 0) {
        title.textContent = props.district;
        subtitle.textContent = `${props.state} · Outside Hosting Districts`;
        content.innerHTML = `
          <div style="background:var(--surface-bone); padding:16px; border-radius:var(--radius-md); font-size:12.5px; color:#475569; margin-top:12px;">
            <strong>Climate not assessed for this district</strong>
            <p style="margin:8px 0 0 0; font-size:11.5px; color:#64748b; line-height:1.4;">
              Detailed non-stationary GEV extreme value modeling (~10 km ERA5-Land reanalysis) was compiled specifically for the 29 data-centre hosting districts.
            </p>
          </div>
        `;
        panel.classList.add('open');
        return;
      }

      title.textContent = props.district;
      subtitle.textContent = `${props.state} · Regional Climate Context (~10 km Grid)`;

      const sectionsHtml = records.map(rec => {
        const dist = rec.district;
        const state = rec.state;
        const tMed = rec.temp_rl50_bayesian_median_C;
        const tP05 = rec.temp_rl50_bayesian_p05_C;
        const tP95 = rec.temp_rl50_bayesian_p95_C;
        const tW = rec.temp_rl50_bayesian_width_C;

        const wMed = rec.wetbulb_rl50_bayesian_median_C;
        const wP05 = rec.wetbulb_rl50_bayesian_p05_C;
        const wP95 = rec.wetbulb_rl50_bayesian_p95_C;
        const wW = rec.wetbulb_rl50_bayesian_width_C;

        const d40 = rec.mean_days_ge_40C_1991_2020;
        const tAnn = rec.mean_annual_max_temp_1991_2020_C;
        const wAnn = rec.mean_annual_max_wetbulb_1991_2020_C;

        const tTrend = rec.temp_trend_degC_per_decade;
        const tTrP05 = rec.temp_trend_p05;
        const tTrP95 = rec.temp_trend_p95;

        const wTrend = rec.wetbulb_trend_degC_per_decade;
        const wTrP05 = rec.wetbulb_trend_p05;
        const wTrP95 = rec.wetbulb_trend_p95;

        const rhat = rec.bayesian_rhat_max;
        const ess = rec.bayesian_ess_eff;
        const qq = rec.wetbulb_qq_corr;

        let fitHtml = '';
        if (rec.fit_status === 'CONVERGED') {
          fitHtml = `<span style="color:#16a34a; font-weight:700;">● CONVERGED</span> (R-hat ${rhat.toFixed(4)}, ESS ${Math.round(ess).toLocaleString()})`;
        } else if (rec.fit_status === 'MARGINAL') {
          fitHtml = `<span style="color:#b45309; font-weight:700;">⚠ MARGINAL:</span> R-hat ${rhat.toFixed(4)} is just above the 1.01 target, treat intervals as approximate (ESS ${Math.round(ess).toLocaleString()})`;
        } else if (rec.fit_status === 'CONVERGED_POOR_FIT') {
          fitHtml = `<span style="color:#b45309; font-weight:700;">⚠ CONVERGED (POOR FIT):</span> wet-bulb distribution fit is weaker (QQ ${qq.toFixed(4)}), treat as less reliable`;
        }

        let elevHtml = '';
        if (rec.elevation_flag_ge_500m === 'YES' || rec.elevation_flag_ge_500m === true) {
          const pAdj = rec.mean_annual_max_wetbulb_pressure_adj_C;
          const pDiff = rec.pressure_wetbulb_diff_C;
          const elev = rec.grid_elevation_m;
          elevHtml = `
            <div style="background:#f0f9ff; border:1px solid #bae6fd; border-radius:6px; padding:10px; margin-top:10px; font-size:11.5px; color:#0369a1;">
              <strong>Elevated Terrain (${elev} m elevation):</strong><br>
              Pressure-adjusted wet-bulb: <strong>${pAdj.toFixed(2)} °C</strong> (${pDiff >= 0 ? '+' : ''}${pDiff.toFixed(2)} °C adjustment vs sea-level Stull formula). Reduced atmospheric pressure at elevation raises psychrometric wet-bulb temperature.
            </div>
          `;
        }

        let coastalHtml = '';
        if (dist === 'Mumbai Suburban') {
          coastalHtml = `
            <div style="background:#f0fdf4; border:1px solid #bbf7d0; border-radius:6px; padding:10px; margin-top:10px; font-size:11.5px; color:#15803d; font-style:italic;">
              <strong>Coastal Boundary Caveat:</strong> Coastal cell with 13.7% water; ERA5 daily maximum temperature runs below NASA MERRA-2 there, so this value is likely an underestimate for inland parts.
            </div>
          `;
        } else if (dist === 'Anakapalli') {
          coastalHtml = `
            <div style="background:#f0fdf4; border:1px solid #bbf7d0; border-radius:6px; padding:10px; margin-top:10px; font-size:11.5px; color:#15803d; font-style:italic;">
              <strong>Coastal Boundary Caveat:</strong> Coastal cell with 5.8% water (land fraction 94.2%); maritime boundary layer influences grid cell.
            </div>
          `;
        }

        let crossCheckHtml = '';
        if (rec.imd_fallback_50yr_tmax_bayesian_median_C !== null && rec.imd_fallback_50yr_tmax_bayesian_median_C !== undefined) {
          crossCheckHtml = `
            <div style="font-size:11px; color:#475569; margin-top:8px;">
              <strong>IMD 1° Gridded Cross-Check:</strong> 50-year max temp: <strong>${rec.imd_fallback_50yr_tmax_bayesian_median_C.toFixed(2)} [${rec.imd_fallback_50yr_tmax_bayesian_p05_C.toFixed(2)}, ${rec.imd_fallback_50yr_tmax_bayesian_p95_C.toFixed(2)}] °C</strong> (~100 km cell, temperature only, coarse).
            </div>
          `;
        }

        return `
          <div style="margin-bottom:18px;">
            <div style="display:flex; justify-content:space-between; align-items:baseline; margin-bottom:8px;">
              <h4 style="margin:0; font-size:14px; font-family:'Bricolage Grotesque', sans-serif; color:#0f172a;">${dist}</h4>
              <span style="font-size:11px; font-family:var(--font-mono); color:#64748b;">${rec.coord_basis}</span>
            </div>

            <div class="inspector-stat-grid" style="grid-template-columns:repeat(2, 1fr); gap:8px;">
              <div class="inspector-stat-box" style="border-left:3px solid #ea580c;">
                <div class="inspector-stat-label">50-YR EXTREME TEMP</div>
                <div class="inspector-stat-value" style="font-size:16px; color:#9a3412;">${tMed.toFixed(2)} °C</div>
                <div style="font-size:10px; color:#64748b;">90% CI: [${tP05.toFixed(2)}, ${tP95.toFixed(2)}]</div>
              </div>
              <div class="inspector-stat-box" style="border-left:3px solid #0f766e;">
                <div class="inspector-stat-label">50-YR EXTREME WET-BULB</div>
                <div class="inspector-stat-value" style="font-size:16px; color:#0f766e;">${wMed.toFixed(2)} °C</div>
                <div style="font-size:10px; color:#64748b;">90% CI: [${wP05.toFixed(2)}, ${wP95.toFixed(2)}]</div>
              </div>
              <div class="inspector-stat-box">
                <div class="inspector-stat-label">DAYS ≥ 40 °C (MEAN)</div>
                <div class="inspector-stat-value" style="font-size:15px; color:#854d0e;">${d40.toFixed(1)} <span style="font-size:11px;">days/yr</span></div>
              </div>
              <div class="inspector-stat-box">
                <div class="inspector-stat-label">MEAN ANNUAL MAX</div>
                <div class="inspector-stat-value" style="font-size:14px; color:#334155;">${tAnn.toFixed(1)}° / ${wAnn.toFixed(1)}° <span style="font-size:10px;">(Tw)</span></div>
              </div>
            </div>

            <div style="background:var(--surface-bone); padding:12px; border-radius:var(--radius-md); font-size:11.5px; color:#334155; margin-top:10px; line-height:1.45;">
              <div><strong>Decadal Trends:</strong> Temp: <strong>${tTrend >= 0 ? '+' : ''}${tTrend.toFixed(2)} °C/dec</strong> [${tTrP05.toFixed(2)}, ${tTrP95.toFixed(2)}] · Wet-Bulb: <strong>${wTrend >= 0 ? '+' : ''}${wTrend.toFixed(2)} °C/dec</strong> [${wTrP05.toFixed(2)}, ${wTrP95.toFixed(2)}]</div>
              <div style="margin-top:6px;"><strong>MCMC Fit Diagnostics:</strong> ${fitHtml}</div>
              ${crossCheckHtml}
            </div>

            ${elevHtml}
            ${coastalHtml}
          </div>
        `;
      }).join('<div style="border-top:1px solid #e2e8f0; margin:16px 0;"></div>');

      content.innerHTML = sectionsHtml;
      panel.classList.add('open');
    },
"""

# Insert before updateFooterAttribution
pos = code.find('updateFooterAttribution: function')
assert pos != -1, "updateFooterAttribution not found"
code = code[:pos] + inspect_district_method.strip() + ",\n\n    " + code[pos:]

with open(climate_js_path, 'w', encoding='utf-8') as f:
    f.write(code)

print("Added inspectDistrict to climate.js")
