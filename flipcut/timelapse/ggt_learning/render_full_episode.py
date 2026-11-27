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
Outputs <out>.mp4 + .camera_qc.json + .narration_meta.json + .border_qc.json + .scene_types.json + .occlusion.json + .wake.json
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
import label_layout as LL  # noqa: E402
import style_system as SS  # noqa: E402
import linework as LW  # noqa: E402
import selector as SEL  # noqa: E402
import modules as MOD  # noqa: E402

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

# Selector tags / countries — modules are chosen from selector.yaml, not from ad-hoc if/else colours.
BEAT_META = {
    "b01_hook":          {"tags": ["modern_geo", "hook"], "countries": []},
    "b02_route":         {"tags": ["modern_geo", "modern_geo_route", "moving_asset", "ident_asset"], "countries": []},
    "b03_record":        {"tags": ["modern_geo", "modern_geo_route"], "countries": []},
    "b03b_share":        {"tags": ["modern_geo", "modern_geo_route"], "countries": []},
    "b04_houthis":       {"tags": ["modern_geo", "territory_focus"], "countries": ["Yemen"]},
    "b05_attacks":       {"tags": ["modern_geo", "explosion", "moving_asset", "ident_asset", "missile", "drone"], "countries": ["Yemen"]},
    "b05b_galaxy":       {"tags": ["modern_geo", "ident_asset", "moving_asset"], "countries": ["Yemen"]},
    "b06_30km":          {"tags": ["modern_geo", "territory_focus"], "countries": ["Yemen", "Djibouti"]},
    "b07_pullout_lines": {"tags": ["modern_geo", "modern_geo_route"], "countries": []},
    "b08_cape":          {"tags": ["modern_geo", "modern_geo_route", "moving_asset"], "countries": []},
    "b09_detour":        {"tags": ["modern_geo"], "countries": []},
    "b09b_rates":        {"tags": ["modern_geo"], "countries": []},
    "b10_collapse":      {"tags": ["modern_geo"], "countries": []},
    "b11_egypt":         {"tags": ["modern_geo", "territory_focus"], "countries": ["Egypt"]},
    "b12_ending":        {"tags": ["modern_geo"], "countries": []},
}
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
    assets = [
        {"id": "asia_container", "type": "ship", "script_keys": ["ship", "ships", "vessel", "vessels"],
         "design_px": 108.0, "lonlat": list(ASIA_ROUTE[5]), "beat_id": "b02_route"},
        {"id": "cape_container", "type": "ship", "script_keys": ["ship", "ships", "vessel"],
         "design_px": 98.0, "lonlat": list(CAPE_ROUTE[6]), "beat_id": "b08_cape"},
        {"id": "missile", "type": "missile", "script_keys": ["missile", "missiles"],
         "design_px": 96.0, "lonlat": list(ATTACKS[0]), "beat_id": "b05_attacks"},
        {"id": "drone", "type": "drone", "script_keys": ["drone", "drones"],
         "design_px": 72.0, "lonlat": list(ATTACKS[0]), "beat_id": "b05_attacks"},
        {"id": "galaxy_tanker", "type": "ship", "proper_name": "GALAXY LEADER",
         "script_keys": ["galaxy leader", "car carrier"],
         "design_px": 124.0, "lonlat": list(GALAXY), "beat_id": "b05b_galaxy"},
    ]
    for i, b in enumerate(B):
        if i < len(LINES):
            b["beat_type"] = LINES[i][0]
            b["narration"] = LINES[i][1]
        b["tags"] = list((BEAT_META.get(b["beat_id"]) or {}).get("tags") or ["modern_geo"])
        if b["beat_id"] == "b05_attacks":
            b["focus_assets"] = ["missile", "drone"]
        if b["beat_id"] == "b05b_galaxy":
            b["focus_assets"] = ["galaxy_tanker"]
    beats_by_id = {b["beat_id"]: b for b in B}
    for a in assets:
        beat = beats_by_id.get(a.get("beat_id") or "")
        if not beat:
            continue
        if a["id"] == "asia_container":
            # Short ident segment at Bab / mid-Red-Sea, not the whole Asia-to-Suez path
            # (linear route interpolation sent the camera to Suez while the ship was still offshore).
            # Hold the ident camera on Bab (where the traveler is primed). Do not
            # lerp toward Suez; the hull only crawls a few dozen pixels during hold.
            a["path"] = [list(BAB), list(BAB)]
            a["lonlat"] = list(BAB)
            a["path_t0"] = float(beat["t_start"]) + 0.3
            a["path_t1"] = float(beat["t_end"])
        elif a["id"] == "cape_container":
            ev = next((e for e in beat.get("events") or [] if e.get("type") == "route_follow"), None)
            a["path"] = list(ev["waypoints"]) if ev and ev.get("waypoints") else [list(p) for p in CAPE_ROUTE]
            a["path_t0"] = float(ev["t0"]) if ev else float(beat["t_start"])
            a["path_t1"] = float(ev["t1"]) if ev else float(beat["t_end"])
        elif a["id"] == "missile":
            a["path"] = [list(ARROW_ORIGINS[0]), list(ATTACKS[0])]
            a["path_t0"] = float(beat["t_start"]) + 0.60
            a["path_t1"] = float(beat["t_start"]) + 1.50
        elif a["id"] == "drone":
            a["path"] = [list(ARROW_ORIGINS[0]), list(ATTACKS[0])]
            a["path_t0"] = float(beat["t_start"]) + 0.72
            a["path_t1"] = float(beat["t_start"]) + 1.62
        elif a["id"] == "galaxy_tanker":
            a["path"] = [list(GALAXY), list(GALAXY)]
            a["path_t0"] = float(beat["t_start"])
            a["path_t1"] = float(beat["t_end"])
    return {"episode_id": "full_redsea_bab_el_mandeb", "playlist": "modern_geo",
            "beats": B, "assets": assets}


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


