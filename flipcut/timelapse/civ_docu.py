#!/usr/bin/env python3
"""FlipCut · 안 1 하이브리드 지도 + 발판 없는 다큐 유닛 — 정지 비교 시트.

안 1(위성 베이스맵 + 다크 슬레이트 시티 배너 + 발광 국경 리본 + Cinzel 헤더 +
얇은 연대 레일)은 `civ_scope3.scene(1, …)`를 그대로 쓰고, 유닛 레이어만
`assets_docu`의 발판·기둥 없는 실사 스프라이트 + 부드러운 타원 접지 그림자로 바꾼다.

  python3 civ_docu.py cut A docu        # out_bible/docu_hybrid/A_docu.png
  python3 civ_docu.py all               # 4컷 + 시트
  python3 civ_docu.py sheet             # downloads/flipcut_hybrid_a_docu_sheet.png

정지 시트만 — MP4·TTS·오디오·스트립·GitHub 푸시 없음.
"""
from __future__ import annotations

import argparse
import json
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
import civ_sheet as C            # noqa: E402
import civ_scope3 as CS          # noqa: E402
import civ_sheet_build as SB     # noqa: E402

S = C.S
W, H = C.W, C.H
CW, CH = C.CW, C.CH
DOWNLOADS = C.DOWNLOADS
OUTS = HERE / "out_bible" / "docu_hybrid"
SPR = HERE / "assets_docu"

SCENES = {sc["tag"]: sc for sc in CS.SCENES}

# scene -> docu sprite id (아시리아·바빌론 모두 중보병 플레이트를 쓴다)
DOCU = {"A": "unit_assyria_docu", "B": "unit_assyria_docu"}
DOCU_H = 132.0          # 1080×1920 기준 인물 높이 (px)
DOCU_SAT = 0.72         # 채도 유지율 — 안 1 플레이트에 맞춘 톤
SH_SOFT = 0.46          # 소프트 타원 반폭 = 스프라이트 폭 × 0.46
SH_CORE = 0.30          # 코어(접지) 타원 반폭


