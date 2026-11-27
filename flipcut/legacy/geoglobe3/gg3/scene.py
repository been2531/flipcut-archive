"""GeoGlobeTales-style 47s English vertical short: scene composer.

Timeline (all beats come from out/timing.json, so picture follows the narration):
  0.0 – 6.4   hook      space globe dive to North America          (camera tilt, blueprint HUD)
  6.4 – 14.4  scale     flag-mapped US/Canada + dual-trim neon border + odometer card
 14.4 – 24.0  mystery   push to the 49th parallel, 3D pin drop, 3 'no defences' chips
 24.0 – 34.4  town      drafting-table plan: streets, library, hole 9 golf ball across the line
 34.4 – 46.2  outro     wide map, title + trust line + subscribe CTA
"""
from __future__ import annotations

import math
import os

import cv2
import numpy as np

from . import borders, cam, fx, geo, globe as globe_mod, textures, ui
from .flags import FlagLayer, lonlat_maps
from .timeline import Timing, beats
from .town import Town

W, H = 1080, 1920
FPS = 30

AMBER = (1.0, 0.80, 0.32)
CYAN = (0.40, 0.92, 1.0)
WHITE = (1.0, 1.0, 1.0)
RED = (1.0, 0.34, 0.36)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = f"{ROOT}/assets"
PREP = f"{ROOT}/out/prep"

EMPH = {
    "l1": {"united": CYAN, "states": CYAN, "one": AMBER, "neighbors": AMBER},
    "l2": {"8891": AMBER, "kilometers": AMBER, "longest": AMBER, "earth": CYAN, "border": CYAN},
    "l3": {"unbelievable": AMBER, "no": CYAN, "military": CYAN, "defenses": CYAN,
           "barbed": CYAN, "wire": CYAN, "soldiers": CYAN, "massive": AMBER},
    "l4": {"streets": AMBER, "libraries": AMBER, "golf": AMBER, "courses": AMBER,
           "stanstead": CYAN, "lands": AMBER, "9th": CYAN},
    "l5": {"international": CYAN, "boundary": CYAN, "trust": AMBER, "subscribe": AMBER},
}


def smoothstep(e0: float, e1: float, x: float) -> float:
    t = float(np.clip((x - e0) / max(1e-9, e1 - e0), 0, 1))
    return t * t * (3 - 2 * t)


def out_cubic(x: float) -> float:
    x = float(np.clip(x, 0, 1))
    return 1 - (1 - x) ** 3


def out_back(x: float) -> float:
    x = float(np.clip(x, 0, 1)) - 1
    s = 1.70158
    return 1 + (s + 1) * x ** 3 + s * x ** 2


def ease_out_quint(x: float) -> float:
    x = float(np.clip(x, 0, 1))
    return 1 - (1 - x) ** 5


