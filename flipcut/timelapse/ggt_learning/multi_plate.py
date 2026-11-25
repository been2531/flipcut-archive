"""Multi-LOD DEM plates: cap base-map upscale at tight zoom so country borders keep GGT width.

Problem (t177u review): a single z6 plate stretched for a ~6.8 deg-wide shot is upscaled ~3.5x,
so the 3.6px plate border becomes ~12.6px on the 1080 grid. GGT borders read as thin hairlines:
ggt_precision measured "~2px at 720p" (= ~3px on the 1080 grid).

Policy:
  * effective_border_px = outer border px baked into the plate x view upscale
  * bound BORDER_PX_BOUNDS_1080 = [0.8, 4.5] (target ~3px; 4.5 = 1.5x the measured 3px)
  * upscale cap per plate = min(UPSCALE_CAP, bound_hi / plate_border_px)
  * plates: z6 (border 3.6px) for wide shots, z7/z8 crops baked with border_scale 0.75 (2.7px)
  * LOD switch crossfades over the last 15% of the lower plate's upscale range (no pop).
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import cv2
import numpy as np

W, H = 1080, 1920
Z6_OUTER_BORDER_PX = 3.6
BORDER_PX_TARGET_1080 = 3.0          # ggt_precision: ~2px @720p
BORDER_PX_BOUNDS_1080 = (0.8, 4.5)
UPSCALE_CAP = 1.6
XFADE_FRAC = 0.15


def lat_to_merc_y(lat: float) -> float:
    lat = max(-85.0, min(85.0, lat))
    s = math.sin(math.radians(lat))
    return 0.5 - math.log((1 + s) / (1 - s)) / (4 * math.pi)


def px_per_deg(z: int) -> float:
    return 256.0 * (2 ** z) / 360.0


def effective_border_px(border_px_at_plate: float, upscale: float) -> float:
    return float(border_px_at_plate) * float(upscale)


def view_upscale(span_lon_deg: float, z: int) -> float:
    return (W / max(1e-9, span_lon_deg)) / px_per_deg(z)


def plate_cap(border_px_at_plate: float) -> float:
    return min(UPSCALE_CAP, BORDER_PX_BOUNDS_1080[1] / max(1e-6, border_px_at_plate))


def default_plate_specs() -> list[dict]:
    """Specs used by the Red Sea full-length test (also used by tests without image files)."""
    return [
        {"name": "africa_redsea_dem_z6", "z": 6, "bbox": [-30.0, -42.0, 64.0, 60.0], "border_px_at_plate": 3.6},
        {"name": "redsea_dem_z7", "z": 7, "bbox": [24.0, 4.0, 58.0, 34.0], "border_px_at_plate": 2.7},
        {"name": "suez_dem_z8", "z": 8, "bbox": [29.0, 25.0, 37.0, 33.0], "border_px_at_plate": 2.7},
        {"name": "babelmandeb_dem_z8", "z": 8, "bbox": [38.0, 7.0, 50.0, 19.0], "border_px_at_plate": 2.7},
    ]


def _covers(p: dict, lon: float, lat: float, span_lon: float) -> bool:
    lon0, lat0, lon1, lat1 = p["bbox"]
    half_w = span_lon / 2.0
    half_h = span_lon * (H / W) / 2.0 * max(0.3, math.cos(math.radians(lat)))
    return lon0 <= lon - half_w and lon + half_w <= lon1 and lat0 <= lat - half_h and lat + half_h <= lat1


def choose_lod(span_lon_deg: float, plates: list[dict], center: tuple[float, float] | None = None) -> dict:
    """Lowest-zoom plate whose upscale stays under its cap (and that covers the view, if center given)."""
    cands = sorted(plates, key=lambda p: p["z"])
    if center is not None:
        cov = [p for p in cands if _covers(p, center[0], center[1], span_lon_deg)]
        cands = cov or cands[:1]
    best = None
    for p in cands:
        up = view_upscale(span_lon_deg, p["z"])
        best = {**p, "upscale": up, "cap": plate_cap(p["border_px_at_plate"])}
        if up <= best["cap"]:
            return best
    return best


class PlateStack:
    """Loaded LOD plates (BGR arrays + meta) with crossfaded view rendering."""

    def __init__(self, plate_jsons: list[Path]):
        self.plates = []
        for js in plate_jsons:
            meta = json.loads(Path(js).read_text())
            img = cv2.imread(str(Path(js).with_suffix(".jpg")) if not Path(meta["file"]).exists() else meta["file"])
            meta["border_px_at_plate"] = float(meta.get("outer_border_px_at_plate", Z6_OUTER_BORDER_PX))
            meta["img"] = img
            self.plates.append(meta)
        self.plates.sort(key=lambda p: p["z"])
        self.tints: dict[str, dict[str, np.ndarray]] = {}

    def add_tint(self, key: str, rings_lonlat: list[np.ndarray], bgr: tuple[int, int, int], alpha: float):
        """Pre-bake a tinted copy of every plate (country highlight)."""
        self.tints[key] = {}
        for p in self.plates:
            ov = p["img"].copy()
            for ring in rings_lonlat:
                pts = np.array([self.geo_to_px(lon, lat, p) for lon, lat in ring], dtype=np.int32)
                cv2.fillPoly(ov, [pts], bgr)
            self.tints[key][p["name"]] = cv2.addWeighted(p["img"], 1 - alpha, ov, alpha, 0.0)

    @staticmethod
    def geo_to_px(lon: float, lat: float, p: dict) -> tuple[float, float]:
        return ((lon + 180.0) / 360.0 * p["wp"] - p["ox"], lat_to_merc_y(lat) * p["wp"] - p["oy"])

    def _warp(self, p: dict, lon: float, lat: float, span: float, tint: str | None, tint_w: float) -> np.ndarray:
        cx, cy = self.geo_to_px(lon, lat, p)
        scale = W / max(1e-6, span / 360.0 * p["wp"])
        M = np.array([[scale, 0, W / 2 - cx * scale], [0, scale, H / 2 - cy * scale]], dtype=np.float32)
        src = p["img"]
        if tint and tint_w > 0:
            src = src if tint_w <= 0 else (self.tints[tint][p["name"]] if tint_w >= 1 else
                                            cv2.addWeighted(p["img"], 1 - tint_w, self.tints[tint][p["name"]], tint_w, 0))
        return cv2.warpAffine(src, M, (W, H), flags=cv2.INTER_LINEAR if scale >= 1 else cv2.INTER_AREA,
                              borderMode=cv2.BORDER_REPLICATE)

    def lod_weights(self, lon: float, lat: float, span: float) -> list[tuple[dict, float]]:
        lod = choose_lod(span, self.plates, (lon, lat))
        i = next(k for k, p in enumerate(self.plates) if p["name"] == lod["name"])
        # crossfade from the next-lower covering plate while lod is still near its upper range
        lower = [p for p in self.plates[:i] if _covers(p, lon, lat, span)]
        if lower:
            lo = lower[-1]
            up_lo, cap_lo = view_upscale(span, lo["z"]), plate_cap(lo["border_px_at_plate"])
            # up_lo just above cap_lo -> blend (lower fades out over cap..cap*(1+XFADE))
            t = (up_lo - cap_lo) / (cap_lo * XFADE_FRAC)
            if t < 1.0:
                w_hi = 0.5 - 0.5 * math.cos(math.pi * max(0.0, t))
                return [(lo, 1 - w_hi), (self.plates[i], w_hi)]
        return [(self.plates[i], 1.0)]

    def render(self, lon: float, lat: float, span: float, tint: str | None = None, tint_w: float = 0.0):
        parts = self.lod_weights(lon, lat, span)
        if len(parts) == 1:
            p = parts[0][0]
            return self._warp(p, lon, lat, span, tint, tint_w), self.border_px(p, span)
        a = self._warp(parts[0][0], lon, lat, span, tint, tint_w).astype(np.float32)
        b = self._warp(parts[1][0], lon, lat, span, tint, tint_w).astype(np.float32)
        w = parts[1][1]
        bpx = (1 - w) * self.border_px(parts[0][0], span) + w * self.border_px(parts[1][0], span)
        return np.clip(a * (1 - w) + b * w, 0, 255).astype(np.uint8), bpx

    @staticmethod
    def border_px(p: dict, span: float) -> float:
        return effective_border_px(p["border_px_at_plate"], view_upscale(span, p["z"]))


def border_stroke_qc(samples_px: list[float]) -> dict:
    lo, hi = BORDER_PX_BOUNDS_1080
    mx, mn = max(samples_px, default=0.0), min(samples_px, default=0.0)
    status = "PASS" if (lo <= mn and mx <= hi) else "FAIL"
    return {"status": status, "border_px_min": round(mn, 2), "border_px_max": round(mx, 2),
            "border_px_median": round(float(np.median(samples_px)), 2) if samples_px else None,
            "bounds_1080": [lo, hi], "target_px": BORDER_PX_TARGET_1080,
            "source": "ggt_precision raw: border ~2px @720p -> ~3px @1080"}
