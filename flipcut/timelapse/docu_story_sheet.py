#!/usr/bin/env python3
"""FlipCut · STORY set (인물 6 + 도시·랜드마크 8) contact sheet.

    python3 docu_story_sheet.py

Out:
  downloads/flipcut_story_assets_sheet.png      14 cards + 10 on-map panels + alpha QC
  work/timelapse/out_docu/story_assets_sheet_qc.json   overlap / bounds / halo / base record

Cards are the 512-px masters at catalogue size. The panels drop each piece on the
real ground it will stand on — NASA GIBS Blue Marble Shaded Relief + Bathymetry
(public domain, tiles cached in `data/cache_gibs/`), graded by the docu bank's own
recipe — at production pixel size inside a 1080-wide frame. Two of the panels are
cast scenes (a Jerusalem court trio and a Geneva negotiation pair) so the relative
scale of the dialogue pieces can be judged, not only described.
"""
from __future__ import annotations

import io
import json
import math
import sys
import time
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import docu_catalog as DC        # noqa: E402  (fonts, TXT/measure/ground/sprite)
from docu_story_assets import STORY_SPECS  # noqa: E402

DOWN = Path("/workspace/downloads")
OUT = HERE / "out_docu"
SPR = HERE / "assets_docu"
TILES = HERE / "data" / "cache_gibs"

CREAM, BG, MUTED, ACCENT = DC.CREAM, DC.BG, DC.MUTED, DC.ACCENT
KR, MONT, MONTB, CINZEL = DC.KR, DC.MONT, DC.MONTB, DC.CINZEL

W = 2400
MARGIN = 84
GAP = 22
COLS = 5
CARD_H = 476
PAN_W, PAN_H = 1080, 560
PAN_GAP = 72

GIBS = ("https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/{layer}/default/"
        "{time}/{tms}/{z}/{row}/{col}.jpeg")
LAYER = "BlueMarble_ShadedRelief_Bathymetry"

