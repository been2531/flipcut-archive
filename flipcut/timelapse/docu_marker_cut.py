#!/usr/bin/env python3
"""FlipCut · docu markers (3D pins, dot) + true-scale cut-outs (4).

    assets_docu/marker_pin_red_docu.png      512 RGBA, top-down tack, contact shadow
    assets_docu/marker_pin_white_docu.png
    assets_docu/marker_dot_docu.png
    assets_docu/cutout_burj_khalifa_docu.png   front silhouette, 828 m
    assets_docu/cutout_eiffel_tower_docu.png   330 m
    assets_docu/cutout_statue_liberty_docu.png 93 m (pedestal included)
    assets_docu/cutout_football_pitch_docu.png 105 m span (FIFA)

    python3 docu_marker_cut.py [--check]

핀의 시점
---------
90° 정수리에서 보면 핀은 그냥 원판이다.  지도 위 3D 핀이 되려면 머리 원판의
윗면 + 짧은 원뿔 몸통 + 바닥 그림자가 함께 보여야 하므로, 핀만 60° 부감(지평선
없음)으로 뽑았다.  `view_deg: 60` 으로 manifest 에 남긴다.  점 마커는 90° 그대로.

컷아웃의 실루엣 정리
--------------------
AI 실루엣은 계단 픽셀(저해상 계단)이 남아 있다.  알파 마스크에서 외곽선을 뽑아
Douglas-Peucker 로 단순화한 뒤 4× 슈퍼샘플로 다시 채우면, 계단이 사선으로
정리되고 세트백 같은 실제 건축 꺾임은 그대로 남는다.  채움은 무채색 다큐 톤
(위에서 살짝 밝아지는 미세 그라데이션 + 필름 그레인).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "assets_civ"))

from normalize import matte, clean_resize          # noqa: E402
from docu_assets import defringe                   # noqa: E402
from docu_bank import merge_entries                # noqa: E402
from scipy import ndimage                          # noqa: E402

SPR = HERE / "assets_docu"
RAW = SPR / "raw"
CANVAS, GROUND_Y, GROUND_X = 512, 488, 256

SKY = "AI-generated with the `images` command (flat #FF00FF key, matted by assets_civ/normalize.matte)"
LIC = "AI-generated for this workspace — no third-party asset licence"

FIELD_M = 105.0          # 기준 길이 = FIFA 표준 축구장 길이

PINS = [
    dict(id="marker_pin_red_docu", ko="빨강 3D 지도 핀", src="marker_pin_red_docu.png",
         fit=300, colour="무광 빨강", use="주 표적·핵심 거점 표시"),
    dict(id="marker_pin_white_docu", ko="흰색 3D 지도 핀", src="marker_pin_white_docu.png",
         fit=300, colour="무광 흰색", use="보조 거점·중립 표시"),
]
DOTS = [
    dict(id="marker_dot_docu", ko="작은 점 마커", src="marker_dot_docu.png",
         fit=104, colour="무광 암적색", use="소규모 지점·다수 점 표시"),
]
CUTS = [
    dict(id="cutout_burj_khalifa_docu", ko="부르즈 할리파", src="cutout_burj_khalifa_docu.png",
         fit=470, real_height_m=828.0, real_length_m=None, aspect=None,
         note="2026년 기준 세계 최고층 828 m (첨탑 포함)"),
    dict(id="cutout_eiffel_tower_docu", ko="에펠탑", src="cutout_eiffel_tower_docu.png",
         fit=470, real_height_m=330.0, real_length_m=None, aspect=None,
         note="안테나 포함 330 m"),
    dict(id="cutout_statue_liberty_docu", ko="자유의 여신상", src="cutout_statue_liberty_docu.png",
         fit=470, real_height_m=93.0, real_length_m=None, aspect=None,
         note="받침대 포함 공식 높이 93 m (조상 46 m + 받침대 47 m)"),
    dict(id="cutout_football_pitch_docu", ko="축구장(스타디움 입면)", src="cutout_football_pitch_docu.png",
         fit=452, real_height_m=28.0, real_length_m=105.0, aspect=105.0 / 28.0,
         note="FIFA 표준 경기장 길이 105 m × 폭 68 m, 관중석·조명탑 포함 입면 높이 약 28 m"),
]


# --------------------------------------------------------------------- pins
def alpha_floor_clean(im: Image.Image, a_max=0.10, k_min=0.04) -> Image.Image:
    """보이지 않는 저알파 픽셀에 남은 마젠타를 지운다 (알파 ≤10% & 키 성분 ≥4%)."""
    arr = np.asarray(im).astype(np.float32)
    al = arr[..., 3] / 255.0
    kn = np.clip((np.minimum(arr[..., 0], arr[..., 2]) - arr[..., 1]) / 255.0, 0, 1)
    bad = (al < a_max) & (kn > k_min)
    if bad.any():
        arr[..., 3][bad] = 0.0
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")


def contact_shadow(w: int, h: int, dx: int, dy: int, scale=1.0, alpha=0.42) -> Image.Image:
    """핀 발밑 접지 그림자 — 타원, 오른쪽 아래로 살짝 밀림, 소프트 블러."""
    sw = int(w * 0.62 * scale)
    sh = int(max(10, h * 0.16 * scale))
    pad = int(max(sw, sh) * 0.75)
    im = Image.new("L", (sw + 2 * pad, sh + 2 * pad), 0)
    d = ImageDraw.Draw(im)
    d.ellipse([pad, pad, pad + sw, pad + sh], fill=255)
    im = im.filter(ImageFilter.GaussianBlur(max(2.0, sh * 0.28)))
    out = Image.new("RGBA", im.size, (18, 17, 15, 0))
    out.putalpha(im.point(lambda v: int(v * alpha)))
    return out


def build_marker(cfg: dict, kind="pin"):
    src = Image.open(RAW / cfg["src"]).convert("RGB")
    rgba, _ = matte(src)
    rgba = defringe(rgba)
    bb = rgba.getchannel("A").point(lambda v: 255 if v > 28 else 0).getbbox()
    sprite = rgba.crop(bb)

    fit = cfg["fit"]
    s = fit / max(sprite.size)
    w = max(1, int(round(sprite.width * s)))
    h = max(1, int(round(sprite.height * s)))
    sprite = clean_resize(sprite, (w, h))

    canvas = Image.new("RGBA", (CANVAS, CANVAS), (0, 0, 0, 0))
    x0 = int(round(GROUND_X - w / 2))
    y0 = GROUND_Y - h
    if kind == "pin":
        sh = contact_shadow(w, h, dx=int(w * 0.10), dy=int(h * 0.02), scale=1.0)
        canvas.alpha_composite(sh, (x0 + int(w * 0.06), GROUND_Y - sh.height + int(h * 0.02)))
    else:
        sh = contact_shadow(w, h, dx=0, dy=0, scale=1.35, alpha=0.30)
        canvas.alpha_composite(sh, (x0 + w // 2 - sh.width // 2, GROUND_Y - sh.height // 2 + 2))
    canvas.alpha_composite(sprite, (x0, y0))
    canvas = alpha_floor_clean(canvas)

    qc = sprite_qc(canvas)
    entry = dict(
        id=cfg["id"], ko=cfg["ko"], era="any", category="marker", style="docu",
        file=f"assets_docu/{cfg['id']}.png",
        canvas=[CANVAS, CANVAS], bbox=[x0, y0, x0 + w, y0 + h], size=[w, h],
        anchor=[GROUND_X, GROUND_Y], foot=[GROUND_X, GROUND_Y],
        figure_h=h, base=0, fit=fit,
        view="top-down 60° (map-tack tilt, horizon-free)" if kind == "pin" else "top-down 90°",
        view_deg=60 if kind == "pin" else 90,
        colour=cfg["colour"], use=cfg["use"],
        shadow="procedural contact ellipse (docu_marker_cut.contact_shadow)",
        source=SKY, license=LIC, qc=qc,
    )
    return canvas, entry


# ----------------------------------------------------------------- cut-outs
def silhouette_mask(rgba: Image.Image, eps=1.4):
    """계단 픽셀을 정리한 실루엣 알파(0~1 float)를 4× 슈퍼샘플로 다시 그린다."""
    a = np.asarray(rgba)[..., 3]
    m = (a > 128).astype(np.uint8)
    cnts, hier = cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    if hier is None:
        return m.astype(np.float32)
    hier = hier[0]
    H, W = m.shape
    S = 4
    canvas = np.zeros((H * S, W * S), np.uint8)
    for i, c in enumerate(cnts):
        peri = cv2.arcLength(c, True)
        if peri < 24:
            continue
        ap = cv2.approxPolyDP(c, eps, True) * S
        if hier[i][3] == -1:                       # 외곽
            cv2.fillPoly(canvas, [ap], 255)
    for i, c in enumerate(cnts):                   # 구멍(에펠탑 아치 등)
        if hier[i][3] == -1:
            continue
        peri = cv2.arcLength(c, True)
        if peri < 24:
            continue
        ap = cv2.approxPolyDP(c, eps, True) * S
        cv2.fillPoly(canvas, [ap], 0)
    soft = Image.fromarray(canvas).resize((W, H), Image.LANCZOS)
    return np.asarray(soft).astype(np.float32) / 255.0


def fill_silhouette(alpha: np.ndarray, seed=7) -> np.ndarray:
    """무채색 다큐 톤 채움 — 위에서 아주 살짝 밝고, 필름 그레인이 앉는다."""
    H, W = alpha.shape
    yy = np.linspace(0, 1, H)[:, None]
    base = np.array([74, 74, 70], np.float32)                 # 차분한 회갈색
    top = np.array([96, 96, 91], np.float32)
    grad = (base[None, None, :] * (1 - yy[..., None]) + top[None, None, :] * yy[..., None])
    grad = np.repeat(grad, W, axis=1)
    rng = np.random.default_rng(seed)
    grain = rng.normal(0, 2.4, (H, W, 1)).astype(np.float32)
    rgb = np.clip(grad + grain, 0, 255)
    # 가장자리 살짝 어둡게(면 처리 느낌)
    inner = cv2.erode((alpha > 0.5).astype(np.uint8), np.ones((5, 5)), iterations=1)
    edge = (alpha > 0.5) & (inner < 0.5)
    rgb[edge] *= 0.86
    return rgb


def build_cutout(cfg: dict):
    src = Image.open(RAW / cfg["src"]).convert("RGB")
    rgba, _ = matte(src)
    bb = rgba.getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox()
    rgba = rgba.crop(bb)
    alpha = silhouette_mask(rgba)
    ys, xs = np.nonzero(alpha > 0.5)
    rgba = rgba.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
    alpha = alpha[ys.min():ys.max() + 1, xs.min():xs.max() + 1]

    h0, w0 = alpha.shape
    fit = cfg["fit"]
    if cfg.get("aspect"):                       # 길이:높이 를 실제 값에 고정
        w = fit
        h = int(round(fit / cfg["aspect"]))
    else:
        s = fit / max(w0, h0)
        w, h = int(round(w0 * s)), int(round(h0 * s))

    a_img = Image.fromarray((alpha * 255).astype(np.uint8), "L").resize((w, h), Image.LANCZOS)
    rgb = fill_silhouette(alpha, seed=abs(hash(cfg["id"])) % 9999)
    rgb_img = Image.fromarray(rgb.astype(np.uint8)).resize((w, h), Image.LANCZOS)
    sprite = Image.merge("RGBA", (*rgb_img.split(), a_img))

    canvas = Image.new("RGBA", (CANVAS, CANVAS), (0, 0, 0, 0))
    x0 = int(round(GROUND_X - w / 2))
    y0 = GROUND_Y - h
    canvas.alpha_composite(sprite, (max(0, x0), y0))
    canvas = alpha_floor_clean(canvas)

    real_h = cfg.get("real_height_m")
    real_l = cfg.get("real_length_m")
    compare = real_l if cfg.get("aspect") else real_h
    qc = sprite_qc(canvas)
    qc["aspect_drawn"] = round(w / h, 4)
    qc["aspect_real"] = round(real_l / real_h, 4) if real_l and real_h else None
    entry = dict(
        id=cfg["id"], ko=cfg["ko"], era="any", category="cutout", style="docu",
        file=f"assets_docu/{cfg['id']}.png",
        canvas=[CANVAS, CANVAS], bbox=[max(0, x0), y0, max(0, x0) + w, y0 + h], size=[w, h],
        anchor=[GROUND_X, GROUND_Y], foot=[GROUND_X, GROUND_Y], figure_h=h, base=0,
        fit=fit, view="front silhouette (orthographic front elevation)", view_deg=None,
        real_height_m=real_h, real_length_m=real_l,
        ratio_vs_field=round(compare / FIELD_M, 4),
        ratio_vs_burj=round(compare / 828.0, 4),
        compare_axis="length" if cfg.get("aspect") else "height",
        compare_size_m=compare, scale_group="size_compare",
        px_per_m=round((w if cfg.get("aspect") else h) / compare, 4),
        note=cfg["note"], use="크기 비교 컷 — px_per_m 으로 공통 배율에 놓는다",
        silhouette="AI silhouette, contour-simplified + 4× supersample re-fill (docu_marker_cut)",
        source=SKY + "; outline cleaned in docu_marker_cut.py",
        license=LIC, qc=qc,
    )
    return canvas, entry


# ----------------------------------------------------------------------- QC
def sprite_qc(canv: Image.Image) -> dict:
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
    corner = float(al[:8, :8].max())
    band = ((al > 0.05) & (al < 0.985)) | ndimage.binary_dilation(
        (al > 0.05) & (al < 0.985), np.ones((3, 3)))
    kn_all = np.clip((np.minimum(arr[..., 0], arr[..., 2]) - arr[..., 1]) / 255.0, 0, 3)
    edge_key = float(kn_all[band].mean()) if band.any() else 0.0
    return dict(size=[CANVAS, CANVAS], cover=round(float((al > 0.5).mean()), 4),
                edge_key=round(edge_key, 4),
                soft_ratio=round(float(((al > 0.02) & (al < 0.98)).mean()), 4),
                edge_pink=round(pink, 2), halo_ratio=round(halo, 4),
                edge_bright=round(bright, 1), corner_alpha=round(corner, 3),
                halo_ok=bool(round(halo, 4) == 0.0 and corner == 0.0 and edge_key < 0.02))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    entries, bad = [], []
    for cfg in PINS + DOTS:
        canv, e = build_marker(cfg, "pin" if cfg in PINS else "dot")
        if not a.check:
            canv.save(SPR / f"{cfg['id']}.png", optimize=True)
        entries.append(e)
        print(f"  {'OK ' if e['qc']['halo_ok'] else 'BAD'} {cfg['id']:28s} {e['size']} "
              f"halo={e['qc']['halo_ratio']:.4f}")
        if not e["qc"]["halo_ok"]:
            bad.append(cfg["id"])
    for cfg in CUTS:
        canv, e = build_cutout(cfg)
        if not a.check:
            canv.save(SPR / f"{cfg['id']}.png", optimize=True)
        entries.append(e)
        print(f"  {'OK ' if e['qc']['halo_ok'] else 'BAD'} {cfg['id']:28s} {e['size']} "
              f"ratio_field={e['ratio_vs_field']:.3f} halo={e['qc']['halo_ratio']:.4f}")
        if not e["qc"]["halo_ok"]:
            bad.append(cfg["id"])

    if a.check:
        print(f"\nchecked {len(entries)} | failures {bad}")
        return
    rep = merge_entries(entries)
    (HERE / "out_docu").mkdir(exist_ok=True)
    (HERE / "out_docu" / "docu_marker_cut_qc.json").write_text(
        json.dumps({"entries": [e["id"] for e in entries], "manifest": rep},
                   ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\nmanifest: {rep['total']} assets (+{len(rep['added'])})")
    if bad:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
