"""Scene composer: map, flags, neon border, HUD, typography for one frame."""
from __future__ import annotations
import os

import math
from dataclasses import dataclass
from typing import Dict, List, Sequence, Tuple

import cv2
import numpy as np
from PIL import Image

from . import borders, cam, fx, geo, globe as globe_mod, textures, ui
from .flags import FlagLayer, lonlat_maps

W, H = 1080, 1920
FPS = 30
DURATION = 20.0

# --------------------------------------------------------------------------- timeline
CAM_KEYS = [
    # t,    lon,   lat, zoom, tilt, bearing, ax,   ay
    (3.25, -114.0, 41.5, 23.0, 42.0, -20.0, 0.52, 0.56),
    (4.40, -111.0, 42.5, 24.0, 40.0, -17.0, 0.52, 0.55),
    (5.80, -106.0, 44.0, 25.0, 38.0, -12.0, 0.51, 0.54),
    (7.60, -103.0, 45.0, 27.0, 35.0, -8.0, 0.50, 0.53),
    (9.40, -95.0, 46.5, 30.0, 32.0, -4.0, 0.50, 0.52),
    (11.40, -84.0, 47.0, 31.0, 30.0, 0.0, 0.50, 0.52),
    (13.30, -95.0, 47.0, 21.0, 38.0, 0.0, 0.50, 0.50),
    (13.70, -96.5, 47.6, 22.5, 36.0, 0.0, 0.50, 0.50),
    (16.30, -101.8, 49.4, 29.0, 27.0, -2.0, 0.50, 0.52),
    (18.90, -101.2, 49.3, 32.5, 25.0, -3.0, 0.50, 0.52),
]
CAM_EASE = ["out_cubic", "in_out_cubic", "in_out_cubic", "in_out_cubic", "in_out_cubic",
            "in_out_cubic", "out_cubic", "in_out_sine", "in_out_sine"]

BEAT = {
    "map_in": 3.25,
    "flag_us": 3.42,
    "flag_ca": 4.30,
    "flag_dur": 0.80,
    "labels": 5.35,
    "impact2": 7.60,
    "border_start": 7.75,
    "border_end": 11.35,
    "card_in": 8.45,
    "card_out": 12.95,
    "pin_in": 7.95,
    "close_label": 13.9,
    "fade_out": 19.05,
    "end": 20.0,
}

SUBS = [
    (0.55, 3.30, "세계에서 가장 긴 국경은?", None),
    (3.70, 7.72, "미국과 캐나다 사이, 8,891 km", "8,891 km"),
    (7.88, 13.12, "지구 둘레의 약 4분의 1|그런데 철조망도 군대도 없습니다", "4분의 1"),
    (13.34, 15.98, "세계에서 가장 긴 비무장 국경입니다", "비무장"),
    (16.08, 19.35, "지도 위의 한 줄, 8,891 km", "8,891 km"),
]


def smoothstep(e0: float, e1: float, x: float) -> float:
    t = float(np.clip((x - e0) / max(1e-6, e1 - e0), 0, 1))
    return t * t * (3 - 2 * t)


def ease_out_cubic(x: float) -> float:
    x = float(np.clip(x, 0, 1))
    return 1 - (1 - x) ** 3


def ease_out_back(x: float) -> float:
    x = float(np.clip(x, 0, 1)) - 1
    s = 1.70158
    return 1 + (s + 1) * x ** 3 + s * x ** 2


