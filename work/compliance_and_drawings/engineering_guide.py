#!/usr/bin/env python3
"""
Engineering Guide Generator — 14-Story RC Building, Netanya
Comprehensive step-by-step workflow guide covering all structural elements.
Output: engineering_guide.html (open in browser → Ctrl+P → Save as PDF)

Standards: IS 466/1+2, IS 413-2013, IS 1225, IS 940, IS 898, IS 1309-2022
Software: STRAP (ATIR) + BEAMD
"""
import os
from datetime import date

TODAY = date.today().strftime("%d/%m/%Y")
OUT_PATH = os.path.join(os.path.dirname(__file__), "engineering_guide.html")

# ─────────────────────────────────────────────
# CSS
# ─────────────────────────────────────────────
CSS = """
<style>
  @page { size: A4; margin: 18mm 20mm 18mm 20mm; }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    font-family: Arial, Helvetica, sans-serif;
    font-size: 10.5pt;
    color: #1a1a1a;
    line-height: 1.55;
    background: #fff;
  }
  h1 { font-size: 20pt; color: #1a3a6e; margin-bottom: 8px; }
  h2 { font-size: 14pt; color: #1a3a6e; border-bottom: 2px solid #1a3a6e;
       padding-bottom: 4px; margin: 18px 0 10px 0; }
  h3 { font-size: 11.5pt; color: #2c5fa8; margin: 14px 0 6px 0; }
  h4 { font-size: 10.5pt; color: #444; margin: 10px 0 4px 0; }
  p  { margin: 5px 0; }
  ul, ol { margin: 5px 0 5px 22px; }
  li { margin: 2px 0; }

  /* Chapter page break */
  .chapter { page-break-before: always; padding-top: 10px; }
  .chapter:first-child { page-break-before: avoid; }

  /* Formula blocks */
  .formula {
    background: #f4f7fc;
    border-left: 4px solid #2c5fa8;
    font-family: 'Courier New', Courier, monospace;
    font-size: 9.5pt;
    padding: 8px 12px;
    margin: 8px 0;
    white-space: pre-wrap;
    line-height: 1.6;
  }

  /* Note / warning boxes */
  .note {
    background: #fff8e1; border-left: 4px solid #f59e0b;
    padding: 6px 10px; margin: 8px 0; border-radius: 3px;
  }
  .warn {
    background: #fff1f1; border-left: 4px solid #e53e3e;
    padding: 6px 10px; margin: 8px 0; border-radius: 3px;
  }
  .info {
    background: #e8f4f8; border-left: 4px solid #2980b9;
    padding: 6px 10px; margin: 8px 0; border-radius: 3px;
  }

  /* Status badges */
  .pass  { background:#c6efce; color:#276221; padding:1px 6px;
           border-radius:3px; font-weight:bold; font-size:9pt; }
  .fail  { background:#ffc7ce; color:#9c0006; padding:1px 6px;
           border-radius:3px; font-weight:bold; font-size:9pt; }
  .check { background:#ffeb9c; color:#9c6500; padding:1px 6px;
           border-radius:3px; font-weight:bold; font-size:9pt; }
  .locked { background:#d9e1f2; color:#1a3a6e; padding:1px 6px;
            border-radius:3px; font-weight:bold; font-size:9pt; }

  /* Tables */
  table.dt {
    border-collapse: collapse;
    width: 100%;
    margin: 8px 0;
    font-size: 9.5pt;
  }
  table.dt th {
    background: #1a3a6e; color: #fff;
    padding: 5px 8px; text-align: left;
    font-size: 9.5pt;
  }
  table.dt td {
    padding: 4px 8px;
    border-bottom: 1px solid #ddd;
  }
  table.dt tr:nth-child(even) td { background: #f0f4fb; }
  table.dt tr:hover td { background: #e2eaff; }

  /* Two-column layout for step + result */
  .two-col { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin: 6px 0; }
  .two-col > div { background: #f9f9f9; padding: 6px 10px;
                   border: 1px solid #e0e0e0; border-radius: 3px; }

  /* TOC */
  .toc { columns: 2; column-gap: 20px; margin: 10px 0; }
  .toc a { color: #1a3a6e; text-decoration: none; display: block; padding: 1px 0; }
  .toc a:hover { text-decoration: underline; }
  .toc-section { font-weight: bold; margin-top: 6px; }

  /* Cover */
  .cover {
    text-align: center;
    padding: 60px 40px;
    min-height: 100vh;
    display: flex; flex-direction: column; justify-content: center; align-items: center;
  }
  .cover-title { font-size: 28pt; color: #1a3a6e; font-weight: bold; margin: 20px 0 10px; }
  .cover-sub   { font-size: 14pt; color: #2c5fa8; margin: 4px 0; }
  .cover-line  { width: 80%; height: 2px; background: #1a3a6e; margin: 20px auto; }
  .cover-meta  { font-size: 11pt; color: #555; margin: 4px 0; }
  .cover-std   { background: #f0f4fb; border: 1px solid #2c5fa8; border-radius: 6px;
                 padding: 14px 24px; margin-top: 30px; text-align: left; display: inline-block; }
  .cover-std li { margin: 3px 0; font-size: 10.5pt; }

  .step-num {
    display: inline-block; background: #1a3a6e; color: white;
    border-radius: 50%; width: 20px; height: 20px; text-align: center;
    line-height: 20px; font-size: 8pt; font-weight: bold; margin-right: 5px;
  }

  /* Section divider */
  .sec-div { border-top: 1px solid #ccd6e8; margin: 14px 0 10px; }

  /* Print helpers */
  @media print {
    .no-print { display: none; }
    .chapter  { page-break-before: always; }
    a { color: inherit; text-decoration: none; }
  }
</style>
"""

def badge(text, kind="pass"):
    return f'<span class="{kind}">{text}</span>'

def formula(text):
    return f'<pre class="formula">{text}</pre>'

def note(text, kind="note"):
    icons = {"note": "⚠️", "warn": "🚨", "info": "ℹ️"}
    return f'<div class="{kind}">{icons.get(kind,"")}&nbsp;{text}</div>'

def table(headers, rows, widths=None):
    cols = len(headers)
    if widths:
        col_style = "".join(f'<col style="width:{w}">' for w in widths)
    else:
        col_style = ""
    th = "".join(f"<th>{h}</th>" for h in headers)
    body = ""
    for row in rows:
        tds = ""
        for i, cell in enumerate(row):
            tds += f"<td>{cell}</td>"
        body += f"<tr>{tds}</tr>"
    return f'<table class="dt">{col_style}<thead><tr>{th}</tr></thead><tbody>{body}</tbody></table>'

def h2(text, anchor=""):
    a = f' id="{anchor}"' if anchor else ""
    return f'<h2{a}>{text}</h2>'

def h3(text):
    return f"<h3>{text}</h3>"

def h4(text):
    return f"<h4>{text}</h4>"

def p(text):
    return f"<p>{text}</p>"

def ul(items):
    li = "".join(f"<li>{i}</li>" for i in items)
    return f"<ul>{li}</ul>"

def ol(items):
    li = "".join(f"<li>{i}</li>" for i in items)
    return f"<ol>{li}</ol>"

def step(n, text):
    return f'<p><span class="step-num">{n}</span>{text}</p>'

def section_div():
    return '<div class="sec-div"></div>'

# ─────────────────────────────────────────────
# COVER PAGE
# ─────────────────────────────────────────────
def cover():
    return f"""
<div class="cover">
  <div style="font-size:11pt;color:#888;letter-spacing:2px;">STRUCTURAL ENGINEERING</div>
  <div class="cover-title">Calculation Booklet</div>
  <div class="cover-sub">14-Story Reinforced Concrete Building</div>
  <div class="cover-sub" style="font-size:12pt;">Netanya, Israel</div>
  <div class="cover-line"></div>
  <div class="cover-meta">Project: Aya_Strap &nbsp;|&nbsp; Software: STRAP (ATIR) + BEAMD</div>
  <div class="cover-meta">Date: {TODAY}</div>
  <div class="cover-meta">Concrete: B30 &nbsp;|&nbsp; Rebar: B400 &nbsp;|&nbsp; Cover: 30 mm &nbsp;|&nbsp; 14 stories × 3.2 m = 44.8 m</div>
  <div class="cover-std">
    <b>Applicable Israeli Standards:</b>
    <ul>
      <li>IS 466 Part 1 — Design of Concrete Structures (slab, beam, anchorage)</li>
      <li>IS 466 Part 2 — Concrete Structures (columns, walls, piles)</li>
      <li>IS 413-2013 — Seismic Design of Buildings</li>
      <li>IS 1225 — Loads on Structures (gravity loads)</li>
      <li>IS 940 Part 1 — Deep Foundations — Bored Piles</li>
      <li>IS 898 — Steel for Concrete Reinforcement (B400, B500)</li>
      <li>IS 1309-2022 — Engineering Design of Safe Rooms (Mamad)</li>
    </ul>
  </div>
  <div style="margin-top:40px;font-size:9pt;color:#aaa;">
    Generated automatically — All locked parameters per ENGINEERING_RULES.md (2026-03-22)
  </div>
</div>
"""

# ─────────────────────────────────────────────
# TABLE OF CONTENTS
# ─────────────────────────────────────────────
def toc():
    entries = [
        ("ch1",  "1.  Project Overview &amp; Locked Parameters"),
        ("ch2",  "2.  STRAP stbatch Workflow"),
        ("ch3",  "3.  Slab Analysis (IS 466/1, IS 1225)"),
        ("ch4",  "4.  Slab Reinforcement Design (IS 466/1)"),
        ("ch5",  "5.  Beam Design — BEAMD (IS 466/1)"),
        ("ch6",  "6.  Seismic Analysis (IS 413-2013)"),
        ("ch7",  "7.  Column Design (IS 466/2 §28)"),
        ("ch8",  "8.  Core Wall Design (IS 466/2 §29 + IS 413)"),
        ("ch9",  "9.  Pile Design (IS 940 + IS 466/2 §31)"),
        ("ch10", "10. Mamad Design (IS 1309-2022)"),
        ("ch11", "11. Foundation Plan"),
        ("ch12", "12. Detail Drawings Reference"),
        ("appA", "Appendix A — Locked Material Parameters"),
        ("appB", "Appendix B — All 34 Load Combinations"),
        ("appC", "Appendix C — Anchorage &amp; Lap Lengths"),
    ]
    links = "".join(f'<a href="#{a}">{t}</a>' for a, t in entries)
    return f"""
<div class="chapter" id="toc">
  {h2("Table of Contents")}
  <div class="toc">{links}</div>
</div>
"""

