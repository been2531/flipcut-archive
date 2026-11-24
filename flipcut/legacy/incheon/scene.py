"""incheon/scene.py
The 12-scene storyboard: camera, territory, and one or two elements per beat.

Timeline (58.0 s total)
  S1  0.00- 6.60  dive on a grey peninsula, only the North lit crimson
  S2  6.60-11.20  38th parallel, factions, JUNE 25 1950
  S3 11.20-15.60  the red front runs south
  S4 15.60-20.60  MacArthur medallion, 75,000 troops
  S5 20.60-26.00  Pusan perimeter, neon barrier
  S6 26.00-31.40  261 ships in the Yellow Sea
  S7 31.40-35.80  hard cut: Wolmido
  S8 35.80-40.20  32 ft tides
  S9 40.20-45.20  shockwave + pincer arrow into Incheon
  S10 45.20-49.20 the front is thrown back north
  S11 49.20-53.60 Seoul falls: 9/15 -> 9/28
  S12 53.60-58.00 pull out to space, title card
"""
from __future__ import annotations

import json
import math
import os

import cv2
import numpy as np

import art
import frame as F
import typo
from frame import H, W, GOLD, CRIMSON, CRIMSON as RED

HERE = os.path.dirname(os.path.abspath(__file__))

SEOUL = (126.978, 37.566)
INCHEON = (126.705, 37.456)
WOLMIDO = (126.607, 37.483)
PUSAN = (129.075, 35.180)

# Pusan perimeter, west to east along the Nakdong
PERIM = [(128.44, 35.10), (128.52, 35.22), (128.60, 35.38), (128.72, 35.52),
         (128.86, 35.66), (129.02, 35.78), (129.18, 35.90), (129.32, 35.98), (129.42, 36.08)]


def minjerk(u):
    u = min(1.0, max(0.0, u))
    return u * u * u * (u * (u * 6 - 15) + 10)


def cam_at(keys, t):
    """keys: [(t, lon, lat, view_km)] -> (lon, lat, view) by minimum-jerk."""
    if t <= keys[0][0]:
        return keys[0][1:]
    for i in range(len(keys) - 1):
        t0, lo0, la0, v0 = keys[i]
        t1, lo1, la1, v1 = keys[i + 1]
        if t0 <= t <= t1:
            u = minjerk((t - t0) / max(1e-6, t1 - t0))
            return (lo0 + (lo1 - lo0) * u, la0 + (la1 - la0) * u, v0 + (v1 - v0) * u)
    return keys[-1][1:]


def front_lat(lon, k):
    """Front line latitude as a function of longitude.

    k = 0 38th parallel, k = 1 Pusan perimeter. Beyond the perimeter's east end
    the line stays on the coast.
    """
    xs = [p[0] for p in PERIM]
    ys = [p[1] for p in PERIM]
    if lon <= xs[0]:
        pl = ys[0]
    elif lon >= xs[-1]:
        pl = ys[-1]
    else:
        pl = float(np.interp(lon, xs, ys))
    d = 38.0 - pl
    return 38.0 - d * k


def front_curve(t, k, lon0=126.0, lon1=129.5, n=42, wobble=0.0):
    lons = np.linspace(lon0, lon1, n)
    lats = np.array([front_lat(x, k) for x in lons])
    if wobble:
        lats += wobble * np.sin(np.linspace(0, 5.4, n))
    return lons, lats


class Ctx:
    def __init__(self, frame, shot, land, nk, sk):
        self.frame = frame
        self.shot = shot
        self.land = land
        self.nk = nk
        self.sk = sk
        self.text_boxes: list = []
        self.prop_boxes: list = []

    def proj(self, lon, lat):
        return self.shot.project(lon, lat)

    def add_prop(self, bb):
        if bb:
            self.prop_boxes.append((max(0, int(bb[0])), max(0, int(bb[1])),
                                    min(W, int(bb[2])), min(H, int(bb[3]))))

    def add_props(self, boxes):
        """Union of several element boxes into one prop (e.g. both pincer arms)."""
        boxes = [b for b in boxes if b]
        if not boxes:
            return
        self.add_prop((min(b[0] for b in boxes), min(b[1] for b in boxes),
                       max(b[2] for b in boxes), max(b[3] for b in boxes)))