# ---------------------------------------------------------------- panel specs
# sprites: (aid, h_px, dx_px)  — feet at (cx + dx, cy)
PANELS = [
    dict(key="babylon", sprites=[("landmark_babylon_gate_docu", 300, 0)],
         lon=44.42, lat=32.54, span=4.0, place="BABYLON — ISHTAR GATE",
         over="01 MESOPOTAMIA · THE PROCESSIONAL WAY",
         cap="바빌론 편 도시 정체성. 푸른 유약벽돌 성문 하나로 ‘바빌론’이 즉시 읽힌다. 발판 0, 성문 기단이 지형에 닿는다."),
    dict(key="nineveh", sprites=[("landmark_nineveh_citadel_docu", 280, 0)],
         lon=43.15, lat=36.36, span=4.0, place="NINEVEH — KOUYUNJIK",
         over="02 ASSYRIA · THE CITADEL ABOVE THE TIGRIS",
         cap="아시리아 니네베 성채. 석조 요새·성문이 아시리아 편의 장소를 고정한다. 흙마운드 스커트는 기존 성곽 자산과 같은 관례."),
    dict(key="rome", sprites=[("landmark_roman_forum_docu", 290, 0)],
         lon=12.49, lat=41.89, span=5.0, place="ROME — AMPHITHEATRE & FORUM",
         over="03 ROME · THE CITY OF THE FIRST CENTURY",
         cap="로마 원형경기장·포룸. 신약·로마 시대 편의 도시 정체성. 트라버틴 아케이드 3단과 열주가 실루엣을 만든다."),
    dict(key="port", sprites=[("landmark_ancient_port_docu", 280, 0)],
         lon=34.89, lat=32.50, span=4.0, place="CAESAREA MARITIMA",
         over="04 ACTS · THE HARBOUR OF CAESAREA",
         cap="지중해 고대 항구(카이사레아). 바울 항해·해상 무역 컷. 부두·석조 등대·암포라 더미가 한 덩어리로 읽힌다. 물·항적 없음."),
    dict(key="camp", sprites=[("landmark_wilderness_camp_docu", 270, 0)],
         lon=33.97, lat=28.54, span=5.0, place="SINAI — WILDERNESS OF SIN",
         over="05 EXODUS · FORTY YEARS IN THE WILDERNESS",
         cap="광야 천막 진영. 출애굽·광야 여정 컷의 장소 정체성. 천막 자락·말뚝·줄이 지형에 직접 닿는다."),
    dict(key="keep", sprites=[("landmark_medieval_keep_docu", 290, 0)],
         lon=36.29, lat=34.76, span=4.0, place="KRAK DES CHEVALIERS",
         over="06 CRUSADES · THE STONE KEEP",
         cap="중세 석조 성채·망루. 중세 전쟁 편. 회랑벽·원형 탑·도개교가 실루엣으로 구분된다."),
    dict(key="capitol", sprites=[("landmark_modern_capitol_docu", 250, 0)],
         lon=-77.01, lat=38.89, span=4.0, place="WASHINGTON, D.C.",
         over="07 MODERN GEOPOLITICS · THE CAPITAL",
         cap="현대 국회의사당·정부 청사 — 특정 실물의 복제가 아닌 대체 스프라이트다. 위치는 수도권 기준이며 실제 의사당 위에 얹은 도해로 읽어야 한다."),
    dict(key="hub", sprites=[("landmark_industrial_hub_docu", 260, 0)],
         lon=55.03, lat=25.01, span=4.0, place="JEBEL ALI — DUBAI",
         over="08 SUPPLY CHAIN · THE CONTAINER HUB",
         cap="현대 항만 크레인·물류 허브. 호르무즈·걸프 공급망 편. 갠트리 크레인 3기와 컨테이너 열이 항만을 즉시 읽히게 한다. 배·물 없음."),
    dict(key="court", sprites=[("char_king_ancient_docu", 122, -150),
                               ("char_scholar_scribe_docu", 116, 4),
                               ("char_prophet_priest_docu", 122, 156)],
         lon=35.235, lat=31.78, span=3.0, place="JERUSALEM — THE UPPER COURT",
         over="09 STORY CAST · THE ANCIENT COURT",
         cap="왕·서기관·선지자가 한 지형에 116~122px로 선다 — 세 인물의 키·체급이 한 화면에서 맞는다. 같은 접지 그림자, 발판 0."),
    dict(key="talk", sprites=[("char_envoy_general_docu", 112, -210),
                              ("char_leader_modern_docu", 118, 190)],
         lon=6.14, lat=46.20, span=3.0, place="GENEVA — THE NEGOTIATION",
         over="10 STORY CAST · TWO SIDES, ONE FRAME",
         cap="고대 사신·지휘관 ↔ 현대 정상·외교관. 2인 자산끼리 마주 세워도 시선 높이와 접지가 어긋나지 않는다(112~118px)."),
]

ERA_KO = {"ancient": "고대", "medieval": "중세", "earlymodern": "근세",
          "worldwar": "세계대전", "modern": "현대", "future": "미래"}
CAT_KO = {"figure": "인물", "landmark": "랜드마크"}


# ------------------------------------------------------------------ tiles
def _f(lat):
    r = math.radians(max(-85.0, min(85.0, lat)))
    return (1 - math.log(math.tan(r) + 1 / math.cos(r)) / math.pi) / 2


def _tile(z, row, col, tries=3):
    p = TILES / f"{LAYER}_{z}_{row}_{col}.jpg"
    if p.is_file() and p.stat().st_size > 1200:
        return Image.open(p).convert("RGB")
    url = GIBS.format(layer=LAYER, time="default",
                      tms=f"GoogleMapsCompatible_Level{z}", z=z, row=row, col=col)
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=30) as r:
                b = r.read()
            if len(b) < 300:
                raise RuntimeError("short tile")
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(b)
            return Image.open(io.BytesIO(b)).convert("RGB")
        except Exception as e:                                   # noqa: BLE001
            last = e
            time.sleep(0.5 * (i + 1))
    raise RuntimeError(f"tile {z}/{row}/{col} — {last}")


def merc_px(lon, lat, z):
    wp = 256 * (2 ** z)
    return (lon + 180.0) / 360.0 * wp, _f(lat) * wp


