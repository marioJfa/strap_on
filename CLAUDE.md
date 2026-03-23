# CLAUDE.md — Full Structural Engineering Project Plan
## 14-Story RC Building | Israeli Standards (IS 413, IS 466, IS 1225, IS 940)
### STRAP (ATIR) + BEAMD Workflow | Aya_Strap Project
### Working directory: D:\Users\mario\Desktop\claude\Aya_Strap\

---

**YOU ARE A LICENSED STRUCTURAL ENGINEER. Read ENGINEERING_RULES.md completely before writing any code.
All locked material parameters are in ENGINEERING_RULES.md Section A. Do NOT recompute them.**

---

## 📁 Project Files

| File | Contents | Status |
|------|----------|--------|
| `mario0.ZIP` | Single floor STRAP model (geometry, supports, staircases, thicknesses) | ✅ Parsed |
| `mario.ZIP` | Full 14-story building STRAP model (~420MB) | 🔲 Local — Claude Code |
| `mario2.ZIP` | BEAMD files for beam design | 🔲 Local — Claude Code |
| `meow.pdf` | Engineer's AutoCAD schematic (beams B-1 to B-9, sections) | ✅ Parsed |
| `ENGINEERING_RULES.md` | Locked parameters + drawing rules | ✅ Active |
| `CLAUDE.md` | This file — master project plan | ✅ Active |

**Exported CSVs (use directly — do not re-export unless needed):**
```
work/new_model/exported/geometry.csv        nodes + elements with PROP_NO
work/new_model/exported/slab_moments.csv    ASX/ASY top+bot + moments per element
work/new_model/exported/reactions.csv       FZ_max, FZ_min per support node
work/new_model/exported/deflections.csv     DZ per node
```

---

## 🗺️ Master Workflow Overview

```
mario0.zip (single floor)     mario.zip (full building)      mario2.zip (beamd)
        │                              │                              │
        ▼                              ▼                              ▼
  Floor geometry               14-story seismic               2 critical beams
  Slab/wall thickness          34 load combinations           Bending + shear
  Beam layout B1–B9            Column/wall reactions          Stirrups + anchorage
  As maps top + bot            Inter-story drift              Detail drawings
        │                              │                              │
        └──────────────────────────────┴──────────────────────────────┘
                                       │
                                       ▼
                            Combined Results Package
                            ├── Reinforcement drawings (PNG + DXF)
                            ├── Beam detail drawings
                            ├── Seismic analysis report
                            ├── Column / wall / pile design
                            └── Foundation pile plan
```

---

## ✅ COMPLETED WORK (as of 2026-03-22)

- [x] STRAP stbatch export pipeline (moments, As, reactions, deflections) — working
- [x] `reinforcement_maps.py` — As contour maps X/Y top/bottom (PNG output)
- [x] Material constants locked in ENGINEERING_RULES.md (B30, fcd=13, fyd=435, d=160)
- [x] Structural geometry extraction (props, beams, supports) from GEOIN binary
- [x] `bar_layout.py` — bottom slab bar layout with:
  - Slab zone colouring (Prop 3 vs Prop 4)
  - Bars skip openings (shapely coverage-based interval placement)
  - Hooks at edge endpoints only (150mm)
  - Beam lines from GEOIN binary
  - Wall and column structural markers
  - Shapely-based true perimeter outline
  - DXF export with named layers (R2010)
- [x] Structural analysis report (.docx)
- [x] ENGINEERING_RULES.md + CLAUDE.md generated

---

## 📋 PHASE 1 — Slab & Floor Analysis (mario0.ZIP)

### 1.1 Geometry Confirmed (from parsed GEOIN001.DAT)

```
Floor plan:   X = 0.12–23.09 m,  Y = 0.00–37.74 m  — COMPLEX IRREGULAR SHAPE
Slab zones:
  Prop 3:  20 cm (h_slab = 240mm),  6,767 elements,  main slab     B-30
  Prop 4:  19 cm (h_slab_b = 190mm),  883 elements,  balcony/edge  B-30
  NOTE: BOTH zones B-30. NO B-25 in this model.
Beams (all B-30, Mat 2):
  Prop 20: 50×20 cm  |  Prop 21: 50×30 cm  |  Prop 22: 55×30 cm
  107 beam members, IDs 8430–8908
Supports: 69 clusters (45 columns + 24 wall segments)
Openings: confirmed via shapely unary_union (see ENGINEERING_RULES.md Rule 1)
d_eff = 160 mm (LOCKED) | cover = 30 mm (LOCKED)
```

### 1.2 Creep & Long-Term Deflection (IS 466 §7.4)

- [ ] Effective modulus: `Ec,eff = Ec / (1 + φ)` where Ec = 29,100 MPa (LOCKED)
  - Creep coefficient φ ≈ 2.5–3.0 for Netanya coastal (relative humidity ~70%, age at loading 28 days)
- [ ] Short-term deflection: δ_st = from deflections.csv (STRAP NRES_DZ export)
- [ ] Long-term deflection: δ_lt = δ_st × (1 + φ) for quasi-permanent loads
- [ ] IS 466 deflection limits:
  - Total: δ ≤ L/250
  - Post-construction (affecting partitions): δ ≤ L/500
- [ ] Output: deflection map per zone with pass/fail status + creep table

### 1.3 Maximum Moment Extraction

- [x] STRAP moments extracted to slab_moments.csv (MX_bot, MY_bot per element)
- [x] `reinforcement_maps.py` generates contour maps (PNG)
- [ ] Verify STRAP moment envelope combination used (must state: envelope type, Comb Fd_max)
- [ ] Max moment values (from PDF output):
  - MX-_max ≈ 45.6 kN·m/m (bottom — confirmed from STRAP PDF)
  - Verify MX+, MY+, MY- maxima from slab_moments.csv

### 1.4 Slab Reinforcement Verification

