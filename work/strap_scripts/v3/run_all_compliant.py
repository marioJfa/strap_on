"""
Run all STRAP batch exports for the COMPLIANT model copy.
Model: work/mario0_compliant  (patched LL=0.20 t/m², cover=30mm)

NEVER touches original files in 1/mario0/
"""

import subprocess, os

STRAP_EXE  = r"D:\strap_trial\stbatch.exe"
SCRIPTS    = r"D:\Users\mario\Desktop\claude\Aya_Strap\work\strap_scripts\v3"
EXPORT_DIR = "/mnt/d/Users/mario/Desktop/claude/Aya_Strap/work/exported_compliant"

RUNS = [
    ("Geometry",                   "run_geometry.dat",       "geometry.csv"),
    ("Slab moments + As (envelope)","run_slab_moments.dat",  "slab_moments.csv"),
    ("Slab moments (by combo)",    "run_slab_byload.dat",    "slab_byload.csv"),
    ("Beam forces",                "run_beam_forces.dat",    "beam_forces.csv"),
    ("Support reactions",          "run_reactions.dat",      "reactions.csv"),
    ("Node deflections",           "run_deflections.dat",    "deflections.csv"),
]

os.makedirs(EXPORT_DIR, exist_ok=True)
print("=" * 65)
print("STRAP BATCH EXPORT — mario0_compliant (LL=0.20, cover=30mm)")
print("=" * 65)

results = {}
for label, run_file, csv_file in RUNS:
    out_path = os.path.join(EXPORT_DIR, csv_file)
    run_win  = f"{SCRIPTS}\\{run_file}"
    cmd = ["cmd.exe", "/c", f"cd /d D:\\strap_trial && {STRAP_EXE} {run_win}"]
    print(f"\n▶  {label}")
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    output = (result.stdout + result.stderr).strip()

    if "*ERR*" in output and result.returncode not in (0, 1, 66):
        print(f"   ✗ ERROR (exit {result.returncode}): {output[:200]}")
        results[csv_file] = None
        continue

    if os.path.exists(out_path):
        with open(out_path) as f:
            lines = [l for l in f if l.strip()]
        nrows = len(lines)
        if nrows > 2:
            print(f"   ✓ OK — {nrows} lines → {csv_file}")
            # Preview first few rows
            for line in lines[:4]:
                print(f"    {line.rstrip()}")
            if nrows > 4:
                print(f"    ... ({nrows} total)")
            results[csv_file] = out_path
        else:
            print(f"   ✗ Output empty (exit {result.returncode})")
            if output: print(f"   STRAP: {output[:200]}")
            results[csv_file] = None
    else:
        print(f"   ✗ File not created (exit {result.returncode})")
        if output: print(f"   STRAP: {output[:200]}")
        results[csv_file] = None

print("\n" + "=" * 65)
ok = sum(1 for v in results.values() if v)
print(f"SUMMARY: {ok}/{len(RUNS)} exports complete")
for csv_file, path in results.items():
    print(f"  {'✓' if path else '✗'}  {csv_file}")

if ok == len(RUNS):
    print("\n✅ All done — run compliance checks next")
elif ok == 0:
    print("\n❌ All failed — check that model solved before running")
