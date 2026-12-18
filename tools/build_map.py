# SPDX-License-Identifier: GPL-3.0-or-later
# Copyleft 🄯 2026 ISL and contributors
"""Draw the schematic student map of Hannover (handbook/images/hannover-student-map.svg).

Usage: python3 tools/build_map.py

The map is an overview only (not to scale, not for navigation): numbered dots on a
simplified city outline. Each number matches the table on the map page; the table
links to Google Maps for the real route. Labels are Latin so the same file is used in
both handbook repositories. To add a place, add a line to PLACES and a row to the table.
"""
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "handbook" / "images" / "hannover-student-map.svg"
W, H = 920, 670
LON0, LON1, LAT0, LAT1 = 9.66, 9.85, 52.405, 52.32


def xy(lat, lon):
    return round((lon - LON0) / (LON1 - LON0) * W, 1), round((LAT0 - lat) / (LAT0 - LAT1) * H, 1)


def poly(points, **attrs):
    pts = " ".join("%s,%s" % xy(*p) for p in points)
    extra = " ".join(f'{k.replace("_", "-")}="{v}"' for k, v in attrs.items())
    return f'<polygon points="{pts}" {extra}/>'


COLORS = {"free": "#2e8b57", "culture": "#7b4fb3", "locals": "#2b6cb0", "campus": "#d97706", "base": "#4b5563"}
# id, label, lat, lon, category, nudge (dx, dy), label side
PLACES = [
    (1, "LUH Campus (Welfengarten)", 52.3813, 9.7176, "campus", (0, 0), "r"),
    (2, "Hauptbahnhof", 52.3766, 9.7410, "base", (0, 0), "r"),
    (3, "Altstadt / Marktkirche", 52.3723, 9.7339, "free", (-6, 2), "l"),
    (4, "Neues Rathaus + Maschpark", 52.3669, 9.7378, "culture", (-2, 6), "t"),
    (5, "Landesmuseum", 52.3662, 9.7405, "culture", (12, 4), "r"),
    (6, "Sprengel Museum", 52.3568, 9.7379, "culture", (0, 0), "l"),
    (7, "Maschsee", 52.3470, 9.7430, "free", (0, 0), "r"),
    (8, "Eilenriede", 52.3800, 9.7900, "free", (0, 0), "r"),
    (9, "Herrenhaeuser Gaerten", 52.3903, 9.6945, "free", (0, 0), "r"),
    (10, "Stadtbibliothek (Sprachcafe)", 52.3632, 9.7447, "locals", (6, 6), "r"),
    (11, "Freizeitheim Linden", 52.3650, 9.7120, "locals", (0, 0), "l"),
    (12, "Freizeitheim Vahrenwald", 52.3930, 9.7370, "locals", (0, 0), "r"),
    (13, "KroKuS Kronsberg", 52.3350, 9.8120, "locals", (0, 0), "l"),
]

out = [
    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t d">',
    '<title id="t">Schematic student map of Hannover</title>',
    '<desc id="d">Numbered places for students: free outdoor places, museums and culture, places to meet locals, campus. Not to scale.</desc>',
    f'<rect width="{W}" height="{H}" fill="#f4efe4"/>',
    # parks and lakes
    poly([(52.395, 9.760), (52.398, 9.800), (52.385, 9.835), (52.365, 9.825), (52.362, 9.785), (52.372, 9.765), (52.385, 9.757)], fill="#cfe8c3"),
    poly([(52.3955, 9.686), (52.3955, 9.703), (52.3855, 9.703), (52.3855, 9.686)], fill="#cfe8c3"),
    poly([(52.3565, 9.737), (52.3565, 9.748), (52.350, 9.752), (52.342, 9.751), (52.340, 9.743), (52.345, 9.737), (52.352, 9.734)], fill="#a9d3ee"),
]
leine = [(52.320, 9.716), (52.340, 9.722), (52.357, 9.726), (52.368, 9.728), (52.376, 9.727), (52.385, 9.716), (52.395, 9.702), (52.405, 9.692)]
out.append('<polyline points="%s" fill="none" stroke="#a9d3ee" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>' % " ".join("%s,%s" % xy(*p) for p in leine))
# districts
for name, lat, lon in [("Mitte", 52.3705, 9.7420), ("Nordstadt", 52.3870, 9.7270), ("Linden", 52.3590, 9.7080), ("List", 52.3960, 9.7600),
                       ("Suedstadt", 52.3530, 9.7620), ("Oststadt", 52.3740, 9.7700), ("Doehren", 52.3300, 9.7620)]:
    x, y = xy(lat, lon)
    out.append(f'<text x="{x}" y="{y}" font-family="sans-serif" font-size="15" fill="#9a8f78" font-style="italic" text-anchor="middle">{name}</text>')
x, y = xy(52.3865, 9.7120)
out.append(f'<text x="{x-12}" y="{y-6}" font-family="sans-serif" font-size="12" fill="#4a86b0" font-style="italic" text-anchor="end">Leine</text>')
for n, label, lat, lon, cat, (dx, dy), side in PLACES:
    x, y = xy(lat, lon)
    x, y = x + dx, y + dy
    col = COLORS[cat]
    tx = x + 20 if side == "r" else x - 20 if side == "l" else x
    ty = y - 22 if side == "t" else y + 5
    anchor = {"r": "start", "l": "end", "t": "middle"}[side]
    out.append(f'<text x="{tx}" y="{ty}" font-family="sans-serif" font-size="17" font-weight="600" fill="#222" text-anchor="{anchor}" stroke="#f4efe4" stroke-width="4" paint-order="stroke">{label}</text>')
    out.append(f'<circle cx="{x}" cy="{y}" r="15" fill="{col}" stroke="#fff" stroke-width="2.5"/>')
    out.append(f'<text x="{x}" y="{y+6}" font-family="sans-serif" font-size="15" font-weight="700" fill="#fff" text-anchor="middle">{n}</text>')
out.append(f'<text x="{W-12}" y="{H-12}" font-family="sans-serif" font-size="12" fill="#6b6455" text-anchor="end">Schematic, not to scale · use the Google Maps links for routes</text>')
out.append("</svg>")
OUT.write_text("\n".join(out) + "\n", encoding="utf-8")
print("wrote", OUT)
