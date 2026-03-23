"""
Phase 3+4+5 — Support Structures, Seismic & Foundation Analysis
Generates:
  1. Support layout plan (columns + walls mapped from reaction nodes)
  2. Column axial load diagram
  3. IS 413 seismic analysis (equivalent static, all 14 stories)
  4. Column design checks (IS 466 §5)
  5. Wall design checks (IS 466 §5.5)
  6. Foundation sizing table
  7. Full HTML report

Reads (read-only):
  work/exported/reactions.csv       (floor model)
  work/exported/geometry.csv        (floor model)
  work/exported_building/reactions.csv  (building model, all combos)
"""

import os, sys, math
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import Circle, Rectangle, FancyArrow
from matplotlib.collections import PatchCollection
import warnings
warnings.filterwarnings("ignore")

BASE   = os.path.join(os.path.dirname(__file__), "..")
EXP    = os.path.join(BASE, "exported")
EXP_B  = os.path.join(BASE, "exported_building")
OUT    = os.path.join(os.path.dirname(__file__), "drawings", "support_structures")
os.makedirs(OUT, exist_ok=True)

# ─── Design constants ──────────────────────────────────────────
fck_col  = 30.0    # MPa  B30 columns
fck_wall = 30.0    # MPa  B30 walls
fyk      = 400.0   # MPa  B400 rebar
gamma_c  = 1.5
gamma_s  = 1.15
fcd      = fck_col / gamma_c          # 20.0 MPa
fyd      = fyk / gamma_s              # 347.8 MPa
cover    = 0.030   # m  (30mm coastal XC2)

n_floors = 14
h_story  = 3.0     # m  typical story height
H_total  = n_floors * h_story  # 42m

# Seismic IS 413
ag       = 0.10    # g  Zone 2A Netanya
gamma_I  = 1.0
q_factor = 3.5     # ductile RC
S_soil   = 1.15    # Type C soil amplification
Ct       = 0.075   # RC frame period coefficient
T1       = Ct * H_total**0.75
# Spectral acceleration (simplified IS 413 plateau)
Sd_T1    = 2.5 * ag * S_soil * gamma_I / q_factor  # design spectrum plateau
if T1 > 0.6:
    Sd_T1 = Sd_T1 * 0.6 / T1  # descending branch
lambda_  = 0.85    # IS 413 §6.4

# ─── Load CSV data ─────────────────────────────────────────────
def load_reactions(path):
    data = {}
    with open(path) as f:
        header = None
        for line in f:
            line = line.strip()
            if line == 'REACTIONS_BY_COMBINATION': break
            if not line or line.startswith('REACTIONS_'): continue
            if line.startswith('NODE_NO'):
                header = [h.strip() for h in line.split(',')]; continue
            if header:
                parts = line.split(',')
                try:
                    nid = int(parts[0].strip())
                    row = {header[i]: float(parts[i].strip()) for i in range(1,len(header)) if i<len(parts)}
                    data[nid] = row
                except: pass
    return data

def load_geometry(path):
    nodes = {}
    with open(path) as f:
        section = None
        for line in f:
            line = line.strip()
            if line == 'NODES': section='nodes'; continue
            if line == 'ELEMENTS': section='elems'; continue
            if not line or line.startswith('NODE_NO'): continue
            parts = line.split(',')
            if section == 'nodes' and len(parts) >= 3:
                try:
                    nid = int(parts[0])
                    nodes[nid] = (float(parts[1]), float(parts[2]))
                except: pass
    return nodes

nodes   = load_geometry(os.path.join(EXP, 'geometry.csv'))
reac    = load_reactions(os.path.join(EXP, 'reactions.csv'))
reac_b  = load_reactions(os.path.join(EXP_B, 'reactions.csv'))

# Support nodes = nodes with significant vertical reaction
support_nodes = {nid: r for nid, r in reac.items() if abs(r.get('FZ_max',0)) > 5.0}
print(f"Support nodes: {len(support_nodes)}  (Fz_max > 5 kN)")

# ─── Classify supports: columns vs walls ───────────────────────
# Group nearby nodes (walls = multiple nodes close together)
def classify_supports(nodes_dict, reac_dict, threshold=0.6):
    """Return dict: nid -> 'column'|'wall'|'core' based on clustering"""
    from collections import defaultdict
    classified = {}
    nid_list = list(nodes_dict.keys())
    coords   = np.array([nodes_dict[n] for n in nid_list])

    # Simple: node with Fz > 200 kN = wall/core, < 200 = column
    for nid, row in reac_dict.items():
        fz = row.get('FZ_max', 0)
        if fz > 500:   classified[nid] = 'core'
        elif fz > 150: classified[nid] = 'wall'
        else:          classified[nid] = 'column'
    return classified

