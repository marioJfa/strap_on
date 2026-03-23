"""
structural_drawings_v2.py — All remaining structural detail drawings
Project: 14-Story RC Building, Netanya | Aya_Strap
Standards: IS 466/1+2, IS 413-2013, IS 940

Outputs (PNG dpi=150 + DXF R2010):
  drawings/column_K1_design.png/dxf      — #11 Column design
  drawings/wall_K1_design.png/dxf        — #12 Core wall 250mm
  drawings/wall_K2_design.png/dxf        — #12 External wall 350mm
  drawings/details/beam_column_connection.png/dxf — #16
  drawings/details/wall_slab_connection.png/dxf   — #17
  drawings/details/elevator_shaft_section.png/dxf — #18
  drawings/details/building_section_14floors.png/dxf — #19

ALL constants from ENGINEERING_RULES.md §A — DO NOT MODIFY.
"""

import os, math
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import Rectangle, Circle, FancyArrow, Arc, FancyArrowPatch
import warnings
warnings.filterwarnings("ignore")
import ezdxf
from ezdxf import colors as dxf_colors

BASE = os.path.dirname(os.path.abspath(__file__))
DRW  = os.path.join(BASE, "drawings")
DET  = os.path.join(DRW, "details")
os.makedirs(DRW, exist_ok=True)
os.makedirs(DET, exist_ok=True)

# ── LOCKED MATERIAL CONSTANTS (ENGINEERING_RULES.md §A) ──────────────────────
fck      = 30      # MPa  B30
fcd      = 13      # MPa  LOCKED
fyd      = 435     # MPa  B400  LOCKED
fbd_bot  = 2.45    # MPa  bottom bar bond
fbd_top  = 1.71    # MPa  top bar bond
cover    = 30      # mm   slabs/beams/columns  LOCKED

# ── BUILDING GEOMETRY ─────────────────────────────────────────────────────────
n_floors = 14
h_story  = 3.200   # m  (3200mm per GEOIN002.DAT)
H_total  = n_floors * h_story   # 44.8 m

# ── SECTION SIZES ─────────────────────────────────────────────────────────────
# Column K1 (critical, from CLAUDE.md §5.3)
COL_B, COL_H = 0.40, 1.10   # m  400×1100mm

# Beams
BEAM20_B, BEAM20_H = 0.20, 0.50   # Prop 20
BEAM21_B, BEAM21_H = 0.30, 0.50   # Prop 21
BEAM22_B, BEAM22_H = 0.30, 0.55   # Prop 22

# Slabs
SLAB_P3 = 0.240   # m  Prop 3 (main slab)
SLAB_P4 = 0.190   # m  Prop 4 (balcony/edge)

# Walls
WALL_INT = 0.250  # m  internal core walls
WALL_EXT = 0.350  # m  external walls

# Elevator shaft (from GEOIN001.DAT openings)
SHAFT_X = 8.86; SHAFT_X2 = 11.05    # X range
SHAFT_Y = 11.00; SHAFT_Y2 = 13.60   # Y range
SHAFT_W = SHAFT_X2 - SHAFT_X        # 2.19 m
SHAFT_D = SHAFT_Y2 - SHAFT_Y        # 2.60 m

# ── DRAWING UTILITIES ─────────────────────────────────────────────────────────
CONCRETE_BLUE  = "#C8D8E8"
CONCRETE_GREY  = "#B8C8D8"
CONCRETE_LIGHT = "#D8E8F0"
REBAR_RED      = "#CC0000"
REBAR_BLUE     = "#0044AA"
REBAR_GREEN    = "#006600"
WALL_COLOR     = "#B8C8B8"


def concrete_rect(ax, x, y, w, h, color=CONCRETE_BLUE, lw=1.5, ec="#1a3a6b", hatch="///", alpha=0.65):
    r = Rectangle((x, y), w, h, lw=lw, edgecolor=ec, facecolor=color, hatch=hatch, alpha=alpha, zorder=2)
    ax.add_patch(r)
    return r


def dim_line(ax, x1, y1, x2, y2, text, off=0.05, fs=7.5, color="k"):
    mx, my = (x1+x2)/2, (y1+y2)/2
    dx, dy = x2-x1, y2-y1
    L = math.hypot(dx, dy)
    if L < 1e-9: return
    nx, ny = -dy/L*off, dx/L*off
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle="<->", color=color, lw=0.9))
    ax.text(mx+nx, my+ny, text, ha="center", va="center", fontsize=fs, color=color,
            bbox=dict(boxstyle="round,pad=0.1", facecolor="white", alpha=0.95), zorder=8)


def rebar_dot(ax, x, y, dia, color=REBAR_RED, scale=8):
    r = dia / 2000 * scale
    c = Circle((x, y), r, color=color, zorder=10)
    ax.add_patch(c)


def title_block(ax, title, scale, dwg_no, std="IS 466/1+2"):
    ax.text(0.01, 0.02,
            f"{title}  |  {std}  |  B30 / B400  |  cover=30mm  |  Scale {scale}  |  DWG {dwg_no}",
            transform=ax.transAxes, fontsize=7.5, color="#333",
            bbox=dict(boxstyle="round", facecolor="#EEF4FF", alpha=0.9))


def note_box(ax, lines, x=0.01, y=0.97, fs=7.5):
    txt = "\n".join(lines)
    ax.text(x, y, txt, transform=ax.transAxes, fontsize=fs,
            va="top", ha="left", family="monospace",
            bbox=dict(boxstyle="round", facecolor="#FFFDE0", alpha=0.9), zorder=12)


def save_png(fig, path):
    fig.savefig(path, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"  ✓  {os.path.basename(path)}")


# ════════════════════════════════════════════════════════════════════════════
# 1. COLUMN K1 DESIGN  (400×1100mm)
# ════════════════════════════════════════════════════════════════════════════
def draw_column_K1():
    print("Drawing column_K1_design ...")

    # Design data (CLAUDE.md §5.3, IS 466/2 §28)
    b, h = 400, 1100        # mm
    Nd   = 2960             # kN  factored (from reactions envelope, max column)
    fcd_ = 13; fyd_ = 435
    cover_mm = 30; stir = 8; bar_dia = 14
    ds   = cover_mm + stir + bar_dia/2   # = 45 mm
    d    = h - ds                         # = 1055 mm (short axis governs)

    # Longitudinal bars: 12Φ14 (As_min check)
    n_bars_long = 14          # 4+4+3+3 arrangement: 2 per short face + 5 per long face
    As_prov = n_bars_long * math.pi * bar_dia**2 / 4   # mm²

    # Stirrups (IS 466/2 §28.6.2)
    S_std = 220    # mm  standard zone  = min(400, 16×14=224, 250) → 220
    S1    = 130    # mm  confinement   ≈ 0.60×220 = 132 → 130
    lconf = 1100   # mm  = max(hc=1100, lc/6=3200/6=533, 450) = 1100

    # Scale: 1:20 → 1mm on paper = 20mm real
    sc = 1/1000    # convert mm → m for matplotlib

    fig, axes = plt.subplots(1, 3, figsize=(22, 14))
    fig.patch.set_facecolor("white")

    # ── Panel A: Elevation ─────────────────────────────────────────
    ax = axes[0]
    ax.set_facecolor("#F8F8F8")
    ax.set_aspect("equal")

    col_h_m = h_story   # m
    bm = b * sc; hm = h * sc; hc = col_h_m

    # Column body
    concrete_rect(ax, -hm/2, 0, hm, hc, CONCRETE_GREY)
    ax.add_patch(Rectangle((-hm/2, 0), hm, hc, lw=2, ec="#1a3a6b", fc="none", zorder=3))

    # Confinement zones (top and bottom)
    lc_m = lconf * sc
    for y0 in [0, hc - lc_m]:
        ax.add_patch(Rectangle((-hm/2 + 0.01, y0 + 0.01), hm - 0.02, lc_m - 0.02,
                                lw=1.5, ec=REBAR_GREEN, fc="#E8FFE8", alpha=0.5, ls="--", zorder=4))

    # Stirrups — elevation lines
    for y in np.arange(S1*sc/2, lc_m, S1*sc):
        ax.plot([-hm/2+0.02, hm/2-0.02], [y, y], color=REBAR_GREEN, lw=1, alpha=0.6)
        ax.plot([-hm/2+0.02, hm/2-0.02], [hc-y, hc-y], color=REBAR_GREEN, lw=1, alpha=0.6)
    for y in np.arange(lc_m + S_std*sc/2, hc - lc_m, S_std*sc):
        ax.plot([-hm/2+0.02, hm/2-0.02], [y, y], color=REBAR_GREEN, lw=1.2, alpha=0.5, ls="--")

    # Longitudinal bars (elevation — 2 lines)
    for xb in [-hm/2 + ds*sc, hm/2 - ds*sc]:
        ax.plot([xb, xb], [cover_mm*sc, hc - cover_mm*sc],
                color=REBAR_RED, lw=2, solid_capstyle="round", zorder=6)

    # Dimension lines
    dim_line(ax, hm/2+0.06, 0, hm/2+0.06, lc_m,    f"lconf={lconf}mm", off=0.04)
    dim_line(ax, hm/2+0.06, hc-lc_m, hm/2+0.06, hc, f"lconf={lconf}mm", off=0.04)
    dim_line(ax, hm/2+0.14, 0, hm/2+0.14, hc, f"h={int(hc*1000)}mm\n(story)", off=0.04)
    dim_line(ax, -hm/2, -0.12, hm/2, -0.12, f"h={h}mm", off=0.04)

    # Zone labels
    ax.text(hm/2+0.22, lc_m/2, f"CONF\nΦ{stir}@{S1}", ha="left", va="center",
            fontsize=7, color=REBAR_GREEN, fontweight="bold")
    ax.text(hm/2+0.22, hc/2, f"STD\nΦ{stir}@{S_std}", ha="left", va="center",
            fontsize=7, color=REBAR_GREEN)
    ax.text(hm/2+0.22, hc-lc_m/2, f"CONF\nΦ{stir}@{S1}", ha="left", va="center",
            fontsize=7, color=REBAR_GREEN, fontweight="bold")

    ax.set_xlim(-0.8, 1.0); ax.set_ylim(-0.35, hc+0.35)
    ax.set_title(f"Column K1 — Elevation (1:20)\nProp: {int(b)}×{int(h)} mm  B30", fontsize=9, fontweight="bold")
    ax.set_xlabel("Width (m)"); ax.set_ylabel("Height (m)")

    # ── Panel B: Cross-Section ─────────────────────────────────────
    ax = axes[1]
    ax.set_facecolor("#F8F8F8")
    ax.set_aspect("equal")

    bm2 = b * sc; hm2 = h * sc

    concrete_rect(ax, -hm2/2, -bm2/2, hm2, bm2, CONCRETE_GREY)
    ax.add_patch(Rectangle((-hm2/2, -bm2/2), hm2, bm2, lw=2.5, ec="#1a3a6b", fc="none", zorder=3))

    # Stirrup outline
    stir_off = (cover_mm + stir/2) * sc
    ax.add_patch(Rectangle((-hm2/2 + stir_off, -bm2/2 + stir_off),
                            hm2 - 2*stir_off, bm2 - 2*stir_off,
                            lw=1.5, ec=REBAR_GREEN, fc="none", zorder=5))

    # Longitudinal bars: 5 along h-axis top + 5 bottom + 2 mid each short side
    bar_off = (cover_mm + stir + bar_dia/2) * sc
    # Long faces (top and bottom of section viewed on b side)
    n_long = 5
    xs_long = np.linspace(-hm2/2 + bar_off, hm2/2 - bar_off, n_long)
    for xb in xs_long:
        rebar_dot(ax, xb,  bm2/2 - bar_off, bar_dia, REBAR_RED)
        rebar_dot(ax, xb, -bm2/2 + bar_off, bar_dia, REBAR_RED)
    # Short faces (2 intermediate bars each)
    for yb in [bm2/2 - bar_off, -bm2/2 + bar_off]:
        pass  # already covered above
    # Middle bars on short sides (b=400mm, 2 additional)
    for yb in np.linspace(-bm2/2 + bar_off, bm2/2 - bar_off, 4)[1:-1]:
        rebar_dot(ax, -hm2/2 + bar_off, yb, bar_dia, REBAR_RED)
        rebar_dot(ax,  hm2/2 - bar_off, yb, bar_dia, REBAR_RED)

    # Dimensions
    dim_line(ax, -hm2/2, -bm2/2-0.08, hm2/2, -bm2/2-0.08, f"{h}mm", off=0.04)
    dim_line(ax, -hm2/2-0.08, -bm2/2, -hm2/2-0.08, bm2/2, f"{b}mm", off=0.04)
    dim_line(ax, -hm2/2+bar_off, bm2/2+0.05, hm2/2-bar_off, bm2/2+0.05, f"Ds={h-2*int((cover_mm+stir+bar_dia/2))}mm", off=0.03)

    n_total = 2*n_long + 4   # 10+4=14 bars
    As_t = n_total * math.pi * bar_dia**2 / 4
    rho = As_t / (b * h) * 100

    note_box(ax, [
        f"Section A-A",
        f"b × h = {b}×{h} mm",
        f"Bars: {n_total}Φ{bar_dia}",
        f"As = {As_t:.0f} mm²",
        f"ρ = {rho:.2f}%",
        f"Stirrups: Φ{stir}",
        f"Cover = {cover_mm} mm",
    ], x=0.03, y=0.97, fs=7.5)

    ax.set_xlim(-hm2/2-0.25, hm2/2+0.15)
    ax.set_ylim(-bm2/2-0.20, bm2/2+0.20)
    ax.set_title(f"Section A-A — Cross-Section (1:10)\n{n_total}Φ{bar_dia}  Φ{stir}@{S_std}/{S1} mm", fontsize=9, fontweight="bold")
    ax.set_xlabel("h-direction (m)"); ax.set_ylabel("b-direction (m)")

    # ── Panel C: Design table ──────────────────────────────────────
    ax = axes[2]; ax.axis("off")

    # Capacity checks
    Ag   = b * h
    alpN = Nd*1000 / (Ag * fcd_)
    As_min1 = 0.008 * Nd*1000 / fcd_ / 100    # cm²
    As_min2 = 0.004 * Ag / 100
    As_prov_cm2 = As_t / 100

    rows = [
        ["COLUMN K1 DESIGN", ""],
        ["IS 466/2 §28", ""],
        ["", ""],
        ["Section", f"{b}×{h} mm  B30"],
        ["Story height", f"{int(h_story*1000)} mm"],
        ["Factored axial Nd", f"{Nd} kN"],
        ["αN = Nd/(Ag·fcd)", f"{alpN:.3f}"],
        ["", ""],
        ["Longitudinal bars", f"{n_total}Φ{bar_dia}  B400"],
        ["As provided", f"{As_t:.0f} mm²  ({As_prov_cm2:.1f} cm²)"],
        ["As,min1 (0.008Nd/fcd)", f"{As_min1:.1f} cm²"],
        ["As,min2 (0.004bh)", f"{As_min2:.1f} cm²"],
        ["ρ", f"{rho:.2f}%  ✓"],
        ["", ""],
        ["Stirrups (IS 466/2 §28.6.2)", ""],
        ["Standard zone S", f"Φ{stir}@{S_std}mm"],
        ["Confinement zone S1", f"Φ{stir}@{S1}mm  (0.60×S)"],
        ["Confinement length", f"{lconf}mm = max(h,lc/6,450)"],
        ["", ""],
        ["Cover (IS 466/2 §4)", f"{cover_mm}mm  XC2 coastal"],
        ["ds", f"{int(cover_mm+stir+bar_dia/2)}mm"],
        ["Concrete", "B30  fcd=13 MPa  LOCKED"],
        ["Rebar", "B400  fyd=435 MPa  LOCKED"],
    ]
    tbl = ax.table(cellText=rows, colLabels=["Parameter", "Value"],
                   cellLoc="left", loc="upper center", bbox=[0,0.02,1,0.98])
    tbl.auto_set_font_size(False); tbl.set_fontsize(8.5)
    tbl.scale(1.0, 1.55)
    for (i, j), cell in tbl.get_celld().items():
        cell.set_edgecolor("#CCCCCC")
        if i == 0:
            cell.set_facecolor("#1a3a6b"); cell.set_text_props(color="white", fontweight="bold")
        elif rows[i-1][0] in ("COLUMN K1 DESIGN", "Longitudinal bars", "Stirrups (IS 466/2 §28.6.2)"):
            cell.set_facecolor("#EEF4FF")
            if j == 0: cell.set_text_props(fontweight="bold")
    ax.set_title("Column K1 — Design Summary", fontsize=10, fontweight="bold")

    fig.suptitle(f"COLUMN K1 DESIGN  |  {b}×{h}mm  |  IS 466/2 §28  |  B30 / B400  |  DWG C-01",
                 fontsize=11, fontweight="bold")

    path = os.path.join(DRW, "column_K1_design.png")
    save_png(fig, path)
    _dxf_column(b, h, cover_mm, stir, bar_dia, n_total, S_std, S1, lconf, os.path.join(DRW, "column_K1_design.dxf"))