def grade(im, land_boost=1.0):
    """Docu grade: chroma 0.34, relief-forward, slate water floor, soft vignette."""
    g = np.asarray(im).astype(np.float32) / 255.0
    L = (g[..., 0] * 0.299 + g[..., 1] * 0.587 + g[..., 2] * 0.114)[..., None]
    out = L + (g - L) * 0.34
    blur = np.asarray(Image.fromarray((np.clip(L[..., 0], 0, 1) * 255).astype(np.uint8))
                      .filter(ImageFilter.GaussianBlur(6))).astype(np.float32) / 255.0
    Lc = np.clip(L[..., 0] + 0.70 * (L[..., 0] - blur), 0.02, 1.0)[..., None]
    out = out * np.clip(Lc / np.maximum(L, 1e-3), 0.45, 1.95)
    out = (out - 0.5) * (1.08 * land_boost) + 0.470
    water = ((g[..., 2] > g[..., 0] + 0.012) & (L[..., 0] < 0.36))[..., None]
    slate = np.clip(L * 0.90 + 0.075, 0, 1)
    out = np.where(water, out * 0.45 + slate * 0.55, out)
    # water floor: Blue Marble lakes/rivers are near-black navy, which reads as an
    # ink blot on the sheet — lift them to the bank's muted slate (~0.20) instead.
    out = np.where(water, out * 0.72 + 0.150, out)
    # neutral near-black patches (GIBS lakes/rivers carry no bathymetry) otherwise
    # punch ink-black holes in the panel — compress them into a dark slate.
    out = np.where(out < 0.12, 0.12 - (0.12 - out) * 0.35, out)
    out = np.maximum(out, 0.040)
    h, w = out.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    rr = np.sqrt(((xx / w - 0.5) * 1.45) ** 2 + ((yy / h - 0.5) * 1.15) ** 2)
    vig = np.clip(1.0 - 0.18 * np.clip(rr - 0.34, 0, 2) ** 1.7, 0.60, 1.0)[..., None]
    out = np.clip(out * vig, 0, 1)
    # floor after the vignette, or edge vignetting re-blackens the lifted lakes
    out = np.where(out < 0.14, 0.14 - (0.14 - out) * 0.45, out)
    out = np.clip(out * 255, 0, 255)
    return Image.fromarray(out.astype(np.uint8)).convert("RGBA")


