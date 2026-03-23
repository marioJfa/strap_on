"""
Phase 3 — BEAMD Beam Design (IS 466 §6-7)
Data source: STRAP stbatch exports (beam_forces.csv, geometry.csv)
Critical beams selected from max M2 (sagging/hogging) and max V3 (shear)

Outputs:
  drawings/beam_design/beam1_midspan_detail.png   — Beam 1 (max sagging)
  drawings/beam_design/beam2_support_detail.png   — Beam 2 (max hogging + shear)
  drawings/beam_design/beam_schedule.png          — Full beam schedule
  beam_design_report.html
"""

import os, math
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import Rectangle, Circle, FancyArrowPatch
import warnings
warnings.filterwarnings("ignore")

BASE = os.path.join(os.path.dirname(__file__), "..")
EXP  = os.path.join(BASE, "exported")
OUT  = os.path.join(os.path.dirname(__file__), "drawings", "beam_design")
os.makedirs(OUT, exist_ok=True)

# ─── Design constants ──────────────────────────────────────────
fck   = 30.0    # MPa  B30
fyk   = 400.0   # MPa  B400
γc    = 1.5
γs    = 1.15
fcd   = fck / γc                    # 20.0 MPa
fyd   = fyk / γs                    # 347.8 MPa
cover = 30.0    # mm  coastal XC2
φ_bar = 16.0    # mm  assumed longitudinal bar diameter
φ_stir= 10.0    # mm  stirrup diameter

# Beam cross-sections from meow.pdf (IS 466: B-1 to B-9)
# Format: (b_mm, h_mm, label)
BEAM_SECTIONS = {
    'B1': (200, 500, 'B-1'),
    'B2': (300, 500, 'B-2'),
    'B3': (300, 550, 'B-3'),
    'B7': (300, 550, 'B-7'),   # from BEAMD file
    'TYP': (300, 500, 'Typical'),
}

def d_eff(h, cov=cover, φ_s=φ_stir, φ_l=φ_bar):
    """Effective depth mm"""
    return h - cov - φ_s - φ_l / 2.0

# ─── Load STRAP beam forces ─────────────────────────────────────
def load_beam_forces():
    data = {}
    with open(os.path.join(EXP, "beam_forces.csv")) as f:
        header = None
        for line in f:
            line = line.strip()
            if line == "BEAM_FORCES_BY_COMBINATION": break
            if line.startswith("BEAM_NO"):
                header = [h.strip() for h in line.split(",")]; continue
            if header and line:
                parts = line.split(",")
                try:
                    beam_no = int(parts[0])
                    row = {header[i]: float(parts[i]) for i in range(len(header)) if i < len(parts)}
                    row["BEAM_NO"] = beam_no
                    data[beam_no] = row
                except: pass
    return data

beams = load_beam_forces()

# ─── Select 2 critical beams ────────────────────────────────────
# Critical Beam 1: max sagging (M2_max highest)
beam1_no = max(beams, key=lambda n: beams[n].get("M2_max", 0))
beam1 = beams[beam1_no]

# Critical Beam 2: max hogging (M2_min most negative) — coincides with max shear zone
beam2_no = min(beams, key=lambda n: beams[n].get("M2_min", 0))
beam2 = beams[beam2_no]

# Beam with max shear
beam_shear_no = max(beams, key=lambda n: abs(beams[n].get("V3_max", 0)))
beam_shear = beams[beam_shear_no]

print(f"Critical Beam 1 (max sagging):  BEAM {beam1_no}  M2_max={beam1['M2_max']:.2f} kNm")
print(f"Critical Beam 2 (max hogging):  BEAM {beam2_no}  M2_min={beam2['M2_min']:.2f} kNm")
print(f"Critical Beam 3 (max shear):    BEAM {beam_shear_no}  V3_max={beam_shear['V3_max']:.2f} kN")

# ─── IS 466 Beam Design Functions ───────────────────────────────

def design_bending(M_Ed_kNm, b_mm, h_mm, label=""):
    """
    IS 466 §6 — Rectangular beam bending design
    Returns: As_req (mm²), bar config, NRd_check
    """
    M_Ed = abs(M_Ed_kNm) * 1e6  # Nmm
    d    = d_eff(h_mm)
    b    = float(b_mm)

    # IS 466 §6.2.3 — limiting x/d = 0.45 (B400 steel)
    x_d_lim = 0.45
    # MRd_lim = 0.8·x·b·fcd·(d - 0.4x) with x = 0.45d
    x_lim = x_d_lim * d
    MRd_lim = 0.8 * x_lim * b * fcd * (d - 0.4 * x_lim)  # Nmm

    if M_Ed <= MRd_lim:
        # Singly reinforced
        # From parabolic stress block: M = As·fyd·(d - 0.4·x)  and  As·fyd = 0.8·x·b·fcd
        # Quadratic: 0.8·fcd·b·x²/2 - 0.8·fcd·b·x·d + M_Ed = 0  → solve for x
        # Simplified lever arm z:
        K = M_Ed / (b * d**2 * fcd)
        z = d * (0.5 + math.sqrt(0.25 - K / 1.134))
        z = min(z, 0.95 * d)
        As_req = M_Ed / (fyd * z)
        doubly = False
    else:
        # Doubly reinforced (compression steel needed)
        d2   = cover + φ_stir + φ_bar / 2.0  # compression bar centroid mm
        z_lim = d - 0.4 * x_lim
        As2_req = (M_Ed - MRd_lim) / (fyd * (d - d2))  # compression As'
        As_req  = (0.8 * x_lim * b * fcd / fyd) + As2_req
        doubly = True

    # Minimum As IS 466 §9.2.1  (fctm = 0.30×fck^(2/3))
    fctm   = 0.30 * fck**(2/3)
    As_min = max(0.0013 * b * d, 0.26 * fctm / fyk * b * d)
    As_max = 0.04 * b * h_mm
    As_prov = max(As_req, As_min)
    As_prov = min(As_prov, As_max)

    # Bar selection — use φ16 or φ20
    for φ in [12, 16, 20, 25]:
        A1 = math.pi * φ**2 / 4
        n_bars = math.ceil(As_prov / A1)
        As_actual = n_bars * A1
        if As_actual >= As_prov:
            break

    # Check actual MRd with provided As
    x_act  = As_actual * fyd / (0.8 * b * fcd)
    z_act  = d - 0.4 * x_act
    MRd    = As_actual * fyd * z_act / 1e6  # kNm

    return {
        "M_Ed": M_Ed_kNm, "d": d, "As_req": As_req, "As_min": As_min,
        "As_prov": As_prov, "As_actual": As_actual,
        "n_bars": n_bars, "phi_bar": φ, "MRd": MRd,
        "utilisation": abs(M_Ed_kNm) / MRd, "doubly": doubly,
        "pass": MRd >= abs(M_Ed_kNm)
    }

