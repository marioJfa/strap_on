# CALCULATIONS_REF.md — Personal Reference File
## Project: Aya_Strap | 14-Story RC Building, Netanya
## Last updated: 2026-03-23

---

## A. SLAB GEOMETRY (computed from geometry.csv via shapely / triangle-split)

| Zone | PROP_NO | Elements | Plan Area | Slab h | Notes |
|------|---------|----------|-----------|--------|-------|
| Main slab | 3 | 6,767 | **604.2 m²** | 240 mm | B30, entire floor |
| Balcony/edge | 4 | 883 | **79.6 m²** | 190 mm | B30, perimeter cantilever |
| **Total** | — | 7,650 | **683.7 m²** | — | Irregular plan |

**Floor plan bounds:** X = 0.12–23.09 m, Y = 0.00–37.74 m

**Area computation note:** STRAP element nodes arrive in butterfly order (TL→TR→BR→BL),
so the shoelace formula returns zero. Correct method: split each quad into 2 triangles.
Implemented in `bar_schedule.py → compute_slab_area()`. Do NOT use shoelace directly.

**Openings (from shapely unary_union):**
- Opening 1: Y ≈ 11.0–13.6 m, X ≈ 8.86–11.05 m (~2.2 × 2.6 m) — stairwell/elevator
- Opening 2: Y ≈ 16.3–18.0 m, X ≈ 8.86–12.80 m (~3.9 × 1.7 m) — void
- Bottom gap: Y ≈ 0–10 m, X ≈ 8.86–13.58 m — structural discontinuity

---

## B. BASE MESH QUANTITIES (Φ8@200, full slab, both faces)

Formula: `total_length = slab_area / spacing`

| Zone | Area | Dir | Per face (m) | Both faces (m) |
|------|------|-----|-------------|----------------|
| P3 (20cm) | 604.2 m² | X | 3,021 | 6,042 |
| P3 (20cm) | 604.2 m² | Y | 3,021 | 6,042 |
| P4 (19cm) | 79.6 m² | X | 398 | 796 |
| P4 (19cm) | 79.6 m² | Y | 398 | 796 |
| **Total base mesh Φ8** | | | | **13,676 m** |

At Φ8 unit weight 0.395 kg/m → **~5,402 kg** base mesh steel only.

---

## C. BAR SCHEDULE TOTALS (Phase 2.3 — bar_schedule.py)

Source: `work/new_model/drawings/bar_schedule.xlsx`
Script: `work/new_model/bar_schedule.py`

### By Diameter

| Dia | Total Length (m) | Unit Wt (kg/m) | Total Weight (kg) |
|-----|-----------------|----------------|-------------------|
| Φ8  | 16,405 | 0.395 | 6,473 |
| Φ10 | 1,906  | 0.617 | 1,175 |
| Φ12 | 147    | 0.888 | 131   |
| Φ14 | 5,366  | 1.208 | 6,485 |
| **TOTAL** | **23,824** | — | **14,264** |

Φ8 breakdown: 13,676 m base mesh + 2,729 m extra Φ8 zones = 16,405 m total.

### By Face

| Face | Total Length (m) | Total Weight (kg) |
|------|-----------------|-------------------|
| BOTTOM | 11,509 | 7,861 |
| TOP    | 12,315 | 6,403 |
| **Total** | **23,824** | **14,264** |

### Density Check

Steel density = 14,264 kg / 683.7 m² = **20.9 kg/m²**
Typical RC flat slab: 15–30 kg/m² ✓

---

## D. EXTRA BAR ZONES (from STRAP As — bar_layout.py / bar_schedule.py)

Total extra zones found: **128** (64 per face BOT+TOP, X+Y directions)

Extra bar selection table (ENGINEERING_RULES.md §B):

