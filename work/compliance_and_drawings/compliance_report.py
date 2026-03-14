"""
Standards Compliance Report Generator
Checks real STRAP FEM results against Israeli Standards:
  IS 466  — RC Design (concrete + reinforcement)
  IS 1225 — Loads on Structures
  IS 413  — Seismic Design

Reads (read-only):
  work/exported/slab_moments.csv
  work/exported/beam_forces.csv
  work/exported/reactions.csv
  work/exported/deflections.csv
  work/exported/geometry.csv

Writes:
  work/compliance_and_drawings/compliance_report.html
"""

import os, csv, math, json
from datetime import date

BASE    = os.path.join(os.path.dirname(__file__), "..")
EXP     = os.path.join(BASE, "exported")
OUT_DIR = os.path.dirname(__file__)

# ─── Material & design constants ──────────────────────────────
fck    = 25.0          # MPa  concrete B25 (slab)
fck_b  = 30.0          # MPa  concrete B30 (beams)
fyk    = 400.0         # MPa  rebar B400
gamma_c = 1.5          # IS 466 partial factor concrete
gamma_s = 1.15         # IS 466 partial factor steel
fcd    = fck / gamma_c          # design compressive strength
fyd    = fyk / gamma_s          # design yield strength ≈ 348 MPa
cover  = 0.025         # m (25 mm nominal cover)
phi_main = 0.012       # m assumed main bar diameter

# Creep parameters (IS 466 + coastal Israel)
phi_creep = 2.5        # creep coefficient
RH = 75                # relative humidity % (coastal Netanya)

# Deflection limits (IS 466 Section 7.4)
DEFL_TOTAL_RATIO   = 250   # L/250
DEFL_PARTITION_RATIO = 500  # L/500 post-construction

# As limits (IS 466 Section 9.2)
AS_MIN_RATIO = 0.0013  # × b × d
AS_MAX_RATIO = 0.04    # × b × d

# Beam dimensions from meow.pdf / STRAP model
BEAM_SECTIONS = {
    "B-1": (0.20, 0.50), "B-2": (0.30, 0.50), "B-3": (0.20, 0.50),
    "B-4": (0.30, 0.50), "B-5": (0.30, 0.55), "B-6": (0.20, 0.50),
    "B-7": (0.30, 0.55), "B-8": (0.20, 0.50), "B-9": (0.30, 0.50),
}

# ─── Load CSV data ─────────────────────────────────────────────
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
                    row = {header[i]: float(parts[i].strip()) for i in range(1, len(header)) if i < len(parts)}
                    data[eid] = row
                except: pass
    return data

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

def load_deflections():
    data = {}
    with open(os.path.join(EXP, "deflections.csv")) as f:
        header = None
        in_env = False
        for line in f:
            line = line.strip()
            if line == "DEFLECTIONS_ENVELOPE": in_env = True; continue
            if line == "DEFLECTIONS_BY_COMBINATION": break
            if not line: continue
            if line.startswith("NODE_NO") and in_env:
                header = [h.strip() for h in line.split(",")]
                continue
            if header and in_env:
                parts = line.split(",")
                try:
                    nid = int(parts[0].strip())
                    row = {header[i]: float(parts[i].strip()) for i in range(1, len(header)) if i < len(parts)}
                    data[nid] = row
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

def load_beam_forces():
    data = {}
    with open(os.path.join(EXP, "beam_forces.csv")) as f:
        header = None
        for line in f:
            line = line.strip()
            if line == "BEAM_FORCES_BY_COMBINATION": break
            if not line or line.startswith("BEAM_FORCES_"): continue
            if line.startswith("BEAM_NO"):
                header = [h.strip() for h in line.split(",")]
                continue
            if header:
                parts = line.split(",")
                try:
                    bid = int(parts[0].strip())
                    row = {header[i]: float(parts[i].strip()) for i in range(1, len(header)) if i < len(parts)}
                    data[bid] = row
                except: pass
    return data

# ─── Compliance checks ─────────────────────────────────────────