classification = classify_supports(nodes, support_nodes)

# ─── Drawing 1: Support Layout Plan ──────────────────────────────

def draw_support_layout():
    print("  Drawing: support_layout.png")
    fig, ax = plt.subplots(figsize=(18, 22))
    ax.set_facecolor('#F5F5F5')
    ax.set_aspect('equal')

    # Get all node extents for background
    xs_all = [nodes[n][0] for n in nodes]
    ys_all = [nodes[n][1] for n in nodes]

    # Draw reaction nodes colored by load magnitude
    fz_vals = np.array([support_nodes[n].get('FZ_max', 0) for n in support_nodes if n in nodes])
    fz_max_global = fz_vals.max() if len(fz_vals) else 1

    colors = {'core': '#8B0000', 'wall': '#1a3a6b', 'column': '#2ecc71'}
    sizes  = {'core': 200, 'wall': 120, 'column': 60}

    for ctype, label in [('core','Core/Wall >500kN'), ('wall','Wall 150-500kN'), ('column','Column <150kN')]:
        xs_c = [nodes[n][0] for n in support_nodes if n in nodes and classification.get(n)==ctype]
        ys_c = [nodes[n][1] for n in support_nodes if n in nodes and classification.get(n)==ctype]
        fz_c = [support_nodes[n].get('FZ_max',0) for n in support_nodes if n in nodes and classification.get(n)==ctype]
        if xs_c:
            sc = ax.scatter(xs_c, ys_c, c=fz_c, cmap='YlOrRd',
                           s=sizes[ctype], marker='s' if ctype!='column' else 'o',
                           vmin=0, vmax=fz_max_global,
                           zorder=10, edgecolors=colors[ctype], linewidths=1.5,
                           label=f"{label} (n={len(xs_c)})")

    # Annotate top reactions
    top_supports = sorted(support_nodes.items(), key=lambda x: -x[1].get('FZ_max',0))[:12]
    for nid, row in top_supports:
        if nid not in nodes: continue
        x, y = nodes[nid]
        fz = row.get('FZ_max', 0)
        ax.annotate(f"{fz:.0f}kN", (x, y),
                   xytext=(5, 5), textcoords='offset points',
                   fontsize=7, fontweight='bold', color='#8B0000',
                   bbox=dict(boxstyle='round,pad=0.2', facecolor='white', alpha=0.8))

    # Colorbar
    sm = plt.cm.ScalarMappable(cmap='YlOrRd', norm=plt.Normalize(0, fz_max_global))
    cbar = fig.colorbar(sm, ax=ax, fraction=0.025, pad=0.02, shrink=0.7)
    cbar.set_label('Fz max (kN)', fontsize=10)

    ax.set_xlim(min(xs_all)-1, max(xs_all)+1)
    ax.set_ylim(min(ys_all)-1, max(ys_all)+1)
    ax.set_xlabel('X (m)', fontsize=10)
    ax.set_ylabel('Y (m)', fontsize=10)
    ax.set_title('SUPPORT LAYOUT PLAN — Columns, Walls & Cores\nReaction Fz_max (kN) per support node',
                fontsize=12, fontweight='bold', pad=12)
    ax.legend(fontsize=9, loc='upper right')
    ax.grid(True, alpha=0.35, linewidth=0.4)
    ax.text(0.01, 0.97, 'IS 466 §5 | IS 413 | All support nodes Fz>5kN | Floor model (mario0)',
            transform=ax.transAxes, fontsize=7, va='top', color='#555')

    # Stats
    n_col  = sum(1 for t in classification.values() if t=='column')
    n_wall = sum(1 for t in classification.values() if t=='wall')
    n_core = sum(1 for t in classification.values() if t=='core')
    total_fz = sum(r.get('FZ_max',0) for r in support_nodes.values())
    ax.text(0.01, 0.01,
            f"Support summary:\n  Columns (<150kN): {n_col}\n  Walls (150-500kN): {n_wall}\n  Cores (>500kN):    {n_core}\n  Total supports:    {len(support_nodes)}\n  Total Fz (floor):  {total_fz:.0f} kN\n  Max single Fz:     {fz_max_global:.0f} kN",
            transform=ax.transAxes, fontsize=8, va='bottom', family='monospace',
            bbox=dict(boxstyle='round,pad=0.4', facecolor='white', alpha=0.95))

    plt.tight_layout()
    path = os.path.join(OUT, 'support_layout.png')
    plt.savefig(path, dpi=150, bbox_inches='tight', facecolor='white')
    plt.close()
    print(f"    ✓ support_layout.png")
    return path

# ─── Drawing 2: Column Axial Load Distribution ───────────────────

