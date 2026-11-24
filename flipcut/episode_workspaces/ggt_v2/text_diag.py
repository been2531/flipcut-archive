"""Text position continuity diagnostic (Before/After).

Replays the real layout pass at 30 fps and asks, for every overlay instance: did
its box move the way the camera moved the terrain under it, or did the same text
appear somewhere else from one frame to the next?

Two numbers per element:
  move   |delta of the box centre| between consecutive frames (what you see)
  expl   |delta of the element's planned anchor| projected with the same two
         cameras (what the camera alone explains: 0 for a fixed-position device,
         the map's own travel for anything anchored to the terrain)
`unexplained = move - expl` is the part that is not the camera; that is the
teleport. The 6 px threshold is half a character's stem at caption scale.

BEFORE this was measured through an unproject -> project round trip, which added
its own error on a fast zoom (up to ~17 px on a 8 %/frame zoom). The plan gives
the exact anchor, so the AFTER number has no such noise; the before run is kept
with its original method and that is stated in the report.

Usage:  python3 text_diag.py before|after [--from 0 --to 15]
Writes: out/text_diag_<tag>.json
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "out"
FPS = 30
JUMP_PX = 6.0


def key_of(story):
    m = {}
    for b in story["beats"]:
        for oi, ov in enumerate(b.get("overlays") or []):
            m[id(ov)] = f"{b['id']}#{oi:02d}"
    return m


def main(tag, t0=0.0, t1=15.0):
    sys.path.insert(0, str(ROOT))
    import comp
    import render_v2
    story, tl = render_v2.load()
    if t1 is None or t1 > tl["total"]:
        t1 = tl["total"]
    cam = render_v2.build_camera(story, tl)
    plan = comp.ensure_plan(story, tl, cam)
    keys = key_of(story)

    n = int(round((t1 - t0) * FPS))
    prev = {}
    jumps = {}
    max_move = 0.0
    for i in range(n):
        t = t0 + i / FPS
        c = cam.at(t)
        items = comp.collect(story, tl, c, t)
        comp.layout(items, c, t)
        cp = cam.at(t - 1 / FPS)
        for it in items:
            k = it.get("key") or keys[id(it["ov"])]
            if "box" not in it:
                prev.pop(k, None)
                continue
            bx = it["box"]
            cx, cy = (bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2
            pl = plan.get(k)
            if pl is None:
                ex = ey = None
            elif pl["mode"] == "screen":
                ex, ey = pl["x"], pl["y"]
            else:
                ex, ey = c(pl["lon"], pl["lat"])
            p = prev.get(k)
            if p is not None and ex is not None:
                px, py = p
                move = math.hypot(cx - px, cy - py)
                if pl["mode"] == "screen":
                    expl = 0.0
                else:
                    gx, gy = cp(pl["lon"], pl["lat"])
                    expl = math.hypot(ex - gx, ey - gy)
                max_move = max(max_move, move)
                un = move - expl
                if un > JUMP_PX:
                    jumps.setdefault(k, []).append((round(t, 2), round(un, 1), round(move, 1)))
            prev[k] = (cx, cy)
    worst = sorted(({"key": k, "events": len(v), "max_unexplained_px": max(x[1] for x in v),
                     "at": v[:6]} for k, v in jumps.items()), key=lambda d: -d["max_unexplained_px"])
    doc = {"tag": tag, "window": [round(t0, 2), round(t1, 2)], "frames": n,
           "threshold_px": JUMP_PX,
           "max_frame_move_px": round(max_move, 1),
           "elements_with_jumps": len(worst),
           "total_jump_events": sum(w["events"] for w in worst),
           "max_unexplained_px": worst[0]["max_unexplained_px"] if worst else 0.0,
           "worst": worst[:12]}
    (OUT / f"text_diag_{tag}.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False))
    print(json.dumps({k: v for k, v in doc.items() if k != "worst"}, indent=1, ensure_ascii=False))
    for w in worst[:10]:
        print(" ", w["key"], w["events"], "max", w["max_unexplained_px"], w["at"][:3])


if __name__ == "__main__":
    tag = sys.argv[1] if len(sys.argv) > 1 else "now"
    a = float(sys.argv[sys.argv.index("--from") + 1]) if "--from" in sys.argv else 0.0
    b = float(sys.argv[sys.argv.index("--to") + 1]) if "--to" in sys.argv else 15.0
    main(tag, a, b)
