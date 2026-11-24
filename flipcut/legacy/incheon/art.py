"""incheon/art.py
Map furniture: tactical arrows, warships with wake, hero medallion, reticles,
tide gauge, shockwave and the closing globe. All drawn in memory.
"""
from __future__ import annotations

import math

import cv2
import numpy as np
from PIL import Image

import typo
from frame import H, W, GOLD, CRIMSON, shade

ASSETS = "/workspace/work/incheon/assets"
GF = "/workspace/globe_flip"


# --------------------------------------------------------------------- helpers
def _blank():
    return np.zeros((H, W, 3), np.uint8), np.zeros((H, W), np.uint8)


def _over(frame: np.ndarray, rgb: np.ndarray, a: np.ndarray):
    a = np.clip(a, 0, 1)[..., None]
    frame[:] = np.clip(frame.astype(np.float32) * (1 - a) + rgb.astype(np.float32) * a, 0, 255).astype(np.uint8)


def _blend_add(frame: np.ndarray, rgb: np.ndarray, a: np.ndarray):
    frame[:] = np.clip(frame.astype(np.float32) + rgb.astype(np.float32) * np.clip(a, 0, 1)[..., None], 0, 255).astype(np.uint8)


def bezier(p0, p1, p2, n=90):
    t = np.linspace(0, 1, n)[:, None]
    p = ((1 - t) ** 2) * np.array(p0) + 2 * (1 - t) * t * np.array(p1) + (t ** 2) * np.array(p2)
    return p


def _cumlen(pts):
    d = np.sqrt(((pts[1:] - pts[:-1]) ** 2).sum(1))
    return np.concatenate([[0], np.cumsum(d)])


def truncate(pts, frac):
    if frac >= 1.0:
        return pts
    s = _cumlen(pts)
    target = s[-1] * frac
    i = int(np.searchsorted(s, target))
    i = max(1, min(i, len(pts) - 1))
    if target <= 0:
        return pts[:1]
    seg = s[i] - s[i - 1]
    k = (target - s[i - 1]) / seg if seg > 1e-6 else 0
    head = pts[:i]
    tip = pts[i - 1] + (pts[i] - pts[i - 1]) * k
    return np.vstack([head, tip[None, :]])


