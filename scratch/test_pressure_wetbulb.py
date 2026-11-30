import numpy as np
from scipy.optimize import brentq

def stull_wetbulb(temp_c, rh_pct):
    T = np.asarray(temp_c, dtype=float)
    RH = np.asarray(rh_pct, dtype=float)
    tw = (T * np.arctan(0.151977 * np.sqrt(RH + 8.313659)) +
          np.arctan(T + RH) -
          np.arctan(RH - 1.676331) +
          0.00391838 * (RH ** 1.5) * np.arctan(0.023101 * RH) -
          4.686035)
    return tw

def sat_vap_pres(T_c):
    # Magnus-Tetens / Bolton (1980) in hPa
    return 6.112 * np.exp((17.67 * T_c) / (T_c + 243.5))

def pressure_wetbulb_single(T_c, RH_pct, P_hPa):
    """
    Computes wet-bulb temperature by inverting the psychrometric equation
    at ambient station pressure P_hPa.
    """
    if RH_pct >= 99.9:
        return T_c
    e = (RH_pct / 100.0) * sat_vap_pres(T_c)
    
    # Psychrometric formula: e = e_s(Tw) - A * P * (T - Tw) * (1 + 0.00115*Tw)
    # A = 0.000660 degC^-1 (WMO ventilated psychrometer coefficient)
    def obj(Tw):
        es_tw = sat_vap_pres(Tw)
        gamma = 0.000660 * (1.0 + 0.00115 * Tw) * P_hPa
        return es_tw - gamma * (T_c - Tw) - e

    # Tw is between dewpoint and T_c
    # Dewpoint approximation
    alpha = (17.67 * T_c) / (T_c + 243.5) + np.log(max(RH_pct, 1.0) / 100.0)
    T_dew = (243.5 * alpha) / (17.67 - alpha)
    low = min(T_dew - 2.0, -20.0)
    high = T_c + 0.5
    try:
        tw = brentq(obj, low, high)
        return tw
    except Exception:
        # Fallback to Stull if root finding fails
        return float(stull_wetbulb(T_c, RH_pct))

def get_station_pressure(elev_m):
    return 1013.25 * ((1.0 - 2.25577e-5 * elev_m) ** 5.25588)

# Test with typical extreme hot-humid and hot-dry conditions
print("Elevations and Station Pressures:")
for d, elev in [('Bengaluru Rural', 887.0), ('Bengaluru Urban', 889.0), ('Pune', 568.0), ('Ranga Reddy', 566.0), ('Indore', 567.0)]:
    p = get_station_pressure(elev)
    print(f" {d}: elev={elev}m, P={p:.2f} hPa")

print("\nComparison at 35°C, 40% RH:")
for d, elev in [('Sea level', 0.0), ('Bengaluru Urban', 889.0), ('Pune', 568.0)]:
    p = get_station_pressure(elev)
    tw_p = pressure_wetbulb_single(35.0, 40.0, p)
    tw_stull = stull_wetbulb(35.0, 40.0)
    print(f" {d} (P={p:.1f} hPa): Tw_pressure={tw_p:.2f}°C, Stull={tw_stull:.2f}°C, diff={tw_p - tw_stull:+.2f}°C")

print("\nComparison at 40°C, 30% RH:")
for d, elev in [('Sea level', 0.0), ('Bengaluru Urban', 889.0), ('Pune', 568.0)]:
    p = get_station_pressure(elev)
    tw_p = pressure_wetbulb_single(40.0, 30.0, p)
    tw_stull = stull_wetbulb(40.0, 30.0)
    print(f" {d} (P={p:.1f} hPa): Tw_pressure={tw_p:.2f}°C, Stull={tw_stull:.2f}°C, diff={tw_p - tw_stull:+.2f}°C")
