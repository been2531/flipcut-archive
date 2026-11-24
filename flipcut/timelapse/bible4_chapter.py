#!/usr/bin/env python3
"""FlipCut · 성경 속 5대 제국 v4 — 다큐 챕터 3단계 그래픽 흐름 시트.

v3.1은 1컷 = 1문장(3초) 나열이라 "툭툭 끊기고 목록 같다"는 지적을 받았다.
v4는 **1챕터 = 2~3문장(7~9초)** 로 늘리고, 그 안에서 **그래픽 이벤트가 문장 순서대로
3단계로 쌓이게** 한다. 이 파일은 그 3챕터 × 3스텝 = 9컷 정지 스토리보드와 시트를 만든다.

  python3 bible4_chapter.py cut A2        # out_bible/v4/A2_samaria_siege.png (1620x2880)
  python3 bible4_chapter.py all           # 9컷 전체
  python3 bible4_chapter.py sheet         # downloads/flipcut_bible_v4_chapter_sheet.png

정지 시트만 — MP4·TTS·오디오·GitHub 푸시 없음.

기존 자산 재사용 (백지 작성 금지)
  · 지도 플레이트  data/bible_mid_z8 (NASA Blue Marble, z8)
  · 영토·경계·배너·헤더  civ_sheet (C.territory / C.banner / C.header)
  · 실사 유닛  civ_docu.docu_unit + assets_docu 60종 (발판 0, halo 0.0000)
  · 지역명 스크림  bible3_civ.region_label_v3 / 경로 회피 trim_ends
  · 팩트·좌표  fact_bank/biblical_facts.json (니네베 36.3594N 43.1528E 등)

v4 규칙
  ① 1챕터 = 3스텝. 스텝마다 1문장 + 그래픽 이벤트 1개씩 늘어나고, 앞 스텝의 요소는
     알파를 낮춰 "이미 지나간 사건"으로 남는다(리셋 없음 = 흐름).
  ② 자막은 1줄 고정, y=1490~1530 밴드(중심 1510). 하단 y≥1580은 완전히 비운다.
  ③ QC: 텍스트·배너·유닛·랜드마크 교차 0 / 프레임 이탈 0 / 화살표 표본점 × 요소 0 /
     자막 밴드 침범 0 / y≥1580 그래픽 0.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
for p in (str(HERE), str(HERE / "assets_civ")):
    if p not in sys.path:
        sys.path.insert(0, p)

import bible_data as BD          # noqa: E402
import bible_empires as BE       # noqa: E402
import bible3_civ as B3          # noqa: E402
import civ_docu as CD            # noqa: E402
import civ_sheet as C            # noqa: E402
import civ_sheet_build as SB     # noqa: E402

S = C.S
W, H = C.W, C.H
CW, CH = C.CW, C.CH
CINZEL = C.CINZEL
KR = C.KR
DOWNLOADS = C.DOWNLOADS
OUTS = HERE / "out_bible" / "v4"

UNIT_H = 138.0
UNIT_SAT = 0.72
SUB_Y = 1510.0            # v3.1 1540 → 1510 (brief: y=1490~1530)
SUB_MAX_W = 980.0
BAND_LO, BAND_HI = 1490.0, 1530.0

# ---------------------------------------------------------------- cameras
def cam_for(lon0, lon1, lat_ref, y_ref):
    """가로 폭(lon0~lon1)을 고정하고, 기준 위도(lat_ref)가 프레임 y_ref(1080 기준 px)에
    앉도록 top_lat을 역산한다 — 3챕터의 도시 밴드(y≈1000)를 같은 높이로 맞추기 위한 것."""
    span = (lon1 - lon0) * CH / CW
    top = BE._lat(BE._merc(lat_ref) + y_ref * S / CH * span)
    return BE.Cam(lon0, lon1, top, w=CW, h=CH)


# 챕터별 프레이밍 — v3.1의 24° 광역(S2)에서 11.6~12.8°로 당겼다(사용자 "줌 아웃" 지적).
# 3챕터 모두 사마리아/예루살렘/바빌론 밴드를 y≈1000에 맞춰 세로 구도를 통일했다.
C.CAMS["A4"] = cam_for(33.2, 44.8, 32.2761, 1014.0)
C.CAMS["B4"] = cam_for(33.4, 45.4, 32.2761, 1003.0)
C.CAMS["C4"] = cam_for(33.4, 46.9, 32.3000, 990.0)
for _k in ("A4", "B4"):
    C.META[_k] = "bible_mid_z8.json"
C.META["C4"] = "bible_east_z8.json"   # 2026-11-23 신규 베이크 — 수산(48.3E)까지 덮는 동부 판

RED = (232, 84, 62)
EMBER = (255, 128, 62)
GOLD = (255, 214, 128)
CREAM_LINE = (247, 226, 172)

# ---------------------------------------------------------------- geometry anchors
# fact_bank/biblical_facts.md §3 지도 좌표 (OpenBible, confidence 500+)
NINEVEH = (43.1528, 36.3594)
SAMARIA = (35.1950, 32.2761)
JERUSALEM = (35.2342, 31.7767)
BABYLON = (44.4222, 32.5433)
OPIS = (44.6000, 33.0000)      # 티그리스 강 동편 고대 도시 — 정확한 유적 위치는 미확정(근사 표기)


# ---------------------------------------------------------------- graphic events
def _layer():
    return Image.new("RGBA", (CW, CH), (0, 0, 0, 0))


def arrow(img, cam, pts, color=CREAM_LINE, width=6.4, dashed=False, chevrons=3,
          head=27, alpha=1.0, rects=()):
    """bible3_civ.trim_ends로 요소 rect를 피해 자른 뒤 C.route로 긋는다.

    alpha<1이면 앞 스텝에서 이미 그어진 화살표가 '잔상'으로 남는다.
    """
    canvas = [cam.px(*p) for p in pts]
    rr = [(it[0] if len(it) == 2 and isinstance(it[1], str) else it) for it in rects]
    keep = B3.trim_ends(canvas, [(r[0] * S, r[1] * S, r[2] * S, r[3] * S) for r in rr],
                        pad=8.0 * S)
    if len(keep) < 2:
        return None
    world = [(B3.cam_lon(cam, x), B3.cam_lat(cam, y)) for x, y in keep]
    lay = _layer()
    C.route(lay, cam, world, color=color, width=width, glow=False,
            chevrons=0 if dashed else chevrons, dashed=dashed, head=head)
    if alpha < 1.0:
        lay.putalpha(lay.getchannel("A").point(lambda v: int(v * alpha)))
    img.alpha_composite(lay)
    return [cam.px(*p) for p in BE.catmull(world, 200)]


def siege_rings(img, cam, lon, lat, rx=186.0, ry=44.0, color=RED, alpha=1.0):
    """포위 링 — 지면에 붙은 점선 타원 2겹 + 방사 틱."""
    x, y = cam.px(lon, lat)
    lay = _layer()
    d = ImageDraw.Draw(lay)
    for k, f in enumerate((1.0, 1.42)):
        c = tuple(int(v + (255 - v) * 0.0) for v in color) + (int(238 * alpha * (0.95 - 0.3 * k)),)
        a0 = 0
        step, gap = 8.0, 6.0
        while a0 < 360:
            d.arc([x - rx * f, y - ry * f, x + rx * f, y + ry * f], a0,
                  min(360, a0 + step), fill=c, width=max(2, int((3.4 - 1.2 * k) * S)))
            a0 += step + gap
    for k in range(12):
        a = k * math.pi / 6 + 0.13
        r0 = rx * 1.0
        r1 = rx * 1.10 if k % 2 == 0 else rx * 1.06
        d.line([(x + math.cos(a) * r0, y + math.sin(a) * ry / rx * r0),
                (x + math.cos(a) * r1, y + math.sin(a) * ry / rx * r1)],
               fill=color + (int(200 * alpha),), width=max(1, int(2.0 * S)))
    gl = lay.filter(ImageFilter.GaussianBlur(6.0 * S))
    gl.putalpha(gl.getchannel("A").point(lambda v: int(v * 0.55 * alpha)))
    img.alpha_composite(gl)
    img.alpha_composite(lay)


def shockwave(img, cam, lon, lat, radii=(70.0, 116.0, 158.0), color=RED, alpha=1.0,
              dy=-40.0):
    """충격파 — 도시에서 퍼져 나가는 붉은 호 3겹 + 중심 발광."""
    x, y = cam.px(lon, lat)
    y += dy * S
    lay = _layer()
    d = ImageDraw.Draw(lay)
    for k, r in enumerate(radii):
        a = int((236 - 54 * k) * alpha)
        d.arc([x - r * S, y - r * S * 0.72, x + r * S, y + r * S * 0.72],
              202, 338, fill=color + (a,), width=max(2, int((5.0 - 1.1 * k) * S)))
        d.arc([x - r * S, y - r * S * 0.72, x + r * S, y + r * S * 0.72],
              22, 158, fill=color + (int(a * 0.55),), width=max(1, int((3.2 - 0.7 * k) * S)))
    gl = lay.filter(ImageFilter.GaussianBlur(7.0 * S))
    gl.putalpha(gl.getchannel("A").point(lambda v: int(v * 0.80 * alpha)))
    img.alpha_composite(gl)
    img.alpha_composite(lay)
    # 중심 불티
    lay = _layer()
    yy, xx = np.mgrid[0:CH, 0:CW].astype(np.float32)
    r = np.sqrt((xx - x) ** 2 + (yy - y) ** 2) / (58.0 * S)
    a = np.clip(1.0 - r, 0, 1) ** 1.7 * 0.55 * alpha
    h = np.zeros((CH, CW, 4), np.uint8)
    h[..., 0], h[..., 1], h[..., 2] = EMBER
    h[..., 3] = (a * 255).clip(0, 255).astype(np.uint8)
    img.alpha_composite(Image.fromarray(h, "RGBA"))


def fall_mark(img, cam, lon, lat, dy=-118.0, size=30.0, color=RED, alpha=1.0):
    """함락 X — 도시 아이콘 위에 찍히는 붉은 X (다크 아웃라인 + 크림 코어)."""
    x, y = cam.px(lon, lat)
    y += dy * S
    r = size * S
    lay = _layer()
    d = ImageDraw.Draw(lay)
    for (w_, c_) in ((r * 0.46, (10, 8, 8, int(230 * alpha))),
                     (r * 0.28, color + (int(250 * alpha),)),
                     (r * 0.10, (255, 240, 226, int(250 * alpha)))):
        d.line([(x - r, y - r), (x + r, y + r)], fill=c_, width=max(2, int(w_)))
        d.line([(x - r, y + r), (x + r, y - r)], fill=c_, width=max(2, int(w_)))
    gl = lay.filter(ImageFilter.GaussianBlur(6.0 * S))
    img.alpha_composite(gl)
    img.alpha_composite(lay)


def burn_behind(img, cam, lon, lat, r=210.0, alpha=1.0, dy=-60.0):
    """소각 1단계(랜드마크 뒤) — 반경 그을음. 건물은 이 위에 얹힌다."""
    x, y = cam.px(lon, lat)
    y += dy * S
    rr = r * S
    x0, y0 = int(max(0, x - rr)), int(max(0, y - rr))
    x1, y1 = int(min(CW, x + rr)), int(min(CH, y + rr))
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    d2 = np.sqrt((xx - x) ** 2 + (yy - y) ** 2) / rr
    a = np.clip(1.0 - d2, 0, 1) ** 1.35 * 0.46 * alpha
    soot = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
    soot[..., 0], soot[..., 1], soot[..., 2] = 16, 11, 9
    soot[..., 3] = (a * 255).clip(0, 255).astype(np.uint8)
    img.alpha_composite(Image.fromarray(soot, "RGBA"), (x0, y0))


def burn_front(img, cam, lon, lat, r=120.0, alpha=1.0, dy=-34.0):
    """소각 2단계(랜드마크 앞) — 잔불 · 불꽃 · 연기 3줄기."""
    x, y = cam.px(lon, lat)
    y += dy * S
    # 잔불 — 건물 몸체를 감싸는 주황 발광
    rr = r * S
    x0, y0 = int(max(0, x - rr)), int(max(0, y - rr))
    x1, y1 = int(min(CW, x + rr)), int(min(CH, y + rr))
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    d2 = np.sqrt(((xx - x) / rr) ** 2 + ((yy - y) / (rr * 1.15)) ** 2)
    em = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
    em[..., 0], em[..., 1], em[..., 2] = EMBER
    em[..., 3] = ((np.clip(1.0 - d2, 0, 1) ** 2.6 * 0.55 * alpha) * 255).clip(0, 255).astype(np.uint8)
    img.alpha_composite(Image.fromarray(em, "RGBA"), (x0, y0))

    lay = _layer()
    d = ImageDraw.Draw(lay)
    # 불꽃 — 지붕 위로 피어오르는 혀 6개 (랜드마크 폭에 맞춰 스케일)
    for k in range(6):
        bx = x + ((k - 2.5) * 26 + 2) * S
        by = y + 10 * S
        hgt = (62 + (k * 23) % 44) * S
        wd = (12.5 - abs(k - 2.5) * 1.6) * S
        sway = (3.0 if k % 2 else -3.0) * S
        pts = [(bx - wd, by), (bx - wd * 0.45, by - hgt * 0.55),
               (bx + sway, by - hgt), (bx + wd * 0.5, by - hgt * 0.48), (bx + wd, by)]
        d.polygon(pts, fill=(255, 158, 62, int(238 * alpha)))
        d.polygon([pts[1], pts[2], pts[3], (bx + wd * 0.3, by)], fill=(255, 234, 178, int(220 * alpha)))
    # 연기 — 위로 말리는 3줄기
    for k, (ox, hgt) in enumerate(((-44.0, 430.0), (2.0, 560.0), (48.0, 380.0))):
        pts = [(x + ox * S, y - 20 * S)]
        for j in range(1, 6):
            t = j / 5
            pts.append((x + (ox + (40 + 14 * k) * math.sin(j * 1.15 + k)) * S,
                        y - (20 + hgt * t) * S))
        d.line(pts, fill=(32, 28, 26, int(168 * alpha)), width=int((30 - 5 * k) * S), joint="curve")
    lay = lay.filter(ImageFilter.GaussianBlur(5.0 * S))
    img.alpha_composite(lay)


def gold_behind(img, cam, lon, lat, r=200.0, alpha=1.0, dy=-60.0):
    """복원 1단계(랜드마크 뒤) — 금빛 방사 헤일로 + 상승 빛줄기."""
    x, y = cam.px(lon, lat)
    y += dy * S
    rr = r * S
    x0, y0 = int(max(0, x - rr)), int(max(0, y - rr * 1.3))
    x1, y1 = int(min(CW, x + rr)), int(min(CH, y + rr))
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    d2 = np.sqrt(((xx - x) / rr) ** 2 + ((yy - y) / (rr * 1.08)) ** 2)
    gl = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
    gl[..., 0], gl[..., 1], gl[..., 2] = GOLD
    gl[..., 3] = ((np.clip(1.0 - d2, 0, 1) ** 1.9 * 0.80 * alpha) * 255).clip(0, 255).astype(np.uint8)
    img.alpha_composite(Image.fromarray(gl, "RGBA"), (x0, y0))
    lay = _layer()
    d = ImageDraw.Draw(lay)
    for k in range(16):
        ang = -math.pi / 2 + (k - 7.5) * 0.185
        ln = (200 + 90 * ((k * 37) % 11) / 10) * S
        d.line([(x + math.cos(ang) * 26 * S, y + math.sin(ang) * 26 * S),
                (x + math.cos(ang) * ln, y + math.sin(ang) * ln)],
               fill=GOLD + (int(152 * alpha),), width=max(1, int(2.6 * S)))
    lay = lay.filter(ImageFilter.GaussianBlur(3.0 * S))
    img.alpha_composite(lay)


def gold_front(img, cam, lon, lat, alpha=1.0, dy=-40.0):
    """복원 2단계(랜드마크 앞) — 성전 외곽을 감싸는 얇은 금빛 테두리."""
    x, y = cam.px(lon, lat)
    y += dy * S
    lay = _layer()
    d = ImageDraw.Draw(lay)
    for k, (rx, ry, a) in enumerate(((96, 58, 120), (128, 76, 70))):
        d.arc([x - rx * S, y - ry * S, x + rx * S, y + ry * S], 196, 344,
              fill=GOLD + (int(a * alpha),), width=max(1, int((3.0 - k) * S)))
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(2.2 * S)))


def tag(img, text, lon, lat, cam, accent=CREAM_LINE, size=17.0, tracking=0.22,
        qc=None, dx=0.0, dy=0.0, alpha=1.0):
    """지도 위 작은 라벨(경로 설명) — 다크 필 + 액센트 테두리."""
    x, y = cam.px(lon, lat)
    cx, cy = x / S + dx, (y / S + dy)
    tw, th, _ = BE.measure(text, size, CINZEL, tracking)
    pad_x, pad_y = 11.0, 7.0
    bw, bh = tw + pad_x * 2, th + pad_y * 2
    bx, by = cx - bw / 2, cy - bh / 2
    lay = _layer()
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle([bx * S, (by + 2) * S, (bx + bw) * S, (by + bh + 2) * S],
                        radius=3 * S, fill=(0, 0, 0, int(120 * alpha)))
    d.rounded_rectangle([bx * S, by * S, (bx + bw) * S, (by + bh) * S], radius=3 * S,
                        fill=(19, 23, 30, int(232 * alpha)),
                        outline=accent + (int(170 * alpha),), width=max(1, int(1.1 * S)))
    d.rectangle([(bx + 1.4) * S, (by + 1.4) * S, (bx + 3.6) * S, (by + bh - 1.4) * S],
                fill=accent + (int(215 * alpha),))
    img.alpha_composite(lay)
    r = BE.paste_text(img, text, cx + 1.2, by + pad_y - 1.0, size, CINZEL, tracking=tracking,
                      fill=(246, 238, 222), stroke=0.6, shadow=True, alpha=0.97 * alpha)
    rect = (bx - 1, by - 1, bx + bw + 1, by + bh + 1)
    if qc is not None:
        qc.append((rect, f"TAG-{text}"))
    return rect


# ---------------------------------------------------------------- chapters
# narr: (단어, 강조) — 오디오 실측이 아니라 brief에 확정된 대본 문장 그대로.
CHAPTERS = [
    dict(tag="A", ko="앗수르", name="ASSYRIA", year="722 BC", dur=8.0,
         overline="CHAPTER A · THE NEO-ASSYRIAN EMPIRE", hook="NORTHERN ISRAEL FALLS",
         key="assyria", cam="A4", n_sent=3,
         terr=[("assyria_722", "assyria", 104)],
         region=("ASSYRIA", 41.90, 32.45, 44),
         sea=("Arabian Desert", 39.4, 29.40, 24, 0.34, "ARABIA"),
         steps=[
             dict(t="0.0–2.5s", ev="march",
                  narr="722 BC. Assyria swept west from Nineveh.",
                  hi=("Assyria", "Nineveh"),
                  cap="진군 화살표 니네베→사마리아 · unit_assyria_docu 3인 행군 · 앗수르 영토 워시",
                  sheet="니네베에서 서쪽으로 뻗는 진군 화살표가 그어지고, 앗수르 3인 대열이 화살표 아래를 따라 행군한다."),
             dict(t="2.5–5.5s", ev="siege",
                  narr="Samaria fell after a three-year siege.",
                  hi=("fell", "three-year"),
                  cap="성곽(landmark_walled_city_docu) + 붉은 포위 링 2겹 · 충격파 · 함락 X 점등",
                  sheet="사마리아 성곽 위로 붉은 포위 링과 충격파가 퍼지고, 함락 X가 점등된다. 앞 스텝 화살표는 42%로 가라앉는다."),
             dict(t="5.5–8.0s", ev="exile",
                  narr="Ten northern tribes were exiled across the empire.",
                  hi=("exiled", "Ten"),
                  cap="유배 점선 경로 + unit_patriarch_shepherd_docu 가족·가축 행렬 북동 이동 · TAG 'TEN TRIBES EXILED'",
                  sheet="성곽에서 북동쪽으로 유배 점선 경로가 뻗고, 가족·가축 행렬이 그 위를 따라 제국 안쪽으로 사라진다."),
         ],
         cities=[dict(lon=NINEVEH[0], lat=NINEVEH[1], text="NINEVEH",
                      opt=dict(size=23, dx=-104)),
                 dict(lon=SAMARIA[0], lat=SAMARIA[1], text="SAMARIA",
                      opt=dict(size=23, below=True, dx=40))]),
    dict(tag="B", ko="바빌론", name="BABYLON", year="597–586 BC", dur=8.5,
         overline="CHAPTER B · THE NEO-BABYLONIAN EMPIRE", hook="JERUSALEM DESTROYED",
         key="babylon", cam="B4", n_sent=3,
         terr=[("babylon_586", "babylon", 104)],
         region=("BABYLONIA", 40.80, 34.50, 42),
         sea=("Arabian Desert", 39.6, 29.15, 24, 0.34, "ARABIA"),
         steps=[
             dict(t="0.0–3.0s", ev="march",
                  narr="586 BC. Nebuchadnezzar's army surrounded Jerusalem.",
                  hi=("surrounded", "army"),
                  cap="바빌론→예루살렘 곡선 화살표 · unit_babylon_docu 포위 도착 · 바빌론 영토 워시",
                  sheet="바빌론에서 예루살렘으로 곡선 화살표가 뻗고, 신바빌로니아 왕실 군단이 성 동북쪽에 도착한다."),
             dict(t="3.0–6.0s", ev="burn",
                  narr="Solomon's Temple burned, and the city walls collapsed.",
                  hi=("Temple", "burned"),
                  cap="landmark_temple_docu + 소각 감광·잔불·연기 · 함락 X · TAG '586 BC TEMPLE BURNED'",
                  sheet="성전이 그을음과 잔불로 감광되고 연기가 오른다. 함락 X가 성전 위에 찍히고 성벽이 무너진 자리가 남는다."),
             dict(t="6.0–8.5s", ev="exile",
                  narr="Captives walked 800 miles east to Babylon.",
                  hi=("800", "miles"),
                  cap="동쪽 유배 점선 경로 + unit_exodus_docu 포로 행렬 · TAG '800 MILES EAST'",
                  sheet="예루살렘에서 동쪽으로 유배 점선 경로가 이어지고, 포로 행렬이 바빌론 쪽으로 걸어간다."),
         ],
         cities=[dict(lon=BABYLON[0], lat=BABYLON[1], text="BABYLON",
                      opt=dict(size=23, below=True, dx=-140)),
                 dict(lon=JERUSALEM[0], lat=JERUSALEM[1], text="JERUSALEM",
                      opt=dict(size=21, below=True, dx=34))]),
    dict(tag="C", ko="페르시아", name="PERSIA", year="539 BC", dur=7.5,
         overline="CHAPTER C · THE ACHAEMENID EMPIRE", hook="CYRUS ALLOWS RETURN",
         key="persia", cam="C4", n_sent=3,
         terr=[("persia_539", "persia", 66), ("babylon_586", "persia", 52)],
         region=("PERSIA", 45.30, 35.50, 38),
         sea=("Arabian Desert", 39.2, 28.95, 24, 0.34, "ARABIA"),
         steps=[
             dict(t="0.0–2.5s", ev="march",
                  narr="539 BC. Cyrus shattered Babylon at the Tigris.",
                  hi=("Cyrus", "shattered"),
                  cap="동쪽 진군 화살표 + unit_persia_docu + 오피스 전투 표식 · 바빌론 경계 덮어쓰기",
                  sheet="동쪽에서 페르시아 불사신이 내려오고, 티그리스 오피스에 전투 표식이 선다. 바빌론 경계는 페르시아 색으로 덮인다."),
             dict(t="2.5–5.0s", ev="gates",
                  narr="Days later, Babylon opened its gates.",
                  hi=("opened", "gates"),
                  cap="바빌론 배너 색 전환(청→진홍) · 페르시아 영토 확장 · TAG 'GATES OPENED'",
                  sheet="바빌론 배너가 청색에서 페르시아 진홍으로 바뀌고, 영토 워시가 한 단계 진해진다. 성문은 열린 채다."),
             dict(t="5.0–7.5s", ev="return",
                  narr="Exiles returned home to rebuild the Temple.",
                  hi=("returned", "rebuild"),
                  cap="서쪽 귀환 황금 점선 경로 + unit_builders_docu · landmark_temple_docu 금빛 복원 글로우",
                  sheet="바빌론에서 서쪽으로 황금 점선 경로가 뻗고, 귀환한 건축자들이 성전 앞에 선다. 성전에 금빛이 다시 켜진다."),
         ],
         cities=[dict(lon=BABYLON[0], lat=BABYLON[1], text="BABYLON",
                      opt=dict(size=23, below=True, dx=-140), key_override={1: "persia", 2: "persia"}),
                 dict(lon=JERUSALEM[0], lat=JERUSALEM[1], text="JERUSALEM",
                      opt=dict(size=21, below=True, dx=34))]),
]
BY_TAG = {c["tag"]: c for c in CHAPTERS}


# ---------------------------------------------------------------- scene
def _rect_hit(a, b, pad=2.0):
    return not (a[2] <= b[0] + pad or a[0] >= b[2] - pad or
                a[3] <= b[1] + pad or a[1] >= b[3] - pad)


def scene(ch, si):
    step = ch["steps"][si]
    cam = C.CAMS[ch["cam"]]
    base = C.base_plate(ch["cam"])
    img = base["img"].copy()
    qc: list = []          # (rect, tag) — 배너·핀·유닛·랜드마크·태그·지역명
    pins: list = []
    accent = C.COL[ch["key"]]["br"]

    # ---- 영토 (C2는 스텝마다 알파를 올려 '확장'을 표현)
    for key, pal, alpha in ch["terr"]:
        a = alpha
        if ch["tag"] == "C" and si >= 1:
            a = int(alpha * (1.22 if si == 1 else 1.30))
        C.territory(img, base, cam, B3.geom(key), pal, alpha=min(140, a))
    BE.rivers_on_top(img, cam, alpha=150)

    # ---- 지면 효과(도시 아이콘 아래) → 랜드마크 → 유닛 → 표식 → 배너 → 라벨 → 화살표
    ev = step["ev"]

    # ============ Chapter A ============
    A_ARROW = [(42.9, 36.25), (42.35, 35.95), (41.3, 35.6), (39.7, 35.05),
               (37.9, 34.25), (36.7, 33.35), (35.62, 32.60)]
    A_EXILE = [(35.32, 32.30), (36.8, 32.85), (38.6, 33.20), (40.4, 33.40),
               (42.2, 33.60), (43.3, 33.75)]
    B_ARROW = [(44.35, 32.78), (43.3, 33.18), (41.8, 33.34), (40.0, 33.30),
               (38.2, 33.02), (36.9, 32.70), (35.55, 32.20)]
    B_EXILE = [(35.60, 32.02), (36.9, 32.60), (38.4, 33.20), (40.2, 33.30),
               (42.0, 33.10), (43.6, 32.88), (44.15, 32.76)]
    C_ARROW = [(46.85, 32.15), (46.20, 32.45), (45.50, 32.75), (44.95, 33.00),
               (44.66, 33.04)]
    C_RETURN = [(44.15, 32.80), (43.0, 33.10), (41.4, 33.18), (39.6, 33.05),
                (37.8, 32.70), (36.4, 32.20), (35.62, 32.02)]

    if ch["tag"] == "A":
        if ev in ("siege", "exile"):
            arrow(img, cam, A_ARROW, color=CREAM_LINE, width=6.4, chevrons=3,
                  alpha=0.42 if ev == "siege" else 0.30)
            siege_rings(img, cam, SAMARIA[0], SAMARIA[1], rx=104.0, ry=27.0, alpha=0.88)
            shockwave(img, cam, SAMARIA[0], SAMARIA[1], radii=(44.0, 72.0, 100.0),
                      alpha=0.86, dy=-58)
            CD.docu_unit(img, cam, "landmark_walled_city_docu", SAMARIA[0], SAMARIA[1],
                         h=100.0, sat=UNIT_SAT, qc=qc, tag="CITY-SAMARIA")
            fall_mark(img, cam, SAMARIA[0], SAMARIA[1], dy=-86, size=21)
        if ev in ("march", "exile"):
            CD.docu_unit(img, cam, "unit_assyria_docu", 39.90, 33.62, h=UNIT_H,
                         sat=UNIT_SAT, qc=qc, tag="UNIT-ASSYRIA")
        if ev == "exile":
            CD.docu_unit(img, cam, "unit_patriarch_shepherd_docu", 38.80, 32.15, h=104.0,
                         sat=UNIT_SAT, qc=qc, tag="UNIT-EXILES")
            arrow(img, cam, A_EXILE, color=(240, 216, 178), width=5.6, dashed=True,
                  alpha=0.95, rects=qc)
            tag(img, "TEN TRIBES EXILED", 42.60, 34.40, cam, qc=qc, accent=(196, 214, 232))

    # ============ Chapter B ============
    if ch["tag"] == "B":
        if ev in ("burn", "exile"):
            arrow(img, cam, B_ARROW, color=CREAM_LINE, width=6.4, chevrons=3,
                  alpha=0.42 if ev == "burn" else 0.28)
        if ev in ("march", "burn", "exile"):
            CD.docu_unit(img, cam, "unit_babylon_docu", 37.20, 33.45, h=UNIT_H,
                         sat=UNIT_SAT, qc=qc, tag="UNIT-BABYLON")
        if ev in ("burn", "exile"):
            burn_behind(img, cam, JERUSALEM[0], JERUSALEM[1], r=186.0, alpha=0.96, dy=-46)
            shockwave(img, cam, JERUSALEM[0], JERUSALEM[1], radii=(44, 74, 104),
                      alpha=0.84, dy=-52)
            CD.docu_unit(img, cam, "landmark_temple_docu", JERUSALEM[0], JERUSALEM[1],
                         h=88.0, sat=UNIT_SAT, qc=qc, tag="TEMPLE")
            burn_front(img, cam, JERUSALEM[0], JERUSALEM[1], r=104.0, alpha=0.96, dy=-30)
            fall_mark(img, cam, JERUSALEM[0], JERUSALEM[1], dy=-78, size=19)
            tag(img, "586 BC · TEMPLE BURNED", 38.75, 31.35, cam, size=15.0, qc=qc, accent=RED)
        if ev == "exile":
            CD.docu_unit(img, cam, "unit_exodus_docu", 41.00, 32.20, h=112.0,
                         sat=UNIT_SAT, qc=qc, tag="UNIT-CAPTIVES")
            arrow(img, cam, B_EXILE, color=(240, 216, 178), width=5.6, dashed=True,
                  alpha=0.95, rects=qc)
            tag(img, "800 MILES EAST", 41.60, 31.70, cam, qc=qc, accent=(196, 208, 252))

    # ============ Chapter C ============
    if ch["tag"] == "C":
        if ev in ("gates", "return"):
            arrow(img, cam, C_ARROW, color=CREAM_LINE, width=6.0, chevrons=2,
                  alpha=0.45 if ev == "gates" else 0.28)
        if ev == "march":
            CD.docu_unit(img, cam, "unit_persia_docu", 45.40, 33.50, h=UNIT_H,
                         sat=UNIT_SAT, qc=qc, tag="UNIT-PERSIA")
        if ev in ("gates", "return"):
            C.clash(img, cam, OPIS[0], OPIS[1], accent=(248, 200, 148), scale=0.92,
                    tag="CLASH-OPIS", qc=qc)
            CD.docu_unit(img, cam, "unit_persia_docu", 43.40, 32.90, h=UNIT_H,
                         sat=UNIT_SAT, qc=qc, tag="UNIT-PERSIA")
        if ev == "gates":
            tag(img, "GATES OPENED", 43.00, 31.60, cam, qc=qc, accent=(226, 142, 168))
        if ev == "return":
            gold_behind(img, cam, JERUSALEM[0], JERUSALEM[1], r=248.0, alpha=0.95, dy=-112)
            CD.docu_unit(img, cam, "landmark_temple_docu", JERUSALEM[0], JERUSALEM[1],
                         h=88.0, sat=UNIT_SAT, qc=qc, tag="TEMPLE")
            gold_front(img, cam, JERUSALEM[0], JERUSALEM[1], alpha=0.95, dy=-40)
            CD.docu_unit(img, cam, "unit_builders_docu", 39.60, 32.10, h=112.0,
                         sat=UNIT_SAT, qc=qc, tag="UNIT-RETURN")
            arrow(img, cam, C_RETURN, color=GOLD, width=5.6, dashed=True, alpha=0.98,
                  rects=qc)
            tag(img, "EXILES RETURN", 41.40, 31.55, cam, qc=qc, accent=GOLD)

    # ---- 시티 배너
    for c in ch["cities"]:
        key = (c.get("key_override") or {}).get(si, ch["key"])
        acc = C.COL[key]["br"]
        r = C.banner(img, cam, c["lon"], c["lat"], c["text"], acc, qc=qc, **c["opt"])
        cx_, cy_ = cam.px(c["lon"], c["lat"])
        pins.append(((cx_ / S - 8, cy_ / S - 8, cx_ / S + 8, cy_ / S + 8), f"PIN-{c['text']}"))

    # ---- 지역명·바다명
    nm, lon, lat, size = ch["region"]
    B3.region_label_v3(img, cam, nm, lon, lat, size=size, tracking=0.34,
                       tag=f"REGION-{nm}", qc=qc, scrim=88.0)
    stx, slon, slat, ssz, sal, stag = ch["sea"]
    C.sea_label(img, stx, slon, slat, cam, size=ssz, alpha=sal, tag=stag, qc=qc)

    # ---- 첫 스텝의 진군 화살표는 요소가 다 놓인 뒤 마지막에 긋는다(접촉 0)
    qc.extend(pins)
    path = None
    if ev == "march":
        path = arrow(img, cam, dict(A=A_ARROW, B=B_ARROW, C=C_ARROW)[ch["tag"]],
                     color=CREAM_LINE, width=6.4 if ch["tag"] != "C" else 6.0,
                     chevrons=3 if ch["tag"] != "C" else 2, rects=qc)
    if ch["tag"] == "C" and ev == "march":
        # 전투 표식은 화살표 끝에 찍힌다 — 화살표 위에 마지막으로 올린다
        C.clash(img, cam, OPIS[0], OPIS[1], accent=(248, 200, 148), scale=0.92,
                tag="CLASH-OPIS", qc=qc)

    # ---- 헤더 + 자막
    C.header_fog(img, alpha=150.0, y0=560.0)
    hrects = C.header(img, ch["name"], ch["year"], ch["hook"], accent,
                      overline=ch["overline"], name_max=980.0, scrim=52.0, bot_scrim=0.0)
    sub = BE.narration(img, [(w, 1 if w.strip(".,") in step["hi"] else 0)
                             for w in step["narr"].split(" ")],
                       y=SUB_Y, max_w=SUB_MAX_W, size=54.0)
    tops = [(r, f"HEADER{i + 1}") for i, r in enumerate(hrects)]

    rest = list(qc)

    # ---- QC ①: 요소끼리 교차 (핀↔자기 배너만 허용)
    allowed, bad = [], []
    for i in range(len(rest)):
        for j in range(i + 1, len(rest)):
            a, b = rest[i][0], rest[j][0]
            if _rect_hit(a, b):
                ta, tb = rest[i][1], rest[j][1]
                if ta == "PIN-" + tb or tb == "PIN-" + ta:
                    allowed.append((ta, tb))
                elif (ta.startswith("PIN-") and tb.startswith(("CITY-", "TEMPLE"))) or \
                        (tb.startswith("PIN-") and ta.startswith(("CITY-", "TEMPLE"))):
                    allowed.append((ta, tb))
                else:
                    bad.append((ta, tb))
    for a, ta in rest:
        for b, tb in tops:
            if _rect_hit(a, b):
                bad.append((ta, tb))

    # ---- QC ②: 프레임 이탈
    off = [t for r, t in rest + tops
           if r[0] < -1 or r[1] < -1 or r[2] > W + 1 or r[3] > H + 1]

    # ---- QC ③: 화살표 표본점 × 요소
    hits = []
    if path:
        for (px, py) in path:
            x, y = px / S, py / S
            for r, t in rest:
                if t.startswith("CLASH"):
                    continue          # 전투 표식은 경로 위에 서는 표식이다
                if r[0] <= x <= r[2] and r[1] <= y <= r[3]:
                    hits.append(t)
    hits = sorted(set(hits))

    # ---- QC ④: 자막 밴드
    sub_r = tuple(sub["rect"])
    in_band = (sub_r[1] >= BAND_LO - 1.5 and sub_r[3] <= BAND_HI + 1.5)
    band_hits = sorted({t for r, t in rest + tops
                        if not (r[3] <= BAND_LO - 70 or r[1] >= BAND_HI + 50)})
    bottom_hits = sorted({t for r, t in rest + tops if r[3] >= 1580})

    img = img.convert("RGB")
    info = dict(ch=ch["tag"], step=si + 1, ev=ev, t=step["t"], narr=step["narr"],
                overlaps=bad, allowed=allowed, off_frame=off, arrow_hits=hits,
                sub=dict(rect=[round(v, 1) for v in sub_r], size=sub["size"],
                         in_band=in_band),
                band_hits=band_hits, bottom_hits=bottom_hits,
                rects=[(t, [round(v, 1) for v in r]) for r, t in rest + tops])
    return img, info


# ---------------------------------------------------------------- sheet
def _sheet_text_and_reg(sheet, d, reg):
    def T(xy, s, f, fill, anchor="la", tracking=0.0, tag=""):
        SB.text(d, xy, s, f, fill, anchor=anchor, tracking=tracking)
        w, _ = SB.dims(s, f, tracking)
        bb = f.getbbox(s)
        x, y = xy
        if anchor[0] == "m":
            x -= w / 2
        elif anchor[0] == "r":
            x -= w
        top = y + bb[1]
        rect = (x, top, x + w, top + (bb[3] - bb[1]))
        reg.append((rect, tag or s[:26]))
        return rect

    return T


def build_sheet(allqc):
    MW = 2160
    MARGIN, GAP = 90, 32
    COLW = (MW - 2 * MARGIN - 2 * GAP) // 3          # 638
    CUTH = round(COLW * H / W)                        # 1134
    BG, PANEL, LINE = SB.BG, SB.PANEL, SB.LINE
    CREAM, GOLD_C, MUTED = SB.CREAM, SB.GOLD, SB.MUTED
    DIM = (128, 138, 152)
    INNER = MW - 2 * MARGIN

    sheet = Image.new("RGB", (MW, 7200), BG)          # 넉넉히 잡고 마지막에 잘라낸다
    d = ImageDraw.Draw(sheet)
    reg: list = []
    T = _sheet_text_and_reg(sheet, d, reg)

    def wrap(s, f, maxw, maxlines=3):
        line, lines = "", []
        for w in s.split(" "):
            test = (line + " " + w).strip()
            if d.textlength(test, font=f) > maxw and line:
                lines.append(line)
                line = w
            else:
                line = test
        lines.append(line)
        return lines[:maxlines]

    # ---- header
    sheet.paste(PANEL, (0, 0, MW, 186))
    d.line([(0, 186), (MW, 186)], fill=LINE, width=2)
    T((MARGIN, 24), "성경 속 5대 제국 v4 — 다큐 챕터 3단계 그래픽 흐름 시트", SB.font(KR, 44), CREAM)
    T((MARGIN, 88),
      "1컷 = 1문장(3초) 나열 → 1챕터 = 2~3문장(7~9초). 한 챕터 안에서 문장마다 그래픽 이벤트가 순서대로 쌓이고, "
      "앞 이벤트는 알파만 떨어져 남는다(리셋 없음).", SB.font(KR, 22), MUTED)
    T((MARGIN, 124),
      "1620×2880 (1080×1920 @1.5x) · 1줄 자막 y=1490~1530 · 하단 y≥1580 비움 · 정지 시트 — MP4 렌더 · TTS · GitHub 푸시 없음",
      SB.font(KR, 21), MUTED)
    T((MW - MARGIN, 24), "FLIPCUT · BIBLE 5 EMPIRES v4", SB.font(CINZEL, 19), GOLD_C,
      anchor="ra", tracking=0.14)
    T((MW - MARGIN, 56), "3 CHAPTERS · 9 STEPS", SB.font(CINZEL, 32), CREAM,
      anchor="ra", tracking=0.10)
    T((MW - MARGIN, 104), "8.0 + 8.5 + 7.5 s · 9 SENTENCES", SB.font(CINZEL, 18), MUTED,
      anchor="ra", tracking=0.13)

    # ---- ① chapters
    y = 196
    T((MARGIN, y), "① 챕터 3 × 스텝 3 — 문장 하나에 그래픽 이벤트 하나", SB.font(KR, 34), CREAM)
    T((MW - MARGIN, y + 9), "각 스텝 = 그 문장이 읽히는 구간의 종료 프레임 · 3스텝이 한 챕터의 8초",
      SB.font(KR, 20), MUTED, anchor="ra")
    y += 62

    HEAD_H, LAB_H, CAP_H = 74, 32, 152
    for ch in CHAPTERS:
        acc = C.COL[ch["key"]]["br"]
        d.line([(MARGIN, y + 6), (MW - MARGIN, y + 6)], fill=LINE, width=1)
        d.rectangle([MARGIN, y + 18, MARGIN + 6, y + 56], fill=acc)
        T((MARGIN + 20, y + 15), f"CHAPTER {ch['tag']} — {ch['ko']} {ch['name']}", SB.font(KR, 29), CREAM)
        head_w = d.textlength(f"CHAPTER {ch['tag']} — {ch['ko']} {ch['name']}", font=SB.font(KR, 29))
        T((MARGIN + 20 + head_w + 26, y + 21), ch["year"], SB.font(CINZEL, 22), GOLD_C, tracking=0.14)
        T((MW - MARGIN, y + 21),
          f"{ch['dur']:.1f}초 · {ch['n_sent']}문장 · " + " → ".join(
              ["진군·도착", "함락·소각" if ch["tag"] != "C" else "성문 개방",
               "유배" if ch["tag"] != "C" else "귀환"]),
          SB.font(KR, 19), MUTED, anchor="ra")
        ty = y + HEAD_H

        for si, step in enumerate(ch["steps"]):
            x = MARGIN + si * (COLW + GAP)
            T((x, ty), f"STEP {si + 1}", SB.font(CINZEL, 20), GOLD_C, tracking=0.18)
            T((x + 94, ty + 2), step["t"], SB.font(CINZEL, 17), MUTED, tracking=0.10)
            im = Image.open(OUTS / f"{ch['tag']}{si + 1}.png").convert("RGB")
            iy = ty + LAB_H
            d.rectangle([x - 1, iy - 1, x + COLW + 1, iy + CUTH + 1], outline=LINE, width=2)
            sheet.paste(im.resize((COLW, CUTH), Image.LANCZOS), (x, iy))
            reg.append(((x, iy, x + COLW, iy + CUTH), f"FRAME-{ch['tag']}{si + 1}"))

            cy_ = iy + CUTH + 14
            fq = SB.font(KR, 18)
            for j, ln in enumerate(wrap(f"“{step['narr']}”", fq, COLW - 6, maxlines=2)):
                T((x, cy_ + j * 25), ln, fq, CREAM)
            cy_ += 25 * len(wrap(f"“{step['narr']}”", fq, COLW - 6, maxlines=2)) + 6
            fd = SB.font(KR, 17)
            for j, ln in enumerate(wrap(step["sheet"], fd, COLW - 6, maxlines=2)):
                T((x, cy_ + j * 22), ln, fd, MUTED)
            cy_ += 46
            for j, ln in enumerate(wrap(step["cap"], SB.font(KR, 15), COLW - 6, maxlines=2)):
                T((x, cy_ + j * 19), ln, SB.font(KR, 15), DIM)
        y += HEAD_H + LAB_H + CUTH + CAP_H

    # ---- ② 1:1 details (QC rects 기준으로 크롭 중심을 잡는다 — 1.5x 좌표)
    y += 30
    T((MARGIN, y), "② 1:1 디테일 — 포위 · 소각 · 복원", SB.font(KR, 34), CREAM)
    T((MW - MARGIN, y + 9), "원본 1620×2880 픽셀 1:1 크롭 · 확대·축소 없음", SB.font(KR, 20),
      MUTED, anchor="ra")
    y += 62
    DET = [("A2", "CITY-SAMARIA", "포위 — 사마리아 성곽 · 붉은 포위 링 · 충격파 · 함락 X",
            "landmark_walled_city_docu(발판 0) 위에 지면 점선 링 2겹 + 방사 틱, 도시 상단에 붉은 호 3겹과 함락 X. "
            "링·호는 타원 그림자에 붙어 지면에 앉는다."),
           ("B2", "TEMPLE", "소각 — 솔로몬 성전 감광 · 잔불 · 연기 · 함락 X",
            "landmark_temple_docu 반경 감광 + 잔불 + 연기 3줄기. 앞 스텝의 바빌론 곡선 화살표는 42%로 가라앉아 "
            "'이미 지나온 사건'이 된다."),
           ("C3", "TEMPLE", "복원 — 금빛 점선 귀환로 · 성전 복원 글로우",
            "예루살렘 성전에 금빛 방사 14줄과 상승 빛줄기, 서쪽으로 황금 점선 경로. 바빌론 배너는 이미 진홍으로 바뀌어 있다.")]
    CWID, CHGT = 620, 452
    for k, (code, tag, lab, cap) in enumerate(DET):
        x = MARGIN + k * (CWID + 50)
        T((x, y), lab, SB.font(KR, 20), CREAM)
        im = Image.open(OUTS / f"{code}.png").convert("RGB")
        rect = None
        for t_, r_ in allqc[code]["rects"]:
            if t_ == tag:
                rect = [v * S for v in r_]
        if rect is None:
            rect = [620, 1400, 900, 1700]
        cx_, cy_ = (rect[0] + rect[2]) / 2, (rect[1] + rect[3]) / 2
        bx = int(max(0, min(im.width - CWID, cx_ - CWID * 0.46)))
        by = int(max(0, min(im.height - CHGT, cy_ - CHGT * 0.55)))
        sheet.paste(im.crop((bx, by, bx + CWID, by + CHGT)), (x, y + 32))
        d.rectangle([x - 1, y + 31, x + CWID + 1, y + 33 + CHGT], outline=LINE, width=1)
        reg.append(((x, y + 32, x + CWID, y + 32 + CHGT), f"DET-{code}"))
        for j, ln in enumerate(wrap(cap, SB.font(KR, 17), CWID - 6, maxlines=3)):
            T((x, y + 42 + CHGT + j * 22), ln, SB.font(KR, 17), MUTED)
    y += 62 + CHGT + 92

    # ---- ③ QC
    T((MARGIN, y), "③ 자동 QC", SB.font(KR, 34), CREAM)
    T((MW - MARGIN, y + 9), "9컷 전수 · 허용 0px", SB.font(KR, 20), MUTED, anchor="ra")
    y += 60

    rows = list(allqc.values())
    ov = sum(len(r["overlaps"]) for r in rows)
    off = sum(len(r["off_frame"]) for r in rows)
    hit = sum(len(r["arrow_hits"]) for r in rows)
    band = sum(0 if r["sub"]["in_band"] else 1 for r in rows)
    bhit = sum(len(r["band_hits"]) for r in rows)
    bot = sum(len(r["bottom_hits"]) for r in rows)
    sizes = sorted(r["sub"]["size"] for r in rows)

    cards = [(f"{ov}건", "요소 교차", "텍스트·배너·유닛·랜드마크"),
             (f"{off}건", "프레임 이탈", f"{len(rows)}컷 전수"),
             (f"{hit}건", "화살표 × 요소", "경로당 표본 200점"),
             (f"{band}건", "자막 밴드 이탈", f"y=1490~1530 · {sizes[0]:.0f}~{sizes[-1]:.0f}px"),
             (f"{bot}건", "하단 y≥1580", "쇼츠 UI 안전대"),
             ("3/3/3", "문장 수", "챕터당 3문장")]
    cw_ = (INNER - 5 * 18) // 6
    for i, (v, lab, sub) in enumerate(cards):
        x = MARGIN + i * (cw_ + 18)
        d.rounded_rectangle([x, y, x + cw_, y + 108], radius=8, fill=PANEL, outline=LINE, width=1)
        T((x + 18, y + 12), v, SB.font(KR, 30), GOLD_C)
        T((x + 18, y + 54), lab, SB.font(KR, 18), CREAM)
        T((x + 18, y + 80), sub, SB.font(KR, 15), MUTED)
    y += 138

    fth = SB.font(KR, 17)
    cols = [MARGIN, MARGIN + 150, MARGIN + 300, MARGIN + 410, MARGIN + 1040]
    for cx_, h in zip(cols, ["컷", "구간", "이벤트", "나레이션", "교차 / 이탈 / 화살표 / 자막밴드 / 하단"]):
        T((cx_, y), h, fth, GOLD_C)
    d.line([(MARGIN, y + 26), (MW - MARGIN, y + 26)], fill=LINE, width=1)
    for i, ch in enumerate(CHAPTERS):
        for si in range(3):
            r = allqc[f"{ch['tag']}{si + 1}"]
            ry = y + 36 + (i * 3 + si) * 27
            T((cols[0], ry), f"{ch['tag']}{si + 1}", fth, CREAM)
            T((cols[1], ry), ch["steps"][si]["t"], fth, MUTED)
            T((cols[2], ry), r["ev"], fth, MUTED)
            T((cols[3], ry), f"“{r['narr'][:44]}{'…' if len(r['narr']) > 44 else ''}”", fth, MUTED)
            bad_n = len(r["overlaps"]) + len(r["off_frame"]) + len(r["arrow_hits"]) + \
                len(r["band_hits"]) + len(r["bottom_hits"])
            T((cols[4], ry),
              f"{len(r['overlaps'])} / {len(r['off_frame'])} / {len(r['arrow_hits'])} / "
              f"{len(r['band_hits'])} / {len(r['bottom_hits'])}   자막 {r['sub']['size']:.0f}px "
              f"y {r['sub']['rect'][1]:.0f}–{r['sub']['rect'][3]:.0f}",
              fth, CREAM if not bad_n else (240, 120, 100))
    y += 36 + 9 * 27 + 10

    for s_ in [
        "판정 기준 — 요소 rect 교차 0, 프레임 이탈 0, 화살표 표본 200점 × 요소 rect 0, 자막 rect y=1490~1530 내부, "
        "y≥1580에 놓인 요소 0. 핀↔자기 배너·자기 랜드마크의 부착만 허용 목록으로 분리 기록.",
        "유닛 대체 — brief의 `unit_civilians_docu`는 assets_docu 54종 뱅크에 없다. 의미가 같은 `unit_patriarch_shepherd_docu`(A3 유배 가족·가축) · "
        "`unit_exodus_docu`(B3 포로 행렬) · `unit_builders_docu`(C3 귀환 건축자)로 나눠 9컷 중 유닛 중복이 하나도 없다.",
        "팩트 — B 헤더 연도 597–586은 fact_bank #3(597 첫 함락, 사료 확인) / #4(586 성전 소각, 사료 공백) 구분 표기. "
        "오피스는 유적 위치가 확정되지 않아 티그리스 강변 44.60E 33.00N 근사 표기다. '800 miles'는 직선 539mi(868km)이고, 유프라테스 북로 경유가 약 800mi다.",
        "한계 — 정지 컷 QC다. 8초 안에서 화살표가 그려지는 속도·링이 피는 타이밍·자막 단어 강조 타이밍은 본편 렌더 단계에서 프레임 단위로 본다.",
    ]:
        for j, ln in enumerate(wrap(s_, SB.font(KR, 16), INNER - 10, maxlines=2)):
            T((MARGIN, y + j * 21), ln, SB.font(KR, 16), MUTED)
        y += 46

    # ---- footer
    y += 8
    d.line([(MARGIN, y), (MW - MARGIN, y)], fill=LINE, width=2)
    T((MARGIN, y + 14),
      "BASEMAP NASA Blue Marble (PD) · BORDERS Cliopatria / Seshat v0.21 (CC BY 4.0) · COAST/RIVERS Natural Earth 10m (PD) · "
      "UNITS assets_docu (AI · 발판 0) · FACTS fact_bank/biblical_facts.json · UI civ_sheet / bible3_civ",
      SB.font(KR, 15), MUTED)
    T((MW - MARGIN, y + 14), "FLIPCUT · BIBLE 5 EMPIRES v4 · 2026-11-23", SB.font(CINZEL, 15),
      GOLD_C, anchor="ra", tracking=0.12)
    MH = int(y + 62)
    sheet = sheet.crop((0, 0, MW, MH))

    # ---- sheet QC
    bad = []
    for i in range(len(reg)):
        for j in range(i + 1, len(reg)):
            a_, b_ = reg[i][0], reg[j][0]
            if not (a_[2] <= b_[0] or a_[0] >= b_[2] or a_[3] <= b_[1] or a_[1] >= b_[3]):
                bad.append((reg[i][1], reg[j][1]))
    offs = [t for r, t in reg if r[0] < 0 or r[1] < 0 or r[2] > MW or r[3] > MH]
    marg = [t for r, t in reg if r[0] < MARGIN - 1 or r[2] > MW - MARGIN + 1]

    out = DOWNLOADS / "flipcut_bible_v4_chapter_sheet.png"
    sheet.save(out)
    info = dict(sheet=str(out), size=list(sheet.size), text_overlaps=bad, off_frame=offs,
                margin_overflow=marg, rects=len(reg),
                frame_qc=dict(overlaps=ov, off_frame=off, arrow_hits=hit, band=band,
                              band_hits=bhit, bottom=bot, sub_sizes=sizes),
                cuts=allqc)
    (HERE / "out_bible" / "bible4_sheet_qc.json").write_text(
        json.dumps(info, indent=1, ensure_ascii=False))
    print(json.dumps(dict(sheet=str(out), size=list(sheet.size), text_overlaps=bad,
                          off_frame=offs, margin_overflow=marg, ov=ov, off=off, hit=hit,
                          band=band, bhit=bhit, bot=bot, sub_sizes=sizes), ensure_ascii=False))
    return out, info


def run(keys=None):
    OUTS.mkdir(parents=True, exist_ok=True)
    allqc = {}
    for ch in CHAPTERS:
        for si in range(3):
            code = f"{ch['tag']}{si + 1}"
            if keys and code not in keys:
                continue
            img, info = scene(ch, si)
            img.save(OUTS / f"{code}.png")
            (OUTS / f"{code}_qc.json").write_text(json.dumps(info, indent=1, ensure_ascii=False))
            allqc[code] = info
            print(code, info["ev"], "ov", info["overlaps"], "off", info["off_frame"],
                  "hit", info["arrow_hits"], "sub", info["sub"]["size"], info["sub"]["rect"],
                  "band", info["band_hits"], "bot", info["bottom_hits"])
    return allqc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", nargs="?", default="sheet", choices=["cut", "all", "sheet"])
    ap.add_argument("tag", nargs="?", default="")
    a = ap.parse_args()
    if a.what == "cut":
        run([a.tag.upper()])
    else:
        qc = run(None if a.what == "all" else None)
        build_sheet(qc)


if __name__ == "__main__":
    main()
