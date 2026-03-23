"""
reactions_dyn_table.py — Dynamic (Seismic) Reactions Envelope, Model 2
Source: new_M/reactions-dyn.TXT
Format per node:
  node, Max, FX_max, FY_max, FZ_max, MX_max, MY_max, MZ_max
      , Comb, c_FX,  c_FY,  c_FZ,  c_MX,  c_MY,  c_MZ
      , Min,  FX_min, FY_min, FZ_min, ...
      , Comb, ...

FZ_max = highest vertical reaction (heaviest load case)
FZ_min = minimum vertical reaction (may be negative = uplift)
Combo numbers: seismic combinations from IS 413-2013

Output: work/compliance_and_drawings/reactions_dyn_report.html
"""

import os, re, subprocess, base64, io
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import fitz

BASE      = os.path.dirname(os.path.abspath(__file__))
ROOT      = os.path.normpath(os.path.join(BASE, '..'))
GEOIN     = os.path.join(ROOT, 'mario_building', 'GEOIN002.DAT')
REACT_DYN = os.path.join(ROOT, '..', 'new_M', 'reactions-dyn.TXT')
OUT       = os.path.join(BASE, 'reactions_dyn_report.html')
PDF_PATH  = os.path.join(ROOT, '..', 'meow.pdf')

# ─── Parse GEOIN002 node coordinates ─────────────────────────────────────────
def parse_nodes(geoin_path):
    raw = subprocess.run(['strings', geoin_path], capture_output=True, text=True).stdout
    coord_pat = re.compile(r'^\s*(\d+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s*$')
    nodes = {}
    for line in raw.splitlines():
        m = coord_pat.match(line)
        if m:
            nodes[int(m[1])] = (float(m[2]), float(m[3]), float(m[4]))
    return nodes

# ─── Parse reactions-dyn.TXT ─────────────────────────────────────────────────
def parse_dyn(path):
    """
    Returns dict: node_id -> {
        FZ_max, FZ_min, FX_max, FX_min, FY_max, FY_min,
        MX_max, MX_min, MY_max, MY_min,
        comb_FZ_max, comb_FZ_min
    }
    """
    data = {}
    with open(path) as f:
        lines = f.readlines()

    i = 0
    current_node = None
    entry = {}
    while i < len(lines):
        line = lines[i].strip()
        parts = [p.strip() for p in line.split(',')]
        if not line or parts[0] == 'node':
            i += 1; continue

        # New node line: first field is an integer node id
        if parts[0].lstrip('-').isdigit() and parts[0] not in ('', ):
            # Save previous
            if current_node is not None and entry:
                data[current_node] = entry
            current_node = int(parts[0])
            entry = {}
            # Rest of line: Max, FX, FY, FZ, MX, MY, MZ
            if len(parts) >= 8 and parts[1].lower() == 'max':
                try:
                    entry['FX_max'] = float(parts[2])
                    entry['FY_max'] = float(parts[3])
                    entry['FZ_max'] = float(parts[4])
                    entry['MX_max'] = float(parts[5])
                    entry['MY_max'] = float(parts[6])
                    entry['MZ_max'] = float(parts[7]) if len(parts) > 7 else 0.0
                except: pass
        elif parts[0] == '' and len(parts) >= 4:
            tag = parts[1].lower()
            if tag == 'comb' and 'FZ_max' in entry and 'comb_FZ_max' not in entry:
                # Comb line for Max row
                try: entry['comb_FZ_max'] = int(parts[4]) if len(parts) > 4 else 0
                except: pass
            elif tag == 'min':
                try:
                    entry['FX_min'] = float(parts[2])
                    entry['FY_min'] = float(parts[3])
                    entry['FZ_min'] = float(parts[4])
                    entry['MX_min'] = float(parts[5]) if len(parts) > 5 else 0.0
                    entry['MY_min'] = float(parts[6]) if len(parts) > 6 else 0.0
                    entry['MZ_min'] = float(parts[7]) if len(parts) > 7 else 0.0
                except: pass
            elif tag == 'comb' and 'FZ_min' in entry and 'comb_FZ_min' not in entry:
                try: entry['comb_FZ_min'] = int(parts[4]) if len(parts) > 4 else 0
                except: pass
        i += 1

    if current_node is not None and entry:
        data[current_node] = entry
    return data

# ─── STRAP coord → image fraction ────────────────────────────────────────────
PDF_L, PDF_R = 57.0, 484.0
PDF_T, PDF_B = 42.0, 796.0
STR_X0, STR_X1 = 0.12, 23.09
STR_Y0, STR_Y1 = 0.00, 37.74
SCALE = 2.5
W_PDF = PDF_R * SCALE; H_PDF = PDF_B * SCALE

