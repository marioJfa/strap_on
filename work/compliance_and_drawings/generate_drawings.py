"""
Structural Drawing Generator
Generates engineering-style drawings from STRAP FEM data:
  1. Floor plan with slab zones colored by As (reinforcement map)
  2. Floor plan with deflection contours
  3. Support reaction diagram
  4. Beam moment diagram (selected beams)
  5. Section through typical slab/beam

Reads (read-only):  work/exported/*.csv
Writes:             work/compliance_and_drawings/drawings/*.png
"""

import os, math
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import Polygon, FancyArrow, Rectangle, FancyBboxPatch
from matplotlib.collections import PatchCollection
from matplotlib.colors import Normalize
import matplotlib.cm as cm
import matplotlib.patheffects as pe
import warnings
warnings.filterwarnings("ignore")

BASE    = os.path.join(os.path.dirname(__file__), "..")
EXP     = os.path.join(BASE, "exported")
OUT     = os.path.join(os.path.dirname(__file__), "drawings")
os.makedirs(OUT, exist_ok=True)

# Drawing style constants
TITLE_FONT  = 12
LABEL_FONT  = 8
ANNOT_FONT  = 7
BG          = "#F8F8F8"
GRID_COLOR  = "#CCCCCC"
BEAM_COLOR  = "#444444"
SUPPORT_CLR = "#1a3a6b"
VOID_COLOR  = "#BBBBBB"

# ─── Loaders (same as generate_maps.py but copied to keep independent) ─────

def load_geometry():
    nodes, elems = {}, {}
    section = None
    with open(os.path.join(EXP, "geometry.csv")) as f:
        for line in f:
            line = line.strip()
            if line == "NODES":    section = "nodes"; continue
            if line == "ELEMENTS": section = "elems"; continue
            if not line or line.startswith("NODE_NO") or line.startswith("ELE_NO"): continue
            parts = line.split(",")
            if section == "nodes" and len(parts) >= 3:
                try:
                    nid = int(parts[0])
                    nodes[nid] = (float(parts[1]), float(parts[2]))
                except: pass
            elif section == "elems" and len(parts) >= 5:
                try:
                    eid = int(parts[0])
                    ns = [int(x) for x in parts[1:5] if x.strip() and x.strip() != "0"]
                    t  = float(parts[5]) if len(parts) > 5 else 0.24
                    elems[eid] = {"nodes": ns, "t": t}
                except: pass
    return nodes, elems

def load_slab_moments():
    data = {}
    with open(os.path.join(EXP, "slab_moments.csv")) as f:
        header = None
        for line in f:
            line = line.strip()
            if not line or line.startswith("SLAB_"): continue
            if line.startswith("ELE_NO"):
                header = [h.strip() for h in line.split(",")]; continue
            if header:
                parts = line.split(",")
                try:
                    eid = int(parts[0])
                    data[eid] = {header[i]: float(parts[i].strip()) for i in range(1, len(header)) if i < len(parts)}
                except: pass
    return data

def load_reactions():
    data = {}
    with open(os.path.join(EXP, "reactions.csv")) as f:
        header = None
        for line in f:
            line = line.strip()
            if line == "REACTIONS_BY_COMBINATION": break
            if not line or line.startswith("REACTIONS_"): continue
            if line.startswith("NODE_NO"):
                header = [h.strip() for h in line.split(",")]; continue
            if header:
                parts = line.split(",")
                try:
                    nid = int(parts[0].strip())
                    data[nid] = {header[i]: float(parts[i].strip()) for i in range(1, len(header)) if i < len(parts)}
                except: pass
    return data

def load_deflections():
    data = {}
    with open(os.path.join(EXP, "deflections.csv")) as f:
        header = None; in_env = False
        for line in f:
            line = line.strip()
            if line == "DEFLECTIONS_ENVELOPE": in_env = True; continue
            if line == "DEFLECTIONS_BY_COMBINATION": break
            if not line: continue
            if line.startswith("NODE_NO") and in_env:
                header = [h.strip() for h in line.split(",")]; continue
            if header and in_env:
                parts = line.split(",")
                try:
                    nid = int(parts[0].strip())
                    data[nid] = {header[i]: float(parts[i].strip()) for i in range(1, len(header)) if i < len(parts)}
                except: pass
    return data

def load_beam_forces():
    data = {}
    with open(os.path.join(EXP, "beam_forces.csv")) as f:
        header = None
        for line in f:
            line = line.strip()
            if line == "BEAM_FORCES_BY_COMBINATION": break
            if not line or line.startswith("BEAM_FORCES_"): continue
            if line.startswith("BEAM_NO"):
                header = [h.strip() for h in line.split(",")]; continue
            if header:
                parts = line.split(",")
                try:
                    bid = int(parts[0].strip())
                    data[bid] = {header[i]: float(parts[i].strip()) for i in range(1, len(header)) if i < len(parts)}
                except: pass
    return data

