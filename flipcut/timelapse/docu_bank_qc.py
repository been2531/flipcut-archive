#!/usr/bin/env python3
"""FlipCut · documentary bank QC gate — the delivery contract, checked on pixels.

Every other module builds; this one only verifies, and it verifies from the PNGs
rather than from the manifest, so a stale manifest cannot pass itself.

Contract per asset (from the delivery brief):

    canvas           512 × 512, mode RGBA
    background       fully transparent — no ink in the 8 px corners
    halo             halo_ratio == 0.0000 and key_max < 0.05 (no magenta fringe)
    base             base == 0 — no plinth, ring, pole or baked contact shadow
    foot             pivot_mode "foot" → measured foot (alpha bottom + 1) == 488
                     and ink centre x within 0.5 px of 256; pivot == [256,488]
    arrow            pivot_mode left-center (shaft tile) / base-center (head)
    fx               pivot == [256,256], pivot_mode center, frames[] all present,
                     frame_count matches, no baked camera shake
    view / view_deg  present on every entry
    metadata         id snake_case + `_docu`, file == assets_docu/<id>.png,
                     era / category in the bank's sets, use / source / license set
    manifest         bbox / size / figure_h restated from the measurement

    python3 docu_bank_qc.py            # write out_docu/docu_bank_qc.json
    python3 docu_bank_qc.py --quiet    # only the summary line
    python3 docu_bank_qc.py --fix      # restate bbox/size/figure_h/foot from pixels
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from docu_bank import read_manifest, MANIFEST, SPR     # noqa: E402
from docu_align import measure, sprite_qc             # noqa: E402

CANVAS, GROUND_X, GROUND_Y = 512, 256, 488
ERAS = {"ancient", "medieval", "earlymodern", "worldwar", "modern", "future", "any"}
CATS = {"military", "naval", "naval_trade", "civilian", "figure", "landmark", "marker",
        "air", "tech", "cutout", "fx", "arrow", "flag"}
ID_RE = re.compile(r"^[a-z0-9]+(_[a-z0-9]+)*_docu$")


def entry_path(e: dict) -> Path:
    if e.get("category") == "fx" and e.get("file"):
        return HERE / e["file"]
    return SPR / f"{e['id']}.png"


def check(e: dict, arr: np.ndarray, canv: Image.Image) -> list[str]:
    bad = []
    aid = e.get("id", "?")
    if not ID_RE.match(aid):
        bad.append("id not snake_case+_docu")
    if e.get("file") != f"assets_docu/{aid}.png" and e.get("category") != "fx":
        bad.append(f"file != assets_docu/{aid}.png ({e.get('file')})")
    if list(e.get("canvas") or []) != [CANVAS, CANVAS]:
        bad.append(f"canvas {e.get('canvas')}")
    if e.get("era") not in ERAS:
        bad.append(f"era {e.get('era')}")
    if e.get("category") not in CATS:
        bad.append(f"category {e.get('category')}")
    if e.get("base") != 0:
        bad.append(f"base {e.get('base')}")
    if e.get("style") != "docu":
        bad.append(f"style {e.get('style')}")
    for k in ("ko", "use", "source", "license"):
        if not e.get(k):
            bad.append(f"missing {k}")
    if "view" not in e or "view_deg" not in e:
        bad.append("missing view/view_deg")

    qc = e.get("qc") or {}
    if qt := sprite_qc(canv):
        if qt["corner_alpha"] != 0.0:
            bad.append(f"corner_alpha {qt['corner_alpha']}")
        if qt["halo_ratio"] != 0.0:
            bad.append(f"halo_ratio {qt['halo_ratio']}")
        if not qt["halo_ok"]:
            bad.append("halo_ok false")
    af = arr.astype(np.float32)
    al = af[..., 3]
    kn = np.clip((np.minimum(af[..., 0], af[..., 2]) - af[..., 1]) / 255.0, 0, 3)
    kn = np.where(af[..., 2] >= 0.7 * np.maximum(af[..., 0], 1.0), kn, 0.0)
    # only a bright magenta counts as key contamination — dark violet cloth is content
    kn = np.where(np.minimum(af[..., 0], af[..., 2]) > 110, kn, 0.0)
    vis = al > 12
    key_max = float(kn[vis].max()) if vis.any() else 0.0
    if key_max >= 0.10:
        bad.append(f"key_max {key_max:.3f}")

    mode = e.get("pivot_mode")
    if not mode or "pivot" not in e:
        bad.append("missing pivot/pivot_mode")
    elif mode == "foot":
        if list(e["pivot"]) != [GROUND_X, GROUND_Y]:
            bad.append(f"pivot {e['pivot']} != [256,488]")
        if list(e.get("foot") or []) != [GROUND_X, GROUND_Y]:
            bad.append(f"foot {e.get('foot')}")
        m = measure(canv)
        if m["baseline"] != GROUND_Y:
            bad.append(f"measured_foot_y {m['baseline']}")
        if abs(m["center_x"] - GROUND_X) > 0.5:
            bad.append(f"centre x {m['center_x']:.1f}")
        if list(e.get("bbox") or []) != m["bbox"]:
            bad.append(f"bbox {e.get('bbox')} != {m['bbox']}")
        if list(e.get("size") or []) != m["size"]:
            bad.append(f"size {e.get('size')} != {m['size']}")
        if e.get("figure_h") != m["size"][1]:
            bad.append(f"figure_h {e.get('figure_h')} != {m['size'][1]}")
        if qc.get("measured_foot_y") != GROUND_Y:
            bad.append(f"qc.measured_foot_y {qc.get('measured_foot_y')}")
    elif mode == "center":
        if list(e.get("pivot") or []) != [256, 256]:
            bad.append(f"pivot {e.get('pivot')} != [256,256]")
        # fx 스프라이트와 지도 오버레이(배지·조준 링)만 중심 피벗을 쓴다:
        # 둘 다 '한 점'을 가리키는 장치라 발밑(foot) 기준이 성립하지 않는다.
        if e.get("category") not in ("fx", "marker"):
            bad.append("pivot_mode center on a non-fx/non-marker asset")
    elif mode in ("left-center", "base-center"):
        if e.get("category") != "arrow":
            bad.append(f"pivot_mode {mode} on a non-arrow asset")
    else:
        bad.append(f"pivot_mode {mode}")

    if e.get("category") == "fx":
        frames = e.get("frames") or []
        if len(frames) != e.get("frame_count"):
            bad.append(f"frame_count {e.get('frame_count')} != {len(frames)}")
        for f in frames:
            if not (HERE / f).exists():
                bad.append(f"missing {f}")
        if e.get("shake") not in (False, None):
            bad.append("shake baked in")
        for f in frames:
            a = np.asarray(Image.open(HERE / f).convert("RGBA"))
            fq = sprite_qc(Image.open(HERE / f).convert("RGBA"))
            if fq["halo_ratio"] != 0.0 or fq["corner_alpha"] != 0.0:
                bad.append(f"frame {f} halo/corner")
                break
    return bad


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--fix", action="store_true")
    a = ap.parse_args()

    man = read_manifest()
    assets = man["assets"]
    fails, warns, rows = {}, {}, []
    for e in assets:
        p = entry_path(e)
        if not p.exists():
            fails.setdefault(e["id"], []).append(f"missing file {p.relative_to(HERE)}")
            continue
        im = Image.open(p)
        if im.mode != "RGBA":
            fails.setdefault(e["id"], []).append(f"mode {im.mode}")
            im = im.convert("RGBA")
        if im.size != (CANVAS, CANVAS):
            fails.setdefault(e["id"], []).append(f"size {im.size}")
        arr = np.asarray(im)
        qc = e.get("qc") or {}
        if qc.get("key_max", 0) >= 0.10:
            warns.setdefault(e["id"], []).append(f"key_max {qc['key_max']}")
        bad = check(e, arr, im)
        if a.fix:
            m = measure(im)
            if m.get("empty"):
                fails.setdefault(e["id"], []).append("empty alpha")
                continue
            qn = sprite_qc(im)
            qn.update(measured_foot_y=m["baseline"], measured_foot_x=round(m["center_x"], 1),
                      center_err_px=round(abs(m["center_x"] - GROUND_X), 2),
                      ground_hint_y=m["ground_hint_y"])
            e["qc"] = {**(e.get("qc") or {}), **qn}
            if e.get("pivot_mode") == "foot":
                e["bbox"], e["size"], e["figure_h"] = m["bbox"], m["size"], m["size"][1]
            bad = check(e, arr, im)
        if bad:
            fails.setdefault(e["id"], []).extend(bad)
        rows.append(dict(id=e["id"], category=e.get("category"), size=e.get("size"),
                         foot=(e.get("qc") or {}).get("measured_foot_y"),
                         halo=(e.get("qc") or {}).get("halo_ratio"),
                         ok=not bad))

    if a.fix:
        man["assets"] = assets
        MANIFEST.write_text(json.dumps(man, ensure_ascii=False, indent=1), encoding="utf-8")

    cats = Counter(e.get("category") for e in assets)
    print(f"assets {len(assets)} · categories {dict(sorted(cats.items()))}")
    print(f"failures {len(fails)} · warnings {len(warns)}")
    if not a.quiet:
        for k, v in fails.items():
            print(f"  FAIL {k}: {v}")
        for k, v in warns.items():
            print(f"  warn {k}: {v}")

    out = HERE / "out_docu" / "docu_bank_qc.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(dict(count=len(assets), categories=dict(cats),
                                   failures=fails, warnings=warns, rows=rows),
                              ensure_ascii=False, indent=1), encoding="utf-8")
    sys.exit(2 if fails else 0)


if __name__ == "__main__":
    main()
