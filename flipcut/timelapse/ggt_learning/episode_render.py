#!/usr/bin/env python3
"""Spec-driven episode runner: `python3 episode_render.py --spec episodes/<id>.yaml`.

One YAML file (script lines + beats + region + objects + the staging ops each beat draws) is
enough to produce the whole piece: narration timing, camera plan, plates/borders, assets,
captions, audio mix, mp4 and the QC sidecars.

What is data and what is code
  * `episodes/<id>.yaml`  - the episode: lines, beats, geo points/routes/zones, objects, and the
    ordered staging ops of every beat (dot / ring / label / number / measure / route / ship /
    strikes / unit / fx / wash).
  * `episode_stage.py`    - turns ops into timed draw requests and decides which module may run,
    from `selector.select()` + `learned_usage_rules.json` (learn_usage_rules.py output).
  * `episode_kit.py`      - pixels: captions, ship sprites, wake, ocean, screen mapping.
  * this file             - the frame loop, the audio mix, the QC, the CLI.

No AI call: narration timing comes from the spec's committed timing file (or one TTS pass that is
cached), and every other input is a file. Same spec -> same frames.

  python3 episode_render.py --spec episodes/red_sea.yaml --out-mp4 out/red_sea.mp4 \\
      --plates-dir batch_out/plates --work-dir out/work/red_sea [--dry-run]
"""
from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
import time
from pathlib import Path

import cv2
import numpy as np
import yaml
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import camera_planner as CP  # noqa: E402
import docu_bank as DB  # noqa: E402
import episode_kit as K  # noqa: E402
import ggt_env as GE  # noqa: E402
import ident_zoom_model as IZM  # noqa: E402
import label_layout as LL  # noqa: E402,F401
import linework as LW  # noqa: E402
import modules as MOD  # noqa: E402
import multi_plate as MP  # noqa: E402
import qc_checklist as QC  # noqa: E402
import qc_generic_tags as QGT  # noqa: E402
import region_plates as RP  # noqa: E402
import render_event_test as R  # noqa: E402
import selector as SEL  # noqa: E402
import style_system as SS  # noqa: E402
import vector_borders as VB  # noqa: E402

W, H, FPS = K.W, K.H, K.FPS
YELLOW, WHITE, RED = K.YELLOW, K.WHITE, K.RED
EASE = K.ease


class SpecError(ValueError):
    pass


# --------------------------------------------------------------------------- spec

REQUIRED_BEAT_KEYS = ("id", "type", "narration", "ops")


def load_spec(path: Path) -> dict:
    """Load and validate an episode spec. Raises SpecError with every problem found."""
    path = Path(path)
    spec = yaml.safe_load(path.read_text())
    if not isinstance(spec, dict):
        raise SpecError(f"{path}: not a mapping")
    problems: list[str] = []
    for key in ("id", "region", "beats"):
        if key not in spec:
            problems.append(f"missing '{key}'")
    region = spec.get("region") or {}
    if "bbox" not in region:
        problems.append("region.bbox missing")
    elif len(region["bbox"]) != 4:
        problems.append("region.bbox must be [lon0, lat0, lon1, lat1]")
    beats = spec.get("beats") or []
    if len(beats) < 2:
        problems.append("need at least two beats")
    ids = [b.get("id") for b in beats]
    if len(set(ids)) != len(ids):
        problems.append(f"duplicate beat ids: {ids}")
    for i, b in enumerate(beats):
        for key in REQUIRED_BEAT_KEYS:
            if key not in b:
                problems.append(f"beat[{i}] ({b.get('id')}) missing '{key}'")
        for op in b.get("ops") or []:
            if "op" not in op:
                problems.append(f"beat {b.get('id')}: op without 'op'")
            elif op["op"] not in OPS:
                problems.append(f"beat {b.get('id')}: unknown op '{op['op']}' "
                                f"(known: {', '.join(sorted(OPS))})")
    assets = spec.get("assets") or []
    asset_ids = {a.get("id") for a in assets}
    for b in beats:
        for op in b.get("ops") or []:
            if op.get("op") not in ("ship", "strikes"):
                continue          # fx/unit name docu_bank assets, not episode objects
            for ref_key in ("asset", "ship"):
                ref = op.get(ref_key)
                if isinstance(ref, str) and ref not in asset_ids:
                    problems.append(f"beat {b.get('id')}: op {op.get('op')} references unknown asset '{ref}'")
    if spec.get("timing") and not (path.parent / spec["timing"]).is_file():
        problems.append(f"timing file not found: {path.parent / spec['timing']}")
    if problems:
        raise SpecError(f"{path}:\n  - " + "\n  - ".join(problems))
    spec["_path"] = str(path)
    spec.setdefault("gaps", [0.3] * len(beats))
    spec.setdefault("geo", {})
    spec.setdefault("assets", [])
    spec["region"].setdefault("palette", "modern_geo")
    return spec


def check_spec(path: Path) -> list[str]:
    """Validation-only helper for tests and `--check`."""
    try:
        load_spec(path)
        return []
    except SpecError as exc:
        return [str(exc)]


# --------------------------------------------------------------------------- timing

def load_timing(spec: dict, work_dir: Path) -> dict:
    """Word-timed narration: from the spec's committed timing file, else one cached TTS pass."""
    lines = [b["narration"] for b in spec["beats"]]
    voice = (spec.get("voice") or {}).get("name", "en-US-BrianNeural")
    rate = (spec.get("voice") or {}).get("rate", "+0%")
    tf = spec.get("timing")
    if tf:
        base = Path(spec["_path"]).parent
        doc = json.loads((base / tf).read_text())
        if doc.get("lines") != lines:
            raise SpecError(f"timing file {tf} does not match the spec's narration lines")
        doc["infos"] = _resolve_infos(doc.get("infos") or [], base, work_dir)
        return doc
    work_dir.mkdir(parents=True, exist_ok=True)
    cache = work_dir / "timing.json"
    if cache.is_file():
        doc = json.loads(cache.read_text())
        if doc.get("lines") == lines:
            return doc
    tts = work_dir / "tts"
    tts.mkdir(parents=True, exist_ok=True)
    print(f"[1/6] edge-tts {len(lines)} lines ...", flush=True)
    infos = R.synthesize_narration(lines, tts, voice=voice, rate=rate)
    bs, t = [], 0.08
    for info, g in zip(infos, spec["gaps"]):
        bs.append(round(t, 4))
        t += info["dur"] + g
    be = [round(bs[i] + infos[i]["dur"] + 0.0, 4) for i in range(len(infos))]
    # beat = line duration + its own gap, so beats tile the timeline without holes
    be = [round(bs[i] + infos[i]["dur"] + float(spec["gaps"][i]), 4) for i in range(len(infos))]
    words = [{"text": w["text"], "t0": round(bs[i] + w["t0"], 4), "dur": round(w["dur"], 4)}
             for i, info in enumerate(infos) for w in info["words"]]
    doc = {"voice": voice, "rate": rate, "total": round(be[-1], 4), "beat_starts": bs,
           "beat_ends": be, "lines": lines, "words": words, "infos": infos}
    cache.write_text(json.dumps(doc, indent=1))
    return doc


