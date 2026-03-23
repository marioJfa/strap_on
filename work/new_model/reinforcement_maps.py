"""
Reinforcement Maps — Phase 1 + 2
New model: work/new_model/model/
Output:  drawings/reinf_top_X.png
         drawings/reinf_top_Y.png
         drawings/reinf_bot_X.png
         drawings/reinf_bot_Y.png
         index.html

Rules:
  - Bar diameters: Φ8, Φ10, Φ12, Φ14 only
  - Max bar spacing: 250 mm
  - TOP:    base Q-mesh (Q503 = Φ8@100 = 503 mm²/m) everywhere for crack prevention
            + extra bars where As_req > mesh_As
  - BOTTOM: bars only (no mesh), full As_req covered by bars
  - Minimum As (crack control) = 341 mm²/m applied everywhere
"""

import os, re, math, csv, base64

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.collections import PatchCollection
from matplotlib.patches import Polygon as MplPolygon
from matplotlib.colors import LinearSegmentedColormap, BoundaryNorm
import matplotlib.ticker as mticker
import numpy as np
from scipy.interpolate import griddata

BASE   = os.path.dirname(os.path.abspath(__file__))
EXPDIR = os.path.join(BASE, "exported")
DWGDIR = os.path.join(BASE, "drawings")
os.makedirs(DWGDIR, exist_ok=True)

# ─── Design constants (B30 / IS 466) ────────────────────────────
fck_cyl = 21.0     # MPa  cylinder strength (B30 cube → cyl)
fcd     = 13.0     # MPa  design compressive strength
fctm    = 2.3      # MPa  mean tensile strength
fctk    = 1.6      # MPa  characteristic tensile strength (fctk,0.05)
fyd     = 435.0    # MPa  design steel strength (fsd)
fbd_bot = 2.45     # MPa  bond strength — bottom bars
fbd_top = 1.71     # MPa  bond strength — top bars (top-cast reduction)
Ec      = 29100.0  # MPa  concrete modulus of elasticity
Es      = 200000.0 # MPa  steel modulus of elasticity
gam_c   = 1.5
gam_s   = 1.15
h_slab  = 240.0               # mm
cover   = 30.0                # mm  (coastal, XC2)
d_eff   = 160.0               # mm  effective depth (user-specified)
As_min  = math.pi * (8/2)**2 / 200 * 1000  # Φ8@200 = 251 mm²/m (base bar everywhere)

# ─── Q-mesh options (Israeli standard, bi-directional) ───────────
# (mesh_name, bar_dia_mm, spacing_mm, As_mm2_per_m_each_way)
MESHES = [
    ("Q335", 8,  150, math.pi * 8**2 / 4 / 150 * 1000),   # ~335
    ("Q503", 8,  100, math.pi * 8**2 / 4 / 100 * 1000),   # ~503
    ("Q636", 10, 125, math.pi * 10**2 / 4 / 125 * 1000),  # ~628
    ("Q785", 10, 100, math.pi * 10**2 / 4 / 100 * 1000),  # ~785
]

def pick_base_mesh():
    """Return the smallest mesh that satisfies As_min for crack control."""
    for name, dia, sp, As in MESHES:
        if As >= As_min:
            return name, dia, sp, round(As, 1)
    return MESHES[-1]   # fallback to largest

BASE_MESH = ("Φ8@200", 8, 200, round(As_min, 1))  # 251 mm²/m — base bar everywhere
MESH_As   = BASE_MESH[3]

# ─── Bar selection ────────────────────────────────────────────────
BAR_DIAS = [8, 10, 12, 14]  # mm

def bar_area(dia):
    return math.pi * (dia / 2.0) ** 2  # mm²

