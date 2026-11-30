import json

with open(r'C:\Users\rajch\Desktop\SEM 7\Dissertation\DASHBOARD\climate_districts.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

districts = data['districts']

def generate_card(d_key, opt):
    rec = districts.get(d_key)
    if not rec:
        return "<div class='tooltip-title'>Not assessed (outside hosting districts)</div>"
        
    dist = rec['district']
    state = rec['state']
    
    # 1. Option value
    if opt == 1:
        opt_title = "Temperature 50-Year Extreme"
        val = rec['temp_rl50_bayesian_median_C']
        p05 = rec['temp_rl50_bayesian_p05_C']
        p95 = rec['temp_rl50_bayesian_p95_C']
        width = rec['temp_rl50_bayesian_width_C']
        unit = "°C"
        main_val_str = f"{val:.2f} [{p05:.2f}, {p95:.2f}] {unit} (width: {width:.2f} {unit})"
    elif opt == 2:
        opt_title = "Wet-bulb 50-Year Extreme"
        val = rec['wetbulb_rl50_bayesian_median_C']
        p05 = rec['wetbulb_rl50_bayesian_p05_C']
        p95 = rec['wetbulb_rl50_bayesian_p95_C']
        width = rec['wetbulb_rl50_bayesian_width_C']
        unit = "°C"
        main_val_str = f"{val:.2f} [{p05:.2f}, {p95:.2f}] {unit} (width: {width:.2f} {unit})"
    elif opt == 3:
        opt_title = "Days at or above 40 °C (1991–2020 mean)"
        val = rec['mean_days_ge_40C_1991_2020']
        main_val_str = f"{val:.1f} days/year"
        
    lines = []
    lines.append(f"<strong>{dist}, {state}</strong>")
    lines.append(f"<div><strong>{opt_title}:</strong> {main_val_str}</div>")
    
    # Options 1 and 2 details
    if opt in [1, 2]:
        ann_max = rec['mean_annual_max_temp_1991_2020_C'] if opt == 1 else rec['mean_annual_max_wetbulb_1991_2020_C']
        var_name = "Tmax" if opt == 1 else "Tw"
        lines.append(f"<div>Mean Annual Max (1991–2020): {ann_max:.2f} °C</div>")
        
        tr = rec['temp_trend_degC_per_decade'] if opt == 1 else rec['wetbulb_trend_degC_per_decade']
        tr_p05 = rec['temp_trend_p05'] if opt == 1 else rec['wetbulb_trend_p05']
        tr_p95 = rec['temp_trend_p95'] if opt == 1 else rec['wetbulb_trend_p95']
        lines.append(f"<div>Trend: +{tr:.2f} °C/decade [{tr_p05:.2f}, {tr_p95:.2f}]</div>")
        
        d40 = rec['mean_days_ge_40C_1991_2020']
        lines.append(f"<div>Mean Days &ge; 40 °C: {d40:.1f} days/yr</div>")
        
    # Psychrometric elevation adjustment for >500m
    if rec.get('elevation_flag_ge_500m'):
        p_adj = rec['mean_annual_max_wetbulb_pressure_adj_C']
        p_diff = rec['pressure_wetbulb_diff_C']
        elev = rec['grid_elevation_m']
        lines.append(f"<div style='color:#0369a1;'>Elevated cell ({elev} m): Pressure-adjusted wet-bulb {p_adj:.2f} °C (+{p_diff:.2f} °C vs sea-level)</div>")
        
    # Fit line
    fit_st = rec['fit_status']
    rhat = rec['bayesian_rhat_max']
    ess = rec['bayesian_ess_eff']
    qq = rec['wetbulb_qq_corr']
    if fit_st == 'CONVERGED':
        lines.append(f"<div style='color:#16a34a;'>Fit: CONVERGED (R-hat {rhat:.4f}, ESS {ess:,})</div>")
    elif fit_st == 'MARGINAL':
        lines.append(f"<div style='color:#d97706;'>Fit Caveat: R-hat {rhat:.4f} is just above the 1.01 target, treat intervals as approximate (ESS {ess:,})</div>")
    elif fit_st == 'CONVERGED_POOR_FIT':
        lines.append(f"<div style='color:#d97706;'>Fit Caveat: wet-bulb distribution fit is weaker (QQ {qq:.4f}), treat as less reliable (R-hat {rhat:.4f}, ESS {ess:,})</div>")
        
    # Cross-check line
    imd_med = rec.get('imd_fallback_50yr_tmax_bayesian_median_C')
    imd_p05 = rec.get('imd_fallback_50yr_tmax_bayesian_p05_C')
    imd_p95 = rec.get('imd_fallback_50yr_tmax_bayesian_p95_C')
    imd_lbl = rec.get('imd_fallback_label', '~100 km cell, temperature only, coarse')
    if imd_med is not None:
        lines.append(f"<div>Cross-check: IMD 1° gridded max temp 50-yr {imd_med:.2f} [{imd_p05:.2f}, {imd_p95:.2f}] °C ({imd_lbl})</div>")
        
    # Coastal cell notes
    if dist == 'Mumbai Suburban':
        lines.append("<div style='font-style:italic; color:#0369a1;'>Coastal cell with 13.7% water; ERA5 daily maximum temperature runs below NASA MERRA-2 there, so this value is likely an underestimate for inland parts.</div>")
    elif dist == 'Anakapalli':
        lines.append("<div style='font-style:italic; color:#0369a1;'>Coastal cell with 5.8% water (land fraction 94.2%); maritime boundary layer influences grid cell.</div>")
        
    return "\n".join(lines)

print("=== Sample Card: Mumbai Suburban (Opt 1) ===")
print(generate_card("Mumbai Suburban, Maharashtra", 1))

print("\n=== Sample Card: Raipur (Opt 1, Marginal fit) ===")
print(generate_card("Raipur, Chhattisgarh", 1))

print("\n=== Sample Card: Ranga Reddy (Opt 2, Poor QQ fit, Elevated) ===")
print(generate_card("Ranga Reddy, Telangana", 2))

print("\n=== Sample Card: Anakapalli (Opt 3, Coastal cell) ===")
print(generate_card("Anakapalli, Andhra Pradesh", 3))