def _resolve_infos(infos: list[dict], base: Path, work_dir: Path) -> list[dict]:
    """Point every line's audio at a local trimmed wav, cutting it from the committed mp3 once.

    The spec ships the voice line as mp3 plus the trim window it was timed with, so a render
    never has to call TTS: the wav is cut deterministically from the same mp3 every time.
    """
    if not infos:
        return []
    tts = work_dir / "tts"
    tts.mkdir(parents=True, exist_ok=True)
    out = []
    for info in infos:
        info = dict(info)
        src = Path(info.get("mp3") or "")
        if not src.is_absolute():
            src = base / src
        trim = info.get("trim")
        local = tts / f"line_{len(out)}_trim.wav"
        if trim and src.is_file() and (not local.is_file() or local.stat().st_size == 0):
            subprocess.run([GE.ffmpeg(), "-y", "-nostdin", "-v", "error", "-ss", f"{float(trim[0]):.4f}",
                            "-to", f"{float(trim[1]):.4f}", "-i", str(src), "-ac", "1", "-ar", "48000",
                            str(local)], check=True)
        if not local.is_file() and src.is_file():
            local = src
        info["mp3"] = str(local)
        out.append(info)
    return out


# --------------------------------------------------------------------------- scene spec

def _route_pts(spec: dict, name: str) -> list[list[float]]:
    routes = (spec.get("geo") or {}).get("routes") or {}
    if name not in routes:
        raise SpecError(f"unknown route '{name}'")
    return [list(p) for p in routes[name]["waypoints"]]


def _point(spec: dict, key: str | list[float]) -> list[float]:
    if isinstance(key, (list, tuple)):
        return [float(key[0]), float(key[1])]
    pts = (spec.get("geo") or {}).get("points") or {}
    if key not in pts:
        raise SpecError(f"unknown geo point '{key}'")
    return list(pts[key])


def build_scene_spec(spec: dict, timing: dict) -> dict:
    """Beats with absolute camera events, exactly what camera_planner consumes."""
    bs, be = timing["beat_starts"], timing["beat_ends"]
    beats = []
    for i, b in enumerate(spec["beats"]):
        t0, t1 = float(bs[i]), float(be[i])
        dur = max(1e-3, t1 - t0)
        events = []
        for cam in b.get("camera") or []:
            kind = cam.get("kind", "territory_focus")
            if "hold" in cam:
                h = cam["hold"]
                events.append({"type": "number_label", "t_appear": t0 + float(h["frac"]) * dur,
                               "hold_for_read_s": float(h.get("hold", 0.8)), "text": str(h.get("text", "hold"))})
                continue
            if kind == "route_follow":
                wps = _route_pts(spec, cam["route"])
                lo = int(cam.get("from_idx", 0))
                hi = int(cam.get("to_idx", len(wps) - 1))
                at0 = float(cam["at"][0])
                to_frac = cam.get("to_frac")
                t_draw0 = t0 + at0 * dur
                t_draw1 = t1 if to_frac is None else t0 + float(to_frac) * dur
                events.append({"type": "route_follow", "t0": round(t_draw0, 3), "t1": round(t_draw1, 3),
                               "waypoints": wps[lo:hi + 1],
                               "span_deg_start": float(cam.get("span", [24, 26])[0]),
                               "span_deg_end": float(cam.get("span", [24, 26])[1])})
            else:
                at0, at1 = (cam["at"] + [None])[:2] if len(cam.get("at") or []) == 1 else cam["at"]
                t_ev = t0 + float(at0) * dur
                t_arr = t1 if at1 is None else t0 + float(at1) * dur
                events.append({"type": kind, "t": round(t_ev, 3), "t_arrive": round(min(t_arr, t1), 3),
                               "bbox": cam["bbox"], "pad_frac": float(cam.get("pad", 0.3)),
                               "min_span_deg": float(cam.get("min_span", 5.0))})
            if cam.get("after_hold"):
                h = cam["after_hold"]
                events.append({"type": "number_label", "t_appear": t0 + float(h["frac"]) * dur,
                               "hold_for_read_s": float(h.get("hold", 0.8)), "text": str(h.get("text", "hold"))})
        # A beat whose last event lands more than two seconds before its end leaves the camera
        # parked: camera QC counts that as one long hold (b04/b11 measured 3.0 s). Give the tail
        # a small drift so the frame keeps breathing, using the beat's settle/focus box (or the
        # last event's box when the spec has none).
        last_end = t0
        for e in events:
            e_end = float(e.get("t_arrive") or e.get("t1") or (float(e.get("t_appear", t0)) + float(e.get("hold_for_read_s", 0.0))))
            last_end = max(last_end, min(e_end, t1))
        if t1 - last_end > 2.0:
            box = b.get("settle") or b.get("focus")
            if not box:
                last_cam = next((e for e in reversed(events) if e.get("bbox")), None)
                box = last_cam["bbox"] if last_cam else None
            if box:
                bcx, bcy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
                drift = [bcx + (box[0] - bcx) * 0.90, bcy + (box[1] - bcy) * 0.90,
                         bcx + (box[2] - bcx) * 0.90, bcy + (box[3] - bcy) * 0.90]
                events.append({"type": "territory_focus", "t": round(last_end + 0.1, 3),
                               "t_arrive": round(min(t1 - 0.3, last_end + 1.5), 3), "bbox": drift,
                               "pad_frac": float(b.get("settle_pad", 0.2)), "min_span_deg": 5.0})
        # A number op's reveal is a read hold (the camera stops while the figure is read).
        for op in b.get("ops") or []:
            if op.get("op") == "number" and op.get("at_frac") is not None:
                events.append({"type": "number_label", "t_appear": t0 + float(op["at_frac"]) * dur,
                               "hold_for_read_s": float(op.get("hold", 1.0)),
                               "text": str(op.get("text", "n"))})
        beat = {"beat_id": b["id"], "t_start": t0, "t_end": t1, "events": events,
                "narration": b["narration"], "beat_type": b["type"],
                "tags": list(b.get("tags") or []), "focus_bbox": b.get("focus")}
        if b.get("start_pad") is not None:
            beat["start_pad_frac"] = float(b["start_pad"])
        if b.get("settle"):
            beat["settle_bbox"] = b["settle"]
            beat["settle_pad_frac"] = float(b.get("settle_pad", 0.35))
        assets = []
        for a in spec["assets"]:
            entry = {"id": a["id"], "type": a.get("type") or a.get("sprite", "asset"),
                     "design_px": float(a.get("design_px", 96.0)),
                     "script_keys": list(a.get("keys") or []),
                     "lonlat": list(a.get("lonlat") or [0, 0])}
            if a.get("proper_name"):
                entry["proper_name"] = a["proper_name"]
            assets.append(entry)
        beat["_assets"] = assets
        beats.append(beat)
    out = {"episode_id": spec["id"], "playlist": spec.get("playlist", "modern_geo"),
           "beats": beats, "assets": [a for b in beats for a in b["_assets"]][:0], "duration": float(be[-1])}
    # assets are episode-level: attach the ones a beat stages (camera ident needs lonlat/path)
    out["assets"] = [_asset_entry(a) for a in spec["assets"]]
    for b in beats:
        b.pop("_assets", None)
    return out


def _asset_entry(a: dict) -> dict:
    entry = {"id": a["id"], "type": a.get("type") or a.get("sprite", "asset"),
             "design_px": float(a.get("design_px", 96.0)),
             "script_keys": list(a.get("keys") or []),
             "lonlat": list(a.get("lonlat") or [0, 0])}
    if a.get("proper_name"):
        entry["proper_name"] = a["proper_name"]
    return entry