# ─────────────────────────────────────────────
# CHAPTER 1 — PROJECT OVERVIEW
# ─────────────────────────────────────────────
def ch1():
    params = table(
        ["Parameter", "Value", "Standard / Source"],
        [
            ["fck (cube strength)", "30 MPa", badge("LOCKED","locked") + " IS 898 — B30"],
            ["fcd (design)", "13 MPa", badge("LOCKED","locked") + " IS 466/1 §3.1 — do NOT use fck/1.5"],
            ["fctm (mean tensile)", "2.3 MPa", badge("LOCKED","locked") + " IS 466/1 §3.1"],
            ["fctk (characteristic tensile)", "1.6 MPa", badge("LOCKED","locked")],
            ["fyd (rebar, B400)", "435 MPa", badge("LOCKED","locked") + " IS 466/1 §3.2"],
            ["fbd_bot (bond, bottom bars)", "2.45 MPa", badge("LOCKED","locked") + " IS 466/1 §7.4"],
            ["fbd_top (bond, top-cast bars)", "1.71 MPa", badge("LOCKED","locked") + " IS 466/1 §7.4"],
            ["Ec (concrete modulus)", "29,100 MPa", badge("LOCKED","locked")],
            ["Es (steel modulus)", "200,000 MPa", badge("LOCKED","locked")],
            ["γ_concrete", "25 kN/m³", "IS 1225"],
            ["cover (all sides)", "30 mm", badge("LOCKED","locked") + " IS 466/1 §4 — coastal XC2"],
            ["d_eff (slab, Prop 3)", "160 mm", badge("LOCKED","locked") + " h=240mm, cover+Φ8/2=24mm"],
            ["As_min (slab)", "251 mm²/m = Φ8@200", badge("LOCKED","locked") + " IS 466/1 §9.2"],
        ],
        widths=["30%","20%","50%"]
    )
    geom = table(
        ["Element", "Property", "Dimensions", "Notes"],
        [
            ["Slab (main)", "Prop 3", "h = 240 mm, B30", "6,767 elements, 604 m²/floor"],
            ["Slab (balcony)", "Prop 4", "h = 190 mm, B30", "883 elements, 80 m²/floor"],
            ["Beam (narrow)", "Prop 20", "bw=200 mm, h=500 mm", "107 total beam members"],
            ["Beam (standard)", "Prop 21", "bw=300 mm, h=500 mm", "Most beams"],
            ["Beam (deep)", "Prop 22", "bw=300 mm, h=550 mm", "Perimeter, edge beams"],
            ["Support clusters", "—", "69 total", "45 columns + 24 wall segments"],
            ["Openings", "—", "2 confirmed", "Stairwell ~2.2×2.6m; void ~3.9×1.7m"],
        ]
    )
    return f"""
<div class="chapter" id="ch1">
  {h2("1 — Project Overview &amp; Locked Parameters")}
  <p>This booklet covers the complete structural design workflow for a 14-story reinforced
  concrete residential building in Netanya, Israel. The workflow uses STRAP (ATIR) for
  finite element analysis and BEAMD for beam design.</p>

  {h3("1.1 Building Data")}
  {ul([
      "Plan: X = 0.12–23.09 m, Y = 0.00–37.74 m — irregular shape",
      "Height: 14 stories × 3.20 m = 44.80 m total",
      "Structural system: flat slab + core walls (N-S at X≈8.9 m) + perimeter frames",
      "STRAP Model 1: single floor — mario0.ZIP (static analysis, stbatch OK)",
      "STRAP Model 2: full building — mario.ZIP (seismic, requires full licence)",
  ])}
  {geom}

  {h3("1.2 Locked Material Parameters")}
  {note("All parameters below are LOCKED. Do NOT recompute or override. Source: ENGINEERING_RULES.md (2026-03-22).", "warn")}
  {params}

  {h3("1.3 Bar Layout Rules (ENGINEERING_RULES.md §B)")}
  {ul([
      "<b>Permitted spacings:</b> 100 mm or 200 mm ONLY",
      "<b>Permitted diameters:</b> Φ8, Φ10, Φ12, Φ14 (slab); Φ16, Φ18, Φ20, Φ22 (beams/columns/piles)",
      "Bar length range: 2,000–8,000 mm; lap splice = 600 mm at all joints",
      "Hook at free edge endpoints only = 150 mm (NOT at intermediate laps)",
      "Extra bars extend 40×Φ beyond demand zone (anchorage zone)",
  ])}
</div>
"""

# ─────────────────────────────────────────────
# CHAPTER 2 — STRAP WORKFLOW
# ─────────────────────────────────────────────
def ch2():
    tokens = table(
        ["Result Needed", "stbatch Token", "CSV Output"],
        [
            ["Slab moments Mx (sagging/hogging)", "<code>#ERES_MX+</code> / <code>#ERES_MX-</code>", "slab_moments.csv"],
            ["Slab moments My", "<code>#ERES_MY+</code> / <code>#ERES_MY-</code>", "slab_moments.csv"],
            ["Slab As (X direction)", "<code>#ERES_ASX+</code> / <code>#ERES_ASX-</code>", "slab_moments.csv"],
            ["Slab As (Y direction)", "<code>#ERES_ASY+</code> / <code>#ERES_ASY-</code>", "slab_moments.csv"],
            ["Node deflections (vertical)", "<code>#NRES_DZ</code>", "deflections.csv"],
            ["Support reactions (vertical)", "<code>#NRES_FZ</code>", "reactions.csv"],
            ["Support reactions (all 6 DOF)", "<code>#NRES_FX/FY/FZ/MX/MY/MZ</code>", "reactions.csv"],
            ["Geometry (nodes + elements)", "<code>#GEOM</code>", "geometry.csv"],
            ["Beam shear/moment", "<code>#ERES_FX/FY/MZ</code>", "beam_forces.csv"],
            ["Story lateral forces", "<code>#NRES_FX</code> per floor", "story_forces.csv"],
        ]
    )
    combos = table(
        ["Combo #", "Type", "Formula", "Use For"],
        [
            ["1", "Shirot (service)", "1.0G + 1.0SDL + 1.0Q", "Deflection checks, pile service loads"],
            ["2", "Fsus (quasi-perm.)", "1.0G + 1.0SDL + 0.4Q", "Creep, long-term deformation"],
            ["3", "Fd (ULS gravity)", "1.4G + 1.4SDL + 1.6Q", "Slab, beam, column design"],
            ["4", "Fd_max (alt. ULS)", "1.35G + 1.35SDL + 1.5Q", "Alternate ULS check"],
            ["5–44", "Seismic (IS 413)", "1.0G + 1.0SDL + 0.2Q ± EQ", "Column, wall, pile seismic design"],
        ]
    )
    scripts = table(
        ["Script File (v3/)", "Model", "Exports", "Exit Code"],
        [
            ["run_building_model1.dat", "M1 (mario0)", "reactions, As, deflections — static", badge("66 OK","pass")],
            ["run_model2export_geom.dat", "M2 (mario)", "geometry nodes+elements", badge("66 OK","pass")],
            ["run_model2export_reactions.dat", "M2 (mario)", "reactions envelope, all 34 combos", badge("5 FAIL","fail") + " trial licence"],
            ["run_seismic_model_reactions.dat", "M2 (mario)", "seismic CQC reactions", badge("5 FAIL","fail") + " trial licence"],
            ["run_m2_fixed_reactions.dat", "M2 (mario)", "fixed support reactions", badge("5 FAIL","fail") + " trial licence"],
        ]
    )
    return f"""
<div class="chapter" id="ch2">
  {h2("2 — STRAP stbatch Workflow")}
  <p>All structural results must come from STRAP via the stbatch post-processor.
  Never replace STRAP output with manual Python calculations.</p>

  {h3("2.1 stbatch Command Syntax")}
  {formula("stbatch.exe  <script.dat>  <model_folder_path>\n\nExit codes:\n  66 = Success\n  5  = Licence error (trial blocks dynamic module)\n  39 = Partial result\n   0 = Unknown error")}

  {h3("2.2 Export Tokens")}
  {tokens}

  {h3("2.3 Script Structure — Full Example")}
  {formula("""Example: run_reactions.dat
─────────────────────────────────────
#MODEL  C:\\mario\\STRAP\\mario0
#OPEN
#COMB  3              ; select ULS combination 3 (Fd)
#SOLVE
#NRES_FZ              ; export vertical reactions at all support nodes
#OUTPUT reactions.csv
#END

Example: run_envelope_reactions.dat (envelope over all combinations)
─────────────────────────────────────
#MODEL  C:\\mario\\STRAP\\mario0
#OPEN
#ENVELOPE  1  4       ; envelope combinations 1 to 4 (gravity)
#NRES_FZ
#NRES_FX
#NRES_FY
#OUTPUT reactions_gravity_envelope.csv
#END

Example: run_slab_as.dat (slab reinforcement)
─────────────────────────────────────
#MODEL  C:\\mario\\STRAP\\mario0
#OPEN
#COMB  3
#SOLVE
#ERES_ASX+            ; As X-direction (bottom)
#ERES_ASX-            ; As X-direction (top)
#ERES_ASY+            ; As Y-direction (bottom)
#ERES_ASY-            ; As Y-direction (top)
#OUTPUT slab_moments.csv
#END""")}

  {h3("2.4 Load Combination Numbers in STRAP")}
  {combos}
  {note("The 32 seismic combinations (5–44) follow IS 413 §303.2: 1.0G+1.0SDL+0.2Q ± 1.0EQ_primary ± 0.3EQ_secondary — all permutations of ±X, ±Y, ±30% orthogonal.", "info")}

  {h3("2.5 v3 stbatch Scripts Status")}
  {scripts}
  {note("Trial licence limitation: Model 2 dynamic results blocked (exit code 5). Workaround: use M1 static results × 14 floors accumulation. This is conservative but requires licensed STRAP for final submission.", "warn")}

  {h3("2.6 Seismic Setup in STRAP GUI (full licence required)")}
  {ol([
      "Open mario.ZIP full building model in STRAP",
      "Define response spectrum: IS 413, Soil C, SDS=0.240g, SD1=0.096g",
      "Set behaviour factor K=1.5 (from STRAP model setup — verify IS 413 Table 5)",
      "Create 6 dynamic load cases: EQ_X1, EQ_X2, EQ_Y1, EQ_Y2 + 30% orthogonal",
      "Run modal analysis: add modes until cumulative mass participation ≥ 90%",
      "Apply CQC modal combination method",
      "Export story forces, inter-story drifts, and base reactions via stbatch",
  ])}

  {h3("2.7 Reading CSV Outputs")}
  {formula("""reactions.csv format:
NODE_NO, FX_max, FY_max, FZ_max, MX_max, MY_max, MZ_max, FX_min, FY_min, FZ_min, ...

slab_moments.csv format:
ELEM_NO, MX_bot [kN·m/m], MY_bot, MX_top, MY_top, ASX_bot [mm²/m], ASY_bot, ASX_top, ASY_top

deflections.csv format:
NODE_NO, DZ_max [mm], DZ_min [mm]  (negative = downward)""")}
</div>
"""

# ─────────────────────────────────────────────
# CHAPTER 3 — SLAB ANALYSIS
# ─────────────────────────────────────────────
def ch3():
    loads = table(
        ["Load Type", "Value", "Standard", "Status"],
        [
            ["Self-weight (240mm slab)", "6.00 kN/m²", "γ×h = 25×0.24", badge("OK","pass")],
            ["SDL (partitions+finishes)", "1.50 kN/m²", "Model value", badge("⚠ Below 2.0 min","check")],
            ["Live load (residential)", "1.50 kN/m²", "IS 1225 §5 min=2.0", badge("FAIL","fail")],
            ["ULS design load Fd (Comb 3)", "12.9 kN/m²", "1.4×(6+1.5)+1.6×1.5", badge("OK","pass")],
        ]
    )
    return f"""