All As values come from STRAP slab_moments.csv. Verification formula (IS 466 §5.3):
```
ω = 1 − √(1 − 2×MEd / (b×d²×fcd))
  where: b = 1000 mm/m, d = 160 mm (LOCKED), fcd = 13 MPa (LOCKED)
z = (1 − ω/2) × d
As = MEd / (z × fyd)   fyd = 435 MPa (LOCKED)

Manual check at MX-_max = 45.6 kN·m/m:
  ω = 0.108  →  z = 151.3 mm  →  As = 692.7 mm²/m ≈ STRAP value of 705 mm²/m ✓
```
- [ ] As_min = 251 mm²/m = Φ8@200 (LOCKED — do not recompute)
- [ ] As_max = 0.04 × 1000 × 160 = 6,400 mm²/m
- [ ] Bar spacing limits: Smax_primary = min(3×h, 400) = 400mm; Smax_secondary = 450mm
  - Only 100mm or 200mm used in this project (LOCKED per ENGINEERING_RULES.md Section B)

---

## 📋 PHASE 2 — Steel Reinforcement Maps

### 2.1 Bottom Slab Layout (bar_layout.py) — STATUS: ✅ DONE

Output files:
```
drawings/reinf_bot_layout.png   (dpi=150)
drawings/reinf_bot_layout.dxf   (R2010, named layers per ENGINEERING_RULES.md Rule 14)
```
DXF layers: SLAB_20, SLAB_19, PERIMETER, WALLS, BEAMS, COLUMNS,
BASE_X_BARS, BASE_Y_BARS, EXTRA_X_D8/10/12/14, EXTRA_Y_D8/10/12/14, HOOKS

### 2.2 Top Slab Layout — STATUS: ✅ DONE

Same script as 2.1 but using ASX_top / ASY_top from slab_moments.csv.

Key differences from bottom layout:
- Top bars (hogging) required over columns, walls, edges, re-entrant corners only
  (see ENGINEERING_RULES.md Rules 3, 6, 7)
- Cantilever zones (Prop 4): top steel is PRIMARY — runs full span + 1.5× into Prop 3
  Bottom steel in cantilever = base mesh only (Φ8@200, distribution)
- Use fbd_top = 1.71 MPa (LOCKED) for anchorage — lbd ~= 1.4× longer than bottom
- Output: `drawings/reinf_top_layout.png` + `drawings/reinf_top_layout.dxf`

Pre-drawing checklist: run RULE 12 from ENGINEERING_RULES.md before every session.

### 2.3 Bar Schedule / Quantity Takeoff

- [x] Group bars by: diameter, direction (X/Y), face (top/bottom), zone (Prop 3 / Prop 4)
- [x] Count total length per bar type (accounting for laps at 600mm)
- [x] Output: `bar_schedule.xlsx` with columns: Mark, Dia, Spacing, Length, Count, Total_kg

---

## 📋 PHASE 3 — BEAMD Analysis (mario2.ZIP)

### 3.1 Identify 2 Critical Beams

From STRAP results (slab_moments.csv + BEAMD output), select:
- **Beam 1 (ק1):** Maximum sagging moment (Md_max, governs bottom steel)
  - Expected: long span in Prop 21 or 22 (50×30 or 55×30 cm section)
- **Beam 2 (ק2):** Maximum shear or hogging moment (governs top steel + stirrups)
  - Expected: beam adjacent to core wall / column cluster

Mark each beam location on the column/beam plan drawing.

### 3.2 Material Parameters for Beam Design

```
ALL LOCKED — from ENGINEERING_RULES.md Section A:
  fck   = 30 MPa  (B30 cube — no conversion)
  fcd   = 13 MPa  (FIXED — do NOT compute fck/γc)
  fyd   = 435 MPa (B400)
  fbd_bot = 2.45 MPa  (bottom bars)
  fbd_top = 1.71 MPa  (top bars, top-cast factor applied)
  cover   = 30 mm (all sides)
```

### 3.3 Beam Effective Depth

For all beam sections (same cover = 30mm, stirrup Φ8):
```
ds = cover + Φstirrup + Φmain/2 = 30 + 8 + Φmain/2

For Φ22 main bar:  ds = 30 + 8 + 11 = 49 mm  →  d = 500 - 49 = 451 mm
For Φ20 main bar:  ds = 30 + 8 + 10 = 48 mm  →  d = 500 - 48 = 452 mm
For Φ18 main bar:  ds = 30 + 8 + 9  = 47 mm  →  d = 500 - 47 = 453 mm
```

Beam sections from STRAP model:
```
Prop 20:  bw = 200 mm,  h = 500 mm  →  check bw > 5×Φmax = 5×22 = 110 mm ✓
Prop 21:  bw = 300 mm,  h = 500 mm  →  check bw > 120 mm per IS 466/1 Table 6.4 ✓
Prop 22:  bw = 300 mm,  h = 550 mm  →  check fire resistance: F180 requires bw ≥ 120mm ✓
```

### 3.4 Bending Design (IS 466 Part 1 §5.3)

For each span of each critical beam, from BEAMD moment envelope:

```
Step 1:  ω = 1 − √(1 − 2×Md / (b×d²×fcd))
         Range check:  0.1 ≤ ω ≤ 0.4  (if ω < 0.1, use ω = 0.1)

Step 2:  z = (1 − ω/2) × d

Step 3:  As_req = Md / (z × fyd)

Step 4:  Check As_min:
         ρ_min = max{0.0013,  0.28 × fctm/fsk} = max{0.0013, 0.28×2.3/400} = 0.0016
         As_min = ρ_min × b × d

Step 5:  Choose bars from standard table:
         e.g.  As_req = 852 mm² → select 3Φ20 = 942 mm² (or per BEAMD output)
```

Moment redistribution: Max +20%, Min -10% (spans 1→2), per BEAMD setting.

### 3.5 Shear Design (IS 466 Part 1 §5.4 + Part 2 §22.4)