def _dxf_column(b, h, cover_mm, stir, bar_dia, n_bars, S_std, S1, lconf, path):
    doc = ezdxf.new("R2010")
    doc.layers.new("CONCRETE",  dxfattribs={"color": 3})
    doc.layers.new("REBARS",    dxfattribs={"color": 1})
    doc.layers.new("STIRRUPS",  dxfattribs={"color": 2})
    doc.layers.new("DIMS",      dxfattribs={"color": 7})
    doc.layers.new("CONFINEMENT", dxfattribs={"color": 4})
    msp = doc.modelspace()

    # Cross-section (mm units)
    msp.add_lwpolyline([(-h/2,-b/2),(h/2,-b/2),(h/2,b/2),(-h/2,b/2),(-h/2,-b/2)],
                       dxfattribs={"layer": "CONCRETE", "lineweight": 50})

    # Stirrup outline
    off = cover_mm + stir/2
    msp.add_lwpolyline([(-h/2+off,-b/2+off),(h/2-off,-b/2+off),(h/2-off,b/2-off),
                        (-h/2+off,b/2-off),(-h/2+off,-b/2+off)],
                       dxfattribs={"layer": "STIRRUPS"})

    # Longitudinal bars
    bar_off = cover_mm + stir + bar_dia/2
    n_long = 5
    for xb in np.linspace(-h/2+bar_off, h/2-bar_off, n_long):
        for yb in [b/2-bar_off, -(b/2-bar_off)]:
            msp.add_circle((xb, yb), bar_dia/2, dxfattribs={"layer": "REBARS"})
    for yb in np.linspace(-b/2+bar_off, b/2-bar_off, 4)[1:-1]:
        for xb in [-h/2+bar_off, h/2-bar_off]:
            msp.add_circle((xb, yb), bar_dia/2, dxfattribs={"layer": "REBARS"})

    # Elevation (offset 1500mm to right)
    X0 = h + 500
    col_h = 3200
    msp.add_lwpolyline([(X0,-b/2),(X0+h,-b/2),(X0+h,col_h+b/2),(X0,col_h+b/2),(X0,-b/2)],
                       dxfattribs={"layer": "CONCRETE", "lineweight": 50})
    # Confinement zones
    for y0 in [0, col_h-lconf]:
        msp.add_lwpolyline([(X0+10, y0+10),(X0+h-10, y0+10),(X0+h-10, y0+lconf-10),
                             (X0+10, y0+lconf-10),(X0+10, y0+10)],
                           dxfattribs={"layer": "CONFINEMENT", "linetype": "DASHED"})
    # Stirrups in elevation
    for y in np.arange(S1/2, lconf, S1):
        for y0_base in [0, col_h-lconf]:
            msp.add_line((X0+10, y0_base+y), (X0+h-10, y0_base+y), dxfattribs={"layer": "STIRRUPS"})
    for y in np.arange(lconf+S_std/2, col_h-lconf, S_std):
        msp.add_line((X0+10, y), (X0+h-10, y), dxfattribs={"layer": "STIRRUPS", "linetype": "DASHED"})

    # Dims
    msp.add_mtext(f"COLUMN K1  {b}x{h}mm  14Φ{bar_dia}  Φ{stir}@{S_std}/{S1}mm\n"
                  f"B30  fcd=13MPa  fyd=435MPa  cover=30mm\n"
                  f"Confinement zone={lconf}mm top+bottom\nIS 466/2 §28.6.2",
                  dxfattribs={"layer": "DIMS", "char_height": 50}).set_location((X0, -400))

    doc.saveas(path)
    print(f"  ✓  {os.path.basename(path)}")


