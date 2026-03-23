# Engineering Guide — 14-Story RC Building, Netanya
**Step-by-step structural design workflow for Claude to follow**

| | |
|---|---|
| Project | 14-Story RC Residential Building, Netanya, Israel |
| Software | STRAP (ATIR) + BEAMD |
| Standards | IS 466/1+2, IS 413-2013, IS 1225, IS 940, IS 898, IS 1309-2022 |
| Models | mario0.ZIP (single floor), mario.ZIP (full building), mario2.ZIP (BEAMD) |
| Date | 2026-03-23 |

> ⚠️ **RULE:** All material parameters in this guide are LOCKED. Never recompute or override.
> Source of truth: `ENGINEERING_RULES.md`. Read it before every session.

---

## Table of Contents

1. [Project Overview & Locked Parameters](#chapter-1)
2. [STRAP stbatch Workflow](#chapter-2)
3. [Slab Analysis (IS 466/1, IS 1225)](#chapter-3)
4. [Slab Reinforcement Design (IS 466/1)](#chapter-4)
5. [Beam Design — BEAMD (IS 466/1)](#chapter-5)
6. [Seismic Analysis (IS 413-2013)](#chapter-6)
7. [Column Design (IS 466/2 §28)](#chapter-7)
8. [Core Wall Design (IS 466/2 §29 + IS 413 §404)](#chapter-8)
9. [Pile Design (IS 940 Part 1 + IS 466/2 §31)](#chapter-9)
10. [Mamad Design (IS 1309-2022)](#chapter-10)
11. [Foundation Plan (IS 940 + IS 466/2)](#chapter-11)
12. [Detail Drawings Reference](#chapter-12)
- [Appendix A — Locked Material Parameters](#appendix-a)
- [Appendix B — All 34 Load Combinations](#appendix-b)
- [Appendix C — Anchorage & Lap Length Reference](#appendix-c)

---

## Chapter 1 — Project Overview & Locked Parameters {#chapter-1}

This guide covers the complete structural design workflow for a 14-story reinforced concrete
residential building in Netanya, Israel. Workflow uses STRAP (ATIR) for FEM analysis and BEAMD
for beam design.

### 1.1 Building Data

- Plan: X = 0.12–23.09 m, Y = 0.00–37.74 m — irregular shape
- Height: 14 stories × 3.20 m = 44.80 m total
- Structural system: flat slab + core walls (N-S at X≈8.9 m) + perimeter frames
- STRAP Model 1: single floor — `mario0.ZIP` (static analysis, stbatch OK)
- STRAP Model 2: full building — `mario.ZIP` (seismic, requires full licence)

| Element | Prop | Dimensions | Notes |
|---------|------|-----------|-------|
| Slab (main) | Prop 3 | h = 240 mm, B30 | 6,767 elements, 604 m²/floor |
| Slab (balcony/edge) | Prop 4 | h = 190 mm, B30 | 883 elements, 80 m²/floor |
| Beam (narrow) | Prop 20 | bw=200 mm, h=500 mm | 107 total beam members |
| Beam (standard) | Prop 21 | bw=300 mm, h=500 mm | Most beams |
| Beam (deep) | Prop 22 | bw=300 mm, h=550 mm | Perimeter, edge beams |
| Support clusters | — | 69 total | 45 columns + 24 wall segments |
| Openings | — | 2 confirmed | Stairwell ~2.2×2.6m; void ~3.9×1.7m |

### 1.2 Locked Material Parameters

> ⚠️ **All values below are LOCKED. Do NOT recompute or change.**

| Parameter | Value | Standard / Source |
|-----------|-------|-------------------|
| fck (cube strength) | **30 MPa** | IS 898 — B30 |
| fcd (design) | **13 MPa** | IS 466/1 §3.1 — do NOT use fck/1.5 |
| fctm (mean tensile) | 2.3 MPa | IS 466/1 §3.1 |
| fctk (char. tensile) | 1.6 MPa | IS 466/1 |
| fyd (rebar, B400) | **435 MPa** | IS 466/1 §3.2 = 500/1.15 |
| fbd_bot (bond, bottom bars) | **2.45 MPa** | IS 466/1 §7.4 — good bond, bottom cast |
| fbd_top (bond, top-cast bars) | **1.71 MPa** | IS 466/1 §7.4 — top cast factor applied |
| Ec (concrete modulus) | 29,100 MPa | IS 466/1 §3.1 |
| Es (steel modulus) | 200,000 MPa | IS 466/1 §3.2 |
| γ_concrete | 25 kN/m³ | IS 1225 |
| cover (all sides) | **30 mm** | IS 466/1 §4 — coastal XC2 |
| d_eff (slab, Prop 3) | **160 mm** | h=240, cover+Φ8/2=24mm |
| d_eff (slab, Prop 4) | **110 mm** | h=190, cover+Φ8/2=24mm |
| As_min (slab) | **251 mm²/m = Φ8@200** | IS 466/1 §9.2 |
| As_max (slab) | 6,400 mm²/m | IS 466/1 §9.2 = 0.04×1000×160 |

### 1.3 Bar Layout Rules (ENGINEERING_RULES.md §B)

- **Permitted spacings:** 100 mm or 200 mm ONLY
- **Permitted diameters:** Φ8, Φ10, Φ12, Φ14 (slab); Φ16, Φ18, Φ20, Φ22 (beams/columns/piles)
- Bar length range: 2,000–8,000 mm; lap splice = 600 mm at all joints
- Hook at free edge endpoints only = 150 mm (NOT at intermediate laps)
- Extra bars extend 40×Φ beyond demand zone (anchorage zone)

---

## Chapter 2 — STRAP stbatch Workflow {#chapter-2}

> ℹ️ All structural results must come from STRAP via stbatch. Never replace STRAP output with
> manual Python calculations.

### 2.1 stbatch Command Syntax

```
stbatch.exe  <script.dat>  <model_folder_path>

Exit codes:
  66 = Success (results written)
  5  = Licence error (trial licence blocks dynamic module)
  39 = Partial result (some results written, others failed)
   0 = Unknown error
```

### 2.2 Export Tokens

| Result Needed | stbatch Token | CSV Output |
|---------------|--------------|------------|
| Slab moments Mx (sagging/hogging) | `#ERES_MX+` / `#ERES_MX-` | slab_moments.csv |
| Slab moments My | `#ERES_MY+` / `#ERES_MY-` | slab_moments.csv |
| Slab As X-direction | `#ERES_ASX+` / `#ERES_ASX-` | slab_moments.csv |
| Slab As Y-direction | `#ERES_ASY+` / `#ERES_ASY-` | slab_moments.csv |
| Node deflections (vertical) | `#NRES_DZ` | deflections.csv |
| Support reactions (vertical) | `#NRES_FZ` | reactions.csv |
| Support reactions (all 6 DOF) | `#NRES_FX/FY/FZ/MX/MY/MZ` | reactions.csv |
| Geometry (nodes + elements) | `#GEOM` | geometry.csv |
| Beam shear/moment | `#ERES_FX/FY/MZ` | beam_forces.csv |
| Story lateral forces | `#NRES_FX` per floor | story_forces.csv |

### 2.3 Script Structure — Full Examples

```dat
# Example: run_reactions.dat — single combination
#MODEL  C:\mario\STRAP\mario0
#OPEN
#COMB  3              ; select ULS combination 3 (Fd)
#SOLVE
#NRES_FZ              ; export vertical reactions at all support nodes
#OUTPUT reactions.csv
#END

# Example: run_envelope_reactions.dat — envelope over multiple combinations
#MODEL  C:\mario\STRAP\mario0
#OPEN
#ENVELOPE  1  4       ; envelope combinations 1 to 4 (gravity)
#NRES_FZ
#NRES_FX
#NRES_FY
#OUTPUT reactions_gravity_envelope.csv
#END

# Example: run_slab_as.dat — slab reinforcement export
#MODEL  C:\mario\STRAP\mario0
#OPEN
#COMB  3
#SOLVE
#ERES_ASX+            ; As X-direction (bottom)
#ERES_ASX-            ; As X-direction (top)
#ERES_ASY+            ; As Y-direction (bottom)
#ERES_ASY-            ; As Y-direction (top)
#OUTPUT slab_moments.csv
#END
```

### 2.4 Load Combination Numbers in STRAP

| Combo # | Type | Formula | Use For |
|---------|------|---------|---------|
| 1 | Shirot (service) | 1.0G + 1.0SDL + 1.0Q | Deflection checks, pile service loads |
| 2 | Fsus (quasi-perm.) | 1.0G + 1.0SDL + 0.4Q | Creep, long-term deformation |
| 3 | Fd (ULS gravity) | 1.4G + 1.4SDL + 1.6Q | Slab, beam, column design |
| 4 | Fd_max (alt. ULS) | 1.35G + 1.35SDL + 1.5Q | Alternate ULS check |
| 5–44 | Seismic (IS 413) | 1.0G + 1.0SDL + 0.2Q ± EQ | Column, wall, pile seismic design |

> ℹ️ The 32 seismic combinations (5–44) follow IS 413 §303.2:
> 1.0G+1.0SDL+0.2Q ± 1.0EQ_primary ± 0.3EQ_secondary — all permutations of ±X, ±Y, ±30% orthogonal.

### 2.5 v3 stbatch Scripts Status

| Script File (v3/) | Model | Exports | Exit Code |
|-------------------|-------|---------|-----------|
| run_building_model1.dat | M1 (mario0) | reactions, As, deflections — static | **66 ✓** |
| run_model2export_geom.dat | M2 (mario) | geometry nodes+elements | **66 ✓** |
| run_model2export_reactions.dat | M2 (mario) | reactions envelope, all 34 combos | **5 ✗** trial licence |
| run_seismic_model_reactions.dat | M2 (mario) | seismic CQC reactions | **5 ✗** trial licence |
| run_m2_fixed_reactions.dat | M2 (mario) | fixed support reactions | **5 ✗** trial licence |

> ⚠️ Trial licence limitation: Model 2 dynamic results blocked (exit code 5).
> Workaround: use M1 static results × 14 floors accumulation.
> Requires licensed STRAP for final submission.

### 2.6 Seismic Setup in STRAP GUI (full licence required)

1. Open `mario.ZIP` full building model in STRAP
2. Define response spectrum: IS 413, Soil C, SDS=0.240g, SD1=0.096g
3. Set behaviour factor K=1.5 (verify IS 413 Table 5 for your structural system)
4. Create 6 dynamic load cases: EQ_X1, EQ_X2, EQ_Y1, EQ_Y2 + 30% orthogonal
5. Run modal analysis: add modes until cumulative mass participation ≥ 90%
6. Apply CQC modal combination method
7. Export story forces, inter-story drifts, and base reactions via stbatch

### 2.7 Reading CSV Outputs

```
reactions.csv format:
NODE_NO, FX_max, FY_max, FZ_max, MX_max, MY_max, MZ_max, FX_min, FY_min, FZ_min, ...

slab_moments.csv format:
ELEM_NO, MX_bot [kN·m/m], MY_bot, MX_top, MY_top, ASX_bot [mm²/m], ASY_bot, ASX_top, ASY_top

deflections.csv format:
NODE_NO, DZ_max [mm], DZ_min [mm]  (negative = downward)
```

---

## Chapter 3 — Slab Analysis (IS 466/1, IS 1225) {#chapter-3}

### 3.1 Load Values (IS 1225)

| Load Type | Value | Standard | Status |
|-----------|-------|----------|--------|
| Self-weight (240mm slab) | 6.00 kN/m² | γ×h = 25×0.24 | ✓ OK |
| SDL (partitions+finishes) | 1.50 kN/m² | Model value | ⚠️ Below 2.0 min |
| Live load (residential) | 1.50 kN/m² | IS 1225 §5 min=2.0 | ✗ FAIL |
| ULS design load Fd (Comb 3) | 12.9 kN/m² | 1.4×(6+1.5)+1.6×1.5 | ✓ OK |

> ⚠️ IS 1225 §5: residential live load minimum = 2.0 kN/m². Model uses 1.5 kN/m².
> Results are non-conservative. Re-solve required with licensed STRAP and corrected loads
> before final submission.

### 3.2 Step-by-Step: Extract Moments from STRAP

1. Open `mario0` in STRAP, set active combination to Comb 3 (Fd = 1.4G+1.6Q)
2. Run stbatch with `#ERES_MX+` (bottom sagging) and `#ERES_MX-` (top hogging)
3. Also run `#ERES_MY+` and `#ERES_MY-` for Y-direction
4. Read **slab_moments.csv** — columns: ELEM_NO, MX_bot, MX_top, MY_bot, MY_top [kN·m/m]
5. Find maximum values: sort by |MX_bot| for max sagging, |MX_top| for max hogging

### 3.3 Critical Moment Values (Project)

| Component | Value | Governing Element |
|-----------|-------|------------------|
| MX_max sagging (bottom) | 80.44 kN·m/m | mid-span Prop 3 |
| MX_max hogging (top) | −63.77 kN·m/m | over support |
| MY_max sagging | 70.63 kN·m/m | mid-span Prop 3 |

### 3.4 Reinforcement Formula (IS 466/1 §5.3)

> ℹ️ STRAP already computes As. The formula below is for manual verification only.

```
Step 1 — Relative moment:
  ω = 1 − √(1 − 2×MEd / (b×d²×fcd))
  where:  b    = 1000 mm/m (unit width)
          d    = 160 mm  [LOCKED — do NOT change]
          fcd  = 13 MPa  [LOCKED — do NOT change]
          MEd  = moment from STRAP [kN·m/m × 10⁶ / 1000 = N·mm/mm]

Step 2 — Lever arm:
  z = (1 − ω/2) × d

Step 3 — Required steel area:
  As_req = MEd / (z × fyd)     [fyd = 435 MPa LOCKED]

# Worked example at MEd = 45.6 kN·m/m:
  ω = 1 − √(1 − 2 × 45.6×10⁶ / (1000 × 160² × 13)) = 0.108
  z = (1 − 0.108/2) × 160 = 151.3 mm
  As_req = 45.6×10⁶ / (151.3 × 435) = 693 mm²/m  ≈  STRAP value 705 mm²/m ✓
```

### 3.5 Deflection Check (IS 466/1 §7.4)

1. Run stbatch with `#NRES_DZ` for Comb 1 (shirot — service loads) → deflections.csv
2. Short-term δ_st = max |DZ| from deflections.csv [mm]
3. Creep coefficient φ = 2.5 (Netanya coastal, RH≈70%, t₀=28 days)
4. Long-term δ_lt = δ_st × (1 + φ) = δ_st × 3.5

```
Deflection limits (IS 466/1 §7.4):
  Total deflection:           δ_total ≤ L / 250
  Post-construction (partitions): δ_post ≤ L / 500

  For span L = 6,000 mm:
    δ_total,max = 6000/250 = 24 mm
    δ_post,max  = 6000/500 = 12 mm

⚠ Project model: δ_max = 979 mm (unrealistic due to LL=1.5 kN/m²)
  → FAIL — requires re-solve with correct loads
```

### 3.6 Extra Bar Selection Table (from STRAP As_req)

| STRAP As_req (mm²/m) | Extra Bar to Add | Spacing | Total As Provided |
|----------------------|-----------------|---------|-------------------|
| ≤ 251 | — (base mesh only) | — | 251 mm²/m |
| 252 – 392 | Φ10 | 200 mm | 393 mm²/m |
| 393 – 564 | Φ12 | 200 mm | 565 mm²/m |
| 565 – 769 | Φ14 | 200 mm | 770 mm²/m |
| 770 – 1,020 | Φ10 | 100 mm | 785 mm²/m |
| 1,021 – 1,256 | Φ12 | 100 mm | 1,131 mm²/m |
| 1,257 – 1,539 | Φ14 | 100 mm | 1,539 mm²/m |

---

## Chapter 4 — Slab Reinforcement Design (IS 466/1) {#chapter-4}

### 4.1 Base Mesh — All Zones

- **Φ8@200 mm** both X and Y directions, both faces (top and bottom)
- Provides As = 251 mm²/m = As_min per IS 466/1 §9.2
- Bar length: 2,000–8,000 mm per bar (laps at 600 mm, hooks = 150 mm at free edges only)
- Apply to **every slab element** regardless of STRAP As demand

### 4.2 Extra Bars (Where STRAP As_req > 251 mm²/m)

1. From STRAP slab_moments.csv: identify all elements where ASX_bot or ASY_bot > 251
2. For each such element, look up the extra bar size in the selection table (§3.6)
3. Place extra bar on top of base mesh in the triggered zone
4. Extend bars 40×Φ beyond the last triggered element (anchorage zone per IS 466/1 §7.4)
5. Repeat for top face using ASX_top, ASY_top columns

### 4.3 Top Steel Zones (Hogging)

- **Over columns and walls:** top bars required per IS 466/1 §5.3 (hogging moment)
- **Free edges:** top bar = primary to prevent edge curl (IS 466/1 §9.2)
- **Re-entrant corners:** 2Φ10 diagonal at 45°, L=800 mm (IS 466/1 §9.2.1.3)
- **Cantilever zones (Prop 4):** top steel PRIMARY — runs full cantilever span + 1.5× span into Prop 3
- Anchorage for top bars: lbd = 57×Φ (fbd_top = 1.71 MPa LOCKED)

```
Top bar anchorage (IS 466/1 §7.4 — top cast, fbd_top = 1.71 MPa):
  lb,rqd = (Φ/4) × (fyd / fbd_top) = (Φ/4) × (435/1.71) = 63.6×Φ
  lbd = 0.90 × lb,rqd ≈ 57×Φ  (good bond conditions, straight bar)

  Φ10: lbd = 570 mm | Φ12: lbd = 684 mm | Φ14: lbd = 798 mm
```

### 4.4 Bar Layout Rules (LOCKED — ENGINEERING_RULES.md §B)

| Rule | Requirement | Reason |
|------|------------|--------|
| Spacing | 100 mm or 200 mm ONLY | Manufacturing/site standard |
| Diameters | Φ8, Φ10, Φ12, Φ14 only | Consistent with design table |
| No bars in openings | Skip any element flagged as opening | Structural void |
| Diagonal bars | 2Φ10 at 45°, L=800mm at re-entrant corners | IS 466/1 §9.2.1.3 stress concentration |
| Hook length | 150 mm at free edge endpoints only | Not at intermediate laps |
| Lap splice | 600 mm (standard), not in high-moment zones | IS 466/1 §7.8 |

### 4.5 Project Bar Schedule Summary

| Diameter | Total Length (m) | Weight (kg) | Use |
|----------|-----------------|-------------|-----|
| Φ8 | 16,405 | 6,473 | Base mesh + extra Φ8 |
| Φ10 | 1,906 | 1,175 | Extra bars, zone hogging |
| Φ12 | 147 | 131 | Extra bars, moderate demand |
| Φ14 | 5,366 | 6,485 | Extra bars, high demand zones |
| **TOTAL** | **23,824** | **14,264 kg** | **20.9 kg/m² ✓ (typical 15–30)** |

---

## Chapter 5 — Beam Design — BEAMD (IS 466/1) {#chapter-5}

### 5.1 Getting Beam Forces from STRAP

1. Open `mario0` model in STRAP GUI
2. Select the critical beams (highest moment or shear from STRAP postprocessor)
3. Launch BEAMD module: Design → BEAMD → select beam members
4. BEAMD automatically reads moment envelope M(x) and shear V(x) from all combinations
5. BEAMD outputs: bar suggestion, stirrup zones, anchorage lengths
6. For stbatch export: use `#ERES_FX`, `#ERES_FY`, `#ERES_MZ` → beam_forces.csv

### 5.2 Beam Sections

| Prop | bw (mm) | h (mm) | d (Φ18 main, mm) | d (Φ20 main, mm) | Fire rating |
|------|---------|--------|-------------------|-------------------|-------------|
| 20 | 200 | 500 | 453 | 452 | F180 — bw=200 ≥ 160 ✓ |
| 21 | 300 | 500 | 453 | 452 | F180 ✓ |
| 22 | 300 | 550 | 503 | 502 | F180 ✓ |

```
Effective depth formula:
  ds = cover + Φ_stirrup + Φ_main/2 = 30 + 8 + Φ_main/2
  d  = h − ds

  For Φ18 main:  ds = 30 + 8 + 9  = 47 mm  →  d(h=500) = 453 mm
  For Φ20 main:  ds = 30 + 8 + 10 = 48 mm  →  d(h=500) = 452 mm
  For Φ22 main:  ds = 30 + 8 + 11 = 49 mm  →  d(h=500) = 451 mm
```

### 5.3 Bending Design (IS 466/1 §5.3)

```
Step 1: ω = 1 − √(1 − 2Md / (b·d²·fcd))    Range: 0.1 ≤ ω ≤ 0.4
         If ω < 0.1 → use ω = 0.1 (minimum lever arm)

Step 2: z = (1 − ω/2) · d

Step 3: As_req = Md / (z · fyd)     [fyd = 435 MPa LOCKED]

Step 4: As_min check (IS 466/1 §9.2.1.1):
         ρ_min = max{0.0013,  0.28 × fctm/fsk} = max{0.0013, 0.28×2.3/400} = 0.0016
         As_min = ρ_min × b × d

Step 5: As_provided ≥ max(As_req, As_min)

# Worked example — Beam 8481, M_Ed = 51.5 kN·m (sagging), b=300mm, d=452mm:
  ω = 1 − √(1 − 2×51.5×10⁶/(300×452²×13)) = 0.041
  → use ω_min = 0.10  →  z = (1−0.05)×452 = 429.4 mm
  As_req = 51.5×10⁶/(429.4×435) = 275 mm²
  As_min = 0.0016×300×452 = 217 mm²  →  choose 4Φ12 = 452 mm² ✓

# Critical Beam 2 — hogging:
  M_Ed = 76.64 kN·m (hogging)  →  5Φ12 top = 565 mm² ✓
```

### 5.4 Shear Design (IS 466/1 §5.4 + IS 466/2 §22.4)

```
Concrete shear capacity (no stirrups):
  VRd,c = [0.12 × K × (100×ρl×fck)^(1/3) + 0.15×σcp] × bw × d × 10⁻³  [kN]
  where:
    K   = 1 + √(200/d) ≤ 2.0
    ρl  = As_bot / (bw × d) ≤ 0.02
    σcp = Nd/Ag (axial compression; = 0 for typical beams)

If VEd > VRd,c  →  stirrups required:
  Asw/s = VEd / (0.9 × d × fyd)

Stirrup spacing limits (IS 466/2 §22.4.1.2):
  Standard zone:   S_max = 300 mm
  Near support:    S_max = min(d/2, 300 mm) = 225 mm (for d=452)
  Minimum stirrup: Φ8

# Project result — V_max = 86.8 kN (Beam 8430):
  K = 1 + √(200/452) = 1.665,  ρl = 452/(300×452) = 0.0033
  VRd,c = [0.12×1.665×(100×0.0033×30)^(1/3)]×300×452/1000 = 74.2 kN
  VEd = 86.8 kN > 74.2 kN  →  stirrups needed
  Asw/s = 86,800/(0.9×452×435) = 0.49 mm²/mm  →  2Φ8@200 (1.01 mm²/mm) ✓
```

### 5.5 Anchorage and Lap Lengths (IS 466/1 §7.4–7.8)

```
Bottom bars (fbd_bot = 2.45 MPa):
  lb,rqd = (Φ/4) × (fyd/fbd_bot) = (Φ/4) × (435/2.45) = 44.4×Φ
  lbd = α₁ × lb,rqd ≈ 40×Φ  (straight bar, good bond)
  Φ12: lbd = 480 mm  |  Φ14: lbd = 560 mm  |  Φ18: lbd = 720 mm

Top bars (fbd_top = 1.71 MPa):
  lb,rqd ≈ 63.6×Φ  →  lbd ≈ 57×Φ
  Φ12: lbd = 684 mm  |  Φ14: lbd = 798 mm

Anchorage at intermediate support (IS 466/1 §7.5.3):
  la ≥ max(15×Φ, beam_width)

Anchorage at end support with direct bearing (IS 466/1 §7.5.5.1):
  la1 = (2/3)×lbd ≥ max(10Φ, 100mm)

Lap splice (IS 466/1 §7.8.2.1, >60% lapped, α₂=2.0):
  lv = 2.0 × lb,rqd ≥ max(15Φ, 200mm)
  Bottom bars: lv ≈ 80×Φ  |  Top bars: lv ≈ 127×Φ
```

### 5.6 BEAMD Output Files

- `beam_forces.csv` — shear/moment per beam element per combination
- `beam_design_report.html` — complete beam schedule (71 beams)
- `drawings/beam_design/` — elevation and cross-section drawings

---

## Chapter 6 — Seismic Analysis (IS 413-2013) {#chapter-6}

### 6.1 IS 413-2013 Parameters — Netanya, Soil C

| Parameter | Value | Reference |
|-----------|-------|-----------|
| Site location | Netanya, Sharon coastal plain | IS 413 Annex A |
| Soil class | C (alluvial coastal) | Site investigation |
| Ss (MCE short-period) | 0.150 g | IS 413-2013 Annex A map |
| S1 (MCE 1-second) | 0.040 g | IS 413-2013 Annex A map |
| Fa (short-period site coeff.) | 1.60 | IS 413 Table 2, Soil C, Ss=0.15 |
| Fv (long-period site coeff.) | 2.40 | IS 413 Table 3, Soil C, S1=0.04 |
| **SDS = Fa × Ss** | **0.240 g** | IS 413 §202.3 |
| **SD1 = Fv × S1** | **0.096 g** | IS 413 §202.3 |
| T0 = 0.2 × SD1/SDS | 0.080 s | IS 413 §202.3 |
| Ts = SD1/SDS | 0.400 s | IS 413 §202.3 |
| TL (long-period transition) | 7.0 s | IS 413 §202.3 |
| Importance factor I | 1.0 | IS 413 Table 4 — residential (cat. B) |
| Behaviour factor K | 1.5 | IS 413 Table 5 — from STRAP model setup |
| Empirical period T | 0.865 s | 0.05 × 44.8^0.75 (IS 413 §203.4) |
| Sa(T=0.865s) | 0.111 g | SD1/T = 0.096/0.865 |
| Design coefficient Cd | 0.074 | Sa×I/K = 0.111×1.0/1.5 |
| Seismic weight W_total | 136,396 kN | 14 floors × (G + 0.2Q) |
| **Base shear V_base** | **10,092 kN** | Cd × W = 0.074 × 136,396 |

> ⚠️ K = 1.5 is taken from the STRAP model setup. CLAUDE.md notes K=2.4 per reference.
> Verify against IS 413 Table 5 for the actual structural system (flat slab + shear walls).

### 6.2 Response Spectrum (IS 413 §202.3)

```
Spectral acceleration Sa(T) piecewise:
  0 ≤ T < T0 (0.08s):  Sa = SDS × (0.4 + 0.6×T/T0) = 0.240 × (0.4 + 7.5T)
  T0 ≤ T < Ts (0.40s):  Sa = SDS = 0.240 g
  Ts ≤ T < TL (7.0s):   Sa = SD1 / T = 0.096/T
  T ≥ TL:               Sa = SD1×TL / T² = 0.672/T²

Design seismic coefficient:
  Cd = Sa(T) × I / K

At T = 0.865 s (empirical):
  Sa = 0.096/0.865 = 0.111 g
  Cd = 0.111 × 1.0 / 1.5 = 0.074
```

### 6.3 Fundamental Period (IS 413 §203.4)

```
Empirical formula:
  T = 0.05 × H^0.75 = 0.05 × 44.8^0.75 = 0.865 s

Upper limit rule: if STRAP modal T > 1.4 × T_empirical → use 1.4 × T_empirical
  Upper limit = 1.4 × 0.865 = 1.211 s

For CQC: use STRAP modal analysis result (requires full licence dynamic module).
```

### 6.4 Story Force Distribution (IS 413 §203.5)

```
Fx = Cvx × V_base

where: Cvx = (Wx × hx^k) / Σ(Wi × hi^k)

k exponent interpolation:
  T ≤ 0.5 s → k = 1.0
  T = 0.865 s → k = 1.0 + (0.865−0.5)/(2.5−0.5) × (2.0−1.0) = 1.1825
  T ≥ 2.5 s → k = 2.0

V_base = 10,092 kN  (project)
Each floor Wi = 9,766 kN average (including 0.2Q seismic mass)
```

### 6.5 Load Combinations — All 34 (IS 413 §303.2 + IS 466)

```
Gravity combinations (4):
  Comb 1: 1.0G + 1.0SDL + 1.0Q            (service — deflection)
  Comb 2: 1.0G + 1.0SDL + 0.4Q            (quasi-permanent — creep)
  Comb 3: 1.4G + 1.4SDL + 1.6Q            (ULS gravity)
  Comb 4: 1.35G + 1.35SDL + 1.5Q          (alternate ULS)

Seismic combinations (32, Combs 5–44):
  General: 1.0G + 1.0SDL + 0.2Q ± EQ_primary ± 0.3 × EQ_secondary

  8 combinations for X-primary:
    ±EQ_X1 ± 0.3×EQ_X2   (4 sign combinations)
  8 combinations for X-secondary (Y-primary):
    ±EQ_X2 ± 0.3×EQ_X1
  8 combinations for Y-primary:
    ±EQ_Y1 ± 0.3×EQ_Y2
  8 combinations for Y-secondary:
    ±EQ_Y2 ± 0.3×EQ_Y1
  = 32 total seismic combinations

  Note: EQ_X1 = CQC(X-direction), EQ_X2 = CQC(Y-direction, orthogonal)
```

### 6.6 Required Checks (IS 413)

| Check | IS 413 Ref. | Formula | Limit | Project Result | Status |
|-------|------------|---------|-------|---------------|--------|
| Inter-story drift | §204.4 Table 7 | θ = Δui/hi | ≤ 0.004 | 0.000307 | ✓ PASS |
| P-Δ stability | §204.4 | θs = Δ·P/(V·h·Cd) | ≤ 0.10 | 0.056 | ✓ PASS |
| Weak story | §203.1 | Vi/Vi+1 ≥ 0.80 | 0.80 | 1.00 (uniform) | ✓ PASS |
| Soft story (stiffness) | §203.1 | Ki/Ki+1 ≥ 0.70 | 0.70 | 1.00 (uniform) | ✓ PASS |
| 85% base shear rule | §303.3 | CQC V ≥ 0.85×Vs | 8,578 kN | Dynamic licence required | N/A |

### 6.7 Getting Seismic Results from STRAP (Full Licence)

1. Open mario.ZIP → Settings → Response Spectrum → IS 413
2. Enter: SDS=0.240, SD1=0.096, K=1.5, I=1.0, Soil=C
3. Define 6 load cases: EQ_X+, EQ_X−, EQ_Y+, EQ_Y−, EQ_X_30%, EQ_Y_30%
4. Run Modal Analysis: set number of modes so ΣMass ≥ 90%
5. Apply CQC combination
6. Read story drifts per floor per seismic case: verify θ = Δu_i/h_i ≤ 0.004
7. Export base reactions via stbatch (`#NRES_FZ` envelope 5 44) for pile/column design

---

## Chapter 7 — Column Design (IS 466/2 §28) {#chapter-7}

### 7.1 Step 1 — Get Column Loads from STRAP

1. Run stbatch: `#NRES_FZ` with `#ENVELOPE 3 44` (gravity ULS + all seismic)
2. Read reactions_envelope.csv → find node with maximum FZ_max
3. Also extract FX_max, FY_max (shear), MX_max, MY_max (moments) for biaxial check
4. Accumulate over 14 floors: N_Ed = FZ_max_per_floor × number_of_floors_above

```
Project critical column — Node 27:
  FZ_max = 830 kN/floor (static, Comb 3)
  N_Ed = 830 × 14 = 11,620 kN  (accumulated at base — conservative)
  M_Ed (estimated) = 0.05 × N_Ed × b = 0.05 × 11,620 × 0.40 = 232 kN·m (per IS 413 §404)
```

> ⚠️ For final design, use actual seismic N_Ed from STRAP full-building model (licensed),
> not conservative 14-floor accumulation from M1.

### 7.2 Step 2 — Select Column Section

- Minimum width (IS 466/1 Table 6.4): bw ≥ 120 mm
- Fire resistance F180 (IS 466/1 Table 6.15): bw ≥ 160 mm
- Start with NRd_concrete = Ag × fcd (concrete alone, no steel yet)
- If N_Ed > NRd_concrete → increase Ag or add reinforcement

```
# Check b=400mm, h=1100mm:
  Ag = 400 × 1100 = 440,000 mm²
  NRd_concrete = 440,000 × 13 / 1000 = 5,720 kN  <  N_Ed=11,620 kN
  → Need steel contribution: ΔN = N_Ed − NRd_concrete = 5,900 kN
  → As_needed ≥ ΔN/fyd = 5,900,000/435 = 13,563 mm² = 135.6 cm²
```

### 7.3 Step 3 — Slenderness Check (IS 466/2 §28.6)

```
l0 = 0.7 × lc   (braced frame — both ends restrained)
   where lc = clear story height = 3200 − slab_thickness = 3200 − 240 = 2960 mm
   l0 = 0.7 × 2960 = 2072 mm

i = √(I/A) = h/√12   (rectangular section, about weaker axis)
  = 400/√12 = 115.5 mm

λ = l0/i = 2072/115.5 = 17.9  ≤  140 (IS 466/2 §28.6 limit)  ✓
```

### 7.4 Step 4 — Longitudinal Reinforcement (IS 466/2 §28.6.1)

```
As_min1 = 0.008 × N_Ed / fcd       [N_Ed in N, result in mm²]
         = 0.008 × 11,620,000 / 13 = 7,151 mm²   [= 71.5 cm²]

As_min2 = 0.004 × b × h = 0.004 × 400 × 1100 = 1,760 mm²   [= 17.6 cm²]

As_min = max(As_min1, As_min2) = 71.5 cm²

As_max = 0.04 × b × h = 0.04 × 440,000 = 17,600 mm² = 176 cm²

→ Choose: 40Φ16 → As = 40 × 201 = 8,040 mm² = 80.4 cm² ≥ 71.5 cm² ✓

Bar spacing check: spacing = (h − 2×cover − 2×Φstirrup) / (n_bars_per_side − 1) ≤ 200 mm
```

### 7.5 Step 5 — Stirrups (IS 466/2 §28.6.2)

```
Min stirrup diameter:
  Φ_stirrup ≥ max(6mm, 0.25 × Φ_main) = max(6, 0.25×16) = 6 mm → use Φ8

Standard zone spacing S:
  S ≤ min(bc, 16×ΦL, 250mm)
  bc = smaller column dimension = 400 mm
  16×ΦL = 16×16 = 256 mm
  S = min(400, 256, 250) = 250 mm → use 240 mm

Confinement zone spacing S1:
  S1 = 0.60 × S = 0.60 × 240 = 144 mm → use 140 mm

Confinement zone length l1 (IS 413 seismic requirement):
  l1 = max(hc, lc/6, 450 mm)
     = max(1100, 2960/6, 450)
     = max(1100, 493, 450) = 1100 mm
  Apply at TOP and BOTTOM of each column (floor-to-floor)
```

### 7.6 Step 6 — N-M Interaction and Biaxial Check (IS 466/2 §5.4.4)

```
Axial capacity (pure compression):
  NRd = Ag × fcd + As × fyd
      = 440,000×13/1000 + 8,040×435/1000 = 5,720 + 3,497 = 9,217 kN

Dimensionless axial ratio:
  αN = N_Ed / (Ag × fcd) = 11,620,000 / (440,000 × 13) = 2.03
  → αN > 1.0 means section may be inadequate for conservative static load
  → Use actual seismic N_Ed from STRAP full model for final check

Biaxial bending capacity (IS 466/2 §5.4.4):
  Md ≤ Ds × (βs × ΣAs × fyd + βc × Ag × fcd) × 10⁻⁴  [ton·m]
  Ds = h − 2×ds = 1100 − 2×(30+8+8) = 1008 mm
  βs, βc from IS 466 Table 5.1 as function of αN
  (see Chapter 9 §9.4b for Table 5.1 values)
```

---

## Chapter 8 — Core Wall Design (IS 466/2 §29 + IS 413 §404) {#chapter-8}

### 8.1 Step 1 — Get Wall Forces from STRAP

1. Same export as columns: `#NRES_FZ` + `#NRES_FX` + `#NRES_FY` + `#NRES_MX`
2. Export over all 34 combinations (envelope)
3. Critical gravity: max FZ per wall cluster → N_Ed
4. Critical seismic: use 30% of V_base as in-plane shear demand on core walls

```
Project critical wall — Node 34 (wall cluster at X=2.84m):
  FZ_max = 749 kN/floor  →  N_Ed = 749 × 14 = 10,486 kN

In-plane shear (seismic, IS 413 §303.2):
  V_Ed ≈ 0.30 × V_base = 0.30 × 10,092 = 3,028 kN (distributed to all core walls)
```

### 8.2 Step 2 — Vertical Distributed Reinforcement (IS 413 §404.2.4.1)

```
Minimum: ρv ≥ 0.25% per face
  ρv = 2 × As_bar / (bw × s)     [both faces counted together]

Bar diameter limit: Φ ≤ bw/10 = 250/10 = 25 mm
Maximum spacing: s ≤ 200 mm

Standard choice for bw=250mm:  2 × Φ10@200 each face
  As = π×10²/4 = 78.5 mm² per bar
  ρv = 2 × 78.5 / (250 × 200) = 0.00314 = 0.314%  ≥  0.25% ✓

For bw=350mm walls:  2 × Φ12@200 each face
  ρv = 2 × 113.1 / (350 × 200) = 0.324% ≥ 0.25% ✓
```

### 8.3 Step 3 — Horizontal Distributed Reinforcement (IS 413 §404.2.4.2)

```
Minimum: ρh ≥ 0.25% per face
  ρh = 2 × As_bar / (bw × sh)

Maximum spacing: sh ≤ min(bw, 200mm)
In protected spaces (מרחב מוגן / mamad): sh ≤ 100 mm (civil defence requirement)

Standard for bw=250mm:  Φ10@100 each face
  ρh = 2 × 78.5 / (250 × 100) = 0.628% ≥ 0.25% ✓

Minimum for bw=250mm (economy):  Φ8@100 each face
  ρh = 2 × 50.3 / (250 × 100) = 0.402% ≥ 0.25% ✓
```

### 8.4 Step 4 — Concentrated Boundary Reinforcement (IS 466/2 §29.3.6 + IS 413 §404.3)

```
At every wall end, corner, and opening edge:
  As_conc ≥ 0.001 × bw × Lwall

  Example: bw=250mm, Lwall=6,000mm:
    As_conc ≥ 0.001 × 250 × 6000 = 1,500 mm²
    → Use 6Φ20 = 6 × 314.2 = 1,885 mm² ≥ 1,500 mm² ✓

Rules:
  - Minimum 6 bars per concentrated zone
  - Minimum diameter Φ ≥ 12 mm
  - Bar spacing ≤ 100 mm in boundary zone
```

### 8.5 Step 5 — Wall Openings

- At each door or window opening in a structural wall:
- Vertical trimmer bars: 2 bars each side, full wall height, extend lbd beyond opening
- Horizontal trimmer bars: 2 bars each side, extend lbd beyond opening edges
- Diagonal bars at all 4 corners: 2Φ10 at 45°, L=800 mm

```
Trimmer bar length:
  L_trimmer = opening_height + 2 × lbd_top = 2,100 + 2×(57×Φ)
  For Φ12: L = 2,100 + 2×684 = 3,468 mm

Diagonal bar:  2Φ10 at 45°, L = 800 mm per corner (IS 466/1 §9.2.1.3)
```

### 8.6 Step 6 — Vertical Lap Splice (IS 466/1 §7.8)

```
lv = α2 × lb,rqd ≥ lv,min = max(15Φ, 200 mm)
α2 = 2.0  (>60% of bars lapped simultaneously, top-cast condition)

lb,rqd_top = (Φ/4) × (fyd/fbd_top) = 63.6×Φ
lv = 2.0 × 63.6 × Φ = 127×Φ

Practical value with cover cv > 5Φ (per IS 466/1 Table 7.4):
  lv ≈ 80×Φ  (use conservatively)

  Φ10: lv = 800 mm  |  Φ12: lv = 960 mm  |  Φ14: lv = 1,120 mm

Lap location: mid-height of wall only (NOT in corner zones or within 500mm of opening)
```

### 8.7 Step 7 — In-Plane Shear Check (IS 466/2 §29 + IS 413 §404.2.2)

```
Shear stress check:
  τEd = VEd / (bw × d) ≤ τRd,max = 0.2 × fcd = 0.2 × 13 = 2.6 MPa

  V_Ed = 3,028 kN,  bw = 250 mm,  d ≈ 0.9 × Lwall = 0.9 × 6000 = 5,400 mm
  τEd = 3,028,000 / (250 × 5400) = 2.24 MPa  ≤  2.6 MPa ✓

Shear capacity by horizontal bars:
  VRd,s = (Ash/sh) × fyd × 0.9 × d
  Ash = 2 × π×10²/4 = 157 mm² (Φ10@100, each face)
  VRd,s = (157/100) × 435 × 0.9 × 5400 / 1000 = 3,320 kN  ≥  3,028 kN ✓
```

---

## Chapter 9 — Pile Design (IS 940 Part 1 + IS 466/2 §31) {#chapter-9}

> ℹ️ All pile capacity calculations use SERVICE loads (Comb 1 — shirot).
> Factored loads apply to structural design of pile section only.

### 9.1 Step 1 — Service Load from STRAP

1. Run stbatch: `#NRES_FZ` for **Comb 1** (shirot = service) only
2. Each support node gives FZ_service for one floor
3. P_service (at pile) = FZ_service × number_of_floors_above
4. Convert to tonnes: P[tf] = P[kN] / 9.81

```
Project example — Node 27 (heaviest support):
  FZ_service = 830 kN/floor (Comb 1, Model 1)
  P_service  = 830 × 14 = 11,620 kN = 1,184 tf
```

### 9.2 Step 2 — Pile Type and Diameter Selection (IS 940 §3.7.3.6)

**Foundation method: CFA piles** (Continuous Flight Auger — **כלונסאות CFA**).
CFA piles are bored without casing; concrete is pumped through the hollow stem as the auger is
withdrawn. They are commonly used in the Netanya coastal plain (sandy + calcareous layers).

```
IS 940 screening formula:
  Z = (700 × d − 0.5 × P) × K  [kN]
  where:
    d = pile diameter [m]
    P = service load on pile [kN]
    K = 1.4  (tested/verified piles — בדיקות מעובדה)
    K (non-tested): K = (LL/60) × (γd/16) × (20/ω)  with 0.7 ≤ K ≤ 1.4
      LL = liquid limit [%],  γd = dry unit weight [kN/m³],  ω = water content [%]

  Z > 0 → pile in compression (self-stable, no uplift demand)
  Z < 0 → pile in uplift → check pull-out capacity separately
```

**Real geotechnical capacity table** (from site CFA pile programme,
Soil D — interlayered fine sand and calcareous sand, Netanya coastal area).
Select D and L such that P_service ≤ P_allow:

| D (cm) | L_min (m) | P_allow (ton) | P_allow (kN) |
|--------|-----------|--------------|-------------|
| 60 | 12 | 80 | 785 |
| 60 | 14 | 89 | 873 |
| 70 | 14 | 110 | 1,079 |
| 70 | 16 | 121 | 1,187 |
| 80 | 16 | 144 | 1,412 |
| 80 | 18 | 157 | 1,540 |
| 90 | 18 | 184 | 1,805 |
| 90 | 20 | 198 | 1,942 |
| 100 | 20 | 228 | 2,237 |
| 100 | 22 | 243 | 2,383 |
| 110 | 22 | 276 | 2,707 |
| 110 | 24 | 294 | 2,883 |
| 120 | 24 | 330 | 3,237 |
| 130 | 26 | 388 | 3,806 |
| 140 | 28 | 451 | 4,424 |
| 150 | 30 | 518 | 5,081 |

> ⚠️ These capacities are from a specific reference project. Always use the allowable capacities
> from the **site-specific geotechnical report** for the actual project.

### 9.3 Step 3 — Longitudinal Reinforcement (IS 466/2 §31.2 + IS 940)

```
Minimum reinforcement ratio — IS 466/2 §31.2.2.2 (three zones):
  Ag ≤ 0.50 m²               → ρ_min = 0.50%
  0.50 m² < Ag < 1.00 m²    → interpolate between 0.50% and 0.25%;
                                 As_min ≥ 2,500 mm² in all cases
  Ag ≥ 1.00 m²               → ρ_min = 0.25%; As_min ≥ 2,500 mm²

  IS 940:      ρ_min = 0.50%  (governs over IS 466 for all project piles)
  Geotech rpt: ρ_min interpolated (0.3% at Ø60cm → 0.5% at Ø150cm)
  → Governing: ρ_min = 0.50%  (IS 940 controls in all cases)

As_min = max(0.005 × Ag,  2,500 mm²)

Min bar diameter: Φ ≥ 16 mm (IS 466/2 §31.2.2.2); IS 940 allows Φ ≥ 12 mm → use Φ18
Min bar count:    n ≥ 6 bars, axi-symmetrically arranged
Max bar spacing:  s ≤ 200 mm between bars at pile perimeter

PILE COVER (IS 466/2 §31.2.2.2):
  cover_pile = 60 mm  ← different from slab/beam/column cover (30 mm)
  Standard states: "כיסוי הזיון המינימלי בכלונס 60 מ"מ"
  Use geotechnical report value if it requires more.

Bar ring geometry:
  ds    = cover_pile + Φ_spiral + Φ_main/2 = 60 + 8 + Φ_main/2
  Ds    = D − 2×ds   (diameter of bar ring)
  s_bar = π × Ds / n  (arc spacing between bar centres)
```

```
# Worked example — D = 900 mm (from reference project):
  Ag    = π × 900² / 4 = 636,173 mm²
  As_min = max(0.005 × 636,173,  2,500) = max(3,181,  2,500) = 3,181 mm²

  ds    = 60 + 8 + 9 = 77 mm  (pile cover = 60mm)
  Choose 14Φ18:
    As    = 14 × π×18²/4 = 14 × 254.5 = 3,562 mm²  (ρ = 0.56%)  ≥  0.50% ✓
    Ds    = 900 − 2×77 = 746 mm
    s_bar = π × 746 / 14 = 167 mm  ≤ 200 mm ✓
```

### 9.4 Step 4 — Helical (Transverse) Reinforcement (IS 466/2 §31.2.2 + IS 940)

```
Helical bar diameter (IS 466/2 §31.2.2.2):
  Φh ≥ max(8 mm, 0.25 × ΦL) = max(8, 0.25×18) = max(8, 4.5) = 8 mm  → use Φ8

Standard zone pitch (IS 466/2 §31.2.2.2):
  sh ≤ min(2×D, 250 mm)
  D=900mm:  min(1800, 250) = 250 mm  → use Φ8@200 mm
  D=1000mm: min(2000, 250) = 250 mm  → use Φ8@200 mm
  [Corrected from min(0.25×D, 250mm) — that formula was wrong]

Top confinement zone (IS 466/2 §31.2.2.2 + IS 413):
  h_top ≥ max(2×D, 1,500 mm)
    D=900mm:  max(1800, 1500) = 1,800 mm = 1.8 m
    D=1000mm: max(2000, 1500) = 2,000 mm = 2.0 m
    D=1100mm: max(2200, 1500) = 2,200 mm = 2.2 m
  IS 466/2 pitch limit:  sh_top ≤ 0.5 × sh_standard = 0.5 × 250 = 125 mm
  IS 413 seismic:        sh_top ≤ 100 mm  (governs — use this)

Zone summary (D=900mm example):
  Top zone  (pile head to −1.8 m):  Φ8 @ 100 mm  (IS 413 seismic governs)
  Lower zone (−1.8 m to pile tip):  Φ8 @ 200 mm  (standard zone)
```

### 9.4b — IS 466/2 Table 5.1 — βs and βc Coefficients (Biaxial Bending)

Used for biaxial bending capacity check of circular pile and column sections.
αN = Nd / (Ag × fcd) is the dimensionless axial ratio.

| Coeff | αN=0.1 | αN=0.2 | αN=0.3 | αN=0.4 | αN=0.5 | αN=0.6 | αN=0.7 | αN=0.8 | αN=0.9 | αN=1.0 |
|-------|--------|--------|--------|--------|--------|--------|--------|--------|--------|--------|
| βs | 0.319 | 0.203 | 0.291 | 0.264 | 0.280 | 0.282 | 0.287 | 0.296 | 0.309 | 0.324 |
| βc | 0.059 | 0.089 | 0.097 | 0.106 | 0.093 | 0.082 | 0.060 | 0.033 | 0.000 | −0.036 |

```
Biaxial bending capacity formula (IS 466/2 §5.4.4):
  Md ≤ Ds × (βs × ΣAs × fyd  +  βc × Ag × fcd) × 10⁻⁴  [kN·m]
  where:
    Ds = D − 2×ds  (distance between extreme bar layers)
    βs, βc from Table 5.1 above (interpolate for intermediate αN values)
    ΣAs = total area of all longitudinal bars [mm²]
    Ag  = π×D²/4  (gross cross-section area)
```

### 9.5 Step 5 — Shear Check (IS 466/1 §5.8)

> ⚠️ Use **0.7×fck** (cylinder strength) in the VRd,c formula for piles.
> fck (cube) = 30 MPa → 0.7×fck = 21 MPa.

```
Pile shear capacity (concrete only — no transverse bars counted):
  VRd,c = [0.12 × K × (100 × ρl × 0.7 × fck)^(1/3) + 0.15 × σcp] × bw × d_eff × 10⁻³  [kN]

  K      = 1 + √(200 / d_eff) ≤ 2.0
  ρl     = As / (bw × d_eff) ≤ 0.02
  bw     = D  (pile diameter)
  d_eff  = 0.75 × D  (conservative; use 0.75–0.82×D)
  σcp    = Nd / Ag  (axial compression in pile)

Lateral seismic demand:
  Vd = seismic base shear tributary to this pile (from STRAP envelope, Combs 5–44)

Check: Vd ≤ VRd,c
```

```
# Worked example — D = 900 mm, 14Φ18, P_service = 1,610 kN:
  d_eff  = 0.75 × 900 = 675 mm
  K      = 1 + √(200/675) = 1.544  ≤  2.0 ✓
  ρl     = 3,562 / (900 × 675) = 0.00587
  (100 × ρl × 0.7 × 30) = 100 × 0.00587 × 21 = 12.33
  σcp    = 1,610,000 / 636,173 = 2.53 MPa

  VRd,c = [0.12 × 1.544 × 12.33^(1/3) + 0.15 × 2.53] × 900 × 675 × 10⁻³
        = [0.12 × 1.544 × 2.306 + 0.380] × 607,500 × 10⁻³
        = [0.427 + 0.380] × 607.5
        = 0.807 × 607.5 = 490 kN

  Vd (seismic, single pile) = 80.5 kN  ≤  490 kN  ✓  PASS
```

### 9.6 Step 6 — Pile Head Detail (ראש כלונס)

```
Pile head geometry:
  Head diameter  = pile body diameter + 100 mm
                 (e.g. D=90cm pile → pile head = 100cm)
  Head height    H_cap ≥ (2/3) × lbd_bot  (direct bearing — IS 466/1 §7.5.5.1)
  For Φ18:       lbd_bot = 40×18 = 720 mm
                 H_cap ≥ (2/3)×720 = 480 mm → use 600 mm

Reinforcement in pile head:
  Continue helical Φ8@100 mm through full pile head zone
  Pile bars (14Φ18) anchor into head — add standard hook if H_cap < lbd

Foundation preparation:
  40 cm lean concrete (B-20) as blinding at bottom of excavation
  25 mm polystyrene foam strip on all four sides of pile head (movement joint)

Column-to-pile head connection:
  Column bars pass down into pile head with lbd_bot per bar diameter
  Minimum embedment: lbd (= 40×Φ for bottom-cast bars)
```

### 9.7 Step 7 — Pull-out Check (Seismic Uplift, IS 940 §3.7.3.6)

```
Z = (700 × d − 0.5 × P) × K
  where P = service load [kN] (use signed value — negative if uplift)

  Z > 0 → pile compressed — no uplift issue
  Z < 0 → pile uplifted under seismic → check pull-out steel requirement

# Worked example (reference project, D=0.9m, P_service=1,610kN):
  Z = (700 × 0.9 − 0.5 × 1,610) × 1.4
    = (630 − 805) × 1.4
    = (−175) × 1.4
    = −245 kN  < 0

  → Z < 0: pile will be in uplift under the loading combination tested.
  → As_pullout = 0 in this case — shaft friction provides the actual resistance.
  → For final check: use actual uplift force from STRAP seismic envelope (Combs 5–44)
    and compare against geotechnical pull-out capacity from site report.
```

> ℹ️ The formula Z=(700d−0.5P)×K is a net capacity check. When Z<0 it does not mean the pile
> will fail — it means a full geotechnical pull-out calculation is required from the
> geotechnical engineer.

---

## Chapter 10 — Mamad Design (IS 1309-2022) {#chapter-10}

### 10.1 Overview

IS 1309-2022 specifies structural design requirements for **מממד מוגן (mamad)** — protected safe
rooms in residential buildings.

- **Type:** Attached to main RC building — monolithic cast (no isolation joint)
- **Location:** Typically one per residential unit, accessible from main living area
- **Civil defence sizing:** per Home Front Command requirements (typically ≥ 8 m² clear floor area)
- **Opening:** Standard reinforced door 1.0m × 2.1m + blast door
- **Ventilation:** Civil defence filtered ventilation opening (max 300×600mm)

### 10.2 Minimum Structural Dimensions (IS 1309)

| Element | Minimum Dimension | Notes |
|---------|-----------------|-------|
| All 4 mamad walls | **250 mm thickness** | B30 concrete; applies to ALL walls |
| Floor slab (mamad) | 200 mm | Same as adjacent building slab or thicker |
| Roof slab (if exposed) | 200 mm | If covered by floor above → use that slab |
| Internal clear area | ≥ 8 m² | Check Home Front Command current requirements |
| Door clear opening | 1.0 m × 2.1 m | For blast door installation |
| Vent opening (max) | 300 × 600 mm | With civil defence filter assembly |

### 10.3 Concrete and Steel (IS 1309 §2)

- Concrete: **B30** minimum (fck=30MPa, fcd=13MPa) — same as building ✓
- Reinforcement: **B400** (fyd=435MPa) — same as building ✓
- Cover: **30 mm** all sides — LOCKED ✓

### 10.4 Vertical Reinforcement (IS 1309 §3 + IS 413 §404.2.4.1)

```
Requirement: ρv ≥ 0.25% per face

Standard: Φ10@200 mm each face (both faces):
  As = π×10²/4 = 78.5 mm²/bar
  ρv = 2 × 78.5 / (250 × 200) = 0.00314 = 0.314%  ≥  0.25% ✓

Bar diameter limit: Φ ≤ bw/10 = 250/10 = 25 mm  →  Φ10 OK ✓
Maximum spacing: s ≤ 200 mm  ✓
```

### 10.5 Horizontal Reinforcement (IS 1309 §3 + IS 413 §404.2.4.2)

```
Requirement: ρh ≥ 0.25% per face
Civil defence protected space: sh ≤ 100 mm

Standard: Φ8@100 mm each face:
  As = π×8²/4 = 50.3 mm²/bar
  ρh = 2 × 50.3 / (250 × 100) = 0.00402 = 0.402%  ≥  0.25% ✓
  sh = 100 mm ≤ 100 mm ✓
```

### 10.6 Concentrated Corner Reinforcement

```
At all 4 corners and along door opening edges:
  As_conc ≥ 0.001 × bw × L_wall_in_that_direction
  Minimum: 4Φ12 = 452 mm² per corner zone
  Bar spacing in corner zone ≤ 100 mm

# Example — mamad 3.6×4.5m, bw=250mm:
  Corner at 3.6m wall: As_conc ≥ 0.001×250×3600 = 900 mm² → 8Φ12 = 905 mm² ✓
  Corner at 4.5m wall: As_conc ≥ 0.001×250×4500 = 1,125 mm² → 4Φ20 = 1,257 mm² ✓
```

### 10.7 Door Opening Reinforcement Detail (IS 1309 §4)

```
Standard door: width = 1.0 m (clear), height = 2.1 m

LINTEL BEAM above door:
  Section: 300 × 500 mm (B30)
  Bottom bars: 2Φ12  (As = 226 mm²)
  Top bars:    2Φ12  (As = 226 mm²)  [hanger steel]
  Stirrups:    Φ8@150 mm (2 legs)
  Bearing length into wall: ≥ lbd_bot = 480mm each side

VERTICAL TRIMMER BARS:
  2Φ12 each side of opening — full wall height
  Extend lbd_top = 684mm (=57×12mm) above top of opening
  Extend lbd_bot = 480mm (=40×12mm) below bottom of opening

HORIZONTAL TRIMMER BARS:
  2Φ12 at each horizontal edge of opening (top and bottom)
  Extend lbd_top = 684mm beyond each side of opening edges

DIAGONAL BARS AT ALL 4 CORNERS:
  2Φ10 at 45°, total bar length = 800 mm per corner
  Positioned at inside face of opening corner
```

### 10.8 Ventilation Opening

```
Maximum size: 300 mm × 600 mm (civil defence requirement)
Same reinforcement detailing as door opening:
  - Vertical + horizontal trimmer bars (2Φ10 each side)
  - Diagonal bars at all 4 corners: 2Φ10 @ 45°, L=800mm
  - Metal frame for civil defence filter assembly
```

### 10.9 Connection to Main Building (IS 1309 §6)

**NO isolation joint permitted** — mamad must be monolithic with main structure.

```
Floor slab to mamad wall:
  → Slab top bars: extend lbd_top into wall = 57×Φ
     For Φ14: lbd_top = 57×14 = 798 mm beyond wall face
  → Slab bottom bars: terminate at wall face (with standard hook)
  → Mamad wall vertical bars: continuous through slab zone OR lapped just above slab

Mamad wall to adjacent column/RC wall:
  → Dowel bars: Φ10@200 mm (vertical rows at joint)
  → Total length = 800 mm (400mm into mamad wall + 400mm into adjacent element)
  → If cast at different times: roughen construction joint + epoxy primer
```

### 10.10 Vertical Bar Lap Splice (IS 466/1 §7.8)

```
lv = α2 × lb,rqd ≥ lv,min = max(15Φ, 200 mm)
α2 = 2.0  (>60% of bars lapped, top-cast)

lb,rqd (top cast) = (Φ/4) × (fyd / fbd_top) = 63.6 × Φ
lv = 2.0 × 63.6 × Φ = 127 × Φ

Practical values with cv > 5Φ:
  Φ8:  lv = 800 mm  | Φ10: lv = 1,000 mm
  Φ12: lv = 1,200 mm | Φ14: lv = 1,400 mm

Lap location restrictions:
  - NOT in corner zones
  - NOT within 500 mm of any opening edge
  - Stagger laps: not more than 50% in any one cross-section
```

### 10.11 Seismic Requirements (IS 413 §404 applied to mamad)

```
Mamad walls = part of main seismic lateral force resisting system.
Design horizontal bars for in-plane shear:
  τEd = VEd / (bw × d) ≤ τRd,max = 0.2 × fcd = 2.6 MPa
  where d = 0.9 × wall length

  VRd,s = (Ash/sh) × fyd × 0.9 × d ≥ VEd

No soft story requirement (IS 413 §203.1):
  Ki/Ki+1 ≥ 0.70  (mamad walls must not reduce story stiffness)
```

### 10.12 IS 1309 Complete Design Checklist

| # | Check | Requirement | Status |
|---|-------|------------|--------|
| 1 | Wall thickness | ≥ 250 mm (all 4 walls) | CHECK |
| 2 | Concrete grade | B30 minimum | ✓ B30 |
| 3 | Rebar grade | B400 (fyd=435 MPa) | ✓ B400 |
| 4 | Cover | 30 mm all sides | ✓ 30mm |
| 5 | Vertical bars (per face) | ρv ≥ 0.25% per face | ✓ Φ10@200 |
| 6 | Horizontal bars (per face) | ρh ≥ 0.25% per face | ✓ Φ8@100 |
| 7 | Horizontal bar spacing | ≤ 100 mm (civil defence) | ✓ 100mm |
| 8 | Corner concentrated bars | As_conc ≥ 0.001×bw×L; min 4Φ12 | CHECK |
| 9 | Door lintel beam | 300×500mm B30; 2Φ12 bot+top; Φ8@150 | CHECK |
| 10 | Vertical trimmer (door) | 2Φ12 each side, full wall height | CHECK |
| 11 | Horizontal trimmer (door) | 2Φ12 at top and sill of opening | CHECK |
| 12 | Diagonal at opening corners | 2Φ10@45°, L=800mm per corner | CHECK |
| 13 | Monolithic connection | NO isolation joint | ✓ REQUIRED |
| 14 | Dowels to adjacent elements | Φ10@200, L=800mm (400+400) | CHECK |
| 15 | Vertical lap splice | lv ≥ 1,000mm (Φ10, top cast α₂=2.0) | ✓ 1000mm |
| 16 | Seismic shear capacity | VRd,s ≥ VEd | VERIFY |
| 17 | No soft story | Ki/Ki+1 ≥ 0.70 (IS 413 §203.1) | VERIFY |

---

## Chapter 11 — Foundation Plan (IS 940 + IS 466/2) {#chapter-11}

### 11.1 Pile Layout Strategy

- Single pile per column/wall cluster (most locations)
- Pile cut-off level: −1.50 m from ±0.00 (ground floor slab level)
- Pile head cast monolithic with pile cap (circular, same diameter as pile)
- Column bars anchor from pile cap downward into pile

### 11.2 Pile Size Selection per Support

| Support Type | P_service Range (kN) | Pile D (mm) | L (m) | P_allow (kN) | Notes |
|-------------|---------------------|------------|-------|-------------|-------|
| Light edge column | < 700 | 600 | 12 | 785 | Verify with geotech |
| Edge column | 700–1,000 | 700 | 14–16 | 1,079–1,187 | Verify with geotech |
| Interior column (medium) | 1,000–1,500 | 800 | 16–18 | 1,412–1,540 | Verify with geotech |
| Interior column (heavy) | 1,500–2,000 | 900 | 18–20 | 1,805–1,942 | Verify with geotech |
| Core wall | 2,000–2,500 | 1,000 | 20–22 | 2,237–2,383 | Verify with geotech |
| Heaviest core (Node 27) | > 2,500 | 1,100–1,200 | 22–24 | 2,707–3,237 | Geotech report required |

> ⚠️ All P_allow values from real CFA geotech table (§9.2). Final pile design must use
> site-specific geotechnical report. Geotech report required before issuing foundation drawings.

### 11.3 Pile Cap Design

```
Cap height H_cap:
  H_cap ≥ (2/3) × lbd_bot  (IS 466/1 §7.5.5.1 — direct bearing)

  For D=1,100mm pile, Φ18 bars:
    lbd_bot = 40×18 = 720 mm
    H_cap ≥ (2/3)×720 = 480 mm → use H_cap = 600 mm

  For D=700mm pile, Φ16 bars:
    lbd_bot = 40×16 = 640 mm
    H_cap ≥ 427 mm → use H_cap = 500 mm

Cap diameter = pile diameter (single pile)
Lean concrete blinding: 40 cm B-20 below cap
Polystyrene joint: 25 mm on all sides of cap head
```

### 11.4 Pile Plan Annotation

```
For each pile on plan drawing mark:
  D = Øxxx   (pile diameter in mm)
  L = xx m   (pile length from cut-off level to pile tip)
  P = xxx tf (allowable service capacity in tonnes)

Scale: 1:100 or 1:200
Show all 69 support cluster locations with pile symbols
```

---

## Chapter 12 — Detail Drawings Reference {#chapter-12}

### 12.1 Beam-to-Column Connection (Scale 1:10)

- Plan view: beam width + column width, bar arrangement at joint
- Section A-A (through beam depth): top/bottom bars, stirrups, cover=30mm
- Section B-B (through column): beam bars anchored into column, lbd noted
- Annotations: fbd_bot=2.45 (lbd=40Φ), fbd_top=1.71 (lbd=57Φ), stirrup zones
- Material note: B30 concrete | B400 rebar | cover=30mm

### 12.2 Wall-to-Slab Connection (Scale 1:10)

- Vertical section through wall-slab junction at typical floor
- Slab top bars: extend lbd_top into wall (798mm for Φ14)
- Slab bottom bars: terminate at wall face with standard hook
- Wall vertical bars: continuous through slab zone
- Wall horizontal bars at slab level
- Construction joint location (if wall cast separately)
- Dowel bars at constr. joint: Φ10@300, L=800mm, alternating faces

### 12.3 Elevator/Staircase Core — Vertical Section

- Full height section from pile cap (−1.50m) to roof (+44.80m)
- Core wall thickness (250mm confirmed from GEOIN)
- Slab edge beams at shaft perimeter per floor (Prop 22: 55×30cm)
- Opening trimmer bars at elevator door openings per floor
- Lintel beam above each door opening
- Floor-to-floor wall bar laps in mid-story zone
- Pit detail at ground level

### 12.4 Full Building Cross-Section (Scale 1:200)

- All 15 floor levels, height marks: ±0.00 to +44.80m, story = 3.20m
- Slab thickness per zone (Prop 3: 24cm, Prop 4: 19cm)
- Beam depths at each floor (50cm Props 20/21, 55cm Prop 22)
- Column sections with b×h dimensions at each floor
- Core walls running full height with thickness annotations
- Foundation pile at −1.50m cut-off
- Material callouts: בטון ב30, פלדה ב400, ציפוי בטון 30מ"מ
- Key horizontal dimensions (main spans)

### 12.5 Generated Drawing Files (work/compliance_and_drawings/drawings/)

| File | Phase | Description |
|------|-------|-------------|
| reinf_bot_layout.png / .dxf | 2.1 | Bottom slab bar layout |
| reinf_top_layout.png / .dxf | 2.2 | Top slab bar layout |
| column_design_ph5.png | 5.3 | Column elevation + N-M interaction |
| wall_design_ph5.png | 5.4 | Core wall elevation (250mm) |
| pile_design_ph5.png | 5.5 | Pile D=1000mm cross-section + elevation |
| seismic/response_spectrum.png | 4.9 | IS 413 response spectrum (Sa vs T) |
| seismic/story_drift_X.png | 4.9 | Story drift — X direction |
| beam_design/*.png | 3.7 | Beam K1 and K2 detail drawings |
| details/*.png | 7 | Beam-column, wall-slab, core section |

---

## Appendix A — Locked Material Parameters {#appendix-a}

> ⚠️ All values below are LOCKED as of 2026-03-22. Do not recompute or change without
> written engineer approval.

| Parameter | Symbol | Value | Unit | Standard § | Notes |
|-----------|--------|-------|------|-----------|-------|
| Characteristic cube strength | fck | 30 | MPa | IS 898 — B30 | No conversion from cylinder |
| Design compressive strength | fcd | 13 | MPa | IS 466/1 §3.1 | = 30/2.3 — NOT fck/γc=20 |
| Mean tensile strength | fctm | 2.3 | MPa | IS 466/1 Table 3.1 | — |
| Char. tensile strength | fctk | 1.6 | MPa | IS 466/1 | — |
| Steel yield (B400) | fyk | 400 | MPa | IS 898 | — |
| Design steel yield | fyd | **435** | MPa | IS 466/1 §3.2 | = 500/1.15 (B400 partial factor) |
| Bond strength (bottom bars) | fbd_bot | **2.45** | MPa | IS 466/1 §7.4 | Good bond, bottom cast |
| Bond strength (top bars) | fbd_top | **1.71** | MPa | IS 466/1 §7.4 | Top cast factor applied |
| Concrete modulus | Ec | 29,100 | MPa | IS 466/1 §3.1 | — |
| Steel modulus | Es | 200,000 | MPa | IS 466/1 §3.2 | — |
| Concrete unit weight | γ | 25 | kN/m³ | IS 1225 | — |
| Cover (all elements) | c | **30** | mm | IS 466/1 §4 | Coastal XC2 environment |
| Slab eff. depth (Prop 3) | d_slab | **160** | mm | Derived | h=240, cover=30, Φ8 top bar |
| Slab eff. depth (Prop 4) | d_slab | 110 | mm | Derived | h=190, cover=30, Φ8 top bar |
| Min. slab steel | As_min | **251** | mm²/m | IS 466/1 §9.2 | = Φ8@200 |
| Max. slab steel | As_max | 6,400 | mm²/m | IS 466/1 §9.2 | = 0.04×1000×160 |

---

## Appendix B — All 34 Load Combinations {#appendix-b}

> ℹ️ EQ_X1, EQ_X2 = CQC seismic forces in X and Y directions from STRAP modal analysis.
> EQ_Y1, EQ_Y2 = same for Y-primary direction.

| Combo # | Type | Formula | Notes |
|---------|------|---------|-------|
| 1 | Service (Shirot) | 1.0G + 1.0SDL + 1.0Q | Deflections, pile service loads |
| 2 | Quasi-permanent (Fsus) | 1.0G + 1.0SDL + 0.4Q | Creep, long-term |
| 3 | ULS Gravity (Fd) | 1.4G + 1.4SDL + 1.6Q | Slab, beam ULS design |
| 4 | Alt. ULS (Fd_max) | 1.35G + 1.35SDL + 1.5Q | Alternate ULS check |
| 5 | Seismic | 1.0G + 1.0SDL + 0.2Q +1.0×EQ_X1 +0.3×EQ_X2 | +EQ_X1 dominant |
| 6 | Seismic | 1.0G + 1.0SDL + 0.2Q +1.0×EQ_X1 −0.3×EQ_X2 | +EQ_X1 dominant |
| 7 | Seismic | 1.0G + 1.0SDL + 0.2Q −1.0×EQ_X1 +0.3×EQ_X2 | −EQ_X1 dominant |
| 8 | Seismic | 1.0G + 1.0SDL + 0.2Q −1.0×EQ_X1 −0.3×EQ_X2 | −EQ_X1 dominant |
| 9 | Seismic | 1.0G + 1.0SDL + 0.2Q +1.0×EQ_X2 +0.3×EQ_X1 | +EQ_X2 dominant |
| 10 | Seismic | 1.0G + 1.0SDL + 0.2Q +1.0×EQ_X2 −0.3×EQ_X1 | +EQ_X2 dominant |
| 11 | Seismic | 1.0G + 1.0SDL + 0.2Q −1.0×EQ_X2 +0.3×EQ_X1 | −EQ_X2 dominant |
| 12 | Seismic | 1.0G + 1.0SDL + 0.2Q −1.0×EQ_X2 −0.3×EQ_X1 | −EQ_X2 dominant |
| 13 | Seismic | 1.0G + 1.0SDL + 0.2Q +1.0×EQ_Y1 +0.3×EQ_Y2 | +EQ_Y1 dominant |
| 14 | Seismic | 1.0G + 1.0SDL + 0.2Q +1.0×EQ_Y1 −0.3×EQ_Y2 | +EQ_Y1 dominant |
| 15 | Seismic | 1.0G + 1.0SDL + 0.2Q −1.0×EQ_Y1 +0.3×EQ_Y2 | −EQ_Y1 dominant |
| 16 | Seismic | 1.0G + 1.0SDL + 0.2Q −1.0×EQ_Y1 −0.3×EQ_Y2 | −EQ_Y1 dominant |
| 17 | Seismic | 1.0G + 1.0SDL + 0.2Q +1.0×EQ_Y2 +0.3×EQ_Y1 | +EQ_Y2 dominant |
| 18 | Seismic | 1.0G + 1.0SDL + 0.2Q +1.0×EQ_Y2 −0.3×EQ_Y1 | +EQ_Y2 dominant |
| 19 | Seismic | 1.0G + 1.0SDL + 0.2Q −1.0×EQ_Y2 +0.3×EQ_Y1 | −EQ_Y2 dominant |
| 20 | Seismic | 1.0G + 1.0SDL + 0.2Q −1.0×EQ_Y2 −0.3×EQ_Y1 | −EQ_Y2 dominant |
| 21–36 | Seismic | Repeat Combs 5–20 with ±torsion (EQ_T) component | ±0.05×building_dimension eccentricity |
| 37–44 | Seismic (reserve) | Additional combinations per STRAP model setup | Verify in STRAP GUI |

---

## Appendix C — Anchorage & Lap Length Reference {#appendix-c}

### C.1 Basic Anchorage Length lbd (IS 466/1 §7.4)

```
Bottom bars (good bond, fbd_bot = 2.45 MPa):
  lbd = 0.9 × (Φ/4) × (fyd/fbd_bot) = 0.9 × 44.4 × Φ ≈ 40×Φ

Top bars (top cast, fbd_top = 1.71 MPa):
  lbd = 0.9 × (Φ/4) × (fyd/fbd_top) = 0.9 × 63.6 × Φ ≈ 57×Φ

Lap splice (>60% bars lapped simultaneously, α₂=2.0):
  lv_bot = 2.0 × lb,rqd_bot = 2.0 × 44.4 × Φ ≈ 80×Φ
  lv_top = 2.0 × lb,rqd_top = 2.0 × 63.6 × Φ ≈ 127×Φ
  Minimum: max(15Φ, 200mm)
```

| Bar | Area (mm²) | lbd_bot (mm) | lbd_top (mm) | lv_bot (mm) | lv_top (mm) |
|-----|-----------|-------------|-------------|------------|------------|
| Φ8 | 50 | 320 | 456 | 640 | 912 |
| Φ10 | 79 | 400 | 570 | 800 | 1,140 |
| Φ12 | 113 | 480 | 684 | 960 | 1,368 |
| Φ14 | 154 | 560 | 798 | 1,120 | 1,596 |
| Φ16 | 201 | 640 | 912 | 1,280 | 1,824 |
| Φ18 | 254 | 720 | 1,026 | 1,440 | 2,052 |
| Φ20 | 314 | 800 | 1,140 | 1,600 | 2,280 |
| Φ22 | 380 | 880 | 1,254 | 1,760 | 2,508 |
| Φ25 | 491 | 1,000 | 1,425 | 2,000 | 2,850 |

*lbd = design anchorage length (straight bar, good conditions).
lv = lap splice length (>60% bars lapped, α₂=2.0).*

### C.2 Anchorage at Supports (IS 466/1 §7.5)

| Support Condition | Formula | Standard Ref |
|------------------|---------|-------------|
| Intermediate support (beam) | la ≥ max(15Φ, beam_width) | IS 466/1 §7.5.3 |
| End support direct bearing | la1 = (2/3)×lbd ≥ max(10Φ, 100mm) | IS 466/1 §7.5.5.1 |
| Column to pile cap | lbd_bot (straight or hooked) | IS 466/1 §7.5 |
| Pile bar into cap | (2/3)×lbd (direct bearing) | IS 466/1 §7.5.5.1 |

### C.3 Minimum Anchorage (IS 466/1 §7.4.1)

```
la,min = max(10Φ,  100 mm,  0.3×lb,rqd)

  Φ8:   la,min = max(80, 100, 106)  = 110 mm
  Φ12:  la,min = max(120, 100, 191) = 195 mm
  Φ16:  la,min = max(160, 100, 213) = 215 mm
  Φ20:  la,min = max(200, 100, 267) = 270 mm
```

---

*Engineering Guide — 14-Story RC Building, Netanya | IS 466/1+2, IS 413-2013, IS 1225, IS 940, IS 898, IS 1309-2022*
*Updated: 2026-03-23 | Alongside: CLAUDE.md, ENGINEERING_RULES.md, CALCULATIONS_REF.md*
