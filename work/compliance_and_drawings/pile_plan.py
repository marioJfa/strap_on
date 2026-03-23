"""
pile_plan.py  —  Pile Plan + Pile Schedule
Project: 14-Story RC Building, Netanya — Aya_Strap
IS 940 Part 1 + IS 466/2 §31.2 | K=1.5 | S1=0.04g (engineer-confirmed)

Strategy:
  - Support clusters from Comb 1 (service) FZ > 10 kN at Z=0 ground floor
  - Reactions from Model 1 (single floor) × 14 floors
  - Multi-pile clusters where P_service exceeds single-pile capacity
  - Pile selection: smallest D from geotechnical table satisfying P_service/n_piles

Outputs:
  drawings/pile_plan.png        annotated pile plan (all clusters)
  drawings/pile_plan.dxf        DXF R2010
  drawings/pile_schedule.xlsx   pile schedule with n_piles, utilisation
"""

import os, math, re, subprocess
from collections import defaultdict
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import Circle
import ezdxf

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
ROOT  = os.path.normpath(os.path.join(os.path.dirname(__file__), '..', '..'))
GEOM  = os.path.join(ROOT, 'work', 'exported_building', 'geometry.csv')
REACT = os.path.join(ROOT, 'work', 'exported_building', 'reactions_m1.csv')
OUT   = os.path.join(ROOT, 'work', 'compliance_and_drawings', 'drawings')
os.makedirs(OUT, exist_ok=True)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
N_FLOORS  = 14
COMB_SER  = 1       # Comb 1 = Shirot (service)
FZ_MIN    = 10.0    # kN — minimum single-node reaction to be considered a support
NBR_R     = 0.6     # m  — clustering radius

# Geotechnical capacity table (IS 940, site CFA pile programme)
# (D_mm, L_m, P_allow_tf, P_allow_kN)
GEOTECH = [
    (600,  12,  80,   785),
    (600,  14,  89,   873),
    (700,  14, 110,  1079),
    (700,  16, 121,  1187),
    (800,  16, 144,  1412),
    (800,  18, 157,  1540),
    (900,  18, 184,  1805),
    (900,  20, 198,  1942),
    (1000, 20, 228,  2237),
    (1000, 22, 243,  2383),
    (1100, 22, 276,  2707),
    (1100, 24, 294,  2883),
    (1200, 24, 330,  3237),
    (1300, 26, 388,  3806),
    (1400, 28, 451,  4424),
    (1500, 30, 518,  5081),
]
MAX_PILE_KN = GEOTECH[-1][3]   # 5081 kN — max single pile

def select_pile(p_per_pile_kn):
    """Return (D_mm, L_m, P_allow_tf, P_allow_kN) — smallest pile that fits."""
    for row in GEOTECH:
        if p_per_pile_kn <= row[3]:
            return row
    return GEOTECH[-1]

# ---------------------------------------------------------------------------
# 1. Load node coordinates (ground floor Z=0)
# ---------------------------------------------------------------------------
print("Loading geometry...")
nodes = {}
with open(GEOM) as f:
    for line in f:
        p = line.strip().split(',')
        try:
            nid, x, y, z = int(p[0]), float(p[1]), float(p[2]), float(p[3])
            if abs(z) < 0.01:
                nodes[nid] = (x, y)
        except:
            pass
print(f"  Ground-floor nodes: {len(nodes)}")

# ---------------------------------------------------------------------------
# 2. Load Comb 1 reactions
# ---------------------------------------------------------------------------
print("Loading Comb 1 (service) reactions...")
comb1_fz = {}
in_combo = False
with open(REACT) as f:
    for line in f:
        line = line.strip()
        if line == 'REACTIONS_BY_COMBINATION':
            in_combo = True; continue
        if not in_combo or not line or line.startswith('NODE'):
            continue
        p = line.split(',')
        try:
            nid, cno, fz = int(p[0]), int(p[1]), float(p[4])
            if cno == COMB_SER and nid in nodes and fz > FZ_MIN:
                comb1_fz[nid] = fz
        except:
            pass