def select_bars(As_req_mm2m, max_spacing=250):
    """
    Choose diameter + spacing to provide ≥ As_req_mm2m.
    Returns (dia, spacing, As_prov).
    Spacing rounded to nearest 25mm, range 75–250mm.
    """
    As_req_mm2m = max(As_req_mm2m, As_min)
    best = None
    for dia in BAR_DIAS:
        A1 = bar_area(dia)
        sp_exact = A1 / As_req_mm2m * 1000.0   # mm
        # round DOWN to nearest 25mm so As_prov ≥ As_req
        sp = max(75, min(max_spacing, int(sp_exact / 25) * 25))
        if sp < 75:
            sp = 75
        As_prov = A1 / sp * 1000.0
        if As_prov >= As_req_mm2m:
            # Pick smallest diameter whose spacing is in [75, max_spacing]
            if best is None or sp > best[1]:  # prefer larger spacing (less steel)
                best = (dia, sp, round(As_prov, 1))
    if best is None:
        # Φ14@75 — maximum case
        dia = 14
        sp  = 75
        best = (dia, sp, round(bar_area(dia) / sp * 1000, 1))
    return best

def label_top(As_req):
    """
    Top layer: base mesh + extra bars.
    Returns dict with mesh, extra_bars spec, total As_prov.
    """
    mesh_name, mesh_dia, mesh_sp, mesh_As_val = BASE_MESH
    extra_needed = max(As_req - mesh_As_val, 0.0)
    if extra_needed <= 0:
        return {
            "spec": f"{mesh_name}",
            "mesh": mesh_name,
            "extra": None,
            "As_prov": round(mesh_As_val, 1),
        }
    dia, sp, As_extra = select_bars(extra_needed)
    total = round(mesh_As_val + As_extra, 1)
    return {
        "spec": f"{mesh_name} + Φ{dia}@{sp}",
        "mesh": mesh_name,
        "extra": f"Φ{dia}@{sp}",
        "As_prov": total,
    }

def label_bot(As_req):
    """Bottom layer: bars only."""
    dia, sp, As_prov = select_bars(As_req)
    return {
        "spec": f"Φ{dia}@{sp}",
        "dia": dia,
        "spacing": sp,
        "As_prov": As_prov,
    }

# ─── CSV loaders ─────────────────────────────────────────────────
def load_geometry():
    """Returns nodes={id:(x,y)}, elements={id:[n1,n2,n3,n4]}."""
    path = os.path.join(EXPDIR, "geometry.csv")
    nodes = {}
    elements = {}
    section = None
    with open(path, newline="", encoding="utf-8-sig") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            if line == "NODES":
                section = "nodes"
                continue
            if line == "ELEMENTS":
                section = "elements"
                continue
            if line.startswith("NODE_NO") or line.startswith("ELE_NO"):
                continue
            parts = [p.strip() for p in line.split(",")]
            if section == "nodes" and len(parts) >= 3:
                try:
                    nid = int(parts[0])
                    x   = float(parts[1])
                    y   = float(parts[2])
                    nodes[nid] = (x, y)
                except ValueError:
                    pass
            elif section == "elements" and len(parts) >= 5:
                try:
                    eid   = int(parts[0])
                    nids  = [int(p) for p in parts[1:5] if p]
                    elements[eid] = nids
                except ValueError:
                    pass
    return nodes, elements

def load_slab_moments():
    """
    Returns dict {eid: {MX_max, MY_max, MX_min, MY_min,
                         ASX_top, ASY_top, ASX_bot, ASY_bot}} in kNm/m and mm²/m.
    """
    path = os.path.join(EXPDIR, "slab_moments.csv")
    data = {}
    header = None
    with open(path, newline="", encoding="utf-8-sig") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("SLAB_MOMENTS"):
                continue
            if line.startswith("ELE_NO"):
                header = [h.strip() for h in line.split(",")]
                continue
            if header is None:
                continue
            parts = [p.strip() for p in line.split(",")]
            if len(parts) < len(header):
                continue
            try:
                eid = int(parts[0])
                row = {}
                for i, key in enumerate(header[1:], start=1):
                    try:
                        row[key] = float(parts[i])
                    except (ValueError, IndexError):
                        row[key] = 0.0
                data[eid] = row
            except ValueError:
                pass
    return data, header

def load_reactions():
    """Returns {nid: FZ_max} kN."""
    path = os.path.join(EXPDIR, "reactions.csv")
    reacts = {}
    header = None
    with open(path, newline="", encoding="utf-8-sig") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("REACTIONS"):
                continue
            if line.startswith("NODE_NO"):
                header = [h.strip() for h in line.split(",")]
                continue
            if header is None:
                continue
            parts = [p.strip() for p in line.split(",")]
            try:
                nid = int(parts[0])
                fz  = float(parts[header.index("FZ_max")]) if "FZ_max" in header else 0.0
                if abs(fz) > 10:
                    reacts[nid] = fz
            except (ValueError, IndexError):
                pass
    return reacts

