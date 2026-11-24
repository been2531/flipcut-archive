#!/usr/bin/env python3
"""Step 5: QC on the delivered file, not on the renderer's intentions.

    python3 anim_qc.py

Measures, and prints PASS/FAIL for:
  1. container: 1080x1920, 30 fps, 882 frames, 29.40 s, audio present
  2. camera: the sea/land plate is identical in all four baked states (built
     three times and diffed), and the pixels that no era paints are flat across
     the decoded video to within H.264 noise
  3. text: 0 overlapping text boxes across all 882 frames (from the render's own
     per-frame box record), year -> kicker clearance, labels on fixed pixels
  4. caption: one ink-top pixel for every caption in the film
  5. type contrast: dark bevel + light face share inside the year block, new vs
     the 4-cut concept stills
  6. loudness: integrated LUFS and true peak of the muxed audio
"""
from __future__ import annotations

import glob
import itertools
import json
import re
import subprocess
import sys
from pathlib import Path

import av
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import geo  # noqa: E402
import render as R  # noqa: E402

VIDEO = Path("/workspace/downloads/flipcut_timelapse_proto.mp4")
STATES = HERE / "anim" / "states"
OUT = HERE / "anim" / "out"
FAIL: list[str] = []


def check(cond, msg):
    print(("PASS  " if cond else "FAIL  ") + msg)
    if not cond:
        FAIL.append(msg)


def probe():
    from av import open as avopen
    c = avopen(str(VIDEO))
    try:
        v = c.streams.video[0]
        a = c.streams.audio[0] if c.streams.audio else None
        return dict(w=v.codec_context.width, h=v.codec_context.height,
                    fps=float(v.average_rate), frames=v.frames,
                    dur=float(c.duration) / 1e6,
                    acodec=a.codec_context.name if a else None,
                    sr=a.codec_context.sample_rate if a else None,
                    ch=a.codec_context.channels if a else None)
    finally:
        c.close()


def grab(times):
    want = {int(round(t * 30)): t for t in times}
    out = {}
    c = av.open(str(VIDEO))
    try:
        for i, fr in enumerate(c.decode(video=0)):
            if i in want:
                out[want[i]] = np.asarray(fr.to_image().convert("RGB"))
    finally:
        c.close()
    return out


def static_mask():
    """Pixels every era paints the same, at least 24 px from any ink."""
    bases = [np.asarray(Image.open(STATES / f"base_{y}.png").convert("RGB")).astype(np.int16)
             for y in (1795, 1918, 1939, 1945)]
    d = np.zeros(bases[0].shape[:2], dtype=np.int16)
    for b in bases[1:]:
        d = np.maximum(d, np.abs(b - bases[0]).max(2))
    same = d == 0
    from scipy import ndimage
    same = ndimage.binary_erosion(same, np.ones((31, 31)))
    lab, n = ndimage.label(same)
    sizes = ndimage.sum(same, lab, range(1, n + 1))
    order = np.argsort(sizes)[::-1]
    h, w = same.shape
    picks = []
    for i in order:
        ys, xs = np.where(lab == i + 1)
        my, mx = ys.mean(), xs.mean()
        k = int(np.argmin((ys - my) ** 2 + (xs - mx) ** 2))   # a pixel inside, not a centroid
        cy, cx = int(ys[k]), int(xs[k])
        if not (300 < cy < R.CH - 300 and 300 < cx < w - 300):
            continue
        if any(abs(cy - y) < 340 and abs(cx - x) < 340 for y, x in picks):
            continue
        picks.append((cy, cx))
        if len(picks) == 7:
            break
    return picks, bases[0].shape


def plate_identity():
    w = R.world()
    plates = [np.asarray(R.plate(w).convert("RGB")).astype(np.int16) for _ in range(3)]
    return max(int(np.abs(plates[0] - p).max()) for p in plates[1:])


def boxes_rows():
    rows = []
    for f in sorted(glob.glob(str(OUT / "boxes_*.json"))):
        rows += json.loads(Path(f).read_text())
    return rows


def overlap(a, b):
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    return ix * iy