# ------------------------------------------------------------------ primitives
def dashed(ctx: Ctx, lons, lats, color=(255, 255, 255), width=4, dash=26, gap=18,
           alpha=1.0, glow=0.0, phase=0.0):
    pts = [ctx.proj(lo, la) for lo, la in zip(lons, lats)]
    acc = 0.0
    for i in range(len(pts) - 1):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        seg = math.hypot(x1 - x0, y1 - y0)
        if seg < 1e-3:
            continue
        steps = max(1, int(seg / 4))
        for s in range(steps):
            d = acc + seg * s / steps + phase
            if (d % (dash + gap)) < dash:
                xa = x0 + (x1 - x0) * s / steps
                ya = y0 + (y1 - y0) * s / steps
                xb = x0 + (x1 - x0) * (s + 1) / steps
                yb = y0 + (y1 - y0) * (s + 1) / steps
                cv2.line(ctx.frame, (int(xa), int(ya)), (int(xb), int(yb)), color, width, cv2.LINE_AA)
        acc += seg
    if glow > 0:
        pass


def land_clip(ctx: Ctx, mask: np.ndarray, grow: float = 1.5):
    """Keeps a drawn line on the peninsula instead of running out to sea."""
    m = np.clip(ctx.land * 2.0, 0, 1)
    if grow > 0:
        k = int(max(1, round(grow * 2)) * 2 + 1)
        m = cv2.dilate(m, np.ones((k, k), np.uint8))
    return m


def glow_line(ctx: Ctx, pts, color, width, alpha, blur=9, core=False, clip=True):
    lay = np.zeros((H, W), np.float32)
    p = np.array([(int(x), int(y)) for x, y in pts], np.int32)
    if len(p) < 2:
        return
    cv2.polylines(lay, [p], False, 1.0, int(width * 2.6), cv2.LINE_AA)
    lay = cv2.GaussianBlur(lay, (0, 0), blur)
    if clip:
        lay = lay * land_clip(ctx, lay)
    mask = np.clip(lay * alpha, 0, 1)
    ctx.frame[:] = np.clip(ctx.frame.astype(np.float32) + np.asarray(color, np.float32) * mask[..., None] * 0.55, 0, 255).astype(np.uint8)
    if core:
        cv2.polylines(ctx.frame, [p], False, color, int(width), cv2.LINE_AA)


def territory(ctx: Ctx, k, amount, t, north=46.0):
    """Crimson territory north of the front, clipped to Korean land."""
    lons, lats = front_curve(t, k, 116.0, 138.0, 80)
    top = [(lo, north) for lo in (138.0, 116.0)]
    poly = [(ctx.proj(lo, la)) for lo, la in zip(lons, lats)] + [(ctx.proj(lo, la)) for lo, la in top]
    m = np.zeros((H, W), np.uint8)
    cv2.fillPoly(m, [np.round(np.array(poly)).astype(np.int32)], 255, cv2.LINE_AA)
    mask = cv2.GaussianBlur(m.astype(np.float32) / 255.0, (0, 0), 3.0) * ctx.land
    ctx.frame[:] = F.apply_crimson(ctx.frame, mask, amount)
    return lons, lats


# --------------------------------------------------------------------- scenes
def scene1(ctx: Ctx, tl: float, dur: float, t: float):
    # grey peninsula, only the North lit
    ctx.frame[:] = F.apply_gray(ctx.frame, ctx.land, 1.0)
    ctx.frame[:] = F.apply_crimson(ctx.frame, ctx.nk, 0.92 * min(1.0, (tl + 0.6) / 1.4))
    a0 = min(1.0, max(0.0, (tl - 0.5) / 1.2))
    typo.text(ctx.frame, "KOREA", (84, 236), 30, typo.STEEL, anchor="lm", stroke=4,
              alpha=0.85 * a0, spacing=9, box=ctx.text_boxes)
    typo.text(ctx.frame, "1950", (84, 300), 54, typo.WHITE, anchor="lm", stroke=5,
              alpha=0.95 * a0, spacing=6, box=ctx.text_boxes)
    typo.rule(ctx.frame, 84, 300, 348, typo.GOLD, 0.7 * a0, 3)


