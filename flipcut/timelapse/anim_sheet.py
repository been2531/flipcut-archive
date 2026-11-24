#!/usr/bin/env python3
"""Step 4: the review sheet and the 2-second strip, decoded from the delivered mp4.

    python3 anim_sheet.py

Writes /workspace/downloads/flipcut_timelapse_proto_sheet.png (21 frames: three
per era and three per transition) and ..._strip.png (one frame every 2 s, the
whole 29.4 s in one row). Both read the *delivered* file, not the renderer's
memory, so what is reviewed is what ships.
"""
from __future__ import annotations

import json
from pathlib import Path

import av
from PIL import Image, ImageDraw, ImageFont

VIDEO = "/workspace/downloads/flipcut_timelapse_proto.mp4"
OUT_SHEET = "/workspace/downloads/flipcut_timelapse_proto_sheet.png"
OUT_STRIP = "/workspace/downloads/flipcut_timelapse_proto_strip.png"
FONTS = Path("/workspace/flipcut-archive/ggt_template/assets/fonts")
KR = "/workspace/.local/share/fonts/NotoSansKR.ttf"
FPS = 30

SHEET_T = [
    (1.20, "1795 · 회색 영토"),
    (3.40, "연도·킥커 3D 베벨"),
    (5.40, "카메라 고정 · 델타 0"),
    (6.90, "1795→1918 시작"),
    (7.70, "1856 · 영토 교체 중"),
    (8.50, "1918 근접 · 감속"),
    (9.80, "1918 · 독립 복귀"),
    (11.80, "지명 halo+입체 그림자"),
    (13.80, "자막 y 고정"),
    (14.90, "1918→1939 시작"),
    (15.70, "1939 파선 등장"),
    (16.50, "독일/소련 2색 완성"),
    (17.70, "1939 · 침공·분할"),
    (19.50, "9월 28일 조약선"),
    (21.20, "자막 48% / 52%"),
    (22.20, "1939→1945 시작"),
    (22.95, "국경 서진 중"),
    (23.70, "1945 영토 안착"),
    (25.00, "1945 · 새 국경"),
    (26.90, "1939 파선 + 신 지명"),
    (28.70, "엔드 프레임"),
]
STRIP_STEP = 2.0


def grab(path, times):
    want = {int(round(t * FPS)): t for t in times}
    out = {}
    c = av.open(str(path))
    try:
        for i, frame in enumerate(c.decode(video=0)):
            if i in want:
                out[want[i]] = frame.to_image().convert("RGB")
                if len(out) == len(want):
                    break
    finally:
        c.close()
    return out


def fonts():
    return (ImageFont.truetype(KR, 44), ImageFont.truetype(KR, 22),
            ImageFont.truetype(KR, 19), ImageFont.truetype(str(FONTS / "Montserrat-SemiBold.ttf"), 17))


def sheet():
    tw, th, gap, pad = 300, 533, 10, 14
    cols = 7
    rows = (len(SHEET_T) + cols - 1) // cols
    head = 168
    w = pad * 2 + cols * tw + (cols - 1) * gap
    h = head + rows * (th + 34) + pad
    img = Image.new("RGB", (w, h), (17, 15, 13))
    d = ImageDraw.Draw(img)
    f_t, f_s, f_n, f_tag = fonts()
    d.text((pad, 40), "FlipCut — 고정 카메라 · 폴란드 영토 타임랩스 (1795→1945) 29.4초", font=f_t,
           fill=(247, 242, 231))
    d.text((pad, 100), "카메라 1대 고정(메르카토르 13.0–29.0°E) · 지도 판 픽셀 델타 0 · 1080×1920 · 30fps · 882프레임 · "
                       "−14.5 LUFS · 나레이션 Supertonic M1", font=f_s, fill=(168, 156, 138))
    d.text((pad, 130), "BORDERS: CShapes 2.0 (1921·1939·1945) · historical-basemaps (1800) · NATURAL EARTH 10M · "
                       "28 Sep 1939 treaty map", font=f_s, fill=(124, 114, 99))
    got = grab(VIDEO, [t for t, _ in SHEET_T])
    for i, (t, note) in enumerate(SHEET_T):
        cx = pad + (i % cols) * (tw + gap)
        cy = head + (i // cols) * (th + 34)
        im = got.get(t)
        if im is not None:
            img.paste(im.resize((tw, th), Image.LANCZOS), (cx, cy))
        d.text((cx, cy + th + 4), f"t={t:05.2f}s", font=f_tag, fill=(198, 158, 96))
        d.text((cx + 78, cy + th + 3), note, font=f_n, fill=(176, 164, 146))
    img.save(OUT_SHEET)
    print(OUT_SHEET, img.size, round(Path(OUT_SHEET).stat().st_size / 1e6, 2), "MB")
    return OUT_SHEET


def strip():
    tw, th, gap, pad = 238, 423, 6, 12
    times = [round(i * STRIP_STEP, 2) for i in range(int(29.4 / STRIP_STEP) + 1)]
    head = 118
    w = pad * 2 + len(times) * tw + (len(times) - 1) * gap
    h = head + th + 40 + pad
    img = Image.new("RGB", (w, h), (17, 15, 13))
    d = ImageDraw.Draw(img)
    f_t, f_s, f_n, f_tag = fonts()
    d.text((pad, 26), "FlipCut 고정 영토 타임랩스 — 2초 간격 스트립 (0 → 28 s)", font=f_t, fill=(247, 242, 231))
    d.text((pad, 84), "delivered mp4에서 직접 디코드 · 1080×1920 · 30fps · 29.40s · 자막 y 고정 · 연도 카운트 1795→1918→1939→1945",
           font=f_s, fill=(162, 150, 132))
    got = grab(VIDEO, times)
    for i, t in enumerate(times):
        cx = pad + i * (tw + gap)
        cy = head
        im = got.get(t)
        if im is not None:
            img.paste(im.resize((tw, th), Image.LANCZOS), (cx, cy))
        d.text((cx + 2, cy + th + 8), f"{t:04.1f}s", font=f_tag, fill=(198, 158, 96))
    img.save(OUT_STRIP)
    print(OUT_STRIP, img.size, round(Path(OUT_STRIP).stat().st_size / 1e6, 2), "MB")
    return OUT_STRIP


if __name__ == "__main__":
    sheet()
    strip()
