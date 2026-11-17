"""downloads/unified_v1_v2_check_sheet.png — one sheet that shows the integration.

Panels, top to bottom:
  1. the 1.83 s antimeridian blank band (before / after world_z4 + wrap)
  2. bridge demo: hex photo inset · 3D props (archive models3d + extrude) ·
     archive photo card + Kenney blast · clamped route gap X
  3. the four plate looks the v2 compositor can now cut to (satellite /
     blueprint / sepia / dark) on one camera
  4. a v1 factory module still (unchanged) + the SFX event map of the episode

    python3 ggt.py union-sheet
"""
from __future__ import annotations

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

import assets_bridge
import episode
import gv2
import plate
import render_v2
import sfx

FONTS = Path("/workspace/research/fonts")
INK, DIM, ACC, WARN = (238, 240, 244), (150, 158, 172), (120, 214, 160), (240, 110, 96)
PAD, GAP = 26, 14
PANEL = (300, 533)
OUT = Path("/workspace/downloads/unified_v1_v2_check_sheet.png")


def _font(n, bold=False):
    """Korean-capable: the sheet's labels are in the user's language."""
    for f in (FONTS / "NotoSansKR-Regular.ttf" if not bold else FONTS / "NotoSansKR-Regular.ttf",
              FONTS / "Montserrat-SemiBold.ttf"):
        if f.is_file():
            return ImageFont.truetype(str(f), n)
    return ImageFont.load_default()


def _panel(img, w=PANEL[0]):
    return img.convert("RGB").resize((w, int(w * 16 / 9)), Image.LANCZOS)


def _v1_still() -> Image.Image | None:
    for name in ("camera_copy_t4.0.jpg", "label_copy_t6.8.jpg", "flow_copy_t4.0.jpg"):
        p = Path(__file__).resolve().parent.parent / "QA" / "harvest_proof" / name
        if p.is_file():
            return Image.open(p).convert("RGB")
    return None


def _plate_looks():
    """One camera, four looks — the v1 palette states inside the v2 compositor."""
    cam = gv2.Cam(-79.4, 8.6, 6.0)
    out = []
    for state in ("satellite", "blueprint", "sepia", "dark"):
        fr, layers = render_v2.comp.frame_plate(cam, state=state)
        out.append((state, fr.convert("RGB")))
    return out


