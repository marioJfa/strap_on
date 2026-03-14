"""
Phase 2 — STRAP Results Visualization
Generates color maps (PNG) and PDF report from exported STRAP data.

Reads (read-only):
  work/exported/slab_moments.csv
  work/exported/slab_byload.csv
  work/exported/beam_forces.csv
  work/exported/reactions.csv
  work/exported/deflections.csv
  work/exported/geometry.csv

Writes to:
  work/visualize/maps/   — PNG color map images
  work/visualize/        — PDF report
"""

import os, sys, csv, math
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.tri as tri
import matplotlib.colors as mcolors
from matplotlib.patches import Polygon
from matplotlib.collections import PatchCollection
import warnings
warnings.filterwarnings("ignore")

BASE  = os.path.join(os.path.dirname(__file__), "..")
EXP   = os.path.join(BASE, "exported")
OUT   = os.path.join(BASE, "visualize", "maps")
os.makedirs(OUT, exist_ok=True)

# ─── Load geometry ────────────────────────────────────────────
def load_geometry():
    nodes, elems = {}, {}
    section = None
    with open(os.path.join(EXP, "geometry.csv")) as f:
        for line in f:
            line = line.strip()
            if line == "NODES":    section = "nodes";    continue
            if line == "ELEMENTS": section = "elems";    continue
            if not line or line.startswith("NODE_NO") or line.startswith("ELE_NO"):
                continue
            parts = line.split(",")
            if section == "nodes" and len(parts) >= 4:
                try:
                    nid = int(parts[0])
                    nodes[nid] = (float(parts[1]), float(parts[2]))  # X1, X2
                except: pass
            elif section == "elems" and len(parts) >= 5:
                try:
                    eid = int(parts[0])
                    ns = [int(x) for x in parts[1:5] if x.strip() and x.strip() != "0"]
                    t  = float(parts[5]) if len(parts) > 5 else 0.24
                    elems[eid] = {"nodes": ns, "t": t}
                except: pass
    return nodes, elems

def elem_centroid(nodes, nids):
    xs = [nodes[n][0] for n in nids if n in nodes]
    ys = [nodes[n][1] for n in nids if n in nodes]
    if not xs: return None, None
    return sum(xs)/len(xs), sum(ys)/len(ys)

# ─── Load results ─────────────────────────────────────────────
def load_slab_moments():
    data = {}
    with open(os.path.join(EXP, "slab_moments.csv")) as f:
        header = None
        for line in f:
            line = line.strip()
            if not line or line.startswith("SLAB_"): continue
            if line.startswith("ELE_NO"):
                header = [h.strip() for h in line.split(",")]
                continue
            if header:
                parts = line.split(",")
                try:
                    eid = int(parts[0])
                    row = {header[i]: float(parts[i]) for i in range(1, len(header)) if i < len(parts)}
                    data[eid] = row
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
                header = [h.strip() for h in line.split(",")]
                continue
            if header:
                parts = line.split(",")
                try:
                    nid = int(parts[0].strip())
                    row = {header[i]: float(parts[i].strip()) for i in range(1, len(header)) if i < len(parts)}
                    data[nid] = row
                except: pass
    return data

def load_deflections():
    """Load envelope deflections (before BYLOAD section)."""
    data = {}
    with open(os.path.join(EXP, "deflections.csv")) as f:
        header = None
        in_envelope = False
        for line in f:
            line = line.strip()
            if line == "DEFLECTIONS_ENVELOPE": in_envelope = True;  continue
            if line == "DEFLECTIONS_BY_COMBINATION": break
            if not line: continue
            if line.startswith("NODE_NO") and in_envelope:
                header = [h.strip() for h in line.split(",")]
                continue
            if header and in_envelope:
                parts = line.split(",")
                try:
                    nid = int(parts[0].strip())
                    row = {header[i]: float(parts[i].strip()) for i in range(1, len(header)) if i < len(parts)}
                    data[nid] = row
                except: pass
    return data

