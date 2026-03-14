# CLAUDE.md — Full Structural Engineering Project Plan
## 14-Story RC Building | Israeli Standards (IS 413, IS 466, IS 1225)
### STRAP (ATIR) + BEAMD Workflow

---

## 📁 Project Files

| File | Contents | Status |
|------|----------|--------|
| `mario0.ZIP` | Single floor STRAP model (geometry, supports, staircases, thicknesses) | ✅ Uploaded & parsed |
| `mario.ZIP` | Full 14-story building STRAP model (~420MB) | 🔲 Local — use Claude Code |
| `mario2.ZIP` | BEAMD files (beam design) | 🔲 Local — use Claude Code |
| `meow.pdf` | Engineer's AutoCAD schematic (beam layout, sections) | ✅ Uploaded & parsed |

---

## 🗺️ Master Workflow Overview

```
mario0.zip (floor)          mario.zip (building)         mario2.zip (beamd)
      │                            │                            │
      ▼                            ▼                            ▼
 Floor geometry            Full building model           2 critical beams
 Support locations         14-story seismic             Reinforcement detailing
 Slab/wall thickness       Column/wall/core design      Layout drawings
      │                            │                            │
      └────────────────────────────┴────────────────────────────┘
                                   │
                                   ▼
                        Combined Results Package
                        ├── Compliance report
                        ├── Reinforcement drawings (steel maps)
                        ├── Connection detail drawings
                        ├── Foundation design
                        └── Seismic analysis report
```

---

## 📋 PHASE 1 — Slab & Floor Analysis (mario0.ZIP)

### 1.1 Extract from STRAP Floor Model

From `GEOIN001.DAT`, `STAT001.DAT`, `COMB001.DAT`, `CONC001.DAT`:

- [ ] Map all support node locations (columns, walls, staircase cores)
- [ ] Map staircase void locations (missing elements / openings)
- [ ] Extract slab thickness per zone (currently: 20–27cm confirmed)
- [ ] Extract beam cross-sections (B-1 to B-9: 20/50, 30/50, 30/55)
- [ ] Document material grades (B-25 slab, B-30 beams)

### 1.2 Creep & Long-Term Deflection (IS 466 Section 7.4)

**Goal:** Find how much each zone bends with time (long-term deflection)

- [ ] Calculate effective modulus: `Ec,eff = Ecm / (1 + φ)`
  - Creep coefficient φ depends on: relative humidity, notional size, age at loading
  - For Israeli coastal climate (Netanya): φ ≈ 2.5–3.0
- [ ] Short-term deflection: δ_st = from STRAP results (DFRES001.DAT)
- [ ] Long-term deflection: δ_lt = δ_st × (1 + φ) for quasi-permanent loads
- [ ] Check IS 466 limits:
  - Total deflection ≤ L/250
  - Post-construction deflection ≤ L/500 (affecting partitions)
- [ ] Output: deflection map per zone with pass/fail status

### 1.3 Maximum Moment Extraction

**Goal:** Find maximum bending moments across the floor

- [ ] Extract Mx, My moment envelopes from `RESLT001.DAT` / `ELRES001.DAT`
- [ ] Identify critical moment regions:
  - Over columns (hogging — top steel needed)
  - Mid-span (sagging — bottom steel needed)
  - Beam spans (from `FORCE001.DAT`)
- [ ] Generate moment contour table per slab zone

### 1.4 Required Reinforcement Area (As) — IS 466

**Goal:** Calculate As at every critical section

For each zone / strip:

```
As_required = MEd / (fyd × z)
where:
  MEd  = design moment from STRAP envelope
  fyd  = 400 MPa (B400 rebar, standard Israel)
  z    = 0.9 × d (lever arm approximation)
  d    = slab thickness - cover - 0.5 × bar diameter
```

- [ ] Interior slab strips (column strips + middle strips per IS 466 Sec. 7.5)
- [ ] Beam sections (top and bottom As per span)
- [ ] Minimum As check: `As_min = 0.0013 × b × d` (IS 466 Sec. 9.2.1)
- [ ] Maximum As check: `As_max = 0.04 × Ac`
- [ ] Output: As table (mm²/m) for each zone and beam

---

## 📋 PHASE 2 — Steel Reinforcement Maps (Drawings)

### 2.1 Slab Reinforcement Map

**Goal:** Produce a visual steel map showing As distribution across the floor

Drawing layers (AutoCAD convention, based on meow.pdf):