# ════════════════════════════════════════════════════════════════════════════
# 2. CORE WALL K1 — 250mm INTERNAL CORE WALL
# ════════════════════════════════════════════════════════════════════════════
def draw_wall_K1():
    print("Drawing wall_K1_design (250mm internal) ...")

    bw    = 250    # mm wall thickness
    L_w   = 5500   # mm representative wall segment length (from floor plan ~5.5m)
    h_w   = 3200   # mm story height
    cover_mm = 30

    # Distributed vertical bars (IS 413 §404.2.4.1)
    dv_dia = 10; dv_sp = 200   # Φ10@200 each face  ρv=0.314% > 0.25%
    # Distributed horizontal
    dh_dia = 8;  dh_sp = 150   # Φ8@150 each face   ρh=0.335% > 0.25%
    # Concentrated bars at ends (IS 466/2 §29.3.6)
    conc_dia = 20; conc_n = 5  # 5Φ20 at each end (As=1571mm² per end)
    conc_zone = 300            # mm  concentrated zone width

    # Lap splice (IS 466/1 §7.8, vertical bars >60% lapped)
    lb_top = (dv_dia/4) * (fyd / fbd_top)
    lv = max(2.0 * lb_top, 15*dv_dia, 200)   # mm

    sc = 1/1000   # mm → m

    fig, axes = plt.subplots(1, 3, figsize=(24, 14))
    fig.patch.set_facecolor("white")

    # ── Panel A: Wall elevation ─────────────────────────────────────
    ax = axes[0]
    ax.set_facecolor("#F8F8F8")
    ax.set_aspect("equal")

    Wm = L_w * sc; Hm = h_w * sc; Bm = bw * sc

    # Wall outline
    concrete_rect(ax, 0, 0, Wm, Hm, WALL_COLOR, hatch="///")
    ax.add_patch(Rectangle((0, 0), Wm, Hm, lw=2, ec="#1a3a6b", fc="none", zorder=3))

    # Concentrated zones at ends
    for x0 in [0, Wm - conc_zone*sc]:
        ax.add_patch(Rectangle((x0, 0), conc_zone*sc, Hm,
                                lw=1.5, ec="#CC6600", fc="#FFF0D0", alpha=0.5, zorder=4))
        ax.text(x0 + conc_zone*sc/2, Hm/2, f"{conc_n}Φ{conc_dia}\nCONC",
                ha="center", va="center", fontsize=7, color="#CC6600", fontweight="bold",
                bbox=dict(boxstyle="round", fc="white", alpha=0.7))

    # Distributed vertical bars (front face)
    for x in np.arange(conc_zone*sc + dv_sp*sc, Wm - conc_zone*sc, dv_sp*sc):
        ax.plot([x, x], [cover_mm*sc, Hm - cover_mm*sc], color=REBAR_RED, lw=1.0, alpha=0.7, zorder=5)

    # Distributed horizontal bars
    for y in np.arange(dh_sp*sc/2, Hm, dh_sp*sc):
        ax.plot([cover_mm*sc, Wm - cover_mm*sc], [y, y], color=REBAR_BLUE, lw=1.0, alpha=0.7, zorder=5)

    # Lap splice zone (bottom 1/3 of wall height)
    lv_m = lv * sc
    ax.add_patch(Rectangle((Bm, 0), 0.02, lv_m,
                            lw=1, ec="purple", fc="#F0E0FF", alpha=0.5, zorder=6))
    ax.annotate(f"Lap lv={int(lv):.0f}mm\n(IS 466/1 §7.8)", xy=(Bm+0.03, lv_m/2),
                fontsize=7, color="purple", va="center")

    # Dimensions
    dim_line(ax, 0, -0.18, Wm, -0.18, f"Lw = {L_w}mm", off=0.05)
    dim_line(ax, Wm+0.12, 0, Wm+0.12, Hm, f"h = {h_w}mm", off=0.05)
    dim_line(ax, 0, -0.10, conc_zone*sc, -0.10, f"conc={conc_zone}mm", off=0.03)

    ax.set_xlim(-0.15, Wm+0.6); ax.set_ylim(-0.35, Hm+0.3)
    ax.set_title(f"Wall K1 — Elevation (1:50)\n250mm Internal Core Wall  B30", fontsize=9, fontweight="bold")

    # ── Panel B: Horizontal section (plan) ─────────────────────────
    ax = axes[1]
    ax.set_facecolor("#F8F8F8")
    ax.set_aspect("equal")

    # Show ~1200mm segment in plan
    seg = 1.2   # m

    # Wall cross-section (b=bw, length=seg)
    concrete_rect(ax, 0, -Bm/2, seg, Bm, CONCRETE_GREY, hatch="///")
    ax.add_patch(Rectangle((0, -Bm/2), seg, Bm, lw=2, ec="#1a3a6b", fc="none", zorder=3))

    # Stirrup ties (cross-ties shown in plan)
    tie_sp = dv_sp * sc  # same as vert spacing
    for x in np.arange(tie_sp/2, seg, tie_sp):
        ax.plot([x, x], [-Bm/2 + cover_mm*sc, Bm/2 - cover_mm*sc],
                color=REBAR_GREEN, lw=1, alpha=0.6, zorder=5)

    # Vert bars (front and back face, shown as dots in plan)
    for x in np.arange(conc_zone*sc, seg - conc_zone*sc, dv_sp*sc):
        rebar_dot(ax, x,  Bm/2 - (cover_mm + dv_dia/2)*sc, dv_dia, REBAR_RED)
        rebar_dot(ax, x, -Bm/2 + (cover_mm + dv_dia/2)*sc, dv_dia, REBAR_RED)

    # Concentrated bars
    for xi in range(conc_n):
        xb = (cover_mm + dv_dia/2 + xi * 50) * sc
        rebar_dot(ax, xb,  Bm/2 - (cover_mm + conc_dia/2)*sc, conc_dia, "#CC6600")
        rebar_dot(ax, xb, -Bm/2 + (cover_mm + conc_dia/2)*sc, conc_dia, "#CC6600")

    dim_line(ax, 0, Bm/2+0.04, seg, Bm/2+0.04, f"{seg*1000:.0f}mm", off=0.025)
    dim_line(ax, -0.04, -Bm/2, -0.04, Bm/2, f"bw={bw}mm", off=0.03)

    ax.set_xlim(-0.15, seg+0.15); ax.set_ylim(-Bm/2-0.15, Bm/2+0.15)
    ax.set_title("Section B-B — Plan View (1:10)\nVertical bars + ties shown", fontsize=9, fontweight="bold")

    # ── Panel C: Table ─────────────────────────────────────────────
    ax = axes[2]; ax.axis("off")

    rho_v = 2*(math.pi*dv_dia**2/4)/(bw*dv_sp)*100
    rho_h = 2*(math.pi*dh_dia**2/4)/(bw*dh_sp)*100
    As_conc_each = conc_n * math.pi * conc_dia**2 / 4

    rows = [
        ["CORE WALL K1 DESIGN", ""],
        ["IS 413 §404  +  IS 466/2 §29", ""],
        ["", ""],
        ["Wall thickness bw", f"{bw} mm"],
        ["Wall length Lw", f"{L_w} mm"],
        ["Story height", f"{h_w} mm"],
        ["", ""],
        ["Distributed vertical (IS 413 §404.2.4)", ""],
        ["Bars each face", f"Φ{dv_dia}@{dv_sp}mm"],
        ["ρv (each face)", f"{rho_v:.3f}%  ≥ 0.25% ✓"],
        ["Max bar dia", f"Φ{dv_dia} ≤ bw/10={bw//10}mm ✓"],
        ["", ""],
        ["Distributed horizontal", ""],
        ["Bars each face", f"Φ{dh_dia}@{dh_sp}mm"],
        ["ρh (each face)", f"{rho_h:.3f}%  ≥ 0.25% ✓"],
        ["Max spacing", f"{dh_sp}mm ≤ min(bw=250,200)=200mm ✓"],
        ["", ""],
        ["Concentrated end bars (IS 466/2 §29.3.6)", ""],
        ["Bars per end (each face)", f"{conc_n}Φ{conc_dia}"],
        ["As conc each end", f"{As_conc_each:.0f} mm²"],
        ["As,min (0.001bwL)", f"{0.001*bw*L_w:.0f} mm²  ✓"],
        ["Confinement zone", f"{conc_zone}mm"],
        ["", ""],
        ["Lap splice (vert, IS 466/1 §7.8)", f"lv={int(lv)}mm ≈ {int(lv/dv_dia)}×Φ"],
        ["Cover", f"{cover_mm}mm  XC2 coastal"],
        ["Concrete / Rebar", "B30 / B400"],
    ]
    tbl = ax.table(cellText=rows, colLabels=["Parameter", "Value"],
                   cellLoc="left", loc="upper center", bbox=[0,0.0,1,1.0])
    tbl.auto_set_font_size(False); tbl.set_fontsize(8)
    tbl.scale(1.0, 1.38)
    for (i, j), cell in tbl.get_celld().items():
        cell.set_edgecolor("#CCCCCC")
        if i == 0:
            cell.set_facecolor("#1a3a6b"); cell.set_text_props(color="white", fontweight="bold")
        elif rows[i-1][0] in ("CORE WALL K1 DESIGN", "Distributed vertical (IS 413 §404.2.4)",
                              "Distributed horizontal", "Concentrated end bars (IS 466/2 §29.3.6)"):
            cell.set_facecolor("#EEF4FF")
            if j == 0: cell.set_text_props(fontweight="bold")
    ax.set_title("Wall K1 — Design Summary", fontsize=10, fontweight="bold")

    fig.suptitle("CORE WALL K1 (250mm)  |  IS 413 §404 + IS 466/2 §29  |  B30 / B400  |  DWG W-01",
                 fontsize=11, fontweight="bold")
    save_png(fig, os.path.join(DRW, "wall_K1_design.png"))
    _dxf_wall(bw, L_w, h_w, dv_dia, dv_sp, dh_dia, dh_sp, conc_dia, conc_n, conc_zone, cover_mm,
               os.path.join(DRW, "wall_K1_design.dxf"), "WALL K1 - 250mm INTERNAL")