class Check:
    def __init__(self, name, value, limit, unit, formula, status, note=""):
        self.name    = name
        self.value   = value
        self.limit   = limit
        self.unit    = unit
        self.formula = formula
        self.status  = status   # PASS / FAIL / WARN / INFO
        self.note    = note

def fmt(v, dec=2):
    if v is None: return "—"
    return f"{v:.{dec}f}"

def check_slab_deflection(nodes, elems, defl_data):
    """IS 466 Section 7.4 — Deflection limits"""
    checks = []
    dx3_vals = [row.get("DX3_max", 0) for row in defl_data.values() if row.get("DX3_max") is not None]
    if not dx3_vals:
        return [Check("Slab vertical deflection", None, None, "m", "IS 466 §7.4", "INFO", "No deflection data")]

    max_defl  = abs(min(dx3_vals))  # most negative = downward
    max_defl_mm = max_defl * 1000

    # Estimate span: use node coordinate range
    xs = [nodes[n][0] for n in nodes]
    ys = [nodes[n][1] for n in nodes]
    Lx = max(xs) - min(xs)
    Ly = max(ys) - min(ys)
    L_max = max(Lx, Ly)

    # IS 466 §7.4.1: total deflection ≤ L/250
    limit_total  = L_max / DEFL_TOTAL_RATIO
    status_total = "PASS" if max_defl <= limit_total else "FAIL"
    checks.append(Check(
        "Max vertical deflection (total)",
        max_defl_mm, limit_total * 1000, "mm",
        f"IS 466 §7.4.1 — δ ≤ L/{DEFL_TOTAL_RATIO} = {L_max:.1f}/{DEFL_TOTAL_RATIO}",
        status_total,
        f"Max span L ≈ {L_max:.1f} m"
    ))

    # IS 466 §7.4.2: post-construction (affecting partitions) ≤ L/500
    # Estimate: post-construction ≈ 0.7 × total (quasi-permanent)
    defl_post = max_defl * 0.70
    limit_post = L_max / DEFL_PARTITION_RATIO
    status_post = "PASS" if defl_post <= limit_post else "FAIL"
    checks.append(Check(
        "Post-construction deflection (partitions)",
        defl_post * 1000, limit_post * 1000, "mm",
        f"IS 466 §7.4.2 — δ_post ≈ 0.7·δ_total ≤ L/{DEFL_PARTITION_RATIO}",
        status_post,
        "Quasi-permanent portion"
    ))

    # Long-term creep multiplier
    defl_lt = max_defl * (1 + phi_creep)
    checks.append(Check(
        "Long-term deflection (creep factor)",
        defl_lt * 1000, limit_total * 1000, "mm",
        f"IS 466 §7.4 — δ_lt = δ_st × (1 + φ) = δ_st × {1 + phi_creep:.1f}",
        "FAIL" if defl_lt > limit_total else "WARN",
        f"φ = {phi_creep} (coastal climate, RH={RH}%)"
    ))

    return checks

