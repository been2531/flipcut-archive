#!/usr/bin/env python3
"""FlipCut · docu bank pack7 — the Red-Sea / modern-diplomacy gaps.

`assets_docu` had no way to say *"this is forbidden / this is the target"* on a
90° flat map, and every modern ship and SAM site existed only as a 3/4 aerial.
This pack fills those six holes and adds nothing that already exists:

    marker    badge_warning_ring_docu              금지/경고 원형 배지 (drawn)
    marker    marker_target_ring_docu              타겟 조준 링 (drawn)
    naval     unit_oil_tanker_topdown_docu         현대 VLCC 원유 유조선 90°
    naval     unit_container_ship_topdown_docu     컨테이너선 90°
    military  unit_sam_battery_topdown_docu        지상 방공 포대 90°
    military  unit_radar_site_topdown_docu         방공 레이더 포대 90°

Why two are drawn, not generated
--------------------------------
A badge is a *symbol*: the ring has to be a perfect circle of one flat colour and
the slash has to cross the centre at exactly 45° so the renderer can scale it to
any size without losing meaning.  Generated art gives neither, so the two
overlays are drawn here at 4× supersample against the same style tokens the
pins use (accent red 228,68,52 / cream 248,244,230, `no_neon`).

    python3 docu_pack7.py --gen        # raw 결손분만 `images` 로 생성
    python3 docu_pack7.py              # matte → 512 배치 → manifest 병합
    python3 docu_pack7.py --check      # QC 만
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "assets_civ"))

from docu_pack6 import (SPECS as _P6, RAW, STYLE, TOP, ACCENT, CREAM, LIC,  # noqa: E402
                        build_sprite, prompt_for, _place_and_qc, _finish)
from docu_bank import merge_entries                                   # noqa: E402
from docu_align import shift_image                                    # noqa: E402

SPR = HERE / "assets_docu"
CANVAS, GROUND_X, GROUND_Y = 512, 256, 488
S = 4

SPECS = [
    dict(kind="sprite", id="unit_oil_tanker_topdown_docu", era="modern",
         category="naval_trade", ko="현대 VLCC 원유 유조선 (90° 정수리)", fit=474,
         use="홍해·호르무즈 유조선 통항·봉쇄 표시 — 90° 평면 지도 위 선체 평면도",
         prompt=TOP + "a single large crude-oil tanker (VLCC) seen from straight above at sea, "
                      "hull running left to right with the bow to the right: long empty weather "
                      "deck, raised forecastle, a white accommodation block at the stern with a "
                      "funnel and a small bridge, deck piping and walkways along the centreline, "
                      "a rusty red-brown hull side and dark grey deck, no smoke, no wake, "
                      "cargo hatches and manifold visible"),
    dict(kind="sprite", id="unit_container_ship_topdown_docu", era="modern",
         category="naval_trade", ko="현대 컨테이너선 (90° 정수리)", fit=474,
         use="공급망·홍해 우회·물류 차단 표시 — 90° 평면 지도 위 선체 평면도",
         prompt=TOP + "a single modern container ship seen from straight above at sea, hull "
                      "running left to right with the bow to the right: hundreds of stacked "
                      "shipping containers in rows of muted red, blue, green and grey filling the "
                      "deck, a white accommodation block and funnel at the stern, dark hull sides, "
                      "no smoke, no wake"),
    dict(kind="sprite", id="unit_sam_battery_topdown_docu", era="modern",
         category="military", ko="지상 방공 포대 (90° 정수리)", fit=452,
         use="방공망·요격 표시 — 90° 지도 위 발사대 전개도",
         prompt=TOP + "a ground air-defence missile battery seen from straight above: one "
                      "rectangular eight-cell vertical launcher vehicle with its canisters raised, "
                      "one support truck and one generator trailer parked beside it, dark "
                      "olive-green and sand paint, the three vehicles only with their own thin "
                      "contact shadows, no ground, no sand, no pit, no revetment, no smoke"),
    dict(kind="sprite", id="unit_radar_site_topdown_docu", era="modern",
         category="military", ko="방공 레이더 포대 (90° 정수리)", fit=430,
         use="조기경보·탐지 표시 — 90° 지도 위 레이더 기지 전개도",
         prompt=TOP + "an air-defence radar set seen from straight above: one large rotating "
                      "planar array antenna on a flat trailer pointing up-right, a generator "
                      "trailer and a small control shelter beside it, matte olive drab and sand "
                      "paint, the three units only with their own thin contact shadows, no ground, "
                      "no sand, no cable runs, no smoke"),
]

DRAWN = [
    dict(id="badge_warning_ring_docu", ko="금지·경고 원형 배지 (90°)", r=232, w=40,
         use="통항 금지·봉쇄·위험 구역 표시 — 지도 위 원형 경고 표식"),
    dict(id="marker_target_ring_docu", ko="타겟 조준 링 (90°)", r=198, w=14,
         use="표적 지정·조준점 표시 — 지도 위 리티클 링"),
]


# ------------------------------------------------------------------ drawn marks
def _ring_mask(px: int, r: float, w: float, ss: int = S) -> np.ndarray:
    n = px * ss
    img = Image.new("L", (n, n), 0)
    d = ImageDraw.Draw(img)
    c = n / 2.0
    d.ellipse([c - r * ss, c - r * ss, c + r * ss, c + r * ss], fill=255)
    inner = r - w
    d.ellipse([c - inner * ss, c - inner * ss, c + inner * ss, c + inner * ss], fill=0)
    m = np.asarray(img.resize((px, px), Image.LANCZOS), np.float32) / 255.0
    return np.clip(m, 0, 1)


def build_warning_ring(cfg) -> tuple[Image.Image, dict]:
    """빨강 링 + 대각선 슬래시 + 크림 느낌표 — 순수 벡터."""
    r = cfg["r"]
    ringm = _ring_mask(CANVAS, r, cfg["w"])
    n = CANVAS * S
    img = Image.new("L", (n, n), 0)
    d = ImageDraw.Draw(img)
    c = n / 2.0
    half = cfg["w"] * 0.46
    # 45° 슬래시 (중심 통과)
    dx = dy = (r - cfg["w"] * 0.2) * S / 2 ** 0.5
    d.line([c - dx, c + dy, c + dx, c - dy], fill=255, width=int(half * 2 * S))
    slash = np.asarray(img.resize((CANVAS, CANVAS), Image.LANCZOS), np.float32) / 255.0
    a = np.clip(ringm + slash * 0.98, 0, 1)

    # 음영: 링 안쪽을 살짝 어둡게(무광), 슬래시는 한 단계 밝게
    base = np.array(ACCENT, np.float32)
    light = np.array(CREAM, np.float32)
    rgb = np.zeros((CANVAS, CANVAS, 3), np.float32) + base[None, None, :]
    sl = np.clip(slash, 0, 1)[..., None]
    rgb = rgb * (1 - sl) + light * sl
    shade = ndimage.gaussian_filter(a, 1.2)
    rgb = rgb * (0.94 + 0.10 * shade[..., None])
    canv = _finish(rgb, a)
    e = _entry(cfg, canv, view="top-down 90°", pivot_mode="center",
               source="drawn in docu_pack7.build_warning_ring (vector, 4× supersample)")
    return canv, e


def build_target_ring(cfg) -> tuple[Image.Image, dict]:
    """크림 리티클 — 가는 링 + 4개 눈금 + 중심 점."""
    r = cfg["r"]
    ringm = _ring_mask(CANVAS, r, cfg["w"])
    tick = _ring_mask(CANVAS, r + cfg["w"] * 1.6, cfg["w"] * 2.4)
    n = CANVAS * S
    img = Image.new("L", (n, n), 0)
    d = ImageDraw.Draw(img)
    c = n / 2.0
    for k in range(4):                       # 위/아래/왼/오 눈금만 남긴다
        ang = k * np.pi / 2
        x0, y0 = c + np.cos(ang) * (r - cfg["w"] * 1.4) * S, c + np.sin(ang) * (r - cfg["w"] * 1.4) * S
        x1, y1 = c + np.cos(ang) * (r + cfg["w"] * 2.6) * S, c + np.sin(ang) * (r + cfg["w"] * 2.6) * S
        d.line([x0, y0, x1, y1], fill=255, width=int(cfg["w"] * 2.2 * S))
    core = r * 0.10
    d.ellipse([c - core * S, c - core * S, c + core * S, c + core * S], fill=255)
    ticks = np.asarray(img.resize((CANVAS, CANVAS), Image.LANCZOS), np.float32) / 255.0
    a = np.clip(ringm + ticks, 0, 1) * 0.96
    rgb = np.zeros((CANVAS, CANVAS, 3), np.float32) + np.array(CREAM, np.float32)[None, None, :]
    ring_in = np.clip(1.0 - ringm, 0, 1) * np.clip(1.0 - ticks, 0, 1)
    rgb = rgb * (1 - 0.0 * ring_in[..., None])
    canv = _finish(rgb, a)
    e = _entry(cfg, canv, view="top-down 90°", pivot_mode="center",
               source="drawn in docu_pack7.build_target_ring (vector, 4× supersample)")
    return canv, e


def _entry(cfg, canv, view, pivot_mode, source) -> dict:
    from docu_align import measure, sprite_qc
    m = measure(canv)
    qc = sprite_qc(canv)
    qc.update(measured_foot_y=m["baseline"], measured_foot_x=round(m["center_x"], 1),
              center_err_px=round(abs(m["center_x"] - GROUND_X), 2),
              ground_hint_y=m["ground_hint_y"], bbox=m["bbox"], size=m["size"])
    pivot = [GROUND_X, GROUND_Y] if pivot_mode == "foot" else [256, 256]
    return dict(id=cfg["id"], era="any", category="marker", ko=cfg["ko"], style="docu",
                style_variant="map_overlay", fit=cfg.get("r", 0) * 2,
                file=f"assets_docu/{cfg['id']}.png", canvas=[CANVAS, CANVAS],
                anchor=[GROUND_X, GROUND_Y], foot=None, base=0,
                pivot=pivot, pivot_mode=pivot_mode, align="center",
                bbox=m["bbox"], size=m["size"],
                view=view, view_deg=90, map_ok=True,
                use=cfg["use"], prompt=None, raw=None,
                source=source, license=LIC, qc=qc)


def gen_missing() -> None:
    import subprocess
    for spec in SPECS:
        p = RAW / f"{spec['id']}.png"
        if p.exists():
            print(f"  = {p.name} (exists)")
            continue
        print(f"  + {p.name}")
        subprocess.run(["images", prompt_for(spec), "--out", str(p)], check=True)


def main() -> None:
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

    entries, bad = [], []

    def emit(e):
        entries.append(e)
        ok = bool(e["qc"].get("halo_ok")) and e["qc"]["halo_ratio"] == 0.0
        print(f"  {'OK ' if ok else 'BAD'} {e['id']:34s} {e['size']} halo={e['qc']['halo_ratio']:.4f}")
        if not ok:
            bad.append(e["id"])

    for spec in SPECS:
        if a.id and spec["id"] != a.id:
            continue
        raw = RAW / f"{spec['id']}.png"
        if not raw.exists():
            print(f"  -- {spec['id']}: raw missing (run --gen)")
            continue
        _canv, e = build_sprite(spec, qc_only=a.check)
        emit(e)

    for cfg in DRAWN:
        if a.id and cfg["id"] != a.id:
            continue
        canv, e = (build_warning_ring(cfg) if cfg["id"] == "badge_warning_ring_docu"
                   else build_target_ring(cfg))
        if not a.check:
            canv.save(SPR / f"{cfg['id']}.png", optimize=True)
        emit(e)

    if a.check:
        print(f"\n{len(entries)} checked · bad {bad}")
        sys.exit(2 if bad else 0)
    rep = merge_entries(entries)
    print(f"manifest: {rep['total']} assets (+{len(rep['added'])} new, {len(rep['replaced'])} replaced)")
    if bad:
        sys.exit(2)


if __name__ == "__main__":
    main()
