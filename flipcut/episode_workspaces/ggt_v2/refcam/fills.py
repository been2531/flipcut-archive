"""Per-still camera scale/position from the coloured region fills.

A fill traces one region's polygon, so its bounding box in the frame gives
px per degree in both axes (hence the projection's vertical/horizontal ratio)
and its centroid gives where that region sits on screen.
"""
from __future__ import annotations
import glob, json, math, os, sys
import cv2
import numpy as np

GEO = {
    "England": (-5.72, 1.77, 49.86, 55.81),
    "Scotland": (-8.65, -0.72, 54.63, 60.86),
    "Wales": (-5.30, -2.65, 51.37, 53.43),
    "Northern Ireland": (-8.16, -5.43, 54.02, 55.32),
    "Ireland": (-10.48, -5.99, 51.42, 55.39),
    "United Kingdom": (-8.65, 1.77, 49.86, 60.86),
}
# centroid of each region (area weighted, approx, lon/lat)
CEN = {
    "England": (-1.5, 52.9), "Scotland": (-4.2, 56.8), "Wales": (-3.8, 52.4),
    "Northern Ireland": (-6.7, 54.6), "Ireland": (-8.0, 53.2),
}


def colour_masks(bgr):
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    h = hsv[..., 0].astype(int) * 2
    s = hsv[..., 1].astype(int)
    v = hsv[..., 2].astype(int)
    m = {}
    m["red"] = ((h < 14) | (h > 348)) & (s > 110) & (v > 70)
    m["orange"] = (h >= 14) & (h < 32) & (s > 150) & (v > 110)
    m["green"] = (h >= 40) & (h < 78) & (s > 130) & (v > 60)
    m["blue"] = (h >= 205) & (h < 250) & (s > 110)
    m["pink"] = (h >= 315) & (h < 348) & (s > 55) & (v > 165)
    return m


def comps(mask, minpx=2000):
    n, lab, stats, cent = cv2.connectedComponentsWithStats(mask.astype(np.uint8), 8)
    out = []
    for i in range(1, n):
        x, y, w, h, a = stats[i]
        if a < minpx:
            continue
        out.append(dict(x=int(x), y=int(y), w=int(w), h=int(h), a=int(a),
                        cx=float(cent[i][0]), cy=float(cent[i][1])))
    out.sort(key=lambda d: -d["a"])
    return out


def measure(path):
    bgr = cv2.imread(path)
    H, W = bgr.shape[:2]
    res = []
    for col, m in colour_masks(bgr).items():
        m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
        for c in comps(m > 0):
            # a fill that touches the frame edge is clipped -> unusable for scale
            clipped = c["x"] <= 1 or c["y"] <= 1 or c["x"] + c["w"] >= W - 1 or c["y"] + c["h"] >= H - 1
            row = dict(col=col, **c, clipped=bool(clipped))
            for name, (lo0, lo1, la0, la1) in GEO.items():
                dlon = abs(lo1 - lo0)
                dlat = abs(la1 - la0)
                pxl = c["w"] / dlon
                pxl2 = c["h"] / dlat
                row[f"ratio_{name}"] = round(pxl2 / pxl, 3)
                row[f"pxlon_{name}"] = round(pxl, 2)
                row[f"pxlat_{name}"] = round(pxl2, 2)
            res.append(row)
    return H, W, res


if __name__ == "__main__":
    files = sorted(glob.glob("/workspace/work/ggt_v2/ref_stills/t*.jpg"))
    out = []
    for f in files:
        t = float(os.path.basename(f)[1:-4])
        H, W, rows = measure(f)
        usable = [r for r in rows if not r["clipped"]]
        rec = dict(t=t, H=H, W=W, fills=[{k: v for k, v in r.items()} for r in rows
                                         if not r["clipped"]])
        out.append(rec)
        desc = "; ".join(f"{r['col']} {r['w']}x{r['h']} ratioE={r.get('ratio_England')}"
                         for r in usable)
        print(f"t={t:6.2f} fills: {desc}", flush=True)
    json.dump(out, open("/workspace/work/ggt_v2/refcam/fills.json", "w"), indent=1)
