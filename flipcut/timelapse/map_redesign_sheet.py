#!/usr/bin/env python3
"""개선 전/후 비교 시트 — `downloads/flipcut_hezekiah_v2_redesign_sheet.png`.

상단: 기존 55s 문제 컷 ↔ v2 순수 지도판 1:1 비교 4쌍
하단: v2 8컷 전체 흐름 + 자동 QC 게이트 실측 표

  python3 map_redesign_sheet.py            # downloads/ 두 MP4 에서 프레임을 뽑아 조립
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
DL = Path("/workspace/downloads")
FFMPEG = "/workspace/bin/ffmpeg"
CINZEL = "/workspace/flipcut-archive/ggt_template/assets/fonts/Cinzel-Bold.ttf"
KR = "/workspace/.local/share/fonts/NotoSansKR-Bold.ttf"

BG = (16, 15, 14)
PANEL = (26, 24, 22)
INK = (240, 232, 214)
GOLD = (255, 206, 110)
DIM = (168, 158, 140)
GREEN = (126, 200, 140)
RED = (232, 110, 92)

OLD = DL / "flipcut_hybrid_hezekiah_55s.mp4"
NEW = DL / "flipcut_map_hezekiah_55s.mp4"
QC = HERE / "out_hybrid_map" / "qc_report.json"
OUT = DL / "flipcut_hezekiah_v2_redesign_sheet.png"

PAIRS = [
    ("① 오프닝 0.5초 훅", 0.05, "0.0초 — 빈 지도에 작은 제목만", 0.10,
     "0.0초 첫 프레임 — 대결 숫자 배지 + 훅 질문 + 제목"),
    ("② 46성읍 진군 + 카운터", 10.0, "화살표 없음 · 숫자 이벤트 없음 · 정지 지도", 9.60,
     "진군 화살표 드로잉 + 함락 카운터 1→46 + 함락 X"),
    ("③ 컷인 → 라기스 지도 포위", 15.50, "성벽 컷인(bg_ancient_city_wall)으로 흐름 단절", 17.20,
     "같은 지도 위 포위 링 + 함락 X·불꽃·연기 (컷인 0)"),
    ("④ 밤→새벽 바다·빛 번짐", 45.00, "남색 필터로 바다/땅 경계 뭉개짐 · 노란 원형 번짐", 46.00,
     "대비 보존 밤 톤 + 해안 달빛 림 + 동→서 새벽 그라디언트"),
]
CUTS = [(3.0, "1 NORTH FALLS"), (9.6, "2 46 CITIES"), (17.2, "3 THE BREACH"),
        (24.0, "4 ONE CITY"), (30.4, "5 THE LETTER"), (37.5, "6 THAT NIGHT"),
        (44.0, "7 DAWN"), (51.0, "8 THE PRISM")]


def font(path, size):
    return ImageFont.truetype(path, size)


def frame_at(video: Path, t: float) -> Image.Image:
    tmp = HERE / f"_sheet_{video.stem}_{t:.2f}.png"
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-ss", f"{t:.2f}", "-i", str(video),
                    "-frames:v", "1", str(tmp)], check=True)
    im = Image.open(tmp).convert("RGB")
    tmp.unlink(missing_ok=True)
    return im


def text(d, xy, s, size, col=INK, path=None, anchor="la"):
    """한글이 섞인 줄은 자동으로 Noto Sans KR 로 — Cinzel 에는 한글 글리프가 없다."""
    if path is None:
        path = KR if any("\uac00" <= ch <= "\ud7a3" for ch in s) else CINZEL
    d.text(xy, s, font=font(path, size), fill=col, anchor=anchor)


def main():
    qc = json.loads(QC.read_text())
    gates = qc["gates"]["gates"]
    cell_w, cell_h = 500, 888          # 1:1 의 0.46 배
    margin, gap, label_w = 44, 26, 400
    width = margin * 2 + label_w + cell_w * 2 + gap
    title_h = 168
    row_h = cell_h + 74
    strip_w, strip_h = 168, 299
    strip_h_total = strip_h + 64
    table_h = len(gates) * 34 + 130
    height = title_h + row_h * len(PAIRS) + strip_h_total + 110 + table_h + margin

    sheet = Image.new("RGB", (width, height), BG)
    d = ImageDraw.Draw(sheet)

    # ---------------- 제목
    text(d, (margin, 40), "FLIPCUT · HEZEKIAH · 6 DEFECTS  >  PURE-MAP v2", 42, GOLD)
    text(d, (margin, 98),
         "왼쪽 = 기존 55s 하이브리드(컷인 3곳) · 오른쪽 = v2 100% 순수 지도판 (--map-only)", 24,
         DIM, KR)
    d.line([(margin, title_h - 18), (width - margin, title_h - 18)], fill=(70, 64, 54), width=2)

    # ---------------- 4쌍
    y = title_h
    for title, t_old, cap_old, t_new, cap_new in PAIRS:
        # 제목은 label 폭 안에서 두 줄로 감는다
        words, line, lines = title.split(), "", []
        for w in words:
            cand = (line + " " + w).strip()
            if d.textlength(cand, font=font(KR, 27)) > label_w - 28:
                lines.append(line)
                line = w
            else:
                line = cand
        lines.append(line)
        for k, ln in enumerate(lines[:2]):
            text(d, (margin, y + 6 + k * 32), ln, 27, INK)
        # 좌표 라벨
        x0 = margin + label_w
        for i, (video, t, cap, tag, col) in enumerate((
                (OLD, t_old, cap_old, "기존 55s", RED),
                (NEW, t_new, cap_new, "v2 순수 지도", GREEN))):
            x = x0 + i * (cell_w + gap)
            im = frame_at(video, t).resize((cell_w, cell_h), Image.LANCZOS)
            sheet.paste(im, (x, y + 54))
            d.rectangle([x, y + 54, x + cell_w - 1, y + 54 + cell_h - 1], outline=(58, 54, 46))
            text(d, (x + 4, y + 12), f"{tag}  {t:.2f}s", 26, col)
            # 캡션은 두 줄로 감는다
            words, line, lines = cap.split(), "", []
            for w in words:
                cand = (line + " " + w).strip()
                if d.textlength(cand, font=font(KR, 21)) > cell_w - 8:
                    lines.append(line)
                    line = w
                else:
                    line = cand
            lines.append(line)
            for k, ln in enumerate(lines[:2]):
                text(d, (x + 4, y + 54 + cell_h + 8 + k * 26), ln, 21, DIM, KR)
        y += row_h
        d.line([(margin, y - 26), (width - margin, y - 26)], fill=(48, 44, 38), width=1)

    # ---------------- v2 8컷 흐름
    text(d, (margin, y + 24), "v2 순수 지도판 8컷 전체 흐름 (컷인 0 · 자동 QC 통과본)", 30, INK)
    yy = y + 84
    for i, (t, name) in enumerate(CUTS):
        x = margin + i * (strip_w + 8)
        im = frame_at(NEW, t).resize((strip_w, strip_h), Image.LANCZOS)
        sheet.paste(im, (x, yy))
        d.rectangle([x, yy, x + strip_w - 1, yy + strip_h - 1], outline=(58, 54, 46))
        text(d, (x + 3, yy - 24), f"{t:.1f}s", 18, GOLD)
        text(d, (x + 3, yy + strip_h + 6), name[:22], 15, DIM, KR)
    y = yy + strip_h + 44

    # ---------------- QC 표
    text(d, (margin, y), "자동 QC 게이트 — 인코드된 MP4 를 다시 디코드해 실측", 30, INK)
    text(d, (width - margin, y + 4),
         f"{qc['gates']['passed']}/{qc['gates']['total']} PASS" if qc["gates"]["all_pass"]
         else f"{qc['gates']['passed']}/{qc['gates']['total']}", 30,
         GREEN if qc["gates"]["all_pass"] else RED, anchor="ra")
    y += 46
    x_val, x_tgt = margin + 400, margin + 800
    for i, g in enumerate(gates):
        cy = y + i * 34
        ok = g["pass_"]
        d.rectangle([margin, cy + 5, margin + 10, cy + 17], fill=GREEN if ok else RED)
        text(d, (margin + 20, cy), g["gate"], 20, INK, KR)
        text(d, (x_val, cy), str(g["value"])[:52], 19, GREEN if ok else RED, KR)
        text(d, (x_tgt, cy), f"/ {g['target']}"[:46], 17, DIM, KR)
    y = y + len(gates) * 34 + 14
    text(d, (margin, y), "· 정지(동일) 프레임 0 = 연속 디코드 프레임 완전 중복 0 (등속 카메라 크리프 + "
                         "필름 그레인) · 최장 정체 구간 = 2% 미만 변화가 이어지는 최대 길이", 17, DIM, KR)
    text(d, (margin, y + 26), "· 자막 = 64px(최소 59px) 1줄 + 40px 국문, 3~5 단어 구문이 낭독 쉼에서 교체 · "
                              "알약 배경 위 잉크 대비 실측", 17, DIM, KR)
    text(d, (margin, y + 52), "· 유닛 = 기본 높이 196px(h=1.0) · 배경 luma 에 따라 먹 그림자/금빛 림 자동 · "
                              "라벨·자막 교차 0", 17, DIM, KR)

    sheet.save(OUT)
    print(f"{OUT}  {sheet.width}x{sheet.height}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
