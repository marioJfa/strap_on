"""
reactions_table.py — Support Reactions from Model 2 (STRAP)
Source: new_M/reactions.TXT  (exported directly from STRAP GUI, Model 2)
        mario_building/GEOIN002.DAT  (node coordinates + FIXED/SPRING classification)

Node types:
  FIXED  = X1 X2 X3 restrained (actual column/wall foundations, 44 nodes)
  SPRING = spring-supported nodes (upper-floor connections / spring walls)

Output: work/compliance_and_drawings/reactions_report.html
"""

import os, re, subprocess, math, base64, io
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import fitz  # PyMuPDF

BASE     = os.path.dirname(os.path.abspath(__file__))
ROOT     = os.path.normpath(os.path.join(BASE, '..'))
GEOIN    = os.path.join(ROOT, 'mario_building', 'GEOIN002.DAT')
REACT_TXT= os.path.join(ROOT, '..', 'new_M', 'reactions.TXT')
COMBO_LABEL = "Combo 1 — Shirot (service loads)"
OUT      = os.path.join(BASE, 'reactions_report.html')
PDF_PATH = os.path.join(ROOT, '..', 'meow.pdf')

# ─── Parse GEOIN002 — node coordinates ───────────────────────────────────────
def parse_geoin(geoin_path):
    raw = subprocess.run(['strings', geoin_path], capture_output=True, text=True).stdout

    # Node coordinates
    coord_pat = re.compile(r'^\s*(\d+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s*$')
    nodes = {}
    for line in raw.splitlines():
        m = coord_pat.match(line)
        if m:
            nid = int(m[1])
            nodes[nid] = (float(m[2]), float(m[3]), float(m[4]))

    # FIXED vs SPRING classification
    def expand(token_line):
        parts = re.sub(r'X[123]\s*', '', token_line).split()
        ns = []; j = 0
        while j < len(parts):
            if j+2 < len(parts) and parts[j+1].upper() == 'TO':
                try: ns.extend(range(int(parts[j]), int(parts[j+2])+1)); j+=3; continue
                except: pass
            try: ns.append(int(parts[j]))
            except: pass
            j += 1
        return ns

    fixed = set(); spring = set(); in_spring = False
    for ls in (l.strip() for l in raw.splitlines()):
        if '/ SPRING' in ls: in_spring = True
        elif '/ RESTRAINTS' in ls: pass
        elif ls.startswith('X'):
            ns = expand(ls)
            (spring if in_spring else fixed).update(ns)
        elif ls.startswith('/') and 'RESTRAINTS' not in ls and 'SPRING' not in ls:
            in_spring = False

    return nodes, fixed, spring

# ─── Parse reactions.TXT ─────────────────────────────────────────────────────
def parse_reactions(txt_path):
    """Returns dict: node_id -> {FX, FY, FZ, MX, MY, MZ}"""
    data = {}
    with open(txt_path) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('Node') or line.startswith('Total'):
                continue
            parts = line.split(',')
            if len(parts) < 4:
                continue
            try:
                nid = int(parts[0])
                fx, fy, fz = float(parts[1]), float(parts[2]), float(parts[3])
                mx = float(parts[4]) if len(parts) > 4 else 0.0
                my = float(parts[5]) if len(parts) > 5 else 0.0
                mz = float(parts[6]) if len(parts) > 6 else 0.0
                data[nid] = dict(FX=fx, FY=fy, FZ=fz, MX=mx, MY=my, MZ=mz)
            except:
                pass
    return data