| As demand (mm²/m) | Extra above base | Dia | Spacing | As provided |
|-------------------|-----------------|-----|---------|-------------|
| ≤ 251 | 0 | — | — | base only |
| 252–392 | 1–141 | Φ8 | 200 | 251 |
| 393–534 | 142–283 | Φ10 | 200 | 393 |
| 565–769 | 314–518 | Φ12 | 200 | 565 |
| 770–1020 | 519–769 | Φ14 | 200 | 770 |
| 1021–1280 | 770–1029 | Φ10 | 100 | 785 |
| 1281–1539 | 1030–1288 | Φ12 | 100 | 1,131 |
| >1539 | >1288 | Φ14 | 100 | 1,539 |

Note: `extra = STRAP_As_mm2 − 251 mm²/m` before looking up table.

---

## E. ANCHORAGE LENGTHS (ENGINEERING_RULES.md Rule 4)

| Face | fbd (MPa) | Multiplier | Φ8 lbd | Φ10 lbd | Φ12 lbd | Φ14 lbd |
|------|-----------|-----------|--------|---------|---------|---------|
| Bottom | 2.45 | **40Φ** | 320 mm | 400 mm | 480 mm | 560 mm |
| Top    | 1.71 | **57Φ** | 456 mm | 570 mm | 684 mm | 798 mm |

Used in `bar_extent()` in both `bar_layout.py` and `bar_schedule.py`.
TOP_MODE flag switches multiplier: `anc_mult = 57 if TOP_MODE else 40`.

---

## F. BEAM GEOMETRY (from GEOIN001.DAT)

| PROP_NO | Section (h×bw) | Count | IDs |
|---------|----------------|-------|-----|
| 20 | 500×200 mm | — | 8430–8908 range |
| 21 | 500×300 mm | — | 8430–8908 range |
| 22 | 550×300 mm | — | 8430–8908 range |
| **Total** | | **107 beams** | |

Effective depth per bar size (cover=30mm, stirrup Φ8):
- Φ18: d = 500 − (30+8+9) = 453 mm
- Φ20: d = 500 − (30+8+10) = 452 mm
- Φ22: d = 500 − (30+8+11) = 451 mm

---

## G. SUPPORT CLUSTERS (from reactions.csv)

| Type | Count | Notes |
|------|-------|-------|
| Column clusters | 45 | Isolated columns |
| Wall segments | 24 | ≥3 nodes per cluster |
| **Total** | **69** | Grouping radius 0.6 m |

Core walls: X ≈ 8.9 m, running N-S.

---

## H. STRAP As VALUE RANGES (confirmed from STRAP PDF 01/03/26)

| Result | Min | Max | Units |
|--------|-----|-----|-------|
| ASX_bot | 2.51 | 7.65 | cm²/m |
| ASY_bot | — | — | cm²/m |
| ASX_top | — | — | cm²/m |
| ASY_top | — | — | cm²/m |

Conversion: cm²/m × 100 = mm²/m.
High-As regions: X = 2–6 m (wall/beam line N-S) and column locations on right side.

---

## I. SCRIPT LOCATIONS & OUTPUT FILES

| Script | Location | Outputs |
|--------|----------|---------|
| `bar_layout.py` | `work/new_model/` | `drawings/reinf_bot_layout.png/dxf` |
| `bar_layout.py --top` | `work/new_model/` | `drawings/reinf_top_layout.png/dxf` |
| `bar_schedule.py` | `work/new_model/` | `drawings/bar_schedule.xlsx` |
| `reinforcement_maps.py` | `work/new_model/` | `drawings/As_bot_X/Y.png`, `As_top_X/Y.png` |

**Run from:** `cd work/new_model && python3 <script>`

Exported CSVs (source of truth — do not re-export unless needed):
```
work/new_model/exported/geometry.csv        nodes + elements + PROP_NO
work/new_model/exported/slab_moments.csv    MX/MY, ASX/ASY top+bot per element
work/new_model/exported/reactions.csv       FZ_max, FZ_min per support node
work/new_model/exported/deflections.csv     DZ per node
```

---

## J. KEY BUGS FOUND & FIXED

| # | Bug | Where | Fix |
|---|-----|--------|-----|
| 1 | Shoelace formula gives zero area for STRAP elements | `bar_schedule.py` | Split quad into 2 triangles via cross-product |
| 2 | Anchorage used 40Φ for top bars (should be 57Φ) | `bar_layout.py` | `anc_mult = 57 if TOP_MODE else 40` |

