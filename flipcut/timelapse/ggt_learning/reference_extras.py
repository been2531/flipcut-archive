#!/usr/bin/env python3
"""Reference extras applied to the render: map grade, water overlay, path line, ending,
hook/cut diagnostics. Driven by ``learned_reference_extras.json``.

The table carries what the request's measurement script found (hook, cut rhythm, map
colour, path line width at 1080p, ending) and marks the items it could not close as
``unmeasured``/``proposal``; this module never invents a number for those.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
TABLE_PATH = HERE / "learned_reference_extras.json"
W, H = 1080, 1920


def load_table(path: Path | None = None) -> dict:
    return json.loads(Path(path or TABLE_PATH).read_text())


def _hex_bgr(s: str) -> tuple[int, int, int]:
    s = s.lstrip("#")
    return (int(s[4:6], 16), int(s[2:4], 16), int(s[0:2], 16))


class ReferenceExtras:
    def __init__(self, table: dict | None = None):
        self.t = table or load_table()
        self.records: list[dict] = []
        self.vignette_cache = None

    # ---- map grade -------------------------------------------------------
    def vignette(self) -> np.ndarray:
        v = float(self.t["map_color"]["vignette"]["corner_v_drop"])
        yv, xv = np.mgrid[0:H, 0:W].astype(np.float32)
        return np.clip(1.0 - v * np.clip(((xv - W / 2) / (W / 2)) ** 2
                                         + ((yv - H * 0.44) / (H * 0.58)) ** 2 - 0.45, 0, 2),
                       0.78, 1.0)[..., None]

    def grade(self, frame_bgr: np.ndarray) -> np.ndarray:
        """Map colour: mild saturation/contrast to the measured ocean/land HSV band."""
        mc = self.t["map_color"]
        sat = float(mc.get("saturation_scale") or 1.0)
        if abs(sat - 1.0) < 1e-3:
            return frame_bgr
        hsv = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2HSV).astype(np.float32)
        hsv[:, :, 1] = np.clip(hsv[:, :, 1] * sat, 0, 255)
        return cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)

    def canal_water(self, frame_bgr: np.ndarray, grid, lon: float, lat: float, span: float,
                    color_hex: str = "#4E7A86", mix: float = 0.72) -> np.ndarray:
        """Paint canals/lakes/rivers the plate leaves as land (G-ASSET-PLATE).

        The plate is DEM hillshade only, so Gatun and the Suez cut sample as olive land.
        This draws every waterway cell in view in a water tone that follows the local
        ocean tone, at least one pixel wide.

        ``mix`` must be high enough that the painted corridor is *blue-dominant* (B-R > 8):
        at the old 0.38 over olive land (140,130,90) the paint came out ``(111,122,102)``,
        red-dominant, so a hull at the canal centre line still read as land. At 0.72 toward
        ``map_color.canal_water_hex`` (#4E7A86) it reads blue-dominant over olive land as well
        as over Gatun's bright grey lake (panama t=35 came out ``(90,95,97)`` at 0.62 - a gate
        pass but a grey canal), and the following ``ocean_tone_lock`` puts it on the same
        reference water tone as the open sea.
        """
        if grid is None:
            return frame_bgr
        out = frame_bgr.copy()
        col = np.array(_hex_bgr(color_hex), dtype=np.float32)
        a = float(np.clip(mix, 0.0, 1.0))
        lat_scale = 1.0 / math.cos(math.radians(max(-70.0, min(70.0, lat))))
        # inverse of episode_kit.MP_screen: screen px per degree at this span/lat
        px_per_lon = W / float(span)
        px_per_lat = px_per_lon * lat_scale
        ys = np.arange(0, H, 3, dtype=np.float32)
        xs = np.arange(0, W, 3, dtype=np.float32)
        lonv = lon + (xs - W / 2.0) / px_per_lon
        latv = lat - (ys - H / 2.0) / px_per_lat
        lon_g, lat_g = np.meshgrid(lonv, latv)
        xs_, ys_ = grid._xy(lon_g, lat_g)
        iy = np.clip(np.round(ys_).astype(int), 0, grid.ny - 1)
        ix = np.clip(np.round(xs_).astype(int), 0, grid.nx - 1)
        valid = (ys_ >= 0) & (ys_ <= grid.ny - 1) & (xs_ >= 0) & (xs_ <= grid.nx - 1)
        cls = np.zeros_like(iy)
        cls[valid] = grid.wcls[iy[valid], ix[valid]]
        land = np.zeros_like(iy, dtype=bool)
        land[valid] = grid.land[iy[valid], ix[valid]]
        paint = {int(k) for k in (self.t["map_color"].get("paint_water_classes") or [1, 2])}
        mask = np.isin(cls, list(paint))
        if not mask.any():
            return out
        m = np.zeros((H, W), dtype=np.uint8)
        m[np.clip(ys.astype(int), 0, H - 1)[:, None], np.clip(xs.astype(int), 0, W - 1)[None, :]] = mask.astype(np.uint8)
        m = cv2.dilate(m, np.ones((3, 3), np.uint8), iterations=2)
        sel = m.astype(bool)
        out[sel] = ((1.0 - a) * out[sel] + a * col).astype(np.uint8)
        return out

    # ---- path line / ending ---------------------------------------------
    def path_line(self) -> dict:
        p = self.t["path_line"]
        return {"width": int(round(float(p["width_px"][1]))), "outline": int(round(float(p["outline_px"][0]))),
                "dash": (float(p["dash_on_px"]), float(p["dash_off_px"])),
                "head": float(p["head_px"]), "draw_on_s": float(p["draw_on_s"]["p50"])}

    def ending_fade(self, frame_bgr: np.ndarray, t: float, total: float) -> np.ndarray:
        e = self.t["ending"]
        fade = float(e.get("fade_s") or 0.6)
        left = float(total) - float(t)
        if left >= fade or fade <= 0:
            return frame_bgr
        k = max(0.0, min(1.0, left / fade))
        return (frame_bgr.astype(np.float32) * k).astype(np.uint8)

    # ---- diagnostics ----------------------------------------------------
    def hook(self, first_move_s: float | None, first_word_s: float | None) -> dict:
        need = self.t["hook"]["required"]
        ok_move = first_move_s is not None and first_move_s <= float(need["first_move_s_max"])
        ok_word = first_word_s is not None and first_word_s <= float(need["first_word_s_max"])
        return {"first_move_s": first_move_s, "first_word_s": first_word_s,
                "pass": bool(ok_move or ok_word),
                "limits": need, "status": self.t["hook"]["status"]}

    def cut_rhythm(self, shot_lengths: list[float]) -> dict:
        c = self.t["cuts"]
        if not shot_lengths:
            return {"n": 0, "pass": False, "reason": "no shot measured"}
        short = [s for s in shot_lengths if s < float(c["min_shot_s"])]
        return {"n": len(shot_lengths), "min_s": round(min(shot_lengths), 2),
                "median_s": round(sorted(shot_lengths)[len(shot_lengths) // 2], 2),
                "too_short": len(short), "pass": len(short) == 0,
                "bounds": c["shot_len_s"], "status": c["status"]}

    def color_distance(self, frame_bgr: np.ndarray, lat: float, span: float, lon: float) -> dict:
        """Compare the frame's ocean/land medians with the measured reference hexes."""
        mc = self.t["map_color"]
        h, w = frame_bgr.shape[:2]
        crop = frame_bgr[int(h * 0.25):int(h * 0.55), int(w * 0.25):int(w * 0.75)]
        px = crop.reshape(-1, 3).astype(np.float32)
        # land vs ocean by luminance split (water is the darker, bluer cluster in these plates)
        lum = px.mean(axis=1)
        thr = float(np.median(lum))
        ocean = px[lum <= thr]
        land = px[lum > thr]
        def med(a):
            return np.median(a, axis=0) if len(a) else np.array([0, 0, 0], dtype=np.float32)
        o = med(ocean)
        l = med(land)
        d_o = float(np.linalg.norm(o - np.array(_hex_bgr(mc["ocean_hex"][0]), dtype=np.float32)))
        d_l = float(np.linalg.norm(l - np.array(_hex_bgr(mc["land_hex"][0]), dtype=np.float32)))
        return {"ocean_bgr": [int(v) for v in o], "land_bgr": [int(v) for v in l],
                "ocean_dist": round(d_o, 1), "land_dist": round(d_l, 1)}

    def gate_summary(self) -> dict:
        return {"hook": self.t["hook"], "cuts": self.t["cuts"], "map_color": self.t["map_color"],
                "ending": self.t["ending"], "path_line": self.t["path_line"]}
