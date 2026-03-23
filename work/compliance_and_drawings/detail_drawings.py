"""
Phase 7 — Detail Drawings (ספר חישובים format)
Generates:
  1. Beam-column connection detail   (DWG D-01)
  2. Wall-slab connection detail     (DWG D-02)
  3. Elevator shaft section          (DWG D-03)
  4. Full building section 14 floors (DWG D-04)
  5. Combined index page             (index.html updated)

Data source: STRAP stbatch exports + IS 466 standard details
Standards: IS 466 / IS 413 / IS 1225
"""

import os, math
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import Rectangle, Circle, FancyArrow, Arc, Polygon
from matplotlib.collections import PatchCollection
import matplotlib.patheffects as pe
import warnings
warnings.filterwarnings("ignore")

BASE = os.path.join(os.path.dirname(__file__), "..")
OUT  = os.path.join(os.path.dirname(__file__), "drawings", "details")
os.makedirs(OUT, exist_ok=True)

# ─── Design constants ──────────────────────────────────────────
fck_slab = 25  # MPa B25 slab
fck_beam = 30  # MPa B30 beams/columns
fyk      = 400 # MPa B400
cover    = 30  # mm

n_floors  = 14
h_story   = 3.0   # m
H_total   = n_floors * h_story   # 42m
slab_t    = 0.24  # m slab thickness
beam_b    = 0.30; beam_h = 0.50  # m beam dimensions
col_b     = 0.50; col_h  = 0.50  # m column 500×500mm (typical heavy load)

# ─── Drawing utilities ─────────────────────────────────────────

def dim_line(ax, x1, y1, x2, y2, text, offset=0.05, color="k", fontsize=8):
    """Draw a dimension line with arrowheads and label."""
    mx, my = (x1+x2)/2, (y1+y2)/2
    dx, dy = x2-x1, y2-y1
    L = math.sqrt(dx**2 + dy**2)
    if L < 1e-9: return
    nx, ny = -dy/L*offset, dx/L*offset
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle="<->", color=color, lw=1))
    ax.text(mx + nx, my + ny, text, ha="center", va="center",
            fontsize=fontsize, color=color,
            bbox=dict(boxstyle="round,pad=0.15", facecolor="white", alpha=0.9))

def hatch_concrete(ax, x, y, w, h, color="#C8D8E8", hatch="///"):
    rect = Rectangle((x, y), w, h, linewidth=1.5,
                     edgecolor="#1a3a6b", facecolor=color, hatch=hatch, alpha=0.6)
    ax.add_patch(rect)
    return rect

def draw_rebar(ax, x, y, dia_mm, color="red"):
    """Draw a rebar cross-section circle."""
    r = dia_mm / 2000  # mm → m, scaled to drawing
    c = Circle((x, y), r * 8, color=color, zorder=10)
    ax.add_patch(c)

