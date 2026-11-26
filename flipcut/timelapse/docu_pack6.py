#!/usr/bin/env python3
"""FlipCut · docu bank v2 props — pins, aircraft, modern landmarks, top-down
cut-outs and medallion plates.

One module for the six delivery groups the GGT brief asks for, because they all
share one contract: 512×512 RGBA, foot on y = 488, centred on x = 256, no
pedestal and no baked ground shadow, matte muted palette, no neon.

    groups
    ------
    pins        marker_pin_red_docu / marker_pin_white_docu   (90° flat map tack,
                accent red (228,68,52) / cream (248,244,230), tip = foot)
    dot         marker_dot_docu                               (90° disc, no baked shadow)
    air         unit_fighter_jet_docu · unit_tu95_bomber_docu
                unit_flying_missile_single_docu · unit_fpv_drone_single_docu
                                                              (90° top-down, nose +X)
    landmark    landmark_bab_el_mandeb_port_docu · landmark_pentagon_building_docu
                landmark_kijongdong_village_docu              (90° top-down mass)
    cutout      cutout_*_topdown_docu ×4                      (90° plan, size_compare)
    medallion   medallion_plate_red_docu / _blue_docu         (front, empty slot)

    python3 docu_pack6.py --gen        # raw 결손분만 `images` 로 생성
    python3 docu_pack6.py              # matte → 512 배치 → manifest 병합
    python3 docu_pack6.py --id unit_fighter_jet_docu
    python3 docu_pack6.py --check      # QC 만, 쓰기 없음

Why the pins are drawn, not generated
-------------------------------------
A generated pin cannot promise the accent colour exactly (`228,68,52`) nor a
tip that lands on a single pixel.  A 90° map tack is a flat vector anyway, so it
is drawn here: 4× supersampled teardrop (head circle + tangent sides), vertical
+ upper-left radial shading, a darkened rim, a matte inner disc.  No shadow is
baked — `base=0`, the map module draws the contact ellipse.

Scale metadata for the top-down cut-outs
----------------------------------------
`px_per_m` has to mean the same thing as the front-elevation cut-outs: drawn
pixels per real metre, on the axis being compared.  For a plan view that axis is
the **footprint**, so each entry carries `footprint_m` and its source:

    cutout_burj_khalifa_topdown_docu     158.3 × 147.5 m  OSM way 446646206
                                         (tower + podium outline as mapped)
    cutout_eiffel_tower_topdown_docu     125 m base square  toureiffel.paris
    cutout_statue_liberty_topdown_docu   96.5 × 96.1 m    OSM way 32965412
                                         (11-point Fort Wood platform)
    cutout_football_pitch_topdown_docu  105 × 68 m        FIFA Laws of the Game

`real_height_m` stays on every entry as reference (828 / 330 / 93 / —) but it is
NOT what `px_per_m` divides: a tower's height is not visible from above.
"""
from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "assets_civ"))

from normalize import matte, clean_resize           # noqa: E402
from docu_assets import defringe                    # noqa: E402
from docu_bank import merge_entries                 # noqa: E402
from docu_align import measure, shift_image, sprite_qc  # noqa: E402
from docu_fx import crush_violet, despill                  # noqa: E402  (마젠타 잔여 정리)

SPR = HERE / "assets_docu"
RAW = SPR / "raw"
CANVAS, GROUND_X, GROUND_Y = 512, 256, 488
S = 4                                  # supersample factor for drawn plates

SKY = ("AI-generated with the `images` command (flat #FF00FF key, matted by "
       "assets_civ/normalize.matte + docu_assets.defringe)")
LIC = "AI-generated for this workspace — no third-party asset licence"

# ------------------------------------------------------------------ style kit
# The palette tokens come from `ggt_learning/style_system.py` on the PR #18
# branch.  That branch is not merged into this one, so the tokens are mirrored
# here with the same values and recorded in the QC report; if the module is
# importable it is read instead, so the two can never drift silently.
FALLBACK_TOKENS = {
    "accent_red": (228, 68, 52),        # map accent red — pins
    "cream": (248, 244, 230),           # glow / cream — pins, rings, hairlines
    "shadow_dir": (2, 3),               # above-front / south contact
    "no_neon": True,
    "wash_color_bgr": (162, 134, 56),
    "glow_color_rgba": (248, 244, 230, 200),
}


def style_tokens() -> dict:
    t = dict(FALLBACK_TOKENS)
    sys.path.insert(0, str(HERE / "ggt_learning"))
    try:                                     # pragma: no cover - optional branch
        import style_system                  # type: ignore
        tok = style_system.load()
        t["_source"] = "ggt_learning/style_system.py"
        t["shadow_dir"] = tuple(style_system.get(tok, "color.shadow_dir", t["shadow_dir"]))
        t["no_neon"] = bool(style_system.get(tok, "color.no_neon", t["no_neon"]))
        gc = style_system.get(tok, "region.glow_color")
        if gc:
            t["glow_color_rgba"] = tuple(gc)
        if t["glow_color_rgba"][:3] == (248, 244, 230):
            t["cream"] = tuple(t["glow_color_rgba"][:3])
    except Exception:
        t["_source"] = "docu_pack6.FALLBACK_TOKENS (mirrors style_system color block)"
    finally:
        sys.path.pop(0)
    return t