```
├── SLAB_BOT_X  — Bottom reinforcement in X direction (As in mm²/m)
├── SLAB_BOT_Y  — Bottom reinforcement in Y direction
├── SLAB_TOP_X  — Top reinforcement over columns and edges
├── SLAB_TOP_Y  — Top reinforcement
├── BEAMS       — Beam outlines from meow.pdf
├── SUPPORTS    — Column and wall positions
└── VOIDS       — Staircase openings
```

- [ ] Generate contour zones colour-coded by As value
- [ ] Label each zone with actual bar specification:
  - Example: `As = 850 mm²/m → Φ12 @ 130 mm`
- [ ] Produce as SVG output (DXF-compatible for AutoCAD)
- [ ] Include bar schedule / bending schedule table

### 2.2 Beam Reinforcement Layout

- [ ] Top bars (hogging over supports): quantity × diameter
- [ ] Bottom bars (sagging at midspan): quantity × diameter
- [ ] Stirrups (shear reinforcement): Φ × spacing
- [ ] Cross-section drawings for each beam type (B-1 to B-9)

---

## 📋 PHASE 3 — BEAMD Analysis (mario2.ZIP)

### 3.1 Identify 2 Critical Beams

From STRAP moment/shear results, select:
- **Critical Beam 1:** Maximum sagging moment (longest / most loaded span)
- **Critical Beam 2:** Maximum hogging moment or maximum shear

### 3.2 BEAMD File Processing

- [ ] Parse BEAMD input files from `mario2.zip`
- [ ] Extract: span, loads, support conditions, material properties
- [ ] Run design checks per IS 466:
  - Bending capacity: MEd ≤ MRd
  - Shear capacity: VEd ≤ VRd
  - Deflection: δ ≤ L/250

### 3.3 Reinforcement Detailing

Per IS 466 Chapter 9 and standard Israeli practice:

- [ ] Longitudinal bars: quantity, diameter, curtailment lengths
- [ ] Stirrups: diameter, spacing (variable — closer near supports)
- [ ] Anchorage lengths: `lbd = α1 × α2 × lb,rqd`
- [ ] Lap splice lengths
- [ ] Output: Full reinforcement detail drawing (plan + section + elevation)

---

## 📋 PHASE 4 — Seismic Analysis (mario.ZIP — Full Building)

### 4.1 Full Building Model Extraction

From the 14-story STRAP model:

- [ ] Extract story heights (14 floors + ground)
- [ ] Extract story masses (self-weight + SDL + 0.3 LL per IS 413)
- [ ] Extract lateral stiffness per story
- [ ] Identify structural system: flat slab + core walls + perimeter frames

### 4.2 Seismic Parameters — IS 413

```
Location:        Netanya / Sharon coastal plain
Seismic Zone:    2A (ag = 0.10g) — confirm with IS 413 Annex B
Soil Type:       C (alluvial coastal) — confirm with geotechnical report
Importance:      γI = 1.0 (residential building)
Behaviour (q):   3.5 (ductile RC — IS 413 Table 5.1)
Damping:         5% (standard RC)
```

### 4.3 Equivalent Static Method (IS 413 Chapter 6)

```
Base Shear:  Fb = Sd(T1) × m × λ
  T1 = natural period (Ct × H^0.75 or from STRAP modal analysis)
  m  = total seismic mass
  λ  = 0.85 (if T1 ≤ 2TC and ≥ 2 modes)

Story Force: Fi = Fb × (zi × mi) / Σ(zj × mj)
```

- [ ] Calculate Fb in X and Y directions
- [ ] Distribute Fi to each of 14 floors
- [ ] Apply to STRAP model as load cases: EQ_X+, EQ_X-, EQ_Y+, EQ_Y-

### 4.4 Load Combinations Including Seismic (IS 413 + IS 466)

| Combination | Formula |
|-------------|---------|
| Static ULS | 1.35G + 1.5Q |
| Seismic 1 | 1.0G + 0.3Q + 1.0EQx + 0.3EQy |
| Seismic 2 | 1.0G + 0.3Q + 0.3EQx + 1.0EQy |
| Seismic 3 | 1.0G + 0.3Q − 1.0EQx − 0.3EQy |
| Seismic 4 | 1.0G + 0.3Q − 0.3EQx − 1.0EQy |

### 4.5 Inter-Story Drift Check (IS 413 Section 7.9)

- [ ] Extract horizontal displacements per story from STRAP
- [ ] Calculate drift ratio: `θ = Δu / h ≤ 0.005` (non-ductile partitions)
- [ ] Flag any story exceeding the drift limit

