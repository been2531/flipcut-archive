#!/usr/bin/env python3
"""Emblem legibility probe — coin-size variants side by side."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import math
from PIL import Image, ImageDraw
import unit_styles as ST

HERE = Path(__file__).resolve().parent


def coin_with(fn, R=120):
    W = H = 2 * R + 40
    img = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(img)
    cx = cy = W / 2
    fn(d, cx, cy, R)
    return img


def v_shield_spears(d, cx, cy, R):
    Wd = max(2, int(R * 0.10))
    for s in (1, -1):
        d.line([(cx - 0.78 * R * s, cy + 0.80 * R), (cx + 0.62 * R * s, cy - 0.86 * R)], fill=255, width=int(Wd * 0.9))
        d.polygon([(cx + 0.66 * R * s, cy - 0.94 * R), (cx + 0.40 * R * s, cy - 0.72 * R),
                   (cx + 0.52 * R * s, cy - 0.56 * R)], fill=255)
    d.ellipse([cx - 0.50 * R, cy - 0.50 * R, cx + 0.50 * R, cy + 0.50 * R], fill=255)
    d.ellipse([cx - 0.36 * R, cy - 0.36 * R, cx + 0.36 * R, cy + 0.36 * R], fill=0)
    d.ellipse([cx - 0.12 * R, cy - 0.12 * R, cx + 0.12 * R, cy + 0.12 * R], fill=255)


def v_helmet_poly(d, cx, cy, R):
    Wd = max(2, int(R * 0.09))
    d.line([(cx - 0.60 * R, cy + 0.92 * R), (cx + 0.34 * R, cy - 0.80 * R)], fill=255, width=Wd)
    d.polygon([(cx + 0.38 * R, cy - 0.92 * R), (cx + 0.14 * R, cy - 0.66 * R),
               (cx + 0.32 * R, cy - 0.56 * R)], fill=255)
    pts = [(-0.44, 0.34), (-0.50, 0.02), (-0.44, -0.24), (-0.26, -0.40), (0.02, -0.44),
           (0.18, -0.34), (0.24, -0.10), (0.20, 0.06), (0.08, 0.10), (0.10, 0.40),
           (0.18, 0.46), (-0.04, 0.50), (-0.10, 0.34), (-0.24, 0.38), (-0.28, 0.48), (-0.46, 0.42)]
    d.polygon([(cx + x * R, cy + y * R) for x, y in pts], fill=255)
    # crest
    arc = []
    for i in range(17):
        a = math.radians(-150 + i * 8.5)
        arc.append((cx + (-0.06 + 0.62 * math.cos(a)) * R, cy + (0.02 + 0.60 * math.sin(a)) * R))
    d.line(arc, fill=255, width=int(Wd * 1.9), joint="curve")


def v_helmet_arc(d, cx, cy, R):
    Wd = max(2, int(R * 0.10))
    d.line([(cx - 0.58 * R, cy + 0.92 * R), (cx + 0.30 * R, cy - 0.78 * R)], fill=255, width=Wd)
    d.polygon([(cx + 0.34 * R, cy - 0.90 * R), (cx + 0.10 * R, cy - 0.64 * R),
               (cx + 0.28 * R, cy - 0.54 * R)], fill=255)
    d.pieslice([cx - 0.46 * R, cy - 0.42 * R, cx + 0.30 * R, cy + 0.30 * R], 0, 360, fill=255)
    d.polygon([(cx - 0.46 * R, cy - 0.02 * R), (cx + 0.30 * R, cy - 0.02 * R),
               (cx + 0.22 * R, cy + 0.30 * R), (cx - 0.40 * R, cy + 0.30 * R)], fill=255)
    d.rectangle([cx - 0.06 * R, cy + 0.24 * R, cx + 0.08 * R, cy + 0.52 * R], fill=255)
    arc = []
    for i in range(15):
        a = math.radians(-160 + i * 9.0)
        arc.append((cx + (-0.08 + 0.56 * math.cos(a)) * R, cy + (-0.02 + 0.54 * math.sin(a)) * R))
    d.line(arc, fill=255, width=int(Wd * 2.0), joint="curve")


def v_ship(d, cx, cy, R):
    Wd = max(2, int(R * 0.09))
    d.line([(cx, cy + 0.18 * R), (cx, cy - 0.80 * R)], fill=255, width=Wd)
    d.polygon([(cx + 0.03 * R, cy - 0.74 * R), (cx + 0.03 * R, cy + 0.10 * R), (cx + 0.66 * R, cy + 0.10 * R)], fill=255)
    d.polygon([(cx - 0.03 * R, cy - 0.66 * R), (cx - 0.03 * R, cy + 0.10 * R), (cx - 0.46 * R, cy + 0.10 * R)], fill=255)
    hull = [(cx - 0.82 * R, cy + 0.20 * R), (cx + 0.82 * R, cy + 0.20 * R)]
    for i in range(13):
        t = i / 12.0
        hull.append((cx + (0.82 - 1.64 * t) * R, cy + (0.20 + 0.60 * math.sin(math.pi * t) ** 0.75) * R))
    d.polygon(hull[::-1], fill=255)


def v_ship2(d, cx, cy, R):
    Wd = max(2, int(R * 0.09))
    d.line([(cx, cy + 0.14 * R), (cx, cy - 0.82 * R)], fill=255, width=Wd)
    d.polygon([(cx + 0.04 * R, cy - 0.76 * R), (cx + 0.04 * R, cy + 0.06 * R), (cx + 0.70 * R, cy + 0.06 * R)], fill=255)
    hull = [(cx - 0.86 * R, cy + 0.16 * R), (cx - 0.66 * R, cy + 0.54 * R),
            (cx + 0.66 * R, cy + 0.54 * R), (cx + 0.86 * R, cy + 0.16 * R),
            (cx + 0.60 * R, cy + 0.74 * R), (cx - 0.60 * R, cy + 0.74 * R)]
    d.polygon(hull, fill=255)


def v_camel(d, cx, cy, R):
    Wd = max(3, int(R * 0.11))
    d.ellipse([cx - 0.46 * R, cy - 0.10 * R, cx + 0.24 * R, cy + 0.28 * R], fill=255)
    d.ellipse([cx - 0.28 * R, cy - 0.40 * R, cx + 0.02 * R, cy - 0.04 * R], fill=255)
    d.line([(cx + 0.14 * R, cy + 0.04 * R), (cx + 0.40 * R, cy - 0.40 * R)], fill=255, width=int(Wd * 1.4))
    d.ellipse([cx + 0.30 * R, cy - 0.60 * R, cx + 0.64 * R, cy - 0.34 * R], fill=255)
    for lx in (-0.34, -0.12, 0.06, 0.20):
        d.line([(cx + lx * R, cy + 0.10 * R), (cx + (lx + 0.03) * R, cy + 0.66 * R)], fill=255, width=Wd)


VAR = [("shield+spears", v_shield_spears), ("helmet_poly", v_helmet_poly),
       ("helmet_arc", v_helmet_arc), ("ship", v_ship), ("ship2", v_ship2),
       ("camel", v_camel)]
W = 20 + len(VAR) * 300
sheet = Image.new("RGB", (W, 360), (92, 84, 70))
d = ImageDraw.Draw(sheet)
for i, (name, fn) in enumerate(VAR):
    for j, R in enumerate((110, 40)):
        pass
    R = 110
    im = coin_with(fn, R)
    big = Image.new("RGBA", im.size, (0, 0, 0, 0))
    big.putalpha(im)
    col = Image.new("RGBA", im.size, (246, 234, 208, 255))
    big = Image.composite(col, Image.new("RGBA", im.size, (0, 0, 0, 0)), im)
    cell = Image.new("RGBA", (280, 300), (128, 92, 54, 255))
    cell.alpha_composite(big.resize((230, 230), Image.LANCZOS), (25, 20))
    # small legibility check
    small = big.resize((60, 60), Image.LANCZOS)
    cell.alpha_composite(small, (25, 255) if False else (200, 20))
    sheet.paste(cell.convert("RGB"), (10 + i * 300, 20))
    d.text((16 + i * 300, 320), name, fill=(240, 240, 240))
sheet.save(HERE / "out_bible/emblem_variants.png")
print(HERE / "out_bible/emblem_variants.png", sheet.size)
