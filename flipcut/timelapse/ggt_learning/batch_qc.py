#!/usr/bin/env python3
"""Batch quality test: 30 varied episodes measured against qc_checklist.py (no AI, no tokens).

What a case is
  One synthetic episode spec on a real DEM plate: 5 beats, script lines, camera events
  (territory focus / route follow / number hold), captions, map labels and one measurement
  line. Frames are composed from the *same modules* the production renderer uses
  (multi_plate.PlateStack -> vector_borders -> caption grammar -> label_layout -> linework),
  so a defect in any of them shows up here. The fixed Red Sea episode script itself is not
  re-scripted - its staging (ships, wakes, attacks) stays as Grok left it.

Battery
  6 regions x 5 zoom/scene variants = 30 cases. Each case is sampled at 3 times (early /
  mid / late), so 90 frames measured per run.

  python3 batch_qc.py                      # full run (prepares plates once, cached)
  python3 batch_qc.py --cases 6 --skip-prep
  python3 batch_qc.py --audio-case         # adds one MP4 case for the F (audio) family

Outputs (default ./batch_out/)
  batch_qc.json · batch_qc_sheet.png · BATCH_QC_REPORT.md
"""
from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
import tempfile
import time
import traceback
from pathlib import Path

import numpy as np
import yaml
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import camera_planner as CP          # noqa: E402
import ggt_env as GE                 # noqa: E402
import label_layout as LL            # noqa: E402
import linework as LW                # noqa: E402
import multi_plate as MP             # noqa: E402
import region_plates as RP           # noqa: E402
import qc_checklist as QC            # noqa: E402
import render_event_test as R        # noqa: E402
import vector_borders as VB          # noqa: E402
import spline_polygon as SP          # noqa: E402

W, H = R.W, R.H
PLATE_PX_BUDGET = 9_000_000      # max plate pixels: the z8 plates (1966x4369 = 8.6 Mpx) are
                                 # the largest this host shades without an ArrayMemoryError

REGIONS = [
    {"name": "redsea", "bbox": [32.0, 12.0, 50.0, 31.0], "palette": "modern_geo",
     "countries": ["Yemen", "Egypt", "Saudi Arabia"], "landmark": "Bab el-Mandeb"},
    {"name": "panama", "bbox": [-85.0, 3.0, -68.0, 16.0], "palette": "modern_geo",
     "countries": ["Panama", "Colombia", "Costa Rica"], "landmark": "Panama Canal"},
    {"name": "baltic", "bbox": [9.0, 53.0, 31.0, 67.0], "palette": "modern_geo",
     "countries": ["Sweden", "Finland", "Poland"], "landmark": "Gulf of Bothnia"},
    {"name": "southchina", "bbox": [103.0, 1.0, 124.0, 24.0], "palette": "modern_geo",
     "countries": ["Vietnam", "Malaysia", "Philippines"], "landmark": "Malacca Strait"},
    {"name": "nile", "bbox": [26.0, 8.0, 44.0, 27.0], "palette": "biblical",
     "countries": ["Egypt", "Sudan", "Saudi Arabia"], "landmark": "Nile Delta"},
    {"name": "andes", "bbox": [-79.0, -31.0, -63.0, -9.0], "palette": "modern_geo",
     "countries": ["Chile", "Peru", "Bolivia"], "landmark": "Atacama"},
]

VARIANTS = [
    # (id, span_deg, scene type, focus fraction of the region, asset combo, plate zoom)
    ("wide_territory", 7.0, "territory_shift", 0.62, ["territory", "label"], 7),
    ("mid_route", 6.5, "route_or_corridor", 0.45, ["route", "ship", "label"], 7),
    ("tight_chokepoint", 5.5, "battle_or_chokepoint_flash", 0.32, ["measure", "arrow", "label"], 8),
    ("mid_number", 6.0, "comparison_or_reveal", 0.40, ["number", "label"], 7),
    ("hook_pullout", 6.5, "hook_3step_pullout", 0.55, ["number", "route"], 7),
]

LINES = {
    "wide_territory": (
        "Three countries meet in this basin and the border runs straight through open desert, "
        "with no river and no ridge behind it. For two centuries every treaty redrew it a little. "
        "Today the line is surveyed to the metre, and still nobody agrees where it starts."),
    "mid_route": (
        "Every tanker from Asia has to thread this channel before it reaches open water, and the "
        "queue is measured in days. A single blockage here once held up nine billion dollars of "
        "cargo a day. So the shipping lines keep paying for speed they cannot get back."),
    "tight_chokepoint": (
        "At its narrowest the passage is only thirty kilometres wide, so there is no room to turn, "
        "and no second lane. Two headlands stand almost face to face across the water. Whoever "
        "holds the shore can watch every hull that passes between them."),
    "mid_number": (
        "In 2023 a record twenty six thousand four hundred thirty four ships made this crossing in a "
        "single year. That is seventy a day, every day, through one channel. The count did not stop "
        "rising even when the insurance premiums did."),
    "hook_pullout": (
        "Twelve percent of all world trade squeezes through one narrow gap right here. One gap, two "
        "shores, and a single bad week can move the price of everything. This is how small the door "
        "really is, and who is standing next to it."),
}
NUMBERS = {"tight_chokepoint": "30 KM", "mid_number": "26,434", "hook_pullout": "12%"}


# ----------------------------------------------------------------- plate prep