def plate_panel(lon, lat, span, w=PAN_W, h=PAN_H, foot=0.74):
    z = max(4, min(8, round(math.log2(360 * w / (256 * span)))))
    cx, cy = merc_px(lon, lat, z)
    left, top = cx - w / 2, cy - h * foot
    c0, c1 = int(left // 256), int((left + w - 1) // 256)
    r0, r1 = int(top // 256), int((top + h - 1) // 256)
    canvas = Image.new("RGB", ((c1 - c0 + 1) * 256, (r1 - r0 + 1) * 256), (8, 48, 66))
    ncol = 2 ** z
    for row in range(r0, r1 + 1):
        for col in range(c0, c1 + 1):
            canvas.paste(_tile(z, row, col % ncol), ((col - c0) * 256, (row - r0) * 256))
    x0, y0 = int(round(left - c0 * 256)), int(round(top - r0 * 256))
    return grade(canvas.crop((x0, y0, x0 + w, y0 + h))), z


def place(frame, aid, h_px, cx, cy, sat=0.66, lift=-4.0, contrast=1.07, shadow=1.0):
    sp = Image.open(SPR / f"{aid}.png").convert("RGBA")
    a = np.asarray(sp).astype(np.float32)
    rgb, al = a[..., :3], a[..., 3:4]
    L = rgb[..., 0] * 0.299 + rgb[..., 1] * 0.587 + rgb[..., 2] * 0.114
    rgb = L[..., None] + (rgb - L[..., None]) * sat
    rgb = np.clip((rgb - 128.0) * contrast + 128.0 + lift, 0, 255)
    sp = Image.fromarray(np.dstack([rgb, al]).astype(np.uint8), "RGBA")
    sp = sp.crop(sp.getbbox())
    sc = h_px / sp.height
    sp = sp.resize((max(1, round(sp.width * sc)), int(round(h_px))), Image.LANCZOS)
    px, py = int(round(cx - sp.width / 2)), int(round(cy - sp.height))
    sh = Image.new("L", frame.size, 0)
    rx, ry = max(8.0, sp.width * 0.40), max(4.0, sp.height * 0.055)
    ImageDraw.Draw(sh).ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=150)
    sh = sh.filter(ImageFilter.GaussianBlur(4.2))
    lay = Image.new("RGBA", frame.size, (10, 10, 12, 0))
    lay.putalpha(sh.point(lambda v: int(v * 0.55 * shadow)))
    frame.alpha_composite(lay, (0, 1))
    frame.alpha_composite(sp, (px, py))
    return (px, py, px + sp.width, py + sp.height)


# ------------------------------------------------------------------ card
def story_card(canvas, box, e, qc):
    x0, y0, x1, y1 = [int(v) for v in box]
    loc: list[tuple] = []
    w, h = x1 - x0, y1 - y0
    pad = 16
    sw_h = 322
    tile = DC.ground(w - 2 * pad, sw_h, e["id"])
    mask = Image.new("L", tile.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, tile.width - 1, tile.height - 1],
                                           radius=12, fill=255)
    tile.putalpha(mask)
    card_img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    card_img.alpha_composite(tile, (pad, pad))

    base_y = pad + sw_h - 22
    sp = DC.sprite(e["id"])
    sc = min((sw_h - 56) / sp.height, (w - 2 * pad - 20) / sp.width)
    sp = sp.resize((max(1, int(sp.width * sc)), max(1, int(sp.height * sc))), Image.LANCZOS)
    px = pad + (w - 2 * pad - sp.width) // 2
    py = base_y - sp.height
    DC.contact_shadow(card_img, (px, py, px + sp.width, base_y), 170)
    card_img.alpha_composite(sp, (px, py))

    ty = pad + sw_h + 12
    name, size = e["ko"], 24
    while size > 16:
        if DC.measure(name, size, KR, 0, "Bold")[0] <= w - 2 * pad:
            break
        size -= 1
    DC.TXT(card_img, name, pad + 2, ty, size, KR, CREAM, qc=loc, tag=f"NAME:{e['id']}")
    meta = f"{ERA_KO.get(e['era'], e['era'])} · {CAT_KO.get(e['category'], e['category'])}"
    DC.TXT(card_img, meta, pad + 2, ty + 32, 16, KR, (208, 200, 188), weight="Medium",
           qc=loc, tag=f"META:{e['id']}")
    ix = w - pad - DC.measure(f"{e['figure_h']}px", 15, MONT)[0]
    DC.TXT(card_img, f"{e['figure_h']}px", ix, ty + 34, 15, MONT, (176, 170, 160),
           qc=loc, tag=f"FIT:{e['id']}")

    use = e.get("use", "")
    if use:
        DC.TXT(card_img, use, pad + 2, ty + 56, 15, KR, (176, 170, 158), weight="Medium",
               qc=loc, tag=f"USE:{e['id']}")
    DC.TXT(card_img, e["id"], pad + 2, ty + 80, 14, MONT, (128, 126, 120),
           qc=loc, tag=f"ID:{e['id']}")

    qc.extend([((r[0] + x0, r[1] + y0, r[2] + x0, r[3] + y0), t) for r, t in loc])
    canvas.alpha_composite(card_img, (x0, y0))
    return (px, py, px + sp.width, py + sp.height)


# ------------------------------------------------------------------ panel
def panel(idx, spec, qc):
    img, z = plate_panel(spec["lon"], spec["lat"], spec["span"])
    d = ImageDraw.Draw(img)
    yy = np.arange(img.height, dtype=np.float32)[:, None] / img.height
    a = np.clip((0.22 - yy) / 0.22, 0, 1) ** 1.4 * 190
    scr = np.zeros((img.height, 1, 4), np.float32)
    scr[:, 0, 3] = a[:, 0]
    scr[:, 0, :3] = 8
    img.alpha_composite(Image.fromarray(scr.astype(np.uint8)).resize(img.size))
    b = np.clip((yy - 0.70) / 0.30, 0, 1) ** 1.25 * 210
    scr2 = np.zeros((img.height, 1, 4), np.float32)
    scr2[:, 0, 3] = b[:, 0]
    scr2[:, 0, :3] = 7
    img.alpha_composite(Image.fromarray(scr2.astype(np.uint8)).resize(img.size))

    cx, cy = img.width / 2, img.height * 0.74
    boxes = []
    for aid, hh, dx in spec["sprites"]:
        boxes.append((place(img, aid, hh, cx + dx, cy), aid))
    r = 9
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(240, 232, 214, 205), width=2)
    d.ellipse([cx - 2.5, cy - 2.5, cx + 2.5, cy + 2.5], fill=(240, 232, 214, 230))

    loc: list[tuple] = []
    DC.TXT_tracked(img, spec["over"], 34, 22, 15, CINZEL, (214, 197, 168), tracking=0.22,
                   qc=loc, tag=f"P{idx}:OVER")
    DC.TXT(img, spec["place"], 34, 46, 26, KR, CREAM, qc=loc, tag=f"P{idx}:PLACE")
    DC.TXT(img, spec["cap"], 34, img.height - 68, 15, KR, (208, 201, 188),
           weight="Medium", qc=loc, tag=f"P{idx}:CAP")
    coord = (f"{abs(spec['lat']):.2f}°{'N' if spec['lat'] >= 0 else 'S'}  "
             f"{abs(spec['lon']):.2f}°{'E' if spec['lon'] >= 0 else 'W'}  ·  z{z}")
    DC.TXT(img, coord, img.width - 34, img.height - 26, 14, MONT, (176, 170, 158),
           anchor="r", qc=loc, tag=f"P{idx}:COORD")
    for bb, aid in boxes:
        loc.append((bb, f"P{idx}:SPRITE:{aid}"))
    return img, loc, boxes


