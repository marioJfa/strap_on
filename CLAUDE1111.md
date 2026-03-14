# CLAUDE.md — Structural Engineering Project Plan
## 14-Story RC Building | STRAP + BEAMD Analysis | Israeli Standards

---

## 📁 Project File Structure

```
project_root/
│
├── CLAUDE.md                          ← This file (master plan)
│
├── originals/                         ← ORIGINAL FILES — DO NOT MODIFY
│   ├── mario0.zip                     ← Single floor STRAP model
│   ├── mario.zip                      ← Full 14-story STRAP model
│   ├── mario2.zip                     ← BEAMD files
│   └── meow.pdf                       ← Hand schematic (AutoCAD export)
│
└── 2/                                 ← ALL WORKING FILES GO HERE
    │
    ├── strap_floor/                   ← Extracted mario0.zip (single floor)
    ├── strap_building/                ← Extracted mario.zip (14 floors)
    ├── beamd/                         ← Extracted mario2.zip
    │
    ├── analysis/                      ← All computed results
    │   ├── static/
    │   ├── seismic/
    │   ├── reactions/
    │   └── foundation/
    │
    ├── design/                        ← Design outputs
    │   ├── columns/
    │   ├── walls/
    │   ├── core/
    │   ├── piles/
    │   └── beams/
    │
    ├── drawings/                      ← All generated drawings/details
    │   ├── reinforcement_maps/
    │   ├── connection_details/
    │   ├── sections/
    │   └── foundation/
    │
    └── reports/                       ← Final Word/PDF reports
```

---

## 🗂️ PHASE 0 — Setup & File Extraction

**Goal:** Copy originals → extract into working subfolders → verify contents.

### Steps
```bash
# 1. Create folder structure
mkdir -p 2/strap_floor 2/strap_building 2/beamd
mkdir -p 2/analysis/static 2/analysis/seismic 2/analysis/reactions 2/analysis/foundation
mkdir -p 2/design/columns 2/design/walls 2/design/core 2/design/piles 2/design/beams
mkdir -p 2/drawings/reinforcement_maps 2/drawings/connection_details
mkdir -p 2/drawings/sections 2/drawings/foundation
mkdir -p 2/reports

# 2. Copy originals (never touch originals/)
cp originals/mario0.zip  2/strap_floor/
cp originals/mario.zip   2/strap_building/
cp originals/mario2.zip  2/beamd/
cp originals/meow.pdf    2/

# 3. Extract
unzip 2/strap_floor/mario0.zip    -d 2/strap_floor/
unzip 2/strap_building/mario.zip  -d 2/strap_building/
unzip 2/beamd/mario2.zip          -d 2/beamd/
```

### Verification Checklist
- [ ] `2/strap_floor/` contains DAT, BMD, DRA, ATR files
- [ ] `2/strap_building/` contains floor-by-floor STRAP files (14 floors expected)
- [ ] `2/beamd/` contains BEAMD project files
- [ ] `originals/` is untouched

---

## 📐 PHASE 1 — Single Floor Model Parsing (mario0)

**Source:** `2/strap_floor/`
**Goal:** Extract all structural data from the single floor model.

### 1.1 Geometry Extraction
Parse `GEOIN001.DAT`:
- [ ] Extract all joint coordinates (X1, X2, X3)
- [ ] Map all shell element connectivity (QUAD elements)
- [ ] Map all beam element connectivity
- [ ] Identify support nodes (restrained joints X1+X2+X3)
- [ ] Identify staircase voids (mesh holes / deleted elements)
- [ ] Identify elevator core boundary nodes
- [ ] Output: `2/analysis/static/geometry_summary.json`

### 1.2 Section Properties
Parse `GEOIN001.DAT` + `SECT001.DAT`:
- [ ] List all slab property numbers and thicknesses (TH values)
- [ ] List all beam property numbers and dimensions (COMP RECT H3×H2)
- [ ] Map which elements use which property
- [ ] Output: `2/analysis/static/sections_summary.csv`

### 1.3 Material Properties
- [ ] Identify Mat 1 (standard concrete grade)
- [ ] Identify Mat 2 (B-30 concrete)
- [ ] Extract Ecm, fck, fctm per IS 466 Table 3.1
- [ ] Output: `2/analysis/static/materials.json`