TOK = style_tokens()
ACCENT = TOK["accent_red"]
CREAM = TOK["cream"]

STYLE = (
    "photorealistic documentary still, realistic machine proportions, matte surfaces "
    "(weathered paint, bare metal, concrete, asphalt), muted desaturated natural palette, "
    "no glossy highlights, no neon, no HDR glow, crisp fine detail, "
    "isolated single subject with a small margin inside the frame, "
    "flat solid magenta #FF00FF background, no text, no letters, no numbers, no watermark, "
    "no border, no ground plane, no terrain, no scenery, no cast shadow, no reflection"
)
TOP = ("viewed from directly overhead at exactly 90 degrees, top-down orthographic aerial "
       "view, no horizon, no perspective: ")

# ------------------------------------------------------------------- the specs
# kind: "sprite" (AI raw → matte) · "plan" (AI raw → matte, footprint scale) ·
#       "pin" / "dot" / "medallion" (drawn)
SPECS = [
    # ---------------------------------------------------------------- aircraft
    dict(kind="sprite", id="unit_fighter_jet_docu", era="modern", category="air",
         ko="현대 전투기 단기(90° 정수리)", fit=470,
         use="공습·초계·요격 비트 — 기수 +X 로 이동, 지도 위 단기",
         prompt=TOP + "a single modern multirole fighter jet in level flight seen from straight "
                      "above, nose pointing to the right, swept delta wings, twin canted tail "
                      "fins, two low-visibility roundels on the wings, canopy with a muted "
                      "glint, matte grey-green paint with faint panel lines and small "
                      "service stencils worn away, no external stores"),
    dict(kind="sprite", id="unit_tu95_bomber_docu", era="modern", category="air",
         ko="Tu-95형 터보프롭 폭격기 단기(90° 정수리)", fit=470,
         use="장거리 폭격·초계 비행 — 기수 +X, 지도 위 단기",
         prompt=TOP + "a single large four-engine turboprop strategic bomber in level flight "
                      "seen from straight above, nose pointing to the right, very long slender "
                      "fuselage, high aspect-ratio swept wings, four engine nacelles each with "
                      "two counter-rotating propellers that read as thin blurred discs, "
                      "tailplane, bare-metal and pale grey finish with weathered panel lines, "
                      "no markings, no insignia"),
    dict(kind="sprite", id="unit_flying_missile_single_docu", era="modern", category="air",
         ko="순항 미사일 1기(90° 정수리)", fit=420,
         use="홍해 타격·미사일 비행 비트 — 기수 +X, 지도 위 단기",
         prompt=TOP + "a single subsonic cruise missile in level flight seen from straight "
                      "above, nose pointing to the right, slender cylindrical body with a "
                      "rounded nose, two small straight wings amidships, four tail fins, a "
                      "short booster section at the rear, matte pale grey and olive paint "
                      "with faint stencils worn away"),
    dict(kind="sprite", id="unit_fpv_drone_single_docu", era="modern", category="air",
         ko="전술·FPV 드론 1기(90° 정수리)", fit=260,
         use="드론 정찰·타격 비트 — 지도 위 단기",
         prompt=TOP + "a small four-rotor drone seen from straight above, four thin arms with "
                      "two-blade propellers, a compact central body with a forward-facing camera "
                      "lens at the nose, a small battery pack on top and a thin whip antenna, "
                      "matte dark grey and olive plastic and carbon fibre with scuffed edges, "
                      "no landing gear skids, no person, no hand"),
    # ---------------------------------------------------------------- landmarks
    dict(kind="sprite", id="landmark_bab_el_mandeb_port_docu", era="modern",
         category="landmark", ko="바브엘만데브 홍해 항만(90° 정수리)", fit=470,
         use="홍해·아덴만 해협 에피소드의 항만 거점 — 지도 위 드롭",
         prompt=TOP + "a modern Red Sea container port seen from straight above: two long "
                      "finger piers with rail-mounted gantry cranes, ranks of stacked shipping "
                      "containers in faded reds, blues and greys, a fenced container yard with "
                      "white line markings, a cluster of white cylindrical fuel tanks, a "
                      "concrete quay edge and a stone breakwater arm; the surrounding water and "
                      "land are left out"),
    dict(kind="sprite", id="landmark_pentagon_building_docu", era="modern",
         category="landmark", ko="오각 관청 건물(90° 정수리)", fit=470,
         use="현대 지정학·국방 브리핑 컷의 관청 매스 — 지도 위 드롭",
         prompt=TOP + "a large generic five-sided government office complex seen from straight "
                      "above: five concentric pentagonal building rings around a central "
                      "five-sided courtyard, five radial wings joining them, flat grey concrete "
                      "roofs with mechanical plant, a ring road and grey parking aprons around "
                      "the outside; a plain anonymous administrative mass, not a replica of any "
                      "one real building"),
    dict(kind="sprite", id="landmark_kijongdong_village_docu", era="modern",
         category="landmark", ko="기정동형 선전 마을(90° 정수리)", fit=470,
         use="휴전선·선전 대치 에피소드의 마을 블록 — 지도 위 드롭",
         prompt=TOP + "rows of identical low-rise apartment blocks in strict parallel rows, "
                      "seen from straight above: pale plastered slab buildings with flat roofs "
                      "and repeated windows, set on a neat grid of empty streets and bare "
                      "compacted earth, a single wider boulevard cutting the grid, a few "
                      "flat-roofed sheds at the edge; dull, half-finished, no gardens, no cars, "
                      "no signage, no logos"),
    # ------------------------------------------------------------------ cut-outs
    dict(kind="plan", id="cutout_burj_khalifa_topdown_docu", era="modern", category="cutout",
         ko="부르즈 할리파 평면(90° 정수리)", fit=470,
         real_height_m=828.0, footprint_m=(158.3, 147.5), compare_size_m=158.3,
         source_note="OSM way 446646206 (building outline incl. podium), span measured "
                     "158.3 × 147.5 m",
         use="크기 비교 컷 — 발자국(평면) 기준, 지도 위 드롭",
         prompt=TOP + "the Burj Khalifa supertall tower seen from straight above: a "
                      "triple-lobed Y-shaped plan of three wings set at 120 degrees around a "
                      "central hexagonal core, rising out of a low three-winged podium base "
                      "whose wings mirror the tower, pale grey-white flat roofs with fine "
                      "cladding ribs and mechanical plant, sharp clean plan silhouette"),
    dict(kind="plan", id="cutout_eiffel_tower_topdown_docu", era="modern", category="cutout",
         ko="에펠탑 평면(90° 정수리)", fit=470,
         real_height_m=330.0, footprint_m=(125.0, 125.0), compare_size_m=125.0,
         source_note="toureiffel.paris — base square 125 m across",
         use="크기 비교 컷 — 발자국(평면) 기준, 지도 위 드롭",
         prompt=TOP + "the Eiffel Tower seen from straight above: four splayed iron lattice "
                      "legs standing on four separate masonry pads that form a square, the "
                      "lattice work converging toward the centre where the upper platform "
                      "reads as a small dark square, iron painted dark bronze-brown, gravel "
                      "paths between the legs, sharp clean plan silhouette"),
    dict(kind="plan", id="cutout_statue_liberty_topdown_docu", era="modern", category="cutout",
         ko="자유의 여신상 기단 평면(90° 정수리)", fit=470,
         real_height_m=93.0, footprint_m=(96.5, 96.1), compare_size_m=96.5,
         source_note="OSM way 32965412 (11-point Fort Wood platform), span 96.5 × 96.1 m",
         use="크기 비교 컷 — 발자국(평면) 기준, 지도 위 드롭",
         prompt=TOP + "an eleven-pointed star-shaped granite fort platform seen from straight "
                      "above: the star masonry walls of Fort Wood with eleven salients, a "
                      "grassy terreplein inside the walls, and a square grey stone pedestal at "
                      "the centre where the statue stands, its shadowless square top filling "
                      "the middle; pale weathered granite, sharp clean plan silhouette"),
    dict(kind="plan", id="cutout_football_pitch_topdown_docu", era="modern", category="cutout",
         ko="축구장 평면 105×68 m(90° 정수리)", fit=470,
         real_height_m=None, footprint_m=(105.0, 68.0), compare_size_m=105.0,
         aspect=105.0 / 68.0,
         source_note="FIFA Laws of the Game — 105 × 68 m",
         use="크기 비교 기준 — 105 m 를 1.000 으로 두고 다른 컷아웃을 나눈다",
         prompt=TOP + "a standard football pitch seen from straight above, a plain rectangle "
                      "of mown green turf with freshly cut mowing stripes, crisp white touch "
                      "lines, halfway line and centre circle, penalty areas and goal areas at "
                      "both ends, two white goal frames, no stands, no people, no buildings"),
]