# ------------------------------------------------------------------ docu unit
def docu_unit(img, cam, aid, lon, lat, h=DOCU_H, sat=DOCU_SAT,
              qc=None, tag="", shadow=1.0):
    """발판·기둥 없는 실사 스프라이트 + 부드러운 타원 접지 그림자.

    반환 rect는 스프라이트 bbox와 그림자 타원을 합친 것 — 텍스트 교차 QC를
    그림자까지 포함해 검사하기 위해서다.
    """
    sp = Image.open(SPR / f"{aid}.png").convert("RGBA")
    sp = sp.crop(sp.getbbox())                     # 잉크 기준 크롭
    sc = (h * S) / sp.height
    sp = sp.resize((max(1, round(sp.width * sc)), max(1, round(h * S))), Image.LANCZOS)
    arr = np.asarray(sp).astype(np.float32)
    rgb, al = arr[..., :3], arr[..., 3:4]
    L = rgb[..., 0] * 0.299 + rgb[..., 1] * 0.587 + rgb[..., 2] * 0.114
    rgb = L[..., None] + (rgb - L[..., None]) * sat
    rgb = np.clip((rgb - 128.0) * 1.05 + 128.0 + 1.0, 0, 255)
    sp = Image.fromarray(np.dstack([rgb, al]).astype(np.uint8), "RGBA")

    x, y = cam.px(lon, lat)                        # 발끝 접지점(캔버스 px)
    px, py = int(round(x - sp.width / 2)), int(round(y - sp.height))
    w, hh = sp.width, sp.height

    rx_s, ry_s = w * SH_SOFT, max(5.0 * S, hh * 0.052)
    rx_c, ry_c = w * SH_CORE, max(3.0 * S, hh * 0.024)
    # 1) 넓고 부드러운 타원 — 지면에 스며드는 그림자
    m = Image.new("L", (CW, CH), 0)
    ImageDraw.Draw(m).ellipse([x - rx_s, y - ry_s, x + rx_s, y + ry_s], fill=170)
    m = m.filter(ImageFilter.GaussianBlur(7.0 * S))
    lay = Image.new("RGBA", (CW, CH), (8, 9, 12, 0))
    lay.putalpha(m.point(lambda v: int(v * 0.52 * shadow)))
    img.alpha_composite(lay, (0, int(1.6 * S)))
    # 2) 발끝 코어 그림자 — 접지(밀착)감
    m = Image.new("L", (CW, CH), 0)
    ImageDraw.Draw(m).ellipse([x - rx_c, y - ry_c, x + rx_c, y + ry_c], fill=190)
    m = m.filter(ImageFilter.GaussianBlur(2.4 * S))
    lay = Image.new("RGBA", (CW, CH), (6, 7, 9, 0))
    lay.putalpha(m.point(lambda v: int(v * 0.60 * shadow)))
    img.alpha_composite(lay)

    ox = int(round(max(0, -px)))
    oy = int(round(max(0, -py)))
    img.alpha_composite(sp, (max(0, px), max(0, py)), (ox, oy))

    r = ((x - w / 2) / S, (y - hh) / S, (x + w / 2) / S, y / S)
    union = (min(r[0], (x - rx_s) / S), min(r[1], (y - ry_s) / S),
             max(r[2], (x + rx_s) / S), max(r[3], (y + ry_s) / S))
    if qc is not None:
        qc.append((union, tag or aid))
    info = dict(sprite=[round(v, 1) for v in r], shadow=[round(v, 1) for v in union],
                h_px=round(hh / S, 1), w_px=round(w / S, 1),
                sh_rx=round(rx_s / S, 1), sh_ry=round(ry_s / S, 1),
                core_rx=round(rx_c / S, 1), core_ry=round(ry_c / S, 1))
    return union, info


