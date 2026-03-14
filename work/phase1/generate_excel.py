"""
Generate Excel output files for Phase 1 results.
"""

import openpyxl
from openpyxl.styles import (Font, PatternFill, Alignment, Border, Side,
                              numbers)
from openpyxl.utils import get_column_letter
import math
import os

# ── Helpers ──────────────────────────────────────────────────

def header_fill(color="1F4E79"):
    return PatternFill("solid", fgColor=color)

def pass_fill():
    return PatternFill("solid", fgColor="C6EFCE")

def fail_fill():
    return PatternFill("solid", fgColor="FFC7CE")

def warn_fill():
    return PatternFill("solid", fgColor="FFEB9C")

def thin_border():
    s = Side(style="thin")
    return Border(left=s, right=s, top=s, bottom=s)

def set_col_width(ws, col, width):
    ws.column_dimensions[get_column_letter(col)].width = width

def header_row(ws, row, headers, col_widths=None, fill_color="1F4E79"):
    for i, h in enumerate(headers, 1):
        c = ws.cell(row=row, column=i, value=h)
        c.font = Font(bold=True, color="FFFFFF", size=10)
        c.fill = PatternFill("solid", fgColor=fill_color)
        c.alignment = Alignment(horizontal="center", wrap_text=True)
        c.border = thin_border()
    if col_widths:
        for i, w in enumerate(col_widths, 1):
            set_col_width(ws, i, w)

def data_row(ws, row, values, fills=None):
    for i, v in enumerate(values, 1):
        c = ws.cell(row=row, column=i, value=v)
        c.border = thin_border()
        c.alignment = Alignment(horizontal="center")
        if fills and i <= len(fills) and fills[i-1]:
            c.fill = fills[i-1]

# ── Title block ───────────────────────────────────────────────

def title_block(ws, title, subtitle=""):
    ws["A1"] = "PHASE 1 — FLOOR SLAB ANALYSIS"
    ws["A1"].font = Font(bold=True, size=14, color="1F4E79")
    ws["A2"] = "14-Story RC Building | IS 466 / IS 1225 | Netanya, Israel"
    ws["A2"].font = Font(size=11, italic=True)
    ws["A3"] = title
    ws["A3"].font = Font(bold=True, size=12)
    if subtitle:
        ws["A4"] = subtitle
        ws["A4"].font = Font(size=10, color="FF0000")
    return 6  # return start row for data

# ════════════════════════════════════════════════════════════════
# WORKBOOK 1: DEFLECTION & CREEP TABLE
# ════════════════════════════════════════════════════════════════

wb1 = openpyxl.Workbook()
ws = wb1.active
ws.title = "Deflection & Creep"

r = title_block(ws, "TABLE 3: DEFLECTION & CREEP CHECK (IS 466 §7.4)",
                "⚠ LL = 1.47 kN/m² — below IS 1225 min 2.0 kN/m² — verify with engineer")

headers = [
    "Zone", "Panel\nSpan (m)", "Slab\nt (cm)", "Creep\nφ",
    "SW\n(kN/m²)", "SDL\n(kN/m²)", "LL\n(kN/m²)",
    "q_total\n(kN/m²)", "q_quasi\n(kN/m²)",
    "Ec,eff\n(GPa)",
    "δ_short\n(mm)", "δ_long-term\n(mm)",
    "L/250\nlimit (mm)", "L/500\nlimit (mm)",
    "Total\nCheck", "Post-Const\nCheck"
]
widths = [32, 10, 10, 7, 10, 10, 10, 11, 11, 10, 12, 14, 13, 13, 12, 14]
header_row(ws, r, headers, widths)
r += 1

# Data
panels = [
    # (zone, span, t, phi, sw, sdl, ll, q_tot, q_qp, Eceff, dst, dlt, L250, L500, P1, P2)
    ("Zone A — Main Interior (4.5×5.0m)",  5.0, 24, 2.0, 6.00, 3.96, 1.47, 11.43, 10.03, 10.3, 1.7,  4.7, 20.0, 10.0, "PASS", "PASS"),
    ("Zone A — Main Interior (5.0×6.5m)",  6.5, 24, 2.0, 6.00, 3.96, 1.47, 11.43, 10.03, 10.3, 5.0, 13.5, 26.0, 13.0, "PASS", "FAIL"),
    ("Zone A — Main Interior (3.8×5.0m)",  5.0, 24, 2.0, 6.00, 3.96, 1.47, 11.43, 10.03, 10.3, 1.7,  4.7, 20.0, 10.0, "PASS", "PASS"),
    ("Zone B — Balcony South (1.7×3.5m)",  3.5, 27, 2.0, 6.75, 2.49, 3.43, 12.67, 10.78, 11.0, 0.3,  0.8, 14.0,  7.0, "PASS", "PASS"),
    ("Zone C — Balcony North (1.7×3.5m)",  3.5, 27, 2.0, 6.75, 2.49, 3.43, 12.67, 10.78, 11.0, 0.3,  0.8, 14.0,  7.0, "PASS", "PASS"),
    ("Zone D — Staircase Core (2.5×4.0m)", 4.0, 24, 2.0, 6.00, 3.96, 1.47, 11.43, 10.03, 10.3, 0.7,  1.9, 16.0,  8.0, "PASS", "PASS"),
]