# ----------------------------------------------------------------------- arrow
def tactical_arrow(frame: np.ndarray, pts, progress: float = 1.0, color=GOLD,
                   base_w: int = 34, tip_w: int = 24, head_len: float = 62,
                   shadow: bool = True, glow: bool = True, chevrons: int = 3,
                   alpha: float = 1.0):
    """Thick tapered military arrow along a point path (24-34px, deep shadow)."""
    if progress <= 0.001 or alpha <= 0.01:
        return None
    pts = truncate(pts, min(1.0, progress))
    if len(pts) < 2:
        return None
    pts = np.asarray(pts, np.float32)
    n = len(pts)
    x0, y0 = pts.min(0) - (base_w * 2 + head_len + 40)
    x1, y1 = pts.max(0) + (base_w * 2 + head_len + 40)
    x0c, y0c = int(max(0, x0)), int(max(0, y0))
    x1c, y1c = int(min(W, x1)), int(min(H, y1))
    lw, lh = max(1, x1c - x0c), max(1, y1c - y0c)
    loc = pts - np.array([x0c, y0c], np.float32)

    back = pts[max(0, len(pts) - 3)]
    ang = math.atan2(pts[-1, 1] - back[1], pts[-1, 0] - back[0])

    # shadow (offset, blurred)
    if shadow:
        sh = np.zeros((lh, lw), np.float32)
        for i in range(n - 1):
            w = int(base_w - (base_w - tip_w) * (i / max(1, n - 1)))
            cv2.line(sh, tuple((loc[i] + [8, 15]).astype(int)), tuple((loc[i + 1] + [8, 15]).astype(int)), 1.0, w + 8, cv2.LINE_AA)
        tip = (loc[-1] + [8, 15]).astype(int)
        cv2.circle(sh, tuple(tip), int(head_len * 0.52), 1.0, -1, cv2.LINE_AA)
        sh = cv2.GaussianBlur(sh, (0, 0), 9)
        a = np.clip(sh * 0.55 * alpha, 0, 0.75)
        sub = frame[y0c:y0c + lh, x0c:x0c + lw].astype(np.float32)
        frame[y0c:y0c + lh, x0c:x0c + lw] = np.clip(sub * (1 - a[..., None]) + 3 * 0.0, 0, 255).astype(np.uint8)

    # outer glow
    if glow:
        gl = np.zeros((lh, lw), np.float32)
        for i in range(n - 1):
            w = int(base_w - (base_w - tip_w) * (i / max(1, n - 1)))
            cv2.line(gl, tuple(loc[i].astype(int)), tuple(loc[i + 1].astype(int)), 1.0, w + 20, cv2.LINE_AA)
        gl = cv2.GaussianBlur(gl, (0, 0), 13)
        a = np.clip(gl * 0.22 * alpha, 0, 0.42)
        sub = frame[y0c:y0c + lh, x0c:x0c + lw].astype(np.float32)
        frame[y0c:y0c + lh, x0c:x0c + lw] = np.clip(sub + np.asarray(color, np.float32) * a[..., None], 0, 255).astype(np.uint8)

    core, mask = _blank_patch(lw, lh)
    for i in range(n - 1):
        k = base_w - (base_w - tip_w) * (i / max(1, n - 1))
        cv2.line(core, tuple(loc[i].astype(int)), tuple(loc[i + 1].astype(int)), (*color, 255), int(round(k)), cv2.LINE_AA)
    # arrowhead
    hl = head_len
    p1 = (pts[-1][0] - x0c + math.cos(ang) * hl, pts[-1][1] - y0c + math.sin(ang) * hl)
    a1 = ang + math.pi * 0.5
    a2 = ang - math.pi * 0.5
    wgt = hl * 0.62
    tri = np.array([[pts[-1][0] - x0c, pts[-1][1] - y0c],
                    [p1[0] + math.cos(a1) * wgt, p1[1] + math.sin(a1) * wgt],
                    [p1[0] + math.cos(a2) * wgt, p1[1] + math.sin(a2) * wgt]], np.int32)
    cv2.fillPoly(core, [tri], (*color, 255), cv2.LINE_AA)

    if chevrons:
        for f in np.linspace(0.28, 0.78, chevrons):
            idx = int(f * (n - 1))
            c = pts[idx] - np.array([x0c, y0c])
            d = pts[min(n - 1, idx + 3)] - pts[max(0, idx - 3)]
            ca = math.atan2(d[1], d[0])
            L = base_w * 0.5
            for s in (0.9, -0.9):
                p = (c[0] - math.cos(ca) * L * 0.55 + math.cos(ca + s) * L,
                     c[1] - math.sin(ca) * L * 0.55 + math.sin(ca + s) * L)
                cv2.line(core, tuple(c.astype(int)), (int(p[0]), int(p[1])), (255, 250, 235, 235), 4, cv2.LINE_AA)

    a = core[..., 3].astype(np.float32) / 255.0 * alpha
    sub = frame[y0c:y0c + lh, x0c:x0c + lw].astype(np.float32)
    frame[y0c:y0c + lh, x0c:x0c + lw] = np.clip(sub * (1 - a[..., None]) + core[..., :3] * a[..., None], 0, 255).astype(np.uint8)
    # ink box (the drawn arrow itself, not the working patch)
    ix0 = int(max(0, pts[:, 0].min() - base_w))
    iy0 = int(max(0, pts[:, 1].min() - base_w))
    ix1 = int(min(W, pts[:, 0].max() + head_len * 0.7))
    iy1 = int(min(H, pts[:, 1].max() + base_w))
    return (ix0, iy0, ix1, iy1)


def _blank_patch(w, h):
    return np.zeros((h, w, 4), np.uint8), np.zeros((h, w), np.uint8)


# ------------------------------------------------------------------------ ship
_ship_src = None
_ship_cache: dict = {}


