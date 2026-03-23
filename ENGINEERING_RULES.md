# ENGINEERING_RULES.md
## Structural Rules — Claude Code Must Follow Before Drawing Anything
### Project: Aya_Strap | 14-Story RC Building | Israeli Standards
### Working directory: D:\Users\mario\Desktop\claude\Aya_Strap\

---

## 🔒 SECTION A — LOCKED MATERIAL PARAMETERS

**These values are FIXED. Do NOT recompute, re-derive, or override them under any circumstances.**
**They were set by the engineer on 2026-03-22 and take precedence over any formula.**

```
┌───────────┬─────────────┬──────────────────────────────────────────────────────────────┐
│ Parameter │    Value    │ Critical Notes                                               │
├───────────┼─────────────┼──────────────────────────────────────────────────────────────┤
│ fck       │ 30 MPa      │ CUBE strength (B30). Use DIRECTLY — NO cylinder conversion   │
│ fcd       │ 13 MPa      │ Fixed by engineer. Do NOT compute fck/γc (gives 20 — WRONG)  │
│ fctm      │ 2.3 MPa     │ Mean tensile strength — use for crack/deflection checks      │
│ fctk      │ 1.6 MPa     │ fctk,0.05 — use for As_min calculation only                 │
│ fyd/fsd   │ 435 MPa     │ Design steel yield (B400 rebar, Israeli standard)            │
│ fbd_bot   │ 2.45 MPa    │ Bond strength — BOTTOM bars                                 │
│ fbd_top   │ 1.71 MPa    │ Bond strength — TOP bars (top-cast factor applied)           │
│ Ec        │ 29,100 MPa  │ Concrete elastic modulus                                    │
│ Es        │ 200,000 MPa │ Steel elastic modulus                                       │
│ h_slab    │ 240 mm      │ Main slab thickness (Prop 3 zone)                           │
│ h_slab_b  │ 190 mm      │ Balcony/edge slab thickness (Prop 4 zone)                   │
│ cover     │ 30 mm       │ Concrete cover ALL sides — one value for entire model        │
│ d_eff     │ 160 mm      │ Effective depth — FIXED. Do NOT recompute from h - cover     │
│ As_min    │ 251 mm²/m   │ = Φ8@200 — base mesh for entire slab, both directions       │
└───────────┴─────────────┴──────────────────────────────────────────────────────────────┘
```

**What to NEVER do:**
- Do NOT compute `fcd = fck / 1.5 = 20 MPa` — that is wrong for this project
- Do NOT apply cylinder factor `fck_cyl = 0.8 × fck_cube` — cube value used directly
- Do NOT recompute `d_eff = h - cover - Phi/2` — engineer fixed it at 160 mm
- Do NOT change As_min from 251 mm²/m — it equals Phi8@200 by design

---

## 🔒 SECTION B — LOCKED BAR LAYOUT RULES

**Only these spacings and diameters are permitted. No exceptions.**

```
PERMITTED SPACINGS:    100 mm   or   200 mm   only
PERMITTED DIAMETERS:   Phi8, Phi10, Phi12, Phi14   only
BAR MIN LENGTH:        2,000 mm
BAR MAX LENGTH:        8,000 mm  (if longer: split into even segments with lap splice)
LAP SPLICE LENGTH:     600 mm
HOOK LENGTH:           150 mm single hook — ONLY at bar endpoints touching a slab
                       edge or opening boundary. NOT at intermediate lap positions.
ANCHORAGE EXTENSION:   40 x Phi beyond demand zone boundary, clamped to slab interval
```

**Extra bar selection — triggered where STRAP As > 251 mm²/m:**

```
┌─────────────────────┬───────┬─────────┬──────────────────┐
│ As demand (mm²/m)   │ Dia   │ Spacing │ As provided      │
├─────────────────────┼───────┼─────────┼──────────────────┤
│ <= 251              │ Phi8  │ 200     │ 251  mm²/m (base)│
│ 252 – 392           │ Phi10 │ 200     │ 393  mm²/m       │
│ 393 – 564           │ Phi12 │ 200     │ 565  mm²/m       │
│ 565 – 769           │ Phi14 │ 200     │ 770  mm²/m       │
│ 770 – 1,020         │ Phi10 │ 100     │ 785  mm²/m       │
│ 1,021 – 1,280       │ Phi12 │ 100     │ 1,131 mm²/m      │
│ 1,281 – 1,539       │ Phi14 │ 100     │ 1,539 mm²/m      │
└─────────────────────┴───────┴─────────┴──────────────────┘
```

