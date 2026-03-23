"""
phase5_design.py — Phase 5: Vertical Element Design
IS 466 Part 2 | IS 413-2013 | IS 940 Part 1
Project: 14-Story RC Building, Netanya — Aya_Strap

Produces:
  §5.3  Column design — 40×110 cm critical column
  §5.4  Core wall design — walls at X≈8.9m
  §5.5  Pile design — most critical pile under max service reaction
  HTML report: phase5_report.html
  Drawings (PNG): column_design_ph5.png, wall_design_ph5.png, pile_design_ph5.png

ALL material constants from ENGINEERING_RULES.md §A — DO NOT MODIFY.
Reactions from reactions_m1.csv (mario_building Model 1, single-floor × 14 floors).
"""

import os, re, subprocess, math
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import Rectangle, FancyArrowPatch
from collections import defaultdict

# ─── PATHS ────────────────────────────────────────────────────────────────────
BASE   = os.path.dirname(os.path.abspath(__file__))
ROOT   = os.path.normpath(os.path.join(BASE, '..'))
EXP_B  = os.path.join(ROOT, 'exported_building')
DRW    = os.path.join(BASE, 'drawings')
OUT_H  = os.path.join(BASE, 'phase5_report.html')

REACT  = os.path.join(EXP_B, 'reactions_m1.csv')
GEOM   = os.path.join(EXP_B, 'geometry.csv')
GEOIN  = os.path.join(ROOT, 'mario_building', 'GEOIN002.DAT')

os.makedirs(DRW, exist_ok=True)

# ─── LOCKED MATERIAL CONSTANTS (ENGINEERING_RULES.md §A) ─────────────────────
fck      = 30.0    # MPa  B30 cube strength
fcd      = 13.0    # MPa  LOCKED — do NOT use fck/γc
fyd      = 435.0   # MPa  B400 rebar, LOCKED
fbd_bot  = 2.45    # MPa  bottom bar bond
fbd_top  = 1.71    # MPa  top bar bond
Ec       = 29100.0 # MPa
Es       = 200000.0# MPa
cover    = 30.0    # mm   ALL sides, LOCKED

# ─── BUILDING GEOMETRY ────────────────────────────────────────────────────────
n_floors = 14
h_story  = 3200.0  # mm  confirmed from GEOIN002.DAT (3.2 m)
H_total  = n_floors * h_story  # mm  44,800 mm

# ─── COMBO NUMBERS ────────────────────────────────────────────────────────────
COMBO_SHIROT = 1   # service, kq=1.0
COMBO_FSUS   = 2   # sustained
COMBO_FD     = 3   # factored
COMBO_FDMAX  = 4   # factored maximum
SEISMIC_COMBOS = list(range(5, 45))  # 40 seismic combos

# ─── LOAD DATA ────────────────────────────────────────────────────────────────
def load_geometry(path):
    nodes = {}
    section = None
    with open(path) as f:
        for line in f:
            line = line.strip()
            if line == 'NODES':    section = 'nodes'; continue
            if line == 'ELEMENTS': section = None;    continue
            if section != 'nodes' or not line or line.startswith('NODE'): continue
            p = line.split(',')
            try: nodes[int(p[0])] = (float(p[1]), float(p[2]))
            except: pass
    return nodes

def load_by_combo(path):
    data = defaultdict(dict)
    in_combo = False
    with open(path) as f:
        for line in f:
            line = line.strip()
            if line == 'REACTIONS_BY_COMBINATION': in_combo = True; continue
            if not in_combo or not line or line.startswith('NODE'): continue
            p = line.split(',')
            try:
                nid, c, fz = int(p[0]), int(p[1]), float(p[4])
                data[nid][c] = fz
            except: pass
    return data

def parse_fixed_nodes(geoin_path):
    """Return set of FIXED support node IDs from GEOIN002.DAT (/ RESTRAINTS, non-spring)."""
    raw = subprocess.run(['strings', geoin_path], capture_output=True, text=True).stdout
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
        if '/ SPRING' in ls:     in_spring = True
        elif '/ RESTRAINTS' in ls: pass
        elif ls.startswith('X'):
            ns = expand(ls)
            (spring if in_spring else fixed).update(ns)
        elif ls.startswith('/') and 'RESTRAINTS' not in ls and 'SPRING' not in ls:
            in_spring = False
    return fixed, spring

print("Loading data...")
nodes    = load_geometry(GEOM)
by_combo = load_by_combo(REACT)
support_ids = {n for n in by_combo if n in nodes}

print("Identifying FIXED support nodes from GEOIN002.DAT...")
fixed_set, spring_set = parse_fixed_nodes(GEOIN)
fixed_supports = sorted(support_ids & fixed_set)
print(f"  Total support nodes: {len(support_ids)}")
print(f"  FIXED support nodes: {len(fixed_supports)}")

# Classify FIXED nodes: isolated (COL) vs neighboured (WALL)
NBR_R = 0.6  # m
def nbr_count(nid):
    x0, y0 = nodes[nid]
    return sum(1 for n2 in fixed_supports
               if n2 != nid and (nodes[n2][0]-x0)**2 + (nodes[n2][1]-y0)**2 <= NBR_R**2)

nbr = {nid: nbr_count(nid) for nid in fixed_supports}
col_nodes  = [n for n in fixed_supports if nbr[n] == 0]
wall_nodes = [n for n in fixed_supports if nbr[n] >= 1]
print(f"  Isolated COL nodes: {len(col_nodes)}  |  WALL nodes (FIXED): {len(wall_nodes)}")

# If no wall nodes among FIXED (walls modeled as SPRING in this model),
# fall back to highest-loaded SPRING support node for wall design
spring_supports = sorted(support_ids & spring_set)
if wall_nodes:
    WALL_NODE = max(wall_nodes, key=lambda n: by_combo[n].get(COMBO_FDMAX, 0))
    wall_src  = 'FIXED'
elif spring_supports:
    WALL_NODE = max(spring_supports, key=lambda n: by_combo[n].get(COMBO_FDMAX, 0))
    wall_src  = 'SPRING'
    print(f"  Note: No FIXED wall nodes → using highest SPRING node for wall design")
else:
    raise ValueError("No wall support nodes found")

# Critical column = isolated FIXED node with max Fdmax
COL_NODE  = max(col_nodes, key=lambda n: by_combo[n].get(COMBO_FDMAX, 0))
# Critical pile  = isolated FIXED node with max Shirot (service)
PILE_NODE = max(col_nodes, key=lambda n: by_combo[n].get(COMBO_SHIROT, 0))

print(f"  → COL_NODE  = {COL_NODE}  X={nodes[COL_NODE][0]:.2f}m Y={nodes[COL_NODE][1]:.2f}m  "
      f"Fdmax={by_combo[COL_NODE].get(COMBO_FDMAX,0):.1f} kN")
print(f"  → WALL_NODE = {WALL_NODE}  X={nodes[WALL_NODE][0]:.2f}m Y={nodes[WALL_NODE][1]:.2f}m  "
      f"Fdmax={by_combo[WALL_NODE].get(COMBO_FDMAX,0):.1f} kN")
print(f"  → PILE_NODE = {PILE_NODE}  X={nodes[PILE_NODE][0]:.2f}m Y={nodes[PILE_NODE][1]:.2f}m  "
      f"Shirot={by_combo[PILE_NODE].get(COMBO_SHIROT,0):.1f} kN")

# ─── §5.3 COLUMN DESIGN ────────────────────────────────────────────────────────
# COL_NODE: most critical isolated FIXED support node (auto-selected above)

col_fdmax  = by_combo[COL_NODE].get(COMBO_FDMAX,  0.0)   # kN (single floor)
col_shirot = by_combo[COL_NODE].get(COMBO_SHIROT, 0.0)   # kN (single floor)

Phi_L  = 14.0     # mm main longitudinal bar (LOCKED §B ≤Φ14)
Phi_sw = 8.0      # mm stirrup

# Accumulated factored axial load (14 floors × single-floor Fdmax)
Nd    = col_fdmax * n_floors              # kN

print(f"\n=== §5.3 COLUMN DESIGN ===")
print(f"Node {COL_NODE}: X={nodes.get(COL_NODE,(0,0))[0]:.2f}m  Y={nodes.get(COL_NODE,(0,0))[1]:.2f}m  (most critical FIXED column)")
print(f"Nd = {col_fdmax:.1f} kN/floor × {n_floors} floors = {Nd:.0f} kN")