# ─── Plan map ────────────────────────────────────────────────────────────────
def make_plan_map(rows_fixed, rows_spring):
    """Overlay reaction nodes on meow.pdf background."""
    fig, ax = plt.subplots(figsize=(14, 10))

    # meow.pdf background
    if os.path.exists(PDF_PATH):
        doc = fitz.open(PDF_PATH)
        page = doc[0]
        mat = fitz.Matrix(2.5, 2.5)
        pix = page.get_pixmap(matrix=mat, colorspace=fitz.csRGB)
        img_data = pix.tobytes("png")
        from PIL import Image
        img = Image.open(io.BytesIO(img_data))
        doc.close()

        # STRAP → PDF pixel mapping
        PDF_L, PDF_R = 57.0, 484.0
        PDF_T, PDF_B = 42.0, 796.0
        STR_X0, STR_X1 = 0.12, 23.09
        STR_Y0, STR_Y1 = 0.00, 37.74
        scale = 2.5

        W = img.size[0]; H = img.size[1]
        def to_img(x, y):
            px = (PDF_L + (x - STR_X0)/(STR_X1 - STR_X0) * (PDF_R - PDF_L)) * scale
            py = (PDF_T + (STR_Y1 - y)/(STR_Y1 - STR_Y0) * (PDF_B - PDF_T)) * scale
            return px / W, 1.0 - py / H

        ax.imshow(img, extent=[0, 1, 0, 1], aspect='auto', alpha=0.6)
        coord_fn = to_img
    else:
        ax.set_xlim(0, 1); ax.set_ylim(0, 1)
        def coord_fn(x, y): return x/23.09, y/37.74

    # Plot fixed nodes (colour by FZ)
    fz_vals = [r['FZ'] for r in rows_fixed.values() if r['FZ'] > 0]
    fz_max = max(fz_vals) if fz_vals else 1.0

    import matplotlib.cm as cm
    cmap = cm.get_cmap('RdYlGn_r')

    for nid, r in rows_fixed.items():
        xi, yi = r.get('_xi', None), r.get('_yi', None)
        if xi is None: continue
        fz = r['FZ']
        color = cmap(fz / fz_max) if fz > 0 else 'blue'
        ax.plot(xi, yi, 's', color=color, markersize=8, markeredgecolor='black', markeredgewidth=0.7)
        ax.annotate(f'{nid}\n{fz:.0f}', (xi, yi), fontsize=5.5, ha='center', va='bottom',
                    color='black', fontweight='bold',
                    xytext=(0, 6), textcoords='offset points')

    # Plot spring nodes (smaller, grey)
    for nid, r in rows_spring.items():
        xi, yi = r.get('_xi', None), r.get('_yi', None)
        if xi is None: continue
        ax.plot(xi, yi, 'o', color='grey', markersize=5, alpha=0.5)

    # Colourbar
    sm = plt.cm.ScalarMappable(cmap=cmap, norm=plt.Normalize(0, fz_max))
    sm.set_array([])
    plt.colorbar(sm, ax=ax, label='FZ [kN]', shrink=0.6)

    leg = [mpatches.Patch(color='grey', label=f'FIXED (■, n={len(rows_fixed)})'),
           mpatches.Patch(color='grey', alpha=0.4, label=f'Spring (●, n={len(rows_spring)})')]
    ax.legend(handles=leg, loc='upper right', fontsize=7)
    ax.set_title('Model 2 Support Reactions — FZ per node', fontsize=11)
    ax.axis('off')

    buf = io.BytesIO()
    fig.savefig(buf, format='png', dpi=130, bbox_inches='tight')
    plt.close(fig)
    return base64.b64encode(buf.getvalue()).decode()

# ─── Main ─────────────────────────────────────────────────────────────────────
print("Parsing GEOIN002.DAT...")
nodes, fixed_ids, spring_ids = parse_geoin(GEOIN)
print(f"  Node coords: {len(nodes)}  |  FIXED: {len(fixed_ids)}  |  SPRING: {len(spring_ids)}")

print("Parsing reactions.TXT...")
reactions = parse_reactions(REACT_TXT)
print(f"  Nodes with reactions: {len(reactions)}")
total_fz = sum(r['FZ'] for r in reactions.values())
print(f"  Total FZ: {total_fz:.1f} kN")

# Classify each reaction node
rows_fixed  = {}   # node -> reaction dict (with coords)
rows_spring = {}