def scene2(ctx: Ctx, tl: float, dur: float, t: float):
    a = min(1.0, tl / 0.7)
    ctx.frame[:] = F.apply_crimson(ctx.frame, ctx.nk, 0.82 * a)
    ctx.frame[:] = F.apply_cool_steel(ctx.frame, ctx.sk, 0.26 * a)
    lons = np.linspace(125.9, 129.45, 40)
    lats = np.full_like(lons, 38.0)
    pts = [ctx.proj(lo, 38.0) for lo in lons]
    glow_line(ctx, pts, (255, 245, 220), 3, 0.35 * a, blur=7)
    dashed(ctx, lons, lats, color=(255, 246, 214), width=4, dash=20, gap=14, alpha=1.0, phase=t * 26)

    x, y = ctx.proj(126.95, 39.62)
    typo.text(ctx.frame, "NORTH KOREA", (x, y), 32, (255, 232, 232), anchor="mm", stroke=4,
              alpha=0.95 * a, spacing=5, box=ctx.text_boxes)
    x, y = ctx.proj(127.95, 36.55)
    typo.text(ctx.frame, "SOUTH KOREA", (x, y), 32, (228, 240, 250), anchor="mm", stroke=4,
              alpha=0.95 * a, spacing=5, box=ctx.text_boxes)
    x, y = ctx.proj(129.62, 38.0)
    x = min(x, 1044)
    typo.text(ctx.frame, "38TH PARALLEL", (x, y - 26), 26, typo.GOLD, anchor="rm", stroke=4,
              alpha=0.92 * a, spacing=4, box=ctx.text_boxes)

    # date banner
    a2 = min(1.0, max(0, (tl - 0.6) / 0.6))
    typo.text(ctx.frame, "JUNE 25, 1950", (W / 2, 300), 78, typo.WHITE, anchor="mm", stroke=5,
              alpha=a2, box=ctx.text_boxes)
    typo.rule(ctx.frame, W / 2 - 150, W / 2 + 150, 356, typo.GOLD, 0.75 * a2, 3)


def scene3(ctx: Ctx, tl: float, dur: float, t: float):
    k = minjerk(min(1.0, tl / (dur * 0.72)))
    lons, lats = territory(ctx, k, 0.55, t)
    pts = [ctx.proj(lo, la) for lo, la in zip(lons, lats)]
    glow_line(ctx, pts, (255, 88, 88), 3, 0.65, blur=12)
    a = min(1.0, tl / 0.5)
    typo.text(ctx.frame, "AUGUST 1950", (86, 236), 30, typo.STEEL, anchor="lm", stroke=4,
              alpha=0.85 * a, spacing=6, box=ctx.text_boxes)


def scene4(ctx: Ctx, tl: float, dur: float, t: float):
    a = min(1.0, tl / 0.6)
    ctx.frame[:] = F.apply_crimson(ctx.frame, ctx.nk, 0.5 * a)
    bx = art.medallion(ctx.frame, W / 2, 690, 158, alpha=a)
    if bx:
        ctx.add_prop(bx)
    typo.text(ctx.frame, "GENERAL MacARTHUR", (W / 2, 902), 30, typo.WHITE, anchor="mm", stroke=4,
              alpha=0.95 * a, spacing=3, box=ctx.text_boxes)
    a2 = min(1.0, max(0, (tl - 0.5) / 0.6))
    typo.text(ctx.frame, "75,000", (W / 2, 1092), 150, typo.GOLD, anchor="mm", stroke=6,
              alpha=a2, box=ctx.text_boxes)
    typo.text(ctx.frame, "TROOPS", (W / 2, 1208), 46, typo.WHITE, anchor="mm", stroke=5,
              alpha=a2, spacing=8, box=ctx.text_boxes)