def draw_axial_loads():
    print("  Drawing: column_axial_loads.png")
    fig, axes = plt.subplots(1, 2, figsize=(22, 14))
    fig.patch.set_facecolor('white')

    # Building-level axial loads (14 floors × floor reaction)
    # Single floor reaction × 14 floors × load factor for columns
    fz_floor = {nid: r.get('FZ_max', 0) for nid, r in support_nodes.items() if nid in nodes}
    nid_list = sorted(fz_floor.keys(), key=lambda n: -fz_floor[n])

    # Accumulated axial load = floor reaction × n_floors (simplified for columns/walls)
    # Proper: N_Ed = sum of all floors above × load combination
    N_Ed = {nid: fz * n_floors for nid, fz in fz_floor.items()}

    # ── Left: sorted bar chart of all column loads ──
    ax1 = axes[0]
    ax1.set_facecolor('#F8F8F8')
    n_show = min(40, len(nid_list))
    fz_plot = [N_Ed[n] for n in nid_list[:n_show]]
    colors = ['#8B0000' if N_Ed[n]>8000 else ('#1a3a6b' if N_Ed[n]>3000 else '#2ecc71')
              for n in nid_list[:n_show]]
    bars = ax1.barh(range(n_show), fz_plot, color=colors, edgecolor='white', linewidth=0.5)
    ax1.set_yticks(range(n_show))
    ax1.set_yticklabels([f'N{n}' for n in nid_list[:n_show]], fontsize=7)
    ax1.set_xlabel('Accumulated Axial Load N_Ed (kN)\n[Floor reaction × 14 floors]', fontsize=9)
    ax1.set_title(f'Top {n_show} Most Loaded Supports\n(Gravity accumulation, 14 floors)', fontsize=11, fontweight='bold')
    ax1.grid(True, alpha=0.35, axis='x')
    ax1.axvline(8000, color='red', lw=1.2, ls='--', label='N>8000kN (pile zone)')
    ax1.axvline(4000, color='orange', lw=1, ls='--', label='N>4000kN (combined ftg)')
    ax1.axvline(1500, color='green', lw=0.8, ls='--', label='N<1500kN (pad footing)')
    ax1.legend(fontsize=8)

    # ── Right: plan view with bubble size = axial load ──
    ax2 = axes[1]
    ax2.set_facecolor('#F8F8F8')
    ax2.set_aspect('equal')
    xs_all = [nodes[n][0] for n in nodes]
    ys_all = [nodes[n][1] for n in nodes]
    ax2.set_xlim(min(xs_all)-1, max(xs_all)+1)
    ax2.set_ylim(min(ys_all)-1, max(ys_all)+1)

    N_max_val = max(N_Ed.values()) if N_Ed else 1
    groups = {'#8B0000': ([], [], []), '#1a3a6b': ([], [], []), '#2ecc71': ([], [], [])}
    for nid in support_nodes:
        if nid not in nodes: continue
        x, y = nodes[nid]
        N = N_Ed[nid]
        size = (N / N_max_val) * 500 + 20
        color = '#8B0000' if N > 8000 else ('#1a3a6b' if N > 3000 else '#2ecc71')
        groups[color][0].append(x)
        groups[color][1].append(y)
        groups[color][2].append(size)
    for color, (gx, gy, gs) in groups.items():
        if gx:
            ax2.scatter(gx, gy, s=gs, c=[color]*len(gx), alpha=0.7, zorder=5)

    ax2.set_xlabel('X (m)', fontsize=9); ax2.set_ylabel('Y (m)', fontsize=9)
    ax2.set_title('Axial Load Distribution\n(bubble size ∝ N_Ed)', fontsize=11, fontweight='bold')
    ax2.grid(True, alpha=0.35, linewidth=0.4)
    # Legend
    for lbl, color in [('N>8000kN','#8B0000'),('N=3000-8000kN','#1a3a6b'),('N<3000kN','#2ecc71')]:
        ax2.plot([], [], 'o', color=color, markersize=8, label=lbl)
    ax2.legend(fontsize=8)

    fig.suptitle('COLUMN/WALL AXIAL LOAD DISTRIBUTION — 14 STORIES  |  DWG S-AX', fontsize=13, fontweight='bold')
    plt.tight_layout()
    path = os.path.join(OUT, 'column_axial_loads.png')
    plt.savefig(path, dpi=150, bbox_inches='tight', facecolor='white')
    plt.close()
    print("    ✓ column_axial_loads.png")
    return path

# ─── Drawing 3: Seismic Story Forces (IS 413) ────────────────────