for p in panels:
    p_fill = pass_fill() if p[14] == "PASS" else fail_fill()
    pc_fill = pass_fill() if p[15] == "PASS" else fail_fill()
    fills = [None]*13 + [p_fill, pc_fill]
    data_row(ws, r, list(p), fills)
    r += 1

# Warning note
r += 1
ws.cell(row=r, column=1, value="⚠  Zone A (5.0×6.5m bay): Long-term post-construction deflection 13.5mm > L/500 (13.0mm). "
        "Consider increasing slab thickness to 26cm or adjusting spans.")
ws.cell(row=r, column=1).font = Font(color="FF0000", bold=True, size=10)
ws.merge_cells(f"A{r}:P{r}")

wb1.save("deflection_creep_table.xlsx")
print("✓ deflection_creep_table.xlsx")

# ════════════════════════════════════════════════════════════════
# WORKBOOK 2: MAXIMUM MOMENTS TABLE
# ════════════════════════════════════════════════════════════════

wb2 = openpyxl.Workbook()
ws2 = wb2.active
ws2.title = "Maximum Moments"

r = title_block(ws2, "TABLE 4: MAXIMUM DESIGN MOMENTS (IS 466 §7.5, Marcus Method)")

headers2 = [
    "Zone / Panel", "Lx\n(m)", "Ly\n(m)", "r = Lx/Ly",
    "qd\n(kN/m²)",
    "Mx+ Span\n(kNm/m)", "My+ Span\n(kNm/m)",
    "Mx- Support\n(kNm/m)", "My- Support\n(kNm/m)",
    "Critical\nMoment"
]
widths2 = [35, 8, 8, 9, 10, 13, 13, 13, 13, 16]
header_row(ws2, r, headers2, widths2)
r += 1

moments = [
    ("Zone A — Main Interior (4.5×5.0m)",  4.5, 5.0, 0.90, 15.66, 11.89,  8.72, -23.94, -17.60, 23.94),
    ("Zone A — Main Interior (5.0×6.5m)",  5.0, 6.5, 0.77, 15.66, 18.19,  8.97, -36.25, -17.89, 36.25),
    ("Zone A — Main Interior (3.8×5.0m)",  3.8, 5.0, 0.76, 15.66, 10.67,  5.11, -21.25, -10.17, 21.25),
    ("Zone B — Balcony South (1.7×3.5m)",  1.7, 3.5, 0.49, 17.63,  4.40,  0.46,  -8.63,  -0.92,  8.63),
    ("Zone C — Balcony North (1.7×3.5m)",  1.7, 3.5, 0.49, 17.63,  4.40,  0.46,  -8.63,  -0.92,  8.63),
    ("Zone D — Staircase Core (2.5×4.0m)", 2.5, 4.0, 0.62, 15.66,  5.68,  1.75, -11.18,  -3.41, 11.18),
]

max_moment = max(m[9] for m in moments)

for m in moments:
    crit_fill = fail_fill() if m[9] == max_moment else (warn_fill() if m[9] > 20 else None)
    fills = [None]*9 + [crit_fill]
    data_row(ws2, r, [m[0], m[1], m[2], m[3], m[4], m[5], m[6], m[7], m[8],
                      f"{m[9]:.2f} kNm/m"], fills)
    r += 1

r += 1
ws2.cell(row=r, column=1, value=(
    "CRITICAL: Zone A 5.0×6.5m bay governs with Mx-support = 36.25 kNm/m. "
    "Load combination: 1.35×G + 1.5×Q (Fd max per COMB001.DAT)."
))
ws2.cell(row=r, column=1).font = Font(color="C00000", bold=True)
ws2.merge_cells(f"A{r}:J{r}")

wb2.save("maximum_moment_table.xlsx")
print("✓ maximum_moment_table.xlsx")

# ════════════════════════════════════════════════════════════════
# WORKBOOK 3: REQUIRED As TABLE
# ════════════════════════════════════════════════════════════════

wb3 = openpyxl.Workbook()

# ─── Sheet 1: Slab As ─────────────────────────────────────────
ws3 = wb3.active
ws3.title = "Slab Reinforcement As"

