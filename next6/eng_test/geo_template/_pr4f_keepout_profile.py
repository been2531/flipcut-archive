#!/usr/bin/env python3
"""Compare map-actor keep-out cost (FC_KO_SCALE, bbox-limited DstOut). Usage: venv-map python _pr4f_keepout_profile.py <ep_ggt.py> [t]"""
import os, sys, time

TPL = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TPL)
t = float(sys.argv[2]) if len(sys.argv) > 2 else 30.0
src = sys.argv[1]
ns = {}
exec(compile(open(src).read(), src, "exec"), ns)
ep = ns["ep"]
import fc_keepout as KO
import mapr3 as M

for a in ep.actors:
    a._render_ep = ep
view = ep.cam(t)[1]
actors = [a for a in ep.actors if a.layer == "map"]
draw = lambda a, c, v, tt: a.draw(c, v, tt)
W, H = M.W, M.H
n = 8
for label, scale in (("full-1.0", 1.0), ("fast-0.375", 0.375)):
    os.environ["FC_KO_SCALE"] = str(scale)
    KO._KO_CACHE.clear()
    KO._PROFILE_KO_S = 0.0
    surf = __import__("skia").Surface(W, H)
    cv = surf.getCanvas()
    t0 = time.time()
    for _ in range(n):
        KO.draw_map_actors(ep, cv, view, t, actors, draw, W, H)
    dt = (time.time() - t0) / n
    print(f"{label}: keepout_s={KO._PROFILE_KO_S / n:.4f} wall={dt:.4f}s/frame scale={scale}")
