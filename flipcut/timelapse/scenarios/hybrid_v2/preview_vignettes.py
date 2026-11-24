#!/usr/bin/env python3
"""Static composition preview for the 8 vignette cut-ins (no video, no render pipeline).

    python3 scenarios/hybrid_v2/preview_vignettes.py

For every vignette cut in the three pilots it builds the frame the renderer is told to
build — 1080×1920 backdrop, sprites pasted at the JSON's x / foot_y / h, then the real
`story_fx` layers evaluated at the end of their own t range — and writes:

  work/timelapse/out_hybrid_v2/vignette_<episode>_<n>.png   (1080×1920)
  work/timelapse/out_hybrid_v2/vignette_sheet.png           (4×2 contact sheet)
  downloads/flipcut_hybrid_vignette_sheet.png               (copy for the user)

This is a still preview, not a motion QC: it proves layout (sprites on the stage line,
nothing in the subtitle band, fx anchored where the JSON says) and nothing about timing.
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import story_fx as FX                     # noqa: E402

import hybrid_core as H                   # noqa: E402

OUT = ROOT / "out_hybrid_v2"
DOWNLOADS = Path("/workspace/downloads")
W, HGT = 1080, 1920
SUBTITLE_TOP, SUBTITLE_BOTTOM, SAFE = 1450, 1550, 1580

EPISODES = ["bible_01_hezekiah_sennacherib", "past_01_hannibal_cannae",
            "modern_01_hormuz_tsmc_chokepoint"]

FONT_EN = str(FX.CINZEL)
FONT_KR = FX.KR


def font(size, kr=False):
    try:
        return ImageFont.truetype(FONT_KR if kr else FONT_EN, size)
    except Exception:                                            # noqa: BLE001
        return ImageFont.load_default()


def paste_unit(base, entry, asset):
    bbox = asset.get("bbox") or [0, 0, asset["canvas"][0], asset["canvas"][1]]
    src = Image.open(ROOT / asset["file"]).convert("RGBA").crop(tuple(bbox))
    h_px = int(round(entry["h"] * HGT))
    w_px = max(1, int(round(h_px * src.width / src.height)))
    sp = src.resize((w_px, h_px), Image.LANCZOS)
    if entry.get("depth") == "far":
        # a touch of aerial perspective so far sprites do not out-shine the near ones
        veil = Image.new("RGBA", sp.size, (18, 24, 32, 46))
        sp = Image.alpha_composite(sp, veil)
    x = int(round(entry["x"] - w_px / 2))
    y = int(round(entry["foot_y"] - h_px))
    base.alpha_composite(sp, (x, y))
    return (max(0, x), max(0, y), min(W, x + w_px), min(HGT, y + h_px))


def apply_fx(img, item, avoid):
    name, params = item["fx"], dict(item.get("params", {}))
    t = max(0.0, min(1.0, item["to"]))
    if name == "fx_day_night_dawn":
        return FX.fx_day_night_dawn(img, t=t, dawn_angle_deg=params.get("dawn_angle_deg", 90.0))
    if name == "fx_prayer_pillar_beam":
        return FX.fx_prayer_pillar_beam(img, params["x"], params["y"], t=t,
                                        **{k: params[k] for k in ("half_apex", "half_top", "warmth")
                                           if k in params})
    if name == "fx_siege_pulse_breach":
        return FX.fx_siege_pulse_breach(img, params["x"], params["y"], params["radius"], t=t,
                                        breach_at=params.get("breach_at", 0.58))
    if name == "fx_fire_smoke":
        return FX.fx_fire_smoke(img, params["x"], params["y"], t=t,
                                seed=params.get("seed", 11), scale=params.get("scale", 1.0),
                                wind=params.get("wind", 1.0))
    if name == "fx_scroll_callout":
        return FX.fx_scroll_callout(img, params["x"], params["y"], params["speaker"],
                                    params["quote"], t=t, preset=params.get("preset", "parchment"),
                                    avoid=avoid, source=params.get("source"))
    return img


def draw_guides(img, cut):
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.line([(0, SUBTITLE_TOP), (W, SUBTITLE_TOP)], fill=(255, 210, 120, 90), width=2)
    d.line([(0, SAFE), (W, SAFE)], fill=(255, 90, 70, 110), width=2)
    f = font(34)
    d.text((18, SUBTITLE_TOP + 26), cut["subtitle_1line"], font=f, fill=(255, 246, 230, 235))
    tag = f"#{cut['n']}  {cut['backdrop']}  stage {cut['stage']['y']}"
    d.text((18, 18), tag, font=font(26), fill=(250, 240, 230, 220))
    out = Image.alpha_composite(img, lay)
    return out.convert("RGB")


def build(ep_id, cut):
    bd = H.backdrops()[cut["backdrop"]]
    base = Image.open(ROOT / bd["file"]).convert("RGBA")
    if base.size != (W, HGT):
        base = base.resize((W, HGT), Image.LANCZOS)
    rects = [(0, SUBTITLE_TOP - 60, W, HGT)]
    boxes = []
    for u in sorted(cut["units"], key=lambda u: {"far": 0, "mid": 1, "near": 2}[u["depth"]]):
        a = H.assets()[u["asset_id"]]
        boxes.append(paste_unit(base, u, a))
    rects += [b for b in boxes]
    for item in cut["fx"]:
        base = apply_fx(base, item, avoid=rects)
    return draw_guides(base, cut)


def main():
    OUT.mkdir(exist_ok=True)
    made = []
    for ep_id in EPISODES:
        doc = json.loads((HERE / f"{ep_id}.json").read_text(encoding="utf-8"))
        for cut in doc["cuts"]:
            if cut["scene"] != "vignette":
                continue
            img = build(ep_id, cut)
            p = OUT / f"vignette_{ep_id}_{cut['n']:02d}.png"
            img.save(p)
            made.append((p, ep_id, cut))
            print(f"  {p.name}  {cut['subtitle_1line']}")

    # contact sheet 4 x 2 at 540x960
    cols, rows, tw, th = 4, 2, 540, 960
    sheet = Image.new("RGB", (cols * tw, rows * th), (16, 14, 12))
    for i, (p, ep_id, cut) in enumerate(made):
        im = Image.open(p).resize((tw, th), Image.LANCZOS)
        sheet.paste(im, ((i % cols) * tw, (i // cols) * th))
    sp = OUT / "vignette_sheet.png"
    sheet.save(sp)
    DOWNLOADS.mkdir(exist_ok=True)
    shutil.copy2(sp, DOWNLOADS / "flipcut_hybrid_vignette_sheet.png")
    print(f"sheet: {sp}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