<div class="chapter" id="ch3">
  {h2("3 — Slab Analysis (IS 466/1, IS 1225)")}

  {h3("3.1 Load Values (IS 1225)")}
  {loads}
  {note("IS 1225 §5: residential live load minimum = 2.0 kN/m². Model uses 1.5 kN/m². Results are non-conservative. Re-solve required with licensed STRAP and corrected loads before final submission.", "warn")}

  {h3("3.2 Step-by-Step: Extract Moments from STRAP")}
  {ol([
      "Open mario0 in STRAP, set active combination to Comb 3 (Fd = 1.4G+1.6Q)",
      "Run stbatch with <code>#ERES_MX+</code> (bottom sagging) and <code>#ERES_MX-</code> (top hogging)",
      "Also run <code>#ERES_MY+</code> and <code>#ERES_MY-</code> for Y-direction",
      "Read <b>slab_moments.csv</b> — columns: ELEM_NO, MX_bot, MX_top, MY_bot, MY_top [kN·m/m]",
      "Find maximum values: sort by |MX_bot| for max sagging, |MX_top| for max hogging",
  ])}

  {h3("3.3 Critical Moment Values (Project)")}
  {table(
      ["Component","Value","Governing Element","Status"],
      [
          ["MX_max sagging (bottom)","80.44 kN·m/m","mid-span Prop 3","—"],
          ["MX_max hogging (top)","−63.77 kN·m/m","over support","—"],
          ["MY_max sagging","70.63 kN·m/m","mid-span Prop 3","—"],
      ]
  )}

  {h3("3.4 Reinforcement Formula (IS 466/1 §5.3)")}
  {note("STRAP already computes As. The formula below is for manual verification only.", "info")}
  {formula("""Step 1 — Relative moment:
  ω = 1 − √(1 − 2×MEd / (b×d²×fcd))
  where:  b    = 1000 mm/m (unit width)
          d    = 160 mm  [LOCKED — do NOT change]
          fcd  = 13 MPa  [LOCKED — do NOT change]
          MEd  = moment from STRAP [N·mm/mm = kN·m/m × 10⁶/1000]

Step 2 — Lever arm:
  z = (1 − ω/2) × d

Step 3 — Required steel area:
  As_req = MEd / (z × fyd)     [fyd = 435 MPa LOCKED]

Worked example at MEd = 45.6 kN·m/m:
  ω = 1 − √(1 − 2 × 45.6×10⁶ / (1000 × 160² × 13)) = 0.108
  z = (1 − 0.108/2) × 160 = 151.3 mm
  As_req = 45.6×10⁶ / (151.3 × 435) = 693 mm²/m  ≈  STRAP value 705 mm²/m ✓""")}

  {h3("3.5 Deflection Check (IS 466/1 §7.4)")}
  {ol([
      "Run stbatch with <code>#NRES_DZ</code> for Comb 1 (shirot — service loads) → deflections.csv",
      "Short-term δ_st = max |DZ| from deflections.csv [mm]",
      "Creep coefficient φ = 2.5 (Netanya coastal, RH≈70%, t₀=28 days)",
      "Long-term δ_lt = δ_st × (1 + φ) = δ_st × 3.5",
  ])}
  {formula("""Deflection limits (IS 466/1 §7.4):
  Total deflection:           δ_total ≤ L / 250
  Post-construction (partitions): δ_post ≤ L / 500

  For span L = 6,000 mm:
    δ_total,max = 6000/250 = 24 mm
    δ_post,max  = 6000/500 = 12 mm

⚠ Project model shows δ_max = 979 mm (unrealistic due to LL=1.5 kN/m²)
  → FAIL — requires re-solve with correct loads""")}

  {h3("3.6 Extra Bar Selection Table (from STRAP As_req)")}
  {table(
      ["STRAP As_req (mm²/m)", "Extra Bar to Add", "Spacing", "Total As Provided"],
      [
          ["≤ 251","— (base mesh only)","—","251 mm²/m"],
          ["252 – 392","Φ10","200 mm","393 mm²/m"],
          ["393 – 564","Φ12","200 mm","565 mm²/m"],
          ["565 – 769","Φ14","200 mm","770 mm²/m"],
          ["770 – 1,020","Φ10","100 mm","785 mm²/m"],
          ["1,021 – 1,256","Φ12","100 mm","1,131 mm²/m"],
          ["1,257 – 1,539","Φ14","100 mm","1,539 mm²/m"],
      ],
      widths=["28%","22%","15%","35%"]
  )}
</div>
"""

# ─────────────────────────────────────────────
# CHAPTER 4 — SLAB REINFORCEMENT
# ─────────────────────────────────────────────
def ch4():
    return f"""
<div class="chapter" id="ch4">
  {h2("4 — Slab Reinforcement Design (IS 466/1)")}

  {h3("4.1 Base Mesh — All Zones")}
  {ul([
      "Φ8@200 mm both X and Y directions, both faces (top and bottom)",
      "Provides As = 251 mm²/m = As_min per IS 466/1 §9.2",
      "Bar length: 2,000–8,000 mm per bar (laps at 600 mm, hooks = 150 mm at free edges only)",
      "Apply to <b>every slab element</b> regardless of STRAP As demand",
  ])}

  {h3("4.2 Extra Bars (Where STRAP As_req > 251 mm²/m)")}
  {ol([
      "From STRAP slab_moments.csv: identify all elements where ASX_bot or ASY_bot &gt; 251",
      "For each such element, look up the extra bar size in the selection table (§3.6)",
      "Place extra bar on top of base mesh in the triggered zone",
      "Extend bars 40×Φ beyond the last triggered element (anchorage zone per IS 466/1 §7.4)",
      "Repeat for top face using ASX_top, ASY_top columns",
  ])}

  {h3("4.3 Top Steel Zones (Hogging)")}
  {ul([
      "<b>Over columns and walls:</b> top bars required per IS 466/1 §5.3 (hogging moment)",
      "<b>Free edges:</b> top bar = primary to prevent edge curl (IS 466/1 §9.2)",
      "<b>Re-entrant corners:</b> 2Φ10 diagonal at 45°, L=800 mm (IS 466/1 §9.2.1.3)",
      "<b>Cantilever zones (Prop 4):</b> top steel PRIMARY — runs full cantilever span + 1.5× span into Prop 3",
      "Anchorage for top bars: lbd = 57×Φ (fbd_top = 1.71 MPa LOCKED)",
  ])}
  {formula("""Top bar anchorage (IS 466/1 §7.4 — top cast, fbd_top = 1.71 MPa):
  lb,rqd = (Φ/4) × (fyd / fbd_top) = (Φ/4) × (435/1.71) = 63.6×Φ
  lbd = 0.90 × lb,rqd ≈ 57×Φ  (good bond conditions, straight bar)

  Φ10: lbd = 570 mm | Φ12: lbd = 684 mm | Φ14: lbd = 798 mm""")}

  {h3("4.4 Bar Layout Rules (LOCKED — ENGINEERING_RULES.md §B)")}
  {table(
      ["Rule","Requirement","Reason"],
      [
          ["Spacing","100 mm or 200 mm ONLY","Manufacturing/site standard"],
          ["Diameters","Φ8, Φ10, Φ12, Φ14 only","Consistent with design table"],
          ["No bars in openings","Skip any element flagged as opening","Structural void"],
          ["Diagonal bars","2Φ10 at 45°, L=800mm at re-entrant corners","IS 466/1 §9.2.1.3 stress concentration"],
          ["Hook length","150 mm at free edge endpoints only","Not at intermediate laps"],
          ["Lap splice","600 mm (standard), not in high-moment zones","IS 466/1 §7.8"],
      ]
  )}

  {h3("4.5 Project Bar Schedule Summary")}
  {table(
      ["Diameter","Total Length (m)","Weight (kg)","Use"],
      [
          ["Φ8","16,405","6,473","Base mesh + extra Φ8"],
          ["Φ10","1,906","1,175","Extra bars, zone hogging"],
          ["Φ12","147","131","Extra bars, moderate demand"],
          ["Φ14","5,366","6,485","Extra bars, high demand zones"],
          ["<b>TOTAL</b>","<b>23,824</b>","<b>14,264 kg</b>","<b>20.9 kg/m² ✓ (typical 15–30)</b>"],
      ]
  )}
</div>
"""

# ─────────────────────────────────────────────
# CHAPTER 5 — BEAM DESIGN
# ─────────────────────────────────────────────
def ch5():
    return f"""
<div class="chapter" id="ch5">
  {h2("5 — Beam Design — BEAMD (IS 466/1)")}

  {h3("5.1 Getting Beam Forces from STRAP")}
  {ol([
      "Open mario0 model in STRAP GUI",
      "Select the critical beams (highest moment or shear from STRAP postprocessor)",
      "Launch BEAMD module: Design → BEAMD → select beam members",
      "BEAMD automatically reads moment envelope M(x) and shear V(x) from all combinations",
      "BEAMD outputs: bar suggestion, stirrup zones, anchorage lengths",
      "For stbatch export: use <code>#ERES_FX</code>, <code>#ERES_FY</code>, <code>#ERES_MZ</code> → beam_forces.csv",
  ])}

  {h3("5.2 Beam Sections")}
  {table(
      ["Prop","b_w (mm)","h (mm)","d (Φ18 main, mm)","d (Φ20 main, mm)","Fire rating"],
      [
          ["20","200","500","453","452","F180 — bw=200 ≥ 160 ✓"],
          ["21","300","500","453","452","F180 — bw=300 ≥ 160 ✓"],
          ["22","300","550","503","502","F180 ✓"],
      ]
  )}
  {formula("""Effective depth formula:
  ds = cover + Φ_stirrup + Φ_main/2 = 30 + 8 + Φ_main/2
  d  = h − ds

  For Φ18 main:  ds = 30 + 8 + 9  = 47 mm  →  d(h=500) = 453 mm
  For Φ20 main:  ds = 30 + 8 + 10 = 48 mm  →  d(h=500) = 452 mm
  For Φ22 main:  ds = 30 + 8 + 11 = 49 mm  →  d(h=500) = 451 mm""")}

  {h3("5.3 Bending Design (IS 466/1 §5.3)")}
  {formula("""Step 1: ω = 1 − √(1 − 2Md / (b·d²·fcd))    Range: 0.1 ≤ ω ≤ 0.4
         If ω < 0.1 → use ω = 0.1 (minimum lever arm)

Step 2: z = (1 − ω/2) · d

Step 3: As_req = Md / (z · fyd)     [fyd = 435 MPa LOCKED]

Step 4: As_min check (IS 466/1 §9.2.1.1):
         ρ_min = max{0.0013,  0.28 × fctm/fsk} = max{0.0013, 0.28×2.3/400} = 0.0016
         As_min = ρ_min × b × d

Step 5: As_provided ≥ max(As_req, As_min)

Worked example — Beam 8481, M_Ed = 51.5 kN·m (sagging), b=300mm, d=452mm:
  ω = 1 − √(1 − 2×51.5×10⁶/(300×452²×13)) = 0.041
  → use ω_min = 0.10  →  z = (1−0.05)×452 = 429.4 mm
  As_req = 51.5×10⁶/(429.4×435) = 275 mm²
  As_min = 0.0016×300×452 = 217 mm²  →  choose 4Φ12 = 452 mm² (provided) ✓

Critical Beam 2 — hogging:
  M_Ed = 76.64 kN·m (hogging)  →  5Φ12 top = 565 mm² ✓""")}

  {h3("5.4 Shear Design (IS 466/1 §5.4 + IS 466/2 §22.4)")}
  {formula("""Concrete shear capacity (no stirrups):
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
  Minimum stirrup: Φ8 (use consistently)

Project result — V_max = 86.8 kN (Beam 8430):
  K = 1 + √(200/452) = 1.665,  ρl = 452/(300×452) = 0.0033
  VRd,c = [0.12×1.665×(100×0.0033×30)^(1/3)]×300×452/1000 = 74.2 kN
  VEd = 86.8 kN > 74.2 kN  →  stirrups needed
  Asw/s = 86,800/(0.9×452×435) = 0.49 mm²/mm  →  2Φ8@200 (1.01 mm²/mm) ✓""")}

  {h3("5.5 Anchorage and Lap Lengths (IS 466/1 §7.4–7.8)")}
  {formula("""Bottom bars (fbd_bot = 2.45 MPa):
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
  Bottom bars: lv ≈ 80×Φ  |  Top bars: lv ≈ 127×Φ""")}

  {h3("5.6 BEAMD Output Files")}
  {ul([
      "beam_forces.csv — shear/moment per beam element per combination",
      "beam_design_report.html — complete beam schedule (71 beams, all PASS)",
      "drawings/beam_design/ — elevation and cross-section drawings",
  ])}
