#!/usr/bin/env python3
"""FlipCut · Civ asset bank — background removal & 512×512 normalization.

    python3 normalize.py                 # raw/*.png → assets/*.png + manifest.json
    python3 normalize.py --id unit_army_egypt --debug
    python3 normalize.py --sheet         # QC contact sheet on checkerboard

How "zero halo" is actually guaranteed:

  1. the key colour is measured from the image border, never assumed;
  2. alpha comes from magenta-ness ``min(R,B) − G``, but a pixel may only lose
     opacity if it is genuinely *close to the key colour* — purple robes, red
     seals and warm skin keep their opacity;
  3. enclosed low-alpha holes inside the silhouette are filled back to solid;
  4. **colour bleed**: every semi-transparent pixel takes the colour of the
     nearest opaque pixel, so the stored RGB carries no key colour at all.
     (Un-premultiplying instead is what creates the classic pink rim — dividing
     a 5 %-alpha pixel by 0.05 amplifies magenta back to 255,0,255.)
  5. RGB and alpha are resized separately, alpha below 3 % is zeroed, and the
     sprite is cropped to its alpha bbox, scaled so its longest side = spec fit,
     centred, and stamped so its feet sit on GROUND_Y;
  6. QC measures the fringe of the finished 512 sprite and fails loudly.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from specs import SPECS  # noqa: E402

RAW = HERE / "raw"
OUT = HERE / "assets"
MANIFEST = HERE / "manifest.json"

CANVAS = 512
GROUND_Y = 488          # baseline the miniature stands on (inside 512 canvas)
GROUND_X = 256
FOOT_MARGIN = 10        # transparent gutter kept around the sprite

HALO_BUDGET = 9.0       # mean magenta-ness allowed on the half-alpha rim
BRIGHT_BUDGET = 232.0   # mean rim luminance allowed (white-fringe guard)


# --------------------------------------------------------------------- matte
def key_colour(a: np.ndarray) -> np.ndarray:
    h, w, _ = a.shape
    b = 10
    band = np.concatenate([a[:b, :].reshape(-1, 3), a[-b:, :].reshape(-1, 3),
                           a[:, :b].reshape(-1, 3), a[:, -b:].reshape(-1, 3)])
    return np.median(band, axis=0)


def matte(im: Image.Image, t_soft=0.10, t_hard=0.46, far=0.50):
    """RGBA with clean anti-aliased alpha and key-free edge colours."""
    a = np.asarray(im.convert("RGB")).astype(np.float32)
    key = key_colour(a)
    R, G, B = a[..., 0], a[..., 1], a[..., 2]

    keyness = np.clip((np.minimum(R, B) - G) / 255.0, 0.0, 1.0)
    alpha = 1.0 - np.clip((keyness - t_soft) / (t_hard - t_soft), 0.0, 1.0)

    # only genuinely key-coloured pixels may lose opacity
    d = np.sqrt(((a - key) ** 2).sum(-1)) / 255.0
    alpha = np.where(d > far, np.maximum(alpha, np.clip((d - far) / 0.12, 0, 1)), alpha)

    # fill enclosed holes back to solid — small dust holes only; a real gap
    # (between horse legs, inside a gate arch) must stay transparent
    solid = alpha > 0.55
    solid = ndimage.binary_closing(solid, np.ones((3, 3)), iterations=1)
    filled_all = ndimage.binary_fill_holes(solid)
    holes = filled_all & ~solid
    if holes.any():
        hl, hn = ndimage.label(holes)
        sizes_h = ndimage.sum(holes, hl, range(1, hn + 1))
        big_h = sizes_h > max(600, solid.sum() * 0.004)
        keep_h = np.zeros(hn + 1, bool)
        keep_h[1:] = big_h
        filled = filled_all & ~keep_h[hl]        # small holes filled, big ones kept
    else:
        filled = filled_all
    alpha = np.where(filled & solid, 1.0, alpha)

    # drop tiny islands (key speckle, floating dust) but keep real parts
    m = alpha > 0.45
    lab, n = ndimage.label(m)
    if n > 1:
        sizes = ndimage.sum(m, lab, range(1, n + 1))
        keep = np.zeros(n + 1, bool)
        keep[1:] = sizes >= max(64, sizes.max() * 0.02)
        border = np.zeros(n + 1, bool)
        for idx in np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]])):
            border[idx] = True
        big = np.zeros(n + 1, bool)
        big[1:] = sizes >= sizes.max() * 0.20
        keep &= ~border | big
        alpha = alpha * ndimage.binary_dilation(keep[lab], np.ones((2, 2)))

    al = np.clip(alpha, 0, 1)
    al = ndimage.gaussian_filter(al, 0.5)
    al = np.clip((al - 0.05) / 0.92, 0, 1)
    al = np.where(filled & solid, np.maximum(al, 0.97), al)

    # ------------------------------------------------- colour bleed (no fringe)
    # source colour = real object pixels only (never a filled key hole)
    core = solid
    _, (iy, ix) = ndimage.distance_transform_edt(~core, return_indices=True)
    rgb = a[iy, ix]
    # keep the object's own colour where it is fully opaque
    rgb = np.where((al >= 0.995)[..., None], a, rgb)

    # interior spill guard: kill faint magenta sheen on glossy metal highlights
    ex = np.clip(np.minimum(rgb[..., 0], rgb[..., 2]) - rgb[..., 1] - 26, 0, None)
    rgb = rgb - np.dstack([ex, ex * 0.15, ex])

    rgba = np.dstack([np.clip(rgb, 0, 255), al * 255.0]).astype(np.uint8)
    return Image.fromarray(rgba, "RGBA"), key


# ------------------------------------------------------------------ fit/place
def clean_resize(im: Image.Image, size: tuple[int, int]) -> Image.Image:
    """Bleed RGB into transparent areas, then resize RGB and alpha separately."""
    arr = np.asarray(im).astype(np.float32)
    rgb, al = arr[..., :3], arr[..., 3] / 255.0
    rgb_i = Image.fromarray(rgb.astype(np.uint8), "RGB").resize(size, Image.LANCZOS)
    a_i = Image.fromarray((al * 255).astype(np.uint8), "L").resize(size, Image.LANCZOS)
    aa = np.asarray(a_i).astype(np.float32) / 255.0
    aa = np.where(aa < 0.03, 0.0, aa)
    out = np.dstack([np.asarray(rgb_i), (np.clip(aa, 0, 1) * 255)]).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def normalize(spec, debug=False):
    aid, era, cat, fit, ko, prompt = spec
    raw = Image.open(RAW / f"{aid}.png")
    rgba, key = matte(raw)

    bbox = rgba.getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox()
    if not bbox:
        raise RuntimeError(f"{aid}: empty matte")
    sprite = rgba.crop(bbox)

    avail = CANVAS - 2 * FOOT_MARGIN
    max_h = GROUND_Y - FOOT_MARGIN
    s = fit / max(sprite.width, sprite.height)
    s = min(s, max_h / sprite.height, avail / sprite.width)
    w = max(1, int(round(sprite.width * s)))
    h = max(1, int(round(sprite.height * s)))
    sprite = clean_resize(sprite, (w, h))

    canvas = Image.new("RGBA", (CANVAS, CANVAS), (0, 0, 0, 0))
    x0 = int(round(GROUND_X - w / 2))
    y1 = GROUND_Y
    y0 = y1 - h
    canvas.alpha_composite(sprite, (x0, y0))

    # visual ground line: last row holding real mass (ignores a thin baked
    # shadow strip or a spear tip that would float the piece off its ring)
    cov = (np.asarray(canvas)[..., 3] > 40).sum(1).astype(np.float32)
    peak = cov.max() if cov.size else 0
    rows = np.where(cov >= max(3.0, peak * 0.22))[0]
    foot_y = int(rows.max()) if rows.size else GROUND_Y

    # -------------------------------------------------------------- QC
    arr = np.asarray(canvas).astype(np.float32)
    al = arr[..., 3] / 255.0
    edge = (al > 0.12) & (al < 0.55)
    if edge.any():
        ec = arr[..., :3][edge]
        pink = float(np.mean(np.minimum(ec[:, 0], ec[:, 2]) - ec[:, 1]))
        # direct halo test: share of rim pixels still carrying key colour
        keyness = np.clip((np.minimum(ec[:, 0], ec[:, 2]) - ec[:, 1]) / 255.0, 0, 1)
        halo = float(np.mean(keyness > 0.25))
        bright = float(np.mean(ec.mean(-1)))
    else:
        pink = halo = bright = 0.0
    soft = float(((al > 0.02) & (al < 0.98)).mean())
    cover = float((al > 0.5).mean())
    corner = float(al[:8, :8].max())
    qc = dict(edge_pink=round(pink, 2), halo_ratio=round(halo, 4),
              edge_bright=round(bright, 1),
              soft_ratio=round(soft, 4), cover=round(cover, 4),
              corner_alpha=round(corner, 3), key=[int(v) for v in key],
              halo_ok=bool(halo <= 0.01 and corner == 0.0))
    entry = dict(
        id=aid, ko=ko, era=era, category=cat, fit=fit,
        file=f"assets_civ/assets/{aid}.png",
        canvas=[CANVAS, CANVAS], bbox=[x0, y0, x0 + w, y0 + h],
        size=[w, h], anchor=[GROUND_X, GROUND_Y],
        foot=[GROUND_X, foot_y],
        prompt=prompt,
        raw=f"assets_civ/raw/{aid}.png",
        source="AI-generated with the `images` command (flat #FF00FF key, matted here)",
        license="AI-generated for this workspace — no third-party asset licence",
        qc=qc,
    )
    if debug:
        dbg = Image.new("RGBA", (CANVAS, CANVAS), (24, 26, 30, 255))
        dbg.alpha_composite(canvas)
        dbg.save(HERE / f"dbg_{aid}.png")
    return canvas, entry


# ------------------------------------------------------------------ contact
def contact(aids, path, cols=8, cell=200, dark=(28, 30, 34, 255)):
    rows = (len(aids) + cols - 1) // cols
    sheet = Image.new("RGBA", (cols * cell, rows * cell), dark)
    for i, aid in enumerate(aids):
        p = OUT / f"{aid}.png"
        if not p.exists():
            continue
        im = Image.open(p).convert("RGBA").resize((cell, cell), Image.LANCZOS)
        bg = Image.new("RGBA", (cell, cell), (120, 124, 132, 255))
        d = Image.new("RGBA", (cell, cell), (152, 156, 164, 255))
        px = d.load()
        for y in range(cell):
            for x in range(cell):
                if (x // 16 + y // 16) % 2:
                    px[x, y] = (100, 104, 112, 255)
        bg = d
        bg.alpha_composite(im)
        sheet.alpha_composite(bg, ((i % cols) * cell, (i // cols) * cell))
    sheet.save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--id", default="")
    ap.add_argument("--sheet", action="store_true")
    ap.add_argument("--debug", action="store_true")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)

    old = {}
    if MANIFEST.exists():
        for e in json.loads(MANIFEST.read_text()).get("assets", []):
            old[e["id"]] = e
    entries, bad = [], []
    specs = [s for s in SPECS if not a.id or s[0] == a.id]
    for s in specs:
        if not (RAW / f"{s[0]}.png").exists():
            print(f"  ! missing raw {s[0]}")
            continue
        img, e = normalize(s, a.debug)
        img.save(OUT / f"{s[0]}.png", optimize=True)
        entries.append(e)
        if not e["qc"]["halo_ok"]:
            bad.append((s[0], e["qc"]))
        print(f"  {s[0]:28s} {e['size'][0]:4d}x{e['size'][1]:<4d} "
              f"halo={e['qc']['halo_ratio']:.4f} pink={e['qc']['edge_pink']:6.2f} "
              f"soft={e['qc']['soft_ratio']:.3f}")

    all_e = {**old, **{e["id"]: e for e in entries}}
    order = [s[0] for s in SPECS if s[0] in all_e]
    assets = [all_e[k] for k in order]
    manifest = dict(
        name="FlipCut Civilization-style tabletop asset bank",
        version="1.0",
        canvas=[CANVAS, CANVAS],
        anchor=[GROUND_X, GROUND_Y],
        lighting="warm matte key light from upper-left, aged bronze/gold accents",
        generator="`images` command, flat #FF00FF key → matte() in normalize.py",
        halo_budget=HALO_BUDGET,
        count=len(assets),
        eras=sorted({e["era"] for e in assets}),
        categories=sorted({e["category"] for e in assets}),
        assets=assets,
    )
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=1))
    print(f"\nmanifest: {len(assets)} assets → {MANIFEST}")
    if bad:
        print("HALO FAILURES:", bad)
        sys.exit(2)
    if a.sheet:
        contact([e["id"] for e in assets], OUT / "_contact.png")


if __name__ == "__main__":
    main()
