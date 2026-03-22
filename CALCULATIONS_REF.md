# CALCULATIONS_REF.md — Personal Reference File
## Project: Aya_Strap | 14-Story RC Building, Netanya
## Last updated: 2026-03-22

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

## K. SEISMIC ANALYSIS (Phase 4 — IS 413-2013, 2026-03-22)

### Confirmed Parameters (Engineer-approved)

| Parameter | Value | Notes |
|-----------|-------|-------|
| Site class | D | |
| I (importance) | 1.0 | Residential |
| K (behaviour) | 1.5 | Limited ductility |
| Ss | 0.15 g | Short-period |
| S1 | 0.04 g | 1-second |
| Fa | 1.6 | Site D |
| Fv | 2.4 | Site D |
| SDS = Fa×Ss | 0.24 g | |
| SD1 = Fv×S1 | 0.096 g | |
| T0 | 0.08 s | |
| Ts | 0.40 s | |
| TL | 7.0 s | |
| T (confirmed) | 0.865 s | |
| ey | ±1.10 m | Accidental torsion |
| ex | ±1.73 m | Accidental torsion |

### Derived Values

| Value | Result |
|-------|--------|
| Sa(0.865) = SD1/T | **0.1110 g** (Ts < T < TL → descending branch) |
| Cd = Sa×I/K | **0.0740** |
| W (seismic weight) | **184,482 kN** (unfactored G+0.2Q × 14 floors, prior report) |
| **Base shear V** | **13,650 kN** |
| Max story force F14 (top) | 1,820 kN |
| Min story force F1 (base) | 130 kN |
| Base torsion Mx = V×ey | 15,015 kNm |
| Base torsion My = V×ex | 23,614 kNm |

Note: reactions.csv envelope (factored) gives ΣFZ×14 = 318,153 kN — inflated (factored loads).
Use W = 184,482 kN from unfactored analysis.

### Output Files

| File | Contents |
|------|----------|
| `work/compliance_and_drawings/seismic_analysis.py` | Script |
| `work/compliance_and_drawings/seismic_report.html` | Full IS 413 report |
| `work/compliance_and_drawings/drawings/seismic/spectrum.png` | Sa vs T curve |
| `work/compliance_and_drawings/drawings/seismic/story_forces.png` | Fi bar chart |
| `work/compliance_and_drawings/drawings/seismic/story_shears.png` | Vi diagram |
| `work/compliance_and_drawings/base_reactions_envelope.xlsx` | Sheet1=All Supports, Sheet2=Cols+N_Ed+V_seis, Sheet3=Summary |

### Flags (Require STRAP Model 2 — Dynamic Licence)
- Story drift θ ≤ 0.004
- Stability coefficient θs
- Soft-story check Ki/Ki+1
- P-Δ magnification
- Modal mass participation ≥ 90%
- 85% base shear scaling rule

---

*Updated after each phase. Add new results below existing entries.*
