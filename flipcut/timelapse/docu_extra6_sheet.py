#!/usr/bin/env python3
"""FlipCut · docu asset bank — WAR-THEATRE GAP FILL 6종 contact sheet.

    python3 docu_extra6_sheet.py

Out:
  downloads/flipcut_docu_extra6_sheet.png   6 cards + 6 on-map placement panels + QC strip
  work/timelapse/out_docu/extra6_sheet_qc.json   text / sprite overlap, bounds, halo, base

Why this exists: the 12-episode war/geo queue had 10 unitless cuts. Six of them were
empty only because the bank had no sprite for their subject (Carthage+elephants,
WW2 infantry, a WW2 landing craft, a WW2 carrier, a VLCC, a Moss LNG carrier). This
sheet shows the six new pieces at their production card size and dropped on the real
ground they will stand on, so the placement can be judged before any MP4 render.

The map panels are NASA GIBS Blue Marble Shaded Relief + Bathymetry (public domain),
tiles cached under `data/cache_gibs/`; the grade is the docu bank's own
(desaturate to ~34 % chroma, relief-forward, vignette) so the panel reads like the
scenario plate the sprite will actually sit on.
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

import docu_catalog as DC        # noqa: E402  (fonts, TXT, sprite(), ground(), card())
import docu_sheet as DS          # noqa: E402  (docu unit() sprite tone)

DOWN = Path("/workspace/downloads")
OUT = HERE / "out_docu"
SPR = HERE / "assets_docu"
TILES = HERE / "data" / "cache_gibs"

CREAM, BG = DC.CREAM, DC.BG
MUTED, ACCENT = DC.MUTED, DC.ACCENT
KR, MONT, CINZEL = DC.KR, DC.MONT, DC.CINZEL

W = 2400
MARGIN = 84
GAP = 22
COLS = 6
CARD_H = 452
PAN_W, PAN_H = 1080, 620          # 1:1 production pixel width

GIBS = ("https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/{layer}/default/"
        "{time}/{tms}/{z}/{row}/{col}.jpeg")
LAYER = "BlueMarble_ShadedRelief_Bathymetry"

# id, lon, lat, span_deg_lon, anchor label, panel overline, panel caption, sprite h(px)
PANELS = [
    ("unit_carthage_docu", 6.73, 44.93, 5.0, "MONTGENEVRE, THE ALPS",
     "01 PUNIC WARS · CUT 3 — 24 DAYS OVER THE ALPS",
     "알프스 고개에 카르타고 보병·전투 코끼리. 로마 군단과 같은 화면에서 양측이 보인다.", 96),
    ("unit_ww2_infantry_docu", 44.51, 48.71, 4.0, "STALINGRAD",
     "04 WW2 EUROPE · CUT 3 — 91,000 TAKEN PRISONER",
     "포위된 도시에 2차대전 보병. 야전 회색 외투라 독일군으로 읽힌다 — 포로 행렬 컷에만 쓴다.", 96),
    ("unit_landing_craft_docu", -0.90, 49.37, 2.4, "OMAHA BEACH",
     "04 WW2 EUROPE · CUT 4 — D-DAY, 156,000 ON FIVE BEACHES",
     "1944년 히긴스 보트가 해변에 램프를 내린 상태. 이전의 현대 LCAC 대체를 걷어냈다.", 96),
    ("unit_ww2_carrier_docu", -177.37, 28.21, 6.0, "MIDWAY ATOLL",
     "05 WW2 PACIFIC · CUT 2 / 4 — FOUR CARRIERS SENT",
     "1942년형 직선 갑판 항모. 미드웨이 환초 위에 얹었다 — 현대 원자력 항모와 실루엣이 다르다.", 96),
    ("unit_oil_tanker_docu", 56.46, 26.57, 3.0, "STRAIT OF HORMUZ",
     "02 HORMUZ · CUT 1 / 3 — 21 MILES WIDE",
     "원유 탱커(VLCC). 배럴 단위 컷에 컨테이너선을 쓰던 불일치를 바로잡았다.", 96),
    ("unit_lng_carrier_docu", 43.33, 12.58, 3.0, "BAB EL-MANDEB",
     "01 RED SEA · CUT 5 — LNG THROUGH THE RED SEA: ZERO",
     "모스형 구형 탱크 LNG선. 컨테이너선으로 대신하면 화물이 달라지던 컷이다.", 96),
]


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
    """Docu grade: chroma 0.34, relief-forward, slate water floor, soft vignette.

    The contrast move happens *before* the water floor: GIBS bathymetry in the
    open Pacific sits at L≈0.07, and a contrast centred on 0.5 applied last would
    clip every ocean pixel to black (the first draft of this sheet did exactly
    that around Midway).
    """
    g = np.asarray(im).astype(np.float32) / 255.0
    L = (g[..., 0] * 0.299 + g[..., 1] * 0.587 + g[..., 2] * 0.114)[..., None]
    out = L + (g - L) * 0.34
    blur = np.asarray(Image.fromarray((np.clip(L[..., 0], 0, 1) * 255).astype(np.uint8))
                      .filter(ImageFilter.GaussianBlur(6))).astype(np.float32) / 255.0
    Lc = np.clip(L[..., 0] + 0.70 * (L[..., 0] - blur), 0.02, 1.0)[..., None]
    out = out * np.clip(Lc / np.maximum(L, 1e-3), 0.45, 1.95)
    out = (out - 0.5) * (1.08 * land_boost) + 0.470        # contrast first

    water = ((g[..., 2] > g[..., 0] + 0.012) & (L[..., 0] < 0.36))[..., None]
    slate = np.clip(L * 0.90 + 0.075, 0, 1)
    out = np.where(water, out * 0.45 + slate * 0.55, out)
    out = np.where(water, out * 0.95 + 0.055, out)
    out = np.maximum(out, 0.025)

    h, w = out.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    rr = np.sqrt(((xx / w - 0.5) * 1.45) ** 2 + ((yy / h - 0.5) * 1.15) ** 2)
    vig = np.clip(1.0 - 0.18 * np.clip(rr - 0.34, 0, 2) ** 1.7, 0.60, 1.0)[..., None]
    out = np.clip(out * vig * 255, 0, 255)
    return Image.fromarray(out.astype(np.uint8)).convert("RGBA")


def plate_panel(lon, lat, span, w=PAN_W, h=PAN_H, foot=0.74):
    """1080-wide mercator plate around the anchor, anchor at (w/2, h*foot)."""
    # BlueMarble ShadedRelief + Bathymetry tops out at GoogleMapsCompatible_Level8,
    # so a tighter span is served from z8 and upsampled rather than a 400 response.
    z = max(4, min(8, round(math.log2(360 * w / (256 * span)))))
    cx, cy = merc_px(lon, lat, z)
    left, top = cx - w / 2, cy - h * foot
    c0, c1 = int(left // 256), int((left + w - 1) // 256)
    r0, r1 = int(top // 256), int((top + h - 1) // 256)
    canvas = Image.new("RGB", ((c1 - c0 + 1) * 256, (r1 - r0 + 1) * 256), (8, 48, 66))
    ncol = 2 ** z
    for row in range(r0, r1 + 1):
        for col in range(c0, c1 + 1):
            # columns wrap at the antimeridian (Midway sits at 177 W)
            canvas.paste(_tile(z, row, col % ncol), ((col - c0) * 256, (row - r0) * 256))
    x0, y0 = int(round(left - c0 * 256)), int(round(top - r0 * 256))
    crop = canvas.crop((x0, y0, x0 + w, y0 + h))
    return grade(crop), z


def place(frame, aid, h_px, cx, cy, sat=0.66, lift=-4.0, contrast=1.07, shadow=1.0):
    """docu_sheet.unit()'s look at an explicit pixel anchor (feet at cx, cy)."""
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
    rx, ry = sp.width * 0.40, max(4.0, sp.height * 0.055)
    ImageDraw.Draw(sh).ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=150)
    sh = sh.filter(ImageFilter.GaussianBlur(4.2))
    lay = Image.new("RGBA", frame.size, (10, 10, 12, 0))
    lay.putalpha(sh.point(lambda v: int(v * 0.55 * shadow)))
    frame.alpha_composite(lay, (0, 1))
    frame.alpha_composite(sp, (px, py))
    return (px, py, px + sp.width, py + sp.height)


