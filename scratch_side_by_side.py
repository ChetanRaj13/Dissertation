import csv, json

csv_path = r'c:\Users\rajch\Desktop\SEM 7\Dissertation\energy_scores_all_states_v2.csv'
json_path = r'c:\Users\rajch\Desktop\SEM 7\Dissertation\DASHBOARD\energy_states.json'

with open(csv_path, 'r', encoding='utf-8') as f:
    csv_rows = {r['state']: r for r in csv.DictReader(f)}

with open(json_path, 'r', encoding='utf-8') as f:
    json_data = json.load(f)['states']

for st in ['Maharashtra', 'Delhi']:
    print(f'============================== {st} ==============================')
    cr = csv_rows[st]
    jr = json_data[st]
    header = f'{"Field / Column":<38} | {"CSV Value":<32} | {"JSON Value":<32}'
    print(header)
    print('-' * len(header))
    for k in cr:
        cv = str(cr[k])
        jv = str(jr.get(k))
        if len(cv) > 30: cv = cv[:27] + '...'
        if len(jv) > 30: jv = jv[:27] + '...'
        print(f'{k:<38} | {cv:<32} | {jv:<32}')