print(f"  Support nodes FZ>{FZ_MIN}kN: {len(comb1_fz)}")

# ---------------------------------------------------------------------------
# 3. Cluster nodes (union-find, radius 0.6m)
# ---------------------------------------------------------------------------
print("Clustering...")
sup = sorted(comb1_fz.keys())
parent = {n: n for n in sup}

def find(n):
    while parent[n] != n:
        parent[n] = parent[parent[n]]
        n = parent[n]
    return n

def union(a, b):
    parent[find(a)] = find(b)

for i, a in enumerate(sup):
    xa, ya = nodes[a]
    for b in sup[i + 1:]:
        xb, yb = nodes[b]
        if (xa - xb) ** 2 + (ya - yb) ** 2 <= NBR_R ** 2:
            union(a, b)

clusters = defaultdict(list)
for n in sup:
    clusters[find(n)].append(n)
print(f"  Clusters: {len(clusters)}")

# ---------------------------------------------------------------------------
# 4. Per-cluster: loads, pile selection, n_piles
# ---------------------------------------------------------------------------
print("Computing loads and selecting piles...")
results = []
for rep, members in clusters.items():
    xs = [nodes[n][0] for n in members]
    ys = [nodes[n][1] for n in members]
    cx, cy = float(np.mean(xs)), float(np.mean(ys))
    xmin, xmax = float(min(xs)), float(max(xs))
    ymin, ymax = float(min(ys)), float(max(ys))

    # Cluster geometry span (for wall drawing)
    span_x = xmax - xmin
    span_y = ymax - ymin

    # Service load: sum of all cluster nodes × 14 floors
    p_1f   = sum(comb1_fz.get(n, 0.0) for n in members)
    p_kn   = p_1f * N_FLOORS
    p_tf   = p_kn / 9.81

    # Type: isolated column (1 node) vs wall (multi-node cluster)
    if len(members) == 1:
        etype = 'COL'
    elif max(span_x, span_y) < 1.5:
        etype = 'WALL'      # short wall segment
    else:
        etype = 'CORE'      # large core wall

    # Number of piles needed
    n_piles = math.ceil(p_kn / MAX_PILE_KN) if p_kn > 0 else 1
    n_piles = max(1, n_piles)

    # Select pile diameter for p_kn / n_piles per pile
    pile = select_pile(p_kn / n_piles)
    D_mm, L_m, P_allow_tf, P_allow_kN = pile

    # Actual utilisation
    util = p_kn / (n_piles * P_allow_kN) if P_allow_kN > 0 else 0.0

    results.append({
        'rep': rep, 'members': members,
        'cx': cx, 'cy': cy,
        'xmin': xmin, 'xmax': xmax, 'ymin': ymin, 'ymax': ymax,
        'span_x': span_x, 'span_y': span_y,
        'type': etype, 'n_nodes': len(members),
        'P_1f_kN': p_1f, 'P_service_kN': p_kn, 'P_service_tf': p_tf,
        'n_piles': n_piles,
        'D_mm': D_mm, 'L_m': L_m,
        'P_allow_tf': P_allow_tf, 'P_allow_kN': P_allow_kN,
        'total_capacity_kN': n_piles * P_allow_kN,
        'util': util,
    })

results.sort(key=lambda r: (-r['cy'], r['cx']))
for i, r in enumerate(results):
    r['id'] = i + 1

# Stats
col_r  = [r for r in results if r['type'] == 'COL']
wall_r = [r for r in results if r['type'] == 'WALL']
core_r = [r for r in results if r['type'] == 'CORE']
total_piles = sum(r['n_piles'] for r in results)

print(f"  COL clusters : {len(col_r)}")
print(f"  WALL clusters: {len(wall_r)}")
print(f"  CORE clusters: {len(core_r)}")
print(f"  Total pile count: {total_piles}")
print(f"  Max P_service: {max(r['P_service_kN'] for r in results):.0f} kN")
print(f"  Max n_piles:   {max(r['n_piles'] for r in results)}")
print(f"  Max util:      {max(r['util'] for r in results):.3f}")
print(f"  Passes (util≤1): {sum(1 for r in results if r['util']<=1.0)}/{len(results)}")