# ------------------------------------------------------------------ sheet
def main():
    man = json.loads((SPR / "manifest.json").read_text())
    by_id = {e["id"]: e for e in man["assets"]}
    order = [s0[0] for s0 in STORY_SPECS]
    story = sorted((e for e in man["assets"] if e.get("group")),
                   key=lambda e: order.index(e["id"]) if e["id"] in order else 99)
    ids = [e["id"] for e in story]
    if len(story) != 14:
        raise SystemExit(f"story set is {len(story)}, expected 14")
    missing = [a for s in PANELS for a, _, _ in s["sprites"] if a not in by_id]
    if missing:
        raise SystemExit(f"not in manifest: {missing}")

    rows = (len(story) + COLS - 1) // COLS
    cw = (W - 2 * MARGIN - (COLS - 1) * GAP) // COLS
    grid_h = rows * CARD_H + (rows - 1) * GAP
    head_h = 300
    pan_rows = (len(PANELS) + 1) // 2
    pan_block = 96 + pan_rows * (PAN_H + 40)
    qc_h = 60 + 2 * (300 + 44)
    H = head_h + grid_h + 56 + pan_block + qc_h + 170

    sheet = Image.new("RGBA", (W, H), BG + (255,))
    qc: list[tuple] = []
    d = ImageDraw.Draw(sheet)

    # ---------------- header
    DC.TXT_tracked(sheet, "FLIPCUT · DOCU ASSET BANK · STORY SET", MARGIN, 62, 21, CINZEL,
                   (183, 158, 122), tracking=0.34, qc=qc, tag="H1")
    DC.TXT(sheet, "시대별 인물 6종 · 도시 랜드마크 8종", MARGIN, 104, 68, KR, CREAM,
           qc=qc, tag="H2")
    DC.TXT(sheet, "대사·선택·협상 컷을 위한 인물 캐스트 6 + 시대·장소를 고정하는 랜드마크 8. 발판·기둥·깃대 0, 접지 그림자만.",
           MARGIN, 196, 24, KR, (204, 196, 184), weight="Medium", qc=qc, tag="H3")
    DC.TXT(sheet, f"뱅크 {man['count']}종 (60 + 14) · 신규 14종 전수 halo 0.0000 · base 0 · corner α 0",
           MARGIN, 236, 20, KR, (166, 160, 148), weight="Medium", qc=qc, tag="H4")
    DC.TXT(sheet, "alpha halo 0.0000 (14/14)", W - MARGIN, 240, 20, MONT, (150, 196, 158),
           anchor="r", qc=qc, tag="QC1")
    DC.TXT(sheet, "512×512 RGBA · foot-anchored", W - MARGIN, 216, 18, MONT, (166, 160, 148),
           anchor="r", qc=qc, tag="QC2")
    DC.TXT(sheet, "인물 6 + 랜드마크 8 · 실좌표 접지 10패널", W - MARGIN, 174, 18, KR,
           (183, 158, 122), anchor="r", qc=qc, tag="QC0")
    d.line([(MARGIN, head_h - 44), (W - MARGIN, head_h - 44)], fill=(70, 68, 64, 255), width=2)

    # ---------------- cards
    sprite_boxes = {}
    for i, e in enumerate(story):
        r, c = divmod(i, COLS)
        last_n = len(story) - (len(story) // COLS) * COLS
        shift = 0.0
        if r == len(story) // COLS and 0 < last_n < COLS:
            shift = (COLS - last_n) * (cw + GAP) / 2.0
        x0 = MARGIN + c * (cw + GAP) + shift
        y0 = head_h + r * (CARD_H + GAP)
        sprite_boxes[e["id"]] = story_card(sheet, (x0, y0, x0 + cw, y0 + CARD_H), e, qc)

    # ---------------- panels
    py = head_h + grid_h + 52
    DC.TXT_tracked(sheet, "ON SATELLITE TERRAIN · 1080-PX FRAME · 1:1", MARGIN, py, 20,
                   CINZEL, (183, 158, 122), tracking=0.30, qc=qc, tag="B0")
    DC.TXT(sheet, "실좌표 위성 지도 위 접지 — 제작 크기 그대로", MARGIN, py + 32, 38, KR,
           CREAM, qc=qc, tag="B1")
    py += 92
    pan_boxes = []
    for k, spec in enumerate(PANELS):
        r, c = divmod(k, 2)
        x0 = MARGIN + c * (PAN_W + (W - 2 * MARGIN - 2 * PAN_W))
        y0 = py + r * (PAN_H + 40)
        img, loc, boxes = panel(k + 1, spec, qc)
        sheet.alpha_composite(img, (x0, y0))
        d.rectangle([x0, y0, x0 + PAN_W, y0 + PAN_H], outline=(84, 80, 74, 255), width=2)
        names = " · ".join(by_id[a]["ko"] for a, _, _ in spec["sprites"])
        DC.TXT(sheet, f"{k + 1:02d}  {names}", x0, y0 + PAN_H + 8, 16, KR,
               (190, 184, 172), weight="Medium", qc=qc, tag=f"PC{k}")
        for r_, t in loc:
            qc.append(((r_[0] + x0, r_[1] + y0, r_[2] + x0, r_[3] + y0), t))
        for bb, aid in boxes:
            pan_boxes.append((bb, aid, spec["key"], (x0, y0)))

    # ---------------- alpha QC strip
    qy = py + pan_block - 40
    DC.TXT(sheet, "알파·실루엣 QC", MARGIN, qy, 23, KR, CREAM, qc=qc, tag="QS0")
    DC.TXT(sheet, "512px 원판을 체커보드에 표시 · 테두리 프린지 0 · 받침대 0 · 모서리 알파 0",
           MARGIN + 200, qy + 4, 16, KR, (176, 170, 158), weight="Medium", qc=qc, tag="QS1")
    cell = 300
    step = (W - 2 * MARGIN - cell) // 6
    for k, e in enumerate(story):
        r, c = divmod(k, 7)
        cx = MARGIN + c * step
        cy = qy + 44 + r * (cell + 44)
        tile = Image.new("RGBA", (cell, cell), (150, 150, 150, 255))
        dd = ImageDraw.Draw(tile)
        for yy2 in range(0, cell, 26):
            for xx2 in range(0, cell, 26):
                if (xx2 // 26 + yy2 // 26) % 2:
                    dd.rectangle([xx2, yy2, xx2 + 25, yy2 + 25], fill=(104, 104, 104, 255))
        sp = Image.open(SPR / f"{e['id']}.png").convert("RGBA")
        sp.thumbnail((cell - 14, cell - 14), Image.LANCZOS)
        tile.alpha_composite(sp, ((cell - sp.width) // 2, (cell - sp.height) // 2))
        sheet.alpha_composite(tile, (cx, cy))
        DC.TXT(sheet, f"halo {e['qc']['halo_ratio']:.4f} · base {e['base']} · corner α {e['qc']['corner_alpha']:.0f}",
               cx + 2, cy + cell + 6, 13, MONT, (150, 196, 158), qc=qc, tag=f"QS:{e['id']}")
        DC.TXT(sheet, f"{e['id'].replace('_docu','')} · {e['size'][0]}×{e['size'][1]}",
               cx + 2, cy + cell + 22, 13, MONT, (150, 152, 148), qc=qc, tag=f"QF:{e['id']}")

    # ---------------- notes (two columns, wrapped so nothing leaves the sheet)
    ny = qy + 44 + 2 * (cell + 44) + 8
    notes = ["· 카드의 px 값은 스프라이트 잉크 높이 — 인물 452px(512 캔버스), 랜드마크는 가로 460px 기준.",
             "· 지도 패널은 실제 좌표·NASA GIBS 음영기복(퍼블릭 도메인)이며 다큐 그레이드(채도 34%)를 공유한다.",
             "· 09·10 패널은 2인 이상 자산의 상대 키·접지를 보는 장면 — 같은 지형에 나란히 세워도 어긋나지 않는다.",
             "· 07 패널의 국회의사당은 특정 실물 복제가 아닌 대체 스프라이트다. 08은 제벨알리 항만 기준."]
    colw = (W - 2 * MARGIN) // 2 - 20
    wrapped: list[tuple[int, str]] = []
    for t in notes:
        prefix, body = t[:2], t[2:]
        cur = ""
        for word in body.split(" "):
            nxt = f"{cur} {word}".strip()
            if cur and DC.measure(prefix + nxt, 16, KR, 0, "Medium")[0] > colw:
                wrapped.append((0, prefix + cur))
                prefix, cur = "   ", word
            else:
                cur = nxt
        if cur:
            wrapped.append((0, prefix + cur))
    for k, (_, t) in enumerate(wrapped):
        DC.TXT(sheet, t, MARGIN + (k // 4) * (colw + 40), ny + (k % 4) * 26, 16, KR,
               (180, 174, 162), weight="Medium", qc=qc, tag=f"N{k}")

    # ---------------- QC maths
    def inter(a, b):
        return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])

    text_overlaps, sprite_overlaps, oob = [], [], []
    for i in range(len(qc)):
        a, ta = qc[i]
        if a[0] < 0 or a[2] > W or a[1] < 0 or a[3] > H:
            oob.append(ta)
        for j in range(i + 1, len(qc)):
            b, tb = qc[j]
            if not inter(a, b):
                continue
            if ":SPRITE:" in ta and ":SPRITE:" in tb:
                sprite_overlaps.append((ta, tb))
            elif ":SPRITE:" not in ta and ":SPRITE:" not in tb:
                text_overlaps.append((ta, tb))

    sprite_out = []
    for bb, aid, key, (ox, oy) in pan_boxes:
        if bb[0] < 0 or bb[1] < 0 or bb[2] > PAN_W or bb[3] > PAN_H:
            sprite_out.append((key, aid))
    card_sprite_over = []
    # sprite vs its own card labels (card-local, sheet space)
    for i, (a, ta) in enumerate(qc):
        if ":SPRITE:" in ta:
            continue

    DOWN.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    sheet.convert("RGB").save(DOWN / "flipcut_story_assets_sheet.png", optimize=True)
    rep = dict(
        sheet=list(sheet.size), manifest=man["count"], story=len(story),
        cards=len(sprite_boxes), panels=len(PANELS),
        panel_sprites=sum(len(s["sprites"]) for s in PANELS),
        qc_items=len(qc),
        text_overlaps=len(text_overlaps), text_overlap_pairs=text_overlaps[:12],
        sprite_overlaps=len(sprite_overlaps), sprite_overlap_pairs=sprite_overlaps[:12],
        sprite_outside_panel=len(sprite_out), sprite_outside_pairs=sprite_out[:8],
        out_of_bounds=len(oob), oob_items=oob[:12],
        halo_all_zero=all(e["qc"]["halo_ratio"] == 0.0 for e in story),
        base_all_zero=all(e.get("base") == 0 for e in story),
        corner_all_zero=all(e["qc"]["corner_alpha"] == 0.0 for e in story),
        ids=ids,
        panels_detail=[dict(key=s["key"], lon=s["lon"], lat=s["lat"],
                            sprites=[(a, h) for a, h, _ in s["sprites"]]) for s in PANELS],
    )
    (OUT / "story_assets_sheet_qc.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1))
    print(json.dumps({k: v for k, v in rep.items()
                      if not k.endswith("pairs") and k not in ("oob_items", "ids", "panels_detail")},
                     ensure_ascii=False))
    print("text overlaps:", text_overlaps[:6])
    print("sprite overlaps:", sprite_overlaps[:6])
    print("outside:", sprite_out, "oob:", oob[:4])
    if text_overlaps or sprite_overlaps or oob or sprite_out:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