def scene5(ctx: Ctx, tl: float, dur: float, t: float):
    a = min(1.0, tl / 0.5)
    ctx.frame[:] = F.apply_crimson(ctx.frame, ctx.land, 0.26 * a)
    lons = [p[0] for p in PERIM]
    lats = [p[1] for p in PERIM]
    pts = [ctx.proj(lo, la) for lo, la in zip(lons, lats)]
    # neon barrier: bright cyan core with a wide glow, traced on progressively
    prog = min(1.0, tl / (dur * 0.45))
    n = max(2, int(len(pts) * prog))
    seg = pts[:n]
    lay = np.zeros((H, W), np.float32)
    p = np.array([(int(x), int(y)) for x, y in seg], np.int32)
    cv2.polylines(lay, [p], False, 1.0, 42, cv2.LINE_AA)
    lay2 = cv2.GaussianBlur(lay, (0, 0), 20)
    ctx.frame[:] = np.clip(ctx.frame.astype(np.float32) +
                           np.array([80, 220, 245], np.float32) * (lay2 * 0.62)[..., None], 0, 255).astype(np.uint8)
    cv2.polylines(ctx.frame, [p], False, (150, 236, 255), 20, cv2.LINE_AA)
    cv2.polylines(ctx.frame, [p], False, (248, 254, 255), 9, cv2.LINE_AA)
    typo.text(ctx.frame, "PUSAN PERIMETER", (W / 2, 1236), 44, typo.WHITE, anchor="mm", stroke=5,
              alpha=0.95 * a, spacing=3, box=ctx.text_boxes)
    typo.text(ctx.frame, "THE LAST PORT", (W / 2, 1298), 26, (170, 235, 250), anchor="mm", stroke=4,
              alpha=0.9 * a, spacing=6, box=ctx.text_boxes)


def scene6(ctx: Ctx, tl: float, dur: float, t: float):
    a = min(1.0, tl / 0.5)
    ctx.frame[:] = F.apply_crimson(ctx.frame, ctx.land, 0.08 * a)
    # two ships steaming east toward Incheon
    for i, (l0, la0, sc, ang) in enumerate([(126.32, 37.66, 0.32, -12.0),
                                           (126.41, 37.45, 0.22, -6.0)]):
        u = minjerk(min(1.0, (tl - 0.1 * i) / dur))
        lo = l0 + u * 0.17
        px, py = ctx.proj(lo, la0 + u * 0.01)
        bx = art.warship(ctx.frame, px, py, angle_deg=ang, scale=sc, alpha=a,
                         wake=1.0, t=t)
        if bx:
            ctx.add_prop(bx)
    a2 = min(1.0, max(0, (tl - 0.4) / 0.7))
    typo.text(ctx.frame, "261", (W / 2, 250), 190, typo.GOLD, anchor="mm", stroke=7, alpha=a2,
              box=ctx.text_boxes)
    typo.text(ctx.frame, "SHIPS", (W / 2, 380), 62, typo.WHITE, anchor="mm", stroke=5,
              alpha=a2, spacing=8, box=ctx.text_boxes)
    typo.text(ctx.frame, "TASK FORCE 7", (W / 2, 440), 28, typo.STEEL, anchor="mm", stroke=4,
              alpha=0.95 * a2, spacing=7, box=ctx.text_boxes)


def scene7(ctx: Ctx, tl: float, dur: float, t: float):
    a = min(1.0, tl / 0.35)
    ctx.frame[:] = F.apply_crimson(ctx.frame, ctx.land, 0.06 * a)
    ctx.frame[:] = F.shade(ctx.frame, 0.88)
    px, py = ctx.proj(*WOLMIDO)
    bx = art.reticle(ctx.frame, px, py, r=58, t=t, alpha=a)
    if bx:
        ctx.add_prop(bx)
    typo.text(ctx.frame, "WOLMIDO", (px + 96, py - 8), 52, typo.GOLD, anchor="lm", stroke=5,
              alpha=a, spacing=2, box=ctx.text_boxes)
    typo.text(ctx.frame, "INCHEON HARBOR", (px + 98, py + 44), 26, typo.WHITE, anchor="lm",
              stroke=4, alpha=0.9 * a, spacing=5, box=ctx.text_boxes)
    a2 = min(1.0, max(0, (tl - 0.7) / 0.7))
    typo.text(ctx.frame, "SEPTEMBER 1950", (W / 2, 268), 30, typo.WHITE, anchor="mm", stroke=4,
              alpha=0.95 * a2, spacing=7, box=ctx.text_boxes)


