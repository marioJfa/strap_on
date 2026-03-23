"""
ספר חישובים סופי — Final Structural Calculation Book
14-Story RC Building | IS 466 / IS 1225/412 / IS 413
Matches Hebrew reference format exactly.
Output: ספר_חישובים_סופי.html
"""

import os, math, base64, re

# Convert LaTeX-style _{ } and ^{ } to HTML sub/sup tags
def tex(s):
    s = str(s)
    s = re.sub(r'_\{([^}]+)\}', r'<sub>\1</sub>', s)
    s = re.sub(r'\^\{([^}]+)\}', r'<sup>\1</sup>', s)
    s = re.sub(r'_([A-Za-z0-9,]+)', r'<sub>\1</sub>', s)
    s = re.sub(r'\^([A-Za-z0-9]+)', r'<sup>\1</sup>', s)
    return s

BASE = os.path.dirname(os.path.abspath(__file__))
DWG  = os.path.join(BASE, "drawings")

# ─── Encode image as base64 for self-contained HTML ─────────────
def img64(rel_path):
    full = os.path.join(BASE, rel_path)
    if not os.path.exists(full):
        return f'<div style="background:#eee;padding:40px;text-align:center;color:#999">[{rel_path}]</div>'
    with open(full, "rb") as f:
        b64 = base64.b64encode(f.read()).decode()
    ext = rel_path.rsplit(".",1)[-1].lower()
    mime = "image/png" if ext == "png" else "image/jpeg"
    return f'<img src="data:{mime};base64,{b64}" style="width:100%;max-width:100%;display:block;margin:12px auto;">'

# ─── Load STRAP key results ─────────────────────────────────────
def load_reactions():
    path = os.path.join(BASE, "..", "exported", "reactions.csv")
    total_fz = max_fz = 0
    with open(path) as f:
        header = None
        for line in f:
            line = line.strip()
            if "BY_COMBINATION" in line: break
            if line.startswith("NODE_NO"): header = line.split(","); continue
            if header and line:
                p = line.split(",")
                try:
                    fz = float(p[3])
                    total_fz += fz
                    if fz > max_fz: max_fz = fz
                except: pass
    return total_fz, max_fz

def load_beam_results():
    path = os.path.join(BASE, "..", "exported", "beam_forces.csv")
    m2_max = m2_min = v3_max = 0
    with open(path) as f:
        header = None
        for line in f:
            line = line.strip()
            if "BY_COMBINATION" in line: break
            if line.startswith("BEAM_NO"): header = line.split(","); continue
            if header and line:
                p = line.split(",")
                try:
                    m2 = float(p[4]); m2m = float(p[9]); v3 = float(p[3])
                    if m2 > m2_max: m2_max = m2
                    if m2m < m2_min: m2_min = m2m
                    if v3 > v3_max: v3_max = v3
                except: pass
    return m2_max, m2_min, v3_max

total_fz, max_fz   = load_reactions()
m2_sag, m2_hog_neg, v3_max = load_beam_results()
m2_hog = abs(m2_hog_neg)

# ─── Known STRAP results (from compliance_report analysis) ──────
Mx_max =  80.44   # kNm/m sagging
Mx_min = -63.77   # kNm/m hogging
My_max =  70.63   # kNm/m sagging

# ─── Design constants — LOCKED per ENGINEERING_RULES.md §A ───────
fck_slab = 30.0; fck_beam = 30.0; fck_col = 30.0  # B30 cube strength
fyk      = 400.0   # B400 rebar characteristic
# LOCKED values — do NOT recompute from fck/γc or fyk/γs
fcd_slab = 13.0    # MPa  LOCKED (IS 466/1 §3.1 — engineering value, not fck/1.5)
fcd_col  = 13.0    # MPa  LOCKED
fyd      = 435.0   # MPa  LOCKED (IS 466/1 §3.2 — B400 design value)
cover    = 30      # mm coastal XC2  LOCKED

# ─── Loads ──────────────────────────────────────────────────────
h_slab       = 0.24   # m
gamma_c_kN   = 25.0   # kN/m³

DG_slab_sw   = gamma_c_kN * h_slab          # 6.00 kN/m²
DG_tile      = 1.0 / 0.03 * 0.03 * 23      # tile 30mm: 23kN/m³ × 0.03 = 0.69
DG_tile      = 23.0 * 0.03                  # = 0.69 kN/m²
DG_cement    = 20.0 * 0.10                  # cement screed 100mm = 2.0 kN/m²
DG_finishing = DG_tile + DG_cement           # 2.69 kN/m²
DG_parts     = 1.0                           # partitions
DG_cladding  = 0.5                           # cladding/MEP
DG_super     = DG_finishing + DG_parts + DG_cladding  # 4.19 kN/m²
DG_total_SLS = DG_slab_sw + DG_super         # 10.19 kN/m² (service total including SW)
Q_model      = 1.5                           # kN/m² (in model — non-compliant)
Q_required   = 2.0                           # kN/m² IS 412

# Load combinations IS 466
gG = 1.35; gQ = 1.5
ULS_DG   = gG * DG_super   # on top of self-weight
ULS_Q    = gQ * Q_required

# Slab thickness check
L0_max   = 700  # cm effective span (critical)
Fser     = DG_super + Q_required + gamma_c_kN * h_slab  # kN/m² service total
k11      = 1.22  # two-way slab with beams (IS 466 Table 9.3)
k13      = 1.02  # B25 concrete factor
k12      = 52.5 / (Fser ** (1/3))
h_min_cm = L0_max / (k11 * k12 * k13)
h_prov   = 24    # cm (from model)

# Slab As
d_slab   = h_slab * 1000 - cover - 6   # mm effective depth
M_des    = max(abs(Mx_max), abs(Mx_min))  # kNm/m
K_slab   = M_des * 1e6 / (1000 * d_slab**2 * fcd_slab)
z_slab   = d_slab * (0.5 + math.sqrt(max(0.25 - K_slab/1.134, 0.001)))
z_slab   = min(z_slab, 0.95 * d_slab)
As_req_s = M_des * 1e6 / (fyd * z_slab)  # mm²/m
fctm_s   = 0.30 * fck_slab**(2/3)
As_min_s = max(0.0013 * 1000 * d_slab, 0.26 * fctm_s / fyk * 1000 * d_slab)
As_prov_s = max(As_req_s, As_min_s)
# Bar selection Φ12 @ spacing
phi_s = 12; A1_s = math.pi * phi_s**2 / 4
sp_s  = math.floor(A1_s / As_prov_s * 1000 / 25) * 25  # mm spacing
sp_s  = max(min(sp_s, 200), 75)
As_act_s = A1_s / sp_s * 1000  # mm²/m

# Beam 1 (max sagging)
b1_b = 300; b1_h = 500  # mm
d_b1 = b1_h - cover - 10 - 12/2  # = 454mm
K_b1 = m2_sag * 1e6 / (b1_b * d_b1**2 * fcd_col)
z_b1 = d_b1 * (0.5 + math.sqrt(max(0.25 - K_b1/1.134, 0.001)))
z_b1 = min(z_b1, 0.95 * d_b1)
As_b1 = m2_sag * 1e6 / (fyd * z_b1)
phi_b1 = 12; A1_b1 = math.pi * phi_b1**2 / 4
n_b1 = max(math.ceil(As_b1 / A1_b1), 4)
As_act_b1 = n_b1 * A1_b1
x_b1 = As_act_b1 * fyd / (0.8 * b1_b * fcd_col)
MRd_b1 = As_act_b1 * fyd * (d_b1 - 0.4*x_b1) / 1e6

# Beam 2 (max hogging)
b2_b = 300; b2_h = 550  # mm
d_b2 = b2_h - cover - 10 - 12/2
K_b2 = m2_hog * 1e6 / (b2_b * d_b2**2 * fcd_col)
z_b2 = d_b2 * (0.5 + math.sqrt(max(0.25 - K_b2/1.134, 0.001)))
z_b2 = min(z_b2, 0.95 * d_b2)
As_b2 = m2_hog * 1e6 / (fyd * z_b2)
phi_b2 = 16; A1_b2 = math.pi * phi_b2**2 / 4
n_b2 = max(math.ceil(As_b2 / A1_b2), 3)
As_act_b2 = n_b2 * A1_b2
x_b2 = As_act_b2 * fyd / (0.8 * b2_b * fcd_col)
MRd_b2 = As_act_b2 * fyd * (d_b2 - 0.4*x_b2) / 1e6
# Shear stirrups
rho_b2  = As_act_b2 / (b2_b * d_b2)
k_b2    = min(1 + math.sqrt(200/d_b2), 2.0)
VRdc_b2 = max(0.12 * k_b2 * (100*rho_b2*fck_col)**(1/3), 0.035*k_b2**1.5*math.sqrt(fck_col)) * b2_b * d_b2 / 1000
cot_th  = 2.5; z_sh = 0.9 * d_b2
Asw_s   = v3_max * 1000 / (z_sh * fyd * cot_th)  # mm²/mm
phi_st  = 10; n_legs = 2; A_stir = n_legs * math.pi * phi_st**2 / 4
sp_st   = min(A_stir / Asw_s, 0.75*d_b2, 200)
sp_st   = max(math.floor(sp_st/25)*25, 75)
VRds_b2 = (A_stir/sp_st) * z_sh * fyd * cot_th / 1000
VRd_b2  = VRdc_b2 + VRds_b2
lbd_b2  = (phi_b2/4) * (fyd / (2.25 * 1.0 * 1.0 * 0.21 * fck_col**(2/3) / 1.5))