---

---

## K. SEISMIC ANALYSIS (Phase 4 — IS 413-2013, completed 2026-03-22)

### IS 413 Parameters (Netanya, Soil C — engineer-confirmed)

| Parameter | Value | Notes |
|-----------|-------|-------|
| Soil class | C | Alluvial coastal, IS 413 Table 1 |
| Ss | 0.150 g | MCE short-period |
| S1 | 0.040 g | MCE 1-second — engineer-confirmed ✓ |
| Fa | 1.60 | IS 413 Table 2 |
| Fv | 2.40 | IS 413 Table 3 |
| SDS = Fa×Ss | **0.240 g** | |
| SD1 = Fv×S1 | **0.096 g** | |
| T0 | 0.080 s | |
| Ts | 0.400 s | |
| TL | 7.0 s | |
| I | 1.0 | Residential (IS 413 Table 4) |
| K | 1.5 | Engineer-confirmed ✓ |
| kq | 0.20 | IS 413 Table 8, residential |

### Building Geometry (14-story model — GEOIN002.DAT)

| Parameter | Value | Source |
|-----------|-------|--------|
| N stories | 14 | GEOIN002.DAT node Z-levels |
| h story | 3.200 m (uniform) | Z = 3.2, 6.4, … 44.8 m |
| H total | **44.800 m** | |
| A interior (Prop 3) | **868 m²** | Convex hull of slab nodes per floor |
| A balcony (Prop 4) | **99 m²** | |
| A total per floor | **967 m²** | Larger than single-floor model (683 m²) |

Note: Single-floor model (mario0/geometry.csv) has A=683.7 m². The 14-story model
(GEOIN002.DAT) has A≈967 m² — different/larger building footprint. Use 967 m² for
seismic weight, 683.7 m² for slab reinforcement quantities.

### Story Weights

| Component | Intensity | Interior (×868 m²) | Balcony (×99 m²) |
|-----------|-----------|-------------------|------------------|
| Self-weight | 6.00 / 4.75 kN/m² | 5,208 kN | 471 kN |
| Dead SDL | 4.04 / 2.54 kN/m² | 3,507 kN | 251 kN |
| kq×Live (0.20) | 0.30 / 0.70 kN/m² | 260 kN | 69 kN |
| **Wi (typical floor)** | | | **9,766 kN** |
| **Wi (roof — no live)** | | | **9,437 kN** |
| **W_total (13×9766 + 9437)** | | | **136,396 kN** |

### Base Shear Calculation

| Value | Result | Formula |
|-------|--------|---------|
| T (engineer-confirmed) | **0.865 s** | matches 0.05×44.8^0.75 = 0.866 s |
| Sa(T) = SD1/T | **0.11098 g** | Ts < T < TL → descending branch |
| Cd = Sa×I/K | **0.07399** | 0.11098×1.0/1.5 |
| **V_base = Cd×W** | **10,092 kN** | 7.40% of total weight |
| k (story force exponent) | **1.1825** | 1+(0.865−0.5)/2 |

### IS 413 Compliance Results (seismic_phase4_report.html)

| Check | Limit | Result | Status |
|-------|-------|--------|--------|
| Max drift θ_max | ≤ 4.0 ‰ | **0.307 ‰** (Story 1) | ✓ PASS |
| Stability coeff θs_max | ≤ 0.10 | **0.0561** (Story 1) | ✓ PASS |
| P-Δ amplification | θs > 0.10 | Not required | ✓ PASS |
| Weak story | V/V_above ≥ 0.80 | Uniform → 1.00 | ✓ PASS |
| Soft story | K/K_above ≥ 0.70 | Uniform → 1.00 | ✓ PASS |
| Base shear ratio | 5–15% expected | 7.40% | ✓ Plausible |

Note: Drift estimated via shear-beam model (K from period T). For final submission,
replace with STRAP CQC per-story deflections (requires dynamic stbatch licence).