**Base mesh:** Phi8@200 exists on the ENTIRE slab (both X and Y, both top and bottom faces)
as the minimum. Extra bars are ADDED on top of this base mesh wherever STRAP As > 251 mm²/m.

---

## 🔒 SECTION C — STRAP IS THE SOURCE OF TRUTH

**All numeric results (As, moments, reactions, deflections) MUST come from STRAP via stbatch.
Never replace a STRAP export with a Python-computed formula.**

```
Executable:   D:\STRAP_TRIAL\stbatch.exe
Script dir:   work/strap_scripts/   <- ALWAYS write .dat file here first
Call:         cmd.exe /c D:\STRAP_TRIAL\stbatch.exe D:\path\to\script.dat

stbatch tokens that work:
  #ERES_ASX-   ASX_bot (cm²/m)   bottom X reinforcement
  #ERES_ASY-   ASY_bot (cm²/m)   bottom Y reinforcement
  #ERES_ASX+   ASX_top (cm²/m)   top X reinforcement
  #ERES_ASY+   ASY_top (cm²/m)   top Y reinforcement
  #ERES_MX-    MX_bot  (kNm/m)   bottom X moment
  #ERES_MY-    MY_bot  (kNm/m)   bottom Y moment
  #NRES_FZ     nodal reaction Z
  #NRES_DZ     deflection Z

stbatch syntax that FAILS:
  #LOOP MEMBER   <- invalid, gives RC=66
  Inline content or temp paths <- gives RC=66 "batchfile illegal"

Exported CSVs (already generated — use these directly):
  work/new_model/exported/slab_moments.csv   ASX/ASY top+bot + moments per element
  work/new_model/exported/reactions.csv      FZ_max, FZ_min per support node
  work/new_model/exported/deflections.csv    DZ per node
  work/new_model/exported/geometry.csv       nodes + elements with PROP_NO

Before every numeric result, always state:
  1. Result type:   envelope / by-combination
  2. Display type:  element center / corner peak / node-averaged
  3. Combination:   e.g. Comb 4 = Fd max
```

---

## 🔒 SECTION D — CONFIRMED MODEL GEOMETRY FACTS

**From parsed GEOIN001.DAT. Do not contradict these.**

```
Floor plan:    X = 0.12 – 23.09 m,  Y = 0.00 – 37.74 m
               Shape: COMPLEX IRREGULAR — NOT a rectangle

Slab zones:
  Prop 3:  20 cm slab,  6,767 elements,  main slab      material B-30
  Prop 4:  19 cm slab,    883 elements,  balcony/edge   material B-30
  NOTE: BOTH zones are B-30. There is NO B-25 in this model.

Beam sections (all B-30, Mat 2):
  Prop 20:  50 cm deep x 20 cm wide
  Prop 21:  50 cm deep x 30 cm wide
  Prop 22:  55 cm deep x 30 cm wide
  Total:    107 beam members, IDs 8430–8908

Support structure (from reactions.csv, 69 clusters, grouping radius 0.6 m):
  45 isolated column groups
  24 wall segments (3+ nodes per cluster)
  Interior core walls near X ~= 8.9 m running N-S

Confirmed openings (from element coverage scan):
  Opening 1 (stairwell/elevator, smaller):
    Y ~= 11.0 – 13.6 m,  X gap ~= 8.86 – 11.05 m  (~2.2 m x 2.6 m)
  Opening 2 (larger void):
    Y ~= 16.3 – 18.0 m,  X gap ~= 8.86 – 12.80 m  (~3.9 m x 1.7 m)
  Bottom structural gap:
    Y ~= 0 – 10 m,  X gap at ~8.86 – 13.58 m
  Top coverage:
    Y > 35 m — only X = 13.58 – 22.17 m (right portion only)

Mesh warning — critical for boundary detection:
  7,650 quad elements share DIAGONAL nodes, not edge nodes.
  Standard edge-count gives 15,514 false boundary edges.
  CORRECT METHOD: shapely unary_union of all element polygons.
  This is already implemented in bar_layout.py — do not change it.

STRAP As value range confirmed (from STRAP PDF output):
  ASX_bot range: 2.51 – 7.65 cm²/m  (contour map scale 1:72, date 01/03/26)
  High As regions: X = 2–6 m (wall/beam line N-S) and column locations on right side
```

---

## RULE 0 — Golden Rule

