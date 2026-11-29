import subprocess
import os

with open('scratch/log_entry.txt', 'r', encoding='utf-8') as f:
    entry = f.read().strip()

text_to_append = f"\n\n{entry}"

doc_id = '1emBefI0ZrpsrQTLw1qyaSh0qKNmhmtIeQieyQDNyIk4'
cmd = ['gdocs.cmd', 'mutate', 'append', doc_id, text_to_append, '--tab', 't.0']

res = subprocess.run(cmd, capture_output=True, text=True, shell=True)
print("STDOUT:", res.stdout)
print("STDERR:", res.stderr)
print("Exit code:", res.returncode)