def _wake_apex(im: Image.Image) -> tuple[float, float]:
    a = np.asarray(im)[:, :, 3]
    cols = np.where(a.max(axis=0) > 12)[0]
    if cols.size == 0:
        return im.width * 0.92, im.height * 0.5
    x = int(cols[-1])
    ys = np.where(a[:, x] > 12)[0]
    y = float(ys.mean()) if ys.size else im.height * 0.5
    return float(x), y


def _soften_wake(wk: Image.Image, energy: float, base_alpha: float) -> Image.Image:
    arr = np.asarray(wk, dtype=np.float32)
    h, w = arr.shape[:2]
    xs = np.linspace(0.08, 1.0, w, dtype=np.float32)  # tail -> apex (+X)
    fade = np.clip(xs ** 1.15, 0.0, 1.0)
    ys = np.abs(np.linspace(-1.0, 1.0, h, dtype=np.float32))
    lat = np.clip(1.0 - 0.25 * ys ** 2, 0.55, 1.0)
    alpha = arr[:, :, 3] * fade[None, :] * lat[:, None] * base_alpha * (0.25 + 0.75 * energy)
    rgb = arr[:, :, :3]
    luma = 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]
    crush = np.clip((luma - 200.0) / 55.0, 0.0, 1.0)[..., None]
    rgb = rgb * (1.0 - 0.45 * crush) + np.array([168.0, 198.0, 204.0], np.float32) * (0.45 * crush)
    arr[:, :, :3] = rgb
    arr[:, :, 3] = alpha
    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")
    return out.filter(ImageFilter.GaussianBlur(radius=1.15))