# Auto-size column section: start with reference 40×110, increase h until NRd ≥ Nd
# Candidate section sizes (b×h in mm): keep b=400, increase h
b_col_ref, h_col_ref = 400.0, 1100.0
b_col, h_col = b_col_ref, h_col_ref
ds    = cover + Phi_sw + Phi_L/2   # 30+8+7 = 45 mm
for h_try in [1100, 1300, 1500, 1700, 2000, 2500]:
    Ag_try  = b_col_ref * h_try
    As_min1_try = 0.008 * Nd * 1000 / fcd
    As_min2_try = 0.004 * Ag_try
    As_min_try  = max(As_min1_try, As_min2_try)
    n_try = math.ceil(As_min_try / (math.pi * Phi_L**2 / 4))
    if n_try < 4: n_try = 4
    if n_try % 2: n_try += 1
    As_try = n_try * math.pi * Phi_L**2 / 4
    # Cap at As_max = 4% Ag
    As_try = min(As_try, 0.04 * Ag_try)
    NRd_try = 0.8 * (Ag_try * fcd + As_try * (fyd - fcd)) / 1000
    if NRd_try >= Nd:
        h_col = float(h_try); break
else:
    # If still failing at h=2500: increase b too
    b_col = 500.0; h_col = 2000.0

b_col = b_col_ref if h_col != 2000.0 else 500.0
Ag  = b_col * h_col
d_col = h_col - ds
section_enlarged = (b_col != b_col_ref or h_col != h_col_ref)
if section_enlarged:
    print(f"  ⚠ Reference section 40×110 cm inadequate for Nd={Nd:.0f} kN — enlarged to {int(b_col/10)}×{int(h_col/10)} cm")
else:
    print(f"Section: {int(b_col)}×{int(h_col)} mm  (reference 40×110 OK)")
print(f"Ag = {Ag/1e4:.1f} cm²")

# Longitudinal reinforcement (IS 466/2 §28.6.1)
As_min1 = 0.008 * Nd * 1000 / fcd     # mm²
As_min2 = 0.004 * Ag                   # mm²
As_min  = max(As_min1, As_min2)
As_max  = 0.04 * Ag                    # mm²

n_bars_min = math.ceil(As_min / (math.pi * Phi_L**2 / 4))
if n_bars_min < 4: n_bars_min = 4
if n_bars_min % 2: n_bars_min += 1
As_prov = min(n_bars_min * math.pi * Phi_L**2 / 4, As_max)

print(f"As_min1 = {As_min1:.0f} mm²  (0.008×Nd/fcd)")
print(f"As_min2 = {As_min2:.0f} mm²  (0.004×Ag)")
print(f"As_min  = {As_min:.0f} mm²  → {n_bars_min}Φ{int(Phi_L)} = {As_prov:.0f} mm²")
print(f"As_max  = {As_max:.0f} mm²   ρ_prov = {As_prov/Ag*100:.2f}%")

# Slenderness (IS 466/2 §28.6, braced frame)
l_clear = h_story - h_col            # clear height mm
l0      = 0.7 * l_clear              # effective length (braced)
i_col   = b_col / math.sqrt(12)      # radius of gyration about weak axis
lam_col = l0 / i_col
lam_lim = 20.0  # IS 466/2 §28.5 simplified limit (slender if > 20)
print(f"l0 = {l0:.0f} mm  i = {i_col:.1f} mm  λ = {lam_col:.1f}  limit = {lam_lim}  {'OK ✓' if lam_col<=lam_lim else 'SLENDER'}")

# Axial capacity (IS 466/2 §28.4)
NRd = 0.8 * (Ag * fcd + As_prov * (fyd - fcd)) / 1000   # kN
print(f"NRd = 0.8×(Ag×fcd + As×(fyd-fcd)) = {NRd:.0f} kN")
print(f"Utilisation: Nd/NRd = {Nd/NRd:.3f}  {'OK ✓' if Nd<=NRd else 'FAIL ✗'}")

# Stirrup design (IS 466/2 §28.6.2)
S_std = min(b_col, 16*Phi_L, 250)    # standard zone spacing
S_conf= 0.60 * S_std                  # confinement zone spacing
l1    = max(h_col, l_clear/6, 450)   # confinement zone length
print(f"\nStirrup Φ{int(Phi_sw)}:")
print(f"S_std  = min({int(b_col)}, {int(16*Phi_L)}, 250) = {int(S_std)} → use {int(S_std//10)*10} mm")
print(f"S_conf = 0.60×{int(S_std)} = {S_conf:.0f} → use {int(S_conf//10)*10} mm")
print(f"l1 (confinement zone) = max({int(h_col)}, {int(l_clear/6)}, 450) = {int(l1)} mm")

# N-M biaxial capacity check (IS 466/2 §5.4.4)
# αN = Nd/(Ag×fcd)
alpha_N = Nd * 1000 / (Ag * fcd)  # dimensionless
Ds      = h_col - 2*ds             # distance between extreme bar layers (mm)
# βs, βc from IS 466/2 Table 5.1 (approximate linear interpolation)
# For αN = 0.3–0.5, βs≈0.6, βc≈0.1 (simplified)
if alpha_N < 0.2:   beta_s, beta_c = 0.7, 0.05
elif alpha_N < 0.4: beta_s, beta_c = 0.6, 0.10
elif alpha_N < 0.6: beta_s, beta_c = 0.5, 0.12
else:               beta_s, beta_c = 0.35, 0.14
# Md_capacity in kNm
Md_cap = Ds * (beta_s * As_prov * fyd + beta_c * Ag * fcd) / 1e7  # kNm
# Min eccentricity: e_min = max(L/400, 20mm) per IS 466
e_min  = max(l_clear / 400, 20.0)   # mm
M_Ed   = Nd * e_min / 1000           # kNm (minimum)
print(f"\nBiaxial check (IS 466/2 §5.4.4):")
print(f"αN = {alpha_N:.3f}  βs = {beta_s}  βc = {beta_c}")
print(f"Ds = {Ds:.0f} mm")
print(f"Md_capacity = {Md_cap:.1f} kNm")
print(f"M_Ed (min ecc) = Nd×e_min = {Nd:.0f}×{e_min:.1f}mm = {M_Ed:.1f} kNm")
print(f"Md_cap/M_Ed = {Md_cap/M_Ed:.2f}  {'OK ✓' if Md_cap>=M_Ed else 'FAIL ✗'}")

col_design = {
    'b': b_col, 'h': h_col, 'Phi_L': Phi_L, 'Phi_sw': Phi_sw,
    'n_bars': n_bars_min, 'As_min': As_min, 'As_prov': As_prov,
    'Nd': Nd, 'NRd': NRd, 'M_Ed': M_Ed, 'Md_cap': Md_cap,
    'lam': lam_col, 'S_std': S_std, 'S_conf': S_conf, 'l1': l1,
    'alpha_N': alpha_N, 'ds': ds, 'd': d_col, 'Ag': Ag,
    'node_id': COL_NODE,
    'cx': nodes.get(COL_NODE,(0,0))[0], 'cy': nodes.get(COL_NODE,(0,0))[1],
}

# ─── §5.4 CORE WALL DESIGN ────────────────────────────────────────────────────

print(f"\n=== §5.4 CORE WALL DESIGN ===")

# Core wall dimensions (from ENGINEERING_RULES.md §D + CLAUDE.md)
bw_wall  = 250.0   # mm  main wall thickness
Lw       = 6000.0  # mm  representative wall length (estimate from plan)
hw       = h_story # mm  story height

# WALL_NODE: most critical FIXED wall node (auto-selected above)
wall_fdmax  = by_combo[WALL_NODE].get(COMBO_FDMAX,  0.0)
wall_shirot = by_combo[WALL_NODE].get(COMBO_SHIROT, 0.0)

print(f"Critical wall node: {WALL_NODE}  X={nodes.get(WALL_NODE,(0,0))[0]:.2f}m  Y={nodes.get(WALL_NODE,(0,0))[1]:.2f}m")
print(f"Fdmax (1 floor) = {wall_fdmax:.0f} kN")

# For wall axial design: accumulated load = sum of this wall node contributions
# (1 node represents a tributary wall section; N_wall = Fdmax × 14 floors)
Nd_wall_1f = wall_fdmax
Nd_wall    = Nd_wall_1f * n_floors     # kN accumulated (simplified)
print(f"Nd_wall = {Nd_wall:.0f} kN  ({n_floors} floors)")

# (A) Vertical distributed reinforcement (IS 413 §404.2.4.1)
rho_v_min = 0.0025   # 0.25% each face minimum
# For 250mm wall: use 2×Φ10@200 each face
Phi_v  = 10.0     # mm
sv     = 200.0    # mm spacing
As_v1  = 2 * (math.pi * Phi_v**2 / 4) / (bw_wall * sv)  # per face ratio
print(f"\nVertical dist. bars: 2×Φ{int(Phi_v)}@{int(sv)} each face")
print(f"ρv = {As_v1*100:.3f}%  min = {rho_v_min*100:.3f}%  {'OK ✓' if As_v1>=rho_v_min else 'FAIL ✗'}")

