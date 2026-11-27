#!/usr/bin/env python3
"""Trace the 28 Sep 1939 German-Soviet border off the signed treaty map.

The map scan (Wikimedia Commons, public domain, Nuremberg 1946 photo of the
document) is georeferenced with an affine fit through labelled towns, the two
printed grid lines are blanked, and the hand-drawn thick border is isolated by
morphological opening (the border is 8-12 px wide, the map linework is 1-3 px).
"""
import json
import numpy as np
import cv2

IMG = "/workspace/work/timelapse/data/mr_map.png"

# pixel (x, y) of the town dot, geographic (lon, lat)
CTRL = [
    ((332, 88), (22.93, 54.10)),    # Suwalki
    ((470, 200), (23.83, 53.68)),   # Grodno
    ((415, 368), (23.16, 53.13)),   # Bialystok
    ((520, 655), (23.73, 52.10)),   # Brest
    ((65, 675), (21.01, 52.23)),    # Warsaw
    ((255, 720), (22.28, 52.17)),   # Siedlce
    ((905, 585), (26.11, 52.11)),   # Pinsk
    ((745, 92), (25.30, 53.89)),    # Lida
    ((100, 933), (21.15, 51.40)),   # Radom
    ((540, 905), (22.57, 51.25)),   # Lublin
    ((300, 1075), (21.75, 50.68)),  # Sandomierz
    ((585, 1055), (23.25, 50.72)),  # Zamosc
    ((295, 1235), (22.00, 50.04)),  # Rzeszow
    ((690, 1265), (24.03, 49.84)),  # Lwow
    ((835, 1015), (25.34, 50.75)),  # Luck
    ((1080, 995), (26.25, 50.62)),  # Rowne
    ((840, 1500), (24.71, 48.92)),  # Stanislawow
    ((1000, 1690), (25.94, 48.29)), # Czerniowce
    ((1230, 1585), (26.58, 48.68)), # Kamieniec Podolski
]


def fit_affine():
    A, bx, by = [], [], []
    for (px, py), (lon, lat) in CTRL:
        A.append([lon, lat, 1.0])
        bx.append(px)
        by.append(py)
    A = np.array(A, float)
    cx, *_ = np.linalg.lstsq(A, np.array(bx, float), rcond=None)
    cy, *_ = np.linalg.lstsq(A, np.array(by, float), rcond=None)
    pred = A @ cx, A @ cy
    err = np.hypot(pred[0] - np.array(bx), pred[1] - np.array(by))
    return cx, cy, err


def to_geo(cx, cy, x, y):
    M = np.array([[cx[0], cx[1]], [cy[0], cy[1]]])
    off = np.array([cx[2], cy[2]])
    lon, lat = np.linalg.solve(M, np.array([x, y], float) - off)
    return lon, lat


def main():
    gray = cv2.imread(IMG, cv2.IMREAD_GRAYSCALE)
    H, W = gray.shape
    ink = (gray < 128).astype(np.uint8)
    # drop the printed grid: columns/rows that are dark over most of the sheet
    col = ink.mean(axis=0)
    row = ink.mean(axis=1)
    for x in np.where(col > 0.55)[0]:
        ink[:, max(0, x - 4):x + 5] = 0
    for y in np.where(row > 0.55)[0]:
        ink[max(0, y - 4):y + 5, :] = 0
    ink[:25, :] = 0
    ink[-260:, :] = 0            # signature block
    ink[:, :40] = 0
    ink[:, -30:] = 0
    # keep only thick strokes
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
    thick = cv2.morphologyEx(ink, cv2.MORPH_OPEN, k, iterations=1)
    k2 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    thick = cv2.morphologyEx(thick, cv2.MORPH_CLOSE, k2, iterations=2)
    n, lab, stats, cent = cv2.connectedComponentsWithStats(thick, 8)
    keep = []
    for i in range(1, n):
        x, y, w, h, area = stats[i]
        if area < 1200 or h < 40:
            continue
        keep.append((area, i, (x, y, w, h)))
    keep.sort(reverse=True)
    for area, i, bb in keep[:12]:
        print("component", i, "area", area, "bbox", bb)
    cv2.imwrite("/workspace/work/timelapse/data/mr_thick.png", (thick * 255))
    cx, cy, err = fit_affine()
    print("affine fit residual px: mean %.1f max %.1f" % (err.mean(), err.max()))
    json.dump({"cx": cx.tolist(), "cy": cy.tolist()},
              open("/workspace/work/timelapse/data/mr_affine.json", "w"), indent=1)


if __name__ == "__main__":
    main()