BY_ID = {s["id"]: s for s in SPECS}

# ------------------------------------------------------------------- drawing kit
def _finish(rgb: np.ndarray, mask: np.ndarray) -> Image.Image:
    """Supersampled plate (float RGB + 0/1 mask) → clean 512 RGBA sprite.

    Colours outside the mask are extended from the nearest inside pixel before
    the downscale, otherwise LANCZOS would drag black into every edge pixel.
    """
    m8 = (np.clip(mask, 0, 1) * 255).astype(np.uint8)
    inside = m8 > 127
    if not inside.any():
        raise RuntimeError("empty mask")
    _, (iy, ix) = ndimage.distance_transform_edt(~inside, return_indices=True)
    rgb_ext = rgb[iy, ix]
    al = np.asarray(Image.fromarray(m8).resize((CANVAS, CANVAS), Image.LANCZOS), np.float32) / 255.0
    al = np.clip((al - 0.03) / 0.94, 0, 1)
    al[al < 0.012] = 0.0
    cols = []
    for c in range(3):
        ch = np.asarray(Image.fromarray(np.clip(rgb_ext[..., c], 0, 255).astype(np.uint8))
                        .resize((CANVAS, CANVAS), Image.LANCZOS), np.float32)
        cols.append(ch)
    out = np.dstack([*cols, al * 255.0]).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def _grid(n: int) -> tuple[np.ndarray, np.ndarray]:
    y, x = np.mgrid[0:n, 0:n]
    return x.astype(np.float32), y.astype(np.float32)