for nid, r in sorted(reactions.items()):
    entry = dict(r)
    coord = nodes.get(nid)
    if coord:
        entry['X'] = coord[0]; entry['Y'] = coord[1]; entry['Z'] = coord[2]
        # Compute image coords
        if os.path.exists(PDF_PATH):
            PDF_L, PDF_R = 57.0, 484.0
            PDF_T, PDF_B = 42.0, 796.0
            STR_X0, STR_X1 = 0.12, 23.09
            STR_Y0, STR_Y1 = 0.00, 37.74
            scale = 2.5
            # Approximate W/H of rendered page
            W = (484-57)*scale + 57*scale; H = (796-42)*scale + 42*scale
            W, H = 484*scale, 796*scale
            px = (PDF_L + (coord[0] - STR_X0)/(STR_X1 - STR_X0) * (PDF_R - PDF_L)) * scale
            py = (PDF_T + (STR_Y1 - coord[1])/(STR_Y1 - STR_Y0) * (PDF_B - PDF_T)) * scale
            entry['_xi'] = px / W
            entry['_yi'] = 1.0 - py / H
    else:
        entry['X'] = None; entry['Y'] = None; entry['Z'] = None

    if nid in fixed_ids:
        rows_fixed[nid] = entry
    else:
        rows_spring[nid] = entry

print(f"  FIXED nodes with reactions: {len(rows_fixed)}")
print(f"  Spring nodes with reactions: {len(rows_spring)}")

# Print FIXED nodes summary
print("\nFIXED support nodes (actual columns/walls):")
for nid in sorted(rows_fixed):
    r = rows_fixed[nid]
    xy = f"({r['X']:.2f},{r['Y']:.2f})" if r['X'] is not None else "(no coord)"
    print(f"  Node {nid:4d} {xy:20s} FZ={r['FZ']:8.1f} kN  FX={r['FX']:7.1f}  FY={r['FY']:7.1f}")

# ─── Plan map ────────────────────────────────────────────────────────────────
print("\nGenerating plan map...")
map_b64 = make_plan_map(rows_fixed, rows_spring)
print("  ✓ plan map")

# ─── HTML table ──────────────────────────────────────────────────────────────
def row_color(fz, fz_max):
    if fz <= 0: return '#cce5ff'       # blue = uplift
    ratio = fz / fz_max
    if ratio > 0.8: return '#f8d7da'   # red = heavy
    if ratio > 0.5: return '#fff3cd'   # orange = moderate
    return '#d4edda'                   # green = light

fz_vals_fixed = [r['FZ'] for r in rows_fixed.values() if r['FZ'] > 0]
fz_max_fixed  = max(fz_vals_fixed) if fz_vals_fixed else 1.0

# Build fixed rows table — sorted by FZ descending
fixed_table_rows = ""
for nid in sorted(rows_fixed, key=lambda n: -rows_fixed[n]['FZ']):
    r = rows_fixed[nid]
    x  = f"{r['X']:.2f}" if r['X'] is not None else "—"
    y  = f"{r['Y']:.2f}" if r['Y'] is not None else "—"
    bg = row_color(r['FZ'], fz_max_fixed)
    fixed_table_rows += f"""<tr style="background:{bg}">
  <td><b>{nid}</b></td><td>{x}</td><td>{y}</td>
  <td><b>{r['FZ']:.1f}</b></td>
  <td>{r['FX']:.1f}</td><td>{r['FY']:.1f}</td>
  <td>{r['MX']:.1f}</td><td>{r['MY']:.1f}</td><td>{r['MZ']:.2f}</td>
</tr>"""

# Build spring rows table — sorted by FZ descending
spring_table_rows = ""
for nid in sorted(rows_spring, key=lambda n: -rows_spring[n]['FZ']):
    r = rows_spring[nid]
    x  = f"{r['X']:.2f}" if r['X'] is not None else "—"
    y  = f"{r['Y']:.2f}" if r['Y'] is not None else "—"
    z  = f"{r['Z']:.2f}" if r['Z'] is not None else "—"
    spring_table_rows += f"""<tr>
  <td>{nid}</td><td>{x}</td><td>{y}</td><td>{z}</td>
  <td><b>{r['FZ']:.1f}</b></td>
  <td>{r['FX']:.1f}</td><td>{r['FY']:.1f}</td>
  <td>{r['MX']:.1f}</td><td>{r['MY']:.1f}</td>
</tr>"""

