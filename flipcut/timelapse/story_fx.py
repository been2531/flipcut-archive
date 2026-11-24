#!/usr/bin/env python3
"""FlipCut · 공용 서사 효과 6종 (story_fx) — 모든 스토리 편이 0토큰으로 재사용하는 코드 모듈.

에셋(PNG)이 아니라 코드 효과다: 같은 지도·유닛 위에 밤/새벽, 기도 빛줄기, 포위·함락,
소각·연기, 폭풍·바다 가름, 두루마리 인용 카드를 **t = 0.0~1.0 한 파라미터**로 굴린다.
에피소드 JSON은 `{"fx": "siege_pulse_breach", "x": 540, "y": 980, "radius": 190, "t": 0.75}`
한 줄만 적으면 되고, 그림 생성은 0장이다.

  import story_fx as FX
  FX.fx_siege_pulse_breach(img, 540, 980, 190, 0.75)      # img는 RGBA, 제자리 수정

규격
  · 캔버스: 1620×2880 (1080×1920 @1.5x) — 폭에서 배율을 읽으므로 다른 배율도 동작.
  · 모든 좌표 인자는 **1080×1920 그리드** 단위. (x=540 = 화면 중앙)
  · 하단 쇼츠 UI 안전대 y≥1580 픽셀은 **절대 바꾸지 않는다** — 모든 층이 1580에서
    알파가 0으로 페이드되고, 그 아래는 원본 픽셀이 그대로 남는다(QC: 픽셀 차분 0).
  · t는 0→1 단조 진행. t=0.1 시작 / t=0.75 절정이 시트 비교 기준.

6종 (2026-11-23 실사 다큐 고도화 — 모든 효과가 다중 주파수 난류/볼륨 음영 기반)
  fx_day_night_dawn      달빛 블루다크 + 사면 림라이트 → 요철 전선의 골든아워 새벽
  fx_prayer_pillar_beam  5겹 볼륨 광선 다발 + 대기 먼지 + 지면 방사 블룸
  fx_siege_pulse_breach  이중 대비 점선 링 + 틱 + 함락 충격파·탄 자국·균열·그을린 X
  fx_fire_smoke          난류로 찢긴 불꽃 혀(3단 명도) + 먹연기 기둥 + 그을음/반사광
  fx_storm_sea_part      폭풍(노멀 음영 구름 덱·빗줄기·분기 번개) / 가름(물벽·포말·마른 길)
  fx_scroll_callout      두루마리 카드 + 드롭 섀도·말린 끝단·밀랍 인장 + 겹침 회피

정지 시트만 만드는 드라이버는 story_fx_sheet.py — MP4 렌더·GitHub 푸시 없음.
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage

# ---------------------------------------------------------------- 상수
SAFE_Y = 1580.0            # 하단 쇼츠 UI 안전대 시작 (1080×1920 그리드)
SAFE_RAMP = 54.0           # 1580 직전 페이드 길이
GOLD = (255, 214, 138)
GOLD_HOT = (255, 246, 214)
RED = (236, 86, 64)
EMBER = (255, 132, 58)
WHITE = (250, 248, 242)

FONT = Path("/workspace/flipcut-archive/ggt_template/assets/fonts")
CINZEL = str(FONT / "Cinzel-Bold.ttf")
SERIF = str(FONT / "CormorantGaramond-SemiBold.ttf")
KR = "/workspace/.local/share/fonts/NotoSansKR.ttf"


# ---------------------------------------------------------------- 공통 유틸
def _k(img: Image.Image) -> float:
    """1080 그리드 → 캔버스 픽셀 배율."""
    return img.width / 1080.0


def _c01(v: float) -> float:
    return 0.0 if v < 0.0 else (1.0 if v > 1.0 else float(v))


def _sstep(e0: float, e1: float, x: float) -> float:
    if e1 <= e0:
        return 1.0 if x >= e1 else 0.0
    u = _c01((x - e0) / (e1 - e0))
    return u * u * (3.0 - 2.0 * u)


def _lerp(a, b, u):
    return a + (b - a) * u


def _layer(img: Image.Image) -> Image.Image:
    return Image.new("RGBA", img.size, (0, 0, 0, 0))


def _feather(lay: Image.Image, k: float, safe: float = SAFE_Y, ramp: float = SAFE_RAMP):
    """y≥safe 아래로는 층의 알파를 0으로 — 안전대 픽셀 불변 보장."""
    h = lay.height
    y1 = int(round(safe * k))
    y0 = int(round((safe - ramp) * k))
    if y1 <= 0:
        return lay
    y1 = min(h, y1)
    m = np.ones((h, 1), np.float32)
    if y1 > y0:
        m[y0:y1, 0] = np.linspace(1.0, 0.0, y1 - y0, dtype=np.float32)
    m[y1:, 0] = 0.0
    a = np.asarray(lay.getchannel("A"), np.float32) * m
    lay.putalpha(Image.fromarray(a.clip(0, 255).astype(np.uint8)))
    return lay


def _put(img: Image.Image, lay: Image.Image, k: float | None = None) -> Image.Image:
    """안전대 페이드 후 합성. img는 제자리 수정된다."""
    img.alpha_composite(_feather(lay, _k(img) if k is None else k))
    return img


def _glow(lay: Image.Image, radius: float, gain: float = 0.7) -> Image.Image:
    g = lay.filter(ImageFilter.GaussianBlur(radius))
    a = np.asarray(g.getchannel("A"), np.float32) * gain
    g.putalpha(Image.fromarray(a.clip(0, 255).astype(np.uint8)))
    return g


def _bbox_from_pts(pts, pad=0.0, w=1080.0, h=1920.0):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return (max(0.0, min(xs) - pad), max(0.0, min(ys) - pad),
            min(w, max(xs) + pad), min(h, max(ys) + pad))


def _radial_patch(img: Image.Image, cx, cy, rx, ry, color, gain=1.0, power=1.8,
                  k=None, inner=0.0):
    """타원형 발광/암전 한 장 — bbox만 계산해 합성한다 (좌표는 1080 그리드)."""
    k = _k(img) if k is None else k
    x0 = int(max(0, math.floor((cx - rx) * k)))
    x1 = int(min(img.width, math.ceil((cx + rx) * k)))
    y0 = int(max(0, math.floor((cy - ry) * k)))
    y1 = int(min(img.height, math.ceil((cy + ry) * k)))
    if x1 <= x0 or y1 <= y0:
        return img
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    d = np.sqrt(((xx / k - cx) / rx) ** 2 + ((yy / k - cy) / ry) ** 2)
    a = np.clip(1.0 - d, 0.0, 1.0) ** power * gain
    if inner > 0:
        a *= np.clip((d - inner) / max(1e-6, 1.0 - inner), 0, 1)
    lay = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
    lay[..., 0], lay[..., 1], lay[..., 2] = color
    lay[..., 3] = (a * 255).clip(0, 255).astype(np.uint8)
    patch = Image.fromarray(lay, "RGBA")
    # 안전대 아래 조각은 잘라낸다
    sy = int(round(SAFE_Y * k))
    if y0 + patch.height > sy:
        patch = patch.crop((0, 0, patch.width, max(0, sy - y0)))
    if patch.height == 0:
        return img
    img.alpha_composite(patch, (x0, y0))
    return img


def _font(path: str, size: float, k: float):
    return ImageFont.truetype(path, max(6, int(round(size * k))))


def _tw(text: str, font, tracking: float = 0.0) -> float:
    d = ImageDraw.Draw(Image.new("L", (8, 8)))
    if not text:
        return 0.0
    return (sum(d.textlength(c, font=font) for c in text)
            + tracking * font.size * max(0, len(text) - 1)) / max(1e-6, font.size) * font.size


def _draw_text(lay: Image.Image, text, x, y, size, path, fill, k, tracking=0.0,
               anchor="la", alpha=1.0, stroke=0.0, stroke_fill=(6, 8, 10, 200),
               shadow=False):
    """한 줄 텍스트 — 자간을 직접 적용해 그린다 (PIL엔 자간이 없다)."""
    if not text:
        return
    font = _font(path, size, k)
    col = tuple(fill) + (int(255 * _c01(alpha)),)
    sc = tuple(stroke_fill[:3]) + (int(stroke_fill[3] * _c01(alpha)),) if stroke > 0 else None
    # 자간 포함 폭
    widths = [ImageDraw.Draw(Image.new("L", (8, 8))).textlength(c, font=font) for c in text]
    gap = tracking * font.size
    total = (sum(widths) + gap * (len(text) - 1)) / k
    if anchor[0] == "m":
        cx = x - total / 2.0
    elif anchor[0] == "r":
        cx = x - total
    else:
        cx = x
    yy = y
    if anchor[1] == "m":
        bb = font.getbbox("Hg")
        yy = y - (bb[3] - bb[1]) / k / 2.0 - bb[1] / k
    elif anchor[1] == "b":
        bb = font.getbbox("Hg")
        yy = y - (bb[3]) / k
    cur = cx * k
    d = ImageDraw.Draw(lay)
    for c, wpx in zip(text, widths):
        if shadow:
            d.text((cur + 1.6, yy * k + 3.0), c, font=font, fill=(0, 0, 0, int(150 * _c01(alpha))),
                   stroke_width=max(1, int(stroke * k)) if stroke > 0 else 0,
                   stroke_fill=(0, 0, 0, int(120 * _c01(alpha))))
        d.text((cur, yy * k), c, font=font, fill=col,
               stroke_width=max(1, int(round(stroke * k))) if stroke > 0 else 0,
               stroke_fill=sc)
        cur += wpx + gap


def _wrap(text: str, font, max_w_px: float) -> list[str]:
    d = ImageDraw.Draw(Image.new("L", (8, 8)))
    line, out = "", []
    for word in text.split():
        test = (line + " " + word).strip()
        if d.textlength(test, font=font) > max_w_px and line:
            out.append(line)
            line = word
        else:
            line = test
    if line:
        out.append(line)
    return out


def diff_bbox(before: Image.Image, after: Image.Image, thresh: int = 3):
    """효과가 실제로 바꾼 픽셀 bbox (1080 그리드) — QC·시트 캡션용."""
    a = np.asarray(before.convert("RGB"), np.int16)
    b = np.asarray(after.convert("RGB"), np.int16)
    m = (np.abs(a - b).max(axis=2) > thresh)
    if not m.any():
        return None
    ys, xs = np.where(m)
    k = after.width / 1080.0
    return (float(xs.min()) / k, float(ys.min()) / k, float(xs.max() + 1) / k,
            float(ys.max() + 1) / k)


def band_diff(before: Image.Image, after: Image.Image, y0: float = SAFE_Y) -> int:
    """y≥y0에서 바뀐 픽셀 수 — 0이어야 한다."""
    k = after.width / 1080.0
    r0 = int(round(y0 * k))
    a = np.asarray(before.convert("RGB"), np.int16)[r0:]
    b = np.asarray(after.convert("RGB"), np.int16)[r0:]
    return int((np.abs(a - b).max(axis=2) > 0).sum())


# ---------------------------------------------------------------- 노이즈
def _vnoise(h, w, rng, cx, cy, order=3):
    gw, gh = max(2, int(round(cx))), max(2, int(round(cy)))
    g = rng.random((gh, gw)).astype(np.float32)
    if h < 1 or w < 1:
        return np.zeros((max(1, h), max(1, w)), np.float32)
    z = ndimage.zoom(g, (h / gh, w / gw), order=order, mode="reflect")
    if z.shape[0] < h or z.shape[1] < w:
        z = np.pad(z, ((0, max(0, h - z.shape[0])), (0, max(0, w - z.shape[1]))), mode="edge")
    return np.clip(z[:h, :w], 0.0, 1.0).astype(np.float32)


def _fbm(h, w, rng, cells=(6.0, 6.0), octaves=4, gain=0.5, lac=2.0):
    tot = np.zeros((max(1, h), max(1, w)), np.float32)
    amp, norm = 1.0, 0.0
    for i in range(octaves):
        tot += amp * _vnoise(h, w, rng, cells[0] * lac ** i, cells[1] * lac ** i)
        norm += amp
        amp *= gain
    return tot / max(1e-6, norm)


def _ridge(n):
    return 1.0 - np.abs(2.0 * n - 1.0)


def _shift(a, dy, dx=0):
    dy, dx = int(round(dy)), int(round(dx))
    if dy == 0 and dx == 0:
        return a
    return np.roll(np.roll(a, -dy, axis=0), -dx, axis=1)


def _sstep_a(e0, e1, x):
    u = np.clip((x - e0) / max(1e-6, (e1 - e0)), 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


def _ramp(v, stops):
    ps = np.array([s[0] for s in stops], np.float32)
    out = np.empty(v.shape + (3,), np.float32)
    for c in range(3):
        out[..., c] = np.interp(v, ps, np.array([s[1][c] for s in stops], np.float32))
    return out


def _patch_geom(img, px0, py0, px1, py1, budget=900_000):
    k = _k(img)
    x0 = int(max(0, math.floor(px0 * k)))
    x1 = int(min(img.width, math.ceil(px1 * k)))
    y0 = int(max(0, math.floor(py0 * k)))
    y1 = int(min(int(SAFE_Y * k), math.ceil(py1 * k)))
    if x1 <= x0 or y1 <= y0:
        return None
    sub = 2 if (x1 - x0) * (y1 - y0) > budget else 1
    rw, rh = max(2, (x1 - x0) // sub), max(2, (y1 - y0) // sub)
    gx = ((x0 + (np.arange(rw) + 0.5) * sub) / k).astype(np.float32)
    gy = ((y0 + (np.arange(rh) + 0.5) * sub) / k).astype(np.float32)
    XX, YY = np.meshgrid(gx, gy)
    return dict(k=k, x0=x0, y0=y0, x1=x1, y1=y1, sub=sub, rw=rw, rh=rh, XX=XX, YY=YY)


def _blit_patch(img, rgba, g):
    lay = Image.fromarray(rgba, "RGBA")
    if g["sub"] != 1:
        lay = lay.resize((g["x1"] - g["x0"], g["y1"] - g["y0"]), Image.LANCZOS)
    img.alpha_composite(lay, (g["x0"], g["y0"]))


FIRE_RAMP = [
    (0.00, (38, 7, 3)),
    (0.10, (92, 18, 5)),
    (0.24, (166, 38, 8)),
    (0.40, (224, 78, 16)),
    (0.56, (248, 130, 28)),
    (0.72, (255, 182, 84)),
    (0.86, (255, 224, 154)),
    (1.00, (255, 251, 236)),
]


def fx_fire_smoke(img, x, y, t, info=None, seed=11, scale=1.0, wind=1.0):
    k = _k(img)
    t = _c01(t)
    if t <= 0.0:
        if info is not None:
            info.update(kind="fire_smoke", t=0.0, anchor=[x, y], rects=[])
        return img
    s = float(scale)
    a = _sstep(0.0, 0.22, t)
    grow = _sstep(0.03, 0.90, t)
    rng = np.random.default_rng(seed)

    base_y = y + 8 * s
    Hf = (100 + 115 * grow) * s          # 화염 높이 (도시 2~3배)
    Hs = (420 + 420 * grow) * s          # 연기 기둥 높이

    g = _patch_geom(img, x - 330 * s, y - 980 * s, x + (300 + 300 * wind * grow) * s, y + 70 * s)
    if g is None:
        return img
    XX, YY, rh, rw = g["XX"], g["YY"], g["rh"], g["rw"]

    # ---------------- 지면: 탄 자국 + 불빛 반사
    _radial_patch_scorch(img, x, base_y, 235 * s, 66 * s, rng, 0.62 * a)
    _radial_patch(img, x, base_y - 6 * s, 210 * s, 54 * s, (255, 112, 34), gain=0.30 * a, power=2.2, k=k)
    _radial_patch(img, x, base_y - 2 * s, 96 * s, 24 * s, (255, 190, 116), gain=0.26 * a, power=2.4, k=k)

    # ---------------- 화염: 도메인 워프한 혀 + 찢김
    up = np.clip((base_y - YY) / max(1.0, Hf), 0.0, 1.0)
    W = 84 * s
    sway = (14 * math.sin(t * 4.1) + 40 * wind * grow) * s
    cx = x + sway * up ** 1.8
    u = (XX - cx) / W
    n_lo = _shift(_fbm(rh, rw, rng, cells=(24.0, 20.0), octaves=4, gain=0.55), -t * rh * 0.26)
    n_hi = _shift(_fbm(rh, rw, rng, cells=(52.0, 46.0), octaves=3, gain=0.55), -t * rh * 0.48)
    uw = u + (n_lo - 0.5) * 0.90
    tongue = 0.16 + 1.60 * _ridge(n_lo * 0.62 + n_hi * 0.38) ** 1.35
    shape = (np.clip(1.0 - np.abs(uw), 0.0, 1.0) ** 1.05) * (1.0 - up) ** 0.55 * tongue
    shape *= _sstep_a(0.0, 0.03, up) * (1.0 - _sstep_a(0.66, 1.0, up) * 0.45)
    flame_a = _sstep_a(0.40, 0.62, shape) * a

    core = np.clip(1.0 - np.abs(u) * 2.4, 0, 1) ** 1.8 * _sstep_a(0.0, 0.05, up) * \
        (1.0 - _sstep_a(0.16, 0.50, up))
    temp = np.clip(shape * 0.98, 0, 1) * (0.20 + 0.80 * (1.0 - up) ** 0.75)
    temp = np.clip(temp + core * 0.10, 0, 1)
    col = _ramp(np.clip(temp, 0, 1), FIRE_RAMP)

    lay = np.zeros((rh, rw, 4), np.uint8)
    lay[..., :3] = col.clip(0, 255).astype(np.uint8)
    lay[..., 3] = (flame_a * 250).clip(0, 255).astype(np.uint8)
    flame = Image.fromarray(lay, "RGBA")
    bp = lambda v: max(0.6, v * k / g["sub"])
    _blit_patch(img, np.asarray(_glow(flame, bp(20), 0.32)), g)
    _blit_patch(img, np.asarray(_glow(flame, bp(5), 0.35)), g)
    _blit_patch(img, lay, g)

    # ---------------- 연기: 세로로 늘어선 난류 기둥 (위로 갈수록 굵고 바람에 눕는다)
    up2 = np.clip((base_y - YY) / max(1.0, Hs), 0.0, 1.0)
    cx2 = x + (170 * wind * grow) * s * up2 ** 1.55 + 26 * np.sin(t * 2.5 + up2 * 3.4) * s * up2
    W2 = (85 + 200 * up2 ** 0.70) * s
    nb = _shift(_fbm(rh, rw, rng, cells=(8.0, 5.0), octaves=4, gain=0.55), -t * rh * 0.18)
    nd = _shift(_fbm(rh, rw, rng, cells=(26.0, 11.0), octaves=4, gain=0.58),
                -t * rh * 0.24, t * rw * 0.03)
    dxs = (XX - cx2) / W2 + (nb - 0.5) * 0.95
    env = np.clip(1.0 - np.abs(dxs), 0.0, 1.0) ** 1.25
    d = env * (0.40 + 1.30 * nd ** 1.15)
    dens = np.clip((d - 0.30) / 0.44, 0, 1) ** 0.70
    dens *= (1.0 - 0.55 * up2 ** 1.6) * _sstep_a(0.0, 0.03, up2)
    dens *= 1.0 - 0.55 * _sstep_a(0.55, 1.0, up2) * (1.0 - _sstep_a(0.30, 0.52, nd))
    above = (base_y - YY) / max(1.0, Hf * 0.72)
    dens *= a * (0.55 + 0.45 * grow) * (0.16 + 0.84 * _sstep_a(0.70, 1.45, above))
    dens = np.clip(dens, 0, 1)

    soot = np.clip(1.0 - up2 / 0.30, 0, 1)
    lit = 0.55 + 0.95 * nd
    base_c = np.array([48, 43, 38], np.float32)
    ash_c = np.array([138, 132, 125], np.float32)
    mixu = np.clip(up2 * 1.25 - 0.18, 0, 1)[..., None]
    scol = base_c[None, None, :] * (1 - mixu) + ash_c[None, None, :] * mixu
    scol = scol * lit[..., None]
    scol = scol * (1 - 0.35 * soot[..., None]) + np.array([150, 78, 40], np.float32) * (0.45 * soot * lit)[..., None]
    scol *= (0.55 + 0.55 * dens)[..., None]
    sarr = np.zeros((rh, rw, 4), np.uint8)
    sarr[..., :3] = scol.clip(0, 255).astype(np.uint8)
    sarr[..., 3] = (dens * 250).clip(0, 255).astype(np.uint8)
    smoke = Image.fromarray(sarr, "RGBA").filter(ImageFilter.GaussianBlur(bp(1.3)))
    _blit_patch(img, np.asarray(smoke), g)

    # ---------------- 불티 · 재
    lay = _layer(img)
    d_ = ImageDraw.Draw(lay)
    re_ = np.random.default_rng(seed + 3)
    for i in range(60):
        uu = ((i * 0.271 + t * 0.55) % 1.0)
        rise = uu * (190 + 480 * grow) * s
        px = x + (re_.normal(0, 34) + uu * 130 * wind * grow) * s + 14 * math.sin(t * 3 + i)
        py = base_y - 20 * s - rise
        r = (0.7 + 1.8 * re_.random() ** 2) * s
        al = (210 * (1 - uu) ** 1.2 * a) * (0.35 + 0.65 * math.sin(t * 11 + i * 2.1) ** 2)
        d_.ellipse([(px - r) * k, (py - r) * k, (px + r) * k, (py + r) * k],
                   fill=(255, 172 + int(50 * re_.random()), 96, max(0, int(al))))
    _blit_patch(img, np.asarray(_glow(lay, 3.0 * k, 0.9)),
                dict(k=k, x0=0, y0=0, x1=img.width, y1=img.height, sub=1))

    # ---------------- 지면 균열 잔불
    lay = _layer(img)
    d_ = ImageDraw.Draw(lay)
    rc = np.random.default_rng(seed + 8)
    for i in range(11):
        ang = rc.uniform(0, 2 * math.pi)
        ln = rc.uniform(55, 170) * s
        px, py = x + math.cos(ang) * rc.uniform(8, 50) * s, base_y + math.sin(ang) * rc.uniform(3, 14) * s
        pts = [(px, py)]
        for j in range(1, 5):
            px += math.cos(ang + rc.normal(0, 0.28)) * ln / 4
            py += math.sin(ang + rc.normal(0, 0.20)) * ln / 4 * 0.22
            pts.append((px, py))
        d_.line([(p[0] * k, p[1] * k) for p in pts],
                fill=(255, 96, 26, int(115 * a)), width=max(1, int(1.6 * k)))
    _blit_patch(img, np.asarray(_glow(lay, 2.4 * k, 0.8)),
                dict(k=k, x0=0, y0=0, x1=img.width, y1=img.height, sub=1))

    if info is not None:
        info.update(kind="fire_smoke", t=round(t, 3), anchor=[x, y], scale=scale,
                    rects=[(x - 330 * s, y - 1000 * s, x + (300 + 300 * wind) * s, y + 70 * s)])
    return img


def _radial_patch_scorch(img, cx, cy, rx, ry, rng, gain):
    """그을음 — 노이즈로 가장자리를 헝클어뜨린 탄 자국."""
    k = _k(img)
    x0 = int(max(0, (cx - rx) * k)); x1 = int(min(img.width, (cx + rx) * k))
    y0 = int(max(0, (cy - ry) * k)); y1 = int(min(img.height, (cy + ry) * k))
    if x1 <= x0 or y1 <= y0:
        return img
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    dd = np.sqrt(((xx / k - cx) / rx) ** 2 + ((yy / k - cy) / ry) ** 2)
    n = _fbm(y1 - y0, x1 - x0, rng, cells=(7, 5), octaves=3)
    edge = dd + (n - 0.5) * 0.55
    al = np.clip(1.0 - edge, 0, 1) ** 1.5 * 0.80 * gain
    lay = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
    lay[..., 0], lay[..., 1], lay[..., 2] = 13, 10, 8
    lay[..., 3] = (al * 255).clip(0, 255).astype(np.uint8)
    patch = Image.fromarray(lay, "RGBA").filter(ImageFilter.GaussianBlur(1.6 * k))
    sy = int(round(SAFE_Y * k))
    if y0 + patch.height > sy:
        patch = patch.crop((0, 0, patch.width, max(0, sy - y0)))
    if patch.height == 0:
        return img
    img.alpha_composite(patch, (x0, y0))
    return img



def _catmull(pts, samples=90):
    p = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for i in range(len(p) - 3):
        p0, p1, p2, p3 = p[i], p[i + 1], p[i + 2], p[i + 3]
        for j in range(samples):
            u = j / samples
            u2, u3 = u * u, u * u * u
            out.append((0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * u
                               + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * u2
                               + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * u3),
                        0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * u
                               + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * u2
                               + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * u3)))
    out.append(pts[-1])
    return out


# ================================================================ 폭풍 · 바다 가름
def _stamp_idx(path, x0, y0, k, w, h):
    im = Image.new("I", (w, h), -1)
    d = ImageDraw.Draw(im)
    for i in range(len(path) - 1):
        d.line([(path[i][0] * k - x0, path[i][1] * k - y0),
                (path[i + 1][0] * k - x0, path[i + 1][1] * k - y0)], fill=i, width=2)
    return np.asarray(im)


def fx_storm_sea_part(img, pts, t, mode="storm", info=None, width=74.0, seed=5,
                       water_mask=None):
    k = _k(img)
    t = _c01(t)
    if mode not in ("storm", "part"):
        raise ValueError("mode must be 'storm' or 'part'")
    if t <= 0.0:
        if info is not None:
            info.update(kind=mode, mode=mode, t=0.0, rects=[])
        return img
    rng = np.random.default_rng(seed)
    if mode == "storm":
        return _storm(img, pts, t, info, seed, k, rng)
    return _part(img, pts, t, info, width, seed, k, rng, water_mask)


def _part(img, pts, t, info, width, seed, k, rng, water_mask):
    path = _catmull([tuple(p) for p in pts], 80)
    n = len(path)
    PA = np.array(path, np.float32)
    corridor = float(width) * 0.5
    rise = _sstep(0.10, 0.72, t)
    open_ = _sstep(0.0, 0.40, t)
    wall_h = 26.0 + 46.0 * rise
    u = np.linspace(0, 1, n)
    lens = np.sin(np.pi * u) ** 0.42 * 0.92 + 0.08
    fade_u = np.clip(np.minimum(u, 1 - u) / 0.055, 0, 1) ** 0.8   # 양 끝에서 벽이 사라진다

    tan = np.gradient(PA, axis=0)
    ln = np.hypot(tan[:, 0], tan[:, 1]) + 1e-6
    NX, NY = -tan[:, 1] / ln, tan[:, 0] / ln

    pad = corridor + wall_h + 110
    gx0 = max(0.0, float(PA[:, 0].min()) - pad)
    gx1 = min(1080.0, float(PA[:, 0].max()) + pad)
    gy0 = max(0.0, float(PA[:, 1].min()) - pad)
    gy1 = min(SAFE_Y, float(PA[:, 1].max()) + pad)
    x0, x1 = int(gx0 * k), int(min(img.width, math.ceil(gx1 * k)))
    y0, y1 = int(gy0 * k), int(min(int(SAFE_Y * k), math.ceil(gy1 * k)))
    if x1 <= x0 or y1 <= y0:
        return img
    w, h = x1 - x0, y1 - y0
    XX, YY = np.meshgrid(((x0 + np.arange(w) + 0.5) / k).astype(np.float32),
                         ((y0 + np.arange(h) + 0.5) / k).astype(np.float32))

    idx = _stamp_idx(path, x0, y0, k, w, h)
    m = idx >= 0
    dist, inds = ndimage.distance_transform_edt(~m, return_indices=True)
    ni = np.clip(idx[inds[0], inds[1]], 0, n - 1)
    d = (dist / k).astype(np.float32)
    side = np.sign((XX - PA[ni, 0]) * NX[ni] + (YY - PA[ni, 1]) * NY[ni])
    cor = (corridor * lens[ni]).astype(np.float32)
    fad = fade_u[ni].astype(np.float32)
    whd = (wall_h * lens[ni]).astype(np.float32)
    ad = d

    if water_mask is not None:
        wm = np.asarray(water_mask.convert("L").resize(img.size, Image.LANCZOS), np.float32) / 255.0
        wm = wm[y0:y1, x0:x1]
        water_m = np.clip(wm * 1.6, 0, 1)
    else:
        water_m = None

    # ---------- 결
    n_str = _fbm(h, w, rng, cells=(max(8.0, w / k / 26), 6), octaves=4, gain=0.55)
    n_fm = _fbm(h, w, rng, cells=(max(10.0, w / k / 9), 22), octaves=3, gain=0.6)
    n_gr = _fbm(h, w, rng, cells=(max(6.0, w / k / 7), h / k / 22), octaves=3, gain=0.55)
    # 크레스트 요철 — 벽 높이를 점마다 흔든다
    rw_ = np.random.default_rng(seed + 3)
    jit = ndimage.zoom(rw_.random(max(4, n // 9)), n / max(4, n // 9), order=1)[:n]
    wob = ((jit - jit.min()) / max(1e-6, jit.max() - jit.min()) * 0.75 + 0.68).astype(np.float32)
    wob = ndimage.gaussian_filter1d(wob, 5.0, mode='nearest').astype(np.float32)

    rgba = np.zeros((h, w, 4), np.float32)
    # ---------- 마른 길: 젖은 모래 → 마른 모래, 물기 어린 자리엔 하늘 반사
    wet = np.clip(1.0 - ad / np.maximum(cor, 1e-3), 0, 1) ** 0.55
    sand = np.array([228, 210, 173], np.float32)[None, None, :] * (0.30 + 0.70 * wet[..., None]) \
        + np.array([132, 116, 90], np.float32)[None, None, :] * (0.70 * (1 - wet[..., None]))
    sand *= (0.86 + 0.26 * n_gr)[..., None]
    edge_sh = np.clip((ad - cor * 0.90) / np.maximum(cor * 0.10, 1e-3), 0, 1)
    sand *= (1.0 - 0.40 * edge_sh)[..., None]
    refl = np.exp(-(((ad - cor * 0.99) / np.maximum(1.0, cor * 0.30)) ** 2))
    sand = sand * (1 - 0.34 * refl[..., None]) + np.array([44, 96, 104], np.float32)[None, None, :] * (0.34 * refl[..., None])
    pth = ad <= cor
    pa = np.where(pth, 232 * (0.40 + 0.60 * open_), 0.0)
    rgba[..., :3] = np.where(pth[..., None], sand, rgba[..., :3])
    rgba[..., 3] = np.where(pth, pa, rgba[..., 3])

    # ---------- 물벽 (크레스트 → 기부 3D 음영)
    wall_lim = cor + whd * wob[ni]
    v = np.clip((ad - cor) / np.maximum(whd * wob[ni], 1e-3), 0, 1)
    wall = (ad > cor) & (ad <= wall_lim + 9.0)
    if wall.any():
        stops = [(0.00, (238, 247, 248)), (0.04, (154, 196, 200)), (0.16, (26, 96, 110)),
                 (0.40, (14, 64, 84)), (0.72, (6, 32, 48)), (1.00, (3, 14, 22))]
        col = _ramp(v, stops)
        col *= (0.86 + 0.34 * n_str)[..., None]
        lit_side = np.where(side > 0, 1.06, 0.76)[..., None]
        col *= lit_side
        foam = np.clip(1.0 - v / 0.10, 0, 1) ** 1.2 * np.clip((n_fm - 0.18) * 2.4, 0, 1)
        col = col * (1 - foam[..., None]) + np.array([238, 247, 249], np.float32)[None, None, :] * foam[..., None]
        a_wall = 238 * rise * fad
        edge_in = _sstep_a(0.0, 0.8, ad - cor)
        edge_out = (1.0 - _sstep_a(0.76, 1.0, v)) * np.clip((wall_lim + 7.0 - ad) / 9.0, 0, 1)
        a_wall = a_wall * edge_in * edge_out
        if water_m is not None:
            a_wall = a_wall * water_m
        a_wall = ndimage.gaussian_filter(a_wall, max(0.8, 1.1 * k))
        rgba[..., :3] = np.where(wall[..., None], col, rgba[..., :3])
        rgba[..., 3] = np.where(wall, a_wall, rgba[..., 3])

    # ---------- 벽 그늘 (마른 길 안쪽 · 물 위 바깥쪽)
    sh_in = np.exp(-(((ad - cor * 0.94) / np.maximum(1.0, cor * 0.09)) ** 2)) * 0.55 * rise
    sh_out = np.exp(-(((ad - (cor + whd * wob[ni] + 10)) / np.maximum(2.0, whd * 0.60)) ** 2)) * 0.42 * rise
    shadow = np.clip(sh_in + sh_out, 0, 1)
    if shadow.max() > 0:
        dark = np.zeros((h, w, 4), np.float32)
        dark[..., :3] = np.array([5, 14, 22], np.float32)
        dark[..., 3] = shadow * 140
        if water_m is not None:
            dark[..., 3] *= np.where(ad > cor, water_m, 1.0)
        _alpha_over(rgba, dark)

    patch = Image.fromarray(rgba.clip(0, 255).astype(np.uint8), "RGBA")

    # ---------- 흘러내리는 물줄기 · 크레스트 포말 · 물보라 (선명한 층)
    lay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d_ = ImageDraw.Draw(lay)
    rr = np.random.default_rng(seed + 31)

    def P(j, off, extra_x=0.0, extra_y=0.0):
        j = int(max(0, min(n - 1, j)))
        return ((path[j][0] + NX[j] * off + extra_x) * k - x0,
                (path[j][1] + NY[j] * off + extra_y) * k - y0)

    # 물줄기 — 크레스트에서 벽면을 타고 흘러내린다
    for i in range(260):
        j0 = int(rr.integers(2, n - 3))
        if rr.random() < 0.18:
            continue
        sg = -1 if rr.random() < 0.5 else 1
        lf = lens[j0]
        off0 = sg * corridor * lf * (0.98 + 0.02 * open_)
        lnv = rr.uniform(0.14, 0.55) * wall_h * lf * float(wob[j0])
        wid = rr.uniform(0.7, 2.4) * k
        al = int(rr.uniform(40, 135) * rise * float(fade_u[j0]))
        p0 = P(j0, off0)
        p1 = P(j0 + int(rr.uniform(-3, 6)), off0 + sg * lnv)
        d_.line([p0, p1], fill=(206, 238, 240, al), width=max(1, int(wid)))
    # 마른 길의 물결 자국 · 젖은 모래 결
    for j in range(4, n - 4, 3):
        if rr.random() < 0.25:
            continue
        lf = lens[j]
        o0, o1 = -corridor * lf * 0.86, corridor * lf * 0.86
        p0 = P(j, o0)
        p1 = P(j, o1)
        d_.line([p0, p1], fill=(146, 128, 96, int(rr.uniform(26, 62) * open_)), width=max(1, int(1.5 * k)))
    for i in range(7):
        j0 = int(rr.integers(6, n - 6))
        lf = lens[j0]
        off = rr.uniform(-0.62, 0.62) * corridor * lf
        p = P(j0, off, rr.normal(0, 6), rr.normal(0, 4))
        rx = rr.uniform(6, 22) * k
        ry = rr.uniform(2.5, 7) * k
        d_.ellipse([p[0] - rx, p[1] - ry, p[0] + rx, p[1] + ry],
                   fill=(128, 156, 158, int(rr.uniform(40, 90) * open_)))

    # 크레스트 포말 — 불규칙한 흰 덩어리
    for i in range(420):
        j0 = int(rr.integers(1, n - 2))
        sg = -1 if i % 2 else 1
        if rr.random() < 0.30:
            continue
        off0 = sg * corridor * lens[j0] * (0.96 + 0.08 * rr.random())
        p = P(j0 + int(rr.normal(0, 1.6)), off0, rr.normal(0, 3.4), rr.normal(0, 2.4))
        rad = rr.uniform(0.7, 4.4) * k
        al = int(rr.uniform(120, 245) * rise * float(fade_u[j0]))
        d_.ellipse([p[0] - rad, p[1] - rad * 0.8, p[0] + rad, p[1] + rad * 0.8],
                   fill=(242, 250, 252, al))
    # 물보라 — 벽 위로 흩날리는 물방울 (성기게, 위로)
    for i in range(210):
        j0 = int(rr.integers(2, n - 3))
        sg = -1 if i % 2 else 1
        off0 = sg * (corridor * lens[j0] + wall_h * lens[j0] * rr.uniform(0.0, 0.5))
        p = P(j0, off0, rr.normal(0, 12), rr.normal(0, 16) - 8 * rise)
        rad = rr.uniform(0.5, 1.9) * k
        al = int(rr.uniform(70, 210) * rise * float(fade_u[j0]))
        d_.ellipse([p[0] - rad, p[1] - rad, p[0] + rad, p[1] + rad], fill=(248, 253, 255, al))

    # 물줄기·물보라는 벽면 위에만 남긴다 (물 위로 번지지 않게)
    wallm = np.zeros((h, w), np.float32)
    if wall.any():
        wallm[wall] = 1.0
        wallm = ndimage.gaussian_filter(wallm, max(0.8, 1.2 * k))
    aa = np.asarray(lay.getchannel("A"), np.float32) * wallm
    if water_m is not None:
        aa = aa * water_m
    lay.putalpha(Image.fromarray(aa.clip(0, 255).astype(np.uint8)))
    patch.alpha_composite(lay.filter(ImageFilter.GaussianBlur(0.5 * k)))
    patch.alpha_composite(_glow(lay, 2.6 * k, 0.25))

    # 크레스트 선 — 마루를 따라 이어진 흰 테 (요철 반영)
    crest_lay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    cd = ImageDraw.Draw(crest_lay)
    for sg in (-1, 1):
        pts_c = []
        for j in range(1, n - 1):
            if fade_u[j] <= 0.02:
                continue
            off = sg * corridor * lens[j] * (0.96 + 0.10 * float(wob[j]))
            pts_c.append(((path[j][0] + NX[j] * off) * k - x0, (path[j][1] + NY[j] * off) * k - y0))
        if len(pts_c) > 3:
            for seg in range(len(pts_c) - 1):
                aa_ = int((170 + 70 * math.sin(seg * 0.7)) * rise)
                cd.line([pts_c[seg], pts_c[seg + 1]], fill=(246, 252, 253, aa_),
                        width=max(2, int(2.4 * k)))
            cd.line(pts_c, fill=(255, 255, 255, int(90 * rise)), width=max(1, int(1.0 * k)), joint="curve")
    aa = np.asarray(crest_lay.getchannel("A"), np.float32) * np.clip(wallm * 1.6, 0, 1)
    crest_lay.putalpha(Image.fromarray(aa.clip(0, 255).astype(np.uint8)))
    patch.alpha_composite(_glow(crest_lay, 1.8 * k, 0.22))
    patch.alpha_composite(crest_lay)

    # 물안개 — 마루 위로 피어오르는 옅은 김
    mist = _fbm(h, w, rng, cells=(max(8.0, w / k / 12), 10), octaves=3, gain=0.55)
    mist_a = np.clip((mist - 0.45) * 1.8, 0, 1) * np.exp(-(((ad - cor * 0.80) / np.maximum(2.0, cor * 0.55)) ** 2))
    mist_a = mist_a * 70 * rise * fad
    if water_m is not None:
        mist_a = mist_a * water_m
    ml = np.zeros((h, w, 4), np.float32)
    ml[..., :3] = np.array([232, 244, 248], np.float32)
    ml[..., 3] = mist_a
    patch.alpha_composite(Image.fromarray(ml.clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2.0 * k)))
    img.alpha_composite(patch, (x0, y0))

    if info is not None:
        bb = _bbox_from_pts(path, pad=corridor + wall_h + 40)
        info.update(kind="part", mode="part", t=round(t, 3), rise=round(rise, 3),
                    corridor=width, bbox=[round(float(x), 1) for x in bb],
                    rects=[tuple(float(x) for x in bb)])
    return img


def wow(j):
    return 1.0


def _alpha_over(dst, src):
    """dst 위에 src를 alpha-over (둘 다 float RGBA 0..255)."""
    sa = src[..., 3:4] / 255.0
    da = dst[..., 3:4] / 255.0
    oa = sa + da * (1 - sa)
    dst[..., :3] = (src[..., :3] * sa + dst[..., :3] * da * (1 - sa)) / np.maximum(oa, 1e-6)
    dst[..., 3:4] = oa * 255.0


def _bolt(rng, x0, y0, x1, y1, seg=11, jit=10.0):
    pts = [(x0, y0)]
    for j in range(1, seg + 1):
        u = j / seg
        pts.append((_lerp(x0, x1, u) + rng.normal(0, jit * (1 - 0.5 * u)),
                    _lerp(y0, y1, u) + rng.normal(0, jit * 0.45)))
    return pts


def _bolt_tree(rng, x0, y0, x1, y1, depth=2, jit=10.0):
    trunk = _bolt(rng, x0, y0, x1, y1, seg=11, jit=jit)
    out = [(trunk, 1.0)]
    if depth <= 0:
        return out
    for c in range(rng.integers(2, 4)):
        k0 = rng.uniform(0.25, 0.7)
        i0 = int(k0 * (len(trunk) - 1))
        bx, by = trunk[i0]
        ang = math.atan2(y1 - y0, x1 - x0) + rng.choice([-1, 1]) * rng.uniform(0.35, 0.85)
        ln = math.hypot(x1 - x0, y1 - y0) * rng.uniform(0.18, 0.38)
        for (sub, _w) in _bolt_tree(rng, bx, by, bx + math.cos(ang) * ln, by + math.sin(ang) * ln,
                                    depth - 1, jit * 0.6):
            out.append((sub, 0.55))
    return out


def _storm(img, pts, t, info, seed, k, rng):
    poly = [tuple(p) for p in pts]
    bb = _bbox_from_pts(poly)
    x0, x1 = int(max(0, bb[0] * k)), int(min(img.width, math.ceil(bb[2] * k)))
    y0, y1 = int(max(0, bb[1] * k)), int(min(int(SAFE_Y * k), math.ceil(bb[3] * k)))
    if x1 <= x0 or y1 <= y0:
        return img
    w, h = x1 - x0, y1 - y0
    ramp = _sstep(0.0, 0.36, t)
    XX, YY = np.meshgrid(((x0 + np.arange(w) + 0.5) / k).astype(np.float32),
                         ((y0 + np.arange(h) + 0.5) / k).astype(np.float32))

    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).polygon([(px * k, py * k) for px, py in poly], fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(10.0 * k))
    mb = np.asarray(mask, np.float32)[y0:y1, x0:x1] / 255.0

    # ---------- 바다: 짙게 가라앉히고 물결 결을 깐다
    arr = np.asarray(img.convert("RGB"), np.float32)[y0:y1, x0:x1]
    sea = arr * np.array([0.52, 0.66, 0.86], np.float32)
    sea *= (0.86 + 0.30 * _fbm(h, w, rng, cells=(w / k / 34, h / k / 8), octaves=3))[..., None]
    m3 = mb[..., None] * ramp
    base = arr * (1 - m3) + sea * m3
    rgba = np.zeros((h, w, 4), np.float32)
    rgba[..., :3] = base
    rgba[..., 3] = np.where(mb > 0.003, 255.0 * mb, 0.0)

    # ---------- 구름 덱: 다주파 난류 + 위쪽 광원 음영 (덮개가 아래로 밀려온다)
    big = _fbm(h, w, rng, cells=(4.0, 5.0), octaves=5, gain=0.60)
    fine = _fbm(h, w, rng, cells=(13.0, 16.0), octaves=4, gain=0.55)
    nd = 0.72 * big + 0.28 * fine
    nd = _shift(nd, int(t * h * 0.10))
    dens = np.clip((nd - 0.0) / 0.42, 0, 1) ** 0.65
    edge_n = _fbm(h, w, rng, cells=(7.0, 8.0), octaves=3, gain=0.55)
    cover = _sstep_a(0.16, 0.62, mb * (0.50 + 0.95 * edge_n))
    vprof = 1.0 - 0.42 * np.clip((YY - bb[1]) / max(1.0, (bb[3] - bb[1]) * 1.05), 0, 1) ** 1.5
    dens = dens * vprof
    # 구름 표고장의 기울기로 만든 가짜 노멀 → 왼쪽 위 광원 (볼륨 음영)
    gy_, gx_ = np.gradient(nd)
    shade = 0.52 + (gx_ * (-0.72) + gy_ * (-0.58)) * 9.0
    shade = np.clip(shade, 0.0, 1.0) ** 0.9
    lit_c = np.clip((shade - 0.50) * 2.6, 0, 1) ** 0.80
    lum = np.clip(0.06 + 0.98 * lit_c, 0, 1)
    ccol = np.array([20, 24, 33], np.float32)[None, None, :] \
        + (np.array([212, 219, 231], np.float32) - np.array([20, 24, 33], np.float32))[None, None, :] * lum[..., None]
    ccol *= (0.72 + 0.45 * dens)[..., None]
    ca = dens * 255 * ramp * cover
    cloud = np.zeros((h, w, 4), np.float32)
    cloud[..., :3] = ccol
    cloud[..., 3] = ca
    _alpha_over(rgba, cloud)

    # ---------- 물결 마루 · 흰거품 (물결 띠 + 국소 백파)
    wave = _fbm(h, w, rng, cells=(w / k / 5.5, h / k / 30), octaves=3, gain=0.6)
    crest = np.clip((wave - 0.62) * 3.6, 0, 1) * ramp
    crest *= np.clip(1.0 - 0.6 * np.clip((YY - bb[1]) / max(1.0, bb[3] - bb[1]), 0, 1), 0, 1)
    wl = np.zeros((h, w, 4), np.float32)
    wl[..., :3] = np.array([226, 240, 246], np.float32)
    wl[..., 3] = crest * 150 * mb
    _alpha_over(rgba, wl)

    # ---------- 빗줄기
    lay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d_ = ImageDraw.Draw(lay)
    rr = np.random.default_rng(seed + 7)
    for i in range(900):
        px_ = rr.uniform(0, w)
        py_ = rr.uniform(0, h)
        gx_, gy_ = (x0 + px_) / k, (y0 + py_) / k
        if not (bb[0] <= gx_ <= bb[2] and bb[1] <= gy_ <= bb[3]):
            continue
        ln = rr.uniform(9, 26) * k
        sl = rr.uniform(0.18, 0.30)
        d_.line([(px_, py_), (px_ - ln * sl, py_ + ln)],
                fill=(204, 220, 236, int(rr.uniform(18, 64) * ramp)), width=max(1, int(1.1 * k)))
    aa = np.asarray(lay.getchannel("A"), np.float32)
    aa = aa * mb if aa.shape == mb.shape else aa
    lay.putalpha(Image.fromarray(aa.clip(0, 255).astype(np.uint8)))
    lay = lay.filter(ImageFilter.GaussianBlur(0.5 * k))
    lrgba = np.zeros((h, w, 4), np.float32)
    lrgba[..., :3] = np.asarray(lay)[..., :3]
    lrgba[..., 3] = np.asarray(lay)[..., 3]
    _alpha_over(rgba, lrgba)
    patch = Image.fromarray(rgba.clip(0, 255).astype(np.uint8), "RGBA")
    img.alpha_composite(patch, (x0, y0))

    # ---------- 번개 (t=0.30 / 0.745 두 번)
    flash = max(math.exp(-((t - 0.30) / 0.042) ** 2), math.exp(-((t - 0.745) / 0.036) ** 2))
    if flash > 0.02:
        # 섬광이 구름을 밝힌다
        _radial_patch(img, (bb[0] + bb[2]) / 2, bb[1] + (bb[3] - bb[1]) * 0.42,
                         (bb[2] - bb[0]) * 0.42, (bb[3] - bb[1]) * 0.30, (150, 176, 226),
                         gain=0.20 * flash, power=1.6, k=k)
        for bi, (fx0, fy0, fx1, fy1) in enumerate((
                (bb[0] + (bb[2] - bb[0]) * 0.33, bb[1] + (bb[3] - bb[1]) * 0.16,
                 bb[0] + (bb[2] - bb[0]) * 0.42, bb[1] + (bb[3] - bb[1]) * 0.72),
                (bb[0] + (bb[2] - bb[0]) * 0.64, bb[1] + (bb[3] - bb[1]) * 0.12,
                 bb[0] + (bb[2] - bb[0]) * 0.55, bb[1] + (bb[3] - bb[1]) * 0.66))):
            rngb = np.random.default_rng(seed + 40 + bi)
            lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
            d_ = ImageDraw.Draw(lay)
            for pts_b, wmul in _bolt_tree(rngb, fx0, fy0, fx1, fy1, depth=1, jit=13.0):
                xy = [(p[0] * k, p[1] * k) for p in pts_b]
                d_.line(xy, fill=(140, 178, 255, int(90 * flash * wmul)),
                        width=max(2, int(9.0 * k * wmul)), joint="curve")
                d_.line(xy, fill=(210, 228, 255, int(200 * flash * wmul)),
                        width=max(1, int(3.2 * k * wmul)), joint="curve")
                d_.line(xy, fill=(254, 255, 255, int(250 * flash * wmul)),
                        width=max(1, int(1.5 * k * wmul)), joint="curve")
            img.alpha_composite(_glow(lay, 16 * k, 0.9))
            img.alpha_composite(lay)
        # 지면(수면) 부딪힘 포말
        for bi, (ix, iy) in enumerate(((bb[0] + (bb[2] - bb[0]) * 0.42, bb[1] + (bb[3] - bb[1]) * 0.72),
                                       (bb[0] + (bb[2] - bb[0]) * 0.55, bb[1] + (bb[3] - bb[1]) * 0.66))):
            _radial_patch(img, ix, iy, 60, 22, (226, 240, 252), gain=0.42 * flash, power=2.0, k=k)

    if info is not None:
        info.update(kind="storm", mode="storm", t=round(t, 3), flash=round(flash, 3),
                    bbox=[round(float(v), 1) for v in bb], rects=[tuple(float(v) for v in bb)])
    return img


# ================================================================ 기도 · 계시 광선
def fx_prayer_pillar_beam(img, x, y, t, info=None, half_apex=30.0, half_top=118.0, warmth=1.0):
    k = _k(img)
    t = _c01(t)
    if t <= 0.0:
        if info is not None:
            info.update(kind="prayer_pillar_beam", t=0.0, anchor=[x, y], rects=[])
        return img
    arrive = 0.38 + 0.62 * _sstep(0.10, 0.58, t)
    power = 0.60 + 0.40 * _sstep(0.0, 0.60, t)
    pool_a = _sstep(0.44, 0.86, t)
    dark_a = _sstep(0.16, 0.78, t)
    y_lead = y * arrive
    rng = np.random.default_rng(17)

    # 주변 암전 — 빛을 고립시킨다 (부드러운 타원)
    if dark_a > 0:
        _dark_vignette(img, x, y * 0.82, 620, 780, 0.34 * dark_a, k)

    pw = half_top * 2.3
    x0, x1 = int(max(0, (x - pw) * k)), int(min(img.width, (x + pw) * k))
    y0, y1 = 0, int(min(int(SAFE_Y * k), (y + 130) * k))
    if x1 > x0 and y1 > y0:
        w, h = x1 - x0, y1 - y0
        XX, YY = np.meshgrid(((x0 + np.arange(w) + 0.5) / k).astype(np.float32),
                             ((y0 + np.arange(h) + 0.5) / k).astype(np.float32))
        up = np.clip((y - YY) / max(1.0, y), 0, 1)            # 0=지면 1=상단
        reach = _sstep_a(0.0, 56.0, y_lead - YY)              # 선단이 내려온다
        # 대기 밀도 결 — 광선이 균일하지 않게 흔들린다
        n_dust = _fbm(h, w, rng, cells=(w / k / 26, h / k / 34), octaves=4, gain=0.55)
        n_dust = _shift(n_dust, -t * h * 0.04)
        shafts = [(-0.78, -0.09, 0.20, 0.50), (-0.44, -0.04, 0.28, 0.72),
                  (0.0, 0.0, 0.36, 1.0), (0.38, 0.045, 0.26, 0.66), (0.74, 0.09, 0.18, 0.40)]
        field = np.zeros((h, w), np.float32)
        for (ox, sl, wd, amp) in shafts:
            cx = x + (ox * half_top) + sl * (y - YY)
            width = (half_apex + (half_top * wd - half_apex) * up ** 1.05)
            e = np.exp(-(((XX - cx) / np.maximum(width, 3.0)) ** 2) * 1.75)
            field += e * amp
        wid_mod = (0.38 + 1.15 * n_dust)
        field = field * wid_mod * reach * (0.30 + 0.70 * power)
        field = field * (0.55 + 0.45 * up ** 0.6)
        a = np.clip(field, 0, 1.25) * 0.46
        col = np.array([255, 226, 166], np.float32)[None, None, :] * (1 - np.clip(field, 0, 1)[..., None] * 0.0)
        hotc = np.array([255, 248, 224], np.float32)[None, None, :]
        mixu = np.clip(field - 0.55, 0, 1)[..., None]
        col = col * (1 - mixu) + hotc * mixu
        lay = np.zeros((h, w, 4), np.uint8)
        lay[..., :3] = col.clip(0, 255).astype(np.uint8)
        lay[..., 3] = (np.clip(a, 0, 1) * 235).clip(0, 255).astype(np.uint8)
        beam = Image.fromarray(lay, "RGBA")
        img.alpha_composite(_glow(beam, 26 * k, 0.26), (x0, y0))
        img.alpha_composite(_glow(beam, 7 * k, 0.42), (x0, y0))
        img.alpha_composite(beam, (x0, y0))

        # 대기 먼지 — 광선 안에서 떠도는 입자
        lay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d_ = ImageDraw.Draw(lay)
        rr = np.random.default_rng(23)
        for i in range(180):
            u = rr.random()
            px = x + rr.normal(0, half_top * 0.55)
            py = y - u * y * 0.92
            if py < 0:
                continue
            al = (1 - abs(px - x) / (half_top * 1.15))
            if al <= 0:
                continue
            twinkle = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(t * 7.0 + i * 1.7))
            rad = rr.uniform(0.5, 1.9) * k
            d_.ellipse([(px - x0) * k * 0 + (px * k - x0) - rad, (py * k - y0) - rad,
                        (px * k - x0) + rad, (py * k - y0) + rad],
                       fill=(255, 240, 200, int(190 * al * twinkle * power)))
        lay = lay.filter(ImageFilter.GaussianBlur(0.6 * k))
        img.alpha_composite(_glow(lay, 2.6 * k, 0.8), (x0, y0))
        img.alpha_composite(lay, (x0, y0))

    # 지면 — 따스한 방사형 블룸 + 동심 링
    if pool_a > 0:
        _radial_patch(img, x, y - 2, 250, 70, (255, 196, 108), gain=0.60 * pool_a, power=1.7, k=k)
        _radial_patch(img, x, y - 4, 128, 36, (255, 238, 196), gain=0.62 * pool_a, power=2.1, k=k)
        lay = _layer(img)
        d_ = ImageDraw.Draw(lay)
        for i, rr_ in enumerate((52, 92, 138)):
            a_ = int((70 - 16 * i) * pool_a)
            if a_ <= 2:
                continue
            d_.ellipse([(x - rr_) * k, (y - rr_ * 0.26) * k, (x + rr_) * k, (y + rr_ * 0.26) * k],
                       outline=(255, 226, 168, a_), width=max(1, int(1.6 * k)))
        _put_f(img, lay, k)
        # 지면에 떨어진 빛의 반짝임
        lay = _layer(img)
        d_ = ImageDraw.Draw(lay)
        rr = np.random.default_rng(31)
        for i in range(46):
            px = x + rr.normal(0, 120)
            py = y + rr.normal(0, 26)
            rad = rr.uniform(0.6, 2.2) * k
            al = int(rr.uniform(60, 220) * pool_a)
            d_.ellipse([(px - rad) * k, (py - rad) * k, (px + rad) * k, (py + rad) * k],
                       fill=(255, 244, 210, al))
        img.alpha_composite(_glow(lay, 2.4 * k, 0.85))

    if info is not None:
        info.update(kind="prayer_pillar_beam", t=round(t, 3), anchor=[x, y],
                    lead_y=round(y_lead, 1), pool=round(pool_a, 3),
                    rects=[(x - half_top * 1.15, 0, x + half_top * 1.15, y + 40),
                           (x - 200, y - 60, x + 200, y + 60)])
    return img


def _dark_vignette(img, cx, cy, rx, ry, gain, k):
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    w, h = img.size
    XX, YY = np.meshgrid((np.arange(w) + 0.5) / k, (np.arange(h) + 0.5) / k)
    d = np.sqrt(((XX - cx) / rx) ** 2 + ((YY - cy) / ry) ** 2)
    a = np.clip((d - 0.25) / 0.95, 0, 1) ** 1.35 * gain
    arr = np.asarray(lay)
    arr = np.zeros((h, w, 4), np.uint8)
    arr[..., 0], arr[..., 1], arr[..., 2] = 6, 8, 14
    arr[..., 3] = (a * 255).clip(0, 255).astype(np.uint8)
    _put_f(img, Image.fromarray(arr, "RGBA"), k)
    return img


def _put_f(img, lay, k):
    img.alpha_composite(_feather(lay, k))
    return img


# ================================================================ 포위 · 함락
def fx_siege_pulse_breach(img, x, y, radius, t, info=None, color=(236, 86, 64),
                           breach_at=0.58):
    k = _k(img)
    t = _c01(t)
    if t <= 0.0:
        if info is not None:
            info.update(kind="siege_pulse_breach", t=0.0, anchor=[x, y], rects=[])
        return img
    rx = float(radius)
    ry = rx * 0.30
    reveal = _sstep(0.0, 0.42, t)
    breach = _sstep(breach_at, min(0.95, breach_at + 0.26), t)
    rot = 22.0 * t
    ring_dim = 1.0 - 0.35 * breach
    rr = np.random.default_rng(41)

    # ---------- 접지 그림자 · 링 아래 먼지 (밝은 지형에서도 링이 떠 보이지 않게)
    _ellipse_band(img, x, y, rx, ry, 9.0 * k, (18, 10, 8), 120 * reveal * ring_dim, 3.0 * k, k)
    _ellipse_band(img, x, y - 2, rx * 1.01, ry * 1.01, 16.0 * k, (60, 40, 26), 60 * reveal, 5.0 * k, k)

    # ---------- 이중 대비 점선 링
    for li, f in enumerate((1.0, 1.24)):
        segs = []
        a0 = -90.0 + rot * (1.0 if li == 0 else 1.8)
        end = a0 + 360.0 * reveal
        a = a0
        while a < end:
            dash = 7.0 + 5.0 * (0.5 + 0.5 * math.sin(a * 3.1 + li * 2.2))
            segs.append((a, min(a + dash, end)))
            a += 7.0 + 7.0 * (0.5 + 0.5 * math.sin(a * 2.3 + 1.1))
        lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        d_ = ImageDraw.Draw(lay)
        wdt = (6.0 - 1.2 * li)
        for (sa, ea) in segs:
            d_.arc([(x - rx * f) * k, (y - ry * f) * k, (x + rx * f) * k, (y + ry * f) * k],
                   sa, ea, fill=(10, 6, 5, int(200 * ring_dim)), width=max(2, int((wdt + 3.2) * k)))
        img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(1.4 * k)))
        for (sa, ea) in segs:
            d_.arc([(x - rx * f) * k, (y - ry * f) * k, (x + rx * f) * k, (y + ry * f) * k],
                   sa, ea, fill=color + (int(250 * ring_dim),), width=max(2, int(wdt * k)))
            d_.arc([(x - rx * f) * k, (y - ry * f) * k, (x + rx * f) * k, (y + ry * f) * k],
                   sa, ea, fill=(255, 206, 180, int(180 * ring_dim)), width=max(1, int(1.3 * k)))
        img.alpha_composite(_glow(lay, 5.0 * k, 0.32))

    # 방사 틱
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d_ = ImageDraw.Draw(lay)
    for i in range(30):
        ang = i * (2 * math.pi / 30) + math.radians(rot * 0.5)
        show = _c01((reveal * 30 - i) / 5.0)
        if show <= 0:
            continue
        breathe = 1.0 + 0.16 * math.sin(t * 7.2 + i * 0.9)
        r0 = rx * 1.035
        r1 = rx * (1.09 + 0.045 * (i % 3)) * breathe
        d_.line([((x + math.cos(ang) * r0) * k, (y + math.sin(ang) * ry / rx * r0) * k),
                 ((x + math.cos(ang) * r1) * k, (y + math.sin(ang) * ry / rx * r1) * k)],
                fill=(12, 8, 6, int(190 * ring_dim * show)), width=max(2, int(3.4 * k)))
        d_.line([((x + math.cos(ang) * r0) * k, (y + math.sin(ang) * ry / rx * r0) * k),
                 ((x + math.cos(ang) * r1) * k, (y + math.sin(ang) * ry / rx * r1) * k)],
                fill=color + (int(210 * ring_dim * show),), width=max(1, int(2.0 * k)))
    img.alpha_composite(_glow_f(lay, 5.0 * k, 0.5, k))
    img.alpha_composite(lay)

    # ---------- 함락 — 지면 충격파 · 균열 · 먼지 · X
    if breach > 0:
        sw = math.sin(math.pi * min(1.0, breach)) ** 0.7
        # 충격파 고리 (먼지 고리 + 붉은 고리)
        for i, f in enumerate((1.0, 1.18, 1.38)):
            grow = _lerp(f, f + (0.30 + 0.10 * i), breach)
            a = int((210 - 50 * i) * sw)
            if a <= 6:
                continue
            _ellipse_band(img, x, y, rx * grow, ry * grow, (5.5 - 1.0 * i) * k,
                          (color if i < 2 else (238, 196, 160)), a, (2.2 + i) * k, k)
        # 탄 자국
        _ellipse_disc(img, x, y, rx * 1.02, ry * 1.02, (24, 14, 10), 78 * sw, k)
        _ellipse_disc(img, x, y, rx * 0.70, ry * 0.70, (10, 8, 7), 86 * sw, k)
        # 지면 균열 — 중심에서 방사하는 갈라진 선
        lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        d_ = ImageDraw.Draw(lay)
        for i in range(11):
            ang = rr.uniform(0, 2 * math.pi)
            l0 = rr.uniform(0.18, 0.55)
            l1 = rr.uniform(0.55, 0.92)
            pts = []
            steps = 5
            for s_ in range(steps + 1):
                u = l0 + (l1 - l0) * (s_ / steps)
                aa = ang + rr.normal(0, 0.05) * s_
                pts.append(((x + math.cos(aa) * rx * u) * k, (y + math.sin(aa) * ry * u) * k))
            d_.line(pts, fill=(8, 6, 5, int(210 * sw)),
                    width=max(1, int(rr.uniform(1.0, 2.2) * k)), joint="curve")
            if rr.random() < 0.5:
                d_.line(pts, fill=(255, 120, 40, int(140 * sw)),
                        width=max(1, int(0.9 * k)), joint="curve")
        img.alpha_composite(_glow_f(lay, 2.4 * k, 0.55, k))
        img.alpha_composite(lay)
        # 먼지 · 잔해
        lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        d_ = ImageDraw.Draw(lay)
        for i in range(150):
            ang = rr.uniform(0, 2 * math.pi)
            u = rr.uniform(0.2, 1.45)
            px = x + math.cos(ang) * rx * u
            py = y + math.sin(ang) * ry * u - rr.uniform(0, 22) * sw
            rad = rr.uniform(0.7, 2.6) * k
            al = int(rr.uniform(40, 170) * sw)
            tone = tuple(int(v) for v in rr.choice([(214, 186, 150), (150, 118, 92), (250, 220, 180)]))
            d_.ellipse([(px - rad) * k, (py - rad) * k, (px + rad) * k, (py + rad) * k],
                       fill=tone + (al,))
        img.alpha_composite(_glow_f(lay, 5.0 * k, 0.35, k))
        img.alpha_composite(lay)
        _radial_patch(img, x, y, 96, 30, (255, 232, 190), gain=0.45 * sw, power=2.0, k=k)

    # X 마커 — 그을린 십자 + 잔불
    xa = _sstep(0.24, 0.50, breach)
    if xa > 0:
        s_ = (0.55 + 0.45 * _sstep(0.24, 0.55, breach)) * radius * 0.088
        yy_ = y - radius * 0.24
        rx_ = np.random.default_rng(77)
        sm = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(sm).ellipse([(x - s_ * 1.9) * k, (yy_ - s_ * 1.35) * k,
                                    (x + s_ * 1.9) * k, (yy_ + s_ * 1.35) * k],
                                   fill=(14, 10, 8, int(120 * xa)))
        img.alpha_composite(sm.filter(ImageFilter.GaussianBlur(7 * k)))
        lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        d_ = ImageDraw.Draw(lay)
        rot_a = math.radians(13.0)

        def _stroke(ax, ay, bx, by, wdt, col):
            pts = []
            for j in range(5):
                uu = j / 4.0
                pts.append(((_lerp(ax, bx, uu) + rx_.normal(0, s_ * 0.05)) * k,
                            (_lerp(ay, by, uu) + rx_.normal(0, s_ * 0.05)) * k))
            d_.line(pts, fill=col, width=max(2, int(wdt * k)), joint="curve")

        def _corners(sx_, sy_):
            pp = [(-s_ * sx_, -s_ * sy_), (s_ * sx_, s_ * sy_),
                  (-s_ * sx_, s_ * sy_), (s_ * sx_, -s_ * sy_)]
            return [(x + px * math.cos(rot_a) - py * math.sin(rot_a),
                     yy_ + px * math.sin(rot_a) + py * math.cos(rot_a)) for (px, py) in pp]

        a1, b1, a2, b2 = _corners(1.0, 0.62)
        for wdt, col in ((s_ * 0.46, (12, 8, 6, int(240 * xa))),
                         (s_ * 0.20, (150, 40, 22, int(236 * xa))),
                         (s_ * 0.06, (255, 176, 104, int(190 * xa)))):
            _stroke(a1[0], a1[1], b1[0], b1[1], wdt, col)
            _stroke(a2[0], a2[1], b2[0], b2[1], wdt, col)
        img.alpha_composite(_glow(lay, 4.0 * k, 0.22))
        img.alpha_composite(lay)
        # X 위로 피어오르는 연기
        sm = Image.new("RGBA", img.size, (0, 0, 0, 0))
        sd = ImageDraw.Draw(sm)
        for i in range(11):
            u = i / 15.0
            px = x + 14 * math.sin(t * 2 + i) + 12 * u
            py = yy_ - 10 - u * 68
            rad = (7 + 16 * u) * k
            al = int(60 * (1 - u) * xa)
            sd.ellipse([px * k - rad, py * k - rad, px * k + rad, py * k + rad],
                       fill=(58, 52, 48, al))
        img.alpha_composite(sm.filter(ImageFilter.GaussianBlur(6 * k)))

    if info is not None:
        info.update(kind="siege_pulse_breach", t=round(t, 3), anchor=[x, y], radius=radius,
                    breach=round(breach, 3),
                    rects=[(x - rx * 1.55, y - ry * 1.55, x + rx * 1.55, y + ry * 1.55)])
    return img


def _glow_f(lay, r, g, k=1.5):
    return _feather(_glow(lay, r, g), k)


def _ellipse_band(img, x, y, rx, ry, wpx, col, alpha, blur, k):
    if alpha <= 0:
        return
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(lay).ellipse([(x - rx) * k, (y - ry) * k, (x + rx) * k, (y + ry) * k],
                                outline=tuple(col) + (int(alpha),), width=max(1, int(wpx)))
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(blur)))


def _ellipse_disc(img, x, y, rx, ry, col, alpha, k, seed=5):
    """가장자리를 난류로 헝클어뜨린 탄 자국."""
    if alpha <= 0:
        return
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(lay).ellipse([(x - rx) * k, (y - ry) * k, (x + rx) * k, (y + ry) * k],
                                fill=tuple(col) + (int(alpha),))
    lay = lay.filter(ImageFilter.GaussianBlur(6.0 * k))
    rng = np.random.default_rng(seed)
    x0, x1 = int(max(0, (x - rx * 1.5) * k)), int(min(img.width, (x + rx * 1.5) * k))
    y0, y1 = int(max(0, (y - ry * 1.9) * k)), int(min(img.height, (y + ry * 1.9) * k))
    if x1 <= x0 or y1 <= y0:
        return
    n = _fbm(y1 - y0, x1 - x0, rng, cells=(7.0, 5.0), octaves=3)
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    dd = np.sqrt(((xx / k - x) / rx) ** 2 + ((yy / k - y) / ry) ** 2)
    mod = np.clip(1.25 - (dd + (n - 0.5) * 0.7), 0, 1)
    a = np.asarray(lay.getchannel("A"), np.float32)
    a[y0:y1, x0:x1] *= mod
    lay.putalpha(Image.fromarray(a.clip(0, 255).astype(np.uint8)))
    img.alpha_composite(lay)


# ================================================================ 낮 → 밤 → 새벽
def fx_day_night_dawn(img, t, dawn_angle_deg=90.0, info=None, grade_bottom=True,
                      hold_night=False, night0=0.0):
    """밤→새벽 전체 색 그레이딩. grade_bottom=True 면 하단 안전대(y≥1580)까지 같은 톤으로
    간다 — 장면 전체를 바꾸는 색 변환이라 한 줄만 낮에 남으면 이음매가 보인다(2026-11-24)."""
    k = _k(img)
    t = _c01(t)
    if t <= 0.0:
        if info is not None:
            info.update(kind="day_night_dawn", t=0.0, night=0.0, dawn_front=-0.1,
                        angle=dawn_angle_deg, rects=[])
        return img
    night = _sstep(0.02, 0.42, t)
    if hold_night:                     # 밤만 (그 밤 컷) — t 가 끝까지 가도 날이 밝지 않는다
        night = _sstep(0.0, 0.35, t)
    if night0 > 0.0:                   # 앞 컷이 밤으로 끝났으면 이어서 밤에서 시작
        night = night0 + (1.0 - night0) * night
    dawn = 0.0 if hold_night else _sstep(0.50, 0.97, t)
    rad = math.radians(dawn_angle_deg)
    dx, dy = math.sin(rad), -math.cos(rad)
    half = 0.5 * (1080.0 * abs(dx) + 1920.0 * abs(dy)) + 1e-6
    front = -0.16 + 1.30 * dawn

    rgb = np.asarray(img.convert("RGB"))
    out = rgb.copy()
    h, w = rgb.shape[:2]
    rng = np.random.default_rng(61)
    # 전선의 요철 — 빛이 지형을 타고 번지도록 경계를 흔든다
    nfr = _vnoise(h, w, rng, 7.0, 7.0)
    nfr2 = _vnoise(h, w, rng, 15.0, 15.0)
    lx, ly = dx, dy

    warm = np.array([1.00, 0.70, 0.34], np.float32)
    for y0 in range(0, h, 384):
        y1 = min(h, y0 + 384)
        band0 = rgb[y0:y1].astype(np.float32) / 255.0
        yy = (np.arange(y0, y1, dtype=np.float32)[:, None] + 0.5) / k
        xx = (np.arange(w, dtype=np.float32)[None, :] + 0.5) / k
        L = band0[..., 0] * 0.299 + band0[..., 1] * 0.587 + band0[..., 2] * 0.114
        gy_, gx_ = np.gradient(L)
        relief = np.clip(gx_ * lx + gy_ * ly, 0, None) * 5.2      # 광원을 향한 사면

        u = ((xx - 540.0) * dx + (yy - 960.0) * dy) / (2.0 * half) + 0.5
        v = 1.0 - u
        vp = v + ((nfr[y0:y1] - 0.5) * 0.10 + (nfr2[y0:y1] - 0.5) * 0.05) * dawn
        lit = np.clip((front - vp) / 0.42 + 0.5, 0, 1)
        lit = lit * lit * (3.0 - 2.0 * lit)
        bandg = np.exp(-((vp - front) / 0.060) ** 2) * dawn

        # --- 깊은 밤: 대비를 보존하는 톤 커브 + 물/땅 색 분리 (바다·육지 경계가 뭉개지지 않는다)
        #     v2: 예전에는 L 을 0.215 배로 눌러(대비 1/5) 바다와 땅이 같은 남색이 됐다.
        #     지금은 로컬 대비를 살린 톤 커브(unsharp) + 물/땅 다른 틴트 + 해안선 달빛 림.
        Lb = np.asarray(Image.fromarray((np.clip(L, 0, 1) * 255).astype(np.uint8))
                        .filter(ImageFilter.GaussianBlur(max(2.0, 5.0 * k))), np.float32) / 255.0
        Lc = np.clip(L + 0.90 * (L - Lb), 0, 1)                      # 국소 대비 보존
        water = np.clip(((band0[..., 2] - band0[..., 0]) - 0.035) / 0.09, 0, 1)   # 해수면 마스크
        water = (np.asarray(Image.fromarray((water * 255).astype(np.uint8))
                            .filter(ImageFilter.GaussianBlur(max(1.5, 2.5 * k))), np.float32) / 255.0)
        water = np.clip((water - 0.35) / 0.30, 0, 1)
        tone = 0.028 + 0.600 * np.power(Lc, 0.90)                    # 땅: 밝기 구조 유지
        tone_w = 0.014 + 0.380 * np.power(Lc, 1.15)                  # 바다: 더 가라앉되 파랑이 남는다
        tone = tone * (1 - water) + tone_w * water
        tint_l = np.array([0.66, 0.77, 1.00], np.float32)
        tint_w = np.array([0.40, 0.63, 1.10], np.float32)
        tint = tint_l[None, None, :] * (1 - water[..., None]) + tint_w[None, None, :] * water[..., None]
        nite = tone[..., None] * tint
        # 원래 색의 20 %를 남겨 사막/초록/바다가 같은 회색으로 뭉개지지 않게 한다
        nite = nite + 0.20 * np.clip(band0 - L[..., None], -1, 1) * (1.0 - 0.55 * water[..., None])
        # 해안선 달빛 림 — 물/땅 마스크의 경사 = 해안선. 이 선이 있어야 경계가 읽힌다
        gwy, gwx = np.gradient(water)
        coast = np.clip(np.sqrt(gwx * gwx + gwy * gwy) * 26.0, 0, 1)
        nite = nite + (coast * 0.34)[..., None] * np.array([0.52, 0.68, 0.92], np.float32)
        nite = nite + (relief * (0.55 + 0.45 * (1 - L)))[..., None] * np.array([0.26, 0.36, 0.54], np.float32)
        npx = (night * (1.0 - 0.94 * lit))[..., None]
        base = band0 * (1.0 - npx) + nite * npx

        # --- 새벽: 골든아워 그레이딩 (휘도 구조를 살린 색온도 이동 → 지형이 뭉개지지 않는다)
        Ld = np.clip(base[..., 0] * 0.299 + base[..., 1] * 0.587 + base[..., 2] * 0.114, 0, 1)
        warmmap = np.stack([Ld * 1.12 + 0.028, Ld * 0.97 + 0.016, Ld * 0.74 + 0.006], -1)
        kk = (lit * (0.40 + 0.50 * (1.0 - np.clip(v, 0, 1))))[..., None]
        base = base * (1 - kk) + warmmap * kk
        rim = bandg * (0.25 + 0.75 * (1.0 - L)) * 0.52
        glow = np.exp(-(np.clip(v, 0, 1) / 0.52) ** 2) * dawn * 0.15 * (0.35 + 0.65 * (1.0 - L))
        base = base + (rim + glow)[..., None] * warm
        # 전선은 더 부드럽게 — 좁은 띠 대신 넓은 산란
        base = base + (np.exp(-((vp - front) / 0.12) ** 2) * dawn * 0.10)[..., None] * warm
        # 대기 원근 — 새벽이 쓸고 간 쪽은 살짝 들뜨고(헤이즈), 밤 쪽은 가라앉는다
        haze = (lit * dawn * 0.10)[..., None] * np.array([1.0, 0.86, 0.66], np.float32)
        base = base * (1 - haze) + haze
        out[y0:y1] = (base.clip(0, 1) * 255).astype(np.uint8)

    # 태양 글로우 — v2: 원형 디스크(_radial_add)는 바다 위에 노란 원으로 번졌다.
    #     지평선을 따라 늘어난 광폭 그라디언트로 바꾸고, 동쪽 가장자리에서만 번지게 한다.
    if dawn > 0:
        hh, ww = out.shape[:2]
        yy2 = (np.arange(hh, dtype=np.float32)[:, None] + 0.5) / k
        xx2 = (np.arange(ww, dtype=np.float32)[None, :] + 0.5) / k
        along = ((xx2 - 540.0) * dx + (yy2 - 960.0) * dy) / (2.0 * half) + 0.5   # 0(서) → 1(동)
        edge = np.clip((along - 0.45) / 0.55, 0, 1) ** 1.7
        band = edge * dawn * 0.16
        band = np.asarray(Image.fromarray((band * 255).astype(np.uint8))
                          .filter(ImageFilter.GaussianBlur(max(3.0, 26.0 * k))), np.float32) / 255.0
        out[:] = np.clip(out.astype(np.float32) / 255.0
                         + band[..., None] * np.array([1.00, 0.80, 0.52], np.float32), 0, 1
                         ).__mul__(255).astype(np.uint8)

    if not grade_bottom:
        sy = int(round((SAFE_Y - SAFE_RAMP) * k))
        if sy < h:
            n = min(h - sy, int(round(SAFE_RAMP * k)) + 1)
            ramp = np.linspace(1.0, 0.0, n, dtype=np.float32)[:, None, None]
            tail = rgb[sy:].astype(np.float32).copy()
            tail[:n] = tail[:n] * (1 - ramp) + out[sy:sy + n].astype(np.float32) * ramp
            out[sy:] = tail.astype(np.uint8)
            out[int(round(SAFE_Y * k)):] = rgb[int(round(SAFE_Y * k)):]

    res = Image.fromarray(out, "RGB").convert("RGBA")
    res.putalpha(img.getchannel("A"))
    img.paste(res)
    if info is not None:
        info.update(kind="day_night_dawn", t=round(t, 3), night=round(night, 3),
                    dawn_front=round(front, 3), angle=dawn_angle_deg, grade_bottom=grade_bottom,
                    rects=[])
    return img


def _radial_add(img, out_arr, cx, cy, rx, ry, col, gain, k):
    h, w = out_arr.shape[:2]
    x0, x1 = int(max(0, (cx - rx) * k)), int(min(w, (cx + rx) * k))
    y0, y1 = int(max(0, (cy - ry) * k)), int(min(h, (cy + ry) * k))
    if x1 <= x0 or y1 <= y0:
        return
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    d = np.sqrt(((xx / k - cx) / rx) ** 2 + ((yy / k - cy) / ry) ** 2)
    a = (np.clip(1 - d, 0, 1) ** 2.2 * gain)[..., None]
    band = out_arr[y0:y1, x0:x1].astype(np.float32) / 255.0
    band = band * (1 - a) + (np.array(col, np.float32) / 255.0)[None, None, :] * a
    out_arr[y0:y1, x0:x1] = (band.clip(0, 1) * 255).astype(np.uint8)


# ================================================================ 인용 카드
def fx_scroll_callout(img, x, y, speaker, quote, t, info=None, preset="parchment",
                       avoid=(), max_w=460.0, source=None, quote_size=33.0, prefer="ur"):
    k = _k(img)
    t = _c01(t)
    if t <= 0.0:
        if info is not None:
            info.update(kind="scroll_callout", t=0.0, preset=preset, rects=[])
        return img
    P = dict(_PRESETS[preset])
    a_in = 0.58 + 0.42 * _sstep(0.0, 0.30, t)
    grow = _lerp(0.93, 1.0, _sstep(0.0, 0.34, t))
    lead_u = _sstep(0.05, 0.45, t)

    fq = _font(SERIF, quote_size, k)
    fs = _font(CINZEL, 19.0, k)
    pad = 26.0
    inner_w = max_w - 2 * pad - 16
    lines = _wrap(quote, fq, inner_w * k)
    line_h = quote_size * 1.16
    dd = ImageDraw.Draw(Image.new("L", (8, 8)))
    sp_w = dd.textlength(speaker.upper(), font=fs) / k
    txt_w = max([dd.textlength(l, font=fq) / k for l in lines] + [sp_w])
    card_w = min(max_w, txt_w + 2 * pad + 16)
    head_h = 34.0
    card_h = pad + head_h + 12 + line_h * len(lines) + (18 + 18 if source else 0) + pad + 12

    cands = {
        "ur": (x + 34, y - card_h - 26), "ul": (x - card_w - 34, y - card_h - 26),
        "dr": (x + 34, y + 30), "dl": (x - card_w - 34, y + 30),
        "up": (x - card_w / 2, y - card_h - 46), "dn": (x - card_w / 2, y + 46),
        "right": (x + 40, y - card_h / 2), "left": (x - card_w - 40, y - card_h / 2),
    }
    order = [prefer] + [c for c in ("ur", "ul", "dr", "dl", "up", "dn", "right", "left")
                        if c != prefer]

    def overlap(bx0, by0, bx1, by1):
        area = 0.0
        for r in avoid:
            ox = min(bx1, r[2]) - max(bx0, r[0])
            oy = min(by1, r[3]) - max(by0, r[1])
            if ox > 0 and oy > 0:
                area += ox * oy
        return area

    best = None
    for rank, key in enumerate(order):
        bx, by = cands[key]
        off = 0.0
        off += max(0.0, 24 - bx) * 900 + max(0.0, bx + card_w - 1056) * 900
        off += max(0.0, -by) * 900 + max(0.0, by + card_h - (SAFE_Y - 18)) * 900
        score = off + overlap(bx, by, bx + card_w, by + card_h) * 6.0 + rank * 9000.0
        if best is None or score < best[0]:
            best = (score, key, bx, by)
    _, place, bx, by = best
    cx0, cy0 = bx + card_w / 2, by + card_h / 2

    # --- 리더선
    ex = min(max(x, bx + 18), bx + card_w - 18)
    ey = min(max(y, by + 14), by + card_h - 14)
    lay = _layer(img)
    d = ImageDraw.Draw(lay)
    lx = _lerp(x, ex, lead_u)
    ly = _lerp(y, ey, lead_u)
    d.line([(x * k, y * k), (lx * k, ly * k)], fill=P["accent"] + (int(200 * a_in),),
           width=max(1, int(2.0 * k)))
    d.ellipse([(x - 4.6) * k, (y - 4.6) * k, (x + 4.6) * k, (y + 4.6) * k],
              fill=P["accent"] + (int(240 * a_in),), outline=(14, 12, 10, int(200 * a_in)),
              width=max(1, int(1.2 * k)))
    img.alpha_composite(_feather(lay, k))

    w2, h2 = card_w * grow, card_h * grow
    bx2, by2 = cx0 - w2 / 2, cy0 - h2 / 2
    rad_px = 7 * k

    # --- 드롭 섀도 (지도 위에 떠 있다)
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.rounded_rectangle([(bx2 + 4.5) * k, (by2 + 11.0) * k,
                          (bx2 + w2 + 4.5) * k, (by2 + h2 + 11.0) * k],
                         radius=rad_px, fill=(4, 6, 9, int(120 * a_in)))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(7.0 * k)))
    sh2 = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh2).rounded_rectangle([(bx2 + 1.5) * k, (by2 + 3.5) * k,
                                           (bx2 + w2 + 1.5) * k, (by2 + h2 + 3.5) * k],
                                          radius=rad_px, fill=(0, 0, 0, int(90 * a_in)))
    img.alpha_composite(sh2.filter(ImageFilter.GaussianBlur(2.2 * k)))

    # --- 카드 몸체
    lay = _layer(img)
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle([bx2 * k, by2 * k, (bx2 + w2) * k, (by2 + h2) * k], radius=rad_px,
                        fill=tuple(P["bg"]) + (int(250 * a_in),),
                        outline=tuple(P["edge"]) + (int(215 * a_in),), width=max(1, int(1.3 * k)))
    hw, hh = max(1, int(w2 * k)), max(1, int(h2 * k))
    gy = np.linspace(0, 1, hh, dtype=np.float32)[:, None] * np.ones((1, hw), np.float32)
    shade = np.zeros((hh, hw, 4), np.uint8)
    shade[..., 0], shade[..., 1], shade[..., 2] = P["bg2"]
    shade[..., 3] = (gy * 0.32 * a_in * 255).clip(0, 255).astype(np.uint8)
    lay.alpha_composite(Image.fromarray(shade, "RGBA"), (int(bx2 * k), int(by2 * k)))
    img.alpha_composite(_feather(lay, k))

    lay = _layer(img)
    d = ImageDraw.Draw(lay)
    # 종이 결 / 유리 결 — 아주 옅은 노이즈
    rng = np.random.default_rng(9)
    tex = _fbm(hh, hw // 2, rng, cells=(18.0, 26.0), octaves=3, gain=0.6)
    tex = np.repeat(tex, 2, axis=1)
    if tex.shape[1] < hw:
        tex = np.pad(tex, ((0, 0), (0, hw - tex.shape[1])), mode='edge')
    tex = tex[:, :hw]
    ta = (tex - 0.5) * (46 if preset == "parchment" else 26) * a_in
    tex_l = np.zeros((hh, hw, 4), np.uint8)
    tex_l[..., 0], tex_l[..., 1], tex_l[..., 2] = (26, 18, 8) if preset == "parchment" else (255, 255, 255)
    tex_l[..., 3] = np.abs(ta).clip(0, 255).astype(np.uint8)
    tex_im = Image.fromarray(tex_l, "RGBA")
    lay.alpha_composite(tex_im, (int(bx2 * k), int(by2 * k)))
    # 안쪽 금선 + 모서리 장식
    ix0, iy0, ix1, iy1 = bx2 + 8, by2 + 8, bx2 + w2 - 8, by2 + h2 - 8
    d.rounded_rectangle([ix0 * k, iy0 * k, ix1 * k, iy1 * k], radius=4 * k,
                        outline=tuple(P["accent"]) + (int(120 * a_in),), width=max(1, int(1.0 * k)))
    for (cxp, cyp, sx_, sy_) in ((ix0, iy0, 1, 1), (ix1, iy0, -1, 1), (ix0, iy1, 1, -1), (ix1, iy1, -1, -1)):
        d.line([(cxp * k, (cyp + sy_ * 12) * k), (cxp * k, cyp * k), ((cxp + sx_ * 12) * k, cyp * k)],
               fill=tuple(P["accent"]) + (int(210 * a_in),), width=max(1, int(1.6 * k)))
    # 말린 끝단 — 좌우 가장자리의 원통 음영
    for sgn_x in (1, -1):
        edge = bx2 + w2 if sgn_x > 0 else bx2
        for i in range(9):
            u = i / 8.0
            xx = edge - sgn_x * u * 11.0
            bend = math.cos(u * math.pi * 0.5)
            col_a = int((0.55 * bend + 0.10 * u) * 130 * a_in)
            d.line([(xx * k, (by2 + 3) * k), (xx * k, (by2 + h2 - 3) * k)],
                   fill=(30, 20, 10, col_a) if preset == "parchment" else (0, 0, 0, col_a),
                   width=max(1, int(1.4 * k)))
        d.line([((edge - sgn_x * 11.5) * k, (by2 + 3) * k), ((edge - sgn_x * 11.5) * k, (by2 + h2 - 3) * k)],
               fill=(255, 250, 236, int(46 * a_in)) if preset == "parchment" else (210, 226, 246, int(30 * a_in)),
               width=max(1, int(1.0 * k)))
    if preset == "parchment":
        for i in range(int(h2 / 13)):
            yy = by2 + 7 + i * 13
            d.line([(bx2 + 6) * k, yy * k, (bx2 + w2 - 6) * k, (yy + 0.6) * k],
                   fill=(150, 120, 74, int(18 * a_in)), width=1)
    img.alpha_composite(_feather(lay, k))

    # --- 봉 (상·하) + 끝단 캡
    lay = _layer(img)
    d = ImageDraw.Draw(lay)
    rod_h = 9.0 * grow
    for ry_ in (by2 - rod_h * 0.55, by2 + h2 - rod_h * 0.45):
        d.rounded_rectangle([(bx2 - 9) * k, ry_ * k, (bx2 + w2 + 9) * k, (ry_ + rod_h) * k],
                            radius=rod_h * 0.5 * k, fill=tuple(P["rod"]) + (int(248 * a_in),),
                            outline=tuple(P["rod_dk"]) + (int(215 * a_in),), width=max(1, int(1.1 * k)))
        d.line([(bx2 - 5) * k, (ry_ + 1.6) * k, (bx2 + w2 + 5) * k, (ry_ + 1.6) * k],
               fill=(255, 255, 255, int(80 * a_in)), width=max(1, int(1.4 * k)))
        for ex_ in (bx2 - 9, bx2 + w2 + 9):
            d.ellipse([(ex_ - rod_h * 0.42) * k, (ry_ - rod_h * 0.16) * k,
                       (ex_ + rod_h * 0.42) * k, (ry_ + rod_h * 1.16) * k],
                      fill=tuple(P["rod_dk"]) + (int(240 * a_in),))
    img.alpha_composite(_feather(lay, k))

    # --- 인장 (밀랍) — 왼쪽 아래
    seal_r = 12.5 * grow
    # 인장은 카드 아래 왼쪽 모서리에 — 본문 텍스트를 덮지 않게 하단 여백으로 내린다
    sx_, sy_ = bx2 + 17 * grow, by2 + h2 - 17 * grow
    lay = _layer(img)
    d = ImageDraw.Draw(lay)
    for i, rr_ in enumerate((seal_r * 1.18, seal_r)):
        d.ellipse([(sx_ - rr_) * k, (sy_ - rr_ * 0.92) * k, (sx_ + rr_) * k, (sy_ + rr_ * 0.92) * k],
                  fill=(96, 22, 20, int((150 if i == 0 else 235) * a_in)))
    d.ellipse([(sx_ - seal_r) * k, (sy_ - seal_r * 0.92) * k, (sx_ + seal_r) * k, (sy_ + seal_r * 0.92) * k],
              outline=(56, 10, 10, int(210 * a_in)), width=max(1, int(1.2 * k)))
    d.arc([(sx_ - seal_r * 0.72) * k, (sy_ - seal_r * 0.66) * k,
           (sx_ + seal_r * 0.72) * k, (sy_ + seal_r * 0.66) * k], 200, 340,
          fill=(226, 120, 96, int(150 * a_in)), width=max(1, int(1.5 * k)))
    star = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        rr_ = seal_r * (0.46 if i % 2 == 0 else 0.19)
        star.append(((sx_ + math.cos(ang) * rr_) * k, (sy_ + math.sin(ang) * rr_ * 0.92) * k))
    d.polygon(star, fill=(238, 206, 150, int(220 * a_in)))
    img.alpha_composite(_feather(lay, k))

    # --- 텍스트
    lay = _layer(img)
    tx = bx2 + pad * grow + 4
    _draw_text(lay, speaker.upper(), tx, by2 + pad * grow + 15, 19.0 * grow, CINZEL,
                  P["speaker"], k, tracking=0.16, alpha=a_in, stroke=0.0)
    d.line([(tx * k, (by2 + pad * grow + 9) * k), ((tx + 26 * grow) * k, (by2 + pad * grow + 9) * k)],
           fill=tuple(P["accent"]) + (int(230 * a_in),), width=max(1, int(1.7 * k)))
    ty = by2 + pad * grow + head_h + 14
    for i, ln in enumerate(lines):
        _draw_text(lay, ln, tx, ty + i * line_h, quote_size * grow, SERIF, P["ink"], k,
                      tracking=0.0, alpha=a_in, shadow=(preset == "dark"))
    d.line([(tx * k, (by2 + pad * grow + 44) * k),
            ((tx + 58 * grow) * k, (by2 + pad * grow + 44) * k)],
           fill=tuple(P["accent"]) + (int(70 * a_in),), width=max(1, int(0.9 * k)))
    if source:
        _draw_text(lay, source.upper(), bx2 + w2 - pad * grow, by2 + h2 - pad * grow - 18,
                      16.0 * grow, CINZEL, P["source"], k, tracking=0.18, anchor="rt",
                      alpha=a_in * 0.95)
    img.alpha_composite(_feather(lay, k))

    rect = (round(bx2, 1), round(by2, 1), round(bx2 + w2, 1), round(by2 + h2, 1))
    if info is not None:
        info.update(kind="scroll_callout", t=round(t, 3), preset=preset, placement=place,
                    rect=rect, anchor=[x, y], lines=len(lines), rects=[rect])
    return img


# ================================================================ 인용 카드 프리셋
_PRESETS = {
    "parchment": dict(bg=(238, 224, 194), bg2=(224, 207, 172), edge=(150, 118, 72),
                      ink=(46, 35, 22), speaker=(120, 82, 34), accent=(168, 124, 58),
                      source=(122, 96, 60), rod=(206, 186, 152), rod_dk=(148, 120, 82)),
    "dark": dict(bg=(20, 25, 33), bg2=(15, 19, 26), edge=(72, 84, 98),
                 ink=(244, 238, 224), speaker=(232, 190, 124), accent=(198, 158, 96),
                 source=(150, 158, 170), rod=(52, 60, 70), rod_dk=(24, 30, 38)),
}
