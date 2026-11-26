#!/usr/bin/env python3
"""Full-length GGT-style episode MP4 for several scenarios (narration -> motion -> assets -> audio).

The Red Sea episode in render_full_episode.py is one hand-tuned script; this renderer runs the
same production stack over a scenario table, so the parts a stills batch cannot measure are
actually exercised per episode:
  * edge-tts narration per beat, word-timed captions
  * event-bound camera plan (camera_planner) with zoom in/out, glides and holds
  * plate stack (global fallback + regional z6/z7/z8) and screen-space vector borders
  * asset layer: animated shipping route + cargo sprite, strike arrows, number callout, labels
  * narration + SFX mix (loudnorm -15 LUFS), then x264 1080x1920p30
  * QC sidecars: camera plan, banding index on rendered frames, audio pace, motion strip

  python3 render_episode_mp4.py --scenario redsea_choke --plates-dir batch_out/plates \
      --out-mp4 <path>.mp4 [--max-seconds 0] [--dry-run]
"""
from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
import yaml
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import camera_planner as CP  # noqa: E402
import ggt_env as GE  # noqa: E402
import multi_plate as MP  # noqa: E402
import qc_checklist as QC  # noqa: E402
import render_event_test as R  # noqa: E402
import vector_borders as VB  # noqa: E402

W, H, FPS = R.W, R.H, R.FPS
YELLOW, WHITE, ROUTE_C = (255, 201, 60), (255, 255, 255), (255, 232, 168)