# ------------------------------------------------------------------ one cut
def scene(sc, mode, h=DOCU_H, sat=DOCU_SAT):
    """mode 'piece' = civ_scope3.scene(안 1) 그대로 / 'docu' = 같은 파이프라인 + 유닛만 교체."""
    if mode == "piece":
        img, info = CS.scene(1, sc)
        info = dict(info, mode="piece", units=[])
    else:
        cam = C.CAMS["W"]
        base = C.base_plate("W")
        img = base["img"].copy()
        qc: list = []
        accent = C.COL[sc["key"]]["br"]
        _, g = BD.load(sc["terr"])

        C.territory(img, base, cam, g, sc["key"], alpha=104)
        BE.rivers_on_top(img, cam, alpha=150)
        C.route(img, cam, sc["camp"], chevrons=3)

        units = []
        for u in sc["units"]:
            r, ui = docu_unit(img, cam, DOCU[sc["tag"]], u["lon"], u["lat"], h=h, sat=sat,
                              qc=qc, tag=u["tag"])
            units.append(dict(ui, tag=u["tag"], lon=u["lon"], lat=u["lat"]))

        if sc["clash"]:
            C.clash(img, cam, sc["clash"][0], sc["clash"][1], scale=sc["clash"][2], qc=qc)

        for (lon, lat, txt, opt, hp) in sc["cities"]:
            C.banner(img, cam, lon, lat, txt, accent, qc=qc,
                     **{k: v for k, v in opt.items() if not k.startswith("pl_")})

        name, lon, lat, size = sc["region"]
        C.region_label(img, cam, g, name, lon, lat, size=size, tracking=0.34, qc=qc)
        stx, slon, slat, ssz, sal, stag = sc["sea"]
        C.sea_label(img, stx, slon, slat, cam, size=ssz, alpha=sal, tag=stag, qc=qc)

        C.header_fog(img, alpha=150.0, y0=560.0)
        hrects = C.header(img, sc["name"], sc["year"], sc["hook"], accent,
                          overline=sc["overline"], name_max=980.0, scrim=52.0)
        trects = C.timeline(img, sc["year_num"])
        tops = [(r, f"HEADER{i + 1}") for i, r in enumerate(hrects)]
        tops += [(r, f"TIMELINE{i + 1}") for i, r in enumerate(trects)]
        rest = list(qc)

        # ---- QC ①: 요소끼리 교차 (2px 허용)
        bad = []
        for i in range(len(rest)):
            for j in range(i + 1, len(rest)):
                a, b = rest[i][0], rest[j][0]
                if not (a[2] <= b[0] + 2 or a[0] >= b[2] - 2
                        or a[3] <= b[1] + 2 or a[1] >= b[3] - 2):
                    bad.append((rest[i][1], rest[j][1]))
        for a, ta in rest:
            for b, tb in tops:
                if not (a[2] <= b[0] + 2 or a[0] >= b[2] - 2
                        or a[3] <= b[1] + 2 or a[1] >= b[3] - 2):
                    bad.append((ta, tb))
        # ---- QC ②: 프레임 이탈
        off = [t for r, t in rest + tops
               if r[0] < -1 or r[1] < -1 or r[2] > W + 1 or r[3] > H + 1]
        img = img.convert("RGB")
        info = dict(scope="hybrid-docu", scene=sc["tag"], mode="docu", overlaps=bad,
                    off_frame=off, units=units,
                    rects=[(t, [round(v, 1) for v in r]) for r, t in rest + tops])

    # ---- QC ③: 이동 경로 선 위에 얹힌 라벨 (두 변형 모두 같은 방식으로 계산)
    cam = C.CAMS["W"]
    path = [cam.px(*p) for p in BE.catmull(sc["camp"], 160)]
    hits = []
    for t, r in info["rects"]:
        if t.startswith(("ARMY", "REGION")) or t in ("ASSYRIA", "BABYLON", "BABYLONIA", "ARABIA"):
            continue
        for (px, py) in path:
            x, y = px / S, py / S
            if r[0] - 3 <= x <= r[2] + 3 and r[1] - 2 <= y <= r[3] + 2:
                hits.append(t)
                break
    info["arrow_hits"] = hits
    return img, info


# ------------------------------------------------------------------ sheet
KR = C.KR
CINZEL = C.CINZEL