def staging_spec(spec: dict, timing: dict) -> dict:
    """Scene spec whose assets are staged on the beat that draws them (ident zoom needs that)."""
    scene = build_scene_spec(spec, timing)
    bs, be = timing["beat_starts"], timing["beat_ends"]
    staged = []
    for i, b in enumerate(spec["beats"]):
        t0, t1 = float(bs[i]), float(be[i])
        for op in b.get("ops") or []:
            aid = op.get("asset") or op.get("ship")
            if not aid or not isinstance(aid, str):
                continue
            src = next((a for a in spec["assets"] if a["id"] == aid), None)
            if src is None:
                continue
            entry = _asset_entry(src)
            entry["beat_id"] = b["id"]
            if op.get("op") == "ship":
                entry["lonlat"] = list(src.get("lonlat") or [0, 0])
                if src.get("motion") == "parked":
                    entry["path"] = [entry["lonlat"], entry["lonlat"]]
                    entry["path_t0"] = t0 + 0.3
                    entry["path_t1"] = t1
            staged.append(entry)
        if b["id"] in {s.get("beat_id") for s in staged}:
            scene["beats"][i]["focus_assets"] = [
                op.get("asset") for op in (b.get("ops") or [])
                if op.get("op") in ("ship", "strikes") and op.get("asset")]
    scene["assets"] = staged or scene["assets"]
    totals = [float(be[i]) - float(bs[i]) for i in range(len(bs))]
    for i, b in enumerate(scene["beats"]):
        b["_dur"] = totals[i]
    return scene


# --------------------------------------------------------------------------- staging

class Stage:
    """Per-episode state: modules per beat, asset travellers, wake, explosions, zoom, labels."""

    def __init__(self, spec: dict, scene: dict, tokens: dict, sel_table: dict, spec_path: Path):
        self.spec = spec
        self.scene = scene
        self.tokens = tokens
        self.sel = sel_table
        self.path = spec_path
        self.mods: dict[str, list[str]] = {}
        for b in scene["beats"]:
            flags = {"has_mesh": False, "licensed": False,
                     "has_proper_name": any(a.get("proper_name") for a in scene["assets"]
                                            if a.get("beat_id") == b["beat_id"]),
                     "ship_hero_scale": False}
            ctx = {"beat_type": b.get("beat_type"), "first_mentions": [], "repeat_mentions": [],
                   "focus_assets": list(b.get("focus_assets") or []), "line": b.get("narration") or ""}
            self.mods[b["beat_id"]] = SEL.select(self.sel, b.get("tags"), flags=flags, context=ctx)
        self.traveler = MOD.GeoPathTraveler(tokens, FPS)
        self.callouts = MOD.IdentCallouts(tokens)
        self.tu95 = MOD.Tu95Motion(tokens)
        self.explosions = MOD.ExplosionSequence(tokens)
        self.labels = MOD.LabelSmoother(tokens)
        self.ident_zoom = MOD.IdentZoom(tokens)
        self.wake_tracker = K.WakeTracker(FPS)
        self.wake_samples: list[dict] = []
        self.motion_traces: list[dict] = []
        self.sprites = K.load_ship_sprites()
        self.bank = DB.DocuBank()
        self.traces: list[dict] = []

    def has(self, beat_id: str, module: str) -> bool:
        return SEL.has(self.mods.get(beat_id) or [], module)


def _densify(pts: list) -> list[tuple[float, float]]:
    return R.smooth_catmull_rom([tuple(p) for p in pts], 14)


# --------------------------------------------------------------------------- renderer

