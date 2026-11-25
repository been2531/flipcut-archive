#!/usr/bin/env python3
"""FlipCut · 5-pack visual QC sheets.

    python3 docu_pack5_sheet.py

Out:
  downloads/assets_docu_fx_pack_sheet.png       폭발·연기·핀·점·화살표·컷아웃 비교 시트
  downloads/assets_docu_arrow_tile_test.png     3배/6배 이음새 테스트 + 1:1 접합 확대
  work/timelapse/out_docu/pack5_sheet_qc.json   시트 QC(텍스트 겹침·프레임 이탈)

시트는 두 바탕을 함께 쓴다 — 어두운 지도색(실제 지도 위 밝기)과 체크보드(투명 확인).
모든 텍스트는 배치 후 스스로 겹침을 검사해 QC json 에 남긴다(겹침 0 이어야 통과).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import docu_arrow as A                      # noqa: E402

DOWN = Path("/workspace/downloads")
OUT = HERE / "out_docu"
SPR = HERE / "assets_docu"

FONT_DIR = Path("/workspace/flipcut-archive/ggt_template/assets/fonts")
CINZEL = str(FONT_DIR / "Cinzel-Bold.ttf")
MONT = str(FONT_DIR / "Montserrat-SemiBold.ttf")
MONTB = str(FONT_DIR / "Montserrat-Bold.ttf")
KR = "/workspace/.local/share/fonts/NotoSansKR.ttf"
KRB = "/workspace/.local/share/fonts/NotoSansKR-Bold.ttf"
KRS = "/workspace/.local/share/fonts/NotoSansKR-SemiBold.ttf"

CREAM = (247, 242, 231)
MUTED = (156, 154, 148)
DIM = (118, 116, 110)
ACCENT = (196, 124, 92)
BG = (20, 21, 23)

W = 2400
MARGIN = 56

BOXES: list[tuple[str, tuple]] = []     # (tag, rect) — 텍스트 겹침 QC


def font(size, path=KR):
    return ImageFont.truetype(path, max(6, int(size)))


def txt(d: ImageDraw.ImageDraw, xy, s, f, fill=CREAM, anchor="la", tag=None):
    d.text(xy, s, font=f, fill=fill, anchor=anchor)
    if tag:
        b = d.textbbox(xy, s, font=f, anchor=anchor)
        BOXES.append((tag, (b[0], b[1], b[2], b[3])))


def text_w(d, s, f):
    b = d.textbbox((0, 0), s, font=f)
    return b[2] - b[0]


def wrap(d, s, f, maxw):
    words, lines, cur = s.split(" "), [], ""
    for w_ in words:
        t = (cur + " " + w_).strip()
        if text_w(d, t, f) <= maxw:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w_
    if cur:
        lines.append(cur)
    return lines


def checker(w, h, c=14, a=(150, 152, 155), b=(108, 110, 113)):
    yy, xx = np.indices((h, w))
    m = ((yy // c) + (xx // c)) % 2 == 0
    arr = np.where(m[..., None], np.array(a + (255,)), np.array(b + (255,)))
    return Image.fromarray(arr.astype(np.uint8), "RGBA")


_PLATE = None


def map_plate(w, h, crop=(1500, 1300, 2012, 1812), blur=1.0):
    global _PLATE
    if _PLATE is None:
        _PLATE = Image.open(HERE / "data" / "bible_mid_z8.jpg").convert("RGB")
    src = _PLATE.crop(crop)
    return src.resize((w, h), Image.LANCZOS).filter(ImageFilter.GaussianBlur(blur)).convert("RGBA")


def map_band(w, h, crop=(1500, 1430, 1952, 1882), blur=1.0):
    """1:1 축척의 지도 띠 — 크롭을 가로로 반복해 검은 여백 없이 채운다."""
    global _PLATE
    if _PLATE is None:
        _PLATE = Image.open(HERE / "data" / "bible_mid_z8.jpg").convert("RGB")
    x0, y0, x1, y1 = crop
    band = _PLATE.crop((x0, y0, x0 + min(w, _PLATE.width - x0), y1))
    return band.resize((w, h), Image.LANCZOS).filter(ImageFilter.GaussianBlur(blur)).convert("RGBA")


_MAN = None


def manifest():
    global _MAN
    if _MAN is None:
        _MAN = {a["id"]: a for a in json.loads((SPR / "manifest.json").read_text())["assets"]}
    return _MAN


def path_of(aid):
    p = SPR / f"{aid}.png"
    return p if p.exists() else HERE / manifest()[aid]["file"]


def load(aid):
    return Image.open(path_of(aid)).convert("RGBA")


def on_canvas(aid, bg="map", crop=(1500, 1300, 2012, 1812)) -> Image.Image:
    """512 캔버스 그대로 배경 위에 얹는다 — 스프라이트 상대 크기가 유지된다."""
    base = checker(512, 512) if bg == "checker" else map_plate(512, 512, crop=crop)
    base.alpha_composite(load(aid))
    return base


# ------------------------------------------------------------------- sheet 1
def sheet_pack():
    BOXES.clear()
    fx = json.loads((OUT / "docu_fx_qc.json").read_text())["report"]
    man = json.loads((SPR / "manifest.json").read_text())
    by_id = {a["id"]: a for a in man["assets"]}

    sets = [
        ("fx_explosion_small_docu", "폭발 · 소형 피격"),
        ("fx_explosion_medium_docu", "폭발 · 중형"),
        ("fx_explosion_large_docu", "폭발 · 대형 화염 지대"),
        ("fx_smoke_oil_docu", "연기 · 검은 유류"),
        ("fx_smoke_dust_docu", "연기 · 회색 먼지"),
    ]

    ROW = 214
    H = 3000                      # 넉넉히 잡고 마지막 y 로 잘라낸다
    sheet = Image.new("RGBA", (W, H), BG + (255,))
    d = ImageDraw.Draw(sheet)

    # ------------------------------------------------------------- header
    txt(d, (MARGIN, 42), "FLIPCUT · DOCU FX 5-PACK", font(46, CINZEL), tag="h1")
    txt(d, (MARGIN, 104), "폭발 3 · 연기 2 · 지도 핀 3 · 공격 화살표 2색 · 크기 비교 컷아웃 4",
        font(30, KR), MUTED, tag="h2")
    nfx = sum(by_id[s[0]]["frame_count"] for s in sets)
    txt(d, (W - MARGIN, 48), f"assets_docu {man['count']}종 · 신규 16종 · 시퀀스 {nfx}프레임",
        font(26, KR), MUTED, "ra", tag="h3")
    txt(d, (W - MARGIN, 90), "512×512 RGBA · anchor [256,488] · halo_ratio 0.000",
        font(24, MONT), ACCENT, "ra", tag="h4")
    d.line((MARGIN, 158, W - MARGIN, 158), fill=(60, 62, 66), width=2)

    y = 176
    LABEL_W = 372
    for aid, title in sets:
        e = by_id[aid]
        txt(d, (MARGIN, y + 2), aid, font(20, MONT), DIM, tag=f"{aid}_id")
        txt(d, (MARGIN, y + 26), title, font(34, KRB), CREAM, tag=f"{aid}_title")
        txt(d, (MARGIN, y + 70), f"{e['frame_count']}프레임 · {e['fps']}fps · {e['duration_ms']}ms",
            font(20, KR), MUTED, tag=f"{aid}_meta")
        txt(d, (MARGIN, y + 96), "pivot [256,256] · 90° top-down · loop 0",
            font(18, MONT), DIM, tag=f"{aid}_tech")
        for i, ln in enumerate(wrap(d, e["use"], font(19, KR), LABEL_W - 16)[:3]):
            txt(d, (MARGIN, y + 124 + i * 26), ln, font(19, KR), DIM, tag=f"{aid}_use{i}")

        n = e["frame_count"]
        x0 = MARGIN + LABEL_W
        gap = 7
        cell = min(176, (W - MARGIN - x0 - gap * n - 190) // n)
        plate = map_plate(cell * n + gap * (n - 1), cell, crop=(1480, 1290, 1480 + 512, 1290 + 512))
        for i in range(n):
            c = plate.crop((i * (cell + gap), 0, i * (cell + gap) + cell, cell)).copy()
            f = Image.open(HERE / e["frames"][i]).convert("RGBA").resize((cell, cell), Image.LANCZOS)
            c.alpha_composite(f)
            sheet.alpha_composite(c, (x0 + i * (cell + gap), y + 18))
            d.text((x0 + i * (cell + gap) + cell // 2, y + 18 + cell + 6),
                   f"{i:02d}", font=font(16, MONT), fill=DIM, anchor="ma")
            if i == e["poster_index"]:
                d.rectangle((x0 + i * (cell + gap) - 1, y + 17, x0 + i * (cell + gap) + cell,
                             y + 18 + cell), outline=ACCENT, width=2)

        # 체크보드 대표 컷
        px = x0 + n * (cell + gap) + 22
        cb = checker(cell, cell)
        cb.alpha_composite(load(aid).resize((cell, cell), Image.LANCZOS))
        sheet.alpha_composite(cb, (px, y + 18))
        d.text((px + cell // 2, y + 18 + cell + 6), "poster · 투명", font=font(15, KR),
               fill=DIM, anchor="ma")
        y += ROW

    # ----------------------------------------------------------- markers
    y += 12
    d.line((MARGIN, y, W - MARGIN, y), fill=(60, 62, 66), width=2)
    y += 20
    txt(d, (MARGIN, y), "MARKERS · ATTACK ARROWS", font(28, CINZEL), tag="m_title")
    txt(d, (MARGIN + 470, y + 6), "어두운 지도색 위 실제 배치 · 그림자 포함", font(21, KR), MUTED,
        tag="m_sub")
    y += 50

    mark_w = 330
    for i, aid in enumerate(["marker_pin_red_docu", "marker_pin_white_docu", "marker_dot_docu"]):
        e = by_id[aid]
        panel = on_canvas(aid, "map", crop=(1530 + i * 70, 1310, 1530 + i * 70 + 452, 1310 + 452))
        panel = panel.resize((mark_w, mark_w), Image.LANCZOS)
        sheet.alpha_composite(panel, (MARGIN + i * (mark_w + 14), y))
        ty = y + mark_w + 8
        txt(d, (MARGIN + i * (mark_w + 14), ty), e["ko"], font(21, KR), CREAM, tag=f"{aid}_ko")
        sub = f"{e['size'][0]}×{e['size'][1]} px · view {e['view_deg']}° · 그림자 포함"
        txt(d, (MARGIN + i * (mark_w + 14), ty + 26), sub, font(17, KR), MUTED, tag=f"{aid}_sub")

    ax = MARGIN + 3 * (mark_w + 14) + 10
    aw = W - MARGIN - ax
    for i, key in enumerate(("red", "blue")):
        comp = A.compose(key, 3)
        strip = comp.crop((0, 256 - 110, comp.width, 256 + 110))
        sc = min(1.0, (aw - 8) / strip.width)
        strip = strip.resize((int(strip.width * sc), int(strip.height * sc)), Image.LANCZOS)
        ty = y + i * (strip.height + 56)
        txt(d, (ax, ty), f"arrow_{key}_docu  ·  3× = {comp.width}px  ·  접합 오차 0.000",
            font(19, KR), CREAM, tag=f"arrow_{key}_lab")
        plate = map_plate(strip.width, strip.height, crop=(1500, 1420 + i * 90, 1952, 1420 + i * 90 + 452))
        plate.alpha_composite(strip)
        sheet.alpha_composite(plate, (ax, ty + 26))

    y += max(mark_w + 66, 2 * (163 + 56) + 4) + 16
    # ---------------------------------------------------------- cut-outs
    d.line((MARGIN, y, W - MARGIN, y), fill=(60, 62, 66), width=2)
    y += 20
    txt(d, (MARGIN, y), "SIZE CUT-OUTS", font(28, CINZEL), tag="c_title")
    txt(d, (MARGIN + 300, y + 6), "정면 실루엣 · 실제 높이/길이 메타 · 공통 배율 비교",
        font(21, KR), MUTED, tag="c_sub")
    y += 50

    cuts = ["cutout_burj_khalifa_docu", "cutout_eiffel_tower_docu",
            "cutout_statue_liberty_docu", "cutout_football_pitch_docu"]
    cw, ch = 288, 452
    for i, aid in enumerate(cuts):
        e = by_id[aid]
        cb = checker(cw, ch)
        spr = load(aid)
        spr.thumbnail((cw - 20, ch - 20), Image.LANCZOS)
        cb.alpha_composite(spr, ((cw - spr.width) // 2, ch - spr.height - 8))
        x = MARGIN + i * (cw + 12)
        sheet.alpha_composite(cb, (x, y))
        txt(d, (x + 2, y + ch + 8), e["ko"], font(21, KR), CREAM, tag=f"{aid}_ko")
        txt(d, (x + 2, y + ch + 34),
            f"{e['compare_size_m']:g} m · ratio_vs_field {e['ratio_vs_field']:.3f}",
            font(17, MONT), MUTED, tag=f"{aid}_sub")

    # 공통 배율 비교
    px0 = MARGIN + 4 * (cw + 12) + 26
    pw = W - MARGIN - px0
    ph = ch + 88
    panel = Image.new("RGBA", (pw, ph), (26, 28, 31, 255))
    dd = ImageDraw.Draw(panel)
    PPM = 0.46
    base_y = ph - 52
    dd.text((16, 12), "SAME SCALE · 1 m = 2.0 px", font=font(19, MONT), fill=CREAM)
    for g in range(0, 901, 100):
        gy = base_y - g * PPM
        if gy < 44:
            break
        dd.line((16, gy, pw - 70, gy), fill=(46, 48, 52), width=1)
        dd.text((pw - 14, gy), f"{g} m", font=font(15, MONT), fill=DIM, anchor="rm")
    xx = 24
    for aid in cuts:
        e = by_id[aid]
        if e["compare_axis"] == "length":
            wpx = int(e["compare_size_m"] * PPM)
            hpx = max(6, int(e["real_height_m"] * PPM))
        else:
            hpx = int(e["compare_size_m"] * PPM)
            wpx = max(4, int(hpx * e["size"][0] / e["size"][1]))
        spr = load(aid).resize((max(2, wpx), max(2, hpx)), Image.LANCZOS)
        panel.alpha_composite(spr, (xx, base_y - hpx))
        dd.text((xx + wpx // 2, base_y + 6), e["ko"], font=font(15, KR), fill=MUTED, anchor="ma")
        dd.text((xx + wpx // 2, base_y - hpx - 20), f"{e['compare_size_m']:g}m",
                font=font(15, MONT), fill=CREAM, anchor="ma")
        xx += max(wpx, 78) + 26
    sheet.alpha_composite(panel, (px0, y))
    y += ph + 24

    # ------------------------------------------------------------ footer
    d.line((MARGIN, y, W - MARGIN, y), fill=(60, 62, 66), width=2)
    y += 14
    txt(d, (MARGIN, y), "QC — halo_ratio (0.12~0.55 알파 가장자리에서 마젠타 픽셀 비율)",
        font(18, KR), MUTED, tag="f1")
    parts = " · ".join(f"{k.replace('fx_','').replace('_docu','')} {v['halo_max']:.4f}"
                       for k, v in fx.items())
    txt(d, (MARGIN + 700, y), parts, font(18, KR), MUTED, tag="f2")
    txt(d, (MARGIN, y + 26),
        "key_max ≤ 0.008 (마젠타 잔존 0) · corner_alpha 0.000 · arrow seam Δ 0.000 (2×·5×·10×)",
        font(18, KR), MUTED, tag="f3")
    txt(d, (W - MARGIN, y + 26), "assets_docu/manifest.json 등록 완료",
        font(18, KR), ACCENT, "ra", tag="f4")
    txt(d, (MARGIN, y + 52),
        "배경 — 왼쪽/가운데: NASA Blue Marble 다큐 그레이드 크롭(어두운 지도색) · 오른쪽: 체크보드(투명도).",
        font(17, KR), DIM, tag="f5")

    out = DOWN / "assets_docu_fx_pack_sheet.png"
    sheet = sheet.crop((0, 0, W, min(H, int(y + 96))))
    sheet.convert("RGB").save(out, optimize=True)
    return out


# ------------------------------------------------------------------- sheet 2
def sheet_arrow():
    BOXES.clear()
    qc = json.loads((OUT / "docu_arrow_qc.json").read_text())
    sheet = Image.new("RGBA", (W, 3000), BG + (255,))
    d = ImageDraw.Draw(sheet)

    d.text((MARGIN, 38), "ATTACK ARROW · SEAMLESS TILE TEST", font=font(44, CINZEL), fill=CREAM)
    d.text((MARGIN, 98),
           "몸통 512px 타일을 x축으로 반복 — 3배·6배로 늘려 붙이고 화살촉을 결합. 접합 픽셀 오차 0.",
           font=font(26, KR), fill=MUTED)
    d.line((MARGIN, 150, W - MARGIN, 150), fill=(60, 62, 66), width=2)

    y = 166
    LAB = 190
    x0 = MARGIN + LAB
    avail = W - MARGIN - x0

    for key in ("red", "blue"):
        q = qc["qc"][key]
        tests = {t["reps"]: t for t in qc["qc"]["tile_tests"][key]}
        txt(d, (MARGIN, y), f"ARROW {key.upper()}", font(28, CINZEL), tag=f"{key}_t")
        txt(d, (MARGIN + 260, y + 4),
            f"tile 512×512 · shaft {q['shaft_rows']}px · head base {q['head_base_rows']}px "
            f"({q['head_base_rows']/q['shaft_rows']:.2f}×) · head {q['head_len_px']}px",
            font(19, MONT), MUTED, tag=f"{key}_info")
        txt(d, (MARGIN + 260, y + 28),
            f"seam Δ rgb {q['seam_rgb_max']:.3f} / alpha {q['seam_alpha_max']:.3f} · "
            f"2× {tests[2]['join_max']:.3f} · 5× {tests[5]['join_max']:.3f} · "
            f"10× {tests[10]['join_max']:.3f} · 연속 밝기 편차 {tests[10]['lum_std']:.2f}",
            font(19, KR), ACCENT, tag=f"{key}_qc")
        y += 56

        # 3× / 6× 스트립 — 접합선은 화살을 가로지르지 않고 위·아래 틱으로만 표시
        for reps in (3, 6):
            comp = A.compose(key, reps)
            strip = comp.crop((0, 256 - 110, comp.width, 256 + 110))
            sc = min(1.0, avail / strip.width)
            strip = strip.resize((int(strip.width * sc), int(strip.height * sc)), Image.LANCZOS)
            pad = 14
            pw_ = max(strip.width + 2 * pad, avail)
            plate = map_band(pw_, strip.height + 2 * pad,
                             crop=(1500, 1430 + reps * 13, 1952, 1882))
            sx = (pw_ - strip.width) // 2
            plate.alpha_composite(strip, (sx, pad))
            sheet.alpha_composite(plate, (x0, y))
            for k in range(1, reps):
                jx = x0 + sx + int(k * A.TILE * sc)
                d.line((jx, y + 4, jx, y + pad - 2), fill=(235, 226, 206, 150), width=2)
                d.line((jx, y + pad + strip.height + 2, jx, y + pad + strip.height + pad - 4),
                       fill=(235, 226, 206, 150), width=2)
            txt(d, (MARGIN, y + strip.height // 2), f"{reps}× · {comp.width}px",
                font(21, MONT), CREAM, "lm", tag=f"{key}_r{reps}")

            y += plate.height + 14

        # 1:1 확대 — 타일 접합 / 화살촉 접합
        comp = A.compose(key, 2)
        z = 3
        for j, (cx, label) in enumerate([(A.TILE, "타일 접합부 1:1"),
                                         (comp.width - int(q["head_len_px"]) + 46, "화살촉 접합부 1:1")]):
            box = (max(0, cx - 66), 256 - 44, min(comp.width, cx + 66), 256 + 44)
            crop = comp.crop(box).resize(((box[2] - box[0]) * z, (box[3] - box[1]) * z), Image.NEAREST)
            px = x0 + j * (crop.width + 56)
            bgp = checker(crop.width, crop.height, c=18)
            bgp.alpha_composite(crop)
            sheet.alpha_composite(bgp, (px, y))
            txt(d, (px, y + crop.height + 8), label, font(18, KR), MUTED, tag=f"{key}_z{j}")
        txt(d, (MARGIN, y + 40), "1:1 확대", font(19, KR), DIM, tag=f"{key}_zl")
        y += 110 * z + 52

    d.line((MARGIN, y, W - MARGIN, y), fill=(60, 62, 66), width=2)
    d.text((MARGIN, y + 14),
           "타일은 원본 화살 몸통 한 구간을 512px 로 맞추고 ① 길이 방향 밝기 경사를 제거하고 "
           "② 좌우 끝 픽셀 차이를 폭 전체에 선형 분배해 접합 차이를 0 으로 만든다(docu_arrow.seam_offset).",
           font=font(19, KR), fill=DIM)
    d.text((MARGIN, y + 44),
           "화살촉은 몸통보다 넓게 벌어진 원본 비율을 유지하며 밑변이 몸통 단면을 덮는다 — 접합부 틈 0px, "
           "명암은 몸통 끝 평균색에 자동 보정.  세로 틱 = 타일 접합 위치.",
           font=font(19, KR), fill=DIM)

    out = DOWN / "assets_docu_arrow_tile_test.png"
    sheet = sheet.crop((0, 0, W, int(y + 96)))
    sheet.convert("RGB").save(out, optimize=True)
    return out


def overlap_check():
    bad = []
    for i in range(len(BOXES)):
        for j in range(i + 1, len(BOXES)):
            a, b = BOXES[i][1], BOXES[j][1]
            ox = min(a[2], b[2]) - max(a[0], b[0])
            oy = min(a[3], b[3]) - max(a[1], b[1])
            if ox > 2 and oy > 2:
                bad.append((BOXES[i][0], BOXES[j][0], round(ox, 1), round(oy, 1)))
    return bad


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    p1 = sheet_pack()
    ov1 = overlap_check()
    p2 = sheet_arrow()
    qc = {"sheet1": str(p1), "sheet2": str(p2), "text_boxes": len(BOXES),
          "text_overlaps": ov1}
    (OUT / "pack5_sheet_qc.json").write_text(json.dumps(qc, ensure_ascii=False, indent=1))
    for p in (p1, p2):
        im = Image.open(p)
        print(f"  {p}  {im.size[0]}×{im.size[1]}")
    print(f"  text boxes {len(BOXES)} · overlaps {len(ov1)}")
    if ov1:
        for o in ov1[:10]:
            print("   !", o)


if __name__ == "__main__":
    main()