```
VEd from BEAMD envelope at distance d from support face.

VRd,c = [0.12 × K × (100×ρl×fck)^(1/3) + 0.15×σcp] × bw × d × 10^-3  [kN]
  where: K = 1 + √(200/d) ≤ 2.0
         ρl = As_bot / (bw × d) ≤ 0.02
         σcp = Nd/Ag (axial if any)

If VEd > VRd,c:
  Required stirrup area: Asw/s = VEd / (0.9 × d × fyd)

Stirrup spacing limits (IS 466/2 §22.4.1.2):
  Smax = 300 mm (standard zone)
  Near support: Smax = min(d/2, 300) = min(225, 300) = 225 mm
  Stirrup diameter: min Φ6, choose Φ8

Minimum stirrup ratio (IS 466/1 §9.2.2):
  ρw,min = 0.08 × √fck / fyk = 0.08 × √30 / 400 = 0.0011
```

### 3.6 Anchorage and Lap Lengths (IS 466 Part 1 §7.4–7.8)

```
Basic anchorage length:
  lb,rqd = (Φ/4) × (fyd / fbd)
  Bottom bars (fbd = 2.45 MPa): lb ≈ 44×Φ  →  lbd ≈ 40×Φ  (α1=1.0, straight bar)
  Top bars    (fbd = 1.71 MPa): lb ≈ 64×Φ  →  lbd ≈ 57×Φ

Minimum anchorage: la,min = MAX{10Φ, 100mm, 0.3×lb}

Intermediate support (IS 466/1 §7.5.3): anchor = MAX{15Φ, beam width}
End support direct bearing (IS 466/1 §7.5.5.1): la1 = (2/3)×la ≥ (2/3)×la,min

Lap splice (IS 466/1 §7.8.2.1, >60% lapped):
  lv = α2 × lb ≥ lv,min = MAX{15Φ, 200mm, 0.3×α2×lb}
  Bottom bars (>60% lapped, ≤5Φ spacing): α2 = 2.0  →  lv ≈ 76×Φ
  Top bars    (>60% lapped): α2 = 2.0  →  lv ≈ 108×Φ
  → In practice: specify lv = 55×Φ bottom, 76×Φ top (within lv,min)
```

### 3.7 Beam Reinforcement Output

For each critical beam, produce:
- [ ] STRAP/BEAMD result printout (geometry, loading, moment/shear envelope, reinforcement table)
- [ ] Elevation drawing (1:20 scale):
  - Top bars: mark, diameter, length, anchorage tails
  - Bottom bars: mark, diameter, length
  - Stirrups: diameter, spacing zone boundaries (e.g. Φ8@10 near supports, Φ8@20 mid-span)
  - Dimensions: span lengths, cover, beam depth/width
- [ ] Cross-section drawings at: end support, midspan, intermediate support
- [ ] Manual bending verification check (as in §3.4) for max moment section
- [ ] Output files: `drawings/beam_K1_detail.png`, `drawings/beam_K2_detail.png` + DXF

---

## 📋 PHASE 4 — Seismic Analysis (mario.ZIP — Full 14-Story Building)

### 4.1 Full Building Model Setup

From mario.ZIP (14-story STRAP model):
- [ ] Confirm story heights: 15 levels × 3.10 m = 46.50 m total (H)
- [ ] Confirm story weights: Wi = (Dead + SDL + kq×Live) per floor
  - kq = 0.2 for residential (IS 413 Table 8 — apartment buildings)
  - Expected: Wi ≈ 8,528 kN/floor (from reference data), Wtot ≈ 126,545 kN
- [ ] Structural system: flat slab + core walls (N-S at X≈8.9m) + perimeter frames
- [ ] Confirm model has 6 seismic load cases: EQ_X1, EQ_X2, EQ_Y1, EQ_Y2 (CQC combinations)

### 4.2 IS 413-2013 Seismic Parameters

**Location:** Netanya / Sharon coastal plain

```
Seismic hazard values (IS 413-2013, 10%/50 years):
  Ss  = 0.15g    (short-period spectral acceleration)
  S1  = 0.04g    (1-second spectral acceleration — engineer-confirmed)

Soil type: C (alluvial coastal)
  Fa = 1.60  (IS 413 Table 2, short-period site coefficient)
  Fv = 2.40  (IS 413 Table 3, long-period site coefficient)

Design spectral accelerations:
  SDS = Fa × Ss = 1.60 × 0.15 = 0.240 g
  SD1 = Fv × S1 = 2.40 × 0.04 = 0.096 g

Importance factor: I = 1.0  (residential building, occupancy category B)
  Note: if building houses > 200 persons → I = 1.2 (check per IS 413 §204.3 Table 4)

Ductility reduction factor:
  K = 1.5  (engineer-confirmed — from STRAP model setup, IS 413 Table 5)
```

### 4.3 Response Spectrum (IS 413 §202.3)

```
T0  = 0.2 × SD1/SDS = 0.2 × 0.096/0.240 = 0.080 sec
Ts  =       SD1/SDS =       0.096/0.240 = 0.400 sec
TL  = 7.0 sec (long-period transition, IS 413 §202.3)

Sa(T) piecewise:
  0       ≤ T < T0  :  Sa = SDS × (0.4 + 0.6×T/T0)
  T0      ≤ T < Ts  :  Sa = SDS = 0.18 g
  Ts      ≤ T < TL  :  Sa = SD1 / T
  TL      ≤ T       :  Sa = SD1×TL / T²

Design seismic coefficient: Cd = Sa(T) × I / K
```

### 4.4 Fundamental Period

```
Empirical (IS 413 §203.4):  T = 0.05 × H^(3/4) = 0.05 × 46.5^0.75 ≈ 0.89 sec
→ Sa(0.89) = SD1/T = 0.09/0.89 = 0.101 g
→ Cd = 0.101 × 1.0 / 2.4 = 0.042

From STRAP modal analysis: use the CQC modal T value (expected ≈ 0.83–0.90 sec for X, Y)
  Rule: if STRAP T > 1.4×T_empirical → use 1.4×T_empirical (IS 413 §203.4 upper limit)
```

### 4.5 Structural Regularity Check (IS 413 §203.1)