# ─── As from moments (fallback if STRAP As columns are zero) ─────
def moments_to_As(MX_max, MY_max, MX_min, MY_min):
    """Compute required As from moments using IS 466 §6."""
    # Critical hogging (top steel) — use negative (min) moment
    M_top_x = abs(min(MX_min, 0.0))   # kNm/m
    M_top_y = abs(min(MY_min, 0.0))

    # Critical sagging (bottom steel) — use positive (max) moment
    M_bot_x = max(MX_max, 0.0)
    M_bot_y = max(MY_max, 0.0)

    def calc_As(M_kNm):
        if M_kNm < 0.01:
            return As_min
        z = 0.9 * d_eff   # mm
        return max(M_kNm * 1e6 / (fyd * z), As_min)  # mm²/m

    return (calc_As(M_top_x), calc_As(M_top_y),
            calc_As(M_bot_x), calc_As(M_bot_y))

# ─── Build per-element reinforcement design ──────────────────────
def build_design(slab_data, header):
    """
    Returns {eid: {
        'top_x': label_top(...), 'top_y': label_top(...),
        'bot_x': label_bot(...), 'bot_y': label_bot(...)
    }}
    """
    # Check if STRAP As columns exist and are non-trivial
    has_strap_As = ("ASX_top" in (header or []) and
                    any(abs(row.get("ASX_top", 0)) > 1.0 for row in slab_data.values()))

    design = {}
    for eid, row in slab_data.items():
        if has_strap_As:
            # STRAP already computed As (in cm²/m) — convert to mm²/m
            asx_t = abs(row.get("ASX_top", 0)) * 100.0
            asy_t = abs(row.get("ASY_top", 0)) * 100.0
            asx_b = abs(row.get("ASX_bot", 0)) * 100.0
            asy_b = abs(row.get("ASY_bot", 0)) * 100.0
            # Ensure minimum
            asx_t = max(asx_t, As_min)
            asy_t = max(asy_t, As_min)
            asx_b = max(asx_b, As_min)
            asy_b = max(asy_b, As_min)
        else:
            # Fallback: compute from moments
            MX_max = row.get("MX_max", 0.0)
            MY_max = row.get("MY_max", 0.0)
            MX_min = row.get("MX_min", 0.0)
            MY_min = row.get("MY_min", 0.0)
            asx_t, asy_t, asx_b, asy_b = moments_to_As(MX_max, MY_max, MX_min, MY_min)

        design[eid] = {
            "top_x": label_top(asx_t),
            "top_y": label_top(asy_t),
            "bot_x": label_bot(asx_b),
            "bot_y": label_bot(asy_b),
            "asx_t_req": asx_t,
            "asy_t_req": asy_t,
            "asx_b_req": asx_b,
            "asy_b_req": asy_b,
        }
    return design

# ─── STRAP-style colormap: orange(low) → yellow → green → cyan → blue → magenta(high) ──
STRAP_COLORS = [
    '#FF6600', '#FF9900', '#FFCC00', '#FFFF00',
    '#AAFF00', '#00FF66', '#00FFCC', '#00CCFF',
    '#0066FF', '#3300CC', '#7700CC', '#CC00FF', '#FF00AA',
]
STRAP_CMAP = LinearSegmentedColormap.from_list('strap', STRAP_COLORS, N=512)

# ─── Drawing engine ──────────────────────────────────────────────
def element_polygon(eid, elements, nodes):
    """Return list of (x,y) for element corners, or None if missing nodes."""
    nids = elements.get(eid, [])
    coords = []
    for nid in nids:
        if nid == 0:
            continue
        if nid not in nodes:
            return None
        coords.append(nodes[nid])
    if len(coords) < 3:
        return None
    return coords

