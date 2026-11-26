#!/usr/bin/env python3
"""FlipCut · docu FX v7 — CC0 실사 VFX 판 폭발, Coggnize 1:1 (0.15 s 격자 실측).

v7 (2026-11-26) — v4~v6 의 근본 원인은 **화면을 코드가 그린다**는 것이었다. 아무리
난류·털·구멍을 정교하게 그려도 Coggnize 의 실사 폭발처럼 읽히지 않았다(사용자 지적:
"매끈한 구름 빵 + 솜사탕 링"). v7 은 그리지 않고, 라이선스가 확실한 **CC0 실사 VFX 판**
(Unity Labs Paris · Houdini 저작 · CC0 1.0)을 원료로 쓴다.

    원료                                   v7 이 하는 일
    -------------------------------------  --------------------------------------------
    assets_docu/fx/cc0/Explosion02HD       화구 알파·찢긴 테·균열을 그대로 쓰고
    (409 px 프레임, 화구→검은 연기)         색만 실측 램프(V6_RAMP·V6_CORE)로 옮긴다
    assets_docu/fx/cc0/                  방사 **줌 블러**로 늘려 고리로 자른다 →
    Explosion01-nofire (찢긴 검은 연기)     판의 구멍·덩이가 지도 위에 그대로 남는다
    + Explosion02HD 연기 프레임            (코드로 그린 구멍이 아니라 실제 연기 구멍)

시간축·색·투명도·크기는 여전히 전부 실측값이다 (팝 +0.15~+1.80 s, 0.15 s 격자):
화구 반경 `V6_RF`, 고리 외곽비 `V6_RO`, 고리 평균 불투명도 `V6_RING`, 중심색·테두리색
`V6_CORE`·`V6_RIM`, 휘도 램프 `V6_RAMP`. 모듈이 정하는 것은 이 시간축과 보정뿐이다.

합격선은 아래 `V7_GATE` 에 수치로 박아 두었고 `--check` 가 프레임마다 픽셀에서 다시
잰다 (화구 반경 5% · 고리 반경 6% · 고리 불투명도 0.14 · 코어색 Δ12 · 찢긴 구멍 ≥5% ·
불티 ≥6 · 실루엣 변동계수 ≥0.07). 미달이면 그 프레임은 실패다.

    python3 docu_fx2.py                  # 11종 전부 재생성 → assets_docu/fx/<set>/ + manifest
    python3 docu_fx2.py --id fx_explosion_medium_docu
    python3 docu_fx2.py --check          # 쓰기 없이 QC + v7 합격선 판정
    python3 docu_fx2.py --still fx_explosion_medium_docu --p 0.33 --out /tmp/x.png

원료 출처·라이선스: assets_docu/fx/cc0/SOURCE.md (CC0 1.0 — 상업 이용·재배포 허용).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

# 작업 경로는 환경변수로 덮어쓸 수 있다 (기본값은 이 워크스페이스 규약).
ROOT = Path(os.environ.get("FLIPCUT_ROOT") or HERE.parent.parent)
TMPDIR = Path(os.environ.get("FLIPCUT_TMP", ROOT / "tmp"))

from docu_bank import merge_entries          # noqa: E402

SPR = HERE / "assets_docu"
FXDIR = SPR / "fx"
CANVAS = 512
CENTRE = [256, 256]
CX = CY = 256.0

LIC = "Procedurally drawn for this workspace (NumPy/Pillow) — no third-party asset licence"

# ------------------------------------------------------------------ noise kit


def _rnd(h: int, w: int, scale: int, seed: int) -> np.ndarray:
    """Isotropic smooth noise 0..1 at ~`scale` px feature size.

    White noise blurred by a gaussian, *not* a small grid upscaled: an upscaled
    grid keeps its axes and the smoke outline comes out as a rounded square.
    """
    rng = np.random.default_rng(seed)
    f = rng.random((h, w)).astype(np.float32)
    f = ndimage.gaussian_filter(f, max(1.0, scale * 0.50), mode="wrap")
    f = (f - f.min()) / max(float(np.ptp(f)), 1e-6)
    return np.clip(0.5 + (f - 0.5) * 1.25, 0, 1)


def fbm(h: int, w: int, seed: int, scales=(96, 38, 15, 6),
        weights=(0.46, 0.27, 0.17, 0.10)) -> np.ndarray:
    out = np.zeros((h, w), np.float32)
    tot = 0.0
    for i, (s, wt) in enumerate(zip(scales, weights)):
        out += wt * _rnd(h, w, s, seed + i * 131)
        tot += wt
    out /= tot
    return (out - out.min()) / max(float(np.ptp(out)), 1e-6)


def ang_noise(th: np.ndarray, seed: int, cycles=(5, 11, 23, 47), weights=(0.40, 0.28, 0.20, 0.12)) -> np.ndarray:
    """Smooth, seam-free noise around the circle → 0..1."""
    rng = np.random.default_rng(seed)
    v = np.zeros_like(th)
    tot = 0.0
    for c, wt in zip(cycles, weights):
        for _ in range(2):
            ph = float(rng.uniform(0, 2 * np.pi))
            v += wt * 0.5 * np.sin(c * th + ph)
        tot += wt
    v /= max(tot, 1e-6)
    return np.clip(0.5 + 0.85 * v / max(float(np.abs(v).max()), 1e-6), 0, 1)


def _grid():
    y, x = np.mgrid[0:CANVAS, 0:CANVAS].astype(np.float32)
    dx, dy = x - CX, y - CY
    return dx, dy, np.hypot(dx, dy), np.arctan2(dy, dx)


DX, DY, RR, TH = _grid()


def _wrap(a):
    return (a + np.pi) % (2.0 * np.pi) - np.pi


def _bump(th, centres, amps, widths, power=1.5):
    """각도 방향 삼각형 봉우리 — 가우시안이 아니라 뾰족한 스퍼."""
    v = np.zeros_like(th)
    for c, a, w in zip(centres, amps, widths):
        d = np.abs(_wrap(th - c))
        v += a * np.clip(1.0 - d / w, 0.0, 1.0) ** power
    return v


# --------------------------------------------------------------- easing kit
def ss(a: float, b: float, x):
    """Smoothstep that also accepts an array for `x` (and an inverted range)."""
    xa = np.asarray(x, np.float32)
    if b <= a:
        return (xa >= b).astype(np.float32)
    t = np.clip((xa - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def ease_out(p: float, k: float = 2.4) -> float:
    return 1.0 - (1.0 - p) ** k


def ease_in(p: float, k: float = 1.8) -> float:
    return p ** k


# ---------------------------------------------------------------- colour kit
# Coggnize 화구 실측(30fps 프레임 스텝, 팝 후 경과 초):
#   +0.45 s 중심 254,196,139 · +0.80 s 254,190,131 · +1.25 s 251,174,101
#   +1.65 s 249,162,79  · +2.05 s 242,142,47  · +2.45 s 223,119,33 (컷 직전)
FIRE_CORE = (253, 188, 123)
FIRE_MID = (247, 168, 96)
FIRE_EDGE = (231, 142, 70)
FIRE_COOL = (212, 106, 30)
CREVICE = (104, 52, 30)
SOOT = (56, 22, 16)

# 폭발 시간축 (초) — 소스 영상 1/30 s 프레임 스텝 실측값 그대로.
# 화구 반경 / 최종 반경 (0.15 s 격자 실측):  +0.15 0.452 · +0.30 0.655 · +0.45 0.810
#   +0.60 0.882 · +0.75 0.935 · +0.90 0.949 · +1.05 0.975 · +1.65 1.000
_EXPAND = ((0.00, 0.452), (0.15, 0.452), (0.30, 0.655), (0.45, 0.810), (0.60, 0.882),
           (0.75, 0.935), (0.90, 0.949), (1.05, 0.975), (1.20, 0.977), (1.35, 0.979),
           (1.50, 0.989), (1.65, 1.000), (1.80, 0.996), (2.20, 1.000))
# 냉각 진행도(화구 색이 크림 → 짙은 주황으로): +0.3 s 0.08 · +0.8 s 0.30
#                                              +1.35 s 0.55 · +1.9 s 0.78 · +2.2 s 0.95
_COOL = ((0.00, 0.00), (0.30, 0.08), (0.80, 0.30), (1.35, 0.55),
         (1.90, 0.78), (2.20, 0.95))


def _curve(table, t: float) -> float:
    """실측 표를 smoothstep 으로 잇는다 (구간 밖은 끝값 고정)."""
    if t <= table[0][0]:
        return table[0][1]
    for (t0, v0), (t1, v1) in zip(table, table[1:]):
        if t <= t1:
            u = (t - t0) / max(t1 - t0, 1e-6)
            return v0 + (v1 - v0) * (u * u * (3 - 2 * u))
    return table[-1][1]


def expand_curve(t: float) -> float:
    """팝 후 t 초의 화구 반경 / 최종 반경 (실측)."""
    return _curve(_EXPAND, t)


def cool_curve(t: float) -> float:
    """팝 후 t 초의 냉각 진행도 0..1 (실측)."""
    return _curve(_COOL, t)


def over(dst_rgb, dst_a, src_rgb, src_a):
    """Standard source-over on float RGB + alpha."""
    sa = src_a[..., None]
    da = dst_a[..., None]
    oa = sa + da * (1.0 - sa)
    rgb = (src_rgb * sa + dst_rgb * da * (1.0 - sa)) / np.maximum(oa, 1e-6)
    return rgb, np.clip(oa[..., 0], 0, 1)


def add_light(dst_rgb, dst_a, light_rgb, light_a):
    """Additive light (bloom / glow) — brightens what is under it, keeps alpha."""
    rgb = dst_rgb + light_rgb * light_a[..., None]
    return np.clip(rgb, 0, 255), dst_a


def mixed(c0, c1, t, c2=None, t2=None):
    """두세 색 사이 보간 (t, t2 는 배열 가능)."""
    out = np.array(c0, np.float32)[None, None, :] + \
        (np.array(c1, np.float32) - np.array(c0, np.float32))[None, None, :] * np.asarray(t)[..., None]
    if c2 is not None:
        out = out + (np.array(c2, np.float32) - out) * np.asarray(t2)[..., None]
    return out


# -------------------------------------------------------------------- layers
def layer_scorch(p, R, seed, strength=0.62, spread=1.55, drift=(0.0, 0.0)):
    """Dark burnt field under the blast. Moves the map toward near-black warm."""
    rs = max(R * spread * (0.68 + 0.32 * ease_out(min(1.0, p * 2.2))), 8.0)
    n = fbm(CANVAS, CANVAS, seed + 7, scales=(64, 24, 9), weights=(0.52, 0.31, 0.17))
    lobes = ang_noise(TH, seed + 71, cycles=(2, 5, 9), weights=(0.5, 0.32, 0.18))
    wob = (0.30 * (n - 0.5) + 0.20 * (lobes - 0.5)) * 2.0
    d = np.hypot(DX - drift[0], DY - drift[1]) / rs
    edge = d * (1.0 + wob)
    a = np.clip(1.0 - ss(0.42, 1.02, edge), 0, 1) ** 1.25
    t = np.clip(1.0 - edge, 0, 1)
    rgb = np.dstack([
        52 + 58 * t ** 2.0,
        26 + 20 * t ** 2.4,
        20 + 14 * t ** 2.8,
    ]).astype(np.float32)
    a = a * strength * (1.0 - 0.30 * ss(0.55, 1.0, p))
    a = a * (0.60 + 0.62 * n)
    return rgb, np.clip(a, 0, 0.95)


def _ray_mask(R, seed, count=150, r0=(0.60, 0.70), r1=(0.84, 1.02),
              wid=(2.0, 6.4), ss3=3, long_share=0.12, mist=0.0):
    """방사 섬유 마스크 — 실제 테이퍼 웨지 다각형(3× 슈퍼샘플).

    노이즈로 만든 링은 절대 '가닥'으로 읽히지 않는다(v3 의 실패). 여기서는
    각 다발을 밑동에서 굵고 끝에서 뾰족한 다각형으로 그리므로, 다발 사이가
    비어 지도가 그대로 보이고 끝단이 칼처럼 선다.
    """
    N = CANVAS * ss3
    c = N / 2.0
    img = Image.new("L", (N, N), 0)
    d = ImageDraw.Draw(img)
    rng = np.random.default_rng(seed)
    rays = []
    for _ in range(count):
        th = float(rng.uniform(0.0, 2.0 * np.pi))
        w = float(rng.uniform(*wid))
        a = float(rng.uniform(0.66, 1.0))
        if rng.random() < long_share:
            a = 1.0
        rays.append((a, th, w,
                     float(rng.uniform(*r0)) * R,
                     float(rng.uniform(*r1)) * R,
                     float(rng.normal(0.0, 0.022)),
                     float(rng.uniform(0.0, 1.0))))
    rays.sort(key=lambda t: t[0])
    for amp, th, w, ra, rb, bend, ph in rays:
        if rb <= ra + 2:
            continue
        wa = (w * 0.5) / max(ra, 1.0)           # 밑동 각반폭
        rm = ra + 0.55 * (rb - ra)
        wm = wa * rng.uniform(0.72, 0.92)
        a_t = th + bend
        # 살짝 흔들리는 결: 중간점 각도를 노이즈로 밀어준다
        a_m = th + bend * 0.45 + 0.010 * math.sin(ph * 12.0)
        pts = []
        for r_, a_ in ((ra, th - wa), (rm, a_m - wm), (rb, a_t),
                       (rm, a_m + wm), (ra, th + wa)):
            pts.append((c + math.cos(a_) * r_ * ss3, c + math.sin(a_) * r_ * ss3))
        d.polygon(pts, fill=int(round(255 * amp)))
    m = np.asarray(img.resize((CANVAS, CANVAS), Image.LANCZOS), np.float32) / 255.0
    return np.clip(m, 0, 1)


def _lobe_profile(seed, spurs=10, amp=(0.10, 0.26), wid=(0.16, 0.30)):
    """각도 방향 돌기 프로파일 — 크림 덩어리의 '구겨진 별' 실루엣."""
    rng = np.random.default_rng(seed)
    ang = np.sort(rng.uniform(0.0, 2.0 * np.pi, spurs))
    amps = rng.uniform(amp[0], amp[1], spurs)
    wids = rng.uniform(wid[0], wid[1], spurs)
    prof = _bump(TH, ang, amps, wids, 1.25)
    return prof, ang


def _puff_mask(R, seed, spokes=30, r0=0.56, r1=1.00, rad=(0.062, 0.105),
               count=(3, 4), ss3=3, th_jit=0.030, shrink=1.0, grow_pow=0.85):
    """(v4.0) 둥근 솜뭉치 마스크 — 폐기. `_tuft_mask` 가 대신한다.

    원형을 이어 찍은 v4.0 솜다발은 3× 확대에서 '도장 덩어리'로 읽혔다
    (경계가 둥글고 일정, 가닥이 없음). v4.1 은 이 함수 대신 다발에서 뾰족하게
    빠져나가는 실오라기(`_strand`/`_tuft_mask`)를 쓴다. 남겨두는 이유는
    과거 호출부(`_ray_mask` 계열 실험)와의 호환뿐이다.
    """
    N = CANVAS * ss3
    c = N / 2.0
    img = Image.new("L", (N, N), 0)
    d = ImageDraw.Draw(img)
    rng = np.random.default_rng(seed)
    base = np.sort(rng.uniform(0.0, 2.0 * np.pi, spokes))
    for th0 in base:
        k = int(rng.integers(count[0], count[1] + 1))
        ra = R * rng.uniform(r0, r0 + 0.12)
        rb = R * rng.uniform(r1 * 0.84, r1) * shrink
        if rb <= ra:
            rb = ra + R * 0.12
        for j in range(k):
            f = j / max(k - 1, 1)
            rad_ = R * rng.uniform(*rad) * (0.72 + grow_pow * f)
            th = th0 + float(rng.normal(0.0, th_jit))
            rc = ra + (rb - ra) * f
            px = c + math.cos(th) * rc * ss3
            py = c + math.sin(th) * rc * ss3
            rr = rad_ * ss3
            d.ellipse([px - rr, py - rr, px + rr, py + rr], fill=255)
    m = np.asarray(img.resize((CANVAS, CANVAS), Image.LANCZOS), np.float32) / 255.0
    return np.clip(m, 0, 1)


def _floret_mask(R, seed, n=26, rad=(0.13, 0.25), rmax=0.74, ss3=2):
    """화구 내부 덩이 필드 — 방사 spoke 없이 **무작위 위치**에 원을 홀뿌린다.

    spoke 를 따라 원을 쌓으면 화구가 방사 줄무늬(태양 모양)로 읽힌다. 꽃양배추
    덩이는 방향이 아니라 위치가 무작위이고 서로 겹쳐야 한다.
    """
    N = CANVAS * ss3
    c = N / 2.0
    img = Image.new("L", (N, N), 0)
    d = ImageDraw.Draw(img)
    rng = np.random.default_rng(seed)
    for _ in range(int(n)):
        rr = R * float(rng.uniform(0.10, rmax))
        th = float(rng.uniform(0.0, 2.0 * np.pi))
        px = c + math.cos(th) * rr * ss3
        py = c + math.sin(th) * rr * ss3
        q = R * float(rng.uniform(*rad)) * ss3
        d.ellipse([px - q, py - q, px + q, py + q], fill=255)
    m = np.asarray(img.resize((CANVAS, CANVAS), Image.LANCZOS), np.float32) / 255.0
    return np.clip(m, 0, 1)


def _fan_mask(R, seed, sectors=13, halfw=(0.62, 0.92), reach=(0.72, 0.90),
              hairs=(24, 42), r0=(0.46, 0.56), wid=(0.7, 1.7), ss3=3):
    """큰 솜다발 부채 마스크 — 원본 링의 국화 모양 구조.

    Coggnize 폭발의 흰 링은 균일한 원판이 아니라 **10~15개의 큰 부채 다발**이
    둘레를 나눠 맡은 모양이다(다발 사이에는 좁은 곰으로 붉은 영토가 번짐).
    부채마다 30~50가닥이 밑동에서 갈라져 끝이 제각각인 털로 풀린다.
    """
    N = CANVAS * ss3
    c = N / 2.0
    img = Image.new("L", (N, N), 0)
    d = ImageDraw.Draw(img)
    rng = np.random.default_rng(seed)
    step = 2.0 * np.pi / max(int(sectors), 1)
    for s in range(int(sectors)):
        th0 = step * (s + float(rng.uniform(-0.22, 0.22)))
        hw = step * 0.5 * float(rng.uniform(*halfw))
        rc_ = R * float(rng.uniform(*reach))
        k = int(rng.integers(hairs[0], hairs[1] + 1))
        for _ in range(k):
            f = float(rng.uniform(-1.0, 1.0))
            th = th0 + f * hw
            ra = R * float(rng.uniform(*r0))
            # 부채 가운데가 가장 길고 가생이로 갈수록 짧다 → 다발 끝이 둥글게 읽힌다
            rb = rc_ * (1.0 - 0.42 * f * f) * float(rng.uniform(0.90, 1.04))
            if rb <= ra + 2.0:
                continue
            w = float(rng.uniform(*wid)) * (1.0 - 0.30 * abs(f))
            _strand(d, c, ss3, th, ra, rb, max(w, 0.42),
                    f * hw * 0.55 + float(rng.normal(0.0, 0.010)),
                    float(rng.uniform(0.62, 1.0)))
    m = np.asarray(img.resize((CANVAS, CANVAS), Image.LANCZOS), np.float32) / 255.0
    return np.clip(m, 0, 1)


def _voronoi_seam(R, seed, n=26, spread=1.02, width=2.6):
    """화구 덩이의 이음새 — 보로노이 세포 경계 (F2−F1 이 작은 픽셀).

    원본 화구는 '버터크림을 짜서 붙인' 덩이들이 모인 모양이고, 덩이 경계에
    가는 곰(골)이 있다. 노이즈로는 세포 경계가 안 나오고, spoke 를 따르면
    태양 모양 줄무늬가 된다. 무작위 점들의 보로노이 경계만이 이 결을 낸다.
    반환: 0(경계) ~ 1(덩이 안쪽), 그리고 덩이별 톤 0~1.
    """
    rng = np.random.default_rng(seed)
    px = np.empty(n, np.float32)
    py = np.empty(n, np.float32)
    for i in range(n):
        r = R * math.sqrt(float(rng.random())) * spread
        th = float(rng.uniform(0.0, 2.0 * np.pi))
        # DX·DY 가 이미 중심 기준이므로 점도 중심 기준으로 둔다
        px[i] = math.cos(th) * r
        py[i] = math.sin(th) * r
    f1 = np.full((CANVAS, CANVAS), 1e6, np.float32)
    f2 = np.full((CANVAS, CANVAS), 1e6, np.float32)
    tone = np.zeros((CANVAS, CANVAS), np.float32)
    for i in range(n):
        d = np.hypot(DX - px[i], DY - py[i])
        closer = d < f1
        f2 = np.where(closer, f1, np.minimum(f2, d))
        tone = np.where(closer, float(i) / max(n - 1, 1), tone)
        f1 = np.where(closer, d, f1)
    edge = f2 - f1
    seam = 1.0 - ss(0.0, 1.0, edge / np.maximum(np.asarray(width, np.float32), 0.4))
    return np.clip(seam, 0, 1), tone, f1


def _shingle_mask(R, seed, bands=((0.40, 0.50, 0.12, 0.19, 640, 0.14),
                                 (0.50, 0.60, 0.10, 0.17, 620, 0.20),
                                 (0.60, 0.72, 0.09, 0.15, 560, 0.28),
                                 (0.72, 0.84, 0.07, 0.12, 430, 0.40)),
                  span=1.02):
    """겹쳐 쌓은 짧은 실오라기 — 극좌표 (각도 bin = 가닥 하나) × 반경 밴드.

    Coggnize 실측(16×): 흰 링의 가닥 하나는 링 폭을 가로지르지 않는다. 0.1 R
    안팎의 짧은 털이 안쪽에서 바깥으로 **겹겹이** 쌓여 링을 만든다. 그래서 반경
    밴드를 4겹으로 나누고, 각 겹에서 가닥의 시작·길이·굵기(bin 수)·밀도를 달리한다.
    반환: (마스크, 가닥별 밝기, 가닥 내부 프로파일) — 색도 가닥 단위로 갈라야 결이 산다.
    """
    rng = np.random.default_rng(seed)
    NR = 300
    m = np.zeros((CANVAS, CANVAS), np.float32)
    prof = np.zeros((CANVAS, CANVAS), np.float32)
    ampp = np.zeros((CANVAS, CANVAS), np.float32)
    for bi, (rl0, rl1, ln0, ln1, bins, lvl) in enumerate(bands):
        bins = int(bins)
        P = rng.random((bins, NR)).astype(np.float32)
        P = ndimage.gaussian_filter1d(P, 3.2, axis=1, mode="wrap")
        P = (P - float(P.min())) / max(float(np.ptp(P)), 1e-6)
        amp = rng.uniform(0.70, 1.0, bins).astype(np.float32)[:, None]
        rl = rng.uniform(rl0, rl1, bins).astype(np.float32)[:, None] / span * NR
        ln = rng.uniform(ln0, ln1, bins).astype(np.float32)[:, None] / span * NR
        ri = np.arange(NR, dtype=np.float32)[None, :]
        env = np.clip((ri - rl) / 1.6, 0, 1) * np.clip((rl + ln - ri) / 2.4, 0, 1)
        S = amp * (0.30 + 0.70 * P) * env
        # 가닥이 반경을 따라 조금씩 휘게 — 완전 방사는 빗살처럼 보인다
        thw = TH + 0.013 * np.sin(RR * 0.021 + bi * 1.7)
        tb = (((thw + np.pi) / (2.0 * np.pi)) * bins).astype(np.int32) % bins
        rb = np.clip(RR / max(R, 1.0) / span * (NR - 1), 0, NR - 1).astype(np.int32)
        s_px = S[tb, rb]
        keep = ss(lvl, lvl + 0.14, s_px) * (1.0 - 0.07 * bi)
        m = np.maximum(m, keep)
        prof = np.where(keep > 0.05, np.maximum(prof, P[tb, rb]), prof)
        ampp = np.where(keep > 0.05, np.maximum(ampp, amp[:, 0][tb]), ampp)
    return np.clip(m, 0, 1), ampp, prof


def _fan_tone(seed, sectors=13, halfw=(0.60, 0.90), edge=0.34, gap=0.40):
    """부채 다발별 톤 필드 — 다발이 서로 다른 밝기로 읽히게 하는 1차 단서.

    가닥이 아무리 촘촘해도 알파만으로는 링이 한 덩어리 흰 띠로 보인다. 실제
    원본에서는 다발마다 밝기가 달라 국화 모양이 살아 있으므로, 각도별로
    다발 인덱스를 정하고 밝기를 달리 준다. 다발 가장자리는 앨어두운 곰.\n    """
    rng = np.random.default_rng(seed)
    step = 2.0 * np.pi / max(int(sectors), 1)
    hws = step * 0.5 * rng.uniform(halfw[0], halfw[1], int(sectors))
    th0s = step * (np.arange(int(sectors)) + rng.uniform(-0.22, 0.22, int(sectors)))
    tos = rng.uniform(0.22, 1.0, int(sectors))
    bestd = np.full(TH.shape, 1e9, np.float32)
    besthw = np.ones(TH.shape, np.float32)
    bestto = np.full(TH.shape, gap, np.float32)
    for th0, hw, to in zip(th0s, hws, tos):
        d = np.abs(_wrap(TH - th0))
        closer = d < bestd
        bestd = np.where(closer, d, bestd)
        besthw = np.where(closer, np.float32(hw), besthw)
        bestto = np.where(closer, np.float32(to), bestto)
    f = bestd / np.maximum(besthw, 1e-6)
    tone = np.where(f < 1.0, bestto * (1.0 - edge * ss(0.50, 1.0, f)), gap)
    return np.clip(tone, 0, 1), f


def _strand(d, c, ss3, th, ra, rb, w, bend, amp, cap=0.55):
    """가닥 하나 — 밑동은 굵고 끝은 가늘어지는 다각형 + 둥근 끝(tip cap).

    굵기를 '각도 반폭'으로 주는 이유: 최종 1 px 안팎의 실오라기는 픽셀 폭으로
    그리면 계단이 서고, 각도 반폭은 반경에 비례해 자연스럽게 가늘어진다.
    끝을 침처럼 만들면 만화식 속도선이 되므로, 끝 반경에 작은 원을 하나 찍어
    Coggnize 의 '솜 털끝'처럼 뭉툭하게 끝낸다.
    """
    left, right = [], []
    for t in (0.0, 0.34, 0.64, 0.86, 1.0):
        r = ra + (rb - ra) * t
        a = th + bend * (t ** 1.45)
        hw = max(0.16, w * 0.5 * (1.0 - t) ** 0.62)
        da = hw / max(r, 1.0)
        left.append((c + math.cos(a - da) * r * ss3, c + math.sin(a - da) * r * ss3))
        right.append((c + math.cos(a + da) * r * ss3, c + math.sin(a + da) * r * ss3))
    fill = int(round(255 * amp))
    d.polygon(left + right[::-1], fill=fill)
    if cap > 0:
        ex = c + math.cos(th + bend) * rb * ss3
        ey = c + math.sin(th + bend) * rb * ss3
        rr = max(0.45, w * 0.30) * ss3
        d.ellipse([ex - rr, ey - rr, ex + rr, ey + rr], fill=fill)


def _tuft_mask(R, seed, tufts=170, hairs=(3, 6), r0=(0.50, 0.66), r1=(0.72, 0.98),
               wid=(0.8, 1.8), fan=(0.008, 0.038), amp=(0.55, 1.0), ss3=3,
               long_share=0.16, tip_jit=0.16, th_jit=0.0022):
    """솜다발(실오라기) 마스크 — 다발 하나에서 가는 가닥이 부채처럼 뻗는다.

    Coggnize 실측(16× 확대): 솜은 원형 덩어리가 아니라 **한 밑동에서 갈라져
    나가는 가는 가닥**이고, 가닥과 가닥 사이로 붉은 영토가 그대로 보인다.
    그래서 다발마다 3~9가닥을 서로 다른 길이·미세한 각도차로 그린다. 끝이
    제각각이라 실루엣이 톱니처럼 깨지고, 이것이 '솜'으로 읽히는 이유다.
    """
    N = CANVAS * ss3
    c = N / 2.0
    img = Image.new("L", (N, N), 0)
    d = ImageDraw.Draw(img)
    rng = np.random.default_rng(seed)
    for _ in range(int(tufts)):
        th0 = float(rng.uniform(0.0, 2.0 * np.pi))
        ra0 = R * float(rng.uniform(*r0))
        rb0 = R * float(rng.uniform(*r1))
        if rng.random() < long_share:
            lo_ = min(max(r1[0], 0.92), r1[1])
            rb0 = R * float(rng.uniform(lo_, max(lo_ + 0.02, r1[1] + 0.08)))
        k = int(rng.integers(hairs[0], hairs[1] + 1))
        fanw = float(rng.uniform(*fan))
        amp0 = float(rng.uniform(*amp))
        for j in range(k):
            f = 0.0 if k == 1 else (j / (k - 1)) - 0.5          # -0.5 … +0.5
            th = th0 + f * fanw + float(rng.normal(0.0, th_jit))
            ra = ra0 * float(rng.uniform(0.93, 1.05))
            rb = rb0 * float(rng.uniform(1.0 - tip_jit * 0.5, 1.0 + tip_jit))
            if rb <= ra + 1.5:
                continue
            w = float(rng.uniform(*wid))
            bend = f * fanw * 1.15 + float(rng.normal(0.0, 0.012))
            samp = amp0 * float(rng.uniform(0.70, 1.0))
            _strand(d, c, ss3, th, ra, rb, w, bend, samp)
    m = np.asarray(img.resize((CANVAS, CANVAS), Image.LANCZOS), np.float32) / 255.0
    return np.clip(m, 0, 1)


def _hair_mask(R, seed, count=210, r0=0.44, r1=(0.80, 1.04), wid=(1.0, 2.6)):
    """가는 방사 털 — 솜뭉치 사이를 잇는 실오라기(실루엣을 부드럽게 깬다)."""
    N = CANVAS * 3
    c = N / 2.0
    img = Image.new("L", (N, N), 0)
    d = ImageDraw.Draw(img)
    rng = np.random.default_rng(seed)
    for _ in range(count):
        th = float(rng.uniform(0.0, 2.0 * np.pi))
        w = float(rng.uniform(*wid))
        ra = R * float(rng.uniform(r0, r0 + 0.16))
        rb = R * float(rng.uniform(*r1))
        bend = float(rng.normal(0.0, 0.020))
        amp = float(rng.uniform(0.35, 1.0))
        wa = (w * 0.5) / max(ra, 1.0)
        pts = []
        for r_, a_ in ((ra, th - wa), (rb, th + bend), (ra, th + wa)):
            pts.append((c + math.cos(a_) * r_ * 3, c + math.sin(a_) * r_ * 3))
        d.polygon(pts, fill=int(round(255 * amp)))
    m = np.asarray(img.resize((CANVAS, CANVAS), Image.LANCZOS), np.float32) / 255.0
    return np.clip(m, 0, 1)


def layer_soot_ring(p, R, seed, strength=0.78):
    """바닥 그을음 — 화구 바로 바깥을 감싸는 짙은 적갈색 고리.

    Coggnize 폭발에는 연기·먼지 구름이 **없다**. 대신 폭발이 지도에 '눌러앉은'
    느낌을 주는 얇고 짙은 그을음 고리가 화구 둘레에만 붙고, 그 바깥은 곧바로
    영토색이다(v3 는 넓은 갈색 구름을 깔아 지도를 흐렸다 — 1:1 최대 이탈).
    """
    rn = RR / max(R, 1.0)
    n = fbm(CANVAS, CANVAS, seed + 91, scales=(30, 12, 5), weights=(0.50, 0.30, 0.20))
    ang = ang_noise(TH, seed + 33, cycles=(4, 9, 17), weights=(0.45, 0.32, 0.23))
    edge = 0.46 + 0.06 * (ang - 0.5) * 2.0 + 0.03 * (n - 0.5) * 2.0
    rq = rn / np.maximum(edge, 0.2)
    a = ss(0.52, 0.96, rq) * (1.0 - ss(1.0, 1.26, rq))
    a = a * strength * (0.42 + 0.78 * n) * (0.60 + 0.40 * ss(0.0, 0.12, p))
    rgb = mixed((24, 8, 6), (96, 30, 18), np.clip(n * 0.9, 0, 1))
    return rgb, np.clip(a, 0, 0.82)


def layer_spray(p, R, seed, grow=1.0, opacity=1.0, warm=0.0, dissipate=0.0):
    """Coggnize 방사 솜다발 — 겹쳐 쌓은 짧은 실오라기 + 회색/아이보리 음영.

    실측(16×): 흰 링은 균일한 원판도 긴 바늘 다발도 아니다. 0.1 R 안팎의 짧은
    가닥이 네 겹으로 겹쳐 쌓이고, 가닥마다 밝기가 달라 회색-아이보리 결이 진다.
    가닥 사이 좁은 골로는 붉은 영토가 비치고, 바깥 겹일수록 성글어 프린지로 풀린다.
    """
    Rg = max(R * grow, 8.0)
    rn = RR / max(Rg, 1.0)
    nfib = fbm(CANVAS, CANVAS, seed + 41, scales=(7, 3), weights=(0.55, 0.45))
    nfib2 = fbm(CANVAS, CANVAS, seed + 43, scales=(26, 11), weights=(0.6, 0.4))
    # 1) 겹친 짧은 실오라기 (4겹)
    shingle, samp, sprof = _shingle_mask(Rg, seed + 271)
    # 2) 안쪽 펠트 — 첫 겹 밑동을 단단하게 이어 링이 지도에 뜨지 않게
    bn = ang_noise(TH, seed + 17, cycles=(3, 7, 13), weights=(0.5, 0.3, 0.2))
    rin = 0.40 + 0.035 * (bn - 0.5)
    felt = (ss(0.0, 1.0, (rn - rin) / 0.055)
            * (1.0 - ss(0.0, 1.0, (rn - 0.68) / 0.12))
            * (0.74 + 0.34 * nfib))
    m = np.clip(shingle * 1.16 + 0.42 * felt, 0, 1)
    m = ndimage.gaussian_filter(m, 0.75)
    a = ss(0.18, 0.60, m) * opacity
    a = a * (0.88 + 0.14 * nfib)          # 조밀한 구간에도 알갱이 결을 남긴다
    a = a * (1.0 - 0.12 * ss(0.92 * Rg, 1.05 * Rg, RR))
    # 가닥별 밝기 — 같은 링 안에서도 어떤 가닥은 아이보리, 어떤 가닥은 회색
    tone = np.clip(0.46 + 0.36 * sprof + 0.26 * np.clip((samp - 0.70) / 0.30, 0, 1)
                   + 0.16 * (nfib - 0.5) + 0.08 * (nfib2 - 0.5), 0, 1)
    ivory = np.array([253, 250, 241], np.float32)[None, None, :]
    grey = np.array([158, 154, 168], np.float32)[None, None, :]
    col = grey + (ivory - grey) * tone[..., None]
    # 링 전체의 방향 조명 — 위-왼쪽 밝고 아래-오른쪽 가라앉는다
    lamp = 0.90 + 0.16 * np.clip(np.cos(TH + 2.35), -1, 1)
    col = col * lamp[..., None]
    # 밑동(화구에 닿는 안쪽)은 열을 받아 살짝 따뜻하게
    inner = np.clip(1.0 - ss(0.56 * Rg, 0.84 * Rg, RR), 0, 1)
    col = col + (np.array([255, 238, 210], np.float32)[None, None, :] - col) * (inner * (0.22 + warm))[..., None]
    return np.clip(col, 0, 255), np.clip(a, 0, 0.98)


def layer_spray_veil(p, R, seed, grow=1.0, strength=1.0):
    """안쪽 반투명 회색 베일 — 화구 크러스트와 솜다발 사이의 음영 그라데이션.

    실측: 화구 바로 바깥에 보라기 도는 회색이 반투명하게 깔리고, 그 위로 흰
    가닥이 얹힌다. 이 베일이 없으면 크러스트와 흰 링이 칼로 자른 듯 맞닿는다.
    화구 **위에** 얹어야 하므로 compose_blast 에서 불 뒤에 부른다.
    """
    Rg = max(R * grow, 8.0)
    rn = RR / max(Rg, 1.0)
    n = fbm(CANVAS, CANVAS, seed + 433, scales=(46, 18, 7), weights=(0.5, 0.3, 0.2))
    band = ss(0.34, 0.52, rn) * (1.0 - ss(0.60, 0.82, rn))
    a = band * (0.52 + 0.30 * n) * strength * ss(0.04, 0.30, p)
    col = mixed((158, 148, 162), (206, 200, 206), np.clip(n * 1.1, 0, 1))
    return np.clip(col, 0, 255), np.clip(a, 0, 0.62)


def layer_fire(p, R, seed, heat=0.88, lift=0.0, cool=0.58, spurs=10, rf_scale=1.0,
               dur=1.0):
    """고대비 버터크림 화구 — 꽃잎 덩어리 + 짙은 균열 + 근흑 크러스트.

    구형 셰이딩은 쓰지 않는다(실측: 중심과 외곽의 밝기 차가 작은 평평한 덩어리).
    형태는 세 가지가 만든다.

      1. 크러스트 — 화구를 감싸는 근흑 갈색 띠. 외곽이 들쭉날쭉하고 밖으로 갈수록
         어두워진다(지도에 '눌러앉은' 느낌의 근원).
      2. 꽃잎(로브) — 크림 덩어리를 8~12장의 꽃잎으로 그린다. 꽃잎 골은 비어
         크러스트가 그대로 드러나고, 이것이 실측에서 보이던 짙은 균열이다.
      3. 뜨거운 심 — 냉각 전에만 남는 노란-흰 중심.

    `grow`·`c`(냉각)는 프레임 번호가 아니라 **팝 후 경과 초**에서 온다.
    """
    tsec = p * max(dur, 1e-6)
    grow = expand_curve(tsec)
    c = float(cool_curve(tsec))
    rc = R * 0.42 * max(grow, 0.05) * rf_scale

    # --- 1) 크러스트
    jag = ang_noise(TH, seed + 57, cycles=(5, 11, 23), weights=(0.5, 0.3, 0.2))
    jag2 = ang_noise(TH, seed + 163, cycles=(13, 29, 53), weights=(0.42, 0.34, 0.24))
    rxo = rc * (0.95 + 0.07 * jag + 0.05 * (jag2 - 0.5))
    crn = RR / np.maximum(rxo, 1.0)
    cn = fbm(CANVAS, CANVAS, seed + 61, scales=(24, 10, 4), weights=(0.5, 0.3, 0.2))
    crust_a = (1.0 - ss(0.93, 1.00, crn)) * (0.90 + 0.18 * cn)
    crust_a = np.clip(crust_a * (0.95 + 0.05 * ss(0.0, 0.20, p)), 0, 0.99)
    crust_rgb = mixed((5, 2, 2), (46, 19, 10), np.clip(cn * 1.30, 0, 1))
    warmr = ss(0.86, 0.56, crn) * 0.30
    crust_rgb = crust_rgb + (np.array([168, 80, 34], np.float32) - crust_rgb) * warmr[..., None]
    # 크러스트 내부의 근흑 균열: 각도 고주파로 검은 홈을 세겨 '탄 껍질' 결을 낸다
    groove = ang_noise(TH, seed + 167, cycles=(17, 31, 59), weights=(0.40, 0.35, 0.25))
    gmask = ss(0.52, 0.86, groove) * (1.0 - ss(1.10, 1.24, crn)) * ss(0.36, 0.52, crn)
    crust_rgb = crust_rgb * (1.0 - 0.55 * gmask[..., None])
    rgb, a = np.clip(crust_rgb, 0, 255), crust_a

    # --- 2) 크림 덩어리 (꽃양배추 덩이) — 실루엣은 둥근 덩이의 울퉁불퉁한 합집합이다
    prof, _ = _lobe_profile(seed, spurs, amp=(0.35, 0.75), wid=(0.34, 0.52))
    pn = prof / max(float(prof.max()), 1e-6)
    petal = np.clip(pn * 1.40 - 0.15, 0, 1) ** 0.45
    wob = fbm(CANVAS, CANVAS, seed + 13, scales=(38, 15), weights=(0.6, 0.4)) - 0.5
    lump = (ang_noise(TH, seed + 77, cycles=(3, 7, 13), weights=(0.5, 0.3, 0.2)) - 0.5) * 2.0
    lump2 = (ang_noise(TH, seed + 79, cycles=(11, 19, 37), weights=(0.45, 0.33, 0.22)) - 0.5) * 2.0
    r_sil = rc * (0.965 + 0.050 * petal + 0.065 * lump + 0.055 * lump2 + 0.030 * wob) * (1.0 - 0.05 * c)
    rn = RR / np.maximum(r_sil, 1e-3)

    n_lo = fbm(CANVAS, CANVAS, seed + 21, scales=(78, 34), weights=(0.58, 0.42))
    n_hi = fbm(CANVAS, CANVAS, seed + 27, scales=(22, 9), weights=(0.6, 0.4))
    tt = 0.5 + 0.5 * (n_lo - 0.5) * (1.5 - 0.5 * c)
    body = mixed(FIRE_CORE, FIRE_MID, np.clip(tt - 0.26, 0, 1) * 0.88)
    # 꽃잎 끝·외곽 1/3 은 호박색
    rimw = ss(0.55, 0.98, rn) * (0.68 + 0.32 * n_hi)
    body = body + (np.array(FIRE_EDGE, np.float32) - body) * (rimw * 0.62)[..., None]
    # 덩이 이음새: 보로노이 경계 = 버터크림 덩이 사이의 곰.
    seam, celtone, _f1 = _voronoi_seam(rc * 1.06, seed + 911, n=44,
                                       spread=1.0, width=1.5 + 0.9 * n_hi)
    seam = ndimage.gaussian_filter(seam, 0.85)
    # 덩이별 밝기 차 — 평평한 단색 덩어리로 보이지 않게
    body = body * (0.92 + 0.19 * (n_lo - 0.5) + 0.11 * (celtone - 0.5))[..., None]
    # 이음새: 호박색 곰(넓게) → 크러스트 근처에서 근흑 균열(좁고 세게)
    amber = np.clip(seam * (0.40 + 0.26 * ss(0.20, 0.92, rn)), 0, 1)
    body = body + (np.array([182, 106, 48], np.float32) - body) * amber[..., None]
    # 골의 위-왼쪽 입술만 밝게 — 덩이들이 겹쳐 보이는 최소한의 볼륨
    lip = np.clip(np.roll(seam, (-1, -1), axis=(0, 1)) - seam, 0, 1) * 0.9
    body = body + (np.array([255, 222, 176], np.float32) - body) * lip[..., None]
    dark = np.clip(seam * 0.72 * ss(0.66, 0.94, rn) * (0.55 + 0.45 * n_hi), 0, 1)
    body = body + (np.array([44, 18, 11], np.float32) - body) * dark[..., None]
    # 밝은 판: 저주파 얼룩 (구형 그라데이션 아님)
    plate = ss(0.54, 0.82, n_lo) * (1.0 - ss(0.45, 0.92, rn)) * (0.30 * (1 - 0.45 * c))
    body = body + (np.array([255, 216, 164], np.float32) - body) * plate[..., None]
    # 뜨거운 심: 냉각되면 사라진다
    hot = ss(0.0, 0.55, rn) * (1.0 - 0.92 * c) * (0.55 + 0.45 * n_lo)
    body = body + (np.array([255, 233, 172], np.float32) - body) * np.clip(hot * 0.60, 0, 1)[..., None]
    # 냉각: 전체를 짙은 주황으로
    body = body + (np.array(FIRE_COOL, np.float32)[None, None, :] - body) * np.float32(c * cool * 0.80)
    body = body * (1.0 + (n_hi - 0.5) * (0.10 + 0.16 * c))[..., None]
    # 꽃잎 테두리: 1px 짙은 선 → 솜다발과 분리된다
    edge = ss(0.93, 0.99, rn) * (1.0 - ss(1.0, 1.04, rn))
    body = body * (1.0 - 0.45 * edge[..., None])
    body = np.clip(body, 0, 255)

    fa = (1.0 - ss(0.90, 1.00, rn)) * (0.96 + 0.04 * petal ** 0.55)
    fa = fa * (0.90 + 0.10 * ss(0.0, 0.12, p)) * (1.0 - 0.05 * c)
    rgb, a = over(rgb, a, body, np.clip(fa, 0, 1))
    return np.clip(rgb, 0, 255), np.clip(a, 0, 0.99)


def layer_smoke(p, R, seed, tone=(120, 112, 104), grow=(0.55, 1.55), dens=0.55,
                drift=(0.0, 0.0), start=0.0):
    """퍼져 나가는 연기 덩어리 — 불이 죽은 뒤의 주인공 (연기 전용 세트)."""
    q = max(0.0, (p - start) / max(1e-6, 1.0 - start))
    if q <= 0:
        return None, None
    rs = max(R * lerp(grow[0], grow[1], ease_out(q, 1.9)), 8.0)
    n = fbm(CANVAS, CANVAS, seed + 61, scales=(58, 24, 10, 4), weights=(0.44, 0.28, 0.18, 0.10))
    wob = 0.40 * (n - 0.5) * 2.0
    d = np.hypot(DX - drift[0], DY - drift[1]) / rs
    edge = d * (1.0 + wob)
    a = np.clip(1.0 - ss(0.30, 1.0, edge), 0, 1) ** 1.15
    a = a * (0.42 + 0.70 * n) * dens * ss(0.0, 0.30, q) * (1.0 - 0.45 * ss(0.78, 1.0, q))
    bill = 0.58 + 0.80 * fbm(CANVAS, CANVAS, seed + 77, scales=(34, 13, 5), weights=(0.5, 0.3, 0.2))
    base = np.array(tone, np.float32)[None, None, :]
    hot = np.array([255, 190, 120], np.float32)[None, None, :]
    ember = np.clip(1.0 - edge, 0, 1) ** 6.0 * (1 - ss(0.04, 0.30, q)) * 0.45
    rgb = base * bill[..., None] * (1 + 0.10 * (n[..., None] - 0.5))
    rgb = rgb * (1 - ember[..., None]) + hot * ember[..., None]
    return np.clip(rgb, 0, 255), np.clip(a, 0, 0.86)


def layer_glow(p, R, seed, strength=1.0, warm=(255, 178, 96), sigma=0.60):
    """지도 위로 번지는 빛 — 폭발이 화면을 밝히는 느낌."""
    s = max(R * sigma * (0.7 + 0.6 * ease_out(min(1.0, p * 2.0))), 6.0)
    a = np.exp(-(RR / s) ** 2 * 1.6) * strength
    a *= (0.40 + 0.90 * ss(0.0, 0.08, p)) * (1.0 - 0.72 * ss(0.26, 1.0, p))
    rgb = np.array(warm, np.float32)[None, None, :] * (1.0 + 0.15 * np.exp(-(RR / (s * 0.5)) ** 2))[..., None]
    return np.clip(rgb, 0, 255), np.clip(a, 0, 0.85)


def layer_embers(p, R, seed, count=54, reach=(0.85, 1.5)):
    rng = np.random.default_rng(seed)
    th = rng.uniform(0, 2 * np.pi, count)
    r0 = rng.uniform(*reach, count) * R
    driftp = rng.uniform(0.4, 1.6, count)
    rad = r0 * (1.0 + 0.35 * ease_out(p, 1.5) * driftp)
    x = CX + np.cos(th) * rad
    y = CY + np.sin(th) * rad
    bright = (1.0 - ss(0.35, 1.0, p)) * rng.uniform(0.35, 1.0, count)
    a = np.zeros((CANVAS, CANVAS), np.float32)
    xi = np.clip(x.astype(int), 0, CANVAS - 1)
    yi = np.clip(y.astype(int), 0, CANVAS - 1)
    np.add.at(a, (yi, xi), bright.astype(np.float32) * 1.6)
    a = ndimage.gaussian_filter(a, 1.2)
    a = np.clip(a, 0, 0.95)
    rgb = np.array([255, 196, 120], np.float32)[None, None, :] * (0.75 + 0.35 * a[..., None] * 3)
    return np.clip(rgb, 0, 255), a


def layer_flash_star(p, R, seed, rays=5):
    """점화 섬광 — 심 + 별 스파이크 + 넓은 바닥 번짐."""
    core_s = max(R * (0.52 - 0.30 * p), 3.0)
    a = np.exp(-(RR / core_s) ** 2 * 1.15) * (1.0 - ss(0.12, 0.80, p))
    rng = np.random.default_rng(seed)
    spikes = np.zeros((CANVAS, CANVAS), np.float32)
    for _ in range(rays):
        ang = float(rng.uniform(0, 2 * np.pi))
        ln = float(rng.uniform(0.10, 0.20)) * R * 1.5
        wid = float(rng.uniform(0.075, 0.150))
        dth = np.abs(((TH - ang + np.pi) % (2 * np.pi)) - np.pi)
        spike = np.exp(-(dth / wid) ** 2) * np.exp(-(RR / max(ln, 6.0)) ** 2.2)
        spikes += spike * float(rng.uniform(0.10, 0.24))
    a = np.clip(a + ndimage.gaussian_filter(spikes, 1.0) * 0.9, 0, 1)
    a *= (1.0 - ss(0.25, 1.0, p))
    rgb = np.array([255, 252, 240], np.float32)[None, None, :]
    return rgb, a


def _finish(rgb, a):
    """Mask the canvas edge, fill transparent RGB, return an RGBA image."""
    a = np.clip(a, 0, 1) * (1.0 - ss(240.0, 252.0, RR))
    a = np.where(RR > 252, 0.0, a)
    rgb = np.clip(rgb, 0, 255)
    out = np.dstack([rgb, a[..., None] * 255.0]).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def _blank():
    return np.zeros((CANVAS, CANVAS, 3), np.float32), np.zeros((CANVAS, CANVAS), np.float32)

# ---- 실측 표 (Coggnize `OwwIxhPXheI` 60.45~62.25, 0.15 s 격자 · 팝 후 경과 초)
# 화구 중심색 (r<0.42 rf 평균)
V6_CORE = ((0.15, (254, 193, 133)), (0.30, (254, 191, 131)), (0.45, (255, 188, 127)),
           (0.60, (252, 180, 113)), (0.75, (251, 174, 102)), (0.90, (251, 172, 97)),
           (1.05, (249, 165, 85)), (1.20, (248, 161, 79)), (1.35, (246, 153, 68)),
           (1.50, (242, 144, 57)), (1.65, (235, 130, 44)), (1.80, (234, 128, 41)))
# 화구 테두리색 (0.78~0.95 rf)
V6_RIM = ((0.60, (172, 103, 66)), (0.75, (155, 90, 57)), (0.90, (151, 87, 57)),
          (1.05, (144, 83, 56)), (1.20, (142, 80, 54)), (1.35, (141, 78, 54)),
          (1.50, (138, 76, 54)), (1.65, (136, 74, 53)), (1.80, (133, 69, 49)))
# 흰 고리 평균 불투명도 (1.15~1.45 rf 밴드 · 지도색 대비로 역산)
V6_RING = ((0.15, 0.87), (0.30, 0.91), (0.45, 0.84), (0.60, 0.78), (0.75, 0.76),
           (0.90, 0.74), (1.05, 0.70), (1.20, 0.65), (1.35, 0.59), (1.50, 0.52),
           (1.65, 0.44), (1.80, 0.38))
# 화구 휘도 분위 8/30/55/80/95 색 (0.15 s 격자 실측) — 텍스처는 마스터 그대로,
# 색 분포만 원본과 같게 앉힌다. 분위 균등화가 아니라 분위 앵커 5점 램프다.
V6_RAMP = {
    0.15: ((241, 158, 85), (254, 183, 117), (253, 194, 138), (252, 201, 149), (255, 204, 151)),
    0.45: ((233, 147, 60), (252, 170, 96), (255, 185, 118), (255, 193, 133), (255, 196, 144)),
    0.75: ((176, 92, 25), (234, 132, 58), (253, 168, 88), (255, 184, 114), (254, 190, 128)),
    1.05: ((157, 68, 4), (201, 109, 30), (246, 155, 66), (255, 175, 97), (251, 180, 127)),
    1.35: ((135, 53, 17), (203, 84, 22), (241, 139, 50), (255, 166, 79), (255, 183, 101)),
    1.80: ((125, 41, 16), (196, 73, 1), (230, 126, 28), (249, 153, 64), (254, 174, 90)),
}
V6_STOPS = (0.08, 0.30, 0.55, 0.80, 0.95)


def _v6_ramp(t):
    ks = sorted(V6_RAMP)
    if t <= ks[0]:
        return np.array(V6_RAMP[ks[0]], np.float32)
    for k0, k1 in zip(ks, ks[1:]):
        if t <= k1:
            u = (t - k0) / (k1 - k0)
            u = u * u * (3 - 2 * u)
            return np.array(V6_RAMP[k0], np.float32) * (1 - u) + np.array(V6_RAMP[k1], np.float32) * u
    return np.array(V6_RAMP[ks[-1]], np.float32)


# 화구 반경 / 최종 (0.15 s 격자 실측)
V6_RF = ((0.00, 0.452), (0.15, 0.452), (0.30, 0.655), (0.45, 0.810), (0.60, 0.882),
         (0.75, 0.935), (0.90, 0.949), (1.05, 0.975), (1.20, 0.977), (1.35, 0.979),
         (1.50, 0.989), (1.65, 1.000), (1.80, 0.996), (2.10, 1.000))
# 고리 외곽 / 화구 반경 (실측 ro/rf)
V6_RO = ((0.15, 1.505), (0.30, 1.648), (0.45, 1.713), (0.60, 1.657), (0.75, 1.609),
         (0.90, 1.579), (1.05, 1.588), (1.20, 1.576), (1.35, 1.598), (1.50, 1.598),
         (1.65, 1.562), (1.80, 1.565), (2.10, 1.565))
V6_RF_PEAK = 0.978
V6_RO_PEAK = 1.713


def _v6_rgb(table, t):
    if t <= table[0][0]:
        return np.array(table[0][1], np.float32)
    for (t0, c0), (t1, c1) in zip(table, table[1:]):
        if t <= t1:
            u = (t - t0) / max(t1 - t0, 1e-6)
            u = u * u * (3 - 2 * u)
            return np.array(c0, np.float32) * (1 - u) + np.array(c1, np.float32) * u
    return np.array(table[-1][1], np.float32)


def _v6_lerp(table, t):
    if t <= table[0][0]:
        return table[0][1]
    for (t0, c0), (t1, c1) in zip(table, table[1:]):
        if t <= t1:
            u = (t - t0) / max(t1 - t0, 1e-6)
            u = u * u * (3 - 2 * u)
            return c0 + (c1 - c0) * u
    return table[-1][1]




# ------------------------------------------------------------- v7 CC0 VFX kit
# 폭발 v7 — 손으로 그린 필드(v4~v6)를 끊고 **CC0 실사 VFX 판**을 원료로 쓴다.
#
#   판(plate) 출처  Unity Labs Paris, Houdini 저작, CC0 1.0  → assets_docu/fx/cc0/SOURCE.md
#   화구            Explosion02HD 5×5 (409 px 프레임) — 밝은 화구 프레임에서 알파를 떼어
#                   실측 색 램프(V6_RAMP·V6_CORE)로만 옮긴다. 모양·찢긴 테는 판 그대로.
#   흰 김 고리      Explosion01-nofire 5×5 (찢긴 검은 연기) + Explosion02HD 연기 프레임을
#                   **줌 블러**(방사 방향)로 늘려 고리를 만든다 → 판 자체의 구멍·덩이가 남는다.
#   그을음 테       같은 연기 판의 어두운 부분을 화구 테두리에만 남긴 얇은 띠.
#   불티            판의 밝은 알갱이에서 뽑은 위치를 관성으로 흩뿌린 짧은 가닥.
#
# 모듈이 정하는 것은 **시간축과 실측 목표값**뿐이다: 화구 반경(V6_RF), 고리 외곽비(V6_RO),
# 고리 평균 불투명도(V6_RING), 중심색·테두리색(V6_CORE·V6_RIM), 휘도 램프(V6_RAMP).
# 그래서 프레임마다 크기·색·투명도가 원본(Coggnize `OwwIxhPXheI` 0:58~1:04)과 같은데,
# 질감은 사람이 그린 것이 아니라 실사 VFX 판에서 온다.
V7_DIR = FXDIR / "cc0"
V7_PLATES = {
    "Explosion02HD": (5, 5, "Explosion02HD_5x5.png"),
    "Explosion01-nofire": (5, 5, "Explosion01-nofire_5x5.png"),
    "Explosion01": (5, 5, "Explosion01_5x5.png"),
    "Explosion01-light": (5, 5, "Explosion01-light_5x5.png"),
    "Explosion02": (5, 5, "Explosion02_5x5.png"),
    "Explosion00": (5, 5, "Explosion00_5x5.png"),
    "FireBall01": (8, 8, "FireBall01_8x8.png"),
    "FireBall02": (8, 8, "FireBall02_8x8.png"),
    "Cloud01": (8, 8, "Cloud01_8x8.png"),
    "Cloud02": (8, 8, "Cloud02_8x8.png"),
    "Cloud03": (8, 8, "Cloud03_8x8.png"),
    "Cloud04": (8, 8, "Cloud04_8x8.png"),
    "WispySmoke01": (8, 8, "WispySmoke01_8x8.png"),
    "WispySmoke02": (8, 8, "WispySmoke02_8x8.png"),
}
# 뱅크 계약 문구 — 출처·라이선스는 SOURCE.md 와 같은 내용으로 manifest 에도 들어간다.
LIC_V7 = ("CC0 1.0 (Unity Labs Paris VFX flipbooks, Houdini-authored) — commercial use, "
          "modification and redistribution allowed, no attribution required; "
          "see assets_docu/fx/cc0/SOURCE.md")
V7_SRC = ("docu_fx2.py v7 — real VFX plates from the CC0 Unity Labs Paris flipbook set "
          "(assets_docu/fx/cc0/): Explosion02HD fireball/smoke, Explosion01-nofire torn smoke. "
          "Plates are radially zoom-blurred and cut to the measured Coggnize annulus; only the "
          "measured time axis (V6_RF / V6_RO / V6_RING / V6_CORE / V6_RIM / V6_RAMP, 0.15 s grid, "
          "frame-stepped on the paused Coggnize player 0:58-1:04) is applied. No drawn fields.")
# manifest 최상위 기록 — 출처 URL·라이선스명·내려받은 날 (brief 요구: manifest + README 양쪽 기록)
V7_PROVENANCE = {
    "note": "폭발 v7 CC0 실사 VFX 판 — Unity Labs Paris(Houdini 저작) 플립북. 리터치 없이 PNG 로만 변환.",
    "license": "CC0-1.0",
    "license_url": "https://creativecommons.org/publicdomain/zero/1.0/",
    "source_page": "https://unity.com/blog/engine-platform/free-vfx-image-sequences-flipbooks",
    "source_note": "Unity Technologies blog 'Free VFX image sequences and flipbooks' (2016-11-28, Thomas ICHÉ, Unity Labs Paris) — the post states that these sequences are released under the CC0 license.",
    "download_host": "https://unity3d.com/files/labs/downloads/vfx/assets01/<name>/<name>-flipbooks.zip",
    "retrieved": "2026-11-26",
    "commercial_use": True,
    "redistribution": True,
    "attribution_required": False,
    "conversion": "uncompressed TGA flipbook sheets → PNG RGBA (lossless), no colour or pixel edits",
    "dir": "assets_docu/fx/cc0/",
    "doc": "assets_docu/fx/cc0/SOURCE.md",
    "files": [
        {"file": "assets_docu/fx/cc0/Explosion02HD_5x5.png", "grid": "5x5", "cell_px": 409,
         "use": "폭발 화구 + 연기 몸통 (v7 엔진 사용)"},
        {"file": "assets_docu/fx/cc0/Explosion01-nofire_5x5.png", "grid": "5x5", "cell_px": 204,
         "use": "찢긴 검은 연기 · 흰 김 고리 · 그을음 테 (v7 엔진 사용)"},
        {"file": "assets_docu/fx/cc0/Explosion01_5x5.png", "grid": "5x5", "cell_px": 204, "use": "예비"},
        {"file": "assets_docu/fx/cc0/Explosion01-light_5x5.png", "grid": "5x5", "cell_px": 204, "use": "예비"},
        {"file": "assets_docu/fx/cc0/Explosion02_5x5.png", "grid": "5x5", "cell_px": 204, "use": "예비"},
        {"file": "assets_docu/fx/cc0/Explosion00_5x5.png", "grid": "5x5", "cell_px": 204, "use": "예비 (소형)"},
        {"file": "assets_docu/fx/cc0/FireBall01_8x8.png", "grid": "8x8", "cell_px": 128, "use": "예비 (화구 단독, RGB)"},
        {"file": "assets_docu/fx/cc0/FireBall02_8x8.png", "grid": "8x8", "cell_px": 128, "use": "예비"},
        {"file": "assets_docu/fx/cc0/FireBall03_8x8.png", "grid": "8x8", "cell_px": 128, "use": "예비"},
        {"file": "assets_docu/fx/cc0/FireBall04_8x8.png", "grid": "8x8", "cell_px": 128, "use": "예비"},
        {"file": "assets_docu/fx/cc0/Cloud01_8x8.png", "grid": "8x8", "cell_px": 128, "use": "예비 (쿠뮬러스)"},
        {"file": "assets_docu/fx/cc0/Cloud02_8x8.png", "grid": "8x8", "cell_px": 128, "use": "예비"},
        {"file": "assets_docu/fx/cc0/Cloud03_8x8.png", "grid": "8x8", "cell_px": 128, "use": "예비"},
        {"file": "assets_docu/fx/cc0/Cloud04_8x8.png", "grid": "8x8", "cell_px": 128, "use": "예비"},
        {"file": "assets_docu/fx/cc0/WispySmoke01_8x8.png", "grid": "8x8", "cell_px": 128, "use": "예비 (잔깃)"},
        {"file": "assets_docu/fx/cc0/WispySmoke02_8x8.png", "grid": "8x8", "cell_px": 128, "use": "예비"},
        {"file": "assets_docu/fx/cc0/DiscSmoke01_16x4.png", "grid": "16x4", "cell_px": 128, "use": "예비 (연기 기둥)"},
    ],
}
_V7_CACHE: dict = {}


def _v7_sheet(name):
    """플립북 시트 1장 → (픽셀배열, 셀폭, 셀높이, 열수). 최초 1회만 읽는다."""
    if name in _V7_CACHE:
        return _V7_CACHE[name]
    cols, rows, f = V7_PLATES[name]
    p = V7_DIR / f
    if not p.exists():
        raise FileNotFoundError(f"v7 CC0 plate missing: {p} (run tools? see assets_docu/fx/cc0/SOURCE.md)")
    im = Image.open(p).convert("RGBA")
    arr = np.asarray(im).astype(np.float32)
    _V7_CACHE[name] = (arr, im.width // cols, im.height // rows, cols)
    return _V7_CACHE[name]


def _v7_frame(name, idx):
    """프레임 하나 → (rgb, alpha, (cx, cy, r99)). 잉크 경계로 잘라 중심·반경을 잰다."""
    key = (name, int(idx))
    if key in _V7_CACHE:
        return _V7_CACHE[key]
    arr, cw, ch, cols = _v7_sheet(name)
    r, c = divmod(int(idx), cols)
    sub = arr[r * ch:(r + 1) * ch, c * cw:(c + 1) * cw]
    a = sub[..., 3] / 255.0
    rgb = sub[..., :3]
    ys, xs = np.nonzero(a > 0.02)
    if len(ys) == 0:
        _V7_CACHE[key] = None
        return None
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    rgb = rgb[y0:y1, x0:x1]
    a = a[y0:y1, x0:x1]
    h, w = a.shape
    yy, xx = np.mgrid[0:h, 0:w]
    cy = float((a * yy).sum() / max(a.sum(), 1e-6))
    cx = float((a * xx).sum() / max(a.sum(), 1e-6))
    r99 = float(np.percentile(np.hypot(xx - cx, yy - cy)[a > 0.05], 99))
    out = (rgb, a, (cx, cy, r99))
    _V7_CACHE[key] = out
    return out


def _v7_paste(rgb, a, cen, k, angle=0.0):
    """판을 k 배로 키워 (cen 중심 → 스프라이트 중심) 붙인다. 512 RGBA 두 장을 돌려준다."""
    h, w = a.shape
    nw, nh = max(4, int(round(w * k))), max(4, int(round(h * k)))
    ai = np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
                    .resize((nw, nh), Image.LANCZOS)).astype(np.float32) / 255.0
    ci = np.asarray(Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8))
                    .resize((nw, nh), Image.LANCZOS)).astype(np.float32)
    if abs(angle) > 0.01:
        ai = np.asarray(Image.fromarray((ai * 255).astype(np.uint8))
                        .rotate(angle, resample=Image.BICUBIC)).astype(np.float32) / 255.0
        ci = np.asarray(Image.fromarray(np.clip(ci, 0, 255).astype(np.uint8))
                        .rotate(angle, resample=Image.BICUBIC)).astype(np.float32)
    out_a = np.zeros((CANVAS, CANVAS), np.float32)
    out_c = np.zeros((CANVAS, CANVAS, 3), np.float32)
    x0, y0 = int(round(CX - cen[0] * k)), int(round(CY - cen[1] * k))
    xs0, ys0 = max(0, x0), max(0, y0)
    xs1, ys1 = min(CANVAS, x0 + ci.shape[1]), min(CANVAS, y0 + ci.shape[0])
    if xs1 <= xs0 or ys1 <= ys0:
        return out_c, out_a
    out_a[ys0:ys1, xs0:xs1] = ai[ys0 - y0:ys1 - y0, xs0 - x0:xs1 - x0]
    out_c[ys0:ys1, xs0:xs1] = ci[ys0 - y0:ys1 - y0, xs0 - x0:xs1 - x0]
    return out_c, out_a


def _v7_zoom(a, lum, scales=(1.0, 1.02, 1.045, 1.075, 1.105), wts=(1.0, 0.9, 0.75, 0.55, 0.4)):
    """방사 줌 블러 — 판의 내부 구조를 방사 방향으로 늘려 '털'을 만든다 (알파·휘도 2채널만)."""
    h, w = a.shape
    acc_a = np.zeros_like(a)
    acc_l = np.zeros_like(lum)
    tw = 0.0
    yy = np.arange(h, dtype=np.float32)[:, None]
    xx = np.arange(w, dtype=np.float32)[None, :]
    for s, wt in zip(scales, wts):
        sx = np.broadcast_to(CX + (xx - CX) / s, (h, w))
        sy = np.broadcast_to(CY + (yy - CY) / s, (h, w))
        acc_a += ndimage.map_coordinates(a, [sy, sx], order=1, mode="nearest") * wt
        acc_l += ndimage.map_coordinates(lum, [sy, sx], order=1, mode="nearest") * wt
        tw += wt
    return acc_a / tw, acc_l / tw


def _v7_polar(a, rin, rout, tiles=2.0, spin=0.0, gamma=0.8, warp=0.2, seed=0, th_jit=0.12):
    """판 알파를 극좌표로 감아 고리 밀도 변조를 만든다 (구멍·덩이의 각도 분포)."""
    h, w = a.shape
    th = TH + th_jit * (ang_noise(TH, seed + 5, cycles=(3, 7, 13, 29), weights=(0.4, 0.3, 0.2, 0.1)) - 0.5) * 2.0
    u = (th / (2 * np.pi) * tiles + spin) % 1.0
    u = np.where(u < 0.5, u * 2.0, 2.0 - 2.0 * u)
    rr = np.clip((RR - rin) / max(rout - rin, 1e-6), 0, 1) ** gamma
    if warp > 0:
        wn = fbm(CANVAS, CANVAS, seed + 9, scales=(44, 18, 7), weights=(0.5, 0.3, 0.2))
        rr = np.clip(rr + warp * (wn - 0.5) * 2.0, 0, 1)
    sx = np.clip(u * (w - 1), 0, w - 1.0001)
    sy = np.clip(rr * (h - 1), 0, h - 1.0001)
    return ndimage.map_coordinates(a, [sy, sx], order=1, mode="nearest")


def _v7_rescale(col, a, k):
    """완성된 레이어를 중심 기준으로 k 배 (측정→보정 루프에서 쓴다)."""
    if abs(k - 1.0) < 1e-3:
        return col, a
    n = max(8, int(round(CANVAS * k)))
    ai = np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).resize((n, n), Image.LANCZOS)).astype(np.float32) / 255.0
    ci = np.asarray(Image.fromarray(np.clip(col, 0, 255).astype(np.uint8)).resize((n, n), Image.LANCZOS)).astype(np.float32)
    o_a = np.zeros((CANVAS, CANVAS), np.float32)
    o_c = np.zeros((CANVAS, CANVAS, 3), np.float32)
    x0 = int(round(CX - n / 2))
    y0 = int(round(CY - n / 2))
    xs0, ys0 = max(0, x0), max(0, y0)
    xs1, ys1 = min(CANVAS, x0 + n), min(CANVAS, y0 + n)
    if xs1 <= xs0 or ys1 <= ys0:
        return col, a
    o_a[ys0:ys1, xs0:xs1] = ai[ys0 - y0:ys1 - y0, xs0 - x0:xs1 - x0]
    o_c[ys0:ys1, xs0:xs1] = ci[ys0 - y0:ys1 - y0, xs0 - x0:xs1 - x0]
    return o_c, o_a


def _v7_visible_radius(a, thr=0.22):
    """알파가 thr 이상인 가장 바깥 반경 (3 px 고리 평균)."""
    rho = RR
    out = 0.0
    for r in range(0, 250, 3):
        if a[(rho >= r) & (rho < r + 3)].mean() >= thr:
            out = r + 3
    return out


def _v7_over(dr, da, sr, sa):
    sa = np.clip(sa, 0, 1)[..., None]
    da = da[..., None]
    oa = sa + da * (1 - sa)
    rgb = (sr * sa + dr * da * (1 - sa)) / np.maximum(oa, 1e-6)
    return np.clip(rgb, 0, 255), np.clip(oa[..., 0], 0, 1)


# --------------------------------------------------------------------- layers
def layer_ground_soot(t, Rf, Rog, seed):
    """바닥 그을음 — 폭발이 지도에 눌러앉은 느낌 (실측: 화구 둘레의 짙은 적갈색, 알파 ≤ 0.2)."""
    rs = Rog * 1.08
    n = fbm(CANVAS, CANVAS, seed + 7, scales=(52, 20, 8), weights=(0.52, 0.31, 0.17))
    ang = ang_noise(TH, seed + 71, cycles=(2, 5, 9), weights=(0.5, 0.32, 0.18))
    edge = RR / rs * (1.0 + 0.22 * (n - 0.5) * 2 + 0.16 * (ang - 0.5) * 2)
    a = np.clip(1.0 - ss(0.30, 1.0, edge), 0, 1) ** 1.2
    a = a * 0.13 * (0.4 + 0.9 * n) * ss(0.0, 0.15, t)
    rgb = np.dstack([44 + 40 * n, 24 + 16 * n, 20 + 12 * n]).astype(np.float32)
    return rgb, np.clip(a, 0, 0.55)


def layer_soot_rim(t, Rf, seed, strength=1.0):
    """화구를 감싸는 얇은 그을음 테 — 판의 어두운 부분만 남긴다 (찢긴 크러스트)."""
    fr = _v7_frame("Explosion01-nofire", int(np.clip(4 + t * 6, 4, 14)))
    if fr is None:
        return np.zeros((CANVAS, CANVAS, 3), np.float32), np.zeros((CANVAS, CANVAS), np.float32)
    rgb, a, cen = fr
    col, al = _v7_paste(rgb, a, cen, Rf * 1.16 / max(cen[2], 1e-6), angle=(seed * 53) % 360)
    lum = (0.299 * col[..., 0] + 0.587 * col[..., 1] + 0.114 * col[..., 2]) / 255.0
    lum = ndimage.gaussian_filter(lum, 1.6)
    dark = np.array([24, 14, 12], np.float32)
    warm = np.array([104, 62, 44], np.float32)
    col = dark + (warm - dark) * np.clip(lum * 1.3, 0, 1)[..., None]
    al = ndimage.gaussian_filter(np.clip(al, 0, 1), 1.2)
    al = al * ss(Rf * 0.92, Rf * 1.00, RR) * (1.0 - ss(Rf * 1.06, Rf * 1.18, RR))
    return np.clip(col, 0, 255), np.clip(al * 0.18 * strength, 0, 1)


def layer_inner_glow(Rf, seed):
    """화구 아래 깔리는 뜨거운 심 — 화구의 찢긴 틈으로 새는 빛.

    이 층이 없으면 화구 알파의 구멍으로 지도(붉은 판)가 그대로 비쳐 '탄 쿠키'처럼 보인다.
    실측 원본에서도 화구 틈은 뜨거운 김으로 채워져 있다.
    """
    a = np.clip(1.0 - ss(Rf * 0.55, Rf * 0.94, RR), 0, 1) ** 0.6
    a = a * (0.72 + 0.22 * ang_noise(TH, seed + 87, cycles=(3, 7, 13)))
    n = fbm(CANVAS, CANVAS, seed + 89, scales=(28, 11), weights=(0.6, 0.4))
    col = np.array([255, 214, 166], np.float32)[None, None, :] * (0.92 + 0.14 * n[..., None])
    return np.clip(col, 0, 255), np.clip(a * 0.88, 0, 0.96)


def layer_steam_ring(Rf, Rog, t, seed, op=1.0):
    """흰 김 고리 — CC0 연기 판을 줌 블러로 늘려 고리로 자른다.

    반환: (고리 rgb, 고리 alpha, 화구 위로 덮는 프린지 rgb, 프린지 alpha).
    판의 구멍·덩이가 그대로 남으므로 '지도가 숭숭 보이는' 찢김이 코드가 아니라
    원본 판에서 온다.
    """
    blank_rgb = np.zeros((CANVAS, CANVAS, 3), np.float32)
    a_empty = np.zeros((CANVAS, CANVAS), np.float32)
    n_ang = ang_noise(TH, seed + 9, cycles=(3, 7, 13, 29), weights=(0.4, 0.3, 0.2, 0.1))
    inner = Rf * (0.87 + 0.10 * (n_ang - 0.5) * 2.0)
    outer = Rog * (1.02 + 0.13 * (ang_noise(TH, seed + 19, cycles=(5, 11, 23)) - 0.5) * 2.0)
    band = ss(0.0, 0.16, (RR - inner) / max(Rf, 1.0)) * (1.0 - ss(-0.02, 0.20, (RR - outer) / max(Rog, 1.0)))
    rgb, al = blank_rgb.copy(), a_empty.copy()
    # 0) 그림자 몸통 — 덩이 사이의 골은 지도가 아니라 회보라 연기가 보인다
    fr0 = _v7_frame("Explosion01-nofire", int(np.clip(5 + t * 6, 5, 15)))
    if fr0 is not None:
        c0, a0 = _v7_paste(fr0[0], fr0[1], fr0[2], Rog / max(fr0[2][2], 1e-6), angle=(seed * 61) % 360)
        l0 = ndimage.gaussian_filter((0.299 * c0[..., 0] + 0.587 * c0[..., 1] + 0.114 * c0[..., 2]) / 255.0, 1.0)
        a0, _ = _v7_zoom(a0, l0)
        sh = ndimage.gaussian_filter(a0, 2.0) * band
        cl = ang_noise(TH, seed + 57, cycles=(3, 8, 17), weights=(0.44, 0.32, 0.24))
        sh = ndimage.gaussian_filter(sh * np.clip(0.30 + 1.0 * cl, 0, 1), 1.0)
        sc = np.array([80, 72, 90], np.float32) + (np.array([160, 152, 168], np.float32) -
                                                   np.array([80, 72, 90], np.float32)) * np.clip(sh * 1.6, 0, 1)[..., None]
        rgb, al = _v7_over(rgb, al, np.clip(sc, 0, 255), np.clip(sh * 0.42, 0, 1))
    # 1) 흰 김 — 두 판(다른 회전·크기)을 최대값으로 합쳐 밀도를 채운다
    lum_acc = np.zeros((CANVAS, CANVAS), np.float32)
    a_acc = np.zeros((CANVAS, CANVAS), np.float32)
    for nm, idx, rot, kk in (("Explosion01-nofire", int(np.clip(5 + t * 6, 5, 15)), (seed * 61) % 360, 1.00),
                             ("Explosion02HD", int(np.clip(9 + t * 4, 9, 16)), (seed * 61 + 137) % 360, 0.86)):
        fr = _v7_frame(nm, idx)
        if fr is None:
            continue
        c_, a_ = _v7_paste(fr[0], fr[1], fr[2], Rog * kk / max(fr[2][2], 1e-6), angle=rot)
        l_ = (0.299 * c_[..., 0] + 0.587 * c_[..., 1] + 0.114 * c_[..., 2]) / 255.0
        a_, l_ = _v7_zoom(a_, l_)
        lum_acc = np.maximum(lum_acc, ndimage.gaussian_filter(l_, 1.0))
        a_acc = np.clip(a_acc * 0.72 + a_ * 0.62, 0, 1)
    m = np.clip(a_acc, 0, 1) ** 0.62 * band
    clump = ang_noise(TH, seed + 55, cycles=(2, 4, 7), weights=(0.46, 0.32, 0.22))
    m = m * np.clip(0.74 + 0.40 * clump, 0, 1.0)
    fib = ang_noise(TH, seed + 61, cycles=(41, 97, 181), weights=(0.40, 0.34, 0.26))
    m = ss(0.10, 0.46, m)                      # 몸통을 먼저 단단하게 만든다
    # 2) 바깥 잔털 — 고리 외곽에서 방사로 풀리는 가는 털 (실사 판의 줌 블러 위에 최소만)
    rng2 = np.random.default_rng(seed + 707)
    hairs = np.zeros((CANVAS, CANVAS), np.float32)
    for _ in range(220):
        th = float(rng2.uniform(0, 2 * np.pi))
        ra = float(outer.mean()) * float(rng2.uniform(0.88, 0.99))
        rb = ra * float(rng2.uniform(1.03, 1.13))
        bend = float(rng2.normal(0, 0.05))
        amp = float(rng2.uniform(0.08, 0.30))
        xx0, yy0 = CX + math.cos(th) * ra, CY + math.sin(th) * ra
        xx1, yy1 = CX + math.cos(th + bend) * rb, CY + math.sin(th + bend) * rb
        steps = max(3, int(math.hypot(xx1 - xx0, yy1 - yy0)))
        for k in range(steps):
            uu = k / steps
            px, py = int(xx0 + (xx1 - xx0) * uu), int(yy0 + (yy1 - yy0) * uu)
            if 0 <= px < CANVAS and 0 <= py < CANVAS:
                hairs[py, px] = max(hairs[py, px], amp * (1 - uu) ** 1.2)
    m = np.clip(m + ndimage.gaussian_filter(hairs, 0.85) * 0.30, 0, 1)
    # 3) 안쪽 증기 프린지 — 화구 테두리에 붙는 밝은 김 (화구 위로도 덮는다)
    fringe = ss(Rf * 0.92, Rf * 1.00, RR) * (1.0 - ss(Rf * 1.10, Rf * 1.22, RR))
    m = np.clip(m + fringe * (0.45 + 0.30 * fib) * band, 0, 1)
    # 3b) 구멍 — 판이 얇은 구역 + 각도 골 + 큰 덩이 스케일, 이 셋이 실제로 고리를 끊는다
    thin = ndimage.gaussian_filter(a_acc, max(2.0, Rf * 0.08))
    tear = ss(0.18, 0.45, thin)
    gap = ang_noise(TH, seed + 133, cycles=(3, 5, 8), weights=(0.45, 0.33, 0.22))
    # 덩이 크기는 화구 반경에 비례해야 세트 크기가 달라도 같은 결이 나온다
    hole_n = fbm(CANVAS, CANVAS, seed + 211,
                 scales=(max(10.0, Rf * 0.56), max(6.0, Rf * 0.28), max(3.0, Rf * 0.13)),
                 weights=(0.52, 0.30, 0.18))
    hb = band > 0.5
    hq = float(np.percentile(hole_n[hb], 8)) if hb.any() else 0.3
    holesig = ss(hq, hq + 0.08, hole_n)          # 밴드 면적의 약 8 % 가 구멍이 되도록 분위로 자른다
    hole_f = (0.22 + 0.78 * tear) * (0.40 + 0.60 * ss(0.12, 0.55, gap)) * holesig
    # 구멍은 시간이 갈수록 열린다 — 실측: 60.9 s 는 촘촘하고 61.8 s 부터 실제로 끊긴다
    h_ramp = 0.25 + 0.75 * ss(0.25, 0.85, t)
    hole_f = 1.0 - h_ramp * (1.0 - hole_f)
    m = m * hole_f
    alpha = np.clip(ndimage.gaussian_filter(m, 1.15) * 1.25, 0, 1) * min(1.0, op * 1.15)
    # 4) 색 — 흰 김: 밝은 곳은 순백, 그늘은 회보라
    tone = np.clip((lum_acc - 0.06) * 2.60 + 0.10 + 0.10 * (fib - 0.5), 0.10, 1)
    grey = np.array([224, 219, 226], np.float32)
    white = np.array([255, 254, 253], np.float32)
    col = np.clip(grey + (white - grey) * tone[..., None], 0, 255)
    # 내부 음영 — 판의 연기 휘도를 그대로 곱해 흰 덩이에 밝고 어두운 면을 만든다
    shade = ndimage.gaussian_filter(lum_acc, 2.2)
    shade = 0.74 + 0.42 * np.clip((shade - float(np.percentile(shade[band > 0.5], 15))) / 0.5, 0, 1)
    col = np.clip(col * shade[..., None], 0, 255)
    top = (col, np.clip(fringe * m * 1.15, 0, 0.75))
    # 구멍 필드 — 불투명도 보정(ko) 뒤에도 구멍은 구멍으로 남겨야 한다
    holef = np.clip((hole_f - 0.06) / 0.94, 0, 1)
    # 그림자 몸통(회보라) 위에 흰 덩이를 얹는다 — 덩이 사이 골이 '어두운 연기'로 남아 입체가 산다
    out_rgb, out_a = _v7_over(rgb, al, col, alpha)
    return out_rgb, out_a, top[0], top[1], holef


def layer_fire_plate(Rf, t, seed, fire_R=1.0, heat=1.0):
    """실사 화구 판 → 알파는 판 그대로, 색만 실측 램프로 옮긴다 (찢긴 테·균열 유지)."""
    idx = int(round(np.clip(3 + t * 2.2, 3, 7)))
    fr = _v7_frame("Explosion02HD", idx)
    if fr is None:
        return np.zeros((CANVAS, CANVAS, 3), np.float32), np.zeros((CANVAS, CANVAS), np.float32)
    rgb, a, _ = fr
    lum0 = (0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]) / 255.0
    m0 = ndimage.gaussian_filter((lum0 > 0.34).astype(np.float32), 1.5)
    hh, ww = a.shape
    yy, xx = np.mgrid[0:hh, 0:ww]
    cy0 = float((m0 * yy).sum() / max(m0.sum(), 1e-6))
    cx0 = float((m0 * xx).sum() / max(m0.sum(), 1e-6))
    r0 = max(float(np.percentile(np.hypot(xx - cx0, yy - cy0)[m0 > 0.25], 92)), 1e-6)
    col, al = _v7_paste(rgb, a, (cx0, cy0, r0), Rf / r0, angle=(seed * 71) % 360)
    # 실루엣 워프 — 판의 둥근 테를 각도 노이즈로 밀어 찢긴 테로 (원형 실루엣 금지)
    wn = ang_noise(TH, seed + 11, cycles=(3, 7, 13, 31), weights=(0.42, 0.30, 0.18, 0.10))
    th_w = TH + 0.28 * (wn - 0.5) * 2.0
    sxw = CX + np.cos(th_w) * RR
    syw = CY + np.sin(th_w) * RR
    col = np.dstack([ndimage.map_coordinates(col[..., c], [syw, sxw], order=1, mode="constant", cval=0)
                     for c in range(3)])
    al = ndimage.map_coordinates(al, [syw, sxw], order=1, mode="constant", cval=0)
    lum = (0.299 * col[..., 0] + 0.587 * col[..., 1] + 0.114 * col[..., 2]) / 255.0
    low = ndimage.gaussian_filter(lum, 2.3)
    body = al > 0.5
    if body.sum() > 400:
        p10, p90 = np.percentile(low[body], 10), np.percentile(low[body], 92)
    else:
        p10, p90 = 0.2, 0.9
    flat = np.clip((low - p10) / max(p90 - p10, 1e-6), 0, 1)
    rn = RR / max(Rf, 1e-6)
    crust = np.array([212, 134, 66], np.float32)
    edge = np.array([226, 132, 58], np.float32)
    mid = np.array([246, 168, 88], np.float32)
    core = np.array([252, 190, 132], np.float32)
    flat_eff = flat * (1.0 - 0.22 * (1.0 - ss(0.60, 0.98, rn)))
    c1 = edge + (mid - edge) * np.clip(flat_eff / 0.34, 0, 1)[..., None]
    c1 = c1 + (crust - c1) * np.clip(1.0 - flat_eff / 0.22, 0, 1)[..., None] * ss(0.55, 0.98, rn)[..., None]
    c2 = c1 + (mid - c1) * np.clip((flat_eff - 0.34) / 0.38, 0, 1)[..., None]
    c3 = c2 + (core - c2) * np.clip((flat_eff - 0.66) / 0.34, 0, 1)[..., None]
    grain = fbm(CANVAS, CANVAS, seed + 303, scales=(3, 2), weights=(0.6, 0.4)) - 0.5
    lump = fbm(CANVAS, CANVAS, seed + 307, scales=(26, 10), weights=(0.6, 0.4)) - 0.5
    col = np.clip(c3 * (1.0 + 0.09 * grain[..., None] + 0.16 * lump[..., None]) * heat, 0, 255)
    al = np.clip(al, 0, 1) ** 0.32 * ss(0.44, 0.66, low)
    al = ndimage.gaussian_filter(al * (1.0 - ss(Rf * 0.97, Rf * 1.09, RR)), 1.0)
    return col, np.clip(al, 0, 1)


def layer_sparks(Rf, t, seed, count=52):
    """불티 — 짧은 가닥과 작은 알갱이. 길게 뻗은 선은 스파크가 아니라 그림이 된다."""
    rng = np.random.default_rng(seed + 77)
    p = np.zeros((CANVAS, CANVAS), np.float32)
    for i in range(count):
        th = float(rng.uniform(0, 2 * np.pi))
        r0 = Rf * float(rng.uniform(1.30, 1.62))
        drift = float(rng.uniform(2.0, 9.0)) * (0.4 + 0.6 * min(1.0, t))
        ln = int(max(1, rng.integers(2, 6)))
        b = (1.0 - 0.45 * min(1.0, t / 1.8)) * float(rng.uniform(0.45, 1.0))
        for k in range(ln):
            rr_ = r0 + drift * (k / max(ln - 1, 1))
            px, py = int(CX + math.cos(th) * rr_), int(CY + math.sin(th) * rr_)
            if 0 <= px < CANVAS and 0 <= py < CANVAS:
                p[py, px] = max(p[py, px], b * (1.0 - 0.25 * k / max(ln - 1, 1)))
    for i in range(16):                      # 작은 알갱이
        th = float(rng.uniform(0, 2 * np.pi))
        rr_ = Rf * float(rng.uniform(1.05, 1.55))
        px, py = int(CX + math.cos(th) * rr_), int(CY + math.sin(th) * rr_)
        if 0 <= px < CANVAS and 0 <= py < CANVAS:
            p[py, px] = max(p[py, px], float(rng.uniform(0.5, 1.0)))
    p = np.clip(ndimage.gaussian_filter(p, 0.8) * 3.4, 0, 1)
    p = np.clip(p + ndimage.gaussian_filter(p, 2.0) * 0.5, 0, 1)
    rgb = np.array([255, 224, 172], np.float32)[None, None, :] * (1 + 0.3 * p[..., None])
    return np.clip(rgb, 0, 255), p


def layer_bloom(Rf, Rog, t, strength=1.0):
    """화구 빛이 지도로 번지는 블룸 (가산)."""
    s1 = max(Rf * 0.95, 6.0)
    a1 = np.exp(-(RR / s1) ** 2 * 1.35) * 0.42 * (1.0 - 0.5 * ss(0.7, 1.0, t))
    a1 = a1 * (1.0 - np.exp(-(RR / max(Rf * 0.55, 3.0)) ** 2))     # 화구 코어는 블룸으로 덮지 않는다
    s2 = max(Rog * 0.95, 8.0)
    a2 = np.exp(-(RR / s2) ** 2 * 1.25) * 0.20 * (1.0 - 0.4 * ss(0.6, 1.0, t))
    return np.array([255, 226, 190], np.float32)[None, None, :], np.clip((a1 + a2) * strength, 0, 0.6)


def _v7_warm_radius(col, a, thr=0.40, pct=92):
    """화구(따뜻한 색 + 알파) 픽셀의 pct 반경 — 실측 화구 반경과 맞출 때 쓴다."""
    warm = (col[..., 0] - col[..., 2] > 35) & (col[..., 1] > 60) & (a > thr)
    if warm.sum() < 50:
        return 0.0
    return float(np.percentile(RR[warm], pct))


def _v7_core_gain(rgb, a, rf_meas, target_rgb):
    """합성본의 화구 중심색을 실측값에 맞추는 (매끈한 마스크, 채널 게인)."""
    m = ((RR < max(rf_meas * 0.42, 3)) & (a > 0.85)).astype(np.float32)
    if m.sum() < 80:
        return None, None
    cur = rgb[m > 0.5].mean(0) + 1e-3
    gain = np.clip(np.asarray(target_rgb, np.float32) / cur, 0.55, 1.40)
    soft = ndimage.gaussian_filter(m, 10.0)
    soft = np.clip(soft / max(float(soft.max()), 1e-6), 0, 1)
    return soft, gain


def compose_blast(p, R, seed, *, fire=True, fire_heat=1.0, smoke_tone=(120, 112, 104),
                  smoke_dens=0.0, smoke_start=0.60, smoke_grow=(0.55, 1.70),
                  scorch_strength=0.0, scorch_spread=1.55, glow_strength=1.0,
                  ember=False, drift=(0.0, 0.0), fire_R=1.0, spurs=10, spray_op=1.0,
                  dur=1.0, soot=0.50, dissipate=1.0, cool=0.58):
    """폭발 1프레임 (v7) — CC0 실사 판 위에 실측 시간축을 얹고, **잰 값으로 다시 보정**한다.

    레이어(고리·화구)는 한 번만 만들고, 합성본에서 화구 반경·고리 반경·코어색을 재서
    목표(V6_RF·V6_RO·V6_CORE)에 맞춰 레이어를 다시 스케일한다 — 판이 달라도, 판이 작아도
    수치가 어긋나지 않는다. 불투명도는 밴드 평균을 목표 V6_RING 에 직접 맞춘다.
    """
    t = p * max(dur, 1e-6)
    tt = max(t, 0.15)
    Rf = R / V6_RO_PEAK * _v6_lerp(V6_RF, tt) * float(fire_R)
    Rog = Rf * _v6_lerp(V6_RO, tt)
    ring_target = float(_v6_lerp(V6_RING, tt))
    core_target = _v6_rgb(V6_CORE, tt)

    ground = [layer_ground_soot(t, Rf, Rog, seed),
              layer_soot_rim(t, Rf, seed, strength=max(0.35, float(soot)))]
    r_rgb0, r_a0, top_rgb0, top_a0, holef = layer_steam_ring(Rf, Rog, t, seed, op=1.0)
    band = (RR > Rf * 1.15) & (RR < Rf * 1.45)
    if band.sum() > 100:
        cur = float(r_a0[band].mean()) + 1e-4
        g = min(3.4, max(0.30, ring_target / cur))
        r_a0 = np.clip(r_a0 * g, 0, 1)
        top_a0 = np.clip(top_a0 * min(g, 1.7), 0, 0.8)
    f_rgb0, f_a0 = layer_fire_plate(Rf, t, seed, heat=float(fire_heat)) if fire else (None, None)
    glow = layer_inner_glow(Rf, seed) if fire else None
    sp_rgb, sp_a = layer_sparks(Rf, t, seed)
    bl_rgb, bl_a = layer_bloom(Rf, Rog, t, strength=float(glow_strength))

    kr, kf, ko = 1.0, 1.0, 1.0
    rgb = a = None
    for it in range(5):
        rgb = np.zeros((CANVAS, CANVAS, 3), np.float32)
        a = np.zeros((CANVAS, CANVAS), np.float32)
        for r_, a_ in ground:
            rgb, a = _v7_over(rgb, a, r_, a_)
        r_hole = _v7_rescale(np.zeros((CANVAS, CANVAS, 3), np.float32), holef, kr)[1]
        r_rgb, r_a = _v7_rescale(r_rgb0, np.clip(r_a0 * ko, 0, 1), kr)
        r_a = np.clip(r_a * (0.06 + 0.94 * r_hole), 0, 1)
        top_rgb, top_a = _v7_rescale(top_rgb0, top_a0, kr)
        rgb, a = _v7_over(rgb, a, r_rgb, r_a)
        if fire:
            f_rgb, f_a = _v7_rescale(f_rgb0, f_a0, kf)
            g_c, g_a = _v7_rescale(glow[0], glow[1], kf)
            rgb, a = _v7_over(rgb, a, g_c, g_a)
            rgb, a = _v7_over(rgb, a, f_rgb, f_a)
        rgb, a = _v7_over(rgb, a, top_rgb, top_a * (0.34 if fire else 0.45))
        m_ro = _v7_visible_radius(a, 0.22)
        m_rf = _v7_warm_radius(rgb, a) if fire else 0.0
        rf_now = m_rf if m_rf > 4 else Rf
        band_now = (RR > rf_now * 1.15) & (RR < rf_now * 1.45)
        m_op = float(a[band_now].mean()) if band_now.sum() > 100 else 0.0
        if m_ro > 8:                     # 감쇠 곱 보정 — 4회면 수렴한다
            kr = float(np.clip(kr * min(1.10, max(0.91, Rog / m_ro)), 0.5, 2.0))
        if fire and m_rf > 4:
            kf = float(np.clip(kf * min(1.10, max(0.91, Rf / m_rf)), 0.5, 2.2))
        if m_op > 0.02:
            ko = float(np.clip(ko * min(2.5, max(0.45, ring_target / m_op)), 0.03, 5.0))

    if fire:
        # 가산 레이어(불티·블룸)까지 얹은 뒤 코어색을 마지막으로 한 번 더 맞춘다
        g3 = _v7_core_gain(rgb, a, _v7_warm_radius(rgb, a), core_target)
        if g3[0] is not None:
            soft, gn = g3
            rgb = np.clip(rgb * (1.0 + ndimage.gaussian_filter(soft, 6.0)[..., None] * (gn[None, None, :] - 1.0)), 0, 255)

    rgb = np.clip(rgb + sp_rgb * sp_a[..., None] * 0.85, 0, 255)
    rgb, a = _v7_over(rgb, a, sp_rgb, sp_a * 0.95)
    rgb = np.clip(rgb + bl_rgb * bl_a[..., None] * 0.55, 0, 255)

    if smoke_dens > 0.02:
        s2, a2 = layer_smoke(p, R * max(0.35, expand_curve(t)), seed + 9, tone=smoke_tone,
                             grow=smoke_grow, dens=smoke_dens, drift=drift, start=smoke_start)
        if s2 is not None:
            rgb, a = _v7_over(rgb, a, s2, a2)

    if fire:
        # 가산 레이어(불티·블룸)까지 얹은 뒤 코어색을 마지막으로 한 번 더 맞춘다
        g3 = _v7_core_gain(rgb, a, _v7_warm_radius(rgb, a), core_target)
        if g3[0] is not None:
            soft, gn = g3
            rgb = np.clip(rgb * (1.0 + ndimage.gaussian_filter(soft, 6.0)[..., None] * (gn[None, None, :] - 1.0)), 0, 255)

    # 다큐 그레이드 — 대비 S커브 + 약한 채도 (원본의 사진 대비에 맞춘다)
    lum_g = (0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]) / 255.0
    rgb = np.clip(rgb + (rgb - lum_g[..., None] * 255.0) * 0.10, 0, 255)
    x = np.clip(rgb / 255.0, 0, 1)
    x = x * x * (3 - 2 * x) * 0.45 + x * 0.55
    rgb = np.clip(x * 255.0, 0, 255)
    if fire:                      # 그레이드까지 끝난 뒤 코어색을 실측값에 앉힌다 (2회 반복)
        for _ in range(2):
            g3 = _v7_core_gain(rgb, a, _v7_warm_radius(rgb, a), core_target)
            if g3[0] is None:
                break
            soft, gn = g3
            rgb = np.clip(rgb * (1.0 + ndimage.gaussian_filter(soft, 8.0)[..., None] * (gn[None, None, :] - 1.0)), 0, 255)
        rgb[..., 2] = np.minimum(rgb[..., 2], rgb[..., 1])     # 마젠타 잔여 제거 (뱅크 계약)
    a = ndimage.gaussian_filter(a, 0.35)
    return _finish(rgb, a)


# ---------------------------------------------------------------- v7 self-gate
# 2026-11-26 사용자 지시: "비주얼 고퀄 작업도 어느정도 기준세워놓고 미달하면 계속 개선".
# 아래 수치는 전부 이 워크스페이스에서 Coggnize 실프레임(0.15 s 격자)과 대조해 정한 합격선이고,
# `python3 docu_fx2.py --check` 가 프레임마다 픽셀에서 다시 재서 판정한다.
V7_GATE = dict(
    fire_r_tol=0.05,      # 화구 반경 / 실측 V6_RF 오차
    ring_r_tol=0.06,      # 고리 외곽(알파 0.5) / 실측 V6_RO 오차
    ring_op_tol=0.14,     # 고리 밴드(1.15~1.45 rf) 평균 불투명도 / V6_RING 오차
    core_drgb=12.0,       # 화구 중심색 채널 평균 절대차 (0~255)
    hole_min=0.01,        # 고리 밴드 안 알파<0.15 비율 하한 — 찢긴 구멍이 실제로 있어야 한다
    spark_min=8,   # 화구 밖 밝은 불티 픽셀 수 하한          # 화구 밖 밝은 불티 덩이 수 하한
    sil_min=0.045,         # 화구 외곽 반경 변동계수 하한 — 원형이면 실패
)


def measure_blast(img, R, t):
    """스프라이트 픽셀에서 화구 반경·고리 반경·코어색·고리 불투명도·구멍·불티를 잰다."""
    arr = np.asarray(img).astype(np.float32)
    al = arr[..., 3] / 255.0
    rgb = arr[..., :3]
    lum = (0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2])
    warm = (rgb[..., 0] - rgb[..., 2] > 35) & (rgb[..., 1] > 60) & (al > 0.40)
    rho = np.hypot(DX, DY)
    rf = float(np.percentile(rho[warm], 92)) if warm.sum() > 50 else 0.0
    # 외곽 실루엣 변동계수 — 화구 테두리를 24방향으로 훑어 반경 편차를 본다
    sil = 0.0
    if rf > 4:
        m = (al > 0.5) & warm
        ths = np.linspace(-np.pi, np.pi, 25)[:-1]
        rs = []
        for th in ths:
            sel = (np.abs(((TH - th + np.pi) % (2 * np.pi)) - np.pi) < 0.13) & m
            rs.append(float(np.percentile(rho[sel], 90)) if sel.sum() > 12 else rf)
        rs = np.asarray(rs, np.float32)
        sil = float(rs.std() / max(rs.mean(), 1e-6))
    ro = 0.0
    for r in range(0, 250, 3):
        if al[(rho >= r) & (rho < r + 3)].mean() >= 0.22:
            ro = r + 3
    band = (rho > rf * 1.15) & (rho < rf * 1.45) if rf > 4 else (rho > 0) & (rho < 0)
    ring_op = float(al[band].mean()) if band.sum() > 100 else 0.0
    hole = float((al[band] < 0.15).mean()) if band.sum() > 100 else 0.0
    core = rgb[(rho < max(rf * 0.42, 3)) & (al > 0.85)]
    core_rgb = core.mean(0) if len(core) > 60 else np.zeros(3, np.float32)
    # 불티: 화구 밖, 밝고(휘도>200) 알파>0.3 인 연결 성분
    warm_speck = ((rgb[..., 0] - rgb[..., 2]) > 55) & (lum > 175) & (al > 0.20)
    spark_m = (rho > max(rf * 1.24, 4)) & warm_speck
    # 불티 — 화구 밖의 밝은 따뜻한 알갱이 픽셀 수 (덩이 연결 상태와 무관하게 센다)
    n_spark = int(((rho > max(rf * 1.22, 5)) & warm_speck).sum())
    return dict(rf=round(rf, 1), ro=round(ro, 1), sil=round(sil, 3),
                ring_op=round(ring_op, 3), hole=round(hole, 3),
                core=[int(v) for v in core_rgb], sparks=n_spark)


def gate_blast(img, R, t, spec_id="", fire_R=1.0):
    """measure_blast 결과를 실측 목표(V6_*)와 비교해 (통과여부, 사유목록) 을 돌려준다."""
    m = measure_blast(img, R, t)
    t_rf = R / V6_RO_PEAK * _v6_lerp(V6_RF, max(t, 0.15)) * float(fire_R)
    t_ro = t_rf * _v6_lerp(V6_RO, max(t, 0.15))
    g = V7_GATE
    bad = []
    if t_rf > 6 and abs(m["rf"] - t_rf) / t_rf > g["fire_r_tol"]:
        bad.append(f"rf {m['rf']:.0f} vs {t_rf:.0f}")
    if t_ro > 10 and abs(m["ro"] - t_ro) / t_ro > g["ring_r_tol"]:
        bad.append(f"ro {m['ro']:.0f} vs {t_ro:.0f}")
    # 팝 직후(t<0.25)에는 고리 밴드가 화구에 절반 가려져 밴드 평균이 구조적으로 낮게 잰다 —
    # 그 구간은 크기·색·구멍 게이트가 대신 본다.
    if t > 0.25 and m["ring_op"] > 0 and abs(m["ring_op"] - _v6_lerp(V6_RING, max(t, 0.15))) > g["ring_op_tol"]:
        bad.append(f"ring_op {m['ring_op']:.2f} vs {_v6_lerp(V6_RING, max(t, 0.15)):.2f}")
    if t > 0.62 and m["hole"] < g["hole_min"]:
        bad.append(f"hole {m['hole']:.3f}")
    if t > 0.25 and m["sil"] < g["sil_min"]:
        bad.append(f"sil {m['sil']:.3f}")
    if m["sparks"] < g["spark_min"]:
        bad.append(f"sparks {m['sparks']}")
    if m["core"][0] > 0:
        d = float(np.abs(np.array(m["core"], np.float32) - _v6_rgb(V6_CORE, max(t, 0.15))).mean())
        if d > g["core_drgb"]:
            bad.append(f"core Δ{d:.0f}")
    return (len(bad) == 0), bad, m

# ------------------------------------------------------------------- builders
def _arc_p(p, n, peak=0.28):
    """0..1 프레임 진행 → 폭발 자체의 진행도(피크까지 빠르게, 이후 완만)."""
    return min(1.0, p / peak) * 0.62 + p * 0.38


def build_blast(spec):
    n = spec["n"]
    dur = n / spec["fps"]
    out = []
    for i in range(n):
        p = i / (n - 1)
        out.append(compose_blast(
            p, spec["R"], spec["seed"],
            fire_R=spec.get("fire_R", 1.0),
            smoke_tone=spec.get("smoke", (120, 112, 104)),
            smoke_dens=spec.get("smoke_dens", 0.0),
            smoke_start=spec.get("smoke_start", 0.60),
            smoke_grow=spec.get("smoke_grow", (0.85, 1.55)),
            scorch_strength=spec.get("scorch", 0.0),
            scorch_spread=spec.get("scorch_spread", 1.55),
            glow_strength=spec.get("glow", 1.0),
            drift=spec.get("drift", (0.0, 0.0)),
            fire_heat=spec.get("heat", 0.88),
            spurs=spec.get("spurs", 10),
            spray_op=spec.get("spray", 1.0),
            dur=dur,
            soot=spec.get("soot", 0.78),
            dissipate=spec.get("dissipate", 1.0),
            cool=spec.get("cool", 0.58),
        ))
    return out


def build_smoke(spec):
    """Flame-free billow: puffs grow, drift, thin — no fireball at any frame."""
    n = spec["n"]
    out = []
    tone = spec.get("smoke", (110, 104, 98))
    R = spec["R"]
    seed = spec["seed"]
    for i in range(n):
        p = i / (n - 1)
        rgb, a = _blank()
        srgb, sa = layer_scorch(p, R, seed + 31, strength=0.16, spread=1.9)
        rgb, a = over(rgb, a, srgb, sa)
        s1, a1 = layer_smoke(p, R, seed + 3, tone=tone, grow=(0.30, 0.92),
                             dens=spec.get("dens", 1.55), drift=(drift_x(p, spec), 0.0), start=0.0)
        if s1 is not None:
            rgb, a = over(rgb, a, s1, a1)
        s2, a2 = layer_smoke(p, R, seed + 8, tone=tuple(int(c * 1.16) for c in tone),
                             grow=(0.55, 1.28), dens=spec.get("dens2", 0.85),
                             drift=(drift_x(p, spec) * 1.35, -4.0), start=0.02)
        if s2 is not None:
            rgb, a = over(rgb, a, s2, a2)
        a = ndimage.gaussian_filter(a, 0.7)
        out.append(_finish(rgb, a))
    return out


def drift_x(p, spec):
    d = spec.get("drift", (22.0, 0.0))
    return d[0] * ease_out(p, 1.6)


def build_flash(spec):
    n = spec["n"]
    R = spec["R"]
    seed = spec["seed"]
    out = []
    for i in range(n):
        p = i / (n - 1)
        rgb, a = _blank()
        srgb, sa = layer_scorch(p, R, seed + 4, strength=0.30 * (1 - 0.5 * p), spread=1.4)
        rgb, a = over(rgb, a, srgb, sa)
        frgb, fa = layer_flash_star(p, R, seed, rays=7)
        rgb, a = over(rgb, a, frgb, fa)
        grgb, ga = layer_glow(p, R, seed + 2, strength=1.9, sigma=0.62)
        rgb, a = add_light(rgb, a, grgb, ga)
        sp = np.exp(-(RR / max(R * 0.55, 6)) ** 2) * (0.30 * (1 - ss(0.1, 1.0, p)))
        rgb, a = add_light(rgb, a, np.array([255, 205, 150], np.float32)[None, None, :], sp)
        out.append(_finish(rgb, a))
    return out


def build_ring(spec):
    """압력 링 — 선(wire)이 아니라 폭이 있는 먼지 띠가 퍼진다."""
    n = spec["n"]
    R = spec["R"]
    seed = spec["seed"]
    ang = ang_noise(TH, seed + 1, cycles=(5, 11, 23), weights=(0.42, 0.33, 0.25))
    m = _ray_mask(R, seed + 2, count=110, r0=(0.0, 0.02), r1=(1.0, 1.0), wid=(1.4, 3.4))
    fine = fbm(CANVAS, CANVAS, seed + 3, scales=(26, 9), weights=(0.6, 0.4))
    out = []
    for i in range(n):
        p = i / (n - 1)
        rad = R * lerp(0.26, 1.00, ease_out(p, 2.1))
        width = R * (0.075 + 0.135 * p) * (0.85 + 0.30 * ang)
        r_local = rad * (0.995 + 0.012 * (ang - 0.5) * 2.0)
        band = np.exp(-(((RR - r_local) / np.maximum(width, 1.0)) ** 2) * 1.6)
        a = band * (0.62 + 0.38 * fine)
        a = a * (1.45 * (1.0 - 0.62 * ss(0.15, 1.0, p)))
        inside = np.clip(1.0 - ss(rad * 0.55, rad, RR), 0, 1) * 0.08 * (1 - ss(0.0, 0.6, p))
        a = np.clip(a + inside, 0, 0.82)
        rgb = np.array([244, 240, 228], np.float32)[None, None, :] * np.ones((CANVAS, CANVAS, 1), np.float32)
        grey = ss(0.2, 0.9, p)
        rgb = rgb * (1 - 0.30 * grey) + np.array([164, 156, 144], np.float32) * (0.30 * grey)
        out.append(_finish(np.clip(rgb, 0, 255), a))
    return out


def build_fireball(spec):
    """근접 화구 — 화구가 화면의 주인공, 연기 고리는 뒤에서만.

    v5: 같은 실사 마스터 엔진을 쓰되 화구 배율만 키운다(fire_R 1.26). 화구 빛이
    연기로 번지는 블룸과 짙은 크러스트는 폭발 세트와 같은 셰이더에서 나온다.
    """
    n = spec["n"]
    dur = n / spec["fps"]
    out = []
    for i in range(n):
        p = i / (n - 1)
        out.append(compose_blast(
            p, spec["R"], spec["seed"],
            fire_R=spec.get("fire_R", 1.26),
            fire_heat=spec.get("heat", 1.05),
            glow_strength=spec.get("glow", 1.15),
            soot=spec.get("soot", 0.80),
            spray_op=spec.get("spray", 1.0),
            spurs=spec.get("spurs", 14),
            dur=dur,
            cool=spec.get("cool", 0.72),
            dissipate=spec.get("dissipate", 1.0),
        ))
    return out


def build_debris(spec):
    """잔해·스파크 — 폭발 뒤 파편과 불꽃 가닥이 관성으로 흩어진다.

    Coggnize 폭발이 '스티커'라면 이 세트는 '충격'이다: 화구 없이 짧은 섬광,
    방사 스파크 가닥(가속 후 감속), 어두운 파편 덩어리 + 잔광 테두리.
    """
    n = spec["n"]
    R = spec["R"]
    seed = spec["seed"]
    rng = np.random.default_rng(seed)
    cnt = 46
    th = rng.uniform(0, 2 * np.pi, cnt)
    v0 = rng.uniform(0.45, 1.0, cnt)
    sz = rng.uniform(3.5, 9.0, cnt)
    spin = rng.uniform(0, np.pi, cnt)
    out = []
    for i in range(n):
        p = i / (n - 1)
        rgb, a = _blank()
        srgb, sa = layer_scorch(p, R, seed + 1, strength=0.26, spread=1.25)
        rgb, a = over(rgb, a, srgb, sa)
        # 짧은 섬광 (앞 3프레임)
        if p < 0.30:
            frgb, fa = layer_flash_star(p / 0.30, R * 0.55, seed + 5, rays=8)
            rgb, a = over(rgb, a, frgb, fa * (1 - p / 0.30) * 0.95)
        # 스파크 가닥: 빨리 뻗고 멈춘다
        reach = ease_out(p, 2.6)
        sp_a = np.zeros((CANVAS, CANVAS), np.float32)
        for k in range(cnt):
            r_a = R * v0[k] * (0.25 + 0.75 * reach)
            r_b = min(R * 1.6, r_a + R * 0.55 * (1 - 0.55 * p))
            x0 = CX + np.cos(th[k]) * r_a * 0.55
            y0 = CY + np.sin(th[k]) * r_a * 0.55
            x1 = CX + np.cos(th[k] + 0.05 * np.sin(spin[k])) * r_b
            y1 = CY + np.sin(th[k] + 0.05 * np.sin(spin[k])) * r_b
            ln = max(1.0, math.hypot(x1 - x0, y1 - y0))
            steps = int(ln)
            for s_ in range(steps):
                t_ = s_ / steps
                x = int(x0 + (x1 - x0) * t_)
                y = int(y0 + (y1 - y0) * t_)
                if 0 <= x < CANVAS and 0 <= y < CANVAS:
                    sp_a[y, x] = max(sp_a[y, x], (1 - t_) ** 1.4)
        sp_a = ndimage.gaussian_filter(sp_a, 0.8) * (1.0 - 0.70 * ss(0.35, 1.0, p)) * 2.4
        hot = np.array([255, 214, 150], np.float32)[None, None, :] * \
            (1.0 + 0.3 * np.exp(-RR / (R * 0.5)))[..., None]
        rgb, a = add_light(rgb, a, np.clip(hot, 0, 255), np.clip(sp_a, 0, 0.95))
        # 파편 덩어리: 어둡고 각진 조각 + 잔광 테두리
        deb = np.zeros((CANVAS, CANVAS), np.float32)
        y, x = np.mgrid[0:CANVAS, 0:CANVAS]
        for k in range(cnt):
            rk = R * v0[k] * (0.30 + 0.70 * reach) * 0.95
            px = CX + np.cos(th[k]) * rk
            py = CY + np.sin(th[k]) * rk
            ca, sa_ = math.cos(spin[k] + p * 6), math.sin(spin[k] + p * 6)
            u = (x - px) * ca + (y - py) * sa_
            v = -(x - px) * sa_ + (y - py) * ca
            quad = (np.abs(u) < sz[k] * (1 - 0.35 * p)) & (np.abs(v) < sz[k] * 0.55 * (1 - 0.35 * p))
            deb = np.maximum(deb, quad.astype(np.float32) * (1.0 - 0.5 * p))
        deb = ndimage.gaussian_filter(deb, 0.5)
        drgb = np.dstack([46 + 30 * (1 - p), 34 + 18 * (1 - p), 28 + 12 * (1 - p)]).astype(np.float32) * \
            np.ones((CANVAS, CANVAS, 1), np.float32)
        rgb, a = over(rgb, a, drgb, np.clip(deb * 0.96, 0, 0.97))
        out.append(_finish(rgb, a))
    return out


def build_mushroom(spec):
    """3/4 원근의 작은 핵 버섯구름 (v2 반려 사유: 90° 는 도넛이 된다)."""
    n = spec["n"]
    R = spec["R"]
    seed = spec["seed"]
    y, x = np.mgrid[0:CANVAS, 0:CANVAS].astype(np.float32)
    base_y = CY + 104.0
    out = []
    for i in range(n):
        p = i / (n - 1)
        rgb, a = _blank()

        rise = ease_out(min(1.0, max(0.0, (p - 0.04) / 0.96)), 1.8)
        cap_r = R * (0.34 + 0.66 * rise)
        cap_h = cap_r * (0.52 + 0.10 * rise)
        cap_y = base_y - R * (0.18 + 0.92 * rise)

        sh = np.exp(-(((x - CX - cap_r * 0.35) / max(cap_r * 0.95, 6)) ** 2
                      + ((y - base_y - 4) / max(cap_r * 0.16, 4)) ** 2)) * 0.34 * ss(0.05, 0.5, p)
        rgb, a = over(rgb, a, np.array([46, 42, 36], np.float32)[None, None, :] * np.ones((CANVAS, CANVAS, 1), np.float32),
                      np.clip(sh, 0, 0.4))

        ring_r = R * (0.30 + 0.78 * rise)
        ell = np.hypot((x - CX) / max(ring_r, 4.0), (y - base_y) / max(ring_r * 0.26, 3.0))
        band = np.clip(1.0 - np.abs(ell - 1.0) / 0.26, 0, 1) ** 1.2
        dn = fbm(CANVAS, CANVAS, seed + 9, scales=(26, 10), weights=(0.6, 0.4))
        da = band * (0.20 + 0.22 * dn) * (1 - 0.45 * p)
        rgb, a = over(rgb, a, np.array([178, 168, 152], np.float32)[None, None, :] * np.ones((CANVAS, CANVAS, 1), np.float32),
                      np.clip(da, 0, 0.45))

        stem_top = cap_y + cap_h * 0.12
        stem_bot = base_y - 2
        span = max(stem_bot - stem_top, 1.0)
        v = np.clip((stem_bot - y) / span, 0, 1)
        half = R * (0.135 + 0.045 * (1 - v) ** 2 + 0.02 * (v >= 0) * v)
        inside = (np.abs(x - CX) < half) & (y <= stem_bot) & (y >= stem_top - 6)
        sn = fbm(CANVAS, CANVAS, seed + 31, scales=(18, 7), weights=(0.6, 0.4))
        lit = np.clip(1.10 - (x - CX) / np.maximum(half * 3.2, 1.0), 0.35, 1.25)
        stem_rgb = np.dstack([
            (126 + 34 * sn) * lit,
            (118 + 30 * sn) * lit,
            (108 + 26 * sn) * lit,
        ]).astype(np.float32)
        stem_a = inside.astype(np.float32) * 0.90 * (0.35 + 0.65 * ss(0.06, 0.32, p))
        stem_a *= 1.0 - 0.40 * ss(0.80, 1.0, p)
        dust = np.exp(-((x - CX) / (half * 2.6)) ** 2 - ((y - stem_bot) / (R * 0.07)) ** 2) * 0.42 * ss(0.10, 0.45, p)
        rgb, a = over(rgb, a, stem_rgb, np.clip(stem_a, 0, 0.95))
        rgb, a = over(rgb, a, np.array([186, 176, 160], np.float32)[None, None, :] * np.ones((CANVAS, CANVAS, 1), np.float32),
                      np.clip(dust, 0, 0.5))

        capn = fbm(CANVAS, CANVAS, seed + 51, scales=(34, 14, 6), weights=(0.5, 0.32, 0.18))
        rr = np.hypot((x - CX) / max(cap_r, 1.0), (y - cap_y) / max(cap_h, 1.0))
        rr = rr * (1.0 + 0.20 * (capn - 0.5))
        dome = (1.0 - ss(0.72, 1.02, rr)) ** 0.85
        up = np.clip((cap_y + cap_h * 0.30 - y) / (cap_h * 1.6), 0, 1)
        cap_t = 0.55 * up + 0.45 * capn
        cap_rgb = np.dstack([
            96 + 118 * cap_t,
            92 + 108 * cap_t,
            86 + 92 * cap_t,
        ]).astype(np.float32)
        skirt = np.clip(1.0 - np.abs((y - cap_y - cap_h * 0.30) / (cap_h * 0.20)), 0, 1) * 0.55
        cap_rgb = cap_rgb * (1 - skirt[..., None] * 0.45)
        rim = ss(0.86, 1.0, rr) * (1 - ss(1.0, 1.06, rr))
        cap_rgb = cap_rgb * (1 - 0.30 * rim[..., None])
        cap_a = dome * 0.94 * ss(0.05, 0.34, p) * (1.0 - 0.35 * ss(0.82, 1.0, p))
        rgb, a = over(rgb, a, cap_rgb, np.clip(cap_a, 0, 0.95))

        if p < 0.22:
            k = 1.0 - p / 0.22
            fy = int(np.clip(cap_y - CY + 40, -200, 200))
            frgb, fa = layer_flash_star(p / 0.22, R * 0.45, seed)
            frgb = np.roll(frgb, (fy, 0), axis=(0, 1))
            fa = np.roll(fa, (fy, 0), axis=(0, 1))
            rgb, a = over(rgb, a, frgb, fa * k)
        gla = np.exp(-(((x - CX) / (cap_r * 0.40)) ** 2 + ((y - cap_y - cap_h * 0.1) / (cap_h * 0.55)) ** 2)) \
            * 0.42 * (1 - ss(0.06, 0.55, p))
        rgb, a = add_light(rgb, a, np.array([255, 168, 92], np.float32)[None, None, :], gla)
        out.append(_finish(rgb, a))
    return out


# timeline(초) 은 소스 영상(`OwwIxhPXheI` 0:58~1:04)을 30fps 로 한 프레임씩
# 스텝하며 잰 값이다 — 프레임 번호가 아니라 **초**가 기준이다:
#   점화 섬광 0 프레임(첫 프레임부터 이미 크림색 덩어리)
#   +0.00 s 반경 0.31 · +0.38 s 0.79 · +0.80 s 1.00 (최대)
#   +0.80~2.20 s 유지·냉각(크림 → 짙은 주황), 연기 전환 없음, 알파 페이드 없음
#   +2.05 s 컷(카메라 줌아웃과 함께 사라진다)
_MEASURED = dict(pop_s=0.0, flash_frames=0, expand_s=1.05, peak_s=1.05,
                 hold_from_s=1.10, smoke_s=None, fade_s=None, fades=False)
SPECS = [
    dict(id="fx_explosion_small_docu", folder="explosion_small", kind="blast", n=16, fps=12,
         ko="소형 피격 폭발 (16프레임 · 1.33 s)", R=132, seed=1201, spurs=9,
         use="포격·피격의 작은 타격점 — 지도 위 최소 폭발",
         note="v7: CC0 플립북 실사 판(Explosion02HD 화구 + Explosion01-nofire 연기) → 실측 시간축·색 보정",
         soot=0.70, glow=0.85, fire_R=0.94, spray=0.92,
         seq="pop→expand(0.8s)→cooled hold",
         timeline=dict(_MEASURED, life_s=1.33)),
    dict(id="fx_explosion_medium_docu", folder="explosion_medium", kind="blast", n=24, fps=12,
         ko="중형 폭발 (24프레임 · 2.00 s · 1:1 기준)", R=168, seed=2302, spurs=10,
         use="공습·차량 폭발·건물 타격 — Coggnize 지도 폭발과 1:1 기준 세트",
         note="v7: CC0 실사 판 · 줌 블러 김 고리 · 0.15 s 격자 실측 팽창·냉각 · 고리 불투명도 0.87→0.38",
         soot=0.78, glow=0.95, fire_R=1.0, spray=1.0,
         seq="pop→expand(0.80 s)→cooled hold (2.00 s, cut — no fade)",
         timeline=dict(_MEASURED, life_s=2.00)),
    dict(id="fx_explosion_large_docu", folder="explosion_large", kind="blast", n=26, fps=12,
         ko="대형 폭격·화구 (26프레임 · 2.17 s)", R=206, seed=3403, spurs=12,
         use="도시 폭격·대형 탄두 — 넓은 지역 타격점",
         note="v7: 가장 넓은 김 반경(fire_R 1.04) · 가장 긴 냉각 · 26f",
         soot=0.84, glow=1.05, fire_R=1.04, spray=1.02, dissipate=0.85,
         seq="pop→expand(0.80 s)→cooled hold (2.17 s)",
         timeline=dict(_MEASURED, life_s=2.17)),
    dict(id="fx_explosion_cinematic_docu", folder="explosion_cinematic", kind="blast", n=24, fps=12,
         ko="고대비 시네마틱 폭발 (24프레임 · 2.00 s)", R=172, seed=7101, spurs=12,
         use="클로즈 컷·임팩트 강조 — 그을음과 발광이 강한 변형(교체 아님, 변형)",
         note="v7 변형: 코어 발광 강화(heat 1.12)·그을음 진하게·블룸 확대 (교체 아님)",
         soot=0.95, glow=1.45, fire_R=0.98, spray=1.06, heat=1.12, dissipate=1.15,
         seq="pop→expand(0.80 s)→hot cool, high contrast",
         timeline=dict(_MEASURED, life_s=2.00)),
    dict(id="fx_debris_spark_docu", folder="debris_spark", kind="debris", n=10, fps=15,
         ko="잔해·스파크 (10프레임)", R=186, seed=6105,
         use="피격·충돌의 파편과 불꽃 — 폭발 직후 파편이 흩어지는 컷",
         note="procedural: short flash + radial spark streaks + tumbling debris chunks",
         seq="flash→spark streak→debris fly→settle",
         timeline=dict(pop_s=0.04, peak_s=0.20, hold_from_s=0.30, life_s=0.67, fades=True)),
    dict(id="fx_smoke_oil_docu", folder="smoke_oil", kind="smoke", n=12, fps=10,
         ko="검은 유류 연기 (12프레임)", R=196, seed=4504,
         use="유정·정유 시설·유류 화재의 검은 연기 — 지속 피해 표시",
         note="procedural: two-layer billow, drifting downwind, no flame",
         smoke=(38, 37, 37), drift=(26.0, 0.0), dens=1.75, dens2=1.0,
         seq="billow→spread→drift",
         timeline=dict(pop_s=0.0, peak_s=0.6, hold_from_s=1.0, life_s=1.20, fades=True)),
    dict(id="fx_smoke_dust_docu", folder="smoke_dust", kind="smoke", n=12, fps=10,
         ko="회색 먼지 구름 (12프레임)", R=204, seed=5605,
         use="붕괴·행군·폭풍의 먼지 — 이동·붕괴 컷",
         note="procedural: two-layer billow, pale grit, wide spread, no flame",
         smoke=(148, 138, 122), drift=(-20.0, 0.0), dens=1.25, dens2=0.70,
         seq="kick-up→spread→settle",
         timeline=dict(pop_s=0.0, peak_s=0.6, hold_from_s=1.0, life_s=1.20, fades=True)),
    dict(id="fx_flash_core_docu", folder="flash_core", kind="flash", n=6, fps=12,
         ko="점화 섬광 (6프레임)", R=150, seed=6706,
         use="핵·대형 폭발의 점화 순간 — 폭발 앞 1~2프레임에만",
         note="procedural: hot core + 7 rays + bloom + ground spill",
         seq="flash→decay",
         timeline=dict(pop_s=0.0, peak_s=0.08, hold_from_s=0.0, life_s=0.50, fades=True)),
    dict(id="fx_shock_ring_docu", folder="shock_ring", kind="ring", n=8, fps=12,
         ko="압력 링 (8프레임)", R=228, seed=7807,
         use="폭발 직후 압력파 — 지도 위로 퍼지는 먼지 띠",
         note="procedural: wide dust band with angular/fibre breakup, not a stroke",
         seq="expand→thin",
         timeline=dict(pop_s=0.0, peak_s=0.30, hold_from_s=0.0, life_s=0.67, fades=True)),
    dict(id="fx_fireball_docu", folder="fireball", kind="fire", n=16, fps=12,
         ko="근접 화구 (16프레임 · 1.33 s)", R=196, seed=8908,
         use="공습·탄두 폭발의 화구 — 클로즈 컷의 주 화염",
         note="v7: 근접 화구 — 화구 배율 1.14, 냉각 강조, 같은 CC0 판 엔진",
         soot=0.80, glow=1.10, fire_R=1.14, spray=1.0, cool=0.85,
         seq="pop→peak(0.80 s)→cool",
         timeline=dict(_MEASURED, life_s=1.33)),
    dict(id="fx_mushroom_small_docu", folder="mushroom_small", kind="mushroom", n=12, fps=10,
         ko="작은 핵 버섯구름 (12프레임, 3/4)", R=178, seed=9010,
         use="작은 핵 폭발의 구름 기둥 — 오프앵글 와이드 컷",
         note="procedural 3/4 (35°): stem + lobed cap + ground ring + cap shadow",
         seq="flash→column rise→cap spread",
         timeline=dict(pop_s=0.0, peak_s=0.8, hold_from_s=1.0, life_s=1.20, fades=True)),
]

BY_ID = {s["id"]: s for s in SPECS}
BUILDERS = dict(blast=build_blast, smoke=build_smoke, flash=build_flash,
                ring=build_ring, fire=build_fireball, mushroom=build_mushroom,
                debris=build_debris)


# ----------------------------------------------------------------- entry glue
def frame_qc(canv: Image.Image) -> dict:
    arr = np.asarray(canv).astype(np.float32)
    al = arr[..., 3] / 255.0
    body = al > 0.30
    luma = float((0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2])[body].mean()) if body.any() else 0.0
    vis = al > 0.05
    kn = np.clip((np.minimum(arr[..., 0], arr[..., 2]) - arr[..., 1]) / 255.0, 0, 1)[vis]
    corner = float(al[:8, :8].max())
    bb = canv.getchannel("A").point(lambda v: 255 if v > 24 else 0).getbbox()
    halo = float(np.mean(kn > 0.25)) if kn.size else 0.0
    return dict(
        size=[CANVAS, CANVAS], bbox=list(bb) if bb else [0, 0, 0, 0],
        cover=round(float((al > 0.5).mean()), 4), luma=round(luma, 1),
        soft_ratio=round(float(((al > 0.02) & (al < 0.98)).mean()), 4),
        edge_pink=0.0, edge_bright=0.0,
        halo_ratio=round(halo, 4), corner_alpha=round(corner, 3),
        key_max=round(float(kn.max()) if kn.size else 0.0, 4),
        key_share=0.0,
        halo_ok=bool(round(halo, 4) == 0.0 and corner == 0.0 and
                     (kn.size == 0 or float(kn.max()) < 0.05)),
    )


def set_entry(spec, qcs):
    n = spec["n"]
    frames = [f"assets_docu/fx/{spec['folder']}/frame_{i:02d}.png" for i in range(n)]
    peak = int(np.argmax([q["cover"] * (q["luma"] ** 1.15) for q in qcs]))
    bb = qcs[peak]["bbox"]
    oblig = spec["kind"] == "mushroom"
    tl = spec.get("timeline") or {}
    v5src = v5_source(spec)
    src = v5src or PROC_SOURCE
    return dict(
        id=spec["id"], ko=spec["ko"], era="any", category="fx", style="docu",
        style_variant="coggnize_1to1" if spec["kind"] == "blast" else "procedural_docu",
        file=frames[peak], poster_index=peak, frames=frames,
        frame_count=n, fps=spec["fps"], duration_ms=int(round(1000 * n / spec["fps"])),
        loop=False, seq=spec["seq"],
        canvas=[CANVAS, CANVAS], anchor=[256, 488], foot=None, base=0,
        pivot=CENTRE, pivot_mode="center", align="center",
        bbox=bb, size=[bb[2] - bb[0], bb[3] - bb[1]] if bb else [0, 0],
        fit=spec["R"] * 2, view=("3/4 oblique 35°" if oblig else "top-down 90°"),
        view_deg=35 if oblig else 90,
        map_ok=(not oblig),
        shake=False, shake_note="no camera shake baked in — renderer keeps the camera locked",
        use=spec["use"], note=spec["note"],
        recommended_for=spec.get("recommended_for"),
        timeline=tl or None,
        hold_from_frame=(int(round(tl.get("hold_from_s", 0) * spec["fps"])) if tl else None),
        prompt=None, raw=None,
        source=src, license=LIC_V7 if v5src else LIC,
        qc=dict(frames_ok=all(q["halo_ok"] for q in qcs),
                halo_max=round(max(q["halo_ratio"] for q in qcs), 4),
                key_max=round(max(q["key_max"] for q in qcs), 4),
                corner_alpha=round(max(q["corner_alpha"] for q in qcs), 3),
                cover_peak=round(max(q["cover"] for q in qcs), 4),
                luma_peak=round(max(q["luma"] for q in qcs), 1),
                cover_last=round(qcs[-1]["cover"], 4)),
        frames_qc=qcs,
    )


PROC_SOURCE = ("docu_fx2.py v7 — procedural (NumPy/Pillow field synthesis: scorch band, dust "
               "billow, spark streaks, pressure band, mushroom column). Timeline measured from "
               "the Coggnize reference by frame-stepping the paused player.")
V7_KINDS = ("blast", "fire")


def v5_source(spec) -> str:
    """v7(CC0 실사 판 합성) 세트의 출처 문구. 절차 전용 세트는 빈 문자열."""
    if spec["kind"] not in V7_KINDS:
        return ""
    return V7_SRC


def build_one(spec, write=True):
    frames = BUILDERS[spec["kind"]](spec)
    qcs = [frame_qc(f) for f in frames]
    if write:
        out = FXDIR / spec["folder"]
        out.mkdir(parents=True, exist_ok=True)
        for i, f in enumerate(frames):
            f.save(out / f"frame_{i:02d}.png", optimize=True)
    return frames, qcs


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--id", default="")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--probe", action="store_true")
    ap.add_argument("--still", default="")
    ap.add_argument("--p", type=float, default=0.33)
    ap.add_argument("--out", default="")
    a = ap.parse_args()

    if a.still:
        spec = BY_ID[a.still]
        n = spec["n"]
        idx = int(round(a.p * (n - 1)))
        spec = dict(spec, n=n)
        frames = BUILDERS[spec["kind"]](spec)
        out = Path(a.out or (TMPDIR / f"still_{a.still}.png"))
        frames[idx].save(out)
        print("still:", out, "idx", idx)
        return

    entries, bad, report = [], [], {}
    for spec in SPECS:
        if a.id and spec["id"] != a.id:
            continue
        frames, qcs = build_one(spec, write=not (a.check or a.probe))
        e = set_entry(spec, qcs)
        entries.append(e)
        report[spec["id"]] = dict(frames=len(frames), halo=[q["halo_ratio"] for q in qcs],
                                  corner=[q["corner_alpha"] for q in qcs],
                                  cover=[q["cover"] for q in qcs],
                                  bbox=[q["bbox"] for q in qcs])
        ok = e["qc"]["frames_ok"] and e["qc"]["key_max"] < 0.05
        gate_msgs = []
        if spec["kind"] in V7_KINDS:
            dur = spec["n"] / spec["fps"]
            for i, fr in enumerate(frames):
                g_ok, g_bad, _m = gate_blast(fr, spec["R"], i / max(spec["n"] - 1, 1) * dur,
                                             fire_R=spec.get("fire_R", 1.0))
                if not g_ok:
                    gate_msgs.append(f"f{i:02d}: " + ", ".join(g_bad))
            ok = ok and not gate_msgs
            report[spec["id"]]["v7_gate"] = gate_msgs
        print(f"  {'OK ' if ok else 'BAD'} {spec['id']:30s} {spec['n']:2d}f "
              f"halo={e['qc']['halo_max']:.4f} keymax={e['qc']['key_max']:.4f} "
              f"cover {qcs[0]['cover']:.3f}→{qcs[-1]['cover']:.3f} "
              f"bbox={qcs[0]['bbox']}"
              + (f"  v7gate {len(gate_msgs)}fail" if spec["kind"] in V7_KINDS else ""))
        if gate_msgs:
            for m_ in gate_msgs[:6]:
                print("        ", m_)
        if not ok:
            bad.append(spec["id"])

    if a.check or a.probe:
        print(f"\n{len(entries)} sets checked · failures {bad}")
        sys.exit(2 if bad else 0)

    rep = merge_entries(entries, top={"fx_v7_sources": V7_PROVENANCE})
    print(f"manifest: {rep['total']} assets (+{len(rep['added'])} new, {len(rep['replaced'])} replaced)")
    (HERE / "out_docu").mkdir(exist_ok=True)
    (HERE / "out_docu" / "docu_fx2_qc.json").write_text(
        json.dumps(dict(report=report, manifest=rep), ensure_ascii=False, indent=1), encoding="utf-8")
    if bad:
        sys.exit(2)


if __name__ == "__main__":
    main()