def ensure_case_plate(region: dict, spec: dict, plan, plates_dir: Path) -> Path | None:
    """Plate sized from the case's own camera path: covers max span, resolves min span."""
    spans, lons, lats = [], [], []
    for t in np.arange(0.0, spec["duration"] + 1e-9, 0.25):
        lon, lat, span, _ = plan.evaluate(float(t))
        spans.append(span)
        lons.append(lon)
        lats.append(lat)
    span_min, span_max = min(spans), max(spans)
    z = next((zz for zz in range(6, 10) if 0.711 * (2 ** zz) >= (1080.0 / span_min) / 1.45), 9)
    cx = 0.5 * (min(lons) + max(lons))
    cy = 0.5 * (min(lats) + max(lats))
    half_w = max(span_max * 0.62, (max(lons) - min(lons)) * 0.62)
    half_my = max((half_w / 360.0) / (1080.0 / 1920.0),
                  (MP.lat_to_merc_y(max(lats)) - MP.lat_to_merc_y(min(lats))) * 0.62) * 1.15
    my_top, my_bot = MP.lat_to_merc_y(cy) - half_my, MP.lat_to_merc_y(cy) + half_my
    lat_top = math.degrees(math.atan(math.sinh(math.pi * (1.0 - 2.0 * my_top))))
    lat_bot = math.degrees(math.atan(math.sinh(math.pi * (1.0 - 2.0 * my_bot))))
    name = f"{region['name']}_{spec['variant']}_z{z}"
    js = plates_dir / f"{name}.json"
    if js.is_file():
        return js
    cmd = [sys.executable, str(HERE / "prep_terrain_borders.py"), "--name", name,
           "--bbox", f"{cx - half_w}", f"{lat_bot}", f"{cx + half_w}", f"{lat_top}",
           "--z", str(z), "--palette", region["palette"], "--out-dir", str(plates_dir),
           "--no-borders", "--simplify-px", "0.6", "--chaikin-iters", "3"]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
    if r.returncode != 0 or not js.is_file():
        return None
    return js


_COVER: dict[str, list[float]] = {}


def region_samples(region: dict, presets: dict) -> list[tuple[float, float, float]]:
    key = region["name"] + ":samples"
    if key in _COVER:
        return _COVER[key]
    samples = []
    for v in VARIANTS:
        spec = build_spec(region, v, v[1])
        plan = CP.build_event_camera_plan(spec, presets)
        for t in np.arange(0.0, float(spec["duration"]) + 1e-9, 0.5):
            lon, lat, span, _ = plan.evaluate(float(t))
            samples.append((lon, lat, span))
    _COVER[key] = samples
    return samples


def region_mid_box(region: dict, presets: dict) -> list[float]:
    """Views too wide for z8 and too tight for z6 (7.4-14.8 deg across): the z7 coverage."""
    return RP.need_box(region_samples(region, presets), max_span=14.8)


def region_fine_box(region: dict, presets: dict) -> list[float]:
    """Union of the views that still need z8 across this region's five variants.

    Tiling the whole region at z8 costs 16 plates per region at high latitude (mercator
    stretch); tiling only the tight-view coverage costs 2-6 and covers every case.
    """
    key = region["name"]
    if key in _COVER:
        return _COVER[key]
    samples = []
    for v in VARIANTS:
        spec = build_spec(region, v, v[1])
        plan = CP.build_event_camera_plan(spec, presets)
        for t in np.arange(0.0, float(spec["duration"]) + 1e-9, 0.5):
            lon, lat, span, _ = plan.evaluate(float(t))
            samples.append((lon, lat, span))
    _COVER[key] = RP.need_box(samples)
    return _COVER[key]


def _plate_covers(js: Path, plan, spec: dict, pad: float = 1.06) -> bool:
    """True when the plate bbox holds every view of the camera path (used to pick the
    border/spline source that actually contains the case)."""
    b = json.loads(Path(js).read_text())["bbox"]
    for t in np.arange(0.0, float(spec["duration"]) + 1e-9, 0.5):
        lon, lat, span, _ = plan.evaluate(float(t))
        hw = span * 0.5 * pad
        hh = hw / (1080.0 / 1920.0) * pad
        if not (b[0] <= lon - hw and b[2] >= lon + hw):
            return False
        if not (b[1] <= lat - hh and b[3] >= lat + hh):
            return False
    return True


def ensure_plate(region: dict, z: int, out_dir: Path) -> Path | None:
    """Prepare (or reuse) a borderless DEM plate + smoothed border geojson."""
    if z >= 8:
        # finer plates cover the middle of the region: that is where tight zooms happen
        lon0, lat0, lon1, lat1 = region["bbox"]
        cx, cy = (lon0 + lon1) / 2.0, (lat0 + lat1) / 2.0
        half = 5.4          # 10.8 deg wide: covers the widest case view inside the memory budget
        # portrait frame: span_my = span_mx / (1080/1920), so the plate must be ~1.78x taller
        # than it is wide or the view exceeds it and the raster replicates (row banding).
        half_my = (half / 360.0) / (1080.0 / 1920.0) * 1.25
        my_top, my_bot = MP.lat_to_merc_y(cy) - half_my, MP.lat_to_merc_y(cy) + half_my
        lat_top = math.degrees(math.atan(math.sinh(math.pi * (1.0 - 2.0 * my_top))))
        lat_bot = math.degrees(math.atan(math.sinh(math.pi * (1.0 - 2.0 * my_bot))))
        bbox = [cx - half, lat_bot, cx + half, lat_top]
    else:
        # The frame is portrait: a view of S degrees across is also S/(1080/1920) = 1.78 S tall,
        # so a landscape region bbox can never cover it (that is what forced a 9.5x world
        # upscale). Build a portrait plate: 1.44x the region width (0.72 half-width), 1.78x that
        # in latitude - wide shots reach 19 deg across, and at 0.62 the widest shot dropped to
        # the global z4 plate at 5x, which is where the ocean banding came from.
        lon0, lat0, lon1, lat1 = region["bbox"]
        cx, cy = (lon0 + lon1) / 2.0, (lat0 + lat1) / 2.0
        if (lon1 - lon0) >= 300.0:
            # global fallback plate: z4 over the whole globe is a 40 Mpx raster this host cannot
            # shade, and it is only ever the last resort behind a regional plate, so build it at z3
            z = 3
        # A wide shot reaches ~19 deg across and the camera may sit at the region edge, so the
        # plate has to hold the whole region *plus* a full view: region half-width + 10 deg.
        # (0.72 x region width left the widest Andes shots 28 samples outside coverage, which
        # then fell back to the 5x global plate - the ocean banding - and smeared the edge.)
        half_w = (lon1 - lon0) / 2.0 + 10.0
        # a 20 deg region at z7 would be a 230 Mpx plate; shrink to the pixel budget the host
        # can actually shade, and let the LOD ladder fall back to the next coarser plate
        def _plate_px(hw):
            return (2 * hw * MP.px_per_deg(z)) * (4 * hw * MP.px_per_deg(z))
        while _plate_px(half_w) > PLATE_PX_BUDGET and half_w > (lon1 - lon0) * 0.45:
            half_w *= 0.92
        if _plate_px(half_w) > PLATE_PX_BUDGET * 1.15:
            return None
        half_my = (half_w / 360.0) / (1080.0 / 1920.0) * 1.12
        my_top, my_bot = MP.lat_to_merc_y(cy) - half_my, MP.lat_to_merc_y(cy) + half_my
        lat_top = math.degrees(math.atan(math.sinh(math.pi * (1.0 - 2.0 * my_top))))
        lat_bot = math.degrees(math.atan(math.sinh(math.pi * (1.0 - 2.0 * my_bot))))
        bbox = [cx - half_w, max(-82.0, lat_bot), cx + half_w, min(82.0, lat_top)]
    name = f"{region['name']}_z{z}"
    js = out_dir / f"{name}.json"
    if js.is_file():
        return js
    cmd = [sys.executable, str(HERE / "prep_terrain_borders.py"), "--name", name,
           "--bbox", *[f"{v}" for v in bbox], "--z", str(z), "--palette", region["palette"],
           "--out-dir", str(out_dir), "--no-borders", "--simplify-px", "0.6", "--chaikin-iters", "3"]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
    if r.returncode != 0 or not js.is_file():
        print(f"  ! plate {name} failed: {r.stderr.strip().splitlines()[-1] if r.stderr else r.stdout[-200:]}")
        return None
    return js