def scene8(ctx: Ctx, tl: float, dur: float, t: float):
    a = min(1.0, tl / 0.45)
    ctx.frame[:] = F.apply_crimson(ctx.frame, ctx.land, 0.06 * a)
    ctx.frame[:] = F.shade(ctx.frame, 1.0 - 0.26 * a)
    level = 32.0 * minjerk(min(1.0, (tl - 0.35) / (dur * 0.45)))
    bx = art.tide_gauge(ctx.frame, 930, 700, 1240, level, alpha=a, t=t)
    if bx:
        ctx.add_prop(bx)
    a2 = min(1.0, max(0, (tl - 0.3) / 0.6))
    typo.text(ctx.frame, "32", (150, 800), 210, typo.GOLD, anchor="lm", stroke=7, alpha=a2,
              box=ctx.text_boxes)
    typo.text(ctx.frame, "FT", (152, 930), 76, typo.WHITE, anchor="lm", stroke=5, alpha=a2,
              box=ctx.text_boxes)
    typo.text(ctx.frame, "TIDAL RANGE", (152, 1000), 30, typo.WHITE, anchor="lm", stroke=4,
              alpha=0.95 * a2, spacing=5, box=ctx.text_boxes)
    typo.text(ctx.frame, "2 HOUR WINDOW PER MONTH", (152, 1046), 22, typo.STEEL, anchor="lm",
              stroke=4, alpha=0.9 * a2, spacing=4, box=ctx.text_boxes)


def scene9(ctx: Ctx, tl: float, dur: float, t: float):
    a = min(1.0, tl / 0.3)
    ctx.frame[:] = F.apply_crimson(ctx.frame, ctx.land, 0.07 * a)
    px, py = ctx.proj(*INCHEON)
    # impact
    imp = min(1.0, max(0.0, (tl - 0.55) / 1.1))
    if imp > 0:
        art.shockwave(ctx.frame, px, py, 40 + 260 * minjerk(imp), alpha=(1 - imp) * 0.9)
    # pincer: two thick arrows from the sea into the harbour
    p0 = ctx.proj(126.505, 37.532)
    p2 = ctx.proj(126.662, 37.482)
    ctrl = ((p0[0] + p2[0]) / 2 - 30, (p0[1] + p2[1]) / 2 - 60)
    pts = art.bezier(p0, ctrl, p2, 70)
    prog = min(1.0, max(0.0, (tl - 0.75) / 1.0))
    bx = art.tactical_arrow(ctx.frame, pts, progress=prog, color=(255, 214, 64), base_w=30, tip_w=21,
                            head_len=56, alpha=1.0)
    p0b = ctx.proj(126.505, 37.412)
    p2b = ctx.proj(126.660, 37.430)
    ctrl2 = ((p0b[0] + p2b[0]) / 2 + 60, (p0b[1] + p2b[1]) / 2 + 40)
    pts2 = art.bezier(p0b, ctrl2, p2b, 60)
    prog2 = min(1.0, max(0.0, (tl - 0.95) / 0.9))
    bx2 = art.tactical_arrow(ctx.frame, pts2, progress=prog2, color=(255, 214, 64), base_w=28, tip_w=20,
                             head_len=52, alpha=1.0)
    ctx.add_props([bx, bx2])   # one tactical element: both pincer arms

    typo.text(ctx.frame, "INCHEON", (W - 76, 316), 62, typo.GOLD, anchor="rm", stroke=5,
              alpha=min(1.0, prog), spacing=4, box=ctx.text_boxes)
    typo.text(ctx.frame, "SEPT 15, 1950", (W - 78, 372), 28, typo.WHITE, anchor="rm", stroke=4,
              alpha=min(1.0, prog), spacing=5, box=ctx.text_boxes)


