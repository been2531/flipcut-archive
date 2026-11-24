"""Compare our gv2 camera's motion budget with the measured reference."""
from __future__ import annotations
import json, math, sys
import numpy as np

sys.path.insert(0, "/workspace/work/ggt_v2")
sys.path.insert(0, "/workspace/work/ggt_v2/refcam")
import gv2

TOTAL = 83.3


def our_speed(fps=10.0):
    story = json.load(open("/workspace/work/ggt_v2/story_v2.json"))
    tl = json.load(open("/workspace/work/ggt_v2/out/master_timeline.json"))
    keys = []
    for b, tb in zip(story["beats"], tl["beats"]):
        mv = b.get("cam", {}).get("moves")
        if mv:
            for m in mv:
                keys.append({"t": tb["t0"] + float(m[0]), "lon": float(m[1]),
                             "lat": float(m[2]), "hd": float(m[3]),
                             "ease": m[4] if len(m) > 4 else "glide"})
        else:
            c = b["cam"]
            keys.append({"t": tb["t0"], "lon": c["lon"], "lat": c["lat"],
                         "hd": c["hd"], "ease": c.get("transition", "glide")})
    keys.sort(key=lambda k: k["t"])
    cam = gv2.Camera(keys)
    g = np.arange(0, TOTAL, 1 / fps)
    pts = [cam.at(t) for t in g]
    lon = np.array([p.lon for p in pts]); lat = np.array([p.lat for p in pts])
    hd = np.array([p.hd for p in pts])
    # screen-space speed in frame heights per second
    dlat = np.gradient(lat, g) / hd
    dlon = np.gradient(lon, g) * np.cos(np.radians(lat)) / hd
    dzoom = np.gradient(np.log(hd), g)
    pan = np.hypot(dlat, dlon)
    speed = pan + 1.6 * np.abs(dzoom)      # zoom rate weighted like a pan of the frame edge
    return g, speed, pan, np.abs(dzoom), hd


if __name__ == "__main__":
    g, speed, pan, dzoom, hd = our_speed()
    s = speed
    print("OURS  hd range %.1f-%.1f (median %.1f)" % (hd.min(), hd.max(), np.median(hd)))
    print("OURS  speed: median %.4f max %.4f  H/s" % (np.median(s), s.max()))
    thr = 0.10 * s.max()
    print("OURS  share of runtime above 10%% of max speed: %.0f%%" % (100 * (s > thr).mean()))
    print("OURS  share with speed < 0.02 H/s (visually still): %.0f%%" % (100 * (s < 0.02).mean()))
    np.savez("/workspace/work/ggt_v2/refcam/ours.npz", g=g, speed=s, pan=pan, dzoom=dzoom, hd=hd)
    # reference, for the same style of statement
    d = np.load("/workspace/work/ggt_v2/refcam/profiles.npz")
    e = d["e"]; gg = d["g"]
    print("REF   energy median %.2f max %.2f" % (np.median(e), e.max()))
    print("REF   share above 10%% of max: %.0f%%" % (100 * (e > 0.10 * e.max()).mean()))
    print("REF   share dead still (<0.3): %.0f%%" % (100 * (e < 0.3).mean()))
