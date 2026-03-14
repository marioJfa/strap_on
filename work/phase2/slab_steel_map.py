"""
Phase 2.1 — Slab Steel Reinforcement Map
Generates an HTML file with embedded SVG showing:
  - Floor plan with slab zones colour-coded by As value
  - Beam outlines
  - Support/column locations
  - Staircase/void openings
  - Reinforcement labels
  - Legend
"""

import math

# ─── Building geometry from GEOIN001.DAT ──────────────────────
# Overall floor extents: X: 0.115 to 23.085 m, Y: 0.0 to 37.738 m
BX0, BY0 = 0.115, 0.0
BX1, BY1 = 23.085, 37.738

# SVG canvas
SCALE = 18        # pixels per metre
MARGIN = 60       # px border

W = int((BX1 - BX0) * SCALE) + 2 * MARGIN
H = int((BY1 - BY0) * SCALE) + 2 * MARGIN

def px(x):
    return MARGIN + (x - BX0) * SCALE

def py(y):
    # Flip Y axis (SVG Y increases downward)
    return H - MARGIN - (y - BY0) * SCALE


# ─── Colour scale (As mm²/m → colour) ────────────────────────
# Green (low As) → Yellow → Orange → Red (high As)
AS_LEVELS = [
    (353,  "#4CAF50", "Φ10@200mm\nAs=393mm²/m"),
    (414,  "#8BC34A", "Φ10@190mm\nAs=413mm²/m"),
    (490,  "#CDDC39", "Φ10@160mm\nAs=491mm²/m"),
    (561,  "#FFC107", "Φ10@140mm\nAs=561mm²/m"),
    (630,  "#FF9800", "Φ12@170mm\nAs=665mm²/m"),
    (800,  "#FF5722", "Φ14@185mm\nAs=835mm²/m"),
]

def as_color(As_value):
    for As, color, _ in AS_LEVELS:
        if As_value <= As:
            return color
    return "#B71C1C"


# ─── Slab zones (from STRAP geometry + analysis results) ──────
# Each zone: (id, label, x0, y0, x1, y1, As_value, description)
# Coordinates in metres, from GEOIN001.DAT node clusters
ZONES = [
    # Main interior slab panels (Zone A, t=24cm)
    {"id":"A1","label":"Zone A\nΦ10@200\n393mm²/m","x0":2.08,"y0":0.0,   "x1":8.855,"y1":5.138, "As":353},
    {"id":"A2","label":"Zone A\nΦ10@140\n554mm²/m","x0":2.08,"y0":5.138,"x1":8.855, "y1":10.685,"As":554},
    {"id":"A3","label":"Zone A\nΦ10@200\n393mm²/m","x0":2.08,"y0":10.685,"x1":8.855,"y1":16.188,"As":353},
    {"id":"A4","label":"Zone A\nΦ10@200\n393mm²/m","x0":2.08,"y0":16.188,"x1":8.855,"y1":20.575,"As":353},
    {"id":"A5","label":"Zone A\nΦ10@200\n393mm²/m","x0":2.08,"y0":20.575,"x1":8.86, "y1":26.128,"As":353},
    {"id":"A6","label":"Zone A\nΦ10@200\n393mm²/m","x0":2.08,"y0":26.128,"x1":8.86, "y1":32.413,"As":353},
    {"id":"A7","label":"Zone A\nΦ10@200\n393mm²/m","x0":8.855,"y0":0.0,  "x1":15.125,"y1":5.138,"As":353},
    {"id":"A8","label":"Zone A\nΦ10@140\n561mm²/m","x0":8.855,"y0":5.138,"x1":15.125,"y1":10.685,"As":561},
    {"id":"A9","label":"Zone A\nΦ10@200\n393mm²/m","x0":8.855,"y0":10.685,"x1":15.125,"y1":16.188,"As":353},
    {"id":"A10","label":"Zone A\nΦ10@200\n393mm²/m","x0":8.86,"y0":16.188,"x1":15.125,"y1":20.575,"As":353},
    {"id":"A11","label":"Zone A\nΦ10@200\n393mm²/m","x0":8.86,"y0":20.575,"x1":15.125,"y1":26.263,"As":353},
    {"id":"A12","label":"Zone A\nΦ10@200\n393mm²/m","x0":8.86,"y0":26.263,"x1":15.125,"y1":32.413,"As":353},
    {"id":"A13","label":"Zone A\nΦ10@140\n561mm²/m","x0":15.125,"y0":0.0, "x1":20.56,"y1":5.308,"As":561},
    {"id":"A14","label":"Zone A\nΦ10@200\n393mm²/m","x0":15.125,"y0":5.308,"x1":20.56,"y1":12.407,"As":353},
    {"id":"A15","label":"Zone A\nΦ10@200\n393mm²/m","x0":15.125,"y0":12.407,"x1":20.56,"y1":19.763,"As":353},
    {"id":"A16","label":"Zone A\nΦ10@200\n393mm²/m","x0":15.125,"y0":19.763,"x1":20.56,"y1":25.302,"As":353},
    {"id":"A17","label":"Zone A\nΦ10@200\n393mm²/m","x0":15.125,"y0":25.302,"x1":20.56,"y1":32.418,"As":353},

    # Balcony / Mir zones (Zone B/C, t=27cm)
    {"id":"B1","label":"Zone B\nΦ10@190\n413mm²/m","x0":20.56,"y0":0.0,   "x1":23.085,"y1":5.308,"As":404},
    {"id":"B2","label":"Zone B\nΦ10@190\n413mm²/m","x0":20.56,"y0":5.308, "x1":23.085,"y1":12.407,"As":404},
    {"id":"B3","label":"Zone B\nΦ10@190\n413mm²/m","x0":20.56,"y0":12.407,"x1":23.085,"y1":19.763,"As":404},
    {"id":"B4","label":"Zone B\nΦ10@190\n413mm²/m","x0":20.56,"y0":19.763,"x1":23.085,"y1":25.302,"As":404},
    {"id":"B5","label":"Zone B\nΦ10@190\n413mm²/m","x0":20.56,"y0":25.302,"x1":23.085,"y1":32.418,"As":404},
    {"id":"C1","label":"Zone C\nΦ10@190\n413mm²/m","x0":0.115,"y0":11.598,"x1":2.08,  "y1":17.128,"As":404},
    {"id":"C2","label":"Zone C\nΦ10@190\n413mm²/m","x0":0.115,"y0":20.575,"x1":2.08,  "y1":26.128,"As":404},
]