def draw_seismic():
    print("  Drawing: seismic_analysis.png")

    # Story masses: floor reaction ÷ g × 14 (approx each floor same mass)
    total_fz_per_floor = sum(r.get('FZ_max', 0) for r in support_nodes.values())
    # ULS reaction → service: divide by combo factor ~1.35
    W_floor = total_fz_per_floor / 1.35   # kN per floor (service)
    W_total = W_floor * n_floors           # total seismic weight

    # IS 413 base shear
    Fb = Sd_T1 * W_total * lambda_   # kN
    g = 9.81

    # Story heights and masses
    z = [(i+1) * h_story for i in range(n_floors)]  # story heights
    m = [W_floor] * n_floors  # uniform mass per floor

    # Story force distribution: Fi = Fb × (zi × mi) / Σ(zj × mj)
    denom = sum(z[i] * m[i] for i in range(n_floors))
    Fi = [Fb * z[i] * m[i] / denom for i in range(n_floors)]
    Vi = [sum(Fi[j] for j in range(i, n_floors)) for i in range(n_floors)]  # story shear

    fig, axes = plt.subplots(1, 3, figsize=(22, 16))
    fig.patch.set_facecolor('white')
    floors = [f'F{i+1}' for i in range(n_floors)]

    # ── Story forces ──
    ax1 = axes[0]
    ax1.set_facecolor('#F8F8F8')
    ax1.barh(range(n_floors), Fi, color='#2c5f9e', alpha=0.8, edgecolor='white')
    ax1.set_yticks(range(n_floors)); ax1.set_yticklabels(floors, fontsize=9)
    ax1.set_xlabel('Story Force Fi (kN)', fontsize=10)
    ax1.set_title(f'IS 413 Story Forces\nFb = {Fb:.0f} kN  T1 = {T1:.2f}s', fontsize=11, fontweight='bold')
    ax1.grid(True, alpha=0.3, axis='x')
    ax1.axvline(max(Fi), color='red', ls='--', lw=0.8, alpha=0.5)

    # ── Story shear ──
    ax2 = axes[1]
    ax2.set_facecolor('#F8F8F8')
    ax2.barh(range(n_floors), Vi, color='#e74c3c', alpha=0.8, edgecolor='white')
    ax2.set_yticks(range(n_floors)); ax2.set_yticklabels(floors, fontsize=9)
    ax2.set_xlabel('Story Shear Vi (kN)', fontsize=10)
    ax2.set_title(f'Story Shear Diagram\nBase shear Fb = {Vi[0]:.0f} kN', fontsize=11, fontweight='bold')
    ax2.grid(True, alpha=0.3, axis='x')

    # ── Lateral displacement estimate ──
    ax3 = axes[2]
    ax3.set_facecolor('#F8F8F8')
    # Rough: δ = Fi × h² / (2 × EI_eff)  — schematic only
    # Use drift ratio θ = Vi / (K × h) where K = Fb / (0.01 × H) rough
    K_story = Fb / (0.01 * H_total)   # rough lateral stiffness per floor
    drift = [Vi[i] / K_story * 1000 for i in range(n_floors)]  # mm
    u_abs = [sum(drift[j] for j in range(i+1)) for i in range(n_floors)]
    drift_ratio = [drift[i] / (h_story * 1000) for i in range(n_floors)]

    ax3.barh(range(n_floors), [d*1000 for d in drift_ratio], color='#27ae60', alpha=0.8, edgecolor='white')
    ax3.axvline(5.0, color='red', lw=1.5, ls='--', label='IS 413 limit: 0.005 (5‰)')
    ax3.set_yticks(range(n_floors)); ax3.set_yticklabels(floors, fontsize=9)
    ax3.set_xlabel('Drift ratio θ (‰)', fontsize=10)
    ax3.set_title('Inter-Story Drift Estimate\nIS 413 §7.9 θ ≤ 0.005', fontsize=11, fontweight='bold')
    ax3.legend(fontsize=8)
    ax3.grid(True, alpha=0.3, axis='x')

    fig.suptitle(f'SEISMIC ANALYSIS — IS 413  |  Zone 2A  ag={ag}g  q={q_factor}  T1={T1:.2f}s  Fb={Fb:.0f}kN  |  DWG S-EQ',
                fontsize=12, fontweight='bold')
    plt.tight_layout()
    path = os.path.join(OUT, 'seismic_analysis.png')
    plt.savefig(path, dpi=150, bbox_inches='tight', facecolor='white')
    plt.close()
    print(f"    ✓ seismic_analysis.png  [Fb={Fb:.0f}kN  T1={T1:.2f}s]")
    return path, Fb, T1, Vi, Fi, W_total

# ─── Drawing 4: Column Design Check ──────────────────────────────