```
Horizontal regularity: CHECK
  - X-direction: check for torsional irregularity (max/min story drift ratio ≤ 1.2)
  - Y-direction: approximate symmetry exists (from plan geometry)
  - If horizontally irregular → apply 3D CQC analysis (already done in STRAP)

Vertical regularity: CHECK soft story and weak story
  - Soft story: Ki ≥ 0.7×Ki+1 and Ki ≥ 0.8×avg(Ki+1, Ki+2, Ki+3)
  - Weak story: Vi ≥ 0.8×Vi+1
  (expected OK based on uniform story heights and consistent structural system)
```

### 4.6 Computational Method (IS 413 §303.2)

Use STRAP 3D response spectrum analysis (CQC combination):

```
Required modal mass participation: ≥ 90% cumulative
  Add modes until Σ(Wn/Wtot) ≥ 0.90

Load cases defined in STRAP (6 seismic cases):
  Case 3: CQC EQ_X1 + 0.30×EQ_X2  (X primary)
  Case 4: CQC EQ_X1 - 0.30×EQ_X2
  Case 5: CQC EQ_X2 + 0.30×EQ_X1  (Y primary)
  Case 6: CQC EQ_X2 - 0.30×EQ_X1

Quasi-permanent live load factor for seismic mass: kq = 0.2
  Mass per floor = (Dead + SDL + 0.2×Live) / g

85% scaling rule (IS 413 §303.3): if CQC base shear < 0.85×Vs (static),
  scale up all response spectrum results by factor (0.85×Vs / VCQC)
```

### 4.7 Load Combinations (34 total — IS 413 §303.2 + IS 466)

```
Gravity combinations:
  Comb 1:  Fser  = 1.0×Dead + 1.0×SDL + 1.0×Live               (service)
  Comb 2:  Fd    = 1.4×Dead + 1.4×SDL + 1.6×Live               (ULS gravity)

Seismic combinations (32 combinations for ±X, ±Y, ±30% orthogonal):
  General form: 1.0×Dead + 1.0×SDL + 0.2×Live ± 1.0×EQ_primary ± 0.3×EQ_secondary

  Combs 3–34 follow the pattern from IS 413 §303.2:
    ± CQC(X1+dx2) × 1.00  +  ± CQC(X2+dx1) × 0.30   (X governs)
    ± CQC(X2+dx1) × 1.00  +  ± CQC(X1+dx2) × 0.30   (Y governs)
  with all sign permutations = 4 × 4 × 2 = 32 seismic combinations

  [Set up in STRAP combinations table — 34 combinations total as per reference]
```

### 4.8 Checks to Perform and Record

```
(A) Story drift (IS 413 §204.4 + Table 7 for damage control):
    θ = Δui / hi ≤ 0.004  (for all stories, all seismic combinations)
    Stability coefficient: θs = Δ×P / (V×h×Cd) ≤ 0.10

(B) Weak story (IS 413 §203.1):
    Vi / Vi+1 ≥ 0.80  for all stories

(C) Soft story (IS 413 §203.1):
    Ki / Ki+1 ≥ 0.70  AND  Ki / avg(Ki+1,Ki+2,Ki+3) ≥ 0.80

(D) P-Δ effect: if θs > 0.10 → magnify drifts by 1/(1-θs)

Report format: tables matching reference format (story number, height, drift mm,
Max.Defl., X1-Drift, X2-Drift, Weight kN) for each seismic direction.
```

### 4.9 Seismic Output Files

- [ ] STRAP seismic result printouts (modal table, CQC forces per story)
- [ ] Story drift tables for all 4 seismic directions (DX2+X1, DX2-X1, DX1+X2, DX1-X2)
- [ ] Stability coefficient (θ) tables
- [ ] Weak story + soft story check tables
- [ ] Response spectra plots (Sa vs T, both X and Y)
- [ ] Report: `seismic_analysis_report.docx`

---

## 📋 PHASE 5 — Support Reactions & Vertical Element Design

### 5.1 Extract Base Reactions at Level 0

From mario.ZIP STRAP full building model, extract at ALL support nodes under ALL 34 combinations:

```
Reaction components per support node:
  N  (Fz)  [kN]   — vertical (axial on foundation)
  Vx       [kN]   — horizontal in X
  Vy       [kN]   — horizontal in Y
  Mx       [kN·m] — moment about X
  My       [kN·m] — moment about Y

Export method: STRAP stbatch with #NRES_FZ (already done for static in reactions.csv)
For full seismic envelope → export per combination or use STRAP envelope result.

Service reactions (Fser): basis for pile sizing
Factored reactions (Fd):  basis for structural design of pile, cap, column
```

### 5.2 Reaction Summary and Critical Elements

- [ ] Build reaction envelope table: for each of 69 support clusters, max N and min N under all 34 combos
- [ ] Identify: 5 heaviest loaded columns, 3 most critical wall segments
- [ ] Flag uplift cases (Fz < 0 under seismic combinations)
- [ ] Compare static Fser vs seismic Fd — find governing combination per node
- [ ] Output: `support_reactions_envelope.xlsx`

### 5.3 Column Design (IS 466 Part 2 §28 + §21.5)

**Select most critical column** (highest Nd + significant biaxial moments from STRAP).
Expected: corner column or column at X≈8.9m core junction.
Reference typical section: 40×110 cm, Nd ≈ 296 ton (factored).

#### 5.3.1 Geometric Checks

```
Minimum width (IS 466/1 Table 6.4 §16): bw ≥ 120 mm  ✓
Fire resistance (IS 466/1 Table 6.15): F180 requires bw ≥ 160 mm  ✓  (400mm > 160mm)
Slenderness check (IS 466/2 §28.6): λ = l0/i ≤ 140 (braced frame)
  where l0 = 0.7×l (assumed braced), i = √(I/A)
```

#### 5.3.2 Effective Depth and Cover

