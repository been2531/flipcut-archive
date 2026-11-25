#!/usr/bin/env python3
"""Full-length (70-100s) GGT-style test episode: Red Sea / Bab el-Mandeb shipping crisis.

modern_geo playlist, ONE event per episode, 15 narration beats. Uses:
  * geoglobetales_presets.json camera_policy (event-bound planner, measured bounds incl. glide bound)
  * multi_plate.PlateStack (global z4 fallback + borderless z6/z7/z8 LOD plates; zero edge smearing)
  * vector_borders.VectorBorderLayer (2x supersampled shift=4 screen-space AA borders; zero shimmer)
  * vendored photoreal top-down ship & wake sprites + ocean texture (assets/)
  * render_event_test helpers (edge-tts narration trimmed to word boundaries, SFX mix, stroked type)
  * captions wrapped to rules.yaml motion_strip_qc.subtitle_max_width_px (848px)

  python3 render_full_episode.py --plates-dir <dir with *_dem_z*.json> [--dry-run]
Outputs <out>.mp4 + .camera_qc.json + .narration_meta.json + .border_qc.json + .scene_types.json
"""
from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
import yaml
from PIL import Image, ImageDraw, ImageFilter
from shapely.geometry import Polygon, shape

HERE = Path(__file__).resolve().parent
ASSETS_DIR = HERE / "assets"
sys.path.insert(0, str(HERE))
import ggt_env as GE  # noqa: E402
import camera_planner as CP  # noqa: E402
import multi_plate as MP  # noqa: E402
import vector_borders as VB  # noqa: E402
import render_event_test as R  # noqa: E402
import docu_bank as DB  # noqa: E402

W, H, FPS = R.W, R.H, R.FPS
YELLOW, WHITE, RED = R.YELLOW, R.WHITE, (228, 68, 52, 245)
RULES = yaml.safe_load((HERE / "rules.yaml").read_text())
SUB_MAX_W = float(RULES["motion_strip_qc"]["subtitle_max_width_px"])

# ----- geography (lon, lat) -----
BAB = (43.40, 12.58)
SUEZ = (32.55, 30.00)
ASIA_ROUTE = [[72.0, 9.0], [60.0, 12.5], [51.0, 12.6], [45.0, 12.0], BAB, [41.5, 15.8], [39.0, 20.0], [36.5, 24.0],
              [33.8, 27.6], SUEZ, [31.6, 31.9], [26.0, 34.2], [16.0, 36.6], [6.0, 37.6]]
CAPE_ROUTE = [[60.0, 12.5], [55.5, 9.2], [50.0, 2.0], [44.2, -7.5], [42.0, -18.0], [36.5, -30.5], [27.0, -36.2],
              [18.4, -35.6], [12.0, -28.0], [5.0, -10.0], [-12.0, 6.0], [-19.0, 20.0], [-14.5, 33.0], [-10.5, 39.0], [-6.0, 36.2]]
# Detailed northwest Yemen highland + Red Sea coast control zone (feathered when baked onto plates)
HOUTHI_ZONE = Polygon([
    (42.3, 17.5), (43.8, 17.6), (44.8, 17.3), (45.2, 16.4), (45.3, 15.4),
    (44.9, 14.5), (44.5, 13.8), (43.9, 13.2), (43.35, 12.75), (43.1, 13.3),
    (42.85, 14.4), (42.65, 15.5), (42.5, 16.6),
])
STRAIT_LINE = [(43.33, 12.47), (43.47, 12.70)]   # Ras Siyyan (Djibouti) -> Ras Menheli (Yemen), ~29 km
ATTACKS = [(42.0, 14.9), (42.9, 13.4), (43.6, 12.35), (44.6, 12.15), (41.4, 15.9)]
# Inland Yemen / Houthi launch points paired with ATTACKS (east of the shipping lane)
ARROW_ORIGINS = [(44.3, 15.5), (44.6, 14.0), (44.8, 13.0), (45.2, 12.6), (43.8, 16.2)]
YEMEN_FLAG = (46.8, 15.5)
ISRAEL_FLAG = (35.0, 31.4)
IRAN_FLAG = (53.0, 28.8)
HOUTHI_PIN = (44.0, 15.6)

LINES = [
    ("hook_3step_pullout", "Twelve percent of all world trade squeezes through one narrow gap at the bottom of the Red Sea."),
    ("route_or_corridor", "Ships coming from Asia sail north through the Red Sea, then the Suez Canal, and on into the Mediterranean toward Europe."),
    ("comparison_or_reveal", "In 2023, a record 26,434 ships made that crossing."),
    ("comparison_or_reveal", "Around thirty percent of all the world's container traffic passes through this one corridor."),
    ("territory_shift", "But the southern gate, Bab el-Mandeb, sits right next to Yemen, and Yemen's northwest is controlled by the Houthis."),
    ("battle_or_chokepoint_flash", "In November 2023, the Houthis began firing missiles and drones at merchant ships passing through the strait."),
    ("battle_or_chokepoint_flash", "One car carrier, the Galaxy Leader, was even hijacked by helicopter and taken to the Yemeni coast."),
    ("comparison_or_reveal", "At its narrowest, Bab el-Mandeb is only about 30 kilometers wide, so there was nowhere to hide."),
    ("route_or_corridor", "Insurers raised their prices, and the biggest shipping lines pulled their vessels out of the Red Sea."),
    ("route_or_corridor", "Instead, they sailed all the way around Africa, past the Cape of Good Hope."),
    ("comparison_or_reveal", "That detour adds roughly 6,000 kilometers and up to two weeks to every single voyage."),
    ("comparison_or_reveal", "Container rates from Asia to Europe more than tripled in just a few weeks."),
    ("comparison_or_reveal", "By 2024, Suez Canal traffic had collapsed by half, to just 13,213 ships."),
    ("territory_shift", "For Egypt, it was a disaster. Canal revenue fell from over ten billion dollars to about four billion."),
    ("ending_payoff", "One strait, thirty kilometers wide, managed to push a huge share of world trade all the way around a continent."),
]
GAPS = [0.30, 0.28, 0.30, 0.28, 0.28, 0.30, 0.28, 0.30, 0.28, 0.30, 0.28, 0.30, 0.28, 0.32, 0.40]
ORDER = ["b01_hook", "b02_route", "b03_record", "b03b_share", "b04_houthis", "b05_attacks", "b05b_galaxy", "b06_30km",
         "b07_pullout_lines", "b08_cape", "b09_detour", "b09b_rates", "b10_collapse", "b11_egypt", "b12_ending"]