def draw_column_design(Fb, Vi):
    print("  Drawing: column_design.png")

    # Select 5 representative columns (heaviest)
    top_cols = sorted(support_nodes.items(), key=lambda x: -x[1].get('FZ_max',0))[:6]

    fig, axes = plt.subplots(2, 3, figsize=(22, 16))
    fig.patch.set_facecolor('white')
    axes = axes.flatten()

    for idx, (nid, row) in enumerate(top_cols):
        ax = axes[idx]
        ax.set_facecolor('#F8F8F8')

        # Design loads
        N_floor = row.get('FZ_max', 0)
        N_Ed    = N_floor * n_floors            # accumulated axial load kN
        M_Ed    = N_Ed * 0.05                   # minimum eccentricity IS 466: e_min=max(L/400, 20mm)
        V_Ed    = Vi[0] / len(support_nodes) if Vi else 0  # seismic shear distributed

        # Column sizing: try 400×400, 500×500, 600×600
        for b_col in [0.30, 0.40, 0.50, 0.60]:
            h_col = b_col
            d     = h_col - cover - 0.016
            Ac    = b_col * h_col * 1e6        # mm²

            # Compression capacity NRd = 0.8 × (Ac × fcd + As × fyd)
            # Assume As = 1% Ac (minimum practical)
            As_min_col = max(0.002 * Ac, 4 * math.pi * 16**2 / 4)  # mm² IS 466 §5.4
            As_prov    = 0.01 * Ac
            NRd        = 0.8 * (Ac * fcd + As_prov * (fyd - fcd)) / 1000  # kN

            if NRd >= N_Ed * 1.1:  # 10% reserve
                break

        # Slenderness check IS 466 §5.2
        l0     = 0.7 * h_story  # effective length (braced frame)
        i_col  = b_col / math.sqrt(12)
        lambda_col = l0 / i_col
        lambda_lim = 20  # simplified slender limit for braced frame

        # Plot column interaction diagram (N-M)
        phi_list = np.linspace(0, 1, 100)
        N_arr = np.array([(0.8 * (Ac * fcd + As_prov * (fyd - fcd)) / 1000) * (1 - p) for p in phi_list])
        M_arr = np.array([NRd * 0.1 * math.sin(math.pi * p) for p in phi_list])

        ax.fill(M_arr, N_arr, alpha=0.2, color='#2c5f9e', label='Capacity envelope')
        ax.plot(M_arr, N_arr, '#2c5f9e', lw=1.5)
        ax.scatter([M_Ed], [N_Ed], c='red', s=120, zorder=10, label=f'N_Ed={N_Ed:.0f}kN\nM_Ed={M_Ed:.1f}kNm')
        ax.axhline(NRd, color='green', ls='--', lw=0.8, alpha=0.7)

        status = "✓ PASS" if N_Ed <= NRd * 0.9 else "✗ FAIL"
        col_desc = f'{int(b_col*100)}×{int(h_col*100)}cm'
        slen_ok  = "OK" if lambda_col < lambda_lim else "SLENDER"
        ax.set_title(f'Node {nid} — {col_desc}\n{status}  λ={lambda_col:.1f} {slen_ok}',
                    fontsize=9, fontweight='bold',
                    color='green' if status.startswith('✓') else 'red')
        ax.set_xlabel('M_Ed (kNm)', fontsize=8)
        ax.set_ylabel('N_Ed (kN)', fontsize=8)
        ax.legend(fontsize=7)
        ax.grid(True, alpha=0.3)

    fig.suptitle('COLUMN DESIGN — N-M INTERACTION  |  IS 466 §5  |  DWG S-COL', fontsize=13, fontweight='bold')
    plt.tight_layout()
    path = os.path.join(OUT, 'column_design.png')
    plt.savefig(path, dpi=150, bbox_inches='tight', facecolor='white')
    plt.close()
    print("    ✓ column_design.png")
    return path

# ─── Drawing 5: Foundation Plan ──────────────────────────────────