def _ship_sprite(angle_deg: float, scale: float):
    global _ship_src
    key = (round(angle_deg), round(scale, 3))
    if key in _ship_cache:
        return _ship_cache[key]
    if _ship_src is None:
        _ship_src = np.asarray(Image.open(f"{GF}/assets/warship_3d_clean.png").convert("RGBA"))
    src = _ship_src
    h, w = src.shape[:2]
    nw, nh = max(2, int(w * scale)), max(2, int(h * scale))
    im = cv2.resize(src, (nw, nh), interpolation=cv2.INTER_AREA)
    M = cv2.getRotationMatrix2D((nw / 2, nh / 2), angle_deg, 1.0)
    cos, sin = abs(M[0, 0]), abs(M[0, 1])
    ow, oh = int(nh * sin + nw * cos), int(nh * cos + nw * sin)
    M[0, 2] += ow / 2 - nw / 2
    M[1, 2] += oh / 2 - nh / 2
    rot = cv2.warpAffine(im, M, (ow, oh), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0))
    _ship_cache[key] = rot
    return rot


def warship(frame: np.ndarray, x: float, y: float, angle_deg: float = 0.0, scale: float = 0.26,
            alpha: float = 1.0, wake: float = 1.0, t: float = 0.0):
    spr = _ship_sprite(angle_deg, scale)
    h, w = spr.shape[:2]
    # wake: a soft cone trailing away from the bow, aligned with the sprite's long axis
    if wake > 0.01:
        th = math.radians(angle_deg)
        # bow points along sprite +x if rotated 0; trail is opposite
        dx, dy = -math.cos(th), -math.sin(th)
        L = 210 * scale / 0.26
        wk = np.zeros((H, W), np.float32)
        for i in range(26):
            f = i / 25.0
            px = int(x + dx * L * f)
            py = int(y + dy * L * f)
            spread = int(6 + 46 * f * scale / 0.26)
            cv2.ellipse(wk, (px, py), (spread, max(3, int(6 + 8 * f))), angle_deg,
                        -18 - 26 * f, 18 + 26 * f, 1.0 - 0.55 * f, -1)
        wk = cv2.GaussianBlur(wk, (0, 0), 7)
        a = np.clip(wk * 0.30 * alpha * wake, 0, 0.5)
        _blend_add(frame, np.dstack([np.full_like(wk, 168), np.full_like(wk, 220), np.full_like(wk, 235)]), a)
        # twin churn lines
        for side in (-1, 1):
            for i in range(14):
                f = i / 13.0
                px = x + dx * L * (0.15 + 0.8 * f) + math.cos(th + math.pi / 2) * side * (10 + 30 * f) * scale / 0.26
                py = y + dy * L * (0.15 + 0.8 * f) + math.sin(th + math.pi / 2) * side * (10 + 30 * f) * scale / 0.26
                cv2.circle(frame, (int(px), int(py)), 1, (150, 190, 205), -1, cv2.LINE_AA)
    # soft contact shadow
    sh = np.zeros((H, W), np.float32)
    cv2.ellipse(sh, (int(x + 6), int(y + 10)), (int(w * 0.45), int(h * 0.40)), angle_deg, 0, 360, 1.0, -1)
    sh = cv2.GaussianBlur(sh, (0, 0), 18)
    sub = frame.astype(np.float32) * (1 - np.clip(sh * 0.5 * alpha, 0, 0.7))[..., None]
    frame[:] = sub.astype(np.uint8)
    a = spr[..., 3].astype(np.float32) / 255.0 * alpha
    typo.paste_alpha(frame, spr[..., :3], a, int(x - w / 2), int(y - h / 2))
    return (int(x - w / 2), int(y - h / 2), int(x + w / 2), int(y + h / 2))