# Staircase / void areas (openings — no slab)
VOIDS = [
    {"id":"V1","label":"STAIR\nCORE 1","x0":8.855,"y0":7.218,"x1":12.1,"y1":10.688},
    {"id":"V2","label":"STAIR\nCORE 2","x0":8.86, "y0":21.988,"x1":12.8,"y1":25.038},
    {"id":"V3","label":"LIFT","x0":10.25,"y0":21.988,"x1":12.0,"y1":23.438},
]

# Beam lines (from STRAP PROPERTY BEAMS definitions)
# (x0, y0, x1, y1, label, type)
BEAMS = [
    # Perimeter beams
    (0.115, 0.0, 22.17, 0.0, "B-20/50", "perimeter"),
    (22.17, 0.0, 22.17, 37.738, "B-20/50", "perimeter"),
    (0.115, 37.738, 22.17, 37.738, "B-20/50", "perimeter"),
    (0.115, 0.0, 0.115, 37.738, "B-20/50", "perimeter"),
    # Internal longitudinal beams
    (2.08,  0.0,  2.08,  37.738, "B-20/50", "internal"),
    (8.855, 0.0,  8.855, 35.038, "B-20/50", "internal"),
    (15.125,0.0,  15.125,32.413, "B-30/50", "internal"),
    (20.56, 0.0,  20.56, 32.418, "B-30/55", "internal"),
    # Internal transverse beams
    (0.115, 5.138,  22.17, 5.138,  "B-20/50", "internal"),
    (0.115, 10.685, 22.17, 10.685, "B-20/50", "internal"),
    (0.115, 16.188, 22.17, 16.188, "B-30/50", "internal"),
    (0.115, 20.575, 22.17, 20.575, "B-30/55", "internal"),
    (0.115, 25.302, 22.17, 25.302, "B-30/50", "internal"),
    (0.115, 32.413, 22.17, 32.418, "B-20/50", "internal"),
]