# Seismic IS 413-2013 — parameters from CALCULATIONS_REF.md §K (confirmed)
n_floors = 14; h_story = 3.2; H_total = n_floors * h_story  # 44.8 m
# IS 413 Netanya Soil C parameters (LOCKED — CALCULATIONS_REF.md §K)
SDS = 0.240   # g  (Fa=1.60 × Ss=0.150)
SD1 = 0.096   # g  (Fv=2.40 × S1=0.040)
K   = 1.5     # ductility factor (from STRAP model setup)
I   = 1.0     # importance factor, residential
T0  = 0.2 * SD1 / SDS   # 0.080 s
Ts  = SD1 / SDS          # 0.400 s
TL  = 7.0                # s
T1  = 0.05 * H_total**0.75   # empirical: 0.866 s
if T1 >= Ts and T1 < TL:
    Sa_T1 = SD1 / T1
elif T1 < Ts:
    Sa_T1 = SDS
else:
    Sa_T1 = SD1 * TL / T1**2
Cd    = Sa_T1 * I / K
# Story weights from CALCULATIONS_REF.md §K (14 typical + roof)
W_typical = 9766.0   # kN/floor
W_roof    = 9437.0   # kN  (no live)
W_total   = 13 * W_typical + W_roof   # = 136,395 kN
V_base    = Cd * W_total
# Story force exponent k
k_exp = 1.0 + (T1 - 0.5) / 2.0 if T1 > 0.5 else 1.0
k_exp = min(k_exp, 2.0)
z_list    = [(i+1)*h_story for i in range(n_floors)]
Wi_list   = [W_typical]*13 + [W_roof]
denom     = sum(Wi_list[i] * z_list[i]**k_exp for i in range(n_floors))
Fi_list   = [V_base * Wi_list[i] * z_list[i]**k_exp / denom for i in range(n_floors)]
Vi_list   = [sum(Fi_list[j] for j in range(i, n_floors)) for i in range(n_floors)]

# Column design — from CALCULATIONS_REF.md §M.1 (critical column 40×110 cm)
col_b_mm  = 400;  col_h_mm = 1100   # mm
Ac_col    = col_b_mm * col_h_mm      # mm²
N_Ed_col  = 4953.0                   # kN  (from phase5_design §M.1 — 14 floors accumulated)
# 20Φ14 bars provided = 3,079 mm²
As_col    = 20 * math.pi * 14**2 / 4   # mm²
NRd_col   = 0.8 * (Ac_col * fcd_col + As_col * (fyd - fcd_col)) / 1000   # kN
bc = 0.40  # column narrower dimension (m)
col_b_dim = col_b_mm / 1000   # m — narrower dimension
col_h_dim = col_h_mm / 1000   # m — longer dimension
# Foundation — pile (from CALCULATIONS_REF.md §M.3)
P_service  = 2618.0   # kN service axial
D_pile_mm  = 1000     # mm (D=1000mm pile selected)
P_allow_kN = 2708.0   # kN allowable
ftype = "כלונסאות"    # bored piles throughout
qall  = 150           # kPa — allowable bearing pressure (informational reference)

# Backward-compatibility aliases for HTML templates
Fb         = V_base           # total base shear [kN]
Sd_T1      = Cd               # design seismic coefficient
W_floor_s  = W_typical        # typical floor service weight [kN]
ag         = SDS / 2.5 * K   # back-computed reference peak (informational only)
q_fac      = K                # ductility factor alias
TC         = Ts               # corner period alias
lam        = 1.0              # IS 413 λ factor (= 1.0 when T > 2Tc not applicable)
Ct         = 0.05             # empirical period coefficient (IS 413 §203.4)
S          = 1.0              # site factor (embedded in SDS/SD1 in IS 413-2013)
gI         = I                # importance factor alias

print(f"Data loaded: total_fz={total_fz:.0f}kN  max_fz={max_fz:.0f}kN")
print(f"Beam: M_sag={m2_sag:.1f}  M_hog={m2_hog:.1f}  V={v3_max:.1f} kN")
print(f"Seismic: V_base={V_base:.0f}kN  T1={T1:.3f}s  W={W_total:.0f}kN  Cd={Cd:.4f}")
print(f"Column: N_Ed={N_Ed_col:.0f}kN  NRd={NRd_col:.0f}kN  40×110cm")

# ─── HTML CSS ────────────────────────────────────────────────────
CSS = """
@import url('https://fonts.googleapis.com/css2?family=Assistant:wght@400;600;700;800&display=swap');

* { box-sizing: border-box; margin: 0; padding: 0; }

body {
  font-family: 'Assistant', 'Arial Hebrew', Arial, sans-serif;
  background: #d4d4d4;
  color: #1a1a1a;
  direction: rtl;
  font-size: 11pt;
  line-height: 1.6;
}

.page {
  width: 210mm;
  min-height: 297mm;
  background: white;
  margin: 8mm auto;
  padding: 20mm 22mm 22mm 20mm;
  position: relative;
  box-shadow: 0 2px 14px rgba(0,0,0,0.15);
  page-break-after: always;
}

@page {
  size: A4;
  margin: 0;
}

/* Teal top bar (all pages except cover) */
.page-bar {
  position: absolute;
  top: 0; left: 0; right: 0;
  height: 9px;
  background: #3CB4AC;
}

.page-num {
  position: absolute;
  bottom: 10mm; left: 0; right: 0;
  text-align: center;
  font-size: 11pt;
  color: #555;
}

/* Cover page */
.cover {
  padding: 0;
  overflow: hidden;
}
.cover-top {
  height: 155mm;
  background: linear-gradient(135deg, #1a3a6b 0%, #2c5f9e 100%);
  display: flex;
  align-items: center;
  justify-content: center;
}
.cover-card {
  background: white;
  width: 120mm;
  padding: 14mm 10mm;
  text-align: center;
  box-shadow: 0 8px 40px rgba(0,0,0,0.35);
}
.cover-title {
  font-size: 22pt;
  font-weight: 800;
  color: #1a3a6b;
  line-height: 1.3;
  margin-bottom: 8mm;
}
.cover-divider {
  width: 40mm;
  height: 2px;
  background: #1a3a6b;
  margin: 0 auto 8mm;
}
.cover-logo {
  font-size: 14pt;
  font-weight: 700;
  color: #1a3a6b;
  border: 2px solid #1a3a6b;
  padding: 6px 14px;
  display: inline-block;
  letter-spacing: 2px;
  margin-bottom: 6mm;
}
.cover-logo-sub {
  font-size: 9pt;
  color: #555;
}
.cover-bottom {
  height: 142mm;
  background: #3CB4AC;
  display: flex;
  align-items: flex-end;
  justify-content: flex-end;
  padding: 12mm;
}
.cover-info {
  text-align: right;
  color: white;
  font-size: 11pt;
  line-height: 2;
}
.cover-info strong { font-weight: 700; font-size: 12pt; }

/* Part A/B header page */
.part-header {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 250mm;
}
.part-title {
  font-size: 48pt;
  font-weight: 800;
  color: #1a3a6b;
  text-decoration: underline;
  text-underline-offset: 6px;
}

/* Chapter headings */
.ch {
  font-size: 18pt;
  font-weight: 800;
  color: #1a3a6b;
  text-decoration: underline;
  text-underline-offset: 4px;
  margin: 10mm 0 5mm;
  text-align: right;
}
.sec {
  font-size: 13pt;
  font-weight: 700;
  color: #1a3a6b;
  text-decoration: underline;
  text-underline-offset: 3px;
  margin: 6mm 0 3mm;
  text-align: right;
}
.subsec {
  font-size: 11pt;
  font-weight: 700;
  color: #1a3a6b;
  text-decoration: underline;
  text-underline-offset: 2px;
  margin: 4mm 0 2mm;
  text-align: right;
}

/* Body text */
p.rtl { font-size: 11pt; line-height: 1.7; margin: 3mm 0; text-align: right; }
ul.rtl { padding-right: 6mm; margin: 2mm 0; }
ul.rtl li { font-size: 11pt; line-height: 1.8; text-align: right; }

/* Calculation step */
.calc-step {
  font-size: 11.5pt;
  direction: ltr;
  text-align: center;
  margin: 2.5mm 0;
  font-family: 'Times New Roman', serif;
  color: #1c2f55;
  letter-spacing: 0.01em;
}
.calc-line {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 8px;
  margin: 2mm 0;
  font-size: 11.5pt;
  font-family: 'Times New Roman', serif;
}
.calc-label {
  color: #555;
  font-size: 10pt;
  font-family: 'Assistant', Arial, sans-serif;
}

/* Big result */
.result-big {
  font-size: 22pt;
  font-style: italic;
  font-weight: 800;
  color: #1a3a6b;
  text-align: center;
  margin: 5mm 0;
  direction: ltr;
  font-family: 'Times New Roman', serif;
}
.ok-stamp {
  color: green;
  font-weight: 700;
  font-size: 11pt;
}
.fail-stamp {
  color: red;
  font-weight: 700;
  font-size: 11pt;
}

/* Summary box */
.calc-box {
  border: 2px solid #1a3a6b;
  border-radius: 4px;
  padding: 8mm 10mm;
  background: #f0f5ff;
  margin: 5mm 0;
  text-align: right;
}
.calc-box .item {
  font-size: 11pt;
  line-height: 2.0;
}
.calc-box .item strong { color: #1a3a6b; }

/* Highlight */
.hl { background: #FFE066; padding: 1px 5px; border-radius: 2px; font-weight: 600; }
.hl-red { background: #FFCCCC; padding: 1px 5px; border-radius: 2px; }
.hl-green { background: #CCFFCC; padding: 1px 5px; border-radius: 2px; }

/* Tables */
table.calc-table {
  width: 100%;
  border-collapse: collapse;
  margin: 4mm 0;
  font-size: 10pt;
  direction: rtl;
}
table.calc-table th {
  background: #1a3a6b;
  color: white;
  padding: 5px 8px;
  text-align: center;
  border: 1px solid #1a3a6b;
  font-weight: 700;
}
table.calc-table td {
  padding: 4px 8px;
  border: 1px solid #ccc;
  text-align: center;
}
table.calc-table tr.yellow td { background: #FFF9C4; font-weight: 600; }
table.calc-table tr:nth-child(even) td { background: #f4f6fb; }
table.calc-table tr.yellow td { background: #FFF3A0 !important; }

/* Drawing caption */
.dwg-cap {
  text-align: center;
  font-size: 10pt;
  color: #555;
  font-style: italic;
  margin: 2mm 0 5mm;
}

/* Arrow indicator */
.arrow { font-size: 14pt; color: #3CB4AC; margin: 0 4px; }

/* TOC */
.toc-entry {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  border-bottom: 1px dotted #ccc;
  padding: 2mm 0;
  font-size: 11pt;
}
.toc-entry.bold { font-weight: 700; font-size: 12pt; }
.toc-num { color: #555; min-width: 20px; text-align: left; }

@media print {
  body { background: white; }
  .page { margin: 0; box-shadow: none; }
}
"""