def build_sheet():
    MW, MH = 2200, 3056
    MARGIN, COLW, GAP = 80, 486, 32
    CUTH = 864
    DETW, DETH = 486, 500
    WIDW, WIDH = 1004, 560

    BG, PANEL, LINE = SB.BG, SB.PANEL, SB.LINE
    CREAM, GOLD, MUTED = SB.CREAM, SB.GOLD, SB.MUTED
    DOCU_GOLD = (238, 198, 132)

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
        reg.append((rect, tag or s[:24]))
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

    # ---- header ----------------------------------------------------------
    sheet.paste(PANEL, (0, 0, MW, 170))
    d.line([(0, 170), (MW, 170)], fill=LINE, width=2)
    T((MARGIN, 30), "안 1 지도 × 다큐 유닛 — 하이브리드 합본 시트", SB.font(KR, 46), CREAM)
    T((MARGIN, 98),
      "발광 국경 · 시티 배너 · 위성 릴리프는 안 1 그대로, 유닛만 발판·기둥 없는 다큐 실사 + 부드러운 타원 접지 그림자로 교체",
      SB.font(KR, 23), MUTED)
    T((MW - MARGIN, 34), "FLIPCUT · HYBRID A + DOCU UNIT", SB.font(CINZEL, 20), GOLD,
      anchor="ra", tracking=0.14)
    T((MW - MARGIN, 68), "정지 비교 시트 · MP4 · TTS · 오디오 없음", SB.font(KR, 19), MUTED,
      anchor="ra")
    fch = SB.font(KR, 15)
    cw_, _ = SB.dims("1620×2880 원본 · 1:1 크롭", fch)
    d.rounded_rectangle([MW - MARGIN - cw_ - 40, 100, MW - MARGIN, 138], radius=5,
                        fill=(52, 42, 24), outline=(238, 196, 126, 210), width=1)
    T((MW - MARGIN - (cw_ + 40) / 2, 109), "1620×2880 원본 · 1:1 크롭", fch, GOLD, anchor="ma")

    # ---- run the four cuts ----------------------------------------------
    cuts: dict = {}
    qc_all: dict = {}
    OUTS.mkdir(parents=True, exist_ok=True)
    for tag in ("A", "B"):
        for mode in ("piece", "docu"):
            im, info = scene(SCENES[tag], mode)
            p = OUTS / f"{tag}_{mode}.png"
            im.save(p)
            (OUTS / f"{tag}_{mode}.json").write_text(json.dumps(info, indent=1, ensure_ascii=False))
            cuts[(tag, mode)] = im
            qc_all[f"{tag}_{mode}"] = info
            print(p.name, im.size, "overlaps:", info["overlaps"], "off:", info["off_frame"],
                  "hits:", info.get("arrow_hits"))

    order = [("A", "piece"), ("A", "docu"), ("B", "piece"), ("B", "docu")]
    DET_BOX = {"A": (670, 790), "B": (849, 1122)}

    # ---- section 1: 9:16 cuts -------------------------------------------
    T((MARGIN, 192), "① 9:16 컷 — 같은 씬, 유닛 레이어만 교체", SB.font(KR, 34), CREAM)
    T((MW - MARGIN, 200), "좌: 안 1 원형(발판 링 + 깃대) / 우: 안 1 + 다큐 유닛(발판·기둥 없음)",
      SB.font(KR, 20), MUTED, anchor="ra")
    T((MARGIN, 240), "722 BC · 아시리아 침공", SB.font(KR, 22), GOLD)
    T((MARGIN + 2 * (COLW + GAP), 240), "586 BC · 바빌론 포위", SB.font(KR, 22), GOLD)
    for i, (tag, mode) in enumerate(order):
        x = MARGIN + i * (COLW + GAP)
        new = mode == "docu"
        T((x, 272), "안 1 + 다큐 유닛" if new else "안 1 + 문명 피스",
          SB.font(KR, 21), DOCU_GOLD if new else CREAM)
        T((x + COLW, 275), "DOCU · 접지 그림자" if new else "PIECE · 링 + 깃대",
          SB.font(KR, 15), MUTED, anchor="ra")
    iy = 306
    for i, (tag, mode) in enumerate(order):
        x = MARGIN + i * (COLW + GAP)
        new = mode == "docu"
        d.rectangle([x - 1, iy - 1, x + COLW + 1, iy + CUTH + 1],
                    outline=DOCU_GOLD if new else LINE, width=2 if new else 1)
        sheet.paste(cuts[(tag, mode)].resize((COLW, CUTH), Image.LANCZOS), (x, iy))
        reg.append(((x, iy, x + COLW, iy + CUTH), f"CUT{tag}{mode}"))
        # ② 1:1 디테일 창 위치 표시
        bx0, by0 = DET_BOX[tag]
        sx = COLW / 1620.0
        mr = [x + bx0 * sx, iy + by0 * sx, x + (bx0 + DETW) * sx, iy + (by0 + DETH) * sx]
        d.rectangle(mr, outline=(250, 244, 230, 220), width=1)
        d.rectangle([mr[0] + 1, mr[1] + 1, mr[0] + 21, mr[1] + 19], fill=(14, 17, 22, 210))
        SB.text(d, (mr[0] + 5, mr[1] + 1), "②", SB.font(KR, 13), DOCU_GOLD)
    caps = {
        ("A", "piece"): "안 1 원형. 경사 팩션 링 위에 세운 3인 군단 + 깃대. 링 그림자가 지면을 덮어 "
                        "'지도 위 미니어처'로 읽힌다.",
        ("A", "docu"): "유닛만 교체. 발판·깃대 없이 두 창병이 지면에 서고, 발끝에는 타원 접지 그림자만. "
                       "지형 밀착감이 확실히 올라간다.",
        ("B", "piece"): "586 BC. 같은 안 1 문법(배너 · 발광 국경 · 경로) + 유다 방면 전투 표식, "
                        "링 위 바빌론 군단.",
        ("B", "docu"): "바빌론 군단만 다큐 유닛으로 교체. 배너·국경·경로·표식은 그대로여서 "
                       "교체 효과만 분리해 읽힌다.",
    }
    cy = iy + CUTH + 16
    for i, (tag, mode) in enumerate(order):
        x = MARGIN + i * (COLW + GAP)
        fcap = SB.font(KR, 19)
        for j, ln in enumerate(wrap(caps[(tag, mode)], fcap, COLW - 2, maxlines=3)):
            T((x, cy + j * 27), ln, fcap, MUTED)

    # ---- section 2: 1:1 unit details ------------------------------------
    T((MARGIN, 1300), "② 1:1 디테일 — 유닛 접지 (같은 창 · 같은 배율)", SB.font(KR, 34), CREAM)
    T((MW - MARGIN, 1308), "원본 픽셀 1:1 · 씬별로 두 변형이 같은 크롭 박스를 쓴다",
      SB.font(KR, 20), MUTED, anchor="ra")
    labels = [("A", "piece", "A · 피스 1:1", "발판 링과 깃대가 지면을 가린다. 링 밑면은 경로선 위에 떠 있다."),
              ("A", "docu", "A · 다큐 1:1", "발판 없음. 발끝이 경로선에 닿고 이중 그림자(코어 · 소프트)만."),
              ("B", "piece", "B · 피스 1:1", "링 그림자가 넓어 사암 위에 회색 판이 깔린다."),
              ("B", "docu", "B · 다큐 1:1", "그림자가 발 폭 안으로 좁아져 지형이 발끝까지 이어진다.")]
    ly = 1352
    for i, (tag, mode, lab, cap) in enumerate(labels):
        x = MARGIN + i * (COLW + GAP)
        new = mode == "docu"
        T((x, ly), lab, SB.font(KR, 21), DOCU_GOLD if new else CREAM)
        bx0, by0 = DET_BOX[tag]
        d.rectangle([x - 1, ly + 42 - 1, x + DETW + 1, ly + 42 + DETH + 1],
                    outline=DOCU_GOLD if new else LINE, width=2 if new else 1)
        sheet.paste(cuts[(tag, mode)].crop((bx0, by0, bx0 + DETW, by0 + DETH)), (x, ly + 42))
        reg.append(((x, ly + 42, x + DETW, ly + 42 + DETH), f"DET{tag}{mode}"))
        fcap = SB.font(KR, 18)
        for j, ln in enumerate(wrap(cap, fcap, COLW - 2, maxlines=2)):
            T((x, ly + 42 + DETH + 12 + j * 26), ln, fcap, MUTED)

    # ---- section 3: wide 1:1 details ------------------------------------
    T((MARGIN, 2000), "③ 1:1 디테일 — 배너 · 국경 · 표식은 안 1 그대로", SB.font(KR, 34), CREAM)
    T((MW - MARGIN, 2008), "유닛 교체와 무관한 레이어가 그대로 남았는지 원본 픽셀로 확인",
      SB.font(KR, 20), MUTED, anchor="ra")
    WIDE = [
        ("A", "docu", "A · 다큐 유닛 + NINEVEH 배너 + 발광 국경 (722 BC)", (616, 740, WIDW, WIDH),
         "발끝 그림자 · 배너 대비 · 슬레이트 리본 7.4px + 크림 헤어라인이 한 창에 함께 남는다."),
        ("B", "docu", "B · 다큐 유닛 + CLASH 표식 + JERUSALEM 배너 (586 BC)", (326, 1122, WIDW, WIDH),
         "전투 표식 · 유다 방면 배너 · 라피스 국경 모두 안 1 원형 그대로."),
    ]
    wy = 2052
    for i, (tag, mode, lab, box, cap) in enumerate(WIDE):
        x = MARGIN + i * (WIDW + GAP)
        T((x, wy), lab, SB.font(KR, 21), CREAM)
        d.rectangle([x - 1, wy + 42 - 1, x + WIDW + 1, wy + 42 + WIDH + 1],
                    outline=LINE, width=1)
        bx0, by0, bw_, bh_ = box
        sheet.paste(cuts[(tag, mode)].crop((bx0, by0, bx0 + bw_, by0 + bh_)), (x, wy + 42))
        reg.append(((x, wy + 42, x + WIDW, wy + 42 + WIDH), f"WIDE{i + 1}"))
        fcap = SB.font(KR, 18)
        for j, ln in enumerate(wrap(cap, fcap, WIDW - 2, maxlines=2)):
            T((x, wy + 42 + WIDH + 12 + j * 26), ln, fcap, MUTED)

    # ---- metric strip ---------------------------------------------------
    tot = len(qc_all)
    overlaps = sum(len(v["overlaps"]) for v in qc_all.values())
    offs = sum(len(v["off_frame"]) for v in qc_all.values())
    hits = {k: v.get("arrow_hits", []) for k, v in qc_all.items()}
    ua = qc_all["A_docu"]["units"][0]
    pa = qc_all["A_piece"]["rects"][0][1]

    py = 2746
    d.rounded_rectangle([MARGIN, py, MW - MARGIN, py + 222], radius=10, fill=PANEL,
                        outline=LINE, width=1)
    stats = [(f"{overlaps}건", "유닛·배너·텍스트 rect 교차", f"{tot}컷 전부"),
             (f"{offs}건", "프레임 밖 요소", f"{tot}컷 전부"),
             (f"{ua['h_px']:.0f}px", "다큐 인물 높이 (1080 기준)", f"폭 {ua['w_px']:.0f}px"),
             (f"{ua['sh_rx']:.0f}×{ua['sh_ry']:.0f}px", "접지 소프트 타원 반폭×반높이",
              f"코어 {ua['core_rx']:.0f}×{ua['core_ry']:.0f}px")]
    for i, (val, lab, sub) in enumerate(stats):
        sx = MARGIN + 30 + i * 512
        T((sx, py + 18), val, SB.font(KR, 34), GOLD)
        T((sx, py + 64), lab, SB.font(KR, 18), CREAM)
        T((sx, py + 90), sub, SB.font(KR, 16), MUTED)
    notes = [
        f"유닛 레이어 외 배너·국경·헤더·연대 레일은 civ_sheet / civ_scope3 함수 그대로 — 교체 범위는 유닛 하나. "
        f"피스 유닛 rect 높이 {(pa[3] - pa[1]):.0f}px 대비 다큐 인물 {ua['h_px']:.0f}px.",
        "판단 — 밀착감은 개선. 다만 3인 군단이 2인 1조로 줄어 '군단' 질량은 약해진다. 인물 높이 +10% 또는 2기 배치로 보완 여지.",
    ]
    fnote = SB.font(KR, 18)
    ny = py + 118
    for j, ln in enumerate(notes[0:1]):
        for k, seg in enumerate(wrap(ln, fnote, MW - 2 * MARGIN - 60, maxlines=2)):
            T((MARGIN + 30, ny + k * 25), seg, fnote, MUTED)
    ny2 = ny + 34
    for k, seg in enumerate(wrap(notes[1], fnote, MW - 2 * MARGIN - 60, maxlines=2)):
        T((MARGIN + 30, ny2 + k * 25), seg, fnote, CREAM if k == 0 else MUTED)
    T((MARGIN + 30, py + 184),
      "참고 — A 컷의 NINEVEH 배너가 이동 경로 시작선에 닿는 것은 안 1 원형(피스 컷)과 동일한 기존 상태이며, 유닛 교체와 무관하다.",
      SB.font(KR, 15), MUTED)

    # ---- footer ---------------------------------------------------------
    fy = MH - 56
    d.line([(MARGIN, fy), (MW - MARGIN, fy)], fill=LINE, width=2)
    T((MARGIN, fy + 12),
      "BASEMAP NASA Blue Marble Shaded Relief (PD) · BORDERS Cliopatria / Seshat v0.21 (CC BY 4.0) · "
      "COAST/RIVERS Natural Earth 10m (PD) · UNITS assets_docu (발판 없는 실사) · UI civ_sheet / civ_scope3 · TYPE Cinzel + Noto Sans KR",
      SB.font(KR, 15), MUTED)
    T((MW - MARGIN, fy + 12), "FLIPCUT · HYBRID A + DOCU · 2026-11-23", SB.font(CINZEL, 15),
      GOLD, anchor="ra", tracking=0.12)

    # ---- sheet QC -------------------------------------------------------
    bad = []
    for i in range(len(reg)):
        for j in range(i + 1, len(reg)):
            a, b = reg[i][0], reg[j][0]
            if not (a[2] <= b[0] or a[0] >= b[2] or a[3] <= b[1] or a[1] >= b[3]):
                bad.append((reg[i][1], reg[j][1]))
    off = [t for r, t in reg if r[0] < 0 or r[1] < 0 or r[2] > MW or r[3] > MH]
    outside = [t for r, t in reg if r[0] < MARGIN - 1 or r[2] > MW - MARGIN + 1]

    out = DOWNLOADS / "flipcut_hybrid_a_docu_sheet.png"
    sheet.save(out)
    info = dict(sheet=str(out), size=list(sheet.size), text_overlaps=bad, off_frame=off,
                margin_overflow=outside, rects=len(reg),
                cuts={k: dict(overlaps=v["overlaps"], off_frame=v["off_frame"],
                              arrow_hits=v.get("arrow_hits", []), units=v.get("units", []))
                      for k, v in qc_all.items()})
    (HERE / "out_bible" / "civ_docu_sheet_qc.json").write_text(
        json.dumps(info, indent=1, ensure_ascii=False))
    print(json.dumps({k: v for k, v in info.items() if k not in ("rects", "cuts")},
                     ensure_ascii=False))
    return out, info


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", nargs="?", default="sheet", choices=["cut", "all", "sheet"])
    ap.add_argument("scene", nargs="?", default="A")
    ap.add_argument("mode", nargs="?", default="docu", choices=["piece", "docu"])
    ap.add_argument("--h", type=float, default=DOCU_H)
    ap.add_argument("--sat", type=float, default=DOCU_SAT)
    a = ap.parse_args()
    OUTS.mkdir(parents=True, exist_ok=True)
    if a.what in ("cut", "all"):
        todo = ([(t, m) for t in ("A", "B") for m in ("piece", "docu")]
                if a.what == "all" else [(a.scene, a.mode)])
        for tag, mode in todo:
            img, info = scene(SCENES[tag], mode, h=a.h, sat=a.sat)
            p = OUTS / f"{tag}_{mode}.png"
            img.save(p)
            (OUTS / f"{tag}_{mode}.json").write_text(json.dumps(info, indent=1, ensure_ascii=False))
            print(p, img.size, "overlaps:", info["overlaps"], "off:", info["off_frame"],
                  "hits:", info.get("arrow_hits"))
    if a.what in ("all", "sheet"):
        build_sheet()


if __name__ == "__main__":
    main()
