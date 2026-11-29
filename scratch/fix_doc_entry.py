import subprocess
import json

doc_id = '1emBefI0ZrpsrQTLw1qyaSh0qKNmhmtIeQieyQDNyIk4'

# Read current body to find exact old text
out = subprocess.check_output(['gdocs.cmd', 'readonly', 'dump-body', doc_id], shell=True, encoding='utf-8')
data = json.loads(out)
content = data.get('content', [])
current_entry_text = content[-2]['paragraph']['elements'][0]['textRun']['content'].strip()

print("Current entry text in doc:")
print(current_entry_text)

# Read intended entry text
with open('scratch/log_entry.txt', 'r', encoding='utf-8') as f:
    intended_entry = f.read().strip()

print("\nIntended entry text (len %d words):" % len(intended_entry.split()))
print(intended_entry)

# Escape % as %% for cmd batch script argument
intended_entry_cmd = intended_entry.replace('%', '%%')

cmd = ['gdocs.cmd', 'mutate', 'replace', doc_id, current_entry_text, intended_entry_cmd]
res = subprocess.run(cmd, capture_output=True, text=True, shell=True)
print("\nSTDOUT:", res.stdout)
print("STDERR:", res.stderr)
print("Return code:", res.returncode)