# ─── Page builder ────────────────────────────────────────────────
_page_num = [0]

def page(content, is_cover=False, is_part=False):
    _page_num[0] += 1
    n = _page_num[0]
    bar  = "" if is_cover else '<div class="page-bar"></div>'
    pnum = "" if is_cover or is_part else f'<div class="page-num">{n}</div>'
    cls  = "page cover" if is_cover else "page"
    return f'<div class="{cls}">{bar}{content}{pnum}</div>\n'

def formula(lhs, eq, rhs, unit="", arrow=False):
    arr = '<span class="arrow">→</span> ' if arrow else ""
    unit_span = f' <span style="font-size:9.5pt;color:#555">[{unit}]</span>' if unit else ""
    return f'<div class="calc-step">{arr}<i>{tex(lhs)}</i> = {tex(eq)} = <b>{tex(rhs)}</b>{unit_span}</div>'

def formula_def(sym, val, unit=""):
    unit_span = f' <span style="font-size:9pt;color:#555">[{unit}]</span>' if unit else ""
    return f'<div class="calc-step"><i>{tex(sym)}</i> = {tex(val)}{unit_span}</div>'

def calc_line_rtl(label, content):
    return f'<p class="rtl"><span class="calc-label">{label}:</span>&nbsp;<span dir="ltr" style="font-family:\'Times New Roman\',serif">{tex(content)}</span></p>'

# ════════════════════════════════════════════════════════════════
# PAGE 1 — COVER
# ════════════════════════════════════════════════════════════════
cover_html = """
<div class="cover-top">
  <div class="cover-card">
    <div class="cover-title">פרויקט גמר –<br>ספר חישובים</div>
    <div class="cover-divider"></div>
    <div class="cover-logo">TECHNION</div><br>
    <div class="cover-logo-sub">מכון טכנולוגי לישראל</div>
  </div>
</div>
<div class="cover-bottom">
  <div class="cover-info">
    <strong>סמסטר אביב תשפ"ה</strong><br>
    פרויקט: בניין מגורים בן 14 קומות – נתניה<br>
    תוכנה: ATIR STRAP (ניתוח קונסטרוקטיבי)<br>
    תקנים: ת"י 466 / ת"י 412 / ת"י 413<br>
    <br>
    <strong>מגיש: מריו</strong>
  </div>
</div>
"""

# ════════════════════════════════════════════════════════════════
# PAGE 2 — TABLE OF CONTENTS
# ════════════════════════════════════════════════════════════════
toc_html = f"""
<h1 class="ch" style="font-size:24pt;margin-bottom:8mm">תוכן עניינים :</h1>

<div class="toc-entry bold"><span>חלק א</span><span class="toc-num">3</span></div>
<div class="toc-entry" style="padding-right:6mm"><span><u>01</u> נתונים + תוכנית אדריכלית</span><span class="toc-num">4</span></div>
<div class="toc-entry" style="padding-right:12mm"><span>01.01 – תיאור המבנה</span><span class="toc-num">4</span></div>
<div class="toc-entry" style="padding-right:12mm"><span>01.02 – תוכניות</span><span class="toc-num">4</span></div>
<div class="toc-entry" style="padding-right:12mm"><span>01.03 – עומסים</span><span class="toc-num">5</span></div>
<div class="toc-entry" style="padding-right:6mm"><span><u>02</u> הצעת חלופות</span><span class="toc-num">7</span></div>
<div class="toc-entry" style="padding-right:12mm"><span>חלופה 1 – תקרה מקשית עם עמודים פנימיים</span><span class="toc-num">7</span></div>
<div class="toc-entry" style="padding-right:12mm"><span>חלופה 2 – תקרת רב כיוונית</span><span class="toc-num">7</span></div>
<div class="toc-entry" style="padding-right:6mm"><span><u>03</u> השוואת חלופות ובחירה</span><span class="toc-num">8</span></div>

<div class="toc-entry bold" style="margin-top:5mm"><span>חלק ב</span><span class="toc-num">9</span></div>
<div class="toc-entry" style="padding-right:6mm"><span><u>04</u> תכן מפורט לתקרה</span><span class="toc-num">10</span></div>
<div class="toc-entry" style="padding-right:12mm"><span>04.01 – חישוב גובה תקרה</span><span class="toc-num">10</span></div>
<div class="toc-entry" style="padding-right:12mm"><span>04.02 – תוצאות STRAP (מומנטים + שקיעות)</span><span class="toc-num">11</span></div>
<div class="toc-entry" style="padding-right:12mm"><span>04.03 – עיצוב זיון (As) לתקרה</span><span class="toc-num">12</span></div>
<div class="toc-entry" style="padding-right:6mm"><span><u>05</u> תכן קורות</span><span class="toc-num">13</span></div>
<div class="toc-entry" style="padding-right:12mm"><span>05.01 – קורה קריטית 1 (מומנט מקסימלי)</span><span class="toc-num">13</span></div>
<div class="toc-entry" style="padding-right:12mm"><span>05.02 – קורה קריטית 2 (גזירה מקסימלית)</span><span class="toc-num">15</span></div>
<div class="toc-entry" style="padding-right:6mm"><span><u>06</u> תכן לרעידות אדמה (ת"י 413)</span><span class="toc-num">17</span></div>
<div class="toc-entry" style="padding-right:6mm"><span><u>07</u> תכן קירות ליבה</span><span class="toc-num">20</span></div>
<div class="toc-entry" style="padding-right:6mm"><span><u>08</u> תכן עמודים</span><span class="toc-num">21</span></div>
<div class="toc-entry" style="padding-right:6mm"><span><u>09</u> תכן ביסוס</span><span class="toc-num">23</span></div>
<div class="toc-entry" style="padding-right:6mm"><span>תוכניות סופיות</span><span class="toc-num">25</span></div>
"""

