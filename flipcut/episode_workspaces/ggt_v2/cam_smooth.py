"""Smoothness measurement for the camera curve (30 fps, the renderer's own).

Prints what the eye sees: how far the picture travels per frame, how much that
speed changes from frame to frame (a jolt), and how the scale rate changes.
Two travel measures are reported side by side:

  `app`   — apparent motion: last frame's centre projected through both cameras.
            This is exactly how far the terrain under the centre of the shot
            moved on screen, so a pure zoom on a fixed centre scores 0 and a
            pan scores its true pixel travel.
  `anchor`— the older proxy used by qc_v2's CAM_FLOW: one fixed world point (the
            first composition's centre) projected through every frame. It is
            only valid while that point is the subject: for Darien the anchor is
            Alaska, and zooming into Panama sends it off screen, so a pure zoom
            reads as 900 px/frame of travel. Kept for comparison.

    python3 cam_smooth.py                # current episode (GGT_EP)
    python3 cam_smooth.py --json out.json
"""
from __future__ import annotations

import json
import math
import sys

import numpy as np

import episode
import gv2
import render_v2


def curves(story, tl):
    cam = gv2.build_camera(story, tl)
    t1 = tl["total"]
    n = int(round(t1 * 30)) + 1
    ts = [i / 30.0 for i in range(n)]
    cs = [cam.at(t) for t in ts]
    app = [0.0]
    for i in range(1, n):
        # the point at the centre of frame i-1, seen by camera i and camera i-1
        p0 = cs[i - 1](cs[i - 1].lon, cs[i - 1].lat)
        p1 = cs[i](cs[i - 1].lon, cs[i - 1].lat)
        app.append(math.hypot(p1[0] - p0[0], p1[1] - p0[1]))
    anchor = [0.0] + [math.hypot(cs[i](cs[0].lon, cs[0].lat)[0] - cs[i - 1](cs[0].lon, cs[0].lat)[0],
                                 cs[i](cs[0].lon, cs[0].lat)[1] - cs[i - 1](cs[0].lon, cs[0].lat)[1])
                      for i in range(1, n)]
    zoom = [0.0] + [100.0 * abs(math.log(cs[i].hd / cs[i - 1].hd)) for i in range(1, n)]
    return cam, ts, np.array(app), np.array(anchor), np.array(zoom)


def near_hard(cam, ts_arr, t, ramp_pad=0.18):
    hard = sorted(k["t"] for k in cam.keys if k.get("ease") == "hard")
    ramp = [e["t0"] for e in cam.burst_events(0.0, cam.total)]
    return (t < 0.90 or any(abs(t - h) < 0.14 for h in hard)
            or any(-0.05 <= t - r <= ramp_pad for r in ramp))


def cut_frames(cam, ts):
    hard = [k["t"] for k in cam.keys if k.get("ease") == "hard"]
    out = set()
    for i, t in enumerate(ts):
        if any(abs(t - h) < 1.5 / 30 for h in hard):
            out.add(i)
    return out


def summarise(cam, ts, app, zoom, t0=0.0, t1=None, strict_ramp=True):
    t1 = cam.total if t1 is None else t1
    i0, i1 = int(t0 * 30) + 1, min(len(app), int(round(t1 * 30)) + 1)
    cut = cut_frames(cam, ts)
    dv, dv_t = [], []
    for i in range(i0, i1):
        if i in cut or i - 1 in cut:
            continue
        if strict_ramp and near_hard(cam, ts, ts[i]):
            continue
        dv.append(abs(app[i] - app[i - 1]))
        dv_t.append(ts[i])
    keep = [i for i in range(i0, i1) if i not in cut and (i - 1) not in cut]
    zj = [(abs(zoom[i] - zoom[i - 1]), ts[i]) for i in keep]
    zj.sort(reverse=True)
    peak_i = max(keep, key=lambda i: app[i])
    return {
        "window": [t0, t1],
        "frames": i1 - i0,
        "peak_app_px": round(float(app[peak_i]), 1),
        "peak_at": round(float(ts[peak_i]), 2),
        "p50_app_px": round(float(np.median([app[i] for i in keep])), 2),
        "disp_jump_px": round(max(dv), 2) if dv else None,
        "disp_jump_at": round(dv_t[int(np.argmax(dv))], 2) if dv else None,
        "zoom_jump_max": round(zj[0][0], 3) if zj else None,
        "zoom_jump_at": round(zj[0][1], 2) if zj else None,
        "cuts_excluded": len([i for i in range(i0, i1) if i in cut]),
    }


def per_segment(cam, ts, app, zoom):
    rows = []
    for a, b in zip(cam.comps, cam.comps[1:]):
        i0, i1 = int(a.t * 30) + 1, min(len(app), int(round(b.t * 30)) + 1)
        if i1 <= i0:
            continue
        seg = app[i0:i1]
        dvmax = 0.0
        for i in range(max(i0 + 1, 1), i1):
            if near_hard(cam, ts, ts[i]):
                continue
            dvmax = max(dvmax, abs(app[i] - app[i - 1]))
        rows.append({"t0": round(a.t, 2), "t1": round(b.t, 2), "T": round(b.t - a.t, 2),
                     "mode": b.mode, "dist_H": round(b.dist, 2),
                     "move_s": round(b.burst, 2), "n_moves": len(b.ev),
                     "travel_px": int(seg.sum()),
                     "peak_px": int(seg.max()),
                     "jump_px": round(dvmax, 1)})
    return rows


def main():
    story, tl = render_v2.load()
    cam, ts, app, anchor, zoom = curves(story, tl)
    out = {
        "episode": episode.ep_dir().name,
        "total": tl["total"],
        "all_apparent": summarise(cam, ts, app, zoom),
        "hook_0_15": summarise(cam, ts, app, zoom, 0.0, 15.0, strict_ramp=False),
        "anchor_proxy_all": {
            "peak_px": round(float(anchor.max()), 1),
            "disp_jump_px": round(float(np.max(np.abs(np.diff(anchor)))), 1),
        },
        "segments": per_segment(cam, ts, app, zoom),
    }
    print(json.dumps(out, indent=1, ensure_ascii=False))
    if "--json" in sys.argv:
        p = sys.argv[sys.argv.index("--json") + 1]
        open(p, "w").write(json.dumps(out, indent=1, ensure_ascii=False))
        print("saved", p)


if __name__ == "__main__":
    main()
