"""
Run all STRAP batch exports from WSL.
Calls stbatch.exe via cmd.exe interop, then parses the CSV outputs.

Usage:  python3 run_all.py
"""

import subprocess
import os
import sys
import csv
import glob

STRAP_EXE  = r"D:\strap_trial\stbatch.exe"
SCRIPTS    = r"D:\Users\mario\Desktop\claude\Aya_Strap\work\strap_scripts\v2"
EXPORT_DIR = "/mnt/d/Users/mario/Desktop/claude/Aya_Strap/work/exported"

RUNS = [
    ("Slab moments (envelope)",      "run_slab_moments.dat",  "slab_moments.csv"),
    ("Slab moments (by combination)","run_slab_byload.dat",   "slab_byload.csv"),
    ("Beam forces",                  "run_beam_forces.dat",   "beam_forces.csv"),
    ("Support reactions",            "run_reactions.dat",     "reactions.csv"),
    ("Node deflections",             "run_deflections.dat",   "deflections.csv"),
]

def run_stbatch(run_file_win):
    """Call stbatch.exe via cmd.exe from WSL."""
    cmd = ["cmd.exe", "/c", f"{STRAP_EXE} {SCRIPTS}\\{run_file_win}"]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    return result.returncode, result.stdout + result.stderr

def check_output(csv_file_linux):
    """Check if output file exists and has data."""
    if not os.path.exists(csv_file_linux):
        return False, 0
    with open(csv_file_linux) as f:
        lines = [l for l in f if l.strip()]
    return len(lines) > 2, len(lines)

def print_preview(csv_file_linux, max_rows=5):
    """Print first few rows of exported CSV."""
    try:
        with open(csv_file_linux, encoding="utf-8", errors="ignore") as f:
            lines = [l.rstrip() for l in f if l.strip()]
        for line in lines[:max_rows+2]:
            print(f"    {line}")
        if len(lines) > max_rows+2:
            print(f"    ... ({len(lines)} rows total)")
    except Exception as e:
        print(f"    (preview error: {e})")

# ── Run all exports ────────────────────────────────────────────
print("=" * 60)
print("STRAP BATCH EXPORT — mario0 floor model")
print("=" * 60)
os.makedirs(EXPORT_DIR, exist_ok=True)

results = {}
for label, run_file, csv_file in RUNS:
    out_path = os.path.join(EXPORT_DIR, csv_file)
    print(f"\n▶  {label}")
    print(f"   Running: stbatch.exe {run_file}")

    code, output = run_stbatch(run_file)
    output = output.strip()

    if "*ERR*" in output or code not in (0, 1):
        print(f"   ✗ ERROR (exit {code}): {output[:200]}")
        results[csv_file] = None
        continue

    ok, nrows = check_output(out_path)
    if ok:
        print(f"   ✓ OK — {nrows} lines → {csv_file}")
        print_preview(out_path)
        results[csv_file] = out_path
    else:
        print(f"   ✗ Output empty or missing: {out_path}")
        if output:
            print(f"   STRAP says: {output[:300]}")
        results[csv_file] = None

# ── Summary ────────────────────────────────────────────────────
print("\n" + "=" * 60)
print("SUMMARY")
print("=" * 60)
ok_count = sum(1 for v in results.values() if v)
print(f"  Successful exports: {ok_count} / {len(RUNS)}")
for csv_file, path in results.items():
    status = "✓" if path else "✗"
    print(f"  {status}  {csv_file}")

if ok_count == len(RUNS):
    print("\n✅ All exports complete — run parse_results.py next")
elif ok_count == 0:
    print("\n❌ All exports failed.")
    print("   Check that mario0 model is fully solved in STRAP first.")
    print("   Also verify model number 1 exists in the model folder.")
else:
    print(f"\n⚠️  Partial success — {ok_count} of {len(RUNS)} exported")
