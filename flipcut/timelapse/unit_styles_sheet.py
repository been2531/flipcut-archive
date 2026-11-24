#!/usr/bin/env python3
"""8-way unit style sheet — every style on the real FlipCut documentary map.

    python3 unit_styles_sheet.py          # → downloads/flipcut_unit_styles_8way_sheet.png

One sheet, three ways of looking at the same eight styles:

  row 1       1:1 close-up crops (army over empire territory, galley over open sea)
  block A–D   9:16 S1 close-up scene  +  9:16 S2 wide scene
  block E–H   the same two scenes, same unit positions, same sprite heights

Every style draws the *same* figure set at the same scale on the same plate, so
the only difference on the sheet is the art direction itself. Scene furniture
(empire fill, campaign arrows, city labels, one-line subtitle) comes from
bible_empires so the cuts match the film's real language.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import bible_data as BD
import bible_empires as BE
import unit_sprites as U
import unit_styles as ST
import unit_sheet as US

S = BE.S
CW, CH = BE.CW, BE.CH
OUT = HERE / "out_bible"
DOWNLOADS = Path("/workspace/downloads")
SHEET = DOWNLOADS / "flipcut_unit_styles_8way_sheet.png"

KR = "/workspace/.local/share/fonts/NotoSansKR.ttf"
MONT_B, MONT_SB, MONT_BLACK = BE.MONT_B, BE.MONT_SB, BE.MONT_BLACK
CREAM = (250, 244, 232)
GOLD = (240, 196, 122)
BG = (12, 15, 20)
LINE = (46, 54, 66)
MUTED = (150, 158, 170)
GOOD = (132, 200, 150)
BAD = (226, 130, 110)

_F: dict = {}


def font(path, size):
    k = (path, size)
    if k not in _F:
        _F[k] = ImageFont.truetype(path, size)
    return _F[k]


# ------------------------------------------------------------------ scenes
COL = BE.COLORS

LAND = dict(
    stage="S1",
    cam=BE.Cam(33.9, 37.1, 35.30), plate="bible_s1_z8",
    fill="rome_100", fill_color=COL["rome"],
    route=[(36.9, 35.0), (36.3, 34.0), (35.9, 33.0), (35.4, 32.3), (35.21, 31.78)],
    route_color=(226, 176, 148),
    cities=[("DAMASCUS", 36.30, 33.51, 22, 18, -42, "left"),
            ("JERUSALEM", 35.21, 31.78, 22, 20, 42, "right")],
    sub=[("THE", 0), ("LEGIONS", 1), ("MARCH", 0), ("SOUTH.", 0)],
)

WIDE = dict(
    stage="S2",
    cam=BE.Cam(25.6, 41.6, 44.2), plate="bible_s2_z7",
    fill="rome_100", fill_color=COL["rome"],
    route=[(36.16, 36.20), (35.4, 35.3), (34.2, 34.75), (32.6, 34.3),
           (30.8, 34.3), (29.0, 35.2), (27.6, 36.8)],
    route_color=(255, 226, 168),
    cities=[("ANTIOCH", 36.16, 36.20, 21, 14, -48, "right"),
            ("EPHESUS", 27.34, 37.94, 21, 14, 38, "right"),
            ("CYPRUS", 33.2, 34.75, 18, 12, -36, "center")],
    sub=[("THE", 0), ("WORD", 0), ("CROSSES", 1), ("THE", 0), ("SEA.", 0)],
)

UNITS = {
    "S1": [("army", 36.15, 33.35, 1.35, 0.25, COL["rome"]),
           ("clash", 35.21, 31.78, 1.30, 0.0, (176, 120, 96))],
    "S2": [("apostle_sea", 30.30, 33.55, 1.42, 0.45, (150, 118, 78)),
           ("apostle_land", 31.10, 38.55, 1.18, 0.15, (150, 118, 78)),
           ("church", 36.16, 36.20, 1.02, 0.0, (150, 118, 78)),
           ("church", 27.34, 37.94, 0.85, 0.0, (150, 118, 78))],
}


def scene_base(spec):
    if spec.get("cam") is not None:
        cam = spec["cam"]
        raw = US.plate_base(spec["plate"], cam)
        base = dict(img=raw, rgb=np.asarray(raw.convert("RGB")), land=BE.land_mask(cam))
    else:
        cam = BE.CAMS[spec["stage"]]
        base = BE.base_plate(spec["stage"])
    img = base["img"].copy()
    _pr, geom = BD.load(spec["fill"])
    BE.fill_territory(img, base, cam, geom, spec["fill_color"])
    BE.rivers_on_top(img, cam)
    BE.campaign(img, cam, spec["route"], spec["route_color"],
                width=8 if spec["stage"] == "S1" else 7, head=26,
                dashed=spec["stage"] == "S2")
    return img, cam


def _lum_tile(tile):
    a = np.asarray(tile.getchannel("A"))
    rgb = np.asarray(tile.convert("RGB")).astype(np.float32)
    L = rgb @ np.array([0.299, 0.587, 0.114], np.float32)
    return a, L


def place(img, cam, style, kind, lon, lat, scale, phase, color, stats, tag=""):
    x, y = cam.px(lon, lat)
    tile, (ax, ay) = ST.render(kind, style, scale * S, phase, color)
    px, py = int(round(x - ax)), int(round(y - ay))
    rect = (px, py, px + tile.width, py + tile.height)
    a, L = _lum_tile(tile)
    sp = np.asarray(tile.convert("RGB")).astype(np.float32)
    bg = np.asarray(img.crop(rect).convert("RGB")).astype(np.float32)
    solid = a > 245
    dl = None
    if solid.any():
        dL = L[solid] - (bg[solid] @ np.array([0.299, 0.587, 0.114], np.float32))
        da = (sp[solid][:, 0] - sp[solid][:, 1]) - (bg[solid][:, 0] - bg[solid][:, 1])
        db = (0.5 * (sp[solid][:, 0] + sp[solid][:, 1]) - sp[solid][:, 2]) - \
             (0.5 * (bg[solid][:, 0] + bg[solid][:, 1]) - bg[solid][:, 2])
        de = np.sqrt(dL ** 2 + 0.55 * (da ** 2 + db ** 2))
        dl = float(np.median(de))
    img.alpha_composite(tile, (max(0, px), max(0, py)), (max(0, -px), max(0, -py)))
    bb = tile.getchannel("A").point(lambda v: 255 if v > 200 else 0).getbbox()
    ink = (px + (bb[0] if bb else 0), py + (bb[1] if bb else 0),
           px + (bb[2] if bb else tile.width), py + (bb[3] if bb else tile.height))
    stats.append(dict(tag=tag or kind, kind=kind, rect=rect, ink=ink, dL=dl))
    return ink


def build_cut(spec, style, base, cam):
    img = base.copy()
    st = []
    for kind, lon, lat, scale, phase, color in UNITS[spec["stage"]]:
        place(img, cam, style, kind, lon, lat, scale, phase, color, st,
              tag=f"{kind}@{lon:.1f}")
    for name, lon, lat, size, dx, dy, side in spec["cities"]:
        US.label(img, cam, lon, lat, name, size, dx, dy, side=side, stats=st,
                 tag=f"label:{name}")
    nar = BE.narration(img, spec["sub"])
    tag = f"{spec['stage']} · {'CLOSE' if spec['stage'] == 'S1' else 'WIDE'}"
    dd = ImageDraw.Draw(img)
    f = ImageFont.truetype(MONT_SB, int(19 * S))
    tw = dd.textlength(tag, font=f)
    dd.rounded_rectangle([(26 * S), (26 * S), (26 * S) + tw + 26 * S, (26 * S) + 34 * S],
                         radius=6 * S, fill=(10, 12, 16, 150))
    dd.text((26 * S + 13 * S, 26 * S + 7 * S), tag, font=f, fill=(238, 232, 218, 235))
    # thin frame so the cut reads as a phone frame on the sheet
    dd.rectangle([0, 0, img.width - 1, img.height - 1], outline=(0, 0, 0, 60), width=int(2 * S))
    return img, st, nar


def qc(stats, size, nar):
    W, H = size
    probs = []
    sprites = [s for s in stats if s.get("kind") != "label"]
    labels = [s for s in stats if s.get("kind") == "label"]
    for s in stats:
        x0, y0, x1, y1 = s.get("ink") or s["rect"]
        if x0 < 6 or y0 < 6 or x1 > W - 6 or y1 > H - 6:
            probs.append(f"{s['tag']} 프레임 밖")
    for i, a in enumerate(sprites):
        for b in sprites[i + 1:]:
            ax0, ay0, ax1, ay1 = a["ink"]
            bx0, by0, bx1, by1 = b["ink"]
            iw = min(ax1, bx1) - max(ax0, bx0)
            ih = min(ay1, by1) - max(ay0, by0)
            if iw > 3 and ih > 3:
                ov = iw * ih / min((ax1 - ax0) * (ay1 - ay0), (bx1 - bx0) * (by1 - by0))
                if ov > 0.05:
                    probs.append(f"{a['tag']}×{b['tag']} {ov*100:.0f}%")
    for a in sprites:
        for b in labels:
            ax0, ay0, ax1, ay1 = a["ink"]
            bx0, by0, bx1, by1 = b["rect"]
            if min(ax1, bx1) - max(ax0, bx0) > 2 and min(ay1, by1) - max(ay0, by0) > 2:
                probs.append(f"{a['tag']}×{b['tag']}")
    for i, a in enumerate(labels):
        for b in labels[i + 1:]:
            if min(a["rect"][2], b["rect"][2]) - max(a["rect"][0], b["rect"][0]) > 2 and \
               min(a["rect"][3], b["rect"][3]) - max(a["rect"][1], b["rect"][1]) > 2:
                probs.append(f"{a['tag']}×{b['tag']}")
    nr = tuple(int(round(v * S)) for v in nar["rect"])
    for s in sprites:
        x0, y0, x1, y1 = s["ink"]
        if min(x1, nr[2]) - max(x0, nr[0]) > 2 and min(y1, nr[3]) - max(y0, nr[1]) > 2:
            probs.append(f"{s['tag']}×자막")
    for b in labels:
        if min(b["rect"][2], nr[2]) - max(b["rect"][0], nr[0]) > 2 and \
           min(b["rect"][3], nr[3]) - max(b["rect"][1], nr[1]) > 2:
            probs.append(f"{b['tag']}×자막")
    dls = [s["dL"] for s in sprites if s["dL"] is not None]
    return dict(problems=probs, dL_min=round(min(dls), 1) if dls else None,
                dL=[round(d, 1) for d in dls])


# ------------------------------------------------------------------ close-ups
def closeups():
    """Two 1:1 native-pixel crops per style: army on territory, galley at sea."""
    land_base, lcam = scene_base(LAND)
    wide_base, wcam = scene_base(WIDE)
    out = {}
    for style in ST.ORDER:
        cells = []
        for base, cam, kind, lon, lat, color in (
                (land_base, lcam, "army", 36.05, 33.15, COL["rome"]),
                (wide_base, wcam, "apostle_sea", 31.60, 34.55, (150, 118, 78))):
            W0 = int(300 * S)
            cx, cy = cam.px(lon, lat)
            crop = base.crop((int(cx) - W0 // 2, int(cy) + int(0.20 * W0) - W0,
                              int(cx) + W0 - W0 // 2, int(cy) + int(0.20 * W0))).convert("RGBA")
            ST.draw(crop, kind, style, W0 // 2, W0 - int(0.26 * W0), 1.0 * S, 0.3, color)
            cells.append(crop.resize((300, 300), Image.LANCZOS).convert("RGB"))
        out[style] = cells
    return out


# ------------------------------------------------------------------ sheet
def build():
    DOWNLOADS.mkdir(parents=True, exist_ok=True)

    land_base, lcam = scene_base(LAND)
    wide_base, wcam = scene_base(WIDE)
    land_base.convert("RGB").resize((720, 1280), Image.LANCZOS).save(OUT / "scene8_land_base.png")
    wide_base.convert("RGB").resize((720, 1280), Image.LANCZOS).save(OUT / "scene8_wide_base.png")

    cuts, qcs = {}, {}
    for style in ST.ORDER:
        for key, spec, base in (("L", LAND, land_base), ("W", WIDE, wide_base)):
            img, st, nar = build_cut(spec, style, base, (spec.get("cam") or BE.CAMS[spec["stage"]]))
            qcs[(style, key)] = qc(st, (img.width, img.height), nar)
            cuts[(style, key)] = img.resize((600, 1067), Image.LANCZOS).convert("RGB")
            if style in ("token", "editorial", "glow", "coin", "3d_mini", "cartoon",
                         "engraving", "wooden_piece"):
                img.convert("RGB").save(OUT / f"cut8_{style}_{key}.png")

    close = closeups()

    # ---- geometry
    W = 2586
    M = 44
    cw = 300
    gap = 14
    bw = 600
    cell_h = 1067
    y_title, y_sub, y_row1_lab, y_row1 = 34, 118, 196, 236
    y_row1_tag = y_row1 + 2 * cw + 12
    y_b1 = y_row1_tag + 84
    y_b1_hdr = y_b1 + 46
    y_b1_cut = y_b1_hdr + 34
    y_b2 = y_b1_cut + 2 * cell_h + 108
    y_b2_hdr = y_b2 + 46
    y_b2_cut = y_b2_hdr + 34
    y_foot = y_b2_cut + 2 * cell_h + 116
    H = y_foot + 290

    sheet = Image.new("RGBA", (W, H), BG + (255,))
    d = ImageDraw.Draw(sheet)

    # ---- header
    f_t, f_k, f_s = font(KR, 52), font(KR, 30), font(KR, 23)
    t = "FlipCut · 유닛 8가지 아트 스타일"
    d.text((M, y_title), t, font=f_t, fill=CREAM)
    x2 = M + d.textlength(t, font=f_t) + 22
    d.text((x2, y_title + 16), "실제 다큐맵 인맵 비교", font=f_k, fill=GOLD)
    d.text((M, y_sub),
           "같은 유닛 · 같은 지도 · 계열별 기준 높이 동일 · 같은 접지 그림자 규칙 — "
           "다른 것은 아트 디렉션 하나뿐   |   정지 시트 전용 · MP4 렌더/푸시 없음",
           font=f_s, fill=MUTED)
    d.text((W - M, y_title + 12), "work/timelapse/unit_styles.py", font=font(MONT_SB, 20),
           fill=MUTED, anchor="ra")
    d.text((W - M, y_title + 44), "sheet: work/timelapse/unit_styles_sheet.py", font=font(MONT_SB, 20),
           fill=(104, 112, 124), anchor="ra")
    d.line([(M, 172), (W - M, 172)], fill=LINE, width=2)

    # ---- row 1 : 1:1 close-ups
    d.text((M, y_row1_lab), "01", font=font(MONT_BLACK, 24), fill=GOLD)
    d.text((M + 42, y_row1_lab - 2), "1:1 실물 크기 크롭 — 제국 영토(위) / 지중해 바다(아래)",
           font=font(KR, 24), fill=CREAM)
    d.text((W - M, y_row1_lab + 2), "확대·축소 없음 · 1080 프레임 원본 픽셀", font=font(KR, 18),
           fill=MUTED, anchor="ra")
    for i, style in enumerate(ST.ORDER):
        x = M + i * (cw + gap)
        army, ship = close[style]
        sheet.paste(army, (x, y_row1))
        sheet.paste(ship, (x, y_row1 + cw + 8))
        d.rectangle([x, y_row1, x + cw - 1, y_row1 + 2 * cw + 7], outline=(70, 80, 94), width=1)
        d.text((x + 3, y_row1 + 4), "ARMY 1:1", font=font(MONT_SB, 14), fill=(240, 234, 220))
        d.text((x + 3, y_row1 + cw + 12), "SHIP 1:1", font=font(MONT_SB, 14), fill=(240, 234, 220))
        st = ST.STYLES[style]
        d.text((x, y_row1_tag), f"{st['letter']} · {st['ko']}", font=font(KR, 21), fill=CREAM)
        d.text((x, y_row1_tag + 28), st["tag"], font=font(KR, 15), fill=MUTED)

    # ---- blocks
    for bi, names in enumerate((ST.ORDER[:4], ST.ORDER[4:])):
        yb = y_b1 if bi == 0 else y_b2
        yh = y_b1_hdr if bi == 0 else y_b2_hdr
        yc = y_b1_cut if bi == 0 else y_b2_cut
        d.line([(M, yb - 28), (W - M, yb - 28)], fill=LINE, width=2)
        d.text((M, yb - 2), f"0{bi + 2}", font=font(MONT_BLACK, 24), fill=GOLD)
        d.text((M + 42, yb - 4),
               ("코드 벡터 4종 — 베이스·코인·글로우를 100% 코드로" if bi == 0
                else "래스터 4종 — images 1회 생성 → 마젠타 키 매트"),
               font=font(KR, 24), fill=CREAM)
        d.text((W - M, yb), "9:16 인맵 프리뷰 · 유닛 위치·크기 동일", font=font(KR, 18),
               fill=MUTED, anchor="ra")
        for j, style in enumerate(names):
            x = M + j * (bw + gap)
            st = ST.STYLES[style]
            head = f"{st['letter']} · {st['ko']}"
            d.text((x, yh), head, font=font(KR, 26), fill=GOLD)
            d.text((x + d.textlength(head, font=font(KR, 26)) + 10, yh + 6), st["en"],
                   font=font(MONT_B, 17), fill=(152, 160, 172))
            sheet.paste(cuts[(style, "L")], (x, yc))
            d.rectangle([x, yc, x + bw - 1, yc + cell_h - 1], outline=(74, 84, 98), width=1)
            sheet.paste(cuts[(style, "W")], (x, yc + cell_h + 14))
            d.rectangle([x, yc + cell_h + 14, x + bw - 1, yc + 2 * cell_h + 13],
                        outline=(74, 84, 98), width=1)
            q1, q2 = qcs[(style, "L")], qcs[(style, "W")]
            yy = yc + 2 * cell_h + 28
            ok1 = "0" if not q1["problems"] else f"⚠{len(q1['problems'])}"
            ok2 = "0" if not q2["problems"] else f"⚠{len(q2['problems'])}"
            dl = min(v for v in (q1["dL_min"], q2["dL_min"]) if v is not None)
            bad = bool(q1["problems"] or q2["problems"])
            d.text((x, yy), f"겹침 {ok1}/{ok2}   ΔE 최소 {dl}", font=font(KR, 15),
                   fill=BAD if bad else GOOD)
            if bad:
                d.text((x, yy + 20), "; ".join((q1["problems"] + q2["problems"])[:2]),
                       font=font(KR, 13), fill=BAD)

    # ---- footer
    d.line([(M, y_foot), (W - M, y_foot)], fill=LINE, width=2)
    d.text((M, y_foot + 14), "판단 포인트", font=font(KR, 22), fill=GOLD)
    dmin = {k: min(v for v in (qcs[(k, "L")]["dL_min"], qcs[(k, "W")]["dL_min"]) if v is not None)
            for k in ST.ORDER}
    notes = [
        ("token", "베이스 덕에 지도 위 ‘놓인 말’로 읽힘. 단체 유닛은 베이스가 넓어 뭉개짐."),
        ("editorial", "지도에 가장 자연스럽게 붙음. 항적·발자국이 진행 방향을 보탬."),
        ("glow", "바다·사막 양쪽 분리 최강. ‘발광 아이콘’ 톤이 다큐와 충돌."),
        ("coin", "문장 판독성 최고. 실루엣이 사라져 군대의 표정은 없음."),
        ("3d_mini", "질감 최고, 지도와 가장 이질적. 9종 전부 생성해야 세트가 맞음."),
        ("cartoon", "캐릭터성 최고. 채도가 높아 톤다운 필요, 축소 내성은 좋음."),
        ("engraving", "지도 질감과 가장 동질. 축소하면 해칭이 뭉개짐."),
        ("wooden_piece", "워룸 토드. 어두운 바다에서 목재 톤이 죽어 경계가 약함."),
    ]
    notes[7] = ("wooden_piece", "워룸 무드. 어두운 바다에서 목재 톤이 죽어 경계가 약함.")
    half = (W - 2 * M) // 2
    f_note = font(KR, 16)
    for i, (k, txt) in enumerate(notes):
        st = ST.STYLES[k]
        x = M + (i % 2) * half
        yy = y_foot + 50 + (i // 2) * 32
        head = f"{st['letter']} {st['ko']}"
        d.text((x, yy), "· " + head, font=f_note, fill=(226, 206, 160))
        x2 = x + d.textlength("· " + head, font=f_note) + 8
        d.text((x2, yy), f"{txt}  ΔE {dmin[k]:.0f}", font=f_note, fill=(198, 204, 214))
    d.text((M, y_foot + 50 + 4 * 32 + 12),
           "추천: 장기 기본값은 B(에디토리얼) — 지도에 붙고, 스티커가 없고, 9종 전부 코드로 즉시 재생성된다. "
           "G(동판화)는 ‘고지도’ 에피소드 한정, D(코인)는 S2 와이드 전용 핀으로 분리 운용.",
           font=font(KR, 16), fill=(240, 226, 196))
    d.text((M, y_foot + 50 + 4 * 32 + 40),
           "규칙: 스프라이트 높이는 계열별 HEIGHT_REF 기준 동일 · 좌표 고정(랜덤 없음) · "
           "AI 생성은 E~H 샘플 24컷뿐(A~D는 코드 벡터) · ΔE = 유닛 고체 픽셀과 그 아래 지형의 밝기·색차 중앙값",
           font=font(KR, 15), fill=(140, 148, 160))
    d.text((M, y_foot + 50 + 4 * 32 + 64),
           "컷 카메라: S1 3.2°E폭(33.9~37.1E) · S2 16°E폭(25.6~41.6E) — 유닛 스케일은 영화와 동일(1.0~1.5×). "
           "지도·영토·화살표·자막은 bible_empires 실제 자산",
           font=font(KR, 15), fill=(140, 148, 160))

    out = sheet.convert("RGB")
    out.save(SHEET)
    print("sheet:", SHEET, out.size)
    for k, v in qcs.items():
        print("  ", k, v["problems"], "dL", v["dL"])
    return qcs


if __name__ == "__main__":
    build()
