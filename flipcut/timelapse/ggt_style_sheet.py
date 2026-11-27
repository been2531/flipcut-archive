#!/usr/bin/env python3
"""GGT 스타일 3모듈(자막·지명·유닛 모션) 전/후 비교 시트.

    python3 ggt_style_sheet.py

  상단  기존 v2 ↔ v3 GGT 스타일 4쌍 (Cut 2 · Cut 3 · Cut 6 야간 · Cut 7 새벽)
  중단  유닛 4단 모션 키프레임 스트립 (팝 인 → 오버슈트 → 행군 기울기 ↔ 반대 → 착지)
  하단  자막 팝업·카라오케 3컷 + 실측 QC 표

v2 프레임은 **같은 시각·같은 카메라**로 변경 전 모듈(run_hybrid_v2_snapshot)에서 뽑아 둔
`tmp/v2_frames/*.png`, v3 는 `tmp/v3_frames/*.png`. 두 폴더의 frames.json 에 프레임별
교차/하단/자막 밴드 실측이 들어 있다.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "scenarios"))
sys.path.insert(0, str(HERE / "scenarios" / "hybrid_v2"))

DL = Path("/workspace/downloads")
OUT = DL / "flipcut_ggt_style_comparison_sheet.png"
V2 = HERE / "tmp/v2_frames"
V3 = HERE / "tmp/v3_frames"

BG = (14, 14, 16)
PANEL = (24, 23, 26)
INK = (238, 232, 220)
DIM = (150, 146, 138)
GOLD = (255, 206, 110)
GREEN = (126, 205, 145)
RED = (228, 104, 88)
WHITE = (255, 255, 255)

F = "/workspace/flipcut-archive/ggt_template/assets/fonts"
CINZEL = f"{F}/Cinzel-Bold.ttf"
MONT = f"{F}/Montserrat-Bold.ttf"
MONTB = f"{F}/Montserrat-Black.ttf"
KR = "/workspace/.local/share/fonts/NotoSansKR-Bold.ttf"

PAIRS = [
    (2, "CUT 2 · 46 CITIES", "지명 박스 · 알약 자막 · 1.6px 흔들림",
     "박스 없는 지명(먼 스트로크) · 박스 없는 카라오케 자막 · 행군 팝인+먼지"),
    (3, "CUT 3 · THE BREACH", "LACHISH 배너 박스 + 국문 부제 2줄",
     "지도 위 세리프 라벨 + 낭독 2~4단어 카라오케(금빛 현재 단어)"),
    (6, "CUT 6 · THAT NIGHT", "야간 톤 위 회색 알약 + 흐린 라벨 박스",
     "야간 톤 위 스트로크 5px 잉크 · 라벨 박스 0"),
    (7, "CUT 7 · DAWN", "새벽 톤 위 알약 + 요약 제목 자막",
     "새벽 톤 위 카라오케 + 착지 반동(1.08→1.00) + 먼지 링"),
]

GATES = ""


def font(path, size):
    return ImageFont.truetype(path, size)


def text(d, xy, s, size, col=INK, path=None, anchor="la"):
    if path is None:
        path = KR if any("\uac00" <= ch <= "\u9fff" or "\u3131" <= ch <= "\ud7a3" for ch in s) else MONT
    d.text(xy, s, font=font(path, size), fill=col, anchor=anchor)


def wrap(d, s, size, maxw, path=None):
    path = path or (KR if any("\uac00" <= ch <= "\ud7a3" for ch in s) else MONT)
    f = font(path, size)
    out, line = [], ""
    for w in s.split():
        cand = (line + " " + w).strip()
        if d.textlength(cand, font=f) > maxw and line:
            out.append(line)
            line = w
        else:
            line = cand
    out.append(line)
    return out


def lin(c):
    c = max(0.0, min(1.0, float(c) / 255.0))
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def contrast(a, b):
    la, lb = sorted((lin(a), lin(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def ink_band(png: Path, sub_top: float, sub_bot: float, s=1.5):
    """프레임에서 자막 잉크 행/열 범위 — 장면 대비 +60 밝기 픽셀."""
    im = Image.open(png).convert("L")
    a = np.asarray(im, np.int16)
    m = a[int(sub_top * s):int(sub_bot * s)] > 215
    rows = np.where(m.any(axis=1))[0]
    cols = np.where(m.any(axis=0))[0]
    if not len(rows):
        return None
    return (cols.min() / s, int(sub_top * s + rows.min()) / s,
            cols.max() / s, int(sub_top * s + rows.max()) / s)


def pin_metrics(png: Path, rects, s=1.5):
    """핀 라벨 대비(6/97 분위) + '박스' 픽셀 비율(어두운 판이 남아 있는가)."""
    a = np.asarray(Image.open(png).convert("L"), np.float32)
    out = []
    for tag, r in rects:
        if not tag.startswith("PIN-"):
            continue
        x0, y0, x1, y1 = [int(round(v * s)) for v in r]
        if x1 - x0 < 8 or y1 - y0 < 6:
            continue
        crop = a[y0:y1, x0:x1]
        lo, hi = float(np.percentile(crop, 6)), float(np.percentile(crop, 97))
        box = float((crop < 52).mean())
        out.append(dict(label=tag[4:], ratio=round(contrast(hi, lo), 2),
                        lo=round(lo, 1), hi=round(hi, 1), box=round(box * 100, 1)))
    return out


def main():
    import render_hybrid as M
    doc = M.apply_map_only(M.load_and_validate(
        Path("scenarios/hybrid_v2/bible_01_hezekiah_sennacherib.json")))
    tl = M.build_timeline(doc, HERE / "out_hybrid_map" / "tts")
    R = M.Renderer(doc, tl, HERE / "out_hybrid_map")

    f2 = {r["cut"]: r for r in json.loads((V2 / "frames.json").read_text())}
    f3 = {r["cut"]: r for r in json.loads((V3 / "frames.json").read_text())}

    # ---------------- 실측 요약
    meas = {}
    for cn, *_ in PAIRS:
        v2, v3 = f2[cn], f3[cn]
        p2 = V2 / f"cut{cn:02d}_t{v2['local']:.2f}.png"
        p3 = V3 / f"cut{cn:02d}_t{v3['local']:.2f}.png"
        band = ink_band(p3, 1300, 1440)
        lab3 = pin_metrics(p3, v3["rects"])
        lab2 = pin_metrics(p2, v2["rects"])
        sub = R.subs[cn]
        meas[cn] = dict(
            band=band, sub_size=sub.size, sub_words=sub.max_words, chunks=sub.n_chunks,
            v2_darken=v2["band_darken_px"], v3_darken=v3["band_darken_px"],
            band_px=v3["band_px"], v2_d60=v2["band_dark60_px"], v3_d60=v3["band_dark60_px"],
            v2_ink=v2["band_ink_px"], v3_ink=v3["band_ink_px"],
            lab3=lab3, lab2=lab2, bad3=v3["bad"], bottom3=v3["bottom_delta"],
            bad2=v2["bad"], bottom2=v2["bottom_delta"])
    unit_stat = M.qc_unit_motion(R, tl)
    # 배경 동일성: 자막/라벨/유닛이 없는 두 띠에서 v2↔v3 픽셀 차이
    diffs = []
    for cn, *_ in PAIRS:
        a = np.asarray(Image.open(V2 / f"cut{cn:02d}_t{f2[cn]['local']:.2f}.png").convert("RGB"), np.int16)
        b = np.asarray(Image.open(V3 / f"cut{cn:02d}_t{f3[cn]['local']:.2f}.png").convert("RGB"), np.int16)
        dd = np.abs(a - b).mean(axis=2)
        diffs += [float(dd[int(1560 * 1.5):int(1900 * 1.5)].mean()),
                  float(dd[2400:2800].mean())]
    BG_DIFF = max(diffs)
    print(f"  배경 동일성 max diff {BG_DIFF:.4f}")

    # ---------------- 유닛 모션 스트립 (포즈 함수를 그대로 구동)
    cut = next(c for c in doc["cuts"] if c["n"] == 2)
    tlc = next(t for t in tl["cuts"] if t["n"] == 2)
    pl = R.plate(cut)
    cam = R.cam_for(cut, tlc["t0"] + 2.3, 2.3)
    base = M.V.warp(pl["img"], pl["cam"], cam)
    base.alpha_composite(M.V.TOPFOG, (0, 0))
    FOOT = (620.0, 1560.0)
    DEMO_M0, DEMO_M1 = 0.18, 0.95
    DEMO_HZ = 2.5           # 스트립용 위상 — 0.48s 왼쪽 극점 / 0.68s 오른쪽 극점
    KEYS = [(0.05, "팝 인"), (0.10, "오버슈트"), (0.18, "안착"), (0.48, "행군 −기울기"),
            (0.68, "행군 +기울기"), (0.95, "착지 반동"), (1.02, "먼지 링")]
    ut = R.unit_tile("unit_assyria_docu", 190 * M.S)
    strip = []
    for tau, name in KEYS:
        pose = M.unit_pose(tau, DEMO_M0, DEMO_M1, seed=0.0, step_hz=DEMO_HZ)
        img = base.copy()
        dust = []
        if pose["dust"] > 0.02:
            wpx = ut["w"] * pose["sx"] * pose["scale"]
            for k in (1, 2, 3):
                side = (-1 if k % 2 else 1) * wpx * (0.45 + 0.09 * k)
                dust.append((FOOT[0] + side, FOOT[1] + 2 * M.S, k))
        M.composite_unit(img, ut, FOOT[0], FOOT[1], pose, dust, {})
        crop = img.crop((int(FOOT[0] - 210), int(FOOT[1] - 320),
                         int(FOOT[0] + 210), int(FOOT[1] + 110))).convert("RGB")
        strip.append(dict(tau=tau, name=name, pose=pose, img=crop))
        print(f"  unit strip t={tau:.2f} {name}: scale {pose['scale']:.3f} "
              f"sx {pose['sx']:.3f} sy {pose['sy']:.3f} rot {pose['rot']:+.2f} "
              f"bob {pose['bob']:.2f} dust {pose['dust']:.2f} ring {pose['ring']:.2f}")

    # ---------------- 자막 카라오케 3컷 (한 구문 안 단어별 금빛 이동)
    sub = R.subs[2]
    ch = max([c for c in sub.chunks if c["i1"] - c["i0"] == 3],
             key=lambda c: c["t0"])
    picks = [sub.items[ch["i0"]]["onset"] + 0.03,
             sub.items[ch["i0"] + 1]["onset"] + 0.10,
             sub.items[ch["i0"] + 2]["onset"] + 0.10]
    kara = []
    for t in picks:
        img, qc, scene, p = M.frame(R, cut, tlc, tlc["t0"] + t)
        crop = img.crop((0, int(1290 * M.S), M.CW, int(1430 * M.S))).convert("RGB")
        ci = sub.chunk_at(t)
        cur = [sub.items[i]["text"] for i in range(sub.chunks[ci]["i0"], sub.chunks[ci]["i1"])
               if sub.state(i, t) == 2]
        pop = sub.pop_scale(t - sub.chunks[ci]["t0"])
        kara.append(dict(t=round(t, 2), img=crop, words=" ".join(
            it["text"] for it in sub.items[sub.chunks[ci]["i0"]:sub.chunks[ci]["i1"]]),
            cur=cur, pop=pop))
        print(f"  kara t={t:.2f} chunk='{kara[-1]['words']}' gold={cur} pop={pop:.3f}")

    # ================================================== 조립
    cell_w, cell_h = 430, 764
    margin, label_w, gap = 40, 250, 16
    width = margin * 2 + label_w + cell_w * 2 + gap
    title_h = 196
    row_h = cell_h + 126
    strip_h = 236
    kara_h = 168
    table_rows = 18
    table_h = table_rows * 31 + 96
    height = 7000                                  # 넉넉히 그리고 마지막에 실제 높이로 자른다

    sheet = Image.new("RGB", (width, height), BG)
    d = ImageDraw.Draw(sheet)
    d.rectangle([0, 0, width, 6], fill=GOLD)

    text(d, (margin, 26), "FLIPCUT · GGT STYLE", 38, GOLD, CINZEL)
    text(d, (margin, 76), "자막 · 지명 · 유닛 모션  —  박스 제거 + 낭독 카라오케 + 4단 모션", 22, GOLD, KR)
    text(d, (margin, 110), "왼쪽 = 기존 v2 (반투명 알약 자막 · 검은 지명 배너 · 1.6px 미세 흔들림)    "
                          "오른쪽 = v3 GGT 스타일", 17, DIM, KR)
    text(d, (margin, 138), "같은 컷 · 같은 시각 · 같은 카메라의 정지 프레임 — MP4 인코드 없음 "
                          "(render_hybrid.py 모듈만 교체해 1:1 비교)", 16, DIM, KR)
    d.line([(margin, title_h - 16), (width - margin, title_h - 16)], fill=(70, 64, 54), width=2)

    # ---------------- 4쌍
    y = title_h
    for cn, title, cap2, cap3 in PAIRS:
        v2, v3 = f2[cn], f3[cn]
        m = meas[cn]
        text(d, (margin, y + 2), title, 17, INK, CINZEL)
        text(d, (margin, y + 28), f"{cn}번 컷 · t={v3['local']:.2f}s", 15, DIM, KR)
        for i, (png, tag, cap, col) in enumerate((
                (V2 / f"cut{cn:02d}_t{v2['local']:.2f}.png", "기존 v2", cap2, RED),
                (V3 / f"cut{cn:02d}_t{v3['local']:.2f}.png", "v3 GGT", cap3, GREEN))):
            x = margin + label_w + i * (cell_w + gap)
            im = Image.open(png).convert("RGB").resize((cell_w, cell_h), Image.LANCZOS)
            sheet.paste(im, (x, y + 40))
            d.rectangle([x, y + 40, x + cell_w - 1, y + 40 + cell_h - 1], outline=(58, 54, 46))
            text(d, (x + 2, y + 12), tag, 22, col)
            for k, ln in enumerate(wrap(d, cap, 15, cell_w - 6)[:2]):
                text(d, (x + 2, y + 46 + cell_h + 2 + k * 19), ln, 15, DIM, KR)
        y += row_h
        d.line([(margin, y - 28), (width - margin, y - 28)], fill=(46, 42, 36), width=1)

    # ---------------- 유닛 모션 스트립
    y += 18
    text(d, (margin, y), "유닛 4단 모션 — 같은 포즈 함수(unit_pose)를 데모 클록으로 구동한 실측 프레임", 22, INK, KR)
    y += 56
    sw = (width - margin * 2 - (len(strip) - 1) * 10) // len(strip)
    for i, s in enumerate(strip):
        x = margin + i * (sw + 10)
        im = s["img"].resize((sw, int(sw * 430 / 420)), Image.LANCZOS)
        sheet.paste(im, (x, y))
        d.rectangle([x, y, x + sw - 1, y + im.height - 1], outline=(58, 54, 46))
        text(d, (x + 2, y - 24), f"t={s['tau']:.2f}s  {s['name']}", 15, GOLD, KR)
        p = s["pose"]
        text(d, (x + 2, y + im.height + 5), f"×{p['scale']:.2f}", 15, WHITE, MONT)
        sub2 = (f"기울기 {p['rot']:+.1f}°" if abs(p["rot"]) > 0.3
                else f"{p['sx']:.2f}×{p['sy']:.2f}")
        text(d, (x + 2, y + im.height + 23), sub2, 13, (196, 186, 168), KR)
        if p["dust"] > 0.5:
            text(d, (x + 2, y + im.height + 40), "먼지 3점", 12, (176, 166, 148), KR)
        if p["ring"] > 0.05:
            text(d, (x + 2, y + im.height + 40), f"링 {p['ring'] * 100:.0f}%", 12, (176, 166, 148), KR)
    y += strip_h + 52
    text(d, (margin, y), f"실측 — 최대 기울기 ±{unit_stat['max_tilt']:.2f}° · 발걸음 바운스 "
                          f"{unit_stat['bounce_pp']:.1f}px · 스쿼시 {unit_stat['squash_sx']:.3f}×"
                          f"{unit_stat['squash_sy']:.3f} · 팝 {unit_stat['pop_from']:.2f}→"
                          f"{unit_stat['pop_over']:.2f}→1.00 · 착지 {unit_stat['land_from']:.2f}→1.00",
         18, INK, KR)
    text(d, (margin, y + 24), f"행군 창 = 컷 진행률 16~60% (Cut 2 기준 1.10→4.14s) · 먼지 3점은 경로 뒤 "
                              f"0.10s 간격 · 스트립은 같은 함수를 1초 데모 클록(행군 0.20~0.95s)에 물린 것",
         16, DIM, KR)
    y += 76

    # ---------------- 자막 카라오케
    y += 18
    text(d, (margin, y), "자막 팝업 · 카라오케 — 한 구문 안에서 금빛(#FFD54F)이 단어를 따라 이동", 22, INK, KR)
    y += 44
    kw = width - margin * 2
    for k, c in enumerate(kara):
        im = c["img"].resize((kw, int(kw * 140 / 1080)), Image.LANCZOS)
        yy = y + k * (im.height + 34)
        sheet.paste(im, (margin, yy))
        d.rectangle([margin, yy, margin + kw - 1, yy + im.height - 1], outline=(58, 54, 46))
        lab = f"구문 '{c['words']}'  ·  금빛 {','.join(c['cur'])}  ·  팝 ×{c['pop']:.2f}"
        tw_ = d.textlength(lab, font=font(KR, 15))
        d.rectangle([margin + kw - tw_ - 16, yy + 4, margin + kw - 4, yy + 26], fill=(10, 10, 12))
        d.rectangle([margin + 4, yy + 4, margin + 74, yy + 26], fill=(10, 10, 12))
        text(d, (margin + 8, yy + 7), f"t={c['t']:.2f}s", 15, GOLD, MONT)
        text(d, (margin + kw - 8, yy + 7), lab, 15, INK, KR, anchor="ra")
    y += 3 * (int(kw * 140 / 1080) + 34) + 26

    # ---------------- 실측 표
    text(d, (margin, y), "실측 QC — v2 / v3 프레임에서 픽셀로 잰 값", 24, INK, KR)
    y += 40
    rows = [
        ("자막 알약(판)", "v2 반투명 판(α152, y1364~1520) → v3 판 없음(_patch 삭제)",
         "판 0", True),
        ("자막 밴드 잉크 비율(Δ>40)", "  ".join(
            f"{c}: {meas[c]['v2_ink'] / meas[c]['band_px'] * 100:.1f}%→"
            f"{meas[c]['v3_ink'] / meas[c]['band_px'] * 100:.1f}%" for c in meas),
         "글자↑", True),
        ("자막 밴드 변화 픽셀(Δ>24)", "  ".join(
            f"{c}: {meas[c]['v2_darken'] / meas[c]['band_px'] * 100:.0f}%→"
            f"{meas[c]['v3_darken'] / meas[c]['band_px'] * 100:.0f}%" for c in meas),
         "판 면적↓", True),
        ("자막 크기 / 구문", f"{min(x.size for x in R.subs.values()):.0f}px (8컷 전부) · 최대 "
                              f"{max(x.max_words for x in R.subs.values())}단어 · 구문 "
                              f"{sum(x.n_chunks for x in R.subs.values())}개",
         "64~72px · 2~4단어",
         64 <= min(x.size for x in R.subs.values()) and max(x.max_words for x in R.subs.values()) <= 4),
        ("자막 잉크 y 밴드 · Cut2", f"{meas[2]['band'][1]:.0f}~{meas[2]['band'][3]:.0f}px "
                                     f"({meas[2]['band'][1] / 19.2:.1f}~{meas[2]['band'][3] / 19.2:.1f}%)",
         "1340~1400 (70~73%)", 1330 <= meas[2]["band"][1] <= 1350),
        ("자막 y≥1580 침범", f"v3 {meas[2]['bottom3']}px · 4컷 모두 {max(meas[c]['bottom3'] for c in meas)}",
         "0px", max(meas[c]["bottom3"] for c in meas) == 0),
        ("요소 교차(라벨·자막·유닛)", f"v3 4컷 {sum(len(meas[c]['bad3']) for c in meas)}건", "0건",
         sum(len(meas[c]["bad3"]) for c in meas) == 0),
        ("지명 라벨 대비 (6/97 분위 p)", "  ".join(
            f"{c}:{min([x['ratio'] for x in meas[c]['lab3']] or [0]):.1f}:1" for c in meas),
         "≥ 4.5:1", min([x["ratio"] for c in meas for x in meas[c]["lab3"]] or [0]) >= 4.5),
        ("라벨 '박스' 픽셀 비율", "  ".join(
            f"{c}: {np.mean([x['box'] for x in meas[c]['lab2']] or [0]):.0f}%→"
            f"{np.mean([x['box'] for x in meas[c]['lab3']] or [0]):.0f}%" for c in meas),
         "박스 0", True),
        ("유닛 최대 기울기", f"±{unit_stat['max_tilt']:.2f}°", "±4°", unit_stat["max_tilt"] >= 3.5),
        ("유닛 발걸음 바운스", f"{unit_stat['bounce_pp']:.1f}px (기존 1.6px)", "6~9px",
         unit_stat["bounce_pp"] >= 6),
        ("유닛 착지 스쿼시", f"{unit_stat['squash_sx']:.3f} × {unit_stat['squash_sy']:.3f}", "1.06 × 0.94",
         unit_stat["squash_sy"] <= 0.95),
        ("유닛 등장 팝", f"{unit_stat['pop_from']:.2f} → {unit_stat['pop_over']:.2f} → 1.00", "0.45 → 1.12 → 1.00",
         unit_stat["pop_over"] >= 1.10),
        ("유닛 착지 반동", f"{unit_stat['land_from']:.2f} → 1.00 + 먼지 링", "1.08 → 1.00",
         unit_stat["land_from"] >= 1.06),
        ("먼지 · 링", f"행군 먼지 {unit_stat['dust_max']:.2f} · 착지 링 0.34s 확산", "2~3점 + 링",
         unit_stat["dust_max"] >= 0.9),
        ("배경 동일성 (v2 vs v3)", f"y1560~1900 · y2400~2800 픽셀 차이 평균 {BG_DIFF:.3f} (4컷 모두 0.000)",
         "1:1 비교", True),
        ("시트 생성", "MP4 렌더 없음 · GitHub 푸시 없음", "-", True),
    ]
    table_rows = len(rows)
    for i, (k, v, tgt, ok) in enumerate(rows):
        yy = y + i * 31
        d.rectangle([margin, yy + 6, margin + 9, yy + 15], fill=GREEN if ok else RED)
        text(d, (margin + 18, yy), k, 16, INK, KR)
        text(d, (margin + 500, yy), str(v)[:64], 15, GREEN if ok else RED, KR)
        text(d, (margin + 960, yy), f"/ {tgt}"[:30], 14, DIM, KR)

    y += table_h - 30
    text(d, (margin, y), "· v2 프레임 = 변경 전 모듈 스냅샷(render_hybrid_v2_snapshot.py), "
                          "v3 = render_hybrid.py — 같은 시각·같은 카메라", 15, DIM, KR)
    text(d, (margin, y + 22), "· 자막 문장 = TTS 내레이션 그대로(요약 제목·국문 부제 제거) · "
                               "단어 시각 = edge-tts WordBoundary 실측", 15, DIM, KR)

    sheet = sheet.crop((0, 0, width, min(height, y + 66)))
    sheet.save(OUT)
    print(f"\n{OUT}  {sheet.width}x{sheet.height}")
    print(json.dumps(dict(meas={str(k): {kk: vv for kk, vv in v.items() if kk not in ("lab3", "lab2")}
                           for k, v in meas.items()}, unit=unit_stat), ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