# ---------------------------------------------------------------------------
# 5. Pile plan PNG
# ---------------------------------------------------------------------------
print("Drawing pile plan...")

# Colour by element type
TYPE_COLOR = {'COL': '#2166AC', 'WALL': '#4DAC26', 'CORE': '#D01C1C'}
TYPE_LABEL = {
    'COL':  'Isolated Column',
    'WALL': 'Wall Segment',
    'CORE': 'Core Wall',
}

fig, ax = plt.subplots(figsize=(16, 22), dpi=150)
fig.patch.set_facecolor('#F5F5F5')
ax.set_facecolor('#FAFAFA')

for r in results:
    cx, cy   = r['cx'], r['cy']
    D_m      = r['D_mm'] / 1000
    color    = TYPE_COLOR[r['type']]
    n_piles  = r['n_piles']
    radius   = max(D_m / 2, 0.25)   # visual min radius 0.25m

    if r['type'] == 'COL':
        circ = Circle((cx, cy), radius, linewidth=1.5,
                      edgecolor='#111', facecolor=color, alpha=0.80, zorder=4)
        ax.add_patch(circ)
    else:
        # Draw rectangle spanning the wall footprint (min 0.5m in each direction)
        w = max(r['span_x'], D_m, 0.4)
        h = max(r['span_y'], D_m, 0.4)
        rect = plt.Rectangle((cx - w/2, cy - h/2), w, h,
                              linewidth=1.5, edgecolor='#111',
                              facecolor=color, alpha=0.70, zorder=4)
        ax.add_patch(rect)

    # Annotation text
    if n_piles == 1:
        ann = f"Ø{r['D_mm']}\nL={r['L_m']}m\n{r['P_service_tf']:.0f}tf"
    else:
        ann = f"{n_piles}×Ø{r['D_mm']}\nL={r['L_m']}m\n{r['P_service_tf']:.0f}tf"

    fs = 4.5 if len(results) > 50 else 5.5
    ann_y = cy + max(radius, h/2 if r['type'] != 'COL' else 0) + 0.15
    ax.text(cx, ann_y, ann, ha='center', va='bottom', fontsize=fs,
            color='#111', zorder=6,
            bbox=dict(boxstyle='round,pad=0.12', facecolor='white',
                      edgecolor='none', alpha=0.80))

# Pile ID label (small, inside symbol)
for r in results:
    ax.text(r['cx'], r['cy'], str(r['id']),
            ha='center', va='center', fontsize=3.5,
            color='white', fontweight='bold', zorder=7)

# Axes
x_all = [r['cx'] for r in results]
y_all = [r['cy'] for r in results]
mg = 1.5
ax.set_xlim(min(x_all) - mg, max(x_all) + mg)
ax.set_ylim(min(y_all) - mg, max(y_all) + mg)
ax.set_aspect('equal')
ax.set_xlabel('X (m)', fontsize=9)
ax.set_ylabel('Y (m)', fontsize=9)
ax.grid(True, linestyle='--', linewidth=0.35, color='#CCCCCC', alpha=0.7)
ax.tick_params(labelsize=7)

# Legend
legend_patches = [
    mpatches.Patch(facecolor=TYPE_COLOR[t], edgecolor='#333',
                   label=f'{TYPE_LABEL[t]}  ({sum(1 for r in results if r["type"]==t)} clusters)')
    for t in ['COL', 'WALL', 'CORE']
]
legend_patches.append(mpatches.Patch(facecolor='white', edgecolor='none',
    label=f'Total piles: {total_piles}'))
ax.legend(handles=legend_patches, loc='upper right', fontsize=7.5,
          framealpha=0.9, title='Element type', title_fontsize=7.5)