```
ds = cover + Φstirrup + Φmain/2 = 30 + 8 + Φmain/2
  Φ14 main: ds = 30+8+7 = 45 mm  →  d = h - 45 mm
  Φ20 main: ds = 30+8+10 = 48 mm  →  d = h - 48 mm
```

#### 5.3.3 Stirrup Design (IS 466 Part 2 §28.6.2)

```
Min stirrup diameter:
  Φstirrup_min = max{6mm, 0.25×Φmax_longitudinal} = max{6, 0.25×Φmax}

Stirrup spacing S in standard zone:
  S ≤ min{bc, 16×ΦL, 250mm}
  where bc = smaller column dimension

Confinement zone S1 (IS 413 + IS 466/2 §28.6.2):
  S1 ≤ 0.60 × S
  Zone length l1 = max{hc, lc/6, 450mm}
  where hc = larger column dimension, lc = clear height between slabs

[Example for 40×110 column, Φ14 bars, Φ8 stirrups]:
  S = min{400, 16×14, 250} = min{400, 224, 250} = 224 mm → use 220 mm
  S1 = 0.60 × 220 = 132 mm → use 130 mm
  Zone = max{1100, lc/6, 450} = max{1100, ...} = 1100 mm at top and bottom
```

#### 5.3.4 Longitudinal Reinforcement (IS 466 Part 2 §28.6.1)

```
As_min1 = 0.008 × Nd / fcd                  (axial compression governs)
As_min2 = 0.004 × b × h                     (IS 466/2 §28.6.1)
As_max  = 0.04  × b × h
ρmin = max(As_min1, As_min2)

[Example 40×110 cm, Nd = 3000 kN, fcd = 13 MPa]:
  As_min1 = 0.008 × 3,000,000/13/100 = 18.5 cm²  (note: /100 for cm²)
  As_min2 = 0.004 × 40 × 110 = 17.6 cm²
  → As_min = 18.5 cm²  → choose 12Φ14 = 18.5 cm² (minimum)
```

#### 5.3.5 Bending Capacity Check (IS 466 Part 2 §5.4.4, biaxial)

```
αN = Nd / (Ag × fcd)   [dimensionless axial ratio]
   where Ag = b × h (gross cross-section area)

Nd_capacity = αN × Ag × fcd

Biaxial bending capacity:
  Md ≤ Ds × (βs × ΣAs × fyd + βc × Ag × fcd) × 10^-4  [ton·m]
  where Ds = D - 2×ds  (distance between extreme bar layers)
  βs, βc from IS 466 Table 5.1 as function of αN

Check: Md_design ≤ Md_capacity ✓ (output for both Mx and My axes)
```

#### 5.3.6 Column Output

- [ ] Column detail drawing (elevation + cross-section A-A):
  - Longitudinal bars with marks, diameters, lengths
  - Confinement zone (S1) and standard zone (S) stirrups labelled
  - Helical stirrup option for circular heads (if applicable)
  - Dimensions: column size, cover, clear height, lap splice zone
- [ ] Output: `drawings/column_design.png` + DXF

### 5.4 Core Wall & Shear Wall Design (IS 466 + IS 413 §404)

**Elements:** Core walls at X≈8.9m running N-S, and outer perimeter walls.
**Wall thicknesses:** 25 cm (most walls), 35 cm (some external walls).

#### 5.4.1 Vertical Distributed Reinforcement (IS 413 §404.2.4)

```
Min vertical ratio: ρv ≥ 0.25% each face (IS 413 §404.2.4.1)
  ρv = 2As / (b × s)

For b = 250 mm walls:
  Use 2×Φ10@200 each face:
    ρv = 2×(π×10²/4) / (250×200) = 0.314% > 0.25% ✓

For b = 350 mm walls (outer walls):
  Use Φ18@200 + Φ14@100 (staggered each face):
    ρv = 2×[π×18²/4 / (350×200) + π×14²/4 / (350×100)] = 0.8% > 0.25% ✓

Bar diameter max: Φ ≤ bw/10 = 25mm (for 250mm wall)
Bar spacing max: 200mm
```

#### 5.4.2 Horizontal Distributed Reinforcement (IS 413 §404.2.4.2)

```
Min horizontal ratio: ρh ≥ 0.25% each face
  ρh = 2As / (b × sh)

Standard: Φ8@150 (double layer):
  ρh = 2×(π×64/4) / (350×150) = 0.192%  <  0.25%  (NOT OK for b=350mm)

Use Φ8@100 where required:
  ρh = 2×(π×64/4) / (350×100) = 0.287% > 0.25% ✓

Spacing limits: sh ≤ min{bw, 200mm}
Max bar spacing in מרחב מוגן (protected space): 100mm (civil defence requirement)
```

#### 5.4.3 Concentrated Boundary Reinforcement (IS 466/2 §29.3.6 + IS 413 §404.3)

```
At every wall end, corner, and opening edge:
  Concentrated bars (מרוכז): As_conc ≥ 0.001 × bw × L_wall
  [Example: bw=250mm, L=11000mm → As_min = 0.001×250×11000 = 2750 mm² = 10Φ20]
  Min 6 bars per concentraded zone, diameter ≥ 12mm
```

#### 5.4.4 Wall Openings (Doors and Windows)

```
At each door/window opening in the wall:
  Trimmer bars: 2 bars each side of opening (vertical + horizontal)
    Quantity = bars cut by opening × 1.0 (replace interrupted bars)
    Length: extends lbd beyond corner + opening height/width
  Diagonal bars at all 4 corners of opening: 2Φ10 at 45°, L = 800mm

[See reference drawing: wall with door/window opening, קיר עם פתח]
```

#### 5.4.5 Vertical Bar Lap Splice in Walls

```
Lap splice for vertical bars (tension zone, dense — >60% lapped):
  lv = α2 × lb ≥ lv,min = MAX{15Φ, 200mm}
  α2 = 2.0 (>60% lapped bars, top cast)
  lb,top = (Φ/4) × (fyd/fbd_top) = (Φ/4) × (435/1.71) = 63.6Φ
  lv = 2.0 × 63.6Φ = 127Φ → practical: lv ≈ 80Φ (IS 466/1 Table 7.4 with cv>5Φ)
```