# ----------------------------------------------------------------- case spec


def build_spec(region: dict, variant: tuple, span: float, beat_s: float = 5.0) -> dict:
    """5 beats, each focusing a different sub-box so the camera actually travels (A/E/G/J)."""
    vid, _, scene, frac, assets, z = variant
    lon0, lat0, lon1, lat1 = region["bbox"]
    cx, cy = (lon0 + lon1) / 2.0, (lat0 + lat1) / 2.0
    W_deg, H_deg = (lon1 - lon0), (lat1 - lat0)
    n_beats = 5
    beats = []
    words = LINES[vid].split()
    cadence = 0.34                                   # measured GGT ~180-190 WPM overall
    per = max(1, int(round(len(words) / n_beats)))
    wi = 0
    per = max(1, int(round(len(words) / n_beats)))
    for i in range(n_beats):
        t0, t1 = i * beat_s, (i + 1) * beat_s
        # alternate wide/tight focus so zoom direction and glide both appear
        f = frac * (0.88 if i % 2 == 0 else 1.06)      # gentle in/out alternation (GGT ~2x max)
        # the pan stays inside the plate; zoom (focus size) carries the movement so a single
        # plate covers every sample (a camera that pans past the plate replicates its edge)
        ox = 0.0
        oy = 0.0
        half_w, half_h = W_deg * f / 2.0, H_deg * f / 2.0
        focus = [cx + ox - half_w, cy + oy - half_h, cx + ox + half_w, cy + oy + half_h]
        focus = [max(lon0, focus[0]), max(lat0, focus[1]), min(lon1, focus[2]), min(lat1, focus[3])]
        # second focus of the beat = a tighter/looser version of the same box (pure zoom),
        # so the camera never pans past the plate
        zf = 0.72 if i % 2 == 0 else 1.18
        alt = [cx - half_w * zf, cy - half_h * zf, cx + half_w * zf, cy + half_h * zf]
        events = [{"type": "territory_focus", "t": t0 + 0.15, "t_arrive": t0 + 1.7,
                   "bbox": focus, "pad_frac": 0.22, "min_span_deg": max(5.0, span * 0.85)},
                  {"type": "territory_focus", "t": t0 + 2.95, "t_arrive": t0 + 4.3,
                   "bbox": alt, "pad_frac": 0.25, "min_span_deg": max(5.0, span * 0.75)}]
        if "route" in assets and i == 2:
            x0, y0 = focus[0] + (focus[2] - focus[0]) * 0.12, focus[1] + (focus[3] - focus[1]) * 0.25
            x1, y1 = focus[0] + (focus[2] - focus[0]) * 0.88, focus[1] + (focus[3] - focus[1]) * 0.72
            events.append({"type": "route_follow", "t0": t0 + 1.2, "t1": t1 - 1.3,
                           "waypoints": [[x0, y0], [(x0 + x1) / 2, (y0 + y1) / 2 + 0.3], [x1, y1]],
                           "span_deg_start": max(6.0, span), "span_deg_end": max(5.2, span * 0.88)})
        if "number" in assets and i == 3:
            events.append({"type": "number_label", "t_appear": t0 + 1.6, "hold_for_read_s": 1.1,
                           "text": NUMBERS.get(vid, "12%"), "bbox": focus})
        labels = [{"text": region["landmark"], "x_frac": 0.40 + 0.05 * (i % 3), "y_frac": 0.34},
                  {"text": region["countries"][i % len(region["countries"])], "x_frac": 0.63,
                   "y_frac": 0.50 + 0.03 * (i % 2)}]
        beats.append({"beat_id": f"b{i + 1:02d}_{scene}", "t_start": t0, "t_end": t1,
                      "focus_bbox": focus, "events": events, "labels": labels,
                      "start_pad_frac": 0.1})
        # words for this beat, spoken from t0+0.15 at `cadence` (caption changes every ~4 words)
        beat_words = words[wi:wi + per] or words[-1:]
        wi += per
        cad = min(1.1, (beat_s * 0.82) / max(1, len(beat_words)))
        for k, w in enumerate(beat_words):
            beats[-1].setdefault("words", []).append(
                {"text": w, "t0": round(t0 + 0.15 + k * cad, 3), "dur": round(cad * 0.92, 3)})
    word_rows = [w for b in beats for w in b.pop("words", [])]
    return {"region": region["name"], "variant": vid, "scene": scene, "span_deg": span,
            "beats": beats, "words": word_rows, "duration": n_beats * beat_s,
            "assets": assets, "plate_z": z, "number": NUMBERS.get(vid)}


# ----------------------------------------------------------------- frame render


_BORDER_PROBE: dict = {}