SCENARIOS: dict[str, dict] = {
    "redsea_choke": {
        "title": "Bab el-Mandeb choke point", "region": "redsea", "palette": "modern_geo",
        "bbox": [32.0, 12.0, 50.0, 31.0], "landmark": "Bab el-Mandeb", "countries": ["Yemen", "Egypt", "Saudi Arabia"],
        "route": [(51.0, 12.6), (45.0, 12.0), (43.4, 12.6), (41.5, 15.8), (39.0, 20.0), (36.5, 24.0), (33.8, 27.6)],
        "ship_beat": 1, "number": ("12%", "WORLD TRADE"), "number_beat": 0,
        "attacks": [(42.0, 14.9), (42.9, 13.4), (43.6, 12.35)], "attack_beat": 3,
        "lines": [
            ("hook_3step_pullout", "Twelve percent of all world trade squeezes through one narrow gap at the bottom of the Red Sea. Two continents face each other here across less than thirty kilometres of water."),
            ("route_or_corridor", "Every tanker from Asia sails north through this channel before it reaches open water. The queue of hulls runs for days, and the cost of a delay is paid by everyone downstream."),
            ("battle_or_chokepoint_flash", "At its narrowest the passage is only thirty kilometres wide, with no second lane. Two headlands stand almost face to face, and the deep water runs in one line."),
            ("battle_or_chokepoint_flash", "From the Yemeni shore, missiles and drones began hitting ships passing through the strait. Insurance for a single crossing rose by hundreds of thousands of dollars in a week."),
            ("territory_shift", "So the shipping lines turned south, around Africa, and paid for the extra weeks. The shortest route on the map stopped being the cheapest one."),
        ],
    },
    "panama_canal": {
        "title": "Panama Canal drought queue", "region": "panama", "palette": "modern_geo",
        "bbox": [-85.0, 3.0, -68.0, 16.0], "landmark": "Panama Canal", "countries": ["Panama", "Colombia", "Costa Rica"],
        "route": [(-79.9, 9.3), (-79.6, 9.05), (-79.4, 8.9), (-79.1, 8.75)],
        "ship_beat": 2, "number": ("14", "SHIPS A DAY"), "number_beat": 3,
        "attacks": [], "attack_beat": -1,
        "lines": [
            ("hook_3step_pullout", "This channel carries five percent of world sea trade through a single stretch of lock gates. Every container from Asia to the American east coast is routed through them."),
            ("territory_shift", "Panama is a thin country, and the canal cuts it at its narrowest point between two oceans. The distance from the Atlantic to the Pacific is only about eighty kilometres."),
            ("route_or_corridor", "Ships are lifted eighty five feet by fresh water, lock by lock, from the Atlantic to the Pacific. Every lift drains a lake that a single bad season can empty."),
            ("comparison_or_reveal", "In a bad drought the lake feeding the locks falls, and daily crossings drop from thirty six to fourteen. That is a third of the traffic, gone for a year."),
            ("territory_shift", "So the queues grow offshore, and shippers pay millions for the few remaining slots. Some hulls wait weeks for a single crossing date."),
        ],
    },
    "baltic_islands": {
        "title": "Gotland and the Baltic gate", "region": "baltic", "palette": "modern_geo",
        "bbox": [9.0, 53.0, 31.0, 67.0], "landmark": "Gotland", "countries": ["Sweden", "Finland", "Poland"],
        "route": [(14.0, 54.4), (18.0, 55.6), (19.2, 57.6), (21.0, 59.4), (23.5, 60.2)],
        "ship_beat": 1, "number": ("2,000", "KM OF COAST"), "number_beat": 2,
        "attacks": [], "attack_beat": -1,
        "lines": [
            ("hook_3step_pullout", "One island in the middle of the Baltic watches every ship that enters the northern sea. It is the first land a hull sees coming east out of the Danish straits."),
            ("route_or_corridor", "All traffic to Stockholm, Helsinki and Saint Petersburg passes within sight of its western shore. The channel between the island and the coast is barely wide enough for two vessels."),
            ("territory_shift", "Gotland belongs to Sweden, and it sits two hundred kilometres from the Russian coast. Whoever bases there covers the whole northern basin with radar."),
            ("battle_or_chokepoint_flash", "So both fleets plan for the same water, and the same narrow approach. Every exercise in the Baltic reads like a rehearsal for this island."),
            ("comparison_or_reveal", "Whoever holds the island holds the entrance to the whole northern basin. That is why a quiet farming island keeps appearing in defence budgets."),
        ],
    },
    "andes_strike": {
        "title": "Atacama corridor", "region": "andes", "palette": "modern_geo",
        "bbox": [-79.0, -31.0, -63.0, -9.0], "landmark": "Atacama", "countries": ["Chile", "Peru", "Bolivia"],
        "route": [(-70.4, -23.6), (-70.6, -20.2), (-71.0, -17.0), (-71.3, -14.0)],
        "ship_beat": 1, "number": ("30%", "WORLD LITHIUM"), "number_beat": 2,
        "attacks": [(-69.5, -23.0), (-68.8, -20.5)], "attack_beat": 3,
        "lines": [
            ("hook_3step_pullout", "This desert holds the lithium that every battery on earth needs. It sits in salt flats four kilometres above the sea, on the border of three countries."),
            ("route_or_corridor", "It leaves by two ports on a coast where the mountains drop straight into the sea. One road runs the whole length of the corridor, and there is no second one."),
            ("comparison_or_reveal", "Chile alone supplies nearly a third of the world's lithium, from lakes under a plateau four kilometres up. Every kilo leaves by truck, down a single switchback road."),
            ("battle_or_chokepoint_flash", "One road, one border crossing, and every truck is a strategic asset. A blocked pass stops the supply of an entire industry."),
            ("territory_shift", "That is why the corridor is watched as closely as any strait. The map looks empty, but nothing on it is unimportant."),
        ],
    },
    "southchina_strait": {
        "title": "Malacca and the South China Sea", "region": "southchina", "palette": "modern_geo",
        "bbox": [103.0, 1.0, 124.0, 24.0], "landmark": "Malacca Strait", "countries": ["Malaysia", "Vietnam", "Philippines"],
        "route": [(103.6, 1.3), (101.4, 2.9), (100.4, 4.6), (99.2, 6.6), (98.0, 8.2), (100.6, 10.2), (104.0, 9.6)],
        "ship_beat": 2, "number": ("80%", "CHINA OIL"), "number_beat": 1,
        "attacks": [], "attack_beat": -1,
        "lines": [
            ("hook_3step_pullout", "Most of the oil that China burns enters through one strait barely twenty kilometres wide. At its narrowest the shipping lane is one and a half kilometres across."),
            ("comparison_or_reveal", "Around eighty percent of its imported crude passes Malacca, then turns north through the South China Sea. That single line of hulls is the country's energy lifeline."),
            ("route_or_corridor", "Every hull on that route crosses three contested seas before it reaches a refinery. The reefs along the way are charted as carefully as the shipping lanes."),
            ("territory_shift", "So the reefs and the fishing grounds along the way are measured like military ground. A runway on a reef changes the map for every tanker behind it."),
            ("battle_or_chokepoint_flash", "A closure here is not a shipping problem, it is an energy problem. The price lands on every factory that runs on imported fuel."),
        ],
    },
}

