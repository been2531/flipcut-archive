#!/usr/bin/env python3
"""FlipCut · docu FX v4 — delivery sheets + Coggnize time-axis comparison.

    python3 docu_fx2_sheet.py            # 3종 전부
    python3 docu_fx2_sheet.py fx         # FX 시트만
    python3 docu_fx2_sheet.py props
    python3 docu_fx2_sheet.py compare

Output (downloads/):
  assets_docu_v4_fx_sheet.png             FX 11종 전 프레임 · 지도 위 1:1 · 뱅크 QC
  assets_docu_v4_props_sheet.png          프롭 전체 + 신규 6종 (배지·조준 링·90° 함정·방공)
  assets_docu_coggnize_compare_sheet.png  Coggnize 실제 시간축(0.15 s) ↔ v4 동일 시간축

All FX cells are composited on the same terrain plate the bank uses
(`data/bible_mid_z8.jpg`), so a sprite judged here is judged on the surface it
will actually sit on.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

SPR = HERE / "assets_docu"
# 경로는 환경변수로 덮어쓸 수 있다 (기본값은 이 워크스페이스 규약).
ROOT = Path(os.environ.get("FLIPCUT_ROOT") or HERE.parent.parent)
DOWN = Path(os.environ.get("FLIPCUT_DOWNLOADS", ROOT / "downloads"))
FONTDIR = Path(os.environ.get("FLIPCUT_FONTDIR", ROOT / ".local" / "share" / "fonts"))

KR = str(FONTDIR / "NotoSansKR.ttf")
KRB = str(FONTDIR / "NotoSansKR-Bold.ttf")
KRS = str(FONTDIR / "NotoSansKR-SemiBold.ttf")
CREAM = (247, 242, 231)
MUTED = (162, 160, 154)
DIM = (120, 118, 112)
ACCENT = (222, 132, 96)
BG = (18, 19, 21)

MAN = {a["id"]: a for a in json.loads((SPR / "manifest.json").read_text())["assets"]}
_PLATE = None
_PLATE_G = None


def font(sz, p=KR):
    """한글 폰트가 없는 환경(저장소만 clone 한 경우)에서는 기본 폰트로 떨어진다."""
    try:
        return ImageFont.truetype(p, max(8, int(sz)))
    except Exception:
        return ImageFont.load_default()


def plate(w, h, blur=0.8) -> Image.Image:
    """같은 지형 플레이트를 잘라 카드 배경으로 쓴다."""
    global _PLATE, _PLATE_G
    if _PLATE is None:
        _PLATE = Image.open(HERE / "data" / "bible_mid_z8.jpg").convert("RGB")
        a = np.asarray(_PLATE).astype(np.float32)
        lum = (0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2])[..., None]
        a = lum + (a - lum) * 0.85
        _PLATE_G = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    tiles = []
    base_x, base_y = 1290, 3390
    for y in range(0, h, 200):
        for x in range(0, w, 200):
            tiles.append(_PLATE_G.crop((base_x + x, base_y + y, base_x + x + 200, base_y + y + 200)))
    out = Image.new("RGB", (w, h), (30, 32, 34))
    k = 0
    for y in range(0, h, 200):
        for x in range(0, w, 200):
            out.paste(tiles[k % len(tiles)], (x, y))
            k += 1
    return out.convert("RGBA")


def dash(d, x0, x1, y, col, w=2, step=16, gap=10):
    x = x0
    while x < x1:
        d.line([x, y, min(x + step, x1), y], fill=col, width=w)
        x += step + gap


def load(aid: str) -> Image.Image:
    e = MAN[aid]
    return Image.open(HERE / e["file"]).convert("RGBA")


def frames(aid: str) -> list[Image.Image]:
    e = MAN[aid]
    return [Image.open(HERE / f).convert("RGBA") for f in (e.get("frames") or [e["file"]])]


def red_plate(size: int) -> Image.Image:
    """Coggnize 의 영토 채움처럼 붉게 물들인 판 — 같은 지도에서 색을 비교한다."""
    base = plate(size, size).convert("RGB")
    a = np.asarray(base).astype(np.float32)
    lum = (0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2])[..., None]
    tint = np.array([176, 34, 28], np.float32)[None, None, :]
    mix = np.clip(lum / 150.0, 0, 1.2)
    out = tint * (0.45 + 0.65 * mix) + a * 0.25
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB").convert("RGBA")


# ------------------------------------------------------------------ FX sheet
FX_ORDER = [
    ("fx_explosion_small_docu", "포격 피격 — 작은 타격"),
    ("fx_explosion_medium_docu", "공습·차량 폭발 — 1:1 기준"),
    ("fx_explosion_large_docu", "도시 폭격 — 넓은 화구 + 긴 냉각"),
    ("fx_explosion_cinematic_docu", "고대비 시네마틱 변형 (대안)"),
    ("fx_fireball_docu", "근접 화구"),
    ("fx_debris_spark_docu", "잔해·스파크 (대안)"),
    ("fx_flash_core_docu", "점화 섬광"),
    ("fx_shock_ring_docu", "압력 링 — 먼지 띠"),
    ("fx_smoke_oil_docu", "검은 유류 연기"),
    ("fx_smoke_dust_docu", "회색 먼지 구름"),
    ("fx_mushroom_small_docu", "핵 버섯구름 — 3/4 원근"),
]

CHANGED = {
    "fx_explosion_small_docu": "꽃잎 화구 + 근흑 크러스트 + 솜뭉치 링 · 연기 없음",
    "fx_explosion_medium_docu": "실측 0.80 s 팽창 · 2.00 s 냉각 유지 · 컷 (페이드 없음)",
    "fx_explosion_large_docu": "가장 넓은 솜 반경 + 2.17 s 냉각",
    "fx_explosion_cinematic_docu": "대안 변형 — 그을음·발광 강화 (교체 아님)",
    "fx_fireball_docu": "근접용 — 화구 1.14배, 냉각 강조",
    "fx_debris_spark_docu": "대안 변형 — 섬광 + 방사 스파크 + 파편",
    "fx_flash_core_docu": "점화 섬광 (실측상 Coggnize 는 섬광 0프레임 — 선택 도구)",
    "fx_shock_ring_docu": "폭 있는 먼지 띠 (실측상 Coggnize 엔 없음 — 선택 도구)",
}


def fx_sheet():
    W = 2680
    M = 56
    head = 214
    cell = 112
    rowgap = 74
    rows = [(aid, note, frames(aid), MAN[aid], MAN[aid]["frame_count"]) for aid, note in FX_ORDER]
    per = (W - M - 700) // (cell + 6)
    H = head + sum(cell * (1 + (n - 1) // per) + rowgap + 40 for _, _, _, _, n in rows) + 90
    sheet = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(sheet)
    d.text((M, 34), "FlipCut 다큐 에셋 v5 — 폭발·연기 FX 11종 (실사 마스터 합성)", font=font(46, KRB), fill=CREAM)
    d.text((M, 96), "전 프레임 1:1 · 512×512 RGBA · pivot[256,256] · halo 0 · 지형 플레이트 위 합성",
           font=font(22), fill=MUTED)
    d.text((M, 128), "실측: Coggnize 0:58~1:04 폭발을 30fps 프레임 스텝 → 점화 섬광 0프레임 · "
                     "0.80 s 에 최대 반경 · 2.2 s 까지 냉각 유지 · 연기 없음 · 알파 페이드 없음(컷)",
           font=font(19), fill=DIM)
    d.line([M, head - 24, W - M, head - 24], fill=(58, 60, 64), width=2)

    y = head
    for aid, note, frs, e, n in rows:
        qc = e["qc"]
        d.text((M, y), aid, font=font(24, KRS), fill=CREAM)
        d.text((M + 400, y + 4), e["ko"], font=font(20), fill=MUTED)
        d.text((M, y + 30), f"{n}f · {e['fps']}fps · {e['duration_ms']}ms · "
                            f"halo {qc['halo_max']:.4f} · cover peak {qc['cover_peak']:.2f} · {e.get('view')}",
               font=font(18), fill=DIM)
        d.text((M, y + 54), CHANGED.get(aid, note), font=font(18), fill=ACCENT)
        if e.get("timeline"):
            tl = e["timeline"]
            d.text((M, y + 78), f"peak {tl.get('peak_s')}s · hold {tl.get('hold_from_s')}s · "
                                f"fade {tl.get('fade_s')} · smoke {tl.get('smoke_s')}",
                   font=font(16), fill=DIM)
        x, yy = M + 700, y
        for k, f in enumerate(frs):
            ci = plate(cell, cell)
            ci.alpha_composite(f.resize((cell, cell), Image.LANCZOS), (0, 0))
            ImageDraw.Draw(ci).rectangle([0, 0, cell - 1, cell - 1], outline=(70, 72, 74), width=1)
            sheet.paste(ci.convert("RGB"), (x, yy))
            x += cell + 6
            if (k + 1) % per == 0:
                x, yy = M + 700, yy + cell
        y += cell * (1 + (n - 1) // per) + rowgap
    out = DOWN / "assets_docu_v4_fx_sheet.png"
    sheet.save(out)
    print("fx sheet:", out, sheet.size)


# --------------------------------------------------------------- props sheet
PROP_GROUPS = [
    ("신규 6종 — 현대 지정학·홍해 필수", [
        "badge_warning_ring_docu", "marker_target_ring_docu",
        "unit_oil_tanker_topdown_docu", "unit_container_ship_topdown_docu",
        "unit_sam_battery_topdown_docu", "unit_radar_site_topdown_docu"],
     "금지·경고 배지 / 조준 링은 벡터 드로잉(pivot center), 90° 함정·방공은 AI 소재 + 다큐 톤"),
    ("90° 지도 압정 · 점 마커", ["marker_pin_red_docu", "marker_pin_white_docu", "marker_dot_docu"],
     "위에서 본 원판 머리 + 가운데 바늘 끝 (v2 물방울 → 90° 원판)"),
    ("90° 항공기 (기수 +X)", ["unit_fighter_jet_docu", "unit_tu95_bomber_docu",
                              "unit_flying_missile_single_docu", "unit_fpv_drone_single_docu"],
     "대비 +10% · 상단광 · 테두리 앰비언트 오클루전"),
    ("90° 랜드마크 매스", ["landmark_bab_el_mandeb_port_docu", "landmark_pentagon_building_docu",
                            "landmark_kijongdong_village_docu"],
     "톤 대비 · 접지 음영 (사진 소재 톤 정리)"),
    ("크기 비교 컷아웃 (90° 평면)", ["cutout_burj_khalifa_topdown_docu", "cutout_eiffel_tower_topdown_docu",
                                     "cutout_statue_liberty_topdown_docu", "cutout_football_pitch_topdown_docu"],
     "마젠타 잔여 정리 · 윤곽 대비"),
    ("메달리온 초상 판", ["medallion_plate_red_docu", "medallion_plate_blue_docu"],
     "두꺼운 짙은 테 + 크림 명판 바 (Coggnize 판 톤)"),
]


def props_sheet():
    W = 2480
    M = 56
    cell = 250
    sheet_h = 200 + sum(150 + cell + 94 for _ in PROP_GROUPS) + 100
    sheet = Image.new("RGB", (W, sheet_h), BG)
    d = ImageDraw.Draw(sheet)
    d.text((M, 34), "FlipCut 다큐 에셋 v4 — 프롭 검수 시트 (124종)", font=font(46, KRB), fill=CREAM)
    d.text((M, 96), "512×512 RGBA · foot 488 · centre 256 · base 0 (바닥 그림자 없음) · 1:1 지형 위",
           font=font(22), fill=MUTED)
    d.line([M, 170, W - M, 170], fill=(58, 60, 64), width=2)
    y = 200
    for title, ids, note in PROP_GROUPS:
        d.text((M, y), title, font=font(28, KRB), fill=CREAM)
        d.text((M + 500, y + 6), note, font=font(19), fill=ACCENT)
        y += 44
        x = M
        for aid in ids:
            if aid not in MAN:
                continue
            im = load(aid)
            c = plate(cell, cell)
            scaled = im.resize((cell, cell), Image.LANCZOS)
            c.alpha_composite(scaled, (0, 0))
            dd = ImageDraw.Draw(c)
            ax = int(256 * cell / 512)
            if MAN[aid].get("pivot_mode") == "center":
                # 중심 피벗(배지·조준 링)은 발밑 선이 아니라 십자선으로 표시한다
                dash(dd, 0, cell, ax, (232, 138, 100), w=2)
                dash(dd, ax, ax, cell, (232, 138, 100), w=2)
                dd.line([ax, 0, ax, cell], fill=(232, 138, 100), width=2)
            else:
                fy = int(488 * cell / 512)
                dash(dd, 0, cell, fy, (232, 138, 100), w=2)
                dd.line([ax, fy - 14, ax, fy + 8], fill=(232, 138, 100), width=2)
            dd.rectangle([0, 0, cell - 1, cell - 1], outline=(70, 72, 74), width=1)
            sheet.paste(c.convert("RGB"), (x, y))
            d.text((x, y + cell + 4), aid if len(aid) <= 28 else aid[:27] + "…",
                   font=font(16 if len(aid) <= 28 else 14), fill=CREAM)
            d.text((x, y + cell + 24), MAN[aid]["ko"], font=font(15), fill=MUTED)
            q = MAN[aid]["qc"]
            d.text((x, y + cell + 44), f"size {MAN[aid]['size']} · halo {q.get('halo_ratio')} · "
                                       f"{MAN[aid].get('pivot_mode')}", font=font(14), fill=DIM)
            x += cell + 20
        y += cell + 124
    out = DOWN / "assets_docu_v4_props_sheet.png"
    sheet.save(out)
    print("props sheet:", out, sheet.size)


# ------------------------------------------------------------ compare sheet
def ours_cell(aid: str, t: float, cell: int = 240, src: int = 336) -> Image.Image:
    """우리 세트를 t 초 시점으로 그려 붉은 판 위 cell 크기로 자른다."""
    e = MAN[aid]
    fps = e["fps"]
    fr = frames(aid)
    idx = min(len(fr) - 1, int(round(t * fps)))
    base = red_plate(512)
    base.alpha_composite(fr[idx], (0, 0))
    half = src // 2
    return base.convert("RGB").crop((256 - half, 256 - half, 256 + half, 256 + half)).resize(
        (cell, cell), Image.LANCZOS)


def compare_sheet():
    W = 2400
    M = 56
    sheet = Image.new("RGB", (W, 4400), BG)
    d = ImageDraw.Draw(sheet)
    d.text((M, 28), "Coggnize 시간축 1:1 대조 — 실제 영상 0.15 s 스트립 ↔ FlipCut v5 동일 시간축",
           font=font(42, KRB), fill=CREAM)
    d.text((M, 86), "레퍼런스: @coggnize 「Japan Surrendered For Something Far More Terrifying Than Nukes!」 "
                    "0:58~1:04 히로시마·나가사키 폭발 · 30 fps · 720×1280 원본에서 직접 프레임 스텝",
           font=font(19), fill=MUTED)
    d.line([M, 128, W - M, 128], fill=(58, 60, 64), width=2)

    # ---------- ① Coggnize 실제 시간축
    y = 150
    d.text((M, y), "① Coggnize 실제 — 0.15 s 간격 14컷 (폭발 시작 = 60.45 s)", font=font(27, KRB), fill=CREAM)
    y += 40
    strip = Image.open(HERE / "tmp" / "cog_ref_strip_015.png").convert("RGB")
    sw = W - 2 * M
    strip_s = strip.resize((sw, int(strip.height * sw / strip.width)), Image.LANCZOS)
    sheet.paste(strip_s, (M, y))
    d.rectangle([M, y, M + sw, y + strip_s.height], outline=(92, 94, 98), width=2)
    y += strip_s.height + 10
    d.text((M, y), "실측: +0.00 s 반경 0.31 → +0.18 s 0.54 → +0.38 s 0.79 → +0.80 s 1.00 "
                   "(섬광 0프레임, 연기 없음, +2.05 s 컷 — 알파 페이드 없음)", font=font(18), fill=DIM)
    y += 40

    # ---------- ② 우리 v4 동일 시간축
    d.text((M, y), "② FlipCut v5 medium — 같은 0.15 s 간격 (프레임 = round(t·12 fps))", font=font(27, KRB), fill=CREAM)
    y += 40
    cell = sw // 7 - 4
    for k in range(14):
        t = round(0.15 * k, 2)
        c = ours_cell("fx_explosion_medium_docu", t, cell)
        x = M + (k % 7) * (cell + 4)
        yy = y + (k // 7) * (cell + 30)
        sheet.paste(c, (x, yy))
        d.rectangle([x, yy, x + cell, yy + cell], outline=(80, 82, 86), width=1)
        d.text((x + 4, yy + cell + 3), f"t={t:.2f}s", font=font(15), fill=(140, 255, 170))
    y += 2 * (cell + 30) + 6
    d.text((M, y), "우리 스프라이트는 512 px 캔버스에 폭 336 px(렌더러가 화면 크기에 맞춰 축소) — "
                   "원본은 720 px 프레임 위 110 px 폭이라 위 스트립은 확대해 붙였다.",
           font=font(17), fill=DIM)
    y += 40

    # ---------- ③ 구조 대조
    d.line([M, y, W - M, y], fill=(52, 54, 58), width=1)
    y += 22
    d.text((M, y), "③ 구조 — Coggnize 프레임 ↔ v5 (같은 배율)", font=font(27, KRB), fill=CREAM)
    y += 44
    ref = Image.open(HERE / "tmp" / "cog_ref_strip_015.png").convert("RGB")
    picks = [(5, "61.05 s 화구 최대"), (7, "61.35 s 크러스트 생성"), (9, "61.65 s 냉각"),
             (11, "62.25 s 컷 직전")]
    ours_pick = [(0.55, "v4 t=0.55 s"), (0.75, "v4 t=0.75 s"), (1.05, "v4 t=1.05 s"),
                 (1.60, "v4 t=1.60 s")]
    for j, (idx, cap) in enumerate(picks):
        r, c = divmod(idx, 6)
        crop = ref.crop((c * 240 + 60, r * 240 + 60, c * 240 + 180, r * 240 + 180)).resize(
            (300, 300), Image.LANCZOS)
        x = M + j * 320
        sheet.paste(crop, (x, y))
        d.rectangle([x, y, x + 300, y + 300], outline=(92, 94, 98), width=2)
        d.text((x, y + 304), f"COGGNIZE · {cap}", font=font(16), fill=MUTED)
        sheet.paste(ours_cell("fx_explosion_medium_docu", ours_pick[j][0], 300, 336), (x, y + 330))
        d.rectangle([x, y + 330, x + 300, y + 630], outline=(92, 94, 98), width=2)
        d.text((x, y + 634), f"FLIPCUT · {ours_pick[j][1]}", font=font(16), fill=ACCENT)
    y += 680

    # ---------- ③-b 제공 레퍼런스 컷 t60 / t61
    d.text((M, y), "③-b 제공 레퍼런스 컷 — coggnize_ref_blast_t60 / t61 ↔ v5 동일 시점", font=font(24, KRB), fill=CREAM)
    y += 36
    for j, (fn, cap, pt, pcap) in enumerate((
            ("coggnize_ref_blast_t60.png", "t60 (팝+0.4 s, 최대 반경)", 0.45, "v4 t=0.45 s"),
            ("coggnize_ref_blast_t61.png", "t61 (팝+1.3 s, 냉각)", 1.35, "v4 t=1.35 s"))):
        rp = DOWN / fn
        if rp.exists():
            im = Image.open(rp).convert("RGB")
            im = im.crop((96, 292, 400, 596)).resize((300, 300), Image.LANCZOS)
            x = M + j * 640
            sheet.paste(im, (x, y))
            d.rectangle([x, y, x + 300, y + 300], outline=(92, 94, 98), width=2)
            d.text((x, y + 304), f"COGGNIZE · {cap}", font=font(16), fill=MUTED)
            sheet.paste(ours_cell("fx_explosion_medium_docu", pt, 300, 336), (x, y + 330))
            d.rectangle([x, y + 330, x + 300, y + 630], outline=(92, 94, 98), width=2)
            d.text((x, y + 634), f"FLIPCUT · {pcap}", font=font(16), fill=ACCENT)
    y += 690

    # ---------- ④ 남은 갭
    d.line([M, y, W - M, y], fill=(52, 54, 58), width=1)
    y += 22
    d.text((M, y), "④ v5 가 맞춘 것 / 남은 갭", font=font(27, KRB), fill=CREAM)
    y += 44
    notes = [
        ("시간축", "점화 섬광 0프레임 · 0.80 s 팽창(실측 8점 보간) · 2.0~2.2 s 냉각 유지 · "
                   "알파 페이드 없이 컷 — docu_fx2.expand_curve / cool_curve 에 실측값 그대로."),
        ("색", "화구 중심 (253,188,123) → 냉각 (212,106,30). 실측 중심값 (253,196,131)→(223,119,33) 와 "
                "중심·중간 밴드에서 6 이내."),
        ("구조", "화구 0.42 R · 얇은 근흑 크러스트 0.95~1.05 rc · 솜 링 0.40~0.90 R — 16× 확대 실측 비율."),
        ("v5 전환", "수학 도장/가닥을 버리고 90° 탑다운 **실사 마스터 텍스처**(`assets_docu/fx/masters/`)를 "
                    "베이스로 바꿨다. 마스터는 음영 필드로만 쓰고, 색은 Coggnize 실측 화구 분위 색표"
                    "(`FIRE_QS`/`FIRE_COLS`)로 다시 입힌다 — 화구 색 분포가 원본과 같아진다."),
        ("연기 고리", "쿠뮬러스 덩어리(master_smoke) × 방사 섬유(master_fur)를 1.0~2.1 Rf 로 재배치하고, "
                     "바깥으로 갈수록 섬유 틈으로 끊기게 했다. 민들레 털(균일한 방사 실오라기)은 사라졌다."),
        ("화구 테두리", "실루엣 바깥 2~5 px 에 들쭉날쭉한 近黑 크러스트 테를 따로 그린다 — 흰 연기와 화구가 "
                        "칼로 자른 듯 맞닿던 경계가 '눌러앉은 탄 자국'이 된다."),
        ("남은 갭", "원본은 720p 영상 압축이라 고리가 더 뭉개지고, 화구 덩이는 원본 쪽이 조금 더 크고 평평하다. "
                    "우리는 섬유 결이 살아 있어 확대하면 더 선명하고, 화구 중심 판이 조금 작다. "
                    "실루엣·색 분포·시간축·구조는 맞췄고 남은 차이는 질감/해상도 차이다."),
        ("연기", "원본에는 폭발 뒤 연기가 전혀 없다 → v5 폭발 세트도 smoke_dens=0 기본. "
                 "연기가 필요한 컷은 fx_smoke_oil / fx_smoke_dust 를 따로 얹는다."),
    ]
    for head, body in notes:
        d.text((M, y), head, font=font(19, KRS), fill=ACCENT)
        d.text((M + 180, y), body, font=font(18), fill=(206, 202, 194))
        y += 34

    out = DOWN / "assets_docu_coggnize_compare_sheet.png"
    sheet.crop((0, 0, W, min(sheet.height, y + 30))).save(out)
    print("compare sheet:", out, f"h={min(sheet.height, y + 30)}")


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    if what in ("all", "fx"):
        fx_sheet()
    if what in ("all", "props"):
        props_sheet()
    if what in ("all", "compare"):
        compare_sheet()
