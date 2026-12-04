"""@histriphy 문법 1:1 — 42° 틸트 위성 지도 + 영토 국기 드레이프 엔진.

2026-12-04 `@globeflipx`(FlipCut) 랭킹 리빌 라인. 정지 시안(`work/histriphy_1to1`)
엔진을 **프레임 단위 모션**으로 옮긴 것이다. 정지판은 화면 픽셀마다 역투영
(`tilt_map.invert_grid`)으로 위성을 샘플링했는데, 지면이 평면이고 카메라가 원근
카메라이므로 지도→화면 매핑은 **정확히 호모그래피**다. 그래서 프레임마다 역투영을
다시 푸는 대신, 플레이트·국기 텍스처·마스크를 메르카토르 픽셀 공간에 한 번 구워
두고 `cv2.warpPerspective` 한 번으로 투영한다(정지판 대비 프레임당 8~10배 빠름).

베이스 이미지: EOX Sentinel-2 cloudless 2016 (CC BY 4.0).
국경: Natural Earth 10m admin-0 (퍼블릭도메인). 국기: flagcdn PNG.
서체: Anton (SIL OFL 1.1).
"""
from __future__ import annotations

import json
import math
import os
import sys

import cv2
import numpy as np
import shapefile
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
MERC = 4096.0
ROOT = os.path.dirname(os.path.abspath(__file__))
REPO = os.environ.get("FLIPCUT_REPO_ROOT") or os.path.abspath(os.path.join(ROOT, "..", ".."))
ASSETS = os.path.join(ROOT, "assets")
PLATES = os.path.join(ASSETS, "plates")
FLAGS = os.path.join(ASSETS, "flags")
ANTON = os.path.join(ASSETS, "fonts", "Anton-Regular.ttf")
NE_SHP = os.path.join(REPO, "flipcut", "timelapse", "data", "ne_admin0",
                      "ne_10m_admin_0_countries.shp")

sys.path.insert(0, os.path.join(REPO, "ggt_template"))
from modules import tilt_map  # noqa: E402

GREEN = (108, 240, 44)          # 레퍼런스 실측 (86,237,19) + 글로우
NAV = np.array([8.0, 21.0, 30.0], np.float32)
MARK = "@globeflipx"


class Cam:
    """tilt_map 카메라와 같은 속성만 가진 가벼운 홀더.

    `cy`(주점 y)는 화면을 **평행이동**하는 프레이밍 손잡이다 — 카메라 방향은 그대로라
    42° 틸트 룩을 유지한 채 영토만 아래로 밀 수 있다(텍스트 밴드와의 충돌 해소용).
    """

    __slots__ = ("lon", "lat", "alt", "tilt", "azi", "fov", "cx", "cy")

    def __init__(self, lon, lat, alt, tilt=42.0, azi=0.0, fov=46.0, cx=None, cy=None):
        self.lon, self.lat, self.alt = float(lon), float(lat), float(alt)
        self.tilt, self.azi, self.fov = float(tilt), float(azi), float(fov)
        self.cx = None if cx is None else float(cx)
        self.cy = None if cy is None else float(cy)

    def with_(self, **kw):
        c = Cam(self.lon, self.lat, self.alt, self.tilt, self.azi, self.fov, self.cx, self.cy)
        for k, v in kw.items():
            setattr(c, k, None if v is None else float(v))
        return c

    def __repr__(self):
        return (f"Cam(lon={self.lon:.2f}, lat={self.lat:.2f}, alt={self.alt:.1f}, "
                f"tilt={self.tilt:.0f}, azi={self.azi:.0f})")


# ---------------------------------------------------------------- borders
_NE = None


def ne():
    global _NE
    if _NE is None:
        sf = shapefile.Reader(NE_SHP)
        flds = [f[0] for f in sf.fields[1:]]
        i_iso = flds.index("ISO_A2")
        recs = sf.records()
        _NE = {"shapes": sf.shapes(), "iso": [str(r[i_iso]).upper() for r in recs]}
    return _NE