SCENE_SPAN = {"hook_3step_pullout": 0.62, "route_or_corridor": 0.48, "territory_shift": 0.52,
              "battle_or_chokepoint_flash": 0.34, "comparison_or_reveal": 0.45}


def build_beats(sc: dict, infos: list[dict], gap: float = 0.32) -> tuple[list[dict], list[dict], float]:
    beats, words_all, t = [], [], 0.08
    lon0, lat0, lon1, lat1 = sc["bbox"]
    cx, cy = (lon0 + lon1) / 2.0, (lat0 + lat1) / 2.0
    for i, ((scene, _text), info) in enumerate(zip(sc["lines"], infos)):
        t0, t1 = t, t + info["dur"] + gap
        f = SCENE_SPAN.get(scene, 0.5)
        half_w = (lon1 - lon0) * f / 2.0
        half_h = (lat1 - lat0) * f / 2.0
        # drift the focus box so the camera travels between beats
        ox = ((i % 3) - 1) * (lon1 - lon0) * 0.05
        oy = ((i % 2) * 2 - 1) * (lat1 - lat0) * 0.04
        focus = [max(lon0, cx + ox - half_w), max(lat0, cy + oy - half_h),
                 min(lon1, cx + ox + half_w), min(lat1, cy + oy + half_h)]
        zoomed = [cx + (focus[0] - cx) * 0.72, cy + (focus[1] - cy) * 0.72,
                  cx + (focus[2] - cx) * 0.72, cy + (focus[3] - cy) * 0.72]
        # three event-bound camera moves per beat: wide arrival, push-in, then a held frame
        # (same bbox -> the planner emits a hold >= 0.5 s, which is what the camera gate needs)
        dur = t1 - t0
        # four event-bound camera moves per beat: wide arrival, push-in, drift, then a short
        # held frame (same bbox twice -> the planner emits a hold of 0.45-2.5 s, what the gate wants)
        dur = t1 - t0
        drift = [cx + (zoomed[0] - cx) * 1.12, cy + (zoomed[1] - cy) * 1.12,
                 cx + (zoomed[2] - cx) * 1.12, cy + (zoomed[3] - cy) * 1.12]
        events = [{"type": "territory_focus", "t": t0 + 0.10, "t_arrive": t0 + 0.10 + min(1.1, dur * 0.18),
                   "bbox": focus, "pad_frac": 0.20, "min_span_deg": max(5.2, (lon1 - lon0) * 0.20)},
                  {"type": "territory_focus", "t": t0 + dur * 0.34, "t_arrive": t0 + dur * 0.34 + min(1.3, dur * 0.18),
                   "bbox": zoomed, "pad_frac": 0.22, "min_span_deg": max(4.6, (lon1 - lon0) * 0.15)},
                  {"type": "territory_focus", "t": t0 + dur * 0.66, "t_arrive": t1 - 1.75,
                   "bbox": drift, "pad_frac": 0.22, "min_span_deg": max(4.6, (lon1 - lon0) * 0.15)},
                  {"type": "territory_focus", "t": t1 - 1.75, "t_arrive": t1 - 0.55,
                   "bbox": drift, "pad_frac": 0.22, "min_span_deg": max(4.6, (lon1 - lon0) * 0.15)}]
        if i == sc["number_beat"] and sc.get("number"):
            events.append({"type": "number_label", "t_appear": t0 + 1.1, "hold_for_read_s": 1.0,
                           "text": sc["number"][0], "bbox": zoomed})
        # the shipping route is an asset-layer animation; the camera stays inside its own bounds
        # (route_follow across a 10 deg route breaks the single-glide and pan bounds)
        # label anchors differ per beat (3 spots, rotating): a label that changes text while
        # sitting within 32px of the previous one reads as a scale pop (qc_motion_strip)
        spots = [(0.30, 0.26), (0.66, 0.44), (0.36, 0.66)]
        lx, ly = spots[i % 3]
        labels = []
        if i % 2 == 0:
            labels.append({"text": sc["landmark"], "lon": cx, "lat": cy})
        labels.append({"text": sc["countries"][i % len(sc["countries"])],
                       "lon": lon0 + (lon1 - lon0) * lx, "lat": lat0 + (lat1 - lat0) * ly})
        w0 = len(words_all)
        words_all += [{"text": w["text"], "t0": round(t0 + w["t0"], 3), "dur": round(w["dur"], 3)} for w in info["words"]]
        beats.append({"beat_id": f"b{i + 1:02d}_{scene}", "scene": scene, "t_start": round(t0, 3),
                      "t_end": round(t1, 3), "focus_bbox": focus, "events": events, "labels": labels,
                      "word_idx": [w0, len(words_all)]})
        t = t1
    return beats, words_all, t