# ─── Color map generator ──────────────────────────────────────
def make_colormap(nodes, elems, values_dict, value_key,
                  title, unit, filename, cmap="RdYlGn_r",
                  figsize=(14, 20)):
    """
    Draw a filled polygon map of the floor with elements coloured by value.
    """
    fig, ax = plt.subplots(figsize=figsize)
    ax.set_aspect("equal")
    ax.set_facecolor("#EEEEEE")

    vals = []
    polys = []
    for eid, edata in elems.items():
        if eid not in values_dict: continue
        val = values_dict[eid].get(value_key)
        if val is None: continue
        nids = edata["nodes"]
        coords = [nodes[n] for n in nids if n in nodes]
        if len(coords) < 3: continue
        polys.append(Polygon(coords, closed=True))
        vals.append(val)

    if not vals:
        print(f"  ✗ No data for {value_key}")
        plt.close()
        return None

    vals = np.array(vals)
    vmin, vmax = np.percentile(vals, 2), np.percentile(vals, 98)
    if abs(vmax - vmin) < 1e-6:
        vmin, vmax = vals.min(), vals.max() + 1

    coll = PatchCollection(polys, cmap=cmap, linewidths=0.1, edgecolors="none")
    coll.set_array(vals)
    coll.set_clim(vmin, vmax)
    ax.add_collection(coll)

    cbar = fig.colorbar(coll, ax=ax, fraction=0.03, pad=0.02)
    cbar.set_label(f"{value_key} ({unit})", fontsize=11)

    # Add beam grid lines
    xs = [nodes[n][0] for n in nodes]
    ys = [nodes[n][1] for n in nodes]
    ax.set_xlim(min(xs)-0.5, max(xs)+0.5)
    ax.set_ylim(min(ys)-0.5, max(ys)+0.5)

    ax.set_title(title, fontsize=13, fontweight="bold", pad=12)
    ax.set_xlabel("X (m)", fontsize=10)
    ax.set_ylabel("Y (m)", fontsize=10)
    ax.grid(True, alpha=0.3, linewidth=0.5)

    # Stats box
    stats = (f"min: {vals.min():.2f}  |  max: {vals.max():.2f}  |  "
             f"mean: {vals.mean():.2f}  ({unit})\n"
             f"n = {len(vals)} elements")
    ax.text(0.02, 0.01, stats, transform=ax.transAxes,
            fontsize=8, va="bottom",
            bbox=dict(boxstyle="round,pad=0.3", facecolor="white", alpha=0.8))

    plt.tight_layout()
    path = os.path.join(OUT, filename)
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  ✓ {filename}  [{vals.min():.2f} → {vals.max():.2f} {unit}]")
    return path

def make_node_scatter(nodes, values_dict, value_key,
                      title, unit, filename, cmap="RdYlGn_r",
                      marker_size=40, figsize=(14, 20)):
    """Scatter plot for node-based results (reactions, deflections)."""
    fig, ax = plt.subplots(figsize=figsize)
    ax.set_aspect("equal")
    ax.set_facecolor("#EEEEEE")

    xs, ys, vals = [], [], []
    for nid, row in values_dict.items():
        val = row.get(value_key)
        if val is None or nid not in nodes: continue
        xs.append(nodes[nid][0])
        ys.append(nodes[nid][1])
        vals.append(val)

    if not vals:
        print(f"  ✗ No data for {value_key}")
        plt.close()
        return None

    vals = np.array(vals)
    sc = ax.scatter(xs, ys, c=vals, cmap=cmap, s=marker_size,
                    vmin=np.percentile(vals, 2), vmax=np.percentile(vals, 98),
                    zorder=5, edgecolors="gray", linewidths=0.3)

    cbar = fig.colorbar(sc, ax=ax, fraction=0.03, pad=0.02)
    cbar.set_label(f"{value_key} ({unit})", fontsize=11)

    # Annotate extreme values
    imax = np.argmax(vals); imin = np.argmin(vals)
    ax.annotate(f"{vals[imax]:.1f}", (xs[imax], ys[imax]),
                fontsize=7, color="darkred",
                xytext=(4, 4), textcoords="offset points")
    ax.annotate(f"{vals[imin]:.1f}", (xs[imin], ys[imin]),
                fontsize=7, color="darkblue",
                xytext=(4, 4), textcoords="offset points")

    ax.set_xlim(min(xs)-0.5, max(xs)+0.5)
    ax.set_ylim(min(ys)-0.5, max(ys)+0.5)
    ax.set_title(title, fontsize=13, fontweight="bold", pad=12)
    ax.set_xlabel("X (m)"); ax.set_ylabel("Y (m)")
    ax.grid(True, alpha=0.3, linewidth=0.5)

    stats = (f"min: {vals.min():.3f}  |  max: {vals.max():.3f}  |  mean: {vals.mean():.3f}  ({unit})")
    ax.text(0.02, 0.01, stats, transform=ax.transAxes, fontsize=8, va="bottom",
            bbox=dict(boxstyle="round,pad=0.3", facecolor="white", alpha=0.8))

    plt.tight_layout()
    path = os.path.join(OUT, filename)
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  ✓ {filename}  [{vals.min():.3f} → {vals.max():.3f} {unit}]")
    return path


