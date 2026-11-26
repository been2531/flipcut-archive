#!/usr/bin/env python3
"""FlipCut · docu FX v4.1 — procedural blast engine, Coggnize 1:1 (measured).

v4.1 (2026-11-26) — 남은 두 갭을 닫았다: 솜다발 실오라기와 화구 크러스트 균열.

    v4.0                                      v4.1
    ----------------------------------------  --------------------------------
    둥근 원을 spoke 위에 이어 찍은 솜뭉치     겹쳐 쌓은 짧은 실오라기 4겹
    (경계가 둥글고 일정 = '도장 덩어리')      (`_shingle_mask`: 극좌표 bin = 가닥 하나)
    솜 색이 균일해 도넛으로 보임              가닥별 회색/아이보리 톤 (`sprof`/`samp`)
    화구 내부가 평평하고 균열이 얕음          보로노이 덩이 이음새 = 촘촘한 호박색 균열
                                              + 크러스트 근처 근흑 균열 (`_voronoi_seam`)
    크러스트가 두껍고 붉은 갈색 띠             얇고 들쭉날쭉한 근흑 테두리 + 내부 검은 곰
    화구-솜 사이에 갈색 그을음만 보임          안쪽 반투명 회색 베일 (`layer_spray_veil`)

What changed from v3 → v4
-------------------------
v3 got the *layers* right (scorch / fibre / fire / smoke / glow) but not the
**form**. Pulled up against the real Coggnize frames (`OwwIxhPXheI` 1:00, the
Hiroshima/Nagasaki plate) at 1:1 the two gaps were:

    Coggnize                                  v3
    ----------------------------------------  --------------------------------
    flat, sticker-like pale apricot mass      a shaded sphere: bright centre,
    (255,187,122 centre → 232,120,58 edge),   smooth radial falloff, light rim
    crumpled star silhouette with pointed     → reads as a ball / cookie
    spurs and deep brown crevice pockets
    thick, opaque ivory fibre plumes that     fuzzy translucent grey-white
    stay separate, dark map visible between   haze ring, no individual fibres
    them, reach ≈ 1.9× the fire radius
    a tight dark maroon scorch band hugging   a wide brown cloud spreading far
    the fire (the "burned into the map"       past the fibres
    edge)
    no smoke at all — it pops, holds and      grey smoke washing over the
    slowly cools to deep orange               peak in the same second

v4 therefore rewrites the two layers that carry the look:

    fire    불투명한 크림/살구 덩어리. 저주파 톤만 얹고 구형 셰이딩은 쓰지 않는다.
            각도 프로파일로 12개의 뾰족한 돌기(스퍼)와 그 사이의 짙은 갈색 균열.
            화구 바로 바깥에 적갈색 그을음 테두리(soot shell)를 함께 그린다.
    spray   방사 섬유를 '노이즈'가 아니라 실제 다각형으로 그린다: 각 다발은
            밑동에서 굵고 끝에서 뾰족한 테이퍼 웨지(3× 슈퍼샘플)이며, 불투명
            아이보리(0.62~1.0)로 얹히고 다발 사이는 비어 지도가 보인다.

Timeline (measured from the source video, 60.858 s peak)
--------------------------------------------------------
Frame-stepping the reference (paused player, `.` = 1/60 s) gave:

    +0.00 s   no blast        (60.458)
    +0.10 s   complete dandelion at ~half size — no ignition flash frame (60.558)
    +0.20 s   ~0.73 of final radius (60.658)
    +0.40 s   final radius, pale cream core (60.858)  ← reference peak
    +1.0 s    holds, core turns orange  (247,158,72)  (61.841)
    +1.6 s    holds, core deep orange   (225,123,42)  (62.325)
    ~+2.0 s   removed by the scene cut — never fades to transparent (62.49)

So the arc is **pop → expand (≈0.4 s, ease-out) → hold and cool**, with no
flash, no smoke and no alpha fade. The sprite banks therefore carry a *cooled
hold* as their last frame instead of fading to nothing; the renderer may hold
that frame for the rest of the beat and cut it, exactly like the source.

    fx_explosion_small_docu     10f 12fps  0.83 s  작은 타격
    fx_explosion_medium_docu    16f 12fps  1.33 s  공습·차량 — 1:1 기준 세트
    fx_explosion_large_docu     18f 12fps  1.50 s  대형 폭격
    fx_explosion_cinematic_docu 16f 12fps  1.33 s  고대비 시네마틱 변형
    fx_debris_spark_docu        10f 15fps  0.67 s  잔해·스파크
    fx_fireball_docu            10f 12fps  0.83 s  근접 화구
    fx_flash_core_docu           6f 12fps  0.50 s  점화 섬광 (별도 도구)
    fx_shock_ring_docu           8f 12fps  0.67 s  압력 링
    fx_smoke_oil_docu           12f 10fps  1.20 s  검은 유류 연기
    fx_smoke_dust_docu          12f 10fps  1.20 s  회색 먼지
    fx_mushroom_small_docu      12f 10fps  1.20 s  작은 핵 버섯구름 (3/4)

    python3 docu_fx2.py                  # 11종 전부 재생성 → assets_docu/fx/<set>/ + manifest
    python3 docu_fx2.py --id fx_explosion_medium_docu
    python3 docu_fx2.py --check          # 쓰기 없이 QC
    python3 docu_fx2.py --still fx_explosion_medium_docu --p 0.33 --out /tmp/x.png

Layer model (one blast)
-----------------------
    scorch   지도 아래를 태우는 어두운 장 — 폭발이 '박힌' 느낌
    spray    방사 섬유 — 밑동 굵고 끝 뾰족한 불투명 아이보리 다발 + 옅은 안개
    fire     크림 덩어리 + 뾰족 스퍼 + 갈색 균열 + 적갈색 그을음 테두리
    smoke    (선택) 불이 죽은 뒤 남는 먼지 — 폭발 세트에서는 거의 쓰지 않는다
    ember    외곽의 잔광 알갱이
    glow     지도 위로 번지는 따뜻한 빛 (가산 합성)

All frames are 512×512 RGBA, `pivot [256,256]`, no baked camera shake, and the
sprite fades to zero alpha before the canvas corner so `corner_alpha == 0`.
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
LIC_MASTER = ("Generated master textures (image model, this workspace, 2026-11-26) + NumPy/Pillow "
              "compositing — no third-party asset licence; masters kept in assets_docu/fx/masters/")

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
# 화구 반경 / 최종 반경:  +0.00 0.31 · +0.07 0.37 · +0.18 0.54 · +0.25 0.62
#                       +0.38 0.79 · +0.52 0.94 · +0.66 0.98 · +0.80 1.00
_EXPAND = ((0.00, 0.31), (0.07, 0.37), (0.18, 0.54), (0.25, 0.62),
           (0.38, 0.79), (0.52, 0.94), (0.66, 0.98), (0.80, 1.00))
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


# ------------------------------------------------------------- v5 master kit
# 폭발 v5 — 순수 수학 도장/가닥을 버리고, 90° 탑다운 실사 마스터 텍스처를 베이스로
# Coggnize 실측 시간축·팔레트를 합성한다.
#
#   masters/master_fire.png    90° 탑다운 화구 (생성 원판, 생성 프롬프트는 README 참고)
#   masters/master_smoke.png   연기 고리 덩어리(쿠뮬러스) — 부피와 불규칙 외곽
#   masters/master_fur.png     방사 섬유 결 — 고리 안쪽의 털/실오라기 질감
#
# 마스터는 **음영 필드**로만 쓴다. 색은 Coggnize 실측 팔레트로 다시 입히므로
# 어떤 마스터를 쓰든 톤은 원본과 같아진다(`FIRE_QS`/`FIRE_COLS` = t60.90 실측
# 화구의 휘도 분위별 색). 마스터 원판은 저장소에 함께 보관하므로 0원/무료
# 환경에서도 그대로 재실행된다.
MASTER_DIR = FXDIR / "masters"
MASTER_PROVENANCE = {
    "note": "폭발·화구 v5 실사 마스터 원판 — 이 워크스페이스에서 image model 로 생성, 제3자 에셋 라이선스 없음",
    "license": "generated",
    "generated_at": "2026-11-26",
    "role": "음영 필드로만 사용하고 색은 Coggnize 실측 팔레트(FIRE_QS/FIRE_COLS)로 다시 입힌다",
    "files": [
        {"file": "assets_docu/fx/masters/master_fire.png", "use": "90° 탑다운 용융 화구", "origin": "generated (image model, this workspace)"},
        {"file": "assets_docu/fx/masters/master_smoke.png", "use": "90° 탑다운 흰 연기 고리(쿠뮬러스)", "origin": "generated (image model, this workspace)"},
        {"file": "assets_docu/fx/masters/master_fur.png", "use": "방사 섬유 결(고리 안쪽 털 질감)", "origin": "generated (image model, this workspace)"},
    ],
}
_MASTER_CACHE: dict = {}
_MASTER_INFO: dict = {}

# Coggnize 폭발(t60.90) 화구 중심 r<1.05R 실측 — 휘도 분위수별 평균색.
FIRE_QS = (0.00, 0.06, 0.12, 0.19, 0.25, 0.31, 0.38, 0.44,
           0.50, 0.56, 0.62, 0.69, 0.75, 0.81, 0.88, 0.94, 1.00)
FIRE_COLS = ((131, 56, 49), (146, 84, 78), (168, 104, 79), (186, 123, 88),
             (211, 140, 87), (230, 152, 86), (238, 161, 93), (242, 169, 103),
             (247, 175, 108), (245, 181, 123), (250, 184, 124), (251, 187, 127),
             (253, 190, 129), (253, 193, 135), (253, 196, 141), (251, 201, 154),
             (251, 205, 160))
FIRE_RANK = (0.00, 0.08, 0.14, 0.20, 0.27, 0.33, 0.39, 0.45,
             0.50, 0.56, 0.62, 0.69, 0.75, 0.81, 0.88, 0.94, 1.00)

# 연기 실측: 화구 반경 Rf 기준 1.0~2.0 Rf 가 흰 고리, 2.2 Rf 밖은 옅은 잔연.
PLUME_IN = 0.34          # 화구 반경 × 2.2 = 연기 외곽 → R 대비 시작점
PLUME_OUT = 1.05


def _master(name: str):
    """마스터 PNG → float RGB. 없으면 None (모듈은 폴백 없이 명확히 실패한다)."""
    if name in _MASTER_CACHE:
        return _MASTER_CACHE[name]
    p = MASTER_DIR / f"master_{name}.png"
    if not p.exists():
        raise FileNotFoundError(f"master texture missing: {p}")
    arr = np.asarray(Image.open(p).convert("RGB")).astype(np.float32)
    _MASTER_CACHE[name] = arr
    return arr


def _master_body(name: str):
    """마스터의 잉크 실루엣·반경·음영 분포 — 마스터당 1회만 계산한다."""
    if name in _MASTER_INFO:
        return _MASTER_INFO[name]
    rgb = _master(name)
    lum = rgb.mean(2)
    body = ndimage.binary_fill_holes(lum > 45)
    body = ndimage.binary_opening(body, iterations=1)
    ys, xs = np.nonzero(body)
    r93 = float(np.percentile(np.hypot(xs - xs.mean(), ys - ys.mean()), 93))
    lo, hi = np.percentile(lum[body], 3), np.percentile(lum[body], 99.4)
    info = dict(lum=lum, body=body, r93=r93, lo=lo, hi=hi,
                soft=ndimage.gaussian_filter(body.astype(np.float32), 1.0))
    _MASTER_INFO[name] = info
    return info


def _ms_place(arr, size: int, angle: float = 0.0, flip: bool = False):
    """마스터를 canvas 중앙에 붙인다 (size = 마스터 원판 한 변의 픽셀 크기)."""
    size = max(8, int(size))
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).resize((size, size), Image.LANCZOS)
    if flip:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    if angle:
        im = im.rotate(angle, resample=Image.BICUBIC, expand=False)
    out = Image.new("RGB", (CANVAS, CANVAS), (0, 0, 0))
    out.paste(im, (int(round(CX - size / 2)), int(round(CY - size / 2))))
    return np.asarray(out).astype(np.float32)


def _ms_warp(arr, amp: float, seed: int):
    """저주파 방사 왜곡 — 마스터의 둥근 실루엣을 뭉개진 별 모양으로 늘린다."""
    rng = np.random.default_rng(seed)
    ph = rng.uniform(0, 2 * np.pi, 3)
    wob = amp * (0.50 * np.cos(4 * TH + ph[0]) + 0.34 * np.cos(7 * TH + ph[1])
                 + 0.26 * np.cos(3 * TH + ph[2]))
    wob = wob + amp * 1.6 * (fbm(CANVAS, CANVAS, seed + 1, scales=(26, 9), weights=(0.6, 0.4)) - 0.5)
    src = np.maximum(RR, 1e-3) * (1.0 + wob)
    sx = CX + np.cos(TH) * src
    sy = CY + np.sin(TH) * src
    out = np.zeros((CANVAS, CANVAS, 3), np.float32)
    for c in range(3):
        out[..., c] = ndimage.map_coordinates(arr[..., c], np.stack([sy, sx]),
                                              order=1, mode="constant", cval=0.0)
    return out


def _ms_remap(img, r_in: float, r_out: float, s_in: float, s_out: float):
    """반경 방향 재배치 — 마스터 고리의 [s_in,s_out] 을 [r_in,r_out] 에 맞춘다."""
    src = (np.maximum(RR, 1e-3) - r_in) * (s_out - s_in) / max(r_out - r_in, 1e-6) + s_in
    sx = CX + np.cos(TH) * src
    sy = CY + np.sin(TH) * src
    out = np.zeros((CANVAS, CANVAS, 3), np.float32)
    for c in range(3):
        out[..., c] = ndimage.map_coordinates(img[..., c], np.stack([sy, sx]),
                                              order=1, mode="constant", cval=0.0)
    return out


def _fire_ramp(rank):
    """실측 분위 색표를 잇는다 (rank 0..1 → 화구 색)."""
    out = np.zeros(rank.shape + (3,), np.float32)
    out[:] = FIRE_COLS[0]
    prev = FIRE_RANK[0]
    for pos, col in zip(FIRE_RANK[1:], FIRE_COLS[1:]):
        t = ss(prev, pos, rank)[..., None]
        out = out + (np.array(col, np.float32) - out) * t
        prev = pos
    # 실측 대조 미세 보정 — 분위 색표를 그대로 쓰면 G/B 가 2~6 높게 나온다
    out[..., 1] *= 0.97
    out[..., 2] *= 0.90
    return np.clip(out, 0, 255)


def layer_fire_master(Rf, seed, angle, amp, soft, cool):
    """실사 마스터 화구 — 음영만 받고 색은 실측 팔레트로 다시 입힌다.

    * 음영 → 실측 분위 색표(quantile transfer): 화구 색 분포가 원본과 같아진다.
    * 냉각(cool): 전체를 짙은 주황으로 끌어내리고 골을 더 어둡게.
    * 크러스트: 실루엣 안쪽 1~2px 의 짙은 테두리 + 그 안의 밝은 용융 테.
    """
    info = _master_body("fire")
    shade = np.clip((info["lum"] - info["lo"]) / max(info["hi"] - info["lo"], 1e-6), 0, 1)
    shade = shade * info["soft"]
    sq = np.dstack([shade * 255, shade * 255, info["soft"] * 255])
    sq = _ms_place(sq, info["lum"].shape[0] * Rf / info["r93"], angle)
    sh = _ms_warp(sq, amp, seed + 5)
    shade_c = np.clip(sh[..., 0] / 255.0, 0, 1)
    alpha = np.clip(sh[..., 2] / 255.0, 0, 1)

    blur = ndimage.gaussian_filter(shade_c, soft)
    shade_c = np.clip(0.5 + (shade_c * 0.34 + blur * 0.66 - 0.5) * 1.16, 0, 1)
    # 실측: 화구 중심이 가장 밝다(크림 판). 마스터 중심 골을 밝은 판으로 눌러준다.
    shade_c = np.clip(shade_c + 0.22 * (1.0 - ss(0.0, 0.62, RR / max(Rf, 1e-3))), 0, 1)
    body = shade_c[alpha > 0.5]
    if body.size > 64:
        q = np.linspace(0, 1, 65)
        rank = np.interp(shade_c, np.quantile(body, q), q)
    else:
        rank = shade_c
    rank = ndimage.gaussian_filter(np.clip(0.5 + (rank - 0.5) * 0.88, 0, 1), 1.2)
    col = _fire_ramp(rank)

    ae = ndimage.gaussian_filter(alpha, 1.2)
    edge = ss(0.55, 0.92, ae) * (1.0 - ss(0.86, 1.0, ae))
    col = col + (np.array([246, 158, 88], np.float32) - col) * np.clip(edge * 0.30, 0, 1)[..., None]
    rim = ss(0.72, 0.99, ndimage.gaussian_filter(alpha, 1.5)) * (1.0 - ss(0.06, 0.5, alpha))
    col = col * (1.0 - 0.48 * rim[..., None])
    # 크러스트: 실루엣 테두리의 들쭉날쭉한 近黑 띠. 연기 틈의 흰 점을 덮고
    # 지도에 '눌러앉은' 경계를 만든다 (실측 t60.90 에서 화구를 감싸는 갈색 테).
    outer = ndimage.gaussian_filter(alpha, 1.0)
    band = ss(0.22, 0.80, outer) * (1.0 - ss(0.60, 0.96, alpha))
    band = np.clip(band * 0.95, 0, 0.95)
    col = col + (np.array([40, 17, 11], np.float32) - col) * band[..., None]
    alpha = np.maximum(alpha, band * 0.92)

    rn = RR / max(Rf, 1e-3)
    # 실측: 화구 외곽 1/3 은 중심보다 짙은 주황(231,142,70)이다
    rimw = ss(0.42, 0.95, rn) * (0.65 + 0.35 * (1.0 - rank))
    col = col + (np.array(FIRE_EDGE, np.float32)[None, None, :] - col) * np.clip(rimw * 0.45, 0, 1)[..., None]
    hot = ss(0.62, 0.05, rn) * 0.30 * (1.0 - 0.8 * cool)
    col = col + (np.array([255, 205, 156], np.float32) - col) * np.clip(hot, 0, 0.5)[..., None]
    if cool > 0:
        warm = np.array(FIRE_COOL, np.float32)
        col = col + (warm - col) * (cool * 0.52 * (0.30 + 0.70 * (1.0 - rank)))[..., None]
        col = col * (1.0 - 0.07 * cool)
    return np.clip(col, 0, 255), np.clip(alpha, 0, 1)


def layer_plume_master(R, Rf, seed, angle, p_op, band_in=PLUME_IN, band_out=PLUME_OUT,
                       gain=1.65, fall=0.85):
    """실사 연기 고리 — 쿠뮬러스 덩어리 × 방사 섬유 결.

    실측 구조: 흰 고리는 화구에 붙어 시작해 2.0 Rf 에서 풀리고, 그 안쪽은
    짙은 적갈색 그늘(연기 그늘 + 그을린 지도)이 비친다. 그래서 고리는
    '고른 원판'이 아니라 **덩어리 + 성긴 섬유 + 바깥으로 갈수록 옅어짐**이다.
    """
    mass = _master("smoke")
    fur = _master("fur")
    ml = mass.mean(2)
    fl = fur.mean(2)

    def rad(lum, pct=99.5):
        m = lum > 18
        ys, xs = np.nonzero(m)
        return float(np.percentile(np.hypot(xs - xs.mean(), ys - ys.mean()), pct))

    r_m = rad(ml)
    size = mass.shape[0] * R / r_m
    mass_l = _ms_place(np.dstack([ml, ml, ml]), size, angle)[..., 0]
    fur_l = _ms_place(np.dstack([fl, fl, fl]), size * rad(ml) / rad(fl) * 0.98,
                      angle * 0.5 + 7, flip=True)[..., 0]
    r_in, r_out = band_in * R, band_out * R
    mass_l = _ms_remap(np.dstack([mass_l] * 3), r_in, r_out, 0.285 * R, 1.0 * R)[..., 0]
    fur_l = _ms_remap(np.dstack([fur_l] * 3), r_in, r_out, 0.285 * R * 1.45, 0.95 * R)[..., 0]

    lo_m, hi_m = np.percentile(mass_l[mass_l > 8], [10, 96])
    mnorm = np.clip((mass_l - lo_m) / max(hi_m - lo_m, 1e-6), 0, 1)
    fn = fur_l[fur_l > 6]
    lo_f, hi_f = (np.percentile(fn, [15, 92]) if fn.size else (0.0, 255.0))
    fneed = np.clip((fur_l - lo_f) / max(hi_f - lo_f, 1e-6), 0, 1)

    comb0 = ss(0.20, 0.80, ang_noise(TH, seed + 903, cycles=(23, 41, 67), weights=(0.42, 0.34, 0.24)))
    comb = ss(0.26, 0.80, ang_noise(TH, seed + 901, cycles=(71, 127, 199), weights=(0.40, 0.34, 0.26)))
    dens = ss(0.05, 0.46, mnorm) ** 0.92 * (0.94 + 0.10 * comb0)
    tur = ang_noise(TH, seed + 417, cycles=(3, 7, 13), weights=(0.5, 0.3, 0.2))
    dens = dens * (0.78 + 0.40 * tur)
    rf = RR / max(Rf, 1e-3)
    # 안쪽은 이어지고, 바깥으로 갈수록 섬유 틈으로 끊긴다 (실측 고리의 성김)
    dens = dens * (1.0 - ss(1.00, 1.92, rf) * 0.60 * (1.0 - comb0) ** 1.4
                   * (0.55 + 0.45 * comb))
    dens = dens * (1.0 - fall * ss(1.15, 2.25, rf))
    rn = RR / max(R, 1e-3)
    dens = dens * (1.0 - 0.95 * ss(band_out - 0.06, band_out + 0.06, rn))
    dens = ndimage.gaussian_filter(dens, 2.2)
    dens = np.clip(dens * gain * p_op, 0, 0.96)

    tone = np.clip(mnorm ** 0.45 * 0.95 + 0.14 * (fneed - 0.4), 0, 1)
    grey = np.array([152, 146, 150], np.float32)
    ivory = np.array([242, 237, 230], np.float32)
    col = grey + (ivory - grey) * tone[..., None]
    return np.clip(col, 0, 255), dens


def _finish(rgb, a):
    """Mask the canvas edge, fill transparent RGB, return an RGBA image."""
    a = np.clip(a, 0, 1) * (1.0 - ss(240.0, 252.0, RR))
    a = np.where(RR > 252, 0.0, a)
    rgb = np.clip(rgb, 0, 255)
    out = np.dstack([rgb, a[..., None] * 255.0]).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def _blank():
    return np.zeros((CANVAS, CANVAS, 3), np.float32), np.zeros((CANVAS, CANVAS), np.float32)


def compose_blast(p, R, seed, *, fire=True, fire_heat=1.0, smoke_tone=(120, 112, 104),
                  smoke_dens=0.0, smoke_start=0.60, smoke_grow=(0.55, 1.70),
                  scorch_strength=0.0, scorch_spread=1.55, glow_strength=1.0,
                  ember=False, drift=(0.0, 0.0), fire_R=1.0, spurs=10, spray_op=1.0,
                  dur=1.0, soot=0.50, dissipate=1.0, cool=0.58):
    """폭발 1프레임 (v5) — 실사 마스터 연기 고리 → 그늘 → 화구 → 발광.

    순서는 Coggnize 실측 그대로다: 지도 그늘 → 짙은 적갈색 고리 → 흰 연기
    고리 → 화구 → 화구 빛이 연기로 번지는 블룸. 화구 반경·냉각은 실측 시간축
    (`expand_curve`/`cool_curve`)에서 오고, 알파 페이드는 0(잘려서 사라진다).
    """
    t = p * max(dur, 1e-6)
    grow = max(0.30, expand_curve(t))
    c = float(cool_curve(t)) * float(cool) / 0.58

    Rg = R * grow                      # 실측 팽창 곡선(0.31 → 1.00)을 전체 반경에 적용
    Rf = Rg * 0.50 * fire_R
    angle = float((seed * 37) % 360)
    amp = min(0.22, 0.006 * (spurs - 4) + 0.05)

    rgb, a = _blank()

    # 1) 지도 그늘 — 화구 바깥 좁은 고리 (넓게 번지는 갈색 구름은 쓰지 않는다)
    srr, sa = layer_soot_ring(p, Rf * 1.05, seed, strength=soot * 0.46)
    rgb, a = over(rgb, a, srr, sa)

    # 2) 옅은 바깥 안개 — 고리 밖으로 풀리는 잔연
    vn = fbm(CANVAS, CANVAS, seed + 33, scales=(22, 9), weights=(0.6, 0.4))
    hr = RR / max(Rg * 1.50, 1.0)
    haze = np.clip((1.0 - ss(0.40, 1.10, hr)) * (0.06 + 0.07 * vn), 0, 0.16)
    rgb, a = over(rgb, a, np.array([118, 112, 116], np.float32) * (0.8 + 0.4 * vn[..., None]), haze)

    # 3) 짙은 적갈색 그늘 고리 — 화구 둘레의 '눌러앉은' 명암 (연기 틈으로 비친다)
    vr = RR / max(Rf * 1.10, 1.0)
    veil = ss(0.86, 1.02, vr) * (1.0 - ss(1.55, 2.30, vr)) * (0.55 + 0.35 * vn)
    rgb, a = over(rgb, a, np.array([88, 36, 34], np.float32) * (0.75 + 0.5 * vn[..., None]),
                  np.clip(veil * (0.42 + 0.40 * soot), 0, 0.72))

    # 4) 흰 연기 고리 — 쿠뮬러스 덩어리 + 방사 섬유 + 바깥으로 옅어짐
    p_op = float(spray_op) * (0.55 + 0.45 * ss(0.0, 0.12, p))
    prgb, pa = layer_plume_master(Rg, Rf, seed + 5, angle, p_op,
                                  gain=1.10, fall=0.30 + 0.15 * float(dissipate),
                                  band_out=1.00)
    rgb, a = over(rgb, a, prgb, pa)

    # 5) 실사 화구
    fa = np.zeros((CANVAS, CANVAS), np.float32)
    if fire:
        frgb, fa = layer_fire_master(Rf, seed + 2, angle, amp, 11.0, c)
        if fire_heat > 1.0:
            frgb = np.clip(frgb * (1.0 + 0.05 * (fire_heat - 1.0)), 0, 255)
        rgb, a = over(rgb, a, frgb, fa)
        # 5-b) 크러스트 테 — 화구 실루엣 바깥 2~5 px 의 들쭉날쭉한 近黑 띠.
        #      흰 연기와 화구가 칼로 자른 듯 맞닿지 않게 하는 실측 경계다.
        core = (fa > 0.5).astype(np.float32)
        dil = ndimage.binary_dilation(core > 0.5, iterations=max(1, int(round(Rf * 0.06)))).astype(np.float32)
        jag = 0.55 + 0.55 * fbm(CANVAS, CANVAS, seed + 71, scales=(17, 6), weights=(0.6, 0.4))
        ring = np.clip(ndimage.gaussian_filter(dil, 1.3) - ndimage.gaussian_filter(core, 1.1), 0, 1) * jag
        ring = np.clip(ring * 1.15, 0, 0.92)
        rgb, a = over(rgb, a, np.array([46, 20, 13], np.float32)[None, None, :]
                      * (0.8 + 0.4 * (1.0 - ring))[..., None], ring)

    # 6) 화구 빛이 연기로 번지는 블룸 — 화구 픽셀은 건드리지 않는다
    g = np.exp(-(RR / max(Rf * 1.25, 1.0)) ** 2 * 1.3) * (0.14 * glow_strength)
    g = g * np.clip(a * 1.8, 0, 1) * (1.0 - np.clip(fa * 1.5, 0, 1))
    rgb = np.clip(rgb + np.array([255, 176, 104], np.float32) * g[..., None], 0, 255)

    # 7) 연기 전용 세트가 쓰는 넓은 연기 (폭발 세트는 0)
    if smoke_dens > 0.02:
        s2, a2 = layer_smoke(p, Rg, seed + 9, tone=smoke_tone, grow=smoke_grow,
                             dens=smoke_dens, drift=drift, start=smoke_start)
        if s2 is not None:
            rgb, a = over(rgb, a, s2, a2 * (1.0 - 0.85 * fa))

    if ember and fire:
        ergb, ea = layer_embers(p, Rf, seed + 17)
        rgb, a = add_light(rgb, a, ergb, ea * 0.35)

    a = ndimage.gaussian_filter(a, 0.35)
    return _finish(rgb, a)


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
_MEASURED = dict(pop_s=0.0, flash_frames=0, expand_s=0.80, peak_s=0.80,
                 hold_from_s=0.85, smoke_s=None, fade_s=None, fades=False)
SPECS = [
    dict(id="fx_explosion_small_docu", folder="explosion_small", kind="blast", n=16, fps=12,
         ko="소형 피격 폭발 (16프레임 · 1.33 s)", R=132, seed=1201, spurs=9,
         use="포격·피격의 작은 타격점 — 지도 위 최소 폭발",
         note="procedural: petal cream mass + near-black crust + ivory puff ring, no smoke",
         soot=0.70, glow=0.85, fire_R=0.94, spray=0.92,
         seq="pop→expand(0.8s)→cooled hold",
         timeline=dict(_MEASURED, life_s=1.33)),
    dict(id="fx_explosion_medium_docu", folder="explosion_medium", kind="blast", n=24, fps=12,
         ko="중형 폭발 (24프레임 · 2.00 s · 1:1 기준)", R=168, seed=2302, spurs=10,
         use="공습·차량 폭발·건물 타격 — Coggnize 지도 폭발과 1:1 기준 세트",
         note="procedural: measured 0.80 s ease-out expand, cream petals, dark crust, ivory puffs, no smoke",
         soot=0.78, glow=0.95, fire_R=1.0, spray=1.0,
         seq="pop→expand(0.80 s)→cooled hold (2.00 s, cut — no fade)",
         timeline=dict(_MEASURED, life_s=2.00)),
    dict(id="fx_explosion_large_docu", folder="explosion_large", kind="blast", n=26, fps=12,
         ko="대형 폭격·화구 (26프레임 · 2.17 s)", R=206, seed=3403, spurs=12,
         use="도시 폭격·대형 탄두 — 넓은 지역 타격점",
         note="procedural: widest puff reach, longest cool, 26f",
         soot=0.84, glow=1.05, fire_R=1.04, spray=1.02, dissipate=0.85,
         seq="pop→expand(0.80 s)→cooled hold (2.17 s)",
         timeline=dict(_MEASURED, life_s=2.17)),
    dict(id="fx_explosion_cinematic_docu", folder="explosion_cinematic", kind="blast", n=24, fps=12,
         ko="고대비 시네마틱 폭발 (24프레임 · 2.00 s)", R=172, seed=7101, spurs=12,
         use="클로즈 컷·임팩트 강조 — 그을음과 발광이 강한 변형(교체 아님, 변형)",
         note="procedural variant: hotter core (heat 1.12), deeper soot, wider puffs",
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
         note="procedural: cream petals + dark crust + puff ring + bloom (close-up variant)",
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
        source=src, license=LIC_MASTER if v5src else LIC,
        qc=dict(frames_ok=all(q["halo_ok"] for q in qcs),
                halo_max=round(max(q["halo_ratio"] for q in qcs), 4),
                key_max=round(max(q["key_max"] for q in qcs), 4),
                corner_alpha=round(max(q["corner_alpha"] for q in qcs), 3),
                cover_peak=round(max(q["cover"] for q in qcs), 4),
                luma_peak=round(max(q["luma"] for q in qcs), 1),
                cover_last=round(qcs[-1]["cover"], 4)),
        frames_qc=qcs,
    )


PROC_SOURCE = ("docu_fx2.py v5 — procedural (NumPy/Pillow field synthesis: scorch band, dust "
               "billow, spark streaks, pressure band, mushroom column). Timeline measured from "
               "the Coggnize reference by frame-stepping the paused player.")
V5_KINDS = ("blast", "fire")


def v5_source(spec) -> str:
    """v5(마스터 합성) 세트의 출처 문구. 절차 전용 세트는 빈 문자열."""
    if spec["kind"] not in V5_KINDS:
        return ""
    return ("docu_fx2.py v5 — real 90° top-down explosion masters (assets_docu/fx/masters/: "
            "master_fire / master_smoke / master_fur, image-model generated for this workspace) "
            "composited in-module: master shading re-coloured with the Coggnize measured fire "
            "palette (luma-quantile transfer), plume ring remapped to 1.0-2.1 Rf, scorched-map "
            "shadow band, add-light bloom. Timeline (pop 0.00 s / peak 0.80 s / cooled hold / "
            "cut ~2.05 s, no alpha fade) measured from the reference by frame-stepping the "
            "paused player.")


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
        print(f"  {'OK ' if ok else 'BAD'} {spec['id']:30s} {spec['n']:2d}f "
              f"halo={e['qc']['halo_max']:.4f} keymax={e['qc']['key_max']:.4f} "
              f"cover {qcs[0]['cover']:.3f}→{qcs[-1]['cover']:.3f} "
              f"bbox={qcs[0]['bbox']}")
        if not ok:
            bad.append(spec["id"])

    if a.check or a.probe:
        print(f"\n{len(entries)} sets checked · failures {bad}")
        sys.exit(2 if bad else 0)

    rep = merge_entries(entries, top={"fx_masters": MASTER_PROVENANCE})
    print(f"manifest: {rep['total']} assets (+{len(rep['added'])} new, {len(rep['replaced'])} replaced)")
    (HERE / "out_docu").mkdir(exist_ok=True)
    (HERE / "out_docu" / "docu_fx2_qc.json").write_text(
        json.dumps(dict(report=report, manifest=rep), ensure_ascii=False, indent=1), encoding="utf-8")
    if bad:
        sys.exit(2)


if __name__ == "__main__":
    main()
