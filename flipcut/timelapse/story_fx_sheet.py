#!/usr/bin/env python3
"""FlipCut · 공용 서사 효과 6종 비교 시트 — story_fx.py 드라이버.

실제 성경 스토리 컷 배경(지도 플레이트 + 도시 배너 + 다큐 유닛 + 1줄 자막) 위에
story_fx의 6종 효과를 **시작 t=0.10 vs 절정 t=0.75**로 얹어 나란히 비교한다.

  python3 story_fx_sheet.py            # 13프레임 + 디테일 + 시트 + QC
  python3 story_fx_sheet.py --quick    # 프레임만(시트 생략)

출력
  work/timelapse/out_fx_preview/fx{1..6}_{state}.jpg / detail_*.png / story_fx_qc.json
  downloads/flipcut_story_fx_sheet.png

정지 시트만 — MP4 렌더 · TTS · GitHub 푸시 없음.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
for p in (str(HERE), str(HERE / "assets_civ")):
    if p not in sys.path:
        sys.path.insert(0, p)

import bible_empires as BE          # noqa: E402
import civ_docu as CD               # noqa: E402
import civ_sheet as C               # noqa: E402
import civ_sheet_build as SB        # noqa: E402
import story_fx as FX               # noqa: E402

S = C.S
W, H = C.W, C.H
CW, CH = C.CW, C.CH
CINZEL = C.CINZEL
KR = C.KR
DOWNLOADS = C.DOWNLOADS
OUTS = HERE / "out_fx_preview"
OUTS.mkdir(parents=True, exist_ok=True)

SUB_Y = 1500.0
JLM = (35.2342, 31.7767)
LACHISH = (34.89, 31.56)
NINEVEH = (43.1528, 36.3594)


# ---------------------------------------------------------------- camera helper
def cam_for(lon0, lon1, lat_ref, y_ref):
    span = (lon1 - lon0) * CH / CW
    top = BE._lat(BE._merc(lat_ref) + y_ref * S / CH * span)
    return BE.Cam(lon0, lon1, top, w=CW, h=CH)


CAM = {
    "dawn":  (cam_for(31.8, 41.8, 31.9, 980), "bible_mid_z8"),
    "temple": (BE.CAMS["S1"], "bible_s1_z8"),
    "siege": (cam_for(32.2, 38.2, 31.70, 900), "bible_mid_z8"),
    "fire":  (cam_for(32.7, 39.7, 31.55, 940), "bible_mid_z8"),
    "storm": (BE.Cam(24.0, 36.0, 42.05, w=CW, h=CH), "bible_med_z8"),
    "part":  (cam_for(31.5, 36.7, 27.42, 900), "bible_mid_z8"),
}
_PLATE: dict = {}


def plate(name: str):
    if name in _PLATE:
        return _PLATE[name]
    cam, meta_file = CAM[name]
    meta = json.loads((HERE / "data" / (meta_file if meta_file.endswith(".json") else meta_file + ".json")).read_text())
    raw = BE.plate_crop(meta, cam)
    lm = BE.land_mask(cam)
    img = BE.grade(raw, lm).convert("RGBA")
    _PLATE[name] = img
    return img


def px(name: str, lonlat):
    cam = CAM[name][0]
    x, y = cam.px(*lonlat)
    return x / S, y / S


# ---------------------------------------------------------------- scene furniture
def overline(img, text, x=92.0, y=118.0, accent=(236, 198, 132), size=21.0, anchor="left"):
    """상단 성경 출처 — 얇은 금빛 규칙선 + 스몰캡."""
    tw = len(text) * size * 0.80 + 4
    x0 = x if anchor == "left" else x - tw
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rectangle([x0 * S, (y + 2) * S, (x0 + 3.4) * S, (y + size * 1.22) * S], fill=accent + (235,))
    img.alpha_composite(lay)
    FX._draw_text(img, text, x0 + 14, y, size, CINZEL, (244, 236, 218), S,
                  tracking=0.18, alpha=0.96, stroke=0.7)
    return (x0 - 4, y - 4, x0 + 14 + tw, y + size * 1.35)


def bottom_scrim(img, y0=1420.0, y1=1566.0, alpha=0.88):
    """하단 UI 안전대 스크림 — 베이스의 일부. 효과가 y≥1580을 건드리지 않아도 이음매가 안 보인다."""
    h = img.height
    k = img.width / 1080.0
    m = np.zeros((h, 1), np.float32)
    a0, a1, s1 = int(y0 * k), int(y1 * k), int(1580 * k)
    m[:a0, 0] = 0.0
    m[a0:a1, 0] = np.linspace(0.0, alpha, max(1, a1 - a0))
    m[a1:, 0] = alpha
    lay = np.zeros((h, img.width, 4), np.uint8)
    lay[..., 0], lay[..., 1], lay[..., 2] = 7, 9, 13
    lay[..., 3] = (m * np.ones((1, img.width), np.float32) * 255).clip(0, 255).astype(np.uint8)
    img.alpha_composite(Image.fromarray(lay, "RGBA"))
    return img


def scene_map(name: str, units=(), tower=None):
    """지도 + 유닛(그래픽 층). 텍스트는 없다 — 효과가 이 위에 깔리고 라벨이 마지막에 얹힌다."""
    img = plate(name).copy()
    cam = CAM[name][0]
    rects: list = []
    for (aid, lon, lat, hgt, tag) in units:
        CD.docu_unit(img, cam, aid, lon, lat, h=hgt, sat=0.72, qc=rects, tag=tag)
    if tower:
        aid, lon, lat, hgt, tag = tower
        CD.docu_unit(img, cam, aid, lon, lat, h=hgt, sat=0.72, qc=rects, tag=tag)
    bottom_scrim(img)
    return img, rects


def paint_labels(img, name, subtitle=None, banner=None, src=None, anchor="left"):
    """텍스트 층 — 효과 위에 마지막으로 얹는다(배너·출처·1줄 자막). rects 반환."""
    cam = CAM[name][0]
    ui: list = []
    if banner:
        for (lon, lat, txt, opt, tag) in banner:
            C.banner(img, cam, lon, lat, txt, opt.pop("accent", (236, 198, 132)),
                     qc=ui, tag=tag, **opt)
    if src:
        x = 92.0 if anchor == "left" else 988.0
        ui.append((overline(img, src, x=x, anchor=anchor), "SRC"))
    if subtitle:
        sub = BE.narration(img, subtitle, y=SUB_Y, max_w=980, size=52.0)
        ui.append((tuple(sub["rect"]), "SUB"))
    return ui


# ---------------------------------------------------------------- frames
def apply(fx: str, img: Image.Image, side: str, state: str, **kw):
    info: dict = {}
    before = img.copy()
    if fx == "day_night_dawn":
        t = {"a": 0.10, "b": 0.44, "c": 0.72}[state]
        FX.fx_day_night_dawn(img, t, info=info)
    elif fx == "prayer_pillar_beam":
        FX.fx_prayer_pillar_beam(img, kw["x"], kw["y"], 0.10 if side == "before" else 0.75, info=info)
    elif fx == "siege_pulse_breach":
        FX.fx_siege_pulse_breach(img, kw["x"], kw["y"], kw["radius"],
                                 kw.get("t_before", 0.10) if side == "before" else 0.75, info=info)
    elif fx == "fire_smoke":
        FX.fx_fire_smoke(img, kw["x"], kw["y"], 0.10 if side == "before" else 0.75, info=info,
                         scale=kw.get("scale", 1.0), wind=kw.get("wind", 1.0))
    elif fx == "storm":
        FX.fx_storm_sea_part(img, kw["pts"], 0.10 if side == "before" else 0.75, mode="storm",
                             info=info)
    elif fx == "part":
        FX.fx_storm_sea_part(img, kw["pts"], 0.10 if side == "before" else 0.90, mode="part",
                             width=kw.get("width", 74.0), info=info,
                             water_mask=kw.get("water_mask"))
    elif fx == "callout_parchment":
        FX.fx_scroll_callout(img, kw["x"], kw["y"], kw["speaker"], kw["quote"],
                             0.10 if side == "before" else 0.75, info=info,
                             preset="parchment", avoid=kw["avoid"], source=kw["source"],
                             max_w=560, quote_size=39.0)
    elif fx == "callout_dark":
        FX.fx_scroll_callout(img, kw["x"], kw["y"], kw["speaker"], kw["quote"], 0.75,
                             info=info, preset="dark", avoid=kw["avoid"],
                             source=kw["source"], max_w=560, quote_size=39.0)
    info["band"] = FX.band_diff(before, img)
    info["diff"] = FX.diff_bbox(before, img)
    return info


def build_frames():
    frames: dict = {}

    def shot(mapname, units, tower, banner, subtitle, src, fx, side="peak", state="b", anchor="left",
             labels_first=False, pre_fx=(), **kw):
        bg, urects = scene_map(mapname, units=units, tower=tower)
        im = bg.copy()
        info: dict = {}
        if labels_first:
            ui = paint_labels(im, mapname, subtitle=subtitle, banner=banner, src=src, anchor=anchor)
            kw.setdefault("avoid", [r for r, _t in ui] + [r for r, _t in urects])
            info = apply(fx, im, side, state, **kw)
        else:
            for pre in pre_fx:
                pre(im)
            info = apply(fx, im, side, state, **kw)
            ui = paint_labels(im, mapname, subtitle=subtitle, banner=banner, src=src, anchor=anchor)
        info["labels"] = len(ui)
        info["units"] = len(urects)
        info["ui"] = [t for _r, t in ui]
        return im, info, ui, bg

    # ---------------- FX1 낮 → 깊은 밤 → 새벽 (히스기야 4~5컷: 진영의 밤 → 새벽의 반전)
    args = dict(mapname="dawn",
                units=[("unit_assyria_docu", 34.55, 31.42, 118.0, "UNIT-ASSYRIA-CAMP")],
                tower=None,
                banner=[(JLM[0], JLM[1], "JERUSALEM",
                         dict(capital=True, below=True, size=23, dx=-40), "BANNER-JERUSALEM")],
                subtitle=[("Night", 0), ("fell", 1), ("over", 0), ("the", 0), ("hills.", 0)],
                src="2 KINGS 19:35", fx="day_night_dawn")
    for st in ("a", "b", "c"):
        frames[f"fx1_{st}"] = shot(**args, side=st, state=st)

    # ---------------- FX2 기도·계시 광선 (성전의 침묵)
    tx, ty = px("temple", (34.99, 31.72))
    args = dict(mapname="temple", units=[("unit_prophet_docu", 34.44, 31.61, 152.0, "UNIT-PROPHET")],
                tower=("landmark_temple_docu", JLM[0], JLM[1], 250.0, "LM-TEMPLE"),
                banner=[(JLM[0], JLM[1], "JERUSALEM",
                         dict(capital=True, below=True, size=21, dx=150), "BANNER-JERUSALEM")],
                subtitle=[("He", 0), ("laid", 0), ("the", 0), ("letter", 0), ("before", 1), ("God.", 0)],
                src="2 KINGS 19:14", fx="prayer_pillar_beam", anchor="right",
                pre_fx=(lambda im: FX.fx_day_night_dawn(im, 0.45),),
                x=tx, y=ty - 8)
    for side, tag in (("before", "a"), ("peak", "b")):
        frames[f"fx2_{tag}"] = shot(**args, side=side, state=tag)

    # ---------------- FX3 포위 · 함락 (산헤립의 조롱)
    sx, sy = px("siege", JLM)
    args = dict(mapname="siege", units=[("unit_assyria_docu", 34.66, 31.50, 124.0, "UNIT-ASSYRIA")],
                tower=None,
                banner=[(JLM[0], JLM[1], "JERUSALEM",
                         dict(capital=True, below=True, size=23, dx=-34), "BANNER-JERUSALEM")],
                subtitle=[("Has", 0), ("any", 0), ("god", 1), ("ever", 0), ("saved", 0),
                          ("this", 0), ("land?", 0)],
                src="2 KINGS 18:35", fx="siege_pulse_breach", anchor="right",
                x=sx, y=sy, radius=238, t_before=0.20)
    frames["fx3_a"] = shot(**args, side="before", state="a")
    frames["fx3_b"] = shot(**args, side="peak", state="b")

    # ---------------- FX4 소각 · 연기 (유다 성읍이 차례로 잠기다)
    fx_, fy_ = px("fire", LACHISH)
    args = dict(mapname="fire", units=[("unit_assyria_docu", 34.60, 31.72, 118.0, "UNIT-ASSYRIA")],
                tower=None,
                banner=[(LACHISH[0], LACHISH[1], "LACHISH", dict(size=22, below=True, dx=76),
                         "BANNER-LACHISH")],
                subtitle=[("Assyria", 0), ("burned", 1), ("every", 0), ("city", 0), ("of", 0), ("Judah.", 0)],
                src="2 KINGS 18:13", fx="fire_smoke", x=fx_ + 10, y=fy_ + 10,
                scale=1.55, wind=0.55)
    for side, tag in (("before", "a"), ("peak", "b")):
        frames[f"fx4_{tag}"] = shot(**args, side=side, state=tag)

    # ---------------- FX5 폭풍 / 홍해 가름
    cam5 = CAM["storm"][0]
    poly_ll = [(26.7, 34.05), (28.6, 34.85), (31.4, 34.75), (33.6, 33.85),
               (34.3, 32.85), (31.2, 32.15), (28.4, 32.6)]
    poly = [(cam5.px(*p)[0] / S, cam5.px(*p)[1] / S) for p in poly_ll]
    args = dict(mapname="storm", units=[("unit_galley_docu", 30.2, 32.95, 120.0, "UNIT-GALLEY")],
                tower=None, banner=None,
                subtitle=[("A", 0), ("tempest", 1), ("broke", 0), ("over", 0), ("the", 0), ("sea.", 0)],
                src="ACTS 27 · AD 60", fx="storm", pts=poly)
    for side, tag in (("before", "a"), ("peak", "b")):
        frames[f"fx5_{tag}"] = shot(**args, side=side, state=tag)

    cam6 = CAM["part"][0]
    cross = [(33.62, 27.47), (34.10, 27.44), (34.60, 27.41), (35.10, 27.38), (35.60, 27.35)]
    pts = [(cam6.px(*p)[0] / S, cam6.px(*p)[1] / S) for p in cross]
    lm = BE.land_mask(cam6)
    water = Image.eval(lm, lambda v: 255 - v)
    frames["fx5_c"] = shot(mapname="part", units=[], tower=None, banner=None,
                           subtitle=[("The", 0), ("waters", 0), ("stood", 1), ("upright", 0),
                                     ("like", 0), ("walls.", 0)],
                           src="EXODUS 14:22", fx="part", side="peak", state="c",
                           pts=pts, width=92.0, water_mask=water)

    # ---------------- FX6 인용 카드 (양피지 / 다크) — 라벨을 먼저 놓고 카드가 그 자리를 피한다
    ax, ay = px("temple", JLM)
    kw = dict(speaker="The Assyrian field commander",
              quote="Has any god ever saved this land from my hand?", source="2 Kings 18:35")
    common = dict(mapname="temple", units=[("unit_assyria_docu", 34.42, 31.60, 126.0, "UNIT-ASSYRIA")],
                  tower=None,
                  banner=[(JLM[0], JLM[1], "JERUSALEM",
                           dict(capital=True, below=True, size=21, dx=-4), "BANNER-JERUSALEM")],
                  subtitle=[("Has", 0), ("any", 0), ("god", 1), ("ever", 0), ("saved", 0),
                            ("this", 0), ("land?", 0)],
                  src="2 KINGS 18:35", labels_first=True, x=ax, y=ay, **kw)
    frames["fx6_a"] = shot(fx="callout_parchment", side="before", state="a", **common)
    frames["fx6_b"] = shot(fx="callout_parchment", side="peak", state="b", **common)
    frames["fx6_c"] = shot(fx="callout_dark", side="peak", state="c", anchor="right", **common)
    return frames


# ---------------------------------------------------------------- QC
def run_qc(frames):
    """전 프레임 안전대 0 + 효과 rect × UI rect 교차 0 + t 스윕 검증."""
    qc = {"frames": {}, "sweep": {}, "notes": []}
    for key, (im, info, ui, bg) in frames.items():
        hits = []
        for r in info.get("rects", []):
            for ur, utag in ui:
                ox = min(r[2], ur[2]) - max(r[0], ur[0])
                oy = min(r[3], ur[3]) - max(r[1], ur[1])
                if ox > 1 and oy > 1:
                    hits.append((utag, round(ox * oy)))
        kind = info.get("kind")
        qc["frames"][key] = dict(band=info["band"], diff=[round(v, 1) for v in info["diff"]]
                                 if info.get("diff") else None,
                                 overlap=hits if kind == "scroll_callout" else None,
                                 n_labels=len(ui), kind=kind,
                                 placement=info.get("placement"))
    # t 스윕 — 6종 × t 6단계 (안전대·프레임 규격)
    sweep = {}
    cv = CAM
    tests = [
        ("fx_day_night_dawn", lambda im, t: FX.fx_day_night_dawn(im, t)),
        ("fx_prayer_pillar_beam", lambda im, t: FX.fx_prayer_pillar_beam(im, 500, 860, t)),
        ("fx_siege_pulse_breach", lambda im, t: FX.fx_siege_pulse_breach(im, 540, 900, 190, t)),
        ("fx_fire_smoke", lambda im, t: FX.fx_fire_smoke(im, 470, 980, t)),
        ("fx_storm_sea_part(storm)", lambda im, t: FX.fx_storm_sea_part(im, [(120, 300), (960, 300),
                                                                          (960, 1100), (120, 1100)], t)),
        ("fx_scroll_callout", lambda im, t: FX.fx_scroll_callout(
            im, 540, 900, "The Assyrian commander",
            "Has any god ever saved this land from my hand?", t,
            avoid=[(300, 1450, 800, 1545)], source="2 Kings 18:35", max_w=460)),
    ]
    base = plate("siege").copy()
    for (label, fn) in tests:
        row = []
        for t in (0.0, 0.1, 0.25, 0.5, 0.75, 1.0):
            im = base.copy()
            before = im.copy()
            fn(im, t)
            bb = FX.diff_bbox(before, im)
            area = 0.0
            if bb:
                area = (bb[2] - bb[0]) * (bb[3] - bb[1]) / (1080.0 * 1920.0) * 100.0
            row.append(dict(t=t, band=FX.band_diff(before, im), changed=round(area, 2)))
        sweep[label] = row
    qc["sweep"] = sweep

    # 회피 동작 검증 — UR 자리를 막으면 다른 자리로 옮겨가고, 겹침은 0이어야 한다
    im = base.copy()
    info: dict = {}
    ax, ay = 540, 900
    block = (ax + 10, ay - 330, ax + 440, ay - 10)
    FX.fx_scroll_callout(im, ax, ay, "The Assyrian commander",
                         "Has any god ever saved this land from my hand?", 0.75, info=info,
                         avoid=[block], source="2 Kings 18:35", max_w=460)
    r = info["rect"]
    ox = max(0.0, min(r[2], block[2]) - max(r[0], block[0]))
    oy = max(0.0, min(r[3], block[3]) - max(r[1], block[1]))
    qc["avoid_test"] = dict(placement=info["placement"], overlap_px=round(ox * oy, 1),
                            rect=[round(v, 1) for v in r], blocked=[round(v, 1) for v in block])
    return qc


# ---------------------------------------------------------------- sheet
def load(path):
    return Image.open(path).convert("RGB")


def build_sheet(frames, qc):
    SBfont = SB.font
    BG, PANEL, LINE = SB.BG, SB.PANEL, SB.LINE
    CREAM, GOLD_C, MUTED = SB.CREAM, SB.GOLD, SB.MUTED
    MW, MARGIN, GAP = 2160, 90, 26
    INNER = MW - 2 * MARGIN
    PW = 508
    PH = round(PW * H / W)
    NOTE_W = INNER - (PW * 3 + GAP * 2) - 30
    sheet = Image.new("RGB", (MW, 9600), BG)
    d = ImageDraw.Draw(sheet)

    def T(xy, s, f, fill, anchor="la", tracking=0.0):
        SB.text(d, xy, s, f, fill, anchor=anchor, tracking=tracking)

    def wrap(s, f, maxw, maxlines=4):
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
    sheet.paste(PANEL, (0, 0, MW, 196))
    d.line([(0, 196), (MW, 196)], fill=LINE, width=2)
    T((MARGIN, 26), "공용 서사 효과 6종 — story_fx.py 코드 모듈", SBfont(KR, 46), CREAM)
    T((MARGIN, 90), "성경 스토리 컷 위에 t=0.10(시작) → t=0.75(절정)으로 얹은 비교 · 같은 함수가 모든 편에서 0토큰 재사용 · "
                    "에셋 PNG 0장 · 난류 노이즈 · 볼륨 음영 · 다층 합성", SBfont(KR, 22), MUTED)
    T((MARGIN, 126), "1620×2880 (1080×1920 @1.5x) · 좌표 인자 = 1080 그리드 · 하단 y≥1580 픽셀 불변 · "
                     "1줄 자막 y=1450~1550 · 정지 시트 — MP4·TTS·GitHub 푸시 없음", SBfont(KR, 21), MUTED)
    T((MARGIN, 162), "work/timelapse/story_fx.py · 드라이버 story_fx_sheet.py · 프레임 out_fx_preview/",
      SBfont(KR, 20), MUTED)
    T((MW - MARGIN, 26), "FLIPCUT · STORY FX", SBfont(CINZEL, 20), GOLD_C, anchor="ra", tracking=0.16)
    T((MW - MARGIN, 58), "6 EFFECTS · 15 FRAMES", SBfont(CINZEL, 34), CREAM, anchor="ra", tracking=0.10)
    T((MW - MARGIN, 108), "0 TOKENS · 0 PNG ASSETS", SBfont(CINZEL, 19), MUTED, anchor="ra", tracking=0.14)

    rows = [
        dict(code="FX 1", ko="낮 → 깊은 밤 → 새벽", en="DAY → NIGHT → DAWN",
             fn="fx_day_night_dawn(img, t, dawn_angle_deg=90)",
             tags=[("fx1_a", "t=0.10 · 낮"), ("fx1_b", "t=0.44 · 달빛 밤"), ("fx1_c", "t=0.72 · 새벽")],
             cap="밤은 달빛 블루다크 위에 사면 림라이트를 얹어 지형 리프가 읽히고, 새벽은 난류로 요철이 생긴 전선이 "
                 "광원 방위(90°=동)에서 번지며 사면을 금빛으로 물들인다.",
             note=["밤: t 0→0.40 (t=0.44 완전한 밤)", "새벽: 전선 0.50→0.97 + 요철 난류",
                   "사면 림라이트 + 대기 헤이즈 + 태양 글로우", "그레이딩도 y≥1580은 원본 유지"],
             json=['{"fx": "day_night_dawn",', ' "t": 0.72, "angle": 90}']),
        dict(code="FX 2", ko="기도·계시 광선", en="PRAYER PILLAR BEAM",
             fn="fx_prayer_pillar_beam(img, x, y, t)",
             tags=[("fx2_a", "t=0.10 · 빛이 내려오다"), ("fx2_b", "t=0.75 · 지면 도착")],
             cap="5겹 광선 다발이 대기 먼지를 통과해 내려온다. 선단이 지면에 닿으면 따스한 방사 블룸과 동심 링이 "
                 "열리고, 바깥은 눌러(암전) 빛을 고립시킨다.",
             note=["광선 5겹 + 먼지 180 + 지면 링 3겹", "선단 0.10→0.58 · 풀 0.44→0.86",
                   "암전 0.16→0.78 · 난류 밀도 결", "히스기야 3컷(성전의 침묵)"],
             json=['{"fx": "prayer_pillar_beam",', ' "x": 494, "y": 832, "t": 0.75}']),
        dict(code="FX 3", ko="포위 · 함락", en="SIEGE RING BREACH",
             fn="fx_siege_pulse_breach(img, x, y, radius, t)",
             tags=[("fx3_a", "t=0.10 · 포위 링"), ("fx3_b", "t=0.75 · 함락")],
             cap="이중 대비 점선 링(그림자 + 붉은 링 + 하이라이트)과 방사 틱이 조이고, 함락 순간(t≈0.58) "
                 "충격파 3겹·탄 자국·방사 균열·먼지와 그을린 X가 찍힌다.",
             note=["링 2겹(r, 1.24r) · 틱 30 · 불규칙 대시", "breach_at=0.58 · 충격파 3겹 · 균열 11",
                   "밝은 사막 위에서도 읽히는 명암", "히스기야 2컷(성벽 앞 조롱)"],
             json=['{"fx": "siege_pulse_breach",', ' "x": 546, "y": 884, "r": 238, "t": 0.75}']),
        dict(code="FX 4", ko="소각 · 연기", en="FIRE & SMOKE",
             fn="fx_fire_smoke(img, x, y, t, seed=11)",
             tags=[("fx4_a", "t=0.10 · 그을음·발화"), ("fx4_b", "t=0.75 · 화염·연기 기둥")],
             cap="다중 주파수 난류로 찢긴 불꽃 혀 + 3단 명도(백황 심지 → 주황 → 진홍) + 짙은 먹연기가 "
                 "바람에 눕는다. 지면엔 그을음·균열 잔불·주황 반사광.",
             note=["난류 4옥타브 × 도메인 워프 = 찢김", "고열 심지 #FFF6D0 → 주황 → 진홍",
                   "연기: 세로 늘어선 난류 기둥 + 불티", "seed=11 (편별 재현성)"],
             json=['{"fx": "fire_smoke", "x": 350,', ' "y": 985, "t": 0.75, "seed": 11}']),
        dict(code="FX 5", ko="폭풍 · 바다 가름", en="STORM SEA / PARTING",
             fn='fx_storm_sea_part(img, pts, t, mode="storm"|"part")',
             tags=[("fx5_a", "storm · t=0.10"), ("fx5_b", "storm · t=0.75 번개"),
                   ("fx5_c", "part · t=0.90 물벽")],
             cap="storm: 표고장 기울기로 음영한 구름 덱 + 빗줄기 + 다단 분기 번개(2회). "
                 "part: 짙은 청록 물벽(3D 음영)·흰 포말 마루·흘러내리는 물줄기·젖은 해저 길.",
             note=["storm 구름: 노멀 라이팅 + 흰거품", "번개 분기 2단 · 0.30 / 0.745",
                   "part 벽: 크레스트→기부 6단 음영", "물줄기 150 · 포말 420 · 물안개",
                   "바울 항해(행 27) · 출애굽(출 14:22)"],
             json=['{"fx": "storm_sea_part", "mode": "part",',
                   ' "pts": [[440,888],[852,916]], "t": 0.9}']),
        dict(code="FX 6", ko="두루마리 인용 카드", en="SCROLL CALLOUT",
             fn="fx_scroll_callout(img, x, y, speaker, quote, t, preset=…)",
             tags=[("fx6_a", "t=0.10 · 양피지"), ("fx6_b", "t=0.75 · 양피지"), ("fx6_c", "t=0.75 · 다크")],
             cap="성경 대사·외교 문서를 지도 위 카드로. 드롭 섀도·말린 끝단 원통 음영·밀랍 인장·금선 모서리 장식. "
                 "앵커 주변 8방향 후보를 점수화해 배너·유닛·자막과 겹치지 않는 자리를 고른다.",
             note=["드롭 섀도 2겹 + 종이 결 + 인장", "말린 끝단 · 금선 · 봉 캡",
                   "preset: parchment / dark", "avoid=[rect] 교차 0 유지"],
             json=['{"fx": "scroll_callout", "x": 494, "y": 840,',
                   ' "speaker": "…", "preset": "parchment"}']),
    ]
    y = 214
    qc_rows = {}
    for row in rows:
        acc = GOLD_C
        qc_rows[row["code"]] = []
        T((MARGIN, y), f"{row['code']}  {row['ko']}", SBfont(KR, 34), CREAM)
        wnow = d.textlength(f"{row['code']}  {row['ko']}", font=SBfont(KR, 34))
        T((MARGIN + wnow + 22, y + 8), row["en"], SBfont(CINZEL, 21), GOLD_C, tracking=0.16)
        T((MW - MARGIN, y + 6), row["fn"], SBfont(CINZEL, 19), MUTED, anchor="ra", tracking=0.02)
        y += 52
        for i, (key, lab) in enumerate(row["tags"]):
            im, info, ui, bg = frames[key]
            x = MARGIN + i * (PW + GAP)
            T((x, y), lab, SBfont(KR, 19), CREAM if i else MUTED)
            iy = y + 30
            d.rectangle([x - 1, iy - 1, x + PW + 1, iy + PH + 1], outline=LINE, width=2)
            sheet.paste(load(OUTS / f"{key}.jpg").resize((PW, PH), Image.LANCZOS), (x, iy))
            # 안전대(1580) 선
            sy = iy + int(PH * 1580.0 / 1920.0)
            for sx in range(x + 4, x + PW - 4, 26):
                d.line([(sx, sy), (sx + 12, sy)], fill=(236, 120, 96), width=2)
            T((x + PW - 4, sy - 20), "y=1580", SBfont(KR, 15), (236, 120, 96), anchor="ra")
            fq = qc["frames"][key]
            ok = fq["band"] == 0 and not fq["overlap"]
            txt = (f"하단 {fq['band']}px · 카드 겹침 {len(fq['overlap'] or [])} ({fq.get('placement') or '-'})"
                   if fq["kind"] == "scroll_callout" else
                   f"하단 {fq['band']}px · 라벨 {fq['n_labels']}개 위 재합성")
            T((x + 2, iy + PH + 8), txt, SBfont(KR, 16), MUTED if ok else (240, 110, 90))
            qc_rows[row["code"]].append(fq)
        # note 열
        nx = MARGIN + PW * 3 + GAP * 2 + 30
        ny = y + 30
        capf = SBfont(KR, 18)
        cap_lines = wrap(row["cap"], capf, NOTE_W - 34, maxlines=6)
        box_h = min(PH - 6, 16 + 26 * len(cap_lines) + 8 + 25 * len(row["note"])
                    + (46 + 20 * len(row.get("json", [])) if row.get("json") else 0) + 16)
        d.rounded_rectangle([nx, ny, nx + NOTE_W, ny + box_h], radius=8, fill=PANEL, outline=LINE, width=1)
        yy = ny + 16
        for ln in cap_lines:
            T((nx + 17, yy), ln, capf, MUTED)
            yy += 26
        yy += 8
        for ln in row["note"]:
            d.rectangle([nx + 17, yy + 7, nx + 21, yy + 13], fill=acc)
            T((nx + 30, yy), ln, SBfont(KR, 17), CREAM)
            yy += 25
        if row.get("json"):
            yy += 10
            d.line([(nx + 17, yy), (nx + NOTE_W - 17, yy)], fill=LINE, width=1)
            yy += 10
            T((nx + 17, yy), "편별 JSON 호출", SBfont(KR, 16), GOLD_C)
            yy += 24
            for ln in row["json"]:
                T((nx + 17, yy), ln, SBfont(str(C.FONT / "Montserrat-Medium.ttf"), 14), MUTED,
                  tracking=0.0)
                yy += 20
        y += 30 + PH + 40

    # ---- 1:1 디테일
    y += 6
    T((MARGIN, y), "확대 디테일 — 700×700 (1080 그리드) 크롭", SBfont(KR, 32), CREAM)
    T((MW - MARGIN, y + 8), "시트 축소로 가려지는 결을 확인", SBfont(KR, 19), MUTED, anchor="ra")
    y += 52
    dets = [("detail_fx4", "FX4 · 불꽃 혀와 먹연기 결"),
            ("detail_fx5", "FX5 · 물벽 음영과 포말 마루"),
            ("detail_fx2", "FX2 · 광선 다발과 지면 블룸"),
            ("detail_fx3", "FX3 · 함락 충격파와 그을린 X")]
    DW = (INNER - 3 * 24) // 4
    DH = DW
    for i, (key, lab) in enumerate(dets):
        x = MARGIN + i * (DW + 24)
        p = OUTS / f"{key}.png"
        if not p.exists():
            continue
        d.rectangle([x - 1, y - 1, x + DW + 1, y + DH + 1], outline=LINE, width=2)
        sheet.paste(load(p).resize((DW, DH), Image.LANCZOS), (x, y))
        T((x, y + DH + 10), lab, SBfont(KR, 17), MUTED)
    y += DH + 56

    # ---- QC
    T((MARGIN, y), "③ 자동 QC", SBfont(KR, 34), CREAM)
    T((MW - MARGIN, y + 9), "15프레임 + 6종 × t 6단계(0~1) 스윕 · 허용 0", SBfont(KR, 20), MUTED, anchor="ra")
    y += 58
    allf = [f for v in qc_rows.values() for f in v]
    band = sum(f["band"] for f in allf)
    ovl = sum(len(f["overlap"] or []) for f in allf)
    callout_n = sum(1 for f in allf if f["kind"] == "scroll_callout")
    lab_n = sum(f["n_labels"] for f in allf)
    sw_band = sum(r["band"] for rows_ in qc["sweep"].values() for r in rows_)
    sw_n = sum(len(v) for v in qc["sweep"].values())
    cards = [(f"{band}px", "하단 y≥1580 침범", f"{len(allf)}프레임 · 픽셀 차분"),
             (f"{ovl}건", "카드 × 라벨 겹침", f"{callout_n}프레임 · 배너·유닛·자막 rect"),
             (f"{sw_n}회", "t 스윕 동작", "0 / .1 / .25 / .5 / .75 / 1"),
             (f"{sw_band}px", "t 스윕 하단 침범", "6종 × 6단계"),
             (f"{lab_n}", "라벨 위 재합성", "배너·출처·자막 = 최상위"),
             ("6/6", "효과 모듈", "story_fx.py")]
    cw_ = (INNER - 5 * 18) // 6
    for i, (v, lab, sub) in enumerate(cards):
        x = MARGIN + i * (cw_ + 18)
        d.rounded_rectangle([x, y, x + cw_, y + 104], radius=8, fill=PANEL, outline=LINE, width=1)
        T((x + 16, y + 12), v, SBfont(KR, 29), GOLD_C)
        T((x + 16, y + 52), lab, SBfont(KR, 18), CREAM)
        T((x + 16, y + 76), sub, SBfont(KR, 15), MUTED)
    y += 132

    fth = SBfont(KR, 17)
    cols = [MARGIN, MARGIN + 330, MARGIN + 470, MARGIN + 610, MARGIN + 900, MARGIN + 1200]
    for cx_, h in zip(cols, ["효과", "t", "하단 침범", "변화 영역 %", "비고", ""]):
        T((cx_, y), h, fth, GOLD_C)
    d.line([(MARGIN, y + 26), (MW - MARGIN, y + 26)], fill=LINE, width=1)
    yy = y + 36
    for label, row in qc["sweep"].items():
        for r in row:
            T((cols[0], yy), label, fth, CREAM)
            T((cols[1], yy), f"{r['t']:.2f}", fth, MUTED)
            T((cols[2], yy), f"{r['band']}px", fth, CREAM if r["band"] == 0 else (240, 110, 90))
            T((cols[3], yy), f"{r['changed']:.1f}%", fth, MUTED)
            yy += 25
        yy += 4
    y = yy + 16
    av = qc.get("avoid_test", {})
    T((MARGIN, y), f"회피 동작 — UR 자리에 430×320 차단 rect를 놓으면 카드가 '{av.get('placement')}'로 이동, "
                   f"겹침 {av.get('overlap_px')}px", SBfont(KR, 18), CREAM)
    y += 30
    for s_ in [
        "판정 기준 — ① 하단 y≥1580 픽셀 차분 0 (그레이딩 포함: 1580 직전 54px에서 알파 페이드) "
        "② 효과가 등록한 rect × 배너·유닛·자막 rect 교차 0 ③ t=0에서 변화 0(멱등) ④ t=1에서도 규격 유지.",
        "구현 — 모든 효과는 1080×1920 그리드 좌표를 받아 폭에서 배율을 읽는다(1620 캔버스 = 1.5x). "
        "그리기는 RGBA 층 → 가우시안 글로우 → 안전대 페이드 → alpha_composite 순서라 원본 지도는 훼손되지 않는다.",
        "미포함 — MP4 렌더·TTS·오디오·GitHub 푸시 없음. 이 모듈은 편별 JSON에서 {\"fx\": ..., \"t\": ...} 한 줄로 호출된다.",
    ]:
        for ln in wrap(s_, SBfont(KR, 16), INNER, maxlines=3):
            T((MARGIN, y), ln, SBfont(KR, 16), MUTED)
            y += 22
        y += 8

    sheet = sheet.crop((0, 0, MW, min(9600, y + 24)))
    out = DOWNLOADS / "flipcut_story_fx_sheet.png"
    sheet.save(out)
    return out, sheet.size


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    a = ap.parse_args()
    frames = build_frames()
    for key, (im, info, ui, bg) in frames.items():
        im.convert("RGB").save(OUTS / f"{key}.jpg", quality=93)
    # 1:1 디테일 컷
    def detail(key, cx, cy, size=700.0, name=None):
        im = Image.open(OUTS / f"{key}.jpg").convert("RGB")
        k = im.width / 1080.0
        x0 = int(max(0, min(1080 * k - size * k, (cx - size / 2) * k)))
        y0 = int(max(0, min(1920 * k - size * k, (cy - size / 2) * k)))
        crop = im.crop((x0, y0, int(x0 + size * k), int(y0 + size * k)))
        crop.save(OUTS / f"{name or 'detail_' + key.split('_')[0]}.png")
        return crop.size
    t2 = px("temple", (34.99, 31.72))
    detail("fx2_b", t2[0] + 40, t2[1] - 230, 700, "detail_fx2")
    sx, sy = px("siege", JLM)
    detail("fx3_b", sx + 8, sy - 20, 700, "detail_fx3")
    fx_, fy_ = px("fire", LACHISH)
    detail("fx4_b", fx_ + 40, fy_ - 150, 700, "detail_fx4")
    cam6 = CAM["part"][0]
    cx_, cy_ = cam6.px(34.6, 27.41)
    detail("fx5_c", cx_ / S, cy_ / S, 700, "detail_fx5")
    qc = run_qc(frames)
    (OUTS / "story_fx_qc.json").write_text(json.dumps(qc, ensure_ascii=False, indent=1))
    print(json.dumps({k: dict(band=v["band"], overlap=len(v["overlap"] or []), kind=v["kind"])
                      for k, v in qc["frames"].items()}, ensure_ascii=False))
    print("sweep", {k: (sum(r["band"] for r in v), [r["changed"] for r in v]) for k, v in qc["sweep"].items()})
    if not a.quick:
        out, size = build_sheet(frames, qc)
        print("sheet", out, size)
    return qc


if __name__ == "__main__":
    main()