class EpisodeRenderer:
    def __init__(self, spec: dict, scene: dict, timing: dict, plan, plates_dir: Path,
                 work_dir: Path, stage: Stage, ident_zoom: MOD.IdentZoom):
        self.spec = spec
        self.scene = scene
        self.timing = timing
        self.plan = plan
        self.stage = stage
        self.ident_zoom = ident_zoom
        self.work = work_dir
        self.tokens = stage.tokens
        self.duration = float(timing["beat_ends"][-1])
        self.presets = json.loads((HERE / "geoglobetales_presets.json").read_text())

        geo = spec.get("geo") or {}
        self.points = {k: list(v) for k, v in (geo.get("points") or {}).items()}
        self.routes = {}
        for name, r in (geo.get("routes") or {}).items():
            self.routes[name] = {"style": r.get("style", "solid"), "dense": _densify(r["waypoints"]),
                                 "waypoints": [list(p) for p in r["waypoints"]],
                                 "color": r.get("color", "route")}
        self.strait = [list(p) for p in (geo.get("strait") or [])]
        strikes = geo.get("strikes") or {}
        self.strike_targets = [list(p) for p in strikes.get("targets") or []]
        self.strike_origins = [list(p) for p in strikes.get("origins") or []]

        # plates: the same region ladder the batch QC measures, plus the world fallback
        world = RP.ensure_world(plates_dir, log=print)
        samples = self._camera_samples()
        region = {"name": spec["region"]["name"], "bbox": spec["region"]["bbox"]}
        ladder = RP.ensure_ladder(region, plates_dir, spec["region"].get("palette", "modern_geo"),
                                  fine_box=RP.need_box(samples), mid_box=RP.need_box(samples, max_span=14.8),
                                  log=print)
        self.plate_paths = {str(Path(p).stem).rsplit("_", 1)[0]: Path(p) for p in [*world, *ladder]}
        self.plate_paths.update({Path(p).stem: Path(p) for p in [*world, *ladder]})
        self.stack = MP.PlateStack([*world, *ladder])
        self.plate_js = self._border_plate(spec["region"]["bbox"])
        gj = Path(json.loads(Path(self.plate_js).read_text())["smoothed_borders_geojson"])
        self.border_layer = VB.VectorBorderLayer([gj])
        self.gj = json.loads(gj.read_text())

        # region tints (Yemen / Egypt / houthi zone), applied per beat by the wash op
        self.country_rings: dict[str, list] = {}
        for cname in spec["region"].get("countries") or []:
            self.country_rings[cname] = self._country_rings(cname)
        zone = (geo.get("zones") or {}).get("houthi")
        self.zone_rings = []
        if zone:
            from shapely.geometry import LineString, Polygon
            zp = Polygon([tuple(p) for p in zone["polygon"]])
            for ring in self.country_rings.get("Yemen") or []:
                try:
                    inter = LineString(ring).intersection(zp)
                except Exception:
                    continue
                self.zone_rings.extend(_line_coords(inter))

        brush = self.tokens["region"]
        for cname, rings in self.country_rings.items():
            self.stack.add_tint(cname.lower(), rings, tuple(brush["wash_color_bgr"]),
                                float(brush["wash_alpha"]), feather_px=16)
        if self.zone_rings:
            self.stack.add_tint("houthi", self.zone_rings, (44, 52, 188),
                                float(brush["inner_wash_alpha"]), feather_px=18)
        self.tint_t0: dict[str, float] = {}

        self.ocean_tile = cv2.imread(str(K.ASSETS_DIR / "ocean_photo_seamless.jpg"))
        yv, xv = np.mgrid[0:H, 0:W].astype(np.float32)
        self.vignette = np.clip(1.0 - 0.19 * np.clip(((xv - W / 2) / (W / 2)) ** 2
                                                     + ((yv - H * 0.44) / (H * 0.58)) ** 2 - 0.45, 0, 2),
                                0.78, 1.0)[..., None]
        self.band_a = K.caption_band_alpha()
        self.f_num, self.f_unit = R.load_font(86, family="anton"), R.load_font(64, family="anton")
        self.f_lbl, self.f_cap = R.load_font(50, True, "inter"), R.load_font(64, True, "inter")
        self.chunks = [K.caption_chunks(info["words"], self.f_cap, K.SUB_MAX_W)
                       for info in timing.get("infos") or [{"words": []}] * len(timing["lines"])]
        if not any(self.chunks):
            # timing file without per-line words: chunk the absolute word list by beat
            self.chunks = self._chunks_from_words(timing)
        self.occ_frames: list[dict] = []

    # ---- helpers
    def _chunks_from_words(self, timing: dict) -> list[list[list[dict]]]:
        out = []
        for i in range(len(timing["lines"])):
            a, b = float(timing["beat_starts"][i]), float(timing["beat_ends"][i])
            words = [w for w in timing["words"] if a - 1e-3 <= w["t0"] < b]
            words = [{"text": w["text"], "t0": w["t0"] - a, "dur": w["dur"]} for w in words]
            out.append(K.caption_chunks(words, self.f_cap, K.SUB_MAX_W))
        return out

    def _camera_samples(self) -> list[tuple[float, float, float]]:
        out = []
        for t in np.arange(0.0, self.duration + 1e-9, 0.5):
            lon, lat, span, _ = self.plan.evaluate(float(t))
            out.append((float(lon), float(lat), float(span)))
        return out

    def _border_plate(self, bbox: list[float]) -> Path:
        need = [bbox[0] - (bbox[2] - bbox[0]) * 0.2, bbox[1] - (bbox[3] - bbox[1]) * 0.2,
                bbox[2] + (bbox[2] - bbox[0]) * 0.2, bbox[3] + (bbox[3] - bbox[1]) * 0.2]
        for p in reversed(self.stack.plates):
            b = p["bbox"]
            if b[0] <= need[0] and b[1] <= need[1] and b[2] >= need[2] and b[3] >= need[3]:
                if p["name"] in self.plate_paths:
                    return self.plate_paths[p["name"]]
        return next(iter(self.plate_paths.values()))

    def _country_rings(self, name: str) -> list:
        """Border rings for one country: the smoothed geojson carries lines, not polygons."""
        out = []
        for f in self.gj.get("features") or []:
            if (f["properties"].get("name") or "") == name:
                geom = f["geometry"]
                if geom["type"] == "MultiLineString":
                    out.extend([[float(x), float(y)] for x, y in line] for line in geom["coordinates"])
                elif geom["type"] == "LineString":
                    out.append([[float(x), float(y)] for x, y in geom["coordinates"]])
        return out

    def beat_index(self, t: float) -> int:
        idx = 0
        for i, s in enumerate(self.timing["beat_starts"]):
            if t >= float(s) - 1e-6:
                idx = i
        return idx

    # ---- frame
    def frame(self, t: float) -> Image.Image:
        spec = self.spec
        bi = self.beat_index(t)
        beat = spec["beats"][bi]
        bid = beat["id"]
        bs = float(self.timing["beat_starts"][bi])
        be = float(self.timing["beat_ends"][bi])
        dur = max(1e-3, be - bs)
        t_local = t - bs
        mods = self.stage.mods.get(bid) or []

        lon, lat, span, _ = self.plan.evaluate(t)
        tint, tw = self._tint_for(beat, mods, t)
        frame, _ = self.stack.render(lon, lat, span, tint, tw)
        if self.ocean_tile is not None:
            frame = K.blend_ocean_texture(frame, self.ocean_tile, lon, lat, span)
        frame = self.border_layer.render(frame, lon, lat, span)
        frame = np.clip(frame.astype(np.float32) * self.vignette, 0, 255).astype(np.uint8)
        pil = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)).convert("RGBA")
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)

        def scr(p):
            return K.MP_screen(p, lon, lat, span)

        pending: list[dict] = []
        asset_boxes: list[tuple[int, int, int, int]] = []
        measure_layer = None

        def box_around(x, y, hw, hh):
            asset_boxes.append((int(x - hw), int(y - hh), int(x + hw), int(y + hh)))

        if SEL.has(mods, "region_outline_glow") and tw > 0.05:
            rings = []
            for cname in beat.get("_wash_countries") or []:
                for ring in self.country_rings.get(cname) or []:
                    pts = [scr(p) for p in ring]
                    if len(pts) >= 3:
                        rings.append(pts)
            if rings:
                MOD.draw_outline_glow(ov, rings, self.tokens, tw)

        ctx = {"ov": ov, "d": d, "scr": scr, "box_around": box_around, "pending": pending,
               "asset_boxes": asset_boxes, "beat": beat, "bid": bid, "bi": bi, "t": t,
               "t_local": t_local, "dur": dur, "mods": mods, "measure": None}
        for op in beat.get("ops") or []:
            handler = OPS.get(op["op"])
            if handler is None:
                raise SpecError(f"beat {bid}: unknown op '{op['op']}'")
            ctx = handler(self, ctx, op) or ctx
        measure_layer = ctx.get("measure")

        if measure_layer is not None:
            pil = measure_layer.composite(pil.convert("RGB")).convert("RGBA")

        placed = self.stage.labels.place(t, pending, asset_boxes) if pending else []
        for rec in placed:
            self._blit(ov, rec)

        ova = np.asarray(ov).copy()
        ova[:, :, 3] = (ova[:, :, 3].astype(np.float32) * self.band_a).astype(np.uint8)
        ov = Image.fromarray(ova, "RGBA")
        K.draw_captions(ov, self.chunks[bi], max(0.0, t_local), self.f_cap)
        return Image.alpha_composite(pil, ov).convert("RGB")

    def _tint_for(self, beat: dict, mods: list[str], t: float):
        if not SEL.has(mods, "region_soft_wash"):
            return None, 0.0
        for cname in beat.get("_wash_countries") or []:
            key = cname.lower()
            if key not in self.tint_t0:
                self.tint_t0[key] = t
            return key, MOD.region_weight(t, self.tint_t0[key], self.tokens)
        return None, 0.0

    def _blit(self, ov: Image.Image, rec: dict) -> None:
        kind, primary = rec["kind"], rec["text"]

        def draw(im):
            if kind == "number":
                extra = rec.get("extra") or {}
                kw = dict(f_num=self.f_num, f_unit=self.f_unit)
                if extra.get("fill_p") is not None:
                    kw["fill_primary"] = extra["fill_p"]
                if extra.get("fill_s") is not None:
                    kw["fill_secondary"] = extra["fill_s"]
                if primary in ("HOUTHIS", "NOV 2023", "GALAXY LEADER"):
                    kw["f_num"] = self.f_unit
                if primary == "GALAXY LEADER":
                    kw["f_unit"] = R.load_font(50, family="anton")
                R.draw_map_number(im, rec["x"], rec["y"], primary, extra.get("secondary"), **kw)
            else:
                R.draw_map_label(im, rec["x"], rec["y"], primary, self.f_lbl)

        if rec["alpha"] >= 0.995:
            draw(ov)
            return
        tmp = Image.new("RGBA", ov.size, (0, 0, 0, 0))
        draw(tmp)
        arr = np.asarray(tmp).copy()
        arr[:, :, 3] = (arr[:, :, 3].astype(np.float32) * rec["alpha"]).astype(np.uint8)
        ov.alpha_composite(Image.fromarray(arr, "RGBA"))


