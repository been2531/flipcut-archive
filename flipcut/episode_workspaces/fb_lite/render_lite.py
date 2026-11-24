#!/usr/bin/env python3
"""Render the FlipCut-Lite 6-cut stills through the repo's own compositor.

Concept 2 is "camera fixed" — so this driver does not use the camera the
episode's key engine builds (that one eases between beats). Each cut is drawn
with one `gv2.Cam` held for its whole beat: the plate, fills, measures, routes,
labels and caption all come from the repo modules unchanged.

usage: python3 render_lite.py [outdir]
"""
import json, os, sys
from pathlib import Path

GGT = Path("/workspace/flipcut-archive/ggt_template")
sys.path.insert(0, str(GGT / "v2core"))
sys.path.insert(0, str(GGT))
EP = Path("/workspace/work/fb_lite/ep")
os.environ["GGT_EP"] = str(EP)

import episode
import comp, globe, linework, occlusion, render_v2
import gv2

OUTDIR = Path(sys.argv[1] if len(sys.argv) > 1 else "/workspace/work/fb_lite/stills")
OUTDIR.mkdir(parents=True, exist_ok=True)


class HoldCam:
    """One camera for the whole beat: `at(t)` always returns the same frame."""

    def __init__(self, lon, lat, hd):
        self._c = gv2.Cam(float(lon), float(lat), float(hd))

    def at(self, _t):
        return self._c


def frame(story, tl, cam, t):
    comp.set_grade(story)
    # the seat plan is cached per story object; each cut is its own frame, so the
    # cache is dropped before every cut or cut N is seated by cut N-1's camera
    comp._PLAN.clear()
    comp._PLAN_FOR = None
    comp.ensure_plan(story, tl, cam)
    state = "sat"
    beats = list(zip(story["beats"], tl["beats"]))
    for i, (b, tb) in enumerate(beats):
        end = beats[i + 1][1]["t0"] if i + 1 < len(beats) else tb["t1"] + 2.0
        if tb["t0"] - 1e-6 <= t <= end:
            state = (b.get("plate") or {}).get("state", "sat")
            break
    fills = render_v2.fills_at(story, tl, t)
    c = globe.resolve(story, tl, cam.at(t), t)
    linework.bind_persist(story, tl)
    items = comp.collect(story, tl, c, t)
    comp.layout(items, c, t)
    _c2, _capy, _again = occlusion.apply(items, c, story, tl, t, allow_reframe=False)
    fr, layers = comp.frame_plate(c, state, fills, t)
    n, text_boxes = comp.draw_overlays(items, fr, c, t)
    layers = layers + ["overlay"] * n
    _n, caption_box = comp.draw_caption(fr, tl, t, y=None, story=story, cam_obj=cam)
    if caption_box:
        layers.append("caption")
    return fr.convert("RGB"), layers, text_boxes + ([caption_box] if caption_box else [])


def main():
    story, tl = episode.load_raw()          # authored, no compiler cull
    rep = []
    for i, (b, tb) in enumerate(zip(story["beats"], tl["beats"])):
        # one cut = one story with one beat: the seat planner then sees exactly
        # the camera this cut is drawn with (a shared story seats cut N with
        # cut N-1's frame and its names end up clamped or dropped)
        s1 = dict(story, beats=[b])
        tb1 = dict(tb, t0=0.0, t1=tb["t1"] - tb["t0"])
        tb1["clauses"] = [dict(c, t0=max(0.0, c["t0"] - tb["t0"]), t1=c["t1"] - tb["t0"])
                          for c in tb["clauses"]]
        t1 = dict(tl, beats=[tb1], total=tb1["t1"])
        lon, lat, hd = b["cam"]["moves"][0][1:]
        cam = HoldCam(lon, lat, hd)
        t = min(tb1["t1"] - 0.15, 4.7)
        fr, layers, boxes = frame(s1, t1, cam, t)
        cap = comp.LAST_CAPTION.copy()
        p = OUTDIR / f"cut{i + 1}.png"
        fr.save(p)
        worst = 0.0
        for a in range(len(boxes)):
            for c in range(a + 1, len(boxes)):
                worst = max(worst, render_v2._ov(boxes[a], boxes[c]))
        rep.append({"cut": i + 1, "cam": [lon, lat, hd], "layers": len(layers),
                    "worst_text_overlap": round(worst, 4),
                    "caption_box": [round(v, 1) for v in boxes[-1]] if boxes and boxes[-1] else None,
                    "caption_alpha": cap.get("alpha"), "caption_scrim": cap.get("scrim"),
                    "path": str(p)})
        print(json.dumps(rep[-1]), flush=True)
    (OUTDIR / "report.json").write_text(json.dumps(rep, indent=1))


if __name__ == "__main__":
    main()