# -------------------------------------------------------------------- reticle
def reticle(frame: np.ndarray, x, y, r=46, t=0.0, color=GOLD, alpha=1.0, label_r=1.0):
    if alpha <= 0.01:
        return None
    pulse = 0.5 + 0.5 * math.sin(t * 3.4)
    lay = np.zeros((H, W), np.float32)
    cv2.circle(lay, (int(x), int(y)), int(r), 1.0, 2, cv2.LINE_AA)
    cv2.circle(lay, (int(x), int(y)), int(r * (0.55 + 0.5 * pulse)), 0.55, 2, cv2.LINE_AA)
    for k in range(4):
        a = math.radians(45 + 90 * k + t * 18)
        cv2.line(lay, (int(x + math.cos(a) * r * 0.72), int(y + math.sin(a) * r * 0.72)),
                 (int(x + math.cos(a) * r * 1.28), int(y + math.sin(a) * r * 1.28)), 1.0, 3, cv2.LINE_AA)
    lay = cv2.GaussianBlur(lay, (0, 0), 0.8)
    a = np.clip(lay * alpha, 0, 1)
    _blend_add(frame, np.asarray(color, np.float32).reshape(1, 1, 3), a)
    cv2.circle(frame, (int(x), int(y)), max(2, int(r * 0.10)), tuple(int(c) for c in color), -1, cv2.LINE_AA)
    return (int(x - r * 1.3), int(y - r * 1.3), int(x + r * 1.3), int(y + r * 1.3))


# ------------------------------------------------------------------ shockwave
def shockwave(frame: np.ndarray, x, y, radius, alpha=1.0, color=(255, 232, 170)):
    if alpha <= 0.01 or radius < 2:
        return
    lay = np.zeros((H, W), np.float32)
    for k, w in ((1.0, 3), (0.72, 2), (0.46, 2)):
        cv2.circle(lay, (int(x), int(y)), int(radius * k), 1.0, w, cv2.LINE_AA)
    lay = cv2.GaussianBlur(lay, (0, 0), 2.2)
    a = np.clip(lay * 0.55 * alpha, 0, 1)
    _blend_add(frame, np.asarray(color, np.float32).reshape(1, 1, 3), a)
    core = np.zeros((H, W), np.float32)
    cv2.circle(core, (int(x), int(y)), max(2, int(radius * 0.21)), 1.0, -1, cv2.LINE_AA)
    core = cv2.GaussianBlur(core, (0, 0), 12)
    _blend_add(frame, np.asarray(color, np.float32).reshape(1, 1, 3), np.clip(core * 0.9 * alpha, 0, 1))


# ------------------------------------------------------------------ medallion
_med_src = None


def medallion(frame: np.ndarray, x, y, r=150, alpha=1.0):
    global _med_src
    if alpha <= 0.01:
        return None
    if _med_src is None:
        _med_src = np.asarray(Image.open(f"{GF}/assets/macarthur_medallion.png").convert("RGBA"))
    d = int(r * 2)
    spr = cv2.resize(_med_src, (d, d), interpolation=cv2.INTER_AREA)
    # halo
    lay = np.zeros((H, W), np.float32)
    cv2.circle(lay, (int(x), int(y)), int(r * 1.10), 1.0, -1, cv2.LINE_AA)
    lay = cv2.GaussianBlur(lay, (0, 0), 26)
    _blend_add(frame, np.asarray(GOLD, np.float32).reshape(1, 1, 3), np.clip(lay * 0.16 * alpha, 0, 1))
    a = spr[..., 3].astype(np.float32) / 255.0 * alpha
    typo.paste_alpha(frame, spr[..., :3], a, int(x - r), int(y - r))
    return (int(x - r * 1.12), int(y - r * 1.12), int(x + r * 1.12), int(y + r * 1.12))