GALAXY = (42.2, 15.0)


def bb(c, half_w, half_h=None):
    half_h = half_w if half_h is None else half_h
    return [c[0] - half_w, c[1] - half_h, c[0] + half_w, c[1] + half_h]


def shrink(b, f=0.86):
    cx, cy, hw, hh = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2, (b[2] - b[0]) / 2 * f, (b[3] - b[1]) / 2 * f
    return [cx - hw, cy - hh, cx + hw, cy + hh]


def build_scene_spec(bs: list[float], be: list[float]) -> dict:
    """Camera events bound to narration timing (TTS word boundaries), never fixed timers."""
    I = {k: i for i, k in enumerate(ORDER)}

    def mid(k, f):
        i = I[k]
        return bs[i] + (be[i] - bs[i]) * f

    def t0(k):
        return 0.0 if I[k] == 0 else be[I[k] - 1]

    def t1(k):
        return be[I[k]]

    def beat(k, labels, events, focus=None, settle=None, pad=0.3, **kw):
        d = {"beat_id": k, "t_start": t0(k), "t_end": t1(k), "labels": [{"text": x, "y_frac": 0.4} for x in labels], "events": events}
        if focus:
            d["focus_bbox"] = focus
        if settle:
            d["settle_bbox"], d["settle_pad_frac"] = settle, pad
        d.update(kw)
        return d

    def hold(k, f, txt, s=1.0):
        return {"type": "number_label", "t_appear": mid(k, f), "hold_for_read_s": s, "text": txt}

    def go(k, ta, tb, box, pad=0.3, min_span=8.0, kind="territory_focus"):
        return {"type": kind, "t": ta, "t_arrive": tb, "bbox": box, "pad_frac": pad, "min_span_deg": min_span}

    B = []
    k = "b01_hook"   # 3-step pullout from the strait
    B.append(beat(k, ["BAB EL-MANDEB", "12%"], [
        go(k, 0.20, 0.95, bb((41.5, 14.5), 5.5, 6.5), 0.25, 13.0),
        go(k, 0.95, 1.75, bb((40.0, 17.0), 11.0, 12.0), 0.2, 24.0),
        go(k, 1.75, 2.75, bb((38.0, 19.0), 19.0, 20.0), 0.15, 40.0),
        hold(k, 0.55, "12%", 1.1)], focus=bb(BAB, 3.2), start_pad_frac=0.3,
        settle=bb((38.0, 19.0), 16.5, 17.5), pad=0.15))
    k = "b02_route"
    rb = [28.0, 10.0, 52.0, 34.0]
    B.append(beat(k, ["RED SEA", "SUEZ CANAL", "EUROPE"], [
        {"type": "route_follow", "t0": t0(k) + 0.15, "t1": mid(k, 0.56), "waypoints": [list(p) for p in ASIA_ROUTE[3:11]],
         "span_deg_start": 24.0, "span_deg_end": 26.0},
        hold(k, 0.58, "suez", 0.6),
        go(k, mid(k, 0.58) + 0.6, mid(k, 0.97), [8.0, 26.0, 36.0, 42.0], 0.2, 30.0)]))
    k = "b03_record"
    B.append(beat(k, ["SUEZ CANAL", "26,434"], [go(k, t0(k), mid(k, 0.42), bb(SUEZ, 3.0), 0.3, 9.0, "chokepoint_focus"),
                                                hold(k, 0.45, "26,434", 1.1)], settle=shrink(bb(SUEZ, 3.0))))
    k = "b03b_share"
    B.append(beat(k, ["RED SEA", "30%"], [go(k, t0(k), mid(k, 0.4), rb, 0.15, 24.0), hold(k, 0.45, "30%", 1.1)], settle=shrink(rb, 0.88), pad=0.15))
    k = "b04_houthis"
    yb = [41.0, 11.5, 49.0, 18.5]
    B.append(beat(k, ["YEMEN", "HOUTHIS", "BAB EL-MANDEB"], [go(k, t0(k), mid(k, 0.4), yb, 0.25, 12.0),
                                                           hold(k, 0.62, "HOUTHIS", 1.0)], settle=shrink(yb)))
    k = "b05_attacks"
    ab = [40.0, 11.0, 46.0, 17.0]
    B.append(beat(k, ["NOV 2023"], [go(k, t0(k), mid(k, 0.3), ab, 0.3, 11.0, "chokepoint_focus"), hold(k, 0.33, "NOV 2023", 1.0)],
                  settle=shrink(ab)))
    k = "b05b_galaxy"
    gb = bb(GALAXY, 3.0)
    B.append(beat(k, ["GALAXY LEADER"], [go(k, t0(k), mid(k, 0.35), gb, 0.3, 9.5, "chokepoint_focus"), hold(k, 0.4, "GALAXY LEADER", 1.0)],
                  settle=shrink(gb)))
    k = "b06_30km"
    sb = bb((43.5, 12.7), 2.0)
    B.append(beat(k, ["30 km", "DJIBOUTI", "YEMEN"], [go(k, t0(k), mid(k, 0.38), sb, 0.3, 8.5, "chokepoint_focus"),
                                                     hold(k, 0.42, "30 km", 1.2)], settle=shrink(sb)))
    k = "b07_pullout_lines"
    pb = [30.0, 10.0, 47.0, 32.0]
    B.append(beat(k, ["RED SEA"], [go(k, t0(k), mid(k, 0.42), pb, 0.2, 24.0), hold(k, 0.5, "route_red", 1.0)], settle=shrink(pb, 0.88), pad=0.2))
    k = "b08_cape"
    # Break the 4.4s glide cleanly with a brief mid-voyage read hold on "AFRICA" -> "CAPE OF GOOD HOPE"
    B.append(beat(k, ["CAPE OF GOOD HOPE", "AFRICA"], [
        {"type": "route_follow", "t0": t0(k) + 0.12, "t1": mid(k, 0.44), "waypoints": [list(p) for p in CAPE_ROUTE[:5]],
         "span_deg_start": 44.0, "span_deg_end": 48.0},
        hold(k, 0.40, "africa_mid", 0.65),
        {"type": "route_follow", "t0": mid(k, 0.40) + 0.65, "t1": mid(k, 0.85), "waypoints": [list(p) for p in CAPE_ROUTE[4:9]],
         "span_deg_start": 48.0, "span_deg_end": 50.0},
        hold(k, 0.85, "cape", 0.55)]))
    k = "b09_detour"
    db = [-24.0, -38.0, 64.0, 44.0]
    B.append(beat(k, ["+6,000 km"], [go(k, t0(k), mid(k, 0.4), db, 0.05, 84.0), hold(k, 0.42, "+6,000 km", 1.2)],
                  settle=shrink(db, 0.9), pad=0.05))
    k = "b09b_rates"
    rtb = [-12.0, -6.0, 76.0, 52.0]
    B.append(beat(k, ["x3"], [go(k, t0(k), mid(k, 0.4), rtb, 0.05, 80.0), hold(k, 0.45, "x3", 1.1)], settle=shrink(rtb, 0.88), pad=0.05))
    k = "b10_collapse"
    B.append(beat(k, ["SUEZ CANAL", "-50%"], [go(k, t0(k), mid(k, 0.45), bb(SUEZ, 3.2), 0.3, 9.5, "chokepoint_focus"),
                                              hold(k, 0.5, "-50%", 1.1)], settle=shrink(bb(SUEZ, 3.2))))
    k = "b11_egypt"
    eb = [24.5, 21.5, 36.5, 32.0]
    B.append(beat(k, ["EGYPT", "$4.0B"], [go(k, t0(k), mid(k, 0.35), eb, 0.25, 15.0), hold(k, 0.55, "$4.0B", 1.2)], settle=shrink(eb)))
    k = "b12_ending"
    B.append(beat(k, ["BAB EL-MANDEB"], [go(k, t0(k), mid(k, 0.28), [36.0, 9.0, 48.0, 22.0], 0.25, 16.0),
                                         hold(k, 0.28, "bab", 0.6),
                                         go(k, mid(k, 0.28) + 0.6, mid(k, 0.97), [-20.0, -38.0, 64.0, 44.0], 0.05, 84.0)]))
    return {"episode_id": "full_redsea_bab_el_mandeb", "playlist": "modern_geo", "beats": B}