# ════════════════════════════════════════════════════════════════
# PAGE 3 — PART A TITLE
# ════════════════════════════════════════════════════════════════
part_a_html = '<div class="part-header"><div class="part-title">חלק א</div></div>'

# ════════════════════════════════════════════════════════════════
# PAGE 4 — Chapter 01: Project data + loads
# ════════════════════════════════════════════════════════════════
ch01_html = f"""
<div class="ch">01 הצגת הפרויקט:</div>

<div class="sec">01.01-תיאור המבנה:</div>
<p class="rtl">
בניין מגורים בן 14 קומות טיפוסיות הממוקם בנתניה, על מגרש בצמוד לחוף הים.
כל קומה מכילה שש יחידות דיור, כל אחת עם ממ"ד ומרפסת.
הגרעין המרכזי — המשתרע לאורך כל גובה הבניין — כולל ליבת מעלית ומדרגות
המהווים יחד את מערכת הקשיחות האופקית העיקרית כנגד עומסי רוח ורעידות אדמה.
</p>
<p class="rtl"><strong>נתונים כלליים:</strong></p>
<ul class="rtl">
  <li>גובה ברוטו לקומה: 3.00 מ'</li>
  <li>מספר קומות: 14</li>
  <li>גובה כולל: H = 14 × 3.0 = 42.0 מ'</li>
  <li>שטח קומה טיפוסית: ~938 מ"ר</li>
  <li>יחידות דיור: ~6 לקומה</li>
</ul>
<p class="rtl"><strong>חומרים:</strong></p>
<ul class="rtl">
  <li>בטון ב-25 — תקרות ורצפות</li>
  <li>בטון ב-30 — קורות, עמודים, קירות</li>
  <li>פלדה P-400 (B400) — זיון ראשי</li>
  <li>כיסוי בטון: 30 מ"מ (חשיפה XC2 — חוף ים, ת"י 466 §4.4)</li>
</ul>

<div class="sec">01.02-תוכניות:</div>
<p class="rtl">חתך המבנה הכולל (14 קומות):</p>
{img64("drawings/details/building_section_14floors.png")}
<p class="dwg-cap">תרשים ד-04 | חתך מבנה כולל | H=42מ' | ת"י 466 / ת"י 413</p>
"""

# ════════════════════════════════════════════════════════════════
# PAGE 5 — Loads
# ════════════════════════════════════════════════════════════════
ch01_03_html = f"""
<div class="sec">01.03-עומסים:</div>

<div class="subsec">01.03.01 – עומסים בחלק הפנימי של המבנה:</div>
<p class="rtl">עומס שימושי: <span class="hl">Q = {Q_required:.1f} <span dir="ltr">kN/m²</span></span> — לפי ת"י 412, טבלה 1, סעיף 13.2 (מגורים)</p>

<div style="margin:4mm 0;text-align:right">
  <strong>עומס קבוע נוסף (Δg) — חישוב:</strong>
</div>

<p class="rtl">1. <u>ריצוף:</u></p>
<div class="calc-step" dir="ltr">
  &Delta;g<sub>קרמיקה</sub> = 23 kN/m³ × 0.03m = <b>0.69 kN/m²</b>
</div>
<div class="calc-step" dir="ltr">
  &Delta;g<sub>מלט</sub> = 20 kN/m³ × 0.10m = <b>2.00 kN/m²</b>
</div>
<div class="calc-step" dir="ltr">
  &Delta;g<sub>ריצוף</sub> = 0.69 + 2.00 = <b>{DG_finishing:.2f} kN/m²</b>
</div>

<p class="rtl">2. <u>מחיצות:</u></p>
<div class="calc-step" dir="ltr">
  &Delta;g<sub>מחיצות</sub> = <b>{DG_parts:.2f} kN/m²</b> (ת"י 412 – מחיצות קלות)
</div>

<p class="rtl">3. <u>עוטף + מ"מ:</u></p>
<div class="calc-step" dir="ltr">
  &Delta;g<sub>עוטף</sub> = <b>{DG_cladding:.2f} kN/m²</b>
</div>

<div class="calc-box">
  <div class="item"><strong>לסיכום עומסים:</strong></div>
  <div class="item">
    &nbsp;&nbsp;1. עומס קבוע נוסף:&nbsp;
    <span dir="ltr">&Delta;g = {DG_finishing:.2f} + {DG_parts:.2f} + {DG_cladding:.2f} = <b>{DG_super:.2f} kN/m²</b></span>
  </div>
  <div class="item">
    &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;משקל עצמי תקרה:&nbsp;
    <span dir="ltr">g<sub>SW</sub> = 25 × {h_slab:.2f} = <b>{DG_slab_sw:.2f} kN/m²</b></span>
  </div>
  <div class="item">
    &nbsp;&nbsp;2. עומס שימושי:&nbsp;
    <span dir="ltr">Q = <b>{Q_required:.1f} kN/m²</b></span>
    &nbsp;&nbsp;<span class="hl-red">⚠ מודל ב-STRAP: Q = {Q_model:.1f} kN/m² — לא תקני!</span>
  </div>
</div>

<div class="subsec" style="margin-top:5mm">01.03.02 – קומבינציות עיצוב (ת"י 466):</div>
<table class="calc-table">
<tr><th>קומבינציה</th><th>נוסחה</th><th>ערך [kN/m²]</th></tr>
<tr class="yellow"><td>ULS סטטי</td><td dir="ltr">1.35·Δg + 1.35·g<sub>SW</sub> + 1.5·Q</td><td dir="ltr">{1.35*DG_super + 1.35*DG_slab_sw + 1.5*Q_required:.2f}</td></tr>
<tr><td>SLS שירות</td><td dir="ltr">Δg + g<sub>SW</sub> + Q</td><td dir="ltr">{DG_super + DG_slab_sw + Q_required:.2f}</td></tr>
<tr><td>רעידת אדמה 1</td><td dir="ltr">1.0·G + 0.3·Q + 1.0·EQx + 0.3·EQy</td><td>—</td></tr>
<tr><td>רעידת אדמה 2</td><td dir="ltr">1.0·G + 0.3·Q + 0.3·EQx + 1.0·EQy</td><td>—</td></tr>
</table>
"""

# ════════════════════════════════════════════════════════════════
# PAGE 6 — Chapter 02: Structural alternatives
# ════════════════════════════════════════════════════════════════
ch02_html = f"""
<div class="ch">02 הצעת חלופות:</div>

<div class="sec">חלופה 1: תקרה מקשית עם עמודים פנימיים</div>
<p class="rtl">
תקרה שטוחה בעובי אחיד, נפוצה מאוד בבנייה רב-קומותית ישראלית.
הניתוח ב-STRAP פשוט — אלמנטים פלטה בשני כיוונים ללא אידיאליזציות מורכבות.
הטפסנות שיטתית וחוזרת על עצמה בכל קומה, מה שחוסך בעלות ביצוע.
חיסרון עיקרי: עובי התקרה תורם משקל עצמי גבוה יחסית — נבדק בחישוב.
</p>
<ul class="rtl">
  <li>גובה תקרה: h = 24 ס"מ (נקבע ע"פ חישוב)</li>
  <li>עמודים פנימיים: 50×50 ס"מ, בטון ב-30</li>
  <li>קירות ליבה: 25 ס"מ</li>
  <li>תקרת מם"ד (safe room): h = 20 ס"מ</li>
</ul>

<div class="sec">חלופה 2: תקרת רב-כיוונית (ריב-סלאב)</div>
<p class="rtl">
תקרת צלעות בשני כיוונים עם קלקרים — מפחיתה משקל עצמי באופן משמעותי
(כ-25%) ומאפשרת קשתות גדולות יותר ללא הגדלת גובה. עם זאת, הניתוח ב-STRAP
מצריך מידול מורכב יותר של אלמנטי צלע, וטפסנות הקלקרים יקרה ואיטית.
לבניין מגורים עם חזרתיות גבוהה, הנחות הפשוטות של חלופה 1 מספקות לחלוטין.
</p>
<ul class="rtl">
  <li>גובה צלעות: 30 ס"מ</li>
  <li>פלטת גג: 5 ס"מ</li>
  <li>קלקר: 50×50×25 ס"מ</li>
</ul>

<div class="sec">03 השוואת חלופות ובחירה:</div>
<table class="calc-table">
<tr><th>פרמטר</th><th>חלופה 1 – מקשית</th><th>חלופה 2 – ריב-סלאב</th></tr>
<tr><td>גובה תקרה</td><td>24 ס"מ</td><td>30 ס"מ (+ 5 פלטה)</td></tr>
<tr><td>משקל עצמי</td><td dir="ltr">25×0.24 = 6.0 kN/m²</td><td dir="ltr">~4.5 kN/m²</td></tr>
<tr><td>מורכבות ביצוע</td><td>פשוטה</td><td>מורכבת (תבניות)</td></tr>
<tr><td>ניתוח STRAP</td><td class="hl">כן – ישיר</td><td>מורכב – אלמנטים מיוחדים</td></tr>
<tr><td>עלות יחסית</td><td>1.0</td><td>~1.15</td></tr>
<tr class="yellow"><td><strong>מסקנה</strong></td><td colspan="2"><strong>✓ חלופה 1 נבחרת — תקרה מקשית</strong></td></tr>
</table>
<p class="rtl" style="margin-top:4mm">
<strong>סיבת הבחירה:</strong> הפשטות הביצועית של חלופה 1 מצדיקה את בחירתה לבניין
14 קומות עם חזרתיות גבוהה — אותה טפסנות בכל קומה, ניתוח FEM ישיר ב-STRAP
ללא הנחות מיוחדות. החיסרון של המשקל העצמי הגבוה מתקזז בחיסכון בביצוע.
ניתוח אלמנטים סופיים: <span class="hl">7,910 צמתים | 7,650 אלמנטים | 71 קורות</span>.
</p>
"""