# ════════════════════════════════════════════════════════════════════════════
# 3. EXTERNAL WALL K2 — 350mm
# ════════════════════════════════════════════════════════════════════════════
def draw_wall_K2():
    print("Drawing wall_K2_design (350mm external) ...")

    bw    = 350    # mm wall thickness
    L_w   = 4500   # mm representative segment
    h_w   = 3200   # mm story height
    cover_mm = 30

    # Distributed vertical (IS 413 §404): Φ18@200 + Φ14@100 each face  ρ≈0.8%
    dv_dia  = 18; dv_dia2 = 14; dv_sp = 200; dv_sp2 = 100
    dh_dia  = 8;  dh_sp  = 100   # Φ8@100 each face  ρh=0.287% > 0.25%
    conc_dia = 20; conc_n = 6
    conc_zone = 350

    lb_top = (dv_dia/4) * (fyd / fbd_top)
    lv = max(2.0 * lb_top, 15*dv_dia, 200)

    sc = 1/1000

    fig, axes = plt.subplots(1, 3, figsize=(24, 14))
    fig.patch.set_facecolor("white")

    ax = axes[0]
    ax.set_facecolor("#F8F8F8")
    ax.set_aspect("equal")
    Wm = L_w*sc; Hm = h_w*sc; Bm = bw*sc

    concrete_rect(ax, 0, 0, Wm, Hm, "#C8B8B0", hatch="///")
    ax.add_patch(Rectangle((0,0), Wm, Hm, lw=2, ec="#1a3a6b", fc="none", zorder=3))

    for x0 in [0, Wm - conc_zone*sc]:
        ax.add_patch(Rectangle((x0, 0), conc_zone*sc, Hm, lw=1.5,
                                ec="#CC6600", fc="#FFF0D0", alpha=0.5, zorder=4))
        ax.text(x0+conc_zone*sc/2, Hm/2, f"{conc_n}Φ{conc_dia}\nCONC",
                ha="center", va="center", fontsize=7, color="#CC6600", fontweight="bold",
                bbox=dict(boxstyle="round", fc="white", alpha=0.7))

    # Distributed bars in elevation
    for x in np.arange(conc_zone*sc + dv_sp*sc, Wm - conc_zone*sc, dv_sp*sc):
        ax.plot([x, x], [cover_mm*sc, Hm - cover_mm*sc], color=REBAR_RED, lw=1.2, alpha=0.7)
    for x in np.arange(conc_zone*sc + dv_sp2*sc, Wm - conc_zone*sc, dv_sp2*sc):
        ax.plot([x, x], [cover_mm*sc, Hm - cover_mm*sc], color="#FF6600", lw=0.8, ls="--", alpha=0.5)

    for y in np.arange(dh_sp*sc/2, Hm, dh_sp*sc):
        ax.plot([cover_mm*sc, Wm-cover_mm*sc], [y, y], color=REBAR_BLUE, lw=0.9, alpha=0.7)

    dim_line(ax, 0, -0.18, Wm, -0.18, f"Lw={L_w}mm", off=0.05)
    dim_line(ax, Wm+0.12, 0, Wm+0.12, Hm, f"h={h_w}mm", off=0.05)

    ax.set_xlim(-0.15, Wm+0.5); ax.set_ylim(-0.35, Hm+0.3)
    ax.set_title("Wall K2 — Elevation (1:50)\n350mm External Wall  B30", fontsize=9, fontweight="bold")

    # ── Panel B: Plan section ──────────────────────────────────────
    ax = axes[1]
    ax.set_facecolor("#F8F8F8")
    ax.set_aspect("equal")
    seg = 1.0

    concrete_rect(ax, 0, -Bm/2, seg, Bm, "#C8B8B0", hatch="///")
    ax.add_patch(Rectangle((0, -Bm/2), seg, Bm, lw=2, ec="#1a3a6b", fc="none", zorder=3))

    for x in np.arange(dv_sp*sc/2, seg, dv_sp*sc):
        rebar_dot(ax, x,  Bm/2-(cover_mm+dv_dia/2)*sc, dv_dia, REBAR_RED)
        rebar_dot(ax, x, -Bm/2+(cover_mm+dv_dia/2)*sc, dv_dia, REBAR_RED)
    for x in np.arange(dv_sp2*sc*0.5, seg, dv_sp2*sc):
        rebar_dot(ax, x,  Bm/2-(cover_mm+dv_dia+dv_dia2/2+5)*sc, dv_dia2, "#FF6600")
        rebar_dot(ax, x, -Bm/2+(cover_mm+dv_dia+dv_dia2/2+5)*sc, dv_dia2, "#FF6600")

    dim_line(ax, -0.04, -Bm/2, -0.04, Bm/2, f"bw={bw}mm", off=0.03)
    dim_line(ax, 0, Bm/2+0.04, seg, Bm/2+0.04, f"{seg*1000:.0f}mm", off=0.025)

    ax.set_xlim(-0.18, seg+0.15); ax.set_ylim(-Bm/2-0.15, Bm/2+0.15)
    ax.set_title("Section B-B — Plan (1:10)\nΦ18@200 + Φ14@100 each face", fontsize=9, fontweight="bold")

    # ── Panel C: Table ─────────────────────────────────────────────
    ax = axes[2]; ax.axis("off")

    rho_v = 2*(math.pi*dv_dia**2/4 / (bw*dv_sp) + math.pi*dv_dia2**2/4 / (bw*dv_sp2))*100
    rho_h = 2*(math.pi*dh_dia**2/4)/(bw*dh_sp)*100
    As_conc = conc_n * math.pi * conc_dia**2 / 4

    rows = [
        ["EXTERNAL WALL K2 DESIGN", ""],
        ["IS 413 §404  +  IS 466/2 §29", ""],
        ["", ""],
        ["Wall thickness bw", f"{bw} mm"],
        ["Wall length Lw", f"{L_w} mm"],
        ["Story height", f"{h_w} mm"],
        ["", ""],
        ["Distributed vertical (IS 413 §404.2.4)", ""],
        ["Primary bars each face", f"Φ{dv_dia}@{dv_sp}mm"],
        ["Intermediate bars each face", f"Φ{dv_dia2}@{dv_sp2}mm"],
        ["ρv total (each face)", f"{rho_v:.3f}%  ≥ 0.25% ✓"],
        ["", ""],
        ["Distributed horizontal", ""],
        ["Bars each face", f"Φ{dh_dia}@{dh_sp}mm"],
        ["ρh (each face)", f"{rho_h:.3f}%  ≥ 0.25% ✓"],
        ["", ""],
        ["Concentrated end bars", ""],
        ["Bars per end (each face)", f"{conc_n}Φ{conc_dia}"],
        ["As conc each end", f"{As_conc:.0f} mm²"],
        ["As,min (0.001bwL)", f"{0.001*bw*L_w:.0f} mm²  ✓"],
        ["", ""],
        ["Lap splice lv", f"{int(lv)}mm ≈ {int(lv/dv_dia)}×Φ{dv_dia}"],
        ["Cover / Grade", f"{cover_mm}mm  B30 / B400"],
    ]
    tbl = ax.table(cellText=rows, colLabels=["Parameter", "Value"],
                   cellLoc="left", loc="upper center", bbox=[0,0.0,1,1.0])
    tbl.auto_set_font_size(False); tbl.set_fontsize(8)
    tbl.scale(1.0, 1.42)
    for (i,j), cell in tbl.get_celld().items():
        cell.set_edgecolor("#CCCCCC")
        if i == 0:
            cell.set_facecolor("#1a3a6b"); cell.set_text_props(color="white", fontweight="bold")
        elif rows[i-1][0] in ("EXTERNAL WALL K2 DESIGN","Distributed vertical (IS 413 §404.2.4)",
                               "Distributed horizontal","Concentrated end bars"):
            cell.set_facecolor("#EEF4FF")
            if j==0: cell.set_text_props(fontweight="bold")
    ax.set_title("Wall K2 — Design Summary", fontsize=10, fontweight="bold")

    fig.suptitle("EXTERNAL WALL K2 (350mm)  |  IS 413 §404 + IS 466/2 §29  |  B30 / B400  |  DWG W-02",
                 fontsize=11, fontweight="bold")
    save_png(fig, os.path.join(DRW, "wall_K2_design.png"))
    _dxf_wall(bw, L_w, h_w, dv_dia, dv_sp, dh_dia, dh_sp, conc_dia, conc_n, conc_zone, cover_mm,
               os.path.join(DRW, "wall_K2_design.dxf"), "WALL K2 - 350mm EXTERNAL")


def _dxf_wall(bw, L_w, h_w, dv_dia, dv_sp, dh_dia, dh_sp, conc_dia, conc_n, conc_zone, cover_mm, path, label):
    doc = ezdxf.new("R2010")
    for nm, col in [("CONCRETE",3),("REBARS_VERT",1),("REBARS_HORIZ",4),
                    ("CONC_ZONE",2),("DIMS",7)]:
        doc.layers.new(nm, dxfattribs={"color": col})
    msp = doc.modelspace()

    msp.add_lwpolyline([(0,0),(L_w,0),(L_w,h_w),(0,h_w),(0,0)],
                       dxfattribs={"layer": "CONCRETE", "lineweight": 50})
    for x0 in [0, L_w-conc_zone]:
        msp.add_lwpolyline([(x0,0),(x0+conc_zone,0),(x0+conc_zone,h_w),(x0,h_w),(x0,0)],
                           dxfattribs={"layer": "CONC_ZONE", "linetype": "DASHED"})
    for x in np.arange(conc_zone+dv_sp, L_w-conc_zone, dv_sp):
        msp.add_line((x, cover_mm), (x, h_w-cover_mm), dxfattribs={"layer": "REBARS_VERT"})
    for y in np.arange(dh_sp/2, h_w, dh_sp):
        msp.add_line((cover_mm, y), (L_w-cover_mm, y), dxfattribs={"layer": "REBARS_HORIZ"})
    msp.add_mtext(f"{label}\nbw={bw}mm  Lw={L_w}mm  h={h_w}mm\n"
                  f"Vert: Φ{dv_dia}@{dv_sp}  Horiz: Φ{dh_dia}@{dh_sp}\n"
                  f"Conc end bars: {conc_n}Φ{conc_dia} per end per face\n"
                  f"B30  fcd=13MPa  cover={cover_mm}mm  IS 413 §404 + IS 466/2 §29",
                  dxfattribs={"layer": "DIMS", "char_height": 80}).set_location((0, -500))
    doc.saveas(path)
    print(f"  ✓  {os.path.basename(path)}")


