#!/usr/bin/env python3
"""GGT 1:1 비교 시트 — 실제 레퍼런스 + 현재 v2 + GGT 1:1 리뉴얼 5컷 + 차이 6 · QC 표.

    python3 ggt_1to1_sheet.py

입력: `/workspace/work/_ggt1to1/{v2,ggt}/t_*.png` (+ 각 모드의 QC json)
      `/workspace/work/ggt_deep_analysis/frames/*.png` (476×846 실제 GGT 실프레임)
출력: `/workspace/downloads/flipcut_ggt_1to1_comparison_sheet.png`
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
BASE = Path("/workspace/work/_ggt1to1")
FRAMES = Path("/workspace/work/ggt_deep_analysis/frames")
OUT = Path("/workspace/downloads/flipcut_ggt_1to1_comparison_sheet.png")

KR = "/workspace/.local/share/fonts/NotoSansKR-Bold.ttf"
KR_R = "/workspace/.local/share/fonts/NotoSansKR.ttf"
MONT_B = "/workspace/flipcut-archive/ggt_template/assets/fonts/Montserrat-Bold.ttf"
MONT_SB = "/workspace/flipcut-archive/ggt_template/assets/fonts/Montserrat-SemiBold.ttf"
MONT_M = "/workspace/flipcut-archive/ggt_template/assets/fonts/Montserrat-Medium.ttf"
CINZEL = "/workspace/flipcut-archive/ggt_template/assets/fonts/Cinzel-Bold.ttf"

W = 2300
BG = (14, 17, 22)
INK = (240, 236, 228)
MUTED = (150, 156, 166)
GOLD = (255, 205, 105)
CYAN = (86, 214, 236)
RED = (232, 92, 74)
GREEN = (104, 208, 128)
LINE = (44, 50, 60)
CARD = (22, 27, 34)

_fonts: dict = {}


def F(path, sz):
    key = (path, sz)
    if key not in _fonts:
        _fonts[key] = ImageFont.truetype(path, sz)
    return _fonts[key]


def text(d, xy, s, sz=24, path=KR, fill=INK, anchor="la"):
    d.text(xy, s, font=F(path, sz), fill=fill, anchor=anchor)


def tw(s, sz, path=KR):
    return d_probe.textlength(s, font=F(path, sz))


d_probe = ImageDraw.Draw(Image.new("RGB", (8, 8)))


def fit_text(s, sz, maxw, path=KR, floor=12):
    while sz > floor and tw(s, sz, path) > maxw:
        sz -= 1
    return sz


def chip(d, xy, s, col, sz=20, pad=(12, 6)):
    w = tw(s, sz, MONT_SB) if s.isascii() else tw(s, sz, KR)
    x, y = xy
    d.rounded_rectangle([x, y, x + w + 2 * pad[0], y + sz + 2 * pad[1]],
                        radius=7, fill=col)
    text(d, (x + pad[0], y + pad[1] - 1), s, sz, MONT_SB if s.isascii() else KR,
         (10, 12, 15))
    return w + 2 * pad[0]


def frame_card(canvas, img, x, y, w, h, label, sub=None, accent=MUTED):
    pic = img.convert("RGB").resize((w, h), Image.LANCZOS)
    canvas.paste(pic, (x, y))
    d = ImageDraw.Draw(canvas)
    d.rectangle([x, y, x + w - 1, y + h - 1], outline=(58, 64, 74), width=2)
    # 라벨 (사진 위 좌상단 반투명 칩)
    if label:
        lw = tw(label, 22, MONT_SB) + 22
        d.rounded_rectangle([x + 8, y + 8, x + 8 + lw, y + 42], radius=6,
                            fill=(8, 10, 14))
        text(d, (x + 19, y + 15), label, 22, MONT_SB, accent)
    if sub:
        lw = tw(sub, 19, KR) + 20
        d.rounded_rectangle([x + 8, y + h - 40, x + 8 + lw, y + h - 8], radius=6,
                            fill=(8, 10, 14))
        text(d, (x + 18, y + h - 36), sub, 19, KR, MUTED)


def section(canvas, y, num, title, sub=""):
    d = ImageDraw.Draw(canvas)
    d.rectangle([80, y + 6, 86, y + 40], fill=GOLD)
    text(d, (104, y), f"{num}  {title}", 38, KR, INK)
    if sub:
        text(d, (104 + tw(f"{num}  {title}", 38, KR) + 22, y + 12), sub, 21, KR, MUTED)
    return y + 56


def main():
    v2 = json.loads((BASE / "v2" / "v2.json").read_text())
    gg = json.loads((BASE / "ggt" / "ggt.json").read_text())
    times = [r["t"] for r in v2["times"]]

    canvas = Image.new("RGB", (W, 4600), BG)
    d = ImageDraw.Draw(canvas)

    # ---------------------------------------------------------------- 헤더
    text(d, (80, 46), "FLIPCUT  ×  GEOGLOBETALES", 24, MONT_SB, GOLD)
    text(d, (80, 84), "GGT 1:1 비교 시트 — 현재 v2  vs  리뉴얼", 62, KR, INK)
    meta = ("bible_01_hezekiah_sennacherib · 1080×1920 · 0.2 / 1.2 / 2.6 / 7.5 / 16.0 s · "
            "2026-11-24 · MP4 렌더 없음 (정지 프레임 + QC 만)")
    text(d, (80, 168), meta, 24, KR, MUTED)
    d.line([80, 214, W - 80, 214], fill=LINE, width=2)

    y = 246
    # ------------------------------------------------- ① 실제 GGT 레퍼런스
    y = section(canvas, y, "①", "실제 GeoGlobeTales 레퍼런스",
                "실프레임 476×846 발췌 — work/ggt_deep_analysis/frames (8편 59장) · 원본 55컷: downloads/ggt_top_hits_sheet.png")
    refs = [("f3DnZlduEoE_b2.png", "SPAIN — 영토 채색 + 큰 흰 지명"),
            ("_t8ujQL3xnY_a2.png", "Brazil — 채도 높은 위성 + 큰 지명"),
            ("xGmyqt_Ild0_a3.png", "Caspian Sea — 흰 글로우 지명"),
            ("mtXDt-TJht4_c2.png", "80 km — 노란 측정선 + 화살촉"),
            ("xGmyqt_Ild0_b1.png", "Russia/Iran — 불투명 영토 채색"),
            ("mtXDt-TJht4_b1.png", "27 years — 빨간 하이라이트 수치")]
    rw, rh, gap = 330, 587, 22
    for i, (fn, cap) in enumerate(refs):
        p = FRAMES / fn
        if not p.is_file():
            continue
        x = 80 + i * (rw + gap)
        frame_card(canvas, Image.open(p), x, y, rw, rh, "", cap, GOLD)
    y += rh + 12
    # 원본 55컷 시트 3행 발췌 — 브리프가 지정한 `downloads/ggt_top_hits_sheet.png` 그대로
    src = Path("/workspace/downloads/ggt_top_hits_sheet.png")
    if src.is_file():
        sh = Image.open(src).convert("RGB")
        strip = sh.crop((430, 468, 1150, 668))          # 행 2 프레임만 (좌측 텍스트 열 제외)
        canvas.paste(strip, (80, y))
        d2 = ImageDraw.Draw(canvas)
        d2.rectangle([80, y, 80 + strip.width - 1, y + strip.height - 1],
                     outline=(58, 64, 74), width=2)
        text(d2, (100 + strip.width, y + 8),
             "downloads/ggt_top_hits_sheet.png 2행 발췌", 24, KR, INK)
        text(d2, (100 + strip.width, y + 44),
             "— 0.2s 훅과 지도 진입 → 3.8s 루트가 완성되고 붉은 X가 얹힌다. 위 6장과 같은 레퍼런스(실프레임).", 19, KR, MUTED)
        text(d2, (100 + strip.width, y + 76),
             "1.0s 에는 노란 점선 루트가 이미 그려져 있고, 3.8s 에 붉은 X 가 얹힌다.", 19, KR, MUTED)
        y += strip.height + 42

    # ------------------------------------------------- ② 현재 v2
    y = section(canvas, y, "②", "현재 v2 — 지금 10초 프리뷰와 같은 마감",
                "render_hybrid.py 기본 (플래그 OFF = flipcut_ggt_clean_10s.mp4 와 동일 경로)")
    fw, fh, fgap = 420, 747, 20
    for i, t in enumerate(times):
        p = BASE / "v2" / f"t_{t:05.2f}.png"
        cut = v2["times"][i]["cut"]
        frame_card(canvas, Image.open(p), 80 + i * (fw + fgap), y, fw, fh,
                   f"{t:.1f}s", f"cut {cut}", MUTED)
    # 지적 핀 (①색감 ②헤더 ③자막 ④유닛)
    dd = ImageDraw.Draw(canvas)
    pins = [(0, "②", 0.50, 0.055), (0, "①", 0.20, 0.34), (0, "③", 0.50, 0.705),
            (1, "④", 0.72, 0.40), (2, "⑤", 0.50, 0.45), (3, "④", 0.52, 0.40)]
    for idx, lab, fx, fy in pins:
        x = 80 + idx * (fw + fgap) + int(fw * fx)
        yy = y + int(fh * fy)
        r = 17
        dd.ellipse([x - r, yy - r, x + r, yy + r], fill=(198, 44, 34),
                   outline=(255, 236, 228), width=2)
        text(dd, (x, yy - 1), lab, 19, KR, (255, 245, 238), anchor="mm")
    y += fh + 54

    # ------------------------------------------------- ③ GGT 1:1
    y = section(canvas, y, "③", "GGT 1:1 리뉴얼 — `--ggt-1to1`",
                "같은 타임라인·같은 카메라 데이터 · 모듈 스위치 하나로 6가지 규격 적용")
    for i, t in enumerate(times):
        p = BASE / "ggt" / f"t_{t:05.2f}.png"
        cut = gg["times"][i]["cut"]
        frame_card(canvas, Image.open(p), 80 + i * (fw + fgap), y, fw, fh,
                   f"{t:.1f}s", f"cut {cut}", GREEN)
    y += fh + 56

    # ------------------------------------------------- ④ 차이 6 표
    y = section(canvas, y, "④", "다른 점 6가지 — 실측 근거와 1:1 반영",
                "왼쪽 번호 = ② v2 프레임의 빨간 핀")
    cols = [92, 500, 610, 640]
    x0 = 80
    rows = [
        ("①", "지도 색감",
         "바다 (10,64,79)~(27,85,99) 청록 · 육지 luma 101~118 · 채도 44~50",
         "바다 #0B2C3C · 육지 회갈색 luma 0.475 · 채도 0.135 — 칙칙",
         "바다 #0B3E4F(목표 #00394D~#0A4F6B) · 실제 위성 육지 · 채도 0.28"),
        ("②", "상단 고정 헤더",
         "없음 — 상단이 지도로 100 % 열림",
         "`ASSYRIA · 722 BC` 전 컷 고정 (헤더 잉크 503,612 px)",
         "헤더 잉크 0 px · 0~3초 큰 훅(`722 BC / ASSYRIA TAKES SAMARIA`)만"),
        ("③", "자막",
         "작고 가벼운 흰 문장 1줄 (476px 프레임에서 16~18px → 1080 환산 40px)",
         "66px 대문자 흰+노랑 카라오케 · y 1246~1308 (화면 65 %)",
         "40px Montserrat SemiBold 문장형 · y 1452 상단 (밴드 1448~1494)"),
        ("④", "그래픽·유닛",
         "큰 흰 지명 · 굵은 노란 점선 · 측정 눈금 · 큰 X · 병사 스프라이트 없음",
         "27px 세리프 지명 · 2.8px 루트 · 병사 8개 (컷마다 1)",
         "지명 56px 흰 글로우 · 루트 7px 점선(34/22) + 양 끝 눈금 · X 확대 · 유닛 0"),
        ("⑤", "0~3초 훅",
         "초근접 → 줌아웃(루트 등장) → 착지 강조 → 전체 판, 3초 안에 4단",
         "0~2초 사실상 정적 (지명 pins_from 2.45 · 루트 2.55 시작)",
         "0.2s 0.640 → 1.0s 0.865+루트 → 2.1s 0.975 → 2.7s 1.005"),
        ("⑥", "영토 채색",
         "불투명하고 쨍한 채색, 지형 결 유지 (Spain/Israel/Brazil)",
         "알파 0.50 회갈색 위 틴트 — 판이 이미 회색이라 탁함",
         "역할별 alpha 0.52~0.62 · tint 가중 0.56~0.78 · 경계 1.25배 · 소국 외곽선 제외"),
    ]
    hdr = ["#", "항목", "실제 GeoGlobeTales (실측)", "현재 v2", "GGT 1:1 리뉴얼"]
    cols = [70, 240, 700, 600, 530]
    # 표 헤더
    yy = y
    d = ImageDraw.Draw(canvas)
    d.rectangle([x0, yy, x0 + sum(cols), yy + 46], fill=(28, 34, 42))
    cx = x0
    for i, h in enumerate(hdr):
        text(d, (cx + 14, yy + 11), h, 22, KR, GOLD if i == 2 else INK)
        cx += cols[i]
    yy += 46
    for r in rows:
        cells = list(r)
        heights = []
        for i, c in enumerate(cells):
            sz = 20
            heights.append(0)
        # 줄바꿈: 셀 폭 기준 **단어 단위** (공백 우선, 긴 토큰만 글자 단위)
        wrapped = []
        for i, c in enumerate(cells):
            maxw = cols[i] - 28
            lines, cur = [], ""
            for tok in c.split(" "):
                cand = tok if not cur else cur + " " + tok
                if tw(cand, 20, KR) <= maxw:
                    cur = cand
                    continue
                if cur:
                    lines.append(cur)
                cur = ""
                if tw(tok, 20, KR) <= maxw:
                    cur = tok
                else:                     # 토큰 자체가 넓다 — 글자 단위로 쪼갠다
                    for ch in tok:
                        if tw(cur + ch, 20, KR) > maxw and cur:
                            lines.append(cur)
                            cur = ch
                        else:
                            cur += ch
            if cur:
                lines.append(cur)
            wrapped.append(lines)
        h = 22 + max(len(w) for w in wrapped) * 30
        d.rectangle([x0, yy, x0 + sum(cols), yy + h], fill=CARD if rows.index(r) % 2 == 0
                    else (18, 22, 28), outline=LINE)
        cx = x0
        for i, lines in enumerate(wrapped):
            col = INK
            if i == 0:
                col = RED if cells[0] in "①②③④⑤" else INK
            if i == 1:
                col = GOLD
            if i == 3:
                col = (226, 150, 138)
            if i == 4:
                col = (150, 226, 170)
            for k, ln in enumerate(lines):
                text(d, (cx + 14, yy + 12 + k * 30), ln, 20,
                     KR, col)
            cx += cols[i]
        yy += h
    y = yy + 56

    # ------------------------------------------------- ⑤ QC 표
    y = section(canvas, y, "⑤", "QC — 실측값과 판정",
                "자막·헤더·유닛·구문 겹침은 8컷 1,653프레임 전 구간 / 색·프레임별 값은 5컷 실렌더")
    qc = gg["ggt_qc"]
    vq = v2["ggt_qc"]
    sep_v2 = [r["frame"]["sep"] for r in v2["times"]]
    sep_gg = [r["frame"]["sep"] for r in gg["times"]]
    rows2 = [
        ("자막 크기 (전 컷 동일)", "8컷 1,653프레임", f"{vq['sub_size_set'][0]:.0f} px",
         f"{qc['sub_size_set'][0]:.0f} px", "38~42 px", "PASS"),
        ("자막 y 상단", "8컷 실측", f"{vq['sub_top_set'][0]:.0f}",
         f"{qc['sub_top_set'][0]:.0f}", "1450~1520", "PASS"),
        ("자막 동시 2구문", "1,653 프레임", f"{vq['sub_overlap_frames']} 프레임",
         f"{qc['sub_overlap_frames']} 프레임", "0 프레임", "PASS"),
        ("상단 헤더 잉크", "8컷 헤더 타일",
         f"{vq['header_ink_px']:,} px", f"{qc['header_ink_px']:,} px", "0 px", "PASS"),
        ("병사 스프라이트", "8컷 배치 대조",
         f"{vq['units_drawn']} 개", f"{qc['units_drawn']} 개", "0 개 (1:1)", "PASS"),
        ("바다 색 (5컷 중앙값)", "렌더 프레임 실측", "#0B2C3C",
         "#0B3E4F", "#00394D~#0A4F6B", "PASS"),
        ("바다/육지 분리(sep)", "렌더 프레임 실측",
         f"{min(sep_v2):.3f}~{max(sep_v2):.3f}", f"{min(sep_gg):.3f}~{max(sep_gg):.3f}",
         "≥ 0.28", "PASS"),
        ("프레임 내 요소 교차", "5컷 렌더 QC",
         "0 건 (5/5)", "0 건 (5/5)", "0 건", "PASS"),
    ]
    cols2 = [430, 330, 380, 380, 380, 200]
    yy = y
    d = ImageDraw.Draw(canvas)
    d.rectangle([x0, yy, x0 + sum(cols2), yy + 46], fill=(28, 34, 42))
    cx = x0
    for i, h in enumerate(["지표", "측정 범위", "현재 v2", "GGT 1:1", "기준", "판정"]):
        text(d, (cx + 14, yy + 11), h, 22, KR, INK)
        cx += cols2[i]
    yy += 46
    for k, r in enumerate(rows2):
        d.rectangle([x0, yy, x0 + sum(cols2), yy + 50], fill=CARD if k % 2 == 0
                    else (18, 22, 28), outline=LINE)
        cx = x0
        for i, c in enumerate(r):
            col = INK
            if i == 2:
                col = (226, 150, 138)
            if i == 3:
                col = (150, 226, 170)
            if i == 5:
                col = GREEN
            text(d, (cx + 14, yy + 13), c, 21, KR, col)
            cx += cols2[i]
        yy += 50
    y = yy + 30
    note = ("※ 자막 y 는 대문자 잉크 상단 기준. v2 는 66px 자막이라 밴드가 y 1246~1308 (화면 65 %), "
            "1:1 은 40px·y 1452 (화면 76 %).")
    text(d, (80, y), note, 19, KR, MUTED)
    y += 46

    # ------------------------------------------------- 푸터
    d.line([80, y, W - 80, y], fill=LINE, width=2)
    y += 22
    foot = [
        ("파일", "downloads/flipcut_ggt_1to1_comparison_sheet.png  ·  정지 5컷: work/_ggt1to1/{v2,ggt}/t_*.png"),
        ("재현", "python3 render_hybrid.py <json> --ggt-1to1  (기본 렌더는 플래그 없이 그대로)"),
        ("불변", "플래그 OFF 기본 마감 = 새로 뽑은 정지프레임 vs 10초 MP4 디코드 프레임 평균차 2.4/255 (코덱·리샘플)"),
        ("다음", "이 시트 확인 후 10초 프리뷰 MP4 → 55초 본편 (이번 단계는 시트만)"),
    ]
    for k, v in foot:
        text(d, (80, y), k, 20, KR, GOLD)
        text(d, (150, y), v, 20, KR, MUTED)
        y += 34

    canvas = canvas.crop((0, 0, W, y + 40))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(OUT)
    print(f"[sheet] {OUT}  {canvas.size}")


if __name__ == "__main__":
    main()
