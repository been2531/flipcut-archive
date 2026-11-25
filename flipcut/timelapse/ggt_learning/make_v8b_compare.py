#!/usr/bin/env python3
"""v8 vs v8b stills, ident-zoom frame grabs, and SBS vs reference zoom moments."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

import ggt_env as GE

OUT = GE.out_dir() / "v8c_compare"
V7 = GE.out_dir() / "full_redsea_bab_el_mandeb_v7.mp4"
V8 = GE.out_dir() / "full_redsea_bab_el_mandeb_v8.mp4"
V8C = GE.out_dir() / "full_redsea_bab_el_mandeb_v8c.mp4"
V8B_FALLBACK = GE.out_dir() / "full_redsea_bab_el_mandeb_v8b.mp4"
V8B = V8C  # resolved in main()
SIDECAR = GE.out_dir() / "full_redsea_bab_el_mandeb_v8c.ident_zoom.json"
COG = GE.out_dir() / "coggnize_premium_refs"

PAIRS = [
    (35.5, "tanker / Galaxy Leader", "v8_vs_v8b_tanker_label.jpg"),
    (24.2, "Yemen region extent", "v8_vs_v8b_region_extent.jpg"),
    (30.5, "attack / explosion beat", "v8_vs_v8b_explosion.jpg"),
]

# Coggnize / GGT reference zoom moments (times from prior premium refs + RFJ ident).
REF_ZOOMS = [
    (COG / "LCHCTQCA7YY", 10.0, "Coggnize LCH t=10s Tu-95 zoom", "cog_LCH_t10_vs_v8b.jpg"),
    (COG / "LCHCTQCA7YY", 16.0, "Coggnize LCH t=16s approach", "cog_LCH_t16_vs_v8b.jpg"),
    (COG / "sBbMTPhw91U", 12.0, "Coggnize sBb t=12s", "cog_sBb_t12_vs_v8b.jpg"),
]


def grab(src: str, t: float, w=360, h=640) -> Image.Image:
    raw = subprocess.check_output([
        "ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", src,
        "-vframes", "1", "-vf", f"scale={w}:{h}", "-f", "image2pipe", "-vcodec", "png", "-",
    ], timeout=30)
    from io import BytesIO
    return Image.open(BytesIO(raw)).convert("RGB")


def caption(im: Image.Image, text: str, h=36) -> Image.Image:
    bar = Image.new("RGB", (im.width, h), (16, 18, 22))
    d = ImageDraw.Draw(bar)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 16)
    except Exception:
        font = ImageFont.load_default()
    d.text((8, 8), text, fill=(240, 240, 236), font=font)
    out = Image.new("RGB", (im.width, im.height + h), (16, 18, 22))
    out.paste(bar, (0, 0))
    out.paste(im, (0, h))
    return out


def side(a: Image.Image, b: Image.Image) -> Image.Image:
    gap = 8
    canvas = Image.new("RGB", (a.width + b.width + gap, max(a.height, b.height)), (16, 18, 22))
    canvas.paste(a, (0, 0))
    canvas.paste(b, (a.width + gap, 0))
    return canvas


def first_png(folder: Path) -> Path | None:
    if not folder.exists():
        return None
    pngs = sorted(folder.glob("*.jpg")) + sorted(folder.glob("*.png"))
    return pngs[0] if pngs else None


def closest_ref_frame(folder: Path, t: float) -> Path | None:
    """Pick a still whose name contains a nearby time, else first."""
    if not folder.exists():
        return None
    best, best_d = None, 1e9
    for p in list(folder.glob("*.jpg")) + list(folder.glob("*.png")):
        import re
        m = re.search(r"t[_-]?(\d+(?:\.\d+)?)", p.stem)
        if m:
            d = abs(float(m.group(1)) - t)
            if d < best_d:
                best, best_d = p, d
    return best or first_png(folder)


def main() -> int:
    global V8B, SIDECAR
    V8B = V8C if V8C.exists() else V8B_FALLBACK
    SIDECAR = Path(str(V8B.with_suffix("")) + ".ident_zoom.json")
    OUT.mkdir(parents=True, exist_ok=True)
    if not V8B.exists():
        print("missing render", V8B, file=sys.stderr)
        return 1
    # v8 vs v8b story beats
    if V8.exists():
        for t, tag, name in PAIRS:
            a = caption(grab(str(V8), t), f"v8  t={t:.1f}s  {tag}")
            b = caption(grab(str(V8B), t), f"{V8B.stem[-3:]} t={t:.1f}s  {tag}")
            side(a, b).save(OUT / name, quality=92)
            print("wrote", OUT / name)
    # ident zoom frame grabs from the sidecar
    ops = []
    if SIDECAR.exists():
        ops = (json.loads(SIDECAR.read_text()).get("ops") or [])
    grabs = []
    for op in ops:
        mid = 0.5 * (float(op["t_hold0"]) + float(op["t_hold1"]))
        name = f"ident_zoom_{op.get('beat_id')}_{op.get('asset_id')}.jpg"
        im = caption(grab(str(V8B), mid, 540, 960),
                     f"{V8B.stem[-3:]} ident zoom  {op.get('asset_id')}  t={mid:.1f}s  "
                     f"line {op.get('line_t0'):.1f}-{op.get('line_t1'):.1f}s")
        im.save(OUT / name, quality=92)
        grabs.append(OUT / name)
        print("wrote", OUT / name)
    # SBS vs reference zoom moments. Pair each ref still with a distinct
    # v8b ident-zoom hold (style comparison, not synced story time).
    # Tu-95 / aircraft-like refs sit next to missile+drone; ship refs next to Galaxy/Asia.
    prefer = {
        "cog_LCH_t10_vs_v8b.jpg": ("missile", "drone"),
        "cog_LCH_t16_vs_v8b.jpg": ("drone", "missile"),
        "cog_sBb_t12_vs_v8b.jpg": ("galaxy_tanker", "asia_container"),
    }
    for folder, t_ref, tag, name in REF_ZOOMS:
        ref_p = closest_ref_frame(folder, t_ref) if folder.exists() else None
        if ref_p:
            ref = caption(Image.open(ref_p).convert("RGB").resize((360, 640)), f"{tag}")
        else:
            mp4s = list(folder.glob("*.mp4")) if folder.exists() else []
            if not mp4s:
                print("skip missing ref", folder)
                continue
            ref = caption(grab(str(mp4s[0]), t_ref), f"{tag}")
        wanted = prefer.get(name) or ()
        pick = None
        for aid in wanted:
            pick = next((o for o in ops if o.get("asset_id") == aid), None)
            if pick:
                break
        if pick is None and ops:
            pick = ops[0]
        t_our = (0.5 * (float(pick["t_hold0"]) + float(pick["t_hold1"]))) if pick else 30.0
        label = f"{V8B.stem[-3:]} ident zoom {pick.get('asset_id') if pick else ''} t={t_our:.1f}s"
        our = caption(grab(str(V8B), t_our), label)
        side(ref, our).save(OUT / name, quality=92)
        print("wrote", OUT / name)
    print("grabs", len(grabs))
    return 0


if __name__ == "__main__":
    sys.exit(main())