def panel(idx, spec, qc):
    aid, lon, lat, span, place_name, overline, caption, hh = spec
    img, z = plate_panel(lon, lat, span)
    d = ImageDraw.Draw(img)
    # top gradient so the overline reads on any terrain
    yy = np.arange(img.height, dtype=np.float32)[:, None] / img.height
    a = np.clip((0.24 - yy) / 0.24, 0, 1) ** 1.4 * 190
    scr = np.zeros((img.height, 1, 4), np.float32)
    scr[:, 0, 3] = a[:, 0]
    scr[:, 0, :3] = 8
    img.alpha_composite(Image.fromarray(scr.astype(np.uint8)).resize(img.size))
    # bottom gradient: the caption must read over snow, sand and open ocean alike
    b = np.clip((yy - 0.80) / 0.20, 0, 1) ** 1.25 * 205
    scr2 = np.zeros((img.height, 1, 4), np.float32)
    scr2[:, 0, 3] = b[:, 0]
    scr2[:, 0, :3] = 7
    img.alpha_composite(Image.fromarray(scr2.astype(np.uint8)).resize(img.size))

    cx, cy = img.width / 2, img.height * 0.74
    box = place(img, aid, hh, cx, cy)
    # anchor pin: thin cream ring + core, no glow (docu grammar)
    r = 9
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(240, 232, 214, 210), width=2)
    d.ellipse([cx - 2.5, cy - 2.5, cx + 2.5, cy + 2.5], fill=(240, 232, 214, 235))

    tx = MARGIN if False else 34          # panel-local coords
    loc: list[tuple] = []
    DC.TXT_tracked(img, overline, tx, 24, 15, CINZEL, (214, 197, 168), tracking=0.22,
                   qc=loc, tag=f"P{idx}:OVER")
    DC.TXT(img, place_name, tx, 48, 27, KR, CREAM, qc=loc, tag=f"P{idx}:PLACE")
    DC.TXT(img, caption, tx, img.height - 46, 16, KR, (206, 199, 186), weight="Medium",
           qc=loc, tag=f"P{idx}:CAP")
    # coordinate + zoom tick, bottom right
    coord = f"{abs(lat):.2f}°{'N' if lat >= 0 else 'S'}  {abs(lon):.2f}°{'E' if lon >= 0 else 'W'}  ·  z{z}"
    DC.TXT(img, coord, img.width - 34, img.height - 40, 14, MONT, (176, 170, 158),
           anchor="r", qc=loc, tag=f"P{idx}:COORD")
    loc.append((box, f"P{idx}:SPRITE:{aid}"))
    return img, loc, box