### 1.4 Load Cases
Parse `STAT001.DAT`:
- [ ] Self Weight (SW)
- [ ] Dead load (SDL interior + balcony)
- [ ] Live load (LL interior + balcony)
- [ ] Verify load intensities against IS 1225
- [ ] Flag any values below standard minimums
- [ ] Output: `2/analysis/static/loadcases.csv`

### 1.5 Load Combinations
Parse `COMB001.DAT`:
- [ ] Extract all combination names and factors
- [ ] Verify against IS 466 Table 4.3 (ULS factors: γG=1.35, γQ=1.50)
- [ ] Check for seismic combination (IS 413) — flag if missing
- [ ] Output: `2/analysis/static/combinations.csv`

---

## 📊 PHASE 2 — Static Stress Analysis (Single Floor)

**Source:** `2/strap_floor/` results files
**Goal:** Extract maximum moments, deflections, and derive required reinforcement.

### 2.1 Overtime Stress & Creep (Long-Term Deflection)
Per IS 466 Section 7.4 (deflection limits):
- [ ] Extract short-term deflection under quasi-permanent loads (Fsus combination)
- [ ] Calculate long-term deflection multiplier: δ_LT = δ_ST × (1 + φ)
  - Creep coefficient φ = 2.0 (standard for B-25/B-30, RH=60%, t0=28 days)
  - Long-term = short-term × (1 + 2.0) = 3.0 × δ_ST
- [ ] Check δ_LT ≤ L/250 (IS 466 Sec. 7.4.1)
- [ ] Check δ_LT ≤ L/500 + 20mm for partitions
- [ ] Output: `2/analysis/static/deflections_LT.csv`

### 2.2 Maximum Moment Extraction
From `RESLT001.DAT` / `DFRES001.DAT` (binary — use STRAP post-processor or parse):
- [ ] Extract Mx (bending moment in X1 direction) envelope — max and min
- [ ] Extract My (bending moment in X2 direction) envelope — max and min
- [ ] Extract Mxy (twisting moment) envelope
- [ ] Find global maximum hogging moment (over supports)
- [ ] Find global maximum sagging moment (midspan)
- [ ] Map moments to element coordinates
- [ ] Output: `2/analysis/static/moments_envelope.csv`

### 2.3 Required Reinforcement Area (As)
Per IS 466 Section 9.2 (flexural design):

**For each shell element, both directions:**
```
As_req = MEd / (fyd × z)
where:
  fyd = 434.8 MPa  (fyk=500 / γs=1.15)
  z   = 0.9 × d   (lever arm approximation)
  d   = h - cover - φ/2  (effective depth)
  cover = 25mm (interior), 35mm (exterior/balcony) per IS 466 Sec. 4.4
```

- [ ] Calculate As_req per m² in X direction (bottom and top)
- [ ] Calculate As_req per m² in Y direction (bottom and top)
- [ ] Apply minimum reinforcement: As_min = 0.26 × fctm/fyk × bt × d (IS 466 Sec. 9.2.1.1)
- [ ] Apply maximum reinforcement: As_max = 0.04 × Ac (IS 466 Sec. 9.2.1.1)
- [ ] Output: `2/analysis/static/As_required.csv`

---

## 🗺️ PHASE 3 — Steel Reinforcement Map (Drawing)

**Source:** Phase 2 outputs (As_required.csv)
**Goal:** Generate a colour-coded reinforcement map for the slab.

### 3.1 As Map — Bottom Reinforcement
- [ ] Generate colour contour plot of As_bottom_X (cm²/m) across floor plan
- [ ] Generate colour contour plot of As_bottom_Y (cm²/m) across floor plan
- [ ] Colour scale: green (As_min) → yellow → orange → red (As_max)
- [ ] Overlay beam positions and support node locations
- [ ] Mark staircase and elevator voids clearly
- [ ] Output: `2/drawings/reinforcement_maps/As_bottom_X.png`
- [ ] Output: `2/drawings/reinforcement_maps/As_bottom_Y.png`

### 3.2 As Map — Top Reinforcement
- [ ] Same as 3.1 but for hogging moments (over supports, edges)
- [ ] Output: `2/drawings/reinforcement_maps/As_top_X.png`
- [ ] Output: `2/drawings/reinforcement_maps/As_top_Y.png`

