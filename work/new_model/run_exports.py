"""
Run STRAP stbatch exports for new_model.
Exact same pattern as the working run_all.py from the previous session.
"""
import subprocess, os

STRAP_EXE   = r"D:\STRAP_TRIAL\stbatch.exe"
SCRIPTS_WIN = r"D:\Users\mario\Desktop\claude\Aya_Strap\work\strap_scripts\v2"
EXPORT_LIN  = "/mnt/d/Users/mario/Desktop/claude/Aya_Strap/work/new_model/exported"

os.makedirs(EXPORT_LIN, exist_ok=True)

RUNS = [
    ("Geometry",      "run_new_geometry.dat",      "geometry.csv"),
    ("Slab moments",  "run_new_slab_moments.dat",   "slab_moments.csv"),
    ("Reactions",     "run_new_reactions.dat",       "reactions.csv"),
    ("Deflections",   "run_new_deflections.dat",     "deflections.csv"),
]

def run_stbatch(run_file_win):
    cmd = ["cmd.exe", "/c", f"{STRAP_EXE} {SCRIPTS_WIN}\\{run_file_win}"]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    return result.returncode, (result.stdout + result.stderr).strip()

print("=" * 56)
print("STRAP stbatch — new_model exports")
print(f"EXE: {STRAP_EXE}")
print("=" * 56)

ok = 0
for label, run_file, csv_name in RUNS:
    out_lin = os.path.join(EXPORT_LIN, csv_name)
    print(f"\n▶  {label}")
    code, out = run_stbatch(run_file)
    if out:
        print(f"   STRAP: {out[:300]}")
    exists = os.path.exists(out_lin)
    nlines = sum(1 for _ in open(out_lin, errors="ignore")) if exists else 0
    if exists and nlines > 2:
        print(f"   ✓  {csv_name}  ({nlines} lines)")
        # Preview first 4 data lines
        with open(out_lin, errors="ignore") as f:
            for i, line in enumerate(f):
                if i < 6 and line.strip():
                    print(f"      {line.rstrip()}")
        ok += 1
    else:
        print(f"   ✗  {csv_name}  missing or empty  (exit={code})")

print(f"\n{'✅' if ok==len(RUNS) else '⚠'} {ok}/{len(RUNS)} exports succeeded")
if ok == len(RUNS):
    print("→ run:  python3 reinforcement_maps.py")