# Title block
ax.set_title(
    'PILE PLAN — תכנית יסודות כלונסאות\n'
    '14-Story RC Building, Netanya  |  IS 940 + IS 466/2 §31.2\n'
    f'CFA Bored Piles  |  B-30  |  B400  |  cover=60mm  |  '
    f'{len(results)} clusters  |  {total_piles} total piles',
    fontsize=9, pad=10, fontweight='bold'
)
ax.text(min(x_all) - mg + 0.1, min(y_all) - mg + 0.1,
        f'Service load: Comb 1 × {N_FLOORS} floors  |  FZ threshold >{FZ_MIN} kN',
        fontsize=6, color='#555')

plt.tight_layout()
png_path = os.path.join(OUT, 'pile_plan.png')
plt.savefig(png_path, dpi=150, bbox_inches='tight')
plt.close()
print(f"  PNG → {png_path}")

# ---------------------------------------------------------------------------
# 6. DXF export
# ---------------------------------------------------------------------------
print("Exporting DXF...")
doc = ezdxf.new(dxfversion='R2010')
doc.header['$INSUNITS'] = 6   # metres
msp = doc.modelspace()

for lname, color in [('PILE_COL', 3), ('PILE_WALL', 5), ('PILE_CORE', 1),
                      ('PILE_ANN', 7), ('GRID', 8)]:
    doc.layers.new(lname, dxfattribs={'color': color})

for r in results:
    cx, cy = r['cx'], r['cy']
    D_m    = r['D_mm'] / 1000
    layer  = f'PILE_{r["type"]}'

    if r['type'] == 'COL':
        msp.add_circle((cx, cy), D_m / 2, dxfattribs={'layer': layer})
    else:
        w = max(r['span_x'], D_m, 0.4)
        h = max(r['span_y'], D_m, 0.4)
        pts = [(cx-w/2, cy-h/2), (cx+w/2, cy-h/2),
               (cx+w/2, cy+h/2), (cx-w/2, cy+h/2), (cx-w/2, cy-h/2)]
        msp.add_lwpolyline(pts, dxfattribs={'layer': layer})

    np_s = f'{r["n_piles"]}×' if r['n_piles'] > 1 else ''
    ann  = f'#{r["id"]} {np_s}Ø{r["D_mm"]} L={r["L_m"]}m P={r["P_service_tf"]:.0f}tf'
    msp.add_text(ann, dxfattribs={
        'layer': 'PILE_ANN', 'height': 0.20,
        'insert': (cx, cy + D_m / 2 + 0.20),
    })

dxf_path = os.path.join(OUT, 'pile_plan.dxf')
doc.saveas(dxf_path)
print(f"  DXF → {dxf_path}")

