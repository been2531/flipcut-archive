"""Audit every drawn overlay in a window for (a) running off the frame and
(b) colliding with another drawn element.

Why: the Darién wordmark at 7.4 s was drawn ~5x the frame width (only `én`
visible, IMG_2282), and at 15.2 s the `30,000 km` badge plate landed on the
`Pan-American Highway` label. Both are only visible by looking at what is
actually drawn, so this replays the real layout pass and measures the sprite
footprints (plus a chip's own plate, which `it["box"]` does not include).

    GGT_EP=... python3 dbg/overflow_audit.py [t0] [t1]
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import comp  # noqa: E402
import render_v2  # noqa: E402
from gv2 import H, W  # noqa: E402

TEXTISH = {"wordmark", "label", "display", "chip", "number", "capital", "quote"}


def footprint(it):
    """(x0, y0, x1, y1) of what is actually painted, plate included."""
    x, y = it["anchor"]
    spr = it.get("spr")
    kind = it["ov"]["kind"]
    if spr is None:
        return it.get("box")
    if kind == "chip":
        # the pill is not its text: `_chip` paints a plate of (spr + 46) x
        # (spr·1.34) and drops a shadow 0.10·h lower with a 0.14·h blur, so the
        # painted footprint reaches ~0.38·h under the plate's bottom edge. This
        # is the band that lay across `Pan-American Highway` at 15.2 s.
        w, h = spr.width + 46, spr.height * 1.34
        return (x - w / 2, y - h / 2, x + w / 2, y + h / 2 + h * 0.38)
    return it["box"]


def main(a=0.0, b=15.0):
    story, tl = render_v2.load()
    cam_obj = render_v2.build_camera(story, tl)
    comp.set_grade(story)
    comp.ensure_plan(story, tl, cam_obj)
    fps = 30
    off, coll = [], []
    worst_pairs = {}
    for i in range(int(round(a * fps)), int(round(b * fps))):
        t = i / fps
        cam = cam_obj.at(t)
        items = comp.collect(story, tl, cam, t)
        comp.layout(items, cam, t)
        boxes = []
        for it in items:
            if "box" not in it or it["ov"]["kind"] not in TEXTISH:
                continue
            fp = footprint(it)
            if fp is None:
                continue
            x0, y0, x1, y1 = fp
            if x0 < -0.5 or y0 < -0.5 or x1 > W + 0.5 or y1 > H + 0.5:
                off.append((round(t, 2), it["ov"]["kind"], it["ov"].get("text"),
                            [round(v) for v in fp]))
            boxes.append((it, fp))
        for j in range(len(boxes)):
            for k in range(j + 1, len(boxes)):
                (ia, ba), (ib, bb) = boxes[j], boxes[k]
                ix = max(0.0, min(ba[2], bb[2]) - max(ba[0], bb[0]))
                iy = max(0.0, min(ba[3], bb[3]) - max(ba[1], bb[1]))
                if ix <= 0 or iy <= 0:
                    continue
                share = ix * iy / min((ba[2] - ba[0]) * (ba[3] - ba[1]),
                                      (bb[2] - bb[0]) * (bb[3] - bb[1]))
                key = (ia["ov"]["kind"], ia["ov"].get("text"), ib["ov"]["kind"],
                       ib["ov"].get("text"))
                rec = worst_pairs.get(key)
                if rec is None or share > rec[0]:
                    worst_pairs[key] = (round(share, 3), round(t, 2))
                if share > 0.05:
                    coll.append((round(t, 2), key, round(share, 3)))
    print(f"window {a}-{b}s  frames {int((b - a) * fps)}")
    print(f"OFF-FRAME frames: {len(off)}")
    for r in off[:10]:
        print("   ", r)
    print(f"COLLISION frames (>5% of the smaller box): {len(coll)}")
    seen = set()
    for r in coll:
        if r[1] in seen:
            continue
        seen.add(r[1])
        print("   ", r)
    print("worst pair shares:")
    for k, v in sorted(worst_pairs.items(), key=lambda kv: -kv[1][0])[:12]:
        print("   ", v, k)


if __name__ == "__main__":
    main(*[float(x) for x in sys.argv[1:3]])
