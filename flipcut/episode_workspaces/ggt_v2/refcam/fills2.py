"""Per-still scale from merged region-fill masks (labels punched holes are bridged)."""
from __future__ import annotations
import glob, json, os, sys
import cv2
import numpy as np

GEO = {
    "England": (-5.72, 1.77, 49.86, 55.81),
    "Scotland": (-8.65, -0.72, 54.63, 60.86),
    "Wales": (-5.30, -2.65, 51.37, 53.43),
    "NI": (-8.16, -5.43, 54.02, 55.32),
    "Ireland": (-10.48, -5.99, 51.42, 55.39),
    "UK": (-8.65, 1.77, 49.86, 60.86),
    "GB": (-6.5, 1.77, 49.86, 58.65),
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


def merged(mask, k=21):
    d = cv2.dilate(mask.astype(np.uint8), np.ones((k, k), np.uint8))
    n, lab, stats, cent = cv2.connectedComponentsWithStats(d, 8)
    if n < 2:
        return None
    i = 1 + int(np.argmax(stats[1:, 4]))
    keep = (lab == i).astype(np.uint8)
    keep = cv2.erode(keep, np.ones((k, k), np.uint8))
    return keep > 0


def measure(path, min_area=0.02):
    bgr = cv2.imread(path)
    H, W = bgr.shape[:2]
    out = []
    for col, m in colour_masks(bgr).items():
        mm = merged(m, 21)
        if mm is None or mm.sum() < min_area * W * H:
            continue
        ys, xs = np.nonzero(mm)
        x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
        clipped = x0 <= 1 or y0 <= 1 or x1 >= W - 2 or y1 >= H - 2
        w = x1 - x0 + 1
        h = y1 - y0 + 1
        best = None
        for name, (lo0, lo1, la0, la1) in GEO.items():
            dlon = abs(lo1 - lo0)
            dlat = abs(la1 - la0)
            r_geo = dlat / dlon
            r_img = h / w
            score = abs(np.log(r_img / r_geo))
            item = dict(region=name, pxlon=w / dlon, pxlat=h / dlat, ratio=r_img,
                        pxdeg_lat=h / dlat, area=float(mm.mean()))
            if best is None or score < best[0]:
                best = (score, item)
        rec = dict(col=col, w=int(w), h=int(h), clipped=bool(clipped),
                   cx=float(xs.mean()), cy=float(ys.mean()), **best[1])
        rec["ratio_err"] = round(float(best[0]), 3)
        out.append(rec)
    return H, W, out


if __name__ == "__main__":
    files = sorted(glob.glob("/workspace/work/ggt_v2/ref_stills/t*.jpg"))
    allr = []
    for f in files:
        t = float(os.path.basename(f)[1:-4])
        H, W, rows = measure(f)
        allr.append(dict(t=t, rows=rows))
        s = " | ".join(f"{r['col']}:{r['region']}/{r['w']}x{r['h']} "
                       f"pxlat={r['pxlat']:.1f} ratio={r['ratio']:.2f}"
                       f"{'*' if r['clipped'] else ''}" for r in rows)
        print(f"t={t:6.2f} {s}", flush=True)
    json.dump(allr, open("/workspace/work/ggt_v2/refcam/fills2.json", "w"), indent=1)