# Columns/supports (from GEOIN001 restraint nodes — key boundary nodes)
COLUMNS = [
    (2.08, 0.0), (8.855, 0.0), (15.125, 0.0), (20.56, 0.0), (22.17, 0.0),
    (2.08, 5.138), (8.855, 5.138), (15.125, 5.138), (20.56, 5.308), (22.17, 5.308),
    (2.08, 10.685), (8.855, 10.685), (15.125, 10.685), (20.56, 12.407), (22.08, 12.407),
    (2.08, 16.188), (8.855, 16.188), (15.125, 16.038), (19.91, 16.048), (22.08, 14.438),
    (2.08, 20.575), (8.86, 20.575), (15.125, 20.063), (22.122, 20.063),
    (2.08, 26.128), (8.86, 26.263), (15.125, 25.302), (22.122, 25.302),
    (2.835, 32.413), (8.86, 32.413), (15.125, 32.413), (20.56, 32.418), (22.17, 32.418),
    (2.84, 37.738), (8.855, 35.038), (13.58, 35.038), (22.17, 34.998),
    (0.115, 11.598), (0.115, 17.128), (0.115, 20.575), (0.115, 26.128),
    (23.085, 5.308), (23.085, 12.407), (23.085, 19.763), (23.085, 25.302), (23.085, 32.418),
]

# ─── Build SVG ────────────────────────────────────────────────

def build_svg():
    parts = []

    # Background
    parts.append(f'<rect x="0" y="0" width="{W}" height="{H}" fill="#F8F8F8" stroke="none"/>')

    # ── Slab zones ─────────────────────────────────────────────
    for z in ZONES:
        x0, y0 = px(z["x0"]), py(z["y1"])   # top-left in SVG
        w = (z["x1"] - z["x0"]) * SCALE
        h = (z["y1"] - z["y0"]) * SCALE
        color = as_color(z["As"])
        parts.append(
            f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{w:.1f}" height="{h:.1f}" '
            f'fill="{color}" fill-opacity="0.65" stroke="#555" stroke-width="0.5"/>'
        )
        # Label
        cx = x0 + w / 2
        cy = y0 + h / 2
        lines = z["label"].split("\n")
        dy = -(len(lines)-1) * 5
        lbl = ''.join(f'<tspan x="{cx:.1f}" dy="10">{l}</tspan>' for l in lines)
        parts.append(
            f'<text x="{cx:.1f}" y="{cy+dy:.1f}" text-anchor="middle" '
            f'font-size="7.5" fill="#111" font-family="Arial">{lbl}</text>'
        )

    # ── Staircase voids ────────────────────────────────────────
    for v in VOIDS:
        x0, y0 = px(v["x0"]), py(v["y1"])
        w = (v["x1"] - v["x0"]) * SCALE
        h = (v["y1"] - v["y0"]) * SCALE
        parts.append(
            f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{w:.1f}" height="{h:.1f}" '
            f'fill="#BDBDBD" stroke="#333" stroke-width="1.5" stroke-dasharray="4,2"/>'
        )
        # Cross-hatch lines
        step = 8
        for i in range(0, int(w) + int(h), step):
            x1 = x0 + min(i, w)
            y1 = y0 + max(0, i - w)
            x2 = x0 + max(0, i - h)
            y2 = y0 + min(i, h)
            parts.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
                         f'stroke="#777" stroke-width="0.5"/>')
        cx = x0 + w/2
        cy = y0 + h/2
        lines = v["label"].split("\n")
        lbl = ''.join(f'<tspan x="{cx:.1f}" dy="11">{l}</tspan>' for l in lines)
        parts.append(f'<text x="{cx:.1f}" y="{cy-5:.1f}" text-anchor="middle" '
                     f'font-size="8" fill="#111" font-weight="bold" font-family="Arial">{lbl}</text>')

    # ── Beams ──────────────────────────────────────────────────
    for bm in BEAMS:
        x0, y0, x1, y1, lbl, btype = bm
        color = "#1A237E" if btype == "perimeter" else "#283593"
        width = "3.0" if btype == "perimeter" else "2.0"
        parts.append(
            f'<line x1="{px(x0):.1f}" y1="{py(y0):.1f}" '
            f'x2="{px(x1):.1f}" y2="{py(y1):.1f}" '
            f'stroke="{color}" stroke-width="{width}"/>'
        )

    # ── Columns ────────────────────────────────────────────────
    cs = 5   # column symbol half-size px
    for cx, cy in COLUMNS:
        x = px(cx)
        y = py(cy)
        parts.append(
            f'<rect x="{x-cs:.1f}" y="{y-cs:.1f}" width="{cs*2}" height="{cs*2}" '
            f'fill="#1B5E20" stroke="#0D3B12" stroke-width="1"/>'
        )

    # ── Dimension lines ────────────────────────────────────────
    # Total width at bottom
    def dim_line(x0, y0, x1, y1, text, horiz=True):
        tick = 6
        parts.append(
            f'<line x1="{x0:.0f}" y1="{y0:.0f}" x2="{x1:.0f}" y2="{y1:.0f}" '
            f'stroke="#444" stroke-width="1" marker-end="url(#arrow)" marker-start="url(#arrow)"/>'
        )
        if horiz:
            parts.append(
                f'<text x="{(x0+x1)/2:.0f}" y="{y0-4:.0f}" text-anchor="middle" '
                f'font-size="8" fill="#333" font-family="Arial">{text}</text>'
            )
        else:
            parts.append(
                f'<text x="{x0-4:.0f}" y="{(y0+y1)/2:.0f}" text-anchor="end" '
                f'font-size="8" fill="#333" font-family="Arial" '
                f'transform="rotate(-90 {x0-4:.0f},{(y0+y1)/2:.0f})">{text}</text>'
            )

    # ── Title block ────────────────────────────────────────────
    title_y = H - 18
    parts.append(
        f'<rect x="0" y="{H-30}" width="{W}" height="30" fill="#1F4E79"/>'
    )
    parts.append(
        f'<text x="10" y="{H-16}" font-size="11" fill="white" font-weight="bold" '
        f'font-family="Arial">SLAB REINFORCEMENT MAP — FLOOR PLAN (BOTTOM X-DIRECTION)</text>'
    )
    parts.append(
        f'<text x="10" y="{H-4}" font-size="8" fill="#BDD7EE" font-family="Arial">'
        f'14-Story RC Building | IS 466 | Netanya | Phase 2.1 | Scale 1:{int(100/SCALE*100)}</text>'
    )

    # ── Axis labels ────────────────────────────────────────────
    for gx in [2.08, 8.855, 15.125, 20.56, 23.085]:
        x = px(gx)
        parts.append(f'<line x1="{x:.0f}" y1="{MARGIN-10}" x2="{x:.0f}" y2="{H-30}" '
                     f'stroke="#CCCCCC" stroke-width="0.5" stroke-dasharray="3,3"/>')
        parts.append(f'<text x="{x:.0f}" y="{MARGIN-14}" text-anchor="middle" '
                     f'font-size="8" fill="#555" font-family="Arial">{gx:.2f}m</text>')

    for gy in [0, 5.138, 10.685, 16.188, 20.575, 25.302, 32.413, 37.738]:
        y = py(gy)
        parts.append(f'<line x1="{MARGIN-10}" y1="{y:.0f}" x2="{W}" y2="{y:.0f}" '
                     f'stroke="#CCCCCC" stroke-width="0.5" stroke-dasharray="3,3"/>')
        parts.append(f'<text x="{MARGIN-12}" y="{y+3:.0f}" text-anchor="end" '
                     f'font-size="8" fill="#555" font-family="Arial">{gy:.2f}m</text>')

    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
        f'viewBox="0 0 {W} {H}">\n'
        '<defs>'
        '<marker id="arrow" markerWidth="6" markerHeight="6" refX="3" refY="3" orient="auto">'
        '<path d="M0,0 L6,3 L0,6 Z" fill="#444"/>'
        '</marker>'
        '</defs>\n'
        + '\n'.join(parts) +
        '\n</svg>'
    )
    return svg