def _line_coords(geom) -> list[list[tuple[float, float]]]:
    """Coordinates of any line/multiline intersection result, as ring point lists."""
    if geom.is_empty:
        return []
    if geom.geom_type == "LineString":
        return [[(float(x), float(y)) for x, y in geom.coords]]
    if geom.geom_type in ("MultiLineString", "GeometryCollection"):
        out = []
        for g in geom.geoms:
            out.extend(_line_coords(g))
        return out
    return []


# --------------------------------------------------------------------------- ops

def _queue_label(self, ctx, text, x, y, dx=0.0, dy=0.0, rid=None, kind="place", font=None, follow=False):
    ctx["pending"].append({"id": rid or f"{kind}:{text}", "text": text, "ax": float(x), "ay": float(y),
                           "pref_dx": float(dx), "pref_dy": float(dy), "kind": kind,
                           "font": font or self.f_lbl, "follow": follow, "extra": None})


def _queue_number(self, ctx, text, x, y, sub=None, dx=0.0, dy=0.0, follow=False, rid=None,
                  ax=None, ay=None, white=False):
    ctx["pending"].append({"id": rid or f"number:{text}", "text": text,
                           "ax": float(ax if ax is not None else x), "ay": float(ay if ay is not None else y),
                           "pref_dx": float(x - (ax if ax is not None else x)),
                           "pref_dy": float(y - (ay if ay is not None else y)),
                           "kind": "number", "font": self.f_unit if white else self.f_num,
                           "follow": follow,
                           "extra": {"secondary": sub, "fill_p": WHITE if white else None, "fill_s": None}})


def op_dot(self, ctx, op):
    p = _point(self.spec, op["at"])
    x, y = ctx["scr"](p)
    color = {"accent": (255, 201, 60, 235), "red": (228, 68, 52, 235)}.get(op.get("color"), (255, 201, 60, 235))
    r = 11
    ctx["d"].ellipse((x - r, y - r, x + r, y + r), fill=color, outline=(12, 16, 20, 255), width=3)
    ctx["box_around"](x, y, r + 5, r + 5)
    lb = op.get("label")
    if lb:
        _queue_label(self, ctx, lb["text"], x, y, dx=lb.get("dx", 0), dy=lb.get("dy", 60),
                     rid=f"geo:{lb['text']}")
    return ctx


def op_ring(self, ctx, op):
    p = _point(self.spec, op["at"])
    x, y = ctx["scr"](p)
    t = ctx["t"]
    until = op.get("until")
    if until is not None and ctx["t_local"] >= float(until):
        return ctx
    r = 10 + 4 * math.sin(t * 9) if op.get("pulse", True) else 14
    ctx["d"].ellipse((x - r, y - r, x + r, y + r), fill=(255, 201, 60, 235), outline=(12, 16, 20, 255), width=3)
    ctx["box_around"](x, y, r + 4, r + 4)
    lb = op.get("label")
    if lb and (lb.get("until") is None or ctx["t_local"] < float(lb["until"])):
        _queue_label(self, ctx, lb["text"], x, y, dx=lb.get("dx", 0), dy=lb.get("dy", 64),
                     rid=f"geo:{lb['text']}")
    return ctx


def op_label(self, ctx, op):
    if op.get("after_frac") is not None and ctx["t_local"] < float(op["after_frac"]) * ctx["dur"]:
        return ctx
    p = _point(self.spec, op["at"])
    x, y = ctx["scr"](p)
    if not MOD.on_screen(x, y, margin=60):
        return ctx
    _queue_label(self, ctx, op["text"], x + op.get("dx", 0), y + op.get("dy", 0),
                 rid=f"geo:{op['text']}")
    return ctx


def op_number(self, ctx, op):
    if op.get("at_frac") is not None and ctx["t_local"] < float(op["at_frac"]) * ctx["dur"] + 1e-6:
        return ctx
    if op.get("at_mid_of"):
        a, b = [list(p) for p in (self.spec.get("geo", {}).get(op["at_mid_of"]) or [])]
        p = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]
    else:
        p = _point(self.spec, op["at"])
    x, y = ctx["scr"](p)
    follow = bool(op.get("follow"))
    _queue_number(self, ctx, op["text"], x + op.get("dx", 0), y + op.get("dy", 0), sub=op.get("sub"),
                  follow=follow, rid=f"number:{op['text']}", ax=x, ay=y, white=bool(op.get("white")))
    return ctx


def op_measure(self, ctx, op):
    a, b = [ctx["scr"](p) for p in self.strait[:2]]
    u = EASE(ctx["t_local"] / float(op.get("draw", [0, 1.2])[1]))
    e = (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)
    if math.hypot(e[0] - a[0], e[1] - a[1]) > 6.0:
        layer = LW.LineworkLayer((W, H))
        shown = op.get("at_frac") is not None and ctx["t_local"] >= float(op["at_frac"]) * ctx["dur"]
        layer.measurement_line(a, e, label=(op.get("label") if shown else None),
                              font=self.f_lbl, label_side=-1, name="strait")
        ctx["measure"] = layer
    for q in (a, e):
        ctx["box_around"](q[0], q[1], 10, 10)
    return ctx


def op_route(self, ctx, op):
    name = op["route"]
    rt = self.routes.get(name)
    if not rt:
        return ctx
    draw = op.get("draw") or [0.0, 0.0]
    bid = ctx["bid"]
    # A route op either reveals the line across this beat (draw: [a, b] fractions of the beat) or
    # draws it already complete (default), which is how a later beat keeps an earlier line on map.
    a_f, b_f = float(draw[0]), float(draw[1])
    if b_f <= 0.0:
        frac = 1.0
    else:
        t0, t1 = a_f * ctx["dur"], b_f * ctx["dur"]
        u = 0.0 if t1 <= t0 else (ctx["t_local"] - t0) / (t1 - t0)
        frac = max(0.0, min(1.0, u))
    n = max(2, int(round(frac * len(rt["dense"]))))
    pts = [ctx["scr"](p) for p in rt["dense"][:n]]
    if len(pts) < 2:
        return ctx
    d = ctx["d"]
    red = False
    if op.get("red_after") is not None:
        red = ctx["t_local"] >= float(op["red_after"]) * ctx["dur"]
    fade = 1.0
    if red:
        fade = 1.0 - 0.55 * EASE(min(1.0, (ctx["t_local"] - float(op["red_after"]) * ctx["dur"]) / 0.8))
    col = (RED[:3] + (int(240 * fade),)) if red else (255, 201, 60, 238)
    if rt["style"] == "dashed" or op.get("dashed"):
        K.dashed(d, pts, on=24.0, off=15.0, fill=(10, 14, 18, 175), width=11)
        K.dashed(d, pts, on=24.0, off=15.0, fill=col, width=6)
    else:
        d.line(pts, fill=(10, 14, 18, int(215 * fade)), width=12, joint="curve")
        d.line(pts, fill=col, width=6, joint="curve")
    if op.get("arrow") and len(pts) >= 2 and frac >= 1.0:
        K.draw_arrowhead(d, pts, col, (10, 14, 18, 225), size=14.0)
    ship = op.get("ship")
    if ship:
        ctx = _draw_ship(self, ctx, ship, rt, n)
    return ctx