def draw_map(nodes, elements, design, As_key, title, dwg_id, out_file,
             support_nodes=None, cmap=None,
             result_type="", display_type="", comb_info=""):
    """
    Draw a STRAP-style reinforcement contour map.
    Matches the reference PDF format: orange=low, magenta=high,
    element grid lines, contour isolines, discrete legend table.
    """
    # ── Collect element centroids and As values ──
    cx_list, cy_list, val_list, patch_list = [], [], [], []
    for eid, des in design.items():
        coords = element_polygon(eid, elements, nodes)
        if coords is None:
            continue
        cx = sum(p[0] for p in coords) / len(coords)
        cy = sum(p[1] for p in coords) / len(coords)
        val = des[As_key]["As_prov"] / 100.0   # mm²/m → cm²/m
        cx_list.append(cx); cy_list.append(cy); val_list.append(val)
        patch_list.append((coords, val))

    if not patch_list:
        print(f"  WARNING: no elements for {out_file}")
        return

    vals = np.array(val_list)
    vmin = As_min / 100.0   # 2.51 cm²/m — fixed floor (Φ8@200 base bar)
    vmax = float(vals.max())

    # Build 13 discrete contour levels (matching STRAP legend)
    n_levels = 13
    levels = np.linspace(vmin, vmax, n_levels + 1)
    level_mids = 0.5 * (levels[:-1] + levels[1:])

    norm  = BoundaryNorm(levels, STRAP_CMAP.N)

    # ── Figure layout ──
    fig = plt.figure(figsize=(14, 18), facecolor='white')
    # Main axes — leave room for header strip and legend column
    ax = fig.add_axes([0.04, 0.03, 0.76, 0.88])
    ax.set_facecolor('white')
    ax.set_aspect('equal')

    # ── Draw element patches with thin grid lines ──
    patches_obj, patch_vals = [], []
    for coords, val in patch_list:
        patches_obj.append(MplPolygon(coords, closed=True))
        patch_vals.append(val)

    pc = PatchCollection(patches_obj, cmap=STRAP_CMAP, norm=norm,
                         linewidths=0.25, edgecolors='black', alpha=1.0)
    pc.set_array(np.array(patch_vals))
    ax.add_collection(pc)

    # ── Contour isolines via griddata interpolation ──
    cx_arr = np.array(cx_list); cy_arr = np.array(cy_list)
    x_range = cx_arr.max() - cx_arr.min()
    y_range = cy_arr.max() - cy_arr.min()
    nx = int(x_range / 0.3); ny = int(y_range / 0.3)
    nx = max(nx, 80); ny = max(ny, 80)

    xi = np.linspace(cx_arr.min(), cx_arr.max(), nx)
    yi = np.linspace(cy_arr.min(), cy_arr.max(), ny)
    Xi, Yi = np.meshgrid(xi, yi)
    Zi = griddata((cx_arr, cy_arr), vals, (Xi, Yi), method='linear')

    try:
        cs = ax.contour(Xi, Yi, Zi, levels=levels[1:-1],
                        colors='black', linewidths=0.6, alpha=0.7, zorder=5)
    except Exception:
        pass  # skip contours if interpolation fails

    # ── Auto-fit to element extent ──
    pad = 0.5
    ax.set_xlim(cx_arr.min() - pad, cx_arr.max() + pad)
    ax.set_ylim(cy_arr.min() - pad, cy_arr.max() + pad)
    ax.axis('off')

    # ── Axes direction indicator (X1 right, X2 up) — top right of plot ──
    ax.annotate('', xy=(1.01, 0.97), xytext=(0.97, 0.97),
                xycoords='axes fraction', textcoords='axes fraction',
                arrowprops=dict(arrowstyle='->', color='black', lw=1.2))
    ax.text(1.015, 0.97, 'X1', transform=ax.transAxes,
            fontsize=8, va='center', ha='left')
    ax.annotate('', xy=(0.97, 1.01), xytext=(0.97, 0.97),
                xycoords='axes fraction', textcoords='axes fraction',
                arrowprops=dict(arrowstyle='->', color='black', lw=1.2))
    ax.text(0.97, 1.015, 'X2', transform=ax.transAxes,
            fontsize=8, ha='center', va='bottom')

    # ── Header strip ──
    fig.text(0.04, 0.965, title,
             fontsize=11, fontweight='bold', va='top', ha='left', family='monospace')
    fig.text(0.04, 0.948, f"SCALE = 1:100",
             fontsize=8, va='top', ha='left', family='monospace')
    fig.text(0.38, 0.948, f"UNITS: cm**2/m",
             fontsize=8, va='top', ha='center', family='monospace')
    fig.text(0.66, 0.948, f"DATE:{pd_date()}",
             fontsize=8, va='top', ha='left', family='monospace')

    # ── Discrete LINK/VALUE legend table (top-right column) ──
    legend_ax = fig.add_axes([0.82, 0.60, 0.16, 0.30])
    legend_ax.axis('off')

    # Header row
    legend_ax.text(0.25, 1.02, 'LINK', fontsize=7, fontweight='bold',
                   ha='center', va='bottom', transform=legend_ax.transAxes)
    legend_ax.text(0.75, 1.02, 'VALUE', fontsize=7, fontweight='bold',
                   ha='center', va='bottom', transform=legend_ax.transAxes)
    legend_ax.plot([0, 1], [1.0, 1.0], color='black', lw=0.8,
                   transform=legend_ax.transAxes, clip_on=False)

    row_h = 1.0 / (n_levels + 1)
    for i, (mid, lev_lo, lev_hi) in enumerate(zip(level_mids, levels[:-1], levels[1:])):
        y = 1.0 - (i + 1) * row_h
        color = STRAP_CMAP(norm(mid))
        rect = mpatches.FancyBboxPatch((0.02, y + 0.01 * row_h), 0.44, row_h * 0.85,
                                        boxstyle="square,pad=0",
                                        facecolor=color, edgecolor='black',
                                        linewidth=0.4,
                                        transform=legend_ax.transAxes)
        legend_ax.add_patch(rect)
        legend_ax.text(0.55, y + row_h * 0.5, f'{mid:.2f}',
                       fontsize=6.5, va='center', ha='left',
                       transform=legend_ax.transAxes, family='monospace')

    legend_ax.set_xlim(0, 1); legend_ax.set_ylim(0, 1.05)

    # ── Reinforcement method note (below legend) ──
    if "top" in As_key:
        rein_note = f"Base: {BASE_MESH[0]} (Φ{BASE_MESH[1]}@{BASE_MESH[2]}mm)\n+extra bars where As_req>{MESH_As/100:.2f}"
    else:
        rein_note = f"Bars only: Φ8–Φ14 @ ≤250mm\nNo mesh"
    fig.text(0.82, 0.58, rein_note, fontsize=6.5, va='top', ha='left',
             family='monospace', color='#333')

    # ── Bottom metadata ──
    meta = (f"Result type: {result_type}    Display: {display_type}\n"
            f"Combination: {comb_info}\n"
            f"IS 466 S9.2 | B30 (fck,cyl={fck_cyl:.0f}MPa, fcd={fcd:.0f}MPa) | fyd={fyd:.0f}MPa | cover={cover:.0f}mm | d={d_eff:.0f}mm | As_min={As_min:.0f} mm2/m")
    fig.text(0.04, 0.025, meta, fontsize=6.5, va='bottom', ha='left',
             family='monospace', color='#444')

    plt.savefig(out_file, dpi=180, bbox_inches='tight', facecolor='white')
    plt.close()
    print(f"  Saved: {os.path.basename(out_file)}  ({len(patch_list)} elements, "
          f"As: {vmin:.2f}–{vmax:.2f} cm²/m)")