# ─── Legend ───────────────────────────────────────────────────
def build_legend():
    items = [
        ("#4CAF50", "353 mm²/m", "Φ10@200mm (As_min)"),
        ("#8BC34A", "414 mm²/m", "Φ10@190mm"),
        ("#FFC107", "561 mm²/m", "Φ10@140mm — over columns"),
        ("#BDBDBD", "—", "Staircase / Void (no slab)"),
    ]
    rows = ""
    for color, As, desc in items:
        rows += (
            f'<tr><td style="background:{color};width:24px;border:1px solid #ccc">&nbsp;</td>'
            f'<td style="padding:3px 8px">{As}</td>'
            f'<td style="padding:3px 8px">{desc}</td></tr>\n'
        )
    return f"""
    <div style="margin:20px 0">
      <b>Legend — Reinforcement Area As (Bottom X-direction, per metre width)</b>
      <table style="border-collapse:collapse;margin-top:6px;font-size:12px">
        <tr style="background:#1F4E79;color:white">
          <th style="padding:4px 8px">Colour</th>
          <th style="padding:4px 8px">As (mm²/m)</th>
          <th style="padding:4px 8px">Bar Schedule</th>
        </tr>
        {rows}
        <tr><td colspan="3" style="padding:4px 8px;color:#333">
          <b>Beams:</b> Dark blue lines | <b>Columns:</b> Green squares |
          <b>Perimeter:</b> Thick blue line
        </td></tr>
      </table>
    </div>"""