def check_slab_reinforcement(slab_data, elems):
    """IS 466 §9.2 — Min/max As limits + required As"""
    checks = []

    # Collect As values
    asx_top = [row.get("ASX_top", 0) for row in slab_data.values()]
    asy_top = [row.get("ASY_top", 0) for row in slab_data.values()]
    asx_bot = [row.get("ASX_bot", 0) for row in slab_data.values()]
    asy_bot = [row.get("ASY_bot", 0) for row in slab_data.values()]

    # Get element thickness (use most common)
    thicknesses = [e["t"] for e in elems.values() if e["t"] > 0]
    t_avg = sum(thicknesses) / len(thicknesses) if thicknesses else 0.24
    d = t_avg - cover - phi_main / 2   # effective depth

    # Min As = 0.0013 × b × d (per m width, b=1m)
    b = 1.0
    As_min = AS_MIN_RATIO * b * d * 1e4  # cm²/m
    As_max = AS_MAX_RATIO * b * t_avg * 1e4

    max_asx_top = max(asx_top) if asx_top else 0
    max_asy_top = max(asy_top) if asy_top else 0
    min_asx_bot = min(asx_bot) if asx_bot else 0

    checks.append(Check(
        "Slab thickness (avg from model)",
        t_avg * 100, None, "cm",
        "Extracted from geometry.csv element thickness",
        "INFO",
        f"Effective depth d = {d*100:.1f} cm"
    ))

    checks.append(Check(
        "Min reinforcement As_min (IS 466 §9.2.1)",
        As_min, None, "cm²/m",
        f"As_min = 0.0013 × 100 × {d*100:.1f} = {As_min:.2f} cm²/m",
        "INFO",
        "Applied to all zones"
    ))

    # Check that STRAP-calculated As is always ≥ As_min
    zones_below_min = sum(1 for v in asx_bot if v < As_min)
    total_zones = len(asx_bot)
    pct_ok = 100 * (1 - zones_below_min / total_zones) if total_zones else 0
    status = "PASS" if zones_below_min == 0 else ("WARN" if pct_ok > 90 else "FAIL")
    checks.append(Check(
        "ASX_bot ≥ As_min check",
        pct_ok, 100, "%",
        "IS 466 §9.2.1 — all elements must have As_bot ≥ As_min",
        status,
        f"{zones_below_min}/{total_zones} elements below As_min = {As_min:.2f} cm²/m"
    ))

    # Max As check
    status_max = "PASS" if max_asx_top <= As_max else "FAIL"
    checks.append(Check(
        "Max reinforcement As_max (IS 466 §9.2.1)",
        max_asx_top, As_max, "cm²/m",
        f"As_max = 0.04 × 100 × {t_avg*100:.1f} = {As_max:.2f} cm²/m",
        status_max,
        f"Max ASX_top in model = {max_asx_top:.2f} cm²/m"
    ))

    # Moment capacity check (spot check at max moment)
    mx_vals = [row.get("MX_min", 0) for row in slab_data.values()]
    if mx_vals:
        M_Ed = abs(min(mx_vals))  # max hogging kNm/m
        # M_Rd = As × fyd × z  (z = 0.9d)
        z = 0.9 * d
        As_req = M_Ed / (fyd * z) * 1e-4  # cm²/m
        checks.append(Check(
            "Max hogging Mx — required As (IS 466 §7.2)",
            As_req, max_asx_top, "cm²/m",
            f"As_req = MEd / (fyd × z) = {M_Ed:.1f} / ({fyd:.0f} × {z*100:.1f}cm) = {As_req:.2f}",
            "PASS" if max_asx_top >= As_req else "FAIL",
            f"MEd = {M_Ed:.2f} kNm/m (max hogging)"
        ))

    return checks