class Scene:
    def __init__(self):
        self.tm = Timing(f"{ROOT}/out/timing.json")
        self.b = beats(self.tm)
        self.duration = self.tm.duration

        self.world = textures.Tier(f"{ASSETS}/world_6k.jpg", (-180, -90, 180, 90), sharpen=0.45)
        self.us = FlagLayer("USA", f"{ASSETS}/us.png", seed=11, lon_min=-130, cache_dir=PREP)
        self.ca = FlagLayer("CAN", f"{ASSETS}/ca.png", seed=23, lon_min=-141, cache_dir=PREP)
        self.border = borders.BorderPath(np.load(f"{PREP}/border_path.npy"), 0.03)
        self.g = globe_mod.Globe(self.world, None)
        self.g.prepare_masks(None)
        self.town = Town(self.b, f"{ASSETS}/us.png", f"{ASSETS}/ca.png")

        self.cards = {k: self.tm.cards(k) for k in ("l1", "l2", "l3", "l4", "l5")}
        self._keys = self._cam_keys()
        self.cam = cam.CamTrack(self._keys, self._cam_ease())
        self.odo_target = 8891.0
        self._pin_frac = None

    # ------------------------------------------------------------------ camera
    def _cam_keys(self):
        b = self.b
        return [
            (b["map_in"], -107.0, 45.0, 21.0, 52.0, -15.0, 0.50, 0.58),
            (b["map_in"] + 1.25, -105.5, 45.6, 23.4, 50.0, -11.0, 0.50, 0.56),
            (b["flag_us"] + 0.35, -104.0, 46.1, 25.0, 48.5, -8.0, 0.50, 0.55),
            (b["border_start"], -101.0, 46.6, 26.2, 47.0, -5.0, 0.50, 0.54),
            (b["border_meet"], -96.0, 47.0, 27.6, 46.0, -2.0, 0.50, 0.53),
            (b["odo_end"] + 0.35, -92.0, 47.3, 28.2, 45.0, 0.0, 0.50, 0.52),
            (b["mystery"], -94.5, 47.9, 31.0, 48.0, 0.0, 0.50, 0.52),
            (b["pin_drop"] + 0.15, -100.2, 49.3, 40.0, 51.0, -3.0, 0.50, 0.575),
            (b["chip1"], -102.0, 49.4, 42.0, 52.0, -4.0, 0.50, 0.575),
            (b["chip2"], -98.6, 49.3, 43.0, 51.5, -1.5, 0.50, 0.575),
            (b["chip3"], -95.2, 49.2, 42.0, 51.0, 0.5, 0.50, 0.575),
            (b["town"] - 0.25, -92.0, 48.9, 38.0, 50.0, 2.0, 0.50, 0.56),
            (b["outro"], -96.0, 45.6, 24.0, 51.0, -2.0, 0.50, 0.54),
            (b["title"] + 0.3, -99.0, 46.2, 23.2, 49.0, -4.0, 0.50, 0.53),
            (b["trust"], -101.0, 47.0, 24.2, 47.5, -6.0, 0.50, 0.52),
            (b["cta"], -100.0, 47.4, 25.2, 46.5, -5.0, 0.50, 0.52),
            (b["end"], -98.0, 47.8, 25.8, 45.5, -4.0, 0.50, 0.52),
        ]

    def _cam_ease(self):
        n = len(self._keys) if hasattr(self, "_keys") else 18
        e = ["in_out_cubic"] * max(1, n - 1)
        e[0] = "out_cubic"
        return e

    def camera(self, t: float):
        st = self.cam.at(t)
        # gentle handheld drift so no frame is ever dead still
        st.lon += 0.10 * math.sin(t * 0.61) + 0.05 * math.sin(t * 1.37)
        st.lat += 0.06 * math.cos(t * 0.47)
        st.zoom *= 1.0 + 0.006 * math.sin(t * 0.83)
        st.bearing += 0.30 * math.sin(t * 0.37)
        st.tilt += 0.5 * math.sin(t * 0.29)
        return st, cam.make_H(st, W, H)

    # ------------------------------------------------------------------ base map
    def base_map(self, Hm: np.ndarray, zoom: float) -> np.ndarray:
        interp = cv2.INTER_CUBIC if zoom > 34 else cv2.INTER_LINEAR
        img = self.world.warp(Hm, (W, H), border=cv2.BORDER_REPLICATE, interp=interp)
        return img.astype(np.float32) / 255.0

    # ------------------------------------------------------------------ flags
    def draw_flag(self, frame, Hm, layer, t, t0, lon_map, lon_range) -> None:
        rev = smoothstep(t0, t0 + 0.85, t)
        if rev <= 0.002:
            return
        flash = max(0.0, 1.0 - abs((t - t0) - 0.45) / 0.45) if t >= t0 else 0.0
        m_poly = layer.polygon_mask(Hm, (W, H)).astype(np.float32) / 255.0
        if m_poly.max() <= 0:
            return
        lon0, lon1 = lon_range
        norm = (lon_map - lon0) / max(1e-6, lon1 - lon0)
        ramp = np.clip((rev - norm) * (1.0 / 0.10), 0, 1)
        ramp_full = cv2.resize(ramp, (W, H), interpolation=cv2.INTER_LINEAR)
        m = m_poly * ramp_full
        if m.max() <= 0:
            return
        p = float(np.clip((t - t0) / 0.65, 0, 1))
        scale = 1.0 + 0.045 * (1 - out_cubic(p))
        tex = layer.warp_texture(Hm, (W, H), scale=scale).astype(np.float32) / 255.0

        hs = cv2.resize(m, (W // 2, H // 2), interpolation=cv2.INTER_AREA)
        shadow = cv2.resize(cv2.GaussianBlur(hs, (0, 0), 5.5), (W, H),
                            interpolation=cv2.INTER_LINEAR) * 0.32
        shadow = np.roll(shadow, 5, axis=0)
        frame *= (1 - np.clip(shadow, 0, 0.4)[..., None])

        er = cv2.erode((m > 0.45).astype(np.uint8), np.ones((9, 9), np.uint8))
        band = np.clip(m - cv2.GaussianBlur(er.astype(np.float32), (0, 0), 1.2), 0, 1)
        tex *= (1.0 - 0.30 * band[..., None])
        a = m[..., None]
        frame[:] = frame * (1 - a) + tex * a

        if flash > 0.01:
            edge = cv2.GaussianBlur(np.clip(m * (1 - m) * 4, 0, 1), (0, 0), 3)
            frame[:] = fx.screen_add(frame, edge * 0.8, (0.85, 0.97, 1.0), gain=flash * 0.9)
        self._flag_rim(frame, Hm, layer, m)

    def _flag_rim(self, frame, Hm, layer, m) -> None:
        rim = np.zeros((H, W), np.uint8)
        for r in layer.rings:
            x, y, den = cam.apply_H(Hm, r[:, 0], r[:, 1])
            ok = (den > 0) & np.isfinite(x) & np.isfinite(y)
            if ok.sum() < 3:
                continue
            pts = np.round(np.stack([x[ok], y[ok]], 1)).astype(np.int32)
            if pts[:, 0].max() < -20 or pts[:, 0].min() > W + 20:
                continue
            if pts[:, 1].max() < -20 or pts[:, 1].min() > H + 20:
                continue
            cv2.polylines(rim, [pts], False, 255, 3, cv2.LINE_AA)
        rm = rim.astype(np.float32) / 255.0 * np.clip(m * 1.6, 0, 1)
        halo = fx.glow(rm, radii=(3, 9, 22, 44), weights=(0.9, 0.6, 0.35, 0.18))
        layer_col = (rm * 0.92)[..., None] * np.array([1.0, 0.99, 0.96], np.float32) + \
                    (halo * 0.38)[..., None] * np.array([1.0, 0.82, 0.52], np.float32)
        frame[:] = 1.0 - (1.0 - frame) * (1.0 - np.clip(layer_col, 0, 1))

    # ------------------------------------------------------------------ globe hook
    def render_globe(self, t: float, frame_idx: int) -> np.ndarray:
        b = self.b
        t_end = b["map_in"]
        d = float(np.clip(t / t_end, 0, 1))
        e_zoom = float(cam.in_out_quint(np.array([d]))[0])
        e_cam = float(cam.in_out_cubic(np.array([d]))[0])
        radius = 330.0 * (1360.0 / 330.0) ** e_zoom
        lat = 26.0 + (46.0 - 26.0) * e_cam
        lon = -131.0 + (-101.0 + 131.0) * e_cam
        roll = -13.0 * (1 - e_cam)
        frame = self.g.render(t, lat, lon, radius, roll=roll, sun_dir=(-0.62, 0.36, 0.70))
        frame = fx.apply_vignette(frame, 0.55, 2.0)
        frame = fx.blueprint_hud(frame, t, d, lat, lon)
        frame = fx.bloom(frame, 0.80, 0.22, 26.0)
        frame = fx.add_grain(frame, 0.016, seed=frame_idx * 7 + 3)
        if d > 0.90:
            k = (d - 0.90) / 0.10
            frame = fx.flash(frame, k ** 2.2 * 0.72)
        self.draw_subs(frame, t)
        return frame

    # ------------------------------------------------------------------ map
    def render_map(self, t: float, frame_idx: int) -> np.ndarray:
        b = self.b
        st, Hm = self.camera(t)
        shake_px = 0.0
        for bt, amp in ((b["map_in"], 9.0), (b["border_meet"], 5.0), (b["pin_land"], 7.0),
                        (b["outro"], 6.0)):
            dd = t - bt
            if 0 <= dd < 0.42:
                shake_px += amp * (1 - dd / 0.42) ** 2
        if shake_px > 0.01:
            Hm = fx.shake(Hm, shake_px, seed=frame_idx + 977)

        frame = self.base_map(Hm, st.zoom)
        lon_map, lat_map, ok, (sw, sh) = lonlat_maps(Hm, (W, H), 8)

        # (1) blueprint drafting grid on the sea + HUD coordinates
        grid = fx.blueprint_grid(Hm, (W, H), minor=5.0, major=15.0,
                                 extent=(-160, 10, -40, 74), alpha_minor=0.05, alpha_major=0.11)
        if grid is not None:
            frame[:] = fx.screen_add(frame, grid, (0.42, 0.86, 1.0), gain=0.9)

        # (2) flag mapping
        if t < b["outro"] + 0.1:
            self.draw_flag(frame, Hm, self.ca, t, b["flag_ca"], lon_map, (-141, -52))
            self.draw_flag(frame, Hm, self.us, t, b["flag_us"], lon_map, (-125, -66))
        else:
            t0 = b["title"] - 0.55
            self.draw_flag(frame, Hm, self.ca, t, t0, lon_map, (-141, -52))
            self.draw_flag(frame, Hm, self.us, t, t0 + 0.35, lon_map, (-125, -66))

        # (3) dual-trim neon border
        self.draw_border(frame, Hm, t, st.zoom)

        # (4) pin + chips (mystery beat)
        self.draw_pin(frame, Hm, t)
        self.draw_chips(frame, Hm, t)

        # (5) HUD card with odometer
        self.draw_card(frame, t, frame_idx)

        # (6) outro typography
        self.draw_outro(frame, t)

        # look
        frame = fx.apply_vignette(frame, 0.46, 2.0)
        haze = fx.top_fade(H, W, 1.5, 0.0, 0.36)[..., None] * 0.42
        frame = frame * (1 - haze) + np.array([0.012, 0.030, 0.058], np.float32) * haze
        frame = fx.screen_add(frame, fx.soft_radial((W, H), 0.42, 0.30, 0.78, 1.0, 2.6) * 0.15,
                              (0.05, 0.10, 0.16), gain=1.0)
        frame = fx.bloom(frame, 0.84, 0.17, 30.0)
        frame = fx.add_grain(frame, 0.017, seed=frame_idx * 7 + 3)

        # flashes / accents
        fl = 0.0
        for bt, amp, ln in ((b["map_in"], 0.72, 0.26), (b["border_meet"], 0.26, 0.16),
                            (b["pin_land"], 0.16, 0.12), (b["outro"], 0.30, 0.18)):
            dd = t - bt
            if 0 <= dd < ln:
                fl = max(fl, (1 - dd / ln) ** 2 * amp)
        if fl > 0:
            frame = fx.flash(frame, fl)

        self.draw_subs(frame, t)
        fo = smoothstep(b["fade_out"], b["end"], t)
        if fo > 0:
            frame *= (1 - fo) ** 1.2
        return frame

    # ------------------------------------------------------------------ border
    def draw_border(self, frame, Hm, t: float, zoom: float) -> None:
        b = self.b
        core_w = int(4 + min(5.0, max(0.0, (zoom - 20) * 0.18)))
        if t < b["border_start"]:
            return
        if t < b["border_meet"]:
            p = (t - b["border_start"]) / max(1e-3, b["border_meet"] - b["border_start"])
            prog = 0.5 * float(cam.in_out_sine(np.array([np.clip(p, 0, 1)]))[0])
            borders.draw_dual(frame, Hm, self.border, prog, prog, intensity=1.0, core_w=core_w)
            return
        # after the meet: full line, meet flash, then a travelling pulse
        meet_p = t - b["border_meet"]
        pulse = ((t - b["border_meet"]) * 0.16) % 1.0
        borders.draw_dual(frame, Hm, self.border, 1.0, 1.0, intensity=0.96, core_w=core_w,
                          meet_p=meet_p if meet_p < 1.2 else -1.0, pulse_pos=pulse)

    # ------------------------------------------------------------------ pin
    def pin_xy(self, Hm) -> tuple[float, float, bool]:
        if self._pin_frac is None:
            pts = self.border.path[::3]
            px, py, den = cam.apply_H(Hm, pts[:, 0], pts[:, 1])
            good = (den > 1e-6) & np.isfinite(px) & np.isfinite(py)
            score = np.abs(px - W * 0.5) + 0.35 * np.abs(py - H * 0.60)
            score = np.where(good, score, 1e9)
            k = int(np.argmin(score))
            self._pin_frac = k / max(1, len(pts) - 1)
        p = self.border.point_at(self._pin_frac)
        x, y, den = cam.apply_H(Hm, np.array([p[0]]), np.array([p[1]]))
        return float(x[0]), float(y[0]), bool(den[0] > 0)


    def draw_pin(self, frame, Hm, t: float) -> None:
        b = self.b
        if not (b["pin_drop"] - 0.15 <= t < b["town"]):
            return
        px, py, ok = self.pin_xy(Hm)
        if not ok:
            return
        if t < b["pin_drop"]:
            # hover hint: faint ring where it will land
            a = smoothstep(b["pin_drop"] - 0.15, b["pin_drop"], t) * 0.5
            ring = np.zeros((H, W), np.float32)
            cv2.ellipse(ring, (int(px), int(py)), (44, 15), 0, 0, 360, 1.0, 2, cv2.LINE_AA)
            ring = cv2.GaussianBlur(ring, (0, 0), 1.6) * a
            frame[:] = fx.screen_add(frame, ring * 0.8, RED, gain=1.0)
            return
        land = b["pin_land"]
        if t <= land:
            k = float(np.clip((t - b["pin_drop"]) / max(1e-3, land - b["pin_drop"]), 0, 1))
            lift = 900.0 * (1 - k) ** 1.7
            squash = 1.0
            alpha = smoothstep(b["pin_drop"], b["pin_drop"] + 0.10, t)
        else:
            d2 = t - land
            if d2 < 0.30:                     # bounce up, then settle
                u = d2 / 0.30
                lift = 46.0 * math.sin(math.pi * u) * (1 - u) ** 0.6
                squash = 0.86 + 0.14 * min(1.0, u * 3.0)
                alpha = 1.0
            elif d2 < 0.55:                   # impact squash release
                u = (d2 - 0.30) / 0.25
                lift = 0.0
                squash = 0.86 + 0.14 * out_cubic(u)
                alpha = 1.0
            else:
                lift = 0.0
                squash = 1.0
                alpha = 1.0 - smoothstep(b["town"] - 0.55, b["town"], t)
        ui.draw_pin_drop(frame, px, py, lift, scale=1.0, alpha=alpha, t=t, color=RED, squash=squash)
        if land <= t < land + 0.9:
            k = (t - land) / 0.9
            shock = np.zeros((H, W), np.float32)
            cv2.ellipse(shock, (int(px), int(py)), (int(50 + 260 * k), int(16 + 70 * k)), 0, 0, 360,
                        1.0, max(2, int(7 * (1 - k) + 2)), cv2.LINE_AA)
            shock = cv2.GaussianBlur(shock, (0, 0), 2.5) * (1 - k) ** 1.5
            frame[:] = fx.screen_add(frame, shock * 1.4, RED, gain=1.0)

    # ------------------------------------------------------------------ chips
    def draw_chips(self, frame, Hm, t: float) -> None:
        b = self.b
        items = (
            ("NO MILITARY DEFENSES", b["chip1"], 232, 0.42),
            ("NO BARBED WIRE", b["chip2"], 540, 0.50),
            ("NO SOLDIERS", b["chip3"], 848, 0.58),
        )
        if t < b["chip1"] - 0.3 or t > b["town"]:
            return
        # project the border once, pick the point nearest each chip x
        path = self.border.path[::4]
        x, y, den = cam.apply_H(Hm, path[:, 0], path[:, 1])
        good = (den > 1e-6) & np.isfinite(x) & np.isfinite(y)
        for label, t_on, cx, frac in items:
            if t < t_on - 0.12:
                continue
            a = smoothstep(t_on - 0.12, t_on + 0.22, t) * (1 - smoothstep(b["town"] - 0.4, b["town"], t))
            if a <= 0.01:
                continue
            cand = np.where(good)[0]
            if not len(cand):
                continue
            k = cand[np.argmin(np.abs(x[cand] - cx))]
            ax, ay = float(x[k]), float(y[k])
            pop = out_back(min(1.0, (t - (t_on - 0.12)) / 0.35))
            cy = ay - 262
            ui.chip(frame, label, (cx, cy), alpha=a, accent=(1.0, 0.40, 0.42), font_size=27)
            ui.leader_line(frame, [(cx, cy + 30), (cx, ay - 22)], alpha=a * 0.5, width=2)

    # ------------------------------------------------------------------ HUD card
    def odo_value(self, t: float) -> tuple[float, float]:
        b = self.b
        u = float(np.clip((t - b["odo_start"]) / max(1e-3, b["odo_end"] - b["odo_start"]), 0, 1))
        v = self.odo_target * (1 - (1 - u) ** 3.2)
        dv = self.odo_target * 3.2 * (1 - u) ** 2.2 / max(1e-3, b["odo_end"] - b["odo_start"])
        return v, dv

    def draw_card(self, frame, t: float, frame_idx: int) -> None:
        b = self.b
        if not (b["card_in"] <= t <= b["card_out"] + 0.45):
            return
        pa = out_back(float(np.clip((t - b["card_in"]) / 0.5, 0, 1)))
        out = smoothstep(b["card_out"], b["card_out"] + 0.45, t)
        alpha = float(np.clip(pa, 0, 1.05)) * (1 - out)
        if alpha <= 0.01:
            return
        cw, ch = 880, 286
        cx = (W - cw) // 2
        cy = 1152 + int((1 - pa) * 52) + int(4 * math.sin(t * 1.4))
        ui.glass_panel(frame, cx, cy, cw, ch, radius=34, fill=0.86, blur=52.0, seed=frame_idx,
                       border_alpha=0.55 * alpha, accent=True)
        bar = np.zeros((H, W), np.float32)
        cv2.rectangle(bar, (cx + 3, cy + 26), (cx + 7, cy + ch - 26), 1.0, -1)
        bar = cv2.GaussianBlur(bar, (0, 0), 1.2) * 0.9 * alpha
        frame[:] = frame * (1 - bar[..., None]) + np.array([0.35, 0.86, 1.0], np.float32) * bar[..., None]

        ui.draw_text(frame, "BORDER LENGTH", "mono", 23, 700, (cx + 52, cy + 52),
                     color=(0.55, 0.90, 1.0), anchor="lm", alpha=0.95 * alpha, spacing=5.0)
        val, dv = self.odo_value(t)
        if t < b["odo_start"]:
            val, dv = 0.0, 0.0
        ui.draw_number(frame, val, (cx + 48, cy + 178), 112, 800, alpha=alpha, color=(1, 1, 1),
                       speed=dv, anchor="lm", glow_color=(0.4, 0.85, 1.0), glow_strength=0.22 * alpha)
        nw = ui.measure(f"{int(round(val)):,}", "en", 112, 800)[0]
        ui.draw_text(frame, "km", "en", 48, 600, (cx + 56 + nw, cy + 182),
                     color=(0.50, 0.88, 1.0), anchor="lm", alpha=0.95 * alpha)
        # progress rail
        rw = 776
        rx, ry = cx + 52, cy + 228
        rail = np.zeros((H, W), np.float32)
        cv2.line(rail, (rx, ry), (rx + rw, ry), 1.0, 4, cv2.LINE_AA)
        rail = cv2.GaussianBlur(rail, (0, 0), 0.8) * 0.20 * alpha
        frame[:] = fx.screen_add(frame, rail, (0.30, 0.55, 0.70), gain=1.0)
        u = float(np.clip((t - b["odo_start"]) / max(1e-3, b["odo_end"] - b["odo_start"]), 0, 1))
        filled = np.zeros((H, W), np.float32)
        cv2.line(filled, (rx, ry), (rx + int(rw * u), ry), 1.0, 4, cv2.LINE_AA)
        filled = cv2.GaussianBlur(filled, (0, 0), 0.9) * alpha
        frame[:] = fx.screen_add(frame, filled, (0.45, 0.90, 1.0), gain=1.6)
        ui.draw_text(frame, "LONGEST LAND BORDER ON EARTH", "mono", 21, 600, (cx + 52, cy + 262),
                     color=(0.66, 0.82, 0.93), anchor="lm", alpha=0.9 * alpha, spacing=2.6)
        # side readout
        ui.draw_text(frame, "24.9%", "en", 42, 800, (cx + cw - 52, cy + 112),
                     color=(1.0, 0.80, 0.32), anchor="rm", alpha=0.95 * alpha)
        ui.draw_text(frame, "OF THE EQUATOR", "mono", 15, 600, (cx + cw - 52, cy + 146),
                     color=(0.85, 0.72, 0.45), anchor="rm", alpha=0.8 * alpha, spacing=2.2)

    # ------------------------------------------------------------------ outro
    def draw_outro(self, frame, t: float, ) -> None:
        b = self.b
        if t < b["outro"]:
            return
        a = smoothstep(b["outro"] + 0.1, b["outro"] + 0.7, t) * (1 - smoothstep(b["fade_out"], b["end"] - 0.1, t))
        if a <= 0.01:
            return
        # dark scrim so the type stays legible over bright ice
        yy = np.arange(H, dtype=np.float32)[:, None]
        band = np.exp(-((yy - 560.0) / 300.0) ** 2) * 0.55 * a
        frame *= (1 - band[..., None])
        # title block
        t1 = smoothstep(b["title"], b["title"] + 0.55, t)
        y0 = 470
        ui.draw_text(frame, "THE", "mono", 22, 600, (W / 2, y0 - 58), color=(0.55, 0.90, 1.0),
                     anchor="mm", alpha=0.9 * t1, spacing=6.0)
        tsize = 84
        tw = ui.measure("INTERNATIONAL", "en", tsize, 800, 1.5)[0]
        if tw > 970:
            tsize = int(tsize * 970 / tw)
        ui.draw_text(frame, "INTERNATIONAL", "en", tsize, 800, (W / 2, y0 + 8), color=(1, 1, 1),
                     anchor="mm", alpha=t1, spacing=1.5,
                     glow_color=(0.30, 0.80, 1.0), glow_strength=0.30 * t1,
                     shadow=0.65 * t1, shadow_radius=18, shadow_offset=(0, 4))
        ui.draw_text(frame, "BOUNDARY", "en", tsize, 800, (W / 2, y0 + 8 + int(tsize * 1.12)),
                     color=(1, 1, 1), anchor="mm", alpha=t1, spacing=1.5,
                     glow_color=(0.30, 0.80, 1.0), glow_strength=0.30 * t1,
                     shadow=0.65 * t1, shadow_radius=18, shadow_offset=(0, 4))
        # rule + trust line
        ta = smoothstep(b["trust"], b["trust"] + 0.5, t)
        rule = np.zeros((H, W), np.float32)
        wpx = int(360 * out_cubic(ta))
        cv2.line(rule, (W // 2 - wpx // 2, y0 + 176), (W // 2 + wpx // 2, y0 + 176), 1.0, 2, cv2.LINE_AA)
        rule = cv2.GaussianBlur(rule, (0, 0), 1.0) * 0.7 * ta
        frame[:] = fx.screen_add(frame, rule, (0.45, 0.92, 1.0), gain=1.2)
        ui.draw_text(frame, "GUARDED ONLY BY MUTUAL TRUST", "mono", 26, 700, (W / 2, y0 + 218),
                     color=(0.70, 0.93, 1.0), anchor="mm", alpha=0.95 * ta, spacing=4.0,
                     shadow=0.6 * ta, shadow_radius=8, shadow_offset=(0, 2))
        # CTA
        ca = smoothstep(b["cta"] - 0.25, b["cta"] + 0.35, t) * a
        if ca > 0.01:
            pop = out_back(float(np.clip((t - b["cta"] + 0.25) / 0.45, 0, 1)))
            ui.cta_pill(frame, W / 2, 1290 + (1 - pop) * 26, ca, t)

    # ------------------------------------------------------------------ subtitles
    def draw_subs(self, frame, t: float) -> None:
        best = None
        for key, cards in self.cards.items():
            for c0, c1, ws in cards:
                if c0 - 0.10 <= t <= c1 + 0.20:
                    if best is None or c0 > best[0]:
                        best = (c0, c1, key, ws)
        if best is None:
            return
        c0, c1, key, ws = best
        self._draw_card_words(frame, t, key, ws, EMPH.get(key, {}), c0, c1)

    def _draw_card_words(self, frame, t, key, ws, emph, c0, c1) -> None:
        size, weight = 60, 800
        texts = [w["w"] for w in ws]
        space = ui.measure(" ", "en", size, weight)[0]
        widths = [ui.measure(x, "en", size, weight)[0] for x in texts]
        total = sum(widths) + space * (len(texts) - 1)
        if total > 980:
            k = 980 / total
            size = max(30, int(size * k))
            widths = [ui.measure(x, "en", size, weight)[0] for x in texts]
            space = ui.measure(" ", "en", size, weight)[0]
            total = sum(widths) + space * (len(texts) - 1)
        x = (W - total) / 2
        y = 1622
        fade_out = 1 - smoothstep(c1 + 0.06, c1 + 0.20, t)
        # shadow pass
        xx = x
        for txt, w in zip(texts, widths):
            ui.draw_text(frame, txt, "en", size, weight, (xx, y), color=WHITE, anchor="lm",
                         alpha=0.0, shadow=0.95 * fade_out, shadow_radius=16, shadow_offset=(0, 3))
            xx += w + space
        xx = x
        for w, wd in zip(ws, widths):
            tok = w["w"]
            norm = "".join(ch for ch in tok.lower() if ch.isalnum())
            col = emph.get(norm, WHITE)
            w_start = w.get("ta", c0)
            # word reveal: absolute start from the line schedule
            pop = 1.0 + 0.10 * (1 - out_cubic(float(np.clip((t - w_start) / 0.16, 0, 1))))
            a = 0.0
            if t >= w_start - 0.02:
                a = 1.0
            a *= fade_out
            if a > 0.01:
                ui.draw_text(frame, tok, "en", size, weight, (xx, y), color=col, anchor="lm",
                             alpha=a, scale=pop, shadow=0.55 * a, shadow_radius=6,
                             shadow_offset=(0, 3))
            xx += wd + space

    # ------------------------------------------------------------------ dispatch
    def render(self, t: float, frame_idx: int = 0) -> np.ndarray:
        b = self.b
        fade_in = smoothstep(-0.25, 0.45, t)
        if t < b["map_in"]:
            frame = self.render_globe(t, frame_idx)
        elif t < b["town"]:
            frame = self.render_map(t, frame_idx)
            # whip blur into the plan-view cut
            if t > b["town"] - 0.14:
                k = (t - (b["town"] - 0.14)) / 0.14
                frame = fx.radial_blur(frame, 0.22 * k * k, 0.5, 0.5)
        elif t < b["outro"]:
            frame = self.town.draw(t, frame_idx).astype(np.float32) / 255.0
            if t < b["town"] + 0.16:
                k = 1.0 - (t - b["town"]) / 0.16
                frame = fx.radial_blur(frame, -0.18 * k * k, 0.5, 0.44)
            self.draw_subs(frame, t)
        else:
            frame = self.render_map(t, frame_idx)
            if t < b["outro"] + 0.16:
                k = 1.0 - (t - b["outro"]) / 0.16
                frame = fx.radial_blur(frame, -0.20 * k * k, 0.5, 0.5)
        if fade_in < 1.0:
            frame = frame * fade_in
        return (np.clip(frame, 0, 1) * 255).astype(np.uint8)[..., ::-1]