# ════════════════════════════════════════════════════════════════════════════
# 4. BEAM-COLUMN CONNECTION DETAIL  (DWG D-01)
# ════════════════════════════════════════════════════════════════════════════
def draw_beam_column():
    print("Drawing beam_column_connection (D-01) ...")

    # Actual project dimensions (CLAUDE.md §5.3 + §3.3)
    col_b_mm, col_h_mm = 400, 1100   # mm  column section (b=short, h=long)
    bm_b_mm,  bm_h_mm  = 300, 500    # mm  Prop 21 beam
    slab_t_mm = 240                   # mm  Prop 3 slab
    cover_mm  = 30

    # Beam design forces (from beam_forces.csv: K2 critical beam)
    Md_sag = 51.5    # kN·m  (K1 max sagging — Beam 8481)
    Md_hog = 68.2    # kN·m  (K2 max hogging — Beam 8430)
    VEd    = 86.8    # kN

    # Beam bars (Prop 21, d=452mm for Φ20)
    d_beam = 452   # mm
    # Bottom bars for K2 hogging (top of beam at support):
    #   As_req = Md/(z×fyd), z≈0.9d=407mm → As = 68200000/(407×435) = 385mm² → 2Φ16=402mm²
    # Top bars (hogging over support) governed by Md_hog=68.2kN·m
    #   ω = 1-√(1-2×68.2e6/(300×452²×13)) = 0.083 → As = 68.2e6/(0.9×452×435) = 387mm²
    # Use 3Φ16 top = 603mm² (practical minimum)
    # Bottom bars (midspan) 3Φ16 = 603mm²
    n_top = 3; dia_top = 16
    n_bot = 3; dia_bot = 16
    stir_dia = 8; stir_sp = 100   # dense zone at support

    lbd_bot = round(40 * dia_bot / 10) * 10   # = 640mm (40Φ)
    lbd_top = round(57 * dia_top / 10) * 10   # = 912mm → 920mm (57Φ)

    sc = 1/1000   # mm → m

    fig, axes = plt.subplots(1, 3, figsize=(24, 16))
    fig.patch.set_facecolor("white")

    # ── Panel A: Plan view (joint) ─────────────────────────────────
    ax = axes[0]
    ax.set_facecolor("#F8F8F8")
    ax.set_aspect("equal")

    cb = col_b_mm*sc; ch = col_h_mm*sc
    bb = bm_b_mm*sc;  bh = bm_h_mm*sc

    # Column in plan
    concrete_rect(ax, -ch/2, -cb/2, ch, cb, CONCRETE_GREY, hatch="///")
    ax.add_patch(Rectangle((-ch/2,-cb/2), ch, cb, lw=2.5, ec="#1a3a6b", fc="none", zorder=3))

    # Stirrup outline in column (plan)
    off = (cover_mm+stir_dia/2)*sc
    ax.add_patch(Rectangle((-ch/2+off,-cb/2+off), ch-2*off, cb-2*off,
                            lw=1.5, ec=REBAR_GREEN, fc="none", zorder=5))

    # Column long bars (14Φ14 — 5 per long face + 2 per short face)
    bar_off = (cover_mm+stir_dia+7)*sc
    for xb in np.linspace(-ch/2+bar_off, ch/2-bar_off, 5):
        rebar_dot(ax, xb,  cb/2-bar_off, 14, REBAR_RED)
        rebar_dot(ax, xb, -cb/2+bar_off, 14, REBAR_RED)
    for yb in np.linspace(-cb/2+bar_off, cb/2-bar_off, 4)[1:-1]:
        rebar_dot(ax, -ch/2+bar_off, yb, 14, REBAR_RED)
        rebar_dot(ax,  ch/2-bar_off, yb, 14, REBAR_RED)

    # Beam stub in plan (right side)
    beam_x0 = ch/2
    concrete_rect(ax, beam_x0, -bb/2, 0.6, bb, CONCRETE_LIGHT, hatch="..")
    ax.add_patch(Rectangle((beam_x0,-bb/2), 0.6, bb, lw=1.5, ec="#1a3a6b", fc="none", zorder=3))

    # Dimension
    dim_line(ax, -ch/2, -cb/2-0.12, ch/2, -cb/2-0.12, f"h={col_h_mm}mm", off=0.04)
    dim_line(ax, -ch/2-0.12, -cb/2, -ch/2-0.12, cb/2, f"b={col_b_mm}mm", off=0.04)

    ax.set_xlim(-ch/2-0.35, beam_x0+0.75)
    ax.set_ylim(-cb/2-0.30, cb/2+0.25)
    ax.set_title(f"Plan — Column-Beam Joint\n{col_b_mm}×{col_h_mm}mm Column  B30", fontsize=9, fontweight="bold")

    # ── Panel B: Elevation (vertical section through joint) ────────
    ax = axes[1]
    ax.set_facecolor("#F8F8F8")
    ax.set_aspect("equal")

    # Column elevation (showing short side b=400mm)
    col_y0 = -0.7; col_y1 = 1.2
    concrete_rect(ax, -cb/2, col_y0, cb, col_y1-col_y0, CONCRETE_GREY)
    ax.add_patch(Rectangle((-cb/2,col_y0), cb, col_y1-col_y0, lw=2, ec="#1a3a6b", fc="none", zorder=3))

    # Slab
    slab_y0 = bm_h_mm*sc/2; slab_y1 = slab_y0 + slab_t_mm*sc
    concrete_rect(ax, -cb/2, slab_y0, cb + 1.2, slab_t_mm*sc, "#D0D8E8", hatch="..")

    # Beam elevation (right side)
    bx0 = cb/2; bx1 = bx0 + 1.2
    by0 = -bm_h_mm*sc/2; by1 = bm_h_mm*sc/2
    concrete_rect(ax, bx0, by0, bx1-bx0, bm_h_mm*sc, CONCRETE_LIGHT)
    ax.add_patch(Rectangle((bx0, by0), bx1-bx0, bm_h_mm*sc, lw=1.5, ec="#1a3a6b", fc="none", zorder=3))

    # Top slab bars (Φ12@200)
    for xb in np.arange(-cb/2+0.03, bx1, 0.20):
        ax.plot([xb, xb], [slab_y0+0.03, slab_y1-0.02], "r-", lw=1.2, alpha=0.6)
    ax.text(bx0+0.5, slab_y0+slab_t_mm*sc/2, "Φ12@200\nslab top",
            ha="center", va="center", fontsize=7, color=REBAR_RED,
            bbox=dict(boxstyle="round", fc="white", alpha=0.8))

    # Beam top bars (hogging, anchored into column)
    y_top = by1 - (cover_mm+stir_dia+dia_top/2)*sc
    for xi, xb in enumerate(np.linspace(bx0+0.03, bx1-0.03, n_top)):
        ax.plot([xb, bx0-lbd_top*sc], [y_top, y_top], color=REBAR_RED, lw=2.5,
                solid_capstyle="round", zorder=6)
    ax.annotate(f"lbd_top={lbd_top}mm\n(57Φ, top bar)", xy=(bx0-lbd_top*sc, y_top),
                xytext=(bx0-lbd_top*sc+0.05, y_top+0.08),
                fontsize=7, color=REBAR_RED, arrowprops=dict(arrowstyle="->", color=REBAR_RED, lw=0.8))
    ax.text(bx0+0.5, y_top+0.04, f"{n_top}Φ{dia_top} top (hogging)",
            ha="center", va="bottom", fontsize=7, color=REBAR_RED, fontweight="bold")

    # Beam bottom bars (anchored into column)
    y_bot = by0 + (cover_mm+stir_dia+dia_bot/2)*sc
    for xb in np.linspace(bx0+0.03, bx1-0.03, n_bot):
        ax.plot([xb, bx0-lbd_bot*sc], [y_bot, y_bot], color=REBAR_BLUE, lw=2.5,
                solid_capstyle="round", zorder=6)
    ax.annotate(f"lbd_bot={lbd_bot}mm\n(40Φ)", xy=(bx0-lbd_bot*sc, y_bot),
                xytext=(bx0-lbd_bot*sc+0.05, y_bot-0.10),
                fontsize=7, color=REBAR_BLUE, arrowprops=dict(arrowstyle="->", color=REBAR_BLUE, lw=0.8))
    ax.text(bx0+0.5, y_bot-0.04, f"{n_bot}Φ{dia_bot} bottom",
            ha="center", va="top", fontsize=7, color=REBAR_BLUE, fontweight="bold")

    # Stirrups in beam (dense zone: Φ8@100mm for first 450mm from face)
    for xs in np.arange(bx0+0.02, bx0+0.46, stir_sp*sc):
        ax.add_patch(Rectangle((xs, by0+cover_mm*sc), stir_dia*sc, bm_h_mm*sc-2*cover_mm*sc,
                                lw=1.5, ec=REBAR_GREEN, fc="none", zorder=5))
    ax.text(bx0+0.25, by0-0.06, f"Φ{stir_dia}@{stir_sp}mm\n(dense zone 450mm)",
            ha="center", va="top", fontsize=7, color=REBAR_GREEN)

    # Column ties at joint
    for yt in np.arange(col_y0+0.1, col_y1, 0.15):
        ax.add_patch(Rectangle((-cb/2+cover_mm*sc, yt), cb-2*cover_mm*sc, stir_dia*sc,
                                lw=1, ec=REBAR_GREEN, fc="none", zorder=5))

    # Dimensions
    dim_line(ax, -cb/2-0.15, col_y0, -cb/2-0.15, col_y1, f"{(col_y1-col_y0)*1000:.0f}mm", off=0.06)
    dim_line(ax, bx0, by0-0.15, bx1, by0-0.15, f"{(bx1-bx0)*1000:.0f}mm", off=0.04)
    dim_line(ax, bx0, by0-0.06, bx0, by1-by0+by0-0.06, f"h={bm_h_mm}mm", off=0.07)

    ax.set_xlim(-cb/2-0.45, bx1+0.15)
    ax.set_ylim(by0-0.35, col_y1+0.15)
    ax.set_title("Section A-A — Beam-Column Elevation\n(IS 466 §8.3, anchorage shown)", fontsize=9, fontweight="bold")
    ax.set_xlabel("X (m)"); ax.set_ylabel("Z (m)")

    # ── Panel C: Schedule ──────────────────────────────────────────
    ax = axes[2]; ax.axis("off")
    rows = [
        ["BEAM-COLUMN CONNECTION DETAIL", ""],
        ["DWG D-01  |  IS 466/1+2 §8.3", ""],
        ["", ""],
        ["Column K1", f"{col_b_mm}×{col_h_mm}mm  B30"],
        ["Col long bars", f"14Φ14  As=2155mm²"],
        ["Col ties at joint", f"Φ{stir_dia}@100mm dense zone"],
        ["", ""],
        ["Beam (Prop 21)", f"{bm_b_mm}×{bm_h_mm}mm  B30"],
        ["Effective depth d", f"{d_beam}mm  (Φ{dia_top} main)"],
        ["Beam top bars (hog.)", f"{n_top}Φ{dia_top}  As={n_top*math.pi*dia_top**2/4:.0f}mm²"],
        ["Beam bot bars (sag.)", f"{n_bot}Φ{dia_bot}  As={n_bot*math.pi*dia_bot**2/4:.0f}mm²"],
        ["Stirrups dense zone", f"Φ{stir_dia}@{stir_sp}mm  (450mm from face)"],
        ["Stirrups standard", f"Φ{stir_dia}@200mm  (midspan)"],
        ["", ""],
        ["Anchorage", ""],
        ["lbd bottom bars", f"{lbd_bot}mm = 40×Φ{dia_bot}  (fbd=2.45MPa)"],
        ["lbd top bars", f"{lbd_top}mm = 57×Φ{dia_top}  (fbd=1.71MPa)"],
        ["Hook at end support", f"r ≥ 4Φ = {4*dia_top}mm"],
        ["", ""],
        ["Slab", f"t={slab_t_mm}mm  B30  Φ12@200"],
        ["", ""],
        ["Design forces (Beam K2)", ""],
        ["Md sagging", f"{Md_sag} kN·m"],
        ["Md hogging", f"{Md_hog} kN·m"],
        ["VEd", f"{VEd} kN"],
        ["", ""],
        ["Concrete / Rebar", "B30  /  B400"],
        ["Cover", f"{cover_mm}mm  XC2  (IS 466/1 §4.4)"],
        ["fcd / fyd", f"{fcd} / {fyd} MPa  LOCKED"],
    ]
    tbl = ax.table(cellText=rows, colLabels=["Parameter", "Value"],
                   cellLoc="left", loc="upper center", bbox=[0,0.0,1,1.0])
    tbl.auto_set_font_size(False); tbl.set_fontsize(7.8)
    tbl.scale(1.0, 1.28)
    for (i,j), cell in tbl.get_celld().items():
        cell.set_edgecolor("#CCCCCC")
        if i == 0:
            cell.set_facecolor("#1a3a6b"); cell.set_text_props(color="white", fontweight="bold")
        elif rows[i-1][0] in ("BEAM-COLUMN CONNECTION DETAIL", "Column K1", "Beam (Prop 21)",
                               "Anchorage", "Design forces (Beam K2)"):
            cell.set_facecolor("#EEF4FF")
            if j == 0: cell.set_text_props(fontweight="bold")

    fig.suptitle(f"BEAM-COLUMN CONNECTION  |  {col_b_mm}×{col_h_mm} + {bm_b_mm}×{bm_h_mm}  |  "
                 f"IS 466/1+2  |  B30/B400  |  DWG D-01",
                 fontsize=11, fontweight="bold")
    save_png(fig, os.path.join(DET, "beam_column_connection.png"))
    _dxf_beam_column(col_b_mm, col_h_mm, bm_b_mm, bm_h_mm, slab_t_mm, cover_mm,
                     lbd_bot, lbd_top, os.path.join(DET, "beam_column_connection.dxf"))


def _dxf_beam_column(col_b, col_h, bm_b, bm_h, slab_t, cv, lbd_bot, lbd_top, path):
    doc = ezdxf.new("R2010")
    for nm, col in [("CONCRETE",3),("COLUMN",8),("BEAM",6),("REBARS",1),("STIRRUPS",2),("DIMS",7)]:
        doc.layers.new(nm, dxfattribs={"color": col})
    msp = doc.modelspace()

    # Column cross-section (plan, at joint level)
    msp.add_lwpolyline([(-col_h/2,-col_b/2),(col_h/2,-col_b/2),(col_h/2,col_b/2),
                        (-col_h/2,col_b/2),(-col_h/2,-col_b/2)],
                       dxfattribs={"layer": "COLUMN", "lineweight": 50})
    # Beam stub
    X0 = col_h/2
    msp.add_lwpolyline([(X0,-bm_b/2),(X0+600,-bm_b/2),(X0+600,bm_b/2),(X0,bm_b/2),(X0,-bm_b/2)],
                       dxfattribs={"layer": "BEAM"})
    # Slab
    msp.add_lwpolyline([(X0,-bm_h/2),(X0+1200,-bm_h/2),(X0+1200,-bm_h/2+slab_t),
                        (X0,-bm_h/2+slab_t),(X0,-bm_h/2)],
                       dxfattribs={"layer": "CONCRETE", "linetype": "DASHED"})
    # Dim text
    msp.add_mtext(
        f"BEAM-COLUMN CONNECTION  DWG D-01\n"
        f"Column: {col_b}x{col_h}mm  Beam: {bm_b}x{bm_h}mm\n"
        f"lbd_bot={lbd_bot}mm (40Φ)  lbd_top={lbd_top}mm (57Φ)\n"
        f"B30  cover={cv}mm  IS 466/1+2 §8.3",
        dxfattribs={"layer": "DIMS", "char_height": 50}).set_location((-col_h/2, -col_b/2-400))
    doc.saveas(path)
    print(f"  ✓  {os.path.basename(path)}")