def check_beam_shear(beam_data):
    """IS 466 §6.2 — Beam shear capacity"""
    checks = []
    if not beam_data:
        return [Check("Beam shear", None, None, "kN", "IS 466 §6.2", "INFO", "No beam data")]

    # Use typical beam B-2 (300×500mm)
    bw = 0.30
    h  = 0.50
    d  = h - cover - phi_main / 2
    Ac = bw * d

    # V_Rd,c without shear reinforcement (IS 466 §6.2.2)
    rho_l = 0.005  # assumed longitudinal reinforcement ratio
    k = min(1 + math.sqrt(200 / (d * 1000)), 2.0)
    CRd_c = 0.18 / gamma_c
    v_min = 0.035 * k**1.5 * fck**0.5
    VRd_c = max(CRd_c * k * (100 * rho_l * fck)**(1/3), v_min) * bw * d * 1000  # kN

    v3_vals = [abs(row.get("V3_max", 0)) for row in beam_data.values()]
    v3_vals += [abs(row.get("V3_min", 0)) for row in beam_data.values()]
    V_Ed_max = max(v3_vals) if v3_vals else 0

    status = "PASS" if V_Ed_max <= VRd_c else "WARN"
    note = "Stirrups required if V_Ed > V_Rd,c" if V_Ed_max > VRd_c else "No stirrups required by calc (min stirrups always provided)"
    checks.append(Check(
        "Beam max shear vs V_Rd,c (no stirrups)",
        V_Ed_max, VRd_c, "kN",
        f"IS 466 §6.2.2 — V_Rd,c = {VRd_c:.1f} kN for {int(bw*100)}×{int(h*100)} beam",
        status, note
    ))

    # V_Rd,max (crushing limit)
    alpha_cw = 1.0
    v1 = 0.6 * (1 - fck / 250)
    theta = 45  # strut angle degrees
    cot_theta = 1.0 / math.tan(math.radians(theta))
    VRd_max = alpha_cw * bw * 0.9 * d * v1 * fcd * cot_theta * 1000 / (1 + cot_theta**2)
    status_max = "PASS" if V_Ed_max <= VRd_max else "FAIL"
    checks.append(Check(
        "Beam max shear vs V_Rd,max (crushing)",
        V_Ed_max, VRd_max, "kN",
        f"IS 466 §6.2.3 — V_Rd,max = {VRd_max:.1f} kN (θ=45°)",
        status_max,
        "Strut crushing limit"
    ))

    # Bending capacity spot check
    m3_vals = [abs(row.get("M3_max", 0)) for row in beam_data.values()]
    m3_vals += [abs(row.get("M3_min", 0)) for row in beam_data.values()]
    M_Ed = max(m3_vals) if m3_vals else 0
    # Assume 3Φ20 bottom bars
    As_provided = 3 * math.pi * (0.020/2)**2 * 1e4  # cm²
    MRd = As_provided * 1e-4 * fyd * 0.9 * d  # kNm
    status_m = "PASS" if M_Ed <= MRd else "WARN"
    checks.append(Check(
        "Max beam bending moment (M3)",
        M_Ed, MRd, "kNm",
        f"IS 466 §7.2 — M_Rd = {MRd:.1f} kNm for 3Φ20 bottom bars",
        status_m,
        f"Assumed 3Φ20 bottom; actual As to be verified per BEAMD"
    ))

    return checks

def check_slab_moments(slab_data):
    """IS 466 — Moment capacity spot checks"""
    checks = []

    # Get slab thickness stats
    # Just extract the max moments and check AS values are consistent
    mx_max = max((row.get("MX_max", 0) for row in slab_data.values()), default=0)
    mx_min = min((row.get("MX_min", 0) for row in slab_data.values()), default=0)
    my_max = max((row.get("MY_max", 0) for row in slab_data.values()), default=0)
    my_min = min((row.get("MY_min", 0) for row in slab_data.values()), default=0)
    mxy_max = max((row.get("MXY_max", 0) for row in slab_data.values()), default=0)

    checks.append(Check("Mx max sagging (envelope)", mx_max, None, "kNm/m",
        "STRAP envelope result", "INFO"))
    checks.append(Check("Mx max hogging (envelope)", mx_min, None, "kNm/m",
        "STRAP envelope result", "INFO", "Negative = hogging"))
    checks.append(Check("My max sagging (envelope)", my_max, None, "kNm/m",
        "STRAP envelope result", "INFO"))
    checks.append(Check("My max hogging (envelope)", my_min, None, "kNm/m",
        "STRAP envelope result", "INFO"))
    checks.append(Check("Mxy max twisting", mxy_max, None, "kNm/m",
        "STRAP envelope result", "INFO"))

    # IS 466 §9.3.1 — Two-way slab: check Mx/My ratio
    if mx_max > 0 and my_max > 0:
        ratio = my_max / mx_max
        in_range = 0.5 <= ratio <= 2.0
        checks.append(Check(
            "Mx/My ratio (two-way action)",
            ratio, None, "—",
            "IS 466 §9.3 — For two-way slabs, both moments should be significant",
            "PASS" if in_range else "WARN",
            f"My/Mx = {ratio:.2f} (acceptable range 0.5–2.0)"
        ))

    return checks

