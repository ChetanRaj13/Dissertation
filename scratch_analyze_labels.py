import re

with open(r'c:\Users\rajch\Desktop\SEM 7\Dissertation\DASHBOARD\energy.js', 'r', encoding='utf-8') as f:
    text = f.read()

# Let's extract strings in renderDistrictTooltip, renderEnergyLegend, setSubOption, init, etc.
print('--- String analysis in energy.js ---')

# Find legend and tooltip text blocks
lines = text.splitlines()
for idx, line in enumerate(lines):
    if any(k in line for k in ['deficit', 'headroom', 'Score', 'Grade', 'Band', 'B-rated', 'Low risk', 'Balanced', 'Moderate', 'Severe', 'NPCL', 'AEML', 'our choice', 'State-level data']):
        print(f'{idx+1}: {line.strip()}')