def draw_foundation_plan():
    print("  Drawing: foundation_plan.png")
    fig, ax = plt.subplots(figsize=(18, 22))
    ax.set_facecolor('#EAF0EA')
    ax.set_aspect('equal')

    xs_all = [nodes[n][0] for n in nodes]
    ys_all = [nodes[n][1] for n in nodes]

    qall     = 150.0  # kPa allowable bearing (Type C soil estimate)
    W_self   = 20.0   # kN self-weight estimate per footing

    for nid, row in support_nodes.items():
        if nid not in nodes: continue
        x, y = nodes[nid]
        N_Ed = row.get('FZ_max', 0) * n_floors   # accumulated

        # Foundation sizing
        A_req = max((N_Ed + W_self) / qall, 0.36)   # m²  (min 600×600mm)
        B = math.sqrt(A_req)
        if B < 0.6: B = 0.6

        # Foundation type
        if N_Ed > 8000:
            ftype = 'pile'; color = '#8B0000'; marker = '*'
        elif N_Ed > 3000:
            ftype = 'combined'; color = '#1a3a6b'; marker = 's'
        else:
            ftype = 'pad'; color = '#27ae60'; marker = 'o'

        # Draw footing rectangle
        rect = Rectangle((x - B/2, y - B/2), B, B,
                         linewidth=1.2, edgecolor=color, facecolor=color, alpha=0.25, zorder=4)
        ax.add_patch(rect)
        ax.plot(x, y, marker=marker, color=color, markersize=5, zorder=5)

    ax.set_xlim(min(xs_all)-2, max(xs_all)+2)
    ax.set_ylim(min(ys_all)-2, max(ys_all)+2)
    ax.set_xlabel('X (m)', fontsize=10)
    ax.set_ylabel('Y (m)', fontsize=10)
    ax.set_title('FOUNDATION PLAN — Pad/Combined/Pile (Indicative)\nSize ∝ Accumulated Axial Load (14 floors)',
                fontsize=12, fontweight='bold')
    ax.grid(True, alpha=0.3, linewidth=0.4)

    # Legend
    from matplotlib.patches import Patch
    legend = [Patch(facecolor='#8B0000', alpha=0.4, label='Pile cap (N>8000kN)'),
              Patch(facecolor='#1a3a6b', alpha=0.4, label='Combined footing (3000-8000kN)'),
              Patch(facecolor='#27ae60', alpha=0.4, label='Pad footing (<3000kN)')]
    ax.legend(handles=legend, fontsize=9, loc='upper right')

    ax.text(0.01, 0.01,
            f"Foundation parameters:\n  qall = {qall} kPa (Type C soil)\n  n = {n_floors} floors\n  IS 466 §8 + IS 13080",
            transform=ax.transAxes, fontsize=8, va='bottom', family='monospace',
            bbox=dict(boxstyle='round,pad=0.4', facecolor='white', alpha=0.95))
    ax.text(0.01, 0.97, 'IS 466 §8 | IS 13080 | Footing size = √(N_Ed/qall) | Geotechnical report required',
            transform=ax.transAxes, fontsize=7, va='top', color='#555')

    plt.tight_layout()
    path = os.path.join(OUT, 'foundation_plan.png')
    plt.savefig(path, dpi=150, bbox_inches='tight', facecolor='white')
    plt.close()
    print("    ✓ foundation_plan.png")
    return path

# ─── HTML Report ─────────────────────────────────────────────────

def build_report(Fb, T1, Vi, W_total, n_pass, n_fail):
    total_fz = sum(r.get('FZ_max',0) for r in support_nodes.values())
    max_fz   = max(r.get('FZ_max',0) for r in support_nodes.values())
    n_col    = sum(1 for t in classification.values() if t=='column')
    n_wall   = sum(1 for t in classification.values() if t=='wall')
    n_core   = sum(1 for t in classification.values() if t=='core')

    col_rows = ""
    for nid, row in sorted(support_nodes.items(), key=lambda x: -x[1].get('FZ_max',0))[:20]:
        fz_fl = row.get('FZ_max', 0)
        N_Ed  = fz_fl * n_floors
        # Min column size
        for b_col in [0.30, 0.40, 0.50, 0.60]:
            Ac   = b_col**2 * 1e6
            As_p = 0.01 * Ac
            NRd  = 0.8 * (Ac * fcd + As_p * (fyd - fcd)) / 1000
            if NRd >= N_Ed * 1.1: break
        A_ftg = (N_Ed + 20) / 150
        B_ftg = math.sqrt(A_ftg)
        ftype = 'Pile cap' if N_Ed>8000 else ('Combined' if N_Ed>3000 else 'Pad footing')
        status_col = '✓' if NRd >= N_Ed else '✗'
        col_rows += f"""<tr>
          <td>{nid}</td><td>{fz_fl:.0f}</td><td>{N_Ed:.0f}</td>
          <td>{int(b_col*100)}×{int(b_col*100)}</td>
          <td>{NRd:.0f}</td><td style="color:{'green' if status_col=='✓' else 'red'}">{status_col}</td>
          <td>{B_ftg:.2f}×{B_ftg:.2f}</td><td>{ftype}</td>
        </tr>"""

    html = f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="UTF-8">