def _draw_ship(self, ctx, asset_id: str, rt: dict, n: int):
    src = next((a for a in self.spec["assets"] if a["id"] == asset_id), None)
    if not src:
        return ctx
    dense = rt["dense"]
    if asset_id not in self.stage.traveler.s:
        # Seed the traveller at the object's own position on this route (Bab for the Red Sea
        # hull, the Cape for the detour hull). Starting at index 0 put the hull at the far end
        # of a 6,000 km route, i.e. off screen for the whole ident hold.
        lonlat = src.get("lonlat") or [dense[0][0], dense[0][1]]
        idx = min(range(len(dense)), key=lambda i: (dense[i][0] - lonlat[0]) ** 2 + (dense[i][1] - lonlat[1]) ** 2)
        self.stage.traveler.s[asset_id] = float(idx)
    fr = self.stage.traveler.step(asset_id, dense, ctx["scr"], ctx["t"], max(float(n - 1), 0.0))
    t = ctx["t"]
    want_callout = self.stage.has(ctx["bid"], "ident_tag") and src.get("proper_name")
    if want_callout:
        req = self.stage.callouts.request("ship", fr.xy[0], fr.xy[1], src["proper_name"],
                                          fr.t_on or t, t, follow_id=asset_id,
                                          proper_name=src["proper_name"])
        if req:
            _queue_label(self, ctx, req["text"], req["ax"], req["ay"], dx=req["pref_dx"],
                         dy=req["pref_dy"], rid=req["id"], kind=req["kind"], follow=True)
    design = float(src.get("design_px", 100.0))
    size = self.ident_zoom.size_px(t, design)
    wake_on = MOD.wake_enabled(self.tokens, size)
    boxes = K.paste_ship_with_wake(
        ctx["ov"], fr.xy[0], fr.xy[1], fr.angle, size, self.stage.sprites[src.get("sprite", "container")],
        self.stage.sprites["wake"], with_wake=wake_on, sid=asset_id, inst_speed_px_s=fr.cap,
        tracker=self.stage.wake_tracker, t_s=t, samples=self.stage.wake_samples)
    ctx["asset_boxes"].extend(boxes)
    self.stage.motion_traces.append(fr.motion_trace(t, asset_id))
    return ctx


def op_ship(self, ctx, op):
    src = next((a for a in self.spec["assets"] if a["id"] == op["asset"]), None)
    if not src:
        return ctx
    t = ctx["t"]
    p = _point(self.spec, op.get("at")) if op.get("at") else list(src["lonlat"])
    x, y = ctx["scr"](p)
    design = float(src.get("design_px", 100.0))
    size = self.ident_zoom.size_px(t, design)
    ang = math.radians(op.get("angle", -90))
    if op.get("turn"):
        span, a0, a1 = op["turn"]
        u = min(1.0, ctx["t_local"] / float(span))
        ang = math.radians(float(a0) + (float(a1) - float(a0)) * u)
    wake_on = MOD.wake_enabled(self.tokens, size)
    boxes = K.paste_ship_with_wake(
        ctx["ov"], x, y, ang, size, self.stage.sprites[src.get("sprite", "container")],
        self.stage.sprites["wake"], with_wake=wake_on, wake_alpha=float(op.get("wake_alpha", 0.45)),
        sid=op["asset"], inst_speed_px_s=0.0 if op.get("turn") else 60.0,
        tracker=self.stage.wake_tracker, t_s=t, samples=self.stage.wake_samples)
    ctx["asset_boxes"].extend(boxes)
    self.stage.motion_traces.append(MOD.parked_motion_trace(t, op["asset"], x, y))
    if self.stage.has(ctx["bid"], "ident_tag") and src.get("proper_name"):
        req = self.stage.callouts.request("tanker", x, y, src["proper_name"],
                                          float(self.timing["beat_starts"][ctx["bi"]]), t,
                                          follow_id=op["asset"], proper_name=src["proper_name"])
        if req:
            _queue_label(self, ctx, req["text"], req["ax"], req["ay"], dx=req["pref_dx"],
                         dy=req["pref_dy"], rid=req["id"], kind=req["kind"], follow=True)
    return ctx


def op_strikes(self, ctx, op):
    t = ctx["t"]
    t_local = ctx["t_local"]
    mods = ctx["mods"]
    from_t = float(op.get("from", 1.0))
    step = float(op.get("step", 0.45))
    live = [i for i in range(len(self.strike_targets)) if t_local >= from_t + i * step - 0.28]
    live_sorted = sorted(live, key=lambda i: from_t + i * step, reverse=True)
    arrow_ids = set(live_sorted[:2])
    strike_ids = set([i for i in live_sorted if t_local >= from_t + i * step][:2])
    explosions = self.stage.explosions
    tu95 = self.stage.tu95
    iz = self.ident_zoom
    for i in arrow_ids:
        ta = from_t + i * step
        p0, p1 = ctx["scr"](self.strike_origins[i]), ctx["scr"](self.strike_targets[i])
        raw = min(1.0, (t_local - (ta - 0.28)) / 0.90)
        fade = min(1.0, raw / 0.25)
        self.stage.bank.paste_arrow(ctx["ov"], "red", p0[0], p0[1], p1[0], p1[1],
                                    shaft_px=14, alpha=fade, shorten=22, grow=EASE(raw))
        ctx["asset_boxes"].append((int(min(p0[0], p1[0]) - 24), int(min(p0[1], p1[1]) - 24),
                                   int(max(p0[0], p1[0]) + 24), int(max(p0[1], p1[1]) + 24)))
    unit = op.get("unit")
    if unit:
        ux, uy = ctx["scr"](_point(self.spec, unit["at"]))
        self.stage.bank.paste(ctx["ov"], unit["asset"], ux, uy, canvas_px=int(unit.get("px", 220)))
        ctx["box_around"](ux, uy, 78, 68)
    exploding = [j for j in range(len(self.strike_targets)) if t_local >= from_t + j * step + 0.35]
    rank = {j: r for r, j in enumerate(sorted(exploding, reverse=True))}
    assets = op.get("assets") or []
    for i, target in enumerate(self.strike_targets):
        ta = from_t + i * step
        age = t_local - ta
        ax_t, ay_t = ctx["scr"](target)
        p0 = ctx["scr"](self.strike_origins[i])
        for aid, extra_delay in zip(assets, (0.0, 0.12)):
            src_asset = next((a for a in self.spec["assets"] if a["id"] == aid), None)
            if not src_asset or not SEL.has(mods, "asset_tu95_motion"):
                continue
            iz_keep = iz.covers(aid, t)
            if i != 0 and not iz_keep:
                if age < extra_delay:
                    continue
            t0m = ctx["bi"] and float(self.timing["beat_starts"][ctx["bi"]]) + ta - 0.40 + extra_delay
            t1m = float(self.timing["beat_starts"][ctx["bi"]]) + ta + float(self.tokens["motion"]["ident_hold_s"])
            end = (ax_t + (36 if aid == "drone" else 0), ay_t - (18 if aid == "drone" else 0))
            start = (p0[0] + (18 if aid == "drone" else 0), p0[1] - (22 if aid == "drone" else 0))
            pose = tu95.pose(t, t0m, t1m, start, end)
            alpha = min(1.0, max(0.15, (t - t0m) / 0.22))
            try:
                im = self.stage.bank.image(src_asset["sprite"].split(":", 1)[1]
                                           if ":" in src_asset.get("sprite", "") else src_asset["sprite"])
                ctx["asset_boxes"].append(tu95.composite(ctx["ov"], im, pose,
                                                         iz.size_px(t, float(src_asset.get("design_px", 96))),
                                                         self.tokens, alpha=alpha))
            except Exception:
                self.stage.bank.paste(ctx["ov"], src_asset.get("sprite", ""), pose.xy[0], pose.xy[1],
                                      canvas_px=int(180 * pose.scale), alpha=alpha, lift_px=pose.lift_px)
                ctx["box_around"](pose.xy[0], pose.xy[1], 50, 40)
            if SEL.has(mods, "ident_tag"):
                req = self.stage.callouts.request(aid, pose.xy[0], pose.xy[1], "", t0m + 0.15, t,
                                                  follow_id=f"{aid}_{i}")
                if req:
                    _queue_label(self, ctx, req["text"], req["ax"], req["ay"], dx=req["pref_dx"],
                                 dy=req["pref_dy"], rid=req["id"], kind=req["kind"], follow=True)
        if 0.35 <= age <= 3.0 and SEL.has(mods, "fx_explosion_no_shake"):
            size = "medium" if i in (0, len(self.strike_targets) - 1) else "small"
            for b in explosions.draw(ctx["ov"], self.stage.bank, ax_t, ay_t, age - 0.35,
                                     size=size, rank=rank.get(i, 99)):
                ctx["asset_boxes"].append(b)
        elif 0.35 <= age <= 3.0:
            fx_id = "fx_explosion_medium_docu" if i in (0, len(self.strike_targets) - 1) else "fx_explosion_small_docu"
            self.stage.bank.paste_fx(ctx["ov"], fx_id, ax_t, ay_t, t_s=age - 0.35,
                                     canvas_px=200 if i == 0 else 150, hold_last=True)
            ctx["box_around"](ax_t, ay_t, 70, 70)
    return ctx