def caption_chunks(words: list[dict], font, max_w: float = 848.0, max_words: int = 4) -> list[list[dict]]:
    """Width-aware caption chunks: <=4 words AND <=848px (rules.yaml subtitle_max_width_px).

    draw_ggt_captions groups by 4 words only, so a beat whose words are long prints a single
    930px line - over the measured GGT caption width (motion_strip_qc FAIL >=848px).
    """
    d = ImageDraw.Draw(Image.new("L", (8, 8)))
    chunks, cur, cur_w = [], [], 0.0
    for w in words:
        ww = float(d.textlength(w["text"], font=font))
        if cur and (len(cur) >= max_words or cur_w + 14.0 + ww > max_w):
            chunks.append(cur)
            cur, cur_w = [], 0.0
        cur.append(w)
        cur_w += ww + (14.0 if len(cur) > 1 else 0.0)
    if cur:
        chunks.append(cur)
    return chunks


def active_words(spec: dict, t: float, font=None) -> list[dict]:
    for b in spec["beats"]:
        if b["t_start"] <= t < b["t_end"]:
            a, z = b["word_idx"]
            words = spec["words"][a:z]
            if font is None:
                return words
            for ch in caption_chunks(words, font):
                if not ch:
                    continue
                if t <= ch[-1]["t0"] + ch[-1]["dur"] + 0.18:
                    return ch
            return caption_chunks(words, font)[-1] if words else []
    return []


def route_progress(sc: dict, t: float, beats: list[dict]) -> tuple[float, int]:
    """0..1 progress of the shipping route, plus the beat index that owns it."""
    bi = sc["ship_beat"]
    if not sc.get("route") or bi < 0 or bi >= len(beats):
        return 1.0, -1
    b = beats[bi]
    if t < b["t_start"]:
        return 0.0, bi
    if t >= b["t_end"]:
        return 1.0, bi
    return (t - b["t_start"]) / max(1e-6, b["t_end"] - b["t_start"]), bi


def draw_route(ov: Image.Image, sc: dict, t: float, beats: list[dict], plan, f_lbl) -> None:
    if not sc.get("route"):
        return
    lon, lat, span, _ = plan.evaluate(t)
    frac, bi = route_progress(sc, t, beats)
    pts = [R.cam_to_screen_xy(lo, la, lon, lat, span, PLATE_META) for lo, la in sc["route"]]
    n = len(pts) - 1
    shown = max(1, min(n, int(math.ceil(frac * n))))
    d = ImageDraw.Draw(ov)
    for i in range(shown):
        a, b = pts[i], pts[i + 1]
        k = 1.0 if i < shown - 1 else (frac * n - (shown - 1))
        end = (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k)
        d.line([a, end], fill=ROUTE_C + (235,), width=5, joint="curve")
        d.line([a, end], fill=(120, 88, 40, 200), width=9, joint="curve") if False else None
    if frac > 0 and shown < len(pts):
        head = pts[shown - 1]
        ang = math.atan2(pts[shown][1] - head[1], pts[shown][0] - head[0])
        R.draw_ship_icon(d, head[0], head[1], ang, size=19.0)


