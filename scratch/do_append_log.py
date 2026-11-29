import json
import subprocess
import os

entry_text = (
    "[2026-11-29 | Chat: Option 5 formatting & subnav verification | Workstreams 4, 8] "
    "Done: verified 0 diffs across all 58 columns between v3 CSV and regenerated energy_states.json / data_bundle.js [S]; "
    "updated Option 5 tooltip formatting in energy.js to display sub-1% loads with 3 decimals as stored (Gujarat IT 0.035%), "
    "never showing 0.00% when planned MW > 0 [I]; "
    "verified subnav at 1366 px and 1024 px widths with horizontal scroll [I]; "
    "extracted deleted pre-existing lines in style.css and energy.js [S]. | "
    "Files created/changed: DASHBOARD/energy.js. | "
    "Numbers changed: 0 database values altered [S]; tooltip shows 3 decimals below 1% "
    "(Gujarat IT 0.035%, Delhi IT 0.120%, Bihar IT 0.135%, UP Net 0.229%, MP Net 0.402%, MH Net 0.650%) [I]. | "
    "Decisions and why: formatted sub-1% loads to 3 decimals to avoid false 0.00% display on active DC sites [I]. | "
    "Conflicts touched: none. | "
    "Open issues / next step: none."
)

words = entry_text.strip().split()
print("Word count:", len(words))
assert len(words) <= 150, f"Word count {len(words)} exceeds 150!"

bad_chars = [c for c in entry_text if ord(c) in (0x200B, 0x200C, 0x200D, 0xFEFF)]
assert len(bad_chars) == 0, f"Found {len(bad_chars)} zero-width characters!"

doc_id = "1emBefI0ZrpsrQTLw1qyaSh0qKNmhmtIeQieyQDNyIk4"
batch_ops_path = r"C:\Users\rajch\Desktop\SEM 7\Dissertation\scratch\batch_ops.json"

ops = [
    {
        "op": "append",
        "text": f"\n\n{entry_text}"
    }
]

with open(batch_ops_path, "w", encoding="utf-8") as f:
    json.dump(ops, f, indent=2)

print("Saved batch_ops.json")

# Execute gdocs mutate batch
cmd = [
    r"C:\Users\rajch\.gemini\bin\agy.exe",
    "plugin-cli",
    "gdocs",
    "mutate",
    "batch",
    doc_id,
    "-f",
    batch_ops_path,
    "--tab",
    "t.0"
]

res = subprocess.run(cmd, capture_output=True, text=True)
print("MUTATE STDOUT:", res.stdout)
print("MUTATE STDERR:", res.stderr)
print("MUTATE EXIT:", res.returncode)
assert res.returncode == 0, "Mutate failed!"

# Also mirror to scratch/shared_doc.md
shared_md_path = r"C:\Users\rajch\Desktop\SEM 7\Dissertation\scratch\shared_doc.md"
with open(shared_md_path, "a", encoding="utf-8") as f:
    f.write(f"\n\n{entry_text}\n")
print("Mirrored to scratch/shared_doc.md")

# Read back from Google Doc to confirm completeness
dump_cmd = [
    r"C:\Users\rajch\.gemini\bin\agy.exe",
    "plugin-cli",
    "gdocs",
    "readonly",
    "dump-body",
    doc_id,
    "--tab",
    "t.0"
]
res_dump = subprocess.run(dump_cmd, capture_output=True, text=True)
doc_data = json.loads(res_dump.stdout)

# Find the last paragraphs
all_text = []
for item in doc_data.get("content", []):
    para = item.get("paragraph")
    if para:
        for elem in para.get("elements", []):
            tr = elem.get("textRun")
            if tr and "content" in tr:
                all_text.append(tr["content"])

full_doc_str = "".join(all_text)
print("\n--- LAST 500 CHARACTERS OF GOOGLE DOC ---")
print(full_doc_str[-500:])

assert entry_text in full_doc_str, "Verification failed: entry_text not found in Google Doc!"
print("\nVERIFICATION SUCCESS: Appended entry is present and complete verbatim in Google Doc tab t.0!")
