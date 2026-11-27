#!/usr/bin/env python3
"""FlipCut · docu attack arrow — seamless body tile + matching head (2 colours).

    assets_docu/arrow_shaft_tile_red_docu.png     512×512 RGBA, bar across y=256, tiles +x
    assets_docu/arrow_head_red_docu.png           512×512 RGBA, head with base at pivot
    assets_docu/arrow_shaft_tile_blue_docu.png
    assets_docu/arrow_head_blue_docu.png

    python3 docu_arrow.py            # build both colours + manifest
    python3 docu_arrow.py --check    # QC only
    python3 docu_arrow.py --debug    # measurements of the raw arrow

Why a tile and a head instead of one arrow
------------------------------------------
지도 위 공격 화살표는 길이가 편마다 다르다(짧은 기습 300px, 대륙 횡단 1800px).
한 장을 늘리면 질감이 늘어나고, 매번 새로 그리면 편마다 질감이 달라진다.  그래서
몸통은 **가로 반복 타일**(512px 주기)로 두고 화살촉만 따로 붙인다.  타일은
x=511 → x=0 이 픽셀 단위로 이어지도록(경계 오차 0) 만들고, 화살촉의 밑변 폭과
몸통 두께를 정확히 같게 맞춘다.

경계 오차 0 을 만드는 방법
--------------------------
원본 화살에서 몸통 한 구간을 잘라 512 폭으로 맞추면, 잘린 양끝은 서로 다른
픽셀이라 이음매가 보인다.  이 모듈은 잘라낸 타일의 **왼끝과 오른끝의 차이 d** 를
폭 전체에 선형으로 나눠 더한다(seam offset):

    tile'[x] = tile[x] − d · x/(W−1)      ⇒ tile'[W−1] = tile[0]

d 는 질감 노이즈 수준(수 level)이라 눈에 띄지 않고, 결과적으로 접합 픽셀이
완전히 같아진다(measured Δ = 0).  세로 방향 밝기 경사(조명 그라데이션)도 함께
빼서 10배로 늘려도 길이 방향으로 밝기가 흐르지 않게 한다.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "assets_civ"))

from normalize import matte, clean_resize      # noqa: E402
from docu_bank import merge_entries            # noqa: E402
from docu_assets import defringe               # noqa: E402  (기존 프린지 규칙 그대로)

SPR = HERE / "assets_docu"
RAW = SPR / "raw"
CANVAS, GROUND_Y, GROUND_X = 512, 488, 256
TILE = 512
SHAFT_W = 80            # 몸통 두께(px) — 두 색이 같아야 한다
HEAD_X = 32             # 화살촉 캔버스에서 밑변이 놓이는 x

COLOURS = [
    dict(key="red", ko="빨강 공격 화살표", src="arrow_red_docu.png",
         hex="#8f3a2e", rgb=(143, 58, 46),
         use="공격·진군·영토 확장 벡터"),
    dict(key="blue", ko="파랑 공격 화살표", src="arrow_blue_docu.png",
         hex="#3f5a78", rgb=(63, 90, 120),
         use="반격·동맹·철수/이동 벡터"),
]


def alpha_floor_clean(im: Image.Image, a_max=0.10, k_min=0.04) -> Image.Image:
    """저알파(≤10%)에 남은 마젠타 픽셀 제거 — 화살 끝단·타일 모서리의 잔재."""
    arr = np.asarray(im).astype(np.float32)
    al = arr[..., 3] / 255.0
    kn = np.clip((np.minimum(arr[..., 0], arr[..., 2]) - arr[..., 1]) / 255.0, 0, 1)
    bad = (al < a_max) & (kn > k_min)
    if bad.any():
        arr[..., 3][bad] = 0.0
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")


# --------------------------------------------------------------------- helper
def alpha_heights(al: np.ndarray) -> np.ndarray:
    m = al > 0.35
    return m.sum(0).astype(np.float32)


def load_arrow(path: Path) -> Image.Image:
    im = Image.open(path).convert("RGB")
    rgba, _ = matte(im)
    rgba = defringe(rgba)
    bb = rgba.getchannel("A").point(lambda v: 255 if v > 30 else 0).getbbox()
    return rgba.crop(bb)


def flatten_length_gradient(rgba: Image.Image, x0: int, x1: int) -> Image.Image:
    """몸통 구간의 길이 방향 밝기 경사를 빼서 10배 반복해도 흐르지 않게 한다."""
    arr = np.asarray(rgba).astype(np.float32)
    body = arr[:, x0:x1]
    m = body[..., 3] > 200
    cols = []
    for x in range(body.shape[1]):
        sel = m[:, x]
        if sel.sum() < 3:
            cols.append(np.nan)
            continue
        cols.append(body[sel, x, :3].mean(0))
    cols = np.array(cols)
    idx = np.arange(len(cols))
    good = ~np.isnan(cols[:, 0])
    trend = np.stack([np.polyval(np.polyfit(idx[good], cols[good, c], 1), idx)
                      for c in range(3)], -1)
    out = arr.copy()
    for x in range(body.shape[1]):
        out[:, x0 + x, :3] = np.clip(arr[:, x0 + x, :3] - (trend[x] - trend[good].mean(0)), 0, 255)
    return Image.fromarray(out.astype(np.uint8), "RGBA")


def seam_offset(rgba: Image.Image) -> tuple[Image.Image, dict]:
    """왼끝/오른끝 차이를 폭 전체에 선형 분배 — 접합 픽셀을 완전히 일치시킨다."""
    arr = np.asarray(rgba).astype(np.float32)
    W = arr.shape[1]
    first, last = arr[:, 0, :], arr[:, W - 1, :]
    d = last - first                                    # (H,4) 픽셀별 차이
    ramp = (np.arange(W, dtype=np.float32) / max(W - 1, 1))[None, :, None]
    out = arr - d[:, None, :] * ramp
    # 알파가 0 인 곳은 RGB 를 다시 물체색으로 (분홍/검정 번짐 방지)
    al = np.clip(out[..., 3:4] / 255.0, 0, 1)
    core = out[..., 3] > 200
    if core.any():
        _, (iy, ix) = ndimage.distance_transform_edt(~core, return_indices=True)
        deep = out[..., 3] < 20
        out[..., :3][deep] = out[iy[deep], ix[deep], :3]
    out[..., :3] = np.where(al < 0.004, out[iy, ix, :3] if core.any() else out[..., :3], out[..., :3])
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGBA"), {
        "d_abs_max": float(np.abs(d).max()), "d_mean": float(np.abs(d).mean()),
    }


# ---------------------------------------------------------------------- build
def build_colour(cfg: dict, check_only=False):
    src = load_arrow(RAW / cfg["src"])
    arr = np.asarray(src).astype(np.float32)
    al = arr[..., 3] / 255.0
    H, W = al.shape
    hts = alpha_heights(al)

    head_base = int(np.argmax(hts))                 # 화살촉 밑변 = 가장 두꺼운 열
    shaft_w_src = float(np.median(hts[: max(8, int(head_base * 0.6))]))
    if head_base < W * 0.45:                        # 왼쪽을 향한 화살이면 뒤집는다
        src = src.transpose(Image.FLIP_LEFT_RIGHT)
        arr = np.asarray(src).astype(np.float32)
        al = arr[..., 3] / 255.0
        hts = alpha_heights(al)
        head_base = int(np.argmax(hts))
        shaft_w_src = float(np.median(hts[: max(8, int(head_base * 0.6))]))

    # ---- 몸통 한 구간을 512 폭 타일로
    body_x0 = int(W * 0.06)
    body_x1 = int(head_base - max(4, W * 0.01))
    flat = flatten_length_gradient(src, body_x0, body_x1)
    body = flat.crop((body_x0, 0, body_x1, H))
    b_arr = np.asarray(body).astype(np.float32)
    b_al = b_arr[..., 3] / 255.0
    ys = np.where(b_al.max(1) > 0.4)[0]
    y0, y1 = int(ys.min()), int(ys.max()) + 1
    body = body.crop((0, y0, body.width, y1))
    # 두께를 SHAFT_W 로, 폭을 512 로 (가로로만 살짝 늘어난다 — 강철 결이라 티가 안 난다)
    body = body.resize((TILE, SHAFT_W), Image.LANCZOS)
    tile = Image.new("RGBA", (TILE, TILE), (0, 0, 0, 0))
    tile.alpha_composite(body, (0, (TILE - SHAFT_W) // 2))
    tile, seam_info = seam_offset(tile)

    # ---- 화살촉
    head = src.crop((max(0, head_base - 2), 0, W, H))
    h_arr = np.asarray(head).astype(np.float32)
    h_al = h_arr[..., 3] / 255.0
    hys = np.where(h_al.max(1) > 0.4)[0]
    head = head.crop((0, int(hys.min()), head.width, int(hys.max()) + 1))
    hw, hh = head.size
    base_h_src = float(hts[head_base])
    # 화살촉은 몸통보다 넓게 벌어진다(원본 비율 유지) — 밑변이 몸통 단면을 덮으므로
    # 접합부에 틈·돌출이 없다.  배율만 몸통 두께에 맞춰 고정한다.
    flare = max(1.0, base_h_src / max(shaft_w_src, 1.0))
    head_h_px = int(round(SHAFT_W * flare))
    scale = head_h_px / max(base_h_src, 1.0)
    new_w = max(8, int(round(hw * scale)))
    head = head.resize((new_w, head_h_px), Image.LANCZOS)
    if new_w > TILE - 40:
        head = head.crop((0, 0, TILE - 40, head_h_px))
        new_w = TILE - 40
    head_canvas = Image.new("RGBA", (TILE, TILE), (0, 0, 0, 0))
    hx = HEAD_X
    head_canvas.alpha_composite(head, (hx, (TILE - head_h_px) // 2))

    # ---- 명암 맞물림: 몸통 오른끝과 화살촉 밑변의 평균색 차이를 화살촉에 보정
    t_arr = np.asarray(tile).astype(np.float32)
    hc_arr = np.asarray(head_canvas).astype(np.float32)
    tm = t_arr[:, TILE - 6:, 3] > 200
    hm = hc_arr[:, hx:hx + 6, 3] > 200
    shaft_edge = t_arr[:, TILE - 6:, :3][tm].mean(0) if tm.any() else np.zeros(3)
    head_edge = hc_arr[:, hx:hx + 6, :3][hm].mean(0) if hm.any() else np.zeros(3)
    delta = shaft_edge - head_edge
    if np.abs(delta).max() > 2.0:
        delta = np.clip(delta, -14, 14)
        hc_arr[..., :3] = np.clip(hc_arr[..., :3] + delta, 0, 255)
        head_canvas = Image.fromarray(hc_arr.astype(np.uint8), "RGBA")

    # ---------------------------------------------------------------- QC
    qc = qc_tile(tile)
    qc.update(qc_head(head_canvas, hx, new_w, tile))
    qc["seam_fix"] = seam_info
    qc["shaft_w_src"] = round(shaft_w_src, 1)
    qc["head_len_px"] = new_w
    qc["head_base_px"] = int((np.asarray(head_canvas)[..., 3] > 200).sum(1).max())
    qc["tone_delta_before"] = [round(float(v), 2) for v in delta]

    tile = alpha_floor_clean(tile)
    head_canvas = alpha_floor_clean(head_canvas)
    if not check_only:
        tile.save(SPR / f"arrow_shaft_tile_{cfg['key']}_docu.png", optimize=True)
        head_canvas.save(SPR / f"arrow_head_{cfg['key']}_docu.png", optimize=True)

    entries = [tile_entry(cfg, qc, hx, new_w), head_entry(cfg, qc, hx, new_w)]
    return tile, head_canvas, qc, entries


def qc_tile(tile: Image.Image) -> dict:
    a = np.asarray(tile).astype(np.float32)
    H, W = a.shape[:2]
    rows = np.where(a[:, 0, 3] > 200)[0]                 # 왼끝에서 본 몸통 단면(행)
    thick = int(rows.size)
    d_rgb = float(np.abs(a[rows, -1, :3] - a[rows, 0, :3]).max()) if rows.size else -1
    d_a = float(np.abs(a[rows, -1, 3] - a[rows, 0, 3]).max()) if rows.size else -1
    # 접합 '흐름' — 이음매 양쪽 2px 의 평균 밝기 차(밴딩 감시)
    step = float(np.abs(a[rows, -3:-1, :3].mean((0, 1)) - a[rows, 0:2, :3].mean((0, 1))).max()) if rows.size else -1
    edge = (a[..., 3] > 30) & (a[..., 3] < 220)
    if edge.any():
        ec = a[..., :3][edge]
        pink = float(np.mean(np.minimum(ec[:, 0], ec[:, 2]) - ec[:, 1]))
        kn = np.clip((np.minimum(ec[:, 0], ec[:, 2]) - ec[:, 1]) / 255.0, 0, 1)
        halo = float(np.mean(kn > 0.25))
    else:
        pink = halo = 0.0
    return dict(tile_size=[W, H], shaft_rows=thick,
                seam_rgb_max=round(d_rgb, 4), seam_alpha_max=round(d_a, 4),
                seam_step=round(step, 2), edge_pink=round(pink, 2),
                halo_ratio=round(halo, 4),
                corner_alpha=round(float(a[:8, :8, 3].max()), 3),
                halo_ok=bool(round(halo, 4) == 0.0 and d_rgb == 0.0 and d_a == 0.0))


def qc_head(head: Image.Image, hx: int, hlen: int, tile: Image.Image) -> dict:
    """화살촉 QC — 밑변이 몸통 단면을 덮는지, 접합부에 틈·명암 단차가 없는지."""
    a = np.asarray(head).astype(np.float32)
    t = np.asarray(tile).astype(np.float32)
    shaft_rows = int((t[:, 0, 3] > 200).sum())
    col = a[:, hx:hx + 2, 3].max(1)
    base_rows = int((col > 60).sum())

    # 접합 테스트: 몸통 1타일 오른끝에 화살촉 밑변을 붙여 본다
    joint = Image.new("RGBA", (TILE + hlen, TILE), (0, 0, 0, 0))
    joint.alpha_composite(tile, (0, 0))
    joint.alpha_composite(head.crop((hx, 0, hx + hlen, TILE)), (TILE, 0))
    j = np.asarray(joint).astype(np.float32)
    mid = j[TILE // 2 - shaft_rows // 4: TILE // 2 + shaft_rows // 4]
    gap = int((mid[:, TILE - 2:TILE + 2, 3] < 40).sum())
    left = mid[:, TILE - 4:TILE - 1, :3].mean((0, 1))
    right = mid[:, TILE + 1:TILE + 4, :3].mean((0, 1))
    step = float(np.abs(left - right).max())

    edge = (a[..., 3] > 30) & (a[..., 3] < 220)
    halo = 0.0
    if edge.any():
        ec = a[..., :3][edge]
        kn = np.clip((np.minimum(ec[:, 0], ec[:, 2]) - ec[:, 1]) / 255.0, 0, 1)
        halo = float(np.mean(kn > 0.25))
    return dict(head_base_rows=base_rows, shaft_rows=shaft_rows,
                width_match=bool(base_rows >= shaft_rows),
                joint_gap_px=gap, joint_step=round(step, 2),
                head_halo=round(halo, 4), head_pivot=[hx, 256], head_len=hlen)


def tile_entry(cfg, qc, hx, hlen):
    return dict(
        id=f"arrow_shaft_tile_{cfg['key']}_docu", ko=f"{cfg['ko']} — 몸통 타일",
        era="any", category="arrow", style="docu",
        file=f"assets_docu/arrow_shaft_tile_{cfg['key']}_docu.png",
        canvas=[CANVAS, CANVAS], anchor=[GROUND_X, GROUND_Y],
        pivot=[0, 256], pivot_mode="left-center", align="center",
        tile_axis="x", tile_period_px=TILE, shaft_width_px=SHAFT_W,
        head_id=f"arrow_head_{cfg['key']}_docu",
        view="top-down 90°", view_deg=90,
        use=cfg["use"] + " — 몸통은 x축으로 반복해 길이를 늘린다",
        colour=cfg["hex"],
        source="AI-generated with the `images` command (flat #FF00FF key); "
               "tile cut, length-gradient removed and seam-offset in docu_arrow.py",
        license="AI-generated for this workspace — no third-party asset licence",
        qc=qc,
    )


def head_entry(cfg, qc, hx, hlen):
    return dict(
        id=f"arrow_head_{cfg['key']}_docu", ko=f"{cfg['ko']} — 화살촉",
        era="any", category="arrow", style="docu",
        file=f"assets_docu/arrow_head_{cfg['key']}_docu.png",
        canvas=[CANVAS, CANVAS], anchor=[GROUND_X, GROUND_Y],
        pivot=[hx, 256], pivot_mode="base-center", align="center",
        tile_axis="none", shaft_width_px=SHAFT_W, head_len_px=hlen,
        tile_id=f"arrow_shaft_tile_{cfg['key']}_docu",
        view="top-down 90°", view_deg=90,
        use=cfg["use"] + " — 밑변 중앙(pivot)을 몸통 오른끝에 붙인다",
        colour=cfg["hex"],
        source="AI-generated with the `images` command (flat #FF00FF key); "
               "base width matched to the tile and tone-matched in docu_arrow.py",
        license="AI-generated for this workspace — no third-party asset licence",
        qc=dict(base_rows=qc["head_base_rows"], shaft_rows=qc["shaft_rows"],
                width_match=qc["width_match"], halo_ratio=qc["head_halo"]),
    )


# ------------------------------------------------------------------- compose
def compose(key: str, repeats: int = 3) -> Image.Image:
    """타일을 repeats 번 이어 붙이고 화살촉을 붙인 가로 화살 한 장(512 높이)."""
    tile = Image.open(SPR / f"arrow_shaft_tile_{key}_docu.png").convert("RGBA")
    head = Image.open(SPR / f"arrow_head_{key}_docu.png").convert("RGBA")
    hx = HEAD_X
    hlen = int(_head_cols(head, hx))
    shaft_end = TILE * repeats
    out = Image.new("RGBA", (shaft_end + hlen, TILE), (0, 0, 0, 0))
    for i in range(repeats):
        out.alpha_composite(tile, (i * TILE, 0))
    out.alpha_composite(head.crop((hx, 0, hx + hlen, TILE)), (shaft_end, 0))
    return out


def _head_cols(head: Image.Image, hx: int) -> int:
    a = np.asarray(head)[..., 3]
    cols = np.where((a > 20).any(0))[0]
    return int(cols.max() - hx + 1) if cols.size else 0


def tile_test(key: str, reps: int) -> dict:
    """2·5·10배로 이어 붙인 접합부의 픽셀 오차와 길이 방향 밝기 균일도를 잰다."""
    im = compose(key, reps)
    a = np.asarray(im).astype(np.float32)
    H = a.shape[0]
    rows = slice(H // 2 - SHAFT_W // 4, H // 2 + SHAFT_W // 4)
    joins = []
    for j in range(1, reps):
        x = TILE * j
        d = float(np.abs(a[rows, x - 1, :3] - a[rows, x, :3]).max())
        da = float(np.abs(a[rows, x - 1, 3] - a[rows, x, 3]).max())
        joins.append(dict(at=x, rgb_max=round(d, 4), alpha_max=round(da, 4)))
    lum = a[rows, :TILE * reps, :3].mean((0, 2))
    return dict(reps=reps, px_len=int(im.width), joins=joins,
                join_max=max(j["rgb_max"] for j in joins),
                lum_std=round(float(lum.std()), 2),
                lum_range=round(float(lum.max() - lum.min()), 2))


def json_report(qcs):
    (HERE / "out_docu").mkdir(exist_ok=True)
    (HERE / "out_docu" / "docu_arrow_qc.json").write_text(
        json.dumps(qcs, ensure_ascii=False, indent=1), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--debug", action="store_true")
    ap.add_argument("--tiletest", action="store_true")
    a = ap.parse_args()

    entries, qcs = [], {}
    for cfg in COLOURS:
        tile, head, qc, ents = build_colour(cfg, a.check)
        entries += ents
        qcs[cfg["key"]] = qc
        ok = qc["halo_ok"] and qc["width_match"] and qc["joint_gap_px"] == 0
        print(f"  {'OK ' if ok else 'BAD'} {cfg['key']:4s} seamΔ rgb={qc['seam_rgb_max']:.3f} "
              f"alpha={qc['seam_alpha_max']:.3f} step={qc['seam_step']:.2f} "
              f"shaft={qc['shaft_rows']}px head_base={qc['head_base_rows']}px "
              f"head_len={qc['head_len_px']} joint(gap={qc['joint_gap_px']},Δ={qc['joint_step']}) "
              f"toneΔ={qc['tone_delta_before']} halo={qc['halo_ratio']}")
        if a.debug:
            print(json.dumps(qc, ensure_ascii=False, indent=1))

    if a.tiletest or a.check:
        tests = {}
        for cfg in COLOURS:
            tests[cfg["key"]] = [tile_test(cfg["key"], r) for r in (2, 5, 10)]
            for t in tests[cfg["key"]]:
                print(f"  tile {cfg['key']:4s} {t['reps']:2d}x len={t['px_len']:5d} "
                      f"join_max={t['join_max']:.3f} lum_std={t['lum_std']:.2f} "
                      f"range={t['lum_range']:.1f}")
        qcs["tile_tests"] = tests

    if a.check:
        json_report(qcs)
        return
    rep = merge_entries(entries)
    json_report({"qc": qcs, "manifest": rep})
    print(f"\nmanifest: {rep['total']} assets (+{len(rep['added'])})")


if __name__ == "__main__":
    main()