tot_fx = sum(r['FX'] for r in reactions.values())
tot_fy = sum(r['FY'] for r in reactions.values())
tot_fz_fixed = sum(r['FZ'] for r in rows_fixed.values())

html = f"""<!DOCTYPE html><html><head><meta charset="utf-8">
<title>Model 2 Support Reactions</title>
<style>
  body{{font-family:Arial,sans-serif;font-size:12px;margin:20px}}
  h2{{color:#333}}
  table{{border-collapse:collapse;width:100%;margin-bottom:20px}}
  th{{background:#2c5282;color:white;padding:6px 8px;text-align:center;font-size:11px}}
  td{{padding:4px 8px;border:1px solid #ddd;text-align:right}}
  td:first-child{{text-align:center;font-weight:bold}}
  .meta{{font-size:11px;color:#555;margin:10px 0}}
  img{{max-width:100%;margin:10px 0}}
</style>
</head><body>
<h2>Model 2 — Support Reactions</h2>
<div class="meta">
  Source: <code>new_M/reactions.TXT</code> (exported from STRAP GUI, Model 2)<br>
  <b>Combination: {COMBO_LABEL}</b><br>
  FIXED nodes = columns/walls with X1 X2 X3 restraints (GEOIN002.DAT / RESTRAINTS).<br>
  Spring nodes = spring supports (typically floor-to-floor connections).
</div>

<img src="data:image/png;base64,{map_b64}" alt="Plan map">

<h3>FIXED Support Nodes — Columns &amp; Walls ({len(rows_fixed)} nodes)</h3>
<div class="meta">
  Total FZ (FIXED only): <b>{tot_fz_fixed:.1f} kN</b> |
  Total FZ (all): <b>{total_fz:.1f} kN</b> |
  FZ_max: <b>{fz_max_fixed:.1f} kN</b> (Node {max(rows_fixed, key=lambda n: rows_fixed[n]['FZ'])})
</div>
<table>
<tr><th>Node</th><th>X [m]</th><th>Y [m]</th>
    <th>FZ [kN]</th><th>FX [kN]</th><th>FY [kN]</th>
    <th>MX [kN·m]</th><th>MY [kN·m]</th><th>MZ [kN·m]</th></tr>
{fixed_table_rows}
<tr style="background:#e8e8e8;font-weight:bold">
  <td>TOTAL</td><td>—</td><td>—</td>
  <td>{tot_fz_fixed:.1f}</td>
  <td>{sum(r['FX'] for r in rows_fixed.values()):.1f}</td>
  <td>{sum(r['FY'] for r in rows_fixed.values()):.1f}</td>
  <td>—</td><td>—</td><td>—</td>
</tr>
</table>

<h3>Spring Support Nodes ({len(rows_spring)} nodes)</h3>
<table>
<tr><th>Node</th><th>X [m]</th><th>Y [m]</th><th>Z [m]</th>
    <th>FZ [kN]</th><th>FX [kN]</th><th>FY [kN]</th>
    <th>MX [kN·m]</th><th>MY [kN·m]</th></tr>
{spring_table_rows}
<tr style="background:#e8e8e8;font-weight:bold">
  <td>TOTAL</td><td>—</td><td>—</td><td>—</td>
  <td>{sum(r['FZ'] for r in rows_spring.values()):.1f}</td>
  <td>{sum(r['FX'] for r in rows_spring.values()):.1f}</td>
  <td>{sum(r['FY'] for r in rows_spring.values()):.1f}</td>
  <td>—</td><td>—</td>
</tr>
</table>

<div class="meta" style="margin-top:20px;border-top:1px solid #ccc;padding-top:10px">
  <b>Legend:</b> 🟥 Heavy load (>80% max) | 🟨 Moderate (50–80%) | 🟩 Light (<50%) | 🟦 Uplift (FZ≤0)<br>
  <b>All 6 DOF:</b> FX=X1, FY=X2, FZ=X3 (vertical), MX=X4, MY=X5, MZ=X6
</div>
</body></html>"""

with open(OUT, 'w', encoding='utf-8') as f:
    f.write(html)
print(f"\n✓ Output: {OUT}")
