"""Catalogue sheet of every curated premium prop, grouped by category, drawn
on a satellite plate at map scale (props ~150 px), plus the flag set.
python3 tools/asset_catalog_sheet.py OUT.jpg"""
import json, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import premium_props as pp
cat = json.loads((ROOT / "assets/props3d/CATALOG.json").read_text())
F = lambda s: ImageFont.truetype(str(next((ROOT / "assets/fonts").rglob("*ontserrat*old*.ttf"))), s)
order = ["ships", "aircraft", "military", "oil", "money", "trade", "transport", "nature", "danger",
         "people", "infra", "landmark", "docs"]
groups = {}
for k, v in cat["props"].items():
    groups.setdefault(v["category"], []).append(k)
CELL, COLS, LAB = 176, 12, 22
rows = []
for g in order + sorted(set(groups) - set(order)):
    if g in groups:
        ks = sorted(groups[g], key=lambda k: (k.startswith("fl:"), k))
        rows.append((g, ks))
H = 90 + sum(46 + ((len(k) + COLS - 1) // COLS) * (CELL + LAB) for _, k in rows) + 46 + 11 * 82
W = COLS * CELL + 40
bg = Image.open(ROOT / "assets/basemaps/darien_mid.jpg").convert("RGB").resize((W, H))
bg = Image.blend(bg, Image.new("RGB", bg.size, (8, 14, 22)), 0.35)
d = ImageDraw.Draw(bg)
d.text((20, 22), f"GlobeFlip premium props — {len(cat['props'])} curated (CC0 / MIT) · flags {len(list((ROOT/'assets/flags3d').glob('*.png')))} (MIT)", font=F(40), fill=(255, 214, 90))
y = 90
for g, ks in rows:
    d.text((20, y + 6), f"{g.upper()}  ({len(ks)})", font=F(30), fill=(255, 255, 255))
    y += 46
    for i, k in enumerate(ks):
        cx, cy = 20 + (i % COLS) * CELL, y + (i // COLS) * (CELL + LAB)
        im = pp.sprite(k, 140)
        if im is None:
            continue
        if im.width > CELL - 12:
            im = im.resize((CELL - 12, max(1, int(im.height * (CELL - 12) / im.width))), Image.LANCZOS)
        bg.paste(im, (cx + (CELL - im.width) // 2, cy + (CELL - im.height) // 2), im)
        d.text((cx + 4, cy + CELL - 2), k.replace("fl:", "")[:22], font=F(15), fill=(230, 236, 240))
    y += ((len(ks) + COLS - 1) // COLS) * (CELL + LAB)
d.text((20, y + 6), "FLAGS — 265 country / territory / regional designs (MIT)", font=F(30), fill=(255, 255, 255))
y += 46
flags = sorted((ROOT / "assets/flags3d").glob("*.png"))
for i, f in enumerate(flags):
    im = Image.open(f).convert("RGBA"); im.thumbnail((78, 62))
    bg.paste(im, (20 + (i % 26) * 80, y + (i // 26) * 82), im)
    d.text((20 + (i % 26) * 80, y + (i // 26) * 82 + 58), f.stem, font=F(13), fill=(230, 236, 240))
bg.save(sys.argv[1], quality=88)
print(sys.argv[1], bg.size)