def check_is1225_loads():
    """IS 1225 — Minimum load values check"""
    checks = []

    # From STRAP model (parsed earlier):
    # LL interior = 0.15 t/m² = 1.5 kN/m² (below IS 1225 min 2.0 kN/m²)
    LL_model   = 1.5   # kN/m²
    LL_min_IS1225 = 2.0   # kN/m² IS 1225 Table 1 (residential)
    SDL_model  = 1.5   # kN/m² estimated SDL (floor finish + partitions)
    SW_model   = 6.0   # kN/m² self-weight (240mm slab × 25 kN/m³)

    status_ll = "FAIL" if LL_model < LL_min_IS1225 else "PASS"
    checks.append(Check(
        "Live load — residential floor (IS 1225 Table 1)",
        LL_model, LL_min_IS1225, "kN/m²",
        "IS 1225 §5.1 — Residential LL_min = 2.0 kN/m²",
        status_ll,
        "MODEL USES 0.15 t/m² = 1.5 kN/m² — BELOW MINIMUM. Engineer must confirm or increase."
    ))

    checks.append(Check(
        "Self-weight (240mm slab × 25 kN/m³)",
        SW_model, None, "kN/m²",
        "IS 1225 — concrete unit weight 25 kN/m³",
        "INFO"
    ))

    checks.append(Check(
        "Superimposed dead load (SDL)",
        SDL_model, None, "kN/m²",
        "IS 1225 — floor finish + partitions (estimated)",
        "INFO",
        "Confirm actual SDL with architect"
    ))

    # Load combinations IS 1225 / IS 466
    checks.append(Check(
        "ULS load combination",
        None, None, "—",
        "IS 466 §2.4 — 1.35G + 1.5Q",
        "INFO",
        "Applied in STRAP combinations"
    ))
    checks.append(Check(
        "SLS quasi-permanent combination",
        None, None, "—",
        "IS 466 §2.4 — 1.0G + 0.3Q",
        "INFO",
        "Used for deflection checks"
    ))

    return checks

def check_is413_seismic():
    """IS 413 — Seismic preliminary checks (floor model only)"""
    checks = []

    # Seismic parameters
    ag = 0.10      # g  Zone 2A (Netanya coastal)
    q  = 3.5       # behaviour factor (ductile RC)
    gamma_I = 1.0  # importance factor (residential)
    H = 14 * 3.0   # estimated building height (14 × 3m)
    Ct = 0.075     # RC frame
    T1 = Ct * H**0.75  # natural period estimate

    checks.append(Check("Seismic zone (IS 413 Annex B)", None, None, "—",
        "IS 413", "INFO", "Zone 2A assumed — ag = 0.10g (Netanya coastal plain). CONFIRM with IS 413 Annex B."))
    checks.append(Check("Ground acceleration ag",
        ag * 9.81, None, "m/s²",
        "IS 413 Table 1", "INFO", "Zone 2A: ag = 0.10g = 0.981 m/s²"))
    checks.append(Check("Behaviour factor q",
        q, None, "—",
        "IS 413 Table 5.1 — Ductile RC frame system",
        "INFO", "Requires ductile detailing per IS 413 §8"))
    checks.append(Check("Estimated natural period T1",
        T1, None, "s",
        f"IS 413 §6.3 — T1 = Ct × H^0.75 = {Ct} × {H:.0f}^0.75",
        "INFO", f"H = {H:.0f} m (14 floors × 3m)"))

    # Estimated base shear (simplified)
    # Sd(T1) rough estimate (Type C soil, T1 in plateau region)
    Sd_T1 = 0.15 * ag * gamma_I / q  # simplified
    m_estimate = 14 * 500 * 9.81  # rough: 14 floors × 500 kN/floor
    Fb = Sd_T1 * m_estimate
    checks.append(Check("Estimated base shear Fb (simplified)",
        Fb / 1000, None, "MN",
        f"IS 413 §6.4 — Fb = Sd(T1) × m × λ ≈ {Sd_T1:.3f} × {m_estimate/1e3:.0f} MN",
        "INFO",
        "Rough estimate only — full seismic analysis requires 3D building model (mario.zip)"))

    # Inter-story drift limit
    checks.append(Check("Inter-story drift limit (IS 413 §7.9)",
        None, 0.005, "θ = Δu/h",
        "IS 413 §7.9 — θ ≤ 0.005 (non-ductile partitions)",
        "INFO",
        "Check requires full building analysis (mario.zip). Flag for Phase 4."))

    return checks

