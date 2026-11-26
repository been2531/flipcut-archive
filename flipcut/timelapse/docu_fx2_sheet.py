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
    "fx_explosion_small_docu": "실사 화구 + 흰 깃 고리 · 실측 시간축 축소판 · 연기 없음",
    "fx_explosion_medium_docu": "실측 0.15 s 격자 팽창·냉각 · 2.00 s 유지 · 컷 (페이드 없음)",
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
    d.text((M, 34), "FlipCut 다큐 에셋 v7 — 폭발·연기 FX 11종 (CC0 실사 VFX 판 + 실측 시간축)", font=font(46, KRB), fill=CREAM)
    d.text((M, 96), "전 프레임 1:1 · 512×512 RGBA · pivot[256,256] · halo 0 · 지형 플레이트 위 합성 · 색/투명도 실측 보정",
           font=font(22), fill=MUTED)
    d.text((M, 128), "실측(0.15 s 격자): Coggnize 0:58~1:04 폭발 · 점화 섬광 0프레임 · 1.05 s 에 반경 97.5% · "
                     "1.65 s 최대 · 2.25 s 컷 (연기 없음 · 알파 페이드 없음)",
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
# 실측(0.15 s 격자) — 화구 반경 / 고리 외곽 반경 (240 px 크롭 기준 픽셀, 60.60~62.25)
REF_T = [round(60.30 + 0.15 * k, 2) for k in range(14)]
REF_RF = [21.4, 31.0, 38.3, 41.7, 44.2, 44.9, 46.1, 46.2, 46.3, 46.8, 47.3, 47.1]
REF_RO = [32.2, 51.1, 65.6, 69.1, 71.1, 70.9, 73.2, 72.8, 74.0, 74.8, 73.9, 73.7]


def ours_sprite(aid: str, t: float):
    """t 초 시점의 우리 스프라이트 + 그 시점의 모델 반경 (Rf, Rog)."""
    import docu_fx2 as D
    e = MAN[aid]
    fr = frames(aid)
    idx = min(len(fr) - 1, int(round(t * e["fps"])))
    spec = [x for x in D.SPECS if x["id"] == aid][0]
    R = spec["R"]
    rfn = D._v6_lerp(D.V6_RF, t)
    Rf = R / D.V6_RO_PEAK * rfn * float(spec.get("fire_R", 1.0))
    Rog = Rf * float(D._v6_lerp(D.V6_RO, t))
    return fr[idx], Rf, Rog


def ours_cell(aid: str, t: float, ro_ref: float, cell: int = 240, rf_ref: float = 0.0) -> Image.Image:
    """우리 세트를 '화구 반경'(rf_ref)에 맞춰 같은 240 px 창에 앉힌다 (1:1 크기 대조).

    고리 외곽은 반투명 헤이즈까지 포함돼 측정이 흔들리므로, 두 영상 모두 확실한
    기준점인 **화구 반경**으로 크기를 맞춘다.
    """
    spr, Rf, Rog = ours_sprite(aid, t)
    arr = np.asarray(spr).astype(np.float32)
    yy, xx = np.mgrid[0:arr.shape[0], 0:arr.shape[1]]
    rr = np.hypot(xx - 256, yy - 256)
    rgb = arr[..., :3]
    al = arr[..., 3] / 255.0
    warm = (rgb[..., 0] - rgb[..., 2] > 35) & (rgb[..., 1] > 60) & (al > 0.40)
    r_fire = float(np.percentile(rr[warm], 92)) if warm.sum() > 50 else Rf
    ro_ref = rf_ref if rf_ref > 0 else ro_ref
    r_out = r_fire
    base = red_plate(768)          # 여유 캔버스에 먼저 앉혀 창 밖이 잘리지 않게
    base.alpha_composite(spr, (128, 128))
    k = ro_ref / max(r_out, 1e-6)
    size = max(16, int(round(768 * k)))
    sc = base.convert("RGB").resize((size, size), Image.LANCZOS)
    c = size // 2
    win = max(2, int(round(240)))  # 원본과 같은 240 px 창 (k 로 우리 픽셀 = 원본 픽셀)
    if size < win + 2:             # 창보다 작으면 주변을 같은 판으로 채운다
        pad = red_plate(win + 8).convert("RGB")
        pad.paste(sc, ((pad.width - size) // 2, (pad.height - size) // 2))
        sc, c = pad, pad.width // 2
    crop = sc.crop((c - win // 2, c - win // 2, c + win // 2, c + win // 2))
    return crop.resize((cell, cell), Image.LANCZOS)


def compare_sheet():
    W = 2400
    M = 56
    head = 200
    cell = 300
    gap = 20
    rows = []
    for k in range(2, 14):
        rows.append(k)
    sheet_h = head + 300 + 60 + len(rows) * (cell + 46) + 700
    sheet = Image.new("RGB", (W, sheet_h), BG)
    d = ImageDraw.Draw(sheet)
    d.text((M, 28), "Coggnize 시간축 1:1 대조 — 실제 영상 0.15 s 격자 ↔ FlipCut v7 같은 시점", font=font(40, KRB), fill=CREAM)
    d.text((M, 84), "레퍼런스: @coggnize 「Japan Surrendered For Something Far More Terrifying Than Nukes!」 0:58~1:04 히로시마 폭발 · 30 fps 원본 프레임 스텝",
           font=font(18), fill=MUTED)
    d.text((M, 112), "같은 240 px 창 · **화구 반경**을 원본과 같게 맞춰 붙였다 (크기·색·투명도 동시 대조). 왼쪽 COGGNIZE / 오른쪽 FLIPCUT v7 (CC0 실사 판)",
           font=font(18), fill=ACCENT)
    d.line([M, head - 24, W - M, head - 24], fill=(58, 60, 64), width=2)

    y = head
    strip = Image.open(HERE / "tmp" / "cog_ref_strip_015.png").convert("RGB")
    for k in rows:
        r_, c_ = divmod(k, 6)
        ref = strip.crop((c_ * 240, r_ * 240, c_ * 240 + 240, r_ * 240 + 240)).resize((cell, cell), Image.LANCZOS)
        t = round(60.30 + 0.15 * k - 60.45, 2)     # 팝 후 경과 초
        ours = ours_cell("fx_explosion_medium_docu", max(0.15, t), REF_RO[k - 2], cell,
                         rf_ref=REF_RF[k - 2])
        d.text((M, y + 4), f"{REF_T[k]:.2f}s", font=font(24, KRS), fill=CREAM)
        d.text((M, y + 36), f"팝+{t:.2f}s", font=font(18), fill=MUTED)
        d.text((M, y + 62), f"rf {REF_RF[k-2]:.0f}px · ro {REF_RO[k-2]:.0f}px", font=font(16), fill=DIM)
        x = M + 220
        sheet.paste(ref, (x, y))
        d.rectangle([x, y, x + cell, y + cell], outline=(92, 94, 98), width=2)
        d.text((x, y + cell + 4), "COGGNIZE", font=font(16), fill=MUTED)
        x2 = x + cell + gap
        sheet.paste(ours, (x2, y))
        d.rectangle([x2, y, x2 + cell, y + cell], outline=(92, 94, 98), width=2)
        d.text((x2, y + cell + 4), "FLIPCUT v7", font=font(16), fill=ACCENT)
        y += cell + 46

    # ④ 남은 갭 / v6 에서 한 일
    d.line([M, y, W - M, y], fill=(52, 54, 58), width=1)
    y += 24
    d.text((M, y), "④ v7 이 바꾼 것 / 남은 차이 (정직한 기록)", font=font(27, KRB), fill=CREAM)
    y += 44
    notes = [
        ("원료", "손으로 그린 난류·털·구멍(v4~v6)을 버리고 **CC0 실사 VFX 판**을 원료로 바꿨다 — "
                "Unity Labs Paris(Houdini) 플립북 Explosion02HD(409 px) · Explosion01-nofire(204 px), CC0 1.0. "
                "상업 이용·수정·재배포 허용(출처 assets_docu/fx/cc0/SOURCE.md)."),
        ("구조", "화구 알파·찢긴 테는 판 그대로. 고리는 판을 **방사 줌 블러**로 늘려 고리로 자른 것이라 "
                "구멍·덩이가 코드가 아니라 실제 연기에서 온다. 고리 뒤에는 같은 판의 그을음 몸통을 깔아 "
                "덩이 사이 골이 지도가 아니라 어두운 연기로 보이게 했다."),
        ("수치", "프레임마다 픽셀에서 다시 재서 보정한다 — 화구 반경(V6_RF)·고리 외곽(V6_RO)·고리 밴드 "
                "불투명도(V6_RING)·코어색(V6_CORE)을 5회 감쇠 보정으로 목표에 앉히고, 마지막에 "
                "`V7_GATE` 로 자체 판정한다(11세트 전 프레임 통과)."),
        ("남은 차이", "원본 고리는 우리보다 더 두껍고 방사 결이 더 촘촘하며, 화구 표면의 미세 균열도 더 거칠다. "
                    "우리는 판을 고리로 재구성하는 과정에서 결이 조금 부드러워지고, 회보라 그늘과 흰 덩이의 "
                    "경계가 원본보다 단순하다. 색·불투명도·크기·시간축은 실측으로 맞췄고, 질감 계열은 "
                    "실사 VFX 판이라 'AI 티 나는 매끈함'은 벗었다."),
    ]
    for head_, body in notes:
        d.text((M, y), head_, font=font(19, KRS), fill=ACCENT)
        # 긴 문장은 폭에 맞춰 접는다
        line, lines = "", []
        for word in body.split(" "):
            cand = (line + " " + word).strip()
            if d.textlength(cand, font=font(18)) > W - M * 2 - 200:
                lines.append(line)
                line = word
            else:
                line = cand
        lines.append(line)
        for k, ln in enumerate(lines):
            d.text((M + 180, y + k * 26), ln, font=font(18), fill=(206, 202, 194))
        y += max(34, 26 * len(lines) + 8)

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