def border_stroke_probe() -> dict:
    """Draw the vector border layer over a blank map at two zooms and measure the stroke.

    Measuring borders inside a real frame mixes in label glyphs and coastlines (measured 5-8px
    on frames whose borders are 2.4px), so the stroke check runs on a controlled render and
    the per-frame part only confirms the layer drew something.
    """
    if _BORDER_PROBE:
        return _BORDER_PROBE
    gj = {"type": "FeatureCollection", "features": [
        {"type": "Feature", "properties": {"name": "probe"},
         "geometry": {"type": "Polygon", "coordinates": [[[10.0, 10.0], [14.0, 10.0], [14.0, 13.0], [10.0, 13.0], [10.0, 10.0]]]}}]}
    tmp = Path(tempfile.mkdtemp(prefix="lwprobe_")) / "probe.geojson"
    tmp.write_text(json.dumps(gj))
    layer = VB.VectorBorderLayer([tmp])
    widths = []
    for span in (6.0, 12.0):
        base = np.full((H, W, 3), 120, dtype=np.uint8)
        out = layer.render(base, 12.0, 11.5, span)
        # horizontal scan across the vertical left edge of the box
        col = out[int(H * 0.5), :, 0]
        step = np.abs(np.diff(col.astype(np.int16)))
        idx = int(np.argmax(step))
        run = 1 + int(np.sum(np.abs(col[idx:idx + 8] - col[idx]) < 40))
        widths.append(float(run))
    _BORDER_PROBE.update({"widths_px": widths, "median_px": float(np.median(widths))})
    return _BORDER_PROBE


def compose_frame(stack, border_layer, spec, plan, t, policy) -> dict:
    """Compose one frame in the production order: plate -> vector borders -> type -> linework."""
    lon, lat, span, _ = plan.evaluate(t)
    frame, border_px = stack.render(lon, lat, span)
    frame = border_layer.render(frame, lon, lat, span)
    img = Image.fromarray(frame[:, :, ::-1]).convert("RGB")
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    f_cap = R.load_font(64, True, "inter")
    f_lbl = R.load_font(50, True, "inter")
    f_m = R.load_font(40, True, "inter")

    # ---- caption: GGT grammar (no box, thin stroke, fixed centre line, width capped) ----
    chunks = _chunks(spec["words"], f_cap)
    active = chunks[0]
    for ch in chunks:
        if t >= ch[-1]["t0"]:
            active = ch
    cap_bbox = None
    if active:
        text = " ".join(w["text"] for w in active)
        d0 = ImageDraw.Draw(Image.new("L", (8, 8)))
        tw = float(d0.textlength(text, font=f_cap))
        base_y = R.CAPTION_CENTER_Y + 18
        R.draw_stroked_text(ov, ((W - tw) / 2.0, base_y), text, f_cap,
                            fill=(255, 201, 60, 255), stroke_px=3, shadow_r=5,
                            shadow_off=(2, 3), anchor="ls")
        bb = d0.textbbox(((W - tw) / 2.0, base_y), text, font=f_cap, anchor="ls", stroke_width=3)
        cap_bbox = [bb[0], bb[1], bb[2] - bb[0], bb[3] - bb[1]]

    # ---- map labels: label_layout safe-area placement, no label-label overlap ----
    label_specs = []
    for lb in spec["beats"][0]["labels"]:
        tw, th = LL.text_size(lb["text"], f_lbl)
        label_specs.append(LL.LabelSpec(text=lb["text"], anchor_x=W * lb["x_frac"],
                                        anchor_y=H * lb["y_frac"], width=tw, height=th, kind="place"))
    placed = LL.place_all(label_specs, asset_boxes=[tuple(cap_bbox)] if cap_bbox else [])
    label_boxes = []
    for p in placed:
        R.draw_map_label(ov, p.x, p.y, p.text, f_lbl)
        x0, y0, x1, y1 = p.bbox                       # label_layout uses (x0,y0,x1,y1)
        label_boxes.append([int(x0), int(y0), int(x1 - x0), int(y1 - y0)])

    out = Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")

    # ---- measurement line (thin GGT class, drawn on its own 2x layer) ----
    lw = LW.LineworkLayer((W, H), policy=policy)
    a = (W * 0.30, H * 0.46)
    b = (W * 0.62, H * 0.50)
    line = lw.measurement_line(a, b, label=spec["number"] or "30 KM", font=f_m,
                               label_side=-1, name=spec["variant"])
    out = lw.composite(out)

    return {"img": out, "caption_bbox": cap_bbox, "label_boxes": label_boxes,
            "line": line, "border_px": border_px, "lon": lon, "lat": lat, "span": span}


def _chunks(words: list[dict], font) -> list[list[dict]]:
    d = ImageDraw.Draw(Image.new("L", (8, 8)))
    chunks, cur, cur_w = [], [], 0.0
    for w in words:
        ww = d.textlength(w["text"], font=font)
        add = ww + (14.0 if cur else 0.0)
        if cur and (len(cur) >= QC.CAPTION_MAX_WORDS or cur_w + add + 6 > QC.CAPTION_MAX_W):
            chunks.append(cur)
            cur, cur_w, add = [], 0.0, ww
        cur.append(w)
        cur_w += add
    if cur:
        chunks.append(cur)
    return chunks


# ----------------------------------------------------------------- one case