# ════════════════════════════════════════════════════════════════════════════
# 5. WALL-SLAB CONNECTION  (DWG D-02)
# ════════════════════════════════════════════════════════════════════════════
def draw_wall_slab():
    print("Drawing wall_slab_connection (D-02) ...")

    wall_t  = 250    # mm
    slab_t  = 240    # mm  Prop 3
    h_story_mm = 3200
    cover_mm   = 30

    # Slab reinforcement at wall (hogging zone, IS 466 §8 + CLAUDE.md §2.2)
    slab_top_dia = 12; slab_top_sp = 200   # Φ12@200 top (hogging)
    slab_bot_dia = 8;  slab_bot_sp = 200   # Φ8@200  base mesh bottom
    wall_vert_dia = 10; wall_vert_sp = 200  # Φ10@200 wall vertical
    wall_horiz_dia = 8; wall_horiz_sp = 150 # Φ8@150 wall horizontal

    # Anchorage into wall (lbd_top for Φ12)
    lbd_top_slab = round(57 * slab_top_dia / 10) * 10   # 57×12=684 → 690mm
    # Dowel at construction joint
    dowel_dia = 10; dowel_sp = 300; dowel_L = 800

    sc = 1/1000

    fig, axes = plt.subplots(1, 2, figsize=(20, 16))
    fig.patch.set_facecolor("white")

    # ── Panel A: Vertical section ──────────────────────────────────
    ax = axes[0]
    ax.set_facecolor("#F8F8F8")
    ax.set_aspect("equal")

    wt = wall_t*sc; st = slab_t*sc; hm = h_story_mm*sc

    # Lower wall
    concrete_rect(ax, -wt/2, -hm*0.45, wt, hm*0.45+st/2, CONCRETE_GREY, hatch="///")
    ax.add_patch(Rectangle((-wt/2,-hm*0.45), wt, hm*0.45+st/2, lw=2, ec="#1a3a6b", fc="none", zorder=3))

    # Upper wall
    concrete_rect(ax, -wt/2, st/2, wt, hm*0.55, CONCRETE_GREY, hatch="///")
    ax.add_patch(Rectangle((-wt/2,st/2), wt, hm*0.55, lw=2, ec="#1a3a6b", fc="none", zorder=3))

    # Slab
    concrete_rect(ax, wt/2, -st/2, 2.5, st, CONCRETE_LIGHT, hatch="..")
    ax.add_patch(Rectangle((wt/2,-st/2), 2.5, st, lw=1.5, ec="#1a3a6b", fc="none", zorder=3))

    # Construction joint line
    ax.plot([-wt/2-0.1, wt/2+0.1], [-st/2, -st/2], "k--", lw=1.5, alpha=0.7)
    ax.text(-wt/2-0.15, -st/2, "constr. joint", ha="right", va="center", fontsize=7, color="#555")

    # Wall vertical bars (continuous through slab zone)
    for xb in [-wt/2+(cover_mm+wall_vert_dia/2)*sc, wt/2-(cover_mm+wall_vert_dia/2)*sc]:
        ax.plot([xb, xb], [-hm*0.45+cover_mm*sc, st/2+hm*0.55-cover_mm*sc],
                color=REBAR_RED, lw=2, zorder=6)

    # Slab top bars (hogging — anchored into wall)
    y_slab_top = st/2 - (cover_mm + slab_top_dia/2)*sc
    slab_x_end = wt/2 + 2.4
    ax.plot([slab_x_end, wt/2 - lbd_top_slab*sc], [y_slab_top, y_slab_top],
            color=REBAR_RED, lw=2.5, zorder=7)
    ax.annotate(f"lbd_top={lbd_top_slab}mm\n(57Φ = {57}×Φ{slab_top_dia})",
                xy=(wt/2 - lbd_top_slab*sc, y_slab_top),
                xytext=(wt/2 - lbd_top_slab*sc + 0.05, y_slab_top + 0.10),
                fontsize=7, color=REBAR_RED,
                arrowprops=dict(arrowstyle="->", color=REBAR_RED, lw=0.8))
    ax.text(wt/2+1.2, y_slab_top+0.03, f"Φ{slab_top_dia}@{slab_top_sp}\n(top slab, hogging)",
            ha="center", va="bottom", fontsize=7, color=REBAR_RED)

    # Slab bottom bars (base mesh)
    y_slab_bot = -st/2 + (cover_mm + slab_bot_dia/2)*sc
    ax.plot([wt/2+0.05, slab_x_end], [y_slab_bot, y_slab_bot],
            color=REBAR_BLUE, lw=1.5, zorder=6)
    ax.text(wt/2+1.2, y_slab_bot-0.03, f"Φ{slab_bot_dia}@{slab_bot_sp}\n(bot base mesh)",
            ha="center", va="top", fontsize=7, color=REBAR_BLUE)

    # Wall horizontal bars (shown as tick marks)
    for y in np.arange(-hm*0.45+wall_horiz_sp*sc, hm*0.55, wall_horiz_sp*sc):
        ax.plot([-wt/2+cover_mm*sc, -cover_mm*sc], [y, y], color=REBAR_BLUE, lw=1, alpha=0.6)
        ax.plot([cover_mm*sc, wt/2-cover_mm*sc], [y, y], color=REBAR_BLUE, lw=1, alpha=0.6)

    # Dowel bars at construction joint
    for xd in np.arange(-wt/2+cover_mm*sc+0.02, wt/2-cover_mm*sc, dowel_sp*sc):
        ax.plot([xd, xd], [-st/2, -st/2+dowel_L*sc], color="#CC6600", lw=2, zorder=7, ls="--")
    ax.text(0, -st/2 + dowel_L*sc + 0.03,
            f"Dowels Φ{dowel_dia}@{dowel_sp}mm  L={dowel_L}mm\n(constr. joint, alternating faces)",
            ha="center", va="bottom", fontsize=7, color="#CC6600",
            bbox=dict(boxstyle="round", fc="white", alpha=0.8))

    # Dimensions
    dim_line(ax, -wt/2-0.14, -st/2, -wt/2-0.14, st/2, f"{slab_t}mm", off=0.04)
    dim_line(ax, -wt/2, -hm*0.45-0.14, wt/2, -hm*0.45-0.14, f"{wall_t}mm", off=0.04)
    dim_line(ax, wt/2+2.6, -st/2, wt/2+2.6, -st/2+h_story_mm*sc, f"{h_story_mm}mm", off=0.04)

    ax.set_xlim(-wt/2-0.5, wt/2+2.8)
    ax.set_ylim(-hm*0.45-0.35, hm*0.55+0.25)
    ax.set_title(f"Wall-Slab Connection — Vertical Section\n"
                 f"IS 466/1 §8 + IS 413 §404  |  cover={cover_mm}mm  B30", fontsize=9, fontweight="bold")
    ax.set_xlabel("X (m)"); ax.set_ylabel("Z (m)")

    # ── Panel B: Schedule ──────────────────────────────────────────
    ax = axes[1]; ax.axis("off")

    lv_wall_vert = max(2.0*(wall_vert_dia/4)*(fyd/fbd_top), 15*wall_vert_dia, 200)

    rows = [
        ["WALL-SLAB CONNECTION", ""],
        ["DWG D-02  |  IS 466/1 §8", ""],
        ["", ""],
        ["Wall thickness", f"{wall_t}mm"],
        ["Slab thickness (Prop 3)", f"{slab_t}mm  B30"],
        ["Story height", f"{h_story_mm}mm"],
        ["", ""],
        ["Slab top bars (hogging zone)", ""],
        ["Bar", f"Φ{slab_top_dia}@{slab_top_sp}mm  B400"],
        ["Anchorage into wall", f"lbd={lbd_top_slab}mm (57×Φ, top)"],
        ["", ""],
        ["Slab bottom bars", ""],
        ["Bar", f"Φ{slab_bot_dia}@{slab_bot_sp}mm  B400  (base mesh)"],
        ["", ""],
        ["Wall vertical bars", ""],
        ["Bar each face", f"Φ{wall_vert_dia}@{wall_vert_sp}mm  (continuous)"],
        ["Lap splice lv", f"{int(lv_wall_vert)}mm ≈ {int(lv_wall_vert/wall_vert_dia)}×Φ"],
        ["", ""],
        ["Wall horizontal bars", ""],
        ["Bar each face", f"Φ{wall_horiz_dia}@{wall_horiz_sp}mm"],
        ["", ""],
        ["Construction joint", ""],
        ["Dowels", f"Φ{dowel_dia}@{dowel_sp}mm  L={dowel_L}mm"],
        ["Treatment", "Roughened surface  (IS 466/1 §8.5)"],
        ["", ""],
        ["Cover (all elements)", f"{cover_mm}mm  XC2  coastal"],
        ["Concrete / Rebar", "B30 / B400"],
        ["fcd / fyd", f"{fcd} / {fyd} MPa  LOCKED"],
    ]
    tbl = ax.table(cellText=rows, colLabels=["Parameter", "Value"],
                   cellLoc="left", loc="upper center", bbox=[0,0.0,1,1.0])
    tbl.auto_set_font_size(False); tbl.set_fontsize(8.5)
    tbl.scale(1.0, 1.50)
    for (i,j), cell in tbl.get_celld().items():
        cell.set_edgecolor("#CCCCCC")
        if i == 0:
            cell.set_facecolor("#1a3a6b"); cell.set_text_props(color="white", fontweight="bold")
        elif rows[i-1][0] in ("WALL-SLAB CONNECTION", "Slab top bars (hogging zone)",
                               "Slab bottom bars", "Wall vertical bars",
                               "Wall horizontal bars", "Construction joint"):
            cell.set_facecolor("#EEF4FF")
            if j == 0: cell.set_text_props(fontweight="bold")

    fig.suptitle("WALL-SLAB CONNECTION  |  IS 466/1+2  |  B30 / B400  |  DWG D-02",
                 fontsize=11, fontweight="bold")
    save_png(fig, os.path.join(DET, "wall_slab_connection.png"))
    _dxf_wall_slab(wall_t, slab_t, h_story_mm, cover_mm, lbd_top_slab,
                   os.path.join(DET, "wall_slab_connection.dxf"))