# ─── MAIN ─────────────────────────────────────────────────────
print("Loading geometry...")
nodes, elems = load_geometry()
print(f"  {len(nodes)} nodes, {len(elems)} elements")

print("\nLoading results...")
slab = load_slab_moments()
reac = load_reactions()
defl = load_deflections()
print(f"  {len(slab)} slab elements, {len(reac)} reaction nodes, {len(defl)} deflection nodes")

generated = []
print("\nGenerating color maps...")

# ── Slab moment maps ──────────────────────────────────────────
for key, title, cmap in [
    ("MX_min",  "Slab — Mx Hogging (min envelope) [kNm/m]",  "RdYlBu"),
    ("MX_max",  "Slab — Mx Sagging (max envelope) [kNm/m]",  "RdYlGn"),
    ("MY_min",  "Slab — My Hogging (min envelope) [kNm/m]",  "RdYlBu"),
    ("MY_max",  "Slab — My Sagging (max envelope) [kNm/m]",  "RdYlGn"),
    ("MXY_max", "Slab — Mxy Twisting moment [kNm/m]",        "PuOr"),
]:
    fname = f"slab_{key.lower()}.png"
    p = make_colormap(nodes, elems, slab, key, title, "kNm/m", fname, cmap)
    if p: generated.append(p)

# ── Required reinforcement maps ───────────────────────────────
for key, title, cmap in [
    ("ASX_top", "Slab — Required As Top X-direction [cm²/m]", "YlOrRd"),
    ("ASY_top", "Slab — Required As Top Y-direction [cm²/m]", "YlOrRd"),
    ("ASX_bot", "Slab — Required As Bottom X-direction [cm²/m]", "YlGn"),
    ("ASY_bot", "Slab — Required As Bottom Y-direction [cm²/m]", "YlGn"),
]:
    fname = f"slab_{key.lower()}.png"
    p = make_colormap(nodes, elems, slab, key, title, "cm²/m", fname, cmap)
    if p: generated.append(p)

# ── Deflection map ────────────────────────────────────────────
p = make_node_scatter(nodes, defl, "DX3_max",
    "Nodal Deflections — Vertical DX3 (max envelope) [m]",
    "m", "deflections_vertical.png", cmap="RdYlGn_r")
if p: generated.append(p)

p = make_node_scatter(nodes, defl, "DX1_max",
    "Nodal Deflections — Horizontal DX1 [m]",
    "m", "deflections_horizontal.png", cmap="coolwarm")
if p: generated.append(p)

# ── Reaction map ──────────────────────────────────────────────
p = make_node_scatter(nodes, reac, "FZ_max",
    "Support Reactions — Vertical FZ max envelope (kN)",
    "kN", "reactions_Fz_max.png", cmap="YlOrRd", marker_size=120)
if p: generated.append(p)

p = make_node_scatter(nodes, reac, "FZ_min",
    "Support Reactions — Vertical FZ min envelope (kN)",
    "kN", "reactions_Fz_min.png", cmap="Blues_r", marker_size=120)
if p: generated.append(p)

print(f"\n✓ {len(generated)} maps saved to work/visualize/maps/")
print("  Next: run generate_pdf.py to compile into PDF report")

# Save list of generated maps for PDF step
with open(os.path.join(OUT, "generated.txt"), "w") as f:
    f.write("\n".join(generated))