# ----------------------------------------------------------------- tide gauge
def tide_gauge(frame: np.ndarray, x, y0, y1, level, alpha=1.0, t=0.0, ft_max=32):
    """Hairline vertical scale; cyan column climbs to `level` feet."""
    if alpha <= 0.01:
        return None
    lay = np.zeros((H, W), np.float32)
    cv2.line(lay, (int(x), int(y0)), (int(x), int(y1)), 0.55, 2, cv2.LINE_AA)
    for ft in range(0, ft_max + 1, 4):
        yy = int(y1 - (y1 - y0) * ft / ft_max)
        major = ft % 8 == 0
        cv2.line(lay, (int(x - (26 if major else 15)), yy), (int(x), yy), 0.75 if major else 0.45, 2, cv2.LINE_AA)
    col_h = (y1 - y0) * min(1.0, level / ft_max)
    col = np.zeros((H, W), np.float32)
    cv2.rectangle(col, (int(x - 7), int(y1 - col_h)), (int(x + 7), int(y1)), 1.0, -1)
    col = cv2.GaussianBlur(col, (0, 0), 6)
    a = np.clip(lay * 0.85 * alpha, 0, 1)
    _blend_add(frame, np.asarray(typo.STEEL, np.float32).reshape(1, 1, 3), a)
    _blend_add(frame, np.asarray([116, 208, 224], np.float32).reshape(1, 1, 3), np.clip(col * 0.45 * alpha, 0, 1))
    ll = int(y1 - col_h)
    mark = np.zeros((H, W), np.float32)
    cv2.line(mark, (int(x - 34), ll), (int(x + 34), ll), 1.0, 3, cv2.LINE_AA)
    mark = cv2.GaussianBlur(mark, (0, 0), 1.2)
    _blend_add(frame, np.asarray(GOLD, np.float32).reshape(1, 1, 3), np.clip(mark * 0.95 * alpha, 0, 1))
    for ft in range(0, ft_max + 1, 8):
        yy = int(y1 - (y1 - y0) * ft / ft_max)
        typo.text(frame, str(ft), (x - 36, yy), 22, typo.STEEL, anchor="rm", stroke=3, alpha=0.85 * alpha)
    return (int(x - 40), int(y1 - col_h - 10), int(x + 40), int(y1 + 10))


# ---------------------------------------------------------------------- globe
_world = None
_stars = None


def _world_tex():
    global _world
    if _world is None:
        im = Image.open(f"{GF}/assets/world_6k.jpg").convert("RGB").resize((2048, 1024), Image.LANCZOS)
        _world = np.asarray(im)
    return _world