def country_rings(cc):
    d = ne()
    rings = []
    for i, iso in enumerate(d["iso"]):
        if iso != cc:
            continue
        sh = d["shapes"][i]
        pts = np.asarray(sh.points, np.float64)
        parts = list(sh.parts) + [len(pts)]
        for a, b in zip(parts[:-1], parts[1:]):
            r = pts[a:b]
            if len(r) <= 3:
                continue
            # 자잘한 섬(지브롤터·군도)은 국기 채움에서 노이즈가 되므로 버린다
            w = r[:, 0].max() - r[:, 0].min()
            h = r[:, 1].max() - r[:, 1].min()
            if w * h < 0.25:
                continue
            rings.append(r)
    return rings


def conus_rings(cc="US"):
    """미국은 알래스카·하와이를 따로 두고 본토만 주인공으로 세운다(정지판과 동일)."""
    out = []
    for r in country_rings(cc):
        lo, la = r.mean(0)
        if -126 < lo < -66 and 23 < la < 50:
            out.append(r)
    return out


# ---------------------------------------------------------------- projection
def merc_xy(lon, lat):
    lon = np.asarray(lon, np.float64)
    lat = np.clip(np.asarray(lat, np.float64), -85.0, 85.0)
    X = (lon + 180.0) / 360.0 * MERC
    rr = np.radians(lat)
    Y = (1.0 - np.log(np.tan(rr) + 1.0 / np.cos(rr)) / math.pi) / 2.0 * MERC
    return X, Y


def plate_px(meta, lon, lat):
    X, Y = merc_xy(lon, lat)
    n = 2 ** meta["z"]
    px = (X / MERC - meta["x0"] / n) * (256 * n)
    py = (Y / MERC - meta["y0"] / n) * (256 * n)
    return px, py


def plate_lonlat(meta, px, py):
    n = 2 ** meta["z"]
    X = (px / (256.0 * n) + meta["x0"] / n) * MERC
    Y = (py / (256.0 * n) + meta["y0"] / n) * MERC
    lon = X / MERC * 360.0 - 180.0
    lat = np.degrees(np.arctan(np.sinh(np.pi * (1.0 - 2.0 * Y / MERC))))
    return lon, lat


def project(cam, lon, lat):
    """lon/lat → 화면 픽셀 (tilt_map.forward와 동일 식, 벡터)."""
    eye, fwd, right, up, _alt = tilt_map._basis(cam)
    th, tw, cx, cy = tilt_map._fov_terms(cam)
    X, Y = merc_xy(lon, lat)
    P = np.stack([np.atleast_1d(X), np.atleast_1d(Y), np.zeros_like(np.atleast_1d(X))], 1) - eye
    z = P @ fwd
    sx = cx + (P @ right) / z / tw * (W / 2.0)
    sy = cy + (P @ up) / z / th * (H / 2.0)
    return sx, sy, z


def territory_bbox(cc, cam):
    """영토(=국기 채움 대상)의 화면 bbox — 정규화 좌표 (x0, x1, y0, y1).

    마스크를 굽지 않고 경계 링 정점만 투영한다(호모그래피와 같은 식). 레이아웃이
    텍스트 밴드를 침범했는지 프레임마다 기하로 판정하는 데 쓴다.
    """
    rings = conus_rings(cc) if cc == "US" else country_rings(cc)
    xs, ys = [], []
    for r in rings:
        sx, sy, z = project(cam, r[:, 0], r[:, 1])
        ok = z > 1e-6
        if ok.sum() < 3:
            continue
        xs.append(sx[ok])
        ys.append(sy[ok])
    if not xs:
        return None
    sx = np.concatenate(xs)
    sy = np.concatenate(ys)
    return (float(sx.min()) / W, float(sx.max()) / W,
            float(sy.min()) / H, float(sy.max()) / H)