### 3.3 Reinforcement Banding (Practical Design)
Group As values into standard bar spacing bands:
```
Band 1: As < 3.0 cm²/m  → φ10 @ 250mm
Band 2: 3.0–5.0 cm²/m  → φ12 @ 200mm
Band 3: 5.0–8.0 cm²/m  → φ12 @ 150mm or φ14 @ 200mm
Band 4: 8.0–12 cm²/m   → φ14 @ 150mm or φ16 @ 200mm
Band 5: > 12 cm²/m      → φ16 @ 150mm + check punching/shear
```
- [ ] Output banding map: `2/drawings/reinforcement_maps/As_bands.png`
- [ ] Output banding schedule: `2/drawings/reinforcement_maps/bar_schedule.csv`

---

## 🏗️ PHASE 4 — BEAMD Analysis (Critical Beams)

**Source:** `2/beamd/`
**Goal:** Identify 2 critical beams, run full BEAMD analysis, produce reinforcement detailing.

### 4.1 Critical Beam Identification
From Phase 2 moment results:
- [ ] Find beam with highest sagging moment (MEd_max_positive)
- [ ] Find beam with highest hogging moment (MEd_max_negative)
- [ ] Record: span, section dimensions, tributary load, moment envelope
- [ ] Output: `2/design/beams/critical_beams_selection.md`

### 4.2 BEAMD Input Preparation
For each critical beam:
- [ ] Extract span geometry from STRAP model
- [ ] Extract loads (UDL + point loads) from tributary area
- [ ] Extract support conditions (pinned / fixed / semi-rigid)
- [ ] Prepare BEAMD input file (.BMD format)
- [ ] Output: `2/beamd/beam1_input.bmd`, `2/beamd/beam2_input.bmd`

### 4.3 BEAMD Output Processing
For each beam, extract:
- [ ] Bending moment diagram (BMD)
- [ ] Shear force diagram (SFD)
- [ ] Maximum MEd (sagging + hogging)
- [ ] Maximum VEd (at support face)
- [ ] Required As_longitudinal (top + bottom)
- [ ] Required As_shear (links/stirrups — spacing and diameter)
- [ ] Output: `2/design/beams/beam1_results.csv`, `2/design/beams/beam2_results.csv`

### 4.4 Beam Reinforcement Detailing
Per IS 466 Sections 9.2 and 9.3:
- [ ] Design longitudinal bars (bottom: sagging zone, top: over supports)
- [ ] Design shear links (diameter, spacing, anchorage zones)
- [ ] Check bar spacing (clear distance ≥ max(bar_φ, dg+5mm, 20mm))
- [ ] Check anchorage length: lbd = α × lb,rqd per IS 466 Table 8.2
- [ ] Check lap splice lengths
- [ ] Draw beam cross-sections at midspan and at support
- [ ] Draw beam elevation (longitudinal reinforcement layout)
- [ ] Output: `2/drawings/connection_details/beam1_detail.svg`
- [ ] Output: `2/drawings/connection_details/beam2_detail.svg`

---

## 🌍 PHASE 5 — Seismic Analysis (IS 413)

**Source:** `2/strap_building/` (14-floor model)
**Goal:** Full earthquake analysis per IS 413.

### 5.1 Building Data Extraction (14-Floor Model)
Parse all floor GEOIN files:
- [ ] Extract floor heights (story heights)
- [ ] Extract total building height H
- [ ] Extract floor plan dimensions per level
- [ ] Extract slab/beam/column/wall sections per level
- [ ] Calculate floor masses (from SDL + fraction of LL)
- [ ] Output: `2/analysis/seismic/building_data.json`

### 5.2 Seismic Parameters (IS 413)
- [ ] Seismic zone classification (assumed Zone 2A — Netanya/Sharon coast)
- [ ] Peak ground acceleration: ag = 0.10g (Zone 2A)
- [ ] Soil type: C (alluvial coastal plain — confirm with geotechnical report)
- [ ] Importance class: II (residential) → γI = 1.0
- [ ] Ductility class: DCM (Medium) → behaviour factor q = 3.5 (RC frame)
- [ ] Spectral parameters: S=1.15, TB=0.20s, TC=0.60s, TD=2.0s (Soil C)
- [ ] Output: `2/analysis/seismic/seismic_parameters.json`

### 5.3 Seismic Mass Calculation
Per IS 413 Section 3.2.4:
```
Wi = Gi + ψEi × Qi
ψEi = φ × ψ2i
  φ = 1.0 (roof), 0.5 (other floors)
  ψ2i = 0.3 (residential LL)
```
- [ ] Calculate Wi per floor
- [ ] Calculate total seismic weight W = ΣWi
- [ ] Output: `2/analysis/seismic/seismic_masses.csv`

