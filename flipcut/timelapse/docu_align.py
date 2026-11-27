#!/usr/bin/env python3
"""FlipCut · docu bank alignment — one foot/anchor convention for every sprite.

The bank had two foot definitions in flight: `docu_assets.build()` measured the
*ground line* (the last row carrying ≥22 % of the sprite's peak width, so a
dangling spear butt was ignored) while `docu_marker_cut` / `docu_fx` used the
*alpha bottom*.  The manifest therefore carried numbers like `foot=[256,425]`
for a sprite whose ink actually ends on row 487, and 77 entries had no `view`
at all.  A map module that trusts `foot` then plants the unit 60 px off.

This module settles on **one** definition, the one the delivery brief asks for:

    foot = (alpha bbox centre x, last ink row + 1)      →  [256, 488]

`+1` because a pixel index is a cell: the bottom-most ink row 487 means the
sprite stands on the y = 488 line, which is the canvas `anchor`.

What it does, per asset (images are shifted, never rescaled — every fit in the
bank is ≤ 470 px so a sprite always fits above the 488 baseline):

1. measure ink with alpha > 24/255 (same threshold the pack builders use);
2. translate so the ink bottom sits on 488 and its horizontal centre on 256;
   an integer shift leaves at most a 0.5 px centre residual, which is recorded
   rather than hidden (a sub-pixel resample would soften every edge);
3. rewrite `bbox`, `size`, `figure_h`, `foot`, `anchor`, `pivot`, `pivot_mode`,
   `view`, `view_deg`, `use`, and `qc.measured_foot_x/y`, `qc.center_err_px`,
   `qc.ground_hint_y` (the legacy mass-based ground line, kept as information
   for the sheet module), `qc.halo_ratio`, `qc.corner_alpha`, `qc.halo_ok`;
4. log every shift it applied (id → dx, dy) so the run is reproducible.

    python3 docu_align.py              # realign + rewrite manifest
    python3 docu_align.py --check      # measure and report, write nothing

Exceptions, by pivot contract (never moved):

* `arrow_*`           — shaft `pivot=[0,256] left-center`, head `base-center`;
                        a tile must keep its seam on x = 0 / its base on 488.
* `fx_*`              — `pivot=[256,256] center`; the effect grows from the
                        frame centre, its alpha bottom is the frame, not a foot.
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

from docu_bank import read_manifest, MANIFEST, SPR  # noqa: E402

CANVAS, GROUND_X, GROUND_Y = 512, 256, 488
INK_T = 24                     # alpha > 24/255 counts as ink (pack builder convention)

# ---------------------------------------------------------------- view / use
VIEW_34 = "3/4 aerial (legacy map sprite, horizon-free)"
VIEW_NOTE_34 = ("nominal 3/4 aerial convention for legacy sprites — the exact camera "
                "angle was not recorded at generation time; the v2 pack items are the "
                "only true 90° top-down sprites in the bank")

USE_BY_CATEGORY = {
    "military": "{ko} — 지상 교전·진군·주둔 컷의 부대 스프라이트",
    "naval": "{ko} — 해상 봉쇄·호위·상륙 컷의 함정 스프라이트",
    "naval_trade": "{ko} — 항로·교역·공급망 컷의 선박 스프라이트",
    "civilian": "{ko} — 이동·노동·난민 컷의 민간 무리",
    "figure": "{ko} — 발화·기록·대치 컷의 인물 스프라이트",
    "landmark": "{ko} — 지도 위 장소 고정용 랜드마크",
    "marker": "{ko} — 지도 위 거점·시설 표식",
    "air": "{ko} — 공습·초계·타격 비트의 항공 스프라이트",
    "tech": "{ko} — 기술·공급망 브리핑 컷의 시설",
    "flag": "{ko} — 국가 표시 플레이트",
}

SKIP = ("arrow_", "fx_")


# --------------------------------------------------------------------- measure
def ink_mask(arr: np.ndarray) -> np.ndarray:
    return arr[..., 3] > INK_T


def measure(canv: Image.Image) -> dict:
    """Ink geometry on the delivery convention (foot = alpha bottom, centred)."""
    arr = np.asarray(canv.convert("RGBA"))
    m = ink_mask(arr)
    ys, xs = np.nonzero(m)
    if not ys.size:
        return dict(empty=True)
    x0, x1, y0, y1 = int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max())
    # continuous centre of the ink columns: pixel i spans [i, i+1)
    cx = (x0 + x1 + 1) / 2.0
    baseline = y1 + 1                    # last ink row 487 → stands on 488
    # legacy mass-based ground line (last row with ≥22 % of peak ink width)
    width = m.sum(1).astype(np.float32)
    peak = width.max() if width.size else 0.0
    rows = np.where(width >= max(3.0, peak * 0.22))[0]
    ground = int(rows.max()) + 1 if rows.size else baseline
    band = ys >= y1 - max(1, int(round((y1 - y0 + 1) * 0.03)))
    contact_x = float((xs[band].min() + xs[band].max() + 1) / 2.0) if band.any() else cx
    return dict(empty=False, bbox=[x0, y0, x1 + 1, y1 + 1], size=[x1 - x0 + 1, y1 - y0 + 1],
                center_x=cx, baseline=baseline, ground_hint_y=ground,
                contact_x=contact_x, ink_px=int(m.sum()))


def shift_image(canv: Image.Image, dx: int, dy: int) -> Image.Image:
    """Integer translate with transparent fill (no resample — edges stay crisp)."""
    if dx == 0 and dy == 0:
        return canv
    arr = np.asarray(canv.convert("RGBA"))
    out = np.zeros_like(arr)
    H, W = arr.shape[:2]
    sx0, dx0 = (0, dx) if dx >= 0 else (-dx, 0)
    sy0, dy0 = (0, dy) if dy >= 0 else (-dy, 0)
    w = W - abs(dx)
    h = H - abs(dy)
    if w <= 0 or h <= 0:
        raise ValueError("shift larger than canvas")
    out[dy0:dy0 + h, dx0:dx0 + w] = arr[sy0:sy0 + h, sx0:sx0 + w]
    return Image.fromarray(out, "RGBA")


def despill_specks(canv: Image.Image, thr: float = 0.045, max_px: int = 64) -> Image.Image:
    """Repaint isolated magenta specks (≤ max_px connected) from the nearest clean pixel.

    The bank promises "no key colour left".  Long before this module existed a few
    sprites kept single-pixel violet specks — a hair strand blended 25 % into the
    key plate, a lattice gap in a cut-out.  They are invisible at map scale but
    they fail a pixel-exact gate, so they are cleaned: only *small islands* are
    repainted, which leaves a genuinely purple tunic or a blue glass pane alone
    (those are large connected regions).
    """
    arr = np.asarray(canv).astype(np.float32)
    rgb, al = arr[..., :3], arr[..., 3] / 255.0
    kn = np.clip((np.minimum(rgb[..., 0], rgb[..., 2]) - rgb[..., 1]) / 255.0, 0, 3)
    # a key pixel is magenta/violet: blue has to sit near red.  Pure red paint
    # (a 206,17,38 arrow) and warm rust also raise min(R,B)−G, so require B ≥ 0.7 R.
    bluish = rgb[..., 2] >= 0.7 * np.maximum(rgb[..., 0], 1.0)
    bright = np.minimum(rgb[..., 0], rgb[..., 2]) > 110      # the key is a bright magenta
    bad = (kn > thr) & (al > 0.02) & bluish & bright
    if not bad.any():
        return canv
    lab, n = ndimage.label(bad)
    sizes = ndimage.sum(bad, lab, range(1, n + 1))
    small = np.zeros(n + 1, bool)
    small[1:] = sizes <= max_px
    fix = small[lab]
    if not fix.any():
        return canv
    good = ~bad | ~fix
    _, (iy, ix) = ndimage.distance_transform_edt(~good, return_indices=True)
    out = rgb.copy()
    out[fix] = rgb[iy[fix], ix[fix]]
    ex = np.clip(np.minimum(out[..., 0], out[..., 2]) - out[..., 1] - 2, 0, None)
    ex = np.where(fix, ex, 0)[..., None]
    out = out - np.dstack([ex * 0.6, ex * 0.05, ex * 0.95])
    return Image.fromarray(np.dstack([np.clip(out, 0, 255), arr[..., 3]]).astype(np.uint8), "RGBA")


# ------------------------------------------------------------------------ QC
def sprite_qc(canv: Image.Image) -> dict:
    arr = np.asarray(canv.convert("RGBA")).astype(np.float32)
    al = arr[..., 3] / 255.0
    edge = (al > 0.12) & (al < 0.55)
    if edge.any():
        ec = arr[..., :3][edge]
        pink = float(np.mean(np.minimum(ec[:, 0], ec[:, 2]) - ec[:, 1]))
        kn = np.clip((np.minimum(ec[:, 0], ec[:, 2]) - ec[:, 1]) / 255.0, 0, 1)
        halo = float(np.mean(kn > 0.25))
        bright = float(np.mean(ec.mean(-1)))
    else:
        pink = halo = bright = 0.0
    band = ((al > 0.05) & (al < 0.985)) | ndimage.binary_dilation(
        (al > 0.05) & (al < 0.985), np.ones((3, 3)))
    keyness = np.clip((np.minimum(arr[..., 0], arr[..., 2]) - arr[..., 1]) / 255.0, 0, 3)
    edge_key = float(keyness[band].mean()) if band.any() else 0.0
    return dict(edge_pink=round(pink, 2), halo_ratio=round(halo, 4),
                edge_bright=round(bright, 1), cover=round(float((al > 0.5).mean()), 4),
                corner_alpha=round(float(al[:8, :8].max()), 3),
                edge_key=round(edge_key, 4),
                halo_ok=bool(round(halo, 4) == 0.0 and float(al[:8, :8].max()) == 0.0
                             and edge_key < 0.02))


# ------------------------------------------------------------------- per asset
def view_fields(e: dict) -> dict:
    """Fill `view` / `view_deg` truthfully per category (never invents 90°)."""
    cat, view = e.get("category"), e.get("view")
    if cat == "arrow":
        return dict(view=view or "top-down 90°", view_deg=90)
    if cat == "fx":
        return dict(view=view or "top-down 90°", view_deg=e.get("view_deg", 90))
    if (view or "").startswith(("front silhouette", "front (orthographic", "front-facing")):
        return dict(view=view, view_deg=0)
    if view == "side_elevation_sea_level":
        return dict(view=view, view_deg=0)
    if cat == "flag":
        return dict(view=view, view_deg=0)
    if e.get("view_deg") == 90:
        return dict(view=view, view_deg=90)
    return dict(view=VIEW_34, view_deg=45, view_note=VIEW_NOTE_34)


def align_entry(e: dict, qc_only=False) -> tuple[dict, dict]:
    """Realign one sprite file to foot=[256,488] and return (entry, log)."""
    path = SPR / f"{e['id']}.png"
    if not path.exists():
        f = e.get("file")
        path = HERE / f if f else path
    canv = Image.open(path).convert("RGBA")
    if canv.size != (CANVAS, CANVAS):
        canv = canv.resize((CANVAS, CANVAS), Image.LANCZOS)

    before = np.asarray(canv)
    canv = despill_specks(canv)
    specks_changed = not np.array_equal(before, np.asarray(canv))
    cat = e.get("category")
    if cat in ("fx",) or str(e.get("id", "")).startswith(SKIP):
        m = measure(canv)
        log = dict(id=e["id"], moved=False, skip="pivot contract (arrow tile / fx centre)")
        e.update(view_fields(e))
        if cat == "fx":
            e.setdefault("pivot", [256, 256])
            e["pivot_mode"] = "center"
            e.setdefault("align", "center")
            e.setdefault("anchor", [GROUND_X, GROUND_Y])
        qc = dict(e.get("qc") or {})
        qc.update({k: v for k, v in sprite_qc(canv).items()})
        qc["measured_foot_y"] = m.get("baseline")
        qc["measured_foot_x"] = round(m.get("center_x", 0), 1)
        e["qc"] = qc
        e.setdefault("canvas", [CANVAS, CANVAS])
        e.setdefault("base", 0)
        e.setdefault("style", "docu")
        return e, log

    m0 = measure(canv)
    if m0.get("empty"):
        raise RuntimeError(f"{e['id']}: empty alpha")
    dx = int(round(GROUND_X - m0["center_x"]))
    dy = int(GROUND_Y - m0["baseline"])
    # never push ink off the top or side; the bank's fit ≤ 470 makes dy safe
    new_top = m0["bbox"][1] + dy
    if new_top < 0:
        dy -= new_top
    if m0["bbox"][0] + dx < 0:
        dx = -m0["bbox"][0]
    if m0["bbox"][2] + dx > CANVAS:
        dx = CANVAS - m0["bbox"][2]
    if not qc_only:
        canv = shift_image(canv, dx, dy)
    m = measure(canv) if not qc_only else measure(shift_image(canv, dx, dy))

    qc = dict(e.get("qc") or {})
    qc.update(sprite_qc(canv if not qc_only else shift_image(canv, dx, dy)))
    qc["measured_foot_y"] = m["baseline"]
    qc["measured_foot_x"] = round(m["center_x"], 1)
    qc["center_err_px"] = round(abs(m["center_x"] - GROUND_X), 2)
    qc["ground_hint_y"] = m["ground_hint_y"]
    qc["contact_x"] = round(m["contact_x"], 1)

    e.update(canvas=[CANVAS, CANVAS], bbox=m["bbox"], size=m["size"],
             anchor=[GROUND_X, GROUND_Y], foot=[GROUND_X, GROUND_Y],
             figure_h=m["size"][1], base=0, style=e.get("style", "docu"),
             pivot=[GROUND_X, GROUND_Y], pivot_mode="foot", qc=qc)
    e.update(view_fields(e))
    if not e.get("use"):
        e["use"] = USE_BY_CATEGORY.get(cat, "{ko}").format(ko=e.get("ko", e["id"]))
    if not qc_only and (dx or dy or specks_changed):
        canv.save(path, optimize=True)
    return e, dict(id=e["id"], moved=bool(dx or dy), dx=dx, dy=dy,
                   specks_cleaned=bool(specks_changed),
                   foot_before=[round(m0["center_x"], 1), m0["baseline"]],
                   foot_after=[round(m["center_x"], 1), m["baseline"]])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()

    man = read_manifest()
    out, logs, bad = [], [], []
    for e in man["assets"]:
        e2, log = align_entry(dict(e), a.check)
        out.append(e2)
        logs.append(log)
        qc = e2["qc"]
        ok_foot = qc.get("measured_foot_y") == GROUND_Y
        if e2.get("category") not in ("fx",) and not str(e2["id"]).startswith("arrow_"):
            if not ok_foot or qc.get("center_err_px", 0) > 0.5:
                bad.append((e2["id"], qc.get("measured_foot_y"), qc.get("center_err_px")))
        if not qc.get("halo_ok", False):
            bad.append((e2["id"], "halo", qc.get("halo_ratio")))

    moved = [l for l in logs if l.get("moved")]
    print(f"assets {len(out)} · retranslated {len(moved)} · foot/centre failures {len(bad)}")
    for l in moved:
        print(f"  moved {l['id']:34s} d=({l['dx']:+d},{l['dy']:+d}) "
              f"{l['foot_before']} → {l['foot_after']}")
    if bad:
        for b in bad:
            print("  BAD", b)

    if not a.check:
        man["assets"] = out
        man["count"] = len(out)
        man["anchor"] = [GROUND_X, GROUND_Y]
        man["convention"] = ("foot = (alpha bbox centre, last ink row + 1) on the 512 canvas; "
                             "integer-placed, never resampled; pivot_mode=foot unless an asset "
                             "declares a pivot contract (arrow tile/head, fx centre)")
        MANIFEST.write_text(json.dumps(man, ensure_ascii=False, indent=1), encoding="utf-8")
        (HERE / "out_docu").mkdir(exist_ok=True)
        (HERE / "out_docu" / "docu_align_qc.json").write_text(json.dumps(
            dict(count=len(out), retranslated=len(moved), failures=bad,
                 shifts=[l for l in logs if l.get("moved")], logs=logs),
            ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"manifest rewritten: {MANIFEST} ({len(out)} assets)")
    sys.exit(2 if bad else 0)


if __name__ == "__main__":
    main()
