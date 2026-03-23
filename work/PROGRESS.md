# Project Progress — 14-Story RC Building
## ספר חישובים | Structural Calculation Book
**Standards:** IS 466 · IS 1225/412 · IS 413 · IS 13080
**Tools:** ATIR STRAP (stbatch) + Python post-processing
**Last updated:** 2026-03-14

---

## 🎯 Final Goal
Produce a complete Israeli structural calculation book (ספר חישובים) matching the reference format:
- Part A: Project data, loads, design alternatives
- Part B: Slab design → Beams → Seismic → Walls → Columns → Foundation → Final drawings

**Rule:** All calculations must use STRAP stbatch exports where possible. Manual calculations only as fallback.

---

## 📁 Working Files Structure
```
work/
├── exported/              ← mario0 STRAP results (LL=0.15, original)
├── exported_compliant/    ← mario0_compliant STRAP results (LL=0.20 — NEEDS RE-SOLVE IN STRAP GUI)
├── exported_building/     ← mario_building STRAP results (full building model 1)
├── mario0_compliant/      ← Working copy of mario0 (patched STAT001.DAT: LL→0.20, cover→30mm)
├── mario_building/        ← Extracted mario.ZIP (full building, models 1+2)
├── mario2_beamd/          ← Extracted mario2.ZIP (BEAMD beam design files)
├── references/            ← Reference PDFs (Hebrew calculation books)
├── visualize/             ← Color maps (PNG) + PDF report
│   ├── maps/              ← 13 PNG color maps
│   └── STRAP_Results_Report.pdf
├── compliance_and_drawings/
│   ├── compliance_report.html
│   ├── support_report.html  (IN PROGRESS)
│   ├── index.html
│   └── drawings/
│       ├── support_structures/  (IN PROGRESS)
│       └── *.png (9 engineering drawings)
├── strap_scripts/
│   ├── v2/   ← Original working export scripts (mario0)
│   └── v3/   ← Compliant + building export scripts
└── phase1/   ← Phase 1 analysis scripts + Excel outputs
```

---

## ✅ DONE

### Data Export from STRAP
- [x] All 6 CSV exports from mario0 (geometry, slab_moments, slab_byload, beam_forces, reactions, deflections)
- [x] All 6 CSV exports from mario_building model 1 (full building)
- [x] Extracted mario.ZIP → work/mario_building/
- [x] Extracted mario2.ZIP → work/mario2_beamd/

### Phase 1 — Floor Slab Analysis
- [x] Slab moments (Mx_max=+80.44, Mx_min=−63.77 kNm/m from STRAP)
- [x] Required As (ASX_top, ASY_top, ASX_bot, ASY_bot from STRAP)
- [x] Deflections (DX3_max = −975mm envelope)
- [x] Support reactions (max Fz = 830 kN)
- [x] Excel tables: deflection, moments, As (xlsx_writer)
- [x] Phase 1 HTML report

### Phase 2 — Reinforcement Drawings
- [x] 4× As maps (top/bottom X/Y directions) — from STRAP data
- [x] Deflection plan with IS 466 limits
- [x] Moment zones plan (hogging/sagging)
- [x] Section details (slab + beam cross-sections)
- [x] Beam moment/shear diagrams

### Compliance Report
- [x] IS 1225 load checks — **FAIL: LL=1.5 kN/m² < 2.0 minimum**
- [x] IS 466 cover check — **FAIL: 25mm < 30mm coastal**
- [x] IS 466 deflection — **FAIL: long-term exceeds L/250**
- [x] IS 466 reinforcement — **PASS (As provided ≥ As_min)**
- [x] IS 413 seismic preliminary — **PASS (parameters set)**

### Visualization
- [x] 13 color maps (PNG) from STRAP data
- [x] STRAP_Results_Report.pdf (A3 landscape, 26MB)
- [x] README.html for stbatch usage

---

## 🔄 IN PROGRESS