def caption_chunks(words: list[dict], f_cap, max_w: float, max_words: int = 4, space: float = 14.0) -> list[list[dict]]:
    """Greedy 1-line chunks: <= max_words and ink width (incl. 3px stroke) <= max_w."""
    d = ImageDraw.Draw(Image.new("L", (8, 8)))
    chunks, cur, cur_w = [], [], 0.0
    for w in words:
        ww = d.textlength(w["text"], font=f_cap)
        add = ww + (space if cur else 0.0)
        if cur and (len(cur) >= max_words or cur_w + add + 6 > max_w):
            chunks.append(cur)
            cur, cur_w = [], 0.0
            add = ww
        cur.append(w)
        cur_w += add
    if cur:
        chunks.append(cur)
    return chunks


def draw_captions(ov, chunks, t_local, f_cap, space=14.0):
    if not chunks:
        return
    active = chunks[-1]
    for ch in chunks:
        if t_local <= ch[-1]["t0"] + ch[-1]["dur"] + 0.18:
            active = ch
            break
    d = ImageDraw.Draw(Image.new("L", (8, 8)))
    widths = [d.textlength(w["text"], font=f_cap) for w in active]
    total = sum(widths) + space * (len(active) - 1)
    asc, _ = f_cap.getmetrics()
    y_base = float(R.CAPTION_CENTER_Y) + asc * 0.42
    x = (W - total) * 0.5
    for w, ww in zip(active, widths):
        on = w["t0"] <= t_local <= w["t0"] + w["dur"] + 0.14
        R.draw_stroked_text(ov, (x, y_base), w["text"], f_cap, fill=YELLOW if on else WHITE, stroke_px=3, shadow_r=5,
                            shadow_off=(2, 3), anchor="ls")
        x += ww + space


def load_country(gj: dict, name: str):
    return [shape(f["geometry"]) for f in gj["features"] if (f["properties"].get("name") or "") == name]


def rings_of(geom) -> list[list[tuple[float, float]]]:
    polys = list(geom.geoms) if geom.geom_type == "MultiPolygon" else [geom]
    return [list(p.exterior.coords) for p in polys if not p.is_empty]


def dashed(d, pts, on=24.0, off=16.0, fill=(255, 201, 60, 235), width=7):
    """Screen-space dashes: constant dash length at any zoom (no dash 'scale pop')."""
    carry, drawing = 0.0, True
    for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
        seg = math.hypot(x1 - x0, y1 - y0)
        if seg < 1e-4:
            continue
        pos = 0.0
        while pos < seg:
            lim = (on if drawing else off) - carry
            step = min(lim, seg - pos)
            if drawing and step > 0:
                a, b = pos / seg, (pos + step) / seg
                d.line([(x0 + (x1 - x0) * a, y0 + (y1 - y0) * a), (x0 + (x1 - x0) * b, y0 + (y1 - y0) * b)], fill=fill, width=width)
            pos += step
            carry += step
            if carry >= (on if drawing else off) - 1e-6:
                carry, drawing = 0.0, not drawing


def draw_arrowhead(d: ImageDraw.ImageDraw, pts: list[tuple[float, float]], fill: tuple, outline: tuple, size: float = 16.0):
    if len(pts) < 2:
        return
    p0, p1 = pts[-2], pts[-1]
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    if dx * dx + dy * dy < 1e-4 and len(pts) >= 3:
        p0 = pts[-3]
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    ang = math.atan2(dy, dx)
    ca, sa = math.cos(ang), math.sin(ang)
    tip = (p1[0] + ca * size * 0.55, p1[1] + sa * size * 0.55)
    b1 = (p1[0] - ca * size * 0.7 - sa * size * 0.55, p1[1] - sa * size * 0.7 + ca * size * 0.55)
    b2 = (p1[0] - ca * size * 0.7 + sa * size * 0.55, p1[1] - sa * size * 0.7 - ca * size * 0.55)
    d.polygon([tip, b1, b2], fill=fill, outline=outline)