def title_block(ax, title, subtitle, dwg_no, scale="NTS"):
    """Add engineering title block border to an axis."""
    ax.text(0.5, 1.005, title, transform=ax.transAxes,
            fontsize=TITLE_FONT, fontweight="bold", ha="center", va="bottom")
    ax.text(0.5, -0.04, subtitle, transform=ax.transAxes,
            fontsize=LABEL_FONT, ha="center", va="top", color="#555")
    ax.text(1.0, -0.04, f"DWG {dwg_no}  |  Scale: {scale}  |  IS 466 / IS 1225",
            transform=ax.transAxes, fontsize=7, ha="right", va="top", color="#888")

def stats_box(ax, lines):
    text = "\n".join(lines)
    ax.text(0.01, 0.01, text, transform=ax.transAxes, fontsize=7, va="bottom",
            family="monospace",
            bbox=dict(boxstyle="round,pad=0.4", facecolor="white", edgecolor="#ccc", alpha=0.95))

def north_arrow(ax):
    ax.annotate("N", xy=(0.97, 0.92), xytext=(0.97, 0.82),
                xycoords="axes fraction", textcoords="axes fraction",
                fontsize=10, ha="center", fontweight="bold",
                arrowprops=dict(arrowstyle="-|>", color="black", lw=1.5))

# ─── Drawing 1: Slab reinforcement plan (required As top X) ───────────────