def draw_attacks(ov: Image.Image, sc: dict, beat_idx: int, t: float, beats: list[dict], plan) -> None:
    if not sc.get("attacks") or beat_idx != sc.get("attack_beat", -1):
        return
    b = beats[beat_idx]
    lon, lat, span, _ = plan.evaluate(t)
    d = ImageDraw.Draw(ov)
    for i, (tx, ty) in enumerate(sc["attacks"]):
        t_on = b["t_start"] + 0.5 + i * 0.55
        if t < t_on:
            continue
        age = min(1.0, (t - t_on) / 0.45)
        hx, hy = R.cam_to_screen_xy(tx, ty, lon, lat, span, PLATE_META)
        # strike arrow comes in from the inland side of the target
        ox, oy_ = hx + 90, hy - 150
        ex, ey = hx + (ox - hx) * (1 - age), hy + (oy_ - hy) * (1 - age)
        d.line([(ex, ey), (hx, hy)], fill=(228, 68, 52, int(240 * age)), width=7)
        # head
        dx, dy = hx - ex, hy - ey
        L = max(1e-3, math.hypot(dx, dy))
        ux, uy = dx / L, dy / L
        d.polygon([(hx, hy), (hx - ux * 22 - uy * 11, hy - uy * 22 + ux * 11),
                   (hx - ux * 22 + uy * 11, hy - uy * 22 - ux * 11)], fill=(228, 68, 52, int(250 * age)))
        r = 6 + 16 * age
        d.ellipse([hx - r, hy - r, hx + r, hy + r], outline=(255, 176, 66, int(220 * (1 - age * 0.4))), width=3)


PLATE_META: dict = {}


