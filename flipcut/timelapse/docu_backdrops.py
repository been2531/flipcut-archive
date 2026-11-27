#!/usr/bin/env python3
"""FlipCut · docu 공용 9:16 컷인 배경 6종 뱅크 (story backdrops).

`map` 씬(위성 지도)과 `vignette` 씬(컷인)을 번갈아 쓰는 하이브리드 파이프라인의
컷인 배경 은행. 모든 에피소드가 같은 6장을 재사용하고, 그 위에 `assets_docu`
스프라이트를 JSON 좌표로 얹는다. 그래서 배경은 **빈 무대**다 — 인물 0, 글자 0,
배 0. 배경에 무언가가 박혀 있으면 다음 편에서 다른 인물을 올릴 수 없다.

  python3 docu_backdrops.py --gen            # raw 결손분만 images 생성
  python3 docu_backdrops.py --gen --id bg_x  # 한 장 재생성
  python3 docu_backdrops.py                  # raw → 1080×1920 그레이드 + manifest + QC
  python3 docu_backdrops.py --check          # QC만 (쓰기 없음)
  python3 docu_backdrops.py --sheet          # downloads/flipcut_story_backdrops_sheet.png

파일 격리: `assets_docu/manifest.json`(유닛·인물·도시 뱅크)은 다른 작업이 쓰고 있어
읽기만 한다. 배경은 `assets_docu/backdrops/` + `assets_docu/backdrops_manifest.json`로
분리한다.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

DOWN = Path("/workspace/downloads")
OUT = HERE / "out_docu"
SPRITES = HERE / "assets_docu"
BANK = SPRITES / "backdrops"
RAW = BANK / "raw"
MANIFEST = SPRITES / "backdrops_manifest.json"
SHEET = DOWN / "flipcut_story_backdrops_sheet.png"
QC_PATH = OUT / "backdrops_qc.json"

W, H = 1080, 1920
SAFE_Y = 1580          # 이 아래는 장면 요소 금지 — 2줄 자막 안전대
SUB_BAND = (SAFE_Y, 1800)

# ---------------------------------------------------------------- style block
STYLE = (
    "cinematic documentary matte painting, photorealistic lighting, muted desaturated "
    "earth palette, matte surfaces with no glossy highlights, fine film grain, "
    "deep natural shadows, no lens flare, no HDR glow, vertical 9:16 portrait composition, "
    "absolutely empty stage — no people, no human figures, no silhouettes of people, "
    "no soldiers, no animals, no ships, no text, no letters, no numbers, no inscriptions, "
    "no writing, no symbols, no signage, no banners, no watermark, no border"
)

# id, ko, 용도, 무대(stage_y: 유닛이 딛는 지면), 지평선, 그레이드(chroma, contrast, lift, vig), 프롬프트
SPECS = [
    dict(
        id="bg_temple_interior", ko="고대 예루살렘 성전 내부 회랑",
        use="기도·계시·서사 클라이맥스 — 언약궤·제사장·선지자",
        stage_y=1240, horizon_y=1010, light=(1.07, 1.00, 0.90),
        grade=dict(chroma=0.60, contrast=1.04, lift=-2.0, vig=0.16),
        prompt=(
            "interior of the ancient Jerusalem temple: a long stone colonnade of massive "
            "limestone pillars with worn bases receding into darkness, faint pale light falling "
            "in shafts from high narrow windows on the left, worn flagstone floor in the "
            "foreground, dust motes in the light, soot-dark ceiling beams"
        ),
    ),
    dict(
        id="bg_ancient_city_wall", ko="고대 근동 석조 성벽과 성문 언덕",
        use="선전포고·협상·포위 대치 — 군단·공성 병기",
        stage_y=1290, horizon_y=760, light=(0.99, 1.00, 1.05),
        grade=dict(chroma=0.58, contrast=1.05, lift=-3.0, vig=0.15),
        prompt=(
            "exterior of a vast ancient Near Eastern stone city wall on a low hill: massive "
            "ashlar limestone blocks with a battered sloping glacis, two square towers flanking "
            "a dark arched gate, a rutted dirt track curving toward the gate, dry grass and "
            "scattered rubble on the slope in the foreground, dusty pale overcast sky"
        ),
    ),
    dict(
        id="bg_night_encampment", ko="밤 구릉지와 멀리 타오르는 군영 횃불",
        use="야간 정적·잠든 군대·밤의 반전 — 야습·배신·기습",
        stage_y=1420, horizon_y=700, light=(0.92, 0.98, 1.10),
        grade=dict(chroma=0.66, contrast=1.02, lift=4.0, vig=0.18, gamma=0.94),
        prompt=(
            "dark rolling ancient Judaean hills at night: layered low ridges receding into deep "
            "blue-black darkness, a scattered line of small orange campfires burning far away "
            "across the valley like points of light, one nearer fire glow low behind a ridge, "
            "dry grass and pale limestone rocks in the shadowed foreground, faint stars"
        ),
    ),
    dict(
        id="bg_stormy_sea", ko="폭풍우 지중해·홍해와 갈라지는 구름",
        use="항해·난파·기적 — 갤리선·상선·구름 갈라짐",
        stage_y=1180, horizon_y=905, light=(0.88, 0.96, 1.06),
        grade=dict(chroma=0.62, contrast=1.03, lift=-2.0, vig=0.15),
        prompt=(
            "an ancient sea under a violent storm: dark heaving slate-green water with broken "
            "white crests rolling toward the foreground, rain haze and wind-torn spray, storm "
            "clouds parting above the horizon with one pale column of light breaking through, "
            "no coastline"
        ),
    ),
    dict(
        id="bg_wilderness_desert", ko="시내산·가나안 사막 협곡과 황혼",
        use="출애굽·광야 여정·족장 — 성막·이주민·양떼",
        stage_y=1430, horizon_y=930, light=(1.05, 1.00, 0.96),
        grade=dict(chroma=0.56, contrast=1.03, lift=-1.0, vig=0.14),
        prompt=(
            "the vast Sinai and Canaan wilderness at dusk: layered bare rocky ridges and granite "
            "cliffs receding into haze, a dry wadi bed of pale gravel in the foreground, sparse "
            "thorn scrub, a wide desert sky graded from dusty amber at the horizon to violet and "
            "deep blue overhead"
        ),
    ),
    dict(
        id="bg_modern_war_room", ko="현대 작전실·외교 회담실과 도시 야경",
        use="현대 지정학·외교·기술 — 회담·작전 브리핑·위기",
        stage_y=1560, horizon_y=980, light=(0.94, 0.99, 1.06),
        grade=dict(chroma=0.52, contrast=1.00, lift=8.0, vig=0.12, gamma=0.82),
        prompt=(
            "a dark modern military operations and diplomatic situation room at night: a long "
            "empty conference table in the foreground with plain dark chairs, matte concrete and "
            "dark panelled walls, one large floor-to-ceiling window showing a distant city skyline "
            "at night as soft points of light, a few wall displays glowing faint teal but "
            "completely blank and dark"
        ),
    ),
]

# ---------------------------------------------------------------- cuts (합성 예시)
CUTS = [
    dict(tag="01", bg="bg_temple_interior",
         overline="TEMPLE INTERIOR", ko="언약궤 행렬, 성전 회랑",
         layers=[("unit_ark_covenant_docu", 496, 1252, 310, 0.52, 0.95, 0.76)],
         sub=("언약궤가 어둠 속 회랑으로 들어선다", "제사장들의 발소리만 남았다"),
         note="발끝 y1252 < 안전대 1580 · 접지 그림자만 · 채도 0.52 / 톤 0.80 · 빛줄기 안에 세움"),
    dict(tag="02", bg="bg_ancient_city_wall",
         overline="CITY WALL", ko="아시리아 군단, 성문 언덕",
         layers=[("unit_assyria_docu", 512, 1302, 326, 0.46, 0.70, 0.74)],
         sub=("성문 앞, 아시리아 군단이 언덕을 오른다", "성벽은 아직 침묵한다"),
         note="흐린 확산광에 채도 0.46 / 톤 0.82 · 발끝 y1302 · 발판 없음"),
    dict(tag="03", bg="bg_night_encampment",
         overline="NIGHT ENCAMPMENT", ko="이스라엘 군대, 밤의 구릉",
         layers=[("unit_israelite_army_docu", 790, 1470, 310, 0.30, 0.50, 0.34)],
         sub=("잠든 군영, 횃불만 남았다", "새벽 세 시의 기습"),
         note="달빛 톤 — 채도 0.32 / 톤 0.42로 야경에 먹임 · 발끝 y1470 · 발판 없음"),
]


# ---------------------------------------------------------------- image ops
def _load(path: Path) -> Image.Image:
    return Image.open(path).convert("RGB")


def cover(im: Image.Image, w: int = W, h: int = H) -> Image.Image:
    """crop-to-fill the 9:16 frame (raw is already portrait; crop only slack)."""
    sw, sh = im.size
    sc = max(w / sw, h / sh)
    nw, nh = round(sw * sc), round(sh * sc)
    im = im.resize((nw, nh), Image.LANCZOS)
    x0, y0 = (nw - w) // 2, (nh - h) // 2
    return im.crop((x0, y0, x0 + w, y0 + h))


def grade(im: Image.Image, chroma=0.60, contrast=1.04, lift=-2.0, vig=0.16,
          gamma=1.0) -> Image.Image:
    """docu bank tone: chroma down, gentle S, soft vignette. No glow, no bloom."""
    g = np.asarray(im).astype(np.float32) / 255.0
    L = (g[..., 0] * 0.299 + g[..., 1] * 0.587 + g[..., 2] * 0.114)[..., None]
    out = L + (g - L) * chroma
    out = (out - 0.45) * contrast + 0.45 + lift / 255.0
    out = np.clip(out, 0, 1) ** gamma
    h, w = out.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    rr = np.sqrt(((xx / w - 0.5) * 1.42) ** 2 + ((yy / h - 0.5) * 1.10) ** 2)
    out = out * np.clip(1.0 - vig * np.clip(rr - 0.36, 0, 2) ** 1.6, 0.55, 1.0)[..., None]
    return Image.fromarray(np.clip(out * 255, 2, 255).astype(np.uint8)).convert("RGB")


def gen_missing(force_id: str = "") -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    for s in SPECS:
        if force_id and s["id"] != force_id:
            continue
        out = RAW / f"{s['id']}.png"
        if out.exists() and not force_id:
            print(f"  skip {s['id']} (raw exists)")
            continue
        prompt = f"{STYLE}, {s['prompt']}"
        r = subprocess.run(["images", prompt, "--out", str(out)],
                           capture_output=True, text=True)
        ok = out.exists() and out.stat().st_size > 40000
        print(f"  {s['id']:24s} {'ok' if ok else 'FAIL'} {r.stdout.strip()[:100]}")
        if not ok:
            print(r.stderr[:400])


# 육안 판정 — 1080×1920 최종본을 직접 보고 기록한다(자동 검출기 없음).
VISUAL = {
    "bg_temple_interior": dict(text_free=True, people_free=True,
        note="석조 주랑·기둥·바닥만. 조각된 글자·부조 인물·그림자 인물 0."),
    "bg_ancient_city_wall": dict(text_free=True, people_free=True,
        note="아슬라 석벽·아치 성문·자갈 언덕. 깃발·비문·병사 0."),
    "bg_night_encampment": dict(text_free=True, people_free=True,
        note="구릉 실루엣과 원거리 횃불 점광. 횃불 옆 인물 형체 0."),
    "bg_stormy_sea": dict(text_free=True, people_free=True,
        note="파도·거품·구름만. 배·사람·새 0."),
    "bg_wilderness_desert": dict(text_free=True, people_free=True,
        note="암릿지·와디 자갈·관목. 낙타·천막·사람 0."),
    "bg_modern_war_room": dict(text_free=True, people_free=True,
        note="빈 회의 테이블·의자·블랭크 스크린·도시 야경. 화면 글자 0."),
}


# ---------------------------------------------------------------- QC helpers
def luma(im: Image.Image) -> np.ndarray:
    a = np.asarray(im).astype(np.float32) / 255.0
    return a[..., 0] * 0.299 + a[..., 1] * 0.587 + a[..., 2] * 0.114


def band_stats(im: Image.Image, y0: int, y1: int) -> dict:
    L = luma(im)[y0:y1]
    return dict(mean=round(float(L.mean()), 4), std=round(float(L.std()), 4),
                p95=round(float(np.percentile(L, 95)), 4),
                max=round(float(L.max()), 4))


def scrimmed_stats(im: Image.Image, strength: int = 150) -> dict:
    """자막 스크림을 적용한 뒤의 밴드 밝기 — 실제 렌더 조건의 대비."""
    f = im.convert("RGBA")
    scrim(f, strength=strength)
    return band_stats(f.convert("RGB"), SAFE_Y, SUB_BAND[1])


def scrim_for(im: Image.Image, target: float = 5.5) -> int:
    """자막 대비 target:1을 만족하는 최소 스크림 강도 — 배경마다 다르다."""
    for st in range(70, 236, 5):
        f = im.convert("RGBA")
        scrim(f, strength=st)
        if contrast_ratio(0.93, band_stats(f.convert("RGB"), SAFE_Y, SUB_BAND[1])["mean"]) >= target:
            return st
    return 235


def contrast_ratio(fg_l, bg_l):
    a, b = max(fg_l, bg_l), min(fg_l, bg_l)
    return round((a + 0.05) / (b + 0.05), 2)


# ---------------------------------------------------------------- build bank
def build() -> dict:
    OUT.mkdir(parents=True, exist_ok=True)
    BANK.mkdir(parents=True, exist_ok=True)
    man = {}
    if MANIFEST.exists():
        man = json.loads(MANIFEST.read_text())
    assets = []
    for s in SPECS:
        raw = RAW / f"{s['id']}.png"
        if not raw.exists():
            raise SystemExit(f"raw missing: {raw} — run --gen")
        src = _load(raw)
        img = grade(cover(src), **s["grade"])
        dst = BANK / f"{s['id']}.png"
        img.save(dst, optimize=True)
        a = np.asarray(img)
        assets.append(dict(
            id=s["id"], ko=s["ko"], use=s["use"],
            file=f"assets_docu/backdrops/{s['id']}.png",
            raw=f"assets_docu/backdrops/raw/{s['id']}.png",
            raw_size=list(src.size), size=[W, H],
            stage_y=s["stage_y"], horizon_y=s["horizon_y"], light=list(s["light"]),
            subtitle_safe_y=SAFE_Y, sub_scrim=scrim_for(img), grade=s["grade"],
            prompt=f"{STYLE}, {s['prompt']}.",
            qc=dict(opaque=True, text_free=VISUAL[s["id"]]["text_free"],
                    people_free=VISUAL[s["id"]]["people_free"],
                    note=VISUAL[s["id"]]["note"]),
        ))
        print(f"  {s['id']:24s} {src.size} → {W}×{H}  L {luma(img).mean():.3f}")
    # 파일 격리: 이 SPECS에 없는 id(다른 팩이 넣은 배경)는 지우지 않고 뒤에 보존한다.
    # 2026-11-23 docu_modern_war_pack.py의 과거·현대 배경 4종이 여기서 사라지지 않게 한 조치.
    mine = {s["id"] for s in SPECS}
    keep = [e for e in (man.get("assets") or []) if e.get("id") not in mine]
    assets = assets + keep
    man.update(dict(
        name="flipcut_docu_backdrops", version="1.0",
        canvas=[W, H], aspect="9:16",
        convention=("빈 무대 — 인물·글자·배 0. 유닛은 stage_y에 발끝을 맞추고, "
                    f"y≥{SAFE_Y}에는 장면 요소를 두지 않는다(2줄 자막 안전대)."),
        grade="docu bank tone (chroma 0.52–0.66, gentle S, soft vignette)",
        generator="docu_backdrops.py (images → cover → grade)",
        count=len(assets),
        subtitle_safe=[SAFE_Y, H],
        assets=assets,
    ))
    MANIFEST.write_text(json.dumps(man, ensure_ascii=False, indent=1))
    return man


# ---------------------------------------------------------------- compositing
def _tinted(aid: str, h: float, sat: float, light, contrast=1.05,
            gain: float = 1.0) -> Image.Image:
    sp = Image.open(SPRITES / f"{aid}.png").convert("RGBA")
    a = np.asarray(sp).astype(np.float32)
    rgb, al = a[..., :3], a[..., 3:4]
    L = rgb[..., 0] * 0.299 + rgb[..., 1] * 0.587 + rgb[..., 2] * 0.114
    rgb = L[..., None] + (rgb - L[..., None]) * sat
    rgb = (rgb - 110.0) * contrast + 110.0
    rgb = rgb * np.array(light, np.float32) * gain
    sp = Image.fromarray(np.dstack([np.clip(rgb, 0, 255), al]).astype(np.uint8), "RGBA")
    sp = sp.crop(sp.getbbox())
    sc = h / sp.height
    return sp.resize((max(1, round(sp.width * sc)), int(round(h))), Image.LANCZOS)


def place(frame: Image.Image, aid: str, cx: float, foot_y: float, h: float,
          sat: float, shadow: float, light=(1, 1, 1), water=False, gain=1.0,
          sink: float = 12.0, band: int = 38):
    """assets_docu 스프라이트를 배경 위에 접지 — 발판·링 없음, 접지 그림자만."""
    sp = _tinted(aid, h, sat, light, gain=gain)
    px, py = int(round(cx - sp.width / 2)), int(round(foot_y - sp.height))
    if shadow > 0:
        sh = Image.new("L", frame.size, 0)
        rx = sp.width * (0.46 if not water else 0.50)
        ry = max(4.0, sp.height * (0.052 if not water else 0.030))
        cy = foot_y if not water else foot_y + ry * 0.25
        ImageDraw.Draw(sh).ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=150)
        sh = sh.filter(ImageFilter.GaussianBlur(5.0 if not water else 7.0))
        lay = Image.new("RGBA", frame.size, (8, 9, 11, 0))
        lay.putalpha(sh.point(lambda v: int(v * 0.55 * shadow)))
        frame.alpha_composite(lay)
    if water:                              # 물밑 반사 — 뒤집은 선체 하단만 18%
        refl = sp.transpose(Image.FLIP_TOP_BOTTOM).crop(
            (0, 0, sp.width, min(150, sp.height)))
        refl = refl.filter(ImageFilter.GaussianBlur(3.2))
        ra = np.asarray(refl).astype(np.float32)
        fade = np.linspace(0.10, 0.0, ra.shape[0], dtype=np.float32)[:, None]
        ra[..., 3] *= fade
        refl = Image.fromarray(ra.astype(np.uint8), "RGBA")
        frame.alpha_composite(refl, (px, int(foot_y) + 1))
    behind = frame.copy() if water else None
    frame.alpha_composite(sp, (px, py))
    if water:                              # 선체 밑 물보라 — 배가 물에 먹힌 자리
        fo = Image.new("L", frame.size, 0)
        ImageDraw.Draw(fo).rounded_rectangle(
            [cx - sp.width * 0.46, foot_y - 7, cx + sp.width * 0.46, foot_y + 9],
            radius=7, fill=110)
        fo = fo.filter(ImageFilter.GaussianBlur(5.0))
        lay = Image.new("RGBA", frame.size, (236, 240, 242, 0))
        lay.putalpha(fo.point(lambda v: int(v * 0.55)))
        frame.alpha_composite(lay)
        # 앞쪽 물마루가 선체 하단을 덮게 — 배가 물에 먹힌 접지
        y0 = max(0, int(foot_y - sink))
        y1 = min(frame.height, y0 + band)
        x0, x1 = max(0, px - 8), min(frame.width, px + sp.width + 8)
        sl = behind.crop((x0, y0, x1, y1))
        m = np.clip((np.arange(sl.height, dtype=np.float32) - band * 0.10) /
                    (band * 0.90), 0, 1) ** 1.4
        mk = np.repeat((m * 235).astype(np.uint8)[:, None], sl.width, axis=1)
        frame.paste(sl, (x0, y0), Image.fromarray(mk, "L"))
    return (px, py, px + sp.width, py + sp.height)


def scrim(frame: Image.Image, top: int = 1300, bottom: int = H, strength: int = 150):
    """자막대 스크림 — docu 렌더 문법의 하단 그라데이션 + 자막 뒤 균일 암부."""
    yy = np.arange(H, dtype=np.float32)
    a = np.clip((yy - top) / (bottom - top), 0, 1) ** 1.25 * strength
    a = np.maximum(a, np.clip((yy - (SAFE_Y - 40)) / 90.0, 0, 1) * strength * 0.86)
    lay = np.zeros((H, 1, 4), np.float32)
    lay[:, 0, :3] = 6
    lay[:, 0, 3] = a
    frame.alpha_composite(Image.fromarray(lay.astype(np.uint8)).resize((W, H)))


def subtitles(frame: Image.Image, lines, qc=None):
    """2줄 자막 — 58px Noto Sans KR, 크림색, 안전대(1580~) 안에만."""
    from docu_catalog import TXT
    ys = [SAFE_Y + 16, SAFE_Y + 92]
    rects = []
    for ln, y in zip(lines, ys):
        r = TXT(frame, ln, W / 2, y, 54, path="/workspace/.local/share/fonts/NotoSansKR.ttf",
                fill=(247, 242, 231), anchor="c", weight="Bold", shadow=3.0)
        rects.append(r)
    return rects


def compose(cut: dict) -> tuple[Image.Image, list]:
    bg = _load(BANK / f"{cut['bg']}.png")
    spec = next(s for s in SPECS if s["id"] == cut["bg"])
    frame = bg.convert("RGBA")
    boxes = []
    for (aid, cx, foot, h, sat, sh, gain) in cut["layers"]:
        boxes.append(place(frame, aid, cx, foot, h, sat, sh, light=spec["light"],
                           water=(cut["bg"] == "bg_stormy_sea"), gain=gain))
    scrim(frame, strength=spec.get("sub_scrim", 150))
    # 안전대 경계 — 예시 프레임에만 얇게 표시
    d = ImageDraw.Draw(frame)
    y = SAFE_Y
    for x in range(36, W - 36, 26):
        d.line([(x, y), (x + 13, y)], fill=(232, 224, 206, 58), width=2)
    subs = subtitles(frame, cut["sub"], qc=boxes)
    return frame.convert("RGB"), boxes + subs


# ---------------------------------------------------------------- sheet
def sheet(man: dict) -> dict:
    import docu_catalog as DC
    import docu_sheet  # noqa: F401  (bank convention parity)

    CREAM, MUTED, BG = DC.CREAM, DC.MUTED, DC.BG
    KR, MONT, CINZEL = DC.KR, DC.MONT, DC.CINZEL
    ACCENT = DC.ACCENT

    M, GAP = 76, 48
    PAGE_W = 2 * M + 3 * W + 2 * GAP
    cw = (PAGE_W - 2 * M - 5 * 22) // 6
    ch = round(cw * H / W)
    head_h = 348
    lab_h = 158
    sec_b = head_h + ch + lab_h + 40
    frames_y = sec_b + 118
    qc_y = frames_y + H + 150
    page_h = qc_y + 560

    page = Image.new("RGB", (PAGE_W, page_h), BG)
    qc: list = []
    d = ImageDraw.Draw(page)

    # ---- header
    DC.TXT_tracked(page, "FLIPCUT · DOCU · STORY BACKDROPS", M, 62, 20, CINZEL,
                   (183, 158, 122), tracking=0.34, qc=qc, tag="H1")
    DC.TXT(page, "공용 컷인 배경 6종 — 9:16 빈 무대 뱅크", M, 104, 62, KR, CREAM,
           qc=qc, tag="H2")
    DC.TXT(page, "map ↔ vignette 하이브리드용. 인물·글자·배 0 · 1080×1920 · docu 톤 그레이드. "
                 "유닛은 JSON 좌표로 stage_y에 접지.", M, 190, 23, KR, (204, 196, 184),
           weight="Medium", qc=qc, tag="H3")
    DC.TXT(page, f"6종 · 1080×1920 · 하단 y≥{SAFE_Y} 장면 요소 0 (2줄 자막 안전대)",
           M, 228, 20, KR, (166, 160, 148), weight="Medium", qc=qc, tag="H4")
    d.line([(M, head_h - 64), (PAGE_W - M, head_h - 64)], fill=(70, 68, 64), width=2)

    # ---- A. pure backdrops
    DC.TXT_tracked(page, "A · PURE BACKDROP — NO PEOPLE · NO TEXT", M, head_h - 44, 18,
                   CINZEL, (183, 158, 122), tracking=0.28, qc=qc, tag="A0")
    cards = [e for e in man["assets"] if e["id"] in {x["id"] for x in SPECS}]
    for k, s in enumerate(cards):
        x0 = M + k * (cw + 22)
        y0 = head_h
        im = _load(BANK / f"{s['id']}.png").resize((cw, ch), Image.LANCZOS)
        page.paste(im, (x0, y0))
        d.rectangle([x0, y0, x0 + cw - 1, y0 + ch - 1], outline=(78, 75, 70), width=2)
        DC.TXT(page, f"{k + 1:02d}  {s['id']}", x0, y0 + ch + 10, 16, MONT,
               (190, 184, 172), qc=qc, tag=f"A{k}:ID")
        DC.TXT(page, s["ko"], x0, y0 + ch + 34, 20, KR, CREAM, qc=qc, tag=f"A{k}:KO")
        DC.TXT(page, s["use"], x0, y0 + ch + 64, 15, KR, (156, 152, 144),
               weight="Medium", qc=qc, tag=f"A{k}:USE")
        DC.TXT(page, f"stage y{s['stage_y']} · horizon y{s['horizon_y']}",
               x0, y0 + ch + 90, 14, MONT, (128, 126, 120), qc=qc, tag=f"A{k}:ST")

    # ---- B. composite cuts
    DC.TXT_tracked(page, "B · CUT-IN COMPOSITE — 3 CUTS · 1:1", M,
                   sec_b - 34, 18, CINZEL, (183, 158, 122), tracking=0.28, qc=qc, tag="B0")
    DC.TXT(page, "빈 무대 위에 유닛만 얹은 실제 컷 — 자막 2줄은 안전대 안에만", M,
           sec_b - 4, 32, KR, CREAM, qc=qc, tag="B1")
    DC.TXT(page, "바다 컷은 보류 — 이 뱅크의 선박은 3/4 부감(지도 문법)이라 수면선이 맞지 않는다. "
                 "수평 시점 선박 스프라이트가 생기면 bg_stormy_sea 위에 얹는다.",
           M, sec_b + 40, 17, KR, (198, 150, 120), weight="Medium", qc=qc, tag="B2")
    cut_qc = []
    for k, cut in enumerate(CUTS):
        x0 = M + k * (W + GAP)
        frame, rects = compose(cut)
        page.paste(frame, (x0, frames_y))
        d.rectangle([x0, frames_y, x0 + W - 1, frames_y + H - 1], outline=(84, 80, 74), width=2)
        for r, tag in zip(rects[:len(cut["layers"])], [f"{cut['tag']}:UNIT:{l[0]}" for l in cut["layers"]]):
            cut_qc.append((tag, r))
        DC.TXT(page, f"CUT {cut['tag']} · {cut['overline']}", x0, frames_y + H + 12, 17,
               CINZEL, (206, 197, 178), tracking=0.12, qc=qc, tag=f"BC{k}:OV")
        DC.TXT(page, cut["ko"], x0, frames_y + H + 38, 22, KR, CREAM, qc=qc, tag=f"BC{k}:KO")
        DC.TXT(page, cut["note"], x0, frames_y + H + 70, 15, KR, (152, 148, 140),
               weight="Medium", qc=qc, tag=f"BC{k}:NOTE")

    # ---- C. QC strip
    DC.TXT_tracked(page, "C · QC — ALPHA · TEXT · BOTTOM BAND", M, qc_y - 32, 18, CINZEL,
                   (183, 158, 122), tracking=0.28, qc=qc, tag="C0")
    tw = (PAGE_W - 2 * M - 5 * 18) // 6
    for k, s in enumerate([e for e in man["assets"] if e["id"] in {x["id"] for x in SPECS}]):
        x0 = M + k * (tw + 18)
        y0 = qc_y
        im = _load(BANK / f"{s['id']}.png").crop((0, 1180, W, 1920)).resize(
            (tw, round(tw * 740 / W)), Image.LANCZOS)
        page.paste(im, (x0, y0))
        d.rectangle([x0, y0, x0 + tw - 1, y0 + im.height], outline=(78, 75, 70), width=2)
        q = s["qc"]
        DC.TXT(page, f"{s['id'].replace('bg_', '')}", x0, y0 + im.height + 8, 15, MONT,
               (190, 184, 172), qc=qc, tag=f"QC{k}:ID")
        ok = "text 0 · people 0" if q.get("text_free") and q.get("people_free") else "visual: FAIL"
        DC.TXT(page, ok, x0, y0 + im.height + 30, 14, KR, (150, 196, 158), weight="Medium",
               qc=qc, tag=f"QC{k}:TXT")
        bst = scrimmed_stats(_load(BANK / f"{s['id']}.png"), s.get("sub_scrim", 150))
        cr = contrast_ratio(0.93, bst["mean"])
        DC.TXT(page, f"α 255 · band L {bst['mean']:.2f} · {cr:.1f}:1", x0,
               y0 + im.height + 50, 13, MONT, (134, 132, 126), qc=qc, tag=f"QC{k}:B")
        thumb_h = im.height
    DC.TXT(page, f"하단 1180~1920 크롭 · 장면 요소는 y<{SAFE_Y} · 자막 크림 #F7F2E7 대비 "
                 f"(스크림 적용 후 밴드 평균 기준 · 4.5:1 이상이면 합격)", M,
           qc_y + thumb_h + 118, 15, KR, (150, 148, 142), weight="Medium", qc=qc, tag="C1")

    # ---- overlap / bounds QC
    def inter(a, b):
        return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])

    text_hits, oob = [], []
    for i in range(len(qc)):
        a, ta = qc[i]
        if a[0] < 0 or a[2] > PAGE_W or a[1] < 0 or a[3] > page_h:
            oob.append(ta)
        for j in range(i + 1, len(qc)):
            b, tb = qc[j]
            if inter(a, b):
                text_hits.append((ta, tb))
    DOWN.mkdir(parents=True, exist_ok=True)
    page.save(SHEET, optimize=True)
    page.resize((PAGE_W // 2, page_h // 2), Image.LANCZOS).save(
        SHEET.with_name(SHEET.stem + "_preview" + SHEET.suffix), optimize=True)
    return dict(sheet=list(page.size), text_overlaps=len(text_hits),
                text_overlap_pairs=text_hits[:8], out_of_bounds=len(oob), oob=oob[:8],
                cut_units=cut_qc)


# ---------------------------------------------------------------- QC record
def qc_record(man: dict) -> dict:
    """알파·자막대·합성 기하 QC + 육안 판정 기록(manifest의 qc.visual)."""
    rows, ok_all = [], True
    for s in man["assets"]:
        im = _load(BANK / f"{s['id']}.png")
        a = np.asarray(im)
        band = band_stats(im, SAFE_Y, SUB_BAND[1])
        bsc = scrimmed_stats(im, s.get("sub_scrim", 150))
        sub_l = 0.93                      # 크림 #F7F2E7
        cr_plain = contrast_ratio(sub_l, band["mean"])
        cr_scrim = contrast_ratio(sub_l, bsc["mean"])
        rows.append(dict(
            id=s["id"], ko=s["ko"], size=list(im.size), mode=im.mode,
            opaque=bool(im.mode == "RGB"), corner_px=a[0, 0].tolist(),
            luma=round(float(luma(im).mean()), 4),
            band=band, sub_contrast_plain=cr_plain,
            band_scrim=bsc, sub_contrast_scrim=cr_scrim,
            stage_y=s["stage_y"], subtitle_safe_y=SAFE_Y,
            text_free=s["qc"].get("text_free"), people_free=s["qc"].get("people_free"),
            visual_note=s["qc"].get("note"),
        ))
        ok_all &= bool(im.size == (W, H) and im.mode == "RGB"
                       and s["qc"].get("text_free") and s["qc"].get("people_free"))
    cuts = []
    for cut in CUTS:
        frame, boxes = compose(cut)
        units = [b for b in boxes[:len(cut["layers"])]]
        subs = boxes[len(cut["layers"]):]
        cuts.append(dict(
            tag=cut["tag"], bg=cut["bg"], size=list(frame.size),
            units=[dict(aid=l[0], box=[round(v) for v in b]) for l, b in zip(cut["layers"], units)],
            unit_bottom=max(b[3] for b in units),
            subtitle_boxes=[[round(v) for v in b] for b in subs],
            subtitle_inside_band=all(b[1] >= SAFE_Y and b[3] <= 1900 and b[0] >= 40
                                     and b[2] <= W - 40 for b in subs),
            scene_below_safe=any(b[3] >= SAFE_Y for b in units),
            expects_bg=cut["bg"],
        ))
        ok_all &= (max(b[3] for b in units) < SAFE_Y and
                   all(b[1] >= SAFE_Y for b in subs))
    rep = dict(
        bank=man["name"], version=man["version"], canvas=man["canvas"], count=len(rows),
        subtitle_safe=list(man["subtitle_safe"]),
        assets=rows, cuts=cuts, pass_=bool(ok_all),
        convention=man["convention"],
    )
    OUT.mkdir(parents=True, exist_ok=True)
    QC_PATH.write_text(json.dumps(rep, ensure_ascii=False, indent=1))
    return rep


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gen", action="store_true")
    ap.add_argument("--id", default="")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--sheet", action="store_true")
    a = ap.parse_args()
    if a.gen:
        gen_missing(a.id)
        return
    if not MANIFEST.exists() and (a.check or a.sheet):
        build()
        print(f"built (manifest was missing) → {MANIFEST}")
    man = json.loads(MANIFEST.read_text())
    if a.check:
        rep = qc_record(man)
        print(json.dumps({k: rep[k] for k in ("count", "pass_")}, ensure_ascii=False))
        if not rep["pass_"]:
            raise SystemExit(2)
        return
    if a.sheet:
        rep = sheet(man)
        print(json.dumps({k: v for k, v in rep.items()
                          if k not in ("text_overlap_pairs", "oob", "cut_units")},
                         ensure_ascii=False))
        if rep["text_overlaps"] or rep["out_of_bounds"]:
            print("overlaps:", rep["text_overlap_pairs"])
            raise SystemExit(2)
        return
    man = build()
    print(f"built {man['count']} → {MANIFEST}")


if __name__ == "__main__":
    main()