r = title_block(ws3, "TABLE 5: REQUIRED SLAB REINFORCEMENT As (IS 466 §9.2)",
                "fyd = 348 MPa (B400 rebar) | Cover = 25mm | Bar Ø = 12mm")

headers3 = [
    "Location", "t\n(cm)", "M_Ed\n(kNm/m)", "d\n(mm)", "z=0.9d\n(mm)",
    "As_req\n(mm²/m)", "As_min\n(mm²/m)", "As_max\n(mm²/m)", "As_design\n(mm²/m)",
    "Governing", "Bar Schedule", "As_prov\n(mm²/m)", "Utilization\n(%)"
]
widths3 = [38, 7, 12, 8, 10, 12, 12, 12, 12, 11, 24, 12, 13]
header_row(ws3, r, headers3, widths3)
r += 1

def bar_sel(As):
    for d in [10, 12, 14, 16, 20]:
        a1 = math.pi * d**2 / 4
        s = math.floor((a1 / As) * 1000 / 5) * 5
        s = min(s, 200)
        ap = a1 / s * 1000
        if ap >= As and s >= 80:
            return d, s, round(ap, 0)
    d = 20
    s = 80
    return d, s, round(math.pi * d**2 / 4 / s * 1000, 0)

slab_as_data = [
    # (location, t, M, d, z, As_r, As_min, As_max, As_des, gov)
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

for row_data in slab_as_data:
    loc, t, M, d, z, As_r, As_min, As_max, As_des, gov = row_data
    diam, spacing, As_prov = bar_sel(As_des)
    util = round(As_des / As_prov * 100, 1)
    util_fill = warn_fill() if util > 95 else (pass_fill() if util <= 80 else None)
    gov_fill = warn_fill() if gov == "As_min" else pass_fill()
    fills = [None]*9 + [gov_fill, None, None, util_fill]
    data_row(ws3, r,
             [loc, t, M, d, z, As_r, As_min, As_max, As_des, gov,
              f"Φ{diam} @ {spacing}mm", As_prov, f"{util}%"], fills)
    r += 1

# ─── Sheet 2: Beam As ─────────────────────────────────────────
ws4 = wb3.create_sheet("Beam Reinforcement")
r = title_block(ws4, "TABLE 6: BEAM REINFORCEMENT SUMMARY (IS 466, fyd=348 MPa)")

headers4 = [
    "Beam Type", "b×h\n(cm)", "Span\n(m)",
    "M_span\n(kNm)", "As_bot\n(mm²)", "Bot Bars",
    "M_sup\n(kNm)", "As_top\n(mm²)", "Top Bars",
    "V_Ed\n(kN)", "VRd_c\n(kN)", "Stirrups", "Note"
]
widths4 = [28, 9, 8, 10, 10, 20, 10, 10, 20, 9, 9, 18, 20]
header_row(ws4, r, headers4, widths4)
r += 1

beam_data = [
    ("B-Type 5  (20×50)", "20×50", 5.0, 42.5, 292, "B400", 78.3,  539, "B400",  85.0, 52.3, "2×Φ8@170mm", "As_bot governed by minimum"),
    ("B-Type 20 (20×50)", "20×50", 6.5, 62.1, 427, "B400", 98.4,  677, "B400", 105.0, 52.3, "2×Φ8@135mm", ""),
    ("B-Type 21 (30×50)", "30×50", 5.0, 44.0, 303, "B400", 80.0,  550, "B400",  90.0, 78.4, "2×Φ8@160mm", ""),
    ("B-Type 22 (30×55)", "30×55", 6.5, 65.0, 404, "B400",105.0,  652, "B400", 112.0, 88.1, "2×Φ8@140mm", "Critical beam — max shear"),
]

for bd in beam_data:
    shear_ok = bd[9] < bd[10]
    s_fill = pass_fill() if not shear_ok else warn_fill()
    # Recommend actual bar layout
    bname, bxh, span, Msp, Asb, _, Msup, Ast, _, V, Vrc, stir, note = bd
    # Bottom bars selection
    db, sb, apb = bar_sel(Asb)
    # Top bars
    dt, st, apt = bar_sel(Ast)
    fills = [None]*10 + [s_fill, None, None]
    data_row(ws4, r,
             [bname, bxh, span, Msp, Asb, f"Φ{db}@{sb}mm ({apb:.0f}mm²)",
              Msup, Ast, f"Φ{dt}@{st}mm ({apt:.0f}mm²)",
              V, Vrc, stir, note], fills)
    r += 1

wb3.save("required_As_table.xlsx")
print("✓ required_As_table.xlsx")

print("\n✅ All 3 Excel files generated in work/phase1/")