# ─── Generate HTML ────────────────────────────────────────────
svg_content = build_svg()
legend = build_legend()

html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>Phase 2.1 — Slab Reinforcement Map</title>
<style>
  body {{ font-family: Arial, sans-serif; background: #F5F5F5; margin: 0; padding: 20px; }}
  h1 {{ color: #1F4E79; }}
  .info {{ background: #E3F2FD; border-left: 4px solid #1565C0; padding: 10px 16px; margin: 12px 0; }}
  .warn {{ background: #FFF8E1; border-left: 4px solid #FF8F00; padding: 8px 14px; margin: 8px 0; }}
  .drawing-wrap {{ border: 2px solid #1F4E79; display: inline-block; overflow: auto; }}
  @media print {{ body {{ background: white; padding: 0; }} }}
</style>
</head>
<body>
<h1>Phase 2.1 — Slab Reinforcement Map (Bottom X-Direction)</h1>
<div class="info">
  <strong>Project:</strong> 14-Story RC Building | Netanya, Israel<br>
  <strong>Standard:</strong> IS 466 §9.2 | fyd = 348 MPa (B-400 rebar)<br>
  <strong>Source:</strong> mario0.ZIP GEOIN001.DAT + Phase 1 analysis results<br>
  <strong>Slab zones:</strong> Zone A (t=24cm, B-25), Zone B/C (t=27cm, B-25)<br>
  <strong>Drawing:</strong> Plan view showing required bottom reinforcement in X-direction
</div>
<div class="warn">
  ⚠️ LL = 1.47 kN/m² in model — below IS 1225 minimum of 2.0 kN/m² — verify before issue
</div>
{legend}
<br>
<div class="drawing-wrap">
{svg_content}
</div>

<h2 style="margin-top:30px">Reinforcement Schedule Summary</h2>
<table style="border-collapse:collapse;font-size:12px;width:100%;max-width:900px">
  <tr style="background:#1F4E79;color:white">
    <th style="padding:6px 10px">Zone</th>
    <th style="padding:6px 10px">Location</th>
    <th style="padding:6px 10px">Direction</th>
    <th style="padding:6px 10px">M_Ed (kNm/m)</th>
    <th style="padding:6px 10px">As_design (mm²/m)</th>
    <th style="padding:6px 10px">Bar Schedule</th>
    <th style="padding:6px 10px">As_prov (mm²/m)</th>
  </tr>
  <tr style="background:#F1F8E9"><td>Zone A (t=24cm)</td><td>Bottom X — span</td><td>X</td><td>11.89–18.19</td><td>353</td><td><b>Φ10 @ 200mm</b></td><td>393</td></tr>
  <tr><td>Zone A (t=24cm)</td><td>Bottom Y — span</td><td>Y</td><td>5.11–8.97</td><td>353</td><td><b>Φ10 @ 200mm</b></td><td>393</td></tr>
  <tr style="background:#FFF8E1"><td>Zone A (t=24cm)</td><td>Top X — over columns</td><td>X</td><td>21.25–36.25</td><td>353–554</td><td><b>Φ10@200 / Φ10@140</b></td><td>393–561</td></tr>
  <tr style="background:#F1F8E9"><td>Zone B/C (t=27cm)</td><td>Bottom X/Y — span</td><td>X,Y</td><td>0.46–4.40</td><td>404</td><td><b>Φ10 @ 190mm</b></td><td>413</td></tr>
  <tr><td>Zone B/C (t=27cm)</td><td>Top X — over edge beam</td><td>X</td><td>8.63</td><td>404</td><td><b>Φ10 @ 190mm</b></td><td>413</td></tr>
  <tr style="background:#F1F8E9"><td>Zone D (t=24cm)</td><td>Stair core — all</td><td>X,Y</td><td>1.75–11.18</td><td>353</td><td><b>Φ10 @ 200mm</b></td><td>393</td></tr>
</table>

<p style="margin-top:20px;font-size:11px;color:#666">
Generated: 2026-03-13 | Phase 2.1 of 7 | Next: Beam Reinforcement Layout (Phase 2.2)
</p>
</body>
</html>"""

with open("slab_steel_map.html", "w", encoding="utf-8") as f:
    f.write(html)

print("✓ slab_steel_map.html — open in Chrome")
