"""
Generate Excel .xlsx files for Phase 1 using custom xlsx_writer (no external libs).
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(__file__))
from xlsx_writer import XlsxWriter, HEADER, DATA, DATA_L, TITLE, SUBTITLE, PASS, FAIL, WARN, BOLD, BOLD_RED, DATA_B

def bar_sel(As):
    for d in [10, 12, 14, 16, 20]:
        a1 = math.pi * d**2 / 4
        s = math.floor((a1 / As) * 1000 / 5) * 5
        s = min(s, 200)
        ap = a1 / s * 1000
        if ap >= As and s >= 80:
            return d, s, round(ap, 0)
    return 20, 80, round(math.pi*400/4/80*1000, 0)

# ════════════════════════════════════════════════════════════════
# FILE 1: Deflection & Creep
# ════════════════════════════════════════════════════════════════
wb1 = XlsxWriter()
ws = wb1.add_sheet("Deflection & Creep")

ws.write(1, 1, "PHASE 1 — FLOOR SLAB ANALYSIS: DEFLECTION & CREEP (IS 466 §7.4)", TITLE)
ws.write(2, 1, "14-Story RC Building | IS 466 / IS 1225 | Netanya, Israel", SUBTITLE)
ws.write(3, 1, "⚠  LL = 1.47 kN/m² in model — below IS 1225 minimum of 2.0 kN/m² — VERIFY WITH ENGINEER", BOLD_RED)
ws.set_row_height(3, 20)

headers = ["Zone / Panel", "Span\n(m)", "t\n(cm)", "Creep\nφ",
           "SW\n(kN/m²)", "SDL\n(kN/m²)", "LL\n(kN/m²)",
           "q_total\n(kN/m²)", "q_quasi\n(kN/m²)", "Ec,eff\n(GPa)",
           "δ_short\n(mm)", "δ_long\n(mm)",
           "L/250\n(mm)", "L/500\n(mm)", "Total\nCheck", "Post-Const\nCheck"]
widths =  [36, 7, 6, 6, 9, 9, 9, 10, 10, 9, 9, 9, 9, 9, 10, 13]

for i, (h, w) in enumerate(zip(headers, widths), 1):
    ws.write(5, i, h, HEADER)
    ws.set_col_width(i, w)
ws.set_row_height(5, 40)

defl_rows = [
    ["Zone A — Main Interior (4.5×5.0m)", 5.0,24,2.0,6.00,3.96,1.47,11.43,10.03,10.3,1.7, 4.7,20.0,10.0,"PASS ✓","PASS ✓"],
    ["Zone A — Main Interior (5.0×6.5m)", 6.5,24,2.0,6.00,3.96,1.47,11.43,10.03,10.3,5.0,13.5,26.0,13.0,"PASS ✓","⚠ FAIL ✗"],
    ["Zone A — Main Interior (3.8×5.0m)", 5.0,24,2.0,6.00,3.96,1.47,11.43,10.03,10.3,1.7, 4.7,20.0,10.0,"PASS ✓","PASS ✓"],
    ["Zone B — Balcony South (1.7×3.5m)", 3.5,27,2.0,6.75,2.49,3.43,12.67,10.78,11.0,0.3, 0.8,14.0, 7.0,"PASS ✓","PASS ✓"],
    ["Zone C — Balcony North (1.7×3.5m)", 3.5,27,2.0,6.75,2.49,3.43,12.67,10.78,11.0,0.3, 0.8,14.0, 7.0,"PASS ✓","PASS ✓"],
    ["Zone D — Staircase Core (2.5×4.0m)",4.0,24,2.0,6.00,3.96,1.47,11.43,10.03,10.3,0.7, 1.9,16.0, 8.0,"PASS ✓","PASS ✓"],
]

for ri, row in enumerate(defl_rows, 6):
    ws.write(ri, 1, row[0], DATA_L)
    for ci, val in enumerate(row[1:14], 2):
        ws.write(ri, ci, val, DATA)
    # Pass/fail columns
    t_pass = row[14] == "PASS ✓"
    p_pass = row[15] == "PASS ✓"
    ws.write(ri, 15, row[14], PASS if t_pass else FAIL)
    ws.write(ri, 16, row[15], PASS if p_pass else FAIL)
    ws.set_row_height(ri, 16)

ws.write(13, 1,
    "⚠  ISSUE: Zone A (5.0×6.5m) post-construction δ = 13.5mm > L/500 = 13.0mm. "
    "Recommend: increase slab to 26cm OR verify with cracked-section analysis.", BOLD_RED)
ws.set_row_height(13, 25)

wb1.save("deflection_creep_table.xlsx")
print("✓ deflection_creep_table.xlsx")

# ════════════════════════════════════════════════════════════════
# FILE 2: Maximum Moments
# ════════════════════════════════════════════════════════════════
wb2 = XlsxWriter()
ws2 = wb2.add_sheet("Max Moments")

ws2.write(1, 1, "PHASE 1 — MAXIMUM DESIGN MOMENTS (IS 466 §7.5, Marcus Method)", TITLE)
ws2.write(2, 1, "Load combination: 1.35×G + 1.5×Q  (Fd max per COMB001.DAT / IS 1225)", SUBTITLE)

headers2 = ["Zone / Panel", "Lx\n(m)", "Ly\n(m)", "r =\nLx/Ly",
            "qd\n(kN/m²)", "Mx+ Span\n(kNm/m)", "My+ Span\n(kNm/m)",
            "Mx- Support\n(kNm/m)", "My- Support\n(kNm/m)", "Critical M\n(kNm/m)"]
widths2 = [36, 7, 7, 8, 10, 13, 13, 14, 14, 13]

for i, (h, w) in enumerate(zip(headers2, widths2), 1):
    ws2.write(4, i, h, HEADER)
    ws2.set_col_width(i, w)
ws2.set_row_height(4, 40)

mom_data = [
    ["Zone A — Main Interior (4.5×5.0m)", 4.5, 5.0, 0.90, 15.66, 11.89,  8.72, -23.94, -17.60, 23.94],
    ["Zone A — Main Interior (5.0×6.5m)", 5.0, 6.5, 0.77, 15.66, 18.19,  8.97, -36.25, -17.89, 36.25],
    ["Zone A — Main Interior (3.8×5.0m)", 3.8, 5.0, 0.76, 15.66, 10.67,  5.11, -21.25, -10.17, 21.25],
    ["Zone B — Balcony South (1.7×3.5m)", 1.7, 3.5, 0.49, 17.63,  4.40,  0.46,  -8.63,  -0.92,  8.63],
    ["Zone C — Balcony North (1.7×3.5m)", 1.7, 3.5, 0.49, 17.63,  4.40,  0.46,  -8.63,  -0.92,  8.63],
    ["Zone D — Staircase Core (2.5×4.0m)",2.5, 4.0, 0.62, 15.66,  5.68,  1.75, -11.18,  -3.41, 11.18],
]
max_m = max(m[9] for m in mom_data)

for ri, m in enumerate(mom_data, 5):
    ws2.write(ri, 1, m[0], DATA_L)
    for ci, val in enumerate(m[1:9], 2):
        ws2.write(ri, ci, val, DATA)
    crit_style = FAIL if m[9] == max_m else (WARN if m[9] > 20 else DATA)
    ws2.write(ri, 10, m[9], crit_style)
    ws2.set_row_height(ri, 16)

ws2.write(12, 1,
    "CRITICAL: Zone A (5.0×6.5m) governs — Mx-support = 36.25 kNm/m (over column). "
    "Top reinforcement: Φ10@140mm (As=561mm²/m) required.", BOLD_RED)
ws2.set_row_height(12, 25)

wb2.save("maximum_moment_table.xlsx")
print("✓ maximum_moment_table.xlsx")

# ════════════════════════════════════════════════════════════════
# FILE 3: Required As (2 sheets)
# ════════════════════════════════════════════════════════════════
wb3 = XlsxWriter()

# ─── Sheet 1: Slab As ─────────────────────────────────────────
ws3 = wb3.add_sheet("Slab Reinforcement As")
ws3.write(1, 1, "PHASE 1 — REQUIRED SLAB REINFORCEMENT As (IS 466 §9.2)", TITLE)
ws3.write(2, 1, "fyd = 348 MPa (B400 rebar)  |  Cover = 25mm  |  Bar assumed Ø12mm", SUBTITLE)

h3 = ["Location", "t\n(cm)", "M_Ed\n(kNm/m)", "d\n(mm)", "z=0.9d\n(mm)",
      "As_req\n(mm²/m)", "As_min\n(mm²/m)", "As_max\n(mm²/m)", "As_design\n(mm²/m)",
      "Governing", "Bar Schedule", "As_prov\n(mm²/m)", "Util.\n(%)"]
w3 = [38, 6, 10, 8, 9, 10, 10, 10, 11, 10, 18, 10, 9]

for i, (h, w) in enumerate(zip(h3, w3), 1):
    ws3.write(4, i, h, HEADER)
    ws3.set_col_width(i, w)
ws3.set_row_height(4, 40)

slab_as = [
    ("Zone A Int (4.5×5.0) — Bottom X (span)", 24, 11.89, 209, 188, 182, 353, 9600, 353, "As_min"),
    ("Zone A Int (4.5×5.0) — Bottom Y (span)", 24,  8.72, 209, 188, 133, 353, 9600, 353, "As_min"),
    ("Zone A Int (4.5×5.0) — Top X (support)", 24, 23.94, 209, 188, 366, 353, 9600, 366, "As_calc"),
    ("Zone A Int (5.0×6.5) — Bottom X (span)", 24, 18.19, 209, 188, 278, 353, 9600, 353, "As_min"),
    ("Zone A Int (5.0×6.5) — Bottom Y (span)", 24,  8.97, 209, 188, 137, 353, 9600, 353, "As_min"),
    ("Zone A Int (5.0×6.5) — Top X (support)", 24, 36.25, 209, 188, 554, 353, 9600, 554, "As_calc"),
    ("Zone A Int (3.8×5.0) — Bottom X (span)", 24, 10.67, 209, 188, 163, 353, 9600, 353, "As_min"),
    ("Zone A Int (3.8×5.0) — Bottom Y (span)", 24,  5.11, 209, 188,  78, 353, 9600, 353, "As_min"),
    ("Zone A Int (3.8×5.0) — Top X (support)", 24, 21.25, 209, 188, 325, 353, 9600, 353, "As_min"),
    ("Zone B Balcony South — Bottom X",         27,  4.40, 239, 215,  59, 404,10800, 404, "As_min"),
    ("Zone B Balcony South — Bottom Y",         27,  0.46, 239, 215,   6, 404,10800, 404, "As_min"),
    ("Zone B Balcony South — Top X (support)",  27,  8.63, 239, 215, 115, 404,10800, 404, "As_min"),
    ("Zone C Balcony North — Bottom X",         27,  4.40, 239, 215,  59, 404,10800, 404, "As_min"),
    ("Zone C Balcony North — Bottom Y",         27,  0.46, 239, 215,   6, 404,10800, 404, "As_min"),
    ("Zone C Balcony North — Top X (support)",  27,  8.63, 239, 215, 115, 404,10800, 404, "As_min"),
    ("Zone D Staircase Core — Bottom X",        24,  5.68, 209, 188,  87, 353, 9600, 353, "As_min"),
    ("Zone D Staircase Core — Bottom Y",        24,  1.75, 209, 188,  27, 353, 9600, 353, "As_min"),
    ("Zone D Staircase Core — Top X (support)", 24, 11.18, 209, 188, 171, 353, 9600, 353, "As_min"),
]

for ri, row in enumerate(slab_as, 5):
    loc, t, M, d, z, As_r, As_mn, As_mx, As_des, gov = row
    diam, spacing, As_prov = bar_sel(As_des)
    util = round(As_des / As_prov * 100, 1)
    g_style = WARN if gov == "As_min" else PASS
    u_style = WARN if util > 90 else (PASS if util <= 80 else DATA)
    ws3.write(ri, 1, loc, DATA_L)
    for ci, val in enumerate([t, M, d, z, As_r, As_mn, As_mx, As_des], 2):
        ws3.write(ri, ci, val, DATA)
    ws3.write(ri, 10, gov, g_style)
    ws3.write(ri, 11, f"Φ{diam} @ {spacing}mm", DATA)
    ws3.write(ri, 12, As_prov, DATA)
    ws3.write(ri, 13, f"{util}%", u_style)
    ws3.set_row_height(ri, 16)

# ─── Sheet 2: Beam As ─────────────────────────────────────────
ws4 = wb3.add_sheet("Beam Reinforcement")
ws4.write(1, 1, "PHASE 1 — BEAM REINFORCEMENT SUMMARY (IS 466, fyd = 348 MPa)", TITLE)
ws4.write(2, 1, "Cover = 30mm for beams  |  B-400 longitudinal bars  |  B-400 stirrups", SUBTITLE)

h4 = ["Beam Type", "b×h\n(cm)", "Span\n(m)",
      "M_span\n(kNm)", "As_bot\n(mm²)", "Bottom Bars",
      "M_sup\n(kNm)", "As_top\n(mm²)", "Top Bars",
      "V_Ed\n(kN)", "VRd,c\n(kN)", "Stirrups", "Notes"]
w4 = [22, 8, 7, 10, 10, 22, 10, 10, 22, 9, 9, 16, 28]

for i, (h, w) in enumerate(zip(h4, w4), 1):
    ws4.write(4, i, h, HEADER)
    ws4.set_col_width(i, w)
ws4.set_row_height(4, 40)

beams = [
    ("B-Type 5  (20×50)", "20×50", 5.0, 42.5, 292, 78.3,  539,  85.0, 52.3, "2×Φ8@170mm", "As_bot governed by min"),
    ("B-Type 20 (20×50)", "20×50", 6.5, 62.1, 427, 98.4,  677, 105.0, 52.3, "2×Φ8@135mm", ""),
    ("B-Type 21 (30×50)", "30×50", 5.0, 44.0, 303, 80.0,  550,  90.0, 78.4, "2×Φ8@160mm", ""),
    ("B-Type 22 (30×55)", "30×55", 6.5, 65.0, 404,105.0,  652, 112.0, 88.1, "2×Φ8@140mm", "Critical — max V & M"),
]

for ri, b in enumerate(beams, 5):
    nm, bxh, span, Msp, Asb, Msup, Ast, V, Vrc, stir, note = b
    db, sb, apb = bar_sel(Asb)
    dt, st, apt = bar_sel(Ast)
    shear_ok = V <= Vrc
    v_style = PASS if shear_ok else FAIL
    row_style = WARN if "Critical" in note else DATA
    ws4.write(ri, 1, nm, DATA_L)
    ws4.write(ri, 2, bxh, DATA)
    ws4.write(ri, 3, span, DATA)
    ws4.write(ri, 4, Msp, DATA)
    ws4.write(ri, 5, Asb, DATA)
    ws4.write(ri, 6, f"Φ{db}@{sb}mm ({apb:.0f}mm²)", DATA_L)
    ws4.write(ri, 7, Msup, DATA)
    ws4.write(ri, 8, Ast, DATA)
    ws4.write(ri, 9, f"Φ{dt}@{st}mm ({apt:.0f}mm²)", DATA_L)
    ws4.write(ri, 10, V, v_style)
    ws4.write(ri, 11, Vrc, DATA)
    ws4.write(ri, 12, stir, DATA)
    ws4.write(ri, 13, note, WARN if "Critical" in note else DATA_L)
    ws4.set_row_height(ri, 18)

ws4.write(11, 1,
    "Note: VRd,c = concrete shear capacity without stirrups. All beams require stirrups as V_Ed > VRd,c.", BOLD_RED)

wb3.save("required_As_table.xlsx")
print("✓ required_As_table.xlsx")

print("\n✅ All 3 Excel files generated successfully!")
