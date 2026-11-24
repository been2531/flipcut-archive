#!/usr/bin/env python3
"""FlipCut · 히스기야 vs 산헤립 — 성경 스토리 6컷 정지 스토리보드 (2 KINGS 18–19, 701 BC).

"1편 = 1개 성경 이야기(요약 금지, 성경 읽듯이)" 방향의 첫 파일럿. 45초 호흡의 6컷을
한 장의 정지 시트로 만든다. MP4·TTS·GitHub 푸시 없음.

  python3 bible_story_hezekiah.py cut 1     # out_bible/hezekiah_sheet/01_*.png (1620x2880)
  python3 bible_story_hezekiah.py all       # 6컷 전체 + 컷별 QC
  python3 bible_story_hezekiah.py sheet     # downloads/flipcut_hezekiah_story_sheet.png

기존 자산 재사용 (백지 작성 금지)
  · 지도 플레이트  data/bible_mid_z8 · bible_east_z8 (NASA Blue Marble z8, BE.grade)
  · 영토·국경·배너  civ_sheet (C.territory / C.banner / C.header_fog)
  · 실사 유닛      civ_docu.docu_unit + assets_docu (발판 0)
  · 그래픽 이벤트   bible4_chapter (arrow / siege_rings / fall_mark / gold_behind / gold_front / tag)
  · 지역명         bible3_civ.region_label_v3 · pulse_ring
  · 팩트·좌표      fact_bank/biblical_facts.md §3 (라기스 31.5653/34.8492, 니네베 36.3594/43.1528)
                   geo_bank/bible/places.json (OpenBible CC BY 4.0)

이 파일이 새로 정의하는 것 (v4에 없던 것)
  ① 스토리 클럭 — 6비트 45초(8/10/9/6/6/6초) + 문장 끝 여운 0.6초.
  ② 2줄 자막 엔진 — 44~52px, 최대 폭 1000px, y=1450~1550 안전대, 단어별 금빛 강조.
  ③ 야간·새벽·성전 톤 그레이딩(night_grade / dawn_mask / dusk_grade) — 지도·유닛 위에 얹고
     UI(배너·제목·자막)는 그 뒤에 올린다.
  ④ 빛줄기(beam) — 성전 위 한 줄기.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
for p in (str(HERE), str(HERE / "assets_civ")):
    if p not in sys.path:
        sys.path.insert(0, p)

import bible_data as BD          # noqa: E402
import bible_empires as BE       # noqa: E402
import bible3_civ as B3          # noqa: E402
import bible4_chapter as B4      # noqa: E402
import civ_docu as CD            # noqa: E402
import civ_sheet as C            # noqa: E402
import civ_sheet_build as SB     # noqa: E402

S = C.S
W, H = C.W, C.H
CW, CH = C.CW, C.CH
CINZEL = C.CINZEL
KR = C.KR
DOWNLOADS = C.DOWNLOADS
OUTS = HERE / "out_bible" / "hezekiah_sheet"

UNIT_H = 132.0
UNIT_SAT = 0.72

# 자막 — 2줄 고정. 브리프: 44~52px, y=1450~1550, 하단 y≥1580 완전 비움.
SUB_Y = 1500.0
SUB_SIZES = (48.0, 44.0)
SUB_MAX_W = 970.0
BAND_LO, BAND_HI = 1450.0, 1550.0
BOTTOM = 1580.0

RED = (232, 84, 62)
EMBER = (255, 128, 62)
GOLD = (255, 214, 128)
CREAM_LINE = (247, 226, 172)
PALE = (240, 216, 178)

# ---------------------------------------------------------------- coords
JERUSALEM = (35.2342, 31.7767)
LACHISH = (34.8492, 31.5653)
NINEVEH = (43.1528, 36.3594)
SAMARIA = (35.1950, 32.2761)
# 유다 성읍 표본 (geo_bank/bible/places.json · OpenBible CC BY 4.0)
GEZER = (34.91917, 31.85917)
ADULLAM = (35.00167, 31.65167)
HEBRON = (35.10222, 31.52509)
DEBIR = (35.01485, 31.43209)
BEERSHEBA = (34.84083, 31.24472)
JERICHO = (35.44456, 31.87172)

# ---------------------------------------------------------------- cameras
# (lon0, span°, 기준 위도, 기준 y) — 6컷의 줌 리듬 11.0 → 9.6 → 6.6 → 12.0 → 11.2 → 13.4°
CAMS = {
    "H1": dict(lon0=33.05, span=5.6, lat_ref=JERUSALEM[1], y_ref=1150.0, plate="bible_mid_z8"),
    "H2": dict(lon0=32.68, span=4.4, lat_ref=JERUSALEM[1], y_ref=1120.0, plate="bible_mid_z8"),
    "H3": dict(lon0=34.00, span=3.2, lat_ref=JERUSALEM[1], y_ref=1020.0, plate="bible_mid_z8"),
    "H4": dict(lon0=32.95, span=6.2, lat_ref=JERUSALEM[1], y_ref=1180.0, plate="bible_mid_z8"),
    "H5": dict(lon0=33.05, span=5.9, lat_ref=JERUSALEM[1], y_ref=1180.0, plate="bible_mid_z8"),
    "H6": dict(lon0=31.90, span=13.4, lat_ref=JERUSALEM[1], y_ref=1250.0, plate="bible_mid_z8"),
}
for _k, _v in CAMS.items():
    C.CAMS[_k] = B4.cam_for(_v["lon0"], _v["lon0"] + _v["span"], _v["lat_ref"], _v["y_ref"])
    C.META[_k] = _v["plate"] + ".json"

# ---------------------------------------------------------------- story
CUTS = [
    dict(tag="01", t="0–8 s", dur=8.0, verse="2 KINGS 18:13", title="THE LAND SWALLOWED",
         cam="H1",
         script=("In the fourteenth year of King Hezekiah, Assyria swallowed every city in "
                 "Judah—until only Jerusalem was left."),
         lines=["In Hezekiah's fourteenth year,",
                "Assyria took all Judah but one."],
         hi={"Hezekiah's", "Assyria", "swallowed", "one"},
         beat="the invasion",
         ev="assyria_722 ∪ israel_900 ∪ judah_900 회청색 워시 · 유다 성읍 함락 X 5개 + "
            "금빛 예루살렘 링 · 해안로 진군 점선과 unit_assyria_docu 2열",
         cap="앗수르 회청색이 유다까지 덮인다. 성읍마다 붉은 X가 찍히고, 금빛 링 하나만 남는다. "
             "북쪽 해안로에서 앗수르 종대가 내려온다."),
    dict(tag="02", t="8–18 s", dur=10.0, verse="2 KINGS 18:35", title="THE MOCKERY",
         cam="H2",
         script=("At the wall, the Assyrian commander shouted: 'Has any god ever saved his "
                 "land from my hand?'"),
         lines=["At the wall, the Assyrian shouted:",
                "“Has any god saved his land?”"],
         hi={"shouted", "god", "saved"},
         beat="rabshakeh at the wall",
         ev="landmark_walled_city_docu(예루살렘) · 붉은 포위 링 2겹 + 방사 틱 · "
            "라브사게 unit_assyria_docu + 외침 호 3겹 · 종대 2열",
         cap="성곽 앞에 앗수르 사령관(라브사게)이 서고, 성벽을 향해 외침의 호가 퍼진다. "
             "성 둘레로 포위 링과 방사 틱이 조여 온다."),
    dict(tag="03", t="18–27 s", dur=9.0, verse="2 KINGS 19:14", title="THE LETTER",
         cam="H3",
         script=("Hezekiah didn't raise a sword. He tore his robe, entered the Temple, and "
                 "laid the letter before God."),
         lines=["Hezekiah tore his robe, entered",
                "the Temple, laid the letter down."],
         hi={"tore", "Temple", "letter"},
         beat="no sword",
         ev="landmark_temple_docu · dusk 감광 · 성전 위 금빛 빛줄기 1줄 · "
            "unit_prophet_docu(왕) + marker_epistle_scroll_docu(편지) · 전투 표식 0",
         cap="칼은 없다. 어두워진 지도에서 성전에만 따스한 금빛 한 줄기가 내려앉고, "
             "왕이 편지를 펴 놓는다."),
    dict(tag="04", t="27–33 s", dur=6.0, verse="2 KINGS 19:35a", title="THE NIGHT",
         cam="H4",
         script=("Night fell over the hills. One hundred and eighty-five thousand soldiers "
                 "slept outside the gates."),
         lines=["Night fell — 185,000 soldiers",
                "slept outside the gates."],
         hi={"Night", "eighty-five", "thousand", "slept"},
         beat="185,000",
         ev="지도 전체 야간 블루-다크 그레이딩 · 예루살렘 외곽 앗수르 진영 7좌 · "
            "큰 포위 링 · 금빛 도시 등 하나",
         cap="밤이 언덕을 덮는다. 성 밖에는 18만 5천이 잠들고, 성 안에는 등 하나만 남는다."),
    dict(tag="05", t="33–39 s", dur=6.0, verse="2 KINGS 19:35b", title="THE DAWN",
         cam="H5",
         script=("When morning broke, the angel of the Lord had passed—and none of them woke "
                 "up."),
         lines=["The angel of the Lord had passed —",
                "and none of them woke up."],
         hi={"dawn", "angel", "none"},
         beat="none woke up",
         ev="동쪽에서 번지는 새벽 금빛 그라데이션 · 진영 유닛 30% 잔상 + X · 포위 링 반투명 · "
            "성전 금빛 생존",
         cap="동쪽에서 새벽이 번지고, 어젯밤의 진영과 링은 반투명으로 지워진다. 성전의 빛만 남는다."),
    dict(tag="06", t="39–45 s", dur=6.0, verse="2 KINGS 19:36", title="THE RETREAT",
         cam="H6",
         script=("Sennacherib broke camp, fled back to Nineveh, and never touched the city "
                 "again."),
         lines=["Sennacherib broke camp and fled",
                "to Nineveh — and never came back."],
         hi={"Sennacherib", "Nineveh", "never"},
         beat="north-east, home",
         ev="줌아웃 13.4° · 니네베 등장 · 예루살렘→니네베 퇴각 점선 화살표 · "
            "버려진 포위 링 잔해 · 성전 금빛 여운",
         cap="산헤립은 진영을 버리고 북동쪽 니네베로 돌아간다. 예루살렘에는 금빛 여운만 남는다."),
]
BY_TAG = {c["tag"]: c for c in CUTS}


# ---------------------------------------------------------------- tone grading
def _arr(img):
    return np.asarray(img.convert("RGB")).astype(np.float32) / 255.0


def night_grade(img, amt=1.0, tint=(0.34, 0.44, 0.66), lift=(0.020, 0.030, 0.058),
                desat=0.34, gamma=1.18):
    """야간 — 채도를 낮추고 청색으로 눌러 앉힌 뒤, 달빛 쪽 명부만 살짝 살린다."""
    a = _arr(img)
    L = (a[..., 0] * 0.299 + a[..., 1] * 0.587 + a[..., 2] * 0.114)[..., None]
    a = a * (1.0 - desat) + L * desat
    out = np.power(np.clip(a, 0, 1), gamma) * np.asarray(tint, np.float32) + np.asarray(lift, np.float32)
    # 달빛 하이라이트 — 밝은 지형(사막 능선·바다)만 청백으로 뜬다
    moon = np.clip((L - 0.34) / 0.66, 0, 1) ** 2.2
    out = out + moon * np.array([0.030, 0.042, 0.070], np.float32)
    yy = np.arange(CH, dtype=np.float32)[:, None] / CH
    xx = np.arange(CW, dtype=np.float32)[None, :] / CW
    vig = 1.0 - 0.30 * np.clip(np.sqrt(((xx - 0.5) * 0.86) ** 2 + (yy - 0.52) ** 2) * 1.55, 0, 1) ** 1.7
    out = out * vig[..., None]
    blend = a * (1.0 - amt) + out * amt
    return Image.fromarray((np.clip(blend, 0, 1) * 255).astype(np.uint8), "RGB").convert("RGBA")


def dusk_grade(img, amt=1.0, tint=(0.52, 0.52, 0.66), lift=(0.012, 0.012, 0.026)):
    """성전 앞 해질녘 — 밝기는 남기고 색만 식힌다(기도의 정적)."""
    a = _arr(img)
    L = (a[..., 0] * 0.299 + a[..., 1] * 0.587 + a[..., 2] * 0.114)[..., None]
    a = a * 0.62 + L * 0.38
    out = np.power(np.clip(a, 0, 1), 1.24) * np.asarray(tint, np.float32) + np.asarray(lift, np.float32)
    yy = np.arange(CH, dtype=np.float32)[:, None] / CH
    xx = np.arange(CW, dtype=np.float32)[None, :] / CW
    vig = 1.0 - 0.42 * np.clip(np.sqrt(((xx - 0.5) * 0.9) ** 2 + (yy - 0.42) ** 2) * 1.6, 0, 1) ** 1.6
    out = out * vig[..., None]
    blend = a * (1.0 - amt) + out * amt
    return Image.fromarray((np.clip(blend, 0, 1) * 255).astype(np.uint8), "RGB").convert("RGBA")


def dawn_mask(img, amt=1.0, sun=(0.90, 0.22), warm=(1.30, 1.06, 0.72)):
    """새벽 — 동쪽(오른쪽)에서 번지는 금빛. 수평 램프 + 태양 자리 방사 + 지평선 헤이즈."""
    a = _arr(img)
    xx = np.arange(CW, dtype=np.float32)[None, :] / CW
    yy = np.arange(CH, dtype=np.float32)[:, None] / CH
    ramp = np.clip((xx - 0.04) / 0.96, 0, 1) ** 1.15
    d = np.sqrt(((xx - sun[0]) * 1.02) ** 2 + (yy - sun[1]) ** 2)
    glow = np.clip(1.0 - d / 0.70, 0, 1) ** 1.8
    m = np.clip(0.92 * ramp + 0.62 * glow, 0, 1)[..., None] * amt
    warmed = np.power(np.clip(a, 0, 1), 0.92) * np.asarray(warm, np.float32) + 0.045
    out = a * (1.0 - m) + warmed * m
    hz = np.exp(-((yy - 0.30) / 0.11) ** 2) * 0.20 * ramp
    out = out + hz[..., None] * np.array([0.34, 0.21, 0.05], np.float32)
    return Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8), "RGB").convert("RGBA")


def sun_glow(img, x=0.86, y=0.30, r=0.55, alpha=0.55):
    """새벽 해 자리 — 화면 밖 광원의 부드러운 번짐."""
    xx = np.arange(CW, dtype=np.float32)[None, :] / CW
    yy = np.arange(CH, dtype=np.float32)[:, None] / CH
    d = np.sqrt(((xx - x) * 1.0) ** 2 + (yy - y) ** 2) / r
    a = np.clip(1.0 - d, 0, 1) ** 2.4 * alpha
    h = np.zeros((CH, CW, 4), np.uint8)
    h[..., 0], h[..., 1], h[..., 2] = 255, 208, 138
    h[..., 3] = (a * 255).clip(0, 255).astype(np.uint8)
    img.alpha_composite(Image.fromarray(h, "RGBA"))


def beam(img, cam, lon, lat, w_top=70.0, w_bot=210.0, top=0.0, alpha=0.42,
         color=(255, 226, 170), qc=None, tag="BEAM"):
    """성전 위로 내려앉는 금빛 한 줄기 — 위가 좁고 아래로 퍼지는 부드러운 사다리꼴."""
    x, y = cam.px(lon, lat)
    x /= S
    y /= S
    quad = [(x - w_top, top), (x + w_top, top), (x + w_bot, y), (x - w_bot, y)]
    mask = Image.new("L", (CW, CH), 0)
    d = ImageDraw.Draw(mask)
    d.polygon([(p[0] * S, p[1] * S) for p in quad], fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(16 * S))
    arr = np.asarray(mask).astype(np.float32) / 255.0
    yy = np.arange(CH, dtype=np.float32)[:, None] / (y * S)
    fall = np.clip(0.30 + 0.85 * yy, 0, 1.0) ** 1.25          # 아래로 갈수록 짙게
    a = arr * fall * alpha
    h = np.zeros((CH, CW, 4), np.uint8)
    h[..., 0], h[..., 1], h[..., 2] = color
    h[..., 3] = (a * 255).clip(0, 255).astype(np.uint8)
    img.alpha_composite(Image.fromarray(h, "RGBA"))
    rect = (x - w_bot, top, x + w_bot, y)
    if qc is not None:
        qc.append((rect, tag))


# ---------------------------------------------------------------- subtitle (2 lines)
_words_cache: dict = {}


def _fit_lines(lines, hi):
    """44~52px 사이에서 두 줄이 최대 폭 안에 들어오는 크기를 고른다."""
    size = SUB_SIZES[0]
    while size > SUB_SIZES[1]:
        w = max(BE.measure(l, size, BE.MONT_BLACK, 0.012)[0] for l in lines)
        if w <= SUB_MAX_W:
            break
        size -= 1
    return size


def subtitle2(img, lines, hi, y=SUB_Y, alpha=1.0):
    size = _fit_lines(lines, hi)
    caph = BE.measure("H", size, BE.MONT_BLACK, 0.012)[1]
    pitch = round(size * 1.06)
    block_h = caph + (len(lines) - 1) * pitch
    top = y - block_h / 2
    gap = 0.27
    rects, widths = [], []
    for l in lines:
        ws = l.split(" ")
        total = (sum(BE.measure(w, size, BE.MONT_BLACK, 0.012)[0] for w in ws)
                 + gap * size * (len(ws) - 1))
        widths.append(total)
    # 뒤 배경 — 지도 위에서도 읽히도록 두 줄 전체에 하나의 스크림
    mw = max(widths)
    BE.soft_patch(img, (W / 2 - mw / 2 - 26, top - 12, W / 2 + mw / 2 + 26, top + block_h + 14),
                  blur=18.0, alpha=126, pad=18.0)
    for i, l in enumerate(lines):
        ws = l.split(" ")
        x = W / 2 - widths[i] / 2
        ytop = top + i * pitch
        for w in ws:
            key = w.strip(".,:;!?—“”‘’'\"").lower()
            f = ImageFont.truetype(BE.MONT_BLACK, max(6, int(size * S)))
            lay = BE.A.text_layer(w, f, 0.012 * size * S,
                                  (BE.HL if key in hi else BE.WHITE) + (255,),
                                  stroke=max(2, int(2.3 * S)), stroke_fill=(6, 8, 10, 238),
                                  shadow=((0, int(3.4 * S)), 10 * S, (0, 0, 0), 205))
            BE.A.paste_layer(img, lay, x * S - lay["ox"], ytop * S - lay["oy"], alpha)
            x += BE.measure(w, size, BE.MONT_BLACK, 0.012)[0] + gap * size
        rects.append((W / 2 - widths[i] / 2, ytop, W / 2 + widths[i] / 2, ytop + caph))
    rect = (min(r[0] for r in rects), top, max(r[2] for r in rects), top + block_h)
    return dict(rect=[round(v, 1) for v in rect], size=round(size, 1), lines=lines,
                widths=[round(v, 1) for v in widths])


# ---------------------------------------------------------------- title block
def story_head(img, cut, accent=GOLD):
    """상단 컴팩트 제목 — 성경 출처 배지 + 비트 제목 + 절 표기. 하단 스크림은 건드리지 않는다."""
    C.header_fog(img, alpha=150.0, y0=430.0, y_flat=210.0)
    rects = []
    # 배지: 2 KINGS 18–19 · 701 BC
    badge = "2 KINGS 18–19  ·  701 BC"
    bs = BE.measure(badge, 17, CINZEL, 0.26)[0]
    bw, bh = bs + 40, 34
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    bx, by = W / 2 - bw / 2, 92.0
    d.rounded_rectangle([bx * S, (by + 2) * S, (bx + bw) * S, (by + bh + 2) * S],
                        radius=4 * S, fill=(0, 0, 0, 90))
    d.rounded_rectangle([bx * S, by * S, (bx + bw) * S, (by + bh) * S], radius=4 * S,
                        fill=(14, 17, 22, 168), outline=accent + (120,), width=max(1, int(1.1 * S)))
    img.alpha_composite(lay)
    r = BE.paste_text(img, badge, W / 2, by + 8, 17, CINZEL, tracking=0.26,
                      fill=(236, 206, 158), stroke=0.7, shadow=False, alpha=0.96)
    rects.append(("BADGE", (bx, by, bx + bw, by + bh)))
    # 비트 제목
    ns = BE._fit(cut["title"], 70, CINZEL, 0.10, 940.0)
    r = BE.paste_text(img, cut["title"], W / 2, by + bh + 26, ns, CINZEL, tracking=0.10,
                      fill=(250, 243, 227), stroke=1.05, shadow=True)
    rects.append(("TITLE", r))
    # 절 표기
    r2 = BE.paste_text(img, cut["verse"], W / 2, r[3] + 10, 24, CINZEL, tracking=0.26,
                       fill=(244, 214, 158), stroke=0.8, shadow=True, alpha=0.95)
    rects.append(("VERSE", r2))
    return rects, r2[3]


# ---------------------------------------------------------------- helpers
def _deco(qc):
    return None


def march(img, cam, aids, pts, h=UNIT_H, qc=None, tag="UNIT", alpha=None):
    """종대 — 같은 스프라이트를 경로 위에 시차를 두고 세운다."""
    out = []
    for i, (aid, (lon, lat)) in enumerate(zip(aids, pts)):
        r, info = CD.docu_unit(img, cam, aid, lon, lat, h=h, sat=UNIT_SAT, qc=qc,
                               tag=f"{tag}-{i + 1}")
        out.append(r)
    return out


def fade_layer(base, draw_fn, alpha):
    """투명 레이어에 그린 뒤 알파를 곱해 얹는다 — 새벽에 지워지는 진영용."""
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    draw_fn(lay)
    a = lay.getchannel("A").point(lambda v: int(v * alpha))
    lay.putalpha(a)
    base.alpha_composite(lay)
    return lay


def xmark(img, cam, lon, lat, size=15.0, alpha=0.95, dy=0.0):
    """작은 함락 X — 도시 아이콘 없이 지점 자체에 찍는 표식."""
    B4.fall_mark(img, cam, lon, lat, dy=dy, size=size, alpha=alpha)


def camp_x(img, cam, pts, size=17.0, alpha=0.9, dy=-26.0):
    """진영 위에 찍히는 X — 새벽에 쓰러진 자리."""
    for lon, lat in pts:
        B4.fall_mark(img, cam, lon, lat, dy=dy, size=size, alpha=alpha)


def warm_pool(img, cam, lon, lat, rx=190.0, ry=70.0, alpha=0.30, color=(255, 196, 120)):
    """밤 지도에 성 하나만 남기는 빛 웅덩이 — 지면에 붙은 타원형 온기."""
    x, y = cam.px(lon, lat)
    m = Image.new("L", (CW, CH), 0)
    ImageDraw.Draw(m).ellipse([x - rx * S, y - ry * S, x + rx * S, y + ry * S], fill=255)
    arr = np.asarray(m.filter(ImageFilter.GaussianBlur(18.0 * S))).astype(np.float32) / 255.0
    h = np.zeros((CH, CW, 4), np.uint8)
    h[..., 0], h[..., 1], h[..., 2] = color
    h[..., 3] = (arr * alpha * 255).clip(0, 255).astype(np.uint8)
    img.alpha_composite(Image.fromarray(h, "RGBA"))


def ground_shadow(img, cam, lon, lat, rx=150.0, ry=26.0, alpha=0.50, dy=-6.0):
    """큰 랜드마크가 지면에 붙어 보이도록 넓고 옅은 접지 그림자를 깐다."""
    x, y = cam.px(lon, lat)
    y += dy * S
    m = Image.new("L", (CW, CH), 0)
    ImageDraw.Draw(m).ellipse([x - rx * S, y - ry * S, x + rx * S, y + ry * S], fill=255)
    m = m.filter(ImageFilter.GaussianBlur(12.0 * S))
    lay = Image.new("RGBA", (CW, CH), (10, 9, 8, 0))
    lay.putalpha(m.point(lambda v: int(v * alpha)))
    img.alpha_composite(lay)


def siege_dark(img, cam, lon, lat, rx=206.0, ry=54.0, alpha=0.55):
    """모래 위에서도 읽히도록 포위 링 밑에 까만 점선을 한 겹 깔아 준다."""
    x, y = cam.px(lon, lat)
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for k, f in enumerate((1.0, 1.42)):
        a0 = 0
        while a0 < 360:
            d.arc([x - rx * f, y - ry * f, x + rx * f, y + ry * f], a0, min(360, a0 + 8),
                  fill=(12, 8, 8, int(190 * alpha * (0.9 - 0.2 * k))),
                  width=max(2, int((6.4 - 1.6 * k) * S)))
            a0 += 14
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(1.2 * S)))
    img.alpha_composite(lay)


def fall_wash(img, cam, geom, color=(132, 40, 30), alpha=0.22):
    """함락지 — 유다 영토 위에 얇게 깔리는 핏빛 그을음(영토 워시 위, 표식 아래)."""
    mask = Image.new("L", (CW, CH), 0)
    d = ImageDraw.Draw(mask)
    for g in getattr(geom, "geoms", [geom]):
        if g.geom_type != "Polygon":
            continue
        d.polygon(cam.ring(g.exterior.coords), fill=255)
        for r in g.interiors:
            d.polygon(cam.ring(r.coords), fill=0)
    a = np.asarray(mask.filter(ImageFilter.GaussianBlur(6.0 * S))).astype(np.float32) / 255.0 * alpha
    h = np.zeros((CH, CW, 4), np.uint8)
    h[..., 0], h[..., 1], h[..., 2] = color
    h[..., 3] = (a * 255).clip(0, 255).astype(np.uint8)
    img.alpha_composite(Image.fromarray(h, "RGBA"))


# ---------------------------------------------------------------- scenes
def scene(cut):
    cam = C.CAMS[cut["cam"]]
    base = C.base_plate(cut["cam"])
    img = base["img"].copy()
    qc = []          # (rect, tag) — 텍스트·배너·유닛·랜드마크 (교차 검사)
    deco = []        # (rect, tag) — 지면 데칼(링·X·빛줄기·헤일로): 이탈·하단만 검사
    pins = []
    path = None
    accent = C.COL["assyria"]["br"]
    tag = cut["tag"]

    # ---------------- CUT 01 — 포위의 시작
    if tag == "01":
        C.territory(img, base, cam, B3.geom("assyria_722"), "assyria", alpha=112)
        C.territory(img, base, cam, B3.geom("israel_900"), "assyria", alpha=110)
        C.territory(img, base, cam, B3.geom("judah_900"), "assyria", alpha=124, border=False)
        fall_wash(img, cam, B3.geom("judah_900"), alpha=0.26)
        BE.rivers_on_top(img, cam, alpha=150)
        # 해안로 진군 — 점선이 성읍 클러스터로 내려온다
        adv = [(35.10, 33.62), (34.98, 33.10), (34.86, 32.52), (34.86, 31.98), (34.86, 31.66)]
        path = B4.arrow(img, cam, adv, color=PALE, width=5.2, dashed=True, alpha=0.94)
        # 제국의 물결 — 사막을 가로질러 남서로 번지는 세 갈래
        for k, (c0, c1, c2) in enumerate((
                ((37.55, 33.60), (36.60, 32.70), (35.70, 32.05)),
                ((38.35, 32.95), (37.30, 32.05), (36.25, 31.45)),
                ((38.80, 32.20), (37.85, 31.35), (36.80, 30.90)))):
            B4.arrow(img, cam, [c0, c1, c2], color=(212, 204, 222), width=5.2, dashed=True,
                     chevrons=2, head=21, alpha=0.64 - 0.06 * k)
        march(img, cam, ["unit_assyria_docu", "unit_assyria_docu"],
              [(34.97, 32.94), (34.83, 32.58)], h=148.0, qc=qc, tag="UNIT-ASSYRIA")
        # 성읍 함락 X — 예루살렘을 둘러싼 붉은 별자리
        for p in (LACHISH, GEZER, ADULLAM, HEBRON, DEBIR, BEERSHEBA):
            xmark(img, cam, p[0], p[1], size=20.0, alpha=0.97)
            xx, yy = cam.px(*p)
            deco.append(((xx / S - 20, yy / S - 20, xx / S + 20, yy / S + 20), "DECO-X"))
        # 살아남은 하나 — 금빛 링
        for r in B3.pulse_ring(img, cam, JERUSALEM[0], JERUSALEM[1],
                               radii=(22.0, 36.0, 52.0, 72.0)):
            deco.append(((r[0] / S, r[1] / S, r[2] / S, r[3] / S), "DECO-RING"))
        x, y = cam.px(*JERUSALEM)
        pins.append(((x / S - 9, y / S - 9, x / S + 9, y / S + 9), "PIN-JERUSALEM"))
        C.banner(img, cam, JERUSALEM[0], JERUSALEM[1], "JERUSALEM", accent, capital=True,
                 size=23, dx=150, tag="JERUSALEM", qc=qc)
        C.banner(img, cam, LACHISH[0], LACHISH[1], "LACHISH", (226, 130, 108), size=19,
                 below=True, dx=-150, tag="LACHISH", qc=qc)
        qc[-1] = (qc[-1][0], "SITE-LACHISH")
        B4.tag(img, "46 CITIES TAKEN", 36.18, 31.62, cam, size=17.0, accent=RED, qc=qc)
        qc[-1] = (qc[-1][0], "TAG-46")
        B3.region_label_v3(img, cam, "JUDAH", 34.48, 30.92, size=30, tracking=0.34,
                           tag="REGION-JUDAH", qc=qc, scrim=72.0, alpha=0.86)
        C.sea_label(img, "Mediterranean", 33.70, 33.30, cam, size=23, alpha=0.44,
                    tag="SEA", qc=qc)

    # ---------------- CUT 02 — 성벽 앞 조롱
    if tag == "02":
        C.territory(img, base, cam, B3.geom("assyria_722"), "assyria", alpha=104)
        C.territory(img, base, cam, B3.geom("israel_900"), "assyria", alpha=108)
        C.territory(img, base, cam, B3.geom("judah_900"), "assyria", alpha=86)
        BE.rivers_on_top(img, cam, alpha=150)
        siege_dark(img, cam, JERUSALEM[0], JERUSALEM[1], rx=236.0, ry=64.0, alpha=0.66)
        B4.siege_rings(img, cam, JERUSALEM[0], JERUSALEM[1], rx=236.0, ry=64.0, alpha=1.0)
        xx, yy = cam.px(*JERUSALEM)
        deco.append(((xx / S - 248, yy / S - 74, xx / S + 248, yy / S + 74), "DECO-RING"))
        ground_shadow(img, cam, JERUSALEM[0], JERUSALEM[1], rx=112.0, ry=19.0, alpha=0.54)
        CD.docu_unit(img, cam, "landmark_walled_city_docu", JERUSALEM[0], JERUSALEM[1],
                     h=138.0, sat=UNIT_SAT, qc=qc, tag="CITY-JERUSALEM")
        # 종대 — 남서쪽 평야에서 성벽으로 올라온다
        march(img, cam, ["unit_assyria_docu"] * 3,
              [(34.96, 31.30), (35.19, 31.30), (35.42, 31.31)], h=104.0, qc=qc, tag="UNIT-HOST")
        # 라브사게 — 성문 아래
        CD.docu_unit(img, cam, "unit_assyria_docu", 35.62, 31.22, h=126.0,
                     sat=UNIT_SAT, qc=qc, tag="UNIT-RABSHAKEH")
        for i, (sl, sa) in enumerate(zip(((35.56, 31.42), (35.52, 31.52), (35.48, 31.62)),
                                         (0.88, 0.62, 0.40))):
            x2, y2 = cam.px(sl[0], sl[1])
            lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
            d = ImageDraw.Draw(lay)
            for k in range(3):
                rr = (26 + 20 * k) * S
                d.arc([x2 - rr, y2 - rr * 0.9, x2 + rr, y2 + rr * 0.9], 118 + i * 5, 248 + i * 5,
                      fill=(24, 8, 6, int(150 * sa)), width=max(2, int((6.0 - 1.2 * k) * S)))
                d.arc([x2 - rr, y2 - rr * 0.9, x2 + rr, y2 + rr * 0.9], 118 + i * 5, 248 + i * 5,
                      fill=(255, 196, 156, int(230 * sa)), width=max(2, int((3.0 - 0.6 * k) * S)))
            img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(1.2 * S)))
        pins.append(((xx / S - 9, yy / S - 9, x / S + 9 if False else xx / S + 9, yy / S + 9),
                     "PIN-JERUSALEM"))
        C.banner(img, cam, JERUSALEM[0], JERUSALEM[1], "JERUSALEM", accent, capital=True,
                 size=23, below=True, dx=284, tag="JERUSALEM", qc=qc)
        B4.tag(img, "RABSHAKEH", 35.58, 31.02, cam, size=16.0, accent=(255, 172, 146), qc=qc)
        qc[-1] = (qc[-1][0], "TAG-RABSHAKEH")
        B3.region_label_v3(img, cam, "JUDAH", 34.42, 30.98, size=30, tracking=0.34,
                           tag="REGION-JUDAH", qc=qc, scrim=70.0, alpha=0.84)
        C.sea_label(img, "Mediterranean", 33.66, 32.56, cam, size=22, alpha=0.44,
                    tag="SEA", qc=qc)

    # ---------------- CUT 03 — 성전의 침묵
    if tag == "03":
        C.territory(img, base, cam, B3.geom("assyria_722"), "assyria", alpha=92, border=False)
        C.territory(img, base, cam, B3.geom("judah_900"), "assyria", alpha=58, border=False)
        BE.rivers_on_top(img, cam, alpha=120)
        img = dusk_grade(img, amt=0.96)
        # 빛줄기 → 성전 → 왕 → 편지 (아래로 갈수록 앞)
        beam(img, cam, JERUSALEM[0], JERUSALEM[1] + 0.07, w_top=58.0, w_bot=208.0,
             top=0.0, alpha=0.62, qc=deco, tag="DECO-BEAM")
        B4.gold_behind(img, cam, JERUSALEM[0], JERUSALEM[1], r=250.0, alpha=0.80, dy=-110)
        xx, yy = cam.px(*JERUSALEM)
        deco.append(((xx / S - 260, yy / S - 360, xx / S + 260, yy / S + 40), "DECO-HALO"))
        ground_shadow(img, cam, JERUSALEM[0], JERUSALEM[1], rx=210.0, ry=30.0, alpha=0.46)
        CD.docu_unit(img, cam, "landmark_temple_docu", JERUSALEM[0], JERUSALEM[1],
                     h=278.0, sat=UNIT_SAT, qc=qc, tag="TEMPLE")
        B4.gold_front(img, cam, JERUSALEM[0], JERUSALEM[1], alpha=0.92, dy=-54)
        CD.docu_unit(img, cam, "unit_prophet_docu", 35.14, 31.63, h=132.0, sat=UNIT_SAT,
                     qc=qc, tag="UNIT-HEZEKIAH")
        CD.docu_unit(img, cam, "marker_epistle_scroll_docu", 35.00, 31.585, h=70.0,
                     sat=UNIT_SAT, qc=qc, tag="PROP-LETTER")
        pins.append(((xx / S - 9, yy / S - 9, xx / S + 9, yy / S + 9), "PIN-JERUSALEM"))
        C.banner(img, cam, JERUSALEM[0], JERUSALEM[1], "JERUSALEM", GOLD, capital=True,
                 size=23, below=True, dx=284, tag="JERUSALEM", qc=qc)
        B4.tag(img, "THE LETTER", 34.52, 31.34, cam, size=16.0, accent=GOLD, qc=qc)
        qc[-1] = (qc[-1][0], "TAG-LETTER")
        B3.region_label_v3(img, cam, "JUDAH", 34.86, 30.96, size=30, tracking=0.34,
                           tag="REGION-JUDAH", qc=qc, scrim=54.0, alpha=0.72)

    # ---------------- CUT 04 — 그날 밤의 진영
    if tag == "04":
        C.territory(img, base, cam, B3.geom("assyria_722"), "assyria", alpha=100)
        C.territory(img, base, cam, B3.geom("israel_900"), "assyria", alpha=104)
        C.territory(img, base, cam, B3.geom("judah_900"), "assyria", alpha=88)
        BE.rivers_on_top(img, cam, alpha=138)
        camp = [(35.75, 31.95), (35.82, 31.55), (35.25, 31.20), (34.72, 31.34),
                (34.96, 32.22), (35.56, 32.36), (35.30, 31.78)]
        march(img, cam, ["unit_assyria_docu"] * len(camp), camp, h=94.0, qc=qc, tag="UNIT-CAMP")
        B4.siege_rings(img, cam, JERUSALEM[0], JERUSALEM[1], rx=218.0, ry=56.0, alpha=0.76)
        xx, yy = cam.px(*JERUSALEM)
        deco.append(((xx / S - 230, yy / S - 72, xx / S + 230, yy / S + 72), "DECO-RING"))
        img = night_grade(img, amt=0.96)
        # 밤에도 살아 있는 하나 — 도시의 등
        for r in B3.pulse_ring(img, cam, JERUSALEM[0], JERUSALEM[1],
                               radii=(18.0, 34.0, 56.0, 84.0), accent=(255, 214, 150)):
            deco.append(((r[0] / S, r[1] / S, r[2] / S, r[3] / S), "DECO-RING"))
        warm_pool(img, cam, JERUSALEM[0], JERUSALEM[1], rx=190.0, ry=70.0, alpha=0.30)
        B4.gold_behind(img, cam, JERUSALEM[0], JERUSALEM[1], r=112.0, alpha=0.70, dy=-20)
        CD.docu_unit(img, cam, "landmark_temple_docu", JERUSALEM[0], JERUSALEM[1],
                     h=78.0, sat=UNIT_SAT, qc=qc, tag="TEMPLE")
        pins.append(((xx / S - 9, yy / S - 9, xx / S + 9, yy / S + 9), "PIN-JERUSALEM"))
        C.banner(img, cam, JERUSALEM[0], JERUSALEM[1], "JERUSALEM", (232, 200, 150), capital=True,
                 size=22, dx=-176, tag="JERUSALEM", qc=qc)
        B4.tag(img, "185,000", 34.02, 30.96, cam, size=27.0, accent=(232, 196, 146), qc=qc)
        qc[-1] = (qc[-1][0], "TAG-185K")

    # ---------------- CUT 05 — 새벽의 반전
    if tag == "05":
        C.territory(img, base, cam, B3.geom("assyria_722"), "assyria", alpha=100)
        C.territory(img, base, cam, B3.geom("israel_900"), "assyria", alpha=104)
        C.territory(img, base, cam, B3.geom("judah_900"), "assyria", alpha=88)
        BE.rivers_on_top(img, cam, alpha=138)
        camp = [(35.74, 31.94), (35.81, 31.54), (35.24, 31.20), (34.72, 31.34),
                (34.95, 32.21), (35.55, 32.35), (35.29, 31.77)]
        fade_layer(img, lambda l: [CD.docu_unit(l, cam, "unit_assyria_docu", p[0], p[1],
                                               h=94.0, sat=UNIT_SAT) for p in camp], 0.62)
        B4.siege_rings(img, cam, JERUSALEM[0], JERUSALEM[1], rx=216.0, ry=55.0, alpha=0.30)
        xx, yy = cam.px(*JERUSALEM)
        deco.append(((xx / S - 228, yy / S - 70, xx / S + 228, yy / S + 70), "DECO-RING"))
        img = night_grade(img, amt=0.30, tint=(0.66, 0.70, 0.86), lift=(0.050, 0.046, 0.062))
        img = dawn_mask(img, amt=1.0, sun=(0.90, 0.22))
        sun_glow(img, x=0.90, y=0.20, r=0.66, alpha=0.42)
        camp_x(img, cam, camp, size=16.0, alpha=0.80, dy=-52)
        for p in camp:
            cx2, cy2 = cam.px(*p)
            deco.append(((cx2 / S - 15, cy2 / S - 56, cx2 / S + 15, cy2 / S - 26), "DECO-X"))
        for r in B3.pulse_ring(img, cam, JERUSALEM[0], JERUSALEM[1],
                               radii=(18.0, 34.0, 56.0, 84.0), accent=(255, 226, 170)):
            deco.append(((r[0] / S, r[1] / S, r[2] / S, r[3] / S), "DECO-RING"))
        B4.gold_behind(img, cam, JERUSALEM[0], JERUSALEM[1], r=150.0, alpha=0.78, dy=-36)
        CD.docu_unit(img, cam, "landmark_temple_docu", JERUSALEM[0], JERUSALEM[1],
                     h=92.0, sat=UNIT_SAT, qc=qc, tag="TEMPLE")
        B4.gold_front(img, cam, JERUSALEM[0], JERUSALEM[1], alpha=0.95, dy=-26)
        pins.append(((xx / S - 9, yy / S - 9, xx / S + 9, yy / S + 9), "PIN-JERUSALEM"))
        C.banner(img, cam, JERUSALEM[0], JERUSALEM[1], "JERUSALEM", (248, 222, 176), capital=True,
                 size=22, dx=-186, tag="JERUSALEM", qc=qc)

    # ---------------- CUT 06 — 니네베로 퇴각
    if tag == "06":
        C.territory(img, base, cam, B3.geom("assyria_722"), "assyria", alpha=94)
        C.territory(img, base, cam, B3.geom("israel_900"), "assyria", alpha=98)
        C.territory(img, base, cam, B3.geom("judah_900"), "assyria", alpha=46)
        BE.rivers_on_top(img, cam, alpha=148)
        B4.siege_rings(img, cam, JERUSALEM[0], JERUSALEM[1], rx=86.0, ry=22.0, alpha=0.34)
        xx, yy = cam.px(*JERUSALEM)
        deco.append(((xx / S - 98, yy / S - 34, xx / S + 98, yy / S + 34), "DECO-RING"))
        retreat = [(35.48, 32.02), (36.30, 32.92), (37.40, 33.52), (38.90, 34.42),
                   (40.60, 35.42), (42.10, 36.10), (42.86, 36.29)]
        B4.tag(img, "THE RETREAT", 38.62, 35.12, cam, size=18.0, accent=(240, 216, 180), qc=qc)
        qc[-1] = (qc[-1][0], "TAG-RETREAT")
        B4.gold_behind(img, cam, JERUSALEM[0], JERUSALEM[1], r=126.0, alpha=0.66, dy=-28)
        CD.docu_unit(img, cam, "landmark_temple_docu", JERUSALEM[0], JERUSALEM[1],
                     h=66.0, sat=UNIT_SAT, qc=qc, tag="TEMPLE")
        B4.gold_front(img, cam, JERUSALEM[0], JERUSALEM[1], alpha=0.86, dy=-18)
        pins.append(((xx / S - 9, yy / S - 9, xx / S + 9, yy / S + 9), "PIN-JERUSALEM"))
        C.banner(img, cam, JERUSALEM[0], JERUSALEM[1], "JERUSALEM", (240, 206, 154), capital=True,
                 size=21, dx=196, tag="JERUSALEM", qc=qc)
        C.banner(img, cam, NINEVEH[0], NINEVEH[1], "NINEVEH", accent, capital=True,
                 size=21, dx=-96, tag="NINEVEH", qc=qc)
        B3.region_label_v3(img, cam, "ASSYRIA", 40.10, 33.30, size=34, tracking=0.34,
                           tag="REGION-ASSYRIA", qc=qc, scrim=70.0)
        B3.region_label_v3(img, cam, "JUDAH", 34.05, 30.55, size=28, tracking=0.34,
                           tag="REGION-JUDAH", qc=qc, scrim=54.0, alpha=0.80)
        path = B4.arrow(img, cam, retreat, color=(246, 222, 176), width=7.2, dashed=True,
                        chevrons=4, head=28, alpha=1.0, rects=qc)
        qc.append((qc[-1][0], qc[-1][1])) if False else None

    # ---------------- 제목 + 자막
    hr, head_bot = story_head(img, cut)
    sub = subtitle2(img, cut["lines"], cut["hi"])

    img = img.convert("RGB") if img.mode != "RGB" else img

    # ---------------- QC
    rest = list(qc)
    allowed, bad = [], []
    for i in range(len(rest)):
        for j in range(i + 1, len(rest)):
            a, b = rest[i][0], rest[j][0]
            if not _hit(a, b):
                continue
            ta, tb = rest[i][1], rest[j][1]
            if ta == "PIN-" + tb or tb == "PIN-" + ta:
                allowed.append((ta, tb))
            elif (ta.startswith("PIN-") and tb.startswith(("CITY-", "TEMPLE"))) or \
                    (tb.startswith("PIN-") and ta.startswith(("CITY-", "TEMPLE"))):
                allowed.append((ta, tb))
            elif ta.startswith("UNIT-") and tb.startswith("UNIT-"):
                allowed.append((ta, tb))          # 종대·진영은 서로 겹쳐 선다
            elif (ta.startswith("UNIT-") and tb.startswith(("CITY-", "TEMPLE"))) or \
                    (tb.startswith("UNIT-") and ta.startswith(("CITY-", "TEMPLE"))):
                allowed.append((ta, tb))          # 성벽·성전 앞에 선 인물
            elif (ta.startswith("PROP-") and tb.startswith(("UNIT-", "TEMPLE"))) or \
                    (tb.startswith("PROP-") and ta.startswith(("UNIT-", "TEMPLE"))):
                allowed.append((ta, tb))          # 성전 섬돌에 놓인 편지 — 의도된 부착
            else:
                bad.append((ta, tb))
    tops = [(r, t) for t, r in hr]
    for a, ta in rest:
        for b, tb in tops:
            if _hit(a, b):
                bad.append((ta, tb))
    off = [t for r, t in rest + tops + deco
           if r[0] < -1 or r[1] < -1 or r[2] > W + 1 or r[3] > H + 1]
    hits = []
    if path:
        for (px_, py_) in path:
            x, y = px_ / S, py_ / S
            for r, t in rest:
                if t.startswith("UNIT-"):
                    continue                      # 행군 종대는 경로 위에 선다
                if r[0] <= x <= r[2] and r[1] <= y <= r[3]:
                    hits.append(t)
    hits = sorted(set(hits))
    sub_r = sub["rect"]
    in_band = sub_r[1] >= BAND_LO - 8 and sub_r[3] <= BAND_HI + 14
    band_hits = sorted({t for r, t in rest + tops if not (r[3] <= BAND_LO - 60 or r[1] >= BAND_HI + 40)})
    bottom_hits = sorted({t for r, t in rest + tops + deco if r[3] >= BOTTOM})
    info = dict(cut=cut["tag"], t=cut["t"], verse=cut["verse"], title=cut["title"],
                cam=dict(name=cut["cam"], span=CAMS[cut["cam"]]["span"],
                         lon0=CAMS[cut["cam"]]["lon0"],
                         lon1=round(CAMS[cut["cam"]]["lon0"] + CAMS[cut["cam"]]["span"], 2),
                         top_lat=round(cam.top_lat, 2), bottom_lat=round(cam.lat_bottom(), 2),
                         plate=CAMS[cut["cam"]]["plate"]),
                ev=cut["ev"], narration=cut["lines"], script=cut["script"],
                sub=sub, overlaps=bad, allowed=allowed, off_frame=off, arrow_hits=hits,
                band_hits=band_hits, bottom_hits=bottom_hits, in_band=in_band,
                head_bottom=round(head_bot, 1),
                rects=[(t, [round(v, 1) for v in r]) for r, t in rest],
                deco_rects=[(t, [round(v, 1) for v in r]) for r, t in deco])
    return img, info


def _hit(a, b, pad=2.0):
    return not (a[2] <= b[0] + pad or a[0] >= b[2] - pad or
                a[3] <= b[1] + pad or a[1] >= b[3] - pad)


# ---------------------------------------------------------------- run
def run(keys=None):
    OUTS.mkdir(parents=True, exist_ok=True)
    allqc = {}
    for cut in CUTS:
        if keys and cut["tag"] not in keys:
            continue
        img, info = scene(cut)
        img.save(OUTS / f"{cut['tag']}_{cut['title'].lower().replace(' ', '_')}.png")
        (OUTS / f"{cut['tag']}_qc.json").write_text(json.dumps(info, indent=1, ensure_ascii=False))
        allqc[cut["tag"]] = info
        print(cut["tag"], "ov", info["overlaps"], "off", info["off_frame"],
              "hit", info["arrow_hits"], "band", info["band_hits"],
              "bot", info["bottom_hits"], "sub", info["sub"]["size"], info["sub"]["rect"])
    return allqc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", nargs="?", default="all", choices=["cut", "all", "sheet"])
    ap.add_argument("tag", nargs="?", default="")
    a = ap.parse_args()
    if a.what == "cut":
        run([a.tag.zfill(2)])
    elif a.what == "all":
        run(None)
    else:
        import bible_story_hezekiah_sheet as SH
        SH.main()


if __name__ == "__main__":
    main()