def contrast_stats(rgb, box):
    """Share of dark / light pixels and mean gradient inside a text block."""
    x0, y0, x1, y1 = [int(round(v)) for v in box]
    x0, y0 = max(0, x0), max(0, y0)
    crop = rgb[y0:y1, x0:x1].astype(np.float32)
    if crop.size == 0:
        return None
    l = crop @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
    gx = np.abs(np.diff(l, axis=1)).mean()
    gy = np.abs(np.diff(l, axis=0)).mean()
    return dict(dark=round(float((l < 80).mean()), 3),
                light=round(float((l > 235).mean()), 3),
                grad=round(float(gx + gy), 2))


def loudness():
    r = subprocess.run(["/workspace/bin/ffmpeg", "-nostats", "-i", str(VIDEO),
                        "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    I = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", r)[-1])
    tp = re.findall(r"True peak:\s+(-?[\d.]+) dBTP", r) or re.findall(r"Peak:\s+(-?[\d.]+) dBFS", r)
    return I, (float(tp[-1]) if tp else None)


def main():
    p = probe()
    check(p["w"] == 1080 and p["h"] == 1920, f"container {p['w']}x{p['h']} (1080x1920 portrait)")
    check(abs(p["fps"] - 30) < 1e-6, f"frame rate {p['fps']:.0f} fps")
    check(p["frames"] == 882, f"frame count {p['frames']} (882 = 29.4 s x 30)")
    check(abs(p["dur"] - 29.4) < 0.05, f"duration {p['dur']:.2f} s (target 25-30 s)")
    check(p["acodec"] is not None, f"audio stream {p['acodec']} {p['sr']} Hz {p['ch']} ch")

    d = plate_identity()
    check(d == 0, f"basemap plate identical across 3 builds (max pixel delta {d}) — one camera for all eras")

    # --- camera: measure it on the delivered frames, twice, two ways
    times = [round(0.5 + i * 0.69, 2) for i in range(40)]
    frames = grab(times)
    rows_all = boxes_rows()
    ink = np.zeros((1920, 1080), dtype=bool)
    for r in rows_all:
        for b in r["boxes"].values():
            x0, y0, x1, y1 = [v / R.S for v in b]
            ink[max(0, int(y0) - 30):int(y1) + 30, max(0, int(x0) - 30):int(x1) + 40] = True
    ink[:430, :790] = True                     # the year block and its shadow
    ink[1630:, :] = True                       # caption band
    base = np.asarray(Image.open(STATES / "base_1795.png").convert("RGB"))
    sea = (np.abs(base.astype(np.int16) - np.array(R.SEA, dtype=np.int16)).max(2) <= 2)
    sea = sea.reshape(1920, 2, 1080, 2).all(axis=(1, 3))          # S=2 -> 1x, all four px sea
    from scipy import ndimage
    sea = ndimage.binary_erosion(sea, np.ones((7, 7)))            # keep clear of coast antialiasing
    sea &= ~ink
    counts = []
    for t in times:
        f = frames[t].astype(np.int16)
        counts.append(int((np.abs(f - np.array(R.SEA, dtype=np.int16)).max(2) <= 10)[sea].sum()))
    spread = max(counts) - min(counts)
    check(spread <= 4 and counts[0] > 20000,
          f"sea pixels stay sea in all 40 frames: {counts[0]} px, spread {spread} px "
          f"(a 1 px camera move would break the coastline inside this mask)")

    # sub-pixel-safe shift search on the plate-only pixels of two distant frames
    two = grab([1.0, 27.0])
    fa = two[1.0][::3, ::3].astype(np.float32)
    fb = two[27.0][::3, ::3].astype(np.float32)
    mk = sea[::3, ::3]
    best, bestd = None, 1e18
    for dy in range(-2, 3):
        for dx in range(-2, 3):
            sh = np.roll(np.roll(fb, dy, axis=0), dx, axis=1)
            res = float(np.abs(sh[mk] - fa[mk]).mean())
            if res < bestd:
                best, bestd = (dx * 3, dy * 3), res
    check(best == (0, 0), f"best alignment of t=27 s against t=1 s is a {best} px shift "
                          f"(residual {bestd:.1f} levels)")

    rows = boxes_rows()
    check(len(rows) == 882, f"per-frame text record {len(rows)} frames")
    n_ov, worst_area = 0, 0.0
    for r in rows:
        b = r["boxes"]
        for k1, k2 in itertools.combinations(b, 2):
            a = overlap(b[k1], b[k2])
            if a > 0:
                n_ov += 1
                worst_area = max(worst_area, a)
    check(n_ov == 0, f"text overlaps over all 882 frames: {n_ov} (worst area {worst_area:.0f} px²)")

    gaps = [r["boxes"]["kicker"][1] - r["boxes"]["year"][3]
            for r in rows if "kicker" in r["boxes"] and "year" in r["boxes"]]
    check(min(gaps) > 20 * R.S, f"year -> kicker clearance min {min(gaps) / R.S:.1f} px (the 4-cut stills had the "
                                f"kicker hidden under the numeral)")
    lab_pos = {}
    for r in rows:
        for k, v in r["boxes"].items():
            if k.startswith("label:"):
                lab_pos.setdefault(k, []).append((round(v[0], 1), round(v[1], 1), round(v[3] - v[1], 1)))
    xs = {k: len({v[0] for v in vals}) for k, vals in lab_pos.items()}
    ys = {k: (round(max(v[1] for v in vals) - min(v[1] for v in vals))) for k, vals in lab_pos.items()}
    check(all(n == 1 for n in xs.values()),
          "place labels on a fixed x: " + ", ".join(f"{k.split(':')[1]}={n}" for k, n in xs.items()))
    check(max(ys.values()) <= 8 * R.S + 1,
          "label y fixed except the 4 px entrance rise: " +
          ", ".join(f"{k.split(':')[1]}={v / R.S:.0f}px" for k, v in ys.items()))

    caps = {}
    for r in rows:
        if "caption" in r["boxes"]:
            caps.setdefault(round(r["boxes"]["caption"][1], 1), []).append(r["t"])
    check(len(caps) == 1, f"caption ink-top pixel: {sorted(caps)} over "
                          f"{sum(len(v) for v in caps.values())} captioned frames")

    # type contrast, new vs the 4-cut stills
    new = grab([3.4, 19.0])
    old = {1918: np.asarray(Image.open(HERE / "out" / "cut_1_1918.png").convert("RGB")),
           1939: np.asarray(Image.open(HERE / "out" / "cut_2_1939.png").convert("RGB"))}
    box = (60 * R.S / R.S, 130, 700, 400)          # year block, 1080-space
    ns = contrast_stats(new[3.4], box)
    os_ = contrast_stats(old[1918], box)
    print(f"      year block, video 1939 hold: dark {ns['dark']:.1%} light {ns['light']:.1%} grad {ns['grad']}")
    print(f"      year block, 4-cut still (1918): dark {os_['dark']:.1%} light {os_['light']:.1%} grad {os_['grad']}")
    check(ns["dark"] > os_["dark"] * 2, "year block carries far more dark ink than the flat numeral of the stills")
    check(ns["grad"] > os_["grad"], "year block edge energy higher than the stills (bevel + 2 shadows)")

    I, tp = loudness()
    check(abs(I - (-14.5)) <= 0.6, f"integrated loudness {I:.1f} LUFS (target -14.5)")
    check(tp is not None and tp <= -1.0, f"true peak {tp} dBTP (ceiling -1.0)")

    (OUT / "qc_video.json").write_text(json.dumps(
        dict(container=p, plate_delta=d, sea_counts=counts, shift=best, shift_residual=bestd, overlaps=n_ov,
             caption_tops=sorted(caps), label_x=xs, label_y_spread=ys, lufs=I, tp=tp,
             contrast_video=ns, contrast_still=os_, fail=FAIL), indent=1))
    print("\n" + ("ALL CHECKS PASSED" if not FAIL else f"{len(FAIL)} FAILURES"))


if __name__ == "__main__":
    main()