def scene10(ctx: Ctx, tl: float, dur: float, t: float):
    a = min(1.0, tl / 0.4)
    k = 1.0 - minjerk(min(1.0, tl / (dur * 0.7)))
    lons, lats = territory(ctx, max(0.0, k), 0.55, t)
    pts = [ctx.proj(lo, la) for lo, la in zip(lons, lats)]
    glow_line(ctx, pts, (255, 88, 88), 3, 0.6, blur=11)
    # two arrows chasing the front north
    for (l0, la0), (l1, la1) in [((126.68, 37.45), (126.72, 37.72)), ((126.90, 37.45), (126.95, 37.71))]:
        p0 = ctx.proj(l0, la0)
        p1 = ctx.proj((l0 + l1) / 2 + 0.09, (la0 + la1) / 2)
        p2 = ctx.proj(l1, la1)
        pts2 = art.bezier(p0, p1, p2, 50)
        prog = min(1.0, max(0.0, (tl - 0.5) / 1.2))
        bx = art.tactical_arrow(ctx.frame, pts2, progress=prog, color=(255, 214, 64), base_w=26,
                                tip_w=18, head_len=46, alpha=0.95)
        if bx:
            ctx.add_prop(bx)
    typo.text(ctx.frame, "SUPPLY LINES CUT", (W / 2, 300), 40, typo.WHITE, anchor="mm", stroke=5,
              alpha=0.95 * a, spacing=4, box=ctx.text_boxes)


def scene11(ctx: Ctx, tl: float, dur: float, t: float):
    a = min(1.0, tl / 0.4)
    ctx.frame[:] = F.apply_crimson(ctx.frame, ctx.land, 0.09 * a)
    ctx.frame[:] = F.shade(ctx.frame, 0.90)
    px, py = ctx.proj(*SEOUL)
    bx = art.reticle(ctx.frame, px, py, r=52, t=t, alpha=a, color=(255, 232, 160))
    if bx:
        ctx.add_prop(bx)
    typo.text(ctx.frame, "SEOUL", (px, py - 108), 58, typo.GOLD, anchor="mm", stroke=5,
              alpha=a, spacing=6, box=ctx.text_boxes)
    # date flip 9/15 -> 9/28
    flip = minjerk(min(1.0, max(0.0, (tl - 0.9) / 0.85)))
    y = 470
    typo.text(ctx.frame, "9 /", (W / 2 - 96, y), 104, typo.WHITE, anchor="mm", stroke=5,
              alpha=a, box=ctx.text_boxes)
    if flip < 0.5:
        d1, d2 = "15", "28"
        ka = 1 - flip * 2
    else:
        d1, d2 = "28", "28"
        ka = 1.0
    off = int(flip * 60)
    typo.text(ctx.frame, "15", (W / 2 + 86, y - flip * 96), 104, typo.WHITE, anchor="mm", stroke=5,
              alpha=a * max(0.0, 1 - flip * 2.6), box=ctx.text_boxes)
    if flip > 0.0:
        typo.text(ctx.frame, "28", (W / 2 + 86, y + (1 - flip) * 96), 104, typo.GOLD, anchor="mm",
                  stroke=5, alpha=a * min(1.0, flip * 2.6), box=ctx.text_boxes)
    a2 = min(1.0, max(0.0, (flip - 0.55) / 0.45))
    typo.text(ctx.frame, "LIBERATED", (W / 2, 590), 34, typo.WHITE, anchor="mm", stroke=4,
              alpha=a2, spacing=9, box=ctx.text_boxes)
    a3 = min(1.0, max(0.0, (tl - 0.5) / 0.5))
    typo.text(ctx.frame, "13 DAYS", (W / 2, 660), 26, typo.STEEL, anchor="mm", stroke=4,
              alpha=a3 * 0.95, spacing=7, box=ctx.text_boxes)