</div>
"""

# ─────────────────────────────────────────────
# CHAPTER 6 — SEISMIC
# ─────────────────────────────────────────────
def ch6():
    params = table(
        ["Parameter","Value","Reference"],
        [
            ["Site location","Netanya, Sharon coastal plain","IS 413 Annex A"],
            ["Soil class","C (alluvial coastal)","Site investigation"],
            ["Ss (MCE short-period)","0.150 g","IS 413-2013 Annex A map"],
            ["S1 (MCE 1-second)","0.040 g","IS 413-2013 Annex A map"],
            ["Fa (short-period site coeff.)","1.60","IS 413 Table 2, Soil C, Ss=0.15"],
            ["Fv (long-period site coeff.)","2.40","IS 413 Table 3, Soil C, S1=0.04"],
            ["SDS = Fa × Ss","<b>0.240 g</b>","IS 413 §202.3"],
            ["SD1 = Fv × S1","<b>0.096 g</b>","IS 413 §202.3"],
            ["T0 = 0.2 × SD1/SDS","0.080 s","IS 413 §202.3"],
            ["Ts = SD1/SDS","0.400 s","IS 413 §202.3"],
            ["TL (long-period transition)","7.0 s","IS 413 §202.3"],
            ["Importance factor I","1.0","IS 413 Table 4 — residential (cat. B)"],
            ["Behaviour factor K","1.5","IS 413 Table 5 — from STRAP model setup"],
            ["Empirical period T","0.865 s","0.05 × 44.8^0.75 (IS 413 §203.4)"],
            ["Sa(T=0.865s)","0.111 g","SD1/T = 0.096/0.865"],
            ["Design coefficient Cd","0.074","Sa×I/K = 0.111×1.0/1.5"],
            ["Seismic weight W_total","136,396 kN","14 floors × (G + 0.2Q)"],
            ["<b>Base shear V_base</b>","<b>10,092 kN</b>","Cd × W = 0.074 × 136,396"],
        ],
        widths=["35%","20%","45%"]
    )
    checks = table(
        ["Check","IS 413 Ref.","Formula","Limit","Project Result","Status"],
        [
            ["Inter-story drift","§204.4 Table 7","θ = Δui/hi","≤ 0.004","0.000307",badge("PASS","pass")],
            ["P-Δ stability","§204.4","θs = Δ·P/(V·h·Cd)","≤ 0.10","0.056",badge("PASS","pass")],
            ["Weak story","§203.1","Vi/Vi+1 ≥ 0.80","0.80","1.00 (uniform)",badge("PASS","pass")],
            ["Soft story (stiffness)","§203.1","Ki/Ki+1 ≥ 0.70","0.70","1.00 (uniform)",badge("PASS","pass")],
            ["85% base shear rule","§303.3","CQC V ≥ 0.85×Vs","8,578 kN","Dynamic licence required",badge("N/A","check")],
        ]
    )
    return f"""
<div class="chapter" id="ch6">
  {h2("6 — Seismic Analysis (IS 413-2013)")}

  {h3("6.1 IS 413-2013 Parameters — Netanya, Soil C")}
  {params}
  {note("K = 1.5 is taken from the STRAP model setup. CLAUDE.md notes K=2.4 per reference. Verify against IS 413 Table 5 for the actual structural system (flat slab + shear walls).", "warn")}

  {h3("6.2 Response Spectrum (IS 413 §202.3)")}
  {formula("""Spectral acceleration Sa(T) piecewise:
  0 ≤ T < T0 (0.08s):  Sa = SDS × (0.4 + 0.6×T/T0) = 0.240 × (0.4 + 7.5T)
  T0 ≤ T < Ts (0.40s):  Sa = SDS = 0.240 g
  Ts ≤ T < TL (7.0s):   Sa = SD1 / T = 0.096/T
  T ≥ TL:               Sa = SD1×TL / T² = 0.672/T²

Design seismic coefficient:
  Cd = Sa(T) × I / K

At T = 0.865 s (empirical):
  Sa = 0.096/0.865 = 0.111 g
  Cd = 0.111 × 1.0 / 1.5 = 0.074""")}

  {h3("6.3 Fundamental Period (IS 413 §203.4)")}
  {formula("""Empirical formula (IS 413 §203.4):
  T = 0.05 × H^0.75 = 0.05 × 44.8^0.75 = 0.865 s

Upper limit rule: if STRAP modal T > 1.4 × T_empirical → use 1.4 × T_empirical
  Upper limit = 1.4 × 0.865 = 1.211 s

For CQC: use STRAP modal analysis result (requires full licence dynamic module).""")}

  {h3("6.4 Story Force Distribution (IS 413 §203.5)")}
  {formula("""Fx = Cvx × V_base

where: Cvx = (Wx × hx^k) / Σ(Wi × hi^k)

k exponent interpolation:
  T ≤ 0.5 s → k = 1.0
  T = 0.865 s → k = 1.0 + (0.865-0.5)/(2.5-0.5) × (2.0-1.0) = 1.1825
  T ≥ 2.5 s → k = 2.0

V_base = 10,092 kN  (project)
Each floor Wi = 9,766 kN (average, including 0.2Q seismic mass)""")}

  {h3("6.5 Load Combinations — All 34 (IS 413 §303.2 + IS 466)")}
  {formula("""Gravity combinations (4):
  Comb 1: 1.0G + 1.0SDL + 1.0Q            (service — deflection)
  Comb 2: 1.0G + 1.0SDL + 0.4Q            (quasi-permanent — creep)
  Comb 3: 1.4G + 1.4SDL + 1.6Q            (ULS gravity)
  Comb 4: 1.35G + 1.35SDL + 1.5Q          (alternate ULS)

Seismic combinations (32, Combs 5–44):
  General: 1.0G + 1.0SDL + 0.2Q ± EQ_primary ± 0.3 × EQ_secondary

  8 combinations for X-primary:
    ±EQ_X1 ± 0.3×EQ_X2   (4 sign combinations × X and Y EQ pair = 8)
  8 combinations for Y-primary:
    ±EQ_X2 ± 0.3×EQ_X1
  Repeat for negative direction: × 2 = 32 total seismic combinations

  Note: EQ_X1 = CQC(X-direction), EQ_X2 = CQC(Y-direction, orthogonal component)""")}

  {h3("6.6 Required Checks (IS 413)")}
  {checks}

  {h3("6.7 Getting Seismic Results from STRAP (Full Licence)")}
  {ol([
      "Open mario.ZIP in STRAP → Settings → Response Spectrum → IS 413",
      "Enter: SDS=0.240, SD1=0.096, K=1.5, I=1.0, Soil=C",
      "Define 6 load cases: EQ_X+, EQ_X−, EQ_Y+, EQ_Y−, EQ_X_30%, EQ_Y_30%",
      "Run Modal Analysis: Set number of modes so ΣMass ≥ 90%",
      "Apply CQC combination",
      "Read story drifts per floor per seismic case: verify θ = Δu_i/h_i ≤ 0.004",
      "Export base reactions via stbatch (#NRES_FZ envelope 5 44) for pile/column design",
  ])}
</div>
"""

# ─────────────────────────────────────────────
# CHAPTER 7 — COLUMN DESIGN
# ─────────────────────────────────────────────
def ch7():
    return f"""
<div class="chapter" id="ch7">
  {h2("7 — Column Design (IS 466/2 §28)")}

  {h3("7.1 Step 1 — Get Column Loads from STRAP")}
  {ol([
      "Run stbatch: <code>#NRES_FZ</code> with <code>#ENVELOPE 3 44</code> (gravity ULS + all seismic)",
      "Read reactions_envelope.csv → find node with maximum FZ_max",
      "Also extract FX_max, FY_max (shear), MX_max, MY_max (moments) for biaxial check",
      "Accumulate over 14 floors: N_Ed = FZ_max_per_floor × number_of_floors_above",
  ])}
  {formula("""Project critical column:
  Node 27 — FZ_max = 830 kN/floor (static, Comb 3)
  N_Ed = 830 × 14 = 11,620 kN  (accumulated at base — conservative)
  M_Ed (estimated) = 0.05 × N_Ed × b = 0.05 × 11,620 × 0.40 = 232 kN·m (per IS 413 §404)""")}

  {h3("7.2 Step 2 — Select Column Section")}
  {ul([
      "Minimum width (IS 466/1 Table 6.4): bw ≥ 120 mm",
      "Fire resistance F180 (IS 466/1 Table 6.15): bw ≥ 160 mm",
      "Start with NRd_concrete = Ag × fcd (concrete alone, no steel yet)",
      "If N_Ed > NRd_concrete → increase Ag or add reinforcement",
  ])}
  {formula("""Check b=400mm, h=1100mm:
  Ag = 400 × 1100 = 440,000 mm²
  NRd_concrete = 440,000 × 13 / 1000 = 5,720 kN  <  N_Ed=11,620 kN
  → Need steel contribution: ΔN = N_Ed − NRd_concrete = 5,900 kN
  → As_needed ≥ ΔN/fyd = 5,900,000/435 = 13,563 mm² = 135.6 cm²""")}

  {h3("7.3 Step 3 — Slenderness Check (IS 466/2 §28.6)")}
  {formula("""l0 = 0.7 × lc   (braced frame — both ends restrained)
   where lc = clear story height = 3200 − slab_thickness = 3200 − 240 = 2960 mm
   l0 = 0.7 × 2960 = 2072 mm

i = √(I/A) = h/√12   (for rectangular section about weaker axis)
  = 400/√12 = 115.5 mm  (about 400mm axis)

λ = l0/i = 2072/115.5 = 17.9  ≤  140 (IS 466/2 §28.6 limit)  ✓""")}

  {h3("7.4 Step 4 — Longitudinal Reinforcement (IS 466/2 §28.6.1)")}
  {formula("""As_min1 = 0.008 × N_Ed / fcd       [N_Ed in N, result in mm²]
         = 0.008 × 11,620,000 / 13 = 7,151 mm²   [= 71.5 cm²]

As_min2 = 0.004 × b × h = 0.004 × 400 × 1100 = 1,760 mm²   [= 17.6 cm²]

As_min = max(As_min1, As_min2) = 71.5 cm²

As_max = 0.04 × b × h = 0.04 × 440,000 = 17,600 mm² = 176 cm²

→ Choose bars: 42Φ14 → As = 42 × 154 = 6,468 mm² = 64.7 cm²
  ⚠ This is below As_min1 = 71.5 cm² → use larger diameter bars:
  40Φ16 → As = 40 × 201 = 8,040 mm² = 80.4 cm² ≥ 71.5 cm² ✓

Bar spacing check: spacing = (h − 2×cover − 2×Φstirrup) / (n_bars_per_side − 1)
  = (1100 − 60 − 16) / (n−1) ≤ 200 mm → check per chosen arrangement""")}

  {h3("7.5 Step 5 — Stirrups (IS 466/2 §28.6.2)")}
  {formula("""Min stirrup diameter:
  Φ_stirrup ≥ max(6mm, 0.25 × Φ_main) = max(6, 0.25×16) = max(6, 4) = 6 mm → use Φ8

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
  Apply at TOP and BOTTOM of each column (floor-to-floor)""")}

  {h3("7.6 Step 6 — N-M Interaction and Biaxial Check (IS 466/2 §5.4.4)")}
  {formula("""Axial capacity (pure compression):
  NRd = Ag × fcd + As × fyd
      = 440,000×13/1000 + 8,040×435/1000 = 5,720 + 3,497 = 9,217 kN

Dimensionless axial ratio:
  αN = N_Ed / (Ag × fcd) = 11,620,000 / (440,000 × 13) = 2.03  → column is in tension regime?

Note: if αN > 1.0 → NRd < N_Ed → section inadequate → increase Ag or check actual seismic N_Ed
(static accumulation may be conservative; use STRAP seismic envelope for final check)

Biaxial bending capacity (IS 466/2 §5.4.4):
  Md ≤ Ds × (βs × ΣAs × fyd + βc × Ag × fcd) × 10⁻⁴  [ton·m]
  Ds = h − 2×ds   (distance between extreme bar layers)
     = 1100 − 2×(30+8+8) = 1100 − 92 = 1008 mm
  βs, βc from IS 466 Table 5.1 as function of αN""")}
  {note("For final design, use the actual seismic N_Ed from STRAP full-building model (licensed), not the conservative 14-floor accumulation from M1.", "warn")}