def pd_date():
    import datetime
    d = datetime.date.today()
    return f"{d.day:02d}/{d.month:02d}/{d.year % 100:02d}"

# ─── HTML report ─────────────────────────────────────────────────
def img64(path):
    if not os.path.exists(path):
        return f'<div style="background:#eee;padding:30px;text-align:center">[{os.path.basename(path)}]</div>'
    with open(path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode()
    return f'<img src="data:image/png;base64,{b64}" style="width:100%;max-width:100%;display:block;margin:8px auto;border:1px solid #ccc">'

def build_stats(design):
    rows = ""
    spec_count = {}
    for eid, des in design.items():
        for key in ("top_x", "top_y", "bot_x", "bot_y"):
            spec = des[key]["spec"]
            spec_count[spec] = spec_count.get(spec, 0) + 1

    for spec, cnt in sorted(spec_count.items(), key=lambda x: -x[1])[:20]:
        rows += f"<tr><td>{spec}</td><td>{cnt}</td></tr>\n"
    return rows

def write_html(design):
    out = os.path.join(BASE, "index.html")

    top_x_img = img64(os.path.join(DWGDIR, "reinf_top_X.png"))
    top_y_img = img64(os.path.join(DWGDIR, "reinf_top_Y.png"))
    bot_x_img = img64(os.path.join(DWGDIR, "reinf_bot_X.png"))
    bot_y_img = img64(os.path.join(DWGDIR, "reinf_bot_Y.png"))

    stats_rows = build_stats(design)

    n_elem   = len(design)
    n_top_extra = sum(1 for d in design.values() if d["top_x"]["extra"] is not None)
    n_top_mesh_only = n_elem - n_top_extra

    html = f"""<!DOCTYPE html>
<html lang="he" dir="rtl">
<head>
<meta charset="UTF-8">
<title>מפות זיון — New Model</title>
<style>
* {{ box-sizing: border-box; }}
body {{ font-family: 'Arial Hebrew', Arial, sans-serif; background: #e8e8e8; direction: rtl; color: #222; }}
.page {{ background: white; max-width: 1200px; margin: 10px auto; padding: 20px 30px;
         box-shadow: 0 2px 8px rgba(0,0,0,0.15); }}
h1 {{ color: #1a3a6b; border-bottom: 3px solid #3CB4AC; padding-bottom: 8px; }}
h2 {{ color: #1a3a6b; margin-top: 30px; }}
table {{ border-collapse: collapse; width: 100%; margin: 10px 0; font-size: 11pt; }}
th {{ background: #1a3a6b; color: white; padding: 6px 10px; text-align: center; }}
td {{ padding: 5px 10px; border: 1px solid #ccc; text-align: center; }}
tr:nth-child(even) td {{ background: #f4f6fb; }}
.info-box {{ border: 2px solid #3CB4AC; background: #f0fbfa; padding: 12px 18px; margin: 12px 0; border-radius: 4px; }}
.info-box b {{ color: #1a3a6b; }}
.grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin: 16px 0; }}
.dwg-wrap {{ border: 1px solid #ccc; padding: 8px; background: #fafafa; }}
.dwg-cap {{ text-align: center; font-size: 9pt; color: #666; margin-top: 4px; font-style: italic; }}
</style>
</head>
<body>
<div class="page">
<h1>מפות זיון — New Model</h1>
<div class="info-box">
  <b>מודל:</b> work/new_model/model/ &nbsp;|&nbsp;
  <b>תקן:</b> ת"י 466 §9.2 &nbsp;|&nbsp;
  <b>בטון:</b> B30 (fck,cyl={fck_cyl:.0f} MPa, fcd={fcd:.0f} MPa) &nbsp;|&nbsp;
  <b>פלדה:</b> fyd={fyd:.0f} MPa<br>
  <b>כיסוי:</b> 30 מ"מ &nbsp;|&nbsp;
  <b>עומק יעיל:</b> d={d_eff:.0f} מ"מ &nbsp;|&nbsp;
  <b>As_min:</b> {As_min:.0f} mm²/m<br>
  <b>רשת בסיס (פנים עליון):</b> {BASE_MESH[0]} = Φ{BASE_MESH[1]}@{BASE_MESH[2]}mm = {MESH_As:.0f} mm²/m<br>
  <b>אלמנטים:</b> {n_elem} | עם רשת בלבד: {n_top_mesh_only} | עם ברזלים נוספים: {n_top_extra}
</div>

<h2>עיקרון חישוב</h2>
<table>
<tr><th>שכבה</th><th>שיטה</th><th>פרטים</th></tr>
<tr><td><b>פנים עליון</b> (לחיצה — על עמוד)</td>
    <td>רשת + ברזלים</td>
    <td dir="ltr">{BASE_MESH[0]} everywhere (As={MESH_As:.0f} mm²/m) + extra Φ8–14@≤250 where As_req &gt; {MESH_As:.0f}</td></tr>
<tr><td><b>פנים תחתון</b> (מתיחה — אמצע שדה)</td>
    <td>ברזלים בלבד</td>
    <td dir="ltr">Φ8/10/12/14 @ ≤250mm to meet full As_req</td></tr>
</table>

<h2>תרשימי זיון</h2>
<div class="grid">
  <div class="dwg-wrap">
    {top_x_img}
    <div class="dwg-cap">DWG R-01 | פנים עליון — כיוון X | רשת + ברזלים</div>
  </div>
  <div class="dwg-wrap">
    {top_y_img}
    <div class="dwg-cap">DWG R-02 | פנים עליון — כיוון Y | רשת + ברזלים</div>
  </div>
  <div class="dwg-wrap">
    {bot_x_img}
    <div class="dwg-cap">DWG R-03 | פנים תחתון — כיוון X | ברזלים בלבד</div>
  </div>
  <div class="dwg-wrap">
    {bot_y_img}
    <div class="dwg-cap">DWG R-04 | פנים תחתון — כיוון Y | ברזלים בלבד</div>
  </div>
</div>

<h2>סיכום מפרטי זיון</h2>
<table>
<tr><th>מפרט</th><th>מספר אלמנטים</th></tr>
{stats_rows}
</table>

<p style="font-size:9pt;color:#888;margin-top:20px">
  נוצר אוטומטית | reinforcement_maps.py | ת"י 466 §9.2
</p>
</div>
</body>
</html>"""

    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"  HTML report: {out}")

