import json
import subprocess
import os

entry_text = (
    "[2026-11-29 | Chat: Subnav two-row layout & style revert | Workstreams 4, 8] "
    "Done: shortened Option 3 and Option 5 labels and moved IT/Facility basis toggles to their own row directly under subnav, "
    "fully visible without scrolling at 1366 px and 1024 px [I]; "
    "reverted 7 pre-existing style.css edits (overflow, left, background, drop-shadow, both z-indexes) retaining only mobile relative positioning [S]; "
    "verified default Groundwater view (118 markers, 8 OE host districts) matches committed baseline [S]; "
    "confirmed Urban District Caveat intact in DISCOM legend [S]; "
    "all six acceptance checks PASS [S]. | "
    "Files created/changed: DASHBOARD/index.html, DASHBOARD/style.css. | "
    "Numbers changed: 0 database values altered [S]. | "
    "Decisions and why: stacked basis toggles under subnav to prevent off-screen overflow [I]. | "
    "Conflicts touched: none. | "
    "Open issues / next step: Safe band wording, nested sub-phase names, Odisha IT-basis record."
)

words = entry_text.strip().split()
print("Word count:", len(words))
assert len(words) <= 150, f"Word count {len(words)} exceeds 150!"

bad_chars = [c for c in entry_text if ord(c) in (0x200B, 0x200C, 0x200D, 0xFEFF)]
assert len(bad_chars) == 0, f"Found {len(bad_chars)} zero-width characters!"

doc_id = "1emBefI0ZrpsrQTLw1qyaSh0qKNmhmtIeQieyQDNyIk4"
batch_ops_path = r"C:\Users\rajch\Desktop\SEM 7\Dissertation\scratch\batch_ops2.json"

ops = [
    {
        "op": "append",
        "text": f"\n\n{entry_text}"
    }
]

with open(batch_ops_path, "w", encoding="utf-8") as f:
    json.dump(ops, f, indent=2)

print("Saved batch_ops2.json")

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