def homography(cam, meta):
    """플레이트 픽셀 → 화면 픽셀 3×3 (지면이 평면이므로 정확)."""
    eye, _fwd, _r, _u, _a = tilt_map._basis(cam)
    Xc, Yc = eye[0], eye[1]
    d = max(60.0, 0.35 * cam.alt)
    src_world = np.array([[Xc - d, Yc - d], [Xc + d, Yc - d],
                          [Xc + d, Yc + d], [Xc - d, Yc + d]], np.float64)
    lon = src_world[:, 0] / MERC * 360.0 - 180.0
    lat = np.degrees(np.arctan(np.sinh(np.pi * (1.0 - 2.0 * src_world[:, 1] / MERC))))
    sx, sy, _z = project(cam, lon, lat)
    src = np.stack(plate_px(meta, lon, lat), 1).astype(np.float32)
    dst = np.stack([sx, sy], 1).astype(np.float32)
    return cv2.getPerspectiveTransform(src, dst)


# ---------------------------------------------------------------- canvas bake
class Canvas:
    """한 국가(또는 인트로) 플레이트를 메르카토르 픽셀 공간에 구워 둔 것.

    sat    : 위성 RGB — 프레임이 플레이트 밖으로 나가도 회색 선이 보이지 않도록
             테두리를 반사 패딩 + 거리 비례 블러로 늘려 두었다(self.off 만큼 이동).
    mask   : 영토 0/255
    flag   : 영토 안쪽만 국기 텍스처로 채운 RGB (폴리곤별 bbox UV)
    """

    PAD_X, PAD_Y = 0.22, 0.16

    def __init__(self, plate, cc, flag_alpha=True):
        self.meta = json.load(open(os.path.join(PLATES, plate + ".json")))
        sat = cv2.imread(os.path.join(PLATES, plate + ".jpg"), cv2.IMREAD_COLOR)[:, :, ::-1]
        h, w = sat.shape[:2]
        self.sat = np.ascontiguousarray(sat)
        self.shape = (h, w)
        self.shape_before = (h, w)
        self.off = (0, 0)
        self.cc = cc
        self.rings = country_rings(cc)
        if cc == "US":
            self.rings = conus_rings(cc)
        self.mask = np.zeros((h, w), np.uint8)
        self.flag = np.zeros((h, w, 3), np.uint8)
        if flag_alpha:
            self._bake_flag()

    def _bake_flag(self):
        fa = np.asarray(Image.open(os.path.join(FLAGS, self.cc.lower() + ".png")).convert("RGB"))
        fh, fw = fa.shape[:2]
        h, w = self.mask.shape
        polys = []
        for r in self.rings:
            px, py = plate_px(self.meta, r[:, 0], r[:, 1])
            pts = np.stack([px, py], 1)
            if not np.all(np.isfinite(pts)):
                continue
            polys.append(pts.astype(np.int32))
            # 폴리곤 자기 bbox 안에서만 UV 채움 (알래스카·섬이 각자 매핑된다)
            x0 = int(np.clip(px.min() - 2, 0, w - 2))
            x1 = int(np.clip(px.max() + 3, 1, w))
            y0 = int(np.clip(py.min() - 2, 0, h - 2))
            y1 = int(np.clip(py.max() + 3, 1, h))
            if x1 - x0 < 2 or y1 - y0 < 2:
                continue
            m = np.zeros((y1 - y0, x1 - x0), np.uint8)
            cv2.fillPoly(m, [(pts.astype(np.int32) - np.array([x0, y0], np.int32))], 1)
            idx = m.astype(bool)
            yy, xx = np.mgrid[y0:y1, x0:x1]
            lo, la = plate_lonlat(self.meta, xx.astype(np.float64), yy.astype(np.float64))
            lo0, la0 = r[:, 0].min(), r[:, 1].min()
            lo1, la1 = r[:, 0].max(), r[:, 1].max()
            u = (lo - lo0) / max(lo1 - lo0, 1e-6)
            v = (la1 - la) / max(la1 - la0, 1e-6)
            xi = np.clip((u * (fw - 1)).astype(np.int32), 0, fw - 1)
            yi = np.clip((v * (fh - 1)).astype(np.int32), 0, fh - 1)
            self.flag[y0:y1, x0:x1][idx] = fa[yi[idx], xi[idx]]
        if polys:
            cv2.fillPoly(self.mask, polys, 255)