def load_ship_sprites() -> dict[str, Image.Image]:
    """Load vendored top-down photoreal ship & wake RGBA assets (+X bow convention)."""
    def prep(fn: str) -> Image.Image:
        im = Image.open(ASSETS_DIR / fn).convert("RGBA")
        # Gently calm saturation toward documentary tone
        arr = np.asarray(im, dtype=np.float32)
        hsv = cv2.cvtColor(arr[:, :, :3].astype(np.uint8), cv2.COLOR_RGB2HSV).astype(np.float32)
        hsv[:, :, 1] *= 0.88
        arr[:, :, :3] = cv2.cvtColor(np.clip(hsv, 0, 255).astype(np.uint8), cv2.COLOR_HSV2RGB)
        return Image.fromarray(arr.astype(np.uint8), "RGBA")

    return {
        "container": prep("container_neopanamax_photoreal_3d.png"),
        "tanker": prep("tanker_vlcc_photoreal_3d.png"),
        "wake": Image.open(ASSETS_DIR / "wake_photoreal_matte.png").convert("RGBA"),
    }


def paste_ship_with_wake(
    ov: Image.Image,
    x: float,
    y: float,
    angle_rad: float,
    length_px: float,
    ship_im: Image.Image,
    wake_im: Image.Image | None = None,
    with_wake: bool = True,
    wake_alpha: float = 0.62,
):
    """Composite top-down photoreal ship + trailing Kelvin V-wake + soft world-fixed drop shadow."""
    deg = -math.degrees(angle_rad)  # PIL rotate is CCW; screen Y is downward
    ca, sa = math.cos(angle_rad), math.sin(angle_rad)

    if with_wake and wake_im is not None:
        w_len = max(24, int(round(length_px * 2.35)))
        w_h = max(12, int(round(w_len * (wake_im.height / wake_im.width))))
        wk = wake_im.resize((w_len, w_h), Image.Resampling.LANCZOS)
        # Attenuate wake alpha so foam & turquoise wash sit naturally on ocean
        wk_arr = np.asarray(wk, dtype=np.float32)
        wk_arr[:, :, 3] *= wake_alpha
        wk = Image.fromarray(np.clip(wk_arr, 0, 255).astype(np.uint8), "RGBA")
        wk_rot = wk.rotate(deg, expand=True, resample=Image.Resampling.BICUBIC)
        # Wake apex is at +X edge; place apex near ship's bow (trailing behind stern)
        back_dist = length_px * 0.72
        wx = x - ca * back_dist
        wy = y - sa * back_dist
        ov.alpha_composite(wk_rot, (int(round(wx - wk_rot.width * 0.5)), int(round(wy - wk_rot.height * 0.5))))

    s_len = max(16, int(round(length_px)))
    s_h = max(8, int(round(s_len * (ship_im.height / ship_im.width))))
    sh = ship_im.resize((s_len, s_h), Image.Resampling.LANCZOS)
    sh_rot = sh.rotate(deg, expand=True, resample=Image.Resampling.BICUBIC)

    # Soft drop shadow under ship (screen-consistent direction, matching text shadows)
    alpha_mask = sh_rot.getchannel("A")
    shad = Image.new("RGBA", sh_rot.size, (8, 12, 16, 0))
    shad.putalpha(alpha_mask.point(lambda a: int(a * 0.42)))
    shad = shad.filter(ImageFilter.GaussianBlur(radius=4))
    px = int(round(x - sh_rot.width * 0.5))
    py = int(round(y - sh_rot.height * 0.5))
    ov.alpha_composite(shad, (px + 4, py + 6))
    ov.alpha_composite(sh_rot, (px, py))


def draw_attack_burst(ov: Image.Image, d: ImageDraw.ImageDraw, ax: float, ay: float, age: float):
    """Calm documentary smoke plume + warm ember core + crisp shockwave ring (no cartoon blobs)."""
    # Expanding red-orange shockwave ring
    if age < 0.85:
        rr = 14 + 58 * min(1.0, age / 0.55)
        al = int(220 * max(0.0, 1.0 - age / 0.85))
        if al > 0:
            d.ellipse((ax - rr, ay - rr, ax + rr, ay + rr), outline=(228, 76, 52, al), width=4)
    # Soft dark smoke plume drifting slightly NE
    smoke_al = int(155 * max(0.35, 1.0 - age / 5.0))
    for k, (ox, oy, r) in enumerate([(-4, -5, 15), (5, -10, 13), (-2, -14, 11)]):
        drift = min(14.0, age * 4.5)
        sx, sy = ax + ox + drift * 0.35, ay + oy - drift * 0.5
        d.ellipse((sx - r, sy - r, sx + r, sy + r), fill=(28, 28, 30, int(smoke_al * (0.85 - 0.15 * k))))
    # Warm ember center
    core_al = int(235 * max(0.55, 1.0 - age / 4.0))
    d.ellipse((ax - 8, ay - 8, ax + 8, ay + 8), fill=(224, 72, 46, core_al), outline=(14, 16, 20, 230), width=2)
    d.ellipse((ax - 3.5, ay - 3.5, ax + 3.5, ay + 3.5), fill=(252, 182, 86, core_al))


def blend_ocean_texture(frame_bgr: np.ndarray, ocean_tile_bgr: np.ndarray, lon: float, lat: float, span: float) -> np.ndarray:
    """Subtle world-anchored aerial ocean texture blended lightly onto sea pixels only."""
    # Sea detection on pure borderless DEM frame (blue/teal dominant over red)
    b = frame_bgr[:, :, 0].astype(np.int16)
    g = frame_bgr[:, :, 1].astype(np.int16)
    r = frame_bgr[:, :, 2].astype(np.int16)
    sea = ((b - r) >= 12) & ((g - r) >= 3)
    if not np.any(sea):
        return frame_bgr
    # World-Mercator-locked seamless ocean texture via subpixel remap (scales & pans cleanly, zero swim)
    th, tw = ocean_tile_bgr.shape[:2]
    alpha_zoom = 0.22 - 0.14 * max(0.0, min(1.0, (span - 10.0) / 55.0))
    if alpha_zoom <= 0.02:
        return frame_bgr
    cx = (lon + 180.0) / 360.0
    cy = MP.lat_to_merc_y(lat)
    s_norm = W / max(1e-6, span / 360.0)
    tile_merc = 14.0 / 360.0
    xs_m = np.mod((cx + (np.arange(W, dtype=np.float32) - W * 0.5) / s_norm) / tile_merc * tw, tw).astype(np.float32)
    ys_m = np.mod((cy + (np.arange(H, dtype=np.float32) - H * 0.5) / s_norm) / tile_merc * th, th).astype(np.float32)
    map_x = np.broadcast_to(xs_m[None, :], (H, W))
    map_y = np.broadcast_to(ys_m[:, None], (H, W))
    tex = cv2.remap(ocean_tile_bgr, map_x, map_y, interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP).astype(np.float32)
    # High-pass detail around tile mean so base bathymetry hue/luma stays intact
    delta = (tex - tex.mean(axis=(0, 1), keepdims=True)) * 0.75
    out = frame_bgr.astype(np.float32)
    sea_f = cv2.GaussianBlur(sea.astype(np.float32), (5, 5), 0)[..., None] * alpha_zoom
    out = out + delta * sea_f
    return np.clip(out, 0, 255).astype(np.uint8)