def _shaded(base, H, grad_top=1.06, grad_bot=0.90, hi=(0.35, 0.45), hi_gain=1.10,
            hi_radius=1.6) -> np.ndarray:
    """Vertical gradient + one soft upper-left radial lift (matte, no gloss)."""
    n = H
    x, y = _grid(n)
    t = y / (n - 1)
    factor = grad_top + (grad_bot - grad_top) * t
    if hi:
        cx, cy = hi[0] * n, hi[1] * n
        r = np.hypot(x - cx, y - cy) / (hi_radius * n)
        factor = factor * (1.0 + (hi_gain - 1.0) * np.clip(1.0 - r, 0, 1) ** 2)
    return (np.array(base, np.float32)[None, None, :] * factor[..., None])


def _rim(mask: np.ndarray, px: int, factor: float, rgb: np.ndarray) -> np.ndarray:
    inner = ndimage.binary_erosion(mask > 0.5, np.ones((px * 2 + 1, px * 2 + 1)))
    ring = (mask > 0.5) & ~inner
    out = rgb.copy()
    out[ring] *= factor
    return out


def _poly_pin(cx, cy, R, y_tip, n_arc=200):
    """Teardrop: head circle + two tangents down to the tip."""
    d = float(y_tip - cy)
    phi = math.acos(max(-1.0, min(1.0, R / d)))
    pts = []
    for i in range(n_arc + 1):                       # head arc, over the top
        th = (math.pi / 2 + phi) + (2 * math.pi - 2 * phi) * i / n_arc
        pts.append((cx + R * math.cos(th), cy + R * math.sin(th)))
    pts.append((cx, y_tip))                          # right side down to the tip
    return pts


