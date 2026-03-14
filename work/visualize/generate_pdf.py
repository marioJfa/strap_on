"""
Generate PDF report from STRAP results + color maps.
"""

import os, csv, math
from reportlab.lib.pagesizes import A3, landscape
from reportlab.lib import colors
from reportlab.lib.units import cm, mm
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Image,
                                 Table, TableStyle, PageBreak, HRFlowable)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.platypus.flowables import KeepTogether

BASE = os.path.join(os.path.dirname(__file__), "..")
EXP  = os.path.join(BASE, "exported")
MAPS = os.path.join(BASE, "visualize", "maps")
OUT  = os.path.join(BASE, "visualize")

PAGE = landscape(A3)
W, H = PAGE

# ─── Styles ───────────────────────────────────────────────────
styles = getSampleStyleSheet()

def style(name="Normal", **kw):
    s = styles[name].clone(name + str(id(kw)))
    for k, v in kw.items():
        setattr(s, k, v)
    return s

TITLE  = style("Heading1", fontSize=22, textColor=colors.HexColor("#1F4E79"),
               spaceAfter=6, alignment=TA_CENTER)
H2     = style("Heading2", fontSize=14, textColor=colors.HexColor("#2E75B6"),
               spaceBefore=12, spaceAfter=4)
H3     = style("Heading3", fontSize=11, textColor=colors.HexColor("#1F4E79"),
               spaceBefore=8, spaceAfter=3)
BODY   = style("Normal", fontSize=9, leading=13)
SMALL  = style("Normal", fontSize=8, leading=11, textColor=colors.HexColor("#444444"))
WARN   = style("Normal", fontSize=9, leading=13, textColor=colors.HexColor("#9C0006"),
               backColor=colors.HexColor("#FFC7CE"))
NOTE   = style("Normal", fontSize=9, leading=13, textColor=colors.HexColor("#7d5f00"),
               backColor=colors.HexColor("#FFEB9C"))
CAP    = style("Normal", fontSize=9, alignment=TA_CENTER, textColor=colors.HexColor("#333"))

def tbl_style(header_color="#1F4E79"):
    return TableStyle([
        ("BACKGROUND", (0,0), (-1,0), colors.HexColor(header_color)),
        ("TEXTCOLOR",  (0,0), (-1,0), colors.white),
        ("FONTNAME",   (0,0), (-1,0), "Helvetica-Bold"),
        ("FONTSIZE",   (0,0), (-1,-1), 8),
        ("ALIGN",      (0,0), (-1,-1), "CENTER"),
        ("ALIGN",      (0,1), (0,-1), "LEFT"),
        ("GRID",       (0,0), (-1,-1), 0.4, colors.HexColor("#CCCCCC")),
        ("ROWBACKGROUNDS", (0,1), (-1,-1),
         [colors.white, colors.HexColor("#F2F9FF")]),
        ("TOPPADDING",    (0,0), (-1,-1), 3),
        ("BOTTOMPADDING", (0,0), (-1,-1), 3),
    ])

# ─── Load summary stats ───────────────────────────────────────
def load_slab_stats():
    rows = []
    with open(os.path.join(EXP, "slab_moments.csv")) as f:
        header = None
        for line in f:
            line = line.strip()
            if line.startswith("SLAB_MOMENTS_ENVELOPE"): continue
            if line.startswith("ELE_NO"):
                header = [h.strip() for h in line.split(",")]
                continue
            if header:
                p = line.split(",")
                try:
                    rows.append({header[i]: float(p[i].strip())
                                 for i in range(len(header)) if i < len(p)})
                except: pass
    if not rows: return {}
    keys = [k for k in rows[0] if k != "ELE_NO"]
    stats = {}
    for k in keys:
        vals = [r[k] for r in rows if k in r]
        stats[k] = {"min": min(vals), "max": max(vals),
                    "mean": sum(vals)/len(vals), "n": len(vals)}
    return stats