### Output Files

| File | Contents |
|------|----------|
| `work/compliance_and_drawings/seismic_analysis.py` | Full Phase 4 script |
| `work/compliance_and_drawings/seismic_phase4_report.html` | HTML report (DO NOT overwrite seismic_report.html) |
| `work/strap_scripts/v3/` | All stbatch scripts for Model 2 |
| `work/exported_building/` | geometry, reactions, deflections, moments CSVs |
| `work/compliance_and_drawings/base_reactions_envelope.xlsx` | Support reactions envelope |

### Open Items (Engineer Action Required)

| # | Item | Impact |
|---|------|--------|
| 1 | K = 1.5 — engineer-confirmed ✓ (CLAUDE.md K=2.4 was wrong — ignore) | Closed |
| 2 | LL_int = 1.5 kN/m² < IS 1225 min 2.0 kN/m² | Re-run STRAP if changed |
| 3 | CQC drift from STRAP (dynamic licence) | Replace shear-beam drift estimates |
| 4 | 85% base shear rule: CQC V ≥ 0.85×10,092 = 8,578 kN | Check STRAP modal output |
| 5 | Modal mass participation ≥ 90% | Verify in STRAP modal table |

---

## L. STBATCH PIPELINE STATUS (v3 scripts)

| Script | Model | Exit | Notes |
|--------|-------|------|-------|
| `run_building_model1.dat` | M1 static | 66 ✓ | Always works |
| `run_seismic_export_live.dat` | M2 dynamic | **5 ✗** | Trial licence blocks dynamic module |
| `run_building2_geometry.dat` | M2 geom | 66 ✓ | Text geometry readable |
| `run_building2_deflections.dat` | M2 deflect | **5 ✗** | Dynamic result blocked |

stbatch exit codes: 66 = OK, 5 = licence/lock error, 39 = partial.
Model 2 result access (RESLT002.DAT, DFRES002.DAT) blocked by trial restriction.
Workaround: IS 413 equivalent static method used for Phase 4.

---

---

## M. PHASE 5 — VERTICAL ELEMENT DESIGN (IS 466/2 + IS 413 + IS 940, 2026-03-22)

Source: `work/compliance_and_drawings/phase5_design.py`
Reactions: mario_building Model 1 (single-floor × 14 — approximate; Model 2 blocked by trial)
K = **1.5** (engineer-confirmed, from STRAP model setup)

### M.1 Column Design (Node 28, X=2.83m Y=15.16m — isolated COL, 0 neighbours)

| Parameter | Value | Notes |
|-----------|-------|-------|
| Section | 400×1100 mm | b×h, CLAUDE.md reference |
| fcd / fyd | 13 / 435 MPa | LOCKED |
| Nd (accumulated) | **4,953 kN** | 353.8 kN/floor × 14 |
| As_min | 3,048 mm² | 0.008×Nd/fcd governs |
| Bars provided | **20Φ14 = 3,079 mm²** | ρ = 0.70% |
| NRd | **5,615 kN** | 0.8×(Ag×fcd + As×(fyd−fcd)) |
| Utilisation Nd/NRd | **0.882** | ✓ PASS |
| λ slenderness | 12.7 | < 20 ✓ |
| Stirrups | Φ8@220 std / Φ8@130 conf | l₁ = 1,100 mm |
| Md_cap / M_Ed | 128.2 / 99.1 kNm | ✓ PASS (min eccentricity) |

### M.2 Core Wall Design (Node 27, X=2.83m Y=11.60m — WALL, 2 neighbours)

| Parameter | Value | Notes |
|-----------|-------|-------|
| Wall dims | bw=250 mm, Lw=6,000 mm | |
| Vertical bars | 2×Φ10@200 each face | ρv = 0.314% > 0.25% ✓ |
| Horizontal bars | **2×Φ10@100 each face** | ρh = 0.628% > 0.25% ✓ |
| Boundary bars | 6Φ20 concentrated | As = 1,885 mm² ✓ |
| V_Ed (seismic) | 3,028 kN | 30% of V_base = 10,092 kN (rough) |
| VRd,s | **3,653 kN** | ✓ PASS (upgraded from Φ8@150 → Φ10@100) |
| τ_Ed / τ_max | 2.04 / 2.60 MPa | ✓ PASS |
| Lap splice (Φ20) | lv = 2,544 mm | top-cast, α₂=2.0 |