#### 5.4.6 Shear Wall Design (IS 413 §404.2.2 + IS 466/2 §29)

```
For each critical wall segment from STRAP:
  VEd  = factored shear from STRAP (seismic combination governs)
  MEd  = factored moment from STRAP
  Nd   = factored axial from STRAP

In-plane shear check:
  τEd = VEd / (bw × d) ≤ τRd,max = 0.2 × fcd = 0.2×13 = 2.6 MPa
  VRd,s = (Ash/sh) × fyd × 0.9 × d  [shear by horizontal bars]

Out-of-plane bending: design as column (§5.3) with wall thickness as "column" width
```

#### 5.4.7 Wall Design Output

- [ ] Core wall elevation drawing (Walls 1 and 2):
  - Distributed vertical and horizontal bars with spacing
  - Concentrated bars at ends and opening edges
  - Lap splice zones marked
  - Dimensions: wall length, height (story), thickness
- [ ] Cross-sections at representative locations
- [ ] Output: `drawings/wall_K1_design.png`, `drawings/wall_K2_design.png` + DXF

### 5.5 Pile Design (IS 940 Part 1 + IS 466 Part 2 §31)

#### 5.5.1 Select Design Pile

From Step 5.2, select most critical pile position (max service reaction Fser).
**Basis for pile sizing: service loads ONLY (Fser) per geotechnical report convention.**

```
Identify pile diameter from geotechnical report capacity table:
  D=600mm → P_allow=80 ton, L=12m  |  D=700mm → P_allow=89–110 ton
  D=800mm → P_allow=121–157 ton     |  D=900mm → P_allow=144–198 ton
  D=1000mm→ P_allow=198–276 ton     |  D=1100mm→ P_allow=276–294 ton

Select D such that Fser ≤ P_allow
(Tolerance: ±4m on pile length for same diameter)
```

#### 5.5.2 Pile Axial Capacity (IS 940 §3.7.3.6)

```
Pile bearing capacity formula:
  Z = (700×d − 0.5×P) × K    [kN, service load basis]
  where:
    d = pile diameter [m]
    P = service axial load on pile [kN]
    K = 1.4 (tested piles / bored piles)
        K from formula 3.4 for non-tested piles:
          K = (LL/60) × (γd/16) × (20/ω)   with  0.7 < K < 1.4

Z > 0 means pile in compression (no uplift demand)
If Z < 0 → check pull-out capacity separately
```

#### 5.5.3 Pile Section — Longitudinal Reinforcement

```
Minimum reinforcement ratio (governing criterion):
  IS 466/2 §31.2.2.2 — three zones:
    Ag ≤ 0.50 m²                   → ρ_min = 0.50%
    0.50 m² < Ag < 1.00 m²         → interpolate between 0.50% and 0.25%;
                                       As_min ≥ 2500 mm² in all cases
    Ag ≥ 1.00 m²                   → ρ_min = 0.25%; As_min ≥ 2500 mm²

  IS 940: ρ_min = 0.50% (governs over IS 466 for all piles in this project)
  Geotechnical report: ρ_min = 0.388% (for D=1100mm from report)
  → Governing: ρ_min = 0.50% (IS 940 controls in all cases)

Longitudinal bars:
  Min diameter: 16mm (IS 466/2 §31.2.2.2); IS 940 allows Φ≥12mm → use Φ18
  Min number: 6 bars, arranged symmetrically (axisymmetric layout)
  Max spacing between bars at pile perimeter: 200mm

PILE COVER (IS 466/2 §31.2.2.2):
  cover_pile = 60 mm  ← DIFFERENT from slab/beam/column cover (30mm)
  The standard explicitly states: "כיסוי הזיון המינימלי בכלונס 60 מ"מ"
  Geotechnical report may require more — use the larger value.

Bar arrangement:
  ds    = cover_pile + Φ_spiral + Φ_main/2 = 60 + 8 + Φ_main/2
  Ds    = D − 2×ds   (diameter of bar ring)
  S     = π × Ds / n  (arc spacing between bar centres)

[Example: D=1100mm, 20Φ18, ds=60+8+9=77mm]:
  Ag = π×1100²/4 = 950,331 mm²
  Ds = 1100 − 2×77 = 946 mm
  S = π×946/20 = 149mm  ≤ 200mm ✓
  ΣAs = 20×π×18²/4 = 5,089 mm²  →  ρ = 5089/950331 = 0.535% > 0.5% ✓
```

#### 5.5.4 Pile Shear Check — No Shear Reinforcement Zone

Per IS 466 Part 1 §5.8 (Design for shear in piles — beams without shear reinforcement):
```
VRd,c = [0.12×K×(100×ρl×fck)^(1/3) + 0.15×σcp] × bw×d × 10^-3  [kN]
  K = 1 + √(200/d_eff) ≤ 2.0
  ρl = ΣAs / (bw × d)  ≤ 0.02
  σcp = Nd / Ag  ≤ 0.2×fcd (axial compression contribution)
  bw = diameter of pile (circular section)
  d_eff = pile depth to centroid of steel (use D×0.82 approximately)

Horizontal seismic force per pile:
  Vh = Cd × W_tributary / n_piles
  (lateral distribution weighted by pile diameter if multiple sizes)

Check: VEd ≤ VRd,c  (if not → provide helical/ring shear reinforcement)
```

#### 5.5.5 Pile Transverse (Helical) Reinforcement