def scene12(ctx: Ctx, tl: float, dur: float, t: float):
    u = minjerk(min(1.0, tl / (dur * 0.62)))
    art.starfield(ctx.frame, alpha=1.0)
    R = 1650 - 1240 * u
    cx, cy = W / 2, H * 0.46
    bx = art.globe(ctx.frame, cx, cy, R, lon0=127.6, lat0=36.6, alpha=1.0)
    a = min(1.0, max(0.0, (tl - 0.6) / 0.8))
    typo.text(ctx.frame, "OPERATION", (W / 2, H * 0.735), 46, typo.WHITE, anchor="mm", stroke=5,
              alpha=a, spacing=14, box=ctx.text_boxes)
    typo.text(ctx.frame, "CHROMITE", (W / 2, H * 0.735 + 92), 108, typo.GOLD, anchor="mm", stroke=6,
              alpha=a, box=ctx.text_boxes)
    typo.rule(ctx.frame, W / 2 - 210, W / 2 + 210, H * 0.735 + 168, typo.GOLD, 0.8 * a, 2)
    typo.text(ctx.frame, "THE GAMBLE THAT SAVED A NATION", (W / 2, H * 0.735 + 216), 26,
              typo.WHITE, anchor="mm", stroke=4, alpha=0.92 * a, spacing=4, box=ctx.text_boxes)
    a2 = min(1.0, max(0.0, (tl - 1.5) / 0.6))
    typo.text(ctx.frame, "SUBSCRIBE", (W / 2, H * 0.735 + 306), 38, typo.GOLD, anchor="mm",
              stroke=5, alpha=a2, spacing=9, box=ctx.text_boxes)


SCENES = [
    dict(name="S1 dive", t0=0.0, t1=6.7, layer="wmb_z8_wide",
         keys=[(0.0, 127.90, 38.10, 780.0), (6.7, 127.25, 37.55, 520.0)], draw=scene1),
    dict(name="S2 parallel", t0=6.7, t1=11.6, layer="wmb_z8_wide",
         keys=[(6.7, 127.35, 37.95, 540.0), (11.6, 127.45, 38.00, 495.0)], draw=scene2),
    dict(name="S3 front", t0=11.6, t1=15.8, layer="wmb_z8_wide",
         keys=[(11.6, 127.50, 37.25, 600.0), (15.8, 127.70, 36.95, 560.0)], draw=scene3),
    dict(name="S4 macarthur", t0=15.8, t1=20.2, layer="wmb_z8_wide",
         keys=[(15.8, 127.20, 37.30, 520.0), (20.2, 127.35, 37.40, 470.0)], draw=scene4),
    dict(name="S5 pusan", t0=20.2, t1=25.4, layer="aster_z10_pusan3",
         keys=[(20.2, 128.98, 35.32, 112.0), (25.4, 129.04, 35.24, 102.0)], draw=scene5),
    dict(name="S6 ships", t0=25.4, t1=30.9, layer="aster_z11_wide",
         keys=[(25.4, 126.47, 37.55, 72.0), (30.9, 126.56, 37.55, 62.0)], draw=scene6),
    dict(name="S7 wolmido", t0=30.9, t1=35.0, layer="landsat_z12_wol2",
         keys=[(30.9, 126.60, 37.50, 30.0), (35.0, 126.64, 37.50, 25.0)], draw=scene7),
    dict(name="S8 tide", t0=35.0, t1=39.4, layer="aster_z12_theatre",
         keys=[(35.0, 126.58, 37.47, 37.0), (39.4, 126.64, 37.47, 32.0)], draw=scene8),
    dict(name="S9 landing", t0=39.4, t1=44.4, layer="aster_z12_theatre",
         keys=[(39.4, 126.56, 37.47, 34.0), (44.4, 126.64, 37.46, 29.0)], draw=scene9),
    dict(name="S10 reversal", t0=44.4, t1=48.2, layer="aster_z11_wide",
         keys=[(44.4, 126.72, 37.52, 50.0), (48.2, 126.86, 37.62, 70.0)], draw=scene10),
    dict(name="S11 seoul", t0=48.2, t1=52.6, layer="aster_z12_seoul",
         keys=[(48.2, 126.92, 37.54, 46.0), (52.6, 126.97, 37.57, 40.0)], draw=scene11),
    dict(name="S12 outro", t0=52.6, t1=58.0, layer="aster_z12_theatre",
         keys=[(52.6, 126.95, 37.55, 60.0), (58.0, 127.00, 37.55, 60.0)], draw=scene12),
]

