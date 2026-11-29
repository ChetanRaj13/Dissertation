import subprocess

with open('scratch/log_entry.txt', 'r', encoding='utf-8') as f:
    entry = f.read().strip()

doc_id = '1emBefI0ZrpsrQTLw1qyaSh0qKNmhmtIeQieyQDNyIk4'
cmd = ['gdocs.cmd', 'mutate', 'replace', doc_id, 'Test append', entry]

res = subprocess.run(cmd, capture_output=True, text=True)
print("STDOUT:", res.stdout)
print("STDERR:", res.stderr)
print("Return code:", res.returncode)