⚠ V_Ed is approximate (30% of equivalent-static base shear). Verify with actual wall forces from Model 2 (dynamic licence required).

### M.3 Pile Design (Node 28 — same isolated column)

| Parameter | Value | Notes |
|-----------|-------|-------|
| P_service | 2,618 kN = 267 tf | 187.0 kN/floor × 14 |
| Pile selected | **D=1,000 mm** | P_allow = 276 tf = 2,708 kN |
| Utilisation | **0.967** | ✓ PASS |
| IS 940 Z | 793 tf | > 0 → compression ✓ |
| Longitudinal bars | **16Φ18** | ρ = 0.518% > 0.5% ✓ |
| Cover (pile) | **60 mm** | IS 466/2 §31.2.2.2 — different from slab 30mm |
| ds = 60+8+9 | 77 mm | cover_pile + Φ_spiral + Φ18/2 |
| Bar ring Ds | **846 mm** | D − 2×77 = 1000−154 (updated from 906mm which used wrong 30mm cover) |
| Bar spacing | 166 mm ≤ 200 mm ✓ | π×846/16 |
| Helical pitch formula | sh ≤ min(2×D, 250mm) = 250mm | Standard zone: use Φ8@200mm |
| Helical top zone | Φ8@100 (top 2.0m = max(2×1000,1500)) | IS 413 seismic governs (≤100mm) |
| Helical lower zone | Φ8@200 | Standard zone |
| VRd,c | 362 kN > Vh = 110 kN | ✓ PASS |

### M.3b Pile Plan + Schedule (pile_plan.py — 2026-03-23)

| Parameter | Value |
|-----------|-------|
| Clusters | 71 (FZ > 10 kN, Comb 1, Z=0 ground floor) |
| COL / WALL / CORE | 60 / 6 / 5 |
| Total piles | **85** |
| Max P_service | 23,729 kN (2,419 tf) — core wall X≈8.9m |
| Max n_piles/cluster | 5 (core wall, 5×Ø1500mm L=30m) |
| Max utilisation | **0.995** ✓ PASS — all 71 clusters |
| Service load | Comb 1 × 14 floors |

Files: `drawings/pile_plan.png`, `drawings/pile_plan.dxf`, `drawings/pile_schedule.xlsx`

⚠ Loads are from Model 1 (single floor × 14). Full building dynamic base reactions (Model 2) require licensed STRAP. Engineer to verify core wall pile count with geotechnical engineer.

### M.4 Output Files

| File | Contents |
|------|----------|
| `work/compliance_and_drawings/phase5_design.py` | Design script |
| `work/compliance_and_drawings/phase5_report.html` | HTML report |
| `work/compliance_and_drawings/drawings/column_design_ph5.png` | Column drawing |
| `work/compliance_and_drawings/drawings/wall_design_ph5.png` | Wall drawing |
| `work/compliance_and_drawings/drawings/pile_design_ph5.png` | Pile drawing |
| `work/compliance_and_drawings/reactions_report.html` | Per-node reactions table (declustered) |

### M.5 Key Bugs Fixed in Phase 5

| # | Bug | Fix |
|---|-----|-----|
| 1 | Union-find clustering chain-linked wall nodes into super-clusters (Fdmax=6,147 kN) | Switched to individual node approach; classify by neighbour count |
| 2 | Wall shear FAIL: Φ8@150 gave VRd,s=1,559 kN < V_Ed=3,028 kN | Upgraded to Φ10@100 → VRd,s=3,653 kN ✓ |
| 3 | fcd=20, fyd=347 in existing scripts — wrong | phase5_design.py uses LOCKED fcd=13, fyd=435 |

---

*Updated after each phase. Add new results below existing entries.*