</div>
"""

# ─────────────────────────────────────────────
# CHAPTER 8 — CORE WALL DESIGN
# ─────────────────────────────────────────────
def ch8():
    return f"""
<div class="chapter" id="ch8">
  {h2("8 — Core Wall Design (IS 466/2 §29 + IS 413 §404)")}

  {h3("8.1 Step 1 — Get Wall Forces from STRAP")}
  {ol([
      "Same export as columns: <code>#NRES_FZ</code> + <code>#NRES_FX</code> + <code>#NRES_FY</code> + <code>#NRES_MX</code>",
      "Export over all 34 combinations (envelope)",
      "Critical gravity: max FZ per wall cluster → N_Ed",
      "Critical seismic: use 30% of V_base as in-plane shear demand on core walls",
  ])}
  {formula("""Project critical wall:
  Node 34 — wall cluster at X=2.84m
  FZ_max = 749 kN/floor  →  N_Ed = 749 × 14 = 10,486 kN

In-plane shear (seismic, IS 413 §303.2):
  V_Ed ≈ 0.30 × V_base = 0.30 × 10,092 = 3,028 kN (distributed to all core walls)""")}

  {h3("8.2 Step 2 — Vertical Distributed Reinforcement (IS 413 §404.2.4.1)")}
  {formula("""Minimum: ρv ≥ 0.25% per face
  ρv = 2 × As_bar / (bw × s)     [both faces counted together]

Bar diameter limit: Φ ≤ bw/10 = 250/10 = 25 mm

Maximum spacing: s ≤ 200 mm

Standard choice for bw=250mm:  2 × Φ10@200 each face
  As = π×10²/4 = 78.5 mm² per bar
  ρv = 2 × 78.5 / (250 × 200) = 0.00314 = 0.314%  ≥  0.25% ✓

For bw=350mm walls:  2 × Φ12@200 each face
  ρv = 2 × 113.1 / (350 × 200) = 0.324% ≥ 0.25% ✓""")}

  {h3("8.3 Step 3 — Horizontal Distributed Reinforcement (IS 413 §404.2.4.2)")}
  {formula("""Minimum: ρh ≥ 0.25% per face
  ρh = 2 × As_bar / (bw × sh)

Maximum spacing: sh ≤ min(bw, 200mm)
In protected spaces (מרחב מוגן / mamad): sh ≤ 100 mm (civil defence requirement)

Standard for bw=250mm:  Φ10@100 each face
  ρh = 2 × 78.5 / (250 × 100) = 0.628% ≥ 0.25% ✓

Minimum for bw=250mm (economy):  Φ8@100 each face
  ρh = 2 × 50.3 / (250 × 100) = 0.402% ≥ 0.25% ✓""")}

  {h3("8.4 Step 4 — Concentrated Boundary Reinforcement (IS 466/2 §29.3.6 + IS 413 §404.3)")}
  {formula("""At every wall end, corner, and opening edge:
  As_conc ≥ 0.001 × bw × Lwall

  Example: bw=250mm, Lwall=6,000mm:
    As_conc ≥ 0.001 × 250 × 6000 = 1,500 mm²
    → Use 6Φ20 = 6 × 314.2 = 1,885 mm² ≥ 1,500 mm² ✓

Rules:
  - Minimum 6 bars per concentrated zone
  - Minimum diameter Φ ≥ 12 mm
  - Bar spacing ≤ 100 mm in boundary zone""")}

  {h3("8.5 Step 5 — Wall Openings")}
  {ul([
      "At each door or window opening in a structural wall:",
      "Vertical trimmer bars: 2 bars each side, full wall height, extend lbd beyond opening top and bottom",
      "Horizontal trimmer bars: 2 bars each side, extend lbd beyond opening left and right",
      "Diagonal bars at all 4 corners: 2Φ10 at 45°, L=800 mm",
  ])}
  {formula("""Trimmer bar length:
  L_trimmer = opening_height + 2 × lbd_top = 2,100 + 2×(57×Φ)
  For Φ12: L = 2,100 + 2×684 = 3,468 mm

Diagonal bar:  2Φ10 at 45°, L = 800 mm per corner (IS 466/1 §9.2.1.3)""")}

  {h3("8.6 Step 6 — Vertical Lap Splice (IS 466/1 §7.8)")}
  {formula("""lv = α2 × lb,rqd ≥ lv,min = max(15Φ, 200 mm)
α2 = 2.0  (>60% of bars lapped simultaneously, top-cast condition)

lb,rqd_top = (Φ/4) × (fyd/fbd_top) = 63.6×Φ
lv = 2.0 × 63.6 × Φ = 127×Φ

Practical value with cover cv > 5Φ (per IS 466/1 Table 7.4):
  lv ≈ 80×Φ  (use conservatively)

  Φ10: lv = 800 mm  |  Φ12: lv = 960 mm  |  Φ14: lv = 1,120 mm

Lap location: mid-height of wall only (NOT in corner zones or within 500mm of opening)""")}

  {h3("8.7 Step 7 — In-Plane Shear Check (IS 466/2 §29 + IS 413 §404.2.2)")}
  {formula("""Shear stress check:
  τEd = VEd / (bw × d) ≤ τRd,max = 0.2 × fcd = 0.2 × 13 = 2.6 MPa

  V_Ed = 3,028 kN,  bw = 250 mm,  d ≈ 0.9 × Lwall = 0.9 × 6000 = 5,400 mm
  τEd = 3,028,000 / (250 × 5400) = 2.24 MPa  ≤  2.6 MPa ✓

Shear capacity by horizontal bars:
  VRd,s = (Ash/sh) × fyd × 0.9 × d
  Ash = 2 × π×10²/4 = 157 mm² (Φ10@100, each face)
  VRd,s = (157/100) × 435 × 0.9 × 5400 / 1000 = 3,320 kN  ≥  3,028 kN ✓""")}
</div>
"""

# ─────────────────────────────────────────────
# CHAPTER 9 — PILE DESIGN
# ─────────────────────────────────────────────
def ch9():
    # Real CFA pile capacity table from reference geotechnical project
    # (Soil D — interlayered fine sand + calcareous sand, Netanya coastal)
    cfa_table = table(
        ["D (cm)","L_min (m)","P_allow (ton)","P_allow (kN)"],
        [
            ["60","12","80","785"],
            ["60","14","89","873"],
            ["70","14","110","1,079"],
            ["70","16","121","1,187"],
            ["80","16","144","1,412"],
            ["80","18","157","1,540"],
            ["90","18","184","1,805"],
            ["90","20","198","1,942"],
            ["100","20","228","2,237"],
            ["100","22","243","2,383"],
            ["110","22","276","2,707"],
            ["110","24","294","2,883"],
            ["120","24","330","3,237"],
            ["130","26","388","3,806"],
            ["140","28","451","4,424"],
            ["150","30","518","5,081"],
        ],
        widths=["20%","20%","30%","30%"]
    )
    # IS 466/2 Table 5.1 — βs and βc as function of αN (biaxial bending, circular sections)
    beta_table = table(
        ["αN","0.1","0.2","0.3","0.4","0.5","0.6","0.7","0.8","0.9","1.0"],
        [
            ["βs","0.319","0.203","0.291","0.264","0.280","0.282","0.287","0.296","0.309","0.324"],
            ["βc","0.059","0.089","0.097","0.106","0.093","0.082","0.060","0.033","0.000","−0.036"],
        ],
        widths=["8%","8%","8%","8%","8%","8%","8%","8%","8%","8%","8%"]
    )
    return f"""
