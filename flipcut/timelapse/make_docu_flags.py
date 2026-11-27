#!/usr/bin/env python3
"""Plant Yemen, Iran and Israel flags into the documentary bank.

Source: Wikimedia Commons public-domain national flag SVGs. Each flag is
composited onto a 512×512 RGBA canvas with the cloth bottom (foot) on
y=488, centred at x=256, halo 0, no pedestal.
"""
from __future__ import annotations

import io
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from docu_bank import merge_entries  # noqa: E402

SPR = HERE / "assets_docu"
RAW = SPR / "raw"
CANVAS, GROUND_X, GROUND_Y = 512, 256, 488
FLAG_W = 380

# Official aspect ratios (height / width)
SPECS = [
    dict(
        id="flag_yemen_docu",
        ko="예멘 국기",
        svg="flag_yemen.svg",
        ratio=2 / 3,
        commons="https://commons.wikimedia.org/wiki/File:Flag_of_Yemen.svg",
        file_url="https://upload.wikimedia.org/wikipedia/commons/8/89/Flag_of_Yemen.svg",
        license="Public domain (Wikimedia Commons: File:Flag_of_Yemen.svg; Copyrighted=False, AttributionRequired=False)",
    ),
    dict(
        id="flag_iran_docu",
        ko="이란 국기",
        svg="flag_iran.svg",
        ratio=4 / 7,
        commons="https://commons.wikimedia.org/wiki/File:Flag_of_Iran.svg",
        file_url="https://upload.wikimedia.org/wikipedia/commons/c/ca/Flag_of_Iran.svg",
        license="Public domain (Wikimedia Commons: File:Flag_of_Iran.svg; Copyrighted=False, AttributionRequired=False)",
    ),
    dict(
        id="flag_israel_docu",
        ko="이스라엘 국기",
        svg="flag_israel.svg",
        ratio=8 / 11,
        commons="https://commons.wikimedia.org/wiki/File:Flag_of_Israel.svg",
        file_url="https://upload.wikimedia.org/wikipedia/commons/d/d4/Flag_of_Israel.svg",
        license="Public domain (Wikimedia Commons: File:Flag_of_Israel.svg; Copyrighted=False, AttributionRequired=False)",
    ),
]


def render_svg(path: Path, w: int, h: int) -> Image.Image:
    import cairosvg
    png = cairosvg.svg2png(url=str(path), output_width=w, output_height=h)
    return Image.open(io.BytesIO(png)).convert("RGBA")


def frame_qc(im: Image.Image) -> dict:
    arr = np.asarray(im).astype(np.float32)
    al = arr[..., 3] / 255.0
    edge = (al > 0.12) & (al < 0.55)
    if edge.any():
        ec = arr[..., :3][edge]
        kn = np.clip((np.minimum(ec[:, 0], ec[:, 2]) - ec[:, 1]) / 255.0, 0, 1)
        halo = float(np.mean(kn > 0.25))
        pink = float(np.mean(np.minimum(ec[:, 0], ec[:, 2]) - ec[:, 1]))
    else:
        halo = pink = 0.0
    vis = al > 0.05
    kn_v = np.clip((np.minimum(arr[..., 0], arr[..., 2]) - arr[..., 1]) / 255.0, 0, 1)[vis]
    corner = float(al[:8, :8].max())
    body = al > 0.35
    bb = im.getchannel("A").point(lambda v: 255 if v > 24 else 0).getbbox()
    rows = np.where(al.max(1) > 0.5)[0]
    foot_y = int(rows[-1]) if rows.size else GROUND_Y
    return dict(
        edge_pink=round(pink, 2),
        halo_ratio=round(halo, 4),
        corner_alpha=round(corner, 3),
        key_max=round(float(kn_v.max()) if kn_v.size else 0.0, 4),
        cover=round(float((al > 0.5).mean()), 4),
        bbox=list(bb) if bb else [0, 0, 0, 0],
        measured_foot_y=foot_y,
        halo_ok=bool(round(halo, 4) == 0.0 and corner == 0.0),
    )


def compose_flag(svg: Path, ratio: float) -> Image.Image:
    fw = FLAG_W
    fh = int(round(fw * ratio))
    flag = render_svg(svg, fw, fh)
    # Ensure fully opaque cloth (cairosvg can leave fringe on anti-aliased edges)
    arr = np.asarray(flag).copy()
    # keep official colours; just make almost-opaque pixels solid and drop dust
    a = arr[..., 3]
    arr[..., 3] = np.where(a >= 20, 255, 0).astype(np.uint8)
    flag = Image.fromarray(arr, "RGBA")
    canv = Image.new("RGBA", (CANVAS, CANVAS), (0, 0, 0, 0))
    x0 = GROUND_X - fw // 2
    y0 = GROUND_Y - fh + 1
    canv.alpha_composite(flag, (x0, y0))
    return canv


def main():
    entries = []
    for spec in SPECS:
        svg = RAW / spec["svg"]
        if not svg.is_file():
            raise FileNotFoundError(svg)
        canv = compose_flag(svg, spec["ratio"])
        out = SPR / f"{spec['id']}.png"
        canv.save(out, optimize=True)
        qc = frame_qc(canv)
        bb = qc["bbox"]
        w, h = bb[2] - bb[0], bb[3] - bb[1]
        entry = dict(
            id=spec["id"],
            era="any",
            category="flag",
            ko=spec["ko"],
            style="docu",
            file=f"assets_docu/{spec['id']}.png",
            canvas=[CANVAS, CANVAS],
            bbox=bb,
            size=[w, h],
            anchor=[GROUND_X, GROUND_Y],
            foot=[GROUND_X, GROUND_Y],
            figure_h=h,
            base=0,
            view="front-facing flag plate (official colours, foot on cloth bottom)",
            view_deg=None,
            use="지도 지명 옆 국가 식별 플래그",
            raw=f"assets_docu/raw/{spec['svg']}",
            source=f"Wikimedia Commons public-domain SVG {spec['file_url']} (page {spec['commons']}); placed on a 512×512 RGBA canvas by make_docu_flags.py",
            license=spec["license"],
            qc=qc,
        )
        entries.append(entry)
        flag = "OK " if qc["halo_ok"] and qc["measured_foot_y"] == GROUND_Y else "!! "
        print(f"  {flag}{spec['id']:20s} {out.stat().st_size:6d}B  halo={qc['halo_ratio']:.4f} "
              f"corner={qc['corner_alpha']} foot_y={qc['measured_foot_y']} size={w}x{h}")
    report = merge_entries(entries)
    print("merged", report)
    return 0 if all(e["qc"]["halo_ok"] for e in entries) else 2


if __name__ == "__main__":
    raise SystemExit(main())