### 5.4 Base Shear (Equivalent Static Method)
Per IS 413 Section 4.3:
```
Fb = Sd(T1) × W / g × λ
T1 = Ct × H^(3/4)   (fundamental period — approximate)
Ct = 0.075 (RC frame), 0.050 (shear wall)
Sd(T1) = ag × S × (2.5/q) × (TC/T1)  for T1 > TC
λ = 0.85 (if T1 ≤ 2TC and more than 2 stories)
```
- [ ] Calculate T1 (X and Y directions separately)
- [ ] Calculate Sd(T1) for each direction
- [ ] Calculate Fb_X and Fb_Y
- [ ] Output: `2/analysis/seismic/base_shear.csv`

### 5.5 Story Force Distribution
Per IS 413 Section 4.3.3:
```
Fi = Fb × (Wi × zi) / Σ(Wj × zj)
```
- [ ] Calculate Fi per floor for X direction
- [ ] Calculate Fi per floor for Y direction
- [ ] Apply torsional effects (IS 413 Sec. 4.3.2): accidental eccentricity = 0.05L
- [ ] Output: `2/analysis/seismic/story_forces.csv`

### 5.6 Seismic Load Cases for STRAP
Generate STRAP-compatible load case syntax for each floor:
- [ ] EQ_X+ (positive X direction)
- [ ] EQ_X- (negative X direction)
- [ ] EQ_Y+ (positive Y direction)
- [ ] EQ_Y- (negative Y direction)
- [ ] Output STRAP syntax: `2/analysis/seismic/EQ_loadcases_STRAP.txt`

---

## ⚡ PHASE 6 — Support Reactions (Level 0)

**Source:** `2/strap_building/` + Phase 5 results
**Goal:** Get maximum reactions at ground level for foundation design.

### 6.1 Static Reactions (Level 0)
From STRAP ground floor results:
- [ ] Extract R3 (vertical) at every support node — all load combinations
- [ ] Extract R1, R2 (horizontal) at every support node
- [ ] Extract Mx, My (moments) at every support node
- [ ] Record for: SW, SDL, LL, Fd, Fd_max combinations
- [ ] Output: `2/analysis/reactions/static_reactions_L0.csv`

### 6.2 Dynamic (Seismic) Reactions (Level 0)
From seismic analysis (Phase 5):
- [ ] Calculate column/wall base shear per element from story forces
- [ ] Calculate overturning moments at base
- [ ] Combine with static using IS 413 seismic combination:
  ```
  NEd_seismic = 1.0×G + 0.3×Q ± E
  ```
- [ ] Output: `2/analysis/reactions/seismic_reactions_L0.csv`

### 6.3 Reaction Envelope (Maximum)
- [ ] For each support node: find maximum NEd (compression + tension/uplift)
- [ ] For each support node: find maximum HEd (horizontal, all directions)
- [ ] For each support node: find maximum MEd (overturning)
- [ ] Identify top 10 most critical support nodes
- [ ] Output: `2/analysis/reactions/reactions_envelope_L0.csv`
- [ ] Output summary: `2/analysis/reactions/critical_supports.md`

---

## 🏛️ PHASE 7 — Element Design

### 7.1 Column Design (IS 466 Section 5)
For each column (or group of similar columns):
- [ ] Extract NEd, MEd_x, MEd_y from reaction envelope
- [ ] Check slenderness: λ = l0/i ≤ 140
- [ ] Calculate eccentricity: e = MEd/NEd
- [ ] Design using interaction diagram (N-M chart for chosen section)
- [ ] Check minimum reinforcement: As_min = 0.10×NEd/fyd or 0.002×Ac
- [ ] Check maximum reinforcement: As_max = 0.04 × Ac
- [ ] Design confinement links (spacing, diameter)
- [ ] Output: `2/design/columns/column_design.csv`
- [ ] Drawing: `2/drawings/sections/column_section.svg`

### 7.2 Shear Wall Design (IS 466 Section 9.6)
For each wall panel:
- [ ] Extract NEd, MEd, VEd from STRAP
- [ ] Design vertical reinforcement (flexure + axial)
- [ ] Design horizontal reinforcement (shear)
- [ ] Check minimum wall reinforcement: ρh ≥ 0.002, ρv ≥ 0.002
- [ ] Design boundary elements at wall ends if needed
- [ ] Output: `2/design/walls/wall_design.csv`