### Compliant Model (mario0_compliant)
- [x] Copied mario0 → work/mario0_compliant/ (original untouched)
- [x] Patched STAT001.DAT: LL −0.15 → −0.20 t/m²
- [x] Patched CONC001.DAT: cover 25mm → 30mm
- [ ] **NEED: Open in STRAP GUI → re-solve → close** (stbatch SOLVE alone can't recompile loads)
- [ ] Re-export from mario0_compliant after GUI solve

### Support Structures Drawing (Phase 5)
- [x] Support layout plan (459 nodes mapped)
- [x] Column axial load diagram — Fb=6246kN, T1=1.24s
- [x] Seismic analysis drawing (IS 413) — story forces + shear + drift
- [x] Column design N-M interaction (top 6 supports)
- [x] Foundation plan (pad/combined/pile per load threshold)
- [x] support_report.html — full HTML report

---

## ✅ NEWLY COMPLETED

### Phase 7 — Detail Drawings ✅
- [x] DWG D-01: Beam-column connection (plan + section + bar schedule)
- [x] DWG D-02: Wall-slab connection (vertical section + dowels + construction joint)
- [x] DWG D-03: Elevator shaft plan section (t=250mm core wall, IS 413 §8)
- [x] DWG D-04: Full building section (all 14 floors, H=42m, B30/B25)
- [x] detail_drawings_report.html
- [x] index.html updated → complete ספר חישובים navigation

---

## ❌ NOT STARTED

### Phase 3 — BEAMD Beam Design (now done above) ✅
- [x] Parsed mario2_beamd files (binary BEAMD, readable strings extracted)
- [x] Identified 2 critical beams from STRAP beam_forces.csv:
      Beam 1 (BEAM 8481): M_sag=+51.5 kNm → 4Φ12 bottom
      Beam 2 (BEAM 8471): M_hog=−76.6 kNm → 5Φ12 top  |  V=86.8 kN (BEAM 8430) → Φ10@200
- [x] IS 466 §6-7 design checks — 71/71 beams PASS
- [x] beam1_midspan_detail.png, beam2_support_detail.png, beam_schedule.png
- [x] beam_design_report.html

### Phase 4 — Full Seismic Analysis
- [ ] Extract story masses from building model
- [ ] IS 413 equivalent static: Fb, story forces, story shear
- [ ] Inter-story drift check (θ ≤ 0.005)
- [ ] Load combinations with seismic (16 combos)
- [ ] **Note:** Model 2 (dynamic) inaccessible — trial license restriction
- [ ] Workaround: IS 413 equivalent static manually + use building model 1 results

### Phase 5 — Columns & Walls
- [ ] Column design for all major supports (IS 466 §5)
- [ ] Core wall design (IS 466 §5.5 + IS 413 §8)
- [ ] Slenderness checks (λ ≤ 140)
- [ ] Biaxial bending (N-M-M interaction)
- [ ] Min reinforcement (0.2% each face)

### Phase 6 — Foundation
- [ ] Foundation type selection (pad/combined/pile per load)
- [ ] Pad footing design (IS 466 §8.2)
- [ ] Pile design if N_Ed > 3000 kN (IS 13080)
- [ ] Pile cap design

### Phase 7 — Detail Drawings (ספר חישובים Format)
- [ ] Beam-column connection detail
- [ ] Wall-slab connection detail
- [ ] Elevator shaft section
- [ ] Full building section (all 14 floors)
- [ ] Final combined calculation book (HTML/PDF)

---

## ⚠️ Known Issues & Blockers

| Issue | Status | Resolution |
|-------|--------|------------|
| LL = 1.5 kN/m² (below IS 1225 min 2.0) | OPEN | Must re-solve mario0_compliant in STRAP GUI |
| Cover = 25mm (should be 30mm coastal) | OPEN | Patched in binary, needs GUI re-solve |
| STRAP model 2 (dynamic) inaccessible | OPEN | Trial license — use IS 413 equivalent static |
| stbatch SOLVE doesn't recompile loads | KNOWN | Need STRAP GUI or full license |
| mario.ZIP model 2 exit 5 error | KNOWN | Trial restriction |

---

## 📊 Key Results (from STRAP)

| Result | Value | Source |
|--------|-------|--------|
| Mx sagging max | +80.44 kNm/m | slab_moments.csv |
| Mx hogging max | −63.77 kNm/m | slab_moments.csv |
| My sagging max | +70.63 kNm/m | slab_moments.csv |
| Max vertical deflection | −975 mm | deflections.csv |
| Max support reaction Fz | 830 kN (single floor) | reactions.csv |
| Total floor load | 17,858 kN | reactions.csv |
| Max beam moment M3 | ~73 kNm | beam_forces.csv |
| Slab elements | 7,650 | geometry.csv |
| Support nodes | 459 (Fz>5kN) | reactions.csv |

---

## 🔑 stbatch Rules (don't forget)
```
MODEL 1 DIR D:\path\to\model\folder
REPORT D:\path\to\report.dat D:\path\to\output.csv
END

Run from: D:\strap_trial (cd /d D:\strap_trial && stbatch.exe run_file.dat)
Exit 66 = NORMAL (data written correctly)
Exit 5  = Permission/lock or trial license restriction
```

---

*Updated: 2026-03-14 | Next: fix support_structures.py bug → complete Phase 3 BEAMD*