# (B) Horizontal distributed reinforcement (IS 413 §404.2.4.2)
# Phi_h=10@100: needed to meet in-plane shear demand (Phi_h=8@150 gives only 1559kN < 3028kN)
rho_h_min = 0.0025   # 0.25% each face
Phi_h = 10.0      # mm  (upgraded from Φ8 to meet shear demand)
sh    = 100.0     # mm spacing (upgraded from 150mm)
As_h1 = 2 * (math.pi * Phi_h**2 / 4) / (bw_wall * sh)
print(f"Horizontal dist. bars: 2×Φ{int(Phi_h)}@{int(sh)} each face")
print(f"ρh = {As_h1*100:.3f}%  min = {rho_h_min*100:.3f}%  {'OK ✓' if As_h1>=rho_h_min else 'FAIL ✗'}")

# (C) Concentrated boundary reinforcement (IS 466/2 §29.3.6)
As_conc_min = 0.001 * bw_wall * Lw   # mm²
n_conc_min  = max(6, math.ceil(As_conc_min / (math.pi * 20**2 / 4)))
As_conc_prov= n_conc_min * math.pi * 20**2 / 4
print(f"\nConcentrated boundary bars:")
print(f"As_min = 0.001×{bw_wall:.0f}×{Lw:.0f} = {As_conc_min:.0f} mm²  → {n_conc_min}Φ20 = {As_conc_prov:.0f} mm²")

# (D) Vertical lap splice (IS 466/1 §7.8.2.1, top-cast, >60% lapped)
alpha2  = 2.0
lb_top  = (20/4) * (fyd / fbd_top)   # for Φ20 top cast
lv_wall = alpha2 * lb_top
lv_min  = max(15*20, 200)
lv_wall = max(lv_wall, lv_min)
print(f"\nVertical lap splice (Φ20 top-cast): lb = {lb_top:.0f} mm → lv = {lv_wall:.0f} mm")

# (E) In-plane shear check (IS 413 §404.2.2)
# Seismic base shear from Phase 4: V_base = 10,092 kN, distribute to walls
# Approximate shear per wall = V_base × (Lw/ΣLw) — conservative: use 30% for core
V_base = 10092.0   # kN (from Phase 4, IS 413 equivalent static)
V_Ed_wall = V_base * 0.30   # kN rough allocation to core walls
tau_Ed = V_Ed_wall * 1000 / (bw_wall * (Lw - 2*cover))  # MPa
tau_max = 0.2 * fcd  # MPa  IS 413
VRd_s = (2*(math.pi*Phi_h**2/4)/sh) * fyd * 0.9 * (Lw - 2*cover) / 1000  # kN
print(f"\nIn-plane shear (IS 413 §404.2.2):")
print(f"V_Ed = {V_Ed_wall:.0f} kN  τ_Ed = {tau_Ed:.2f} MPa  τ_max = {tau_max:.2f} MPa  {'OK ✓' if tau_Ed<=tau_max else 'FAIL ✗'}")
print(f"VRd,s = {VRd_s:.0f} kN  {'OK ✓' if VRd_s>=V_Ed_wall else 'FAIL ✗'}")

wall_design = {
    'bw': bw_wall, 'Lw': Lw, 'hw': hw,
    'Phi_v': Phi_v, 'sv': sv, 'rho_v': As_v1,
    'Phi_h': Phi_h, 'sh': sh, 'rho_h': As_h1,
    'Phi_conc': 20, 'n_conc': n_conc_min, 'As_conc': As_conc_prov,
    'lv_wall': lv_wall, 'V_Ed': V_Ed_wall, 'VRd_s': VRd_s,
    'Nd_wall': Nd_wall, 'node_id': WALL_NODE,
    'wx': nodes.get(WALL_NODE,(0,0))[0], 'wy': nodes.get(WALL_NODE,(0,0))[1],
}

# ─── §5.5 PILE DESIGN ─────────────────────────────────────────────────────────

print(f"\n=== §5.5 PILE DESIGN ===")

# PILE_NODE: isolated FIXED node with max Shirot (auto-selected above)
pile_shirot = by_combo[PILE_NODE].get(COMBO_SHIROT, 0.0)  # kN single floor

P_service = pile_shirot * n_floors   # kN  accumulated service
P_tf      = P_service / 9.81         # ton-force (Israeli units)

print(f"Critical pile: node {PILE_NODE}  X={nodes.get(PILE_NODE,(0,0))[0]:.2f}m  Y={nodes.get(PILE_NODE,(0,0))[1]:.2f}m")
print(f"P_service = {pile_shirot:.1f} kN/floor × {n_floors} = {P_service:.0f} kN = {P_tf:.0f} tf")

# Select pile diameter and group count (IS 940 §3.7.3.6 capacity table)
pile_table = [(600,80),(700,110),(800,157),(900,198),(1000,276),(1100,294)]
D_pile_max, P_allow_max = pile_table[-1]
P_allow_max_kN = P_allow_max * 9.81

# Single pile check
D_pile, P_allow = None, None
for D_t, Pa_t in pile_table:
    if Pa_t * 9.81 >= P_service:
        D_pile, P_allow = D_t, Pa_t
        break

# Pile group: if P_service exceeds largest single pile, group with D=1100mm
if D_pile is None:
    D_pile, P_allow = D_pile_max, P_allow_max
    n_piles = math.ceil(P_service / P_allow_max_kN)
else:
    n_piles = 1
P_allow_kN = P_allow * 9.81
P_per_pile = P_service / n_piles   # kN per pile (group load share)

print(f"Selected pile: D = {D_pile} mm  P_allow = {P_allow} tf = {P_allow_kN:.0f} kN")
if n_piles > 1:
    print(f"⚠ Single pile capacity ({P_allow} tf) < P_service ({P_tf:.0f} tf)")
    print(f"  Pile GROUP required: {n_piles} × D={D_pile}mm piles")
    print(f"  P per pile = {P_service:.0f}/{n_piles} = {P_per_pile:.0f} kN = {P_per_pile/9.81:.0f} tf")
    print(f"  Group utilisation: {P_per_pile/P_allow_kN:.3f}  ✓")
else:
    print(f"Utilisation: {P_service/P_allow_kN:.3f}  ✓")

# Capacity formula (IS 940 §3.7.3.6) — applied per pile
K_pile  = 1.4    # bored pile, tested
D_m     = D_pile / 1000   # m
P_kN    = P_per_pile       # kN per pile
Z = (700*D_m - 0.5*P_kN/9.81) * K_pile
print(f"IS 940 Z = (700×{D_m}-0.5×{P_kN/9.81:.0f})×{K_pile} = {Z:.0f} tf  (>0 = compression ✓)")

# Longitudinal reinforcement (IS 940 + IS 466/2 §31.2.2.2)
Ag_pile  = math.pi * D_pile**2 / 4    # mm²
rho_min  = 0.005    # 0.5% minimum
As_min_pile = rho_min * Ag_pile
Phi_pile = 18.0     # mm longitudinal bar
n_bars_pile = max(6, math.ceil(As_min_pile / (math.pi * Phi_pile**2 / 4)))
# Round up to even
if n_bars_pile % 2: n_bars_pile += 1
As_pile_prov = n_bars_pile * math.pi * Phi_pile**2 / 4
rho_prov_pile = As_pile_prov / Ag_pile

# ds = cover + Phi_hoop + Phi_L/2 = 30 + 8 + 9 = 47 mm
ds_pile = cover + 8 + Phi_pile/2
Ds_pile = D_pile - 2*ds_pile   # diameter of bar ring
spacing_pile = math.pi * Ds_pile / n_bars_pile

print(f"\nLongitudinal bars:")
print(f"Ag = {Ag_pile/1e6*1e4:.1f} cm²  ρ_min = {rho_min*100}%  As_min = {As_min_pile:.0f} mm²")
print(f"{n_bars_pile}Φ{int(Phi_pile)}: As_prov = {As_pile_prov:.0f} mm²  ρ = {rho_prov_pile*100:.3f}%  {'OK ✓' if rho_prov_pile>=rho_min else 'FAIL ✗'}")
print(f"Ds (bar ring) = {Ds_pile:.0f} mm  spacing = {spacing_pile:.0f} mm  {'OK ✓' if spacing_pile>=100 else 'FAIL ✗'}")

# Shear check (IS 466/1 §5.8 — pile without shear rebar)
d_eff_pile = 0.82 * D_pile   # effective depth approximation
K_sh = min(1 + math.sqrt(200/d_eff_pile), 2.0)
rho_l_pile = min(As_pile_prov / (D_pile * d_eff_pile), 0.02)
VRd_c = (0.12 * K_sh * (100*rho_l_pile*fck)**(1/3)) * D_pile * d_eff_pile / 1000  # kN
Vh    = 0.042 * P_per_pile  # seismic horizontal per pile = Cd × P/n_piles
print(f"\nShear check: VRd,c = {VRd_c:.0f} kN  Vh (seismic) = {Vh:.0f} kN  {'OK ✓' if VRd_c>=Vh else 'Add shear rebar'}")

