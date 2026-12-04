"""Multi-LOD DEM plates: cap base-map upscale, prevent edge smearing, and support borderless plates.

Policies:
  * effective_border_px = outer border px baked into the plate x view upscale (or constant
    screen-space vector border px when plates are baked with --no-borders)
  * bound BORDER_PX_BOUNDS_1080 = [0.8, 4.5] (target ~3px; 4.5 = 1.5x the measured 3px)
  * never expose BORDER_REPLICATE out-of-bounds pixels in the final frame:
    any frame extending beyond a regional plate composites cleanly over a global z4 fallback
    plate with a feathered alpha edge (zero edge smearing, zero hard plate seams).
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
VECTOR_BORDER_PX_1080 = 2.4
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
    if border_px_at_plate <= 0:
        return UPSCALE_CAP
    return min(UPSCALE_CAP, BORDER_PX_BOUNDS_1080[1] / max(1e-6, border_px_at_plate))


def default_plate_specs() -> list[dict]:
    """Specs used by the Red Sea full-length test (also used by tests without image files)."""
    return [
        {"name": "world_dem_z4", "z": 4, "bbox": [-180.0, -82.0, 180.0, 82.0], "border_px_at_plate": 2.2},
        {"name": "africa_redsea_dem_z6", "z": 6, "bbox": [-42.0, -74.0, 82.0, 70.0], "border_px_at_plate": 3.6},
        {"name": "redsea_dem_z7", "z": 7, "bbox": [8.0, -12.0, 62.0, 50.0], "border_px_at_plate": 2.7},
        {"name": "suez_dem_z8", "z": 8, "bbox": [26.0, 23.0, 39.0, 36.0], "border_px_at_plate": 2.7},
        {"name": "babelmandeb_dem_z8", "z": 8, "bbox": [36.0, 0.0, 52.0, 22.0], "border_px_at_plate": 2.7},
    ]


def _covers(p: dict, lon: float, lat: float, span_lon: float) -> bool:
    """Exact Mercator screen-corner coverage check (falls back to bbox if plate img not loaded)."""
    if "img" in p and "wp" in p and "ox" in p and "oy" in p:
        return _covers_px(p, lon, lat, span_lon, margin_px=2.0)
    lon0, lat0, lon1, lat1 = p["bbox"]
    half_w = span_lon / 2.0
    cy = lat_to_merc_y(lat)
    half_my = (span_lon / 360.0) * (H / W) * 0.5
    my_top, my_bot = cy - half_my, cy + half_my
    if my_top <= 0.005 or my_bot >= 0.995:
        return False
    lat_top = math.degrees(math.atan(math.sinh(math.pi * (1.0 - 2.0 * my_top))))
    lat_bot = math.degrees(math.atan(math.sinh(math.pi * (1.0 - 2.0 * my_bot))))
    is_global_lon = (lon1 - lon0) >= 359.0
    lon_ok = is_global_lon or (lon0 <= lon - half_w and lon + half_w <= lon1)
    return lon_ok and lat0 <= lat_bot and lat_top <= lat1


def _covers_px(p: dict, lon: float, lat: float, span_lon: float, margin_px: float = 2.0) -> bool:
    cx = (lon + 180.0) / 360.0 * p["wp"] - p["ox"]
    cy = lat_to_merc_y(lat) * p["wp"] - p["oy"]
    scale = W / max(1e-6, span_lon / 360.0 * p["wp"])
    half_px_w = (W * 0.5) / scale
    half_px_h = (H * 0.5) / scale
    ih, iw = p["img"].shape[:2]
    is_global_lon = p.get("is_global_lon", False)
    x_ok = is_global_lon or ((cx - half_px_w >= margin_px) and (cx + half_px_w <= iw - margin_px))
    y_ok = (cy - half_px_h >= margin_px) and (cy + half_px_h <= ih - margin_px)
    return x_ok and y_ok


def choose_lod(span_lon_deg: float, plates: list[dict], center: tuple[float, float] | None = None) -> dict:
    """Lowest-zoom plate whose upscale stays under its cap (and that covers the view, if center given)."""
    cands = sorted(plates, key=lambda p: p["z"])
    if center is not None:
        cov = [p for p in cands if _covers(p, center[0], center[1], span_lon_deg)]
        # No plate fully covers: pick the one that is least upscaled (the old `cands[:1]` fell
        # back to the coarsest plate, i.e. a 30x world upscale that painted banding).
        cands = cov or sorted(cands, key=lambda p: view_upscale(span_lon_deg, p["z"]))[:1]
    best = None
    for p in cands:
        up = view_upscale(span_lon_deg, p["z"])
        bpx = p["border_px_at_plate"] if p.get("borders_baked", True) else VECTOR_BORDER_PX_1080
        cap = plate_cap(bpx if p.get("borders_baked", True) else 0.0)
        best = {**p, "upscale": up, "cap": cap}
        if up <= best["cap"]:
            return best
    return best


# Mip ladder depth: a plate is sampled through a Gaussian-reduced level so the sampler always
# magnifies (scale >= 1) instead of minifying. Minification with bilinear taps is the one
# resampling step cv2.warpAffine cannot filter (INTER_AREA is not implemented for warps), so a
# fine plate detail under a moving camera changes value every frame - measured as
# motion_strip's border_flicker (0.41 on red_sea's b-roll zoom before this ladder, 0.20 after).
MIP_MIN_PX = 192
MIP_MAX_LEVELS = 5


class PlateStack:
    """Loaded LOD plates (BGR arrays + meta) with crossfaded view rendering and edge-safe fallback."""

    def __init__(self, plate_jsons: list[Path]):
        self.plates = []
        for js in plate_jsons:
            meta = json.loads(Path(js).read_text())
            img_path = Path(meta["file"])
            if not img_path.exists():
                img_path = Path(js).with_suffix(".jpg")
            img = cv2.imread(str(img_path))
            if img is None:
                raise RuntimeError(f"Failed to load plate image {img_path}")
            meta["borders_baked"] = bool(meta.get("borders_baked", True))
            meta["border_px_at_plate"] = float(meta.get("outer_border_px_at_plate", Z6_OUTER_BORDER_PX))
            lon0, _, lon1, _ = meta["bbox"]
            meta["is_global_lon"] = (lon1 - lon0) >= 359.0
            meta["img"] = img
            # Build horizontal wrap copy for 360-deg global plate so +/-180 panning never streaks
            if meta["is_global_lon"]:
                pad_x = max(256, img.shape[1] // 4)
                meta["wrap_pad_x"] = pad_x
                meta["img_wrap"] = np.concatenate([img[:, -pad_x:], img, img[:, :pad_x]], axis=1)
            else:
                meta["wrap_pad_x"] = 0
                meta["img_wrap"] = None
            # Edge feather mask (0 at plate border -> 255 inward) for safe partial fallback overlay
            ih, iw = img.shape[:2]
            fpx = min(48, iw // 8, ih // 8)
            yy = np.minimum(np.arange(ih), ih - 1 - np.arange(ih)).astype(np.float32)
            xx = np.minimum(np.arange(iw), iw - 1 - np.arange(iw)).astype(np.float32)
            wy = np.clip(yy / max(1, fpx), 0.0, 1.0)
            wx = np.ones(iw, dtype=np.float32) if meta["is_global_lon"] else np.clip(xx / max(1, fpx), 0.0, 1.0)
            meta["edge_mask"] = np.clip(np.minimum(wy[:, None], wx[None, :]) * 255.0, 0, 255).astype(np.uint8)
            self.plates.append(meta)
        self.plates.sort(key=lambda p: p["z"])
        self.tints: dict[str, dict[str, np.ndarray]] = {}

    @staticmethod
    def _mips(p: dict) -> list[np.ndarray]:
        """Gaussian pyramid of the plate (level 0 = the plate itself), built once per plate."""
        mips = p.get("mips")
        if mips is None:
            mips = [p["img"]]
            while len(mips) < MIP_MAX_LEVELS and min(mips[-1].shape[:2]) > MIP_MIN_PX:
                mips.append(cv2.pyrDown(mips[-1]))
            p["mips"] = mips
        return mips

    def _level(self, p: dict, scale: float) -> int:
        """Smallest mip whose sampling stays a magnification (1 <= scale * 2**level < 2)."""
        if scale >= 1.0:
            return 0
        lvl = int(math.ceil(math.log2(1.0 / max(1e-6, scale)) - 1e-9))
        return max(0, min(lvl, len(self._mips(p)) - 1))

    def add_tint(self, key: str, rings_lonlat: list[np.ndarray], bgr: tuple[int, int, int], alpha: float, feather_px: int = 0):
        """Register a country tint. Copies are baked per plate on first use, not up front.

        Pre-baking every plate for every tint cost 3 tints x 6 plates x 28 MB on an episode
        ladder and was OOM-killed mid-render; lazily, only the plates a beat actually draws
        with that tint are duplicated.
        """
        self._tint_specs = getattr(self, "_tint_specs", {})
        self._tint_specs[key] = {"rings": rings_lonlat, "bgr": bgr, "alpha": alpha,
                                 "feather_px": feather_px}
        self.tints.setdefault(key, {})

    def _bake_tint(self, key: str, p: dict, level: int = 0) -> np.ndarray:
        """The country tint baked onto one mip level (a tint is a polygon fill in geo space, so
        it is baked per level rather than resampled from a full-res tint: edges stay crisp)."""
        spec = self._tint_specs[key]
        rings_lonlat, bgr = spec["rings"], spec["bgr"]
        alpha, feather_px = spec["alpha"], spec["feather_px"]
        cache = self.tints[key]
        ckey = f"{p['name']}#{level}"
        if ckey in cache:
            return cache[ckey]
        base = self._mips(p)[level]
        ih, iw = base.shape[:2]
        fx = iw / float(p["img"].shape[1])
        fy = ih / float(p["img"].shape[0])
        mask = np.zeros((ih, iw), dtype=np.float32)
        for ring in rings_lonlat:
            pts = np.array([(x * fx, y * fy) for x, y in
                            (self.geo_to_px(lon, lat, p) for lon, lat in ring)], dtype=np.int32)
            if len(pts) >= 3:
                cv2.fillPoly(mask, [pts], 1.0)
        if feather_px > 0:
            k = max(3, int(round(feather_px * (2 ** (p["z"] - 6)) * fx)) | 1)
            mask = cv2.GaussianBlur(mask, (k, k), 0)
        w = (mask * float(alpha))[..., None]
        tint_img = np.clip(base.astype(np.float32) * (1.0 - w)
                           + np.array(bgr, dtype=np.float32) * w, 0, 255).astype(np.uint8)
        cache[ckey] = tint_img
        return tint_img

    @staticmethod
    def geo_to_px(lon: float, lat: float, p: dict) -> tuple[float, float]:
        return ((lon + 180.0) / 360.0 * p["wp"] - p["ox"], lat_to_merc_y(lat) * p["wp"] - p["oy"])

    def _source_img(self, p: dict, tint: str | None, tint_w: float,
                    level: int = 0) -> tuple[np.ndarray, int]:
        base = self._mips(p)[level]
        src = base
        if tint and tint_w > 0:
            timg = self._bake_tint(tint, p, level)
            src = timg if tint_w >= 1.0 else cv2.addWeighted(base, 1.0 - tint_w, timg, tint_w, 0.0)
        pad_x = p["wrap_pad_x"]
        if pad_x > 0:
            pad_x = max(1, int(round(pad_x * base.shape[1] / float(p["img"].shape[1]))))
            src = np.concatenate([src[:, -pad_x:], src, src[:, :pad_x]], axis=1)
        return src, pad_x

    def _warp(self, p: dict, lon: float, lat: float, span: float, tint: str | None, tint_w: float) -> np.ndarray:
        scale = W / max(1e-6, span / 360.0 * p["wp"])
        level = self._level(p, scale)
        src, pad_x = self._source_img(p, tint, tint_w, level)
        cx, cy = self.geo_to_px(lon, lat, p)
        if level:
            base = self._mips(p)[level]
            fx = base.shape[1] / float(p["img"].shape[1])
            fy = base.shape[0] / float(p["img"].shape[0])
            cx, cy = cx * fx, cy * fy
            # one scale for x/y: the pyramid keeps the aspect ratio to within a pixel
            scale = scale / fx
        cx += pad_x
        M = np.array([[scale, 0, W / 2 - cx * scale], [0, scale, H / 2 - cy * scale]], dtype=np.float32)
        return cv2.warpAffine(
            src, M, (W, H),
            flags=cv2.INTER_LINEAR,
            borderMode=cv2.BORDER_REPLICATE,
        )

    def _warp_masked(self, p: dict, lon: float, lat: float, span: float, tint: str | None, tint_w: float) -> tuple[np.ndarray, np.ndarray]:
        scale0 = W / max(1e-6, span / 360.0 * p["wp"])
        level = self._level(p, scale0)
        src, pad_x = self._source_img(p, tint, tint_w, level)
        cx, cy = self.geo_to_px(lon, lat, p)
        scale = scale0
        if level:
            base = self._mips(p)[level]
            fx = base.shape[1] / float(p["img"].shape[1])
            fy = base.shape[0] / float(p["img"].shape[0])
            cx, cy = cx * fx, cy * fy
            scale = scale0 / fx
        cx += pad_x
        M = np.array([[scale, 0, W / 2 - cx * scale], [0, scale, H / 2 - cy * scale]], dtype=np.float32)
        interp = cv2.INTER_LINEAR
        rgb = cv2.warpAffine(src, M, (W, H), flags=interp, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0))
        msk_src = p["edge_mask"]
        if level:
            msk_src = cv2.resize(msk_src, (base.shape[1], base.shape[0]), interpolation=cv2.INTER_AREA)
        if pad_x > 0:
            msk_src = np.concatenate([msk_src[:, -pad_x:], msk_src, msk_src[:, :pad_x]], axis=1)
        alpha = cv2.warpAffine(msk_src, M, (W, H), flags=interp, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        return rgb, (alpha.astype(np.float32) / 255.0)[..., None]

    def lod_weights(self, lon: float, lat: float, span: float) -> list[tuple[dict, float]]:
        """Chosen LOD, crossfading *into the next finer plate* over the last XFADE_FRAC of the
        chosen plate's allowed upscale range, so the blend never exceeds the border bound."""
        lod = choose_lod(span, self.plates, (lon, lat))
        i = next(k for k, p in enumerate(self.plates) if p["name"] == lod["name"])
        finer = [p for p in self.plates[i + 1:] if p["z"] > lod["z"] and _covers(p, lon, lat, span)]
        if finer and lod["upscale"] <= lod["cap"]:
            t = (lod["upscale"] - lod["cap"] * (1 - XFADE_FRAC)) / (lod["cap"] * XFADE_FRAC)
            if t > 0.0:
                w_hi = 0.5 - 0.5 * math.cos(math.pi * min(1.0, t))
                return [(self.plates[i], 1 - w_hi), (finer[0], w_hi)]
        return [(self.plates[i], 1.0)]

    def render(self, lon: float, lat: float, span: float, tint: str | None = None, tint_w: float = 0.0):
        parts = self.lod_weights(lon, lat, span)
        if len(parts) == 1:
            p = parts[0][0]
            if _covers_px(p, lon, lat, span, margin_px=1.0):
                return self._warp(p, lon, lat, span, tint, tint_w), self.border_px(p, span)
            # Partial fallback: composite over global lowest-z plate so BORDER_REPLICATE never appears
            base_p = self.plates[0]
            base = self._warp(base_p, lon, lat, span, tint, tint_w).astype(np.float32)
            fg, a = self._warp_masked(p, lon, lat, span, tint, tint_w)
            comp = base * (1.0 - a) + fg.astype(np.float32) * a
            return np.clip(comp, 0, 255).astype(np.uint8), self.border_px(p, span)
        a = self._warp(parts[0][0], lon, lat, span, tint, tint_w).astype(np.float32)
        b = self._warp(parts[1][0], lon, lat, span, tint, tint_w).astype(np.float32)
        w = parts[1][1]
        bpx = (1 - w) * self.border_px(parts[0][0], span) + w * self.border_px(parts[1][0], span)
        return np.clip(a * (1 - w) + b * w, 0, 255).astype(np.uint8), bpx

    @staticmethod
    def border_px(p: dict, span: float) -> float:
        if not p.get("borders_baked", True):
            return VECTOR_BORDER_PX_1080
        return effective_border_px(p["border_px_at_plate"], view_upscale(span, p["z"]))


def border_stroke_qc(samples_px: list[float]) -> dict:
    lo, hi = BORDER_PX_BOUNDS_1080
    mx, mn = max(samples_px, default=0.0), min(samples_px, default=0.0)
    status = "PASS" if (lo <= mn and mx <= hi) else "FAIL"
    return {"status": status, "border_px_min": round(mn, 2), "border_px_max": round(mx, 2),
            "border_px_median": round(float(np.median(samples_px)), 2) if samples_px else None,
            "bounds_1080": [lo, hi], "target_px": BORDER_PX_TARGET_1080,
            "source": "ggt_precision raw: border ~2px @720p -> ~3px @1080"}