Before placing ANY reinforcement bar, confirm:
1. Is there concrete here? (no bar in voids, openings, shafts)
2. Can this bar be physically fixed? (needs support at both ends)
3. Does this bar have somewhere to anchor? (development length into solid concrete)
4. Does STRAP show structural demand here? (As > 0 or location requires As_min)

If any answer is NO — do not place steel there.

---

## RULE 1 — No-Steel Zones

Never place bars in these zones. Identify from geometry.csv BEFORE drawing.

```
FORBIDDEN ZONES:
  Opening 1: Y~=11.0–13.6m, X~=8.86–11.05m   no elements = no steel
  Opening 2: Y~=16.3–18.0m, X~=8.86–12.80m   no elements = no steel
  Bottom gap: Y~=0–10m, X~=8.86–13.58m        structural discontinuity
  Any region with zero STRAP shell elements    void by definition
  Beam body cross-section                      beam has its own steel
  Column footprint                             column zone, not slab
  Beyond free slab edge                        no concrete = no steel

Detection method (already correct in bar_layout.py):
  shapely unary_union of element polygons from geometry.csv
  Interior rings = confirmed openings
  Do NOT use node-based edge counting (gives false positives)
```

---

## RULE 2 — Slab Strip Division (IS 466 Section 7.5)

Divide into strips BEFORE assigning steel. Never uniform steel across whole slab.

```
Column Strip  = 0.25 x L each side of column line (total = 0.5 x L)
Middle Strip  = remainder between column strips

Distribution of total As (IS 466 Table 7.1):
  Zone          Hogging (top)    Sagging (bottom)
  Column strip  67% of As_tot    55% of As_tot
  Middle strip  33% of As_tot    45% of As_tot
```

---

## RULE 3 — Top Steel vs Bottom Steel Zones

Top steel (hogging) required at:
- Over every column — min 0.25xL each side of column CL
- Over every wall support
- At slab edges with moment transfer into perimeter beams
- At re-entrant corners — extend 1.5x lbd from corner tip
- Cantilever: full length + 0.3xL back into main slab

Bottom steel (sagging) required at:
- Mid-span of every panel
- NOT in cantilever spans (no sagging moment in cantilever)

Never put bottom steel in cantilever span.
Never put top steel at mid-span of simply supported panel.

---

## RULE 4 — Anchorage Lengths (using locked fbd values)

```
Formula:  lb,rqd = (Phi/4) x (fyd / fbd)

Bottom bars (fbd = 2.45 MPa, fyd = 435 MPa):
  Phi8:   lb,rqd = 355 mm   lbd ~= 320 mm
  Phi10:  lb,rqd = 444 mm   lbd ~= 400 mm
  Phi12:  lb,rqd = 533 mm   lbd ~= 480 mm
  Phi14:  lb,rqd = 622 mm   lbd ~= 560 mm

Top bars (fbd = 1.71 MPa, fyd = 435 MPa):
  Phi8:   lb,rqd = 509 mm   lbd ~= 460 mm
  Phi10:  lb,rqd = 636 mm   lbd ~= 570 mm
  Phi12:  lb,rqd = 763 mm   lbd ~= 690 mm
  Phi14:  lb,rqd = 890 mm   lbd ~= 800 mm

In bar_layout.py: anchorage extension = 40xPhi beyond demand zone,
clamped to actual slab interval. This is already implemented correctly.

Curtailment — top bars over supports:
  Extend >= max(0.3 x L_clear,  45 x Phi) into span on each side

Curtailment — bottom bars at supports:
  Continuous: 25% of bottom bars must pass through support
  Simple:     straight bar to cover of edge + 150mm hook
```

---

## RULE 5 — Edge and Perimeter Conditions

```
Free edge (no beam, no wall):
  Top steel:    U-bar or L-bar, extends 2 x lbd inward
  Bottom steel: bar turned up at edge (U-bar, 150mm hook)
  Edge strip:   width >= max(1.5 x h_slab, 150mm) = max(360mm, 150mm) = 360mm

Edge with beam (boundary = beam FACE, not beam CL):
  Slab top bars: anchored into beam with full lbd (use top bar fbd = 1.71 MPa)
  Slab bottom bars: stop at beam face, 150mm hook
  No bar extends past the beam into the void side

Edge with wall:
  Full lbd into wall (e.g. Phi12 top bar: lbd ~= 690mm into wall)
  Dowel bars at construction joints
```

---

## RULE 6 — Re-entrant Corners

This irregular plan has many re-entrant corners — HIGH STRESS zones.