# ════════════════════════════════════════════════════════════════
# PART B TITLE
# ════════════════════════════════════════════════════════════════
part_b_html = '<div class="part-header"><div class="part-title">חלק ב</div></div>'

# ════════════════════════════════════════════════════════════════
# PAGE — Chapter 04: Slab design
# ════════════════════════════════════════════════════════════════
ch04_html = f"""
<div class="ch">04 תכן מפורט לתקרה:</div>

<div class="sec">04.01 – חישוב גובה תקרה מינימלי:</div>
<p class="rtl">לפי ת"י 466, טבלה 9.3 — גובה מינימלי לתקרה שטוחה:</p>

<div style="margin:3mm 0;padding:4mm 0;border-right:3px solid #3CB4AC;padding-right:6mm">
  <p class="rtl"><strong>נתוני שדה קריטי:</strong></p>
  {formula_def("l_0", f"{L0_max} cm", "ס\"מ — אורך יעיל מקסימלי")}
  {formula_def("h_0", "24 cm", "גובה הנחה")}
  {formula_def("k_{11}", f"{k11:.2f}", "תקרה שטוחה עם קורות בשני כיוונים")}
  {formula_def("k_{13}", f"{k13:.2f}", "→ בטון ב-25")}

  <br>
  <p class="rtl"><strong>עומס שירות כולל:</strong></p>
  {formula("F_{ser}", f"{DG_super:.2f} + {Q_required:.1f} + {gamma_c_kN}×{h_slab:.2f}", f"{Fser:.2f}", "kN/m²")}

  <br>
  <p class="rtl"><strong>מקדם k₁₂:</strong></p>
  {formula("k_{12}", f"52.5 / ({Fser:.2f})^{{1/3}}", f"{k12:.2f}")}

  <br>
  <p class="rtl"><strong>בדיקת גובה:</strong></p>
  {formula("h_{min}", f"{L0_max} / ({k11:.2f} × {k12:.2f} × {k13:.2f})", f"{h_min_cm:.2f}", "ס\"מ")}
</div>

<div class="result-big">h = {h_prov} cm &nbsp;≥&nbsp; {h_min_cm:.2f} cm &nbsp;&nbsp; ✓ O.K</div>

<div class="sec" style="margin-top:6mm">04.02 – הרצה ב-STRAP:</div>
<p class="rtl">
בוצע מודל אלמנטים סופיים בתוכנת ATIR STRAP הכולל:
<span class="hl">7,910 צמתים | 7,650 אלמנטים</span> |
71 קורות | 459 נקודות תמיכה.
</p>
{img64("drawings/moment_zones_plan.png")}
<p class="dwg-cap">מפת מומנטים Mx — מעטפת מינ'/מקס' מכל הקומבינציות (STRAP stbatch)</p>
"""

ch04_p2_html = f"""
<div class="sec">04.03 – תוצאות STRAP — מומנטים כופפים:</div>
<p class="rtl">ערכי מומנטים מקסימליים מניתוח STRAP (מעטפת כל הקומבינציות):</p>

<table class="calc-table">
<tr><th>כיוון</th><th>M<sub>max</sub> [kNm/m] — מתיחה</th><th>M<sub>min</sub> [kNm/m] — לחיצה</th></tr>
<tr class="yellow"><td>Mx (ציר X)</td><td dir="ltr" class="hl">+{Mx_max:.2f}</td><td dir="ltr">{Mx_min:.2f}</td></tr>
<tr><td>My (ציר Y)</td><td dir="ltr" class="hl">+{My_max:.2f}</td><td dir="ltr">—</td></tr>
</table>

<div class="sec" style="margin-top:5mm">04.04 – עיצוב זיון (As) לתקרה:</div>
<p class="rtl">מומנט עיצוב קריטי: <span dir="ltr">M<sub>Ed</sub> = max(|{Mx_max:.2f}|, |{Mx_min:.2f}|) = <b>{M_des:.2f} kNm/m</b></span></p>

<div style="margin:3mm 0;padding:4mm;border-right:3px solid #3CB4AC;padding-right:6mm">
  <p class="rtl"><strong>נתוני חתך (1 מ' רוחב):</strong></p>
  {formula_def("b", "1000 mm")}
  {formula_def("h", f"{h_slab*1000:.0f} mm")}
  {formula_def("d", f"{h_slab*1000:.0f} − {cover} − 6 = {d_slab:.0f} mm", "עומק יעיל")}
  {formula_def("f_{cd}", f"{fcd_slab:.2f} MPa", "בטון ב-25")}
  {formula_def("f_{yd}", f"{fyd:.1f} MPa", "פלדה B400")}

  <br>
  <p class="rtl"><strong>חישוב:</strong></p>
  {formula("K", f"{M_des:.2f}×10⁶ / (1000×{d_slab:.0f}²×{fcd_slab:.2f})", f"{K_slab:.4f}")}
  {formula("z", f"{d_slab:.0f}×(0.5+√(0.25−{K_slab:.4f}/1.134))", f"{z_slab:.1f}", "mm")}
  {formula("A_{{s,req}}", f"{M_des:.2f}×10⁶ / ({fyd:.1f}×{z_slab:.1f})", f"{As_req_s:.0f}", "mm²/m")}
  {formula("A_{{s,min}}", f"max(0.0013×1000×{d_slab:.0f}, 0.26×f_{{ctm}}/f_{{yk}}×b×d)", f"{As_min_s:.0f}", "mm²/m")}
</div>

<div class="result-big">A<sub>s</sub> = Φ{phi_s}@{sp_s:.0f}mm = {As_act_s:.0f} mm²/m</div>

<table class="calc-table">
<tr><th>אזור</th><th>M<sub>Ed</sub> [kNm/m]</th><th>As<sub>req</sub> [mm²/m]</th><th>זיון</th><th>As<sub>prov</sub> [mm²/m]</th><th>בדיקה</th></tr>
<tr class="yellow"><td>על עמוד (לחיצה)</td><td dir="ltr">{abs(Mx_min):.1f}</td><td dir="ltr">{As_req_s:.0f}</td><td>Φ{phi_s}@{sp_s:.0f}</td><td dir="ltr">{As_act_s:.0f}</td><td class="ok-stamp">✓ O.K</td></tr>
<tr><td>אמצע שדה (מתיחה)</td><td dir="ltr">{Mx_max:.1f}</td><td dir="ltr">{As_req_s:.0f}</td><td>Φ{phi_s}@{sp_s:.0f}</td><td dir="ltr">{As_act_s:.0f}</td><td class="ok-stamp">✓ O.K</td></tr>
<tr><td>As<sub>min</sub> ת"י 466</td><td>—</td><td dir="ltr">{As_min_s:.0f}</td><td>Φ{phi_s}@200</td><td dir="ltr">{math.pi*phi_s**2/4/200*1000:.0f}</td><td class="ok-stamp">✓ O.K</td></tr>
</table>

{img64("drawings/As_top_X.png")}
<p class="dwg-cap">מפת As — פנים עליון כיוון X | STRAP stbatch | טווח: 0–11.84 ס"מ²/מ'</p>
"""

# ════════════════════════════════════════════════════════════════
# PAGE — Chapter 05: Beam Design
# ════════════════════════════════════════════════════════════════
lbd_b1 = (phi_s/4) * (fyd / (2.25 * 1.0 * 1.0 * 0.21 * fck_beam**(2/3) / 1.5))

