"""Camera keyframe sanitiser for story_v2.json (83 s, all 25 beats).

Why this exists: with the v3 spline every pair of keys is one smooth curve, so a
key that sits 0.15 s after the previous one and moves 1.7 deg of longitude does
not read as an eased move any more — it reads as a slash across the map in four
frames. Those keys were authored by hand across 25 beats and nobody checked the
*intervals between* beats, where a beat's last move can land after the next
beat has already started.

It reports and then fixes, in this order:
  1. a key whose incoming interval is under 0.35 s but whose move is more than
     0.06 frame heights (or 3.5 % of scale) gets a lead-in: a bridge key 0.55 s
     before it carrying the previous position (dropping the old key if it sat
     inside that window, so the two do not stack),
  2. a `hard` key followed almost immediately by a move key is a cut with a
     leftover fragment: the cut takes the move's target and the fragment goes,
  3. any key marked `hold` whose incoming segment actually travels (more than
     0.12 H or 6 % scale) is relabelled `glide` — a hold is a hold, and the QC
     gate reads this label.

Edits address the move lists by object identity, so earlier edits never shift a
later one's target.

    python3 fix_cam_keys.py --dry     # report only
    python3 fix_cam_keys.py           # rewrite story_v2.json (keeps a .bak)
"""
from __future__ import annotations

import json
import math
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STORY = ROOT / "story_v2.json"

JUMP_DT = 0.35          # an interval this short cannot carry a real move
JUMP_H = 0.06           # ... if it moves more than this many frame heights
JUMP_Z = 0.035          # ... or more than 3.5 % of log scale
LEAD_S = 0.55           # length of the lead-in a jump gets
HOLD_H = 0.12           # travel that makes a `hold` label a lie
HOLD_Z = 0.06


class K:
    """One authored key: absolute time, values, ease, and where it lives."""
    __slots__ = ("beat", "lst", "obj", "t", "lon", "lat", "hd", "ease")

    def __init__(self, beat, lst, obj, t, lon, lat, hd, ease):
        self.beat, self.lst, self.obj = beat, lst, obj
        self.t, self.lon, self.lat, self.hd, self.ease = t, lon, lat, hd, ease


def flat_keys(story, t0s):
    out = []
    for bi, b in enumerate(story["beats"]):
        mv = b["cam"].get("moves")
        if not mv:
            c = b["cam"]
            out.append(K(bi, None, None, t0s[bi], float(c["lon"]), float(c["lat"]),
                         float(c["hd"]), c.get("transition", "glide")))
            continue
        for m in mv:
            ease = m[4] if len(m) > 4 else "glide"
            out.append(K(bi, mv, m, t0s[bi] + float(m[0]), float(m[1]), float(m[2]),
                         float(m[3]), ease))
    out.sort(key=lambda k: k.t)
    return out


def measure(a, b):
    """Screen-space travel (frame heights) and log-scale change from key a to b."""
    dlon = (b.lon - a.lon) * math.cos(math.radians(a.lat))
    dlat = b.lat - a.lat
    dh = math.hypot(dlon, dlat) / max(0.4, a.hd)
    dz = abs(math.log(max(1e-6, b.hd) / max(1e-6, a.hd)))
    return dh, dz


def main(dry):
    sys.path.insert(0, str(ROOT))
    import render_v2
    story, tl = render_v2.load()
    t0s = [tb["t0"] for tb in tl["beats"]]
    keys = flat_keys(story, t0s)

    actions = []
    i = 1
    while i < len(keys):
        a, b = keys[i - 1], keys[i]
        dt = b.t - a.t
        dh, dz = measure(a, b)
        if dt < JUMP_DT and (dh > JUMP_H or dz > JUMP_Z):
            if a.ease == "hard" and dt < 0.20 and b.obj is not None:
                actions.append(("cut_takes_target", a, b, dt, dh, dz))
            elif b.obj is not None:
                actions.append(("lead_in", b, a, dt, dh, dz))
        i += 1

    relabel = []
    for i in range(1, len(keys)):
        a, b = keys[i - 1], keys[i]
        if b.ease != "hold":
            continue
        dh, dz = measure(a, b)
        if dh > HOLD_H or dz > HOLD_Z:
            relabel.append((b, a, dh, dz))

    print("JUMP keys needing a lead-in / cut fix:")
    for act in actions:
        print(f"   {act[0]:17s} beat={story['beats'][act[1].beat]['id']:16s} "
              f"t={act[1].t:7.2f} dt={act[3]:.3f} move={act[4]:.3f}H zoom={act[5]:.3f}")
    if not actions:
        print("   none")
    print("`hold` keys whose segment travels (relabel -> glide):")
    for b, a, dh, dz in relabel:
        print(f"   {story['beats'][b.beat]['id']:16s} t={b.t:7.2f} move={dh:.3f}H zoom={dz:.3f}")
    if not relabel:
        print("   none")
    if dry:
        return

    for act in actions:
        kind, b, a = act[0], act[1], act[2]
        if kind == "lead_in":
            bridge_t = b.t - LEAD_S
            if a.t > bridge_t + 1e-6 and a.lst is not None:
                a.lst.remove(a.obj)
            rel_here = bridge_t - t0s[b.beat]
            if rel_here >= -1e-6:
                b.lst.append([round(rel_here, 3), a.lon, a.lat, a.hd, "glide"])
                b.lst.sort(key=lambda m: m[0])
            elif a.lst is not None:
                a.lst.append([round(bridge_t - t0s[a.beat], 3), a.lon, a.lat, a.hd, "glide"])
                a.lst.sort(key=lambda m: m[0])
        else:                                            # cut_takes_target
            b.obj[1], b.obj[2], b.obj[3] = a.lon, a.lat, a.hd
            b.obj[4] = "hard"
            if a.lst is not None:
                a.lst.remove(a.obj)

    # relabel — recomputed, because the edits above moved the key times
    keys = flat_keys(story, t0s)
    for i in range(1, len(keys)):
        a, b = keys[i - 1], keys[i]
        if b.ease != "hold" or b.obj is None:
            continue
        dh, dz = measure(a, b)
        if dh > HOLD_H or dz > HOLD_Z:
            b.obj[4] = "glide"
            print(f"   relabeled {story['beats'][b.beat]['id']} t={b.t:.2f} -> glide "
                  f"({dh:.3f}H, {dz:.3f})")

    shutil.copy2(STORY, STORY.with_suffix(".json.bak"))
    STORY.write_text(json.dumps(story, indent=1, ensure_ascii=False) + "\n")
    print("wrote", STORY)


if __name__ == "__main__":
    main("--dry" in sys.argv)
