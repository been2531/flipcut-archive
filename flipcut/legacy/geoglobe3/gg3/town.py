"""Schematic 'border town' scene (Stanstead / Derby Line).

A drafting-table plan view: streets, houses, a library and a golf hole sitting on the
US-Canada line. Geometry is baked into layers once; per frame only alpha ramps, the neon
border, the ball and the typography are animated, so the shot stays fast and razor sharp.
"""
from __future__ import annotations

import math
from typing import Tuple

import cv2
import numpy as np

from . import fx, ui

W, H = 1080, 1920

US = (0.26, 0.54, 0.88)
CA = (0.88, 0.26, 0.30)
NEON = (0.55, 0.92, 1.0)
INK = (0.72, 0.88, 1.0)


def bx(y: float) -> float:
    """x of the border line at height y (slightly tilted, like a real survey line)."""
    return 522.0 + (y - 960.0) * 0.045


def comp(frame: np.ndarray, rgb: np.ndarray, a: np.ndarray) -> np.ndarray:
    a3 = a[..., None] if a.ndim == 2 else a
    return frame * (1 - a3) + rgb * a3


def _new_layer():
    return np.zeros((H, W, 3), np.float32), np.zeros((H, W), np.float32)


class Town:
    def __init__(self, beats: dict, us_flag: str, ca_flag: str):
        self.b = beats
        self.us = cv2.imread(us_flag)[..., ::-1].astype(np.float32) / 255.0
        self.ca = cv2.imread(ca_flag)[..., ::-1].astype(np.float32) / 255.0
        self.arc = self._make_arc()
        self.grain = fx.paper_grain((W, H), 0.018)
        self.bg = self._bg()
        self.roads_rgb, self.roads_a = self._roads()
        self.houses_rgb, self.houses_a = self._houses()
        self.green_rgb, self.green_a = self._green()
        self.lib_rgb, self.lib_a = self._library()
        self.vig = fx.vignette_mask(H, W, 0.72, 1.9)[..., None]
        self.ys = (np.arange(H, dtype=np.float32) / H)[:, None]

    # ---------------------------------------------------------------- baked layers
    def _bg(self) -> np.ndarray:
        frame = np.zeros((H, W, 3), np.float32)
        frame[:] = np.array([0.020, 0.040, 0.062], np.float32)
        # drafting grid
        gl = np.zeros((H, W), np.float32)
        for step, a in ((30, 0.030), (150, 0.070)):
            for x in range(0, W, step):
                cv2.line(gl, (x, 0), (x, H), a, 1)
            for y in range(0, H, step):
                cv2.line(gl, (0, y), (W, y), a, 1)
        frame += gl[..., None] * np.array([0.35, 0.85, 1.0], np.float32)
        # territory tint
        left = np.array([[0, 0], [bx(0), 0], [bx(H), H], [0, H]], np.float32)
        right = np.array([[bx(0), 0], [W, 0], [W, H], [bx(H), H]], np.float32)
        tintm = np.zeros((H, W), np.float32)
        for poly, col in ((left, US), (right, CA)):
            m = np.zeros((H, W), np.float32)
            cv2.fillPoly(m, [np.round(poly).astype(np.int32)], 1.0)
            m = cv2.GaussianBlur(m, (0, 0), 3.0) * 0.11
            frame = comp(frame, np.asarray(col, np.float32).reshape(1, 1, 3), m)
            tintm = np.maximum(tintm, m)
        # paper tooth
        frame += self.grain[..., None] * 0.5
        return frame

    def _roads(self):
        rgb, a = _new_layer()
        streets = [
            ((0, 470), (W, 442)), ((0, 790), (W, 762)), ((0, 1110), (W, 1082)),
            ((0, 1430), (W, 1402)), ((0, 1720), (W, 1692)),
            ((168, 300), (150, H)), ((352, 380), (335, H)), ((700, 300), (690, H)),
            ((905, 380), (895, H)),
        ]
        for i, (p0, p1) in enumerate(streets):
            width = 42 if i < 5 else 38
            m = np.zeros((H, W), np.uint8)
            cv2.line(m, p0, p1, 255, width, cv2.LINE_AA)
            mk = m.astype(np.float32) / 255.0
            rgb = comp(rgb, np.array([0.085, 0.110, 0.145], np.float32).reshape(1, 1, 3), mk)
            a = np.maximum(a, mk)
            edge = np.zeros((H, W), np.uint8)
            cv2.line(edge, p0, p1, 255, width, cv2.LINE_AA)
            er = cv2.erode(edge, np.ones((5, 5), np.uint8))
            ring = np.clip(edge.astype(np.float32) - er.astype(np.float32), 0, 255) / 255.0
            ring = cv2.GaussianBlur(ring, (0, 0), 0.7)
            rgb = comp(rgb, np.full((H, W, 3), 1.0, np.float32) * np.array([0.30, 0.48, 0.62], np.float32),
                       ring * np.clip(mk, 0, 1) * 0.55)
            # centre dashes
            d = np.zeros((H, W), np.uint8)
            L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
            n = max(2, int(L / 46))
            for k in range(n):
                u0, u1 = k / n, (k + 0.55) / n
                q0 = (p0[0] + (p1[0] - p0[0]) * u0, p0[1] + (p1[1] - p0[1]) * u0)
                q1 = (p0[0] + (p1[0] - p0[0]) * u1, p0[1] + (p1[1] - p0[1]) * u1)
                cv2.line(d, (int(q0[0]), int(q0[1])), (int(q1[0]), int(q1[1])), 255, 3, cv2.LINE_AA)
            dm = cv2.GaussianBlur(d.astype(np.float32) / 255.0, (0, 0), 0.7) * 0.22
            rgb = comp(rgb, np.full((H, W, 3), 1.0, np.float32) * np.array([0.95, 0.85, 0.55], np.float32), dm * mk)
        return rgb, a

    def _houses(self):
        self.shadow = np.zeros((H, W), np.float32)
        rgb, a = _new_layer()
        rng = np.random.default_rng(7)
        ys = [500, 530, 560, 820, 850, 880, 1140, 1170, 1200, 1460, 1490, 1520, 1750]
        for gy in ys:
            for gx in (60, 110, 205, 255, 395, 445, 760, 810, 940, 990):
                if 424 < gx < 620 and 820 < gy < 960:
                    continue
                if rng.random() < 0.42:
                    continue
                hx = gx + int(rng.integers(-6, 8))
                hy = gy
                hw = int(rng.integers(46, 68))
                hh = int(rng.integers(22, 32))
                us_side = hx < bx(hy)
                base = np.array([0.30, 0.40, 0.52] if us_side else [0.50, 0.36, 0.38], np.float32)
                base = base * float(rng.uniform(0.75, 1.05))
                m = np.zeros((H, W), np.float32)
                cv2.rectangle(m, (hx, hy), (hx + hw, hy + hh), 1.0, -1)
                sh = np.zeros((H, W), np.float32)
                cv2.rectangle(sh, (hx + 5, hy + 7), (hx + hw + 5, hy + hh + 7), 1.0, -1)
                sh = cv2.GaussianBlur(sh, (0, 0), 5.0) * 0.60
                self.shadow = np.maximum(getattr(self, "shadow", np.zeros((H, W), np.float32)), sh)
                rgb = comp(rgb, (base * 0.95).reshape(1, 1, 3), m)
                top = np.zeros((H, W), np.float32)
                cv2.rectangle(top, (hx + 2, hy + 2), (hx + hw - 2, hy + 6), 1.0, -1)
                top = cv2.GaussianBlur(top, (0, 0), 1.2)
                rgb = comp(rgb, (base * 1.25).reshape(1, 1, 3), top * 0.8)
                o = np.zeros((H, W), np.float32)
                cv2.rectangle(o, (hx, hy), (hx + hw, hy + hh), 1.0, 1, cv2.LINE_AA)
                o = cv2.GaussianBlur(o, (0, 0), 0.6)
                rgb = comp(rgb, np.asarray(INK, np.float32).reshape(1, 1, 3) * 0.75, o * 0.5)
                a = np.maximum(a, np.clip(cv2.GaussianBlur(m, (0, 0), 0.9) + top * 0.6 + o * 0.6, 0, 1))
        return rgb, a

    def _green(self):
        rgb, a = _new_layer()
        m = np.zeros((H, W), np.float32)
        cv2.ellipse(m, (566, 282), (306, 168), -4, 0, 360, 1.0, -1)
        m = cv2.GaussianBlur(m, (0, 0), 16)
        m = np.clip(m * 1.5, 0, 1)
        base = np.array([0.105, 0.270, 0.205], np.float32)
        # mowing stripes
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        stripe = 0.94 + 0.08 * np.sin((xx * 0.05 + yy * 0.017))
        rgb = comp(rgb, base.reshape(1, 1, 3) * stripe[..., None], m)
        c = np.zeros((H, W), np.float32)
        for rr in (0.42, 0.66, 0.90):
            cv2.ellipse(c, (566, 268), (int(330 * rr), int(196 * rr)), -4, 0, 360, 1.0, 1, cv2.LINE_AA)
        c = cv2.GaussianBlur(c, (0, 0), 0.9) * 0.30 * m
        rgb = comp(rgb, np.array([0.36, 0.88, 0.66], np.float32).reshape(1, 1, 3), c)
        # fairway band from the tee to the green
        fw = np.zeros((H, W), np.float32)
        cv2.line(fw, (712, 372), (318, 286), 1.0, 120, cv2.LINE_AA)
        fw = cv2.GaussianBlur(fw, (0, 0), 40)
        fw = np.clip(fw * 1.6, 0, 1) * m
        rgb = comp(rgb, (base * 1.45).reshape(1, 1, 3), fw)
        # putting green
        pg = np.zeros((H, W), np.float32)
        cv2.ellipse(pg, (318, 290), (86, 58), -6, 0, 360, 1.0, -1)
        pg = cv2.GaussianBlur(pg, (0, 0), 8) * m
        rgb = comp(rgb, (base * 1.45 + 0.02).reshape(1, 1, 3), pg)
        # bunkers
        for (bx_, by_, rx, ry, ang) in ((250, 350, 46, 22, -12), (392, 232, 40, 18, 8)):
            bm = np.zeros((H, W), np.float32)
            cv2.ellipse(bm, (bx_, by_), (rx, ry), ang, 0, 360, 1.0, -1)
            bm = cv2.GaussianBlur(bm, (0, 0), 4) * m
            rgb = comp(rgb, np.array([0.72, 0.66, 0.48], np.float32).reshape(1, 1, 3), bm)
        a = np.maximum(a, m)
        return rgb, a

    def _library(self):
        rgb, a = _new_layer()
        y0, y1 = 838, 946
        xl, xr = 424, 616
        xt, xbk = bx(y0), bx(y1)
        for poly, col in ((np.array([[xl, y0], [xt, y0], [xbk, y1], [xl, y1]], np.float32), US),
                          (np.array([[xt, y0], [xr, y0], [xr, y1], [xbk, y1]], np.float32), CA)):
            m = np.zeros((H, W), np.float32)
            cv2.fillPoly(m, [np.round(poly).astype(np.int32)], 1.0)
            rgb = comp(rgb, (np.asarray(col, np.float32) * 0.60 + 0.06).reshape(1, 1, 3), m)
            a = np.maximum(a, m)
        o = np.zeros((H, W), np.float32)
        pts = np.array([[xl, y0], [xr, y0], [xr, y1], [xl, y1]], np.int32)
        cv2.polylines(o, [pts], True, 1.0, 3, cv2.LINE_AA)
        o = cv2.GaussianBlur(o, (0, 0), 0.7)
        rgb = comp(rgb, np.array([1.0, 0.99, 0.95], np.float32).reshape(1, 1, 3), o * 0.95)
        a = np.maximum(a, o * 0.95)
        # windows
        for wy in (862, 908):
            for wx in (446, 476, 506, 546, 576):
                cv2.rectangle(rgb, (wx, wy), (wx + 18, wy + 16),
                              (0.78, 0.92, 1.0) if (wx + 9) < bx(wy) else (1.0, 0.86, 0.88), -1)
                cv2.rectangle(a, (wx, wy), (wx + 18, wy + 16), 1.0, -1)
        return rgb, a

    def _make_arc(self):
        p0 = np.array([712.0, 372.0])     # tee, Canada
        p1 = np.array([318.0, 286.0])     # hole, USA
        c = np.array([520.0, 108.0])
        pts = []
        for i in range(61):
            u = i / 60
            pts.append((1 - u) ** 2 * p0 + 2 * (1 - u) * u * c + u ** 2 * p1)
        return np.asarray(pts, np.float32)

    def _ball_pos(self, u: float) -> Tuple[float, float]:
        u = float(np.clip(u, 0, 1))
        i = int(round(u * (len(self.arc) - 1)))
        return float(self.arc[i, 0]), float(self.arc[i, 1])

    # ---------------------------------------------------------------- animation
    def _border(self, frame: np.ndarray, p: float, glow: float = 1.0) -> None:
        if p <= 0.001:
            return
        y1 = int(60 + (H - 120) * p)
        line = np.zeros((H, W), np.float32)
        cv2.line(line, (int(bx(60)), 60), (int(bx(y1)), y1), 1.0, 3, cv2.LINE_AA)
        line = cv2.GaussianBlur(line, (0, 0), 0.7)
        gl = fx.glow(line, radii=(4, 9, 18, 36, 64), weights=(1.0, 0.8, 0.55, 0.35, 0.2))
        frame[:] = 1.0 - (1.0 - frame) * (1.0 - np.clip(gl[..., None] * 1.55 * glow *
                                                       np.asarray(NEON, np.float32), 0, 1))
        frame[:] = 1.0 - (1.0 - frame) * (1.0 - np.clip(line[..., None] * 1.2, 0, 1))
        t = np.zeros((H, W), np.float32)
        for y in range(140, max(160, y1), 300):
            x = bx(y)
            cv2.line(t, (int(x - 11), y - 4), (int(x + 11), y + 4), 1.0, 1, cv2.LINE_AA)
        t = cv2.GaussianBlur(t, (0, 0), 0.7) * 0.32
        frame[:] = 1.0 - (1.0 - frame) * (1.0 - np.clip(t[..., None] * np.asarray(NEON, np.float32), 0, 1))

    def draw(self, t: float, frame_idx: int = 0) -> np.ndarray:
        b = self.b
        p = t - b["town"]
        frame = self.bg.copy()

        # streets wipe in from the top
        rp = float(np.clip((p - 0.10) / 1.05, 0, 1))
        wipe = np.clip((rp * 1.35 - self.ys) * 8.0, 0, 1)
        frame = comp(frame, self.roads_rgb, self.roads_a * wipe * np.clip(p * 6, 0, 1))

        hp = float(np.clip((p - 0.45) / 1.0, 0, 1))
        hwipe = np.clip((hp * 1.4 - self.ys) * 7.0, 0, 1)
        frame *= (1 - (self.shadow * hwipe)[..., None] * 0.55)
        frame = comp(frame, self.houses_rgb, self.houses_a * hwipe)

        self._border(frame, float(np.clip((p - 0.28) / 0.85, 0, 1)))

        # library
        if b["library"] - 0.5 <= t < b["outro"]:
            la = float(np.clip((t - (b["library"] - 0.5)) / 0.45, 0, 1))
            frame = comp(frame, self.lib_rgb, self.lib_a * la)
            # book glyph
            cx, cy = 520, 892
            ba = float(np.clip((t - b["library"]) / 0.35, 0, 1))
            if ba > 0.02:
                col = (1.0 * ba, 1.0 * ba, 1.0 * ba)
                cv2.line(frame, (cx - 14, cy - 10), (cx - 14, cy + 10), col, 2, cv2.LINE_AA)
                cv2.line(frame, (cx + 14, cy - 10), (cx + 14, cy + 10), col, 2, cv2.LINE_AA)
                cv2.line(frame, (cx - 14, cy - 10), (cx + 14, cy - 10), col, 2, cv2.LINE_AA)
                cv2.line(frame, (cx - 14, cy + 10), (cx + 14, cy + 10), col, 2, cv2.LINE_AA)
                cv2.line(frame, (cx, cy - 10), (cx, cy + 10), col, 1, cv2.LINE_AA)
                # pulse ring around the building
                k = float(np.clip((t - b["library"]) / 1.4, 0, 1))
                ring = np.zeros((H, W), np.float32)
                for j in range(2):
                    kk = (k + j * 0.5) % 1.0
                    cv2.rectangle(ring, (int(424 - 26 * kk), int(838 - 20 * kk)),
                                  (int(616 + 26 * kk), int(946 + 20 * kk)), 1.0, 2, cv2.LINE_AA)
                ring = cv2.GaussianBlur(ring, (0, 0), 1.6) * (1 - k) * 0.55
                frame[:] = 1.0 - (1.0 - frame) * (1.0 - np.clip(ring[..., None] * np.array([1.0, 0.92, 0.6], np.float32), 0, 1))
                _leader(frame, [(624, 858), (706, 806), (836, 806)], ba * 0.85)
                _label(frame, "HASKELL LIBRARY", (708, 768), ba, size=24, color=(1, 1, 1))
                _label(frame, "ONE ROOM, TWO COUNTRIES", (708, 742), ba * 0.8, size=16,
                       color=NEON, tracking=2.2)

        # golf green + hole + ball
        ga = float(np.clip((t - (b["golf"] - 0.35)) / 0.45, 0, 1))
        if b["golf"] - 0.4 <= t < b["outro"]:
            frame = comp(frame, self.green_rgb, self.green_a * ga)
            hx, hy = 318, 286
            cv2.circle(frame, (hx, hy), 11, (0.02, 0.04, 0.02), -1, cv2.LINE_AA)
            cv2.circle(frame, (hx, hy), 12, (1 * ga, 1 * ga, 1 * ga), 1, cv2.LINE_AA)
            cv2.line(frame, (hx, hy), (hx, hy - 94), (ga, ga, ga), 3, cv2.LINE_AA)
            tri = np.array([[hx, hy - 94], [hx + 52, hy - 78], [hx, hy - 60]], np.int32)
            cv2.fillPoly(frame, [tri], (0.95 * ga, 0.25 * ga, 0.30 * ga))
            _label(frame, "9", (hx + 6, hy - 116), ga, size=21, color=(1, 1, 1), anchor="mm")
            cv2.circle(frame, (712, 372), 8, (0.95 * ga, 0.95 * ga, 0.95 * ga), 2, cv2.LINE_AA)
            _leader(frame, [(720, 380), (770, 420), (800, 420)], ga * 0.6)
            _label(frame, "TEE IN CANADA", (806, 420), ga * 0.8, size=15, color=NEON, tracking=2.2)
            _label(frame, "HOLE 9", (196, 236), ga * 0.9, size=19, color=(0.85, 1.0, 0.9), anchor="mm")

            if t >= b["ball"] - 0.30:
                arc_a = float(np.clip((t - (b["ball"] - 0.30)) / 0.3, 0, 1))
                dash = np.zeros((H, W), np.float32)
                for i in range(0, len(self.arc) - 2, 3):
                    cv2.line(dash, (int(self.arc[i, 0]), int(self.arc[i, 1])),
                             (int(self.arc[i + 1, 0]), int(self.arc[i + 1, 1])), 1.0, 2, cv2.LINE_AA)
                dash = cv2.GaussianBlur(dash, (0, 0), 0.7) * 0.50 * arc_a
                frame[:] = 1.0 - (1.0 - frame) * (1.0 - np.clip(dash[..., None], 0, 1))
                u = float(np.clip((t - b["ball"]) / max(0.35, b["lands"] - b["ball"]), 0, 1))
                ease = 1 - (1 - u) ** 1.6
                if t >= b["ball"]:
                    for k in range(5):
                        uu = max(0.0, ease - k * 0.030)
                        bxp, byp = self._ball_pos(uu)
                        v = 0.65 * (1 - k / 5.0)
                        cv2.circle(frame, (int(bxp), int(byp)), max(1, 7 - k), (v, v, v), -1, cv2.LINE_AA)
                    if u < 1.0:
                        bxp, byp = self._ball_pos(ease)
                        cv2.circle(frame, (int(bxp), int(byp)), 9, (1, 1, 1), -1, cv2.LINE_AA)
                        cv2.circle(frame, (int(bxp), int(byp)), 12, (0.25, 0.45, 0.55), 1, cv2.LINE_AA)
                if t >= b["lands"]:
                    la2 = float(np.clip((t - b["lands"]) / 0.35, 0, 1))
                    k = float(np.clip((t - b["lands"]) / 1.1, 0, 1))
                    ring = np.zeros((H, W), np.float32)
                    cv2.circle(ring, (hx, hy), int(24 + 120 * k), 1.0, max(2, int(6 * (1 - k) + 2)), cv2.LINE_AA)
                    ring = cv2.GaussianBlur(ring, (0, 0), 2.5) * (1 - k) ** 1.4 * la2
                    frame[:] = 1.0 - (1.0 - frame) * (1.0 - np.clip(ring[..., None] * np.array([1.0, 0.95, 0.6], np.float32), 0, 1))
                    _leader(frame, [(hx - 14, hy + 26), (236, 224), (272, 224)], la2 * 0.85,
                            color=(1.0, 0.85, 0.4))
                    _label(frame, "BALL IN THE USA", (276, 230), la2, size=22, color=(1.0, 0.88, 0.45))
                    _label(frame, "A GOLF COURSE IN TWO COUNTRIES", (64, 200), la2 * 0.8, size=14,
                           color=(1.0, 0.92, 0.7), tracking=1.8)

        # header + territory labels + flag chips
        ha = float(np.clip((p - 0.30) / 0.5, 0, 1))
        _label(frame, "SITE PLAN  ·  STANSTEAD / DERBY LINE", (64, 96), ha, size=19,
               color=(0.65, 0.85, 1.0), tracking=3.0)
        _label(frame, "US–CANADA BOUNDARY", (64, 126), ha * 0.8, size=15, color=NEON, tracking=2.6)
        _label(frame, "UNITED STATES", (86, 1774), ha * 0.9, size=20, color=(0.72, 0.85, 1.0))
        _label(frame, "CANADA", (1000, 1774), ha * 0.9, size=20, color=(1.0, 0.80, 0.80), anchor="rm")
        _label(frame, "45TH PARALLEL", (int(bx(690)) + 26, 690), ha * 0.55, size=15, color=NEON,
               tracking=2.4)
        _label(frame, "MAIN ST", (58, 1412), ha * 0.55, size=14, color=(0.60, 0.78, 0.92), tracking=2.0)
        _label(frame, "DERBY LINE RD", (948, 1092), ha * 0.55, size=14, color=(0.60, 0.78, 0.92),
               anchor="rm", tracking=2.0)
        if ha > 0.5:
            for img, (fx_, fy_) in ((self.us, (74, 1600)), (self.ca, (830, 1600))):
                th, tw = img.shape[:2]
                sw = 148
                sh = max(1, int(th * sw / tw))
                small = cv2.resize(img, (sw, sh), interpolation=cv2.INTER_AREA)
                mm = np.clip(0.95 * (ha - 0.5) * 2, 0, 1)
                x0, y0 = int(fx_), int(fy_)
                frame[y0:y0 + sh, x0:x0 + sw] = comp(frame[y0:y0 + sh, x0:x0 + sw], small[:sh, :sw],
                                                     np.full((sh, sw), mm, np.float32))
                cv2.rectangle(frame, (x0, y0), (x0 + sw, y0 + sh), (mm, mm, mm), 2, cv2.LINE_AA)
        _label(frame, "0        100        200 m", (64, 1898), ha * 0.65, size=13, color=NEON, tracking=1.4)

        # camera push toward the library/golf block
        push = 1.0 + 0.09 * ease01((t - b["library"]) / max(1.0, b["outro"] - b["library"]))
        cx, cy = 520.0, 620.0
        M = np.array([[push, 0, cx * (1 - push)], [0, push, cy * (1 - push)]], np.float32)
        frame = cv2.warpAffine(frame, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

        frame = fx.bloom(frame, 0.70, 0.20, 24.0)
        frame = frame * self.vig + np.array([0.004, 0.008, 0.014], np.float32) * (1 - self.vig)
        frame = fx.add_grain(frame, 0.015, seed=frame_idx * 7 + 11)
        return (np.clip(frame, 0, 1) * 255).astype(np.uint8)


def ease01(x: float) -> float:
    x = float(np.clip(x, 0, 1))
    return x * x * (3 - 2 * x)


def _label(frame, text, xy, alpha, size=21, color=INK, anchor="lm", tracking=3.0):
    if alpha <= 0.01:
        return
    ui.draw_text(frame, text, "mono", size, 700, xy, color=color, anchor=anchor,
                 alpha=alpha, spacing=tracking, shadow=0.65 * alpha, shadow_radius=6,
                 shadow_offset=(0, 2))


def _leader(frame, pts, alpha, color=NEON):
    if alpha <= 0.01:
        return
    m = np.zeros(frame.shape[:2], np.float32)
    cv2.polylines(m, [np.round(np.asarray(pts, np.float32)).astype(np.int32)], False, 1.0, 2, cv2.LINE_AA)
    cv2.circle(m, (int(pts[0][0]), int(pts[0][1])), 5, 1.0, -1, cv2.LINE_AA)
    m = cv2.GaussianBlur(m, (0, 0), 0.7) * alpha
    frame[:] = frame * (1 - m[..., None]) + np.asarray(color, np.float32).reshape(1, 1, 3) * m[..., None]