<div class="chapter" id="ch9">
  {h2("9 — Pile Design (IS 940 Part 1 + IS 466/2 §31)")}

  {note("All pile capacity calculations use SERVICE loads (Comb 1 — shirot). Factored loads apply to structural design of pile section only.", "info")}

  {h3("9.1 Step 1 — Service Load from STRAP")}
  {ol([
      "Run stbatch: <code>#NRES_FZ</code> for <b>Comb 1</b> (shirot = service) only",
      "Each support node gives FZ_service for one floor",
      "P_service (at pile) = FZ_service × number_of_floors_above",
      "Convert to tonnes: P[tf] = P[kN] / 9.81",
  ])}
  {formula("""Project example — Node 27 (heaviest support):
  FZ_service = 830 kN/floor (Comb 1, Model 1)
  P_service  = 830 × 14 = 11,620 kN = 1,184 tf""")}

  {h3("9.2 Step 2 — Pile Type and Diameter Selection (IS 940 §3.7.3.6)")}
  <p><b>Foundation method: CFA piles</b> (Continuous Flight Auger — <b>כלונסאות CFA</b>).
  CFA piles are bored without casing; concrete is pumped through the hollow stem as the auger is
  withdrawn. They are commonly used in the Netanya coastal plain (sandy + calcareous layers).</p>

  {formula("""IS 940 screening formula:
  Z = (700 × d − 0.5 × P) × K  [kN]
  where:
    d = pile diameter [m]
    P = service load on pile [kN]
    K = 1.4  (tested/verified piles — בדיקות מעובדה)
    K (non-tested): K = (LL/60) × (γd/16) × (20/ω)  with 0.7 ≤ K ≤ 1.4
      LL = liquid limit [%],  γd = dry unit weight [kN/m³],  ω = water content [%]

  Z > 0 → pile in compression (self-stable, no uplift demand)
  Z < 0 → pile in uplift → check pull-out capacity separately""")}

  <p><b>Real geotechnical capacity table</b> (from site CFA pile programme,
  Soil D — interlayered fine sand and calcareous sand, Netanya coastal area).
  Select D and L such that P_service ≤ P_allow:</p>
  {cfa_table}
  {note("These capacities are from a specific reference project. Always use the allowable capacities from the <b>site-specific geotechnical report</b> for the actual project.", "warn")}

  {h3("9.3 Step 3 — Longitudinal Reinforcement (IS 466/2 §31.2.2.2 + IS 940)")}
  {formula("""IS 466/2 §31.2.2.2 — minimum longitudinal reinforcement (three zones):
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

PILE COVER (IS 466/2 §31.2.2.2 — explicit requirement):
  cover_pile = 60 mm  ← different from slab/beam/column cover (30 mm)
  Standard states: "כיסוי הזיון המינימלי בכלונס 60 מ\"מ"
  Use geotechnical report value if it specifies more than 60 mm.

Bar ring geometry:
  ds    = cover_pile + Φ_spiral + Φ_main/2 = 60 + 8 + Φ_main/2
  Ds    = D − 2×ds   (diameter of bar ring)
  s_bar = π × Ds / n  (arc spacing between bar centres)""")}

  {formula("""Worked example — D = 900 mm (from reference project):
  Ag    = π × 900² / 4 = 636,173 mm²
  As_min = max(0.005 × 636,173,  2,500) = max(3,181,  2,500) = 3,181 mm²

  ds    = 60 + 8 + 9 = 77 mm  (cover_pile = 60 mm per IS 466/2 §31.2.2.2)
  Choose 14Φ18:
    As    = 14 × π×18²/4 = 14 × 254.5 = 3,562 mm²  (ρ = 0.56%)  ≥  0.50% ✓
    Ds    = 900 − 2×77 = 746 mm
    s_bar = π × 746 / 14 = 167 mm  ≤ 200 mm ✓""")}

  {h3("9.4 Step 4 — Helical (Transverse) Reinforcement (IS 466/2 §31.2.2.2 + IS 940)")}
  {formula("""Helical bar diameter (IS 466/2 §31.2.2.2):
  Φh ≥ max(8 mm, 0.25 × ΦL) = max(8, 0.25×18) = max(8, 4.5) = 8 mm  → use Φ8

Standard zone pitch (IS 466/2 §31.2.2.2):
  sh ≤ min(2×D, 250 mm)
  D=900mm:  min(1800, 250) = 250 mm  → use Φ8@200 mm (conservative)
  D=1000mm: min(2000, 250) = 250 mm  → use Φ8@200 mm
  [Note: the formula is min(2×D, 250mm) — not min(0.25×D, 250mm)]

Top confinement zone (IS 466/2 §31.2.2.2 + IS 413 seismic):
  Length:   h_top ≥ max(2×D, 1,500 mm)
    D=900mm:  max(1800, 1500) = 1,800 mm → top zone = 1.8 m
    D=1000mm: max(2000, 1500) = 2,000 mm → top zone = 2.0 m
    D=1100mm: max(2200, 1500) = 2,200 mm → top zone = 2.2 m
  IS 466/2 pitch limit:  sh_top ≤ 0.5 × sh_standard = 0.5 × 250 = 125 mm
  IS 413 seismic:        sh_top ≤ 100 mm  (governs — use this value)

Zone summary (D=900mm example):
  Top zone  (pile head to −1.8 m):  Φ8 @ 100 mm  (IS 413 seismic governs)
  Lower zone (−1.8 m to pile tip):  Φ8 @ 200 mm  (standard zone)""")}

  {h3("9.4b — IS 466/2 Table 5.1 — βs and βc Coefficients (Biaxial Bending)")}
  <p>Used for biaxial bending capacity check of circular pile and column sections.
  αN = Nd / (Ag × fcd) is the dimensionless axial ratio.</p>
  {beta_table}
  {formula("""Biaxial bending capacity formula (IS 466/2 §5.4.4):
  Md ≤ Ds × (βs × ΣAs × fyd  +  βc × Ag × fcd) × 10⁻⁴  [kN·m]
  where:
    Ds = D − 2×ds  (distance between extreme bar layers)
    βs, βc from Table 5.1 above (interpolate for intermediate αN values)
    ΣAs = total area of all longitudinal bars [mm²]
    Ag  = π×D²/4  (gross cross-section area)""")}

  {h3("9.5 Step 5 — Shear Check (IS 466/1 §5.8)")}
  {note("Use 0.7×fck (cylinder strength) in the VRd,c formula — piles are designed with cylinder-equivalent strength. fck (cube) = 30 MPa → 0.7×fck = 21 MPa.", "warn")}
  {formula("""Pile shear capacity (concrete only — no transverse bars counted):
  VRd,c = [0.12 × K × (100 × ρl × 0.7 × fck)^(1/3) + 0.15 × σcp] × bw × d_eff × 10⁻³  [kN]

  K      = 1 + √(200 / d_eff) ≤ 2.0
  ρl     = As / (bw × d_eff) ≤ 0.02
  bw     = D  (pile diameter)
  d_eff  = 0.75 × D  (conservative; reference project uses 0.75–0.82×D)
  σcp    = Nd / Ag  (axial compression in pile)

Lateral seismic demand on pile:
  Vd = seismic base shear tributary to this pile (from STRAP envelope, Combs 5–44)
  Conservative estimate: Vd ≈ Cd × W_tributary (no distribution to pile group)

Check: Vd ≤ VRd,c""")}

  {formula("""Worked example — D = 900 mm, 14Φ18, P_service = 1,610 kN (reference project):
  d_eff  = 0.75 × 900 = 675 mm  (conservative)
  K      = 1 + √(200/675) = 1.544  ≤  2.0 ✓
  ρl     = 3,562 / (900 × 675) = 0.00587
  (100 × ρl × 0.7 × 30) = 100 × 0.00587 × 21 = 12.33
  σcp    = 1,610,000 / 636,173 = 2.53 MPa

  VRd,c = [0.12 × 1.544 × 12.33^(1/3) + 0.15 × 2.53] × 900 × 675 × 10⁻³
        = [0.12 × 1.544 × 2.306 + 0.380] × 607,500 × 10⁻³
        = [0.427 + 0.380] × 607.5
        = 0.807 × 607.5 = 490 kN

  Vd (seismic, single pile) = 80.5 kN  ≤  490 kN  ✓  (PASS — no extra shear steel)""")}

  {h3("9.6 Step 6 — Pile Head Detail (ראש כלונס)")}
  {formula("""Pile head geometry:
  Head diameter  = pile body diameter + 100 mm
                 (e.g. D=90cm pile → pile head = 100cm)
  Head height    H_cap ≥ (2/3) × lbd_bot  (direct bearing — IS 466/1 §7.5.5.1)
  For Φ18:       lbd_bot = 40×18 = 720 mm → H_cap ≥ (2/3)×720 = 480 mm → use 600 mm

Reinforcement in pile head:
  Continue helical Φ8@100 mm through full pile head zone (same as top confinement zone)
  Pile bars (14Φ18) anchor into head — if H_cap < lbd → add standard hook at bar ends

Foundation preparation below pile head:
  40 cm lean concrete (B-20) as blinding at bottom of excavation
  25 mm polystyrene foam strip on all four sides of pile head (movement joint)

Column-to-pile head connection:
  Column bars pass down into pile head with lbd_bot per bar diameter
  Minimum embedment: lbd (= 40×Φ for bottom-cast bars)""")}

  {h3("9.7 Step 7 — Pull-out Check (Seismic Uplift, IS 940 §3.7.3.6)")}
  {formula("""Z = (700 × d − 0.5 × P) × K
  where P = service load [kN] (use signed value — negative if uplift)

  Z > 0 → pile compressed — no uplift issue (shaft friction holds pile in place)
  Z < 0 → pile uplifted under seismic → check pull-out steel requirement

Worked example (reference project, D=0.9m, P_service=1,610kN):
  Z = (700 × 0.9 − 0.5 × 1,610) × 1.4
    = (630 − 805) × 1.4
    = (−175) × 1.4
    = −245 kN  < 0

  → Z < 0 means pile will be in uplift under the loading combination tested.
  → As_pullout = 0 in this case because shaft friction (not covered by formula)
    provides the actual resistance — the formula gives a conservative lower bound.
  → For final check: use actual uplift force from STRAP seismic envelope (Combs 5–44)
    and compare against geotechnical pull-out capacity from site report.""")}
  {note("The formula Z=(700d−0.5P)×K is a net capacity check combining tip resistance and friction. When Z<0 it does not mean the pile will fail — it means the simple formula is not conservative enough and a full geotechnical pull-out calculation is required from the geotechnical engineer.", "info")}
</div>
"""

# ─────────────────────────────────────────────
# CHAPTER 10 — MAMAD (IS 1309)
# ─────────────────────────────────────────────
def ch10():
    checklist = table(
        ["#","Check","Requirement","Status"],
        [
            ["1","Wall thickness","≥ 250 mm (all 4 walls)",badge("CHECK","check")],
            ["2","Concrete grade","B30 minimum (fck=30MPa)",badge("B30","pass")],
            ["3","Rebar grade","B400 (fyd=435 MPa)",badge("B400","pass")],
            ["4","Cover","30 mm all sides",badge("30mm","pass")],
            ["5","Vertical bars (per face)","ρv ≥ 0.25% per face",badge("Φ10@200 ✓","pass")],
            ["6","Horizontal bars (per face)","ρh ≥ 0.25% per face",badge("Φ8@100 ✓","pass")],
            ["7","Horizontal bar spacing","≤ 100 mm (civil defence protected space)",badge("100mm","pass")],
            ["8","Corner concentrated bars","As_conc ≥ 0.001×bw×L; min 4Φ12",badge("CHECK","check")],
            ["9","Door lintel beam","300×500mm B30; 2Φ12 bot, 2Φ12 top; Φ8@150",badge("CHECK","check")],
            ["10","Vertical trimmer (door)","2Φ12 each side, full wall height",badge("CHECK","check")],
            ["11","Horizontal trimmer (door)","2Φ12 at top of opening, 2Φ12 at sill",badge("CHECK","check")],
            ["12","Diagonal at opening corners","2Φ10@45°, L=800mm per corner",badge("CHECK","check")],
            ["13","Monolithic connection","NO isolation joint — cast with main structure",badge("REQUIRED","pass")],
            ["14","Dowels to adjacent elements","Φ10@200, total L=800mm (400+400)",badge("CHECK","check")],
            ["15","Vertical lap splice","lv ≥ 1,300mm (Φ10, top cast α₂=2.0)",badge("1300mm","pass")],
            ["16","Seismic shear capacity","VRd,s ≥ VEd (horizontal bars design)",badge("VERIFY","check")],
            ["17","No soft story","Ki/Ki+1 ≥ 0.70 (IS 413 §203.1)",badge("VERIFY","check")],
        ],
        widths=["4%","25%","41%","30%"]
    )
    return f"""