def to_img(x, y):
    px = (PDF_L + (x - STR_X0)/(STR_X1 - STR_X0) * (PDF_R - PDF_L)) * SCALE
    py = (PDF_T + (STR_Y1 - y)/(STR_Y1 - STR_Y0) * (PDF_B - PDF_T)) * SCALE
    return px / W_PDF, 1.0 - py / H_PDF

# ─── Plan map ────────────────────────────────────────────────────────────────
def make_plan_map(rows):
    fig, axes = plt.subplots(1, 2, figsize=(18, 10))

    for ax_idx, (ax, title, fz_key, cmap_name) in enumerate([
        (axes[0], 'FZ_max [kN]  (heaviest load case)', 'FZ_max', 'RdYlGn_r'),
        (axes[1], 'FZ_min [kN]  (red = uplift)', 'FZ_min', 'RdYlGn'),
    ]):
        if os.path.exists(PDF_PATH):
            doc = fitz.open(PDF_PATH)
            pix = doc[0].get_pixmap(matrix=fitz.Matrix(SCALE, SCALE), colorspace=fitz.csRGB)
            from PIL import Image
            img = Image.open(io.BytesIO(pix.tobytes("png")))
            doc.close()
            ax.imshow(img, extent=[0, 1, 0, 1], aspect='auto', alpha=0.55)

        vals = [r[fz_key] for r in rows.values() if r.get('X') is not None and fz_key in r]
        v_min, v_max = min(vals), max(vals)
        cmap = plt.cm.get_cmap(cmap_name)

        for nid, r in rows.items():
            if r.get('X') is None: continue
            xi, yi = to_img(r['X'], r['Y'])
            fz = r.get(fz_key, 0)
            norm_v = (fz - v_min) / (v_max - v_min) if v_max != v_min else 0.5
            color = 'blue' if (fz_key == 'FZ_min' and fz < 0) else cmap(norm_v)
            marker = 'v' if (fz_key == 'FZ_min' and fz < 0) else 's'
            ax.plot(xi, yi, marker, color=color, markersize=8,
                    markeredgecolor='black', markeredgewidth=0.6)
            ax.annotate(f'{nid}\n{fz:.0f}', (xi, yi),
                        fontsize=5.5, ha='center', va='bottom', color='black',
                        fontweight='bold', xytext=(0, 6), textcoords='offset points')

        sm = plt.cm.ScalarMappable(cmap=cmap, norm=plt.Normalize(v_min, v_max))
        sm.set_array([]); plt.colorbar(sm, ax=ax, label='FZ [kN]', shrink=0.6)
        ax.set_title(title, fontsize=10); ax.axis('off')

    fig.suptitle('Model 2 — Dynamic (Seismic) Reactions Envelope', fontsize=13)
    buf = io.BytesIO()
    fig.savefig(buf, format='png', dpi=130, bbox_inches='tight')
    plt.close(fig)
    return base64.b64encode(buf.getvalue()).decode()

# ─── Main ─────────────────────────────────────────────────────────────────────
print("Parsing GEOIN002.DAT...")
node_coords = parse_nodes(GEOIN)
print(f"  {len(node_coords)} nodes with coordinates")

print("Parsing reactions-dyn.TXT...")
dyn = parse_dyn(REACT_DYN)
print(f"  {len(dyn)} nodes in dynamic envelope")

# Attach coordinates
rows = {}
for nid, r in dyn.items():
    entry = dict(r)
    coord = node_coords.get(nid)
    if coord:
        entry['X'], entry['Y'], entry['Z'] = coord
    else:
        entry['X'] = entry['Y'] = entry['Z'] = None
    rows[nid] = entry

# Stats
fz_max_vals = [r['FZ_max'] for r in rows.values() if 'FZ_max' in r]
fz_min_vals = [r['FZ_min'] for r in rows.values() if 'FZ_min' in r]
uplift_nodes = [nid for nid, r in rows.items() if r.get('FZ_min', 0) < 0]

print(f"  FZ_max range: {min(fz_max_vals):.1f} – {max(fz_max_vals):.1f} kN")
print(f"  FZ_min range: {min(fz_min_vals):.1f} – {max(fz_min_vals):.1f} kN")
print(f"  Uplift nodes (FZ_min < 0): {sorted(uplift_nodes)}")

print("\nGenerating plan map...")
map_b64 = make_plan_map({nid: r for nid, r in rows.items() if r.get('X') is not None})
print("  ✓ plan map")

# ─── HTML table ──────────────────────────────────────────────────────────────
def row_bg(fz_max, fz_min, fz_max_all):
    if fz_min < 0: return '#cce5ff'           # blue = uplift
    ratio = fz_max / fz_max_all if fz_max_all else 0
    if ratio > 0.8: return '#f8d7da'          # red = heavy
    if ratio > 0.5: return '#fff3cd'          # orange
    return '#d4edda'                          # green

fz_max_all = max(fz_max_vals) if fz_max_vals else 1.0

