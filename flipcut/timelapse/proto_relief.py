#!/usr/bin/env python3
"""Prototype: terrain-relief blend on top of the flag fill, at 4 strengths.

Dumps a comparison sheet of the same crop (Warsaw / central Poland) so the
strength can be judged on pixels, not guessed. Not part of the pipeline.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import render as R
import render_flag as F

OUT = Path("/workspace/tmp/relief")


def lum(a):
    return a[..., 0] * 0.299 + a[..., 1] * 0.587 + a[..., 2] * 0.114


def flag_layer(img, geom, w, name, base_rgb, k=0.22, kdark=0.10):
    """Flag fill with the relief burnt in.

    k     : multiply strength (highlight/shadow of the satellite relief)
    kdark : wash of the actual map colour into dark bands (multiply cannot
            show relief on black: 0 * anything is 0)
    """
    from PIL import ImageChops

    mask = Image.new("L", (F.CW, F.CH), 0)
    F.draw_mask(mask, geom, clip=w.land)
    if not mask.getbbox():
        return None
    x0, y0, x1, y1 = mask.getbbox()
    core = F.core_rows(mask)
    spec = F.FLAG_SPEC.get(name, {})
    plate, core = F.flag_plate(name, (x0, y0, x1, y1), strip=spec.get("strip"), core=core)
    pa = np.asarray(plate).astype(np.float32)
    ba = base_rgb[y0:y1, x0:x1].astype(np.float32)
    bl = lum(ba)
    # relief shade normalised to the crop's median luminance: 1.0 = flat
    med = float(np.median(bl)) if bl.size else 1.0
    shade = np.clip(bl / max(1.0, med), 0.55, 1.7)[..., None]
    out = pa * (1.0 + k * (shade - 1.0))
    # dark bands get a wash of the real terrain colour (only where the flag is dark)
    fl = lum(pa)[..., None] / 255.0
    wd = (kdark * (1.0 - fl)) * 255.0          # up to kdark of the pixel
    out = out * (1.0 - wd / 255.0) + ba * (wd / 255.0)
    out = np.clip(out, 0, 255).astype(np.uint8)
    lay = Image.new("RGBA", (F.CW, F.CH), (0, 0, 0, 0))
    lay.paste(Image.fromarray(out), (x0, y0))
    lay.putalpha(mask)

    sh = Image.new("RGBA", (F.CW, F.CH), (0, 0, 0, 0))
    sh.paste((6, 6, 8, 165), (0, 0), mask.filter(ImageFilterGauss(10 * F.S))
             .point(lambda v: int(v * 0.66)))
    sh = sh.transform(sh.size, Image.AFFINE, (1, 0, 0, 0, 1, -8 * F.S), resample=Image.BICUBIC)
    img.alpha_composite(sh)
    img.alpha_composite(lay)

    er = mask.filter(__import__("PIL.ImageFilter", fromlist=["MinFilter"]).MinFilter(9))
    rim = ImageChops.subtract(mask, er)
    dark = Image.new("RGBA", (F.CW, F.CH), (0, 0, 0, 0))
    dark.paste((0, 0, 0, 255), (0, 0), rim.point(lambda v: int(v * 0.30)))
    img.alpha_composite(dark)

    ol = Image.new("RGBA", (F.CW, F.CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(ol)
    clipped = geom.intersection(w.land)
    for g in getattr(clipped, "geoms", [clipped]):
        if g.geom_type != "Polygon":
            continue
        ring = F.CAM.ring(g.exterior.coords)
        d.line(ring + [ring[0]], fill=(8, 6, 5, 255), width=int(4.0 * F.S), joint="curve")
        d.line(ring + [ring[0]], fill=(255, 253, 244, 165), width=max(1, int(1.6 * F.S)), joint="curve")
        for r in g.interiors:
            ri = F.CAM.ring(r.coords)
            d.line(ri + [ri[0]], fill=(8, 6, 5, 255), width=int(2.4 * F.S), joint="curve")
    img.alpha_composite(ol)
    return img


def ImageFilterGauss(r):
    from PIL import ImageFilter
    return ImageFilter.GaussianBlur(r)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    w = R.world()
    raw, meta = F.raw_basemap()
    base = F.grade(raw, F.land_mask(w)).convert("RGBA")
    base_rgb = np.asarray(base.convert("RGB"))

    cells = []
    for k, kd in ((0.0, 0.0), (0.18, 0.08), (0.22, 0.10), (0.26, 0.13)):
        img = base.copy()
        for name, geom, flag in F.targets_for(1918, w) + F.targets_for(1939, w)[:1]:
            img = flag_layer(img, geom, w, flag, base_rgb, k=k, kdark=kd)
        # crop around central Poland at 1:1
        box = (int(F.CW * 0.30), int(F.CH * 0.40), int(F.CW * 0.30) + 860, int(F.CH * 0.40) + 860)
        crop = img.convert("RGB").crop(box)
        cells.append((f"k={k} dark={kd}", crop))
        print("done", k, kd, flush=True)

    pad = 16
    cw = max(c.width for _, c in cells)
    sheet = Image.new("RGB", (2 * cw + 3 * pad, 2 * (cw + 40) + 2 * pad), (10, 10, 10))
    d = ImageDraw.Draw(sheet)
    f = ImageFont.truetype("/workspace/.local/share/fonts/NotoSansKR.ttf", 26)
    for i, (title, c) in enumerate(cells):
        x = pad + (i % 2) * (cw + pad)
        y = pad + (i // 2) * (cw + 40 + pad)
        sheet.paste(c, (x, y + 30))
        d.text((x, y), title, font=f, fill=(240, 230, 210))
    p = OUT / "relief_compare.png"
    sheet.save(p)
    print(p, sheet.size)


if __name__ == "__main__":
    main()