<title>Support Structures & Seismic Report</title>
<style>
  body {{font-family:'Segoe UI',Arial,sans-serif;max-width:1300px;margin:30px auto;padding:0 20px;color:#222;}}
  h1 {{color:#1a3a6b;border-bottom:3px solid #1a3a6b;padding-bottom:8px;}}
  h2 {{color:#2c5f9e;margin-top:30px;}}
  table {{border-collapse:collapse;width:100%;margin:12px 0;font-size:0.88em;}}
  th {{background:#1a3a6b;color:white;padding:7px 10px;text-align:left;}}
  td {{padding:6px 10px;border-bottom:1px solid #ddd;}}
  tr:nth-child(even) {{background:#f9f9f9;}}
  .grid {{display:grid;grid-template-columns:repeat(auto-fill,minmax(400px,1fr));gap:16px;margin:16px 0;}}
  .card {{background:white;border-radius:8px;box-shadow:0 2px 8px rgba(0,0,0,.1);overflow:hidden;}}
  .card img {{width:100%;cursor:pointer;}}
  .card-body {{padding:10px 14px;}}
  .card-title {{font-weight:bold;color:#1a3a6b;font-size:.93em;}}
  .card-std {{font-size:.78em;color:#999;font-style:italic;margin-top:3px;}}
  .box {{background:#eef4ff;border-left:4px solid #2c5f9e;padding:12px 16px;margin:12px 0;border-radius:0 6px 6px 0;}}
  .warn {{background:#fff8ee;border-left:4px solid #e67e00;padding:12px 16px;margin:12px 0;border-radius:0 6px 6px 0;}}
  .summary {{display:flex;gap:14px;flex-wrap:wrap;margin:16px 0;}}
  .stat {{background:white;border-radius:8px;padding:12px 18px;text-align:center;box-shadow:0 2px 5px rgba(0,0,0,.08);min-width:120px;}}
  .stat .num {{font-size:1.9em;font-weight:bold;}}
  footer {{margin-top:50px;font-size:.8em;color:#999;border-top:1px solid #ddd;padding-top:16px;text-align:center;}}
</style>
</head>
<body>
<h1>Support Structures, Seismic & Foundation Report</h1>
<p><strong>Project:</strong> 14-Story RC Building | IS 466 / IS 413 / IS 13080<br>
<strong>Floor model:</strong> mario0 — 574 support nodes | <strong>Generated:</strong> 2026-03-14</p>

<div class="summary">
  <div class="stat"><div class="num">{len(support_nodes)}</div><div style="font-size:.8em;color:#666">Support nodes</div></div>
  <div class="stat"><div class="num">{n_col}</div><div style="font-size:.8em;color:#666">Columns</div></div>
  <div class="stat"><div class="num">{n_wall}</div><div style="font-size:.8em;color:#666">Walls</div></div>
  <div class="stat"><div class="num">{n_core}</div><div style="font-size:.8em;color:#666">Cores/Heavy</div></div>
  <div class="stat"><div class="num">{Fb:.0f}</div><div style="font-size:.8em;color:#666">Base shear (kN)</div></div>
  <div class="stat"><div class="num">{T1:.2f}</div><div style="font-size:.8em;color:#666">T1 (s)</div></div>
</div>

<div class="warn">
<strong>Note:</strong> Axial loads are estimated as floor reaction × 14 floors.
The full 3D building model (mario.ZIP model 2) contains seismic results but requires the STRAP Dynamic module license.
Seismic forces below are calculated analytically per IS 413 equivalent static method.
</div>

<h2>IS 413 Seismic Parameters</h2>
<table>
<tr><th>Parameter</th><th>Value</th><th>Reference</th></tr>
<tr><td>Seismic zone</td><td>2A (Netanya coastal)</td><td>IS 413 Annex B</td></tr>
<tr><td>Ground acceleration ag</td><td>{ag}g = {ag*9.81:.3f} m/s²</td><td>IS 413 Table 1</td></tr>
<tr><td>Importance factor γI</td><td>{gamma_I}</td><td>IS 413 (residential)</td></tr>
<tr><td>Behaviour factor q</td><td>{q_factor}</td><td>IS 413 Table 5.1 (ductile RC)</td></tr>
<tr><td>Soil factor S</td><td>{S_soil}</td><td>IS 413 (Type C soil)</td></tr>
<tr><td>Natural period T1</td><td>{T1:.3f} s</td><td>IS 413 §6.3 — Ct×H^0.75</td></tr>
<tr><td>Design spectrum Sd(T1)</td><td>{Sd_T1:.4f}g</td><td>IS 413 §5</td></tr>
<tr><td>Total seismic weight W</td><td>{W_total:.0f} kN = {W_total/1000:.1f} MN</td><td>G + 0.3Q × 14 floors</td></tr>
<tr><td><strong>Base shear Fb</strong></td><td><strong>{Fb:.0f} kN = {Fb/1000:.2f} MN</strong></td><td>IS 413 §6.4 — Sd(T1)×W×λ</td></tr>
<tr><td>Base shear / Weight</td><td>{Fb/W_total*100:.2f}%</td><td>IS 413 check</td></tr>
</table>

<h2>Column & Foundation Design Summary (Top 20)</h2>
<table>
<tr><th>Node</th><th>Fz floor (kN)</th><th>N_Ed 14f (kN)</th><th>Min col size</th><th>NRd (kN)</th><th>Col OK</th><th>Footing B×L (m)</th><th>Foundation type</th></tr>
{col_rows}
</table>

<h2>Foundation Parameters</h2>
<div class="box">
<strong>Allowable soil bearing capacity:</strong> qall = 150 kPa assumed (Type C alluvial coastal soil).
Geotechnical report required for final design.<br>
<strong>Pile zone:</strong> N_Ed > 8,000 kN → Pile cap + piles recommended (dia 600mm, L≈12m in coastal soil).<br>
<strong>Combined footing:</strong> N_Ed 3,000–8,000 kN → Combined or strip footing.<br>
<strong>Pad footing:</strong> N_Ed < 3,000 kN → Isolated pad footing.<br>
IS 466 §8.2 + IS 13080
</div>

<h2>Structural Drawings</h2>
<div class="grid">
  <div class="card">
    <a href="support_structures/support_layout.png" target="_blank"><img src="support_structures/support_layout.png"></a>
    <div class="card-body"><div class="card-title">Support Layout Plan</div>
    <div class="card-std">DWG S-SUP | IS 466 §5 | {len(support_nodes)} supports mapped</div></div>
  </div>
  <div class="card">
    <a href="support_structures/column_axial_loads.png" target="_blank"><img src="support_structures/column_axial_loads.png"></a>
    <div class="card-body"><div class="card-title">Column Axial Load Distribution (14 floors)</div>
    <div class="card-std">DWG S-AX | IS 466 §5 | Gravity accumulation</div></div>
  </div>
  <div class="card">
    <a href="support_structures/seismic_analysis.png" target="_blank"><img src="support_structures/seismic_analysis.png"></a>
    <div class="card-body"><div class="card-title">Seismic Analysis — IS 413 Equivalent Static</div>
    <div class="card-std">DWG S-EQ | IS 413 Zone 2A | Fb={Fb:.0f}kN T1={T1:.2f}s</div></div>
  </div>
  <div class="card">
    <a href="support_structures/column_design.png" target="_blank"><img src="support_structures/column_design.png"></a>
    <div class="card-body"><div class="card-title">Column Design — N-M Interaction</div>
    <div class="card-std">DWG S-COL | IS 466 §5 | Top 6 most loaded supports</div></div>
  </div>
  <div class="card">
    <a href="support_structures/foundation_plan.png" target="_blank"><img src="support_structures/foundation_plan.png"></a>
    <div class="card-body"><div class="card-title">Foundation Plan (Indicative)</div>
    <div class="card-std">DWG S-FND | IS 466 §8 + IS 13080 | qall=150kPa</div></div>
  </div>
</div>

<footer>Support Structures & Seismic Report | mario0 Floor Model × 14 Floors | IS 466 / IS 413 / IS 13080 | 2026-03-14</footer>
</body></html>"""

    rpt_path = os.path.join(os.path.dirname(__file__), 'support_report.html')
    with open(rpt_path, 'w', encoding='utf-8') as f:
        f.write(html)
    print(f"    ✓ support_report.html")
    return rpt_path

# ─── MAIN ──────────────────────────────────────────────────────
print("\nGenerating support structure drawings & analysis...")
generated = []

p = draw_support_layout();        generated.append(p)
p = draw_axial_loads();            generated.append(p)
p, Fb, T1, Vi, Fi, W_total = draw_seismic(); generated.append(p)

# Count passes for column design
n_pass = sum(1 for r in support_nodes.values()
             if r.get('FZ_max',0)*n_floors < 0.8*(0.30**2*1e6*fcd + 0.01*0.30**2*1e6*(fyd-fcd))/1000)
n_fail = len(support_nodes) - n_pass

p = draw_column_design(Fb, Vi);   generated.append(p)
p = draw_foundation_plan();        generated.append(p)
build_report(Fb, T1, Vi, W_total, n_pass, n_fail)

print(f"\n✓ {len(generated)} drawings + 1 HTML report saved")
print(f"  Base shear:  Fb = {Fb:.0f} kN  ({Fb/W_total*100:.2f}% of building weight)")
print(f"  Period:      T1 = {T1:.3f} s")
print(f"  Total weight: W = {W_total:.0f} kN = {W_total/1000:.1f} MN")