# Sort by FZ_max descending
sorted_nodes = sorted(rows.keys(), key=lambda n: -rows[n].get('FZ_max', 0))

table_rows = ""
for nid in sorted_nodes:
    r = rows[nid]
    x  = f"{r['X']:.2f}" if r['X'] is not None else "—"
    y  = f"{r['Y']:.2f}" if r['Y'] is not None else "—"
    fzx = r.get('FZ_max', 0)
    fzn = r.get('FZ_min', 0)
    cx  = r.get('comb_FZ_max', '?')
    cn  = r.get('comb_FZ_min', '?')
    bg  = row_bg(fzx, fzn, fz_max_all)
    uplift_flag = ' ⬇' if fzn < 0 else ''
    table_rows += f"""<tr style="background:{bg}">
  <td><b>{nid}</b></td><td>{x}</td><td>{y}</td>
  <td><b>{fzx:.1f}</b></td><td style="font-size:10px;color:#666">c{cx}</td>
  <td><b style="color:{'#c0392b' if fzn < 0 else 'inherit'}">{fzn:.1f}{uplift_flag}</b></td>
  <td style="font-size:10px;color:#666">c{cn}</td>
  <td>{r.get('FX_max',0):.1f}</td><td>{r.get('FX_min',0):.1f}</td>
  <td>{r.get('FY_max',0):.1f}</td><td>{r.get('FY_min',0):.1f}</td>
  <td>{r.get('MY_max',0):.1f}</td><td>{r.get('MY_min',0):.1f}</td>
</tr>"""

html = f"""<!DOCTYPE html><html><head><meta charset="utf-8">
<title>Model 2 — Dynamic Reactions Envelope</title>
<style>
  body{{font-family:Arial,sans-serif;font-size:12px;margin:20px}}
  h2{{color:#333}} h3{{color:#555}}
  table{{border-collapse:collapse;width:100%;margin-bottom:20px}}
  th{{background:#6b2d8b;color:white;padding:6px 8px;text-align:center;font-size:10px}}
  td{{padding:4px 7px;border:1px solid #ddd;text-align:right}}
  td:first-child{{text-align:center}}
  .meta{{font-size:11px;color:#555;margin:8px 0}}
  img{{max-width:100%;margin:10px 0}}
  .legend{{display:flex;gap:20px;margin:8px 0;font-size:11px}}
  .swatch{{display:inline-block;width:14px;height:14px;vertical-align:middle;margin-right:4px;border:1px solid #aaa}}
</style>
</head><body>
<h2>Model 2 — Dynamic (Seismic) Reactions Envelope</h2>
<div class="meta">
  Source: <code>new_M/reactions-dyn.TXT</code> (exported from STRAP Model 2, dynamic analysis)<br>
  Envelope over <b>all seismic combinations</b> (IS 413-2013 CQC / equivalent-static).<br>
  <b>{len(uplift_nodes)} nodes with uplift</b> (FZ_min &lt; 0): nodes {sorted(uplift_nodes)}<br>
  FZ_max range: <b>{min(fz_max_vals):.1f} – {max(fz_max_vals):.1f} kN</b> |
  FZ_min range: <b>{min(fz_min_vals):.1f} – {max(fz_min_vals):.1f} kN</b>
</div>

<div class="legend">
  <span><span class="swatch" style="background:#f8d7da"></span>Heavy FZ_max (&gt;80% of max)</span>
  <span><span class="swatch" style="background:#fff3cd"></span>Moderate (50–80%)</span>
  <span><span class="swatch" style="background:#d4edda"></span>Light (&lt;50%)</span>
  <span><span class="swatch" style="background:#cce5ff"></span>Uplift (FZ_min &lt; 0) ⬇</span>
</div>

<img src="data:image/png;base64,{map_b64}" alt="Plan map — dynamic envelope">

<h3>Reactions Envelope — Sorted by FZ_max descending ({len(rows)} nodes)</h3>
<table>
<tr>
  <th>Node</th><th>X [m]</th><th>Y [m]</th>
  <th>FZ_max [kN]</th><th>Comb</th>
  <th>FZ_min [kN]</th><th>Comb</th>
  <th>FX_max</th><th>FX_min</th>
  <th>FY_max</th><th>FY_min</th>
  <th>MY_max</th><th>MY_min</th>
</tr>
{table_rows}
</table>

<div class="meta" style="border-top:1px solid #ccc;padding-top:8px">
  <b>Note:</b> Combo numbers refer to STRAP combination table (Combo 1=Shirot, 2=Fsus, 3=Fd, 4=Fdmax, 5+=seismic).<br>
  FZ_min values shown in red indicate <b>uplift</b> — pile must be designed for tension.
</div>
</body></html>"""

with open(OUT, 'w', encoding='utf-8') as f:
    f.write(html)
print(f"\n✓ Output: {OUT}")
