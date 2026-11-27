"""Before/after sheet for the burst-rhythm change in camera_burst.py.

    python3 cam_rhythm_sheet.py   ->  downloads/uk_v2_cam_rhythm_before_after.png

A  0-15 s, after: a pulse roughly every 1.5 s, peak 12.0 px/frame.
A' 0-15 s, before: flat 0.5-2.5 px/frame for seven seconds, then 18.6 in one burst.
B  the whole 83 s, after: the longest stall between moves is 1.77 s.
B' the whole 83 s, before: 47.4-61.0 s has no move at all (12.6 s).
C  the numbers, read from out/cam_burst_replay_{before,after}.json.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

import cam_burst_replay as R                   # noqa: E402
import render_v2                               # noqa: E402

OUT = Path("/workspace/downloads/uk_v2_cam_rhythm_before_after.png")
FONTS = Path("/workspace/research/fonts")
INK = (238, 240, 244)
DIM = (150, 158, 172)
OLD = (140, 152, 182)
NEW = (110, 220, 160)
TICK = (232, 200, 120)
D = {}


def trace(before, story, tl, t1):
    mod = R.load_module(before)
    cam = R.build(mod, story, tl)
    ts, pf, _pm, _zr = R.screen_speed(cam, 0.0, t1)
    return ts, pf, R.events_of(mod, cam)


def panel(d, box, ts, pf, ev, title, tmax, ymax, col, label_step=5):
    x0, y0, x1, y1 = box
    d.rectangle([x0, y0, x1, y1], outline=(52, 58, 70))
    d.text((x0 + 8, y0 - 22), title, font=D["h"], fill=INK)
    X = lambda t: x0 + 34 + (t / tmax) * (x1 - x0 - 54)
    Y = lambda v: y1 - 24 - (min(v, ymax) / ymax) * (y1 - y0 - 40)
    k = 0
    while k <= ymax:
        d.line([(x0 + 34, Y(k)), (x1 - 20, Y(k))], fill=(30, 34, 40))
        d.text((x0 + 4, Y(k) - 7), str(k), font=D["f"], fill=DIM)
        k += label_step
    step = 1 if tmax <= 20 else 10
    for t in range(0, int(tmax) + 1, step):
        d.line([(X(t), y1 - 20), (X(t), y1 - 14)], fill=(70, 76, 88))
        d.text((X(t) - 8, y1 - 17), f"{t}", font=D["f"], fill=DIM)
    for e in ev:
        d.line([(X(e["t0"]), y1 - 20), (X(e["t1"]), y1 - 20)], fill=TICK, width=3)
    pts = [(X(ts[i]), Y(pf[i])) for i in range(0, len(ts), 2)]
    d.line(pts, fill=col, width=2)
    d.text((x0 + 40, y0 + 5), "yellow ticks = burst windows", font=D["f"], fill=TICK)


def main():
    story, tl = render_v2.load()
    ts1, pf1, ev1 = trace(False, story, tl, 15.0)
    ts0, pf0, ev0 = trace(True, story, tl, 15.0)
    ts1f, pf1f, ev1f = trace(False, story, tl, tl["total"])
    ts0f, pf0f, ev0f = trace(True, story, tl, tl["total"])
    a = json.loads((ROOT / "out" / "cam_burst_replay_before.json").read_text())
    b = json.loads((ROOT / "out" / "cam_burst_replay_after.json").read_text())

    W, H = 1440, 1215
    im = Image.new("RGB", (W, H), (12, 14, 18))
    d = ImageDraw.Draw(im)
    D["h"] = ImageFont.truetype(str(FONTS / "Montserrat-SemiBold.ttf"), 17)
    D["f"] = ImageFont.truetype(str(FONTS / "Montserrat-Regular.ttf"), 13)
    D["b"] = ImageFont.truetype(str(FONTS / "Montserrat-SemiBold.ttf"), 15)
    D["t"] = ImageFont.truetype(str(FONTS / "Montserrat-SemiBold.ttf"), 25)
    d.text((28, 18), "UK camera rhythm - one burst per segment vs rhythm-split (camera_burst.py)",
           font=D["t"], fill=INK)
    d.text((28, 50), "map displacement per frame (px at 1080x1920) · grey = before, "
                     "green = after · same authored compositions both times",
           font=D["f"], fill=DIM)

    panel(d, (34, 96, W - 34, 300), ts1, pf1, ev1,
          "A · 0-15 s AFTER: a pulse every ~1.5 s, peak 12.0 px/frame", 15.0, 20, NEW)
    panel(d, (34, 330, W - 34, 534), ts0, pf0, ev0,
          "A' · 0-15 s BEFORE: flat 0.5-2.5 px/frame for 7 s, then 18.6 px/frame inside one burst",
          15.0, 20, OLD)
    panel(d, (34, 572, W - 34, 776), ts1f, pf1f, ev1f,
          "B · full 83 s AFTER: longest stall between moves 1.77 s", tl["total"], 26, NEW, 10)
    panel(d, (34, 806, W - 34, 1010), ts0f, pf0f, ev0f,
          "B' · full 83 s BEFORE: 12.6 s with no move at all (47.4-61.0 s), 22 bursts",
          tl["total"], 26, OLD, 10)

    rows = [("bursts in 83 s", a["bursts"], b["bursts"]),
            ("moving share", f"{a['moving_share'] * 100:.1f} %", f"{b['moving_share'] * 100:.1f} %"),
            ("longest gap between moves", f"{a['max_burst_gap_s']} s", f"{b['max_burst_gap_s']} s"),
            ("longest still stretch", f"{a['max_still_s']} s", f"{b['max_still_s']} s"),
            ("peak in 0-15 s", f"{a['px_max_0_15']} px/f", f"{b['px_max_0_15']} px/f"),
            ("peak / median move", f"{a['peak_to_median_ratio']}", f"{b['peak_to_median_ratio']}"),
            ("zoom-rate p95", f"{a['zoom_rate_p95_pct_s']} %/s", f"{b['zoom_rate_p95_pct_s']} %/s")]
    y = 1032
    d.text((34, y), "C · measured on the curve the renderer evaluates (cam_burst_replay.py)",
           font=D["h"], fill=INK)
    cols = [34, 340, 520]
    d.text((cols[1], y + 26), "before", font=D["f"], fill=DIM)
    d.text((cols[2], y + 26), "after", font=D["f"], fill=DIM)
    for i, (k, va, vb) in enumerate(rows):
        yy = y + 46 + i * 20
        d.text((cols[0], yy), k, font=D["f"], fill=(210, 214, 222))
        d.text((cols[1], yy), str(va), font=D["b"], fill=OLD)
        d.text((cols[2], yy), str(vb), font=D["b"], fill=NEW)
    d.text((700, y + 30),
           "Nothing is re-authored: the same compositions are reached at the same times.\n"
           "What changes is when the travel happens inside a long hold - 2 to 6 pulses\n"
           "instead of one violent snap at the end of 7-13 still seconds.", font=D["f"], fill=DIM)
    im.save(OUT)
    print("saved", OUT, im.size)


if __name__ == "__main__":
    main()