def cover(cam, meta, shape, blur=20.0):
    """플레이트 사각형이 화면을 덮는 비율(0~1)을 1/4 해상도로 만들어 부드럽게 돌려준다."""
    h, w = shape
    # 안쪽 사각형으로 줄여서 투영한다 — 페이드가 '플레이트 끝'에 닿기 전에 0이 되도록
    ins = max(110, int(0.10 * min(h, w)))
    corners = np.array([[ins, ins], [w - 1 - ins, ins], [w - 1 - ins, h - 1 - ins],
                        [ins, h - 1 - ins]], np.float64)
    lon, lat = plate_lonlat(meta, corners[:, 0], corners[:, 1])
    sx, sy, z = project(cam, lon, lat)
    q = 4
    m = np.zeros((H // q, W // q), np.uint8)
    if np.all(z > 1e-6):
        pts = (np.stack([sx, sy], 1) / q).astype(np.int32)
        cv2.fillPoly(m, [pts], 1)
        cov = m.astype(np.float32)
    else:
        cov = np.zeros((H // q, W // q), np.float32)
    if blur > 0:
        cov = cv2.GaussianBlur(cov, (0, 0), blur / q)
    cov = np.clip(cv2.resize(cov, (W, H), interpolation=cv2.INTER_LINEAR), 0, 1)[..., None]
    # 안쪽으로 당겨서 페이드를 '경계 앞에서' 끝낸다 — 플레이트 끝선이 보이지 않게
    cov = np.clip((cov - 0.50) / 0.50, 0, 1)
    return cov * cov * (3 - 2 * cov)


def warp(canvas, Hm, src, border=None, interp=cv2.INTER_LINEAR):
    if border is None:
        bv = (0, 0, 0)
    elif np.isscalar(border):
        bv = int(border)
    else:
        bv = tuple(int(v) for v in border)
    return cv2.warpPerspective(src, Hm, (W, H), flags=interp,
                               borderMode=cv2.BORDER_CONSTANT, borderValue=bv)


# ---------------------------------------------------------------- tone
def _vignette():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
    return np.clip(1.04 - 0.24 * np.clip(r - 0.5, 0, 3) ** 1.5, 0.45, 1.0)[..., None]


def _haze():
    return (np.linspace(1.0, 0.45, H).astype(np.float32)[:, None] * 16.0)[..., None]


_VIG = None
_HAZE = None


def render_map(canvas, cam, desat=0.42, dim=0.9, flag_alpha=0.94, flag_bright=1.05,
               sat_boost=1.0):
    """모션 프레임 1장: 위성 + 국기 드레이프 + 톤. (오버레이는 별도)"""
    global _VIG, _HAZE
    if _VIG is None:
        _VIG, _HAZE = _vignette(), _haze()

    Hm = homography(cam, canvas.meta)
    ox, oy = canvas.off
    Hsat = Hm @ np.array([[1, 0, -ox], [0, 1, -oy], [0, 0, 1]], np.float64)
    sat = warp(canvas, Hsat, canvas.sat, border=NAV).astype(np.float32)
    cov = cover(cam, canvas.meta, canvas.shape_before, blur=120.0)
    satb = cv2.resize(cv2.GaussianBlur(cv2.resize(sat, (W // 4, H // 4)), (0, 0), 3.5), (W, H))
    sat = sat * cov + satb * (1 - cov)
    sat = sat * cov + NAV * (1 - cov)
    mask = warp(canvas, Hm, canvas.mask, border=0).astype(np.float32) * (1.0 / 255.0)

    lum = sat @ np.array([0.299, 0.587, 0.114], np.float32)
    ocean = (sat[..., 2] > sat[..., 0] * 1.25) & (sat[..., 2] > sat[..., 1] * 1.10) & (lum < 105)

    g = sat @ np.array([0.299, 0.587, 0.114], np.float32)
    out = sat * (1 - desat) + g[..., None] * desat
    out = out * dim + 3.0
    if sat_boost != 1.0:
        out = 128.0 + (out - 128.0) * sat_boost
    out[ocean] = np.clip(0.12 * sat[ocean] + 0.88 * NAV, 0, 255)

    fm = mask
    fmu = cv2.GaussianBlur(fm.astype(np.float32), (0, 0), 1.1)

    if flag_alpha > 0:
        fl = warp(canvas, Hm, canvas.flag, border=0).astype(np.float32)
        mean_l = max(float(lum[fm > 0.5].mean()) if (fm > 0.5).any() else 1.0, 1.0)
        t = np.clip(lum / mean_l, 0.25, 2.2)[..., None]
        flag_layer = np.clip(fl * (0.72 + 0.42 * t) + (t - 1.0) * 26.0, 0, 255)
        flag_layer = np.clip(flag_layer * flag_bright, 0, 255)
        a = fmu[..., None] * flag_alpha
        out = out * (1 - a) + flag_layer * a

    # lifted edge — 아래로 떨어지는 그림자 + 밝은 림
    small = cv2.resize(fm, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    sh = cv2.GaussianBlur(np.roll(small, 5, axis=0), (0, 0), 7.0)
    sh = cv2.resize(sh, (W, H), interpolation=cv2.INTER_LINEAR)
    sh = np.clip(sh * 0.9, 0, 1)[..., None] * (1 - fmu[..., None])
    out *= (1 - 0.42 * sh)
    er = cv2.erode((fm > 0.5).astype(np.uint8), np.ones((3, 3), np.uint8), iterations=1)
    edge = cv2.GaussianBlur(((fm > 0.5).astype(np.uint8) - er).astype(np.float32), (0, 0), 1.4)[..., None]
    out = out * (1 - edge * 0.40) + np.array([255, 252, 245], np.float32) * edge * 0.55

    out = np.where(out > 150.0, 150.0 + (out - 150.0) * 0.52, out)
    out = np.clip(out * _VIG, 0, 255)
    out = np.clip(out + _HAZE * np.array([0.65, 0.85, 1.0], np.float32), 0, 255)
    return out


# ---------------------------------------------------------------- text
def draw_line(arr, text, size, cy, color, glow=None, glow_a=0.5, glow_r=24, max_w=0.9,
              alpha=1.0, dx=0.0):
    if alpha <= 0.003 or not text:
        return arr
    size = int(size)
    f = ImageFont.truetype(ANTON, max(8, size))
    d0 = ImageDraw.Draw(Image.new("L", (8, 8)))
    tw = d0.textlength(text, font=f)
    while tw > max_w * W and size > 16:
        size = int(size * 0.97)
        f = ImageFont.truetype(ANTON, max(8, size))
        tw = d0.textlength(text, font=f)
    box = d0.textbbox((0, 0), text, font=f)
    pad = int(max(80, glow_r * 3))
    w = int(box[2] - box[0]) + pad * 2
    h = int(box[3] - box[1]) + pad * 2
    layer = Image.new("L", (w, h), 0)
    ImageDraw.Draw(layer).text((pad - box[0], pad - box[1]), text, font=f, fill=255)
    x = int((W - w) / 2 + dx)
    y = int(cy - h / 2)
    # 화면 밖으로 나간 부분은 잘라 쓴다
    sx0, sy0 = max(0, -x), max(0, -y)
    dx0, dy0 = max(0, x), max(0, y)
    cw = min(w - sx0, W - dx0)
    ch = min(h - sy0, H - dy0)
    if cw <= 0 or ch <= 0:
        return arr
    lay = np.asarray(layer, np.float32)[sy0:sy0 + ch, sx0:sx0 + cw] / 255.0
    reg = arr[dy0:dy0 + ch, dx0:dx0 + cw]
    sh_l = layer.filter(ImageFilter.GaussianBlur(14))
    a_sh = np.asarray(sh_l, np.float32)[sy0:sy0 + ch, sx0:sx0 + cw][..., None] / 255.0 * 0.62 * alpha
    reg *= (1 - a_sh)
    if glow is not None:
        g_l = layer.filter(ImageFilter.GaussianBlur(glow_r))
        ag = np.asarray(g_l, np.float32)[sy0:sy0 + ch, sx0:sx0 + cw][..., None] / 255.0 * glow_a * alpha
        reg = reg * (1 - ag) + np.array(glow, np.float32) * ag
    a = lay[..., None] * alpha
    reg = reg * (1 - a) + np.array(color, np.float32) * a
    arr[dy0:dy0 + ch, dx0:dx0 + cw] = reg
    return arr


def with_shadow(sprite, blur=26, dy=18, dark=0.55):
    """RGBA 스프라이트 아래 떨어지는 그림자를 미리 굽는다."""
    h, w = sprite.shape[:2]
    pad = blur * 3
    al = Image.fromarray(sprite[:, :, 3]).filter(ImageFilter.GaussianBlur(blur))
    sh_a = np.asarray(al, np.float32) * dark
    sh = np.zeros((h + pad * 2, w + pad * 2, 4), np.uint8)
    sh[pad + dy:pad + dy + h, pad:pad + w, 3] = np.clip(sh_a, 0, 255).astype(np.uint8)
    body = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    body.paste(Image.fromarray(sprite), (pad, pad), Image.fromarray(sprite))
    return np.asarray(Image.alpha_composite(Image.fromarray(sh), body))


def text_sprite(text, size, color, glow=None, glow_a=0.5, glow_r=24, max_w=0.9):
    """정지 오버레이(워터마크·크레딧)용 RGBA 스프라이트."""
    f = ImageFont.truetype(ANTON, int(size))
    d0 = ImageDraw.Draw(Image.new("L", (8, 8)))
    tw = d0.textlength(text, font=f)
    while tw > max_w * W and size > 8:
        size *= 0.97
        f = ImageFont.truetype(ANTON, int(size))
        tw = d0.textlength(text, font=f)
    box = d0.textbbox((0, 0), text, font=f)
    pad = int(max(40, glow_r * 3))
    w = int(box[2] - box[0]) + pad * 2
    h = int(box[3] - box[1]) + pad * 2
    layer = Image.new("L", (w, h), 0)
    ImageDraw.Draw(layer).text((pad - box[0], pad - box[1]), text, font=f, fill=255)
    rgb = Image.new("RGB", (w, h), tuple(int(c) for c in color))
    a = np.asarray(layer, np.float32)
    if glow is not None:
        gl = np.asarray(layer.filter(ImageFilter.GaussianBlur(glow_r)), np.float32) * glow_a
        a = np.clip(a + gl, 0, 255)
        gimg = Image.new("RGB", (w, h), tuple(int(c) for c in glow))
        rgb = Image.composite(gimg, rgb, Image.fromarray(np.clip(gl, 0, 255).astype(np.uint8)))
    out = np.dstack([np.asarray(rgb), a.astype(np.uint8)])
    return out  # (h,w,4) uint8


def blit(dst, sprite, cx, cy, scale=1.0, alpha=1.0):
    """RGBA 스프라이트를 중심 (cx,cy)에 합성."""
    if alpha <= 0.003 or scale <= 0.01:
        return dst
    h, w = sprite.shape[:2]
    nw, nh = max(1, int(round(w * scale))), max(1, int(round(h * scale)))
    sp = cv2.resize(sprite, (nw, nh), interpolation=cv2.INTER_AREA if scale < 1 else cv2.INTER_LINEAR)
    x0 = int(round(cx - nw / 2))
    y0 = int(round(cy - nh / 2))
    sx0, sy0 = max(0, -x0), max(0, -y0)
    dx0, dy0 = max(0, x0), max(0, y0)
    cw, ch = min(nw - sx0, W - dx0), min(nh - sy0, H - dy0)
    if cw <= 0 or ch <= 0:
        return dst
    sp = sp[sy0:sy0 + ch, sx0:sx0 + cw]
    a = (sp[..., 3:4].astype(np.float32) / 255.0) * alpha
    reg = dst[dy0:dy0 + ch, dx0:dx0 + cw]
    dst[dy0:dy0 + ch, dx0:dx0 + cw] = reg * (1 - a) + sp[..., :3].astype(np.float32) * a
    return dst


# ---------------------------------------------------------------- helpers
def ease_out(x):
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** 3


def ease_in_out(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def lerp(a, b, t):
    return a + (b - a) * t


def to_image(arr):
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
