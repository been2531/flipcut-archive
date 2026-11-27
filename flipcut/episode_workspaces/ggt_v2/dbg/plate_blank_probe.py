"""Where does the frame come from, and how much of it is padding?

For each sampled time: chosen plate, camera rect vs plate bounds, the area of
the rect that falls outside the plate (flat fill `(8,48,66)`), and the standard
deviation of the left/right halves of the actual 1080x1920 plate crop.
"""
import sys, json
sys.path.insert(0, ".")
import numpy as np
from PIL import Image
import episode, gv2, plate


story, tl = episode.load()
cam = gv2.build_camera(story, tl)
times = [float(x) for x in (sys.argv[2].split(",") if len(sys.argv) > 2 else "2.0,2.25,2.5,2.75,3.0".split(","))]
rows = []
for t in times:
    c = cam.at(t)
    p = plate.pick(c)
    x0, y0, x1, y1, s = plate.rect(c, p)
    w, h = p["w"], p["h"]
    ox = max(0.0, -x0) + max(0.0, x1 - w)
    oy = max(0.0, -y0) + max(0.0, y1 - h)
    pad_frac = 1 - (max(0.0, min(x1, w) - max(x0, 0.0)) * max(0.0, min(y1, h) - max(y0, 0.0))) / max(1e-6, (x1 - x0) * (y1 - y0))
    im = np.asarray(plate.crop(c).convert("L"), np.float32)
    left = im[:, :432]; right = im[:, 648:]
    rows.append(dict(t=t, lon=round(c.lon, 2), lat=round(c.lat, 2), hd=round(c.hd, 1),
                     plate=p["name"], rect=[round(v, 1) for v in (x0, y0, x1, y1)],
                     plate_wh=[w, h], pad_frac=round(pad_frac, 3),
                     left_std=round(float(left.std()), 2), right_std=round(float(right.std()), 2),
                     left_mean=round(float(left.mean()), 1)))
for r in rows:
    print(json.dumps(r))
print("PLATES", [p["name"] for p in plate.plates()])