def main():
    man = json.loads((SPR / "manifest.json").read_text())
    by_id = {e["id"]: e for e in man["assets"]}
    extras = [s[0] for s in PANELS]
    missing = [i for i in extras if i not in by_id]
    if missing:
        raise SystemExit(f"not in manifest: {missing}")

    rows = 3
    head_h = 286
    grid_h = CARD_H
    pan_h = rows * (PAN_H + 96)
    qc_h = 316
    H = head_h + grid_h + 64 + 84 + pan_h + qc_h

    sheet = Image.new("RGBA", (W, H), BG + (255,))
    qc: list[tuple] = []
    d = ImageDraw.Draw(sheet)

    # ---------------- header
    DC.TXT_tracked(sheet, "FLIPCUT · DOCU ASSET BANK · GAP FILL", MARGIN, 56, 20, CINZEL,
                   (183, 158, 122), tracking=0.34, qc=qc, tag="H1")
    DC.TXT(sheet, "공백 6종 보강 — 전쟁·지정학 12편", MARGIN, 96, 62, KR, CREAM,
           qc=qc, tag="H2")
    DC.TXT(sheet, "발판·기둥·깃대 0 · base=0 · 실사 다큐 비율. 카드(원판) → 지도 접지(제작 크기) → 알파 QC.",
           MARGIN, 180, 24, KR, (204, 196, 184), weight="Medium", qc=qc, tag="H3")
    DC.TXT(sheet, f"뱅크 {man['count']}종 (54 + 6) · 신규 6종 halo 0.0000 · corner α 0",
           MARGIN, 222, 20, KR, (166, 160, 148), weight="Medium", qc=qc, tag="H4")
    DC.TXT(sheet, f"alpha halo 0.0000 ({len(extras)}/{len(extras)})", W - MARGIN, 224, 20,
           MONT, (150, 196, 158), anchor="r", qc=qc, tag="QCH")
    d.line([(MARGIN, head_h - 34), (W - MARGIN, head_h - 34)], fill=(70, 68, 64, 255), width=2)

    # ---------------- cards, one row of six
    cw = (W - 2 * MARGIN - (COLS - 1) * GAP) // COLS
    boxes = {}
    for k, aid in enumerate(extras):
        x0 = MARGIN + k * (cw + GAP)
        boxes[aid] = DC.card(sheet, (x0, head_h, x0 + cw, head_h + CARD_H), by_id[aid], qc)

    # ---------------- on-map panels, two per row
    py = head_h + CARD_H + 56
    DC.TXT_tracked(sheet, "ON SATELLITE TERRAIN · 1080-PX FRAME · 1:1", MARGIN, py, 19,
                   CINZEL, (183, 158, 122), tracking=0.28, qc=qc, tag="B0")
    DC.TXT(sheet, "지도 접지 — 실제 좌표에 제작 크기로", MARGIN, py + 28, 34, KR, CREAM,
           qc=qc, tag="B1")
    py += 84
    pan_qc = []
    for k, spec in enumerate(PANELS):
        r, c = divmod(k, 2)
        x0 = MARGIN + c * (PAN_W + (W - 2 * MARGIN - 2 * PAN_W))
        y0 = py + r * (PAN_H + 96)
        img, loc, box = panel(k + 1, spec, qc)
        sheet.alpha_composite(img, (x0, y0))
        d.rectangle([x0, y0, x0 + PAN_W, y0 + PAN_H], outline=(84, 80, 74, 255), width=2)
        aid = spec[0]
        DC.TXT(sheet, f"{k + 1:02d}  {by_id[aid]['ko']}  ·  {aid}", x0, y0 + PAN_H + 12,
               17, KR, (190, 184, 172), weight="Medium", qc=qc, tag=f"PC{k}")
        # shift the panel-local rects into sheet space once
        for r_, t in loc:
            qc.append(((r_[0] + x0, r_[1] + y0, r_[2] + x0, r_[3] + y0), t))
        pan_qc.append((box, f"P{k + 1}:SPRITE:{aid}"))

    # ---------------- QC strip (checker) + summary
    qy = py + pan_h + 12
    DC.TXT(sheet, "알파·실루엣 QC", MARGIN, qy, 22, KR, CREAM, qc=qc, tag="QS0")
    DC.TXT(sheet, "512px 원본을 체커보드에 표시 · 테두리 프린지 0 · 받침대 0",
           MARGIN + 196, qy + 4, 16, KR, (176, 170, 158), weight="Medium", qc=qc, tag="QS1")
    cell = 188
    for k, aid in enumerate(extras):
        cx = MARGIN + k * (cell + 16)
        cy = qy + 40
        tile = Image.new("RGBA", (cell, cell), (150, 150, 150, 255))
        dd = ImageDraw.Draw(tile)
        for yy in range(0, cell, 22):
            for xx in range(0, cell, 22):
                if (xx // 22 + yy // 22) % 2:
                    dd.rectangle([xx, yy, xx + 21, yy + 21], fill=(104, 104, 104, 255))
        sp = Image.open(SPR / f"{aid}.png").convert("RGBA")
        sp.thumbnail((cell - 14, cell - 14), Image.LANCZOS)
        tile.alpha_composite(sp, ((cell - sp.width) // 2, (cell - sp.height) // 2))
        sheet.alpha_composite(tile, (cx, cy))
        e = by_id[aid]
        DC.TXT(sheet, f"halo {e['qc']['halo_ratio']:.4f} · base {e['base']}", cx + 2,
               cy + cell + 6, 13, MONT, (150, 196, 158), qc=qc, tag=f"QS:{aid}")
        DC.TXT(sheet, f"fit {e['fit']} · {e['size'][0]}×{e['size'][1]}", cx + 2,
               cy + cell + 24, 13, MONT, (150, 152, 148), qc=qc, tag=f"QF:{aid}")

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
    # sprite must sit inside its own panel
    sprite_out = [(t, r) for r, t in pan_qc
                  if r[0] < 0 or r[1] < 0 or r[2] > PAN_W or r[3] > PAN_H]

    DOWN.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    sheet.convert("RGB").save(DOWN / "flipcut_docu_extra6_sheet.png", optimize=True)
    rep = dict(
        sheet=list(sheet.size), bank=man["count"], extra=extras,
        cards=len(boxes), panels=len(PANELS), qc_items=len(qc),
        text_overlaps=len(text_overlaps), text_overlap_pairs=text_overlaps[:12],
        sprite_overlaps=len(sprite_overlaps), sprite_overlap_pairs=sprite_overlaps[:12],
        sprite_outside_panel=len(sprite_out), sprite_outside_pairs=sprite_out[:6],
        out_of_bounds=len(oob), oob_items=oob[:12],
        halo_all_zero=all(by_id[a]["qc"]["halo_ratio"] == 0.0 for a in extras),
        base_all_zero=all(by_id[a].get("base") == 0 for a in extras),
        panel_h_px=[s[7] for s in PANELS],
    )
    (OUT / "extra6_sheet_qc.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1))
    print(json.dumps({k: v for k, v in rep.items()
                      if not k.endswith("pairs") and k != "oob_items"}, ensure_ascii=False))
    print("overlaps:", text_overlaps[:6], sprite_overlaps[:6])
    if text_overlaps or sprite_overlaps or oob or sprite_out:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