def op_unit(self, ctx, op):
    x, y = ctx["scr"](_point(self.spec, op["at"]))
    self.stage.bank.paste(ctx["ov"], op["asset"], x, y, canvas_px=int(op.get("px", 220)))
    ctx["box_around"](x, y, 76, 66)
    return ctx


def op_fx(self, ctx, op):
    after = float(op.get("after", 0.0))
    if ctx["t_local"] < after:
        return ctx
    x, y = ctx["scr"](_point(self.spec, op["at"]))
    self.stage.bank.paste_fx(ctx["ov"], op["asset"], x, y, t_s=ctx["t_local"] - after,
                             canvas_px=int(op.get("px", 180)), alpha=float(op.get("alpha", 1.0)),
                             hold_last=True)
    ctx["box_around"](x, y, 70, 70)
    return ctx


def op_wash(self, ctx, op):
    ctx["beat"].setdefault("_wash_countries", []).append(op["country"])
    return ctx


OPS = {"dot": op_dot, "ring": op_ring, "label": op_label, "number": op_number, "measure": op_measure,
       "route": op_route, "ship": op_ship, "strikes": op_strikes, "unit": op_unit, "fx": op_fx,
       "wash": op_wash}


# --------------------------------------------------------------------------- audio

def build_audio(spec: dict, timing: dict, work_dir: Path, total: float) -> Path:
    bs = timing["beat_starts"]
    sfx = [(0.05, "whoosh")] + [(float(b) - 0.05, "whoosh") for b in bs[1:]]
    for i, b in enumerate(spec["beats"]):
        t0 = float(bs[i])
        for op in b.get("ops") or []:
            if op.get("op") == "number" and op.get("at_frac") is not None:
                sfx.append((t0 + float(op["at_frac"]) * (float(timing["beat_ends"][i]) - t0), "thud"))
            if op.get("op") == "strikes":
                from_t = float(op.get("from", 1.0))
                step = float(op.get("step", 0.45))
                for k in range(len((spec.get("geo", {}).get("strikes") or {}).get("targets") or [])):
                    sfx.append((t0 + from_t + k * step, "thud"))
    infos = timing.get("infos")
    if not infos:
        raise SpecError("audio needs the per-line TTS files: run once with a timing file absent "
                        "(cached) or keep the generated timing.json with 'infos'")
    audio = work_dir / "audio_mix.wav"
    R.build_audio_track(infos, [float(b) for b in bs], sfx, total, work_dir, audio)
    return audio


# --------------------------------------------------------------------------- QC

def qc_report(renderer: EpisodeRenderer, out_stem: Path, audio: Path, total: float,
              presets: dict) -> dict:
    plan, spec = renderer.plan, renderer.spec
    cam_qc = CP.validate_plan(plan, spec_for_qc(renderer), presets)
    (out_stem.parent / f"{out_stem.name}.camera_qc.json").write_text(json.dumps(cam_qc, indent=1))

    border, lod_use = [], {}
    for t in np.arange(0.0, total, 0.1):
        lon, lat, span, _ = plan.evaluate(float(t))
        parts = renderer.stack.lod_weights(lon, lat, span)
        border.append(sum(w * renderer.stack.border_px(p, span) for p, w in parts))
        k = max(parts, key=lambda x: x[1])[0]["name"]
        lod_use[k] = lod_use.get(k, 0) + 1
    bqc = MP.border_stroke_qc(border)
    lo, hi = MP.BORDER_PX_BOUNDS_1080
    bqc["out_of_bounds_t_s"] = [round(i * 0.1, 2) for i, v in enumerate(border) if not (lo <= v <= hi)][:40]
    bqc["lod_frames_sampled"] = lod_use
    bqc["upscale_max"] = round(max((MP.view_upscale(plan.evaluate(float(t))[2], p["z"])
                                    for t in np.arange(0.0, total, 0.5)
                                    for p, _w in renderer.stack.lod_weights(*plan.evaluate(float(t))[:3])),
                                   default=0.0), 2)
    (out_stem.parent / f"{out_stem.name}.border_qc.json").write_text(json.dumps(bqc, indent=1))

    band = []
    for t in np.arange(0.0, total, 1.0):
        lon, lat, span, _ = plan.evaluate(float(t))
        bare, _ = renderer.stack.render(lon, lat, span)
        band.append(QC.banding_metrics(bare))
    worst = max(band, key=lambda b: b["bi"]) if band else {"bi": 0.0, "status": "SKIP", "detail": ""}

    tags = QGT.evaluate([{"text": r["text"], "t": r.get("t"), "id": r.get("id")}
                         for r in renderer.stage.labels.traces])
    occ_worst = max((f["worst"] for f in renderer.occ_frames), default=0.0)
    (out_stem.parent / f"{out_stem.name}.generic_tags_qc.json").write_text(json.dumps(tags, indent=1))
    (out_stem.parent / f"{out_stem.name}.occlusion.json").write_text(json.dumps(
        {"worst_occluded_frac": round(float(occ_worst), 4), "n_frames": len(renderer.occ_frames),
         "frames": renderer.occ_frames}, indent=1))
    (out_stem.parent / f"{out_stem.name}.wake.json").write_text(json.dumps(
        {"samples": renderer.stage.wake_samples}, indent=1))
    (out_stem.parent / f"{out_stem.name}.ident_zoom.json").write_text(json.dumps(
        renderer.ident_zoom.sidecar(), indent=1))
    (out_stem.parent / f"{out_stem.name}.label_traces.json").write_text(json.dumps(
        {"traces": renderer.stage.labels.traces}, indent=1))
    (out_stem.parent / f"{out_stem.name}.motion_traces.json").write_text(json.dumps(
        {"motion": renderer.stage.motion_traces}, indent=1))

    audio_qc = None
    nar = out_stem.parent / f"{out_stem.name}.narration_meta.json"
    if audio.is_file() and nar.is_file():
        r = subprocess.run([sys.executable, str(HERE / "qc_audio_pace.py"), "--video",
                            str(out_stem.with_suffix(".mp4") if out_stem.with_suffix(".mp4").is_file() else ""),
                            "--narration-meta", str(nar)], capture_output=True, text=True)
        audio_qc = json.loads(r.stdout) if r.stdout.strip().startswith("{") else {"raw": r.stdout[-400:]}

    doc = {
        "spec": spec["id"], "title": spec.get("title"), "duration_s": round(total, 2),
        "camera": cam_qc["metrics"], "camera_passed": cam_qc["passed"], "violations": cam_qc["violations"],
        "border": bqc, "banding": {"bi_max": worst["bi"], "status": worst["status"], "detail": worst["detail"]},
        "generic_tags": tags, "occlusion_worst": round(float(occ_worst), 4),
        "audio": audio_qc,
    }
    (out_stem.parent / f"{out_stem.name}.episode_qc.json").write_text(json.dumps(doc, indent=1))
    return doc


