import json

def main():
    with open('DASHBOARD/energy_states.json', encoding='utf-8') as f:
        data = json.load(f)
    states = data.get('states', data)

    expected = {
        'Andhra Pradesh': 1,
        'Maharashtra': 2,
        'Tamil Nadu': 2,
        'Gujarat': 3,
        'Uttar Pradesh': 3,
        'Madhya Pradesh': 4,
        'Telangana': 4,
        'Karnataka': 5,
        'West Bengal': 5,
        'Bihar': 4,
        'Chhattisgarh': 1,
        'Delhi': 5,
        'Haryana': 5,
        'Odisha': 1
    }

    mismatches = []
    for st, exp in expected.items():
        rec = states.get(st)
        if not rec:
            mismatches.append(f"{st}: Missing")
        elif rec.get('supply_score') != exp:
            mismatches.append(f"{st}: Got {rec.get('supply_score')}, Expected {exp}")
        else:
            print(f"PASS: {st} -> supply_score = {rec.get('supply_score')}")

    if mismatches:
        print("FAIL:", mismatches)
    else:
        print("SUCCESS: All 14 DC state supply scores match DATA HANDOFF Section C exactly!")

if __name__ == '__main__':
    main()