---

## 📋 PHASE 5 — Support Reactions & Foundation Preparation

### 5.1 Extract Reactions at Level 0 (Ground Supports)

From the full building STRAP model at base supports, extract under ALL combinations:

| Reaction | Symbol | Unit | Description |
|----------|--------|------|-------------|
| Vertical | N (Fz) | kN | Axial load on foundation |
| Horizontal X | Vx | kN | Seismic / wind shear |
| Horizontal Y | Vy | kN | Seismic / wind shear |
| Moment X | Mx | kN·m | Overturning moment |
| Moment Y | My | kN·m | Overturning moment |

- [ ] Static combinations (Fd, Fd max)
- [ ] Seismic combinations (all 4 directions)
- [ ] Extract from: `RESLT001.DAT` and `DFRES001.DAT`

### 5.2 Compare Static vs Dynamic Reactions

- [ ] Build comparison table: N_static vs N_seismic per column node
- [ ] Find maximum envelope: max(N, Vx, Vy, Mx, My) at each support
- [ ] Identify critical supports (highest axial + worst moment combination)
- [ ] Flag uplift cases (tension) from seismic combinations

### 5.3 Design of Vertical Structural Elements

#### Column Design (IS 466 Chapter 5)
- [ ] Slenderness check: `λ = l0/i ≤ 140` (braced frame)
- [ ] Biaxial bending: `(Mx/MRdx)^α + (My/MRdy)^α ≤ 1.0`
- [ ] Minimum eccentricity: `e_min = max(L/400, 20mm)`
- [ ] Output: As (longitudinal bars + ties) for each column

#### Core Wall Design (IS 466 Chapter 5 + IS 413)
- [ ] Boundary element check (seismic ductility — IS 413 Sec. 8)
- [ ] Shear wall design: `VEd ≤ VRd,max`
- [ ] Horizontal + vertical wall reinforcement ratios
- [ ] Design both: selected partial core section + full core

#### Wall Design (IS 466 Section 5.5)
- [ ] In-plane shear + compression interaction
- [ ] Out-of-plane bending check
- [ ] Minimum reinforcement: 0.2% each face, each direction

#### Pile Design (IS 466 + IS 13080)
- [ ] Axial capacity: `Rd = Rb + Rs` (base resistance + shaft friction)
- [ ] Lateral capacity under Vx and Vy
- [ ] Pile group layout for each column / wall support
- [ ] Pile cap design (punching + bending)

---

## 📋 PHASE 6 — Foundation Planning (Based on Max Reactions)

### 6.1 Foundation Type Selection

| Column Load | Soil Bearing | Recommended Foundation |
|-------------|--------------|----------------------|
| Nd < 1,500 kN | qall > 150 kPa | Isolated pad footing |
| Nd 1,500–4,000 kN | qall > 100 kPa | Combined or strip footing |
| Nd > 4,000 kN or poor soil | Any | Piles + pile cap |
| Many closely spaced columns | Soft / fill | Raft foundation |

### 6.2 Pad Footing Design (IS 466 Section 8.2)

For each isolated column:

```
Plan size:   A_req = (Nd + W_footing) / qall
Depth:       d ≥ footing width / 4  (typically 0.5–1.0m)
As bottom:   from bending in both plan directions
Punching:    vEd ≤ vRd at 2d from column face
```

### 6.3 Raft Foundation (if required — IS 466 Section 8.4)

- [ ] Rigid raft or flexible raft (depends on relative stiffness)
- [ ] Subgrade modulus ks from geotechnical report
- [ ] Top and bottom reinforcement mesh design
- [ ] Edge thickening at perimeter columns

---

## 📋 PHASE 7 — Detail Drawings

### 7.1 Beam-to-Column Connection Detail (Separate File)

```
Contents:
  ├── Plan view of connection zone
  ├── Section A-A through beam width
  ├── Section B-B through column
  ├── Bar bending detail (anchorage into column)
  ├── Stirrup arrangement at beam end
  ├── Dimension annotations
  └── Notes: concrete grade, cover, bar grade
```

### 7.2 Wall-to-Slab Connection Detail (Separate File)

```
Contents:
  ├── Vertical section through wall-slab junction
  ├── Top slab bars extending into wall
  ├── Bottom slab bars (if moment transfer)
  ├── Wall vertical bars passing through slab zone
  ├── Horizontal wall bars
  └── Dowel bars at construction joint
```

### 7.3 Elevator (Lift) Area — Section View