```
At every re-entrant corner of slab perimeter AND at every opening corner:
  Diagonal bars at 45° across the corner
  Minimum 2 bars, Phi >= main slab bar (min Phi8 matching base mesh)
  Length: 1.5 x lbd from corner tip in each direction
    Phi8 bottom:  1.5 x 320 = 480 mm each leg
    Phi8 top:     1.5 x 460 = 690 mm each leg
  Both top AND bottom face (this plan is restrained — both faces required)

Identify all re-entrant corners from shapely perimeter polygon vertices before drawing.
```

---

## RULE 7 — Openings — Trimmer Bars

Applies to Opening 1 (Y~=11.0–13.6m, X~=8.86–11.05m) and Opening 2 (Y~=16.3–18.0m, X~=8.86–12.80m):

```
Along all 4 sides of each opening:
  Trimmer bars: quantity >= bars interrupted by opening (match interrupted As)
  Length: extends lbd beyond each corner
  Both top and bottom face

At all 4 corners of each opening:
  Diagonal bars at 45°, same spec as Rule 6
  This is mandatory — do not omit corner diagonals

Do NOT:
  Stop bars at opening edge without full anchorage
  Draw bars running across or into the opening void
```

---

## RULE 8 — As_min, As_max, Spacing Limits

```
As_min = 251 mm²/m  (LOCKED — do not recompute)
  This is Phi8@200 and equals max(0.0013 x b x d, 0.26 x fctk/fyd x b x d)
  evaluated with d=160mm, fctk=1.6MPa, fyd=435MPa.

As_max = 0.04 x b x d = 0.04 x 1000 x 160 = 6,400 mm²/m
  Practical ceiling in this project: 1,539 mm²/m (Phi14@100)

Bar spacing limits:
  Minimum:            100 mm  (permitted minimum per bar table)
  Maximum primary:    min(3 x h_slab, 400mm) = min(720, 400) = 400 mm
  Maximum secondary:  min(3.5 x h_slab, 450mm) = min(840, 450) = 450 mm
  Only 100mm or 200mm used in this project (locked in Section B)

Base Phi8@200 check:  200mm < 400mm — OK
```

---

## RULE 9 — Concrete Cover

```
SLABS / BEAMS / COLUMNS:  cover = 30 mm  (LOCKED — engineer-confirmed)
  Do NOT use 25mm or 45mm from generic IS 466 tables.
  Engineer fixed 30mm for all above-grade elements.
  Effective depth derived from this cover: d_eff = 160 mm (LOCKED — use directly)

PILES (כלונסאות):  cover_pile = 60 mm  (IS 466/2 §31.2.2.2 — mandatory)
  Standard states explicitly: "כיסוי הזיון המינימלי בכלונס 60 מ"מ"
  This OVERRIDES the general 30mm for piles.
  Use geotechnical report value if it specifies more than 60mm.
  ds_pile = 60 + Φ_spiral + Φ_main/2  (NOT 30 + ...)
```

---

## RULE 10 — Beam-Slab Interface

```
107 beams in model (IDs 8430–8908). Sections: 50x20, 50x30, 55x30 cm.

Slab bars at beam boundary:
  Top bars:    stop at beam FACE with full lbd into beam flange
               (fbd_top = 1.71 MPa)
  Bottom bars: stop at beam FACE with 150mm hook
               do NOT extend through beam web

Beam has its own separate longitudinal steel and stirrups.
Slab steel and beam steel are DIFFERENT elements on DIFFERENT layers.

In bar_layout.py:
  Beam lines: brown dashed #8B2500, lw=2.0 (from GEOIN beam incidences)
  Bar intervals clamped to beam face (not beam CL)
  This is already correctly implemented — preserve it.
```

---

## RULE 11 — Cantilever Zones (Prop 4 Balcony — 190 mm slab)

```
Prop 4 zone = 190mm slab, 883 elements, balcony/edge zones.

TOP FACE (primary, spanning direction, perpendicular to free edge):
  Continuous from cantilever tip back into main slab
  Minimum extension into Prop 3: 1.5 x cantilever length
  No curtailment anywhere in cantilever span

BOTTOM FACE (distribution only, parallel to free edge):
  As_min = 251 mm²/m (Phi8@200) — distribution steel only
  NO primary sagging bars in cantilever span

FREE EDGE:
  U-bar or L-bar required
  Edge strip width = max(1.5 x 190, 150) = 285 mm

d_eff for Prop 4 zone: same locked 160mm applies.
```

---

## RULE 12 — Pre-Drawing Checklist (Run Before Every Drawing Session)

Show these results BEFORE generating any drawing output:

```
  [ ] 1.  Openings confirmed via shapely unary_union (not edge-count method)
          Opening 1: Y~=11.0–13.6m, X~=8.86–11.05m  confirmed?
          Opening 2: Y~=16.3–18.0m, X~=8.86–12.80m  confirmed?

  [ ] 2.  Slab boundary polygon from shapely unary_union obtained

  [ ] 3.  Prop 3 (20cm, 6767 elements) and Prop 4 (19cm, 883 elements)
          identified and separated

  [ ] 4.  All 107 beams loaded from GEOIN (IDs 8430–8908)
          Beam faces used as bar-interval clamp boundaries

  [ ] 5.  69 support clusters from reactions.csv
          45 columns + 24 wall segments confirmed

  [ ] 6.  Core walls at X~=8.9m N-S identified

  [ ] 7.  STRAP As loaded from slab_moments.csv
          Correct columns: ASX_bot / ASY_bot / ASX_top / ASY_top
          Units: cm²/m — convert x100 for mm²/m

  [ ] 8.  Cantilever zones (Prop 4) identified — top steel only in span

  [ ] 9.  Re-entrant corners identified from perimeter polygon

  [ ] 10. Opening corners identified for diagonal trimmer bars

  [ ] 11. Extra bars trigger: As > 251 mm²/m only

  [ ] 12. Bar spacings: only 100mm or 200mm

  [ ] 13. Hooks: only at endpoints touching slab edge or opening boundary

  [ ] 14. Bar lengths: 2000mm min, 8000mm max, 600mm lap
```

---

## RULE 13 — Sanity Checks After Drawing

```
  [ ] No bars inside Opening 1 or Opening 2
  [ ] No bars in bottom gap (Y~=0–10m, X~=8.86–13.58m)
  [ ] No bars beyond shapely slab boundary
  [ ] Prop 4 cantilever: no primary sagging bars in span
  [ ] Prop 4 cantilever: top bars extend >= 1.5x cantilever length into Prop 3
  [ ] All edge endpoints have 150mm hook
  [ ] No hooks at intermediate lap positions
  [ ] Column strip As >= 2x middle strip As
  [ ] No spacing other than 100mm or 200mm
  [ ] Extra bars only where STRAP As > 251 mm²/m (= 2.51 cm²/m)
  [ ] Diagonal bars at all re-entrant corners
  [ ] Diagonal trimmer bars at all 4 corners of Opening 1 and Opening 2
  [ ] Beam lines and slab bars on separate drawing layers
  [ ] DXF named layers preserved
```

---

## RULE 14 — Drawing Layer Stack (bar_layout.py)

Preserve this exactly. Do not change colours or line weights without instruction.

```
Layer 1:  Prop 3 slab fill         #E2E8F5  light blue-gray
Layer 2:  Prop 4 slab fill         #FFE8CC  light orange
Layer 3:  Slab outer perimeter     black, thick  (shapely unary_union)
Layer 4:  Opening boundaries       dark gray  (shapely interior rings)
Layer 5:  Wall lines               #333333, lw=3.5  (clusters >= 3 nodes)
Layer 6:  Beam lines               #8B2500 dashed, lw=2.0  (GEOIN beam incidences)
Layer 7:  Column markers           #003388 squares, sized by FZ_max reaction
Layer 8:  Base X bars              #AAAAEE, lw=0.35
Layer 9:  Base Y bars              #AAEEBB, lw=0.35
Layer 10: Hooks                    semi-transparent stubs at edge endpoints only
Layer 11: Extra X bars             solid, coloured by diameter
Layer 12: Extra Y bars             dashed, coloured by diameter
Layer 13: Legend + title block
```

Output after EVERY code change:
  drawings/reinf_bot_layout.png   (dpi=150)
  drawings/reinf_bot_layout.dxf   (R2010 format, named layers)

---

## Prompt to Use at Start of Every Claude Code Session

```
Read ENGINEERING_RULES.md completely before writing any code.
Run through the PRE-DRAWING CHECKLIST in Rule 12 and show me each item.
Use ONLY the locked values from Section A — do not recompute fcd, d_eff, or As_min.
Get all As values from slab_moments.csv (STRAP export) — never compute As in Python.
Flag any zone where you are unsure of the correct engineering decision and ask me.
Generate both PNG and DXF output after every change.
```

---

*ENGINEERING_RULES.md — Project: Aya_Strap*
*D:\Users\mario\Desktop\claude\Aya_Strap\*
*Parameters locked: 2026-03-22 — do not modify without explicit engineer instruction*