def label_rebar(ax, x, y, text, color="darkred", fontsize=7.5):
    ax.text(x, y, text, ha="center", va="center",
            fontsize=fontsize, color=color, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.15", facecolor="white", alpha=0.85))

# ─── Drawing 1: Beam-Column Connection ──────────────────────────

def draw_beam_column_connection():
    print("  Drawing: beam_column_connection.png")

    fig, axes = plt.subplots(1, 3, figsize=(24, 16))
    fig.patch.set_facecolor("white")

    # ── Panel A: Plan view of joint ──
    ax = axes[0]
    ax.set_facecolor("#F5F5F5")
    ax.set_aspect("equal")

    # Column 500×500
    hatch_concrete(ax, -col_b/2, -col_h/2, col_b, col_h, "#B8C8D8")
    ax.add_patch(Rectangle((-col_b/2, -col_h/2), col_b, col_h,
                            lw=2, edgecolor="#1a3a6b", facecolor="none"))
    # Column bars (4 corners + 2 each face)
    offsets = [(-0.18, -0.18), (0.18, -0.18), (-0.18, 0.18), (0.18, 0.18),
               (0, -0.18), (0, 0.18), (-0.18, 0), (0.18, 0)]
    for ox, oy in offsets:
        draw_rebar(ax, ox, oy, 20)
    label_rebar(ax, 0, 0, "8Φ20\ncol bars", fontsize=7)

    # Beam stubs (plan)
    for bx, by, bw, bh in [(-0.6, -beam_b/2, 0.1, beam_b),
                             (col_b/2, -beam_b/2, 0.1, beam_b)]:
        hatch_concrete(ax, bx, by, bw, bh, "#C8D8C8", "///")

    ax.set_xlim(-0.8, 0.8); ax.set_ylim(-0.8, 0.8)
    ax.set_title("Plan — Column-Beam Joint\n(500×500mm column, B30)", fontsize=9, fontweight="bold")
    dim_line(ax, -col_b/2, -0.65, col_b/2, -0.65, "500mm", -0.04)
    ax.text(-0.6, 0.6, "PLAN VIEW\n@ floor level",
            fontsize=8, color="#555", va="top",
            bbox=dict(boxstyle="round", facecolor="lightyellow", alpha=0.8))

    # ── Panel B: Elevation (section through beam-column joint) ──
    ax = axes[1]
    ax.set_facecolor("#F5F5F5")
    ax.set_aspect("equal")

    # Column height
    col_y0 = -0.5; col_y1 = 1.0
    hatch_concrete(ax, -col_b/2, col_y0, col_b, col_y1 - col_y0, "#B8C8D8")
    ax.add_patch(Rectangle((-col_b/2, col_y0), col_b, col_y1-col_y0,
                            lw=2, edgecolor="#1a3a6b", facecolor="none"))

    # Beam on right side
    beam_x0 = col_b/2; beam_x1 = 1.2
    beam_y0 = -beam_h/2; beam_y1 = beam_h/2
    hatch_concrete(ax, beam_x0, beam_y0, beam_x1-beam_x0, beam_h, "#C8D8C8")

    # Slab
    slab_y0 = beam_h/2; slab_y1 = beam_h/2 + slab_t
    hatch_concrete(ax, -0.6, slab_y0, 2.0, slab_y1-slab_y0, "#D0D8E8", "..")

    # Top slab bars
    for xb in np.arange(-0.5, 1.3, 0.15):
        ax.plot([xb, xb], [slab_y0 + 0.03, slab_y1 - 0.03], "r-", lw=1.5, alpha=0.7)
    label_rebar(ax, 0.4, slab_y0 + slab_t/2, "Φ12@150\ntop slab", color="#CC0000")

    # Beam bottom bars
    n_bb = 4; bar_dia = 0.016
    for i, xb in enumerate(np.linspace(beam_x0 + 0.05, beam_x1 - 0.05, n_bb)):
        y_bar = beam_y0 + cover/1000 + 0.01 + bar_dia/2
        ax.plot([xb, min(xb + 0.4, beam_x1 - 0.03)], [y_bar, y_bar],
               "b-", lw=2.5, alpha=0.9, solid_capstyle="round")
    label_rebar(ax, (beam_x0 + beam_x1)/2, beam_y0 + 0.08, f"{n_bb}Φ16\nbot bars",
               color="#0066CC")

    # Anchorage into column
    lbd_m = 0.35  # m
    ax.annotate("", xy=(-col_b/2 + 0.03, beam_y0 + 0.08),
               xytext=(col_b/2, beam_y0 + 0.08),
               arrowprops=dict(arrowstyle="->", color="blue", lw=1.5, ls="--"))
    ax.text(-col_b/2 + 0.15, beam_y0 + 0.13, f"lbd≥{lbd_m*1000:.0f}mm",
           fontsize=8, color="blue")

    # Stirrups in beam
    for xs in np.arange(beam_x0 + 0.05, beam_x1, 0.10):
        ax.add_patch(Rectangle((xs, beam_y0 + 0.03), 0.01, beam_h - 0.06,
                               lw=1.5, edgecolor="#006600", facecolor="none"))

    # Column ties at joint
    for yt in [-0.3, 0.0, 0.3, 0.6]:
        ax.add_patch(Rectangle((-col_b/2 + 0.03, yt), col_b - 0.06, 0.01,
                               lw=1.5, edgecolor="#006600", facecolor="none"))

    # Dimensions
    dim_line(ax, -0.7, col_y0, -0.7, col_y1, f"{(col_y1-col_y0)*1000:.0f}mm", -0.08)
    dim_line(ax, beam_x0, -0.7, beam_x1, -0.7, f"{(beam_x1-beam_x0)*1000:.0f}mm", -0.04)
    ax.set_xlim(-0.9, 1.4); ax.set_ylim(-0.8, 1.2)
    ax.set_title("Section A-A — Beam-Column Joint\n(Elevation, IS 466 §8.3)", fontsize=9, fontweight="bold")
    ax.set_xlabel("X (m)"); ax.set_ylabel("Z (m)")

    # ── Panel C: Notes & bar schedule ──
    ax = axes[2]
    ax.axis("off")
    notes = [
        ["BEAM-COLUMN CONNECTION DETAIL", ""],
        ["IS 466 §8.3 — Frame joint design", ""],
        ["", ""],
        ["Column", "500 × 500 mm  B30"],
        ["Col vertical bars", "8Φ20  As=2513 mm²"],
        ["Col ties at joint", "Φ10@100mm (dense zone)"],
        ["", ""],
        ["Beam (B-2)", "300 × 500 mm  B30"],
        ["Beam bottom bars", f"4Φ16  As=804 mm²"],
        ["Beam top bars", "3Φ16  As=603 mm²  (support)"],
        ["Stirrups", "Φ10@100mm (2 legs, 1st zone)"],
        ["", ""],
        ["Anchorage (bottom)", f"lbd ≥ 350mm (IS 466 §8.4)"],
        ["Anchorage (top)", "lbd ≥ 350mm over column"],
        ["Hook radius", "r ≥ 4Φ at beam end"],
        ["", ""],
        ["Slab (over beam)", f"t={int(slab_t*1000)}mm  B25"],
        ["Slab top bars", "Φ12@150mm  As=754 mm²/m"],
        ["Slab bottom bars", "Φ12@200mm  As=565 mm²/m"],
        ["", ""],
        ["Concrete", "B30 (beam+col) / B25 (slab)"],
        ["Cover", "30mm XC2 (coastal IS 466 §4.4)"],
        ["Rebar", "B400  fyk=400 MPa"],
    ]
    tbl = ax.table(cellText=notes, colLabels=["Item", "Specification"],
                  cellLoc="left", loc="center")
    tbl.auto_set_font_size(False); tbl.set_fontsize(9)
    tbl.scale(1.2, 1.6)
    for (i, j), cell in tbl.get_celld().items():
        if i == 0:
            cell.set_facecolor("#1a3a6b"); cell.set_text_props(color="white", fontweight="bold")
        elif notes[i-1][0] in ("BEAM-COLUMN CONNECTION DETAIL", "Column", "Beam (B-2)",
                               "Slab (over beam)", "Concrete"):
            cell.set_facecolor("#EEF4FF")
            if j == 0: cell.set_text_props(fontweight="bold")
    ax.set_title("Connection Schedule & Notes", fontsize=10, fontweight="bold")

    fig.suptitle("BEAM-COLUMN CONNECTION DETAIL  |  IS 466 §8.3  |  B30 / B25 / B400  |  DWG D-01",
                fontsize=12, fontweight="bold")
    path = os.path.join(OUT, "beam_column_connection.png")
    plt.savefig(path, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close()
    print("    ✓ beam_column_connection.png")
    return path

# ─── Drawing 2: Wall-Slab Connection ────────────────────────────

def draw_wall_slab_connection():
    print("  Drawing: wall_slab_connection.png")

    fig, axes = plt.subplots(1, 2, figsize=(20, 16))
    fig.patch.set_facecolor("white")

    # ── Panel A: Vertical section ──
    ax = axes[0]
    ax.set_facecolor("#F5F5F5")
    ax.set_aspect("equal")

    wall_w  = 0.25   # m wall thickness
    slab_t_ = 0.24   # m
    floor_h = 3.0

    # Lower wall
    hatch_concrete(ax, -wall_w/2, -1.5, wall_w, 1.5 + slab_t_/2, "#B8C8D8", "///")
    ax.add_patch(Rectangle((-wall_w/2, -1.5), wall_w, 1.5 + slab_t_/2,
                            lw=2, edgecolor="#1a3a6b", facecolor="none"))

    # Upper wall
    hatch_concrete(ax, -wall_w/2, slab_t_/2, wall_w, 1.5, "#B8C8D8", "///")
    ax.add_patch(Rectangle((-wall_w/2, slab_t_/2), wall_w, 1.5,
                            lw=2, edgecolor="#1a3a6b", facecolor="none"))

    # Slab
    slab_x0 = wall_w/2; slab_x1 = 2.0
    hatch_concrete(ax, slab_x0, -slab_t_/2, slab_x1 - slab_x0, slab_t_, "#C8D8E8", "..")
    ax.add_patch(Rectangle((slab_x0, -slab_t_/2), slab_x1 - slab_x0, slab_t_,
                            lw=1.5, edgecolor="#1a3a6b", facecolor="none"))

    # Slab top bars (extending into wall)
    y_top_bar = slab_t_/2 - cover/1000 - 0.012/2
    ax.plot([-wall_w/2 + 0.05, slab_x1 - 0.05], [y_top_bar, y_top_bar],
           "r-", lw=2.5, alpha=0.85)
    label_rebar(ax, slab_x0 + 0.5, y_top_bar + 0.04, "Φ12@150 top\n(extend into wall)", color="#CC0000")

    # Slab bottom bars
    y_bot_bar = -slab_t_/2 + cover/1000 + 0.012/2
    ax.plot([slab_x0 + 0.05, slab_x1 - 0.05], [y_bot_bar, y_bot_bar],
           "b-", lw=2.5, alpha=0.85)
    label_rebar(ax, slab_x0 + 0.7, y_bot_bar - 0.05, "Φ12@200 bot", color="#0066CC")

    # Wall vertical bars (passing through slab)
    for x_bar in [-wall_w/2 + cover/1000 + 0.01, wall_w/2 - cover/1000 - 0.01]:
        ax.plot([x_bar, x_bar], [-1.4, 1.4], "r-", lw=2, alpha=0.7, solid_capstyle="round")
    label_rebar(ax, 0, 0.8, "Φ12@200\nwall vert", color="#CC0000", fontsize=7)

    # Wall horizontal bars
    for y_h in np.arange(-1.2, 1.3, 0.2):
        ax.plot([-wall_w/2 + 0.03, wall_w/2 - 0.03], [y_h, y_h],
               "g-", lw=1.8, alpha=0.7)
    label_rebar(ax, -0.4, -0.6, "Φ10@200\nwall horiz", color="#006600", fontsize=7)

    # Construction joint
    ax.plot([-wall_w/2 - 0.05, wall_w/2 + 0.05], [-slab_t_/2, -slab_t_/2],
           "k--", lw=2, label="Construction joint")
    ax.text(wall_w/2 + 0.07, -slab_t_/2, "Constr. joint", fontsize=7, va="center")

    # Dowel bars at joint
    for xd in [-wall_w/4, wall_w/4]:
        ax.plot([xd, xd], [-slab_t_/2 - 0.25, -slab_t_/2 + 0.25],
               "m-", lw=2.5, alpha=0.8)
    ax.text(wall_w/2 + 0.07, -slab_t_/2 - 0.15,
           "Dowels Φ12\n@300mm", fontsize=7, color="purple")

    # Dimensions
    dim_line(ax, -0.6, -slab_t_/2, -0.6, slab_t_/2, f"{int(slab_t_*1000)}mm", -0.08)
    dim_line(ax, -wall_w/2, -1.7, wall_w/2, -1.7, f"{int(wall_w*1000)}mm", -0.04)

    ax.set_xlim(-0.9, 2.3); ax.set_ylim(-1.9, 1.9)
    ax.set_xlabel("X (m)"); ax.set_ylabel("Z (m)")
    ax.set_title("Section — Wall-Slab Junction\n(IS 466 §5.5 + §7)", fontsize=9, fontweight="bold")
    ax.grid(True, alpha=0.2)
    ax.text(-0.7, 1.7, "IS 466 §5.5\nWall-Slab\nConnection",
           fontsize=8, fontweight="bold", color="#1a3a6b", va="top",
           bbox=dict(boxstyle="round", facecolor="white", alpha=0.9))

    # ── Panel B: Notes ──
    ax2 = axes[1]
    ax2.axis("off")
    notes = [
        ["WALL-SLAB CONNECTION", ""],
        ["IS 466 §5.5 + §7.4 + IS 413", ""],
        ["", ""],
        ["Wall", f"{int(wall_w*1000)}mm thickness  B30"],
        ["Wall vert bars", "Φ12@200mm  each face  (=0.48% ≥ 0.2%)"],
        ["Wall horiz bars", "Φ10@200mm  each face  (=0.28% ≥ 0.2%)"],
        ["", ""],
        ["Slab", f"{int(slab_t_*1000)}mm thickness  B25"],
        ["Slab top bars", "Φ12@150mm  As=754 mm²/m"],
        ["Slab bottom bars", "Φ12@200mm  As=565 mm²/m"],
        ["Top bars into wall", "Extend ≥ lbd = 350mm beyond face"],
        ["", ""],
        ["Construction joint", "At soffit of slab (standard)"],
        ["Dowel bars", "Φ12@300mm  (starter bars)"],
        ["", ""],
        ["Seismic detail", "IS 413 §8 — Ductile wall"],
        ["Boundary element", "Not required: N < 0.4×fcd×Ac"],
        ["", ""],
        ["Concrete", "B30 walls / B25 slab"],
        ["Cover all", f"{cover}mm (coastal XC2)"],
        ["Rebar grade", "B400  fyk=400 MPa"],
    ]
    tbl2 = ax2.table(cellText=notes, colLabels=["Item", "Specification"],
                    cellLoc="left", loc="center")
    tbl2.auto_set_font_size(False); tbl2.set_fontsize(9)
    tbl2.scale(1.2, 1.6)
    for (i, j), cell in tbl2.get_celld().items():
        if i == 0:
            cell.set_facecolor("#1a3a6b"); cell.set_text_props(color="white", fontweight="bold")
        elif i > 0 and notes[i-1][0] in ("WALL-SLAB CONNECTION", "Wall", "Slab",
                                          "Construction joint", "Seismic detail", "Concrete"):
            cell.set_facecolor("#EEF4FF")
            if j == 0: cell.set_text_props(fontweight="bold")
    ax2.set_title("Connection Schedule & Notes", fontsize=10, fontweight="bold")

    fig.suptitle("WALL-SLAB CONNECTION DETAIL  |  IS 466 §5.5 / §7  |  IS 413 §8  |  DWG D-02",
                fontsize=12, fontweight="bold")
    path = os.path.join(OUT, "wall_slab_connection.png")
    plt.savefig(path, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close()
    print("    ✓ wall_slab_connection.png")
    return path

# ─── Drawing 3: Elevator Shaft Section ──────────────────────────

def draw_elevator_section():
    print("  Drawing: elevator_shaft_section.png")

    fig, ax = plt.subplots(figsize=(16, 22))
    fig.patch.set_facecolor("white")
    ax.set_facecolor("#F5F5F5")
    ax.set_aspect("equal")

    # Elevator shaft plan dimensions (typical: 2.1 × 2.4m internal)
    shaft_w = 2.4; shaft_h = 2.1
    wall_t  = 0.25

    # Outer walls
    outer_w = shaft_w + 2*wall_t
    outer_h = shaft_h + 2*wall_t

    # Cross-section (plan view of shaft)
    # Outer
    ax.add_patch(Rectangle((0, 0), outer_w, outer_h,
                           lw=2.5, edgecolor="#1a3a6b", facecolor="#B8C8D8", zorder=3))
    # Inner void
    ax.add_patch(Rectangle((wall_t, wall_t), shaft_w, shaft_h,
                           lw=1.5, edgecolor="#1a3a6b", facecolor="#F0F8FF", zorder=4))
    ax.text(outer_w/2, outer_h/2, f"ELEVATOR\nSHAFT\n{shaft_w:.1f}×{shaft_h:.1f}m",
           ha="center", va="center", fontsize=11, fontweight="bold",
           color="#1a3a6b")

    # Wall reinforcement (horizontal lines = vertical bars)
    for side, pts in [
        ("bottom", [(wall_t, 0.04), (outer_w - wall_t, 0.04)]),
        ("top",    [(wall_t, outer_h - 0.04), (outer_w - wall_t, outer_h - 0.04)]),
        ("left",   [(0.04, wall_t), (0.04, outer_h - wall_t)]),
        ("right",  [(outer_w - 0.04, wall_t), (outer_w - 0.04, outer_h - wall_t)]),
    ]:
        if side in ("bottom", "top"):
            x_bars = np.arange(wall_t + 0.05, outer_w - wall_t, 0.15)
            y_val  = pts[0][1]
            for xb in x_bars:
                ax.plot([xb - 0.01, xb + 0.01], [y_val, y_val], "r-", lw=2, zorder=5)
        else:
            y_bars = np.arange(wall_t + 0.05, outer_h - wall_t, 0.15)
            x_val  = pts[0][0]
            for yb in y_bars:
                ax.plot([x_val, x_val], [yb - 0.01, yb + 0.01], "r-", lw=2, zorder=5)

    # Corner bars
    for xc, yc in [(0.04, 0.04), (outer_w-0.04, 0.04),
                   (0.04, outer_h-0.04), (outer_w-0.04, outer_h-0.04)]:
        ax.add_patch(Circle((xc, yc), 0.025, color="darkred", zorder=10))

    # Dimensions
    dim_line(ax, 0, -0.3, outer_w, -0.3, f"{outer_w*1000:.0f}mm", -0.04)
    dim_line(ax, -0.35, 0, -0.35, outer_h, f"{outer_h*1000:.0f}mm", -0.04)
    dim_line(ax, 0, 0.04, wall_t, 0.04, f"{wall_t*1000:.0f}mm wall", 0.04)

    # Elevator door opening (300mm wide cutout in bottom wall)
    door_w = 0.9
    door_x = (outer_w - door_w) / 2
    ax.add_patch(Rectangle((door_x, 0), door_w, wall_t,
                           lw=2, edgecolor="white", facecolor="white", zorder=6))
    ax.plot([door_x, door_x], [0, wall_t], "k--", lw=1.5, zorder=7)
    ax.plot([door_x+door_w, door_x+door_w], [0, wall_t], "k--", lw=1.5, zorder=7)
    ax.text(outer_w/2, -0.12, f"Door opening\n{int(door_w*1000)}mm", ha="center",
           fontsize=8, color="#555")

    # Lintel over door
    lintel_h = 0.25
    ax.add_patch(Rectangle((door_x, wall_t), door_w, lintel_h,
                           lw=1.5, edgecolor="#8B0000", facecolor="#FFDDD0",
                           alpha=0.7, zorder=7))
    ax.text(outer_w/2, wall_t + lintel_h/2, "Lintel L250",
           ha="center", va="center", fontsize=7.5, color="#8B0000")

    # Notes box
    ax.text(outer_w + 0.2, outer_h * 0.8,
           "ELEVATOR SHAFT PLAN\n\n"
           f"Shaft: {shaft_w:.1f}×{shaft_h:.1f}m (internal)\n"
           f"Wall t={int(wall_t*1000)}mm  B30\n"
           "Vert bars: Φ12@200 each face\n"
           "Horiz bars: Φ10@200 each face\n"
           f"Cover: {cover}mm coastal\n\n"
           "IS 466 §5.5 core wall\n"
           "IS 413 §8 ductile core\n\n"
           "Door opening: 900mm wide\n"
           "Lintel: 300×250mm + 2Φ16",
           fontsize=9, va="top", color="#333",
           bbox=dict(boxstyle="round,pad=0.5", facecolor="#EEF4FF",
                    edgecolor="#2c5f9e", alpha=0.95))

    ax.set_xlim(-0.6, outer_w + 2.5)
    ax.set_ylim(-0.6, outer_h + 0.5)
    ax.set_xlabel("X (m)"); ax.set_ylabel("Y (m)")
    ax.set_title("ELEVATOR SHAFT — Plan Section\n"
                f"IS 466 §5.5 + IS 413 §8 | Core wall t={int(wall_t*1000)}mm",
                fontsize=11, fontweight="bold")
    ax.grid(True, alpha=0.2)

    fig.suptitle("ELEVATOR SHAFT SECTION  |  IS 466 §5.5 / IS 413 §8  |  DWG D-03",
                fontsize=12, fontweight="bold")
    path = os.path.join(OUT, "elevator_shaft_section.png")
    plt.savefig(path, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close()
    print("    ✓ elevator_shaft_section.png")
    return path

# ─── Drawing 4: Full Building Section (All 14 Floors) ───────────

def draw_building_section():
    print("  Drawing: building_section_14floors.png")

    fig, ax = plt.subplots(figsize=(18, 28))
    fig.patch.set_facecolor("white")
    ax.set_facecolor("#F0F4F0")

    # Building dimensions
    B_width = 20.0  # m building width
    B_base  = -1.5  # m foundation level

    # Colours
    c_conc  = "#C8D8E8"   # concrete
    c_slab  = "#D0E0D0"   # slab
    c_found = "#C0B080"   # foundation
    c_wall  = "#B8C8D8"   # wall
    c_fill  = "#E8DCC0"   # soil fill

    # Ground
    ax.fill_between([-2, B_width+2], [B_base-0.5, B_base-0.5], [0, 0],
                   color=c_fill, alpha=0.5)
    ax.axhline(0, color="#8B6914", lw=2, ls="--", label="Ground level")

    # Foundations
    for xf, w_f in [(0, 1.2), (4.5, 1.2), (9.0, 1.5), (13.5, 1.2), (19, 1.2)]:
        ax.add_patch(Rectangle((xf - w_f/2, B_base), w_f, 0.6,
                               lw=1.5, edgecolor="#6B4B20", facecolor=c_found))
        ax.add_patch(Rectangle((xf - 0.25, B_base + 0.6), 0.5, -B_base,
                               lw=1.5, edgecolor="#6B4B20", facecolor=c_found, alpha=0.5))

    ax.text(B_width/2, B_base - 0.3, "FOUNDATION LEVEL  (pad footings / pile caps per DWG S-FND)",
           ha="center", fontsize=8, color="#6B4B20", style="italic")

    # Floors
    slab_c    = 0.22  # m slab thickness
    beam_h_b  = 0.50  # beam depth
    col_dims  = (0.50, 0.50)

    # Column positions
    col_x_pos = [0, 4.5, 9.0, 13.5, 19.0]

    for fl in range(n_floors):
        z0 = fl * h_story

        # Slab
        ax.add_patch(Rectangle((0, z0 + h_story - slab_c), B_width, slab_c,
                               lw=1, edgecolor="#1a3a6b", facecolor=c_slab, alpha=0.8))

        # Downstand beams (schematic, below slab)
        for bx in [0, 4.5, 9.0, 13.5, 19.0]:
            ax.add_patch(Rectangle((bx - 0.15, z0 + h_story - slab_c - beam_h_b + slab_c),
                                  0.30, beam_h_b - slab_c,
                                  lw=1, edgecolor="#2c5f9e", facecolor=c_conc, alpha=0.6))

        # Columns
        for cx in col_x_pos:
            ax.add_patch(Rectangle((cx - col_dims[0]/2, z0),
                                  col_dims[0], h_story - slab_c,
                                  lw=1, edgecolor="#1a3a6b", facecolor=c_conc, alpha=0.85))

        # Floor label
        ax.text(-1.6, z0 + h_story/2, f"F{fl+1:02d}",
               ha="center", va="center", fontsize=8, fontweight="bold",
               color="#1a3a6b",
               bbox=dict(boxstyle="round,pad=0.2", facecolor="white", alpha=0.9))

        # Floor elevation
        ax.text(B_width + 0.4, z0 + h_story - slab_c/2,
               f"+{z0 + h_story:.1f}m",
               ha="left", va="center", fontsize=7.5, color="#444")

        # Story height dimension (first floor only)
        if fl == 0:
            dim_line(ax, -1.0, 0, -1.0, h_story, f"h={h_story:.1f}m", -0.06)

    # Roof
    z_roof = n_floors * h_story
    ax.add_patch(Rectangle((0, z_roof), B_width, slab_c + 0.05,
                           lw=2, edgecolor="#1a3a6b", facecolor=c_slab, alpha=0.9))
    ax.text(B_width/2, z_roof + 0.1, "ROOF SLAB",
           ha="center", fontsize=9, fontweight="bold", color="#1a3a6b")

    # Core walls (elevator shaft — schematic)
    core_x = 8.8; core_w = 2.5; wall_t_ = 0.25
    for fl in range(n_floors):
        z0 = fl * h_story
        ax.add_patch(Rectangle((core_x, z0), wall_t_, h_story,
                               lw=1, edgecolor="#8B0000", facecolor=c_wall, alpha=0.9))
        ax.add_patch(Rectangle((core_x + core_w - wall_t_, z0), wall_t_, h_story,
                               lw=1, edgecolor="#8B0000", facecolor=c_wall, alpha=0.9))
    ax.text(core_x + core_w/2, z_roof + 0.3, "CORE\n(elev.)",
           ha="center", fontsize=7.5, color="#8B0000", fontweight="bold")

    # Total height dimension
    dim_line(ax, -2.2, 0, -2.2, z_roof, f"H={H_total:.0f}m\n({n_floors} floors)",
            -0.08, fontsize=8)

    # Width dimension
    dim_line(ax, 0, -0.8, B_width, -0.8, f"B ≈ {B_width:.0f}m", -0.05)

    # Material callouts
    callouts = [
        (5.0, z_roof - 2.0, "B30 columns\n500×500mm\n8Φ20"),
        (2.5, z_roof - 5.5, "B25 slab t=240mm\nΦ12@150 top\nΦ12@200 bot"),
        (14.0, z_roof - 4.0, "B30 beams\n300×500mm\nIS 466 §6"),
    ]
    for xc, yc, txt in callouts:
        ax.text(xc, yc, txt, ha="center", va="center", fontsize=7.5, color="#333",
               bbox=dict(boxstyle="round,pad=0.3", facecolor="lightyellow",
                        edgecolor="#C8A000", alpha=0.9))

    # Title block
    ax.text(B_width/2, -1.1,
           f"14-STORY RC BUILDING  |  H={H_total:.0f}m  |  {n_floors} floors @ h={h_story:.1f}m  |  "
           f"IS 466 / IS 413 / IS 1225",
           ha="center", fontsize=9, fontweight="bold", color="#1a3a6b",
           bbox=dict(boxstyle="round", facecolor="#EEF4FF", edgecolor="#2c5f9e"))

    ax.set_xlim(-3.0, B_width + 2.5)
    ax.set_ylim(B_base - 0.8, z_roof + 1.2)
    ax.set_xlabel("X (m)", fontsize=10)
    ax.set_ylabel("Z — Height (m)", fontsize=10)
    ax.set_title(f"FULL BUILDING SECTION — All {n_floors} Floors\n"
                f"H={H_total:.0f}m | {col_dims[0]*1000:.0f}×{col_dims[1]*1000:.0f}mm columns | "
                f"t={int(slab_c*1000)}mm slabs | B30/B25 concrete",
                fontsize=11, fontweight="bold")
    ax.grid(True, alpha=0.25, linewidth=0.5)
    ax.legend(fontsize=9, loc="upper right")

    # Floor table on right
    ystart = z_roof - 1.0
    for i in range(min(7, n_floors)):
        fl = n_floors - 1 - i
        z0 = fl * h_story
        ax.text(B_width + 1.0, z0 + h_story/2,
               f"F{fl+1:02d} | +{z0+h_story:.1f}m",
               ha="left", va="center", fontsize=7, color="#555",
               fontfamily="monospace")

    fig.suptitle(f"FULL BUILDING SECTION  |  14-STORY RC  |  IS 466 / IS 413  |  DWG D-04",
                fontsize=12, fontweight="bold")
    path = os.path.join(OUT, "building_section_14floors.png")
    plt.savefig(path, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close()
    print(f"    ✓ building_section_14floors.png  [H={H_total:.0f}m, {n_floors} floors]")
    return path

# ─── HTML Report ─────────────────────────────────────────────────

def build_detail_report(paths):
    d = {k: v.replace(os.path.dirname(__file__) + "/", "") for k, v in paths.items()}

    html = f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="UTF-8">
<title>Detail Drawings — IS 466 / IS 413</title>
<style>
  body{{font-family:'Segoe UI',Arial,sans-serif;max-width:1300px;margin:30px auto;padding:0 20px;color:#222;}}
  h1{{color:#1a3a6b;border-bottom:3px solid #1a3a6b;padding-bottom:8px;}}
  h2{{color:#2c5f9e;margin-top:26px;}}
  .grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(580px,1fr));gap:20px;margin:16px 0;}}
  .card{{background:white;border-radius:8px;box-shadow:0 2px 8px rgba(0,0,0,.1);overflow:hidden;}}
  .card img{{width:100%;cursor:pointer;}}
  .card-body{{padding:12px 16px;}}
  .card-title{{font-weight:bold;color:#1a3a6b;font-size:.95em;margin-bottom:4px;}}
  .card-std{{font-size:.8em;color:#777;font-style:italic;}}
  .box{{background:#eef4ff;border-left:4px solid #2c5f9e;padding:12px 16px;margin:12px 0;border-radius:0 6px 6px 0;}}
  table{{border-collapse:collapse;width:100%;margin:12px 0;font-size:.87em;}}
  th{{background:#1a3a6b;color:white;padding:7px 10px;}}
  td{{padding:6px 10px;border-bottom:1px solid #ddd;}}
  footer{{margin-top:50px;font-size:.8em;color:#999;border-top:1px solid #ddd;padding-top:14px;text-align:center;}}
</style>
</head>
<body>
<h1>Detail Drawings — Phase 7 (ספר חישובים)</h1>
<p><strong>Project:</strong> 14-Story RC Building | IS 466 / IS 413 / IS 1225<br>
<strong>Standards:</strong> IS 466 (RC design) · IS 413 (seismic) · IS 1225 (loads)<br>
<strong>Materials:</strong> B25 slab · B30 beams + columns + walls · B400 rebar<br>
<strong>Generated:</strong> 2026-03-14</p>

<div class="box">
<strong>Final ספר חישובים Drawings (Phase 7):</strong><br>
These details complete the structural calculation book. Combined with the compliance report,
support structures report, and beam design report, this forms a complete Israeli ספר חישובים.
</div>

<h2>Structural Detail Drawings</h2>
<div class="grid">
  <div class="card">
    <a href="{d['beam_col']}" target="_blank"><img src="{d['beam_col']}"></a>
    <div class="card-body">
      <div class="card-title">DWG D-01 — Beam-Column Connection Detail</div>
      <div class="card-std">IS 466 §8.3 | B30/B25/B400 | Anchorage lbd≥350mm | Stirrups Φ10@100 (joint)</div>
    </div>
  </div>
  <div class="card">
    <a href="{d['wall_slab']}" target="_blank"><img src="{d['wall_slab']}"></a>
    <div class="card-body">
      <div class="card-title">DWG D-02 — Wall-Slab Connection Detail</div>
      <div class="card-std">IS 466 §5.5 + §7 | IS 413 §8 (ductile wall) | Dowels Φ12@300 at constr. joint</div>
    </div>
  </div>
  <div class="card">
    <a href="{d['elevator']}" target="_blank"><img src="{d['elevator']}"></a>
    <div class="card-body">
      <div class="card-title">DWG D-03 — Elevator Shaft Section</div>
      <div class="card-std">IS 466 §5.5 core wall | IS 413 §8 | t=250mm | Φ12@200 vert+horiz</div>
    </div>
  </div>
  <div class="card" style="grid-column:1/-1">
    <a href="{d['building']}" target="_blank"><img src="{d['building']}"></a>
    <div class="card-body">
      <div class="card-title">DWG D-04 — Full Building Section — All 14 Floors</div>
      <div class="card-std">H={H_total:.0f}m | {n_floors} floors @ h={h_story:.0f}m | 500×500mm cols | t=240mm slabs | IS 466 / IS 413</div>
    </div>
  </div>
</div>

<h2>Summary of Structural System</h2>
<table>
<tr><th>Element</th><th>Dimensions</th><th>Material</th><th>Reinforcement</th><th>Standard</th></tr>
<tr><td>Floor slab</td><td>t = 240mm</td><td>B25</td><td>Φ12@150 top / Φ12@200 bot</td><td>IS 466 §7</td></tr>
<tr><td>Beams (typ.)</td><td>300×500mm</td><td>B30</td><td>4Φ16 bot / 3Φ16 top / Φ10@100-200</td><td>IS 466 §6</td></tr>
<tr><td>Columns (typ.)</td><td>500×500mm</td><td>B30</td><td>8Φ20  As=2513mm²</td><td>IS 466 §5</td></tr>
<tr><td>Core walls</td><td>t = 250mm</td><td>B30</td><td>Φ12@200 vert+horiz (each face)</td><td>IS 466 §5.5</td></tr>
<tr><td>Pad footings</td><td>As per N_Ed</td><td>B25</td><td>Φ14 mesh (B×L/5 strips)</td><td>IS 466 §8.2</td></tr>
<tr><td>Seismic zone</td><td>2A (Netanya)</td><td colspan="2">Fb = 6,246 kN | T1 = 1.24s | q = 3.5</td><td>IS 413</td></tr>
</table>

<h2>Calculation Book Structure (ספר חישובים)</h2>
<table>
<tr><th>Part</th><th>Content</th><th>Report File</th></tr>
<tr><td>Part A — Project data</td><td>Loads, materials, alternatives</td><td>compliance_report.html</td></tr>
<tr><td>Part B1 — Slab design</td><td>Moments, As, deflection (STRAP)</td><td>index.html → Phase 2 drawings</td></tr>
<tr><td>Part B2 — Beam design</td><td>IS 466 §6-7, critical beams</td><td>beam_design_report.html</td></tr>
<tr><td>Part B3 — Seismic</td><td>IS 413, Fb=6246kN, T1=1.24s</td><td>support_report.html</td></tr>
<tr><td>Part B4 — Columns/Walls</td><td>N-M interaction, slenderness</td><td>support_report.html</td></tr>
<tr><td>Part B5 — Foundation</td><td>Pad/combined/pile sizing</td><td>support_report.html</td></tr>
<tr><td>Part B6 — Details</td><td>Connection details, building section</td><td>detail_drawings_report.html</td></tr>
</table>

<footer>Detail Drawings Report | 14-Story RC Building | IS 466 / IS 413 / IS 1225 | 2026-03-14</footer>
</body></html>"""

    rpt_path = os.path.join(os.path.dirname(__file__), "detail_drawings_report.html")
    with open(rpt_path, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"    ✓ detail_drawings_report.html")
    return rpt_path

# ─── MAIN ───────────────────────────────────────────────────────
print("\nGenerating Phase 7 detail drawings...")
paths = {}
paths["beam_col"]  = draw_beam_column_connection()
paths["wall_slab"] = draw_wall_slab_connection()
paths["elevator"]  = draw_elevator_section()
paths["building"]  = draw_building_section()
build_detail_report(paths)

print(f"\n✓ 4 detail drawings + HTML report")
print(f"  DWG D-01: Beam-column connection detail")
print(f"  DWG D-02: Wall-slab connection detail")
print(f"  DWG D-03: Elevator shaft plan section")
print(f"  DWG D-04: Full building section (14 floors, H={H_total:.0f}m)")