# ---------------------------------------------------------------------------
# 7. Pile schedule XLSX
# ---------------------------------------------------------------------------
print("Writing pile schedule XLSX...")
try:
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = 'Pile Schedule'

    thin   = Side(style='thin', color='AAAAAA')
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    center = Alignment(horizontal='center', vertical='center', wrap_text=True)

    hdr_fill  = PatternFill('solid', fgColor='1F4E79')
    hdr_font  = Font(bold=True, color='FFFFFF', size=9)
    ok_fill   = PatternFill('solid', fgColor='C6EFCE')
    warn_fill = PatternFill('solid', fgColor='FFEB9C')
    fail_fill = PatternFill('solid', fgColor='FFC7CE')
    alt_fill  = PatternFill('solid', fgColor='EBF5FB')

    # Title rows
    ws.merge_cells('A1:N1')
    c = ws['A1']
    c.value = 'PILE SCHEDULE — לוח יתדות  |  14-Story RC Building, Netanya'
    c.font = Font(bold=True, size=11, color='1F4E79')
    c.alignment = Alignment(horizontal='center')

    ws.merge_cells('A2:N2')
    c = ws['A2']
    c.value = (f'IS 940 + IS 466/2 §31.2  |  CFA Bored Piles  |  B-30  |  cover_pile=60mm  |  '
               f'Service = Comb 1 × {N_FLOORS} floors')
    c.font = Font(italic=True, size=8, color='444444')
    c.alignment = Alignment(horizontal='center')

    headers = [
        'ID', 'Type', 'X\n(m)', 'Y\n(m)', 'N\nnodes',
        'P_service\n(kN)', 'P_service\n(tf)',
        'n_piles', 'D\n(mm)', 'L\n(m)',
        'P_allow\n(tf)', 'Cap_total\n(kN)',
        'Util', 'Status',
    ]
    col_w = [5, 6, 7, 7, 6, 10, 10, 7, 7, 6, 10, 11, 7, 8]

    for col, (h, w) in enumerate(zip(headers, col_w), 1):
        cell = ws.cell(row=3, column=col, value=h)
        cell.fill = hdr_fill; cell.font = hdr_font
        cell.alignment = center; cell.border = border
        ws.column_dimensions[get_column_letter(col)].width = w
    ws.row_dimensions[3].height = 32

    for row_i, r in enumerate(results, 4):
        util   = r['util']
        status = '✓ PASS' if util <= 1.0 else '⚠ REVIEW'
        sfill  = ok_fill if util <= 1.0 else (warn_fill if util <= 1.10 else fail_fill)
        rfill  = alt_fill if row_i % 2 == 0 else None

        np_s = f"{r['n_piles']}×Ø{r['D_mm']}" if r['n_piles'] > 1 else f"Ø{r['D_mm']}"

        vals = [
            r['id'], r['type'],
            round(r['cx'], 2), round(r['cy'], 2), r['n_nodes'],
            round(r['P_service_kN'], 0), round(r['P_service_tf'], 1),
            r['n_piles'], r['D_mm'], r['L_m'],
            r['P_allow_tf'], round(r['total_capacity_kN'], 0),
            round(util, 3), status,
        ]
        for col, v in enumerate(vals, 1):
            cell = ws.cell(row=row_i, column=col, value=v)
            cell.border = border
            cell.alignment = center
            cell.font = Font(size=8)
            if col == 14:
                cell.fill = sfill
            elif rfill:
                cell.fill = rfill

    # Summary block
    sr = len(results) + 5
    ws.cell(row=sr, column=1, value='SUMMARY').font = Font(bold=True, size=10)
    sr += 1
    summaries = [
        ('Total clusters',       len(results)),
        ('  COL clusters',       len(col_r)),
        ('  WALL clusters',      len(wall_r)),
        ('  CORE clusters',      len(core_r)),
        ('Total piles',          total_piles),
        ('Max P_service (kN)',   round(max(r['P_service_kN'] for r in results), 0)),
        ('Max n_piles / cluster',max(r['n_piles'] for r in results)),
        ('Max pile D (mm)',       max(r['D_mm'] for r in results)),
        ('Max utilisation',       round(max(r['util'] for r in results), 3)),
        ('Clusters util > 1.0',  sum(1 for r in results if r['util'] > 1.0)),
    ]
    for label, val in summaries:
        ws.cell(row=sr, column=1, value=label).font = Font(size=9, bold='Total' in label)
        ws.cell(row=sr, column=2, value=val).font = Font(size=9)
        sr += 1

    # Diameter breakdown
    sr += 1
    ws.cell(row=sr, column=1, value='Piles by diameter').font = Font(bold=True, size=9)
    sr += 1
    by_d = defaultdict(int)
    for r in results:
        by_d[r['D_mm']] += r['n_piles']
    for D in sorted(by_d):
        ws.cell(row=sr, column=1, value=f'  Ø{D}mm').font = Font(size=8)
        ws.cell(row=sr, column=2, value=by_d[D]).font = Font(size=8)
        sr += 1

    xlsx_path = os.path.join(OUT, 'pile_schedule.xlsx')
    wb.save(xlsx_path)
    print(f"  XLSX → {xlsx_path}")

except ImportError as e:
    print(f"  Skipping XLSX: {e}")

print(f"\nDone.")
print(f"  {len(results)} clusters  |  {total_piles} total piles")
print(f"  pile_plan.png      → {png_path}")
print(f"  pile_plan.dxf      → {dxf_path}")