### 7.3 Core Design (Partial + Full)
Staircase / elevator core:
- [ ] Extract core geometry from STRAP (identify core node cluster)
- [ ] Extract total forces acting on core (accumulated from all floors)
- [ ] Design individual wall segments of core
- [ ] Design core-to-slab connection
- [ ] Design lintels over openings if any
- [ ] Output: `2/design/core/core_design.md`
- [ ] Drawing: `2/drawings/sections/elevator_section.svg`

### 7.4 Pile Design (IS 466 + IS 13080 + Geotechnical)
**Note: Geotechnical report (SPT/CPT data) required for final design.**
Preliminary pile sizing:
- [ ] Use maximum NEd from reaction envelope
- [ ] Assume driven RC piles or bored piles (confirm with geotech)
- [ ] Calculate required pile capacity: Rc,d = NEd / n_piles
- [ ] Preliminary dimensions: diameter 400–600mm, length TBD
- [ ] Design pile cap geometry and reinforcement
- [ ] Check pile group efficiency
- [ ] Output: `2/design/piles/pile_design_preliminary.md`

---

## ✏️ PHASE 8 — Technical Drawings

### 8.1 Reinforcement Maps
Already covered in Phase 3 — colour-coded As maps per direction.

### 8.2 Beam-to-Column Connection Detail
Per IS 466 Section 10 (detailing at joints):
- [ ] Draw standard interior beam-column joint (cross section + plan view)
- [ ] Show bar arrangements, hooks, anchorage into column
- [ ] Show confinement stirrups in joint zone
- [ ] Dimensions, bar labels, concrete cover noted
- [ ] Save: `2/drawings/connection_details/beam_column_joint.svg`

### 8.3 Wall-to-Slab Connection Detail
- [ ] Draw wall-slab junction (horizontal + vertical section)
- [ ] Show starter bars from wall into slab
- [ ] Show top and bottom slab bars passing wall
- [ ] Show U-bars or L-bars at edges
- [ ] Save: `2/drawings/connection_details/wall_slab_junction.svg`

### 8.4 Elevator Area Section View
- [ ] Full vertical section through elevator shaft
- [ ] Show: slab, core walls, lintels, pit depth, overrun height
- [ ] Reinforce per core design (Phase 7.3)
- [ ] Show floor-by-floor connection to core
- [ ] Save: `2/drawings/sections/elevator_section.svg`

### 8.5 Full Floor Section — "The Pretty One"
Comprehensive annotated cross-section:
- [ ] Slab with thickness and reinforcement layers
- [ ] Beams with section dimensions and bar layout
- [ ] Walls with thickness and reinforcement
- [ ] Columns with section and bars
- [ ] All concrete covers noted
- [ ] Material grades labelled
- [ ] Scale bar included
- [ ] Save: `2/drawings/sections/full_floor_section.svg`

---

## 🏗️ PHASE 9 — Foundation Design

**Source:** Phase 6 reaction envelope + Phase 7.4 pile sizing
**Goal:** Final foundation layout based on maximum reactions.

### 9.1 Foundation Type Selection
Based on:
- [ ] Maximum column load NEd from envelope
- [ ] Soil bearing capacity (assume 150 kPa until geotech provided)
- [ ] Differential settlement tolerance (IS 466 Sec. 8)
- Decision: isolated pads / strip / raft / piles

### 9.2 Footing / Pile Cap Design
For each critical support:
- [ ] Size footing: A_req = NEd / σ_allowable
- [ ] Design flexural reinforcement (both directions)
- [ ] Check punching shear at column face
- [ ] Check beam shear at d from face
- [ ] Output: `2/design/foundation/footing_schedule.csv`

### 9.3 Foundation Plan Drawing
- [ ] Draw foundation layout plan (all footings/pile caps positioned)
- [ ] Show footing sizes, depths, reinforcement notation
- [ ] Show ground beams / tie beams if required
- [ ] Save: `2/drawings/foundation/foundation_plan.svg`

---

## 📄 PHASE 10 — Final Reports

| Report | Contents | Output File |
|--------|----------|-------------|
| Structural Analysis | Geometry, loads, deflections, As maps | `2/reports/structural_analysis_report.docx` |
| Element Design | Columns, walls, core, be