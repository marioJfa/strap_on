"""
STRAP Export Parser
Reads text files exported by stbatch.exe and converts them to:
  - CSV tables
  - Updated Phase 1 Excel files (with real FEM values)
  - HTML reports

Run this AFTER running 01_run_export.bat
"""

import os
import re
import csv
import math
import sys

EXPORT_DIR = os.path.join(os.path.dirname(__file__), "..", "exported")
OUT_DIR    = os.path.join(os.path.dirname(__file__), "..", "phase1")

# ─────────────────────────────────────────────────────────────
# Generic STRAP text file parser
# STRAP FORMATTED output looks like:
#
#   ELEM     MX         MY         MXY
#     1    -12.345     8.123      2.456
#     2    -11.200     7.890      2.100
#   ...
# ─────────────────────────────────────────────────────────────

def parse_strap_table(filepath):
    """
    Parse a STRAP formatted output file.
    Returns: (headers, rows) where rows = list of dicts
    """
    if not os.path.exists(filepath):
        return None, None

    headers = []
    rows = []
    in_data = False

    with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            line = line.rstrip()
            if not line.strip():
                continue

            # Detect header line (all uppercase, no numbers at start)
            stripped = line.strip()
            if re.match(r'^[A-Z][A-Z\s\-/]+$', stripped) and not in_data:
                headers = stripped.split()
                in_data = True
                continue

            # Data line starts with a number (element/node ID)
            if in_data:
                parts = line.split()
                if parts and re.match(r'^-?\d+\.?\d*$', parts[0]):
                    try:
                        row = {}
                        # First column is always the ID
                        id_key = headers[0] if headers else "ID"
                        row[id_key] = int(float(parts[0]))
                        for i, val in enumerate(parts[1:], 1):
                            key = headers[i] if i < len(headers) else f"COL{i}"
                            try:
                                row[key] = float(val)
                            except ValueError:
                                row[key] = val
                        rows.append(row)
                    except (ValueError, IndexError):
                        pass

    return headers, rows


def parse_all_exports():
    """Parse all exported files and return organized data."""
    results = {}

    files_to_parse = {
        "slab_moments_ENVELOPE": "slab_moments_ENVELOPE.txt",
        "slab_moments_Fd":       "slab_moments_Fd.txt",
        "slab_As_required":      "slab_As_required.txt",
        "slab_shear":            "slab_shear.txt",
        "beam_forces_ENVELOPE":  "beam_forces_ENVELOPE.txt",
        "beam_forces_Fdmax":     "beam_forces_Fdmax.txt",
        "reactions_ENVELOPE":    "reactions_ENVELOPE.txt",
        "reactions_Fdmax":       "reactions_Fdmax.txt",
        "deflections_ENVELOPE":  "deflections_ENVELOPE.txt",
        "deflections_Fsus":      "deflections_Fsus.txt",
    }

    print("\n── Parsing STRAP exports ────────────────────────────────")
    for key, fname in files_to_parse.items():
        fpath = os.path.join(EXPORT_DIR, fname)
        headers, rows = parse_strap_table(fpath)
        if rows:
            results[key] = {"headers": headers, "rows": rows}
            print(f"  ✓ {fname:<45} → {len(rows)} rows")
        else:
            print(f"  ✗ {fname:<45} → NOT FOUND (run 01_run_export.bat first)")

    return results


def summarize_slab_moments(results):
    """Find max/min moments per zone."""
    key = "slab_moments_ENVELOPE"
    if key not in results:
        return None

    rows = results[key]["rows"]
    if not rows:
        return None

    # Find max values
    mx_vals = [r.get("MX", 0) for r in rows]
    my_vals = [r.get("MY", 0) for r in rows]
    mxy_vals = [r.get("MXY", 0) for r in rows]

    summary = {
        "n_elements": len(rows),
        "Mx_max_pos": max(mx_vals),
        "Mx_max_neg": min(mx_vals),
        "My_max_pos": max(my_vals),
        "My_max_neg": min(my_vals),
        "Mxy_max":    max(abs(v) for v in mxy_vals),
        "critical_elem_Mx": rows[mx_vals.index(min(mx_vals))].get("ELEM", "?"),
        "critical_elem_My": rows[my_vals.index(min(my_vals))].get("ELEM", "?"),
    }
    return summary


def summarize_beam_forces(results):
    """Find critical beams."""
    key = "beam_forces_ENVELOPE"
    if key not in results:
        return None

    rows = results[key]["rows"]
    if not rows:
        return None

    m3_vals = [r.get("M3", 0) for r in rows]
    v2_vals = [r.get("V2", 0) for r in rows]

    summary = {
        "n_beams":        len(rows),
        "M_max_sagging":  max(m3_vals),
        "M_max_hogging":  min(m3_vals),
        "V_max":          max(abs(v) for v in v2_vals),
        "critical_beam_M": rows[m3_vals.index(min(m3_vals))].get("BEAM", "?"),
        "critical_beam_V": rows[v2_vals.index(max(v2_vals, key=abs))].get("BEAM", "?"),
    }
    return summary