def load_reaction_stats():
    rows = []
    with open(os.path.join(EXP, "reactions.csv")) as f:
        header = None
        for line in f:
            line = line.strip()
            if line == "REACTIONS_BY_COMBINATION": break
            if line.startswith("REACTIONS_"): continue
            if line.startswith("NODE_NO"):
                header = [h.strip() for h in line.split(",")]
                continue
            if header:
                p = line.split(",")
                try:
                    rows.append({header[i]: float(p[i].strip())
                                 for i in range(len(header)) if i < len(p)})
                except: pass
    if not rows: return {}
    keys = [k for k in rows[0] if k != "NODE_NO"]
    return {k: {"min": min(r[k] for r in rows if k in r),
                "max": max(r[k] for r in rows if k in r)}
            for k in keys}

def load_beam_stats():
    rows = []
    with open(os.path.join(EXP, "beam_forces.csv")) as f:
        header = None
        for line in f:
            line = line.strip()
            if line == "BEAM_FORCES_BY_COMBINATION": break
            if line.startswith("BEAM_"): continue
            if line.startswith("BEAM_NO"):
                header = [h.strip() for h in line.split(",")]
                continue
            if header:
                p = line.split(",")
                try:
                    rows.append({header[i]: float(p[i].strip())
                                 for i in range(len(header)) if i < len(p)})
                except: pass
    if not rows: return {}
    return {"n_beams": len(rows),
            "M3_max": max(r.get("M3_max",0) for r in rows),
            "M3_min": min(r.get("M3_min",0) for r in rows),
            "V3_max": max(r.get("V3_max",0) for r in rows),
            "AX_max": max(r.get("AX_max",0) for r in rows)}

# ─── Map image helper ─────────────────────────────────────────
def map_img(fname, width=24*cm):
    path = os.path.join(MAPS, fname)
    if os.path.exists(path):
        return Image(path, width=width, height=width*1.4)
    return Paragraph(f"[image not found: {fname}]", SMALL)