def spec_for_qc(renderer: EpisodeRenderer) -> dict:
    """The dict camera_planner's validate_plan wants: beats with times and duration."""
    beats = []
    for i, b in enumerate(renderer.spec["beats"]):
        beats.append({"beat_id": b["id"], "t_start": float(renderer.timing["beat_starts"][i]),
                      "t_end": float(renderer.timing["beat_ends"][i]),
                      "events": [], "beat_type": b["type"], "tags": b.get("tags") or []})
    return {"beats": beats, "duration": float(renderer.timing["beat_ends"][-1])}


# --------------------------------------------------------------------------- main

def render(spec_path: Path, out_mp4: Path, plates_dir: Path, work_dir: Path,
           dry_run: bool = False, from_s: float = 0.0, to_s: float = 0.0,
           preset: str = "veryfast", crf: int = 19, qc: bool = True, log=print) -> dict:
    t_start = time.time()
    spec = load_spec(spec_path)
    work_dir.mkdir(parents=True, exist_ok=True)
    out_mp4 = Path(out_mp4)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    stem = out_mp4.with_suffix("")

    timing = load_timing(spec, work_dir)
    total = float(timing["beat_ends"][-1])
    presets = json.loads((HERE / "geoglobetales_presets.json").read_text())
    scene = staging_spec(spec, timing)
    tokens = SS.load()
    plan = CP.build_event_camera_plan(scene, presets)
    iz = MOD.IdentZoom(tokens)
    iz.opportunities(scene)
    plan = iz.overlay(plan, scene)
    cam_qc = CP.validate_plan(plan, scene, presets)
    m = cam_qc["metrics"]
    log(f"[2/6] camera passed={cam_qc['passed']} static={m['static_ratio']} zoom_p90={m['zoom_pct_s_p90']} "
        f"glide={m['longest_glide_s']} holds={m['holds_s']} viol={cam_qc['violations']}")
    sel_table = SEL.load()
    stage = Stage(spec, scene, tokens, sel_table, Path(spec_path))
    renderer = EpisodeRenderer(spec, scene, timing, plan, Path(plates_dir), work_dir, stage, iz)
    log(f"[3/6] plates {[p['name'] for p in renderer.stack.plates]} borders from {renderer.plate_js.name}")

    (stem.parent / f"{stem.name}.narration_meta.json").write_text(json.dumps({
        "voice": timing.get("voice"), "tts_rate": timing.get("rate"),
        "tts_rate_pct": R.parse_tts_rate_pct(timing.get("rate", "+0%")),
        "total_dur_s": round(total, 4), "lines": timing["lines"],
        "beat_starts": [round(float(x), 4) for x in timing["beat_starts"]],
        "beat_ends": [round(float(x), 4) for x in timing["beat_ends"]],
        "words": timing["words"]}, indent=1))

    if dry_run:
        doc = {"spec": spec["id"], "duration_s": total, "camera": m, "camera_passed": cam_qc["passed"],
               "plates": [p["name"] for p in renderer.stack.plates]}
        (stem.parent / f"{stem.name}.dry_run.json").write_text(json.dumps(doc, indent=1))
        return doc

    audio = build_audio(spec, timing, work_dir, total)
    log(f"[4/6] audio {audio}")

    f0 = int(round(from_s * FPS))
    f1 = int(round((to_s or total) * FPS))
    f1 = max(f0 + 1, min(f1, int(round(total * FPS))))
    chunk = (f1 - f0) / FPS
    cmd = [GE.ffmpeg(), "-y", "-nostdin", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-ss", f"{from_s:.3f}", "-i", str(audio),
           "-c:v", "libx264", "-preset", preset, "-crf", str(crf), "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-t", f"{chunk:.3f}", "-movflags", "+faststart", str(out_mp4)]
    log(f"[5/6] rendering {f1 - f0} frames ({from_s:.1f}-{from_s + chunk:.1f}s) -> {out_mp4}")
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for fi in range(f0, f1):
            img = renderer.frame(fi / FPS)
            try:
                proc.stdin.write(np.asarray(img, dtype=np.uint8).tobytes())
            except BrokenPipeError:
                break
            if (fi - f0) % 300 == 0:
                log(f"   frame {fi - f0}/{f1 - f0}")
    finally:
        try:
            proc.stdin.close()
        except BrokenPipeError:
            pass
        proc.wait()

    if not qc:
        return {"spec": spec["id"], "duration_s": total, "camera_passed": cam_qc["passed"], "qc": "skipped"}
    doc = qc_report(renderer, stem, audio, total, presets)
    doc["render_s"] = round(time.time() - t_start, 1)
    (stem.parent / f"{stem.name}.episode_qc.json").write_text(json.dumps(doc, indent=1))
    log(f"[6/6] done {out_mp4} · camera {'PASS' if doc['camera_passed'] else 'FAIL'} · "
        f"banding BI {doc['banding']['bi_max']} ({doc['banding']['status']}) · "
        f"generic tags {'PASS' if doc['generic_tags']['pass'] else 'FAIL'}")
    return doc


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Render one episode from a spec file.")
    ap.add_argument("--spec", type=Path, required=True)
    ap.add_argument("--out-mp4", type=Path, default=None)
    ap.add_argument("--plates-dir", type=Path, default=HERE / "batch_out" / "plates")
    ap.add_argument("--work-dir", type=Path, default=None)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--check", action="store_true", help="validate the spec and exit")
    ap.add_argument("--no-qc", action="store_true", help="skip the QC sidecars (chunked renders)")
    ap.add_argument("--from-s", type=float, default=0.0)
    ap.add_argument("--to-s", type=float, default=0.0)
    ap.add_argument("--preset", default="veryfast")
    ap.add_argument("--crf", type=int, default=19)
    args = ap.parse_args(argv)
    if args.check:
        problems = check_spec(args.spec)
        print("OK" if not problems else "\n".join(problems))
        return 0 if not problems else 2
    spec = load_spec(args.spec)
    out = args.out_mp4 or (GE.out_dir() / f"{spec['id']}.mp4")
    work = args.work_dir or (GE.work_dir("flipcut_episode") / spec["id"])
    doc = render(args.spec, out, args.plates_dir, work, dry_run=args.dry_run,
                 from_s=args.from_s, to_s=args.to_s, preset=args.preset, crf=args.crf,
                 qc=not args.no_qc)
    print(json.dumps({k: doc[k] for k in doc if k in ("spec", "duration_s", "camera_passed")}, ensure_ascii=False))
    return 0 if doc.get("camera_passed", True) else 1


if __name__ == "__main__":
    sys.exit(main())