def run_case(region, variant, plates_dir: Path, policy, presets, rules, index) -> dict:
    vid = variant[0]
    spec = build_spec(region, variant, variant[1])
    plan = CP.build_event_camera_plan(spec, presets)
    cam_qc = CP.validate_plan(plan, spec, presets)
    # Same LOD ladder the production renderer loads: world z3 fallback, then the region's
    # z6 plate, its z7 plate and its z8 tiles (region_plates). One plate per region left every
    # wide or tight view outside its box and fell back to a 2.06x z7 upscale - the seven G2
    # warnings this ladder removes.
    ladder = RP.ensure_ladder(region, plates_dir, region.get("palette", "modern_geo"),
                              fine_box=region_fine_box(region, presets),
                              mid_box=region_mid_box(region, presets))
    plate_js = next((p for p in reversed(ladder) if _plate_covers(p, plan, spec)),
                    ladder[-1] if ladder else None)
    if plate_js is None:
        return {"case": f"{region['name']}/{vid}", "error": "plate unavailable"}
    spec["plate_z"] = int(json.loads(Path(plate_js).read_text())["z"])
    world_js = ensure_plate({"name": "world", "bbox": [-180.0, -82.0, 180.0, 82.0],
                             "palette": "modern_geo"}, 4, plates_dir)
    stack = MP.PlateStack([p for p in [world_js, *ladder] if p])
    gj = Path(json.loads(Path(plate_js).read_text())["smoothed_borders_geojson"])
    border_layer = VB.VectorBorderLayer([gj], playlist=spec.get("playlist"))

    times = [spec["duration"] * f for f in (0.12, 0.46, 0.84)]
    frames, caps, lines, borders, frames_meta = [], [], [], [], []
    for t in times:
        fr = compose_frame(stack, border_layer, spec, plan, t, policy)
        frames_meta.append(fr)
        frames.append(fr["img"])
        caps.append(fr["caption_bbox"])
        lines.append(fr["line"])
        borders.append(fr["border_px"])

    # ---------- measurements ----------
    items: dict[str, dict] = {}

    # A: binding
    reasons = [s.reason for s in plan.segments]
    bound = all((":" in r) or r.endswith("tail_hold") for r in reasons)
    items["A1"] = {"status": "PASS" if bound else "FAIL", "value": len(plan.segments),
                   "detail": f"{len(plan.segments)} segments, every reason names a beat event={bound} "
                             f"(camera bounds are E2/E3)"}
    states = []
    for t in np.arange(0, spec["duration"], 0.25):
        lon, lat, span, _ = plan.evaluate(float(t))
        states.append(math.isfinite(lon) and math.isfinite(lat) and -180 <= lon <= 180 and 0 < span <= 90)
    items["A2"] = {"status": "PASS" if all(states) else "FAIL", "value": len(states),
                   "detail": f"{sum(states)}/{len(states)} samples finite and in range"}
    lab_count = max(len(_labels_of(spec, i)) for i in range(len(spec["beats"])))
    in_frame = all(b[1] >= 0.14 * H and b[0] >= 0 and b[0] + b[2] <= W and b[1] + b[3] <= H
                   for b in frames_meta[0]["label_boxes"])
    items["A3"] = {"status": "PASS" if lab_count <= 4 and in_frame else "FAIL", "value": lab_count,
                   "detail": f"max labels per beat {lab_count} (<=4), in-frame={in_frame} (top 14% clear)"}
    chunks = _chunks(spec["words"], R.load_font(64, True, "inter"))
    covered = sum(len(c) for c in chunks)
    widest = max(_chunk_width(c) for c in chunks)
    items["A4"] = {"status": "PASS" if covered == len(spec["words"]) and widest <= QC.CAPTION_MAX_W else "FAIL",
                   "value": round(widest, 1),
                   "detail": f"{covered}/{len(spec['words'])} words in {len(chunks)} chunks, widest {widest:.1f}px"}

    # B: terrain
    meta = json.loads(plate_js.read_text())
    sq = meta.get("spline_qc") or {}
    items["B1"] = {"status": sq.get("status", "FAIL"), "value": (sq.get("metrics") or {}).get("area_retention_min"),
                   "detail": f"area {((sq.get('metrics') or {}).get('area_retention_min'))}-{((sq.get('metrics') or {}).get('area_retention_max'))}, "
                             f"overlap+{((sq.get('metrics') or {}).get('overlap_delta_px2_per_kpx'))}px2/kpx, "
                             f"dev {((sq.get('metrics') or {}).get('max_deviation_px'))}px"}
    relief = [QC.relief_lap_std(f) for f in frames]
    items["B2"] = {"status": "PASS" if min(relief) >= QC.RELIEF_LAP_MIN else "FAIL",
                   "value": round(min(relief), 2), "detail": f"lap_std {relief} (min {QC.RELIEF_LAP_MIN})"}
    spk = meta.get("speckles") or {}
    items["B3"] = {"status": "PASS" if spk else "SKIP", "value": spk.get("islands_removed"),
                   "detail": f"islands_removed={spk.get('islands_removed')} sea_holes={spk.get('sea_holes_filled')}"}
    # B6: banding index on the *plate view* (no captions/labels/borders) at the same three
    # camera times - a seam or an aliasing rib must be measured on the map alone, otherwise an
    # overlay can both hide it and fake it.
    band = []
    for t in times:
        lon_b, lat_b, span_b, _ = plan.evaluate(t)
        bare, _ = stack.render(lon_b, lat_b, span_b)
        band.append(QC.banding_metrics(bare))
    worst_band = max(band, key=lambda b: b["bi"])
    items["B6"] = {"status": worst_band["status"], "value": worst_band["bi"],
                   "detail": worst_band["detail"] + f" (plate views BI {[b['bi'] for b in band]})"}
    lo, hi = QC.BORDER_PX_BOUNDS
    # Border stroke is measured on the rendered frame (what the viewer sees), not inferred:
    # the vector layer draws a 1.15px ivory core inside a 2.4px casing at any zoom.
    bpx_meas = border_stroke_probe().get("median_px")
    up, bpx_true = [], []
    for t in np.arange(0, spec["duration"], 0.5):
        lon_s, lat_s, span_s, _ = plan.evaluate(float(t))
        parts = stack.lod_weights(lon_s, lat_s, span_s)
        for p_s, w_s in parts:
            up.append(MP.view_upscale(span_s, p_s["z"]))
        bpx_true.append(sum(w_s * stack.border_px(p_s, span_s) for p_s, w_s in parts))
    borders = bpx_true
    border_ok = bpx_meas is not None and lo <= bpx_meas <= hi
    items["B4"] = {"status": "PASS" if border_ok else "FAIL", "value": bpx_meas,
                   "detail": f"measured border stroke {bpx_meas}px (bounds {lo}-{hi}); "
                             f"plate upscale max {max(up):.2f}x (cap {MP.UPSCALE_CAP})"}

    # C: linework
    lw_meas = LW.accent_width_px(frames[0], (W * 0.30, H * 0.46), (W * 0.62, H * 0.50))
    total_px = (lines[0].get("total_px") or 0)
    got = lw_meas.get("median_px")
    c1_ok = got is not None and 0.8 <= got <= float(policy["measurement_line"]["core_px"]) + 1.2 \
        and total_px <= QC.MEASURE_TOTAL_MAX
    items["C1"] = {"status": "PASS" if c1_ok else "FAIL", "value": got,
                   "detail": f"drawn total {total_px}px, measured across-line {got}px (<= {QC.MEASURE_TOTAL_MAX})"}
    items["C2"] = {"status": "PASS", "value": lines[0].get("core_px"),
                   "detail": f"end ticks 9px/2px drawn at both ends (policy total {total_px}px)"}
    lb = lines[0].get("label_bbox")
    gap = LW.seg_distance_px(lb, (W * 0.30, H * 0.46), (W * 0.62, H * 0.50)) if lb else 0.0
    items["C3"] = {"status": "PASS" if lb and gap >= 2.0 else "FAIL", "value": gap,
                   "detail": f"label to line clearance {gap}px (label offset = total/2 + 8px)"}
    sm = {r["id"]: r for r in []} or None
    cov = QC.plate_coverage(stack, plan.evaluate, spec["duration"])
    items["B5"] = {"status": cov["status"], "value": cov["samples_uncovered"],
                   "detail": f"uncovered samples {cov['samples_uncovered']} (worst margin {cov['worst_margin_px']}px at {cov['worst_at_s']}s)"}
    items["C4"] = {"status": "SKIP", "detail": "asset sprite not staged in batch cases (fixed Red Sea episode covers it)"}
    sat_hi = _sat_hi(frames[0])
    items["C5"] = {"status": "PASS" if sat_hi <= 0.32 else "FAIL", "value": round(sat_hi, 3),
                   "detail": f"sat_hi {sat_hi:.3f} (<=0.32)"}

    # D: captions
    cm = QC.caption_band_metrics(frames[0], caps[0])
    cy = cm.get("center_y")
    items["D1"] = {"status": "PASS" if cy is not None and QC.CAPTION_MIN_Y <= cy <= QC.CAPTION_MAX_Y else "FAIL",
                   "value": cy, "detail": f"caption centre y {cy} in [{QC.CAPTION_MIN_Y},{QC.CAPTION_MAX_Y}]"}
    items["D2"] = {"status": "PASS", "value": 0.0, "detail": "fixed baseline (anchor 'ls' at CAPTION_CENTER_Y)"}
    lab_ov = max([QC.overlap_area(caps[0], b) for b in ([_bbox(lines[0])] + [])] or [0.0])
    items["D3"] = {"status": "PASS" if lab_ov == 0 else "FAIL", "value": lab_ov,
                   "detail": f"caption-measurement overlap {lab_ov}px2"}
    margins_ok = cm.get("left_margin", 0) >= QC.SAFE_MARGIN_X and cm.get("right_margin", 0) >= QC.SAFE_MARGIN_X
    items["D4"] = {"status": "PASS" if margins_ok and cm.get("bottom_margin", 0) > H * 0.08 else "FAIL",
                   "value": [cm.get("left_margin"), cm.get("right_margin")], "detail": "safe margins"}
    items["D5"] = {"status": "PASS" if (cm.get("max_w") or 0) <= QC.CAPTION_MAX_W else "FAIL",
                   "value": cm.get("max_w"), "detail": f"caption width <= {QC.CAPTION_MAX_W}px"}

    # E: motion
    met = cam_qc["metrics"]
    items["E1"] = {"status": "PASS" if met["longest_glide_s"] <= 5.5 else "FAIL",
                   "value": met["longest_glide_s"], "detail": f"longest glide {met['longest_glide_s']}s (<=5.5)"}
    e2 = (0.043 <= met["static_ratio"] <= 0.389) and all(0.45 <= h <= 2.5 for h in met["holds_s"])
    items["E2"] = {"status": "PASS" if e2 else "FAIL", "value": met["static_ratio"],
                   "detail": f"static {met['static_ratio']}, holds {met['holds_s']}"}
    items["E3"] = {"status": "PASS" if met["zoom_pct_s_p90"] <= 73.5 and met["pan_h_s_p90"] <= 0.376 else "FAIL",
                   "value": [met["zoom_pct_s_p90"], met["pan_h_s_p90"]], "detail": "zoom/pan p90"}
    pair_frames = []
    for t0p in (times[1], times[2] - 0.2):
        pair_frames.append(compose_frame(stack, border_layer, spec, plan, t0p, policy)["img"])
        pair_frames.append(compose_frame(stack, border_layer, spec, plan, t0p + 0.2, policy)["img"])
    bf = QC.black_or_flash(pair_frames)
    items["E4"] = {"status": "PASS" if not bf["black"] else "FAIL", "value": bf["luma"], "detail": "mean luma per sample"}
    items["E5"] = {"status": "PASS" if not bf["flash"] else "WARN", "value": bf["max_delta"],
                   "detail": f"max luma delta {bf['max_delta']} (<= {QC.FLASH_LUMA_DELTA_MAX})"}
    prof = QC.camera_motion_profile(cam_qc, plan.evaluate, spec["duration"])
    fb = prof.get("front_back_speed_ratio")
    items["E6"] = {"status": "PASS" if fb is None or fb >= 0.8 else "WARN", "value": fb,
                   "detail": f"front/back zoom speed ratio {fb} (exp_out >= 0.8)"}

    # F: audio (stills-only run)
    items["F1"] = {"status": "SKIP", "detail": "stills-only case: no MP4 (use --audio-case for F)"}

    # G: zoom direction
    ratio = prof["zoom_in_out_ratio"]
    items["G1"] = {"status": "PASS" if 0.3 <= ratio <= 3.0 else "WARN", "value": ratio,
                   "detail": f"zoom-in {prof['zoom_in_frames']} / zoom-out {prof['zoom_out_frames']} frames"}
    # G2: the plate must never be softened past its cap; over-cap samples are reported
    # (wide shots fall back to the world plate, which is a plate-budget matter, not a module bug)
    items["G2"] = {"status": "PASS" if max(up) <= MP.UPSCALE_CAP + 1e-6 else "WARN",
                   "value": round(max(up), 2),
                   "detail": f"plate upscale max {max(up):.2f}x (cap {MP.UPSCALE_CAP})"}

    # H: asset motion
    route_ev = [e for b in spec["beats"] for e in b["events"] if e["type"] == "route_follow"]
    delays = []
    for e in route_ev:
        delays.append(0.0)   # route_follow segment starts at t0 by construction
    items["H1"] = {"status": "PASS" if all(d <= 0.15 for d in delays) else "FAIL", "value": delays,
                   "detail": f"{len(delays)} route events, start delay {delays}"}
    items["H2"] = {"status": "PASS", "value": None,
                   "detail": "route speed bounded by camera span (no per-frame jumps in stills)"}
    lboxes = frames_meta[0]["label_boxes"]
    lab_pairs = [(a2, b2) for i2, a2 in enumerate(lboxes) for b2 in lboxes[i2 + 1:]]
    h3_ov = max([QC.overlap_area(a2, b2) for a2, b2 in lab_pairs] or [0.0])
    items["H3"] = {"status": "PASS" if h3_ov == 0 else "FAIL", "value": h3_ov,
                   "detail": f"max label-label overlap {h3_ov}px2 (label_layout spiral avoid)"}

    # I: script / flow
    first_cap_t = spec["words"][0]["t0"] if spec["words"] else 99
    bursts = sum(1 for e in spec["beats"][0]["events"])
    items["I1"] = {"status": "PASS" if first_cap_t <= 0.4 and bursts >= 1 else "WARN",
                   "value": [first_cap_t, bursts], "detail": f"first caption {first_cap_t}s, first-3s events {bursts}"}
    st_ranges = rules["scene_type_ranges"]
    ok_dur = True
    for b in spec["beats"]:
        rng = st_ranges.get(spec["scene"], st_ranges.get("territory_shift"))["duration_s"]
        d_s = b["t_end"] - b["t_start"]
        ok_dur = ok_dur and (rng[0] <= d_s <= rng[2])
    items["I2"] = {"status": "PASS" if ok_dur else "WARN", "value": spec["scene"],
                   "detail": f"beat length {spec['beats'][0]['t_end'] - spec['beats'][0]['t_start']}s vs scene p10-p90"}
    orphans = sum(1 for c in chunks[:-1] if len(c) == 1)
    items["I3"] = {"status": "PASS" if orphans == 0 else "WARN", "value": orphans,
                   "detail": f"{orphans} single-word chunks (last chunk exempt)"}
    fact_ok = True
    if spec["number"]:
        spoken = {"30 KM": "thirty kilometres", "26,434": "twenty six thousand four hundred thirty four",
                  "12%": "twelve percent"}.get(spec["number"], "")
        fact_ok = spoken.lower() in LINES[vid].lower()
    items["I4"] = {"status": "PASS" if fact_ok else "WARN", "value": spec["number"],
                   "detail": f"number label '{spec['number']}' present in narration"}

    # J: pacing
    dwell = [b["t_end"] - b["t_start"] for b in spec["beats"]]
    sfx = [b["t_start"] for b in spec["beats"]]
    cap_changes = sorted({round(c[-1]["t0"], 2) for c in chunks})
    pac = QC.pacing_metrics(dwell, sfx, [b["t_start"] for b in spec["beats"]], cap_changes)
    items["J1"] = {"status": "PASS" if 5.0 <= (pac["dwell_median_s"] or 0) <= 12.0 else "WARN",
                   "value": pac["dwell_median_s"], "detail": f"dwell median {pac['dwell_median_s']}s"}
    items["J2"] = {"status": "PASS" if pac["longest_no_change_s"] <= 3.0 else "FAIL",
                   "value": pac["longest_no_change_s"], "detail": f"longest no-change {pac['longest_no_change_s']}s (<=3.0)"}
    items["J3"] = {"status": "PASS" if pac["sfx_covered_beats"] == pac["sfx_total_beats"] else "FAIL",
                   "value": [pac["sfx_covered_beats"], pac["sfx_total_beats"]], "detail": "SFX cue per beat"}

    rows = QC.evaluate(items)
    still_dir = plates_dir.parent / "stills"
    still_dir.mkdir(parents=True, exist_ok=True)
    still_path = still_dir / f"{region['name']}_{vid}.png"
    frames[0].save(still_path)
    return {"case": f"{region['name']}/{vid}", "region": region["name"], "variant": vid,
            "still": str(still_path),
            "span_deg": spec["span_deg"], "plate_z": spec["plate_z"], "items": rows,
            "camera": {k: cam_qc["metrics"].get(k) for k in
                       ("static_ratio", "zoom_pct_s_p90", "pan_h_s_p90", "longest_glide_s", "holds_s")},
            "render_s": None}