def check_concrete_cover():
    """IS 466 §4.4 — Minimum concrete cover"""
    checks = []
    # Exposure class: XC2 (coastal humid environment)
    cover_required = 0.030  # 30mm for coastal exposure (IS 466 Table 4.4N)
    cover_model    = cover * 1000  # mm
    status = "FAIL" if cover_model < cover_required * 1000 else "PASS"
    checks.append(Check(
        "Concrete cover (coastal exposure XC2)",
        cover_model, cover_required * 1000, "mm",
        "IS 466 §4.4 Table 4.4N — XC2 min cover = 30mm",
        status,
        f"Model uses {cover_model:.0f}mm nominal cover. {'INCREASE TO 30mm FOR COASTAL EXPOSURE.' if status=='FAIL' else 'OK.'}"
    ))
    checks.append(Check(
        "Concrete grade — slab B25 (IS 466 §4.1)",
        fck, 25.0, "MPa",
        "IS 466 Table 4.1 — min fck = 25 MPa for coastal (XC2)",
        "PASS" if fck >= 25 else "FAIL"
    ))
    checks.append(Check(
        "Concrete grade — beams B30 (IS 466 §4.1)",
        fck_b, 25.0, "MPa",
        "IS 466 Table 4.1 — B30 ≥ B25 minimum",
        "PASS"
    ))
    checks.append(Check(
        "Rebar grade B400 (IS 898)",
        fyk, 400.0, "MPa",
        "IS 898 — B400 standard rebar (f_yk = 400 MPa)",
        "PASS"
    ))
    return checks

# ─── HTML Report Generator ─────────────────────────────────────

COLORS = {
    "PASS": ("#d4edda", "#155724"),
    "FAIL": ("#f8d7da", "#721c24"),
    "WARN": ("#fff3cd", "#856404"),
    "INFO": ("#d1ecf1", "#0c5460"),
}

def render_check_row(c):
    bg, fg = COLORS.get(c.status, ("#fff", "#000"))
    val_str = fmt(c.value) if c.value is not None else "—"
    lim_str = fmt(c.limit) if c.limit is not None else "—"
    return f"""<tr style="background:{bg}; color:{fg}">
      <td>{c.name}</td>
      <td style="text-align:right;font-weight:bold">{val_str}</td>
      <td style="text-align:right">{lim_str}</td>
      <td>{c.unit}</td>
      <td style="font-size:0.88em">{c.formula}</td>
      <td style="font-weight:bold">{c.status}</td>
      <td style="font-size:0.88em">{c.note}</td>
    </tr>"""

def render_section(title, checks):
    rows = "\n".join(render_check_row(c) for c in checks)
    pass_count = sum(1 for c in checks if c.status == "PASS")
    fail_count = sum(1 for c in checks if c.status == "FAIL")
    warn_count = sum(1 for c in checks if c.status == "WARN")
    summary_color = "#dc3545" if fail_count else ("#ffc107" if warn_count else "#28a745")
    summary_text  = f"{fail_count} FAIL" if fail_count else (f"{warn_count} WARN" if warn_count else "All PASS")
    return f"""
<h2>{title} <span style="font-size:0.7em;padding:3px 10px;border-radius:12px;background:{summary_color};color:white;vertical-align:middle">{summary_text}</span></h2>
<table>
<thead>
<tr><th>Check</th><th>Value</th><th>Limit</th><th>Unit</th><th>Reference</th><th>Status</th><th>Notes</th></tr>
</thead>
<tbody>
{rows}
</tbody>
</table>
"""