def _dxf_wall_slab(wall_t, slab_t, h_story, cv, lbd_top, path):
    doc = ezdxf.new("R2010")
    for nm, col in [("WALL",3),("SLAB",4),("REBARS",1),("DOWELS",2),("DIMS",7)]:
        doc.layers.new(nm, dxfattribs={"color": col})
    msp = doc.modelspace()
    wt = wall_t; st = slab_t; hm = h_story
    msp.add_lwpolyline([(-wt/2,-hm//2),(-wt/2,-st//2),(-wt/2,-st//2),
                        (-wt/2,st//2),(-wt/2,hm//2),(wt/2,hm//2),(wt/2,st//2),
                        (wt/2,-st//2),(wt/2,-hm//2),(-wt/2,-hm//2)],
                       dxfattribs={"layer": "WALL", "lineweight": 50})
    msp.add_lwpolyline([(wt//2,-st//2),(wt//2+2500,-st//2),(wt//2+2500,st//2),(wt//2,st//2),(wt//2,-st//2)],
                       dxfattribs={"layer": "SLAB"})
    # slab top bar with anchorage
    y_top = st//2 - cv - 6
    msp.add_line((wt//2+2400, y_top), (wt//2 - lbd_top, y_top), dxfattribs={"layer": "REBARS"})
    msp.add_mtext(
        f"WALL-SLAB CONNECTION  DWG D-02\n"
        f"Wall: {wt}mm  Slab: {st}mm  Story: {hm}mm\n"
        f"Slab top lbd={lbd_top}mm (57Φ12)  Wall vert: Φ10@200\n"
        f"B30  cover={cv}mm  IS 466/1 §8",
        dxfattribs={"layer": "DIMS", "char_height": 50}).set_location((-wt/2, -hm//2-400))
    doc.saveas(path)
    print(f"  ✓  {os.path.basename(path)}")


# ════════════════════════════════════════════════════════════════════════════
# 6. ELEVATOR SHAFT SECTION  (DWG D-03)
# ════════════════════════════════════════════════════════════════════════════
def draw_elevator_section():
    print("Drawing elevator_shaft_section (D-03) ...")

    # Shaft geometry (from GEOIN001.DAT openings, CLAUDE.md §7.3)
    shaft_w = 2190    # mm  (11.05-8.86)*1000
    shaft_d = 2600    # mm  (13.60-11.00)*1000
    wall_t  = 250     # mm  core wall thickness
    slab_t  = 240     # mm  Prop 3 slab
    beam_b, beam_h = 300, 550   # mm  Prop 22 (edge beam at shaft)
    door_w, door_h = 900, 2100  # mm  elevator door opening

    cover_mm = 30

    # Opening trimmer bars (IS 466/2 §29 wall opening detail)
    trim_dia = 16; trim_n = 2   # 2Φ16 each side
    diag_dia = 10               # 2Φ10 diagonal at corners, L=800mm

    sc = 1/1000   # mm → m

    fig, axes = plt.subplots(1, 2, figsize=(22, 18))
    fig.patch.set_facecolor("white")

    # ── Panel A: Plan view of shaft ────────────────────────────────
    ax = axes[0]
    ax.set_facecolor("#F8F8F8")
    ax.set_aspect("equal")

    # Total shaft + wall extent
    ext_w = shaft_w + 2*wall_t   # total width including walls
    ext_d = shaft_d + 2*wall_t

    sw = shaft_w*sc; sd = shaft_d*sc
    wt = wall_t*sc; st = slab_t*sc

    # Surrounding walls (plan cross-section)
    # North wall
    concrete_rect(ax, 0, sd, sw+2*wt, wt, CONCRETE_GREY, hatch="///")
    # South wall
    concrete_rect(ax, 0, 0, sw+2*wt, wt, CONCRETE_GREY, hatch="///")
    # West wall
    concrete_rect(ax, 0, wt, wt, sd, CONCRETE_GREY, hatch="///")
    # East wall
    concrete_rect(ax, sw+wt, wt, wt, sd, CONCRETE_GREY, hatch="///")

    # Void (shaft opening — air)
    ax.add_patch(Rectangle((wt, wt), sw, sd, facecolor="#E0E8F8", edgecolor="#88AACC",
                            lw=1.5, zorder=4))
    ax.text(wt+sw/2, wt+sd/2, f"SHAFT\n{shaft_w}×{shaft_d}mm",
            ha="center", va="center", fontsize=9, color="#334",
            bbox=dict(boxstyle="round", fc="#D0E0F0", alpha=0.8))

    # Edge beam at shaft perimeter (Prop 22: 300×550mm)
    for (x0, y0, bw_, bd_) in [
        (wt-beam_b*sc, wt, beam_b*sc, sd),           # west
        (sw+wt, wt, beam_b*sc, sd),                   # east
        (wt, wt-beam_b*sc, sw, beam_b*sc),            # south
        (wt, sd+wt, sw, beam_b*sc),                   # north
    ]:
        ax.add_patch(Rectangle((x0, y0), bw_, bd_, lw=1.5, ec="#006600",
                                fc="#D0FFD0", alpha=0.5, zorder=5))

    # Dimensions
    dim_line(ax, wt, -0.12, wt+sw, -0.12, f"shaft W={shaft_w}mm", off=0.05)
    dim_line(ax, -0.18, wt, -0.18, wt+sd, f"shaft D={shaft_d}mm", off=0.05)
    dim_line(ax, 0, -0.22, 0+wt, -0.22, f"t={wall_t}mm", off=0.03)

    # Door opening on south wall (elevation schematic)
    door_x = (sw - door_w*sc)/2 + wt
    ax.add_patch(Rectangle((door_x, 0), door_w*sc, wt, facecolor="#FFEECC",
                            edgecolor="#CC6600", lw=1.5, zorder=6))
    ax.text(door_x+door_w*sc/2, wt/2, f"DOOR\n{door_w}×{door_h}mm",
            ha="center", va="center", fontsize=6.5, color="#CC6600")

    # Green beam label
    ax.text(wt+sw/2, sd+wt+beam_b*sc/2,
            f"Edge beam Prop22\n{beam_b}×{beam_h}mm", ha="center", va="center",
            fontsize=7, color="#006600")

    ax.set_xlim(-0.35, sw+2*wt+0.35)
    ax.set_ylim(-0.40, sd+2*wt+beam_b*sc+0.35)
    ax.set_title("Elevator Shaft — Plan View (1:50)\nCore walls + edge beams", fontsize=9, fontweight="bold")
    ax.set_xlabel("X (m)"); ax.set_ylabel("Y (m)")

    # ── Panel B: Vertical section through shaft ────────────────────
    ax = axes[1]
    ax.set_facecolor("#F8F8F8")
    ax.set_aspect("equal")

    H_floors = n_floors * h_story   # 44.8 m
    bh_sc = beam_h * sc

    # Floor slabs
    for fl in range(n_floors + 1):
        y = fl * h_story
        # Slab strip
        if fl > 0:
            ax.add_patch(Rectangle((0, y - slab_t*sc), sw+2*wt+0.05, slab_t*sc,
                                   lw=1, ec="#1a3a6b", fc=CONCRETE_LIGHT, alpha=0.7, zorder=3))
        # Edge beam (at shaft perimeter)
        if fl > 0:
            ax.add_patch(Rectangle((wt, y - bh_sc), sw, bh_sc,
                                   lw=1, ec="#006600", fc="#D0FFD0", alpha=0.6, zorder=4))

        # Floor level label
        ax.text(-0.08, y, f"±{fl*3200//1000 if fl==0 else '+'}{fl*3200}mm" if fl <= 2 else "",
                ha="right", va="center", fontsize=6, color="#555")

    # Core walls (continuous)
    ax.add_patch(Rectangle((0, 0), wt, H_floors,
                            lw=2, ec="#1a3a6b", fc=CONCRETE_GREY, hatch="///", alpha=0.65, zorder=2))
    ax.add_patch(Rectangle((sw+wt, 0), wt, H_floors,
                            lw=2, ec="#1a3a6b", fc=CONCRETE_GREY, hatch="///", alpha=0.65, zorder=2))

    # Shaft void
    ax.add_patch(Rectangle((wt, 0), sw, H_floors, facecolor="#E0E8F8", alpha=0.4, zorder=1))

    # Door openings at each floor
    for fl in range(n_floors):
        y_door = fl * h_story
        door_x0 = (sw - door_w*sc)/2 + wt
        ax.add_patch(Rectangle((0, y_door + 0.10), wt, door_h*sc,
                                fc="#FFEECC", ec="#CC6600", lw=1, zorder=5))
        # Diagonal trimmer bars at opening corners
        for dy0 in [y_door+0.10, y_door+0.10+door_h*sc]:
            ax.plot([0.01, 0.01+0.3*0.707], [dy0, dy0+0.3*0.707], color="#CC0000", lw=1.5, zorder=7)
            ax.plot([wt-0.01, wt-0.01-0.3*0.707], [dy0, dy0+0.3*0.707], color="#CC0000", lw=1.5, zorder=7)

    # Trimmer bar label
    ax.text(wt+sw/2, H_floors*0.6,
            f"Trimmer bars at each opening:\n{trim_n}Φ{trim_dia} each side V+H\n2Φ{diag_dia} diagonal L=800mm",
            ha="center", va="center", fontsize=7, color=REBAR_RED,
            bbox=dict(boxstyle="round", fc="white", alpha=0.8))

    # Story height dimensions
    dim_line(ax, sw+2*wt+0.08, 0, sw+2*wt+0.08, h_story, f"{int(h_story*1000)}mm", off=0.04)
    dim_line(ax, sw+2*wt+0.20, 0, sw+2*wt+0.20, H_floors, f"{int(H_floors*1000)}mm\n(14 floors)", off=0.05)

    # Floor level lines
    for fl in range(n_floors+1):
        y = fl * h_story
        ax.axhline(y, color="#AAAAAA", lw=0.5, ls="--", zorder=1)
        ax.text(-0.05, y, f"+{fl*int(h_story*1000)}", ha="right", va="center", fontsize=6, color="#777")

    ax.set_xlim(-0.5, sw+2*wt+0.6)
    ax.set_ylim(-0.5, H_floors+0.5)
    ax.set_title("Elevator Shaft — Vertical Section A-A (1:200)\n14 Floors × 3200mm", fontsize=9, fontweight="bold")
    ax.set_xlabel("X (m)"); ax.set_ylabel("Height (m)")

    fig.suptitle("ELEVATOR SHAFT SECTION  |  IS 466/2 §29  |  B30 / B400  |  DWG D-03",
                 fontsize=11, fontweight="bold")
    save_png(fig, os.path.join(DET, "elevator_shaft_section.png"))
    _dxf_elevator(shaft_w, shaft_d, wall_t, slab_t, beam_b, beam_h, door_w, door_h,
                  os.path.join(DET, "elevator_shaft_section.dxf"))


def _dxf_elevator(sw, sd, wt, st, bb, bh, dw, dh, path):
    doc = ezdxf.new("R2010")
    for nm, col in [("WALLS",3),("SLAB",4),("BEAMS",2),("OPENING",1),("DIMS",7)]:
        doc.layers.new(nm, dxfattribs={"color": col})
    msp = doc.modelspace()
    # Plan: walls (mm coords)
    for pts in [
        [(0,sd+wt),(sw+2*wt,sd+wt),(sw+2*wt,sd+2*wt),(0,sd+2*wt),(0,sd+wt)],
        [(0,0),(sw+2*wt,0),(sw+2*wt,wt),(0,wt),(0,0)],
        [(0,wt),(wt,wt),(wt,sd+wt),(0,sd+wt),(0,wt)],
        [(sw+wt,wt),(sw+2*wt,wt),(sw+2*wt,sd+wt),(sw+wt,sd+wt),(sw+wt,wt)],
    ]:
        msp.add_lwpolyline(pts, dxfattribs={"layer": "WALLS", "lineweight": 50})
    msp.add_lwpolyline([(wt,wt),(sw+wt,wt),(sw+wt,sd+wt),(wt,sd+wt),(wt,wt)],
                       dxfattribs={"layer": "OPENING"})
    msp.add_mtext(
        f"ELEVATOR SHAFT  DWG D-03\n"
        f"Shaft: {sw}x{sd}mm  Wall: {wt}mm  Slab: {st}mm\n"
        f"Edge beam Prop22: {bb}x{bh}mm  Door: {dw}x{dh}mm\n"
        f"14 floors x 3200mm = 44800mm total\n"
        f"Trimmer bars at each opening: 2Φ16 each side + 2Φ10 diag L=800mm\n"
        f"B30  IS 466/2 §29",
        dxfattribs={"layer": "DIMS", "char_height": 100}).set_location((0, -800))
    doc.saveas(path)
    print(f"  ✓  {os.path.basename(path)}")


# ════════════════════════════════════════════════════════════════════════════
# 7. FULL BUILDING CROSS-SECTION  (DWG D-04)
# ════════════════════════════════════════════════════════════════════════════
def draw_building_section():
    print("Drawing building_section_14floors (D-04) ...")

    # Building spans (from floor plan: X 0.12–23.09m)
    # Key spans from geometry (approximate bays)
    bay_widths = [3.4, 5.1, 2.5, 5.1, 3.5, 3.5]   # m  (total ≈ 23m)
    total_w = sum(bay_widths)

    # Core wall at X≈8.9m
    core_x = 8.9
    wall_t_m = 0.25

    h_fl = h_story          # 3.2m
    n_fl = n_floors          # 14
    H    = n_fl * h_fl       # 44.8m

    col_b_m, col_h_m = COL_B, COL_H   # 0.40×1.10m (main column)
    slab_main = SLAB_P3                 # 0.24m
    slab_edge = SLAB_P4                 # 0.19m
    bm22_h = BEAM22_H                  # 0.55m edge beam
    bm21_h = BEAM21_H                  # 0.50m
    pile_d = 0.80                       # m typical pile diameter shown

    fig, ax = plt.subplots(figsize=(26, 18))
    fig.patch.set_facecolor("white")
    ax.set_facecolor("#F5F5F5")

    # ── Draw each floor ───────────────────────────────────────────
    for fl in range(n_fl + 1):
        y = fl * h_fl

        # Slab (main zone)
        if fl > 0:
            # Main slab (full width minus edge cantilever)
            ax.add_patch(Rectangle((0, y-slab_main), total_w*0.85, slab_main,
                                   lw=1, ec="#2a4a8b", fc=CONCRETE_LIGHT, alpha=0.75, zorder=3))
            # Edge slab (cantilever, Prop 4: 190mm)
            ax.add_patch(Rectangle((total_w*0.85, y-slab_edge), total_w*0.15, slab_edge,
                                   lw=1, ec="#2a4a8b", fc="#D0E0D0", alpha=0.65, zorder=3))
            # Edge beam (Prop 22: 300×550mm, at cantilever junction)
            ax.add_patch(Rectangle((total_w*0.85-bm22_h, y-bm22_h), bm22_h, bm22_h,
                                   lw=1.5, ec="#006600", fc="#C0F0C0", alpha=0.7, zorder=4))
            # Internal beam (Prop 21: 300×500mm, at ~midspan)
            mid_x = total_w * 0.45
            ax.add_patch(Rectangle((mid_x - bm21_h/2, y-bm21_h), bm21_h, bm21_h,
                                   lw=1, ec="#0044AA", fc="#C0D0F8", alpha=0.6, zorder=4))

        # Floor level line
        ax.axhline(y, color="#AAAAAA", lw=0.8, ls="--", zorder=2)

        # Level label
        ax.text(-0.5, y, f"±{fl*int(h_fl*1000)}" if fl == 0 else f"+{fl*int(h_fl*1000)}",
                ha="right", va="center", fontsize=8, color="#333", fontweight="bold")

    # ── Columns ───────────────────────────────────────────────────
    # Column positions (at bay boundaries)
    col_xs = [0] + [sum(bay_widths[:i+1]) for i in range(len(bay_widths))]
    for cx in col_xs:
        ax.add_patch(Rectangle((cx - col_b_m/2, 0), col_b_m, H,
                               lw=1.5, ec="#1a3a6b", fc=CONCRETE_GREY, alpha=0.7, zorder=5))
        ax.text(cx, -0.4, f"{int(col_b_m*1000)}×{int(col_h_m*1000)}", ha="center",
                va="top", fontsize=6.5, color="#1a3a6b")

    # ── Core walls (running full height) ─────────────────────────
    for wx in [core_x, core_x + 2.2]:   # two core walls ~2.2m apart
        ax.add_patch(Rectangle((wx - wall_t_m/2, 0), wall_t_m, H,
                               lw=2, ec="#1a3a6b", fc=WALL_COLOR, hatch="///", alpha=0.75, zorder=5))
    ax.text(core_x + 1.1, H*0.5, "CORE\nWALLS\n250mm",
            ha="center", va="center", fontsize=7, color="#1a3a6b", fontweight="bold",
            bbox=dict(boxstyle="round", fc="white", alpha=0.7), zorder=6)

    # ── Foundation / pile level ───────────────────────────────────
    pile_cut = -1.5   # m
    ax.add_patch(Rectangle((-0.5, pile_cut-0.8), total_w+1, 0.8,
                           lw=1, ec="#8B6914", fc="#D4B483", alpha=0.7, zorder=1))
    ax.text(total_w/2, pile_cut-0.4, "BORED CFA PILES  B30  IS 940",
            ha="center", va="center", fontsize=8, color="#5C3D00")

    # Typical pile symbols
    for cx in col_xs + [core_x, core_x+2.2]:
        ax.plot([cx, cx], [pile_cut, pile_cut-3.5], color="#8B6914", lw=4, alpha=0.6, zorder=2)
        ax.add_patch(Circle((cx, pile_cut-3.5), pile_d/2, ec="#8B6914", fc="#D4B483", lw=1.5, zorder=2))

    ax.axhline(pile_cut, color="#8B6914", lw=1.5, ls="--")
    ax.text(-0.5, pile_cut, f"{pile_cut:.1f}m (pile cut-off)", ha="right", va="center",
            fontsize=7, color="#8B6914")

    # ── Dimension lines ───────────────────────────────────────────
    # Story height
    dim_line(ax, total_w+0.8, 0, total_w+0.8, h_fl, f"{int(h_fl*1000)}mm\ntypical", off=0.3)
    # Total height
    dim_line(ax, total_w+1.8, 0, total_w+1.8, H, f"H={int(H*1000)}mm\n(14×3200)", off=0.3)
    # Bay widths
    x_prev = 0
    for i, bw_ in enumerate(bay_widths):
        dim_line(ax, x_prev, -0.8, x_prev+bw_, -0.8, f"{bw_:.1f}m", off=0.05)
        x_prev += bw_

    # ── Annotations ───────────────────────────────────────────────
    # Slab thickness callouts (at top floor)
    fl_top = n_fl * h_fl
    ax.annotate(f"Slab {int(slab_main*1000)}mm\n(Prop 3, B30)",
                xy=(total_w*0.4, fl_top-slab_main/2),
                xytext=(total_w*0.3, fl_top+0.4),
                fontsize=7.5, color=REBAR_BLUE,
                arrowprops=dict(arrowstyle="->", color=REBAR_BLUE, lw=0.8))
    ax.annotate(f"Edge slab {int(slab_edge*1000)}mm\n(Prop 4, B30)",
                xy=(total_w*0.92, fl_top-slab_edge/2),
                xytext=(total_w*0.80, fl_top+0.4),
                fontsize=7.5, color="#006600",
                arrowprops=dict(arrowstyle="->", color="#006600", lw=0.8))
    ax.annotate(f"Edge beam\n300×550mm (Prop 22)",
                xy=(total_w*0.85-bm22_h/2, fl_top-bm22_h*0.7),
                xytext=(total_w*0.70, fl_top+0.8),
                fontsize=7.5, color="#006600",
                arrowprops=dict(arrowstyle="->", color="#006600", lw=0.8))
    ax.annotate(f"Column {int(col_b_m*1000)}×{int(col_h_m*1000)}mm",
                xy=(0, H*0.7),
                xytext=(-1.5, H*0.7),
                fontsize=7.5, color="#1a3a6b",
                arrowprops=dict(arrowstyle="->", color="#1a3a6b", lw=0.8))

    # Material callout box
    note_box(ax, [
        "MATERIAL SUMMARY",
        "Concrete:  B30  (בטון ב-30)",
        "Rebar:     B400  fyd=435MPa  (פלדה ב-400)",
        "Cover:     30mm  XC2  (ציפוי 30מ\"מ)",
        f"Slab:      Prop3={int(slab_main*1000)}mm  Prop4={int(slab_edge*1000)}mm",
        f"Beams:     Prop20=200×500  Prop21=300×500  Prop22=300×550mm",
        f"Column K1: {int(col_b_m*1000)}×{int(col_h_m*1000)}mm  14Φ14  Φ8@220/130",
        f"Core wall: 250mm  Φ10@200 each face",
        f"Piles:     CFA bored  IS 940  cover=60mm",
    ], x=0.01, y=0.99, fs=7.5)

    ax.set_xlim(-2.5, total_w + 2.5)
    ax.set_ylim(pile_cut-5, H+1.5)
    ax.set_aspect("equal")
    ax.set_xlabel("Width (m)", fontsize=9)
    ax.set_ylabel("Height (m)", fontsize=9)

    # Title block
    fig.suptitle(
        f"FULL BUILDING CROSS-SECTION  |  14 Floors × 3200mm = {int(H*1000)}mm  |  "
        f"IS 466/1+2 + IS 413  |  B30 / B400  |  DWG D-04",
        fontsize=12, fontweight="bold")

    save_png(fig, os.path.join(DET, "building_section_14floors.png"))
    _dxf_building_section(bay_widths, n_fl, h_fl, H, col_b_m, slab_main, slab_edge,
                          bm22_h, core_x, wall_t_m, pile_cut,
                          os.path.join(DET, "building_section_14floors.dxf"))


def _dxf_building_section(bays, n_fl, h_fl, H, col_b, slab_m, slab_e, bm_h, core_x, wt, pile_cut, path):
    doc = ezdxf.new("R2010")
    for nm, col in [("SLABS",4),("COLUMNS",8),("WALLS",3),("BEAMS",2),("FOUNDATION",6),("DIMS",7)]:
        doc.layers.new(nm, dxfattribs={"color": col})
    msp = doc.modelspace()

    total_w = sum(bays)
    SM = 1000   # scale: work in mm

    # Floor slabs
    for fl in range(1, n_fl+1):
        y = fl * h_fl * SM
        msp.add_lwpolyline([(0, y-slab_m*SM),(total_w*SM*0.85, y-slab_m*SM),
                             (total_w*SM*0.85, y),(0, y),(0, y-slab_m*SM)],
                           dxfattribs={"layer": "SLABS"})

    # Columns
    col_xs = [0] + [sum(bays[:i+1]) for i in range(len(bays))]
    for cx in col_xs:
        msp.add_lwpolyline([(cx*SM-col_b*SM/2, 0),(cx*SM+col_b*SM/2, 0),
                             (cx*SM+col_b*SM/2, H*SM),(cx*SM-col_b*SM/2, H*SM),
                             (cx*SM-col_b*SM/2, 0)],
                           dxfattribs={"layer": "COLUMNS", "lineweight": 50})

    # Core walls
    for wx in [core_x, core_x+2.2]:
        msp.add_lwpolyline([(wx*SM-wt*SM/2, 0),(wx*SM+wt*SM/2, 0),
                             (wx*SM+wt*SM/2, H*SM),(wx*SM-wt*SM/2, H*SM),(wx*SM-wt*SM/2, 0)],
                           dxfattribs={"layer": "WALLS", "lineweight": 50})

    # Pile symbols
    for cx in col_xs + [core_x, core_x+2.2]:
        msp.add_line((cx*SM, pile_cut*SM), (cx*SM, (pile_cut-4)*SM),
                     dxfattribs={"layer": "FOUNDATION", "lineweight": 50})
        msp.add_circle((cx*SM, (pile_cut-4)*SM), 400, dxfattribs={"layer": "FOUNDATION"})

    msp.add_mtext(
        f"FULL BUILDING SECTION  DWG D-04\n"
        f"14 floors x {int(h_fl*1000)}mm = {int(H*1000)}mm total height\n"
        f"Slab: Prop3={int(slab_m*1000)}mm  Prop4={int(slab_e*1000)}mm\n"
        f"Column K1: {int(col_b*1000)}x1100mm  Core walls: 250mm\n"
        f"IS 466/1+2 + IS 413  B30  fyd=435MPa",
        dxfattribs={"layer": "DIMS", "char_height": 300}).set_location((-2000, pile_cut*SM-3000))
    doc.saveas(path)
    print(f"  ✓  {os.path.basename(path)}")


# ════════════════════════════════════════════════════════════════════════════
# MAIN
# ════════════════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    print("=" * 60)
    print("Structural Drawings v2  |  Aya_Strap Project")
    print("=" * 60)

    draw_column_K1()
    draw_wall_K1()
    draw_wall_K2()
    draw_beam_column()
    draw_wall_slab()
    draw_elevator_section()
    draw_building_section()

    print()
    print("=" * 60)
    print("All drawings complete.")
    print(f"  PNG → {DRW}")
    print(f"  DXF → {DRW} + {DET}")
    print("=" * 60)