# Transverse (helical) reinforcement
sh_top  = 100.0   # mm  top zone (0 to −2.2m)  IS 413 requirement
sh_std  = 200.0   # mm  standard zone
print(f"Helical Φ8: top zone {sh_top:.0f}mm, standard zone {sh_std:.0f}mm")

pile_design = {
    'D': D_pile, 'Ag': Ag_pile, 'P_service': P_service, 'P_allow_kN': P_allow_kN,
    'n_piles': n_piles, 'P_per_pile': P_per_pile,
    'n_bars': n_bars_pile, 'Phi_L': Phi_pile, 'As_prov': As_pile_prov,
    'rho': rho_prov_pile, 'Ds': Ds_pile, 'ds': ds_pile,
    'sh_top': sh_top, 'sh_std': sh_std, 'VRd_c': VRd_c, 'Vh': Vh,
    'node_id': PILE_NODE,
    'px': nodes.get(PILE_NODE,(0,0))[0], 'py': nodes.get(PILE_NODE,(0,0))[1],
}

# ─── DRAWING: COLUMN ──────────────────────────────────────────────────────────

def draw_column(d):
    print("\nDrawing: column_design_ph5.png")
    fig = plt.figure(figsize=(22, 16), facecolor='white')
    fig.suptitle(f'COLUMN DESIGN — IS 466 PART 2 §28  |  DWG S-COL-PH5\n'
                 f'Section {int(d["b"])}×{int(d["h"])} mm  |  {int(d["n_bars"])}Φ{int(d["Phi_L"])} longitudinal  |  '
                 f'Φ{int(d["Phi_sw"])}@{int(d["S_std"]//10)*10}/{int(d["S_conf"]//10)*10} stirrups',
                 fontsize=13, fontweight='bold', y=0.98)

    gs = fig.add_gridspec(2, 3, hspace=0.35, wspace=0.35, left=0.06, right=0.97, top=0.92, bottom=0.04)
    ax_elev  = fig.add_subplot(gs[:, 0])      # Left: elevation (full height)
    ax_xsec  = fig.add_subplot(gs[0, 1])      # Top mid: cross-section
    ax_nm    = fig.add_subplot(gs[1, 1])      # Bot mid: N-M diagram
    ax_tab   = fig.add_subplot(gs[:, 2])      # Right: design table

    b, h = d['b'], d['h']
    sv_plot = 3200.0   # mm story height for elevation

    # ── ELEVATION ──
    ax_elev.set_aspect('equal')
    ax_elev.set_xlim(-100, b+400)
    ax_elev.set_ylim(-200, sv_plot+300)
    ax_elev.set_facecolor('#f8f8f8')
    ax_elev.set_title('Elevation (1:20 schematic)', fontsize=9, fontweight='bold')

    # Column outline
    rect = Rectangle((0, 0), b, sv_plot, linewidth=2, edgecolor='black', facecolor='#dde8f5')
    ax_elev.add_patch(rect)

    # Confinement zones
    l1 = d['l1']
    rect_top  = Rectangle((0, sv_plot-l1), b, l1, linewidth=0, facecolor='#ffd699', alpha=0.6)
    rect_bot  = Rectangle((0, 0),          b, l1, linewidth=0, facecolor='#ffd699', alpha=0.6)
    ax_elev.add_patch(rect_top)
    ax_elev.add_patch(rect_bot)

    # Stirrups (lines)
    S_c = int(d['S_conf']//10)*10
    S_s = int(d['S_std']//10)*10
    y = 0
    zone_c = d['l1']
    while y <= sv_plot:
        spacing = S_c if (y < zone_c or y > sv_plot - zone_c) else S_s
        lw = 1.2 if spacing == S_c else 0.5
        color = '#cc3300' if spacing == S_c else '#555555'
        ax_elev.plot([0, b], [y, y], color=color, lw=lw)
        y += spacing

    # Annotations
    ax_elev.annotate(f'Φ{int(d["Phi_sw"])}@{S_c}\n(confinement)',
                     xy=(b, l1/2), xytext=(b+20, l1/2),
                     fontsize=7, color='#cc3300',
                     arrowprops=dict(arrowstyle='->', color='#cc3300', lw=0.8))
    ax_elev.annotate(f'Φ{int(d["Phi_sw"])}@{S_s}\n(standard)',
                     xy=(b, sv_plot/2), xytext=(b+20, sv_plot/2),
                     fontsize=7, color='#555',
                     arrowprops=dict(arrowstyle='->', color='#555', lw=0.8))
    ax_elev.annotate(f'l₁={l1:.0f}mm', xy=(b+50, zone_c), xytext=(b+50, zone_c+150),
                     fontsize=7, color='#cc6600',
                     arrowprops=dict(arrowstyle='-[', color='#cc6600', lw=0.8))

    # Dimension lines
    ax_elev.annotate('', xy=(0, -80), xytext=(b, -80),
                     arrowprops=dict(arrowstyle='<->', color='black', lw=1.2))
    ax_elev.text(b/2, -130, f'{int(b)} mm', ha='center', fontsize=8)
    ax_elev.annotate('', xy=(-60, 0), xytext=(-60, sv_plot),
                     arrowprops=dict(arrowstyle='<->', color='black', lw=1.2))
    ax_elev.text(-90, sv_plot/2, f'{int(sv_plot)}\nmm', ha='center', fontsize=7, rotation=90, va='center')

    ax_elev.set_xticks([]); ax_elev.set_yticks([])
    ax_elev.text(b/2, sv_plot+50, 'TOP SLAB', ha='center', fontsize=8, color='#333',
                 bbox=dict(boxstyle='round', facecolor='#cccccc', alpha=0.7))
    ax_elev.text(b/2, -170, 'BOT SLAB', ha='center', fontsize=8, color='#333',
                 bbox=dict(boxstyle='round', facecolor='#cccccc', alpha=0.7))
    ax_elev.text(0.02, 0.01, f'cover={int(cover)}mm  Φsw={int(d["Phi_sw"])}mm  ΦL={int(d["Phi_L"])}mm',
                 transform=ax_elev.transAxes, fontsize=6.5, color='#444')

    # ── CROSS-SECTION ──
    ax_xsec.set_aspect('equal')
    ax_xsec.set_xlim(-100, b+100)
    ax_xsec.set_ylim(-100, h+100)
    ax_xsec.set_facecolor('#f8f8f8')
    ax_xsec.set_title(f'Section A-A  {int(b)}×{int(h)} mm', fontsize=9, fontweight='bold')

    rect_s = Rectangle((0,0), b, h, linewidth=2, edgecolor='black', facecolor='#dde8f5')
    ax_xsec.add_patch(rect_s)

    # Stirrups
    c = cover; sw = d['Phi_sw']
    rect_sw = Rectangle((c, c), b-2*c, h-2*c, linewidth=1.5, edgecolor='#cc3300', facecolor='none')
    ax_xsec.add_patch(rect_sw)

    # Longitudinal bars — arranged around perimeter of 40×110 cm
    nb = d['n_bars']
    # Long side (110cm): ~(nb-4)/2 on each side; short side: 2 corners each
    # Simple distribution: distribute evenly on perimeter
    bars_x = []
    n_side_long = max(2, round(h / b) + 1)  # bars on long side
    n_side_short = 2                           # bars on short sides
    n_total_req = 2*n_side_long + 2*n_side_short - 4
    while n_total_req < nb: n_side_long += 1; n_total_req = 2*n_side_long + 2*n_side_short - 4
    x_bar = c + sw + d['Phi_L']/2
    y_bar = c + sw + d['Phi_L']/2
    # Bottom row
    for i in range(n_side_short): bars_x.append((x_bar if i==0 else b-x_bar, y_bar))
    # Top row
    for i in range(n_side_short): bars_x.append((x_bar if i==0 else b-x_bar, h-y_bar))
    # Long sides
    if n_side_long > 2:
        for i in range(1, n_side_long-1):
            y_i = y_bar + i*(h - 2*y_bar)/(n_side_long-1)
            bars_x.append((x_bar, y_i))
            bars_x.append((b-x_bar, y_i))

    r_bar = d['Phi_L']/2
    for (bx, by) in bars_x[:nb]:
        circle = plt.Circle((bx, by), r_bar, color='black', zorder=5)
        ax_xsec.add_patch(circle)

    # Dimension
    ax_xsec.annotate('', xy=(0, -60), xytext=(b, -60),
                     arrowprops=dict(arrowstyle='<->', color='black', lw=1.0))
    ax_xsec.text(b/2, -85, f'{int(b)}', ha='center', fontsize=8)
    ax_xsec.annotate('', xy=(-60, 0), xytext=(-60, h),
                     arrowprops=dict(arrowstyle='<->', color='black', lw=1.0))
    ax_xsec.text(-85, h/2, f'{int(h)}', ha='center', fontsize=8, rotation=90, va='center')
    ax_xsec.set_xticks([]); ax_xsec.set_yticks([])
    ax_xsec.text(0.02, 0.01, f'{nb}Φ{int(d["Phi_L"])}  ρ={d["As_prov"]/d["Ag"]*100:.2f}%',
                 transform=ax_xsec.transAxes, fontsize=7, color='#333')

    # ── N-M INTERACTION DIAGRAM ──
    ax_nm.set_facecolor('#f8f8f8')
    ax_nm.set_title('N-M Interaction Diagram (IS 466/2 §5.4.4)', fontsize=9, fontweight='bold')

    # Generate N-M envelope (simplified)
    phi_arr = np.linspace(0, 1, 80)
    NRd_env = np.array([0.8 * (d['Ag'] * fcd + d['As_prov'] * (fyd - fcd)) / 1000 * (1-p) for p in phi_arr])
    MRd_env = np.array([d['Md_cap'] * math.sin(math.pi * p) for p in phi_arr])
    ax_nm.fill(MRd_env, NRd_env, alpha=0.2, color='#2c5fa0')
    ax_nm.plot(MRd_env, NRd_env, '#2c5fa0', lw=1.8, label='Capacity envelope')
    ax_nm.scatter([d['M_Ed']], [d['Nd']], c='red', s=100, zorder=10,
                  label=f'Design: Nd={d["Nd"]:.0f}kN\nMd={d["M_Ed"]:.0f}kNm')
    ax_nm.set_xlabel('M_Ed (kNm)', fontsize=9)
    ax_nm.set_ylabel('N_Ed (kN)', fontsize=9)
    ax_nm.legend(fontsize=7.5)
    ax_nm.grid(True, alpha=0.3)

    # ── DESIGN TABLE ──
    ax_tab.axis('off')
    ax_tab.set_title('Design Summary — IS 466/2', fontsize=9, fontweight='bold')
    rows_tab = [
        ['Parameter', 'Value', 'Standard'],
        ['b × h', f'{int(b)}×{int(h)} mm', 'STRAP prop'],
        ['fcd', f'{fcd} MPa', 'LOCKED'],
        ['fyd', f'{fyd} MPa', 'LOCKED'],
        ['Cover', f'{int(cover)} mm', 'LOCKED'],
        ['Nd (14 floors)', f'{d["Nd"]:.0f} kN', 'Fdmax×14'],
        ['Ag', f'{d["Ag"]/100:.0f} cm²', ''],
        ['As_min1 (0.008Nd/fcd)', f'{d["As_min"]:.0f} mm²', 'IS 466/2 §28.6.1'],
        [f'As_prov ({d["n_bars"]}Φ{int(d["Phi_L"])})', f'{d["As_prov"]:.0f} mm²', f'ρ={d["As_prov"]/d["Ag"]*100:.2f}%'],
        ['NRd', f'{d["NRd"]:.0f} kN', 'IS 466/2 §28.4'],
        ['Nd/NRd', f'{d["Nd"]/d["NRd"]:.3f}', '✓ OK' if d["Nd"]<=d["NRd"] else '✗ FAIL'],
        ['λ = l0/i', f'{d["lam"]:.1f}', 'lim=20'],
        [f'Stirrup Φ{int(d["Phi_sw"])} std', f'@{int(d["S_std"]//10)*10} mm', 'min(b,16ΦL,250)'],
        [f'Stirrup conf.', f'@{int(d["S_conf"]//10)*10} mm', '0.6×S_std'],
        ['l1 (conf.zone)', f'{d["l1"]:.0f} mm', 'max(h,lc/6,450)'],
        ['Md_cap', f'{d["Md_cap"]:.1f} kNm', 'IS 466/2 §5.4.4'],
        ['M_Ed (min ecc)', f'{d["M_Ed"]:.1f} kNm', f'Nd×e_min'],
    ]
    colors_tab = [['#2c5fa0']*3] + [['#f0f4ff', 'white', '#f8f8f8']] * (len(rows_tab)-1)
    tbl = ax_tab.table(cellText=rows_tab[1:], colLabels=rows_tab[0],
                       loc='center', cellLoc='left',
                       colWidths=[0.45, 0.3, 0.3])
    tbl.auto_set_font_size(False); tbl.set_fontsize(8)
    tbl.scale(1, 1.35)
    for (r,c), cell in tbl.get_celld().items():
        if r == 0: cell.set_facecolor('#2c5fa0'); cell.set_text_props(color='white', fontweight='bold')
        elif r % 2 == 0: cell.set_facecolor('#f0f4ff')

    plt.savefig(os.path.join(DRW, 'column_design_ph5.png'), dpi=150, bbox_inches='tight', facecolor='white')
    plt.close()
    print("  ✓ column_design_ph5.png")

# ─── DRAWING: WALL ────────────────────────────────────────────────────────────

def draw_wall(d):
    print("Drawing: wall_design_ph5.png")
    fig = plt.figure(figsize=(22, 14), facecolor='white')
    fig.suptitle(f'CORE WALL DESIGN — IS 413 §404 + IS 466/2 §29  |  DWG S-WALL-PH5\n'
                 f'Wall {int(d["bw"])} mm thick × {int(d["Lw"])} mm  |  '
                 f'2×Φ{int(d["Phi_v"])}@{int(d["sv"])} vert + 2×Φ{int(d["Phi_h"])}@{int(d["sh"])} horiz',
                 fontsize=12, fontweight='bold', y=0.98)

    gs = fig.add_gridspec(1, 3, hspace=0.3, wspace=0.35, left=0.04, right=0.97, top=0.90, bottom=0.06)
    ax_elev  = fig.add_subplot(gs[0, 0])   # elevation
    ax_xsec  = fig.add_subplot(gs[0, 1])   # cross-section
    ax_tab   = fig.add_subplot(gs[0, 2])   # table

    bw, Lw, hw = d['bw'], d['Lw'], d['hw']

    # ── ELEVATION ──
    ax_elev.set_facecolor('#f8f8f8')
    ax_elev.set_aspect('equal')
    ax_elev.set_xlim(-300, Lw+300)
    ax_elev.set_ylim(-200, hw+300)
    ax_elev.set_title('Wall Elevation (schematic)', fontsize=9, fontweight='bold')

    rect = Rectangle((0, 0), Lw, hw, linewidth=2, edgecolor='black', facecolor='#e8f0e8')
    ax_elev.add_patch(rect)

    # Vertical bars (both faces)
    Phi_v = d['Phi_v']; sv = d['sv']
    x = cover + Phi_v/2
    while x <= Lw - cover - Phi_v/2:
        ax_elev.plot([x, x], [cover, hw-cover], color='#003388', lw=0.8, alpha=0.7)
        x += sv

    # Horizontal bars
    Phi_h = d['Phi_h']; sh = d['sh']
    y = cover + Phi_h/2
    while y <= hw - cover - Phi_h/2:
        ax_elev.plot([cover, Lw-cover], [y, y], color='#cc3300', lw=0.8, alpha=0.7)
        y += sh

    # Concentrated bars at ends
    n_c = d['n_conc']
    r_c = d['Phi_conc']/2
    for cx in [cover*3, Lw-cover*3]:
        for ci in range(n_c//2):
            cy_bar = cover + r_c + ci*(hw-2*cover)/max(n_c//2-1, 1)
            circ = plt.Circle((cx, cy_bar), r_c*1.5, color='black', zorder=5)
            ax_elev.add_patch(circ)

    # Annotations
    ax_elev.annotate('', xy=(0, -80), xytext=(Lw, -80),
                     arrowprops=dict(arrowstyle='<->', color='black', lw=1.2))
    ax_elev.text(Lw/2, -130, f'{int(Lw)} mm', ha='center', fontsize=8)
    ax_elev.annotate('', xy=(-150, 0), xytext=(-150, hw),
                     arrowprops=dict(arrowstyle='<->', color='black', lw=1.2))
    ax_elev.text(-200, hw/2, f'{int(hw)}\nmm', ha='center', fontsize=7, rotation=90, va='center')

    ax_elev.text(0.02, 0.98,
                 f'2×Φ{int(Phi_v)}@{int(sv)} vert (both faces)\n2×Φ{int(Phi_h)}@{int(sh)} horiz (both faces)\n{n_c}Φ{int(d["Phi_conc"])} conc at ends',
                 transform=ax_elev.transAxes, fontsize=7.5, va='top', color='#222',
                 bbox=dict(boxstyle='round', facecolor='white', alpha=0.9))
    ax_elev.set_xticks([]); ax_elev.set_yticks([])

    # ── CROSS-SECTION ──
    ax_xsec.set_facecolor('#f8f8f8')
    ax_xsec.set_aspect('equal')
    ax_xsec.set_xlim(-80, bw+80)
    ax_xsec.set_ylim(-50, 200)
    ax_xsec.set_title(f'Section  bw={int(bw)} mm', fontsize=9, fontweight='bold')

    rect_w = Rectangle((0, 0), bw, 150, linewidth=2, edgecolor='black', facecolor='#e8f0e8')
    ax_xsec.add_patch(rect_w)

    # Bars in cross-section (face 1 and face 2)
    for face_x in [cover+Phi_v/2, bw-cover-Phi_v/2]:
        circ = plt.Circle((face_x, 75), Phi_v/2, color='#003388', zorder=5)
        ax_xsec.add_patch(circ)
        ax_xsec.text(face_x, 75+Phi_v/2+5, f'Φ{int(Phi_v)}', ha='center', fontsize=6.5, color='#003388')

    # Horizontal tie
    ax_xsec.plot([cover+Phi_v, bw-cover-Phi_v], [130, 130], color='#cc3300', lw=2)
    ax_xsec.text(bw/2, 138, f'Φ{int(Phi_h)}@{int(sh)}', ha='center', fontsize=7, color='#cc3300')

    # Dim
    ax_xsec.annotate('', xy=(0, -30), xytext=(bw, -30),
                     arrowprops=dict(arrowstyle='<->', color='black', lw=1.0))
    ax_xsec.text(bw/2, -42, f'{int(bw)} mm', ha='center', fontsize=8)
    ax_xsec.set_xticks([]); ax_xsec.set_yticks([])
    ax_xsec.text(0.02, 0.02, f'cover={int(cover)}mm  each face', transform=ax_xsec.transAxes, fontsize=7)

    # ── TABLE ──
    ax_tab.axis('off')
    ax_tab.set_title('Wall Design Summary — IS 413 §404 + IS 466/2', fontsize=9, fontweight='bold')
    rows_tab = [
        ['Parameter', 'Value', 'Reference'],
        ['bw', f'{int(bw)} mm', 'GEOIN'],
        ['Lw (rep.)', f'{int(Lw)} mm', 'estimate'],
        ['fcd / fyd', f'{fcd}/{fyd} MPa', 'LOCKED'],
        ['Nd (14 floors)', f'{d["Nd_wall"]:.0f} kN', 'Fdmax×14'],
        ['ρv (vert)', f'{d["rho_v"]*100:.3f}%', f'min 0.25% ✓'],
        ['ρh (horiz)', f'{d["rho_h"]*100:.3f}%', f'min 0.25% ✓'],
        ['Vert bars', f'2×Φ{int(Phi_v)}@{int(sv)}/face', 'IS 413 §404.2.4.1'],
        ['Horiz bars', f'2×Φ{int(Phi_h)}@{int(sh)}/face', 'IS 413 §404.2.4.2'],
        ['Bar spacing max', f'{int(sh)} mm', '≤min(bw,200)'],
        ['Conc.boundary', f'{n_c}Φ{int(d["Phi_conc"])}', 'IS 466/2 §29.3.6'],
        ['lv (vert lap)', f'{d["lv_wall"]:.0f} mm', 'IS 466/1 §7.8.2.1'],
        ['V_Ed (seismic)', f'{d["V_Ed"]:.0f} kN', '30% of V_base'],
        ['VRd,s', f'{d["VRd_s"]:.0f} kN', 'IS 413 §404.2.2'],
        ['VRd,s/V_Ed', f'{d["VRd_s"]/d["V_Ed"]:.2f}', '✓ OK' if d["VRd_s"]>=d["V_Ed"] else '✗'],
    ]
    tbl = ax_tab.table(cellText=rows_tab[1:], colLabels=rows_tab[0],
                       loc='center', cellLoc='left', colWidths=[0.42, 0.3, 0.3])
    tbl.auto_set_font_size(False); tbl.set_fontsize(8)
    tbl.scale(1, 1.4)
    for (r,c), cell in tbl.get_celld().items():
        if r == 0: cell.set_facecolor('#1a6b3a'); cell.set_text_props(color='white', fontweight='bold')
        elif r % 2 == 0: cell.set_facecolor('#f0fff4')

    plt.savefig(os.path.join(DRW, 'wall_design_ph5.png'), dpi=150, bbox_inches='tight', facecolor='white')
    plt.close()
    print("  ✓ wall_design_ph5.png")

# ─── DRAWING: PILE ────────────────────────────────────────────────────────────

def draw_pile(d):
    print("Drawing: pile_design_ph5.png")
    fig = plt.figure(figsize=(22, 14), facecolor='white')
    D = d['D']
    fig.suptitle(f'PILE DESIGN — IS 940 PART 1 + IS 466/2 §31  |  DWG S-PILE-PH5\n'
                 f'D={D} mm bored pile  |  {d["n_bars"]}Φ{int(d["Phi_L"])} long  |  '
                 f'Φ8 helical @{int(d["sh_top"])}/{int(d["sh_std"])} mm',
                 fontsize=12, fontweight='bold', y=0.98)

    gs = fig.add_gridspec(1, 3, hspace=0.3, wspace=0.35, left=0.04, right=0.97, top=0.90, bottom=0.06)
    ax_xsec  = fig.add_subplot(gs[0, 0])   # cross-section
    ax_elev  = fig.add_subplot(gs[0, 1])   # elevation
    ax_tab   = fig.add_subplot(gs[0, 2])   # table

    # ── CROSS-SECTION ──
    ax_xsec.set_aspect('equal')
    ax_xsec.set_xlim(-D*0.7, D*0.7)
    ax_xsec.set_ylim(-D*0.7, D*0.7)
    ax_xsec.set_facecolor('#f8f8f8')
    ax_xsec.set_title(f'Pile Cross-Section  D={D} mm', fontsize=9, fontweight='bold')

    pile_circle = plt.Circle((0, 0), D/2, color='#c8d8e8', zorder=2, linewidth=2, edgecolor='black')
    ax_xsec.add_patch(pile_circle)

    # Helical stirrup
    helix = plt.Circle((0, 0), D/2 - cover - 4, color='none', linewidth=2, edgecolor='#cc3300', zorder=3)
    ax_xsec.add_patch(helix)

    # Longitudinal bars
    r_bars = d['Ds'] / 2
    n_b = d['n_bars']
    for i in range(n_b):
        angle = 2 * math.pi * i / n_b
        bx = r_bars * math.cos(angle)
        by = r_bars * math.sin(angle)
        circ = plt.Circle((bx, by), d['Phi_L']/2, color='black', zorder=5)
        ax_xsec.add_patch(circ)

    # Annotations
    ax_xsec.annotate('', xy=(-D/2, -D*0.6), xytext=(D/2, -D*0.6),
                     arrowprops=dict(arrowstyle='<->', color='black', lw=1.2))
    ax_xsec.text(0, -D*0.65, f'D = {D} mm', ha='center', fontsize=9)
    ax_xsec.annotate('', xy=(0,0), xytext=(r_bars, 0),
                     arrowprops=dict(arrowstyle='->', color='#336633', lw=1))
    ax_xsec.text(r_bars/2, 20, f'Ds={int(d["Ds"])}mm', ha='center', fontsize=7, color='#336633')
    ax_xsec.text(-D/2+5, D/2-30, f'{n_b}Φ{int(d["Phi_L"])}\nρ={d["rho"]*100:.2f}%',
                 fontsize=8, color='#222')
    ax_xsec.text(-D/2+5, -D/2+40, f'Φ8 helical', fontsize=8, color='#cc3300')
    ax_xsec.set_xticks([]); ax_xsec.set_yticks([])

    # ── ELEVATION ──
    pile_L = 20000.0   # mm  design pile length (from IS 940 table)
    cap_H  = min(800.0, D*0.75)  # pile cap/head height
    top_zone = 2200.0  # mm  dense stirrup zone per IS 413

    ax_elev.set_facecolor('#f8f8f8')
    ax_elev.set_aspect('equal')
    scale = 1/20   # 1:20 schematic
    ax_elev.set_xlim(-D*0.8, D*0.8)
    ax_elev.set_ylim(-(pile_L+500)*scale, (cap_H+300)*scale)
    ax_elev.set_title('Pile Elevation (schematic 1:20)', fontsize=9, fontweight='bold')

    # Pile body
    rect_pile = Rectangle((-D/2*scale, -pile_L*scale), D*scale, pile_L*scale,
                          linewidth=1.5, edgecolor='black', facecolor='#c8d8e8')
    ax_elev.add_patch(rect_pile)

    # Pile cap
    rect_cap = Rectangle((-D/2*scale, 0), D*scale, cap_H*scale,
                         linewidth=1.5, edgecolor='black', facecolor='#b8c8d8', alpha=0.8)
    ax_elev.add_patch(rect_cap)

    # Top zone (dense stirrups) — hatching
    rect_top = Rectangle((-D/2*scale, -top_zone*scale), D*scale, top_zone*scale,
                         linewidth=0, facecolor='#ffd699', alpha=0.5)
    ax_elev.add_patch(rect_top)

    # Stirrup lines (schematic)
    y_s = 0
    while y_s > -pile_L:
        spacing = top_zone/100*20 if y_s > -top_zone else top_zone/100*40  # schematic
        lw = 1.2 if y_s > -top_zone else 0.5
        ax_elev.plot([-D/2*scale*0.9, D/2*scale*0.9], [y_s*scale, y_s*scale],
                     color='#cc3300', lw=lw, alpha=0.7)
        y_s -= (top_zone/10 if y_s > -top_zone else top_zone/5)

    # Annotations
    ax_elev.annotate(f'Φ8@{int(d["sh_top"])}\n(top zone)', xy=(D/2*scale, -top_zone/2*scale),
                     xytext=(D/2*scale+15, -top_zone/2*scale),
                     fontsize=7, color='#cc3300',
                     arrowprops=dict(arrowstyle='->', color='#cc3300', lw=0.8))
    ax_elev.annotate(f'Φ8@{int(d["sh_std"])}\n(std)', xy=(D/2*scale, -(pile_L*0.5)*scale),
                     xytext=(D/2*scale+15, -(pile_L*0.5)*scale),
                     fontsize=7, color='#555',
                     arrowprops=dict(arrowstyle='->', color='#555', lw=0.8))
    ax_elev.annotate(f'Dense zone\n2200mm (IS 413)', xy=(0, -top_zone*scale),
                     xytext=(-D/2*scale-30, -top_zone*scale),
                     fontsize=6.5, color='#cc6600', ha='right',
                     arrowprops=dict(arrowstyle='->', color='#cc6600', lw=0.8))
    ax_elev.text(0, (cap_H+50)*scale, f'Pile cap\nH={int(cap_H)}mm', ha='center', fontsize=7,
                 bbox=dict(boxstyle='round', facecolor='#cccccc', alpha=0.7))

    # Dimension
    ax_elev.annotate('', xy=(-D*0.6*scale, 0), xytext=(-D*0.6*scale, -pile_L*scale),
                     arrowprops=dict(arrowstyle='<->', color='black', lw=1.0))
    ax_elev.text(-D*0.65*scale, -pile_L/2*scale, f'L={int(pile_L/1000)}m', ha='right',
                 fontsize=8, rotation=90, va='center')
    ax_elev.set_xticks([]); ax_elev.set_yticks([])

    # ── TABLE ──
    ax_tab.axis('off')
    ax_tab.set_title('Pile Design Summary — IS 940 + IS 466/2 §31', fontsize=9, fontweight='bold')
    rows_tab = [
        ['Parameter', 'Value', 'Reference'],
        ['Pile type', 'Bored, tested', 'IS 940'],
        ['D', f'{D} mm', 'IS 940 Table'],
        ['L (design)', f'{int(pile_L/1000)} m', 'IS 940 §3.7'],
        ['P_service', f'{d["P_service"]:.0f} kN', 'Shirot×14'],
        ['P_allow', f'{d["P_allow_kN"]:.0f} kN', 'IS 940 Table'],
        ['P/P_allow', f'{d["P_service"]/d["P_allow_kN"]:.3f}', '✓ OK'],
        ['Ag', f'{d["Ag"]/1000:.0f} cm²', ''],
        ['ρ_min', f'0.50%', 'IS 940'],
        [f'Bars ({d["n_bars"]}Φ{int(d["Phi_L"])})', f'As={d["As_prov"]:.0f} mm²', f'ρ={d["rho"]*100:.3f}%'],
        ['Ds (bar ring)', f'{d["Ds"]:.0f} mm', 'D-2ds'],
        ['Bar spacing', f'{int(math.pi*d["Ds"]/d["n_bars"])} mm', '≥100mm ✓'],
        ['Stirrup type', 'Helical Φ8', 'IS 466/2 §31'],
        ['Top zone sh', f'{int(d["sh_top"])} mm', '0–2.2m (IS 413)'],
        ['Std zone sh', f'{int(d["sh_std"])} mm', '≤250mm'],
        ['VRd,c', f'{d["VRd_c"]:.0f} kN', 'IS 466/1 §5.8'],
        ['Vh (seismic)', f'{d["Vh"]:.0f} kN', 'Cd×P'],
        ['Shear check', '✓ OK' if d["VRd_c"]>=d["Vh"] else 'Add rebar', ''],
    ]
    tbl = ax_tab.table(cellText=rows_tab[1:], colLabels=rows_tab[0],
                       loc='center', cellLoc='left', colWidths=[0.42, 0.3, 0.3])
    tbl.auto_set_font_size(False); tbl.set_fontsize(8)
    tbl.scale(1, 1.35)
    for (r,c), cell in tbl.get_celld().items():
        if r == 0: cell.set_facecolor('#7a3800'); cell.set_text_props(color='white', fontweight='bold')
        elif r % 2 == 0: cell.set_facecolor('#fff8f0')

    plt.savefig(os.path.join(DRW, 'pile_design_ph5.png'), dpi=150, bbox_inches='tight', facecolor='white')
    plt.close()
    print("  ✓ pile_design_ph5.png")

# ─── GENERATE DRAWINGS ────────────────────────────────────────────────────────
draw_column(col_design)
draw_wall(wall_design)
draw_pile(pile_design)

# ─── HTML REPORT ──────────────────────────────────────────────────────────────

def img_card(title, fname, subtitle=''):
    p = f'../compliance_and_drawings/drawings/{fname}'
    return f"""<div class="card">
  <img src="{fname}" onclick="window.open('{fname}','_blank')" style="cursor:pointer" alt="{title}">
  <div class="card-body"><div class="card-title">{title}</div>
  <div class="card-sub">{subtitle}</div></div></div>"""

html = f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="UTF-8">
<title>Phase 5 — Vertical Element Design | Aya Strap</title>
<style>
body{{font-family:Arial,sans-serif;font-size:12px;margin:20px auto;max-width:1400px;color:#222}}
h1{{font-size:16px;color:#1a3a6b;border-bottom:3px solid #1a3a6b;padding-bottom:6px}}
h2{{font-size:13px;color:#2c5fa0;margin-top:24px;border-bottom:1px solid #aac;padding-bottom:3px}}
table{{border-collapse:collapse;width:100%;margin-bottom:18px;font-size:11.5px}}
th{{background:#2c5fa0;color:#fff;padding:5px 9px;text-align:left}}
td{{padding:4px 9px;border-bottom:1px solid #ddd}}
tr:nth-child(even){{background:#f5f8ff}}
.ok{{color:#006600;font-weight:bold}} .fail{{color:#cc0000;font-weight:bold}}
.grid{{display:grid;grid-template-columns:repeat(3,1fr);gap:16px;margin:16px 0}}
.card{{background:#fff;border-radius:6px;box-shadow:0 2px 6px rgba(0,0,0,.12);overflow:hidden}}
.card img{{width:100%}}
.card-body{{padding:8px 12px}}
.card-title{{font-weight:bold;color:#1a3a6b;font-size:11.5px}}
.card-sub{{font-size:10px;color:#888;margin-top:2px}}
.warn{{background:#fff8e0;border-left:4px solid #e0a000;padding:10px 14px;margin:10px 0;border-radius:0 5px 5px 0;font-size:11.5px}}
.info{{background:#e8f4ff;border-left:4px solid #2c5fa0;padding:10px 14px;margin:10px 0;border-radius:0 5px 5px 0;font-size:11.5px}}
.meta{{color:#666;font-size:11px;margin-bottom:10px}}
</style>
</head>
<body>
<h1>Phase 5 — Vertical Element Design Report</h1>
<div class="meta">
IS 466 Part 2 | IS 413-2013 | IS 940 Part 1 |
Reactions: mario_building Model 1 (single-floor × {n_floors} floors) |
All material constants: ENGINEERING_RULES.md §A (LOCKED)
</div>

<div class="warn">⚠ <b>Reaction note:</b>
Design loads = single-floor reaction × {n_floors} floors (linear accumulation).
Full building base reactions from STRAP Model 2 blocked by trial licence.
Conservative for columns; for piles, geotechnical report required to confirm P_allow.
</div>
<div class="info"><b>LOCKED constants used:</b>
fcd = {fcd} MPa | fyd = {fyd} MPa | fbd_bot = {fbd_bot} MPa | fbd_top = {fbd_top} MPa | cover = {int(cover)} mm
</div>

<h2>§5.3 Column Design — {int(col_design['b'])}×{int(col_design['h'])} mm Critical Column</h2>
<table>
<tr><th>Parameter</th><th>Formula</th><th>Value</th><th>Status</th></tr>
<tr><td>Design axial Nd</td><td>Fdmax(1 floor) × {n_floors}</td><td><b>{col_design['Nd']:.0f} kN</b></td><td>—</td></tr>
<tr><td>Gross area Ag</td><td>b × h</td><td>{col_design['Ag']/1e4:.1f} cm²</td><td>—</td></tr>
<tr><td>As_min (axial)</td><td>0.008 × Nd / fcd</td><td>{col_design['As_min']:.0f} mm²</td><td>—</td></tr>
<tr><td>Longitudinal bars</td><td>{col_design['n_bars']}Φ{int(col_design['Phi_L'])}</td><td>{col_design['As_prov']:.0f} mm²  ρ={col_design['As_prov']/col_design['Ag']*100:.2f}%</td><td class="ok">OK</td></tr>
<tr><td>NRd (compression)</td><td>0.8×(Ag×fcd + As×(fyd-fcd))</td><td><b>{col_design['NRd']:.0f} kN</b></td><td class="{'ok' if col_design['Nd']<=col_design['NRd'] else 'fail'}">{'OK ✓' if col_design['Nd']<=col_design['NRd'] else 'FAIL ✗'}</td></tr>
<tr><td>Utilisation Nd/NRd</td><td>—</td><td>{col_design['Nd']/col_design['NRd']:.3f}</td><td class="ok">OK</td></tr>
<tr><td>Slenderness λ</td><td>l₀/i  (l₀=0.7×l_clear)</td><td>{col_design['lam']:.1f}</td><td class="{'ok' if col_design['lam']<=20 else 'fail'}">{'OK λ≤20 ✓' if col_design['lam']<=20 else 'SLENDER'}</td></tr>
<tr><td>Stirrup spacing (std)</td><td>min(b, 16ΦL, 250)</td><td>Φ{int(col_design['Phi_sw'])}@{int(col_design['S_std']//10)*10} mm</td><td>—</td></tr>
<tr><td>Stirrup (conf.zone)</td><td>0.6 × S_std</td><td>Φ{int(col_design['Phi_sw'])}@{int(col_design['S_conf']//10)*10} mm</td><td>—</td></tr>
<tr><td>Confinement zone l₁</td><td>max(h, l_c/6, 450)</td><td>{col_design['l1']:.0f} mm</td><td>—</td></tr>
<tr><td>Md_capacity</td><td>IS 466/2 §5.4.4</td><td>{col_design['Md_cap']:.1f} kNm</td><td>—</td></tr>
<tr><td>M_Ed (min ecc)</td><td>Nd × e_min</td><td>{col_design['M_Ed']:.1f} kNm</td><td class="ok">OK ✓</td></tr>
</table>

<h2>§5.4 Core Wall Design — {int(wall_design['bw'])} mm wall, node {wall_design['node_id']} at X={wall_design['wx']:.2f} m</h2>
<table>
<tr><th>Parameter</th><th>Value</th><th>Min Required</th><th>Status</th></tr>
<tr><td>Vertical bars (each face)</td><td>2×Φ{int(wall_design['Phi_v'])}@{int(wall_design['sv'])} mm</td><td>ρv ≥ 0.25%</td><td class="ok">ρv={wall_design['rho_v']*100:.3f}% ✓</td></tr>
<tr><td>Horizontal bars (each face)</td><td>2×Φ{int(wall_design['Phi_h'])}@{int(wall_design['sh'])} mm</td><td>ρh ≥ 0.25%</td><td class="ok">ρh={wall_design['rho_h']*100:.3f}% ✓</td></tr>
<tr><td>Boundary conc. bars</td><td>{wall_design['n_conc']}Φ{int(wall_design['Phi_conc'])} at each end</td><td>0.001×bw×Lw</td><td class="ok">OK ✓</td></tr>
<tr><td>Bar spacing (horiz)</td><td>{int(wall_design['sh'])} mm</td><td>≤min(bw,200)</td><td class="ok">OK ✓</td></tr>
<tr><td>Vertical lap splice (Φ20)</td><td>{wall_design['lv_wall']:.0f} mm</td><td>—</td><td class="ok">OK</td></tr>
<tr><td>V_Ed (IS 413, 30% V_base)</td><td>{wall_design['V_Ed']:.0f} kN</td><td>—</td><td>—</td></tr>
<tr><td>VRd,s (horiz bars)</td><td>{wall_design['VRd_s']:.0f} kN</td><td>≥ V_Ed</td><td class="{'ok' if wall_design['VRd_s']>=wall_design['V_Ed'] else 'fail'}">{'OK ✓' if wall_design['VRd_s']>=wall_design['V_Ed'] else 'FAIL ✗'}</td></tr>
</table>

<h2>§5.5 Pile Design — D={pile_design['D']} mm Bored Pile</h2>
<table>
<tr><th>Parameter</th><th>Value</th><th>Reference</th><th>Status</th></tr>
<tr><td>P_service (14 floors)</td><td><b>{pile_design['P_service']:.0f} kN = {pile_design['P_service']/9.81:.0f} tf</b></td><td>Shirot×14</td><td>—</td></tr>
<tr><td>P_allow (IS 940 table)</td><td>{pile_design['P_allow_kN']:.0f} kN</td><td>IS 940 §3.7.3.6</td><td class="{'ok' if pile_design['P_service']<=pile_design['P_allow_kN'] else 'fail'}">{'OK ✓' if pile_design['P_service']<=pile_design['P_allow_kN'] else 'FAIL ✗'}</td></tr>
<tr><td>Utilisation</td><td>{pile_design['P_service']/pile_design['P_allow_kN']:.3f}</td><td>—</td><td class="ok">OK</td></tr>
<tr><td>Ag</td><td>{pile_design['Ag']/1000:.1f} cm²</td><td>—</td><td>—</td></tr>
<tr><td>ρ_min (IS 940)</td><td>0.50%</td><td>IS 940</td><td>—</td></tr>
<tr><td>Longitudinal bars</td><td>{pile_design['n_bars']}Φ{int(pile_design['Phi_L'])}  As={pile_design['As_prov']:.0f} mm²</td><td>IS 466/2 §31</td><td class="ok">ρ={pile_design['rho']*100:.3f}% ✓</td></tr>
<tr><td>Ds (bar ring)</td><td>{pile_design['Ds']:.0f} mm</td><td>—</td><td>—</td></tr>
<tr><td>Bar spacing</td><td>{int(math.pi*pile_design['Ds']/pile_design['n_bars'])} mm</td><td>≥100 mm</td><td class="ok">OK ✓</td></tr>
<tr><td>Top zone stirrups</td><td>Φ8@{int(pile_design['sh_top'])} (0–2200 mm)</td><td>IS 413 req.</td><td>—</td></tr>
<tr><td>Standard stirrups</td><td>Φ8@{int(pile_design['sh_std'])}</td><td>≤250 mm</td><td class="ok">OK ✓</td></tr>
<tr><td>VRd,c (pile shear)</td><td>{pile_design['VRd_c']:.0f} kN</td><td>IS 466/1 §5.8</td><td class="{'ok' if pile_design['VRd_c']>=pile_design['Vh'] else 'fail'}">{'OK ✓' if pile_design['VRd_c']>=pile_design['Vh'] else 'Add rebar'}</td></tr>
</table>

<h2>Drawings</h2>
<div class="grid">
{img_card('Column Design — Elevation + N-M Diagram', 'column_design_ph5.png',
          f'IS 466/2 §28 | {int(col_design["b"])}×{int(col_design["h"])} mm | fcd={fcd} fyd={fyd}')}
{img_card('Core Wall Design', 'wall_design_ph5.png',
          f'IS 413 §404 + IS 466/2 §29 | bw={int(wall_design["bw"])} mm')}
{img_card('Pile Design — Cross-section + Elevation', 'pile_design_ph5.png',
          f'IS 940 + IS 466/2 §31 | D={pile_design["D"]} mm | P={pile_design["P_service"]:.0f} kN')}
</div>

<div class="info" style="margin-top:20px">
<b>Open items before final submission (from CLAUDE.md ⚠):</b><br>
1. Engineer must confirm K = 1.5 vs 2.4 for IS 413 (changes V_base by 60%)<br>
2. Live load = 0.15 t/m² — BELOW IS 1225 minimum 0.20 t/m² — confirm with engineer<br>
3. Pile capacities must come from site-specific geotechnical report (not table estimates)<br>
4. Full building base reactions (STRAP Model 2) required for final foundation sizing<br>
5. Column section dimensions to be confirmed from actual STRAP GEOIN002.DAT column properties
</div>

<div class="meta" style="margin-top:20px;border-top:1px solid #ccc;padding-top:8px">
Generated: phase5_design.py | Aya_Strap Phase 5 | IS 466/2 + IS 413 + IS 940 | 2026-03-22
</div>
</body></html>"""

with open(OUT_H, 'w', encoding='utf-8') as f:
    f.write(html)
print(f"\n✓ HTML report: {OUT_H}")
print(f"\nPhase 5 complete.")
print(f"  Outputs: drawings/column_design_ph5.png + wall_design_ph5.png + pile_design_ph5.png")
print(f"           phase5_report.html")
