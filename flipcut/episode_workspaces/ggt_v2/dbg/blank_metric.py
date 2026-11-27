"""Blank-area metric on the plate-only frame + land share/centroid.

blank_frac = share of 40x40 px cells whose grey std < 4 (a flat, featureless
area: open ocean with no bathy texture, or worse, flat pad fill).
"""
import sys, os, json
sys.path.insert(0, ".")
import numpy as np
import episode, gv2, plate

story, tl = episode.load()
cam = gv2.build_camera(story, tl)
total = tl["total"]
T0 = float(sys.argv[1]) if len(sys.argv) > 1 else 0.0
T1 = float(sys.argv[2]) if len(sys.argv) > 2 else 15.0
step = float(sys.argv[3]) if len(sys.argv) > 3 else 0.5

def cells(g):
    h, w = g.shape
    ch, cw = 40, 40
    out = []
    for y in range(0, h - ch + 1, ch):
        for x in range(0, w - cw + 1, cw):
            out.append(g[y:y+ch, x:x+cw].std())
    return np.array(out)

rows = []
for t in np.arange(T0, min(T1, total) + 1e-6, step):
    c = cam.at(float(t))
    im = plate.crop(c).convert("L")
    g = np.asarray(im, np.float32)
    st = cells(g)
    m = plate.land(c) if hasattr(plate, "land") else None
    land = np.asarray(im.resize((27, 48), 1), np.float32)
    L = plate.land(c)
    lshare = float(L.mean())
    ys, xs = np.nonzero(L)
    cx = float(xs.mean() / L.shape[1]) if len(xs) else 0.5
    rows.append(dict(t=round(float(t), 2), blank=round(float((st < 4).mean()), 3),
                     left_blank=round(float((st.reshape(48, 27)[:, :9] < 4).mean()), 3),
                     land=round(lshare, 3), cx=round(cx, 2),
                     plate=plate.which(c), pad=round(plate.pad_frac(c), 3) if hasattr(plate, "pad_frac") else None))
for r in rows:
    print(json.dumps(r))
b = [r["blank"] for r in rows]
print("MAX_BLANK", round(max(b), 3), "MEAN", round(float(np.mean(b)), 3),
      "FRAMES>0.45", sum(1 for v in b if v > 0.45), "/", len(b))