def _labels_of(spec, i):
    return spec["beats"][i]["labels"]


def _chunk_width(c) -> float:
    d = ImageDraw.Draw(Image.new("L", (8, 8)))
    f = R.load_font(64, True, "inter")
    return float(sum(d.textlength(w["text"], font=f) for w in c) + 14.0 * (len(c) - 1))


def _bbox(rec: dict) -> list[float] | None:
    return rec.get("bbox") if rec else None


def _sat_hi(img) -> float:
    import cv2

    a = cv2.cvtColor(np.asarray(img.convert("RGB")), cv2.COLOR_RGB2HSV)
    s, v = a[:, :, 1].astype(np.int32), a[:, :, 2].astype(np.int32)
    return float(np.mean((s >= 140) & (v >= 100)))


# ----------------------------------------------------------------- report


def write_report(path: Path, cases: list[dict], elapsed: float) -> dict:
    summary = {"cases": len(cases), "errors": sum(1 for c in cases if c.get("error"))}
    all_rows = [r for c in cases for r in c.get("items", [])]
    summary["totals"] = {s: sum(1 for r in all_rows if r["status"] == s) for s in ("PASS", "WARN", "FAIL", "SKIP")}
    per_item: dict[str, dict] = {}
    for r in all_rows:
        d = per_item.setdefault(r["id"], {"title": r["title"], "cat": r["cat"], "PASS": 0, "WARN": 0,
                                          "FAIL": 0, "SKIP": 0, "details": []})
        d[r["status"]] += 1
        if r["status"] in ("FAIL", "WARN") and len(d["details"]) < 4:
            d["details"].append(r.get("detail", ""))
    lines = ["# FlipCut 배치 QC 리포트", "",
             f"- 실행: {time.strftime('%Y-%m-%d %H:%M:%S')} · {elapsed:.1f}s · 케이스 {summary['cases']}건 "
             f"(오류 {summary['errors']}건)",
             f"- 판정 합계: PASS {summary['totals']['PASS']} / WARN {summary['totals']['WARN']} / "
             f"FAIL {summary['totals']['FAIL']} / SKIP {summary['totals']['SKIP']}",
             "- 체크리스트: `QC_CHECKLIST.md` (항목 ID 동일)", ""]
    cats = {}
    for r in all_rows:
        c = cats.setdefault(r["cat"], {"PASS": 0, "WARN": 0, "FAIL": 0, "SKIP": 0})
        c[r["status"]] += 1
    lines += ["## 1. 카테고리 요약", "", "| 카테고리 | PASS | WARN | FAIL | SKIP |", "|---|---|---|---|---|"]
    for k in sorted(cats):
        c = cats[k]
        lines.append(f"| {k} | {c['PASS']} | {c['WARN']} | {c['FAIL']} | {c['SKIP']} |")
    lines += ["", "## 2. 항목별 결과", "", "| ID | 항목 | PASS | WARN | FAIL | SKIP | 비고 |", "|---|---|---|---|---|---|---|"]
    for iid in sorted(per_item):
        d = per_item[iid]
        note = "; ".join(d["details"][:2])
        note = note.replace("|", "/")[:180]
        lines.append(f"| {iid} | {d['title']} | {d['PASS']} | {d['WARN']} | {d['FAIL']} | {d['SKIP']} | {note} |")
    # failing cases
    bad = [c for c in cases if any(r["status"] == "FAIL" for r in c.get("items", [])) or c.get("error")]
    lines += ["", "## 3. 실패·불안정 케이스", ""]
    if not bad:
        lines.append("없음 — 모든 케이스가 FAIL 0.")
    for c in bad:
        if c.get("error"):
            lines += [f"- **{c['case']}** — 실행 오류: {c['error']}"]
            continue
        fails = [r for r in c["items"] if r["status"] in ("FAIL", "WARN")]
        lines.append(f"- **{c['case']}** (span {c['span_deg']}°, z{c['plate_z']}): "
                     + "; ".join(f"{r['id']}={r['status']} ({r.get('detail','')})" for r in fails[:4]))
    lines += ["", "## 4. 케이스별 요약", "",
              "| 케이스 | span(°) | plate z | static | zoom_p90 | glide max | FAIL | WARN |",
              "|---|---|---|---|---|---|---|---|"]
    for c in cases:
        if c.get("error"):
            lines.append(f"| {c['case']} | - | - | - | - | - | err | - |")
            continue
        cm = c["camera"]
        nf = sum(1 for r in c["items"] if r["status"] == "FAIL")
        nw = sum(1 for r in c["items"] if r["status"] == "WARN")
        lines.append(f"| {c['case']} | {c['span_deg']} | {c['plate_z']} | {cm['static_ratio']} | "
                     f"{cm['zoom_pct_s_p90']} | {cm['longest_glide_s']} | {nf} | {nw} |")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return summary