class Scene:
    def __init__(self):
        self.world = textures.Tier("/workspace/work/geoglobe2/assets/world_6k.jpg",
                                   (-180, -90, 180, 90), sharpen=0.45)
        self.na = None
        prep = "/workspace/work/geoglobe2/out/prep"
        self.us = FlagLayer("USA", "/workspace/work/geoglobe2/assets/us.png", seed=11,
                            lon_min=-130, cache_dir=prep)
        self.ca = FlagLayer("CAN", "/workspace/work/geoglobe2/assets/ca.png", seed=23,
                            lon_min=-141, cache_dir=prep)
        self.border = borders.BorderPath(np.load(f"{prep}/border_path.npy"), 0.03)
        self.cam_track = cam.CamTrack(CAM_KEYS, CAM_EASE)
        self.g = globe_mod.Globe(self.world, None)
        self.g.prepare_masks(self._mainland_border())

    # ------------------------------------------------------------------ helpers
    @staticmethod
    def _mainland_border() -> np.ndarray:
        cache = "/workspace/work/geoglobe2/out/prep/border_path.npy"
        if os.path.exists(cache):
            return np.load(cache)
        import json
        from shapely.geometry import LineString, MultiLineString, shape
        path = "/workspace/work/geoglobe/assets/ne_10m_boundary_lines_land.geojson"
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        best = None
        for feat in data["features"]:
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
        if best is None:
            best = geo.main_border()
        if best[0, 0] > best[-1, 0]:
            best = best[::-1]
        return best

    def base_map(self, Hm: np.ndarray, size=(W, H)) -> np.ndarray:
        return self.world.warp(Hm, size, border=cv2.BORDER_REPLICATE).astype(np.float32) / 255.0

    def camera(self, t: float):
        st = self.cam_track.at(t)
        Hm = cam.make_H(st, W, H)
        return st, Hm

    # ------------------------------------------------------------------ flags
    def _flag_phase(self, t: float, layer: FlagLayer, t0: float) -> Tuple[float, float]:
        """Returns (reveal 0..1, flash 0..1)."""
        d = BEAT["flag_dur"]
        rev = smoothstep(t0, t0 + d, t)
        flash = max(0.0, 1.0 - abs((t - t0) - d * 0.55) / (d * 0.55)) if t >= t0 else 0.0
        return rev, float(np.clip(flash, 0, 1))

    def draw_flag(self, frame: np.ndarray, Hm: np.ndarray, layer: FlagLayer, t: float,
                  t0: float, lon_map: np.ndarray, lon_range: Tuple[float, float],
                  size=(W, H)) -> None:
        rev, fl = self._flag_phase(t, layer, t0)
        if rev <= 0.001:
            return
        lon0, lon1 = lon_range
        m_poly = layer.polygon_mask(Hm, size).astype(np.float32) / 255.0
        if m_poly.max() <= 0:
            return
        # wipe along world longitude
        norm = (lon_map - lon0) / max(1e-6, lon1 - lon0)
        ramp = np.clip((rev - norm) * (1.0 / 0.10), 0, 1)   # wipes in from the west
        ramp_full = cv2.resize(ramp, (size[0], size[1]), interpolation=cv2.INTER_LINEAR)
        m = m_poly * ramp_full
        if m.max() <= 0:
            return
        # pop: texture slides in slightly larger, settles
        p = float(np.clip((t - t0) / 0.65, 0, 1))
        scale = 1.0 + 0.045 * (1 - ease_out_cubic(p))
        tex = layer.warp_texture(Hm, size, scale=scale).astype(np.float32) * (1.0 / 255.0)

        # lift shadow
        hs = cv2.resize(m, (size[0] // 2, size[1] // 2), interpolation=cv2.INTER_AREA)
        shadow = cv2.resize(cv2.GaussianBlur(hs, (0, 0), 5.5), size, interpolation=cv2.INTER_LINEAR) * 0.32
        shadow = np.roll(shadow, 5, axis=0)
        frame[:] = frame * (1 - np.clip(shadow, 0, 0.4)[..., None])

        # fabric edge: darken a narrow band inside the border
        er = cv2.erode((m > 0.45).astype(np.uint8), np.ones((9, 9), np.uint8))
        band = np.clip(m - cv2.GaussianBlur(er.astype(np.float32), (0, 0), 1.2), 0, 1)
        tex = tex * (1.0 - 0.30 * band[..., None])
        a = m[..., None]
        frame[:] = frame * (1 - a) + tex * a
        # arrival flash on the revealed edge
        if fl > 0.01:
            edge = cv2.GaussianBlur(np.clip(m * (1 - m) * 4, 0, 1), (0, 0), 3)
            frame[:] = fx.screen_add(frame, edge * 0.8, (0.85, 0.97, 1.0), gain=fl * 0.9)

        # crisp rim: warm white core + gold halo, only on the revealed part
        self._flag_rim(frame, Hm, layer, m, size)

    def _flag_rim(self, frame: np.ndarray, Hm: np.ndarray, layer: FlagLayer, m: np.ndarray,
                  size=(W, H)) -> None:
        w, h = size
        rim = np.zeros((h, w), np.uint8)
        inner = np.zeros((h, w), np.uint8)
        for r in layer.rings:
            x, y, den = cam.apply_H(Hm, r[:, 0], r[:, 1])
            ok = (den > 0) & np.isfinite(x) & np.isfinite(y)
            if ok.sum() < 3:
                continue
            pts = np.round(np.stack([x[ok], y[ok]], 1)).astype(np.int32)
            if pts[:, 0].max() < -20 or pts[:, 0].min() > w + 20:
                continue
            if pts[:, 1].max() < -20 or pts[:, 1].min() > h + 20:
                continue
            cv2.polylines(rim, [pts], False, 255, 3, cv2.LINE_AA)
        rm = rim.astype(np.float32) / 255.0 * np.clip(m * 1.6, 0, 1)
        halo = fx.glow(rm, radii=(3, 9, 22, 44), weights=(0.9, 0.6, 0.35, 0.18))
        layer = (rm * 0.92)[..., None] * np.array([1.0, 0.99, 0.96], np.float32) + \
                (halo * 0.38)[..., None] * np.array([1.0, 0.82, 0.52], np.float32)
        frame[:] = 1.0 - (1.0 - frame) * (1.0 - np.clip(layer, 0, 1))

    # ------------------------------------------------------------------ globe shot
    def render_globe(self, t: float, frame_idx: int) -> np.ndarray:
        d = float(np.clip(t / BEAT["map_in"], 0, 1))
        e_zoom = float(cam.in_out_quint(np.array([d]))[0])
        e_cam = float(cam.in_out_cubic(np.array([d]))[0])
        radius = 380.0 * (1290.0 / 380.0) ** e_zoom
        lat = 33.0 + (45.0 - 33.0) * e_cam
        lon = -126.0 + (-101.0 + 126.0) * e_cam
        roll = -11.0 * (1 - e_cam)
        frame = self.g.render(t, lat, lon, radius, roll=roll,
                              sun_dir=(-0.62, 0.36, 0.70))
        frame[:] = fx.apply_vignette(frame, 0.55, 2.0)
        frame[:] = fx.bloom(frame, 0.80, 0.22, 26.0)
        frame[:] = fx.add_grain(frame, 0.016, seed=frame_idx * 7 + 3)
        # dive flash into the map shot
        if d > 0.90:
            k = (d - 0.90) / 0.10
            frame[:] = fx.flash(frame, k ** 2.2 * 0.72)
        self.draw_subs(frame, t)
        return (np.clip(frame, 0, 1) * 255).astype(np.uint8)[..., ::-1]

    # ------------------------------------------------------------------ composite
    def render(self, t: float, frame_idx: int = 0) -> np.ndarray:
        if t < BEAT["map_in"]:
            return self.render_globe(t, frame_idx)
        st, Hm = self.camera(t)
        self._zoom = st.zoom
        # camera shake on impacts
        shake_px = 0.0
        for bt, amp in ((BEAT["map_in"], 9.0), (BEAT["impact2"], 5.0)):
            d = t - bt
            if 0 <= d < 0.4:
                shake_px += amp * (1 - d / 0.4) ** 2
        Hm = fx.shake(Hm, shake_px, seed=frame_idx + 977)

        frame = self.base_map(Hm)
        lon_map, lat_map, ok, (sw, sh) = lonlat_maps(Hm, (W, H), 8)

        # tech grid
        grid = fx.tech_grid(Hm, (W, H), step_deg=10.0, alpha=0.11)
        if grid is not None:
            frame[:] = fx.screen_add(frame, grid, (0.35, 0.75, 1.0), gain=0.55)

        # flags
        self.draw_flag(frame, Hm, self.ca, t, BEAT["flag_ca"] - 0.02, lon_map, (-141, -52))
        self.draw_flag(frame, Hm, self.us, t, BEAT["flag_us"], lon_map, (-125, -66))

        # neon border
        if t >= BEAT["border_start"]:
            frac = float(np.clip((t - BEAT["border_start"]) /
                                 (BEAT["border_end"] - BEAT["border_start"]), 0, 1))
            inten = 1.0 if t < BEAT["border_end"] else 0.92
            pulse = None
            if frac >= 1.0:
                pulse = ((t - BEAT["border_end"]) * 0.55) % 1.0
            widths = (hasattr(self, "_zoom") and self._zoom) or 0
            cw = int(6 + min(10.0, max(0.0, (widths - 22) * 0.28)))
            borders.draw_neon(frame, Hm, self.border, frac, intensity=inten, pulse_pos=pulse,
                              core_w=cw)

        # pin + card
        self.draw_pin_and_card(frame, Hm, t, frame_idx)

        # look
        frame[:] = fx.apply_vignette(frame, 0.46, 2.0)
        haze = fx.top_fade(H, W, 1.5, 0.0, 0.38)[..., None] * 0.42
        frame[:] = frame * (1 - haze) + np.array([0.012, 0.030, 0.058], np.float32) * haze
        bfade = (fx.top_fade(H, W, 1.5, 0.0, 0.30)[::-1][..., None]) * 0.55
        bfade = np.maximum(bfade, 0) * 0.0
        frame[:] = frame * (1 - bfade)
        frame[:] = fx.screen_add(frame, fx.soft_radial((W, H), 0.42, 0.30, 0.75, 1.0, 2.6) * 0.16,
                                 (0.05, 0.10, 0.16), gain=1.0)
        frame[:] = fx.bloom(frame, 0.86, 0.16, 30.0)
        frame[:] = fx.add_grain(frame, 0.018, seed=frame_idx * 7 + 3)

        # flashes
        fl = 0.0
        d = t - BEAT["map_in"]
        if 0 <= d < 0.26:
            fl = max(fl, (1 - d / 0.26) ** 2 * 0.72)
        d = t - BEAT["impact2"]
        if 0 <= d < 0.14:
            fl = max(fl, (1 - d / 0.14) ** 2 * 0.22)
        if fl > 0:
            frame[:] = fx.flash(frame, fl)

        self.draw_subs(frame, t)

        # fade out
        fo = smoothstep(BEAT["fade_out"], BEAT["end"], t)
        if fo > 0:
            frame *= (1 - fo) ** 1.2
        out = np.clip(frame * 255.0, 0, 255).astype(np.uint8)
        return out[..., ::-1]

    # ------------------------------------------------------------------ overlays
    def draw_labels(self, frame: np.ndarray, Hm: np.ndarray, t: float) -> None:
        a = smoothstep(BEAT["labels"], BEAT["labels"] + 0.7, t) * (1 - smoothstep(8.15, 8.55, t))
        if a <= 0.01:
            return
        for name, lon, lat in (("UNITED STATES", -115.8, 27.0), ("CANADA", -96.0, 62.6)):
            x, y, den = cam.apply_H(Hm, np.array([lon]), np.array([lat]))
            if float(den[0]) <= 0:
                continue
            px, py = float(x[0]), float(y[0])
            if not (190 < px < W - 190 and 200 < py < H - 200):
                continue
            ui.draw_text(frame, name, "en", 28, 700, (px, py), color=(1, 1, 1), anchor="mm",
                         alpha=0.92 * a, spacing=5.0, stroke=1.5, stroke_color=(0.0, 0.03, 0.06),
                         shadow=0.55, shadow_radius=8, shadow_offset=(0, 3))

    def draw_pin_and_card(self, frame: np.ndarray, Hm: np.ndarray, t: float, frame_idx: int) -> None:
        pin_in = BEAT["pin_in"]
        pins = []
        if pin_in <= t < 13.75:
            p = self.border.point_at(0.45)
            x, y, den = cam.apply_H(Hm, np.array([p[0]]), np.array([p[1]]))
            if float(den[0]) > 0:
                a = smoothstep(pin_in, pin_in + 0.5, t) * (1 - smoothstep(13.35, 13.75, t))
                pins.append((float(x[0]), float(y[0]), a))
        elif t >= 14.55:
            x, y, den = cam.apply_H(Hm, np.array([-104.6]), np.array([49.0]))
            if float(den[0]) > 0:
                pins.append((float(x[0]), float(y[0]), smoothstep(14.55, 15.05, t)))
        for (px, py, a) in pins:
            if a > 0.01 and -40 < px < W + 40 and -40 < py < H + 200:
                ui.draw_pin(frame, px, py, scale=0.92, alpha=a, t=t)

        t0, t1 = BEAT["card_in"], BEAT["card_out"]
        if not (t0 <= t <= t1 + 0.4):
            return
        pa = ease_out_back(np.clip((t - t0) / 0.45, 0, 1))
        out = smoothstep(t1, t1 + 0.4, t)
        alpha = float(np.clip(pa, 0, 1.05)) * (1 - out)
        if alpha <= 0.01:
            return
        cw, ch = 896, 300
        cx = (W - cw) // 2
        cy = 1112 + int((1 - pa) * 46) + int(5 * math.sin(t * 1.5))
        ui.glass_panel(frame, cx, cy, cw, ch, radius=34, fill=0.88, blur=48.0, seed=frame_idx,
                       border_alpha=0.55 * alpha, accent=True)
        # left accent bar
        bar = np.zeros((H, W), np.float32)
        cv2.rectangle(bar, (cx + 3, cy + 26), (cx + 7, cy + ch - 26), 1.0, -1)
        bar = cv2.GaussianBlur(bar, (0, 0), 1.2) * 0.9 * alpha
        frame[:] = frame * (1 - bar[..., None] * 0.0) + np.array([0.35, 0.86, 1.0], np.float32) * bar[..., None]

        ui.draw_text(frame, "BORDER LENGTH", "mono", 23, 600, (cx + 52, cy + 56),
                     color=(0.55, 0.90, 1.0), anchor="lm", alpha=0.95 * alpha, spacing=5.0)
        ui.draw_text(frame, "국경 길이", "kr", 33, 700, (cx + 52, cy + 100),
                     color=(0.80, 0.94, 1.0), anchor="lm", alpha=0.95 * alpha)
        ui.draw_text(frame, "8,891", "en", 116, 800, (cx + 48, cy + 196),
                     color=(1, 1, 1), anchor="lm", alpha=alpha, glow_color=(0.4, 0.85, 1.0),
                     glow_strength=0.22)
        nw = ui.measure("8,891", "en", 116, 800)[0]
        ui.draw_text(frame, "km", "en", 52, 600, (cx + 56 + nw, cy + 200),
                     color=(0.50, 0.88, 1.0), anchor="lm", alpha=0.95 * alpha)
        ui.draw_text(frame, "세계에서 가장 긴 국경", "kr", 31, 600, (cx + 52, cy + 262),
                     color=(0.66, 0.80, 0.90), anchor="lm", alpha=0.92 * alpha)

    def subs_runs(self, text: str, highlight: str | None):
        if not highlight or highlight not in text:
            return [(text, (1, 1, 1))]
        i = text.index(highlight)
        runs = []
        if i:
            runs.append((text[:i], (1, 1, 1)))
        runs.append((highlight, (1.0, 0.87, 0.58)))
        if i + len(highlight) < len(text):
            runs.append((text[i + len(highlight):], (1, 1, 1)))
        return runs

    def draw_subs(self, frame: np.ndarray, t: float) -> None:
        for t0, t1, text, hi in SUBS:
            if not (t0 - 0.01 <= t <= t1 + 0.01):
                continue
            a = smoothstep(t0, t0 + 0.20, t) * (1 - smoothstep(t1 - 0.20, t1, t))
            if a <= 0.01:
                continue
            pop = 1.0 + 0.045 * (1 - ease_out_cubic(np.clip((t - t0) / 0.30, 0, 1)))
            lines = text.split("|")
            y0 = 1618 - (len(lines) - 1) * 44
            for i, line in enumerate(lines):
                self._draw_line(frame, self.subs_runs(line, hi), y0 + i * 88, a, pop)

    @staticmethod
    def _run_width(txt: str, size: int, weight: int) -> float:
        f = ui.font("kr", size, weight)
        m, _ = ui.text_mask(txt, f)
        return m.shape[1] - 16

    @classmethod
    def _draw_line(cls, frame: np.ndarray, runs, y: float, alpha: float, scale: float,
                   max_w: int = 962) -> None:
        size, weight = 62, 900
        total = sum(cls._run_width(t, size, weight) for t, _ in runs) * scale
        if total > max_w:
            k = max_w / total
            size = max(34, int(size * k))
        total *= scale / scale
        total = sum(cls._run_width(t, size, weight) for t, _ in runs) * scale
        x = (W - total) / 2
        # shadows first so the glyphs always stay on top
        for txt, col in runs:
            w = cls._run_width(txt, size, weight) * scale
            ui.draw_text(frame, txt, "kr", size, weight, (x, y), color=col, anchor="lm",
                         alpha=0.0, scale=scale, shadow=0.95 * alpha, shadow_radius=16,
                         shadow_offset=(0, 2))
            x += w
        x = (W - total) / 2
        for txt, col in runs:
            w = cls._run_width(txt, size, weight) * scale
            ui.draw_text(frame, txt, "kr", size, weight, (x, y), color=col, anchor="lm",
                         alpha=alpha, scale=scale, shadow=0.55 * alpha, shadow_radius=5,
                         shadow_offset=(0, 3))
            x += w