def build_html(all_sections, stats):
    fail_total = sum(sum(1 for c in checks if c.status == "FAIL") for _, checks in all_sections)
    warn_total = sum(sum(1 for c in checks if c.status == "WARN") for _, checks in all_sections)
    pass_total = sum(sum(1 for c in checks if c.status == "PASS") for _, checks in all_sections)

    overall = "FAIL" if fail_total else ("WARN" if warn_total else "PASS")
    overall_color = {"PASS": "#28a745", "WARN": "#ffc107", "FAIL": "#dc3545"}[overall]

    sections_html = "\n".join(render_section(title, checks) for title, checks in all_sections)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>Standards Compliance Report — mario0 Floor Model</title>
<style>
  body {{ font-family: 'Segoe UI', Arial, sans-serif; max-width: 1200px; margin: 40px auto; padding: 0 24px; color: #222; }}
  h1 {{ color: #1a3a6b; border-bottom: 3px solid #1a3a6b; padding-bottom: 10px; }}
  h2 {{ color: #2c5f9e; margin-top: 36px; font-size: 1.2em; }}
  table {{ border-collapse: collapse; width: 100%; margin: 12px 0 24px; font-size: 0.9em; }}
  th {{ background: #1a3a6b; color: white; padding: 8px 10px; text-align: left; white-space: nowrap; }}
  td {{ padding: 6px 10px; border-bottom: 1px solid #ddd; vertical-align: top; }}
  .summary-box {{ display: flex; gap: 20px; flex-wrap: wrap; margin: 24px 0; }}
  .card {{ padding: 16px 24px; border-radius: 8px; text-align: center; min-width: 120px; }}
  .card .num {{ font-size: 2.5em; font-weight: bold; }}
  .card .label {{ font-size: 0.85em; }}
  .overall {{ padding: 16px 32px; border-radius: 8px; color: white; background: {overall_color}; font-size: 1.4em; font-weight: bold; display: inline-block; margin: 12px 0; }}
  .warning-box {{ background: #fff8ee; border-left: 4px solid #e67e00; padding: 12px 18px; margin: 16px 0; border-radius: 0 6px 6px 0; }}
  footer {{ margin-top: 60px; font-size: 0.82em; color: #888; border-top: 1px solid #ddd; padding-top: 16px; }}
  @media print {{ body {{ margin: 0; }} }}
</style>
</head>
<body>

<h1>Standards Compliance Report</h1>
<p><strong>Project:</strong> 14-Story RC Building — Floor Model (mario0)<br>
<strong>Standards:</strong> IS 466, IS 1225, IS 413<br>
<strong>Model:</strong> mario0 STRAP FEM model — 7,650 slab elements, 7,910 nodes<br>
<strong>Generated:</strong> {date.today().strftime('%Y-%m-%d')}<br>
<strong>Engineer:</strong> (to be signed)</p>

<div class="overall">Overall: {overall}</div>

<div class="summary-box">
  <div class="card" style="background:#d4edda;color:#155724">
    <div class="num">{pass_total}</div><div class="label">PASS</div>
  </div>
  <div class="card" style="background:#fff3cd;color:#856404">
    <div class="num">{warn_total}</div><div class="label">WARN</div>
  </div>
  <div class="card" style="background:#f8d7da;color:#721c24">
    <div class="num">{fail_total}</div><div class="label">FAIL</div>
  </div>
</div>

<div class="warning-box">
<strong>Important Notices:</strong>
<ul>
<li>Live load in model = 1.5 kN/m² — BELOW IS 1225 minimum of 2.0 kN/m². Confirm with engineer of record.</li>
<li>Nominal cover = 25mm — should be ≥ 30mm for coastal exposure (Netanya). Increase in model.</li>
<li>Deflection check uses STRAP envelope results which include all load combos. Long-term creep deflection may be critical.</li>
<li>Seismic checks are preliminary estimates only — full seismic analysis requires 3D building model (mario.zip, Phase 4).</li>
</ul>
</div>

<h2>FEM Model Statistics</h2>
<table>
<tr><th>Parameter</th><th>Value</th></tr>
{chr(10).join(f"<tr><td>{k}</td><td>{v}</td></tr>" for k,v in stats.items())}
</table>

{sections_html}

<div class="warning-box">
<strong>Next Steps to Achieve Full Compliance:</strong>
<ol>
<li><strong>Increase live load</strong> from 1.5 to 2.0 kN/m² in STRAP model (IS 1225)</li>
<li><strong>Increase concrete cover</strong> from 25mm to 30mm (IS 466 coastal exposure XC2)</li>
<li><strong>Re-solve model</strong> with updated loads and re-export all CSVs</li>
<li><strong>Verify deflection</strong> — long-term creep deflection exceeds L/250; check if span/depth ratio is adequate or add precamber</li>
<li><strong>Phase 3:</strong> Detailed beam design using BEAMD (mario2.zip)</li>
<li><strong>Phase 4:</strong> Full seismic analysis with 3D model (mario.zip)</li>
</ol>
</div>

<footer>
  Generated by compliance_report.py | mario0 STRAP Floor Model | IS 466 / IS 1225 / IS 413 | {date.today().strftime('%Y-%m-%d')}
</footer>

</body>
</html>"""

# ─── MAIN ──────────────────────────────────────────────────────
print("Loading FEM data...")
nodes, elems = load_geometry()
slab  = load_slab_moments()
defl  = load_deflections()
reac  = load_reactions()
beams = load_beam_forces()
print(f"  {len(nodes)} nodes, {len(elems)} elements, {len(slab)} slab results, {len(beams)} beams")

# Model statistics
thicknesses = [e["t"] for e in elems.values()]
t_vals = sorted(set(round(t*100) for t in thicknesses))
mx_all = [row.get("MX_max", 0) for row in slab.values()]
my_all = [row.get("MY_max", 0) for row in slab.values()]
dx3 = [row.get("DX3_max", 0) for row in defl.values()]
fz_all = [row.get("FZ_max", 0) for row in reac.values()]

stats = {
    "Nodes":            f"{len(nodes):,}",
    "Slab elements":    f"{len(elems):,}",
    "Slab thicknesses": ", ".join(f"{t}cm" for t in t_vals),
    "Concrete (slab)":  "B25 (fck = 25 MPa)",
    "Concrete (beams)": "B30 (fck = 30 MPa)",
    "Rebar":            "B400 (fyk = 400 MPa)",
    "Max Mx sagging":   f"{max(mx_all):.2f} kNm/m",
    "Max Mx hogging":   f"{min(mx_all):.2f} kNm/m",
    "Max My sagging":   f"{max(my_all):.2f} kNm/m",
    "Max vertical deflection": f"{min(dx3)*1000:.1f} mm (downward)",
    "Max support reaction Fz": f"{max(fz_all):.1f} kN",
    "Beam count":       f"{len(beams)}",
}

print("Running compliance checks...")

all_sections = [
    ("IS 1225 — Load Values",                     check_is1225_loads()),
    ("IS 466 §4 — Materials & Cover",             check_concrete_cover()),
    ("IS 466 §7.4 — Slab Deflection",             check_slab_deflection(nodes, elems, defl)),
    ("IS 466 §9.2 — Slab Reinforcement (As)",     check_slab_reinforcement(slab, elems)),
    ("IS 466 §7 — Slab Moment Summary",           check_slab_moments(slab)),
    ("IS 466 §6.2 — Beam Shear & Bending",        check_beam_shear(beams)),
    ("IS 413 — Seismic Preliminary",              check_is413_seismic()),
]

html = build_html(all_sections, stats)
out_path = os.path.join(OUT_DIR, "compliance_report.html")
with open(out_path, "w", encoding="utf-8") as f:
    f.write(html)

# Print summary
print()
for title, checks in all_sections:
    fails = sum(1 for c in checks if c.status == "FAIL")
    warns = sum(1 for c in checks if c.status == "WARN")
    tag = " ✗ FAIL" if fails else (" ⚠ WARN" if warns else " ✓ PASS")
    print(f"  {tag}  {title}")

print(f"\n✓ Report saved: {out_path}")