# ─── Build document ───────────────────────────────────────────
def build():
    path = os.path.join(OUT, "STRAP_Results_Report.pdf")
    doc = SimpleDocTemplate(path, pagesize=PAGE,
                            leftMargin=1.5*cm, rightMargin=1.5*cm,
                            topMargin=1.5*cm, bottomMargin=1.5*cm)

    story = []

    # ── Cover page ────────────────────────────────────────────
    story += [
        Spacer(1, 2*cm),
        Paragraph("STRUCTURAL ANALYSIS REPORT", TITLE),
        Paragraph("14-Story RC Building — Floor Slab Analysis", style("Heading2",
            fontSize=16, alignment=TA_CENTER, textColor=colors.HexColor("#2E75B6"))),
        Spacer(1, 0.5*cm),
        HRFlowable(width="100%", thickness=2, color=colors.HexColor("#1F4E79")),
        Spacer(1, 0.5*cm),
    ]

    cover_data = [
        ["Project", "14-Story RC Building, Netanya, Israel"],
        ["Standard", "IS 466 (RC Design) | IS 1225 (Loads) | IS 413 (Seismic)"],
        ["Software", "ATIR STRAP (FEM) — mario0 floor model"],
        ["Date", "2026-03-14"],
        ["Status", "Phase 1 Complete — Real FEM Results"],
        ["Source files", "slab_moments.csv, beam_forces.csv, reactions.csv, deflections.csv"],
    ]
    story.append(Table(cover_data, colWidths=[5*cm, 22*cm],
                       style=TableStyle([
                           ("FONTNAME", (0,0), (0,-1), "Helvetica-Bold"),
                           ("FONTSIZE", (0,0), (-1,-1), 10),
                           ("GRID",     (0,0), (-1,-1), 0.3, colors.HexColor("#CCCCCC")),
                           ("ROWBACKGROUNDS", (0,0), (-1,-1),
                            [colors.HexColor("#E3F2FD"), colors.white]),
                           ("TOPPADDING", (0,0), (-1,-1), 5),
                           ("BOTTOMPADDING", (0,0), (-1,-1), 5),
                       ])))

    story += [Spacer(1, 1*cm),
              Paragraph("⚠  Live load in model = 1.47 kN/m² — below IS 1225 minimum of 2.0 kN/m². Verify with engineer.", WARN),
              PageBreak()]

    # ── Section 1: Summary statistics ─────────────────────────
    story.append(Paragraph("1. Results Summary", H2))
    slab = load_slab_stats()
    reac = load_reaction_stats()
    beam = load_beam_stats()

    if slab:
        story.append(Paragraph("1.1 Slab Moments — Envelope (all load combinations)", H3))
        sm_data = [["Result", "Min (kNm/m)", "Max (kNm/m)", "Mean (kNm/m)", "Governs"]]
        for key, label in [
            ("MX_min", "Mx Hogging (top steel X)"),
            ("MX_max", "Mx Sagging (bot steel X)"),
            ("MY_min", "My Hogging (top steel Y)"),
            ("MY_max", "My Sagging (bot steel Y)"),
            ("MXY_max","Mxy Twisting"),
        ]:
            if key in slab:
                s = slab[key]
                gov = "⚠ Critical" if abs(s["min"]) > 40 or abs(s["max"]) > 40 else ""
                sm_data.append([label, f"{s['min']:.2f}", f"{s['max']:.2f}",
                                 f"{s['mean']:.2f}", gov])
        story.append(Table(sm_data, colWidths=[7*cm,4*cm,4*cm,4*cm,4*cm],
                           style=tbl_style()))

    if slab:
        story.append(Paragraph("1.2 Required Reinforcement — STRAP Design (IS 466)", H3))
        as_data = [["Direction", "Min (cm²/m)", "Max (cm²/m)", "Mean (cm²/m)"]]
        for key, label in [
            ("ASX_top","Top X (hogging)"), ("ASY_top","Top Y (hogging)"),
            ("ASX_bot","Bottom X (sagging)"), ("ASY_bot","Bottom Y (sagging)"),
        ]:
            if key in slab:
                s = slab[key]
                as_data.append([label, f"{s['min']:.2f}", f"{s['max']:.2f}", f"{s['mean']:.2f}"])
        story.append(Table(as_data, colWidths=[7*cm,5*cm,5*cm,5*cm],
                           style=tbl_style("#276221")))

    if reac:
        story.append(Paragraph("1.3 Support Reactions — Envelope", H3))
        r_data = [["Reaction", "Min (kN / kNm)", "Max (kN / kNm)"]]
        for key, label in [
            ("FZ_max","Fz max (compression)"), ("FZ_min","Fz min"),
            ("FX_max","Fx max"), ("FY_max","Fy max"),
        ]:
            if key in reac:
                r_data.append([label, f"{reac[key]['min']:.1f}", f"{reac[key]['max']:.1f}"])
        story.append(Table(r_data, colWidths=[7*cm,5*cm,5*cm],
                           style=tbl_style("#7B3F00")))

    if beam:
        story.append(Paragraph("1.4 Beam Forces — Envelope", H3))
        b_data = [["Parameter", "Value (kN or kNm)"],
                  ["No. of beams analysed", str(beam.get("n_beams","—"))],
                  ["M3 max sagging", f"{beam.get('M3_max',0):.1f}"],
                  ["M3 max hogging", f"{beam.get('M3_min',0):.1f}"],
                  ["V3 max shear",   f"{beam.get('V3_max',0):.1f}"],
                  ["AX max axial",   f"{beam.get('AX_max',0):.1f}"],]
        story.append(Table(b_data, colWidths=[9*cm,8*cm],
                           style=tbl_style("#1A237E")))

    story.append(PageBreak())

    # ── Section 2: Color maps ──────────────────────────────────
    MAP_W = 18*cm

    maps = [
        ("2. Slab Bending Moments",
         [("slab_mx_min.png",  "Fig 2.1 — Mx Hogging (min envelope) [kNm/m]\nRed = high hogging over columns, Blue = low"),
          ("slab_mx_max.png",  "Fig 2.2 — Mx Sagging (max envelope) [kNm/m]\nGreen = low, Red = high sagging at midspan"),
          ("slab_my_min.png",  "Fig 2.3 — My Hogging (min envelope) [kNm/m]"),
          ("slab_my_max.png",  "Fig 2.4 — My Sagging (max envelope) [kNm/m]"),
          ("slab_mxy_max.png", "Fig 2.5 — Mxy Twisting moment [kNm/m]"),
         ]),
        ("3. Required Reinforcement Areas (STRAP IS 466 Design)",
         [("slab_asx_top.png", "Fig 3.1 — As Top X-direction [cm²/m] (hogging over supports)"),
          ("slab_asy_top.png", "Fig 3.2 — As Top Y-direction [cm²/m]"),
          ("slab_asx_bot.png", "Fig 3.3 — As Bottom X-direction [cm²/m] (sagging at midspan)"),
          ("slab_asy_bot.png", "Fig 3.4 — As Bottom Y-direction [cm²/m]"),
         ]),
        ("4. Deflections",
         [("deflections_vertical.png",  "Fig 4.1 — Vertical deflection DX3 (envelope) [m]\nMax deflection shown — check L/250 limits"),
          ("deflections_horizontal.png","Fig 4.2 — Horizontal deflection DX1 [m]"),
         ]),
        ("5. Support Reactions",
         [("reactions_Fz_max.png", "Fig 5.1 — Vertical reaction Fz max [kN]\nLargest circles = heaviest columns"),
          ("reactions_Fz_min.png", "Fig 5.2 — Vertical reaction Fz min [kN]"),
         ]),
    ]

    for section_title, items in maps:
        story.append(Paragraph(section_title, H2))
        # 2 maps per row
        for i in range(0, len(items), 2):
            pair = items[i:i+2]
            cells = []
            for fname, caption in pair:
                img = map_img(fname, width=MAP_W)
                cells.append([img, Paragraph(caption, CAP)])
            if len(cells) == 1:
                cells.append(["", ""])
            row = [[cells[0][0], cells[1][0]],
                   [cells[0][1], cells[1][1]]]
            t = Table(row, colWidths=[MAP_W+1*cm, MAP_W+1*cm])
            t.setStyle(TableStyle([
                ("ALIGN",  (0,0), (-1,-1), "CENTER"),
                ("VALIGN", (0,0), (-1,-1), "TOP"),
                ("TOPPADDING",    (0,0), (-1,-1), 4),
                ("BOTTOMPADDING", (0,0), (-1,-1), 4),
            ]))
            story.append(t)
            story.append(Spacer(1, 0.3*cm))
        story.append(PageBreak())

    # ── Section 6: Notes ──────────────────────────────────────
    story.append(Paragraph("6. Engineer's Notes", H2))
    notes = [
        "Live load in model: 1.47 kN/m² — 26% below IS 1225 minimum of 2.0 kN/m². Must be corrected before construction issue.",
        "Max Mx hogging: 63.77 kNm/m (over columns). Max sagging: 80.44 kNm/m. STRAP AS values used for design.",
        "Max vertical deflection: 97.9 cm — this is the envelope over ALL load combinations. Check per-combination (Fsus) for SLS.",
        "Support reactions up to 830 kN (Fz max). Uplift observed at some nodes — check seismic combinations.",
        "Next steps: Phase 3 (BEAMD critical beams) | Phase 4 (full building seismic) | Phase 5 (foundation design).",
    ]
    for i, note in enumerate(notes, 1):
        story.append(Paragraph(f"{i}. {note}", NOTE if i == 1 else BODY))
        story.append(Spacer(1, 0.2*cm))

    doc.build(story)
    print(f"✓ PDF saved: {path}")
    return path

if __name__ == "__main__":
    print("Building PDF report...")
    build()