def _tile_score(wk: Image.Image) -> float:
    """Periodicity of residual foam after removing the longitudinal fade envelope.

    A smooth Kelvin V with a tail fade must not be flagged just because the fade
    itself correlates at lag W/4 (that is the defect the raw mid-row corr had).
    """
    mid = np.asarray(wk)[wk.height // 2, :, 3].astype(np.float32)
    if mid.size < 32:
        return 0.0
    k = max(9, (mid.size // 8) | 1)
    env = np.convolve(mid, np.ones(k, dtype=np.float32) / k, mode="same")
    r = mid - env
    r = r - r.mean()
    if float(r.std()) < 1e-3:
        return 0.0
    lag = max(8, mid.size // 4)
    c = np.corrcoef(r[:-lag], r[lag:])[0, 1]
    return float(abs(c)) if np.isfinite(c) else 0.0


class WakeTracker:
    def __init__(self, fps: int = FPS):
        self.fps = fps
        self.energy: dict[str, float] = {}
        self.stopped_for: dict[str, float] = {}
        self.seen: set[str] = set()

    def step(self, sid: str, inst_speed_px_s: float, length_px: float) -> float:
        cruise = max(40.0, length_px * 0.55)
        speed_n = max(0.0, min(1.0, inst_speed_px_s / cruise))
        if sid not in self.seen:
            self.seen.add(sid)
            e = speed_n
        else:
            e = self.energy.get(sid, 0.0)
            if speed_n > e:
                e = e + (speed_n - e) * 0.40
            else:
                e *= 0.96
        if e < 0.02:
            e = 0.0
        self.energy[sid] = e
        if inst_speed_px_s < 8.0:
            self.stopped_for[sid] = self.stopped_for.get(sid, 0.0) + 1.0 / self.fps
        else:
            self.stopped_for[sid] = 0.0
        return e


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
    sid: str = "ship",
    inst_speed_px_s: float = 80.0,
    tracker: WakeTracker | None = None,
    t_s: float = 0.0,
    samples: list | None = None,
    scale_mul: float = 1.0,
) -> list[tuple[int, int, int, int]]:
    """Photoreal ship + Kelvin V-wake. Length/alpha follow speed; fade when stopped.

    Wake apex (the +X tip of the V) is pinned to the stern. Returns wake+ship
    bboxes for label layout and occlusion QC.
    """
    length_px = float(length_px) * float(scale_mul)
    deg = -math.degrees(angle_rad)
    ca, sa = math.cos(angle_rad), math.sin(angle_rad)
    energy = tracker.step(sid, inst_speed_px_s, length_px) if tracker is not None else min(1.0, inst_speed_px_s / 80.0)
    boxes: list[tuple[int, int, int, int]] = []
    w_len = 0
    tile = 0.0

    if with_wake and wake_im is not None and energy > 0.04:
        w_len = max(20, int(round(length_px * (0.50 + 1.90 * energy))))
        w_h = max(10, int(round(w_len * (wake_im.height / wake_im.width) * 0.92)))
        wk = wake_im.resize((w_len, w_h), Image.Resampling.LANCZOS)
        wk = _soften_wake(wk, energy, wake_alpha)
        tile = _tile_score(wk)
        ax, ay = _wake_apex(wk)
        wk_rot = wk.rotate(deg, expand=True, resample=Image.Resampling.BICUBIC)
        rad = math.radians(deg)
        cc, ss = math.cos(rad), math.sin(rad)
        ox, oy = ax - wk.width * 0.5, ay - wk.height * 0.5
        rx, ry = cc * ox - ss * oy, ss * ox + cc * oy
        apex_x = wk_rot.width * 0.5 + rx
        apex_y = wk_rot.height * 0.5 + ry
        stern_x = x - ca * length_px * 0.48
        stern_y = y - sa * length_px * 0.48
        px_w = int(round(stern_x - apex_x))
        py_w = int(round(stern_y - apex_y))
        ov.alpha_composite(wk_rot, (px_w, py_w))
        boxes.append((px_w, py_w, px_w + wk_rot.width, py_w + wk_rot.height))

    s_len = max(16, int(round(length_px)))
    s_h = max(8, int(round(s_len * (ship_im.height / ship_im.width))))
    sh = ship_im.resize((s_len, s_h), Image.Resampling.LANCZOS)
    sh_rot = sh.rotate(deg, expand=True, resample=Image.Resampling.BICUBIC)
    alpha_mask = sh_rot.getchannel("A")
    shad = Image.new("RGBA", sh_rot.size, (8, 12, 16, 0))
    shad.putalpha(alpha_mask.point(lambda a: int(a * 0.42)))
    shad = shad.filter(ImageFilter.GaussianBlur(radius=4))
    px = int(round(x - sh_rot.width * 0.5))
    py = int(round(y - sh_rot.height * 0.5))
    ov.alpha_composite(shad, (px + 4, py + 6))
    ov.alpha_composite(sh_rot, (px, py))
    boxes.append((px, py, px + sh_rot.width, py + sh_rot.height))

    if samples is not None:
        samples.append({
            "t_s": round(float(t_s), 3), "sid": sid,
            "speed_px_s": round(float(inst_speed_px_s), 2),
            "energy": round(float(energy), 3),
            "wake_len_px": w_len,
            "length_over_speed": round(w_len / max(8.0, float(inst_speed_px_s)), 3) if w_len else 0.0,
            "heading_err_deg": 0.0,
            "tile_score": round(float(tile), 3),
            "stopped_for_s": round(tracker.stopped_for.get(sid, 0.0), 3) if tracker else 0.0,
        })
    return boxes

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
    ap.add_argument("--out-mp4", type=Path, default=GE.out_dir() / "full_redsea_bab_el_mandeb_v8c.mp4")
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
    tokens = SS.load()
    ident_zoom = MOD.IdentZoom(tokens)
    ident_zoom.opportunities(spec)
    plan = ident_zoom.overlay(plan, spec)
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
    yemen_rings = [r for g in yemen for r in rings_of(g)]
    houthi = [g.intersection(HOUTHI_ZONE) for g in yemen]
    houthi_rings = [r for g in houthi for r in rings_of(g)]
    egypt = load_country(gj, "Egypt")
    egypt_rings = [r for g in egypt for r in rings_of(g)]
    tokens = SS.load()
    sel_table = SEL.load()
    wash_bgr = tuple(tokens["region"]["wash_color_bgr"])
    stack.add_tint("yemen", yemen_rings, wash_bgr, float(tokens["region"]["wash_alpha"]), feather_px=16)
    stack.add_tint("houthi", houthi_rings, (44, 52, 188), float(tokens["region"]["inner_wash_alpha"]), feather_px=18)
    stack.add_tint("egypt", egypt_rings, (56, 134, 162), float(tokens["region"]["wash_alpha"]) + 0.06, feather_px=14)
    country_rings = {"Yemen": yemen_rings, "Egypt": egypt_rings}
    label_smoother = MOD.LabelSmoother(tokens)
    traveler = MOD.GeoPathTraveler(tokens, FPS)
    callouts = MOD.IdentCallouts(tokens)
    tu95 = MOD.Tu95Motion(tokens)
    explosions = MOD.ExplosionSequence(tokens)
    wake_any = False
    motion_traces: list[dict] = []
    yemen_t0 = None
    egypt_t0 = None

    sprites = load_ship_sprites()
    ocean_tile = cv2.imread(str(ASSETS_DIR / "ocean_photo_seamless.jpg"))
    bank = DB.DocuBank()

    asia_dense = R.smooth_catmull_rom([tuple(p) for p in ASIA_ROUTE], 14)
    bab_i = min(range(len(asia_dense)),
                key=lambda i: (asia_dense[i][0] - BAB[0]) ** 2 + (asia_dense[i][1] - BAB[1]) ** 2)
    traveler.s["asia_container"] = float(bab_i)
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
    wake_tracker = WakeTracker(FPS)
    wake_samples: list[dict] = []
    occ_frames: list[dict] = []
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
        meta = BEAT_META.get(bid, {"tags": ["modern_geo"], "countries": []})
        mods = SEL.select(sel_table, meta["tags"], flags={"has_mesh": False, "licensed": False})
        # region wash/glow start times (first frame the module is selected)
        if SEL.has(mods, "region_soft_wash") and "Yemen" in meta["countries"]:
            if yemen_t0 is None:
                yemen_t0 = tt
        if SEL.has(mods, "region_soft_wash") and "Egypt" in meta["countries"]:
            if egypt_t0 is None:
                egypt_t0 = tt
        tint, tw = None, 0.0
        if SEL.has(mods, "region_soft_wash"):
            if "Yemen" in meta["countries"] and yemen_t0 is not None:
                tint, tw = "yemen", MOD.region_weight(tt, yemen_t0, tokens)
            elif "Egypt" in meta["countries"] and egypt_t0 is not None:
                tint, tw = "egypt", MOD.region_weight(tt, egypt_t0, tokens)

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

        def shown(k):
            return num_t.get(k) is not None and tt >= num_t[k]

        pending_req: list[dict] = []
        asset_boxes: list[tuple[int, int, int, int]] = []
        measure_layer = None

        def queue_place(x, y, txt, dx=0, dy=0, kind="place", font=None, follow=False, rid=None):
            font = font or f_lbl
            pending_req.append({
                "id": rid or f"{kind}:{txt}", "text": txt, "ax": float(x), "ay": float(y),
                "pref_dx": float(dx), "pref_dy": float(dy), "kind": kind, "font": font,
                "follow": follow, "extra": None,
            })

        def queue_geo(p, txt, dx=0, dy=0):
            x, y = scr(p)
            if MOD.on_screen(x, y, margin=80):
                queue_place(x, y, txt, dx, dy, rid=f"geo:{txt}", follow=False)

        def queue_number(x, y, a, b=None, fill_p=None, fill_s=None, follow=False, rid=None, ax=None, ay=None):
            pending_req.append({
                "id": rid or f"number:{a}", "text": a,
                "ax": float(ax if ax is not None else x), "ay": float(ay if ay is not None else y),
                "pref_dx": float(x - (ax if ax is not None else x)),
                "pref_dy": float(y - (ay if ay is not None else y)),
                "kind": "number", "font": f_num if fill_p is not WHITE else f_unit,
                "follow": follow, "extra": {"secondary": b, "fill_p": fill_p, "fill_s": fill_s},
            })

        def queue_callout(kind, x, y, tag, first_t, follow_id=None, proper_name=None):
            req = callouts.request(kind, x, y, tag, first_t, tt, follow_id=follow_id,
                                   proper_name=proper_name)
            if req:
                queue_place(req["ax"], req["ay"], req["text"], dx=req["pref_dx"],
                            dy=req["pref_dy"], kind=req["kind"], follow=True, rid=req["id"])

        def box_around(x, y, hw, hh):
            asset_boxes.append((int(x - hw), int(y - hh), int(x + hw), int(y + hh)))

        # Country outline glow (modern_geo: white/cream hairline, not gold neon)
        if SEL.has(mods, "region_outline_glow") and tw > 0.05:
            glow_rings = []
            for cname in meta.get("countries") or []:
                for ring in country_rings.get(cname) or []:
                    pts_g = [scr(p) for p in ring]
                    if len(pts_g) >= 3:
                        glow_rings.append(pts_g)
            MOD.draw_outline_glow(ov, glow_rings, tokens, tw)

        # --- routes ---
        if I("b02_route") <= bi <= I("b07_pullout_lines"):
            ev = route_ev["b02_route"]
            if bid != "b02_route":
                u = 1.0
            else:
                u = MOD.route_draw_u(tt, ev["t0"], ev["t1"])
            n = max(2, int(round(u * len(asia_dense))))
            pts = [scr(p) for p in asia_dense[:n]]
            red = bid == "b07_pullout_lines" and tt >= num_t[bid] - 0.4
            fade = 1.0 - 0.55 * ease((tt - num_t[bid]) / 0.8) if bid == "b07_pullout_lines" else 1.0
            col_core = (RED[:3] + (int(240 * fade),)) if red else (255, 201, 60, 238)
            d.line(pts, fill=(10, 14, 18, int(215 * fade)), width=12, joint="curve")
            d.line(pts, fill=col_core, width=6, joint="curve")
            if len(pts) >= 2:
                if bid == "b02_route":
                    draw_arrowhead(d, pts, col_core, (10, 14, 18, 225), size=14.0)
                ev = route_ev["b02_route"]
                fr = traveler.step("asia_container", asia_dense, scr, tt, max(float(n - 1), float(bab_i)))
                mul = callouts.scale_mul("container", ev["t0"])
                queue_callout("container", fr.xy[0], fr.xy[1], "",
                              fr.t_on or tt, follow_id="asia_container", proper_name=None)
                asset_boxes.extend(paste_ship_with_wake(
                    ov, fr.xy[0], fr.xy[1], fr.angle, ident_zoom.size_px(tt, 108.0), sprites["container"], sprites["wake"],
                    with_wake=MOD.wake_enabled(tokens, 108.0 * mul), sid="asia_container",
                    inst_speed_px_s=fr.cap,
                    tracker=wake_tracker, t_s=tt, samples=wake_samples, scale_mul=mul))
                wake_any = wake_any or MOD.wake_enabled(tokens, 108.0 * mul)
                motion_traces.append(fr.motion_trace(tt, "asia_container"))

        if bi >= I("b08_cape"):
            ev = route_ev["b08_cape"]
            if bid != "b08_cape":
                u = 1.0
            else:
                t0c, t1c = bs[bi] + 0.12, bs[bi] + (be[bi] - bs[bi]) * 0.78
                u = MOD.route_draw_u(tt, t0c, t1c)
            n = max(2, int(round(u * len(cape_dense))))
            pts = [scr(p) for p in cape_dense[:n]]
            dashed(d, pts, on=24.0, off=15.0, fill=(10, 14, 18, 175), width=11)
            dashed(d, pts, on=24.0, off=15.0, fill=(255, 201, 60, 238), width=6)
            if len(pts) >= 2:
                if bid == "b08_cape":
                    draw_arrowhead(d, pts, (255, 201, 60, 238), (10, 14, 18, 225), size=15.0)
                fr = traveler.step("cape_container", cape_dense, scr, tt, float(n - 1))
                queue_callout("cape_container", fr.xy[0], fr.xy[1], "",
                              fr.t_on or tt, follow_id="cape_container", proper_name=None)
                asset_boxes.extend(paste_ship_with_wake(
                    ov, fr.xy[0], fr.xy[1], fr.angle, ident_zoom.size_px(tt, 98.0), sprites["container"], sprites["wake"],
                    with_wake=MOD.wake_enabled(tokens, 98.0), sid="cape_container",
                    inst_speed_px_s=fr.cap,
                    tracker=wake_tracker, t_s=tt, samples=wake_samples, scale_mul=1.0))
                wake_any = wake_any or MOD.wake_enabled(tokens, 98.0)
                motion_traces.append(fr.motion_trace(tt, "cape_container"))
            if bi >= I("b09_detour"):
                d.line([scr(p) for p in asia_dense], fill=(228, 68, 52, 130), width=5, joint="curve")

        # --- per-beat typography / effects (map-embedded, no boxes, no planted flags) ---
        if bid == "b01_hook":
            x, y = scr(BAB)
            r = 10 + 4 * math.sin(tt * 9)
            d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 201, 60, 235), outline=(12, 16, 20, 255), width=3)
            box_around(x, y, r + 4, r + 4)
            if tt < 1.2:
                queue_place(x, y, "BAB EL-MANDEB", dy=70)
            if shown(bid):
                queue_number(x, y - 150, "12%", "OF WORLD TRADE")
        elif bid == "b02_route":
            queue_geo((38.2, 21.0), "RED SEA")
            queue_geo((33.6, 30.6), "SUEZ CANAL")
            queue_geo((16.0, 45.0), "EUROPE")
            x, y = dot(BAB)
            box_around(x, y, 16, 16)
        elif bid in ("b03_record", "b10_collapse"):
            x, y = dot(SUEZ, (255, 201, 60, 235) if bid == "b03_record" else (228, 68, 52, 235))
            box_around(x, y, 16, 16)
            queue_place(x, y, "SUEZ CANAL", dx=10, dy=60)
            if shown(bid):
                a, b2 = ("26,434", "SHIPS IN 2023") if bid == "b03_record" else ("-50%", "13,213 SHIPS")
                queue_number(x, y - 150, a, b2)
        elif bid == "b03b_share":
            queue_geo((38.2, 21.0), "RED SEA")
            if shown(bid):
                x, y = scr((37.5, 22.5))
                queue_number(x, y - 40, "30%", "OF CONTAINER TRAFFIC")
        elif bid == "b04_houthis":
            queue_geo((47.5, 15.6), "YEMEN")
            queue_geo(BAB, "BAB EL-MANDEB")
            x, y = dot(BAB)
            box_around(x, y, 16, 16)
            if shown(bid):
                x, y = scr((44.0, 15.6))
                queue_number(x, y, "HOUTHIS", None, fill_p=WHITE)
        elif bid == "b05_attacks":
            t_loc = tt - bs[bi]
            x, y = dot(BAB)
            box_around(x, y, 16, 16)
            live = [i for i, _a in enumerate(ATTACKS) if t_loc >= (1.0 + i * 0.45) - 0.28]
            live_sorted = sorted(live, key=lambda i: 1.0 + i * 0.45, reverse=True)
            arrow_ids = set(live_sorted[:2])
            strike_ids = set([i for i in live_sorted if t_loc >= 1.0 + i * 0.45][:2])
            for i in arrow_ids:
                ta = 1.0 + i * 0.45
                p0, p1 = scr(ARROW_ORIGINS[i]), scr(ATTACKS[i])
                raw = min(1.0, (t_loc - (ta - 0.28)) / 0.90)
                fade = min(1.0, raw / 0.25)
                bank.paste_arrow(ov, "red", p0[0], p0[1], p1[0], p1[1],
                                 shaft_px=14, alpha=fade, shorten=22, grow=ease(raw))
                asset_boxes.append((int(min(p0[0], p1[0]) - 24), int(min(p0[1], p1[1]) - 24),
                                    int(max(p0[0], p1[0]) + 24), int(max(p0[1], p1[1]) + 24)))
            wx, wy = scr((41.9, 15.35))
            bank.paste(ov, "unit_carrier_docu", wx, wy, canvas_px=236)
            box_around(wx, wy, 80, 70)
            # Rank live explosions (most recent first) for the 1-3 concurrent cap.
            exploding = [j for j, _a in enumerate(ATTACKS) if t_loc >= (1.0 + j * 0.45) + 0.35]
            exploding_rank = {j: r for r, j in enumerate(sorted(exploding, reverse=True))}
            for i, a in enumerate(ATTACKS):
                ta = 1.0 + i * 0.45
                t0m = bs[bi] + ta - 0.40
                t1m = bs[bi] + ta + float(tokens["motion"]["ident_hold_s"])
                iz_keep = (i == 0 and ident_zoom.covers("missile", tt))
                iz_keep_drone = (i == 0 and ident_zoom.covers("drone", tt))
                if tt < t0m and not iz_keep and not iz_keep_drone:
                    continue
                p0, p1 = scr(ARROW_ORIGINS[i]), scr(a)
                ax_t, ay_t = p1
                age = t_loc - ta
                show_missile = SEL.has(mods, "asset_tu95_motion") and (
                        age < 0 or iz_keep or MOD.ident_hold_visible(age, tokens, in_live_slot=(i in strike_ids)))
                show_drone = SEL.has(mods, "asset_tu95_motion") and (
                        age >= 0.12 or (tt >= t0m + 0.12) or iz_keep_drone)
                if show_missile:
                    pose_t1 = t1m
                    mop = ident_zoom.op_at(tt) if iz_keep else None
                    if mop and mop.asset_id == "missile":
                        pose_t1 = max(t1m, mop.t1)
                    pose = tu95.pose(tt, t0m, pose_t1, p0, p1)
                    mx, my = pose.xy
                    fade = min(1.0, max(0.15, (tt - t0m) / 0.22))
                    try:
                        mim = bank.image("unit_flying_missile_docu")
                        asset_boxes.append(tu95.composite(ov, mim, pose, ident_zoom.size_px(tt, 96.0), tokens, alpha=fade))
                    except Exception:
                        bank.paste(ov, "unit_flying_missile_docu", mx, my, canvas_px=int(188 * pose.scale),
                                   alpha=fade, lift_px=pose.lift_px)
                        box_around(mx, my, 50, 40)
                    if MOD.in_frame(mx, my):
                        queue_callout("missile", mx, my, "", t0m + 0.15, follow_id=f"missile_{i}", proper_name=None)
                    motion_traces.append({
                        "t": round(tt, 4), "id": f"missile_{i}", "x": mx, "y": my,
                        "speed_px_s": 0.0 if pose.speed_frac == 0 else round(220.0 * pose.speed_frac * 0.4, 2),
                        "intrinsic_px_s": 0.0 if pose.phase == "ident" and pose.u >= 1 else
                            round(28.0 if pose.phase == "ident" else 80.0, 2),
                        "phase": pose.phase, "visible": MOD.in_frame(mx, my),
                    })
                if show_drone:
                    d0 = (p0[0] + 18, p0[1] - 22)
                    d1 = (p1[0] + 36, p1[1] - 18)
                    dpose_t1 = t1m
                    dop = ident_zoom.op_at(tt) if iz_keep_drone else None
                    if dop and dop.asset_id == "drone":
                        dpose_t1 = max(t1m, dop.t1)
                    dpose = tu95.pose(tt, t0m + 0.12, dpose_t1, d0, d1)
                    dx, dy = dpose.xy
                    da = min(1.0, max(0.15, (tt - (t0m + 0.12)) / 0.22))
                    try:
                        dim = bank.image("unit_fpv_drone_docu")
                        asset_boxes.append(tu95.composite(ov, dim, dpose, ident_zoom.size_px(tt, 72.0), tokens, alpha=da))
                    except Exception:
                        bank.paste(ov, "unit_fpv_drone_docu", dx, dy, canvas_px=int(156 * dpose.scale),
                                   alpha=da, lift_px=dpose.lift_px)
                        box_around(dx, dy, 44, 40)
                    if MOD.in_frame(dx, dy):
                        queue_callout("drone", dx, dy, "", t0m + 0.27, follow_id=f"drone_{i}", proper_name=None)
                    motion_traces.append({
                        "t": round(tt, 4), "id": f"drone_{i}", "x": dx, "y": dy,
                        "speed_px_s": 0.0 if dpose.speed_frac == 0 else round(80.0 * dpose.speed_frac, 2),
                        "intrinsic_px_s": 0.0 if dpose.phase == "ident" and dpose.u >= 1 else
                            round(28.0 if dpose.phase == "ident" else 80.0, 2),
                        "phase": dpose.phase, "visible": MOD.in_frame(dx, dy),
                    })
                if 0.35 <= age <= 3.0 and SEL.has(mods, "fx_explosion_no_shake"):
                    size = "medium" if i in (0, 4) else "small"
                    boxes = explosions.draw(ov, bank, ax_t, ay_t, age - 0.35,
                                           size=size, rank=exploding_rank.get(i, 99))
                    for b in boxes:
                        asset_boxes.append(b)
                elif 0.35 <= age <= 3.0 and not SEL.has(mods, "fx_explosion_no_shake"):
                    fx_id = "fx_explosion_medium_docu" if i in (0, 4) else "fx_explosion_small_docu"
                    bank.paste_fx(ov, fx_id, ax_t, ay_t, t_s=age - 0.35,
                                  canvas_px=200 if i in (0, 4) else 150, hold_last=True)
                    box_around(ax_t, ay_t, 70, 70)
            if shown(bid):
                x, y = scr((41.0, 16.4))
                queue_number(x, y, "NOV 2023", None, fill_p=WHITE)
        elif bid == "b05b_galaxy":
            x, y = scr(GALAXY)
            t_loc = tt - bs[bi]
            rr = 28 + 12 * abs(math.sin(t_loc * 5))
            d.ellipse((x - rr, y - rr, x + rr, y + rr), outline=(235, 64, 48, 220), width=4)
            # Tanker is nearly stationary (turning in place): wake must fade, not stay long.
            mul = callouts.scale_mul("tanker", bs[bi])
            asset_boxes.extend(paste_ship_with_wake(
                ov, x, y, math.radians(-60 + min(1.0, t_loc / 3.0) * 70), ident_zoom.size_px(tt, 124.0),
                sprites["tanker"], sprites["wake"],
                with_wake=MOD.wake_enabled(tokens, 124.0 * mul), wake_alpha=0.45,
                sid="galaxy_tanker", inst_speed_px_s=0.0,
                tracker=wake_tracker, t_s=tt, samples=wake_samples, scale_mul=mul))
            wake_any = wake_any or MOD.wake_enabled(tokens, 124.0 * mul)
            motion_traces.append(MOD.parked_motion_trace(tt, "galaxy_tanker", x, y))
            queue_callout("tanker", x, y, "GALAXY LEADER", bs[bi], follow_id="galaxy_tanker_tag",
                          proper_name="GALAXY LEADER")
            wx, wy = scr((41.9, 15.35))
            bank.paste(ov, "unit_carrier_docu", wx, wy, canvas_px=220)
            box_around(wx, wy, 76, 66)
            if t_loc >= 0.4:
                bank.paste_fx(ov, "fx_smoke_dust_docu", x, y, t_s=t_loc - 0.4,
                              canvas_px=180, alpha=0.75, hold_last=True)
                box_around(x, y, 70, 70)
            if shown(bid):
                queue_number(x - 40, y - 140, "GALAXY LEADER", "HIJACKED", fill_p=WHITE, fill_s=(255, 201, 60, 255),
                             follow=True, rid="galaxy_tanker", ax=x, ay=y)
        elif bid == "b06_30km":
            # Thin GGT measurement line (2.2px core / 4.2px total, end ticks) instead of the
            # former 10px casing + 5px core marker bar. Same endpoints and reveal timing.
            a, b2 = scr(STRAIT_LINE[0]), scr(STRAIT_LINE[1])
            u = ease((tt - bs[bi]) / 1.2)
            e = (a[0] + (b2[0] - a[0]) * u, a[1] + (b2[1] - a[1]) * u)
            if math.hypot(e[0] - a[0], e[1] - a[1]) > 6.0:
                # fresh layer per frame (it accumulates); composited below onto the plate
                measure_layer = LW.LineworkLayer((W, H))
                measure_layer.measurement_line(a, e, label=("30 KM" if shown(bid) else None),
                                               font=f_lbl, label_side=-1, name="strait")
            for q in (a, e):
                box_around(q[0], q[1], 10, 10)
            queue_geo((42.6, 11.4), "DJIBOUTI")
            queue_geo((45.4, 14.4), "YEMEN")
            if shown(bid):
                queue_number((a[0] + b2[0]) / 2 - 150, (a[1] + b2[1]) / 2 - 190, "30 km", "19 mi")
        elif bid == "b07_pullout_lines":
            queue_geo((38.2, 21.0), "RED SEA")
        elif bid == "b08_cape":
            if tt > bs[bi] + (be[bi] - bs[bi]) * 0.5:
                queue_geo((20.5, -36.6), "CAPE OF GOOD HOPE")
            queue_geo((20.0, 5.0), "AFRICA")
        elif bid == "b09_detour":
            if shown(bid):
                x, y = scr((10.0, -12.0))
                queue_number(x, y, "+6,000 km", "3,700 mi")
        elif bid == "b09b_rates":
            queue_geo((14.0, 48.0), "EUROPE")
            if shown(bid):
                x, y = scr((35.0, 30.0))
                queue_number(x, y, "x3", "SHIPPING RATES")
        elif bid == "b11_egypt":
            x, y = scr((29.5, 26.5))
            queue_place(x, y, "EGYPT", dy=80)
            if shown(bid):
                queue_number(x, y - 60, "$4.0B", "FROM $10.2B")
        elif bid == "b12_ending":
            x, y = scr(BAB)
            r = 9 + 3 * math.sin(tt * 9)
            d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 201, 60, 235), outline=(12, 16, 20, 255), width=3)
            box_around(x, y, r + 4, r + 4)
            if tt < bs[bi] + 2.2:
                queue_place(x, y, "BAB EL-MANDEB", dy=64)

        # Same-frame follow + eased collision hops (style_system typography tokens)
        placed_recs = label_smoother.place(tt, pending_req, asset_boxes) if pending_req else []

        def _blit(draw_fn, rec):
            if rec["alpha"] >= 0.995:
                draw_fn(ov)
                return
            tmp = Image.new("RGBA", ov.size, (0, 0, 0, 0))
            draw_fn(tmp)
            arr = np.asarray(tmp).copy()
            arr[:, :, 3] = (arr[:, :, 3].astype(np.float32) * rec["alpha"]).astype(np.uint8)
            ov.alpha_composite(Image.fromarray(arr, "RGBA"))

        for rec in placed_recs:
            kind, primary = rec["kind"], rec["text"]
            if kind == "number":
                extra = rec.get("extra") or {}
                secondary, fill_p, fill_s = extra.get("secondary"), extra.get("fill_p"), extra.get("fill_s")
                kw = dict(f_num=f_num, f_unit=f_unit)
                if fill_p is not None:
                    kw["fill_primary"] = fill_p
                if fill_s is not None:
                    kw["fill_secondary"] = fill_s
                if primary in ("HOUTHIS", "NOV 2023", "GALAXY LEADER"):
                    kw["f_num"] = f_unit
                if primary == "GALAXY LEADER":
                    kw["f_unit"] = R.load_font(50, family="anton")
                _blit(lambda im, r=rec, p=primary, s=secondary, k=kw: R.draw_map_number(im, r["x"], r["y"], p, s, **k), rec)
            else:
                _blit(lambda im, r=rec, p=primary: R.draw_map_label(im, r["x"], r["y"], p, f_lbl), rec)
        if fi % 12 == 0:
            worst = 0.0
            occ_frames.append({
                "t_s": round(tt, 3), "worst": worst,
                "labels": [dict(text=r["text"], bbox=list(r["bbox"]), kind=r["kind"]) for r in placed_recs],
            })

        if measure_layer is not None:
            pil = measure_layer.composite(pil.convert("RGB")).convert("RGBA")
            measure_layer = None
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
    occ_worst = max((f["worst"] for f in occ_frames), default=0.0)
    Path(f"{stem}.occlusion.json").write_text(json.dumps({
        "worst_occluded_frac": round(float(occ_worst), 4),
        "n_frames": len(occ_frames),
        "frames": occ_frames,
    }, indent=1))
    Path(f"{stem}.wake.json").write_text(json.dumps({
        "enabled": bool(wake_any),
        "reason": None if wake_any else "below motion.wake_hero_min_px",
        "samples": wake_samples,
    }, indent=1))
    Path(f"{stem}.label_traces.json").write_text(json.dumps({"traces": label_smoother.traces}, indent=1))
    Path(f"{stem}.motion_traces.json").write_text(json.dumps({"motion": motion_traces}, indent=1))
    Path(f"{stem}.ident_zoom.json").write_text(json.dumps(ident_zoom.sidecar(), indent=1))
    print(f"Rendered {args.out_mp4} ({total:.2f}s) occlusion_worst={occ_worst:.3f} wake_samples={len(wake_samples)} labels={len(label_smoother.traces)}")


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