```
Min transverse diameter (IS 466/2 §31.2.2.2):
  Φh ≥ max{8mm, 0.25×ΦL}
  → Φ18 main bars: max{8, 0.25×18} = max{8, 4.5} = 8mm → use Φ8

Standard zone pitch (IS 466/2 §31.2.2.2):
  sh ≤ min(2×D, 250mm)
  For D=1000mm: min(2000, 250) = 250mm  → use Φ8@200mm (conservative)
  For D=1100mm: min(2200, 250) = 250mm  → use Φ8@200mm
  [Note: old formula min(0.25×D, 250mm) was incorrect — correct is min(2×D, 250mm)]

Top confinement zone (IS 466/2 §31.2.2.2 + IS 413):
  Length:   h_top ≥ max(2×D, 1500mm)
    D=1000mm → max(2000, 1500) = 2000mm = 2.0m
    D=1100mm → max(2200, 1500) = 2200mm = 2.2m
  IS 466/2 pitch limit:   sh_top ≤ 0.5 × sh_standard = 0.5 × 250 = 125mm
  IS 413 seismic tightens: sh_top ≤ 100mm  (governs)

Design spiral pitch:
  Top zone  (pile head to −h_top):  Φ8 @ 100 mm  (IS 413 seismic governs)
  Lower zone (−h_top to pile tip):  Φ8 @ 200 mm  (standard zone)
```

#### 5.5.6 Pile Pull-out (Uplift) Check

```
For piles under seismic uplift (tension) combinations:
  Z_tension = (700×d − 0.5×P) × K   (using negative P for uplift)
  If Z_tension < 0 → pile pulls out → need shaft friction only:
    Zt = shaft friction from geotechnical report
  As_pullout = |Z_tension| / (fyd × 0.9)   [additional anchor steel if needed]

[If P = service load is small or negative → pile is in uplift → verify with geotech]
```

#### 5.5.7 Pile Cap Design

```
Pile cap height H_cap = max{anchorage_length_pile, anchorage_length_column}
  Anchorage of pile bars into cap: la = (2/3)×lbd (IS 466/1 §7.5.5.1)
  Anchorage of column bars into cap: lbd per Rule 4 of ENGINEERING_RULES.md

Pile cap geometry: circular (same diameter as pile) for single pile under wall/column
  Continue pile confinement stirrups through full cap height

Single pile under column: cap acts as transfer element — no separate bending design
  unless eccentricity e > D/6 from column CL
```

#### 5.5.8 Pile Plan Output

- [ ] Pile plan drawing showing:
  - Each pile location with: D (diameter), L (length), P[ton] (service capacity)
  - Pile numbering grid
  - Critical pile (design pile) with full calculation reference
- [ ] Pile cross-section drawing:
  - Longitudinal bars, spiral, cover
  - Top zone (dense stirrups) vs lower zone labelled
  - Head detail with column/wall connection
- [ ] Output: `drawings/pile_plan.png`, `drawings/pile_K110_detail.png` + DXF

---

## 📋 PHASE 6 — Foundation Plan

### 6.1 Foundation System

Based on Phase 5 reactions and geotechnical report:
```
System: Bored piles + circular pile caps / heads
  (all support clusters receive individual piles based on Fser)

Pile types used (from geotechnical report capacity table):
  Interior core area:   D=1100mm,  L=22–24m,  P_allow=260–294 ton
  Interior columns:     D=900mm,   L=20–22m,  P_allow=170–200 ton
  Edge columns/walls:   D=700mm,   L=18m,     P_allow=110–125 ton

For each cluster: n_piles = ceil(Fser_max / P_allow_selected_D)
  → most locations: 1 pile per column, 1–2 piles per wall segment
```

### 6.2 Pile Plan Drawing

Produce annotated pile plan at foundation level:
```
For each pile position mark:
  D=Øxxx   (diameter in mm)
  L [m]=xx (length in m from cut-off level)
  P [ton]=xxx (allowable service capacity)
```

Scale: 1:100 or 1:200 to match slab plan extent (X: 0–23m, Y: 0–38m)

### 6.3 Pile Cap / Pile Head Design

For each pile:
```
Cap height (governs pile-column interface):
  H_cap ≥ max{anchorage of column bars, anchorage of pile bars}
  Typically H_cap = 90–100cm for D=1100mm pile

Cap shape: circular (same diameter as pile) or rectangular if multiple piles

Reinforcement in cap:
  Continue pile helical stirrups through cap
  Additional top/bottom mat if cap is eccentric or carries biaxial moment
```

### 6.4 Output Files

- [ ] `drawings/pile_plan.dxf` + `drawings/pile_plan.png`
- [ ] `pile_schedule.xlsx`: pile ID, X, Y, D, L, P_allow, Fser_applied, status

---

## 📋 PHASE 7 — Detail Drawings

### 7.1 Beam-to-Column Connection Detail

Scale 1:10 or 1:20. Content:
```
Plan view:     beam width + column width, bar arrangement
Section A-A:   through beam depth — top/bottom bars, stirrups, cover
Section B-B:   through column — beam bars anchored into column, lbd noted
Annotations:
  - fbd_top=1.71 MPa → lbd top bars
  - fbd_bot=2.45 MPa → lbd bottom bars
  - Stirrup zone: Φ8@S (standard) and Φ8@S1 (confinement)
  - Concrete grade: B30  |  Rebar: B400  |  cover=30mm
```

### 7.2 Wall-to-Slab Connection (Typical Floor)

Scale 1:10. Content:
```
Vertical section through wall-slab junction at typical floor:
  - Slab top bars (hogging) extending into wall with full lbd_top
  - Slab bottom bars stopping at wall face with hook (if required)
  - Wall vertical bars passing through slab zone (continuous or lapped)
  - Wall horizontal bars at slab level
  - Construction joint location and treatment
  - Dowel bars at constr. joint: Φ10@300 alternating faces, l=800mm
```

### 7.3 Elevator / Staircase Core — Vertical Section

From mario0.ZIP opening geometry (Opening 1: Y=11.0–13.6m, X=8.86–11.05m):
```
Content:
  Full height section from foundation to roof (14 floors × 3.1m + 1.55m)
  - Core wall thickness (confirmed from GEOIN)
  - Slab edge beam at shaft perimeter (prop 22 beams: 55×30)
  - Opening trimmer bars at elevator door openings per floor
  - Floor-to-floor connection at shaft walls
  - Pit detail at ground level (depth tbc from drawings)
  - Lintel above door openings: beam dimensions + reinforcement
```

