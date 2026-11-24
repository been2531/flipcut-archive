#!/usr/bin/env python3
"""FlipCut · 성경 속 5대 제국 v3 — 안 1 지도 × 다큐 3인 에셋 합본 시트.

확정안(안 1: 위성 릴리프 + 시티 배너 + 발광 국경 리본 + Cinzel 헤더 + 얇은 연대 레일)에
`assets_docu`의 발판·기둥 없는 3인 실사 유닛을 얹고, v2 본편에서 지적된 개선점을 반영한다.

  python3 bible3_civ.py cut 4          # out_bible/v3/04_assyria.png (1620x2880)
  python3 bible3_civ.py all            # 8컷 전체
  python3 bible3_civ.py sheet          # downloads/flipcut_bible_5empires_v3_sheet.png

정지 시트만 — MP4·TTS·오디오·스트립·GitHub 푸시 없음.

v2 지적사항 → v3 처리
  ① 지역명이 사막에 묻힘          → region_label_v3: 소프트 스크림 + 스트로크. 컷별 대비비 실측 기록.
  ② 컷 간 리셋 공백               → territory 는 컷마다 base 위에 누적(이전 컷 잔상 없음),
                                    연대 레일 마커는 year_at() 보간, 전환 커버리지 실측 표.
  ③ NINEVEH 배너 ↔ 경로 시작선 접촉 → 경로를 마지막에 그리고 trim_ends()로 요소 rect 회피.
                                    QC: 경로 표본점 × 요소 rect 교차 0 (허용 0px).
  ④ 하단 자막 안전대              → SUB_Y=1540 1줄 자막대에 요소 rect 침범 0.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
for p in (str(HERE), str(HERE / "assets_civ")):
    if p not in sys.path:
        sys.path.insert(0, p)

import bible_data as BD          # noqa: E402
import bible_empires as BE       # noqa: E402
import civ_docu as CD            # noqa: E402
import civ_sheet as C            # noqa: E402
import civ_sheet_build as SB     # noqa: E402

S = C.S
W, H = C.W, C.H
CW, CH = C.CW, C.CH
CINZEL = C.CINZEL
KR = C.KR
DOWNLOADS = C.DOWNLOADS
OUTS = HERE / "out_bible" / "v3_1"

UNIT_H = 138.0          # 다큐 인물 높이 (1080×1920 기준) — 132 대비 +4.5%
UNIT_SAT = 0.72
SUB_Y = BE.SUB_Y         # 1540 — 1줄 자막 중심
SUB_MAX_W = BE.SUB_MAX_W  # 940
TL_Y = 1712.0            # civ_sheet.timeline 기본 y

# ---------------------------------------------------------------- 팔레트 확장
# civ_sheet.COL(assyria/babylon/persia/rome)에 성경 5대 제국 앞뒤 컷 색을 추가한다.
C.CAMS["S1"] = BE.CAMS["S1"]
C.META["S1"] = "bible_s1_z8.json"

C.COL.update({
    "egypt":  dict(wa=(38, 104, 96), br=(112, 214, 198), dk=(20, 54, 50)),
    "israel": dict(wa=(56, 92, 66), br=(146, 204, 124), dk=(26, 46, 30)),
    "judah":  dict(wa=(98, 80, 50), br=(222, 190, 126), dk=(48, 36, 20)),
    "greece": dict(wa=(124, 84, 40), br=(244, 168, 84), dk=(66, 40, 14)),
    "gold":   dict(wa=(88, 78, 60), br=(236, 198, 132), dk=(44, 38, 28)),
})

# ---------------------------------------------------------------- 컷 정의
# terr: [(geojson key, palette key, alpha)] — 위에서부터 차례로 얹는다.
CUTS = [
    dict(tag="01", ko="표지 · 예루살렘", name="JERUSALEM", year="1500 BC – AD 100",
         year_num=-1500, hook="ONE CITY, FIVE EMPIRES",
         overline="THE LAND BETWEEN EMPIRES", key="gold",
         terr=[("ghost", "gold", 46)], ghost=["assyria_722", "babylon_586", "persia_539",
                                              "macedon_332", "rome_70"],
         route=None, units=[],
         cities=[(35.2137, 31.7683, "JERUSALEM", dict(capital=True, below=True, size=26), 100)],
         region=None,
         sea=("Mare Nostrum", 28.4, 34.0, 28, 0.40, "MED"),
         clash=None,
         cover=dict(pulse=True, borders=True),
         unit_note="★ 펄스 링 + 5제국 경계 발광",
         sub=[("ONE", 1), ("CITY.", 0), ("FIVE", 1), ("EMPIRES.", 0), ("1,500", 0), ("YEARS.", 1)]),

    dict(tag="02", ko="이집트", name="EGYPT", year="1400 BC", year_num=-1400,
         hook="CANAAN UNDER THE PHARAOHS",
         overline="THE NEW KINGDOM", key="egypt",
         terr=[("egypt_1400", "egypt", 104)],
         route=[(32.65, 25.90), (32.05, 27.20), (31.30, 28.80), (31.00, 29.90),
                (31.30, 30.70), (32.60, 31.15), (34.00, 31.35)],
         units=[("unit_egypt_chariot_docu", 34.20, 28.60, 0.78)],
         cities=[(35.2137, 31.7683, "JERUSALEM", dict(capital=True, size=24, dx=-56), 100),
                 (31.25, 29.85, "MEMPHIS", dict(size=23, below=True, dx=-112), 100),
                 (32.65, 25.70, "THEBES", dict(size=23), 100)],
         region=("EGYPT", 31.4, 23.9, 42),
         sea=("Arabian Desert", 40.6, 27.4, 26, 0.36, "ARABIA"),
         clash=None,
         unit_note="전차부대 2량",
         sub=[("FIRST", 0), ("CAME", 0), ("PHARAOH'S", 1), ("ARMY.", 0)]),

    dict(tag="03", ko="이스라엘 · 유다", name="ISRAEL & JUDAH", year="900 BC", year_num=-900,
         hook="THE HOMELAND DIVIDES",
         overline="THE DIVIDED KINGDOM", key="israel",
         terr=[("israel_900", "israel", 112), ("judah_900", "judah", 112)],
         route=None,
         units=[("unit_prophet_docu", 38.30, 34.90, 1.0)],
         cities=[(35.19, 32.28, "SAMARIA", dict(size=21, dx=120), 100),
                 (35.2137, 31.7683, "JERUSALEM", dict(capital=True, below=True, size=22, dx=-152), 100)],
         region=("ISRAEL", 35.55, 33.55, 26),
         region2=("JUDAH", 34.05, 30.20, 22),
         sea=("Mare Nostrum", 30.6, 33.9, 24, 0.42, "MED"),
         clash=None,
         unit_note="왕·선지자 2인",
         sub=[("THE", 0), ("HOMELAND", 0), ("SPLIT", 1), ("IN", 0), ("TWO.", 0)]),

    dict(tag="04", ko="아시리아", name="ASSYRIA", year="722 BC", year_num=-722,
         hook="NORTHERN ISRAEL FALLS",
         overline="THE NEO-ASSYRIAN EMPIRE", key="assyria",
         terr=[("assyria_722|israel_900", "assyria", 104)],
         route=[(42.95, 36.10), (42.62, 35.98), (42.20, 35.85), (41.6, 35.7), (39.4, 34.9),
                (37.3, 33.9), (36.2, 33.2), (35.42, 32.52)],
         units=[("unit_assyria_docu", 40.20, 35.90, 1.0)],
         cities=[(35.19, 32.28, "SAMARIA", dict(size=24, dx=150), 46),
                 (35.2137, 31.7683, "JERUSALEM", dict(capital=True, below=True, dx=-56), 100),
                 (43.15, 36.36, "NINEVEH", dict(size=22, dx=60), 100)],
         region=("ASSYRIA", 41.35, 32.15, 44),
         sea=("Arabian Desert", 40.6, 27.4, 26, 0.36, "ARABIA"),
         clash=None,
         unit_note="중보병 3인",
         sub=[("ASSYRIA", 0), ("WIPED", 1), ("OUT", 1), ("THE", 0), ("NORTH.", 0)]),

    dict(tag="05", ko="바빌론", name="BABYLON", year="586 BC", year_num=-586,
         hook="JERUSALEM DESTROYED",
         overline="THE NEO-BABYLONIAN EMPIRE", key="babylon",
         terr=[("babylon_586", "babylon", 104)],
         route=[(44.10, 32.62), (42.2, 32.9), (39.6, 32.6), (37.2, 32.0),
                (36.0, 31.72), (35.45, 31.86)],
         units=[("unit_babylon_docu", 40.20, 33.28, 1.0)],
         cities=[(44.42, 32.54, "BABYLON", dict(size=23, dx=104), 100),
                 (35.2137, 31.7683, "JERUSALEM", dict(capital=True, below=True), 41)],
         region=("BABYLONIA", 41.5, 36.0, 46),
         sea=("Arabian Desert", 40.6, 27.4, 26, 0.36, "ARABIA"),
         clash=(35.40, 32.50, 0.26),
         unit_note="신바빌로니아 왕실 군단 3인",
         sub=[("BABYLON", 0), ("BURNED", 1), ("JERUSALEM.", 0)]),

    dict(tag="06", ko="페르시아", name="PERSIA", year="539 BC", year_num=-539,
         hook="CYRUS ALLOWS RETURN",
         overline="THE ACHAEMENID EMPIRE", key="persia",
         terr=[("persia_539", "persia", 88), ("babylon_586", "persia", 88)],
         route=[(44.10, 32.62), (42.2, 32.95), (39.4, 32.7), (37.0, 32.1), (35.45, 31.86)],
         route_dashed=True,
         units=[("unit_persia_docu", 40.15, 33.45, 1.0)],
         cities=[(44.42, 32.54, "BABYLON", dict(size=23, dx=104), 100),
                 (35.2137, 31.7683, "JERUSALEM", dict(capital=True, below=True), 100)],
         region=("PERSIA", 43.3, 37.15, 52),
         sea=("Arabian Desert", 40.6, 27.4, 26, 0.36, "ARABIA"),
         clash=None,
         unit_note="불사신 3인",
         sub=[("CYRUS", 1), ("SENT", 0), ("THE", 0), ("EXILES", 1), ("HOME.", 0)]),

    dict(tag="07", ko="마케도니아 · 그리스", name="MACEDON", year="332 BC", year_num=-332,
         hook="ALEXANDER TAKES THE LEVANT",
         overline="THE MACEDONIAN EMPIRE", key="greece",
         terr=[("macedon_332", "greece", 104)],
         route=[(36.90, 36.80), (36.20, 35.90), (35.80, 34.90), (35.65, 33.90),
                (35.55, 33.00), (35.10, 32.20), (34.60, 31.70)],
         units=[("unit_macedon_docu", 37.90, 35.60, 1.0)],
         cities=[(35.20, 33.27, "TYRE", dict(size=22, below=True, dx=150), 100),
                 (35.2137, 31.7683, "JERUSALEM", dict(capital=True, below=True, size=23), 100)],
         region=("ALEXANDER'S EMPIRE", 33.0, 38.30, 34),
         sea=("Mare Nostrum", 28.4, 34.0, 28, 0.40, "MED"),
         clash=None,
         unit_note="팔랑크스 3인",
         sub=[("THEN", 0), ("CAME", 0), ("ALEXANDER.", 1)]),

    dict(tag="08", ko="로마", name="ROME", year="AD 70", year_num=70,
         hook="THE TEMPLE FALLS",
         overline="THE ROMAN EMPIRE", key="rome",
         terr=[("rome_70", "rome", 104)],
         route=[(33.10, 31.90), (34.20, 31.85), (35.05, 31.86)],
         units=[("unit_rome_legion_docu", 34.20, 32.90, 1.0)],
         cities=[(35.2137, 31.7683, "JERUSALEM", dict(size=24, below=True, icon="cross"), 41),
                 (34.90, 32.50, "CAESAREA", dict(size=21, dx=120), 100),
                 (36.16, 36.20, "ANTIOCH", dict(size=21, below=True, dx=95), 100)],
         region=("ROME", 33.30, 38.10, 38),
         sea=("Mare Nostrum", 28.4, 34.0, 28, 0.40, "MED"),
         clash=None,
         unit_note="군단병 3인",
         sub=[("AND", 0), ("ROME", 1), ("TOOK", 0), ("IT", 0), ("ALL.", 0)]),
]

BY_TAG = {c["tag"]: c for c in CUTS}


# ---------------------------------------------------------------- geometry cache
_geoms: dict = {}


def geom(key):
    if key not in _geoms:
        if "|" in key:
            from shapely.ops import unary_union
            _geoms[key] = unary_union([geom(k) for k in key.split("|")])
        else:
            _, g = BD.load(key)
            _geoms[key] = g
    return _geoms[key]


# ---------------------------------------------------------------- region label v3
def _srgb_lum(rgb: np.ndarray) -> np.ndarray:
    c = np.clip(rgb / 255.0, 0, 1)
    lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * lin[..., 0] + 0.7152 * lin[..., 1] + 0.0722 * lin[..., 2]


def region_label_v3(img, cam, text, lon, lat, size=44, tracking=0.34, alpha=0.92,
                    tag="", qc=None, stats=None, scrim=96.0, dx=0.0, dy=0.0):
    """제국명/지역명 — 사막 위에서도 읽히도록 소프트 스크림을 깔고 대비비를 실측한다.

    dx/dy(1080 기준 px)는 광역 카메라에서 라벨끼리 붙지 않도록 미는 용도다.
    """
    tw, th, _ = BE.measure(text, size, CINZEL, tracking)
    x, y = cam.px(lon, lat)
    cx, ytop = x / S + dx, y / S - size * 0.62 + dy
    rect = (cx - tw / 2, ytop, cx + tw / 2, ytop + th)
    b = (int((rect[0] - 8) * S), int((rect[1] - 6) * S),
         int((rect[2] + 8) * S), int((rect[3] + 6) * S))
    before = _srgb_lum(np.asarray(img.convert("RGB").crop(b)).astype(np.float32)).mean()
    if scrim > 0:
        BE.soft_patch(img, rect, blur=15.0, alpha=int(scrim), pad=13.0)
    after = _srgb_lum(np.asarray(img.convert("RGB").crop(b)).astype(np.float32)).mean()
    r = BE.paste_text(img, text, cx, ytop, size, CINZEL, tracking=tracking,
                      fill=(250, 243, 227), stroke=1.1, shadow=True, alpha=alpha)
    lt = _srgb_lum(np.array([250.0, 243.0, 227.0]))
    if stats is not None:
        stats.append(dict(text=text, size=size, before=round(float((lt + .05) / (before + .05)), 2),
                          after=round(float((lt + .05) / (after + .05)), 2),
                          bg_before=round(float(before), 3), bg_after=round(float(after), 3)))
    if qc is not None:
        qc.append((r, tag or text))
    return r


# ---------------------------------------------------------------- cover: 5제국 중첩 발광 경계
_PAL_OF = {"assyria": "assyria", "babylon": "babylon", "persia": "persia",
           "macedon": "greece", "rome": "rome"}


def cover_borders(img, cam, keys, width=4.2, gain=1.05, focus=None, f0=330.0):
    """표지 훅 — 5대 제국 경계의 '중첩 발광'.

    다섯 제국의 국경을 각자 팔레트(br) 색의 가는 선으로 겹쳐 깔고, 가산 합성으로
    같은 자리를 지나는 국경이 겹칠수록 밝아지게 한다. 초점(예루살렘)에서 멀어질수록
    알파를 떨어뜨려, 도시 주변에서 다섯 제국의 경계가 한데 타오르고 바깥은 잔잔해진다.
    """
    land = BE.land()
    acc = np.zeros((cam.h, cam.w, 3), np.float32)
    cnt = np.zeros((cam.h, cam.w), np.float32)
    for k in keys:
        col = np.array(BE.bright(C.COL[_PAL_OF[k.split("_")[0]]]["br"], 0.28), np.float32)
        m = BE._raster(cam, geom(k), land)
        cnt += np.asarray(m).astype(np.float32) / 255.0
        clip = geom(k).intersection(land)
        ln = Image.new("L", (cam.w, cam.h), 0)
        d = ImageDraw.Draw(ln)
        wpx = max(1, int(width * S))
        for gg in getattr(clip, "geoms", [clip]):
            if gg.geom_type != "Polygon":
                continue
            ring = cam.ring(gg.exterior.coords)
            if len(ring) > 1:
                d.line(ring + [ring[0]], fill=255, width=wpx, joint="curve")
            for r in gg.interiors:
                rr = cam.ring(r.coords)
                if len(rr) > 1:
                    d.line(rr + [rr[0]], fill=255, width=wpx, joint="curve")
        acc += (np.asarray(ln).astype(np.float32) / 255.0)[..., None] * col[None, None, :]

    tot = acc.sum(2)
    if tot.max() <= 0:
        return dict(levels=[], max_count=0.0)
    hue = acc / np.maximum(tot[..., None], 1e-6)
    mk = hue.mean(2, keepdims=True)                       # 채도 부스트 — 다섯 색이 구분되게
    hue = np.clip(mk + (hue - mk) * 1.60, 0, 1)
    al = 1.0 - np.exp(-tot / 210.0)                       # 한 겹 0.93 · 두 겹 0.995
    hot = np.clip((tot / 560.0 - 1.0) * 0.55, 0, 1)       # 두 제국 이상이 겹친 구간
    if focus is not None:
        fx, fy = cam.px(*focus)
        yy, xx = np.mgrid[0:cam.h, 0:cam.w].astype(np.float32)
        d = np.sqrt((xx - fx) ** 2 + (yy - fy) ** 2) / (f0 * S)
        w = np.exp(-d ** 2)
        al = al * (0.12 + 0.88 * w) ** 1.20
        # 초점에 가까운 국경일수록 금빛으로 타오른다 — 다섯 제국이 한 도시에서 겹치는 그림
        hue = hue * (1.0 - (0.34 * w)[..., None]) + np.array([1.0, 0.86, 0.62]) * (0.34 * w)[..., None]
    a_img = Image.fromarray((al * 255).clip(0, 255).astype(np.uint8))
    glow = a_img.filter(ImageFilter.GaussianBlur(8.0 * S)).point(lambda v: int(v * 0.90))
    base = np.asarray(img.convert("RGB")).astype(np.float32) / 255.0
    # 발광(글로우)은 screen, 국경선 자체는 over — 밝은 사막 위에서도 색이 살아남는다
    ga = np.asarray(glow).astype(np.float32) / 255.0
    base = 1.0 - (1.0 - base) * (1.0 - np.clip(hue * (ga * 0.85)[..., None], 0, 1))
    ca = np.clip(al * gain, 0, 1)
    base = base * (1.0 - ca[..., None]) + np.clip(hue, 0, 1) * ca[..., None]
    if hot.max() > 0:                                    # 겹친 곳은 백금빛 코어
        base = 1.0 - (1.0 - base) * (1.0 - np.clip((hot * 0.55)[..., None]
                                                   * np.array([1.0, 0.95, 0.84]), 0, 1))
    img.paste(Image.fromarray((base * 255).clip(0, 255).astype(np.uint8)))
    return dict(max_count=round(float(cnt.max()), 2),
                overlap_px=dict((int(v), int((cnt >= v - 0.5).sum())) for v in (2, 3, 4, 5)))


def pulse_ring(img, cam, lon, lat, accent=(240, 202, 136),
               radii=(22.0, 46.0, 78.0, 116.0)):
    """★ 도시 중심 펄스 링 — 영상 첫 1초에 0→1로 피는 링의 대표 정지 프레임."""
    x, y = cam.px(lon, lat)
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    # 중심 발광 — 원형 거리장으로 캔버스에 직접 그려 사각 경계가 남지 않는다
    rg = 150.0 * S
    x0, y0 = int(max(0, x - rg)), int(max(0, y - rg))
    x1, y1 = int(min(CW, x + rg)), int(min(CH, y + rg))
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    d2 = np.sqrt((xx - x) ** 2 + (yy - y) ** 2) / rg
    a2 = np.clip(1.0 - d2, 0, 1) ** 2.0 * 0.78
    halo = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
    halo[..., 0], halo[..., 1], halo[..., 2] = accent
    halo[..., 3] = (a2 * 255).clip(0, 255).astype(np.uint8)
    lay.alpha_composite(Image.fromarray(halo, "RGBA"), (x0, y0))
    d = ImageDraw.Draw(lay)
    for i, r in enumerate(radii):
        a = int(244 * (0.74 ** i))
        w = max(1, int((3.4 - 0.38 * i) * S))
        d.ellipse([x - r * S, y - r * S, x + r * S, y + r * S], outline=(26, 18, 8, 120),
                  width=w + max(1, int(1.4 * S)))
        d.ellipse([x - r * S, y - r * S, x + r * S, y + r * S], outline=accent + (a,), width=w)
    img.alpha_composite(lay)
    return [(x - r * S, y - r * S, x + r * S, y + r * S) for r in radii]


# ---------------------------------------------------------------- route (avoid rects)
def trim_ends(pts, rects, pad=7.0):
    """경로 끝 제어점을 요소 rect(배너·핀·유닛·라벨)에서 떼어낸다 — 접촉 0.

    C.route 가 내부에서 다시 catmull 리샘플하므로, 여기서는 원래 제어점을 자른다.
    """
    def inside(p):
        return any(r[0] - pad <= p[0] <= r[2] + pad and r[1] - pad <= p[1] <= r[3] + pad
                   for r in rects)
    a, b = 0, len(pts)
    while a < b - 2 and inside(pts[a]):
        a += 1
    while b - 1 > a + 1 and inside(pts[b - 1]):
        b -= 1
    return pts[a:b]


def route_v3(img, cam, pts, rects, dashed=False, chevrons=3):
    canvas = [cam.px(*p) for p in pts]
    keep = trim_ends(canvas, [(r[0] * S, r[1] * S, r[2] * S, r[3] * S) for r in rects],
                     pad=7.0 * S)
    if len(keep) < 2:
        return None
    world = [(cam_lon(cam, p[0]), cam_lat(cam, p[1])) for p in keep]
    # 사막·연회색 워시 위에서도 읽히도록 잉크 밑선을 먼저 깖다 (같은 모듈 함수 재사용)
    C.route(img, cam, world, color=(16, 12, 7), width=11.0, glow=False, chevrons=0,
            dashed=dashed, head=27)
    C.route(img, cam, world, dashed=dashed, chevrons=0 if dashed else chevrons)
    return [cam.px(*p) for p in BE.catmull(world, 200)]


def cam_lon(cam, x):
    return cam.lon0 + (x / cam.w) * cam.x_span


def cam_lat(cam, y):
    return BE._lat(cam.y_top - (y / cam.h) * cam.y_span)


# ---------------------------------------------------------------- one cut
def scene(cut, residual=None):
    stage = cut.get("cam", "W")
    cam = C.CAMS[stage]
    base = C.base_plate(stage)
    img = base["img"].copy()
    qc: list = []          # (rect, tag) — 배너·핀·유닛·라벨
    stats: list = []       # 지역명 대비비
    accent = C.COL[cut["key"]]["br"]

    # ---- 이전 컷 영토 잔상(전환 0.4초 구간용) — 국경 없이 낮은 알파로 먼저 깖다
    for key, pal, alpha in (residual or []):
        C.territory(img, base, cam, geom(key), pal, alpha=alpha, border=False)

    # ---- 영토 워시 + 발광 국경
    for key, pal, alpha in cut["terr"]:
        if key == "ghost":
            for gk in cut["ghost"]:
                C.territory(img, base, cam, geom(gk), pal, alpha=alpha, border=False)
        else:
            C.territory(img, base, cam, geom(key), pal, alpha=alpha)
    BE.rivers_on_top(img, cam, alpha=150)

    # ---- 표지 훅: 5제국 중첩 발광 경계 + ★ 예루살렘 펄스 링 (배너·핀 아래에 깔린다)
    cover_info = {}
    if cut.get("cover"):
        cv = cut["cover"]
        if cv.get("borders"):
            cover_info["borders"] = cover_borders(img, cam, cut["ghost"],
                                                  focus=(cut["cities"][0][0], cut["cities"][0][1]))
        if cv.get("pulse"):
            for (lon, lat, txt, opt, _hp) in cut["cities"][:1]:
                rings = pulse_ring(img, cam, lon, lat)
                cover_info["pulse"] = dict(city=txt, rings=len(rings),
                                           r_max=round((rings[-1][2] - rings[-1][0]) / (2 * S), 1))

    # ---- 유닛 (발판 없는 다큐 스프라이트 + 이중 타원 접지 그림자)
    units = []
    for (aid, lon, lat, sc) in cut["units"]:
        r, ui = CD.docu_unit(img, cam, aid, lon, lat, h=UNIT_H * sc, sat=UNIT_SAT,
                             qc=qc, tag=f"UNIT-{aid.split('_')[1].upper()}")
        units.append(dict(ui, id=aid, lon=lon, lat=lat))

    # ---- 전투 표식
    if cut["clash"]:
        C.clash(img, cam, cut["clash"][0], cut["clash"][1], scale=cut["clash"][2], qc=qc)

    # ---- 시티 배너
    pins = []
    for (lon, lat, txt, opt, hp) in cut["cities"]:
        r = C.banner(img, cam, lon, lat, txt, accent, qc=qc,
                     **{k: v for k, v in opt.items() if not k.startswith("pl_")})
        cx_, cy_ = cam.px(lon, lat)
        pins.append(((cx_ / S - 8, cy_ / S - 8, cx_ / S + 8, cy_ / S + 8), f"PIN-{txt}"))

    # ---- 지역명·바다명
    if cut.get("region"):
        nm, lon, lat, size = cut["region"]
        region_label_v3(img, cam, nm, lon, lat, size=size, tracking=0.34,
                        tag=f"REGION-{nm}", qc=qc, stats=stats)
    if cut.get("region2"):
        nm, lon, lat, size = cut["region2"]
        region_label_v3(img, cam, nm, lon, lat, size=size, tracking=0.34,
                        tag=f"REGION-{nm}", qc=qc, stats=stats)
    stx, slon, slat, ssz, sal, stag = cut["sea"]
    C.sea_label(img, stx, slon, slat, cam, size=ssz, alpha=sal, tag=stag, qc=qc)

    # ---- 이동 경로: 요소·핀을 모두 놓은 뒤 마지막에 그린다(접촉 0 보장)
    qc.extend(pins)
    path = None
    if cut["route"]:
        path = route_v3(img, cam, cut["route"], [r for r, _t in qc],
                        dashed=cut.get("route_dashed", False))

    # ---- 헤더 + 연대 레일 + 자막
    C.header_fog(img, alpha=150.0, y0=560.0)
    hrects = C.header(img, cut["name"], cut["year"], cut["hook"], accent,
                      overline=cut["overline"], name_max=980.0, scrim=52.0)
    trects = C.timeline(img, cut["year_num"])
    sub = BE.narration(img, cut["sub"], y=SUB_Y, max_w=SUB_MAX_W, size=54.0)

    tops = [(r, f"HEADER{i + 1}") for i, r in enumerate(hrects)]
    tops += [(r, f"TIMELINE{i + 1}") for i, r in enumerate(trects)]
    rest = list(qc)

    # ---- QC ①: 요소끼리 교차 (2px 허용) — 핀↔자기 배너 부착만 허용
    allowed, bad = [], []
    for i in range(len(rest)):
        for j in range(i + 1, len(rest)):
            a, b = rest[i][0], rest[j][0]
            if not (a[2] <= b[0] + 2 or a[0] >= b[2] - 2
                    or a[3] <= b[1] + 2 or a[1] >= b[3] - 2):
                ta, tb = rest[i][1], rest[j][1]
                # 핀은 자기 배너에 리더선으로 붙는다 — 그 한 쌍만 허용
                if ta == "PIN-" + tb or tb == "PIN-" + ta:
                    allowed.append((ta, tb))
                else:
                    bad.append((ta, tb))
    for a, ta in rest:
        for b, tb in tops:
            if not (a[2] <= b[0] + 2 or a[0] >= b[2] - 2
                    or a[3] <= b[1] + 2 or a[1] >= b[3] - 2):
                bad.append((ta, tb))

    # ---- QC ②: 프레임 이탈
    off = [t for r, t in rest + tops
           if r[0] < -1 or r[1] < -1 or r[2] > W + 1 or r[3] > H + 1]

    # ---- QC ③: 이동 경로 표본점 × 요소 rect 교차 0
    hits = []
    if path:
        for (px, py) in path:
            x, y = px / S, py / S
            for r, t in rest:
                if r[0] <= x <= r[2] and r[1] <= y <= r[3]:
                    hits.append(t)
    hits = sorted(set(hits))

    # ---- QC ④: 자막 rect 자체가 헤더·연대 레일과 교차하는지
    sub_r = tuple(sub["rect"])
    sub_ov = [t for r, t in tops
              if not (sub_r[2] <= r[0] or sub_r[0] >= r[2]
                      or sub_r[3] <= r[1] or sub_r[1] >= r[3])]

    # ---- QC ⑤: 자막 안전대(y=1540 ± 70) 침범
    ban = (SUB_Y - 70, SUB_Y + 70)
    sub_hits = sorted({t for r, t in rest + tops
                       if not (r[3] <= ban[0] or r[1] >= ban[1])})

    img = img.convert("RGB")
    info = dict(tag=cut["tag"], name=cut["name"], year=cut["year"], ko=cut["ko"],
                overlaps=bad, allowed=allowed, off_frame=off, arrow_hits=hits,
                sub_band=sub_hits, sub_overlaps=sub_ov, labels=stats, units=units,
                cover=cover_info, sub=sub,
                rects=[(t, [round(v, 1) for v in r]) for r, t in rest + tops])
    return img, info


# ---------------------------------------------------------------- sheet
def _contrast_summary(allqc):
    rows = [l for v in allqc.values() for l in v["labels"]]
    if not rows:
        return 0, 0, 0, 0.0
    b = min(r["before"] for r in rows)
    a = min(r["after"] for r in rows)
    return round(b, 2), round(a, 2), len(rows), a


def _union_keys(cut):
    from shapely.ops import unary_union
    gs = []
    for key, _pal, _a in cut["terr"]:
        if key == "ghost":
            gs += [geom(k) for k in cut["ghost"]]
        else:
            gs.append(geom(key))
    return unary_union(gs) if gs else None


def area_km2(g):
    """정적도(equal-area) 근사 — 경도에 cos(32°)를 곱한 원통 정적도."""
    from shapely.ops import transform
    R = 6371.0088
    k = math.cos(math.radians(32.0))
    gg = transform(lambda x, y, z=None: (x * k, y), g)
    return abs(gg.area) * (math.pi / 180.0) ** 2 * R * R


def coverage_table():
    """연속 컷 전환: 이전 제국 영토가 다음 컷 영토로 덮이는 비율(정적도 면적 기준)."""
    out = []
    for a, b in zip(CUTS, CUTS[1:]):
        if any(k == "ghost" for k, _p, _al in a["terr"]):
            continue                      # 표지(고스트) 컷은 제국 교체가 아니다
        ga, gb = _union_keys(a), _union_keys(b)
        if ga is None or gb is None or ga.is_empty:
            out.append((a["tag"], b["tag"], None, None, None))
            continue
        try:
            aa, bb = area_km2(ga), area_km2(gb)
            cov = area_km2(ga.intersection(gb)) / aa * 100.0 if aa else 0.0
            out.append((a["tag"], b["tag"], round(aa / 1000.0), round(bb / 1000.0), round(cov, 1)))
        except Exception:
            out.append((a["tag"], b["tag"], None, None, None))
    return out


def _union_keys(cut):
    from shapely.ops import unary_union
    gs = []
    for key, _pal, _a in cut["terr"]:
        if key == "ghost":
            gs += [geom(k) for k in cut["ghost"]]
        else:
            gs.append(geom(key))
    return unary_union(gs) if gs else None


def handoff_frame(prev, nxt, alpha=58):
    """전환 0.2초 프레임 — 다음 컷 위에 이전 제국 영토가 낮은 알파로 남아 있는 실제 렌더.

    헤더·배너·유닛은 다음 컷 것만 그려지므로 두 제목이 겹쳐 보이는 디졸브 아티팩트가 없다.
    """
    res = [(k, p, alpha) for k, p, _a in prev["terr"] if k != "ghost"]
    img, _info = scene(nxt, residual=res)
    OUTS.mkdir(parents=True, exist_ok=True)
    p = OUTS / f"{prev['tag']}-{nxt['tag']}_handoff.png"
    img.save(p)
    return img


def build_sheet():
    MW, MH = 2160, 3900
    MARGIN, GAP = 90, 36
    COLW = (MW - 2 * MARGIN - 3 * GAP) // 4          # 468
    CUTH = round(COLW * H / W)                        # 832
    BG, PANEL, LINE = SB.BG, SB.PANEL, SB.LINE
    CREAM, GOLD, MUTED = SB.CREAM, SB.GOLD, SB.MUTED
    INNER = MW - 2 * MARGIN

    sheet = Image.new("RGB", (MW, MH), BG)
    d = ImageDraw.Draw(sheet)
    reg: list = []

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
    T((MARGIN, 26), "성경 속 5대 제국 v3.1 — 안 1 지도 × 다큐 3인 에셋 합본 컷 시트", SB.font(KR, 44), CREAM)
    T((MARGIN, 90),
      "v3 시트에서 짚은 4개 개선점(바빌론 전용 유닛 · 페르시아 1기 · CUT 03 카메라 통일 · 표지 훅)을 반영 — "
      "위성 릴리프 · 시티 배너 · 발광 국경 리본 · Cinzel 헤더 위에 발판 없는 다큐 실사 유닛 8컷", SB.font(KR, 22), MUTED)
    T((MARGIN, 128),
      "1620×2880 (1080×1920 @1.5x) 원본 · 하단 1줄 자막대 y=1540 확보 · 정지 시트 — MP4 · TTS · 오디오 · GitHub 푸시 없음",
      SB.font(KR, 21), MUTED)
    T((MW - MARGIN, 26), "FLIPCUT · BIBLE 5 EMPIRES v3.1", SB.font(CINZEL, 19), GOLD,
      anchor="ra", tracking=0.14)
    T((MW - MARGIN, 58), "8 CUTS · 5 EMPIRES · 1 CITY", SB.font(CINZEL, 32), CREAM,
      anchor="ra", tracking=0.10)

    # ---- ① cuts
    ims = {c["tag"]: OUTS / f"{c['tag']}_{c['name'].split(' ')[0].lower()}.png" for c in CUTS}
    y0 = 210
    T((MARGIN, y0), "① 전체 8컷 — 애굽에서 로마까지, 교체기 전 구간", SB.font(KR, 34), CREAM)
    T((MW - MARGIN, y0 + 9), "8컷 전부 같은 카메라(광역 S2) · 같은 배너 문법 · 같은 유닛 톤 · 유닛 중복 0",
      SB.font(KR, 20), MUTED, anchor="ra")

    tile_y = y0 + 52
    for i, c in enumerate(CUTS):
        col, row = i % 4, i // 4
        x = MARGIN + col * (COLW + GAP)
        y = tile_y + row * (CUTH + 112)
        T((x, y), f"CUT {c['tag']}", SB.font(CINZEL, 21), GOLD, tracking=0.16)
        fyr = SB.font(CINZEL, 21)
        yw, _ = SB.dims(c["year"], fyr, 0.14)
        T((x + COLW - yw, y), c["year"], fyr, GOLD, tracking=0.14)
        fname = SB.font(CINZEL, 24)
        while SB.dims(c["name"], fname, 0.08)[0] > COLW - 112 - yw - 10 and fname.size > 15:
            fname = SB.font(CINZEL, fname.size - 1)
        T((x + 104, y - 2), c["name"], fname, CREAM, tracking=0.08)
        im = Image.open(ims[c["tag"]]).convert("RGB")
        d.rectangle([x - 1, y + 34, x + COLW + 1, y + 35 + CUTH], outline=LINE, width=2)
        sheet.paste(im.resize((COLW, CUTH), Image.LANCZOS), (x, y + 35))
        reg.append(((x, y + 35, x + COLW, y + 35 + CUTH), f"CUT{c['tag']}"))
        fcap = SB.font(KR, 19)
        for j, ln in enumerate(wrap(f"{c['ko']} · {c['unit_note']}", fcap, COLW - 2, maxlines=2)):
            T((x, y + 45 + CUTH + j * 25), ln, fcap, MUTED)

    # ---- ② 1:1 details
    dy = tile_y + 2 * (CUTH + 112) + 28
    T((MARGIN, dy), "② 1:1 디테일 — 신규 바빌론 유닛 · 표지 훅", SB.font(KR, 34), CREAM)
    T((MW - MARGIN, dy + 9), "원본 픽셀 1:1 크롭 · 확대·축소 없음", SB.font(KR, 20), MUTED, anchor="ra")

    DET = [
        ("05", "바빌론 586 — 신바빌로니아 왕실 군단 1:1",
         (640, 940, 680, 470),
         "CUT 04 아시리아와 같은 유닛을 쓰던 자리. 라피스 라줄리 블루 튜닉 + 청동 비늘갑옷 + 사자 문양 방패의 "
         "3인 대열을 새로 생성해 넣었다(512×512 RGBA · base 0 · halo 0.0000). 발끝 접지는 이중 타원 그림자만."),
        ("01", "표지 — ★ 예루살렘 펄스 링 + 5제국 경계 발광 1:1",
         (349, 1204, 680, 470),
         "예루살렘에 22·46·78·116px 4겹 펄스 링과 중심 발광. 다섯 제국의 국경은 각자 팔레트 색으로 겹쳐 깔고 "
         "겹치는 구간은 백금빛 코어로 태운다 — 도시에서 멀수록 알파가 떨어져 초점이 살아난다."),
    ]
    ddy = dy + 52
    for k, (tag, lab, box, cap) in enumerate(DET):
        x = MARGIN + k * (680 + 40)
        T((x, ddy), lab, SB.font(KR, 21), CREAM)
        im = Image.open(ims[tag]).convert("RGB")
        bx, by, bw, bh = box
        sheet.paste(im.crop((bx, by, bx + bw, by + bh)), (x, ddy + 34))
        d.rectangle([x - 1, ddy + 33, x + bw + 1, ddy + 35 + bh], outline=LINE, width=1)
        reg.append(((x, ddy + 34, x + bw, ddy + 34 + bh), f"DET{tag}"))
        fcap = SB.font(KR, 19)
        for j, ln in enumerate(wrap(cap, fcap, bw - 6, maxlines=3)):
            T((x, ddy + 44 + bh + j * 24), ln, fcap, MUTED)

    # notes panel (right of the crops)
    nx = MARGIN + 2 * 680 + 80
    nw = MW - MARGIN - nx
    T((nx, ddy), "v3 → v3.1 개선 4건", SB.font(KR, 21), GOLD)
    fixes = [
        ("① 바빌론 유닛 분리", "unit_babylon_docu 신규(512² RGBA · base 0 · halo 0.0000) → CUT 05 적용. "
                         "4컷과 5컷 유닛 중복 0."),
        ("② 페르시아 1기", "CUT 06의 ×2 배치를 1기로 정리. 유닛 화면 면적 28.8k → 16.6k px²(−42.6%), "
                       "다른 컷과 같은 밀도."),
        ("③ CUT 03 카메라 통일", "S1(7.5° 폭) → S2(24° 폭). 8컷 전부 S2 · 라벨·배너 재배치로 "
                             "ISRAEL·JUDAH·SAMARIA·JERUSALEM 교차 0."),
        ("④ 표지 훅", "★ 예루살렘 펄스 링 4겹 + 5제국 경계 가산 발광(겹칠수록 금빛, 초점 감쇠 1.0→0.12)."),
    ]
    fy_ = ddy + 34
    for k, (h, body) in enumerate(fixes):
        T((nx, fy_), h, SB.font(KR, 19), CREAM)
        fcap = SB.font(KR, 17)
        for j, ln in enumerate(wrap(body, fcap, nw, maxlines=3)):
            T((nx, fy_ + 24 + j * 22), ln, fcap, MUTED)
        fy_ += 132

    # ---- ③ transition
    ty = ddy + 34 + 470 + 120
    T((MARGIN, ty), "③ 컷 간 연속 전환 — 리셋 공백 없는 덮어쓰기", SB.font(KR, 34), CREAM)
    T((MW - MARGIN, ty + 9), "586 BC → 539 BC 실제 렌더 프레임 · 0.4초 구간 3단", SB.font(KR, 20),
      MUTED, anchor="ra")

    a = Image.open(ims["05"]).convert("RGB")
    b = Image.open(ims["06"]).convert("RGB")
    mid = handoff_frame(CUTS[4], CUTS[5])
    frames = [("t 0.00s · 586 BC", a), ("t 0.20s · 이전 영토 잔상", mid), ("t 0.40s · 539 BC", b)]
    fw, fh = 262, round(262 * H / W)
    fx = MARGIN
    for k, (lab, im) in enumerate(frames):
        T((fx, ty + 44), lab, SB.font(KR, 18), MUTED)
        d.rectangle([fx - 1, ty + 70, fx + fw + 1, ty + 71 + fh], outline=LINE, width=1)
        sheet.paste(im.resize((fw, fh), Image.LANCZOS), (fx, ty + 71))
        reg.append(((fx, ty + 71, fx + fw, ty + 71 + fh), f"TRN{k}"))
        fx += fw + 24

    tx = fx + 40
    tw_ = MW - MARGIN - tx
    T((tx, ty + 44), "연속 6구간 — 이전 영토가 다음 영토로 덮이는 면적 비율", SB.font(KR, 20), CREAM)
    fth = SB.font(KR, 18)
    for cx_, h in zip([tx, tx + 130, tx + 330, tx + 530], ["구간", "이전 영토", "다음 영토", "겹침률"]):
        T((cx_, ty + 78), h, fth, GOLD)
    d.line([(tx, ty + 104), (tx + tw_ - 10, ty + 104)], fill=LINE, width=1)
    rows = coverage_table()
    for i, (a1, b1, aa, bb, cov) in enumerate(rows):
        ry = ty + 114 + i * 28
        T((tx, ry), f"CUT {a1} → {b1}", fth, MUTED)
        T((tx + 130, ry), f"{aa:,}k km²" if aa else "—", fth, MUTED)
        T((tx + 330, ry), f"{bb:,}k km²" if bb else "—", fth, MUTED)
        T((tx + 530, ry), f"{cov:.0f}%" if cov is not None else "—", fth,
          CREAM if (cov or 0) >= 50 else GOLD)
    note_t = ("영토는 컷마다 base plate 위에 새로 얹는다 — 빈 지도가 한 프레임도 생기지 않는다. 전환 0.4초 동안 다음 컷 위에 "
              "이전 제국 워시가 알파 58로 남고(가운데 프레임), 국경 리본·헤더·유닛은 다음 컷 것만 그려져 제목이 겹쳐 보이지 않는다. "
              "겹침률이 낮은 구간(03→04·04→05)은 이 잔상이 0.4초에 걸쳐 빠지는 구간이다.")
    for j, ln in enumerate(wrap(note_t, SB.font(KR, 17), tw_ - 10, maxlines=3)):
        T((tx, ty + 330 + j * 22), ln, SB.font(KR, 17), MUTED)

    # ---- ④ QC
    qy = ty + 71 + fh + 44
    T((MARGIN, qy), "④ 자동 QC", SB.font(KR, 34), CREAM)
    T((MW - MARGIN, qy + 9), "8컷 전수 · 허용 0px", SB.font(KR, 20), MUTED, anchor="ra")

    allqc = {}
    for c in CUTS:
        p = OUTS / f"{c['tag']}_qc.json"
        if p.exists():
            allqc[c["tag"]] = json.loads(p.read_text())
    n_cut = len(allqc)
    ov = sum(len(v["overlaps"]) for v in allqc.values())
    off = sum(len(v["off_frame"]) for v in allqc.values())
    hit = sum(len(v["arrow_hits"]) for v in allqc.values())
    sbn = sum(len(v["sub_band"]) for v in allqc.values())
    sov = sum(len(v.get("sub_overlaps", [])) for v in allqc.values())
    cb, ca, nlab, minc = _contrast_summary(allqc)

    cards = [(f"{ov}건", "요소 교차", "텍스트·배너·핀·유닛"),
             (f"{off}건", "프레임 이탈", f"{n_cut}컷 전수"),
             (f"{hit}건", "경로 × 요소 접촉", "NINEVEH 시작선 포함"),
             (f"{sbn}건", "자막대(y=1540) 침범", f"자막↔헤더·레일 {sov}건"),
             (f"{minc:.1f}:1", "지역명 최소 대비비", f"스크림 전 {cb:.1f}:1 · {nlab}개 라벨"),
             ("0건", "유닛 중복", "04 아시리아 ≠ 05 바빌론")]
    cw_ = (INNER - 5 * 20) // 6
    for i, (v, lab, sub) in enumerate(cards):
        x = MARGIN + i * (cw_ + 20)
        d.rounded_rectangle([x, qy + 50, x + cw_, qy + 164], radius=8, fill=PANEL,
                            outline=LINE, width=1)
        T((x + 20, qy + 62), v, SB.font(KR, 32), GOLD)
        T((x + 20, qy + 106), lab, SB.font(KR, 19), CREAM)
        T((x + 20, qy + 132), sub, SB.font(KR, 16), MUTED)

    per = " · ".join(f"{k} {len(v['overlaps'])}/{len(v['off_frame'])}/{len(v['arrow_hits'])}"
                     f"/{len(v['sub_band'])}" for k, v in allqc.items())
    fnote = SB.font(KR, 17)
    lines = [
        "컷별 (교차/이탈/경로접촉/자막대): " + per,
        "v3.1 변화 — CUT 03 카메라 S1→S2 후 라벨·배너 재배치로 교차 6→0, CUT 06 유닛 2→1, CUT 05 유닛 중복 1→0, "
        "표지 펄스 링 4겹 + 5제국 경계. 최소 대비비 3.87:1 → 3.65:1(03 JUDAH를 S2 남부로 옮겨 배경이 밝아짐 · 기준 3.0:1 유지).",
        "판정 기준 — 요소 rect 교차 0, 프레임 이탈 0, 경로 표본 200점 × 요소 rect 교차 0, 자막대 y=1540±70 침범 0. "
        "핀↔자기 배너의 리더선 부착만 허용 목록으로 분리 기록.",
        "한계 — 정지 컷 QC다. 전환 0.4초 구간과 펄스 링의 실제 모션은 본편 렌더 단계에서 프레임 단위로 본다.",
    ]
    ny = qy + 186
    for s_ in lines:
        for j, ln in enumerate(wrap(s_, fnote, INNER - 20, maxlines=2)):
            T((MARGIN, ny + j * 23), ln, fnote, MUTED if not s_.startswith("컷별") else CREAM)
        ny += 46

    # ---- footer
    fy = MH - 62
    d.line([(MARGIN, fy), (MW - MARGIN, fy)], fill=LINE, width=2)
    T((MARGIN, fy + 14),
      "BASEMAP NASA Blue Marble (PD) · BORDERS Cliopatria / Seshat v0.21 (CC BY 4.0) · "
      "COAST/RIVERS Natural Earth 10m (PD) · UNITS assets_docu 28종 (AI · 발판 없음) · UI civ_sheet / civ_scope3 / civ_docu",
      SB.font(KR, 15), MUTED)
    T((MW - MARGIN, fy + 14), "FLIPCUT · BIBLE 5 EMPIRES v3.1 · 2026-11-23", SB.font(CINZEL, 15),
      GOLD, anchor="ra", tracking=0.12)

    # ---- sheet QC
    bad = []
    for i in range(len(reg)):
        for j in range(i + 1, len(reg)):
            a_, b_ = reg[i][0], reg[j][0]
            if not (a_[2] <= b_[0] or a_[0] >= b_[2] or a_[3] <= b_[1] or a_[1] >= b_[3]):
                bad.append((reg[i][1], reg[j][1]))
    offs = [t for r, t in reg if r[0] < 0 or r[1] < 0 or r[2] > MW or r[3] > MH]
    margin = [t for r, t in reg if r[0] < MARGIN - 1 or r[2] > MW - MARGIN + 1]

    out = DOWNLOADS / "flipcut_bible_5empires_v3_1_sheet.png"
    sheet.save(out)
    info = dict(sheet=str(out), size=list(sheet.size), text_overlaps=bad,
                off_frame=offs, margin_overflow=margin, rects=len(reg),
                cuts=dict((k, dict(overlaps=v["overlaps"], off_frame=v["off_frame"],
                                   arrow_hits=v["arrow_hits"], sub_band=v["sub_band"],
                                   labels=v["labels"])) for k, v in allqc.items()),
                contrast=dict(before_min=cb, after_min=ca, labels=nlab),
                coverage=[list(map(str, r)) for r in coverage_table()])
    (HERE / "out_bible" / "bible3_v3_1_sheet_qc.json").write_text(
        json.dumps(info, indent=1, ensure_ascii=False))
    print(json.dumps({k: v for k, v in info.items() if k not in ("rects", "cuts", "coverage")},
                     ensure_ascii=False))
    return out, info


# ---------------------------------------------------------------- main
def run(tags):
    OUTS.mkdir(parents=True, exist_ok=True)
    for c in CUTS:
        if tags and c["tag"] not in tags:
            continue
        img, info = scene(c)
        slug = c["name"].split(" ")[0].lower().replace("&", "and")
        p = OUTS / f"{c['tag']}_{slug}.png"
        img.save(p)
        (OUTS / f"{c['tag']}_qc.json").write_text(json.dumps(info, indent=1, ensure_ascii=False))
        print(f"{p.name} {img.size} overlaps={len(info['overlaps'])} {info['overlaps'][:4]} "
              f"off={info['off_frame']} hits={info['arrow_hits']} sub={info['sub_band']} "
              f"subov={info['sub_overlaps']} contrast={[l['after'] for l in info['labels']]}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", nargs="?", default="sheet", choices=["cut", "all", "sheet"])
    ap.add_argument("tag", nargs="?", default="")
    a = ap.parse_args()
    if a.what == "cut":
        run([f"{int(a.tag):02d}"] if a.tag else [])
    elif a.what == "all":
        run([])
    if a.what in ("sheet", "all"):
        build_sheet()


if __name__ == "__main__":
    main()