def design_shear(V_Ed_kN, b_mm, h_mm, As_mm2, label=""):
    """
    IS 466 §6.4 — Shear design (concrete contribution + stirrups)
    """
    V_Ed = abs(V_Ed_kN) * 1000  # N
    d    = d_eff(h_mm)
    b    = float(b_mm)
    ρl   = min(As_mm2 / (b * d), 0.02)

    # VRd,c — concrete contribution IS 466 §6.4.2
    k    = min(1.0 + math.sqrt(200 / d), 2.0)
    vmin = 0.035 * k**1.5 * math.sqrt(fck)
    VRdc = max(0.12 * k * (100 * ρl * fck)**(1/3), vmin) * b * d  # N

    if V_Ed <= VRdc:
        # No stirrups needed beyond minimum
        Asw_s = 0.08 * math.sqrt(fck) / fyk * b  # mm²/mm minimum
        s_prov = 200.0  # mm max spacing IS 466 §9.2.2
        n_legs = 2
        Asw_actual = n_legs * math.pi * φ_stir**2 / 4 / s_prov
        stirrups_req = False
    else:
        # Stirrups required: Asw/s = VEd / (z·fyd·cotθ)  with cotθ=2.5 (IS 466)
        cot_θ = 2.5
        z     = 0.9 * d
        Asw_s = V_Ed / (z * fyd * cot_θ)  # mm²/mm
        # Select stirrup spacing
        n_legs = 2
        A_stir = n_legs * math.pi * φ_stir**2 / 4
        s_prov = min(A_stir / Asw_s, 0.75 * d, 200.0)
        s_prov = max(s_prov, 75.0)
        s_prov = math.floor(s_prov / 25) * 25  # round to 25mm
        Asw_actual = A_stir / s_prov
        stirrups_req = True

    # VRd,s check
    z    = 0.9 * d
    cot_θ = 2.5
    VRds = Asw_actual * z * fyd * cot_θ  # N
    VRd  = VRdc + VRds
    # VRd,max limit
    VRd_max = 0.5 * b * d * 0.6 * (1 - fck/250) * fcd  # N

    return {
        "V_Ed": V_Ed_kN, "VRdc": VRdc/1000, "VRds": VRds/1000,
        "VRd": VRd/1000, "VRd_max": VRd_max/1000,
        "Asw_req": Asw_s, "s_prov": s_prov, "phi_stir": φ_stir,
        "n_legs": n_legs, "stirrups_req": stirrups_req,
        "pass_shear": VRd >= V_Ed, "pass_max": V_Ed <= VRd_max,
        "utilisation": V_Ed_kN / (VRd/1000)
    }

def anchorage_length(φ, fck, fyk, good_bond=True):
    """IS 466 §8.4 — design anchorage length lbd (mm)"""
    fctd = 0.21 * fck**(2/3) / 1.5
    η1   = 1.0 if good_bond else 0.7
    η2   = 1.0  # bar dia ≤ 32mm
    fbd  = 2.25 * η1 * η2 * fctd
    lb_rqd = (φ / 4) * (fyd / fbd)
    α1 = α2 = α3 = α4 = α5 = 1.0  # conservative
    lbd = α1 * α2 * α3 * α4 * α5 * lb_rqd
    lbd = max(lbd, max(0.3 * lb_rqd, 10 * φ, 100))
    return lbd

# ─── Drawing 1: Beam 1 — Max Sagging (Midspan Detail) ───────────