def compose(stack, border_layer, spec, plan, sc, t: float, fonts: dict) -> Image.Image:
    lon, lat, span, _ = plan.evaluate(t)
    frame, _ = stack.render(lon, lat, span)
    frame = border_layer.render(frame, lon, lat, span)
    img = Image.fromarray(frame[:, :, ::-1]).convert("RGB")
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw_route(ov, sc, t, spec["beats"], plan, fonts["lbl"])
    beat_idx = next((i for i, b in enumerate(spec["beats"]) if b["t_start"] <= t < b["t_end"]), -1)
    if beat_idx >= 0:
        draw_attacks(ov, sc, beat_idx, t, spec["beats"], plan)
        for lb in spec["beats"][beat_idx]["labels"]:
            sx, sy = R.cam_to_screen_xy(lb["lon"], lb["lat"], lon, lat, span, PLATE_META)
            if 0 <= sx <= W and 0 <= sy <= H:
                R.draw_map_label(ov, sx, sy, lb["text"], fonts["lbl"])
        for ev in spec["beats"][beat_idx]["events"]:
            if ev["type"] == "number_label" and t >= ev["t_appear"]:
                bx = (ev["bbox"][0] + ev["bbox"][2]) / 2.0
                by = (ev["bbox"][1] + ev["bbox"][3]) / 2.0
                sx, sy = R.cam_to_screen_xy(bx, by, lon, lat, span, PLATE_META)
                num, unit = sc["number"]
                R.draw_map_number(ov, sx, sy - 180, num, unit, f_num=fonts["num"], f_unit=fonts["unit"])
    R.draw_ggt_captions(ov, active_words(spec, t, fonts["cap"]), t, fonts["cap"])
    return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenario", required=True, choices=sorted(SCENARIOS))
    ap.add_argument("--plates-dir", type=Path, default=HERE / "batch_out" / "plates")
    ap.add_argument("--out-mp4", type=Path, required=True)
    ap.add_argument("--work-dir", type=Path, default=None)
    ap.add_argument("--voice", default="en-US-BrianNeural")
    ap.add_argument("--rate", default="+0%", help="GGT measured overall 179-183 WPM: +5%% spoke 197-221")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--max-seconds", type=float, default=0.0, help="render only the first N seconds (smoke test)")
    ap.add_argument("--preset", default="veryfast", help="x264 preset (default veryfast: 1080p30 in real time on 2 cores)")
    ap.add_argument("--from-s", type=float, default=0.0, help="first frame time (chunked render)")
    ap.add_argument("--to-s", type=float, default=0.0, help="last frame time (0 = end); chunks are muxed with the audio afterwards")
    ap.add_argument("--no-audio", action="store_true", help="render a silent video chunk")
    args = ap.parse_args()
    sc = SCENARIOS[args.scenario]
    work = args.work_dir or (GE.work_dir("flipcut_episodes") / args.scenario)
    work.mkdir(parents=True, exist_ok=True)
    args.out_mp4.parent.mkdir(parents=True, exist_ok=True)
    stem = args.out_mp4.with_suffix("")

    presets = json.loads((HERE / "geoglobetales_presets.json").read_text())

    # 1. narration
    tts_dir = work / "tts"
    tts_dir.mkdir(exist_ok=True)
    cache = tts_dir / "lines.json"
    texts = [t for _, t in sc["lines"]]
    if cache.is_file() and json.loads(cache.read_text()).get("texts") == texts:
        infos = json.loads(cache.read_text())["infos"]
    else:
        print(f"[1/5] edge-tts {len(texts)} lines ...", flush=True)
        infos = R.synthesize_narration(texts, tts_dir, voice=args.voice, rate=args.rate)
        cache.write_text(json.dumps({"texts": texts, "infos": infos}))
    beats, words, total = build_beats(sc, infos)
    if args.max_seconds:
        total = min(total, args.max_seconds)
    spec = {"beats": beats, "words": words, "duration": total, "region": sc["region"], "scenario": args.scenario}
    # sidecar the audio QC needs (WPM is only measurable against the spoken word list)
    (stem.parent / f"{stem.name}.narration_meta.json").write_text(json.dumps({
        "voice": args.voice, "tts_rate": args.rate, "tts_rate_pct": R.parse_tts_rate_pct(args.rate),
        "total_dur_s": round(total, 4), "lines": texts,
        "beat_starts": [b["t_start"] for b in beats], "beat_ends": [b["t_end"] for b in beats],
        "words": words}, indent=1))
    print(f"[1/5] {args.scenario}: {len(beats)} beats, {total:.2f}s, {len(words)} words", flush=True)

    # 2. camera plan + QC
    plan = CP.build_event_camera_plan(spec, presets)
    cam_qc = CP.validate_plan(plan, spec, presets)
    (stem.parent / f"{stem.name}.camera_qc.json").write_text(json.dumps(cam_qc, indent=1))
    m = cam_qc["metrics"]
    print(f"[2/5] camera passed={cam_qc['passed']} static={m['static_ratio']} zoom_p90={m['zoom_pct_s_p90']} "
          f"glide={m['longest_glide_s']} holds={m['holds_s']} viol={cam_qc['violations']}", flush=True)

    # 3. plates + borders
    names = [f"world_z3", f"{sc['region']}_z6", f"{sc['region']}_z7", f"{sc['region']}_z8"]
    js = [args.plates_dir / f"{n}.json" for n in names]
    js = [p for p in js if p.is_file()]
    if not js:
        raise SystemExit(f"no plates in {args.plates_dir}")
    stack = MP.PlateStack(js)
    z8 = next((p for p in reversed(stack.plates) if p["z"] >= 7), stack.plates[-1])
    PLATE_META.clear()
    PLATE_META.update(z8)
    # ONE border source, and its plate bbox must contain the whole scenario: a geojson also
    # carries the straight runs where its plate bbox clipped a country, so a finer plate than
    # the view draws a fake rectangular border across the map (1px line, 100 luma step).
    lon0, lat0, lon1, lat1 = sc["bbox"]
    m_lon, m_lat = (lon1 - lon0) * 0.2, (lat1 - lat0) * 0.2
    need = (lon0 - m_lon, lat0 - m_lat, lon1 + m_lon, lat1 + m_lat)
    pick = None
    for p in reversed(stack.plates):                 # finest first
        b = p["bbox"]
        if b[0] <= need[0] and b[1] <= need[1] and b[2] >= need[2] and b[3] >= need[3]:
            pick = p
            break
    pick = pick or stack.plates[0]
    border_layer = VB.VectorBorderLayer([Path(pick["smoothed_borders_geojson"])])
    print(f"      borders from {pick['name']}", flush=True)
    print(f"[3/5] plates {[p['name'] for p in stack.plates]}", flush=True)
    if args.dry_run:
        return

    # 4. audio: narration + SFX on beat changes, strikes and the number callout
    sfx = [(b["t_start"] + 0.02, "whoosh") for b in beats[1:]]
    for i in range(len(sc.get("attacks") or [])):
        bi = sc.get("attack_beat", -1)
        if 0 <= bi < len(beats):
            sfx.append((beats[bi]["t_start"] + 0.5 + i * 0.55, "thud"))
    nb = sc.get("number_beat", -1)
    if 0 <= nb < len(beats):
        sfx.append((beats[nb]["t_start"] + 1.2, "tick_pop"))
    audio = work / "audio_mix.wav"
    R.build_audio_track(infos, [b["t_start"] for b in beats], sfx, total, work, audio)
    print(f"[4/5] audio mix {audio}", flush=True)

    # 5. frames -> ffmpeg
    fonts = {"cap": R.load_font(64, True, "inter"), "lbl": R.load_font(50, True, "inter"),
             "num": R.load_font(86, family="anton"), "unit": R.load_font(64, family="anton")}
    f0 = int(round(args.from_s * FPS))
    f1 = int(round((args.to_s or total) * FPS))
    f1 = max(f0 + 1, min(f1, int(round(total * FPS))))
    n_frames = f1 - f0
    chunk_dur = n_frames / FPS
    cmd = [GE.ffmpeg(), "-y", "-nostdin", "-v", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-"]
    if args.no_audio:
        cmd += ["-c:v", "libx264", "-preset", args.preset, "-crf", "19", "-pix_fmt", "yuv420p",
                "-t", f"{chunk_dur:.3f}", str(args.out_mp4)]
    else:
        cmd += ["-i", str(audio), "-c:v", "libx264", "-preset", args.preset, "-crf", "19", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "192k", "-af", "apad", "-t", f"{chunk_dur:.3f}",
                "-movflags", "+faststart", str(args.out_mp4)]
    print(f"[5/5] rendering {n_frames} frames ({args.from_s:.1f}-{args.from_s + chunk_dur:.1f}s) -> {args.out_mp4}", flush=True)
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    band = []
    try:
        for fi in range(f0, f1):
            t = fi / FPS
            img = compose(stack, border_layer, spec, plan, sc, t, fonts)
            try:
                proc.stdin.write(np.asarray(img, dtype=np.uint8).tobytes())
            except BrokenPipeError:              # encoder finished early (rounding) - stop cleanly
                break
            if (fi - f0) % 90 == 0:                     # one banding sample every 3 s
                # measured on the plate view, not the composite: B6 defines the band on the map
                # alone so a caption or a label edge can neither fake nor hide it
                lon_b, lat_b, span_b, _ = plan.evaluate(t)
                bare, _ = stack.render(lon_b, lat_b, span_b)
                band.append(QC.banding_metrics(bare))
    finally:
        try:
            proc.stdin.close()
        except BrokenPipeError:
            pass
        proc.wait()
    worst = max(band, key=lambda b: b["bi"]) if band else {"bi": 0.0, "status": "SKIP", "detail": ""}
    (stem.parent / f"{stem.name}.episode_qc.json").write_text(json.dumps({
        "scenario": args.scenario, "title": sc["title"], "duration_s": round(total, 2),
        "frames": n_frames, "fps": FPS, "size": [W, H],
        "camera": m, "camera_passed": cam_qc["passed"], "violations": cam_qc["violations"],
        "banding": {"bi_max": worst["bi"], "status": worst["status"], "detail": worst["detail"],
                    "samples": len(band), "per_sample": [b["bi"] for b in band]},
    }, indent=1))
    print(f"[done] {args.out_mp4} banding BI max {worst['bi']} ({worst['status']})", flush=True)


if __name__ == "__main__":
    main()