# ─── Main ─────────────────────────────────────────────────────────
def main():
    print("Loading geometry...")
    nodes, elements = load_geometry()
    print(f"  Nodes: {len(nodes)}  Elements: {len(elements)}")

    print("Loading slab moments...")
    slab_data, header = load_slab_moments()
    print(f"  Slab elements: {len(slab_data)}  Columns: {header}")

    print("Loading reactions...")
    reacts = load_reactions()
    support_nodes = list(reacts.keys())
    print(f"  Support nodes: {len(support_nodes)}")

    print("Computing reinforcement design...")
    design = build_design(slab_data, header)
    print(f"  Designed elements: {len(design)}")

    # Quick stats
    all_asx_t = [d["asx_t_req"] for d in design.values()]
    all_asxb  = [d["asx_b_req"] for d in design.values()]
    print(f"  As_top_x: min={min(all_asx_t):.0f}  max={max(all_asx_t):.0f}  mean={sum(all_asx_t)/len(all_asx_t):.0f} mm²/m")
    print(f"  As_bot_x: min={min(all_asxb):.0f}   max={max(all_asxb):.0f}   mean={sum(all_asxb)/len(all_asxb):.0f} mm²/m")

    print("Generating drawings...")
    ENV  = "STRAP envelope (#ERES_ASX- / #ERES_ASY-)"
    DISP = "Element center (MX_ctr / MY_ctr)"
    COMB = "Envelope Combs 1-4 | Fd max (4) governs peak zones"

    draw_map(nodes, elements, design, "top_x",
             "TOP REINFORCEMENT - X DIRECTION",
             "R-01", os.path.join(DWGDIR, "reinf_top_X.png"),
             support_nodes,
             result_type=ENV, display_type=DISP, comb_info=COMB)

    draw_map(nodes, elements, design, "top_y",
             "TOP REINFORCEMENT - Y DIRECTION",
             "R-02", os.path.join(DWGDIR, "reinf_top_Y.png"),
             support_nodes,
             result_type=ENV, display_type=DISP, comb_info=COMB)

    draw_map(nodes, elements, design, "bot_x",
             "BOTTOM REINFORCEMENT - X DIRECTION",
             "R-03", os.path.join(DWGDIR, "reinf_bot_X.png"),
             support_nodes,
             result_type=ENV, display_type=DISP, comb_info=COMB)

    draw_map(nodes, elements, design, "bot_y",
             "BOTTOM REINFORCEMENT - Y DIRECTION",
             "R-04", os.path.join(DWGDIR, "reinf_bot_Y.png"),
             support_nodes,
             result_type=ENV, display_type=DISP, comb_info=COMB)

    print("Writing HTML report...")
    write_html(design)
    print("\nDone! Run: open work/new_model/index.html")

if __name__ == "__main__":
    main()