def globe(frame: np.ndarray, cx, cy, R, lon0=127.4, lat0=37.2, alpha=1.0, light=(-0.45, -0.55, 0.70)):
    """Orthographic Earth, north-up, centred on the peninsula. Rendered at half
    resolution and upsampled: a 1920px sphere would cost ~90 MB of float planes."""
    tex = _world_tex()
    th, tw = tex.shape[:2]
    n_full = int(min(H, R * 2 + 2))
    n = max(64, n_full // 2)
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    u = (xx - n / 2) / (R / 2)
    v = (yy - n / 2) / (R / 2)
    r2 = u * u + v * v
    disc = r2 <= 1.0
    z = np.sqrt(np.clip(1 - r2, 0, 1)).astype(np.float32)
    la = math.radians(lat0)
    lo = math.radians(lon0)
    ez = np.array([math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)], np.float32)
    ex = np.array([-math.sin(lo), math.cos(lo), 0.0], np.float32)
    ey = np.cross(ez, ex).astype(np.float32)
    px = u * ex[0] + (-v) * ey[0] + z * ez[0]
    py = u * ex[1] + (-v) * ey[1] + z * ez[1]
    pz = u * ex[2] + (-v) * ey[2] + z * ez[2]
    lat = np.degrees(np.arcsin(np.clip(pz, -1, 1)))
    lon = np.degrees(np.arctan2(py, px))
    mapx = ((lon + 180.0) / 360.0 * tw).astype(np.float32)
    mapy = ((90.0 - lat) / 180.0 * th).astype(np.float32)
    patch = cv2.remap(tex, mapx, mapy, interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    L = np.array(light, np.float32)
    L /= np.linalg.norm(L)
    lam = np.clip(px * L[0] + py * L[1] + pz * L[2], 0, 1)
    patch = np.clip(patch.astype(np.float32) * (0.30 + 0.95 * lam ** 0.9)[..., None], 0, 255)
    lum = patch.mean(2)
    water = (patch[..., 2] > patch[..., 0] + 8) & (lum < 120)
    patch[water] = patch[water] * 0.55 + np.array([10, 26, 44], np.float32) * 0.55
    patch = patch.astype(np.uint8)
    # atmosphere rim, computed on the same small grid
    rim = np.clip((r2 - 0.90) / 0.20, 0, 1) * disc
    rim = cv2.GaussianBlur(rim.astype(np.float32), (0, 0), 3) * 0.55 * alpha
    rim_rgb = (np.array([96, 190, 226], np.float32).reshape(1, 1, 3) * rim[..., None]).astype(np.uint8)
    if n != n_full:
        patch = cv2.resize(patch, (n_full, n_full), interpolation=cv2.INTER_CUBIC)
        rim_rgb = cv2.resize(rim_rgb, (n_full, n_full), interpolation=cv2.INTER_LINEAR)
        a = cv2.resize((disc.astype(np.float32) * alpha), (n_full, n_full), interpolation=cv2.INTER_LINEAR)
    else:
        a = disc.astype(np.float32) * alpha
    y0 = int(round(cy - n_full / 2))
    x0 = int(round(cx - n_full / 2))
    _paste(frame, patch, a * 0.995, x0, y0)
    _paste_add(frame, rim_rgb.astype(np.float32) / 255.0, x0, y0)
    return (x0, y0, x0 + n_full, y0 + n_full)


def _paste(frame, rgb, a, x0, y0):
    h, w = a.shape
    x1, y1 = x0 + w, y0 + h
    sx0, sy0 = max(0, -x0), max(0, -y0)
    dx0, dy0 = max(0, x0), max(0, y0)
    dx1, dy1 = min(W, x1), min(H, y1)
    if dx1 <= dx0 or dy1 <= dy0:
        return
    sa = a[sy0:sy0 + dy1 - dy0, sx0:sx0 + dx1 - dx0][..., None]
    sc = rgb[sy0:sy0 + dy1 - dy0, sx0:sx0 + dx1 - dx0].astype(np.float32)
    region = frame[dy0:dy1, dx0:dx1].astype(np.float32)
    frame[dy0:dy1, dx0:dx1] = np.clip(region * (1 - sa) + sc * sa, 0, 255).astype(np.uint8)


def _paste_add(frame, rgb, x0, y0):
    h, w = rgb.shape[:2]
    x1, y1 = x0 + w, y0 + h
    sx0, sy0 = max(0, -x0), max(0, -y0)
    dx0, dy0 = max(0, x0), max(0, y0)
    dx1, dy1 = min(W, x1), min(H, y1)
    if dx1 <= dx0 or dy1 <= dy0:
        return
    sub = rgb[sy0:sy0 + dy1 - dy0, sx0:sx0 + dx1 - dx0]
    region = frame[dy0:dy1, dx0:dx1].astype(np.float32)
    frame[dy0:dy1, dx0:dx1] = np.clip(region + sub * 255.0, 0, 255).astype(np.uint8)


def _blend_add_at(frame, color, a, x0, y0):
    h, w = a.shape
    x1, y1 = x0 + w, y0 + h
    sx0, sy0 = max(0, -x0), max(0, -y0)
    dx0, dy0 = max(0, x0), max(0, y0)
    dx1, dy1 = min(W, x1), min(H, y1)
    if dx1 <= dx0 or dy1 <= dy0:
        return
    sa = a[sy0:sy0 + dy1 - dy0, sx0:sx0 + dx1 - dx0][..., None]
    region = frame[dy0:dy1, dx0:dx1].astype(np.float32)
    frame[dy0:dy1, dx0:dx1] = np.clip(region + color.reshape(1, 1, 3) * sa, 0, 255).astype(np.uint8)


def starfield(frame: np.ndarray, alpha=1.0):
    global _stars
    if _stars is None:
        rng = np.random.default_rng(7)
        s = np.zeros((H, W), np.float32)
        cnt = 900
        xs = rng.integers(0, W, cnt)
        ys = rng.integers(0, H, cnt)
        s[ys, xs] = rng.uniform(0.25, 1.0, cnt)
        s = cv2.GaussianBlur(s, (0, 0), 0.7)
        _stars = s
    base = np.zeros((H, W, 3), np.float32)
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    base += np.dstack([np.full((H, W), 6, np.float32) + yy * 4,
                       np.full((H, W), 10, np.float32) + yy * 6,
                       np.full((H, W), 20, np.float32) + yy * 12])
    frame[:] = np.clip(frame.astype(np.float32) * (1 - alpha) + base * alpha + _stars[..., None] * 235 * alpha, 0, 255).astype(np.uint8)
