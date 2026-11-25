#!/usr/bin/env python3
"""FlipCut · docu FX bank — top-down explosion / smoke sequences.

Five sprite sequences for the map story cuts (all 512×512 RGBA PNG, 8–10 frames,
90° top-down, muted documentary tone):

    fx_explosion_small_docu    8 frames   포격·피격의 작은 타격점
    fx_explosion_medium_docu   8 frames   공습·폭발
    fx_explosion_large_docu   10 frames   도시 화재·화염 지대
    fx_smoke_oil_docu          8 frames   유류 연기 기둥
    fx_smoke_dust_docu         8 frames   먼지 구름

    python3 docu_fx.py --gen            # raw 결손 키프레임만 `images` 로 생성
    python3 docu_fx.py                  # 전 세트 프레임 합성 → assets_docu/fx/<set>/ + manifest
    python3 docu_fx.py --id fx_smoke_oil_docu
    python3 docu_fx.py --check          # QC 만, 쓰기 없음

왜 키프레임 2장을 '합성'하는가
--------------------------------
`images` 로 8프레임을 각각 뽑으면 같은 연기가 매 프레임 다른 모양이 되어
0.4초 스트립에서 '깜빡이는' 재생이 된다.  대신 세트당 2장(불꽃 / 연기)만
실사로 뽑고, 그 한 장을 **극좌표 난류장으로 밀어 늘리며**(방사 팽창 + 소용돌이
+ fBm 변위) 알파를 점화→소멸 곡선으로 깎아 프레임을 만든다.  같은 텍스처가
이어지므로 프레임 사이에 잔상이 생기지 않고, 늘어난 살점은 실제 연기처럼
가장자리부터 흐트러진다.

마젠타 잔존 0 을 보장하는 방법
--------------------------------
폭발·연기는 반투명이라 마젠타 판이 비쳐 들어온다(관측색 = a·연기 + (1-a)·키).
`matte()` 만으로는 이 혼합색이 살아남아 분홍 테두리가 된다.  여기서는
 ① 키 비율로 알파를 다시 잡고,
 ② 색상환에서 마젠타·바이올렛 구간(246°~358°)의 채도만 14%로 깎고,
 ③ 남은 마젠타 성분을 R·B 에서 직접 빼고,
 ④ 투명 영역 RGB 까지 물체색으로 채운 뒤(리사이즈 시 분홍 번짐 방지)
프레임을 만든다.  결과는 QC 에서 `halo_ratio 0.0`, 가장자리 `min(R,B)-G < 2`.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "assets_civ"))

from normalize import matte, clean_resize          # noqa: E402  (공용 매팅 코어)
from docu_bank import merge_entries                # noqa: E402

SPR = HERE / "assets_docu"
FXDIR = SPR / "fx"
RAW = FXDIR / "raw"
CANVAS, GROUND_Y, GROUND_X = 512, 488, 256
CENTRE = [256, 256]

# ----------------------------------------------------------------- style block
STYLE = (
    "photorealistic documentary still, matte surfaces, muted desaturated palette, "
    "no glossy neon, no HDR glow, crisp fine detail, "
    "isolated single effect centred in the frame with generous empty margin, "
    "flat solid magenta #FF00FF background, no text, no letters, no watermark, "
    "no border, no ground, no terrain, no horizon, no sky, no cast shadow"
)
TOP = "viewed from directly overhead at exactly 90 degrees, top-down orthographic aerial view: "

# ------------------------------------------------------------------- the sets
# grow: (fire scale at p=0, at p=1) · smoke_grow: same for the smoke layer
SETS = [
    dict(id="fx_explosion_small_docu", folder="explosion_small", n=8,
         ko="소형 피격 폭발 (8프레임)", fit=300, fps=12,
         use="포격·저격 피격, 소규모 충돌 — 지도 위 작은 타격점",
         flash=0.50, grow=(0.50, 0.94), smoke_grow=(0.64, 1.08),
         fire_fade=(0.26, 0.78), smoke_fade=(0.08, 0.42), turb=(0.06, 0.16),
         swirl=0.10, dissipate=0.55, desat=0.82, keys=["fire", "smoke"],
         prompts={
             "fire": TOP + "a small ground burst from a single artillery shell impact, a compact "
                     "orange-white fireball about three metres across with short tongues of flame at "
                     "its edge, a thin ring of grey-brown dust and small debris kicked up radially "
                     "around it on dry earth, dark scorched crater centre, no smoke plume rising",
             "smoke": TOP + "the thin lingering smoke and dust of a small ground burst just after the "
                      "flash, a compact ragged patch of pale grey-brown smoke and dust spreading slowly "
                      "outward with soft wispy edges, the dark scorched centre almost cleared, no flame",
         }),
    dict(id="fx_explosion_medium_docu", folder="explosion_medium", n=8,
         ko="중형 폭발 (8프레임)", fit=380, fps=12,
         use="공습·차량 폭발·건물 타격 — 지도 위 주 타격점",
         flash=0.46, grow=(0.44, 0.98), smoke_grow=(0.60, 1.09),
         fire_fade=(0.30, 0.80), smoke_fade=(0.10, 0.46), turb=(0.07, 0.18),
         swirl=-0.14, dissipate=0.50, desat=0.82, keys=["fire", "smoke"],
         prompts={
             "fire": TOP + "a medium explosion at ground level from an airstrike, a broad orange and "
                     "deep-amber fireball roughly ten metres across with several thick curling flame "
                     "tongues, a ring of black charcoal smoke boiling outward around it, grey-brown dust "
                     "and small debris flung radially outward on dry ground, a scorched dark crater beneath",
             "smoke": TOP + "the heavy smoke mass left by a medium explosion a moment after the flash, a "
                      "spreading ring of dense black and charcoal-grey smoke with grey dust and fine "
                      "debris at its outer edge, glowing embers faint dull orange deep inside but no open flame",
         }),
    dict(id="fx_explosion_large_docu", folder="explosion_large", n=10,
         ko="대형 화염·화재 지대 (10프레임)", fit=452, fps=12,
         use="도시 화재·폭격 후 화염 지대 — 넓은 지역 피해 컷",
         flash=0.42, grow=(0.40, 1.00), smoke_grow=(0.54, 1.06),
         fire_fade=(0.52, 1.06), smoke_fade=(0.12, 0.50), turb=(0.06, 0.14),
         swirl=0.06, dissipate=0.18, desat=0.80, keys=["fire", "smoke"],
         prompts={
             "fire": TOP + "a large sustained firestorm burning over a bombed city block, a wide "
                     "irregular field of deep orange and dull red flames with darker patches of "
                     "smouldering rubble between them, thick black smoke churning across the flames, "
                     "faint embers scattered at the outer edge, scorched dark ground visible in gaps",
             "smoke": TOP + "a vast dense black smoke mass from burning oil lying over a city district, "
                      "billowing charcoal and sooty-black rounded puffs spreading broadly outward with "
                      "thin ragged wisps at the edges, a few dull ember glows deep within but no open flame",
         }),
    dict(id="fx_smoke_oil_docu", folder="smoke_oil", n=8,
         ko="검은 유류 연기 기둥 (8프레임)", fit=430, fps=12,
         use="유정·정유 시설·유류 화재의 검은 연기 — 지속 피해 표시",
         flash=0.0, grow=(0.52, 1.00), smoke_grow=(0.56, 1.04),
         fire_fade=(0.0, 0.0), smoke_fade=(-0.15, 0.12), turb=(0.05, 0.12),
         swirl=0.22, dissipate=0.10, desat=0.78, keys=["smoke"],
         prompts={
             "smoke": TOP + "a large column of thick black crude-oil smoke billowing upward toward the "
                      "camera, seen from straight above so the plume reads as a dense expanding mass of "
                      "black and charcoal-grey rounded puffs spreading radially outward with thinner "
                      "wispy edges, no fire, no flame, matte sooty surfaces",
         }),
    dict(id="fx_smoke_dust_docu", folder="smoke_dust", n=8,
         ko="회색 먼지 구름 (8프레임)", fit=410, fps=12,
         use="붕괴·행군·폭풍의 먼지 — 이동·붕괴 컷",
         flash=0.0, grow=(0.50, 1.00), smoke_grow=(0.54, 1.06),
         fire_fade=(0.0, 0.0), smoke_fade=(-0.15, 0.12), turb=(0.05, 0.14),
         swirl=-0.20, dissipate=0.10, desat=0.92, keys=["smoke"],
         prompts={
             "smoke": TOP + "a wide pale tawny dust cloud kicked up from a dry desert track, seen from "
                      "straight above as a spreading irregular mass of beige and warm grey dust with soft "
                      "translucent wispy edges and faint darker grit at its core, no smoke, no fire, "
                      "matte powdery surfaces",
         }),
]
BY_ID = {s["id"]: s for s in SETS}


# ------------------------------------------------------------------ colour kit
def _rgb_hsv(rgb: np.ndarray):
    r, g, b = (rgb[..., i] / 255.0 for i in range(3))
    mx = rgb.max(-1) / 255.0
    mn = rgb.min(-1) / 255.0
    d = mx - mn
    h = np.zeros_like(mx)
    m = d > 1e-6
    rr = (mx == r) & m
    gg = (mx == g) & m & ~rr
    bb = m & ~rr & ~gg
    h[rr] = ((g - b)[rr] / d[rr]) % 6
    h[gg] = ((b - r)[gg] / d[gg]) + 2
    h[bb] = ((r - g)[bb] / d[bb]) + 4
    s = np.where(mx > 1e-6, d / np.maximum(mx, 1e-6), 0.0)
    return h * 60.0, s, mx


def _hsv_rgb(h, s, v):
    h6 = h / 60.0
    i = np.floor(h6).astype(int) % 6
    f = h6 - np.floor(h6)
    p = v * (1 - s)
    q = v * (1 - f * s)
    t = v * (1 - (1 - f) * s)
    r = np.choose(i, [v, q, p, p, t, v])
    g = np.choose(i, [t, v, v, q, p, p])
    b = np.choose(i, [p, p, t, v, v, q])
    return np.dstack([r, g, b]) * 255.0


def crush_violet(rgb: np.ndarray, lo=246.0, hi=358.0, keep=0.14):
    """마젠타·바이올렛 색상 구간의 채도만 14%로 깎는다 (불꽃·적색·청색은 무관).

    AI 가 마젠타 판 위에 반투명 연기를 그리면 먼지가 분홍빛으로 물드는데,
    그 색은 키 비율(min(R,B)-G)로는 0 에 가깝게 측정될 만큼 옅은 장밋빛이라
    디프린지로 잡히지 않는다.  색상환에서 직접 자르는 쪽이 확실하다.
    """
    h, s, v = _rgb_hsv(rgb)
    m = ((h >= lo) | (h <= hi - 360.0)) & (s > 0.015)
    s2 = np.where(m, s * keep, s)
    return _hsv_rgb(h, s2, v), m


def despill(rgb: np.ndarray, floor=2.0) -> np.ndarray:
    """남은 마젠타 성분을 R·B 에서 직접 뺀다 (불꽃은 B<G 라 무영향)."""
    ex = np.clip(np.minimum(rgb[..., 0], rgb[..., 2]) - rgb[..., 1] - floor, 0, None)
    return np.clip(rgb - np.dstack([ex, ex * 0.06, ex * 0.94]), 0, 255)


def fx_clean(im: Image.Image, tag="") -> Image.Image:
    """마젠타 판 위의 반투명 연기 → 프린지 없는 RGBA.

    `matte()` 는 알파·색번짐을 만들지만, 반투명 연기처럼 '관측색 자체가
    키와 섞인' 픽셀은 색이 살아남는다.  여기서 ① 키 비율로 알파를 한 번 더
    조이고 ② 색상환에서 마젠타 구간 채도를 깎고 ③ 잔여 스필을 빼고
    ④ 투명 영역 RGB 도 물체색으로 채워 리사이즈 시 분홍 번짐을 막는다.
    """
    base, key = matte(im, t_soft=0.06, t_hard=0.42, far=0.62)
    arr = np.asarray(base).astype(np.float32)
    rgb, al = arr[..., :3].copy(), arr[..., 3] / 255.0

    keyness = np.clip((np.minimum(rgb[..., 0], rgb[..., 2]) - rgb[..., 1]) / 255.0, 0, 1)
    # ① 키가 비치는 만큼 알파를 덜어낸다 (얇은 연기는 실제로 더 투명하다).
    #    감산 마스크를 부드럽게 해야 가장자리가 '찢긴 종이'처럼 각지지 않는다.
    red = ndimage.gaussian_filter(np.clip((keyness - 0.06) / 0.62, 0, 1), 1.6)
    al = np.clip(al * (1.0 - red), 0, 1)

    # ② 색상환 마젠타 구간 채도 컷 + ③ 잔여 스필
    rgb, _ = crush_violet(rgb)
    rgb = despill(rgb)

    # ④ 투명 영역까지 물체색 채움 (clean_resize 의 분홍 번짐 차단)
    core = (al > 0.35) & (keyness < 0.05)
    if core.any():
        _, (iy, ix) = ndimage.distance_transform_edt(~core, return_indices=True)
        rgb = rgb[iy, ix]

    out = Image.fromarray(np.dstack([np.clip(rgb, 0, 255), al[..., None] * 255]).astype(np.uint8), "RGBA")
    return out


# -------------------------------------------------------------------- motion
def polar_noise(th, r, seed, octaves=3):
    """극좌표에서 각도 방향으로 주기적인 fBm — 이음매 없이 감싼다."""
    rng = np.random.default_rng(seed)
    v = np.zeros_like(r)
    amp_tot = 0.0
    for o in range(octaves):
        for _ in range(3):
            f = int(rng.integers(2, 5 + o * 3))
            g = float(rng.uniform(0.004, 0.02)) / (3 ** o)
            ph = float(rng.uniform(0, 2 * np.pi))
            a = 1.0 / (1 + o)
            v += a * np.sin(f * th + g * r + ph)
            amp_tot += a
    return v / max(amp_tot, 1e-6)


def warp_layer(src: Image.Image, k: float, turb: float, seed: int, swirl: float):
    """방사 팽창(k) + 극좌표 난류 + 소용돌이로 한 장을 밀어 새 프레임을 만든다."""
    arr = np.asarray(src).astype(np.float32)
    H, W = arr.shape[:2]
    cx, cy = (W - 1) / 2.0, (H - 1) / 2.0
    yy, xx = np.mgrid[0:H, 0:W]
    dx, dy = xx - cx, yy - cy
    r = np.hypot(dx, dy)
    th = np.arctan2(dy, dx)
    rmax = max(r.max(), 1.0)

    n1 = polar_noise(th, r, seed)
    n2 = polar_noise(th, r, seed + 977)
    env = np.clip(r / (0.22 * rmax), 0, 1)            # 중심은 고정, 외곽만 흐트러진다
    r2 = r / max(k, 0.05) * (1.0 + turb * env * n1)
    # 각도 방향은 조금만: 크게 흔들면 연기가 꽃잎처럼 갈라진다
    th2 = th + swirl + turb * 0.55 * env * n2
    x2 = cx + r2 * np.cos(th2)
    y2 = cy + r2 * np.sin(th2)

    out = np.zeros_like(arr)
    coords = [y2, x2]
    for c in range(4):
        out[..., c] = ndimage.map_coordinates(arr[..., c], coords, order=1, mode="constant", cval=0.0)
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGBA")


def _ease(p: float) -> float:
    return p * p * (3 - 2 * p)


def _smoothstep(a, b, x):
    if b <= a:
        return 1.0 if x >= b else 0.0
    t = min(max((x - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)


def _lerp(a, b, t):
    return a + (b - a) * t


def scale_alpha(im: Image.Image, w: float) -> Image.Image:
    if w >= 0.999:
        return im
    arr = np.asarray(im).astype(np.float32)
    arr[..., 3] *= max(0.0, w)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")


def gain(im: Image.Image, amount: float) -> Image.Image:
    """불꽃은 발광체다 — 늘리면서 죽은 밝기를 되돌린다."""
    if abs(amount - 1.0) < 1e-3:
        return im
    arr = np.asarray(im).astype(np.float32)
    arr[..., :3] = np.clip(arr[..., :3] * amount, 0, 255)
    return Image.fromarray(arr.astype(np.uint8), "RGBA")


def brighten(im: Image.Image, amount: float, core=0.75) -> Image.Image:
    """점화 순간의 발광 — 알파는 그대로 두고 밝은 코어만 올린다."""
    if amount <= 0:
        return im
    arr = np.asarray(im).astype(np.float32)
    rgb, al = arr[..., :3], arr[..., 3:4] / 255.0
    w = (255.0 - rgb) * (amount * core) * al
    out = np.dstack([np.clip(rgb + w, 0, 255), arr[..., 3]])
    return Image.fromarray(out.astype(np.uint8), "RGBA")


# --------------------------------------------------------------------- build
def dissipate(im: Image.Image, amount: float, seed: int) -> Image.Image:
    """소멸 — 캔버스에 고정된 저주파 장으로 알파를 패치 단위로 덜어낸다.

    프레임마다 새 난수를 쓰면 잔상이 깜빡이므로 장은 세트당 한 번(seed 고정)만
    만들고 강도만 p 에 따라 올린다.
    """
    if amount <= 0.0:
        return im
    arr = np.asarray(im).astype(np.float32)
    h, w = arr.shape[:2]
    rng = np.random.default_rng(seed)
    base = rng.random((h // 16 + 1, w // 16 + 1)).astype(np.float32)
    field = np.asarray(Image.fromarray((base * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC),
                       dtype=np.float32) / 255.0
    field = ndimage.gaussian_filter(field, 9.0)
    field = (field - field.min()) / max(float(np.ptp(field)), 1e-6)
    mult = 1.0 - amount * (0.35 + 0.85 * field)
    arr[..., 3] *= np.clip(mult, 0, 1)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")


def desaturate(im: Image.Image, keep=0.85) -> Image.Image:
    arr = np.asarray(im).astype(np.float32)
    luma = (0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2])[..., None]
    arr[..., :3] = luma + (arr[..., :3] - luma) * keep
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")


def polish(im: Image.Image) -> Image.Image:
    """최종 프레임에 한 번 더 색상 정리 — 리샘플(LANCZOS) 링잉이 만드는 옅은 분홍 테를 지운다.

    프레임 RGB 를 리사이즈하면 이웃한 밝은 픽셀의 오버슛으로 R·B 가 살짝
    되살아나 pale dust 가장자리에 분홍 선이 보인다.  알파는 건드리지 않고
    색만 한 번 더 정리하면 QC 수치(키 성분)가 0 에 붙는다.
    """
    arr = np.asarray(im).astype(np.float32)
    rgb, _ = crush_violet(arr[..., :3], keep=0.08)
    rgb = despill(rgb, floor=2.0)
    # 가장자리의 무채색 회색은 탄색 지도 위에서 보라빛으로 읽힌다(동시대비).
    # 그래서 옅은 테만 '이 효과 자체의 평균 색조'로 살짝 기울이되 밝기는 지킨다
    # — 고정된 난색을 더하면 반대로 장밋빛 윤곽선이 생긴다.
    al = arr[..., 3] / 255.0
    m = al > 0.45
    if m.any():
        mean = rgb[m.reshape(-1) if rgb.ndim == 3 else m].mean(0) if False else rgb[m].mean(0)
        luma_mean = max(0.299 * mean[0] + 0.587 * mean[1] + 0.114 * mean[2], 1.0)
        v = rgb.max(-1) / 255.0
        sat = (rgb.max(-1) - rgb.min(-1)) / 255.0
        w = 0.55 * np.clip((v - 0.50) / 0.35, 0, 1) * np.clip((0.16 - sat) / 0.16, 0, 1)
        lum = (0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2])
        target = mean.reshape(1, 1, 3) / luma_mean * lum[..., None]
        rgb = rgb * (1 - w[..., None]) + np.clip(target, 0, 255) * w[..., None]
    return Image.fromarray(np.dstack([rgb, arr[..., 3]]).astype(np.uint8), "RGBA")


def field(h, w, scale, seed):
    r = np.random.default_rng(seed).random((h // scale + 2, w // scale + 2)).astype(np.float32)
    f = np.asarray(Image.fromarray((r * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC),
                   dtype=np.float32) / 255.0
    f = ndimage.gaussian_filter(f, max(1.0, scale * 0.30))
    return (f - f.min()) / max(float(np.ptp(f)), 1e-6)


def edge_erode(im: Image.Image, amount=1.0, dmax=34, seed=7) -> Image.Image:
    """윤곽을 다중 스케일 난류로 깎아 '종이 오린' 실루엣을 연기처럼 만든다.

    AI 는 마젠타 판 위의 연기를 **불투명한 판**으로 그리는 일이 많다. 그러면 알파가
    매끄러운 실루엣을 따라가 1:1 에서 오려 붙인 종이처럼 보인다. 경계에서 dmax px
    안쪽만 40/13/5px 스케일 난류로 깎으면 가장자리가 갈라져 연기가 된다.
    """
    arr = np.asarray(im).astype(np.float32)
    al = arr[..., 3] / 255.0
    h, w = al.shape
    solid = al > 0.25
    dist = ndimage.distance_transform_edt(solid)
    n = 0.50 * field(h, w, 34, seed) + 0.30 * field(h, w, 13, seed + 1) + 0.20 * field(h, w, 5, seed + 2)
    t = np.clip((n - 0.28) / 0.44, 0, 1)
    edge = np.clip(1 - dist / dmax, 0, 1)
    al = np.clip(al * np.clip(1 - amount * edge * (1 - t), 0, 1), 0, 1)
    arr[..., 3] = al * 255
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")


def _prep(role_path: Path, erode=True) -> Image.Image:
    im = fx_clean(Image.open(role_path).convert("RGB"))
    if erode:
        im = edge_erode(im, amount=1.0, dmax=36, seed=13 + len(role_path.name))
    bb = im.getchannel("A").point(lambda v: 255 if v > 22 else 0).getbbox()
    if not bb:
        raise RuntimeError(f"empty matte: {role_path}")
    return im.crop(bb)


def build_set(cfg: dict, check_only=False):
    layers = {}
    for role in cfg["keys"]:
        p = RAW / f"{cfg['id']}_{role}.png"
        if not p.exists():
            raise FileNotFoundError(p)
        layers[role] = _prep(p)

    # 프레임 공통 배율: 가장 큰 키프레임의 긴 변이 fit 에 들어가게
    Lb = max(max(im.size) for im in layers.values())
    fit = cfg["fit"]
    M = int(round(fit * 1.5))                    # 공통 패치 크기(모든 프레임 동일)

    def layer_img(role, k, turb, seed, swirl):
        src = layers[role]
        warped = warp_layer(src, k, turb, seed, swirl)
        # 내용 중심을 유지한 정사각 패치로 잘라 공통 크기로 리샘플
        W, H = warped.size
        side = int(round(max(W, H) * 1.5))
        patch = Image.new("RGBA", (side, side), (0, 0, 0, 0))
        patch.alpha_composite(warped, ((side - W) // 2, (side - H) // 2))
        return clean_resize(patch, (M, M))

    n = cfg["n"]
    frames, qcs = [], []
    for i in range(n):
        p = i / (n - 1)
        e = _ease(p)
        canv = Image.new("RGBA", (CANVAS, CANVAS), (0, 0, 0, 0))
        off = (CENTRE[0] - M // 2, CENTRE[1] - M // 2)
        seed = 1000 + i * 37

        if "smoke" in layers:
            ks = _lerp(*cfg["smoke_grow"], e)
            ts = _lerp(*cfg["turb"], p)
            sm = layer_img("smoke", ks, ts, seed + 11, cfg["swirl"] * p)
            w_sm = _smoothstep(*cfg["smoke_fade"], p) * (1.0 - 0.34 * _smoothstep(0.68, 1.0, p))
            if w_sm > 0.02:
                canv.alpha_composite(scale_alpha(sm, w_sm), off)

        if "fire" in layers:
            kf = _lerp(*cfg["grow"], e)
            tf = _lerp(*cfg["turb"], p)
            fi = layer_img("fire", kf, tf, seed + 3, -cfg["swirl"] * 0.6 * p)
            a0, a1 = cfg["fire_fade"]
            w_fi = 1.0 - _smoothstep(a0, a1, p) if a1 > a0 else 0.0
            if w_fi > 0.02:
                fi = gain(fi, cfg.get("fire_gain", 1.18))
                fi = brighten(fi, cfg["flash"] * max(0.0, 1.0 - p * 3.4), core=0.55)
                canv.alpha_composite(scale_alpha(fi, w_fi), off)

        diss = cfg.get("dissipate", 0.0)
        if diss > 0 and p > 0.55:
            canv = dissipate(canv, diss * _smoothstep(0.55, 1.0, p), seed=4242 + len(cfg["id"]))
        if cfg.get("desat", 1.0) < 1.0:
            canv = desaturate(canv, cfg["desat"])
        canv = polish(canv)

        qc = frame_qc(canv)
        qcs.append(qc)
        frames.append(canv)
        if not check_only:
            outdir = FXDIR / cfg["folder"]
            outdir.mkdir(parents=True, exist_ok=True)
            canv.save(outdir / f"frame_{i:02d}.png", optimize=True)

    return frames, qcs, Lb


def frame_qc(canv: Image.Image) -> dict:
    arr = np.asarray(canv).astype(np.float32)
    al = arr[..., 3] / 255.0
    edge = (al > 0.12) & (al < 0.55)
    if edge.any():
        ec = arr[..., :3][edge]
        pink = float(np.mean(np.minimum(ec[:, 0], ec[:, 2]) - ec[:, 1]))
        kn = np.clip((np.minimum(ec[:, 0], ec[:, 2]) - ec[:, 1]) / 255.0, 0, 1)
        halo = float(np.mean(kn > 0.25))
        bright = float(np.mean(ec.mean(-1)))
    else:
        pink = halo = bright = 0.0
    body = al > 0.35
    luma = float((0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2])[body].mean()) \
        if body.any() else 0.0
    vis = al > 0.05
    kn_v = np.clip((np.minimum(arr[..., 0], arr[..., 2]) - arr[..., 1]) / 255.0, 0, 1)[vis]
    corner = float(al[:8, :8].max())
    bb = canv.getchannel("A").point(lambda v: 255 if v > 24 else 0).getbbox()
    return dict(
        size=[CANVAS, CANVAS],
        bbox=list(bb) if bb else [0, 0, 0, 0],
        cover=round(float((al > 0.5).mean()), 4), luma=round(luma, 1),
        soft_ratio=round(float(((al > 0.02) & (al < 0.98)).mean()), 4),
        edge_pink=round(pink, 2), edge_bright=round(bright, 1),
        halo_ratio=round(halo, 4), corner_alpha=round(corner, 3),
        key_max=round(float(kn_v.max()) if kn_v.size else 0.0, 4),
        key_share=round(float((kn_v > 0.08).mean()) if kn_v.size else 0.0, 4),
        halo_ok=bool(round(halo, 4) == 0.0 and corner == 0.0
                     and (kn_v.size == 0 or float(kn_v.max()) < 0.05)),
    )


def set_entry(cfg, qcs, Lb):
    """manifest 한 엔트리 — 대표 컷 + frames 배열 + 시퀀스 메타."""
    n = cfg["n"]
    # 대표 컷: 불꽃이 있는 세트는 '불꽃이 가장 크게 보이는' 컷, 연기 세트는 최대 피복 컷
    if "fire" in cfg["keys"]:
        peak = int(np.argmax([q["cover"] * (q.get("luma", 0) ** 1.2) for q in qcs]))
    else:
        peak = int(np.argmax([q["cover"] for q in qcs]))
    frames = [f"assets_docu/fx/{cfg['folder']}/frame_{i:02d}.png" for i in range(n)]
    worst = max(qcs, key=lambda q: q["key_share"])
    return dict(
        id=cfg["id"], ko=cfg["ko"], era="any", category="fx", style="docu",
        file=frames[peak], poster_index=peak, frames=frames,
        frame_count=n, fps=cfg["fps"], duration_ms=int(round(1000 * n / cfg["fps"])),
        loop=False, seq="ignite→expand→dissipate",
        canvas=[CANVAS, CANVAS], anchor=[GROUND_X, GROUND_Y],
        pivot=CENTRE, align="center", pivot_mode="center",
        size=([qcs[peak]["bbox"][2] - qcs[peak]["bbox"][0],
               qcs[peak]["bbox"][3] - qcs[peak]["bbox"][1]] if qcs[peak]["bbox"] else [0, 0]),
        bbox=qcs[peak]["bbox"], fit=cfg["fit"], src_content_px=int(Lb),
        view="top-down 90°", view_deg=90,
        use=cfg["use"],
        prompt=cfg["prompts"],
        raw=f"assets_docu/fx/raw/{cfg['id']}_<role>.png",
        source="AI-generated key poses with the `images` command (flat #FF00FF key); "
               "frames synthesised in docu_fx.py (polar-warp growth + alpha curve), "
               "matted by assets_civ/normalize.matte + fx_clean",
        license="AI-generated for this workspace — no third-party asset licence",
        qc=dict(frames_ok=all(q["halo_ok"] for q in qcs),
                halo_max=round(max(q["halo_ratio"] for q in qcs), 4),
                key_max=round(max(q["key_max"] for q in qcs), 4),
                key_share_max=round(worst["key_share"], 4),
                corner_alpha=round(max(q["corner_alpha"] for q in qcs), 3),
                cover_peak=round(max(q["cover"] for q in qcs), 4),
                luma_peak=round(max(q.get("luma", 0) for q in qcs), 1),
                cover_last=round(qcs[-1]["cover"], 4)),
        frames_qc=qcs,
    )


# --------------------------------------------------------------------- sheet
def gen_missing():
    for cfg in SETS:
        for role, prompt in cfg["prompts"].items():
            p = RAW / f"{cfg['id']}_{role}.png"
            if p.exists():
                print(f"  = {p.name} (exists)")
                continue
            print(f"  + {p.name}")
            subprocess.run(["images", prompt + " " + STYLE, "--out", str(p)], check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--id", default="")
    ap.add_argument("--gen", action="store_true")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()

    RAW.mkdir(parents=True, exist_ok=True)
    if a.gen:
        gen_missing()
        if not a.id:
            return

    entries, bad, report = [], [], {}
    for cfg in SETS:
        if a.id and cfg["id"] != a.id:
            continue
        frames, qcs, Lb = build_set(cfg, a.check)
        e = set_entry(cfg, qcs, Lb)
        entries.append(e)
        report[cfg["id"]] = dict(
            frames=len(frames), halo_max=e["qc"]["halo_max"], key_max=e["qc"]["key_max"],
            cover=[q["cover"] for q in qcs], size=[q["bbox"][2] - q["bbox"][0] for q in qcs],
        )
        flag = "OK " if e["qc"]["frames_ok"] else "BAD"
        print(f"  {flag} {cfg['id']:26s} {cfg['n']:2d}f halo={e['qc']['halo_max']:.4f} "
              f"keymax={e['qc']['key_max']:.4f} cover {qcs[0]['cover']:.3f}→{qcs[len(qcs)//2]['cover']:.3f}"
              f"→{qcs[-1]['cover']:.3f}")
        if not e["qc"]["frames_ok"]:
            bad.append(cfg["id"])

    if a.check:
        print(f"\nchecked {len(entries)} sets | halo/key failures: {len(bad)}")
        sys.exit(2 if bad else 0)

    rep = merge_entries(entries)
    print(f"\nmanifest: {rep['total']} assets (+{len(rep['added'])})")
    (HERE / "out_docu").mkdir(exist_ok=True)
    (HERE / "out_docu" / "docu_fx_qc.json").write_text(
        json.dumps({"report": report, "manifest": rep}, ensure_ascii=False, indent=1))
    if bad:
        print("FAILURES:", bad)
        sys.exit(2)


if __name__ == "__main__":
    main()