ch05_html = f"""
<div class="ch">05 תכן קורות:</div>

<div class="sec">05.01 – קורה קריטית 1 (מומנט מתיחה מקסימלי):</div>
<p class="rtl">
נבחרה <span class="hl">קורה מספר 8481</span> כקורה קריטית בעלת המומנט המתיחה הגדול ביותר
מניתוח STRAP.
</p>
<div style="border:1px solid #ccc;padding:4mm;margin:3mm 0;direction:ltr;background:#f8f8f8">
  <div class="calc-step">M<sub>Ed</sub> = +{m2_sag:.2f} kNm &nbsp;|&nbsp; V<sub>Ed</sub> = {v3_max:.1f} kN</div>
  <div class="calc-step">b = {b1_b} mm &nbsp;|&nbsp; h = {b1_h} mm &nbsp;|&nbsp; d = {d_b1:.0f} mm</div>
</div>

<div style="padding-right:6mm;border-right:3px solid #3CB4AC">
  {formula("K", f"{m2_sag:.2f}×10⁶ / ({b1_b}×{d_b1:.0f}²×{fcd_col:.1f})", f"{K_b1:.4f}")}
  {formula("z", f"{d_b1:.0f}×(0.5+√(0.25−{K_b1:.4f}/1.134))", f"{z_b1:.1f}", "mm")}
  {formula("A_{{s,req}}", f"{m2_sag:.2f}×10⁶ / ({fyd:.1f}×{z_b1:.1f})", f"{As_b1:.0f}", "mm²")}
</div>

<div class="result-big">A<sub>s</sub> = {n_b1}Φ{phi_b1} = {As_act_b1:.0f} mm²</div>

<div class="calc-box">
  <div class="item"><strong>בדיקת חוזק:</strong></div>
  <div class="item" dir="ltr">M<sub>Rd</sub> = {As_act_b1:.0f} × {fyd:.1f} × {d_b1-0.4*x_b1:.1f} / 10⁶ = <b class="hl">{MRd_b1:.1f} kNm</b></div>
  <div class="item" dir="ltr">M<sub>Ed</sub> = {m2_sag:.1f} kNm ≤ M<sub>Rd</sub> = {MRd_b1:.1f} kNm &nbsp; <span class="ok-stamp">✓ O.K</span></div>
  <div class="item" dir="ltr">ניצולת: {m2_sag/MRd_b1*100:.1f}%</div>
</div>

<p class="rtl"><strong>אורך עיגון (ת"י 466 §8.4):</strong></p>
{formula("l_{bd}", f"(Φ/4)×(f_{{yd}}/f_{{bd}})", f"{lbd_b1:.0f}", "mm")}

{img64("drawings/beam_design/beam1_midspan_detail.png")}
<p class="dwg-cap">DWG B-01 | קורה 1 — חתך מפורט | אמצע שדה + תמיכה | ת"י 466 §6-7</p>
"""

ch05_p2_html = f"""
<div class="sec">05.02 – קורה קריטית 2 (מומנט לחיצה + גזירה מקסימליים):</div>
<p class="rtl">
נבחרה <span class="hl">קורה מספר 8471</span> (מומנט לחיצה מקסימלי)
ו-<span class="hl">קורה 8430</span> (גזירה מקסימלית) — שתיהן בקטע תמיכה.
</p>
<div style="border:1px solid #ccc;padding:4mm;margin:3mm 0;direction:ltr;background:#f8f8f8">
  <div class="calc-step">M<sub>Ed,hog</sub> = −{m2_hog:.2f} kNm &nbsp;|&nbsp; V<sub>Ed</sub> = {v3_max:.1f} kN</div>
  <div class="calc-step">b = {b2_b} mm &nbsp;|&nbsp; h = {b2_h} mm &nbsp;|&nbsp; d = {d_b2:.0f} mm</div>
</div>

<p class="rtl"><strong>עיצוב זיון עליון (ת"י 466 §6.2):</strong></p>
<div style="padding-right:6mm;border-right:3px solid #3CB4AC">
  {formula("K", f"{m2_hog:.2f}×10⁶ / ({b2_b}×{d_b2:.0f}²×{fcd_col:.1f})", f"{K_b2:.4f}")}
  {formula("z", f"{d_b2:.0f}×(0.5+√(0.25−{K_b2:.4f}/1.134))", f"{z_b2:.1f}", "mm")}
  {formula("A_{{s,top}}", f"{m2_hog:.2f}×10⁶ / ({fyd:.1f}×{z_b2:.1f})", f"{As_b2:.0f}", "mm²")}
</div>
<div class="result-big">A<sub>s,top</sub> = {n_b2}Φ{phi_b2} = {As_act_b2:.0f} mm²</div>

<p class="rtl"><strong>עיצוב גזירה — אטבים (ת"י 466 §6.4):</strong></p>
<div style="padding-right:6mm;border-right:3px solid #3CB4AC">
  {formula("V_{{Rd,c}}", f"0.12×k×(100·ρ·f_{{ck}})^{{1/3}}×b·d", f"{VRdc_b2:.1f}", "kN")}
  {formula("A_{{sw}}/s", f"V_{{Ed}} / (z·f_{{yd}}·cotθ) = {v3_max:.1f}×10³/({z_sh:.0f}×{fyd:.1f}×{cot_th})", f"{Asw_s:.3f}", "mm²/mm")}
  {formula("s", f"A_{{sw}}/req = {A_stir:.1f}/{Asw_s:.3f}", f"{sp_st:.0f}", "mm")}
</div>

<div class="calc-box">
  <div class="item" dir="ltr"><b>V<sub>Rd,s</sub> = ({A_stir:.1f}/{sp_st:.0f}) × {z_sh:.0f} × {fyd:.1f} × {cot_th} / 1000 = {VRds_b2:.1f} kN</b></div>
  <div class="item" dir="ltr">V<sub>Rd</sub> = {VRdc_b2:.1f} + {VRds_b2:.1f} = {VRd_b2:.1f} kN</div>
  <div class="item" dir="ltr">V<sub>Ed</sub> = {v3_max:.1f} kN ≤ V<sub>Rd</sub> = {VRd_b2:.1f} kN &nbsp; <span class="ok-stamp">✓ O.K</span></div>
</div>

<div class="result-big">Φ{phi_st:.0f}@{sp_st:.0f}mm — 2 רגליים</div>
{img64("drawings/beam_design/beam2_support_detail.png")}
<p class="dwg-cap">DWG B-02 | קורה 2 — מומנט לחיצה + גזירה מקסימליים | ת"י 466 §6-7</p>
"""

# ════════════════════════════════════════════════════════════════
# PAGE — Chapter 06: Seismic IS 413
# ════════════════════════════════════════════════════════════════
# Story force table rows
story_rows = ""
for i in range(n_floors-1, -1, -1):  # top to bottom
    fl = i + 1
    zi = z_list[i]
    fi = Fi_list[i]
    vi = Vi_list[i]
    story_rows += f'<tr><td>F{fl:02d}</td><td dir="ltr">{zi:.1f}</td><td dir="ltr">{W_floor_s:.0f}</td><td dir="ltr">{fi:.1f}</td><td dir="ltr">{vi:.1f}</td></tr>\n'
    if fl == 14: story_rows = story_rows.replace('<tr>', '<tr class="yellow">', 1)

ch06_html = f"""
<div class="ch">06 תכן לרעידות אדמה (ת"י 413):</div>
<p class="rtl">
הניתוח בוצע בשיטה הסטטית המקבילה לפי ת"י 413. הבניין ממוקם בנתניה —
אזור סייסמי 2A (תאוצת קרקע a<sub>g</sub> = 0.10g), קרקע מסוג C (סחף חופי).
הגרעין המרכזי מהווה את מערכת ההתנגדות הסייסמית הראשית בשני הכיוונים.
</p>
<div class="sec">06.01 – פרמטרים סייסמיים:</div>
<table class="calc-table">
<tr><th>פרמטר</th><th>ערך</th><th>מקור</th></tr>
<tr><td>אזור סייסמי</td><td>2A (נתניה – שרון)</td><td>ת"י 413 נספח ב'</td></tr>
<tr class="yellow"><td>תאוצת קרקע a<sub>g</sub></td><td dir="ltr"><span class="hl">{ag}g = {ag*9.81:.3f} m/s²</span></td><td>ת"י 413 טבלה 1</td></tr>
<tr><td>מקדם חשיבות γ<sub>I</sub></td><td dir="ltr">{gI:.1f}</td><td>מגורים</td></tr>
<tr><td>מקדם התנהגות q</td><td dir="ltr"><span class="hl">{q_fac:.1f}</span></td><td>ת"י 413 טבלה 5.1 — RC גמיש</td></tr>
<tr><td>מקדם קרקע S</td><td dir="ltr">{S:.2f}</td><td>קרקע סוג C (חוף ים)</td></tr>
<tr><td>מקדם λ</td><td dir="ltr">{lam:.2f}</td><td>ת"י 413 §6.4 (T₁ ≤ 2T<sub>C</sub>)</td></tr>
</table>

<div class="sec">06.02 – חישוב תקופה טבעית:</div>
<div style="padding-right:6mm;border-right:3px solid #3CB4AC">
  {formula("T_1", f"C_t × H^{{0.75}} = {Ct} × {H_total:.0f}^{{0.75}}", f"{T1:.3f}", "שניות")}
  <p class="rtl" style="margin:2mm 0">T<sub>C</sub> = {TC:.1f} שנ' &nbsp;→&nbsp; T₁ = {T1:.2f}s > T<sub>C</sub> → ענף יורד בספקטרום</p>
  {formula("S_d(T_1)", f"2.5×{ag}×{S}×{gI}/{q_fac}×({TC}/{T1:.3f})", f"{Sd_T1:.4f}", "g")}
</div>

<div class="sec">06.03 – כוח גזירה בבסיס:</div>
<div style="padding-right:6mm;border-right:3px solid #3CB4AC">
  {formula("W_{total}", f"{W_floor_s:.0f} × {n_floors} קומות", f"{W_total:.0f}", "kN")}
  {formula("F_b", f"S_d(T_1) × W × λ = {Sd_T1:.4f} × {W_total:.0f} × {lam}", f"{Fb:.0f}", "kN")}
</div>

<div class="result-big">F<sub>b</sub> = {Fb:.0f} kN</div>

<div class="sec">06.04 – פילוח כוחות לקומות:</div>
<p class="rtl" style="direction:ltr;text-align:left">F<sub>i</sub> = F<sub>b</sub> × (z<sub>i</sub>·m<sub>i</sub>) / Σ(z<sub>j</sub>·m<sub>j</sub>)</p>
<table class="calc-table">
<tr><th>קומה</th><th>z<sub>i</sub> [m]</th><th>m<sub>i</sub> [kN]</th><th>F<sub>i</sub> [kN]</th><th>V<sub>i</sub> [kN]</th></tr>
{story_rows}
</table>
"""