TOTAL = SCENES[-1]["t1"]


# ------------------------------------------------------------------ subtitles
_subs = None


def load_subs():
    global _subs
    if _subs is not None:
        return _subs
    path = os.path.join(HERE, "out", "voice.json")
    chunks = []
    if os.path.exists(path):
        data = json.load(open(path))
        for line in data["lines"]:
            words = line["words"]
            groups, i = [], 0
            while i < len(words):
                grp = words[i:i + 3]
                while len(grp) > 1 and sum(len(w[2]) + 1 for w in grp) > 24:
                    grp = grp[:-1]
                groups.append(grp)
                i += len(grp)
            if len(groups) >= 2 and len(groups[-1]) == 1:
                groups[-2].extend(groups[-1])
                groups.pop()
            for grp in groups:
                chunks.append(dict(start=grp[0][0], end=None,
                                   words=[[w[0], w[1], w[2]] for w in grp]))
    for a, b in zip(chunks, chunks[1:]):
        a["end"] = min(b["start"], a["start"] + 4.0)
    if chunks:
        chunks[-1]["end"] = chunks[-1]["start"] + 3.2
    _subs = chunks
    return _subs


KEYGOLD = {"32-foot", "32", "261", "75,000", "5,000", "1", "Incheon", "Wolmido", "Seoul",
           "September", "15th,", "28th.", "13", "90%"}


SUB_Y = 1436


def subtitles(ctx: Ctx, t: float):
    chunks = load_subs()
    for ch in chunks:
        if ch["start"] <= t <= ch["end"]:
            a = min(1.0, (t - ch["start"]) / 0.07) * min(1.0, max(0.0, (ch["end"] - t) / 0.07))
            s = " ".join(w[2] for w in ch["words"])
            # render word by word so the key words can be gold
            widths = [typo.text_size(w[2], 50, 4)[0] for w in ch["words"]]
            sp = typo.text_size(" ", 50, 0)[0] * 0.55
            total = sum(widths) + sp * (len(widths) - 1)
            x = W / 2 - total / 2
            for w, wd in zip(ch["words"], widths):
                col = typo.GOLD if w[2].strip(".,!?") in KEYGOLD or w[2] in KEYGOLD else typo.WHITE
                typo.text(ctx.frame, w[2], (x, SUB_Y), 50, col, anchor="lm", stroke=4, alpha=a,
                          box=ctx.text_boxes)
                x += wd + sp
            return


# --------------------------------------------------------------------- render
def render(t: float):
    i = 0
    for j, s in enumerate(SCENES):
        if s["t0"] <= t < s["t1"]:
            i = j
            break
    else:
        i = len(SCENES) - 1
    sc = SCENES[i]
    tl = t - sc["t0"]
    lon, lat, view = cam_at(sc["keys"], t)
    bob = 0.0
    shot = F.Shot(sc["layer"], lon, lat, view, rot=bob)
    rgb, land, nk, sk = F.base(shot)
    ctx = Ctx(rgb, shot, land, nk, sk)
    sc["draw"](ctx, tl, sc["t1"] - sc["t0"], t)
    # scrim first, then the caption band sits on top of it
    ctx.frame = F.bottom_scrim(ctx.frame, 1240, 0.46)
    global SUB_Y
    if i != len(SCENES) - 1:      # the title card speaks for itself
        subtitles(ctx, t)
    f = F.vignette(ctx.frame, 0.40)
    f = F.grain(f, 2.2)
    return f, ctx.prop_boxes, ctx.text_boxes, sc["name"]
