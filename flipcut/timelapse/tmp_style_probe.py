#!/usr/bin/env python3
"""Probe: 8 styles over a real plate crop. usage: probe.py <tag> [kinds...]"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from PIL import Image, ImageDraw
import bible_empires as BE
import unit_styles as ST
import unit_sheet as US

HERE = Path(__file__).resolve().parent
tag = sys.argv[1] if len(sys.argv) > 1 else "x"
KINDS = sys.argv[2:] or ["army", "apostle_sea"]
cam = BE.Cam(34.6, 37.4, 33.4)
base = US.plate_base("bible_s1_z8", cam)
cell = 300
W = 40 + len(ST.ORDER) * (cell + 12)
H = 40 + len(KINDS) * (cell + 30)
sheet = Image.new("RGB", (W, H), (12, 15, 20))
d = ImageDraw.Draw(sheet)
for j, kind in enumerate(KINDS):
    for i, st in enumerate(ST.ORDER):
        x0, y0 = 20 + i * (cell + 12), 20 + j * (cell + 30)
        lon, lat = (35.55, 33.2) if kind in ST.SEA_KINDS else (35.05, 32.55)
        cx, cy = cam.px(lon, lat)
        crop = base.crop((int(cx) - cell // 2, int(cy) + 110 - cell,
                          int(cx) + cell - cell // 2, int(cy) + 110)).convert("RGBA")
        ST.draw(crop, kind, st, cell // 2, cell - 40, 1.0, 0.3, (122, 72, 62))
        sheet.paste(crop.convert("RGB"), (x0, y0))
        d.text((x0 + 6, y0 + cell + 6), f"{ST.STYLES[st]['letter']} {st}", fill=(230, 230, 230))
        d.text((x0 + cell - 10, y0 + 6), tag, fill=(255, 240, 120), anchor="ra")
out = HERE / f"out_bible/probe_{tag}.png"
sheet.save(out)
print(out, sheet.size)