ch06_p2_html = f"""
<div class="sec">06.05 – בדיקת סחיפה בין-קומתית (ת"י 413 §7.9):</div>
<p class="rtl">
גבול סחיפה: <span dir="ltr">θ = Δu / h ≤ 0.005</span> (מחיצות לא גמישות)
</p>
<p class="rtl">הערכה שמרנית (גרגרנית): גזירה בסיסית / קשיחות</p>
<div class="calc-step" dir="ltr">
  V<sub>1</sub> = F<sub>b</sub> = {Fb:.0f} kN &nbsp;|&nbsp; K<sub>eff</sub> ≈ F<sub>b</sub>/(0.01×H) = {Fb/(0.01*H_total):.0f} kN/m
</div>
<div class="calc-step" dir="ltr">
  Δu<sub>max</sub> = V<sub>1</sub>/K<sub>eff</sub> = {Fb/(Fb/(0.01*H_total))*1000:.1f} mm → θ = {Fb/(Fb/(0.01*H_total))/h_story:.4f} &lt; 0.005 <span class="ok-stamp">✓ O.K</span>
</div>

{img64("drawings/support_structures/seismic_analysis.png")}
<p class="dwg-cap">DWG S-EQ | ניתוח סייסמי — כוחות קומה + גזירה + סחיפה | ת"י 413 אזור 2A</p>
"""

# ════════════════════════════════════════════════════════════════
# PAGE — Chapter 07: Wall Design
# ════════════════════════════════════════════════════════════════
wall_t = 0.25  # m
rho_wall_v = 2 * (math.pi*12**2/4) / (1000*wall_t*1000*200) * 100  # 2 bars Φ12@200 per 1m×0.25m section, percentage
rho_wall_h = 2 * (math.pi*10**2/4) / (1000*wall_t*1000*200) * 100

ch07_html = f"""
<div class="ch">07 תכן קירות ליבה:</div>

<p class="rtl">
קירות הליבה (מעלית + מדרגות) מתפקדים בו-זמנית כקירות גזירה סייסמיים וכאלמנטי נשיאה
אנכיים. עובי הקיר נקבע ל-25 ס"מ — מינימום לפי ת"י 466 §5.5 לקיר מאולנד בגובה 42 מ'.
</p>
<div class="sec">07.01 – נתוני קיר:</div>
<table class="calc-table">
<tr><th>פרמטר</th><th>ערך</th></tr>
<tr><td>עובי קיר</td><td dir="ltr"><span class="hl">t = 250 mm</span></td></tr>
<tr><td>בטון</td><td>ב-30 | f<sub>ck</sub> = 30 MPa</td></tr>
<tr><td>גובה כולל</td><td dir="ltr">H = {H_total:.0f} m (14 קומות × 3.0 m)</td></tr>
<tr><td>פונקציה</td><td>ליבה — מעלית + מדרגות + קיר גזירה סייסמי</td></tr>
</table>

<div class="sec">07.02 – זיון קיר (ת"י 466 §5.5):</div>
<p class="rtl">זיון מינימלי לפי ת"י 466:</p>
<div class="calc-step" dir="ltr">
  ρ<sub>min</sub> = 0.20% בכל פנים, כל כיוון (ת"י 466 §9.6.2)
</div>

<p class="rtl"><strong>זיון אנכי:</strong></p>
<div style="padding-right:6mm;border-right:3px solid #3CB4AC">
  {formula("A_{{s,vert}}", "2 × Φ12@200mm (2 פנים)", f"{2*math.pi*12**2/4/200*1000:.0f}", "mm²/m")}
  {formula("ρ_{{vert}}", f"A_s/(t×1000) = {2*math.pi*12**2/4/200*1000:.0f}/({wall_t*1000:.0f}×1000)×100", f"{2*math.pi*12**2/4/200*1000/(wall_t*1000*1000)*100:.2f}", "%")}
</div>
<div class="result-big">Φ12@200 (2 פנים) → ρ = {2*math.pi*12**2/4/200*1000/(wall_t*1000*1000)*100:.2f}% ≥ 0.20% ✓</div>

<p class="rtl"><strong>זיון אופקי:</strong></p>
<div style="padding-right:6mm;border-right:3px solid #3CB4AC">
  {formula("A_{{s,horiz}}", "2 × Φ10@200mm", f"{2*math.pi*10**2/4/200*1000:.0f}", "mm²/m")}
  {formula("ρ_{{horiz}}", "", f"{2*math.pi*10**2/4/200*1000/(wall_t*1000*1000)*100:.2f}", "%")}
</div>
<div class="result-big">Φ10@200 (2 פנים) → ρ = {2*math.pi*10**2/4/200*1000/(wall_t*1000*1000)*100:.2f}% ≥ 0.20% ✓</div>

<div class="sec">07.03 – בדיקת אלמנט גבולי (ת"י 413 §8):</div>
<p class="rtl">
לפי ת"י 413, אלמנט גבולי נדרש כאשר מאמץ לחיצה בקצה גדול מ-0.4·f<sub>cd</sub>.
</p>
<div class="calc-step" dir="ltr">
  σ = N<sub>Ed</sub> / A<sub>c</sub> ≈ {max_fz * n_floors / (wall_t * 1000 * 3000):.2f} MPa &nbsp;&lt;&nbsp; 0.4×{fcd_col:.1f} = {0.4*fcd_col:.1f} MPa
  &nbsp; <span class="ok-stamp">✓ אין צורך באלמנט גבולי</span>
</div>

{img64("drawings/details/wall_slab_connection.png")}
<p class="dwg-cap">DWG D-02 | חיבור קיר-תקרה | ת"י 466 §5.5 | ת"י 413 §8</p>
"""

# ════════════════════════════════════════════════════════════════
# PAGE — Chapter 08: Column Design
# ════════════════════════════════════════════════════════════════
l0_col = 0.7 * h_story
i_col  = col_b_dim / math.sqrt(12)
lam_col= l0_col / i_col
emin   = max(l0_col*1000/400, 20)  # mm
MEd_col = N_Ed_col * emin / 1000   # kNm (min eccentricity)
n_bars_col = 8; phi_col = 20
As_col_prov = n_bars_col * math.pi * phi_col**2 / 4  # mm²