def summarize_reactions(results):
    """Find max support reactions."""
    key = "reactions_ENVELOPE"
    if key not in results:
        return None

    rows = results[key]["rows"]
    if not rows:
        return None

    fz_vals = [r.get("FZ", 0) for r in rows]

    summary = {
        "n_supports":   len(rows),
        "N_max_comp":   min(fz_vals),   # max compression (most negative)
        "N_max_tens":   max(fz_vals),   # max tension (uplift)
        "critical_node_N": rows[fz_vals.index(min(fz_vals))].get("NODE", "?"),
        "has_uplift":   max(fz_vals) > 0,
    }
    return summary


def export_to_csv(results):
    """Write parsed results to CSV files."""
    os.makedirs(OUT_DIR, exist_ok=True)

    exported = []
    for key, data in results.items():
        if not data["rows"]:
            continue
        fname = os.path.join(OUT_DIR, f"strap_{key}.csv")
        with open(fname, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=data["headers"])
            w.writeheader()
            w.writerows(data["rows"])
        exported.append(fname)

    return exported


def print_summary_report(results):
    """Print a summary of the key structural results."""
    print("\n" + "=" * 70)
    print("STRAP FEM RESULTS SUMMARY")
    print("=" * 70)

    mom = summarize_slab_moments(results)
    if mom:
        print(f"\n── SLAB MOMENTS (Envelope, all combinations) ────────────────")
        print(f"   Elements analysed:     {mom['n_elements']}")
        print(f"   Mx max (hogging):      {mom['Mx_max_neg']:.2f} kNm/m  (elem {mom['critical_elem_Mx']})")
        print(f"   Mx max (sagging):     +{mom['Mx_max_pos']:.2f} kNm/m")
        print(f"   My max (hogging):      {mom['My_max_neg']:.2f} kNm/m  (elem {mom['critical_elem_My']})")
        print(f"   My max (sagging):     +{mom['My_max_pos']:.2f} kNm/m")
        print(f"   Mxy max:               {mom['Mxy_max']:.2f} kNm/m")

        # Compare with Phase 1 estimates
        print(f"\n   Phase 1 estimate (Marcus):  Mx- = -36.25 kNm/m")
        if mom['Mx_max_neg'] != 0:
            diff = abs((mom['Mx_max_neg'] - (-36.25)) / (-36.25)) * 100
            print(f"   STRAP FEM result:           Mx- = {mom['Mx_max_neg']:.2f} kNm/m")
            print(f"   Difference:                 {diff:.1f}%  {'← OK' if diff < 20 else '← CHECK'}")

    beam = summarize_beam_forces(results)
    if beam:
        print(f"\n── BEAM FORCES (Envelope) ────────────────────────────────────")
        print(f"   Beams analysed:        {beam['n_beams']}")
        print(f"   Max sagging moment:   +{beam['M_max_sagging']:.1f} kNm")
        print(f"   Max hogging moment:    {beam['M_max_hogging']:.1f} kNm  (beam {beam['critical_beam_M']})")
        print(f"   Max shear:             {beam['V_max']:.1f} kN   (beam {beam['critical_beam_V']})")
        print(f"\n   → Critical Beam 1 (BEAMD): beam {beam['critical_beam_M']} (max hogging)")
        print(f"   → Critical Beam 2 (BEAMD): beam {beam['critical_beam_V']} (max shear)")

    reac = summarize_reactions(results)
    if reac:
        print(f"\n── SUPPORT REACTIONS (Envelope) ──────────────────────────────")
        print(f"   Supports analysed:     {reac['n_supports']}")
        print(f"   Max compression N:     {reac['N_max_comp']:.1f} kN  (node {reac['critical_node_N']})")
        print(f"   Max tension (uplift):  {reac['N_max_tens']:.1f} kN")
        if reac['has_uplift']:
            print(f"   ⚠️  UPLIFT DETECTED — check seismic combinations!")
        else:
            print(f"   ✓ No uplift")

    print("\n" + "=" * 70)


# ─────────────────────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("STRAP Results Parser")
    print(f"Looking for exports in: {EXPORT_DIR}")

    if not os.path.exists(EXPORT_DIR):
        print(f"\n✗ Export folder not found: {EXPORT_DIR}")
        print("  Run 01_run_export.bat first in Windows, then re-run this script.")
        sys.exit(1)

    results = parse_all_exports()

    if not results:
        print("\n✗ No STRAP export files found.")
        print("  Run 01_run_export.bat first.")
        sys.exit(1)

    print_summary_report(results)

    csv_files = export_to_csv(results)
    print(f"\n✓ CSV files written:")
    for f in csv_files:
        print(f"   {os.path.basename(f)}")

    print("\n✓ Done. Next step: run phase1/generate_excel2.py to update Excel with real values.")