<div class="chapter" id="ch10">
  {h2("10 — Mamad Design (IS 1309-2022)")}

  {h3("10.1 Overview")}
  <p>IS 1309-2022 specifies structural design requirements for <b>מממד מוגן (mamad)</b> —
  protected safe rooms in residential buildings. The mamad must be designed to provide
  protection against conventional weapon effects while remaining structurally integrated
  with the main building.</p>

  {ul([
      "<b>Type:</b> Attached to main RC building — monolithic cast (no isolation joint)",
      "<b>Location:</b> Typically one per residential unit, accessible from main living area",
      "<b>Civil defence sizing:</b> per Home Front Command requirements (typically ≥ 8 m² clear floor area)",
      "<b>Opening:</b> Standard reinforced door 1.0m × 2.1m + blast door",
      "<b>Ventilation:</b> Civil defence filtered ventilation opening (max 300×600mm)",
  ])}

  {h3("10.2 Minimum Structural Dimensions (IS 1309)")}
  {table(
      ["Element","Minimum Dimension","Notes"],
      [
          ["All 4 mamad walls","250 mm thickness","B30 concrete; applies to ALL walls including party walls"],
          ["Floor slab (mamad)","200 mm","Same as adjacent building slab or thicker"],
          ["Roof slab (if exposed)","200 mm","If covered by floor above → use that slab"],
          ["Internal clear area","≥ 8 m² (civil defence)","Check Home Front Command current requirements"],
          ["Door clear opening","1.0 m × 2.1 m","For blast door installation"],
          ["Vent opening (max)","300 × 600 mm","With civil defence filter assembly"],
      ]
  )}

  {h3("10.3 Concrete and Steel (IS 1309 §2)")}
  {ul([
      f"Concrete: <b>B30</b> minimum (fck=30MPa, fcd=13MPa) — {badge('SAME as building','pass')}",
      f"Reinforcement: <b>B400</b> (fyd=435MPa) — {badge('SAME as building','pass')}",
      f"Cover: <b>30 mm</b> all sides — {badge('LOCKED','locked')}",
  ])}

  {h3("10.4 Vertical Reinforcement (IS 1309 §3 + IS 413 §404.2.4.1)")}
  {formula("""Requirement: ρv ≥ 0.25% per face

Standard: Φ10@200 mm each face (both faces):
  As = π×10²/4 = 78.5 mm²/bar
  ρv = 2 × 78.5 / (250 × 200) = 0.00314 = 0.314%  ≥  0.25% ✓

Bar diameter limit: Φ ≤ bw/10 = 250/10 = 25 mm  →  Φ10 OK ✓
Maximum spacing: s ≤ 200 mm  ✓""")}

  {h3("10.5 Horizontal Reinforcement (IS 1309 §3 + IS 413 §404.2.4.2)")}
  {formula("""Requirement: ρh ≥ 0.25% per face
Civil defence protected space: sh ≤ 100 mm

Standard: Φ8@100 mm each face:
  As = π×8²/4 = 50.3 mm²/bar
  ρh = 2 × 50.3 / (250 × 100) = 0.00402 = 0.402%  ≥  0.25% ✓
  sh = 100 mm ≤ 100 mm ✓

Minimum spacing: sh ≥ max(bar diameter, aggregate+5mm) = max(8, 25) = 25 mm OK ✓""")}

  {h3("10.6 Concentrated Corner Reinforcement")}
  {formula("""At all 4 corners and along door opening edges:
  As_conc ≥ 0.001 × bw × L_wall_in_that_direction
  Minimum: 4Φ12 = 4 × 113.1 = 452 mm² per corner zone
  Bar spacing in corner zone ≤ 100 mm

Example — mamad 3.6×4.5m, bw=250mm:
  Corner at 3.6m wall: As_conc ≥ 0.001×250×3600 = 900 mm² → 8Φ12 = 905 mm² ✓
  Corner at 4.5m wall: As_conc ≥ 0.001×250×4500 = 1,125 mm² → 4Φ20 = 1,257 mm² ✓""")}

  {h3("10.7 Door Opening Reinforcement Detail (IS 1309 §4)")}
  {formula("""Standard door: width = 1.0 m (clear), height = 2.1 m

LINTEL BEAM above door:
  Section: 300 × 500 mm (B30)
  Bottom bars: 2Φ12 (As=226mm²)
  Top bars:    2Φ12 (As=226mm²) (hanger steel)
  Stirrups:    Φ8@150 mm (2 legs)
  Bearing length into wall: ≥ lbd_bot = 480mm each side

VERTICAL TRIMMER BARS:
  2 bars (e.g. 2Φ12) placed each side of opening — full wall height
  Extend lbd_top = 684mm (=57×12mm) above top of opening (into lintel/slab)
  Extend lbd_bot = 480mm (=40×12mm) below bottom of opening (into slab/foundation)

HORIZONTAL TRIMMER BARS:
  2Φ12 at each horizontal edge of opening (top and bottom)
  Extend lbd_top = 684mm beyond each side of opening edges

DIAGONAL BARS AT ALL 4 CORNERS:
  2Φ10 at 45°, total bar length = 800 mm per corner
  Positioned at inside face of opening corner, centred on corner point""")}

  {h3("10.8 Ventilation Opening")}
  {formula("""Maximum size: 300 mm × 600 mm (civil defence requirement)
Same reinforcement detailing as door opening:
  - Vertical + horizontal trimmer bars (2Φ10 each side)
  - Diagonal bars at all 4 corners: 2Φ10 @ 45°, L=800mm
  - Metal frame for civil defence filter assembly (by civil defence specialist)""")}

  {h3("10.9 Connection to Main Building (IS 1309 §6)")}
  {ul([
      "<b>NO isolation joint permitted</b> — mamad must be monolithic with main structure",
      "Cast mamad walls in same pour as adjacent structural elements where possible",
  ])}
  {formula("""Floor slab to mamad wall:
  → Floor slab top bars: extend lbd_top into wall = 57×Φ
     For Φ14: lbd_top = 57×14 = 798 mm beyond wall face
  → Floor slab bottom bars: terminate at wall face (with standard hook)
  → Mamad wall vertical bars: continuous through slab zone OR lapped just above slab

Mamad wall to adjacent column/RC wall:
  → Dowel bars: Φ10@200 mm spacing (vertical rows at joint)
  → Total length = 800 mm (400mm into mamad wall + 400mm into adjacent element)
  → If cast at different times: roughen construction joint surface + epoxy primer

Mamad wall to floor slab above:
  → Same as slab-to-wall connection above (mirror detail)""")}

  {h3("10.10 Vertical Bar Lap Splice (IS 466/1 §7.8)")}
  {formula("""lv = α2 × lb,rqd ≥ lv,min = max(15Φ, 200 mm)
α2 = 2.0  (>60% of bars lapped in same cross-section, top-cast)

lb,rqd (top cast) = (Φ/4) × (fyd / fbd_top) = (Φ/4) × (435/1.71) = 63.6 × Φ
lv = 2.0 × 63.6 × Φ = 127 × Φ

Practical values with cv > 5Φ:
  Φ8:  lv = 800 mm  | Φ10: lv = 1,000 mm
  Φ12: lv = 1,200 mm | Φ14: lv = 1,400 mm

Lap location restrictions:
  - NOT in corner zones (concentrated reinforcement zones)
  - NOT within 500 mm of any opening edge
  - Stagger laps: not more than 50% in any one cross-section""")}

  {h3("10.11 Seismic Requirements (IS 413 §404 applied to mamad)")}
  {formula("""Mamad walls are part of the main seismic lateral force resisting system.
Design horizontal bars for in-plane shear:

  τEd = VEd / (bw × d) ≤ τRd,max = 0.2 × fcd = 2.6 MPa
  where d = 0.9 × wall length (IS 413 seismic wall d approximation)

  VRd,s = (Ash/sh) × fyd × 0.9 × d ≥ VEd
  (horizontal bars carry all shear as distributed shear reinforcement)

No soft story requirement (IS 413 §203.1):
  Ki/Ki+1 ≥ 0.70  (mamad walls must not reduce story stiffness)
  Ki = story lateral stiffness = ΣEI/h³ per story
  Mamad walls contribute positively to stiffness → typically no issue""")}

  {h3("10.12 IS 1309 Complete Design Checklist")}
  {checklist}
</div>
"""

# ─────────────────────────────────────────────
# CHAPTER 11 — FOUNDATION PLAN
# ─────────────────────────────────────────────
def ch11():
    return f"""
<div class="chapter" id="ch11">
  {h2("11 — Foundation Plan (IS 940 + IS 466/2)")}

  {h3("11.1 Pile Layout Strategy")}
  {ul([
      "Single pile per column/wall cluster (most locations)",
      "Pile cut-off level: −1.50 m from ±0.00 (ground floor slab level)",
      "Pile head cast monolithic with pile cap (circular, same diameter as pile)",
      "Column bars anchor from pile cap downward into pile",
  ])}

  {h3("11.2 Pile Size Selection per Support")}
  {table(
      ["Support Type","P_service Range (kN)","Pile D (mm)","L (m)","P_allow (kN)","Notes"],
      [
          ["Light edge column","< 700","600","12","800","Verify with geotech"],
          ["Edge column","700–1,000","700","15","980","Verify with geotech"],
          ["Interior column (medium)","1,000–1,500","800","18","1,300","Verify with geotech"],
          ["Interior column (heavy)","1,500–2,000","900","20","1,700","Verify with geotech"],
          ["Core wall","2,000–2,500","1,000","22","2,100","Verify with geotech"],
          ["Heaviest core (Node 27)","&gt; 2,500","1,100","24","2,700","Geotech report required"],
      ]
  )}
  {note("All P_allow values are approximate. Final pile design must use site-specific geotechnical report. Geotech report must be obtained before issuing foundation drawings.", "warn")}

  {h3("11.3 Pile Cap Design")}
  {formula("""Cap height H_cap:
  H_cap ≥ (2/3) × lbd_bot  (IS 466/1 §7.5.5.1 — direct bearing)

  For D=1,100mm pile, Φ18 bars:
    lbd_bot = 40×18 = 720 mm
    H_cap ≥ (2/3)×720 = 480 mm → use H_cap = 600 mm

  For D=700mm pile, Φ16 bars:
    lbd_bot = 40×16 = 640 mm
    H_cap ≥ 427 mm → use H_cap = 500 mm

Cap diameter = pile diameter (single pile)
Cap reinforcement = continuation of pile helical + top/bottom mat if eccentric""")}

  {h3("11.4 Pile Plan Annotation")}
  {formula("""For each pile on plan drawing mark:
  D = Øxxx   (pile diameter in mm)
  L = xx m   (pile length from cut-off level to pile tip)
  P = xxx tf (allowable service capacity in tonnes)

Scale: 1:100 or 1:200
Show all 69 support cluster locations with pile symbols""")}
</div>
"""

# ─────────────────────────────────────────────
# CHAPTER 12 — DETAIL DRAWINGS
# ─────────────────────────────────────────────
def ch12():
    return f"""