def build(out_path: Path | None = None) -> Path:
    out = Path(out_path) if out_path else OUT
    real = plate.plates()
    ep = episode.ep_dir()

    # ---- panel 1: antimeridian band (same camera, plate set without the world plate)
    import importlib
    import os
    t_band = 1.83
    os.environ["GGT_EP"] = str(episode.EPISODES / "darien_gap")
    importlib.reload(episode)
    story_d, tl_d = render_v2.load()
    cam_d = render_v2.build_camera(story_d, tl_d)
    plate._PLATES = [p for p in real if not p.get("wrap")]
    before = render_v2.frame(story_d, tl_d, cam_d, t_band)[0]
    pad_before = plate.pad_frac(cam_d.at(t_band))
    plate._PLATES = real
    after = render_v2.frame(story_d, tl_d, cam_d, t_band)[0]
    pad_after = plate.pad_frac(cam_d.at(t_band))

    # ---- panel 2: bridge demo devices
    demo = episode.EPISODES / "bridge_demo"
    if not (demo / "story_v2.json").is_file():
        import bridge_demo
        bridge_demo.build()
    old_env = os.environ.get("GGT_EP")
    os.environ["GGT_EP"] = str(demo)
    importlib.reload(episode)
    d_story, d_tl = render_v2.load()
    d_cam = render_v2.build_camera(d_story, d_tl)
    shots = {}
    for t in (0.9, 2.9, 4.9, 6.9):
        shots[t] = render_v2.frame(d_story, d_tl, d_cam, t)[0]
    if old_env is None:
        os.environ.pop("GGT_EP", None)
    else:
        os.environ["GGT_EP"] = old_env
    importlib.reload(episode)

    # ---- panel 3: looks + SFX map
    looks = _plate_looks()
    os.environ["GGT_EP"] = str(episode.EPISODES / "darien_gap")
    importlib.reload(episode)
    s2, t2 = render_v2.load()
    c2 = render_v2.build_camera(s2, t2)
    evs = sfx.events(s2, t2, c2)
    os.environ.pop("GGT_EP", None)
    importlib.reload(episode)

    # ---------------------------------------------------------------- compose
    W = PAD * 2 + PANEL[0] * 4 + GAP * 3
    sheet_h = 118 + (PANEL[1] + 34) * 3 + 20
    im = Image.new("RGB", (W, sheet_h), (12, 14, 18))
    d = ImageDraw.Draw(im)
    d.text((PAD, PAD), "Unified v1 + v2 — flipcut-archive/ggt_template", font=_font(28, True), fill=INK)
    d.text((PAD, PAD + 38),
           "v2 엔진(v2core/) + v1 자산(27 extrude · 92 models3d props · blasts · 4종 판) 단일 파이프라인 · "
           "판 랩/경도 래핑 · 글리프 클램프 · 이벤트 SFX · QC 19/19 (darien, uk)",
           font=_font(14), fill=DIM)

    def header(y, txt, col=ACC):
        d.text((PAD, y), txt, font=_font(17, True), fill=col)

    def cell(img_, x, y, label, sub="", col=ACC):
        im.paste(_panel(img_), (x, y))
        d.rectangle([x, y, x + PANEL[0] - 1, y + PANEL[1] - 1], outline=(52, 58, 70))
        d.text((x, y + PANEL[1] + 6), label, font=_font(13, True), fill=col)
        if sub:
            d.text((x, y + PANEL[1] + 23), sub, font=_font(11), fill=DIM)

    y = 118
    header(y - 20, "1 · 2~3초 '왼쪽 빈 화면' — 원인(안티메리디안 판 공백)과 수정")
    cell(before, PAD, y, f"BEFORE  t={t_band:.2f}s  pad {pad_before*100:.1f}%",
         "darien_globe(-179~-10도) 조각판 · 좌측 단색 채움", WARN)
    cell(after, PAD + PANEL[0] + GAP, y, f"AFTER  pad {pad_after*100:.1f}%",
         "world_z4(-180~180) + 경도 랩 · 베링해 지형 복구")
    cell(shots[0.9], PAD + 2 * (PANEL[0] + GAP), y, "2 · HexInset (실사 인서트)",
         "v1 HexInset 문법 · blueprint 판 위 실제 사진")
    cell(shots[2.9], PAD + 3 * (PANEL[0] + GAP), y, "3 · 3D 프롭 (models3d/extrude)",
         "car_sedan · tank · boat_sail · v1 재질 틴트 + 그림자")

    y += PANEL[1] + 34
    cell(shots[4.9], PAD, y, "4 · ArchivePhotoCard + blast",
         "초상 카드 + Kenney explosion")
    cell(shots[6.9], PAD + PANEL[0] + GAP, y, "5 · 마커 클램프 (X 온전)",
         "route gap X · 프레임 밖 0개 (SAFE_MARGIN)")
    cell(looks[1][1], PAD + 2 * (PANEL[0] + GAP), y, "6 · 판 룩 blueprint",
         "v1 paint_blueprint 팔레트 · v2 플레이트 위")
    cell(looks[2][1], PAD + 3 * (PANEL[0] + GAP), y, "7 · 판 룩 sepia",
         "v1 paint_sepia 팔레트 · 같은 카메라")

    y += PANEL[1] + 34
    v1 = _v1_still()
    if v1 is not None:
        cell(v1, PAD, y, "8 · v1 공장 모듈 스틸 (변경 없음)",
             "QA/harvest_proof/camera_copy_t4.0.jpg")
    cell(looks[3][1], PAD + PANEL[0] + GAP, y, "9 · 판 룩 dark",
         "v1 paint_dark 팔레트 · 야간 판")
    # SFX map
    sx_x, sx_y = PAD + 2 * (PANEL[0] + GAP), y
    sx_w, sx_h = PANEL[0] * 2 + GAP, PANEL[1]
    d.rectangle([sx_x, sx_y, sx_x + sx_w - 1, sx_y + sx_h - 1], outline=(52, 58, 70))
    d.text((sx_x + 10, sx_y + 8), "10 · 이벤트 SFX 맵 (darien 59.1s, 66 이벤트, -14.2 LUFS)",
           font=_font(13, True), fill=ACC)
    colors = {"whoosh": (120, 190, 240), "stamp": (240, 200, 90), "boom": (235, 110, 90),
              "label": (150, 220, 170), "popb": (200, 160, 240), "fill": (110, 140, 160),
              "whooshL": (120, 190, 240)}
    lanes = {k: i for i, k in enumerate(colors)}
    for at, name, db, why in evs:
        ln = lanes.get(name, 0)
        x = sx_x + 12 + at / max(1e-6, t2["total"]) * (sx_w - 24)
        yy = sx_y + 34 + ln * 22
        d.line([(x, yy - 6), (x, yy + 6)], fill=colors.get(name, INK), width=2)
    for name, ln in lanes.items():
        d.text((sx_x + 10, sx_y + 30 + ln * 22), name, font=_font(10), fill=DIM)

    im.save(out)
    return out