def build_pin(cfg) -> tuple[Image.Image, dict]:
    """90° 지도 압정 — 위에서 본 머리 원판 + 가운데 바늘 끝.

    v2 는 지도 핀을 '물방울(teardrop)' 실루엣으로 그렸는데, 그것은 옆에서 본
    핀의 모양이다. 90° 로 내려다보면 핀은 **원판**이고, 바늘 끝만 가운데 점으로
    보인다. Coggnize 의 지도 마커도 원형 배지다. 그래서 실루엣을 원으로 바꾸고,
    ① 돔 셰이딩(좌상단 하이라이트, 우하단 음영) ② 2px 짙은 테 ③ 금속 칼라 링
    ④ 가운데 바늘 점 + 작은 스펙큘러 로 '손으로 꽂은 물체'로 읽히게 했다.
    """
    H = CANVAS * S
    r = cfg["fit"] / 2.0 * S                    # 머리 반지름
    cx = GROUND_X * S
    cy = (GROUND_Y - cfg["fit"] / 2.0) * S      # 원판 아래끝이 기준선에 닿는다
    x, y = _grid(H)
    dist = np.hypot(x - cx, y - cy)
    m = np.clip((r - dist) / (1.2 * S) + 0.5, 0, 1)
    t = np.clip(dist / max(r, 1.0), 0, 1)

    base = np.array(cfg["body"], np.float32)
    # 돔: 중심이 살짝 밝고 테로 갈수록 어둡다 + 좌상단 방향광
    dome = 1.10 - 0.26 * t ** 1.9
    dird = np.clip(0.55 - ((x - cx) / max(r, 1) * 0.36 + (y - cy) / max(r, 1) * 0.36), 0, 1)
    rgb = base[None, None, :] * (dome + 0.26 * dird ** 1.4)[..., None]

    # 금속 칼라 (0.62 r) — 얇은 밝은 선 하나, 어두운 홈 하나
    collar = np.exp(-((t - 0.62) / 0.035) ** 2)
    rgb = rgb * (1 - 0.22 * collar[..., None])
    lip = np.exp(-((t - 0.58) / 0.020) ** 2)
    rgb = rgb + (np.array([255, 248, 238], np.float32)[None, None, :] - rgb) * (0.16 * lip[..., None])

    # 안쪽 원판 (0.46 r) — 살짝 다른 톤
    inner = np.clip((0.46 * r - dist) / (1.4 * S) + 0.5, 0, 1)
    idisc = base[None, None, :] * (0.92 + 0.20 * dird)[..., None]
    rgb = rgb * (1 - inner[..., None] * 0.55) + idisc * (inner[..., None] * 0.55)

    # 바늘 끝: 가운데의 작은 짙은 점 + 그 옆의 작은 하이라이트
    tip = np.exp(-(dist / (2.6 * S)) ** 2)
    rgb = rgb * (1 - 0.72 * tip[..., None]) + np.array([34, 30, 28], np.float32) * (0.72 * tip[..., None])
    spec = np.exp(-(((x - (cx - 3.2 * S)) ** 2 + (y - (cy - 3.0 * S)) ** 2) / (2.2 * S) ** 2))
    rgb = rgb + (255.0 - rgb) * (0.55 * spec[..., None])

    # 테: 짙은 링 + 아래쪽 접지 그림자 느낌의 안쪽 음영 (베이크된 바닥 그림자는 아님)
    rgb = _rim(m > 0.5, max(2, int(2.0 * S)), cfg.get("rim", 0.78), rgb)
    rgb = rgb * (1.0 - 0.16 * np.exp(-((t - 0.96) / 0.06) ** 2))[..., None]

    canv = _finish(rgb, m)
    canv, qc = _place_and_qc(canv)
    entry = dict(
        id=cfg["id"], era="any", category="marker", ko=cfg["ko"], fit=cfg["fit"],
        file=f"assets_docu/{cfg['id']}.png", canvas=[CANVAS, CANVAS],
        anchor=[GROUND_X, GROUND_Y], foot=[GROUND_X, GROUND_Y],
        pivot=[GROUND_X, GROUND_Y], pivot_mode="foot",
        base=0, style="docu", view="top-down 90°", view_deg=90,
        bbox=qc["bbox"], size=qc["size"], figure_h=qc["size"][1],
        colour=cfg["colour_ko"], tip="needle point at the disc centre",
        shape="90° disc tack — head seen from above, needle point at the centre (drawn)",
        visual_center=[GROUND_X, GROUND_Y - cfg["fit"] // 2],
        centre_note=("disc bottom sits on the anchor (foot convention) — a module that wants the "
                     "pin centred on the coordinate adds +fit/2 to y, as with marker_dot_docu"),
        use=cfg["use"], source="drawn in docu_pack6.build_pin (vector, 4× supersample)",
        license="Generated for this workspace — no third-party asset licence", qc=qc,
    )
    return canv, entry


def build_dot(cfg) -> tuple[Image.Image, dict]:
    H = CANVAS * S
    cx = GROUND_X * S
    y_bot = GROUND_Y * S
    r = cfg["fit"] / 2 * S
    cy = y_bot - r                              # disc bottom on the anchor line

    x, y = _grid(H)
    dist = np.hypot(x - cx, y - cy)
    m = np.clip((r - dist) / (1.2 * S) + 0.5, 0, 1)      # 1px antialiased edge
    rgb = _shaded(cfg["body"], H, 1.08, 0.86, hi=(0.38, 0.36), hi_gain=1.12)
    rgb = _rim(m > 0.5, max(2, int(2.2 * S)), 0.82, rgb)
    canv = _finish(rgb, np.clip((r - dist) / (1.2 * S) + 0.5, 0, 1))
    canv, qc = _place_and_qc(canv)
    entry = dict(
        id=cfg["id"], era="any", category="marker", ko=cfg["ko"], fit=cfg["fit"],
        file=f"assets_docu/{cfg['id']}.png", canvas=[CANVAS, CANVAS],
        anchor=[GROUND_X, GROUND_Y], foot=[GROUND_X, GROUND_Y],
        pivot=[GROUND_X, GROUND_Y], pivot_mode="foot",
        base=0, style="docu", view="top-down 90°", view_deg=90,
        bbox=qc["bbox"], size=qc["size"], figure_h=qc["size"][1],
        colour=cfg["colour_ko"], shape="flat disc, bottom edge on the anchor",
        visual_center=[GROUND_X, GROUND_Y - cfg["fit"] // 2],
        centre_note=("disc bottom sits on the anchor (foot convention); a module that wants "
                     "the disc centred on the point adds +fit/2 to y"),
        use=cfg["use"], source="drawn in docu_pack6.build_dot (vector, 4× supersample)",
        license="Generated for this workspace — no third-party asset licence", qc=qc,
    )
    return canv, entry


def build_medallion(cfg) -> tuple[Image.Image, dict]:
    """Octagonal portrait plate: hairline edge, bevel, empty slot, name bar, drop shadow."""
    H = CANVAS * S
    W, Ht = cfg["w"] * S, cfg["h"] * S
    x0 = GROUND_X * S - W // 2
    y0 = GROUND_Y * S - Ht                       # plate bottom on the anchor
    cut = int(cfg["corner"] * S)

    def octagon(dx, dy, w, h, c):
        return [(dx + c, dy), (dx + w - c, dy), (dx + w, dy + c), (dx + w, dy + h - c),
                (dx + w - c, dy + h), (dx + c, dy + h), (dx, dy + h - c), (dx, dy + c)]

    mask = Image.new("L", (H, H), 0)
    d = ImageDraw.Draw(mask)
    # drop shadow behind the plate (part of the plate design, per the brief)
    sx, sy = int(TOK["shadow_dir"][0] * 2.2 * S), int(TOK["shadow_dir"][1] * 2.2 * S)
    sh = Image.new("L", (H, H), 0)
    ImageDraw.Draw(sh).polygon(octagon(x0 + sx, y0 + sy, W, Ht, cut), fill=255)
    sh = sh.filter(ImageFilter.GaussianBlur(5.0 * S))
    d.polygon(octagon(x0, y0, W, Ht, cut), fill=255)
    m = np.asarray(mask, np.float32) / 255.0
    alpha_sh = np.asarray(sh, np.float32) / 255.0 * (1 - m) * 0.42

    rgb = _shaded(cfg["body"], H, 1.05, 0.86, hi=(0.34, 0.26), hi_gain=1.09)
    # directional bevel: the band inside the edge lifts toward the top-left
    xg, yg = _grid(H)
    cx0, cy0 = x0 + W / 2.0, y0 + Ht / 2.0
    light = -((xg - cx0) / W + (yg - cy0) / Ht)          # +1 at the top-left corner
    edist = ndimage.distance_transform_edt(m > 0.5)
    band = np.clip(1.0 - edist / (3.2 * S), 0, 1)
    rgb = rgb * (1.0 + 0.20 * band * np.clip(light, -1, 1))[..., None]
    rgb = _rim(m, max(2, int(1.6 * S)), 0.84, rgb)

    # inner recessed slot (empty) + name bar
    pad = int(cfg["pad"] * S)
    slot_w, slot_h = W - 2 * pad, int(Ht * 0.53)
    slot = Image.new("L", (H, H), 0)
    bar = Image.new("L", (H, H), 0)
    ImageDraw.Draw(slot).rectangle([x0 + pad, y0 + pad, x0 + pad + slot_w, y0 + pad + slot_h],
                                   fill=255)
    by = y0 + pad + slot_h + int(Ht * 0.06)
    bar_h = int(Ht * 0.115)
    ImageDraw.Draw(bar).rectangle([x0 + pad, by, x0 + pad + slot_w, by + bar_h], fill=255)
    sl = np.asarray(slot, np.float32) / 255.0
    br = np.asarray(bar, np.float32) / 255.0

    # slot: a recess — darker fill, an all-round inner shadow, a crisp lip on the far edges
    recess = _shaded([108, 102, 94], H, 0.95, 0.78, hi=None)
    dsl = ndimage.distance_transform_edt(sl > 0.5)
    lip = np.clip(1.0 - dsl / (3.4 * S), 0, 1)
    lit = np.clip(-light * 0.5 + 0.5, 0, 1)              # shadow falls top-left inside
    recess = recess * (1.0 - 0.38 * lip * lit)[..., None]
    wsl = (ndimage.gaussian_filter(sl, 0.5 * S))[..., None]
    rgb = rgb * (1 - wsl) + recess * wsl
    lip_line = (sl > 0.5) & ~ndimage.binary_erosion(sl > 0.5, np.ones((2 * int(1.2 * S) + 1,) * 2))
    rgb[lip_line] *= 0.62

    # name bar: a slightly raised strip — light top lip, shadow under it
    barf = _shaded(TOK["cream"], H, 1.02, 0.90, hi=None)
    wb = (ndimage.gaussian_filter(br, 0.5 * S))[..., None]
    rgb = rgb * (1 - wb) + barf * wb
    hcol = np.array(TOK["cream"], np.float32)
    hd = Image.new("L", (H, H), 0)
    hp = ImageDraw.Draw(hd)
    hp.line([x0 + pad, by, x0 + pad + slot_w, by], fill=150, width=max(1, S // 2))
    hp.line([x0 + pad, by + bar_h, x0 + pad + slot_w, by + bar_h], fill=90,
            width=max(1, S // 2))
    hm = (np.asarray(hd, np.float32) / 255.0)[..., None]
    rgb = rgb * (1 - hm * 0.55) + hcol[None, None, :] * hm * 0.55
    # outer hairline of the plate, one pixel wide, cream at 45 %
    kw = 2 * int(2.0 * S) + 1          # a 2 px band at 512 = 8 px per side at 4×
    outer = (m > 0.5) & ~ndimage.binary_erosion(m > 0.5, np.ones((kw, kw)))
    inner_line = (ndimage.binary_erosion(m > 0.5, np.ones((2 * int(4.2 * S) + 1,) * 2))
                  & ~ndimage.binary_erosion(m > 0.5, np.ones((2 * int(5.4 * S) + 1,) * 2)))
    rgb[outer] = rgb[outer] * 0.15 + np.array([26, 22, 20], np.float32) * 0.85
    rgb[inner_line] *= 0.72
    # a whisper of film grain so the plate is not a flat vector fill
    rng = np.random.default_rng(11)
    grain = rng.normal(0.0, 1.6, (H, H, 1)).astype(np.float32)
    rgb = np.clip(rgb + grain * (m > 0.5)[..., None], 0, 255)

    canv = _finish(rgb, m)
    if alpha_sh.max() > 0:
        a512 = np.asarray(Image.fromarray((np.clip(alpha_sh, 0, 1) * 255).astype(np.uint8))
                          .resize((CANVAS, CANVAS), Image.LANCZOS), np.float32) / 255.0
        shadow = Image.new("RGBA", (CANVAS, CANVAS), (18, 16, 14, 0))
        shadow.putalpha(Image.fromarray((a512 * 255).astype(np.uint8), "L"))
        canv = Image.alpha_composite(shadow, canv)
    canv, qc = _place_and_qc(canv)
    entry = dict(
        id=cfg["id"], era="any", category="figure", ko=cfg["ko"],
        file=f"assets_docu/{cfg['id']}.png", canvas=[CANVAS, CANVAS],
        anchor=[GROUND_X, GROUND_Y], foot=[GROUND_X, GROUND_Y],
        pivot=[GROUND_X, GROUND_Y], pivot_mode="foot",
        base=0, style="docu", view="front (orthographic front elevation)", view_deg=0,
        bbox=qc["bbox"], size=qc["size"], figure_h=qc["size"][1],
        plate="octagonal portrait plate — hairline edge, bevel, bottom name bar, drop shadow",
        portrait_slot="empty (no portrait generated — a licensed photograph is required)",
        use=cfg["use"],
        source="drawn in docu_pack6.build_medallion (vector, 4× supersample)",
        license="Generated for this workspace — no third-party asset licence", qc=qc,
    )
    return canv, entry


# -------------------------------------------------------------------- AI sprites
def prompt_for(spec: dict) -> str:
    return f"{STYLE} — {spec['prompt']}."


def _colours_outside(rgb: np.ndarray, al: np.ndarray) -> np.ndarray:
    core = al > 0.35
    if not core.any():
        return rgb
    _, (iy, ix) = ndimage.distance_transform_edt(~core, return_indices=True)
    return rgb[iy, ix]


def _surface_finish(sprite: Image.Image, strength: float = 1.0) -> Image.Image:
    """사진 소재에 다큐 톤을 입힌다 — 대비, 상단광, 접지 음영.

    AI 소재는 밋밋하고 테두리가 배경과 붙는다(Coggnize 프롭은 또렷한 그림자와
    림을 갖는다). 그래서 ① 대비 +8% ② 위에서 내리쬐는 미세한 그라디언트
    ③ 테두리 1px 어둡게(앰비언트 오클루전) ④ 살짝 채도 −4% 를 적용한다.
    """
    arr = np.asarray(sprite).astype(np.float32)
    rgb, al = arr[..., :3], arr[..., 3] / 255.0
    h, w = al.shape
    # AI 소재의 옅은 잔여 알파(마젠타 판 끝)는 지도 위에서 '사각 박스'로 보인다
    al = np.where(al < 0.12, 0.0, np.clip((al - 0.12) / 0.86, 0.0, 1.0))
    # 대비 + 채도
    lum = (0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2])[..., None]
    rgb = lum + (rgb - lum) * (1.0 - 0.05 * strength)
    rgb = (rgb - 128.0) * (1.0 + 0.10 * strength) + 128.0
    # 상단광 (위가 조금 밝고 아래가 어둡다)
    grad = np.linspace(1.045, 0.955, h, dtype=np.float32)[:, None, None]
    rgb = rgb * grad
    # 테두리 어둡게
    solid = al > 0.35
    edge = solid & ~ndimage.binary_erosion(solid, np.ones((3, 3)))
    soft = ndimage.gaussian_filter(edge.astype(np.float32), 0.8)[..., None]
    rgb = rgb * (1.0 - 0.22 * soft * strength)
    # 대비를 올리면 마젠타 키의 미세 잔여가 살아난다 — 색상환에서 한 번 더 깎는다
    rgb, _ = crush_violet(np.clip(rgb, 0, 255), keep=0.10)
    rgb = despill(rgb, floor=2.0)
    out = np.dstack([np.clip(rgb, 0, 255), al * 255.0]).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def build_sprite(spec: dict, qc_only=False) -> tuple[Image.Image, dict]:
    src = RAW / f"{spec['id']}.png"
    if not src.exists():
        raise FileNotFoundError(src)
    rgba, key = matte(Image.open(src).convert("RGB"))
    bb = rgba.getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox()
    if not bb:
        raise RuntimeError(f"{spec['id']}: empty matte")
    sprite = rgba.crop(bb)

    fit = spec["fit"]
    if spec.get("aspect"):                      # plan rectangle with a fixed real aspect
        w = fit
        h = int(round(fit / spec["aspect"]))
        sprite = sprite.resize((w, h), Image.LANCZOS)
    else:
        s = min(fit / max(sprite.width, sprite.height),
                (GROUND_Y - 10) / sprite.height,
                (CANVAS - 20) / sprite.width)
        w = max(1, int(round(sprite.width * s)))
        h = max(1, int(round(sprite.height * s)))
        sprite = clean_resize(sprite, (w, h))

    sprite = defringe(sprite)
    _st = 0.55 if spec["category"] == "cutout" else (
        1.0 if spec["category"] in ("air", "landmark", "military", "naval", "tech") else 0.6)
    sprite = _surface_finish(sprite, _st)
    arr = np.asarray(sprite).astype(np.float32)
    arr[..., :3] = _colours_outside(arr[..., :3], arr[..., 3] / 255.0)
    sprite = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")

    canv = Image.new("RGBA", (CANVAS, CANVAS), (0, 0, 0, 0))
    canv.alpha_composite(sprite, (int(round(GROUND_X - w / 2)), GROUND_Y - h))
    canv, qc = _place_and_qc(canv)

    entry = dict(
        id=spec["id"], era=spec["era"], category=spec["category"], ko=spec["ko"],
        fit=fit, file=f"assets_docu/{spec['id']}.png", canvas=[CANVAS, CANVAS],
        anchor=[GROUND_X, GROUND_Y], foot=[GROUND_X, GROUND_Y],
        pivot=[GROUND_X, GROUND_Y], pivot_mode="foot",
        base=0, style="docu", view="top-down 90°", view_deg=90,
        bbox=qc["bbox"], size=qc["size"], figure_h=qc["size"][1],
        use=spec["use"], prompt=prompt_for(spec), raw=f"assets_docu/raw/{spec['id']}.png",
        source=SKY, license=LIC, qc=qc,
    )
    if spec["category"] == "air":
        entry["heading"] = "+X (nose to the right)"
    if spec["kind"] == "plan":
        fp = spec["footprint_m"]
        cmp_m = spec["compare_size_m"]
        drawn_w, drawn_h = qc["size"]
        drawn_axis = drawn_w if spec.get("aspect") else max(drawn_w, drawn_h)
        entry.update(
            scale_group="size_compare", compare_axis="footprint",
            real_height_m=spec["real_height_m"],
            footprint_m=list(fp), compare_size_m=cmp_m,
            px_per_m=round(drawn_axis / cmp_m, 4),
            ratio_vs_field=round(cmp_m / 105.0, 4),
            px_per_m_basis=spec["source_note"],
            aspect_drawn=round(drawn_w / drawn_h, 4),
            aspect_real=round(fp[0] / fp[1], 4),
        )
    if not qc_only:
        canv.save(SPR / f"{spec['id']}.png", optimize=True)
    return canv, entry


def _place_and_qc(canv: Image.Image) -> tuple[Image.Image, dict]:
    """Snap to the bank convention (foot 488, centre 256) and measure it."""
    m0 = measure(canv)
    dx = int(round(GROUND_X - m0["center_x"]))
    dy = int(round(GROUND_Y - m0["baseline"]))
    if m0["bbox"][1] + dy < 0:
        dy -= m0["bbox"][1] + dy
    canv = shift_image(canv, dx, dy)
    m = measure(canv)
    qc = sprite_qc(canv)
    qc.update(measured_foot_y=m["baseline"], measured_foot_x=round(m["center_x"], 1),
              center_err_px=round(abs(m["center_x"] - GROUND_X), 2),
              ground_hint_y=m["ground_hint_y"], bbox=m["bbox"], size=m["size"])
    return canv, qc


# ---------------------------------------------------------------- drawn groups
PINS = [
    dict(id="marker_pin_red_docu", ko="빨강 90° 지도 핀", fit=300,
         body=ACCENT, inner=CREAM, colour_ko="액센트 빨강 (228,68,52)",
         use="주 표적·핵심 거점 표시 — 꼭짓점이 좌표에 닿는다"),
    dict(id="marker_pin_white_docu", ko="크림 90° 지도 핀", fit=300,
         body=CREAM, inner=(92, 88, 80), rim=0.70, colour_ko="크림/흰색 (248,244,230)",
         use="보조 거점·중립 표시 — 꼭짓점이 좌표에 닿는다"),
]
DOTS = [
    dict(id="marker_dot_docu", ko="작은 점 마커(90° 원판)", fit=104,
         body=(146, 44, 44), colour_ko="무광 암적색 (146,44,44)",
         use="소규모 지점·다수 점 표시"),
]
MEDALLIONS = [
    dict(id="medallion_plate_red_docu", ko="메달리온 빈 판 — 빨강", w=320, h=432,
         corner=44, pad=26, body=(126, 34, 30),
         use="인물 메달리온 카드의 빈 슬롯 — 라이선스 사진이 올 때만 초상을 넣는다"),
    dict(id="medallion_plate_blue_docu", ko="메달리온 빈 판 — 파랑", w=320, h=432,
         corner=44, pad=26, body=(34, 48, 78),
         use="인물 메달리온 카드의 빈 슬롯 — 라이선스 사진이 올 때만 초상을 넣는다"),
]


def gen_missing() -> None:
    for spec in SPECS:
        p = RAW / f"{spec['id']}.png"
        if p.exists():
            print(f"  = {p.name} (exists)")
            continue
        print(f"  + {p.name}")
        subprocess.run(["images", prompt_for(spec), "--out", str(p)], check=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--id", default="")
    ap.add_argument("--gen", action="store_true")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()

    RAW.mkdir(parents=True, exist_ok=True)
    if a.gen:
        gen_missing()
        if not a.id:
            return

    entries, bad = [], []

    def emit(e, canv):
        entries.append(e)
        ok = e["qc"].get("halo_ok") and e["qc"].get("measured_foot_y") == GROUND_Y
        print(f"  {'OK ' if ok else 'BAD'} {e['id']:36s} {e['size'] if 'size' in e else e['qc']['size']} "
              f"halo={e['qc']['halo_ratio']:.4f} foot={e['qc']['measured_foot_y']} "
              f"cx={e['qc']['measured_foot_x']}")
        if not ok:
            bad.append(e["id"])

    for cfg in PINS + DOTS:
        if a.id and cfg["id"] != a.id:
            continue
        if a.id == cfg["id"] or not a.id:
            canv, e = build_pin(cfg) if cfg in PINS else build_dot(cfg)
            if not a.check:
                canv.save(SPR / f"{cfg['id']}.png", optimize=True)
            emit(e, canv)

    for cfg in MEDALLIONS:
        if a.id and cfg["id"] != a.id:
            continue
        canv, e = build_medallion(cfg)
        if not a.check:
            canv.save(SPR / f"{cfg['id']}.png", optimize=True)
        emit(e, canv)

    for spec in SPECS:
        if a.id and spec["id"] != a.id:
            continue
        if not (RAW / f"{spec['id']}.png").exists():
            print(f"  ! missing raw {spec['id']}")
            continue
        canv, e = build_sprite(spec, a.check)
        emit(e, canv)

    print(f"\nbuilt {len(entries)} · failures {bad}")
    if a.check:
        sys.exit(2 if bad else 0)

    rep = merge_entries(entries)
    print(f"manifest: {rep['total']} assets (+{len(rep['added'])} new, "
          f"{len(rep['replaced'])} replaced)")
    (HERE / "out_docu").mkdir(exist_ok=True)
    (HERE / "out_docu" / "docu_pack6_qc.json").write_text(json.dumps(
        dict(ids=[e["id"] for e in entries], style_tokens=TOK, manifest=rep),
        ensure_ascii=False, indent=1), encoding="utf-8")
    if bad:
        sys.exit(2)


if __name__ == "__main__":
    main()