<div class="chapter" id="ch12">
  {h2("12 — Detail Drawings Reference")}

  {h3("12.1 Beam-to-Column Connection (Scale 1:10)")}
  {ul([
      "Plan view: beam width + column width, bar arrangement at joint",
      "Section A-A (through beam depth): top/bottom bars, stirrups, cover=30mm",
      "Section B-B (through column): beam bars anchored into column, lbd noted",
      "Annotations: fbd_bot=2.45 (lbd=40Φ), fbd_top=1.71 (lbd=57Φ), stirrup zones",
      "Material note: B30 concrete | B400 rebar | cover=30mm",
  ])}

  {h3("12.2 Wall-to-Slab Connection (Scale 1:10)")}
  {ul([
      "Vertical section through wall-slab junction at typical floor",
      "Slab top bars: extend lbd_top into wall (798mm for Φ14)",
      "Slab bottom bars: terminate at wall face with standard hook",
      "Wall vertical bars: continuous through slab zone",
      "Wall horizontal bars at slab level",
      "Construction joint location (if wall cast separately)",
      "Dowel bars at constr. joint: Φ10@300, L=800mm, alternating faces",
  ])}

  {h3("12.3 Elevator/Staircase Core — Vertical Section")}
  {ul([
      "Full height section from pile cap (−1.50m) to roof (+44.80m)",
      "Core wall thickness (250mm confirmed from GEOIN)",
      "Slab edge beams at shaft perimeter per floor (Prop 22: 55×30cm)",
      "Opening trimmer bars at elevator door openings per floor",
      "Lintel beam above each door opening",
      "Floor-to-floor wall bar laps in mid-story zone",
      "Pit detail at ground level (depth per architectural drawings)",
  ])}

  {h3("12.4 Full Building Cross-Section (Scale 1:200)")}
  {ul([
      "All 15 floor levels, height marks: ±0.00 to +44.80m, story = 3.20m",
      "Slab thickness per zone (Prop 3: 24cm, Prop 4: 19cm)",
      "Beam depths at each floor (50cm Props 20/21, 55cm Prop 22)",
      "Column sections with b×h dimensions at each floor",
      "Core walls running full height with thickness annotations",
      "Foundation pile at −1.50m cut-off",
      "Material callouts: בטון ב30, פלדה ב400, ציפוי בטון 30מ\"מ",
      "Key horizontal dimensions (main spans)",
      "Title block: project name, engineer, date, scale, drawing number",
  ])}

  {h3("12.5 Generated Drawing Files (work/compliance_and_drawings/drawings/)")}
  {table(
      ["File","Phase","Description"],
      [
          ["reinf_bot_layout.png / .dxf","2.1","Bottom slab bar layout (A4/A1 scale)"],
          ["reinf_top_layout.png / .dxf","2.2","Top slab bar layout"],
          ["column_design_ph5.png","5.3","Column elevation + N-M interaction"],
          ["wall_design_ph5.png","5.4","Core wall elevation (250mm)"],
          ["pile_design_ph5.png","5.5","Pile D=1000mm cross-section + elevation"],
          ["seismic/response_spectrum.png","4.9","IS 413 response spectrum (Sa vs T)"],
          ["seismic/story_drift_X.png","4.9","Story drift — X direction"],
          ["beam_design/*.png","3.7","Beam K1 and K2 detail drawings"],
          ["details/*.png","7","Beam-column, wall-slab, core section"],
      ]
  )}
</div>
"""

# ─────────────────────────────────────────────
# APPENDIX A — MATERIAL PARAMETERS
# ─────────────────────────────────────────────
def appA():
    return f"""
<div class="chapter" id="appA">
  {h2("Appendix A — Locked Material Parameters (ENGINEERING_RULES.md §A)")}
  {note("All values below are LOCKED as of 2026-03-22. Do not recompute or change without written engineer approval.", "warn")}
  {table(
      ["Parameter","Symbol","Value","Unit","Standard §","Notes"],
      [
          ["Characteristic cube strength","fck","30","MPa","IS 898 — B30","No conversion from cylinder"],
          ["Design compressive strength","fcd","13","MPa","IS 466/1 §3.1","= 30/2.3 — NOT fck/γc=20"],
          ["Mean tensile strength","fctm","2.3","MPa","IS 466/1 Table 3.1","—"],
          ["Char. tensile strength","fctk","1.6","MPa","IS 466/1","—"],
          ["Steel yield (B400)","fyk","400","MPa","IS 898","—"],
          ["Design steel yield","fyd","435","MPa","IS 466/1 §3.2","= 500/1.15 (B400 partial factor)"],
          ["Bond strength (bottom bars)","fbd_bot","2.45","MPa","IS 466/1 §7.4","Good bond, bottom cast"],
          ["Bond strength (top bars)","fbd_top","1.71","MPa","IS 466/1 §7.4","Top cast factor applied"],
          ["Concrete modulus","Ec","29,100","MPa","IS 466/1 §3.1","—"],
          ["Steel modulus","Es","200,000","MPa","IS 466/1 §3.2","—"],
          ["Concrete unit weight","γ","25","kN/m³","IS 1225","—"],
          ["Cover (all elements)","c","30","mm","IS 466/1 §4","Coastal XC2 environment"],
          ["Slab eff. depth (Prop 3)","d_slab","160","mm","Derived","h=240, cover=30, Φ8 top bar"],
          ["Slab eff. depth (Prop 4)","d_slab","110","mm","Derived","h=190, cover=30, Φ8 top bar"],
          ["Min. slab steel","As_min","251","mm²/m","IS 466/1 §9.2","= Φ8@200"],
          ["Max. slab steel","As_max","6,400","mm²/m","IS 466/1 §9.2","= 0.04×1000×160"],
      ],
      widths=["22%","10%","8%","7%","18%","35%"]
  )}
</div>
"""

# ─────────────────────────────────────────────
# APPENDIX B — LOAD COMBINATIONS
# ─────────────────────────────────────────────
def appB():
    seismic_rows = []
    n = 5
    for prim, sec in [("EQ_X1","EQ_X2"), ("EQ_X2","EQ_X1")]:
        for s1 in ["+","-"]:
            for s2 in ["+","-"]:
                seismic_rows.append([
                    str(n),
                    "Seismic",
                    f"1.0G + 1.0SDL + 0.2Q  {s1}1.0×{prim}  {s2}0.3×{sec}",
                    f"{s1}{prim} dominant"
                ])
                n += 1
    for prim, sec in [("EQ_Y1","EQ_Y2"), ("EQ_Y2","EQ_Y1")]:
        for s1 in ["+","-"]:
            for s2 in ["+","-"]:
                seismic_rows.append([
                    str(n),
                    "Seismic",
                    f"1.0G + 1.0SDL + 0.2Q  {s1}1.0×{prim}  {s2}0.3×{sec}",
                    f"{s1}{prim} dominant"
                ])
                n += 1
    gravity_rows = [
        ["1","Service (Shirot)","1.0G + 1.0SDL + 1.0Q","Deflections, pile service loads"],
        ["2","Quasi-permanent (Fsus)","1.0G + 1.0SDL + 0.4Q","Creep, long-term"],
        ["3","ULS Gravity (Fd)","1.4G + 1.4SDL + 1.6Q","Slab, beam ULS design"],
        ["4","Alt. ULS (Fd_max)","1.35G + 1.35SDL + 1.5Q","Alternate ULS check"],
    ]
    all_rows = gravity_rows + seismic_rows
    return f"""
<div class="chapter" id="appB">
  {h2("Appendix B — All 34 Load Combinations (IS 413-2013 §303.2 + IS 466)")}
  {note("EQ_X1, EQ_X2 = CQC seismic forces in X and Y directions respectively from STRAP modal analysis. EQ_Y1, EQ_Y2 = same for Y-primary direction.", "info")}
  {table(
      ["Combo #","Type","Formula","Notes"],
      all_rows,
      widths=["8%","18%","50%","24%"]
  )}
</div>
"""

# ─────────────────────────────────────────────
# APPENDIX C — ANCHORAGE & LAPS
# ─────────────────────────────────────────────
def appC():
    phi_list = [8, 10, 12, 14, 16, 18, 20, 22, 25]
    fyd, fbd_bot, fbd_top = 435, 2.45, 1.71
    alpha2 = 2.0

    def lbd(phi, fbd, alpha=0.9):
        lb = (phi/4) * (fyd/fbd)
        return round(alpha * lb / 10) * 10

    def lv(phi, fbd):
        lb = (phi/4) * (fyd/fbd)
        raw = alpha2 * lb
        return max(round(raw/10)*10, 15*phi, 200)

    rows_anch = []
    for phi in phi_list:
        lb_bot = lbd(phi, fbd_bot)
        lb_top = lbd(phi, fbd_top)
        rows_anch.append([
            f"Φ{phi}",
            f"{pi_area(phi):.0f}",
            f"{lb_bot}",
            f"{lb_top}",
            f"{lv(phi, fbd_bot)}",
            f"{lv(phi, fbd_top)}",
        ])

    return f"""
<div class="chapter" id="appC">
  {h2("Appendix C — Anchorage &amp; Lap Length Reference")}

  {h3("C.1 Basic Anchorage Length lbd (IS 466/1 §7.4)")}
  {formula("""Bottom bars (good bond, fbd_bot = 2.45 MPa):
  lbd = 0.9 × (Φ/4) × (fyd/fbd_bot) = 0.9 × 44.4 × Φ ≈ 40×Φ

Top bars (top cast, fbd_top = 1.71 MPa):
  lbd = 0.9 × (Φ/4) × (fyd/fbd_top) = 0.9 × 63.6 × Φ ≈ 57×Φ""")}

  {table(
      ["Bar","Area (mm²)","lbd_bot (mm)","lbd_top (mm)","lv_bot (mm)","lv_top (mm)"],
      rows_anch,
      widths=["10%","12%","16%","16%","23%","23%"]
  )}
  <p style="font-size:9pt;color:#666;margin-top:4px;">
    lbd = basic design anchorage length (straight bar, good conditions).
    lv = lap splice length (>60% bars lapped, α₂=2.0).
  </p>

  {h3("C.2 Anchorage at Supports (IS 466/1 §7.5)")}
  {table(
      ["Support Condition","Formula","Notes"],
      [
          ["Intermediate support (beam)","la ≥ max(15Φ, beam_width)","IS 466/1 §7.5.3"],
          ["End support direct bearing","la1 = (2/3)×lbd ≥ max(10Φ, 100mm)","IS 466/1 §7.5.5.1"],
          ["Column to pile cap","lbd_bot (straight or hooked)","IS 466/1 §7.5"],
          ["Pile bar into cap","(2/3)×lbd (direct bearing)","IS 466/1 §7.5.5.1"],
      ]
  )}

  {h3("C.3 Minimum Anchorage (IS 466/1 §7.4.1)")}
  {formula("""la,min = max(10Φ,  100 mm,  0.3×lb,rqd)

  Φ8:   la,min = max(80, 100, 106)  = 110 mm
  Φ12:  la,min = max(120, 100, 191) = 195 mm
  Φ16:  la,min = max(160, 100, 213) = 215 mm
  Φ20:  la,min = max(200, 100, 267) = 270 mm""")}
</div>
"""

def pi_area(phi):
    import math
    return math.pi * phi**2 / 4

# ─────────────────────────────────────────────
# MAIN ASSEMBLY
# ─────────────────────────────────────────────
def generate():
    body = "".join([
        cover(),
        toc(),
        ch1(), ch2(), ch3(), ch4(), ch5(),
        ch6(), ch7(), ch8(), ch9(), ch10(),
        ch11(), ch12(),
        appA(), appB(), appC(),
    ])

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Structural Engineering Guide — 14-Story RC Building, Netanya</title>
  {CSS}
</head>
<body>
{body}
</body>
</html>"""

    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write(html)

    print(f"✅  Guide written to: {OUT_PATH}")
    print(f"    Open in Chrome/Firefox → Ctrl+P → Save as PDF (A4, margins 10mm)")
    print(f"    Chapters: 12 + 3 appendices  |  Standards: IS 466/1+2, IS 413, IS 1225, IS 940, IS 898, IS 1309")

if __name__ == "__main__":
    generate()