def caption_band_alpha() -> np.ndarray:
    """Per-row alpha factor for map overlays: 0.3 inside the caption band (feathered), else 1."""
    y = np.arange(H, dtype=np.float32)
    c0, c1, fe = R.CAPTION_CENTER_Y - 80, R.CAPTION_CENTER_Y + 70, 40.0
    inside = np.clip(np.minimum(y - (c0 - fe), (c1 + fe) - y) / fe, 0.0, 1.0)
    return (1.0 - 0.7 * inside)[:, None]


def ease(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--plates-dir", type=Path, default=GE.work_dir("flipcut_full_ep") / "dem_plate_v2")
    ap.add_argument("--out-mp4", type=Path, default=GE.out_dir() / "full_redsea_bab_el_mandeb_v4.mp4")
    ap.add_argument("--work-dir", type=Path, default=GE.work_dir("flipcut_full_ep"))
    ap.add_argument("--dry-run", action="store_true", help="narration + camera/border QC only, no frames")
    ap.add_argument("--voice", default="en-US-BrianNeural")
    ap.add_argument("--rate", default="+5%", help="+5%%: GGT overall ~180-190 WPM (+16%% measured 210.6 WPM overall)")
    args = ap.parse_args()
    args.out_mp4.parent.mkdir(parents=True, exist_ok=True)
    args.work_dir.mkdir(parents=True, exist_ok=True)
    stem = args.out_mp4.with_suffix("")

    presets = json.loads((HERE / "geoglobetales_presets.json").read_text())

    # 1. narration -> beat timing
    tts_dir = args.work_dir / "tts"
    tts_dir.mkdir(exist_ok=True)
    cache = tts_dir / "lines.json"
    texts = [t for _, t in LINES]
    if cache.exists() and json.loads(cache.read_text()).get("texts") == texts and json.loads(cache.read_text()).get("rate") == args.rate:
        infos = json.loads(cache.read_text())["infos"]
    else:
        print("[1/5] edge-tts narration ...", flush=True)
        infos = R.synthesize_narration(texts, tts_dir, voice=args.voice, rate=args.rate)
        cache.write_text(json.dumps({"texts": texts, "rate": args.rate, "infos": infos}))
    bs, be, t = [], [], 0.08
    for info, g in zip(infos, GAPS):
        bs.append(t)
        t += info["dur"] + g
        be.append(t)
    total = be[-1]
    words_abs = [{"text": w["text"], "t0": round(s + w["t0"], 4), "dur": round(w["dur"], 4)} for s, info in zip(bs, infos) for w in info["words"]]
    Path(f"{stem}.narration_meta.json").write_text(json.dumps({
        "voice": args.voice, "tts_rate": args.rate, "tts_rate_pct": R.parse_tts_rate_pct(args.rate), "total_dur_s": round(total, 4),
        "lines": texts, "beat_starts": [round(x, 4) for x in bs], "beat_ends": [round(x, 4) for x in be], "words": words_abs}, indent=1))
    print(f"   total {total:.2f}s, {len(words_abs)} words", flush=True)

    # 2. camera plan + QC
    spec = build_scene_spec(bs, be)
    plan = CP.build_event_camera_plan(spec, presets)
    cam_qc = CP.validate_plan(plan, spec, presets)
    Path(f"{stem}.camera_qc.json").write_text(json.dumps(cam_qc, indent=1))
    m = cam_qc["metrics"]
    print(f"[2/5] camera: passed={cam_qc['passed']} static={m['static_ratio']} zoom_p90={m['zoom_pct_s_p90']} pan_p90={m['pan_h_s_p90']} "
          f"longest_glide={m['longest_glide_s']} holds={m['holds_s']} viol={cam_qc['violations']} warn={cam_qc['warnings']}", flush=True)

    # scene-type duration check vs measured GGT ranges
    rng = RULES["scene_type_ranges"]
    st_rows = []
    for (stype, _), s0, s1 in zip(LINES, bs, be):
        p10, med, p90 = rng[stype]["duration_s"]
        d_s = s1 - s0
        st_rows.append({"type": stype, "dur_s": round(d_s, 2), "ggt_p10_med_p90": [p10, med, p90], "in_p10_p90": p10 <= d_s <= p90})
    Path(f"{stem}.scene_types.json").write_text(json.dumps(st_rows, indent=1))

    # 3. plates + border QC over the whole plan
    pj = sorted(args.plates_dir.glob("*_dem_z*.json"))
    stack = MP.PlateStack(pj)
    border = []
    lod_use = {}
    for fi in range(0, int(total * FPS), 3):
        lon, lat, span, _ = plan.evaluate(fi / FPS)
        parts = stack.lod_weights(lon, lat, span)
        bpx = sum(w * stack.border_px(p, span) for p, w in parts)
        border.append(bpx)
        k = max(parts, key=lambda x: x[1])[0]["name"]
        lod_use[k] = lod_use.get(k, 0) + 1
    bqc = MP.border_stroke_qc(border)
    lo_b, hi_b = MP.BORDER_PX_BOUNDS_1080
    bqc["out_of_bounds_t_s"] = [round(fi * 3 / FPS, 2) for fi, v in enumerate(border) if not (lo_b <= v <= hi_b)][:40]
    bqc["lod_frames_sampled"] = lod_use
    bqc["borders_mode"] = "screen_space_vector_aa_2x" if not stack.plates[0].get("borders_baked", True) else "baked_lod"
    Path(f"{stem}.border_qc.json").write_text(json.dumps(bqc, indent=1))
    print(f"[3/5] border stroke: {bqc}", flush=True)
    if args.dry_run:
        return

    # 4. audio
    sfx = [(0.05, "whoosh")]
    for i in range(1, len(bs)):
        sfx.append((bs[i] - 0.05, "whoosh"))
    for b in spec["beats"]:
        for ev in b["events"]:
            if ev["type"] == "number_label":
                sfx.append((ev["t_appear"], "thud" if ev["text"] not in ("route_red", "africa_mid") else "tick_pop"))
    for i, _ in enumerate(ATTACKS):
        sfx.append((bs[ORDER.index("b05_attacks")] + 1.0 + i * 0.45, "thud"))
    audio = args.work_dir / "audio_mix.wav"
    R.build_audio_track(infos, bs, sfx, total, args.work_dir, audio)

    # 5. frames + screen-space vector borders + vendored photoreal assets
    gj_paths = [
        args.plates_dir / "world_dem_z4_smoothed_borders.geojson",
        args.plates_dir / "africa_redsea_dem_z6_smoothed_borders.geojson",
    ]
    border_layer = VB.VectorBorderLayer(gj_paths)

    z6 = next(p for p in stack.plates if p["z"] == 6)
    gj_path = Path(z6["smoothed_borders_geojson"])
    if not gj_path.exists():
        gj_path = args.plates_dir / gj_path.name
    gj = json.loads(gj_path.read_text())
    yemen = load_country(gj, "Yemen")
    houthi = [g.intersection(HOUTHI_ZONE) for g in yemen]
    houthi_rings = [r for g in houthi for r in rings_of(g)]
    egypt = load_country(gj, "Egypt")
    stack.add_tint("houthi", houthi_rings, (44, 52, 188), 0.36, feather_px=18)
    stack.add_tint("egypt", [r for g in egypt for r in rings_of(g)], (56, 134, 162), 0.28, feather_px=14)

    sprites = load_ship_sprites()
    ocean_tile = cv2.imread(str(ASSETS_DIR / "ocean_photo_seamless.jpg"))
    bank = DB.DocuBank()

    asia_dense = R.smooth_catmull_rom([tuple(p) for p in ASIA_ROUTE], 14)
    cape_dense = R.smooth_catmull_rom([tuple(p) for p in CAPE_ROUTE], 14)
    yv, xv = np.mgrid[0:H, 0:W].astype(np.float32)
    # Gentler documentary vignette (min 0.78 instead of 0.68) matching GGT luma & ocean tone
    vig = np.clip(1.0 - 0.19 * np.clip(((xv - W / 2) / (W / 2)) ** 2 + ((yv - H * 0.44) / (H * 0.58)) ** 2 - 0.45, 0, 2), 0.78, 1.0)[..., None]
    f_num, f_unit = R.load_font(86, family="anton"), R.load_font(64, family="anton")
    f_lbl, f_cap = R.load_font(50, True, "inter"), R.load_font(64, True, "inter")
    chunks = [caption_chunks(info["words"], f_cap, SUB_MAX_W) for info in infos]
    num_t = {b["beat_id"]: next((e["t_appear"] for e in b["events"] if e["type"] == "number_label"), None) for b in spec["beats"]}
    route_ev = {b["beat_id"]: next((e for e in b["events"] if e["type"] == "route_follow"), None) for b in spec["beats"]}

    band_a = caption_band_alpha()
    n_frames = int(round(total * FPS))
    print(f"[5/5] rendering {n_frames} frames -> {args.out_mp4}", flush=True)
    ff = [GE.ffmpeg(), "-y", "-nostdin", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS),
          "-i", "-", "-i", str(audio), "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
          "-c:a", "aac", "-b:a", "192k", "-shortest", "-threads", "2", str(args.out_mp4)]
    proc = subprocess.Popen(ff, stdin=subprocess.PIPE)

    def beat_at(tt):
        i = 0
        for k, s in enumerate(bs):
            if tt >= s - 0.04:
                i = k
        return i

    for fi in range(n_frames):
        tt = fi / FPS
        lon, lat, span, _ = plan.evaluate(tt)
        bi = beat_at(tt)
        bid = ORDER[bi]
        I = ORDER.index
        tint, tw = None, 0.0
        if I("b04_houthis") <= bi <= I("b06_30km"):
            tint = "houthi"
            tw = ease((tt - (bs[bi] + (be[bi] - bs[bi]) * 0.5)) / 0.6) if bid == "b04_houthis" else 1.0
        elif bid == "b11_egypt":
            tint, tw = "egypt", ease((tt - bs[bi]) / 0.6)

        frame, _ = stack.render(lon, lat, span, tint, tw)
        if ocean_tile is not None:
            frame = blend_ocean_texture(frame, ocean_tile, lon, lat, span)
        frame = border_layer.render(frame, lon, lat, span)
        frame = np.clip(frame.astype(np.float32) * vig, 0, 255).astype(np.uint8)

        pil = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)).convert("RGBA")
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)

        def scr(p):
            return MP_screen(p, lon, lat, span)

        def dot(p, col=(255, 201, 60, 235), r=11):
            x, y = scr(p)
            d.ellipse((x - r, y - r, x + r, y + r), fill=col, outline=(12, 16, 20, 255), width=3)
            return x, y

        def label(p, txt, dx=0, dy=0):
            x, y = scr(p)
            if -100 < x < W + 100:
                R.draw_map_label(ov, x + dx, y + dy, txt, f_lbl)

        def shown(k):
            return num_t.get(k) is not None and tt >= num_t[k]

        def pin_at(p, kind="white", canvas_px=96):
            x, y = scr(p)
            aid = {"white": "marker_pin_white_docu", "red": "marker_pin_red_docu",
                   "dot": "marker_dot_docu"}[kind]
            bank.paste(ov, aid, x, y, canvas_px=canvas_px)

        def flag_at(p, aid, canvas_px=120):
            x, y = scr(p)
            bank.paste(ov, aid, x, y, canvas_px=canvas_px)

        # Subtle Houthi perimeter line on top of feathered tint
        if tint == "houthi" and tw > 0.1:
            al_h = int(165 * tw)
            for ring in houthi_rings:
                pts_h = [scr(p) for p in ring]
                if len(pts_h) >= 3:
                    d.line(pts_h, fill=(215, 58, 44, al_h), width=3, joint="curve")

        # --- routes ---
        if I("b02_route") <= bi <= I("b07_pullout_lines"):
            ev = route_ev["b02_route"]
            u = 1.0 if bid != "b02_route" else max(0.03, min(1.0, (tt - ev["t0"]) / max(0.1, ev["t1"] - ev["t0"])))
            n = max(2, int(round(u * len(asia_dense))))
            pts = [scr(p) for p in asia_dense[:n]]
            red = bid == "b07_pullout_lines" and tt >= num_t[bid] - 0.4
            fade = 1.0 - 0.55 * ease((tt - num_t[bid]) / 0.8) if bid == "b07_pullout_lines" else 1.0
            col_core = (RED[:3] + (int(240 * fade),)) if red else (255, 201, 60, 238)
            d.line(pts, fill=(10, 14, 18, int(215 * fade)), width=12, joint="curve")
            d.line(pts, fill=col_core, width=6, joint="curve")
            if bid == "b02_route" and len(pts) >= 2:
                ang = math.atan2(pts[-1][1] - pts[-2][1], pts[-1][0] - pts[-2][0])
                draw_arrowhead(d, pts, col_core, (10, 14, 18, 225), size=14.0)
                paste_ship_with_wake(ov, pts[-1][0], pts[-1][1], ang, 108.0, sprites["container"], sprites["wake"], with_wake=True)

        if bi >= I("b08_cape"):
            ev = route_ev["b08_cape"]
            u = 1.0 if bid != "b08_cape" else max(0.03, min(1.0, (tt - bs[bi] - 0.12) / max(0.1, (be[bi] - bs[bi]) * 0.78)))
            n = max(2, int(round(u * len(cape_dense))))
            pts = [scr(p) for p in cape_dense[:n]]
            dashed(d, pts, on=24.0, off=15.0, fill=(10, 14, 18, 175), width=11)
            dashed(d, pts, on=24.0, off=15.0, fill=(255, 201, 60, 238), width=6)
            if len(pts) >= 2 and bid == "b08_cape":
                ang = math.atan2(pts[-1][1] - pts[-2][1], pts[-1][0] - pts[-2][0])
                draw_arrowhead(d, pts, (255, 201, 60, 238), (10, 14, 18, 225), size=15.0)
                paste_ship_with_wake(ov, pts[-1][0], pts[-1][1], ang, 98.0, sprites["container"], sprites["wake"], with_wake=True)
            if bi >= I("b09_detour"):
                d.line([scr(p) for p in asia_dense], fill=(228, 68, 52, 130), width=5, joint="curve")

        # --- per-beat typography / effects (map-embedded, no boxes) ---
        if bid == "b01_hook":
            x, y = scr(BAB)
            r = 10 + 4 * math.sin(tt * 9)
            d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 201, 60, 235), outline=(12, 16, 20, 255), width=3)
            if tt < 1.2:
                R.draw_map_label(ov, x, y + 70, "BAB EL-MANDEB", f_lbl)
            if shown(bid):
                R.draw_map_number(ov, x, y - 150, "12%", "OF WORLD TRADE", f_num=f_num, f_unit=f_unit)
        elif bid == "b02_route":
            label((38.2, 21.0), "RED SEA")
            label((33.6, 30.6), "SUEZ CANAL", 60)
            label((16.0, 45.0), "EUROPE")
            flag_at(ISRAEL_FLAG, "flag_israel_docu", canvas_px=100)
            flag_at(IRAN_FLAG, "flag_iran_docu", canvas_px=100)
            pin_at(BAB, "white", canvas_px=88)
        elif bid in ("b03_record", "b10_collapse"):
            x, y = dot(SUEZ, (255, 201, 60, 235) if bid == "b03_record" else (228, 68, 52, 235))
            R.draw_map_label(ov, x + 10, y + 60, "SUEZ CANAL", f_lbl)
            pin_at(ISRAEL_FLAG, "white", canvas_px=80)
            flag_at((34.35, 31.55), "flag_israel_docu", canvas_px=110)
            if shown(bid):
                a, b2 = ("26,434", "SHIPS IN 2023") if bid == "b03_record" else ("-50%", "13,213 SHIPS")
                R.draw_map_number(ov, x, y - 150, a, b2, f_num=f_num, f_unit=f_unit)
        elif bid == "b03b_share":
            label((38.2, 21.0), "RED SEA")
            if shown(bid):
                x, y = scr((37.5, 22.5))
                R.draw_map_number(ov, x, y - 40, "30%", "OF CONTAINER TRAFFIC", f_num=f_num, f_unit=f_unit)
        elif bid == "b04_houthis":
            label((47.5, 15.6), "YEMEN")
            label(BAB, "BAB EL-MANDEB", -90, 95)
            flag_at(YEMEN_FLAG, "flag_yemen_docu", canvas_px=130)
            pin_at(HOUTHI_PIN, "red", canvas_px=108)
            pin_at(BAB, "white", canvas_px=92)
            if shown(bid):
                x, y = scr((44.0, 15.6))
                R.draw_map_number(ov, x, y, "HOUTHIS", None, fill_primary=WHITE, f_num=f_unit, f_unit=f_unit)
        elif bid == "b05_attacks":
            t_loc = tt - bs[bi]
            flag_at(YEMEN_FLAG, "flag_yemen_docu", canvas_px=120)
            pin_at(HOUTHI_PIN, "red", canvas_px=100)
            pin_at(BAB, "white", canvas_px=88)
            # Textured attack arrows from the Yemen coast toward each strike
            for i, a in enumerate(ATTACKS):
                ta = 1.0 + i * 0.45
                if t_loc >= ta - 0.28:
                    p0, p1 = scr(ARROW_ORIGINS[i]), scr(a)
                    fade = min(1.0, (t_loc - (ta - 0.28)) / 0.20)
                    bank.paste_arrow(ov, "red", p0[0], p0[1], p1[0], p1[1],
                                     shaft_px=14, alpha=fade, shorten=22)
            # Coalition warship west of the strait (foot on the waterline)
            wx, wy = scr((41.9, 15.35))
            bank.paste(ov, "unit_carrier_docu", wx, wy, canvas_px=236)
            for i, a in enumerate(ATTACKS):
                ta = 1.0 + i * 0.45
                if t_loc >= ta:
                    ax, ay = scr(a)
                    age = t_loc - ta
                    fade = min(1.0, age / 0.22)
                    # Incoming cruise-missile flight + FPV/suicide drones (foot-anchored, lifted)
                    bank.paste(ov, "unit_flying_missile_docu", ax - 8, ay + 6, canvas_px=188, alpha=fade, lift_px=28)
                    if age >= 0.12:
                        bank.paste(ov, "unit_fpv_drone_docu", ax + 36, ay - 18, canvas_px=156,
                                   alpha=min(1.0, (age - 0.12) / 0.22), lift_px=48)
                    # Centre-pivoted explosion, then oil smoke (hold last + short fade)
                    if age >= 0.35:
                        fx_id = "fx_explosion_medium_docu" if i in (0, 4) else "fx_explosion_small_docu"
                        bank.paste_fx(ov, fx_id, ax, ay, t_s=age - 0.35,
                                      canvas_px=200 if i in (0, 4) else 150, hold_last=True)
                    if age >= 0.62:
                        bank.paste_fx(ov, "fx_smoke_oil_docu", ax, ay, t_s=age - 0.62,
                                      canvas_px=210, alpha=0.88, hold_last=True)
            if shown(bid):
                x, y = scr((41.0, 16.4))
                R.draw_map_number(ov, x, y, "NOV 2023", None, fill_primary=WHITE, f_num=f_unit, f_unit=f_unit)
        elif bid == "b05b_galaxy":
            x, y = scr(GALAXY)
            t_loc = tt - bs[bi]
            rr = 28 + 12 * abs(math.sin(t_loc * 5))
            d.ellipse((x - rr, y - rr, x + rr, y + rr), outline=(235, 64, 48, 220), width=4)
            paste_ship_with_wake(ov, x, y, math.radians(-60 + min(1.0, t_loc / 3.0) * 70), 124.0,
                                 sprites["tanker"], sprites["wake"], with_wake=True, wake_alpha=0.45)
            wx, wy = scr((41.9, 15.35))
            bank.paste(ov, "unit_carrier_docu", wx, wy, canvas_px=220)
            flag_at(YEMEN_FLAG, "flag_yemen_docu", canvas_px=110)
            pin_at(HOUTHI_PIN, "red", canvas_px=92)
            if t_loc >= 0.4:
                bank.paste_fx(ov, "fx_smoke_dust_docu", x, y, t_s=t_loc - 0.4,
                              canvas_px=180, alpha=0.75, hold_last=True)
            if shown(bid):
                R.draw_map_number(ov, x - 40, y - 140, "GALAXY LEADER", "HIJACKED", fill_primary=WHITE, fill_secondary=(255, 201, 60, 255),
                                  f_num=f_unit, f_unit=R.load_font(50, family="anton"))
        elif bid == "b06_30km":
            a, b2 = scr(STRAIT_LINE[0]), scr(STRAIT_LINE[1])
            u = ease((tt - bs[bi]) / 1.2)
            e = (a[0] + (b2[0] - a[0]) * u, a[1] + (b2[1] - a[1]) * u)
            d.line([a, e], fill=(10, 14, 18, 230), width=10)
            d.line([a, e], fill=(255, 201, 60, 245), width=5)
            for q in (a, e):
                d.ellipse((q[0] - 7, q[1] - 7, q[0] + 7, q[1] + 7), fill=(255, 255, 255, 240), outline=(12, 16, 20, 255), width=2)
            label((42.6, 11.4), "DJIBOUTI")
            label((45.4, 14.4), "YEMEN")
            pin_at((42.6, 11.4), "white", canvas_px=88)
            pin_at((45.4, 14.4), "white", canvas_px=88)
            flag_at((46.3, 14.9), "flag_yemen_docu", canvas_px=110)
            if shown(bid):
                R.draw_map_number(ov, (a[0] + b2[0]) / 2 - 150, (a[1] + b2[1]) / 2 - 190, "30 km", "19 mi", f_num=f_num, f_unit=f_unit)
        elif bid == "b07_pullout_lines":
            label((38.2, 21.0), "RED SEA")
        elif bid == "b08_cape":
            if tt > bs[bi] + (be[bi] - bs[bi]) * 0.5:
                label((20.5, -36.6), "CAPE OF GOOD HOPE", 0, 30)
            label((20.0, 5.0), "AFRICA")
        elif bid == "b09_detour":
            if shown(bid):
                x, y = scr((10.0, -12.0))
                R.draw_map_number(ov, x, y, "+6,000 km", "3,700 mi", f_num=f_num, f_unit=f_unit)
        elif bid == "b09b_rates":
            label((14.0, 48.0), "EUROPE")
            if shown(bid):
                x, y = scr((35.0, 30.0))
                R.draw_map_number(ov, x, y, "x3", "SHIPPING RATES", f_num=f_num, f_unit=f_unit)
        elif bid == "b11_egypt":
            x, y = scr((29.5, 26.5))
            R.draw_map_label(ov, x, y + 80, "EGYPT", f_lbl)
            pin_at(ISRAEL_FLAG, "white", canvas_px=76)
            flag_at((34.35, 31.55), "flag_israel_docu", canvas_px=100)
            if shown(bid):
                R.draw_map_number(ov, x, y - 60, "$4.0B", "FROM $10.2B", f_num=f_num, f_unit=f_unit)
        elif bid == "b12_ending":
            x, y = scr(BAB)
            r = 9 + 3 * math.sin(tt * 9)
            d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 201, 60, 235), outline=(12, 16, 20, 255), width=3)
            if tt < bs[bi] + 2.2:
                R.draw_map_label(ov, x, y + 64, "BAB EL-MANDEB", f_lbl)

        ova = np.asarray(ov).copy()
        ova[:, :, 3] = (ova[:, :, 3].astype(np.float32) * band_a).astype(np.uint8)
        ov = Image.fromarray(ova, "RGBA")
        draw_captions(ov, chunks[bi], max(0.0, tt - bs[bi]), f_cap)
        out = Image.alpha_composite(pil, ov).convert("RGB")
        proc.stdin.write(cv2.cvtColor(np.asarray(out), cv2.COLOR_RGB2BGR).tobytes())
        if fi % 300 == 0:
            print(f"   frame {fi}/{n_frames}", flush=True)
    proc.stdin.close()
    if proc.wait() != 0:
        raise SystemExit("ffmpeg failed")
    print(f"Rendered {args.out_mp4} ({total:.2f}s)")


_REF = {"wp": 256 * 2 ** 6, "ox": 0.0, "oy": 0.0}


def MP_screen(p, cam_lon, cam_lat, span):
    """Geo -> screen px (plate-independent Web Mercator)."""
    wp = _REF["wp"]
    px = (p[0] + 180.0) / 360.0 * wp
    py = CP.lat_to_merc_y(p[1]) * wp
    cx = (cam_lon + 180.0) / 360.0 * wp
    cy = CP.lat_to_merc_y(cam_lat) * wp
    s = W / (span / 360.0 * wp)
    return ((px - cx) * s + W / 2, (py - cy) * s + H / 2)


if __name__ == "__main__":
    main()
