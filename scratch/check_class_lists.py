import pandas as pd

df = pd.read_csv('climate_temp_humidity_districts_v4.csv')

def classify_opt1(v):
    if v <= 40.0: return '< 40.0 °C'
    elif v <= 42.0: return '40.0 – 42.0 °C'
    elif v <= 44.0: return '42.0 – 44.0 °C'
    elif v <= 46.0: return '44.0 – 46.0 °C'
    else: return '≥ 46.0 °C'

def classify_opt2(v):
    if v <= 26.0: return '< 26.0 °C'
    elif v <= 28.0: return '26.0 – 28.0 °C'
    elif v <= 29.5: return '28.0 – 29.5 °C'
    elif v <= 30.5: return '29.5 – 30.5 °C'
    else: return '≥ 30.5 °C'

def classify_opt3(v):
    if v <= 0.0: return '0.0 days/year'
    elif v <= 5.0: return '0.1 – 5.0 days/year'
    elif v <= 10.0: return '5.0 – 10.0 days/year (empty)'
    elif v <= 20.0: return '10.0 – 20.0 days/year'
    else: return '≥ 20.0 days/year'

order_opt1 = ['< 40.0 °C', '40.0 – 42.0 °C', '42.0 – 44.0 °C', '44.0 – 46.0 °C', '≥ 46.0 °C']
order_opt2 = ['< 26.0 °C', '26.0 – 28.0 °C', '28.0 – 29.5 °C', '29.5 – 30.5 °C', '≥ 30.5 °C']
order_opt3 = ['0.0 days/year', '0.1 – 5.0 days/year', '5.0 – 10.0 days/year (empty)', '10.0 – 20.0 days/year', '≥ 20.0 days/year']

for opt_num, name, col, classifier, order in [
    (1, 'Option 1: Temperature 50-year extreme (°C)', 'temp_rl50_bayesian_median_C', classify_opt1, order_opt1),
    (2, 'Option 2: Wet-bulb 50-year extreme (°C)', 'wetbulb_rl50_bayesian_median_C', classify_opt2, order_opt2),
    (3, 'Option 3: Days >= 40 °C (1991-2020 mean)', 'mean_days_ge_40C_1991_2020', classify_opt3, order_opt3)
]:
    print('=== ' + name + ' ===')
    min_val = df[col].min()
    max_val = df[col].max()
    max_row = df.loc[df[col].idxmax()]
    min_row = df.loc[df[col].idxmin()]
    print(f"Min: {min_val} ({min_row['district']})")
    print(f"Max: {max_val} ({max_row['district']})")
    
    classes = {k: [] for k in order}
    for _, r in df.iterrows():
        c = classifier(r[col])
        classes[c].append((r['district'], r[col]))
    
    for c_label in order:
        d_list = classes[c_label]
        sorted_d = sorted(d_list, key=lambda x: x[0])
        names = [f"{x[0]}" for x in sorted_d]
        print(f"  Class [{c_label}] ({len(sorted_d)}): " + (', '.join(names) if names else "NONE (EMPTY)"))