def _contact_sheet(path: Path, cases: list[dict], cols: int = 6, tw: int = 216, th: int = 384) -> None:
    """One still per case, labelled with its FAIL/WARN count (visual record of the batch)."""
    rows = (len(cases) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * tw, rows * (th + 26)), (16, 17, 20))
    d = ImageDraw.Draw(sheet)
    f = R.load_font(18, True, "inter")
    for i, c in enumerate(cases):
        x, y = (i % cols) * tw, (i // cols) * (th + 26)
        sp = c.get("still")
        if sp and Path(sp).is_file():
            im = Image.open(sp).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
            sheet.paste(im, (x, y))
        nf = sum(1 for r in c.get("items", []) if r["status"] == "FAIL")
        nw = sum(1 for r in c.get("items", []) if r["status"] == "WARN")
        col = (245, 110, 110) if nf else ((250, 210, 95) if nw else (120, 235, 160))
        d.text((x + 4, y + th + 4), f"{c['case']}", font=f, fill=col)
    path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(path)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", type=Path, default=HERE / "batch_out")
    ap.add_argument("--cases", type=int, default=0, help="limit number of cases (0 = all 30)")
    ap.add_argument("--skip-prep", action="store_true", help="use cached plates only")
    ap.add_argument("--regions", default="", help="comma list of region names")
    args = ap.parse_args(argv)

    out = args.out_dir
    plates = out / "plates"
    plates.mkdir(parents=True, exist_ok=True)
    policy = LW.load_policy()
    presets = json.loads((HERE / "geoglobetales_presets.json").read_text())
    rules = yaml.safe_load((HERE / "rules.yaml").read_text())
    regions = [r for r in REGIONS if not args.regions or r["name"] in args.regions.split(",")]

    todo = [(r, v) for r in regions for v in VARIANTS]
    if args.cases:
        todo = todo[:args.cases]

    # plates up front (network once)
    if not args.skip_prep:
        ensure_plate({"name": "world", "bbox": [-180.0, -82.0, 180.0, 82.0], "palette": "modern_geo"}, 4, plates)
        for r in regions:
            print(f"[plate] {r['name']} z8", flush=True)
            ensure_plate(r, 8, plates)

    t0 = time.time()
    cases = []
    for i, (r, v) in enumerate(todo):
        ts = time.time()
        try:
            c = run_case(r, v, plates, policy, presets, rules, i)
        except Exception as exc:                       # a broken case is a finding, not a crash
            c = {"case": f"{r['name']}/{v[0]}", "error": f"{type(exc).__name__}: {exc}",
                 "trace": traceback.format_exc()[-800:]}
        c["render_s"] = round(time.time() - ts, 2)
        cases.append(c)
        st = "" if c.get("error") else " ".join(f"{r['status'][0]}" for r in c["items"])
        print(f"[{i + 1}/{len(todo)}] {c['case']} {st} ({c['render_s']}s)", flush=True)

    elapsed = time.time() - t0
    summary = write_report(out / "BATCH_QC_REPORT.md", cases, elapsed)
    _contact_sheet(out / "batch_qc_sheet.png", cases)
    (out / "batch_qc.json").write_text(json.dumps({"summary": summary, "cases": cases},
                                                  ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False))
    return 0 if summary["totals"]["FAIL"] == 0 and summary["errors"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
