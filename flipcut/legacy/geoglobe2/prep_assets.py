"""Pre-compute heavy geography assets once so the render process stays small."""
from __future__ import annotations

import json
import os
import sys

import cv2
import numpy as np
from shapely.geometry import LineString, MultiLineString, shape

sys.path.insert(0, "/workspace/work/geoglobe2")
from gg2 import geo

OUT = "/workspace/work/geoglobe2/out/prep"
os.makedirs(OUT, exist_ok=True)
NE = "/workspace/work/geoglobe/assets"


def save_rings(a3: str, lon_min: float | None):
    geom = geo.load_country(a3)
    polys = geo.polygons(geom)
    if lon_min is not None:
        polys = [p for p in polys if p.representative_point().x >= lon_min]
    rings = [np.asarray(p.exterior.coords, dtype=np.float64) for p in polys]
    counts = np.array([len(r) for r in rings], dtype=np.int32)
    pts = np.concatenate(rings, axis=0).astype(np.float32)
    np.savez_compressed(f"{OUT}/rings_{a3}.npz", counts=counts, pts=pts)
    print(a3, "rings", len(rings), "pts", len(pts))


def main():
    save_rings("USA", -130)
    save_rings("CAN", -141)

    # globe: every country outline on the equirect grid
    w, h = 4096, 2048
    m = np.zeros((h, w), np.uint8)
    with open(f"{NE}/ne_10m_countries.geojson", "r", encoding="utf-8") as fh:
        data = json.load(fh)
    for feat in data["features"]:
        for poly in geo.polygons(shape(feat["geometry"])):
            a = np.asarray(poly.exterior.coords)
            pts = np.stack([(a[:, 0] + 180) / 360 * w, (90 - a[:, 1]) / 180 * h], 1)
            cv2.polylines(m, [np.round(pts).astype(np.int32)], False, 255, 1, cv2.LINE_AA)
    np.savez_compressed(f"{OUT}/globe_borders.npz", m=m)
    print("globe borders done")

    # featured border: the longest US-CAN land boundary feature
    with open(f"{NE}/ne_10m_boundary_lines_land.geojson", "r", encoding="utf-8") as fh:
        bl = json.load(fh)
    best = None
    for feat in bl["features"]:
        pr = feat["properties"]
        if {pr.get("ADM0_A3_L"), pr.get("ADM0_A3_R")} != {"USA", "CAN"}:
            continue
        g = shape(feat["geometry"])
        lines = [g] if isinstance(g, LineString) else [s for s in getattr(g, "geoms", [])
                                                      if isinstance(s, LineString)]
        for ln in lines:
            a = np.asarray(ln.coords, dtype=np.float64)
            if best is None or len(a) > len(best):
                best = a
    if best[0, 0] > best[-1, 0]:
        best = best[::-1]
    np.save(f"{OUT}/border_path.npy", best.astype(np.float32))
    print("border pts", len(best))

    fm = np.zeros((h, w), np.uint8)
    pts = np.stack([(best[:, 0] + 180) / 360 * w, (90 - best[:, 1]) / 180 * h], 1)
    cv2.polylines(fm, [np.round(pts).astype(np.int32)], False, 255, 3, cv2.LINE_AA)
    np.savez_compressed(f"{OUT}/feature.npz", m=fm)
    print("feature mask done")


if __name__ == "__main__":
    main()
