import pandas as pd
import numpy as np

df = pd.read_csv('climate_temp_humidity_districts_v4.csv')

print('=== Option 1: temp_rl50_bayesian_median_C ===')
t = df['temp_rl50_bayesian_median_C']
print(f'Min: {t.min()}, Max: {t.max()}')
# Breaks: <40, 40-42, 42-44, 44-46, >=46
c1 = (t < 40).sum()
c2 = ((t >= 40) & (t < 42)).sum()
c3 = ((t >= 42) & (t < 44)).sum()
c4 = ((t >= 44) & (t < 46)).sum()
c5 = (t >= 46).sum()
print(f'<40: {c1}')
print(f'40-42: {c2}')
print(f'42-44: {c3}')
print(f'44-46: {c4}')
print(f'>=46: {c5}')
print(f'Total: {c1+c2+c3+c4+c5}')

print('\n=== Option 2: wetbulb_rl50_bayesian_median_C ===')
w = df['wetbulb_rl50_bayesian_median_C']
print(f'Min: {w.min()}, Max: {w.max()}')
# Breaks: <26, 26-28, 28-29.5, 29.5-30.5, >=30.5
w1 = (w < 26).sum()
w2 = ((w >= 26) & (w < 28)).sum()
w3 = ((w >= 28) & (w < 29.5)).sum()
w4 = ((w >= 29.5) & (w < 30.5)).sum()
w5 = (w >= 30.5).sum()
print(f'<26: {w1}')
print(f'26-28: {w2}')
print(f'28-29.5: {w3}')
print(f'29.5-30.5: {w4}')
print(f'>=30.5: {w5}')
print(f'Total: {w1+w2+w3+w4+w5}')

print('\n=== Option 3: mean_days_ge_40C_1991_2020 ===')
d = df['mean_days_ge_40C_1991_2020']
print(f'Min: {d.min()}, Max: {d.max()}')
# Breaks: 0, 0.1-5, 5-10, 10-20, >=20
d1 = (d == 0).sum()
d2 = ((d > 0) & (d < 5)).sum() # or <=5
d2_le = ((d > 0) & (d <= 5)).sum()
d3 = ((d > 5) & (d <= 10)).sum()
d4 = ((d > 10) & (d <= 20)).sum()
d5 = (d > 20).sum()
print(f'0: {d1}')
print(f'0.1-5: {d2_le}')
print(f'5-10: {d3}')
print(f'10-20: {d4}')
print(f'>=20: {d5}')
print(f'Total: {d1+d2_le+d3+d4+d5}')