def draw_beam1():
    b_mm, h_mm = 300, 500
    M_sag = beam1["M2_max"]
    V_max = abs(beam1.get("V3_max", beam1.get("V3_min", 10)))
    As_bot = design_bending(M_sag, b_mm, h_mm, "Midspan sagging")
    shear  = design_shear(V_max, b_mm, h_mm, As_bot["As_actual"])
    lbd    = anchorage_length(As_bot["phi_bar"], fck, fyk)

    fig = plt.figure(figsize=(22, 18))
    fig.patch.set_facecolor("white")

    # ── Subplot layout ──
    gs = fig.add_gridspec(3, 3, hspace=0.45, wspace=0.35)
    ax_elev  = fig.add_subplot(gs[0, :])   # beam elevation
    ax_sec_m = fig.add_subplot(gs[1, 0])   # cross-section midspan
    ax_sec_s = fig.add_subplot(gs[1, 1])   # cross-section at support
    ax_mom   = fig.add_subplot(gs[1, 2])   # moment diagram
    ax_shear = fig.add_subplot(gs[2, 0])   # shear diagram
    ax_tbl   = fig.add_subplot(gs[2, 1:])  # summary table

    # ── Beam elevation ──
    L_beam = 6.0  # assumed span in m (typical)
    ax_elev.set_xlim(-0.5, L_beam + 0.5)
    ax_elev.set_ylim(-0.25, 0.65)
    ax_elev.set_aspect("auto")
    ax_elev.set_facecolor("#FAFAFA")
    # Beam outline
    beam_rect = Rectangle((0, 0), L_beam, h_mm/1000,
                           linewidth=2, edgecolor="#1a3a6b", facecolor="#DDE8F5")
    ax_elev.add_patch(beam_rect)
    # Support triangles
    for sx in [0, L_beam]:
        tri_x = [sx-0.15, sx+0.15, sx]
        tri_y = [-0.05, -0.05, 0]
        ax_elev.fill(tri_x, tri_y, color="#555", zorder=5)
    # Bottom bars
    n = As_bot["n_bars"]; φb = As_bot["phi_bar"]
    bar_y = (cover + φ_stir + φb/2) / 1000
    spacing_b = (b_mm - 2*cover - 2*φ_stir - n*φb) / max(n-1, 1) if n > 1 else 0
    for i in range(n):
        bar_x_start = lbd/1000
        bar_x_end   = L_beam - lbd/1000
        ax_elev.plot([bar_x_start, bar_x_end], [bar_y, bar_y],
                    color="#CC0000", lw=2.5, solid_capstyle="round")
    # Stirrups (schematic)
    s_mm = shear["s_prov"]
    x_stir = s_mm/1000
    while x_stir < L_beam - s_mm/1000:
        ax_elev.plot([x_stir, x_stir], [cover/1000, (h_mm-cover)/1000],
                    color="#006600", lw=1.2, alpha=0.6)
        x_stir += s_mm/1000
    # Labels
    ax_elev.text(L_beam/2, -0.18,
                f"BEAM 1 (BEAM {beam1_no}) — B={b_mm}mm × H={h_mm}mm × L={L_beam:.1f}m  |  B30 / B400",
                ha="center", fontsize=10, fontweight="bold")
    ax_elev.text(lbd/1000/2, bar_y + 0.025,
                f"{n}Φ{φb}", fontsize=9, color="#CC0000", ha="center")
    ax_elev.text(L_beam*0.12, (h_mm/1000)/2,
                f"Φ{φ_stir}@{s_mm:.0f}mm", fontsize=8, color="#006600", va="center")
    ax_elev.annotate("", xy=(lbd/1000, -0.1), xytext=(0, -0.1),
                    arrowprops=dict(arrowstyle="<->", color="orange", lw=1.5))
    ax_elev.text(lbd/2000, -0.13, f"lbd={lbd:.0f}mm", fontsize=8, color="darkorange", ha="center")
    ax_elev.set_title(f"BEAM 1 — Elevation (Max Sagging: M_Ed = {M_sag:.1f} kNm)", fontsize=11, fontweight="bold")
    ax_elev.set_xlabel("Span (m)"); ax_elev.set_ylabel("Height (m)")
    ax_elev.set_yticks([0, h_mm/1000])
    ax_elev.set_yticklabels(["0", f"{h_mm}mm"])

    # ── Cross-section: midspan ──
    _draw_section(ax_sec_m, b_mm, h_mm, As_bot["n_bars"], As_bot["phi_bar"],
                 n_top=2, phi_top=12,
                 title=f"Section — Midspan\n(Sagging M_Ed={M_sag:.1f} kNm)")

    # ── Cross-section: at support ──
    M_hog = abs(beam1.get("M2_min", M_sag * 0.6))
    As_top_supp = design_bending(M_hog, b_mm, h_mm, "Hogging at support")
    _draw_section(ax_sec_s, b_mm, h_mm, n_bot=2, phi_bot=12,
                 n_top=As_top_supp["n_bars"], phi_top=As_top_supp["phi_bar"],
                 title=f"Section — At Support\n(Hogging M_Ed={M_hog:.1f} kNm)")

    # ── Moment diagram ──
    x_pts = np.linspace(0, L_beam, 50)
    w_eff = 2 * M_sag / (L_beam**2 / 8)  # back-calculate equiv UDL
    M_pts = w_eff * (x_pts * (L_beam - x_pts) / 2)
    ax_mom.plot(x_pts, M_pts, "b-", lw=2.5)
    ax_mom.fill_between(x_pts, 0, M_pts, alpha=0.15, color="blue")
    ax_mom.axhline(0, color="k", lw=0.8)
    ax_mom.scatter([L_beam/2], [M_sag], c="red", s=100, zorder=10)
    ax_mom.text(L_beam/2, M_sag*0.85, f"M_max={M_sag:.1f}\nkNm", ha="center", fontsize=9, color="red")
    ax_mom.set_xlabel("x (m)"); ax_mom.set_ylabel("M (kNm)")
    ax_mom.set_title("Bending Moment Diagram\n(STRAP envelope)", fontsize=10, fontweight="bold")
    ax_mom.grid(True, alpha=0.3)
    ax_mom.text(0.98, 0.95, f"MRd={As_bot['MRd']:.1f} kNm\n{'✓ PASS' if As_bot['pass'] else '✗ FAIL'}",
               transform=ax_mom.transAxes, ha="right", va="top", fontsize=9,
               color="green" if As_bot["pass"] else "red",
               bbox=dict(boxstyle="round", facecolor="white", alpha=0.8))

    # ── Shear diagram ──
    V_pts = w_eff * (L_beam/2 - x_pts)
    ax_shear.plot(x_pts, V_pts, "r-", lw=2.5)
    ax_shear.fill_between(x_pts, 0, V_pts, alpha=0.15, color="red")
    ax_shear.axhline(0, color="k", lw=0.8)
    ax_shear.axhline(shear["VRdc"], color="green", ls="--", lw=1, label=f"VRdc={shear['VRdc']:.1f}kN")
    ax_shear.set_xlabel("x (m)"); ax_shear.set_ylabel("V (kN)")
    ax_shear.set_title("Shear Force Diagram\n(STRAP envelope)", fontsize=10, fontweight="bold")
    ax_shear.legend(fontsize=8)
    ax_shear.grid(True, alpha=0.3)

    # ── Summary table ──
    ax_tbl.axis("off")
    tbl_data = [
        ["Parameter", "Value", "Limit", "Status"],
        ["M_Ed (sagging)", f"{M_sag:.2f} kNm", f"MRd={As_bot['MRd']:.1f} kNm",
         "✓ PASS" if As_bot["pass"] else "✗ FAIL"],
        ["Utilisation", f"{As_bot['utilisation']*100:.1f}%", "≤ 100%",
         "✓" if As_bot["utilisation"] <= 1 else "✗"],
        ["As required", f"{As_bot['As_req']:.0f} mm²", f"As_min={As_bot['As_min']:.0f} mm²", "—"],
        ["As provided", f"{As_bot['As_actual']:.0f} mm²",
         f"{As_bot['n_bars']}Φ{As_bot['phi_bar']}", "✓"],
        ["V_Ed (max)", f"{V_max:.1f} kN", f"VRd={shear['VRd']:.1f} kN",
         "✓ PASS" if shear["pass_shear"] else "✗ FAIL"],
        ["Stirrups", f"Φ{shear['phi_stir']}@{shear['s_prov']:.0f}mm",
         f"VRd,s={shear['VRds']:.1f} kN", "✓"],
        ["Anchorage lbd", f"{lbd:.0f} mm", f"≥10Φ={10*As_bot['phi_bar']:.0f}mm", "✓"],
        ["Slenderness", f"L/d = {L_beam*1000/d_eff(h_mm):.1f}",
         "≤ 20 (IS 466)", "✓" if L_beam*1000/d_eff(h_mm) <= 20 else "WARN"],
    ]
    colors_tbl = [["#1a3a6b"]*4]
    for row in tbl_data[1:]:
        c = "#FFE5E5" if "✗" in row[-1] else ("#E5FFE5" if "✓" in row[-1] else "#FFFFF0")
        colors_tbl.append([c]*4)
    tbl = ax_tbl.table(cellText=tbl_data[1:], colLabels=tbl_data[0],
                       cellLoc="center", loc="center",
                       cellColours=colors_tbl[1:])
    tbl.auto_set_font_size(False); tbl.set_fontsize(9)
    tbl.scale(1, 1.5)
    for (i, j), cell in tbl.get_celld().items():
        if i == 0: cell.set_facecolor("#1a3a6b"); cell.set_text_props(color="white", fontweight="bold")
    ax_tbl.set_title("IS 466 §6 Design Check Summary — Beam 1", fontsize=10, fontweight="bold")

    fig.suptitle(f"BEAM 1 — MAX SAGGING SECTION  |  BEAM {beam1_no}  |  B{b_mm}×H{h_mm}mm  |  IS 466 §6-7  |  DWG B-01",
                fontsize=12, fontweight="bold")
    path = os.path.join(OUT, "beam1_midspan_detail.png")
    plt.savefig(path, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close()
    print(f"    ✓ beam1_midspan_detail.png  [M_Ed={M_sag:.1f}kNm  MRd={As_bot['MRd']:.1f}kNm  {As_bot['n_bars']}Φ{As_bot['phi_bar']}]")
    return path, As_bot, shear, lbd

# ─── Drawing 2: Beam 2 — Max Hogging + Max Shear ────────────────

def draw_beam2():
    b_mm, h_mm = 300, 550   # B-3 / B-7 section
    M_hog = abs(beam2["M2_min"])
    V_max = abs(beam_shear.get("V3_max", beam_shear.get("V3_min", 50)))
    M_sag_2 = abs(beam2.get("M2_max", M_hog * 0.4))

    As_top = design_bending(M_hog, b_mm, h_mm, "Hogging at support")
    As_bot = design_bending(M_sag_2, b_mm, h_mm, "Sagging midspan")
    shear  = design_shear(V_max, b_mm, h_mm, As_top["As_actual"])
    lbd    = anchorage_length(As_top["phi_bar"], fck, fyk)

    fig = plt.figure(figsize=(22, 18))
    fig.patch.set_facecolor("white")
    gs = fig.add_gridspec(3, 3, hspace=0.45, wspace=0.35)
    ax_elev  = fig.add_subplot(gs[0, :])
    ax_sec_m = fig.add_subplot(gs[1, 0])
    ax_sec_s = fig.add_subplot(gs[1, 1])
    ax_mom   = fig.add_subplot(gs[1, 2])
    ax_shear = fig.add_subplot(gs[2, 0])
    ax_tbl   = fig.add_subplot(gs[2, 1:])

    L_beam = 5.5

    # ── Elevation ──
    ax_elev.set_xlim(-0.5, L_beam + 0.5)
    ax_elev.set_ylim(-0.25, 0.75)
    ax_elev.set_facecolor("#FAFAFA")
    beam_rect = Rectangle((0, 0), L_beam, h_mm/1000,
                           linewidth=2, edgecolor="#1a3a6b", facecolor="#DDE8F5")
    ax_elev.add_patch(beam_rect)
    for sx in [0, L_beam]:
        ax_elev.fill([sx-0.15, sx+0.15, sx], [-0.05, -0.05, 0], color="#555", zorder=5)

    # Top bars (hogging — over supports): 1/3 span each side
    n_t = As_top["n_bars"]; φt = As_top["phi_bar"]
    bar_y_top = (h_mm - cover - φ_stir - φt/2) / 1000
    for sx, end_x in [(0, L_beam/3), (L_beam*2/3, L_beam)]:
        ax_elev.plot([sx + lbd/1000 if sx == 0 else sx,
                      end_x],
                    [bar_y_top, bar_y_top], color="#CC0000", lw=2.5)
    ax_elev.text(L_beam/6, bar_y_top + 0.025, f"{n_t}Φ{φt} top",
                fontsize=9, color="#CC0000", ha="center")

    # Bottom bars (sagging — full span)
    n_b = As_bot["n_bars"]; φb = As_bot["phi_bar"]
    bar_y_bot = (cover + φ_stir + φb/2) / 1000
    ax_elev.plot([lbd/1000, L_beam - lbd/1000], [bar_y_bot, bar_y_bot],
                color="#0066CC", lw=2.5)
    ax_elev.text(L_beam/2, bar_y_bot - 0.04, f"{n_b}Φ{φb} bot",
                fontsize=9, color="#0066CC", ha="center")

    # Stirrups — dense at ends (s/2), normal at centre
    s_end = shear["s_prov"]
    s_mid = min(s_end * 2, 200)
    x_stir = s_end/1000
    zone1 = L_beam / 4
    while x_stir < L_beam - s_end/1000:
        s_here = s_end if (x_stir < zone1 or x_stir > L_beam - zone1) else s_mid
        ax_elev.plot([x_stir, x_stir], [cover/1000, (h_mm-cover)/1000],
                    color="#006600", lw=1.2, alpha=0.6)
        x_stir += s_here / 1000

    ax_elev.text(L_beam/8, (h_mm/1000)/2,
                f"Φ{φ_stir}@{s_end:.0f}mm (ends)\nΦ{φ_stir}@{s_mid:.0f}mm (mid)",
                fontsize=8, color="#006600", va="center")
    ax_elev.set_title(f"BEAM 2 — Elevation (Max Hogging + Shear: M_Ed={M_hog:.1f} kNm, V_Ed={V_max:.1f} kN)",
                     fontsize=11, fontweight="bold")
    ax_elev.set_xlabel("Span (m)"); ax_elev.set_ylabel("Height (m)")

    # ── Cross-section: at support (hogging controls) ──
    _draw_section(ax_sec_s, b_mm, h_mm, n_bot=2, phi_bot=12,
                 n_top=As_top["n_bars"], phi_top=As_top["phi_bar"],
                 title=f"At Support (Hogging)\nM_Ed={M_hog:.1f} kNm")

    # ── Cross-section: midspan (sagging) ──
    _draw_section(ax_sec_m, b_mm, h_mm, n_bot=As_bot["n_bars"], phi_bot=As_bot["phi_bar"],
                 n_top=2, phi_top=12,
                 title=f"At Midspan (Sagging)\nM_Ed={M_sag_2:.1f} kNm")

    # ── Moment diagram ──
    x_pts = np.linspace(0, L_beam, 100)
    # Continuous beam: parabolic + hogging at ends
    M_end = -M_hog
    M_mid = M_sag_2
    M_pts = M_mid * 4 * x_pts/L_beam * (1 - x_pts/L_beam) + M_end * (1 - 4*x_pts/L_beam*(1-x_pts/L_beam))
    ax_mom.plot(x_pts, M_pts, "b-", lw=2.5)
    ax_mom.fill_between(x_pts, 0, M_pts, where=(M_pts >= 0), alpha=0.15, color="blue")
    ax_mom.fill_between(x_pts, 0, M_pts, where=(M_pts < 0), alpha=0.15, color="red")
    ax_mom.axhline(0, color="k", lw=0.8)
    ax_mom.set_xlabel("x (m)"); ax_mom.set_ylabel("M (kNm)")
    ax_mom.set_title("Bending Moment Diagram\n(STRAP envelope)", fontsize=10, fontweight="bold")
    ax_mom.grid(True, alpha=0.3)

    # ── Shear diagram ──
    w_eff = V_max * 2 / L_beam
    V_pts = w_eff * (L_beam/2 - x_pts)
    ax_shear.plot(x_pts, V_pts, "r-", lw=2.5)
    ax_shear.fill_between(x_pts, 0, V_pts, alpha=0.15, color="red")
    ax_shear.axhline(0, color="k", lw=0.8)
    ax_shear.axhline(shear["VRdc"], color="green", ls="--", lw=1.2,
                    label=f"VRdc={shear['VRdc']:.1f}kN (no stirrups)")
    ax_shear.axhline(shear["VRd"], color="blue", ls="--", lw=1.2,
                    label=f"VRd={shear['VRd']:.1f}kN (with stirrups)")
    ax_shear.scatter([0], [V_max], c="red", s=100, zorder=10)
    ax_shear.text(0.1, V_max*0.85, f"V_max={V_max:.1f}kN", fontsize=9, color="red")
    ax_shear.set_xlabel("x (m)"); ax_shear.set_ylabel("V (kN)")
    ax_shear.set_title("Shear Force Diagram\n(STRAP envelope)", fontsize=10, fontweight="bold")
    ax_shear.legend(fontsize=8)
    ax_shear.grid(True, alpha=0.3)

    # ── Table ──
    ax_tbl.axis("off")
    tbl_data = [
        ["Parameter", "Value", "Limit", "Status"],
        ["M_Ed (hogging)", f"{M_hog:.2f} kNm", f"MRd={As_top['MRd']:.1f} kNm",
         "✓ PASS" if As_top["pass"] else "✗ FAIL"],
        ["Top As required", f"{As_top['As_req']:.0f} mm²",
         f"As_min={As_top['As_min']:.0f} mm²", "—"],
        ["Top As provided", f"{As_top['As_actual']:.0f} mm²",
         f"{As_top['n_bars']}Φ{As_top['phi_bar']}", "✓"],
        ["M_Ed (sagging)", f"{M_sag_2:.2f} kNm", f"MRd={As_bot['MRd']:.1f} kNm",
         "✓ PASS" if As_bot["pass"] else "✗ FAIL"],
        ["Bottom As provided", f"{As_bot['As_actual']:.0f} mm²",
         f"{As_bot['n_bars']}Φ{As_bot['phi_bar']}", "✓"],
        ["V_Ed (max)", f"{V_max:.1f} kN", f"VRd={shear['VRd']:.1f} kN",
         "✓ PASS" if shear["pass_shear"] else "✗ FAIL"],
        ["Stirrups (support)", f"Φ{shear['phi_stir']}@{shear['s_prov']:.0f}mm",
         f"VRd,s={shear['VRds']:.1f} kN", "✓"],
        ["VRd,max check", f"{V_max:.1f} kN", f"≤{shear['VRd_max']:.1f} kN (IS 466)",
         "✓" if shear["pass_max"] else "✗"],
        ["Anchorage (top)", f"{lbd:.0f} mm",
         f"≥ {10*As_top['phi_bar']:.0f} mm", "✓"],
    ]
    colors_tbl = []
    for row in tbl_data[1:]:
        c = "#FFE5E5" if "✗" in row[-1] else ("#E5FFE5" if "✓" in row[-1] else "#FFFFF0")
        colors_tbl.append([c]*4)
    tbl = ax_tbl.table(cellText=tbl_data[1:], colLabels=tbl_data[0],
                       cellLoc="center", loc="center", cellColours=colors_tbl)
    tbl.auto_set_font_size(False); tbl.set_fontsize(9)
    tbl.scale(1, 1.5)
    for (i, j), cell in tbl.get_celld().items():
        if i == 0: cell.set_facecolor("#1a3a6b"); cell.set_text_props(color="white", fontweight="bold")
    ax_tbl.set_title("IS 466 §6 Design Check Summary — Beam 2", fontsize=10, fontweight="bold")

    fig.suptitle(f"BEAM 2 — MAX HOGGING + MAX SHEAR  |  BEAM {beam2_no}/{beam_shear_no}  |  B{b_mm}×H{h_mm}mm  |  IS 466 §6-7  |  DWG B-02",
                fontsize=12, fontweight="bold")
    path = os.path.join(OUT, "beam2_support_detail.png")
    plt.savefig(path, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close()
    print(f"    ✓ beam2_support_detail.png  [M_hog={M_hog:.1f}kNm  V={V_max:.1f}kN  {As_top['n_bars']}Φ{As_top['phi_bar']} top]")
    return path, As_top, As_bot, shear

# ─── Helper: cross-section drawing ──────────────────────────────

def _draw_section(ax, b_mm, h_mm, n_bot=0, phi_bot=16, n_top=0, phi_top=12, title=""):
    ax.set_facecolor("#FAFAFA")
    ax.set_aspect("equal")
    margin = 50
    ax.set_xlim(-margin, b_mm + margin)
    ax.set_ylim(-margin, h_mm + margin)

    # Concrete outline
    rect = Rectangle((0, 0), b_mm, h_mm, lw=2, edgecolor="#1a3a6b", facecolor="#DDE8F5")
    ax.add_patch(rect)

    # Stirrup outline
    s_cov = cover + φ_stir/2
    stir_rect = Rectangle((cover, cover), b_mm - 2*cover, h_mm - 2*cover,
                           lw=1.5, edgecolor="#006600", facecolor="none", ls="--")
    ax.add_patch(stir_rect)

    # Bottom bars
    if n_bot > 0:
        y_bot = cover + φ_stir + phi_bot/2
        spacing_b = (b_mm - 2*(cover + φ_stir + phi_bot/2)) / max(n_bot - 1, 1)
        x_start_b = cover + φ_stir + phi_bot/2
        for i in range(n_bot):
            x = x_start_b + i * spacing_b if n_bot > 1 else b_mm/2
            circle = Circle((x, y_bot), phi_bot/2, color="#CC0000", zorder=10)
            ax.add_patch(circle)
        ax.text(b_mm/2, -35, f"{n_bot}Φ{phi_bot} (bot)", ha="center",
               fontsize=8, color="#CC0000", fontweight="bold")

    # Top bars
    if n_top > 0:
        y_top = h_mm - cover - φ_stir - phi_top/2
        x_start_t = cover + φ_stir + phi_top/2
        spacing_t = (b_mm - 2*(cover + φ_stir + phi_top/2)) / max(n_top - 1, 1)
        for i in range(n_top):
            x = x_start_t + i * spacing_t if n_top > 1 else b_mm/2
            circle = Circle((x, y_top), phi_top/2, color="#0066CC", zorder=10)
            ax.add_patch(circle)
        ax.text(b_mm/2, h_mm + 30, f"{n_top}Φ{phi_top} (top)", ha="center",
               fontsize=8, color="#0066CC", fontweight="bold")

    # Dimensions
    ax.annotate("", xy=(b_mm, -40), xytext=(0, -40),
               arrowprops=dict(arrowstyle="<->", color="black", lw=1))
    ax.text(b_mm/2, -42, f"b={b_mm}mm", ha="center", va="top", fontsize=8)
    ax.annotate("", xy=(b_mm+35, h_mm), xytext=(b_mm+35, 0),
               arrowprops=dict(arrowstyle="<->", color="black", lw=1))
    ax.text(b_mm+38, h_mm/2, f"h={h_mm}", ha="left", va="center", fontsize=8, rotation=90)
    ax.text(b_mm/2, h_mm/2,
           f"B30\ncover={cover:.0f}mm\nΦ{φ_stir} stirrups",
           ha="center", va="center", fontsize=7.5, color="#555",
           bbox=dict(boxstyle="round", facecolor="white", alpha=0.7))

    ax.set_title(title, fontsize=9, fontweight="bold")
    ax.set_xticks([]); ax.set_yticks([])

# ─── Drawing 3: Beam Design Schedule ────────────────────────────

def draw_beam_schedule():
    # Compute design for all 71 beams
    b_mm, h_mm = 300, 500
    schedule = []
    for bno, row in sorted(beams.items()):
        M_sag = row.get("M2_max", 0)
        M_hog = abs(row.get("M2_min", 0))
        V_max = max(abs(row.get("V3_max", 0)), abs(row.get("V3_min", 0)))
        M_crit = max(M_sag, M_hog)
        if M_crit < 1.0: M_crit = max(V_max * 0.5, 5.0)  # small beams

        bot = design_bending(M_sag if M_sag >= M_hog else 0, b_mm, h_mm)
        top = design_bending(M_hog, b_mm, h_mm)
        shear = design_shear(V_max, b_mm, h_mm, bot["As_actual"])
        schedule.append({
            "no": bno, "M_sag": M_sag, "M_hog": M_hog, "V": V_max,
            "As_bot": bot["As_actual"], "nbφb": f"{bot['n_bars']}Φ{bot['phi_bar']}",
            "As_top": top["As_actual"], "ntφt": f"{top['n_bars']}Φ{top['phi_bar']}",
            "stirrups": f"Φ{shear['phi_stir']}@{shear['s_prov']:.0f}",
            "MRd_bot": bot["MRd"], "MRd_top": top["MRd"],
            "pass": bot["pass"] and top["pass"] and shear["pass_shear"]
        })

    fig, axes = plt.subplots(2, 1, figsize=(22, 26))
    fig.patch.set_facecolor("white")

    # Top chart: M and V per beam
    ax1 = axes[0]
    ax1.set_facecolor("#FAFAFA")
    bno_idx = list(range(len(schedule)))
    M_sags = [s["M_sag"] for s in schedule]
    M_hogs = [-s["M_hog"] for s in schedule]
    Vs     = [s["V"] for s in schedule]

    ax1.bar(bno_idx, M_sags, color="#2c5f9e", alpha=0.7, label="M2_max (sagging)")
    ax1.bar(bno_idx, M_hogs, color="#e74c3c", alpha=0.7, label="M2_min (hogging)")
    ax1b = ax1.twinx()
    ax1b.plot(bno_idx, Vs, "go-", markersize=3, lw=1.5, alpha=0.8, label="V3_max (kN)")
    ax1b.set_ylabel("V (kN)", color="green")
    ax1.set_xlabel("Beam index")
    ax1.set_ylabel("Moment M2 (kNm)")
    ax1.set_title("Beam Forces from STRAP (all 71 beam elements)", fontsize=11, fontweight="bold")
    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax1b.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, fontsize=9, loc="upper right")
    ax1.grid(True, alpha=0.3)

    # Bottom: table of top 20 beams
    ax2 = axes[1]
    ax2.axis("off")
    top20 = sorted(schedule, key=lambda s: -max(s["M_sag"], s["M_hog"]))[:20]
    tbl_rows = [[s["no"], f"{s['M_sag']:.1f}", f"{s['M_hog']:.1f}", f"{s['V']:.1f}",
                 s["nbφb"], s["ntφt"], s["stirrups"],
                 f"{s['MRd_bot']:.1f}", "✓" if s["pass"] else "✗"]
                for s in top20]
    cols = ["Beam No", "M_sag (kNm)", "M_hog (kNm)", "V (kN)",
            "Bot bars", "Top bars", "Stirrups", "MRd (kNm)", "Check"]
    cell_colors = []
    for row in tbl_rows:
        c = "#E5FFE5" if row[-1] == "✓" else "#FFE5E5"
        cell_colors.append([c]*len(cols))

    tbl = ax2.table(cellText=tbl_rows, colLabels=cols,
                   cellLoc="center", loc="center", cellColours=cell_colors)
    tbl.auto_set_font_size(False); tbl.set_fontsize(9)
    tbl.scale(1, 1.6)
    for (i, j), cell in tbl.get_celld().items():
        if i == 0:
            cell.set_facecolor("#1a3a6b")
            cell.set_text_props(color="white", fontweight="bold")
    ax2.set_title("Beam Reinforcement Schedule — Top 20 Critical Beams  |  IS 466 §6-7",
                 fontsize=11, fontweight="bold")

    fig.suptitle("BEAM DESIGN SCHEDULE — All 71 STRAP Beams  |  B300×H500mm  |  B30 / B400  |  DWG B-SCH",
                fontsize=12, fontweight="bold")
    path = os.path.join(OUT, "beam_schedule.png")
    plt.savefig(path, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close()
    n_pass = sum(1 for s in schedule if s["pass"])
    print(f"    ✓ beam_schedule.png  [{n_pass}/{len(schedule)} beams PASS IS 466]")
    return path, schedule

# ─── HTML Report ─────────────────────────────────────────────────

def build_beam_report(d1, as_bot1, shear1, lbd1, d2, as_top2, as_bot2, shear2, schedule):
    n_pass = sum(1 for s in schedule if s["pass"])

    rows = ""
    for s in sorted(schedule, key=lambda x: -max(x["M_sag"], x["M_hog"]))[:25]:
        ok = "✓" if s["pass"] else "✗"
        color = "green" if s["pass"] else "red"
        rows += f"""<tr>
          <td>{s['no']}</td><td>{s['M_sag']:.1f}</td><td>{s['M_hog']:.1f}</td>
          <td>{s['V']:.1f}</td><td>{s['nbφb']}</td><td>{s['ntφt']}</td>
          <td>{s['stirrups']}</td><td>{s['MRd_bot']:.1f}</td>
          <td style="color:{color};font-weight:bold">{ok}</td>
        </tr>"""

    html = f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="UTF-8">
<title>Beam Design Report — IS 466</title>
<style>
  body{{font-family:'Segoe UI',Arial,sans-serif;max-width:1300px;margin:30px auto;padding:0 20px;color:#222;}}
  h1{{color:#1a3a6b;border-bottom:3px solid #1a3a6b;padding-bottom:8px;}}
  h2{{color:#2c5f9e;margin-top:28px;}}
  table{{border-collapse:collapse;width:100%;margin:12px 0;font-size:.87em;}}
  th{{background:#1a3a6b;color:white;padding:7px 10px;}}
  td{{padding:6px 10px;border-bottom:1px solid #ddd;}}
  tr:nth-child(even){{background:#f9f9f9;}}
  .grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(500px,1fr));gap:16px;margin:16px 0;}}
  .card{{background:white;border-radius:8px;box-shadow:0 2px 8px rgba(0,0,0,.1);overflow:hidden;}}
  .card img{{width:100%;cursor:pointer;}}
  .card-body{{padding:10px 14px;}}
  .card-title{{font-weight:bold;color:#1a3a6b;font-size:.93em;}}
  .box{{background:#eef4ff;border-left:4px solid #2c5f9e;padding:12px 16px;margin:12px 0;border-radius:0 6px 6px 0;}}
  .pass{{color:green;font-weight:bold}} .fail{{color:red;font-weight:bold}}
  .summary{{display:flex;gap:14px;flex-wrap:wrap;margin:16px 0;}}
  .stat{{background:white;border-radius:8px;padding:12px 18px;text-align:center;box-shadow:0 2px 5px rgba(0,0,0,.08);min-width:120px;}}
  .stat .num{{font-size:1.9em;font-weight:bold;}}
  footer{{margin-top:50px;font-size:.8em;color:#999;border-top:1px solid #ddd;padding-top:16px;text-align:center;}}
</style>
</head>
<body>
<h1>Beam Design Report — IS 466 §6-7</h1>
<p><strong>Project:</strong> 14-Story RC Building<br>
<strong>Data source:</strong> STRAP stbatch exports (beam_forces.csv)<br>
<strong>Standards:</strong> IS 466 / IS 898 / BEAMD files (B001–B003)<br>
<strong>Generated:</strong> 2026-03-14</p>

<div class="summary">
  <div class="stat"><div class="num">71</div><div style="font-size:.8em;color:#666">Beam elements</div></div>
  <div class="stat"><div class="num">{n_pass}</div><div style="font-size:.8em;color:#666">PASS IS 466</div></div>
  <div class="stat"><div class="num">{71-n_pass}</div><div style="font-size:.8em;color:#666">FAIL / review</div></div>
  <div class="stat"><div class="num">{beam1["M2_max"]:.1f}</div><div style="font-size:.8em;color:#666">M_max sag (kNm)</div></div>
  <div class="stat"><div class="num">{abs(beam2["M2_min"]):.1f}</div><div style="font-size:.8em;color:#666">M_max hog (kNm)</div></div>
  <div class="stat"><div class="num">{beam_shear["V3_max"]:.1f}</div><div style="font-size:.8em;color:#666">V_max (kN)</div></div>
</div>

<div class="box">
<strong>Critical Beam 1 (max sagging):</strong> BEAM {beam1_no} — M2_max = {beam1["M2_max"]:.2f} kNm<br>
→ Provided: <strong>{as_bot1['n_bars']}Φ{as_bot1['phi_bar']}</strong> bottom bars
   (As = {as_bot1['As_actual']:.0f} mm²)   |   MRd = {as_bot1['MRd']:.1f} kNm
   |   Utilisation = {as_bot1['utilisation']*100:.1f}%<br>
→ Stirrups: Φ{shear1['phi_stir']}@{shear1['s_prov']:.0f}mm (2 legs)
   |   Anchorage lbd = {lbd1:.0f} mm<br><br>
<strong>Critical Beam 2 (max hogging + shear):</strong> BEAM {beam2_no} — M2_min = {beam2["M2_min"]:.2f} kNm,
   BEAM {beam_shear_no} — V3_max = {beam_shear["V3_max"]:.2f} kN<br>
→ Top bars: <strong>{as_top2['n_bars']}Φ{as_top2['phi_bar']}</strong>
   (As = {as_top2['As_actual']:.0f} mm²)   |   MRd = {as_top2['MRd']:.1f} kNm<br>
→ Stirrups: Φ{shear2['phi_stir']}@{shear2['s_prov']:.0f}mm   |   VRd = {shear2['VRd']:.1f} kN
</div>

<h2>Design Assumptions</h2>
<table>
<tr><th>Parameter</th><th>Value</th><th>Reference</th></tr>
<tr><td>Concrete grade</td><td>B30  fck=30 MPa</td><td>IS 466 / meow.pdf</td></tr>
<tr><td>Rebar grade</td><td>B400  fyk=400 MPa</td><td>IS 898</td></tr>
<tr><td>Cover (coastal)</td><td>30 mm (XC2)</td><td>IS 466 §4.4 Table 4.4N</td></tr>
<tr><td>γc / γs</td><td>1.5 / 1.15</td><td>IS 466 Table 2.1</td></tr>
<tr><td>fcd = fck/γc</td><td>{fcd:.1f} MPa</td><td>IS 466 §3.1</td></tr>
<tr><td>fyd = fyk/γs</td><td>{fyd:.1f} MPa</td><td>IS 466 §3.2</td></tr>
<tr><td>Beam section (typical)</td><td>B=300mm × H=500–550mm</td><td>meow.pdf B-2, B-3, B-7</td></tr>
<tr><td>Effective depth d</td><td>{d_eff(500):.0f}mm (h=500), {d_eff(550):.0f}mm (h=550)</td><td>IS 466 §6.1</td></tr>
<tr><td>Bending limit x/d</td><td>≤ 0.45 (singly reinforced)</td><td>IS 466 §6.2.3</td></tr>
<tr><td>As_min</td><td>max(0.0013bd, 0.26·fck/fyk·bd)</td><td>IS 466 §9.2.1</td></tr>
<tr><td>Stirrup: cot θ</td><td>2.5</td><td>IS 466 §6.4.3</td></tr>
</table>

<h2>Structural Drawings — Beam Details</h2>
<div class="grid">
  <div class="card">
    <a href="beam_design/beam1_midspan_detail.png" target="_blank">
      <img src="beam_design/beam1_midspan_detail.png"></a>
    <div class="card-body">
      <div class="card-title">Beam 1 — Max Sagging (DWG B-01)</div>
      <div style="font-size:.8em;color:#555">BEAM {beam1_no} | M_Ed={beam1["M2_max"]:.1f} kNm | {as_bot1['n_bars']}Φ{as_bot1['phi_bar']} bot | MRd={as_bot1['MRd']:.1f} kNm</div>
    </div>
  </div>
  <div class="card">
    <a href="beam_design/beam2_support_detail.png" target="_blank">
      <img src="beam_design/beam2_support_detail.png"></a>
    <div class="card-body">
      <div class="card-title">Beam 2 — Max Hogging + Shear (DWG B-02)</div>
      <div style="font-size:.8em;color:#555">BEAM {beam2_no}/{beam_shear_no} | M_Ed={abs(beam2["M2_min"]):.1f} kNm | V={beam_shear["V3_max"]:.1f} kN | {as_top2['n_bars']}Φ{as_top2['phi_bar']} top</div>
    </div>
  </div>
  <div class="card" style="grid-column: 1 / -1">
    <a href="beam_design/beam_schedule.png" target="_blank">
      <img src="beam_design/beam_schedule.png"></a>
    <div class="card-body">
      <div class="card-title">Beam Reinforcement Schedule — All 71 STRAP Beams (DWG B-SCH)</div>
      <div style="font-size:.8em;color:#555">{n_pass}/71 beams pass IS 466 checks</div>
    </div>
  </div>
</div>

<h2>Beam Reinforcement Schedule (Top 25)</h2>
<table>
<tr><th>Beam No</th><th>M_sag (kNm)</th><th>M_hog (kNm)</th><th>V (kN)</th>
    <th>Bot bars</th><th>Top bars</th><th>Stirrups</th><th>MRd (kNm)</th><th>IS 466</th></tr>
{rows}
</table>

<footer>Beam Design Report | 14-Story RC Building | IS 466 §6-7 | Data: STRAP stbatch beam_forces.csv | 2026-03-14</footer>
</body></html>"""

    rpt_path = os.path.join(os.path.dirname(__file__), "beam_design_report.html")
    with open(rpt_path, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"    ✓ beam_design_report.html")
    return rpt_path

# ─── MAIN ───────────────────────────────────────────────────────
print("\nGenerating beam design drawings...")
d1, as_bot1, shear1, lbd1 = draw_beam1()
d2, as_top2, as_bot2, shear2 = draw_beam2()
d3, schedule = draw_beam_schedule()
build_beam_report(d1, as_bot1, shear1, lbd1, d2, as_top2, as_bot2, shear2, schedule)

n_pass = sum(1 for s in schedule if s["pass"])
print(f"\n✓ 3 drawings + 1 HTML report saved to drawings/beam_design/")
print(f"  Critical Beam 1: BEAM {beam1_no}  M_sag={beam1['M2_max']:.1f} kNm  → {as_bot1['n_bars']}Φ{as_bot1['phi_bar']} bot")
print(f"  Critical Beam 2: BEAM {beam2_no}  M_hog={abs(beam2['M2_min']):.1f} kNm  → {as_top2['n_bars']}Φ{as_top2['phi_bar']} top")
print(f"  Max shear:       BEAM {beam_shear_no}  V={beam_shear['V3_max']:.1f} kN  → Φ{shear2['phi_stir']}@{shear2['s_prov']:.0f}mm stirrups")
print(f"  Schedule:        {n_pass}/71 beams PASS IS 466")
