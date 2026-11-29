import subprocess
import shutil

with open(r'C:\Users\rajch\Desktop\SEM 7\Dissertation\scratch\log_entry.txt', 'r', encoding='utf-8') as f:
    entry = f.read().strip()

words = entry.split()
print("Word count:", len(words))
has_hidden = any(ord(c) in (0x200b, 0x200c, 0x200d, 0xfeff) for c in entry)
print("Has hidden characters:", has_hidden)
assert len(words) <= 150, "Entry exceeds 150 words"
assert not has_hidden, "Entry contains hidden characters"

doc_id = '1emBefI0ZrpsrQTLw1qyaSh0qKNmhmtIeQieyQDNyIk4'

# For cmd.exe batch wrapper, escape % as %%
text_to_append = f"\n\n{entry}".replace('%', '%%')

gdocs_cmd = shutil.which('gdocs') or 'gdocs.cmd'
cmd = [gdocs_cmd, 'mutate', 'append', doc_id, text_to_append, '--tab', 't.0']

print("Running command...")
res = subprocess.run(cmd, capture_output=True, text=True, shell=True)
print("STDOUT:", res.stdout)
print("STDERR:", res.stderr)
print("Exit code:", res.returncode)

# Now verify by reading back from tab t.0
read_cmd = [gdocs_cmd, 'readonly', 'read-tab', doc_id, 't.0']
read_res = subprocess.run(read_cmd, capture_output=True, text=True, shell=True)
if 'Options 3 & 5 enabled' in read_res.stdout:
    print("\nSUCCESS: Entry found in Google Doc tab t.0!")
    idx = read_res.stdout.find('Options 3 & 5 enabled')
    print("Document excerpt:")
    print(read_res.stdout[idx-20:idx+350])
else:
    print("\nWARNING: Entry not found in Google Doc tab t.0.")