From staircase/void node locations in mario0.ZIP:

```
Contents:
  ├── Vertical section through elevator shaft
  ├── Slab edge beam at shaft perimeter
  ├── Core wall thickness and reinforcement
  ├── Floor-to-floor connection at shaft walls
  ├── Lintel above elevator door openings
  └── Pit details at ground level
```

### 7.4 Overall Structural Section — Full Building (the "Pretty" Drawing)

Full cross-section showing all 14 floors:

```
Contents:
  ├── All 14 floor levels with floor heights
  ├── Slab thicknesses per floor
  ├── Beam depths and positions
  ├── Column and wall sections with dimensions
  ├── Core walls running full height
  ├── Foundation level
  ├── Material callouts (B-25, B-30, B-400 rebar)
  ├── Key dimensions (spans, story heights)
  └── Title block + north arrow
```

---

## 🗂️ Output Files Summary

| # | Output File | Format | Phase |
|---|-------------|--------|-------|
| 1 | Structural Analysis Report (floor) | `.docx` | 1 ✅ Done |
| 2 | Deflection & creep table | `.xlsx` | 1.2 |
| 3 | Maximum moment table | `.xlsx` | 1.3 |
| 4 | Required As table (all zones) | `.xlsx` | 1.4 |
| 5 | Slab steel map (plan view) | `.svg` / `.dxf` | 2.1 |
| 6 | Beam reinforcement layout | `.svg` / `.pdf` | 2.2 + 3.3 |
| 7 | BEAMD critical beam report | `.docx` | 3 |
| 8 | Seismic analysis report | `.docx` | 4 |
| 9 | Support reactions comparison table | `.xlsx` | 5.2 |
| 10 | Column design summary | `.xlsx` | 5.3 |
| 11 | Core wall design summary | `.xlsx` | 5.3 |
| 12 | Foundation design report | `.docx` | 6 |
| 13 | Beam-column connection detail | `.svg` / `.dxf` | 7.1 |
| 14 | Wall-slab connection detail | `.svg` / `.dxf` | 7.2 |
| 15 | Elevator area section | `.svg` / `.dxf` | 7.3 |
| 16 | Full building section drawing | `.svg` / `.dxf` | 7.4 |

---

## 🔧 Standards Reference

| Standard | Title | Used For |
|----------|-------|----------|
| IS 466 | Design of Concrete Structures | All RC design checks |
| IS 1225 | Loads on Structures | Load values and combinations |
| IS 413 | Seismic Design of Buildings | Earthquake analysis |
| IS 898 | Steel for Concrete Reinforcement | Rebar grades (B400, B500) |
| IS 13080 | Deep Foundations / Piles | Pile design |

---

## 🚀 Claude Code Session — Recommended Command Order

```bash
# 1. Map all files in the project
find . -name "*.DAT" | sort
find . -name "*.ZIP" | sort

# 2. Parse readable text files from all floors
for f in GEOIN*.DAT STAT*.DAT COMB*.DAT; do
  strings "$f" > "parsed_${f}.txt"
done

# 3. Start Phase 1 — floor analysis
#    → Run deflection + moment + As calculations

# 4. Start Phase 4 — full building seismic
#    → Extract story masses, calculate Fb, distribute story forces

# 5. Start Phase 5 — extract base reactions
#    → Binary result files need STRAP post-processing or binary parser
```

---

## 📝 Engineer Notes

1. **Live load confirmation needed:** Interior LL is 0.15 t/m² in mario0 model — below IS 1225 minimum of 0.20 t/m². Confirm before full analysis.

2. **Geotechnical report needed for:** Soil bearing capacity, pile capacity, subgrade modulus (ks), seismic site class (IS 413 soil type A/B/C/D).

3. **Seismic zone confirmation:** Plan assumes Zone 2A (Netanya coastal, ag = 0.10g). Confirm exact site against IS 413 Annex B hazard map.

4. **meow.pdf:** Used as reference for beam naming (B-1 to B-9) and section layout. All beams confirmed in mario0 STRAP model.

5. **BEAMD (mario2.zip):** Used for final detailed design of 2 critical beams — selection based on maximum moments from full building STRAP results.

6. **Binary result files:** `RESLT001.DAT`, `DFRES001.DAT`, `ELRES001.DAT` are in STRAP binary format. Reading these requires either STRAP's built-in post-processor, or writing a custom binary parser once the file format is mapped.

---

*CLAUDE.md — Project: 14-Story RC Building | Generated automatically*
