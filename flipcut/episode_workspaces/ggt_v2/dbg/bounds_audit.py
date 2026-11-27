"""Every painted glyph inside the frame? (route gap X, danger skull, devices, type)

    GGT_EP=... python3 dbg/bounds_audit.py [t0] [t1] [fps]
"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import comp, render_v2
from gv2 import H, W

t0 = float(sys.argv[1]) if len(sys.argv) > 1 else 0.0
t1 = float(sys.argv[2]) if len(sys.argv) > 2 else 15.0
fps = float(sys.argv[3]) if len(sys.argv) > 3 else 10.0
story, tl = render_v2.load()
cam_obj = render_v2.build_camera(story, tl)
comp.set_grade(story)
comp.ensure_plan(story, tl, cam_obj)
bad, n = [], 0
for i in range(int(round(t0 * fps)), int(round(t1 * fps)) + 1):
    t = i / fps
    cam = cam_obj.at(t)
    items = comp.collect(story, tl, cam, t)
    comp.layout(items, cam, t)
    for kind, lab, b in comp.painted_bounds(items, cam, t):
        n += 1
        if b is None:
            continue
        if b[0] < -0.5 or b[1] < -0.5 or b[2] > W + 0.5 or b[3] > H + 0.5:
            bad.append((round(t, 2), kind, lab, [round(v) for v in b]))
print(f"window {t0}-{t1}s @ {fps}fps: {n} painted, off-frame {len(bad)}")
for r in bad[:12]:
    print("  ", json.dumps(r, ensure_ascii=False))