def draw_slab_As_plan(nodes, elems, slab, key, label, filename, cmap_name="YlOrRd"):
    print(f"  Drawing: {filename}")
    fig, ax = plt.subplots(figsize=(16, 22))
    fig.patch.set_facecolor("white")
    ax.set_facecolor(BG)
    ax.set_aspect("equal")

    vals, polys = [], []
    for eid, edata in elems.items():
        if eid not in slab: continue
        v = slab[eid].get(key)
        if v is None: continue
        coords = [nodes[n] for n in edata["nodes"] if n in nodes]
        if len(coords) < 3: continue
        polys.append(Polygon(coords, closed=True))
        vals.append(v)

    if not vals:
        print(f"    ✗ No data for {key}")
        plt.close(); return

    vals_arr = np.array(vals)
    vmin = np.percentile(vals_arr, 2)
    vmax = np.percentile(vals_arr, 98)
    if abs(vmax - vmin) < 1e-6: vmax = vmin + 1

    coll = PatchCollection(polys, cmap=cmap_name, linewidths=0, edgecolors="none")
    coll.set_array(vals_arr)
    coll.set_clim(vmin, vmax)
    ax.add_collection(coll)

    cbar = fig.colorbar(coll, ax=ax, fraction=0.025, pad=0.02, shrink=0.85)
    cbar.set_label(f"{label} (cm²/m)", fontsize=10, labelpad=8)
    cbar.ax.tick_params(labelsize=8)

    # Add bar specification contour levels
    levels = np.linspace(vmin, vmax, 6)
    cbar_ax = cbar.ax
    for lv in levels:
        # Convert As (cm²/m) to bar spec: Φ_d @ spacing
        As_mm2m = lv * 100  # cm²/m → mm²/m
        for dia in [8, 10, 12, 14, 16, 20]:
            area_bar = math.pi * (dia/2)**2  # mm²
            spacing  = area_bar / (As_mm2m / 1000) * 1000 if As_mm2m > 0 else 999
            if 80 <= spacing <= 300:
                break
        else:
            dia = 12; spacing = 150

    # Highlight zones by As range
    cmap_obj = cm.get_cmap(cmap_name)
    norm = Normalize(vmin=vmin, vmax=vmax)
    # Add text labels to high-value zones
    # Find centroid of top 5% elements
    threshold = np.percentile(vals_arr, 95)
    for i, (eid, edata) in enumerate(elems.items()):
        if eid not in slab: continue
        v = slab[eid].get(key, 0)
        if v >= threshold:
            coords = [nodes[n] for n in edata["nodes"] if n in nodes]
            if len(coords) < 3: continue
            cx = sum(c[0] for c in coords) / len(coords)
            cy = sum(c[1] for c in coords) / len(coords)
            As_mm2 = v * 100
            # Find bar spec
            for dia in [8, 10, 12, 14, 16, 20]:
                area_bar = math.pi * (dia/2)**2
                spacing = area_bar / (As_mm2 / 1000) * 1000 if As_mm2 > 0 else 999
                if 80 <= spacing <= 300: break
            else: dia = 16; spacing = 125
            if i % 15 == 0:  # label every 15th to avoid clutter
                ax.text(cx, cy, f"Φ{dia}@{int(spacing)}", fontsize=5.5,
                        ha="center", va="center", color="white", fontweight="bold",
                        path_effects=[pe.withStroke(linewidth=1.5, foreground="black")])

    # Support reaction nodes (columns/walls) as triangles
    support_nodes = [nid for nid, row in load_reactions().items()
                     if abs(row.get("FZ_max", 0)) > 50]
    sx = [nodes[n][0] for n in support_nodes if n in nodes]
    sy = [nodes[n][1] for n in support_nodes if n in nodes]
    ax.scatter(sx, sy, marker="^", s=60, c=SUPPORT_CLR, zorder=10, label="Supports", linewidths=0)

    xs = [nodes[n][0] for n in nodes]
    ys = [nodes[n][1] for n in nodes]
    margin = 0.8
    ax.set_xlim(min(xs) - margin, max(xs) + margin)
    ax.set_ylim(min(ys) - margin, max(ys) + margin)
    ax.set_xlabel("X (m)", fontsize=10)
    ax.set_ylabel("Y (m)", fontsize=10)
    ax.grid(True, alpha=0.4, linewidth=0.4, color=GRID_COLOR)
    ax.tick_params(labelsize=8)
    ax.legend(fontsize=8, loc="upper right")

    title_block(ax, f"SLAB REINFORCEMENT PLAN — {label.upper()}", "Required reinforcement area [cm²/m]",
                f"S-{filename[:3].upper()}")
    north_arrow(ax)

    # Add IS 466 ref
    ax.text(0.01, 0.97, "IS 466 §9.2  fyk = 400 MPa  cover = 25mm", transform=ax.transAxes,
            fontsize=7, va="top", color="#555")

    stats_box(ax, [
        f"Key: {key}  |  IS 466 §9.2",
        f"min: {vals_arr.min():.2f} cm²/m",
        f"max: {vals_arr.max():.2f} cm²/m",
        f"mean: {vals_arr.mean():.2f} cm²/m",
        f"n = {len(vals_arr)} elements",
        f"fyd = 348 MPa (B400/γs=1.15)",
    ])

    plt.tight_layout(rect=[0, 0.03, 1, 0.97])
    path = os.path.join(OUT, filename)
    plt.savefig(path, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close()
    print(f"    ✓ {filename}  [{vals_arr.min():.2f} → {vals_arr.max():.2f} cm²/m]")
    return path


# ─── Drawing 2: Deflection contour plan ──────────────────────────────────

def draw_deflection_plan(nodes, elems, defl, reactions):
    print("  Drawing: deflection_plan.png")
    fig, ax = plt.subplots(figsize=(16, 22))
    fig.patch.set_facecolor("white")
    ax.set_facecolor(BG)
    ax.set_aspect("equal")

    # Interpolate deflections onto element centroids using nearest node
    node_defl = {nid: row.get("DX3_max", 0) for nid, row in defl.items()}

    vals, polys = [], []
    for eid, edata in elems.items():
        nids = edata["nodes"]
        node_vals = [node_defl.get(n, 0) for n in nids if n in node_defl]
        if not node_vals: continue
        v = sum(node_vals) / len(node_vals)
        coords = [nodes[n] for n in nids if n in nodes]
        if len(coords) < 3: continue
        polys.append(Polygon(coords, closed=True))
        vals.append(v * 1000)  # convert to mm

    if not vals:
        plt.close(); return

    vals_arr = np.array(vals)
    vmin = np.percentile(vals_arr, 2)
    vmax = np.percentile(vals_arr, 98)
    if abs(vmax - vmin) < 1e-6: vmin, vmax = vals_arr.min(), vals_arr.max() + 1

    coll = PatchCollection(polys, cmap="RdYlGn", linewidths=0, edgecolors="none")
    coll.set_array(vals_arr)
    coll.set_clim(vmin, vmax)
    ax.add_collection(coll)

    cbar = fig.colorbar(coll, ax=ax, fraction=0.025, pad=0.02, shrink=0.85)
    cbar.set_label("Vertical deflection DX3 (mm)", fontsize=10, labelpad=8)
    cbar.ax.tick_params(labelsize=8)

    # Limit lines at -L/250 (estimate span 6m → -24mm)
    # Find and annotate max deflection zone
    worst_idx = np.argmin(vals_arr)

    # Support nodes
    support_nodes = [nid for nid, row in reactions.items() if abs(row.get("FZ_max", 0)) > 50]
    sx = [nodes[n][0] for n in support_nodes if n in nodes]
    sy = [nodes[n][1] for n in support_nodes if n in nodes]
    ax.scatter(sx, sy, marker="^", s=80, c=SUPPORT_CLR, zorder=10, label="Supports")

    xs = [nodes[n][0] for n in nodes]; ys = [nodes[n][1] for n in nodes]
    ax.set_xlim(min(xs)-0.8, max(xs)+0.8)
    ax.set_ylim(min(ys)-0.8, max(ys)+0.8)
    ax.set_xlabel("X (m)", fontsize=10)
    ax.set_ylabel("Y (m)", fontsize=10)
    ax.grid(True, alpha=0.4, linewidth=0.4, color=GRID_COLOR)
    ax.tick_params(labelsize=8)
    ax.legend(fontsize=8, loc="upper right")

    title_block(ax, "SLAB DEFLECTION PLAN — VERTICAL DX3 (ENVELOPE)",
                "Nodal deflection interpolated to elements [mm]", "S-DEF")
    north_arrow(ax)

    ax.text(0.01, 0.97, "IS 466 §7.4 — Limit: L/250 (total)  |  L/500 (post-construction)",
            transform=ax.transAxes, fontsize=7, va="top", color="#555")

    Lx = max(xs) - min(xs); Ly = max(ys) - min(ys)
    L = max(Lx, Ly)
    limit_250 = L / 250 * 1000
    stats_box(ax, [
        "IS 466 §7.4 Deflection Limits:",
        f"  L/{250} = {limit_250:.1f} mm (total)",
        f"  L/{500} = {L/500*1000:.1f} mm (partitions)",
        f"Max δ (envelope) = {vals_arr.min():.1f} mm",
        f"  {'✓ PASS' if abs(vals_arr.min()) <= limit_250 else '✗ FAIL — exceeds L/250'}",
        f"Long-term (×{1+2.5}) = {vals_arr.min()*(1+2.5):.1f} mm",
    ])

    plt.tight_layout(rect=[0, 0.03, 1, 0.97])
    path = os.path.join(OUT, "deflection_plan.png")
    plt.savefig(path, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close()
    print(f"    ✓ deflection_plan.png  [{vals_arr.min():.1f} → {vals_arr.max():.1f} mm]")
    return path


# ─── Drawing 3: Support reaction diagram ──────────────────────────────────

def draw_reactions_diagram(nodes, reactions):
    print("  Drawing: reactions_diagram.png")
    fig, axes = plt.subplots(1, 2, figsize=(22, 14))
    fig.patch.set_facecolor("white")

    for ax, key, label, cmap_name in [
        (axes[0], "FZ_max", "Fz max (gravity)", "YlOrRd"),
        (axes[1], "FZ_min", "Fz min (upward / seismic)", "Blues_r"),
    ]:
        ax.set_facecolor(BG)
        ax.set_aspect("equal")

        xs_all = []; ys_all = []
        nids, fz_vals = [], []
        for nid, row in reactions.items():
            v = row.get(key)
            if v is None or nid not in nodes: continue
            nids.append(nid)
            fz_vals.append(v)
            xs_all.append(nodes[nid][0])
            ys_all.append(nodes[nid][1])

        if not fz_vals:
            ax.text(0.5, 0.5, "No data", transform=ax.transAxes, ha="center")
            continue

        fz_arr = np.array(fz_vals)
        norm = Normalize(vmin=np.percentile(fz_arr, 2), vmax=np.percentile(fz_arr, 98))
        cmap = cm.get_cmap(cmap_name)

        # Scale marker size by magnitude
        s_arr = np.abs(fz_arr) / np.abs(fz_arr).max() * 400 + 40

        sc = ax.scatter(xs_all, ys_all, c=fz_arr, cmap=cmap_name,
                        s=s_arr, zorder=5, edgecolors="#333", linewidths=0.5,
                        norm=norm)

        # Annotate top 5 reactions
        top_idx = np.argsort(np.abs(fz_arr))[-5:]
        for i in top_idx:
            ax.annotate(f"{fz_arr[i]:.0f}kN",
                        (xs_all[i], ys_all[i]),
                        xytext=(5, 5), textcoords="offset points",
                        fontsize=6.5, color="darkred", fontweight="bold",
                        bbox=dict(boxstyle="round,pad=0.15", facecolor="white", alpha=0.7))

        cbar = fig.colorbar(sc, ax=ax, fraction=0.025, pad=0.02, shrink=0.8)
        cbar.set_label(f"{key} (kN)", fontsize=9)
        cbar.ax.tick_params(labelsize=7)

        # Node coordinates extent
        all_xs = [nodes[n][0] for n in nodes]; all_ys = [nodes[n][1] for n in nodes]
        ax.set_xlim(min(all_xs)-0.8, max(all_xs)+0.8)
        ax.set_ylim(min(all_ys)-0.8, max(all_ys)+0.8)
        ax.set_xlabel("X (m)", fontsize=9); ax.set_ylabel("Y (m)", fontsize=9)
        ax.set_title(f"Support Reactions — {label}\n(circle size ∝ |Fz|)",
                     fontsize=11, fontweight="bold", pad=10)
        ax.grid(True, alpha=0.35, linewidth=0.4, color=GRID_COLOR)
        ax.tick_params(labelsize=7)

        stats_box(ax, [
            f"IS 466 §2.4 Reaction Summary:",
            f"  min: {fz_arr.min():.1f} kN",
            f"  max: {fz_arr.max():.1f} kN",
            f"  sum: {fz_arr.sum():.0f} kN",
            f"  n = {len(fz_arr)} supports",
        ])

    fig.suptitle("SUPPORT REACTIONS — VERTICAL FZ (ENVELOPE)  |  IS 466 / IS 1225",
                 fontsize=13, fontweight="bold", y=1.01)
    fig.text(0.99, -0.01, "DWG S-REA  |  mario0 Floor Model  |  IS 466",
             ha="right", fontsize=7, color="#888")

    plt.tight_layout()
    path = os.path.join(OUT, "reactions_diagram.png")
    plt.savefig(path, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close()
    print("    ✓ reactions_diagram.png")
    return path


# ─── Drawing 4: Typical slab section detail ──────────────────────────────

def draw_slab_section(slab_data, elems):
    """Engineering cross-section detail: slab + beam."""
    print("  Drawing: slab_section_detail.png")
    fig, axes = plt.subplots(1, 2, figsize=(22, 10))
    fig.patch.set_facecolor("white")

    # ── Section A-A: Typical slab at midspan ──
    ax = axes[0]
    ax.set_facecolor("white")
    ax.set_aspect("equal")

    # Slab parameters (most common thickness)
    thicknesses = sorted(set(round(e["t"] * 100) / 100 for e in elems.values()))
    t = 0.24  # m typical
    cover = 0.025
    span = 6.0  # m typical span
    bw_slab = span  # drawing width

    # Draw slab concrete body
    slab_patch = Rectangle((0, 0), bw_slab, t * 100,  # in cm
                             linewidth=1.5, edgecolor="#333", facecolor="#D0D0D0", zorder=3)
    ax.add_patch(slab_patch)

    # Cross-hatching (concrete)
    for x in np.arange(0.3, bw_slab, 0.4):
        ax.plot([x, x + 0.3], [0, t * 100], "k-", lw=0.4, alpha=0.4)

    # Cover lines
    cover_cm = cover * 100
    ax.axhline(cover_cm, 0, 1, color="#888", lw=0.6, ls="--")
    ax.axhline(t * 100 - cover_cm, 0, 1, color="#888", lw=0.6, ls="--")
    ax.text(-0.3, cover_cm, f"cover\n{int(cover*1000)}mm", fontsize=7, va="center", ha="right", color="#666")

    # Bottom reinforcement bars (Φ12@150)
    bar_dia = 0.012 * 100  # cm
    spacing_cm = 15.0
    y_bot = cover_cm + bar_dia / 2
    y_top = t * 100 - cover_cm - bar_dia / 2
    for x in np.arange(spacing_cm / 2, bw_slab, spacing_cm):
        circ_bot = plt.Circle((x, y_bot), bar_dia / 2, color="#333", zorder=5)
        circ_top = plt.Circle((x, y_top), bar_dia / 2, color="#333", zorder=5)
        ax.add_patch(circ_bot)
        ax.add_patch(circ_top)

    # Labels
    ax.annotate("", xy=(0, -3), xytext=(bw_slab, -3),
                arrowprops=dict(arrowstyle="<->", color="#333", lw=1))
    ax.text(bw_slab / 2, -5, f"Span L = {span:.0f}m", fontsize=8, ha="center")
    ax.annotate("", xy=(-1, 0), xytext=(-1, t * 100),
                arrowprops=dict(arrowstyle="<->", color="#333", lw=1))
    ax.text(-2.5, t * 50, f"h={int(t*100)}cm", fontsize=8, ha="center", rotation=90)

    ax.text(bw_slab / 2, y_bot, "Φ12@150\n(As_bot = 7.54 cm²/m)", fontsize=7,
            ha="center", va="top", color="white",
            bbox=dict(boxstyle="round", facecolor="#333", alpha=0.8))
    ax.text(bw_slab / 2, y_top, "Φ12@150\n(As_top = 7.54 cm²/m)", fontsize=7,
            ha="center", va="bottom", color="white",
            bbox=dict(boxstyle="round", facecolor="#333", alpha=0.8))

    ax.set_xlim(-3, bw_slab + 1)
    ax.set_ylim(-8, t * 100 + 5)
    ax.set_xlabel("Width (cm)", fontsize=9)
    ax.set_ylabel("Height (cm)", fontsize=9)
    ax.set_title("SECTION A-A — Typical Slab (Midspan)\nh=24cm, B25, B400 rebar",
                 fontsize=11, fontweight="bold")
    ax.grid(True, alpha=0.25, linewidth=0.4)
    ax.text(0.01, 0.97, "IS 466 §9.2  |  cover=25mm  |  fck=25MPa  |  fyk=400MPa",
            transform=ax.transAxes, fontsize=7, va="top", color="#555")

    # ── Section B-B: Typical beam 300×500 ──
    ax2 = axes[1]
    ax2.set_facecolor("white")
    ax2.set_aspect("equal")

    bw = 30  # cm
    bh = 50  # cm
    cover_c = 2.5  # cm

    # Beam outline
    beam_patch = Rectangle((0, 0), bw, bh,
                             linewidth=2, edgecolor="#333", facecolor="#D8D8D8", zorder=3)
    ax2.add_patch(beam_patch)

    # Concrete hatching
    for y in np.arange(2, bh, 3):
        ax2.plot([0, bw], [y, y + 2], "k-", lw=0.3, alpha=0.3)

    # Stirrups (rectangle inside)
    stir_x0 = cover_c; stir_y0 = cover_c
    stir_w = bw - 2 * cover_c; stir_h = bh - 2 * cover_c
    stir = Rectangle((stir_x0, stir_y0), stir_w, stir_h,
                      linewidth=1.8, edgecolor="#111", facecolor="none", zorder=4)
    ax2.add_patch(stir)

    # Bottom bars: 3Φ20
    bar_d = 2.0  # cm diameter
    bot_y = cover_c + bar_d / 2
    top_y = bh - cover_c - bar_d / 2
    for x_pos in [cover_c + bar_d, bw / 2, bw - cover_c - bar_d]:
        circ = plt.Circle((x_pos, bot_y), bar_d / 2, color="#222", zorder=5)
        ax2.add_patch(circ)
    # Top bars: 2Φ16
    for x_pos in [cover_c + 1.0, bw - cover_c - 1.0]:
        circ = plt.Circle((x_pos, top_y), 0.8, color="#222", zorder=5)
        ax2.add_patch(circ)

    # Labels
    ax2.text(bw / 2, bot_y, "3Φ20 bottom\n(As = 9.42 cm²)", fontsize=7,
             ha="center", va="top", color="white",
             bbox=dict(boxstyle="round", facecolor="#222", alpha=0.85))
    ax2.text(bw / 2, top_y, "2Φ16 top\n(As = 4.02 cm²)", fontsize=7,
             ha="center", va="bottom", color="white",
             bbox=dict(boxstyle="round", facecolor="#222", alpha=0.85))
    ax2.text(bw + 1, bh / 2, "Φ8@150\nstirrups", fontsize=7,
             va="center", ha="left", color="#333")

    # Dimension arrows
    ax2.annotate("", xy=(0, -3), xytext=(bw, -3),
                arrowprops=dict(arrowstyle="<->", color="#333", lw=1))
    ax2.text(bw / 2, -5, f"b = {bw}cm", fontsize=8, ha="center")
    ax2.annotate("", xy=(-3, 0), xytext=(-3, bh),
                arrowprops=dict(arrowstyle="<->", color="#333", lw=1))
    ax2.text(-7, bh / 2, f"h = {bh}cm", fontsize=8, ha="center", rotation=90)

    ax2.set_xlim(-10, bw + 12)
    ax2.set_ylim(-8, bh + 5)
    ax2.set_xlabel("Width (cm)", fontsize=9)
    ax2.set_ylabel("Height (cm)", fontsize=9)
    ax2.set_title("SECTION B-B — Typical Beam 30×50 (type B-2/B-4)\nB30 concrete, B400 rebar",
                  fontsize=11, fontweight="bold")
    ax2.grid(True, alpha=0.25, linewidth=0.4)
    ax2.text(0.01, 0.97, "IS 466 §7  |  cover=25mm  |  fck=30MPa  |  fyk=400MPa",
             transform=ax2.transAxes, fontsize=7, va="top", color="#555")

    fig.suptitle("STRUCTURAL CROSS-SECTIONS — SLAB & BEAM DETAILS  |  DWG S-SEC",
                 fontsize=13, fontweight="bold", y=1.01)
    fig.text(0.99, -0.01, "DWG S-SEC  |  mario0 Floor Model  |  IS 466",
             ha="right", fontsize=7, color="#888")

    plt.tight_layout()
    path = os.path.join(OUT, "slab_section_detail.png")
    plt.savefig(path, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close()
    print("    ✓ slab_section_detail.png")
    return path


# ─── Drawing 5: Beam moment envelope ──────────────────────────────────────

def draw_beam_moments(beam_data):
    """Schematic beam moment envelope for 5 worst beams."""
    print("  Drawing: beam_moment_diagram.png")

    if not beam_data:
        print("    ✗ No beam data"); return

    fig, axes = plt.subplots(2, 1, figsize=(20, 14))
    fig.patch.set_facecolor("white")

    # Sort by max |M3|
    m3_maxes = {bid: max(abs(row.get("M3_max", 0)), abs(row.get("M3_min", 0)))
                for bid, row in beam_data.items()}
    top_beams = sorted(m3_maxes, key=m3_maxes.get, reverse=True)[:8]

    # ── Top: Shear force envelope ──
    ax1 = axes[0]
    ax1.set_facecolor(BG)
    ax1.axhline(0, color="black", lw=1.2)

    beam_ids = list(beam_data.keys())
    n = len(beam_ids)
    x = np.arange(n)

    v3_max = np.array([beam_data[bid].get("V3_max", 0) for bid in beam_ids])
    v3_min = np.array([beam_data[bid].get("V3_min", 0) for bid in beam_ids])

    ax1.fill_between(x, v3_max, 0, where=(v3_max > 0), color="#e74c3c", alpha=0.6, label="V3 max (+)")
    ax1.fill_between(x, v3_min, 0, where=(v3_min < 0), color="#3498db", alpha=0.6, label="V3 min (−)")
    ax1.plot(x, v3_max, "r-", lw=0.8, alpha=0.7)
    ax1.plot(x, v3_min, "b-", lw=0.8, alpha=0.7)

    ax1.set_ylabel("Shear V3 (kN)", fontsize=10)
    ax1.set_title("BEAM SHEAR FORCE ENVELOPE — V3  |  IS 466 §6.2", fontsize=11, fontweight="bold")
    ax1.legend(fontsize=8)
    ax1.grid(True, alpha=0.35, linewidth=0.4, color=GRID_COLOR)
    ax1.tick_params(labelsize=8)
    ax1.text(0.01, 0.97, f"V3_max = {v3_max.max():.1f} kN  |  V3_min = {v3_min.min():.1f} kN  |  n = {n} beams",
             transform=ax1.transAxes, fontsize=8, va="top")

    # ── Bottom: Bending moment envelope ──
    ax2 = axes[1]
    ax2.set_facecolor(BG)
    ax2.axhline(0, color="black", lw=1.2)

    m3_max = np.array([beam_data[bid].get("M3_max", 0) for bid in beam_ids])
    m3_min = np.array([beam_data[bid].get("M3_min", 0) for bid in beam_ids])

    ax2.fill_between(x, m3_max, 0, where=(m3_max > 0), color="#27ae60", alpha=0.65, label="M3 sagging (+)")
    ax2.fill_between(x, m3_min, 0, where=(m3_min < 0), color="#c0392b", alpha=0.65, label="M3 hogging (−)")
    ax2.plot(x, m3_max, "g-", lw=0.8, alpha=0.8)
    ax2.plot(x, m3_min, "r-", lw=0.8, alpha=0.8)

    # Mark top beams
    for bid in top_beams[:5]:
        i = beam_ids.index(bid)
        m = m3_maxes[bid]
        ax2.annotate(f"B{bid}", (i, beam_data[bid].get("M3_max", 0)),
                     fontsize=6.5, ha="center",
                     xytext=(0, 8), textcoords="offset points",
                     arrowprops=dict(arrowstyle="->", lw=0.5))

    ax2.set_xlabel("Beam ID (index)", fontsize=10)
    ax2.set_ylabel("Bending Moment M3 (kNm)", fontsize=10)
    ax2.set_title("BEAM BENDING MOMENT ENVELOPE — M3  |  IS 466 §7.2", fontsize=11, fontweight="bold")
    ax2.legend(fontsize=8)
    ax2.grid(True, alpha=0.35, linewidth=0.4, color=GRID_COLOR)
    ax2.tick_params(labelsize=8)
    ax2.text(0.01, 0.97,
             f"M3_max = {m3_max.max():.1f} kNm  |  M3_min = {m3_min.min():.1f} kNm  |  n = {n} beams",
             transform=ax2.transAxes, fontsize=8, va="top")

    fig.suptitle("BEAM FORCE DIAGRAMS — SHEAR + BENDING ENVELOPE  |  DWG S-BM",
                 fontsize=13, fontweight="bold")
    fig.text(0.99, 0.01, "DWG S-BM  |  mario0 Floor Model  |  IS 466 §6–7",
             ha="right", fontsize=7, color="#888")

    plt.tight_layout()
    path = os.path.join(OUT, "beam_moment_diagram.png")
    plt.savefig(path, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close()
    print("    ✓ beam_moment_diagram.png")
    return path


# ─── Drawing 6: Overall floor plan with moment zones ─────────────────────

def draw_moment_zones(nodes, elems, slab):
    """Floor plan colored by design moment with zone annotations."""
    print("  Drawing: moment_zones_plan.png")
    fig, axes = plt.subplots(1, 2, figsize=(26, 16), sharey=True)
    fig.patch.set_facecolor("white")

    for ax, key, title, cmap_name, unit in [
        (axes[0], "MX_min", "Mx HOGGING (min) — Top reinforcement zone", "RdYlBu", "kNm/m"),
        (axes[1], "MX_max", "Mx SAGGING (max) — Bottom reinforcement zone", "RdYlGn", "kNm/m"),
    ]:
        ax.set_facecolor(BG)
        ax.set_aspect("equal")

        vals, polys = [], []
        for eid, edata in elems.items():
            if eid not in slab: continue
            v = slab[eid].get(key)
            if v is None: continue
            coords = [nodes[n] for n in edata["nodes"] if n in nodes]
            if len(coords) < 3: continue
            polys.append(Polygon(coords, closed=True))
            vals.append(v)

        if not vals: continue

        vals_arr = np.array(vals)
        vmin = np.percentile(vals_arr, 2)
        vmax = np.percentile(vals_arr, 98)
        if abs(vmax - vmin) < 1e-6: vmin, vmax = vals_arr.min(), vals_arr.max() + 1

        coll = PatchCollection(polys, cmap=cmap_name, linewidths=0, edgecolors="none")
        coll.set_array(vals_arr)
        coll.set_clim(vmin, vmax)
        ax.add_collection(coll)

        cbar = fig.colorbar(coll, ax=ax, fraction=0.022, pad=0.02, shrink=0.85)
        cbar.set_label(f"{key} (kNm/m)", fontsize=9)
        cbar.ax.tick_params(labelsize=7)

        xs = [nodes[n][0] for n in nodes]; ys = [nodes[n][1] for n in nodes]
        ax.set_xlim(min(xs)-0.8, max(xs)+0.8)
        ax.set_ylim(min(ys)-0.8, max(ys)+0.8)
        ax.set_xlabel("X (m)", fontsize=9); ax.set_ylabel("Y (m)", fontsize=9)
        ax.set_title(title, fontsize=10, fontweight="bold", pad=8)
        ax.grid(True, alpha=0.35, linewidth=0.4, color=GRID_COLOR)
        ax.tick_params(labelsize=7)

        stats_box(ax, [
            f"IS 466 §7.2",
            f"min: {vals_arr.min():.2f} kNm/m",
            f"max: {vals_arr.max():.2f} kNm/m",
            f"n = {len(vals_arr)} elements",
        ])

    fig.suptitle("SLAB BENDING MOMENT PLAN — MX ENVELOPE  |  DWG S-MOM",
                 fontsize=13, fontweight="bold")
    fig.text(0.99, 0.01, "DWG S-MOM  |  mario0 Floor Model  |  IS 466 §7",
             ha="right", fontsize=7, color="#888")

    plt.tight_layout()
    path = os.path.join(OUT, "moment_zones_plan.png")
    plt.savefig(path, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close()
    print("    ✓ moment_zones_plan.png")
    return path


# ─── MAIN ──────────────────────────────────────────────────────

print("Loading geometry and results...")
nodes, elems = load_geometry()
slab   = load_slab_moments()
defl   = load_deflections()
reac   = load_reactions()
beams  = load_beam_forces()
print(f"  {len(nodes)} nodes, {len(elems)} elements, {len(beams)} beams")

generated = []
print("\nGenerating structural drawings...")

# 1–4: Reinforcement plans
for key, label, cmap, fname in [
    ("ASX_top", "Required As — Top X Direction",    "YlOrRd", "As_top_X.png"),
    ("ASY_top", "Required As — Top Y Direction",    "YlOrRd", "As_top_Y.png"),
    ("ASX_bot", "Required As — Bottom X Direction", "YlGn",   "As_bot_X.png"),
    ("ASY_bot", "Required As — Bottom Y Direction", "YlGn",   "As_bot_Y.png"),
]:
    p = draw_slab_As_plan(nodes, elems, slab, key, label, fname, cmap)
    if p: generated.append(p)

# 5: Deflection plan
p = draw_deflection_plan(nodes, elems, defl, reac)
if p: generated.append(p)

# 6: Reactions
p = draw_reactions_diagram(nodes, reac)
if p: generated.append(p)

# 7: Slab/beam sections
p = draw_slab_section(slab, elems)
if p: generated.append(p)

# 8: Beam moments
p = draw_beam_moments(beams)
if p: generated.append(p)

# 9: Moment zones
p = draw_moment_zones(nodes, elems, slab)
if p: generated.append(p)

print(f"\n✓ {len(generated)} drawings saved to work/compliance_and_drawings/drawings/")
for p in generated:
    print(f"  {os.path.basename(p)}")