### 7.4 Full Building Cross-Section (The "Pretty Drawing")

Full structural section through building, all 14 floors:
```
Scale: 1:200 or 1:250
Content:
  - 15 floor levels, level marks (±0.00 to +46.50m), story height = 3.10m
  - Slab thickness per zone (Prop 3: 24cm, Prop 4: 19cm)
  - Beam depths at each floor (50cm and 55cm beams)
  - Column sections with dimensions at each floor
  - Core walls running full height with thickness annotations
  - Foundation level (pile cut-off at e.g. −1.50m)
  - Material callouts: בטון ב30, פלדה ב400, ציפוי 30מ"מ
  - Key horizontal dimensions (main spans)
  - Title block: project name, engineer, date, scale, drawing number
```

---

## 🗂️ Output Files Summary

| # | Output File | Format | Phase | Status |
|---|-------------|--------|-------|--------|
| 1 | Structural analysis report (floor) | `.docx` | 1 | ✅ Done |
| 2 | Reinforcement contour maps (As maps) | `.png` | 1.3 | ✅ Done |
| 3 | Bottom slab layout drawing | `.png`+`.dxf` | 2.1 | ✅ Done |
| 4 | Top slab layout drawing | `.png`+`.dxf` | 2.2 | ✅ Done |
| 5 | Bar schedule / quantity takeoff | `.xlsx` | 2.3 | ✅ Done |
| 6 | Beam K1 detail drawing | `.png`+`.dxf` | 3.7 | 🔲 |
| 7 | Beam K2 detail drawing | `.png`+`.dxf` | 3.7 | 🔲 |
| 8 | Seismic analysis report | `.html` | 4.9 | ✅ Done |
| 9 | Story drift + stability tables | `.xlsx` | 4.8 | ⚠ Requires STRAP Model 2 (Dynamic licence) |
| 10 | Support reactions envelope | `.xlsx` | 5.2 | ✅ Done (base_reactions_envelope.xlsx) |
| 11 | Column design drawing | `.png`+`.dxf` | 5.3 | 🔲 |
| 12 | Core wall design drawings (K1, K2) | `.png`+`.dxf` | 5.4 | 🔲 |
| 13 | Pile plan drawing | `.png`+`.dxf` | 5.5 + 6.2 | ✅ Done (pile_plan.png/dxf — 71 clusters, 85 piles) |
| 14 | Pile cross-section + head detail | `.png`+`.dxf` | 5.5 | ✅ Done (pile_design_ph5.png) |
| 15 | Pile schedule | `.xlsx` | 6.4 | ✅ Done (pile_schedule.xlsx) |
| 16 | Beam-column connection detail | `.png`+`.dxf` | 7.1 | 🔲 |
| 17 | Wall-slab connection detail | `.png`+`.dxf` | 7.2 | 🔲 |
| 18 | Elevator core section | `.png`+`.dxf` | 7.3 | 🔲 |
| 19 | Full building section | `.png`+`.dxf` | 7.4 | 🔲 |

---

## 🔧 Standards Reference

| Standard | Title | Used In |
|----------|-------|---------|
| IS 466/1 | Design of Concrete Structures — Part 1 | Materials, slab, beam, anchorage |
| IS 466/2 | Design of Concrete Structures — Part 2 | Columns, walls, piles, details |
| IS 1225 | Loads on Structures | Load values: G, Q, SDL |
| IS 413-2013 | Seismic Design of Buildings | Earthquake analysis, combinations |
| IS 898 | Steel for Concrete Reinforcement | Rebar grades B400, B500 |
| IS 940 Part 1 | Deep Foundations — Bored Piles | Pile axial capacity, reinforcement |

---

## ⚠️ ENGINEER NOTES & OPEN ISSUES

1. **Live load:** Interior LL = 0.15 t/m² in mario0 model — BELOW IS 1225 minimum of 0.20 t/m². **Must be confirmed by engineer before final output.**

2. **Seismic parameters:** Ss, S1 values for Netanya must be read from IS 413-2013 Annex A hazard map. Context dump values (Zone 2A, ag=0.10g) are approximate — verify with STRAP IS 413 setup in mario.ZIP.

3. **Importance factor:** I=1.0 assumed (residential). If building serves > 200 persons → I=1.2 (IS 413 Table 4).

4. **K factor / ductility level:** K=2.4 used based on reference (medium ductility, flat slab + shear wall, regular building). Context dump states q=3.5 — confirm which IS 413 table row applies.

5. **Geotechnical report:** Pile capacities, soil moduli, and minimum pile reinforcement ratios come from the site-specific geotechnical report. Request this report before Phase 6.

6. **Binary STRAP files:** `RESLT001.DAT`, `DFRES001.DAT`, `ELRES001.DAT` are STRAP binary format. Use STRAP's stbatch post-processor with correct tokens (#NRES_FZ, etc.) — do NOT write a custom binary parser.

7. **RULE 14 — Uncertainty:** If any engineering decision is unclear (stirrup zone boundary, pile depth selection, opening trimmer quantity), STOP and ask the engineer before proceeding. Do not make silent assumptions.

---

## 🚀 Claude Code — Recommended Session Start

```
1. Read ENGINEERING_RULES.md completely.
2. Run Pre-Drawing Checklist (Rule 12) and show each item with status.
3. State which phase / task you are about to execute.
4. Confirm locked values from Section A before using any material parameter.
5. Get all As/moment values from exported CSVs — never recompute from Python.
6. After every drawing output: verify Rule 13 sanity checks.
7. Generate PNG (dpi=150) + DXF (R2010) after every code change.
8. If uncertain about ANY engineering decision → STOP and ask.
```

---

*CLAUDE.md — Project: Aya_Strap | 14-Story RC Building, Netanya*
*D:\Users\mario\Desktop\claude\Aya_Strap\*
*Parameters locked: 2026-03-22 | Updated: 2026-03-22*
