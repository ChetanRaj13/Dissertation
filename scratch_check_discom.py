import csv, json

csv_path = r'c:\Users\rajch\Desktop\SEM 7\Dissertation\energy_scores_all_states_v2.csv'
with open(csv_path, 'r', encoding='utf-8') as f:
    rows = {r['state']: r for r in csv.DictReader(f)}

for st in ['Delhi', 'Odisha']:
    r = rows[st]
    print(f'=== {st} in CSV ===')
    for k in ['state', 'avg_discom_score', 'discom_score', 'discom_score_variant', 'discom_score_grade_based', 'discom_score_variant_grade_based', 'delivery_score', 'delivery_score_variant', 'delivery_score_variant_grade_based', 'state_owned_discoms_evaluated', 'other_discoms_and_power_departments']:
        print(f'  {k}: "{r.get(k)}"')