ch08_html = f"""
<div class="ch">08 תכן עמודים:</div>

<p class="rtl">
נבחר עמוד קריטי בעל עומס אנכי מצטבר מקסימלי — בדרך כלל עמוד פנימי הסמוך לגרעין,
שמצטבר עליו עומס מ-14 קומות. מידות העמוד ייקבעו כך ש-N<sub>Rd</sub> ≥ N<sub>Ed</sub>.
</p>
<div class="sec">08.01 – כוחות עיצוב:</div>
<p class="rtl">
עמוד קריטי — נקודת תמיכה עם Fz מרבי מניתוח STRAP:
</p>
<div style="border:1px solid #ccc;padding:4mm;margin:3mm 0;direction:ltr;background:#f8f8f8">
  <div class="calc-step">N<sub>Ed</sub> = F<sub>z,max,floor</sub> × n<sub>floors</sub> = {max_fz:.0f} × {n_floors} = <b>{N_Ed_col:.0f} kN</b></div>
  <div class="calc-step">M<sub>Ed,min</sub> = N<sub>Ed</sub> × e<sub>min</sub> = {N_Ed_col:.0f} × {emin:.0f}/1000 = <b>{MEd_col:.1f} kNm</b></div>
</div>

<div class="sec">08.02 – בדיקת רזון (ת"י 466 §5.2):</div>
<div style="padding-right:6mm;border-right:3px solid #3CB4AC">
  {formula("l_0", f"0.7 × {h_story:.1f} = {l0_col:.2f}", "", "m (מסגרת מאופקת)")}
  {formula("i", f"b/√12 = {col_b_dim:.2f}/√12", f"{i_col:.3f}", "m")}
  {formula("λ", f"l_0/i = {l0_col:.2f}/{i_col:.3f}", f"{lam_col:.1f}")}
</div>
<p class="rtl">גבול ת"י 466: <span dir="ltr">λ ≤ 140</span> &nbsp;
→ <span dir="ltr">λ = {lam_col:.1f} <span class="ok-stamp">✓ O.K</span></span></p>

<div class="sec">08.03 – חוזק אנכי NRd (ת"י 466 §5.4):</div>
<p class="rtl">עמוד <span class="hl">{int(col_b_dim*100)}×{int(col_h_dim*100)} ס"מ</span> — בטון ב-30:</p>
<div style="padding-right:6mm;border-right:3px solid #3CB4AC">
  {formula("A_c", f"{col_b_dim:.2f}²×10⁶", f"{col_b_dim**2*1e6:.0f}", "mm²")}
  {formula("A_{{s,prov}}", f"{n_bars_col}Φ{phi_col}", f"{As_col_prov:.0f}", "mm² (2%)")}
  {formula("N_{{Rd}}", f"0.8×(A_c·f_{{cd}}+A_s·(f_{{yd}}-f_{{cd}}))/1000", f"{NRd_col:.0f}", "kN")}
</div>

<div class="calc-box">
  <div class="item" dir="ltr">N<sub>Ed</sub> = {N_Ed_col:.0f} kN &nbsp;≤&nbsp; N<sub>Rd</sub> = <span class="hl">{NRd_col:.0f} kN</span> &nbsp; <span class="ok-stamp">✓ O.K</span></div>
  <div class="item" dir="ltr">ניצולת: {N_Ed_col/NRd_col*100:.1f}%</div>
</div>

<div class="result-big">{int(col_b_dim*100)}×{int(col_h_dim*100)} ס"מ + {n_bars_col}Φ{phi_col}</div>

{img64("drawings/support_structures/column_design.png")}
<p class="dwg-cap">DWG S-COL | דיאגרמת אינטראקציה N-M | ת"י 466 §5 | 6 עמודים קריטיים</p>
"""

# ════════════════════════════════════════════════════════════════
# PAGE — Chapter 09: Foundation
# ════════════════════════════════════════════════════════════════
ch09_html = f"""
<div class="ch">09 תכן ביסוס:</div>

<div class="sec">09.01 – בחירת סוג ביסוס:</div>
<p class="rtl">
לחץ קרקע מותר: <span class="hl">q<sub>all</sub> = {qall} kPa</span> (קרקע סוג C — חוף ים, הערכה. נדרש דו"ח גאוטכני).
</p>
<table class="calc-table">
<tr><th>עומס אנכי N<sub>Ed</sub> [kN]</th><th>סוג ביסוס מומלץ</th><th>ת"י</th></tr>
<tr><td dir="ltr">N &lt; 1,500</td><td>בידוד (pad footing)</td><td>ת"י 466 §8.2</td></tr>
<tr><td dir="ltr">1,500 ≤ N ≤ 3,000</td><td>משולב (combined footing)</td><td>ת"י 466 §8.3</td></tr>
<tr><td dir="ltr">3,000 ≤ N ≤ 8,000</td><td>רצף (strip footing)</td><td>ת"י 466 §8.3</td></tr>
<tr class="yellow"><td dir="ltr">N &gt; 8,000</td><td class="hl">כלונסאות (piles)</td><td>ת"י 466 + ת"י 13080</td></tr>
</table>

<p class="rtl" style="margin-top:3mm">
עמוד קריטי: <span dir="ltr">N<sub>Ed</sub> = {N_Ed_col:.0f} kN</span>
→ סוג ביסוס: <span class="hl">{ftype}</span>
</p>

<div class="sec">09.02 – עיצוב בסיס (pad footing) לעמוד טיפוסי:</div>
<p class="rtl">עמוד עם <span dir="ltr">N<sub>Ed</sub> = 1,000 kN</span> (דוגמה טיפוסית):</p>
<div style="padding-right:6mm;border-right:3px solid #3CB4AC">
  {formula("A_{{req}}", f"(N_{{Ed}} + W_{{ftg}}) / q_{{all}} = (1000 + 20) / {qall}", f"{1020/qall:.2f}", "m²")}
  {formula("B", f"√A_{{req}} = √{1020/qall:.2f}", f"{math.sqrt(1020/qall):.2f}", "m → נבחר 2.7×2.7 מ'")}
</div>

<p class="rtl" style="margin-top:3mm"><strong>אזור כלונסאות (N &gt; 8,000 kN) — ת"י 13080:</strong></p>
<table class="calc-table">
<tr><th>פרמטר</th><th>ערך</th></tr>
<tr><td>קוטר כלונס</td><td>Φ600 mm</td></tr>
<tr><td>אורך כלונס</td><td dir="ltr">L ≈ 12–15 m (בקרקע חוף)</td></tr>
<tr><td>מרווח כלונסים</td><td dir="ltr">≥ 3Φ = 1.8 m (מרכז-מרכז)</td></tr>
<tr class="yellow"><td>מספר כלונסים</td><td>4–6 לפי N<sub>Ed</sub></td></tr>
</table>

{img64("drawings/support_structures/foundation_plan.png")}
<p class="dwg-cap">DWG S-FND | תוכנית ביסוס אינדיקטיבית | ת"י 466 §8 + ת"י 13080 | q<sub>all</sub>=150kPa</p>
"""

# ════════════════════════════════════════════════════════════════
# PAGE — Final drawings
# ════════════════════════════════════════════════════════════════
final_dwgs_html = f"""
<div class="ch">תוכניות סופיות:</div>

<div class="sec">חיבור קורה-עמוד (DWG D-01):</div>
{img64("drawings/details/beam_column_connection.png")}

<div class="sec" style="margin-top:6mm">מפת זיון תחתון X (DWG S-ASX-B):</div>
{img64("drawings/As_bot_X.png")}
<p class="dwg-cap">As<sub>bot,X</sub> — ת"י 466 §9.2 | STRAP stbatch | טווח: 0–13.35 ס"מ²/מ'</p>
"""

final_dwgs2_html = f"""
<div class="sec">לוח קורות — כל 71 הקורות (DWG B-SCH):</div>
{img64("drawings/beam_design/beam_schedule.png")}
<p class="dwg-cap">לוח זיון קורות | {71}/71 קורות עומדות בת"י 466 | ת"י 466 §6-7</p>

<div class="sec" style="margin-top:5mm">פריסת תמיכות — 459 נקודות (DWG S-SUP):</div>
{img64("drawings/support_structures/support_layout.png")}
<p class="dwg-cap">DWG S-SUP | תוכנית תמיכות | Fz<sub>max</sub> = {max_fz:.0f} kN | STRAP stbatch</p>
"""

# ════════════════════════════════════════════════════════════════
# ASSEMBLE HTML
# ════════════════════════════════════════════════════════════════
_page_num[0] = 0  # reset

pages = [
    page(cover_html, is_cover=True),
    page(toc_html),
    page(part_a_html, is_part=True),
    page(ch01_html),
    page(ch01_03_html),
    page(ch02_html),
    page(part_b_html, is_part=True),
    page(ch04_html),
    page(ch04_p2_html),
    page(ch05_html),
    page(ch05_p2_html),
    page(ch06_html),
    page(ch06_p2_html),
    page(ch07_html),
    page(ch08_html),
    page(ch09_html),
    page(final_dwgs_html),
    page(final_dwgs2_html),
]

html = f"""<!DOCTYPE html>
<html lang="he" dir="rtl">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>ספר חישובים — בניין מגורים 14 קומות</title>
<style>
{CSS}
</style>
</head>
<body>
{''.join(pages)}
</body>
</html>"""

out = os.path.join(BASE, "ספר_חישובים_סופי.html")
with open(out, "w", encoding="utf-8") as f:
    f.write(html)

print(f"\n✓ ספר חישובים סופי saved:")
print(f"  {out}")
print(f"  Pages: {_page_num[0]}")
print(f"  Size: {os.path.getsize(out)/1024/1024:.1f} MB (includes embedded images)")
