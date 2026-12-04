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
import re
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
import ggt_level as GL  # noqa: E402  (hook type / tilt / night plate / flag pair / glow pin)
import ggt_25d as GL25D  # noqa: E402  (2.5D terrain shading baked into the plate ladder)
import ggt_flag_rules as FRG  # noqa: E402  (flag branch rule: territory fill vs flag card)
import ggt_docu_tone as DTL  # noqa: E402  (tactical markers / thin lines / hairline leaders)
import ident_zoom_model as IZM  # noqa: E402
import label_layout as LL  # noqa: E402,F401
import linework as LW  # noqa: E402
import modules as MOD  # noqa: E402
import attack_effects as AE  # noqa: E402
import asset_placement as AP  # noqa: E402
import qc_bot_requests as BQ  # noqa: E402
import reference_extras as RX  # noqa: E402
import text_styles as TS  # noqa: E402
import text_metrics as TM  # noqa: E402
import vessel_water as VW  # noqa: E402
import multi_plate as MP  # noqa: E402
import mover_plan as MV  # noqa: E402
import narr_visual as NV  # noqa: E402
import shot_planner as SP  # noqa: E402
import visual_event_log as VEL  # noqa: E402
import qc_checklist as QC  # noqa: E402
import qc_generic_tags as QGT  # noqa: E402
import qc_labels_region as QLR  # noqa: E402
import region_plates as RP  # noqa: E402
import render_event_test as R  # noqa: E402
import selector as SEL  # noqa: E402
import style_system as SS  # noqa: E402
import vector_borders as VB  # noqa: E402
import nonmap as NM  # noqa: E402  (measured non-map devices: photo card / ring magnifier / inset)

W, H, FPS = K.W, K.H, K.FPS
YELLOW, WHITE, RED = K.YELLOW, K.WHITE, K.RED
EASE = K.ease


class SpecError(ValueError):
    pass


# --------------------------------------------------------------------------- spec

REQUIRED_BEAT_KEYS = ("id", "type", "narration", "ops")


def _camera_at(cam: dict, beat_id: str) -> list[float]:
    """Camera timings in fractions of the beat.

    The schema separates seconds (`at_s`, offset from beat start) from fractions (`at_frac`),
    because the old `at` field mixed both: red_sea b01 wrote seconds ([0.20, 0.95]) into a
    field build_scene_spec multiplied by the beat duration, which moved the hook's three-step
    pull-out to the wrong beat time (regression R1).
    """
    if "at_s" in cam and "at_frac" in cam:
        raise SpecError(f"beat {beat_id}: camera has both at_s and at_frac")
    if "at" in cam:
        raise SpecError(f"beat {beat_id}: camera 'at' is ambiguous - use 'at_s' (seconds from beat start) "
                        f"or 'at_frac' (fraction of the beat)")
    if "at_s" in cam:
        return [x for x in cam["at_s"]]
    if "at_frac" in cam:
        return [x for x in cam["at_frac"]]
    return []


def _to_fracs(vals: list, is_seconds: bool, dur: float) -> list[float | None]:
    out: list[float | None] = []
    for v in vals:
        if v is None:
            out.append(None)
        elif is_seconds:
            out.append(float(v) / max(1e-3, dur))
        else:
            out.append(float(v))
    return out


def beat_mentions(spec: dict, scene: dict) -> dict[str, tuple[list[str], list[str]]]:
    """Per beat: (first_mentions, repeat_mentions) from the narration line + asset keys.

    `Stage.__init__` used to hand the selector fixed empty lists, so every learned rule keyed on
    first/repeat mention (region_soft_wash 0.524, ident rules) could never fire. This restores the
    selector contract from the same data the ident-zoom model already reads: the beat's narration,
    its focus assets and the episode's asset keys.
    """
    seen: set[str] = set()
    out: dict[str, tuple[list[str], list[str]]] = {}
    for b in scene["beats"]:
        line = " " + (b.get("narration") or "").lower() + " "
        first: list[str] = []
        repeat: list[str] = []
        focus = list(b.get("focus_assets") or [])
        for a in spec.get("assets") or []:
            keys = [k for k in (a.get("keys") or []) if k]
            if a.get("proper_name"):
                keys.append(a["proper_name"])
            typ = str(a.get("type") or a.get("id") or "object")
            hit = a.get("id") in focus or typ in focus
            if not hit:
                hit = any(re.search(rf"\b{re.escape(str(k).lower())}s?\b", line) for k in keys)
            if not hit:
                continue
            (repeat if typ in seen else first).append(typ)
            seen.add(typ)
        out[b["beat_id"]] = (first, repeat)
    return out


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
        for cam in b.get("camera") or []:
            if not isinstance(cam, dict):
                continue
            try:
                _camera_at(cam, str(b.get("id")))
            except SpecError as exc:
                problems.append(str(exc))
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
            at_raw = _camera_at(cam, str(b.get("id")))
            at = _to_fracs(at_raw, "at_s" in cam, dur)
            if "hold" in cam:
                h = cam["hold"]
                events.append({"type": "number_label", "t_appear": t0 + float(h["frac"]) * dur,
                               "hold_for_read_s": float(h.get("hold", 0.8)), "text": str(h.get("text", "hold"))})
                continue
            if kind == "route_follow":
                wps = _route_pts(spec, cam["route"])
                lo = int(cam.get("from_idx", 0))
                hi = int(cam.get("to_idx", len(wps) - 1))
                at0 = float(at[0])
                to_frac = cam.get("to_frac")
                t_draw0 = t0 + at0 * dur
                t_draw1 = t1 if to_frac is None else t0 + float(to_frac) * dur
                events.append({"type": "route_follow", "t0": round(t_draw0, 3), "t1": round(t_draw1, 3),
                               "waypoints": wps[lo:hi + 1],
                               "span_deg_start": float(cam.get("span", [24, 26])[0]),
                               "span_deg_end": float(cam.get("span", [24, 26])[1])})
            else:
                if not at:
                    raise SpecError(f"beat {b.get('id')}: camera event without at_s/at_frac")
                at0 = at[0]
                at1 = at[1] if len(at) > 1 else None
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
    # Wide foreground -> point opening (level-up 4): `region.wide_bbox` is the continent / sea
    # foreground the episode opens on; the planner zooms from it into the first beat's framing
    # with the learned exp_out curve, so no episode starts already cropped to its subject.
    region = spec.get("region") or {}
    if region.get("wide_bbox"):
        out["wide_open"] = {"bbox": [float(v) for v in region["wide_bbox"]],
                            "t1": float(region.get("wide_open_s", 1.5)),
                            "pad": float(region.get("wide_pad", 0.0)),
                            "min_span_deg": float(region.get("wide_min_span", 30.0))}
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
            # Every asset a beat draws must be staged: op.strikes lists its aircraft in
            # `assets` (plural), which the old staging read nowhere - missile/drone never
            # reached the ident-zoom model or the motion trace (regression R3).
            refs: list[tuple[str, str]] = []
            if isinstance(op.get("asset"), str):
                refs.append((op["asset"], op.get("op") or "asset"))
            if isinstance(op.get("ship"), str):
                refs.append((op["ship"], "ship"))
            for a in op.get("assets") or []:
                if isinstance(a, str):
                    refs.append((a, "asset"))
            unit = op.get("unit") or {}
            if isinstance(unit.get("asset"), str):
                refs.append((unit["asset"], "unit"))
            for aid, kind in refs:
                src = next((a for a in spec["assets"] if a["id"] == aid), None)
                if src is None:
                    continue
                entry = _asset_entry(src)
                entry["beat_id"] = b["id"]
                if kind == "ship":
                    entry["lonlat"] = list(src.get("lonlat") or [0, 0])
                    if src.get("motion") == "parked":
                        entry["path"] = [entry["lonlat"], entry["lonlat"]]
                        entry["path_t0"] = t0 + 0.3
                        entry["path_t1"] = t1
                staged.append(entry)
        focus = []
        for op in b.get("ops") or []:
            for key in ("asset", "ship"):
                v = op.get(key)
                if op.get("op") in ("ship", "strikes") and isinstance(v, str):
                    focus.append(v)
            focus.extend([a for a in op.get("assets") or [] if isinstance(a, str)])
        if focus:
            scene["beats"][i]["focus_assets"] = focus
    scene["assets"] = staged or scene["assets"]
    # Assets a beat stages as an attack effect: the beat's subject is the cluster, not one
    # projectile, so modules.IdentZoom keeps its hero zoom off them (spec-driven rule).
    scene["strike_assets"] = sorted({str(a) for b in (spec.get("beats") or [])
                                     for op in (b.get("ops") or [])
                                     if op.get("op") == "strikes"
                                     for a in (op.get("assets") or [])})
    totals = [float(be[i]) - float(bs[i]) for i in range(len(bs))]
    for i, b in enumerate(scene["beats"]):
        b["_dur"] = totals[i]
    return scene


# --------------------------------------------------------------------------- plate passes
def focus_dim(frame_bgr: np.ndarray, x: float, y: float, radius_px: float,
              amount: float = 0.08, feather_px: float = 26.0) -> np.ndarray:
    """Mute everything outside a radius around the beat's subject (visual.palette.focus_dim).

    The reference pulls the eye to the chokepoint by lowering the value of the non-target map
    by 0.08 V with a 26 px feather instead of drawing attention on top of it. Applied to the
    plate before the country fills, so the subject country keeps its own ink.
    """
    if radius_px <= 0 or amount <= 0:
        return frame_bgr
    h, w = frame_bgr.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt((xx - float(x)) ** 2 + (yy - float(y)) ** 2)
    f = float(max(1.0, feather_px))
    keep = np.clip((float(radius_px) - d) / f + 0.5, 0.0, 1.0)          # 1 inside, 0 outside
    mul = (1.0 - float(amount) * (1.0 - keep))[..., None]
    out = frame_bgr.astype(np.float32) * mul
    return np.clip(out, 0, 255).astype(np.uint8)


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
        mentions = beat_mentions(spec, scene)
        self.wash: dict[str, list[str]] = {}
        self.wash_at: dict[str, float] = {}
        for b in spec["beats"]:
            countries: list[str] = []
            at_frac = 0.0
            for op in b.get("ops") or []:
                if op.get("op") != "wash":
                    continue
                # A spec that washes a country is the episode's own statement that this beat
                # owns territory. Collected once per beat: the old op_wash appended to the beat
                # dict on every drawn frame (unbounded list) and the tint was read one frame
                # before it existed.
                if op.get("country") and op["country"] not in countries:
                    countries.append(op["country"])
                at_frac = min(at_frac, float(op.get("at_frac", 0.0)))
            if countries:
                self.wash[b["id"]] = countries
                self.wash_at[b["id"]] = at_frac
        for b in scene["beats"]:
            first, repeat = mentions.get(b["beat_id"], ([], []))
            flags = {"has_mesh": False, "licensed": False,
                     "has_proper_name": any(a.get("proper_name") for a in scene["assets"]
                                            if a.get("beat_id") == b["beat_id"]),
                     # GGT call-out grammar: a type's first appearance also earns a short tag
                     # (ggt_flag_callout_visual.json fast_object_identification), so the hard
                     # "proper name only" gate opens when the grammar allows type names.
                     "ident_tag_type_names": bool((((tokens or {}).get("ggt") or {})
                                                    .get("ident_tag") or {}).get("allow_type_name")),
                     "ship_hero_scale": False}
            ctx = {"beat_type": b.get("beat_type"), "first_mentions": first, "repeat_mentions": repeat,
                   "focus_assets": list(b.get("focus_assets") or []), "line": b.get("narration") or "",
                   "region_requested": b["beat_id"] in self.wash,
                   "region_countries": list(self.wash.get(b["beat_id"]) or [])}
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
                 work_dir: Path, stage: Stage, ident_zoom: MOD.IdentZoom,
                 mover_anchors: dict[str, dict[str, float]] | None = None,
                 narr_ops: dict[str, list[dict]] | None = None,
                 narr_suppress: dict[str, list[int]] | None = None,
                 narr_doc: dict | None = None):
        self.spec = spec
        self.scene = scene
        self.timing = timing
        self.plan = plan
        self.stage = stage
        self.ident_zoom = ident_zoom
        self.work = work_dir
        # Live-mover framing (request §7.2-1(i)): the path index each beat's subject sits at,
        # and whether the hull was painted in the previous frame (a re-seat is only invisible
        # when it was not).
        self.mover_anchors = mover_anchors or {}
        self._prev_seen: dict[str, bool] = {}
        # Narration -> visual selector output (request §9): extra ops per beat, drawn after the
        # spec's own ops so a topic's script never has to hand-place a counter or a bar.
        self.narr_ops = narr_ops or {}
        self.narr_doc = narr_doc or {}
        # Births and state changes of narration visuals, one row per event (not per frame).
        self.visual_log = VEL.VisualEventLog()
        # Ops the selector absorbed (a value that its comparison bar already shows), keyed by the
        # op object's identity, so the spec file itself stays the script's own text.
        self.narr_suppress: dict[str, tuple[int, ...]] = {
            k: tuple(id(v) for v in vals) for k, vals in (narr_suppress or {}).items()}
        self.tokens = stage.tokens
        # Map labels are all-caps in the reference look; a spec pins that here (the learned
        # table stays the default for every other look).
        if (spec.get("labels") or {}).get("case"):
            self.tokens["label_case"] = str(spec["labels"]["case"])
        if (spec.get("labels") or {}).get("halo_px"):
            self.tokens["label_halo_px"] = float(spec["labels"]["halo_px"])
        self.duration = float(timing["beat_ends"][-1])
        self.presets = json.loads((HERE / "geoglobetales_presets.json").read_text())

        geo = spec.get("geo") or {}
        self.points = {k: list(v) for k, v in (geo.get("points") or {}).items()}
        self.routes = {}
        self.route_water_qc: dict[str, dict] = {}
        for name, r in (geo.get("routes") or {}).items():
            self.routes[name] = {"style": r.get("style", "solid"), "dense": _densify(r["waypoints"]),
                                 "waypoints": [list(p) for p in r["waypoints"]],
                                 "color": r.get("color", "route")}

        # Learned modules for the five bot requests (tables in learned_*.json).
        self.episode_type = str(spec.get("playlist") or "modern_geo_route")
        looks = SS.look_for_episode_type(self.episode_type, self.tokens)
        self.text = TS.TextStyles(self.tokens.get("text_styles"), look=looks["text"], tokens=self.tokens)
        self.attack = AE.AttackEffects(self.tokens.get("attack_effects"), self.tokens.get("asset_placement"))
        self.asset = AP.AssetPlacement(self.tokens.get("asset_placement"), look=looks["asset"])
        self.extras = RX.ReferenceExtras(self.tokens.get("reference_extras"))
        self.attack_frames: list[dict] = []
        self.attack_mark_frames: list[dict] = []
        self.impact_records: list[dict] = []
        self.heading_records: list[dict] = []
        self._hull_px: dict[str, float] = {}
        # One entry per gold course arrow (request §1.5): the arrow is a short annotation
        # pinned to the map, so its runs are what the QC reports as (t0, t1) per asset.
        self.flow_events: list[dict] = []
        self._flow_events = self.flow_events
        self._heading_xy: dict[str, tuple[float, float, float]] = {}
        self._flow_boxes: list[tuple[int, int, int, int]] = []
        self.number_needs: list[dict] = []
        self._num_t0: dict[str, float] = {}
        self.occlusion_worst = 0.0
        # G-ROUTE-CONTINUITY input: the polylines actually painted (full pts + pieces), so a
        # break can be attributed instead of guessed from pixels.
        self.route_strokes: list[dict] = []
        # G-TEXT-ZORDER: the compositing order this frame actually used, plus the painted glyph
        # box of every label record (G-LBL-INK-MATCH measures trace ink against it).
        self.layer_order: list[str] = []
        self.text_paint: list[dict] = []
        self.text_pixel_checks: list[dict] = []
        # Plate luma a label's style was decided on, per label id, for the length of one
        # visible run: the fill rule must not re-decide mid-hold (a teal word turning white is
        # the style jump the motion strip measures as a scale pop).
        self._label_bg_lock: dict[str, float] = {}
        # Contrast plate state per label run (hysteresis, so it cannot blink on the threshold).
        self._scrim_state: dict[str, bool] = {}
        self._prev_route_pt: dict[str, tuple[float, float]] = {}
        self.measure_text_pixels = False

        # Water graph + route snapping over the episode and every route waypoint.
        wb = list(spec["region"]["bbox"])
        for r in (geo.get("routes") or {}).values():
            for p in r["waypoints"]:
                wb[0] = min(wb[0], float(p[0])); wb[1] = min(wb[1], float(p[1]))
                wb[2] = max(wb[2], float(p[0])); wb[3] = max(wb[3], float(p[1]))
        self.water_grid = VW.WaterGrid(wb, self.tokens.get("vessel_water"), log=print)
        self.vessel = VW.VesselPlacement(self.tokens.get("vessel_water"), self.water_grid,
                                         span_fn=lambda t: self.plan.evaluate(float(t))[2])
        for name, r in self.routes.items():
            sprite = next((a.get("sprite", "") for a in spec["assets"]
                           if a.get("route") == name or a.get("motion") == "route"), "container")
            klass = self.vessel.class_for(sprite)
            snapped = self.water_grid.route_water(r["waypoints"], klass, log=print)
            r["snapped"] = snapped
            r["dense"] = self.water_grid.route_dense(snapped, klass, steps=4)
            self.route_water_qc[name] = self.water_grid.land_km_path(r["dense"], klass)
        VW.release_routing(self.water_grid)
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
        plate_jsons = [*world, *ladder]
        t25 = (spec.get("region") or {}).get("terrain_25d")
        if t25:
            # 2.5D terrain shading (hillshade + cast shadow + warm/cool light) baked into the
            # plate ladder once, clouds off (ggt_25d). Perspective stays the frame homography.
            baked = GL25D.bake_stack(plate_jsons, relief=float((t25 or {}).get("relief", 1.0)),
                                     shadow=float((t25 or {}).get("shadow", 1.0)))
            for js in baked:
                try:
                    m = json.loads(Path(js).read_text())
                    self.plate_paths[str(m["name"])] = Path(js)
                except Exception:  # noqa: BLE001
                    pass
            plate_jsons = baked
        self.stack = MP.PlateStack(plate_jsons)
        self.plate_js = self._border_plate(spec["region"]["bbox"])
        gj = Path(json.loads(Path(self.plate_js).read_text())["smoothed_borders_geojson"])
        self.border_layer = VB.VectorBorderLayer([gj], playlist=self.spec.get("playlist"))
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
        self.beat_rings: dict[str, list[list]] = {}
        for bid, countries in stage.wash.items():
            rings: list[list] = []
            for cname in countries:
                rings.extend(self.country_rings.get(cname) or [])
            if rings:
                self.beat_rings[bid] = rings
                self.stack.add_tint(self._tint_key(bid), rings, tuple(brush["wash_color_bgr"]),
                                    float(brush["wash_alpha"]), feather_px=16)
        if self.zone_rings:
            self.stack.add_tint("houthi", self.zone_rings, (44, 52, 188),
                                float(brush["inner_wash_alpha"]), feather_px=18)
        self.route_log: list[dict] = []
        self.ident_frames: dict[str, list[tuple[float, bool]]] = {}

        # --- GGT level pack: the four look upgrades as shared parts (ggt_level.py) ------------
        # 3D horizon tilt (subtle; `render: {tilt: 0.0}` in a spec turns it off), the night /
        # tactical plate flag, and the country-fill geometry cache. The homography is applied to
        # the plate *and* to every overlay screen point, so nothing drifts.
        render_opts = spec.get("render") or {}
        self.tilt = GL.TiltProjection(float(render_opts.get("tilt", 0.10)))
        self.night_beats = {str(b.get("id")) for b in spec["beats"]
                            if str(b.get("plate") or "") == "night"}
        self._poly_cache: dict[str, tuple] = {}
        self.level_frames: list[dict] = []
        # Flag branch (ggt_flag_rules): the decision per (beat, country) and the frames that
        # actually painted a fill, so a sheet or a QC can read what the rule chose. The genre
        # gate is recorded too: it is the fact that decides whether this playlist may draw any
        # flag at all (modern_geo: no), and the QC reads it back.
        self.flag_genre: dict = FRG.genre_gate(self.spec.get("playlist"))
        self.flag_decisions: dict[str, dict] = {}
        self.flag_frames: list[dict] = []
        self.tone_opts = dict(render_opts)
        self.hsv_samples: list[dict] = []
        self._hsv_next = 0.0

        self.ocean_tile = cv2.imread(str(K.ASSETS_DIR / "ocean_photo_seamless.jpg"))
        self.vignette = self.extras.vignette()
        self.band_a = K.caption_band_alpha()
        self.f_num, self.f_unit = R.load_font(86, family="anton"), R.load_font(64, family="anton")
        self.f_lbl, self.f_cap = R.load_font(50, True, "inter"), R.load_font(64, True, "inter")
        self.chunks = [K.caption_chunks(info["words"], self.f_cap, K.SUB_MAX_W)
                       for info in timing.get("infos") or [{"words": []}] * len(timing["lines"])]
        if not any(self.chunks):
            # timing file without per-line words: chunk the absolute word list by beat
            self.chunks = self._chunks_from_words(timing)
        self.occ_frames: list[dict] = []
        self.region_frames: list[dict] = []
        self.zone_frames: list[dict] = []
        # GeoGlobeTales parts (2026-12-01): chokepoint range rings, red teardrop route pins and
        # first-appearance type tags. Recorded so the grammar gate judges what was drawn.
        self.device_records: list[dict] = []    # non-map devices actually drawn (nonmap.py)
        self.ring_records: list[dict] = []
        self.pin_records: list[dict] = []
        self.tag_records: list[dict] = []
        self.focus_records: list[dict] = []
        # The beat that stages each asset first: a type's name tag belongs to the beat that
        # introduces the type, not to every later beat that happens to draw it.
        self.asset_first_beat: dict[str, str] = {}
        for _a in (self.scene.get("assets") or []):
            if _a.get("id") and _a.get("beat_id"):
                self.asset_first_beat.setdefault(str(_a["id"]), str(_a["beat_id"]))
        # One country, one flag form for the whole episode (pinned from the smallest frame).
        self._pin_episode_flags()

    # ---- helpers
    @staticmethod
    def _tint_key(beat_id: str) -> str:
        return f"beat:{beat_id}"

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
    def country_polys(self, name: str) -> tuple:
        """Exterior rings of one country (Natural Earth 10m), cached per render."""
        if name not in self._poly_cache:
            self._poly_cache[name] = GL.country_polygons(name)
        return self._poly_cache[name]

    def _fill_ops(self, beat: dict, t_local: float, dur: float) -> list[tuple[dict, float]]:
        """This beat's country fills and their appear alpha (+ optional exit fade)."""
        out = []
        for op in beat.get("ops") or []:
            if op.get("op") != "fill":
                continue
            t_in = float(op.get("at_frac", 0.0)) * dur
            t_out = float(op.get("until_frac", 1.0)) * dur
            a = GL.envelope(t_local, t_in, t_out, float(op.get("fade_s", 0.35)),
                            float(op.get("exit_fade_s", 0.2)))
            if a > 0:
                out.append((op, a))
        return out

    def _zone_ops(self, beat: dict, t_local: float, dur: float) -> list[tuple[dict, float]]:
        """This beat's hatch zones (`hatch_zone`) and their appear alpha."""
        out = []
        for op in beat.get("ops") or []:
            if op.get("op") != "hatch_zone":
                continue
            t_in = float(op.get("at_frac", 0.0)) * dur
            t_out = float(op.get("until_frac", 1.0)) * dur
            a = GL.envelope(t_local, t_in, t_out, float(op.get("fade_s", 0.35)),
                            float(op.get("exit_fade_s", 0.2)))
            if a > 0:
                out.append((op, a))
        return out

    def _pin_episode_flags(self) -> None:
        """Pin each named country to one flag form for the whole episode.

        The camera zooms in and out, so a per-frame decision made a country flip between a
        territory fill and a card mid-shot (user, 2026-12-01: "줌인·줌아웃 시에 표현이 엄청
        변경되면서 보기에 너무 안 좋을 것 같다"). The mode is therefore decided once, from the
        country's *smallest* on-screen appearance (its most zoomed-out frame), and that one
        decision is what every beat draws.

        The playlist's own measured flag usage comes first (``ggt_flag_rules.genre_gate``): a
        modern_geo episode names its countries and gets ``mode='none'`` here even when a spec
        op still carries ``flag:`` - the reference corpus for that playlist was measured as
        "omit entirely", so a flag op in a modern_geo YAML is a spec bug the render refuses
        instead of painting (a spec must not be able to override a measured grammar).
        """
        playlist = self.spec.get("playlist")
        want: dict[str, list[dict]] = {}
        remote: dict[str, bool] = {}
        subject: dict[str, bool] = {}
        for bi, beat in enumerate(self.spec["beats"]):
            bs = float(self.timing["beat_starts"][bi])
            dur = max(1e-3, float(self.timing["beat_ends"][bi]) - bs)
            for op in beat.get("ops") or []:
                kind = op.get("op")
                if kind not in ("fill", "micro_flag"):
                    continue
                if kind == "fill" and not op.get("flag"):
                    continue
                country = op.get("country")
                if not country:
                    continue
                polys = self.country_polys(str(country))
                if not polys:
                    continue
                t = bs + float(op.get("at_frac", 0.0)) * dur
                lon, lat, span, _ = self.plan.evaluate(t)
                m = FRG.measure(GL.project(polys, lambda p: K.MP_screen(p, lon, lat, span)))
                want.setdefault(str(country), []).append({"t": round(float(t), 2), **m})
                remote[str(country)] = bool(remote.get(str(country)) or op.get("remote"))
                # The episode's own subject country (spec `subject: true`) is filled even in the
                # wide opening: the min-area rule keeps a zoom from swapping a card for a fill,
                # but a subject country the narrator is about must not become a badge because
                # the establishing shot makes it small for one second (user: 지부티 같은 초소형만
                # 카드, 주역 국가는 국기 채움). Inside a playlist that uses flags - see the gate.
                subject[str(country)] = bool(subject.get(str(country)) or op.get("subject"))
        self.flag_modes: dict[str, dict] = {}
        for k, v in want.items():
            self.flag_modes[k] = FRG.decide_episode(
                v, remote=remote.get(k, False), playlist=playlist, subject=subject.get(k, False))

    def _map_color(self) -> dict:
        return ((getattr(self.extras, "t", None) or {}).get("map_color") or {})

    def _ocean_hsv(self) -> tuple[float, float]:
        """The measured reference ocean as (S, V) in 0..1 - ``map_color.ocean_hsv``.

        The same measurement that ``#2B5261`` carries (0.55 / 0.38); read from the table so a
        re-measure of the reference moves the plate water with it, never a literal in code.
        """
        o = self._map_color().get("ocean_hsv") or {}
        return (float(o.get("s") or 0.55), float(o.get("v") or 0.38))

    def _canal_ink_hex(self) -> str:
        """Water ink for canals/lakes the plate leaves as land (``map_color.canal_water_hex``)."""
        return str(self._map_color().get("canal_water_hex") or "#4E7A86")

    def _night_sea_rgb(self) -> tuple[int, int, int]:
        """Night sea: a deep member of the measured ocean tone, still read as water by the gate.

        G-ASSET-PLATE samples the plate under a hull and asks water for ``b > 62`` (and
        ``b >= r-8``); with the frame's own value vignette (0.78 at the corners) a night sea
        has to sit around #254753 to stay water everywhere a hull can be. That is ~15 % darker
        than the daytime ocean and far darker than the land ink, so a night beat still reads as
        night while the sea does not turn into a black hole. Scale is a look constant: the
        gate's floor is not moved.
        """
        hexes = self._map_color().get("ocean_hex") or ["#2B5261"]
        h = str(hexes[0]).lstrip("#")
        rgb = tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
        return tuple(int(round(c * 0.86)) for c in rgb)

    def _plate_image(self, t: float, with_tilt: bool = False) -> np.ndarray:
        """The map under everything (BGR): terrain, grade, borders, night ink, country fills.

        ``with_tilt`` applies the shared perspective homography - the plate and every overlay
        point go through the same matrix, so the map and its annotation stay registered.
        G-ASSET-PLATE asks for the untilted plate (it samples a hull's own pixel by ortho
        geometry), so the QC reads the same projection it measures in.
        """
        bi = self.beat_index(t)
        beat = self.spec["beats"][bi]
        bid = beat["id"]
        bs = float(self.timing["beat_starts"][bi])
        dur = max(1e-3, float(self.timing["beat_ends"][bi]) - bs)
        lon, lat, span, _ = self.plan.evaluate(t)
        tint, tw = self._tint_for(bid, self.stage.mods.get(bid) or [], t, bs, dur)
        frame, _ = self.stack.render(lon, lat, span, tint, tw)
        if self.ocean_tile is not None:
            frame = K.blend_ocean_texture(frame, self.ocean_tile, lon, lat, span)
        frame = self.extras.grade(frame)
        # The measured GGT plate grade (visual.plates.satellite): raw hillshade -> the
        # reference's dark-navy briefing plate. One token, so a re-measurement moves the
        # look and the grammar gate together.
        frame = GL.satellite_look(frame, self.tokens.get("plate_look"),
                                  amount=float((self.spec.get("render") or {}).get("look", 1.0)))
        # Canal corridors are painted first and the water is then put on the reference's own
        # measured ocean tone (map_color.ocean_hex[0] #2B5261 = HSV 0.55/0.38): a cut or lake
        # the DEM leaves as land lands on the same water tone as the open sea, and the grade's
        # 34 % dark-navy tint can no longer leave a hull sitting on `rgb(13,45,60)`.
        frame = self.extras.canal_water(frame, self.water_grid, lon, lat, span,
                                        color_hex=self._canal_ink_hex())
        frame = GL.ocean_tone_lock(frame, *self._ocean_hsv())
        # Night / tactical plate: solid ink, no hatch stripes (the brief's level-up 2). Applied
        # before the borders, so the national hairlines keep their normal ink instead of being
        # darkened with the photograph underneath them.
        night = bid in self.night_beats
        if night:
            # A hull on a night beat (red_sea b05) samples this sea: a deep member of the
            # daytime ocean tone, not the old near-black that read as land.
            frame = GL.night_frame(frame, sea=self._night_sea_rgb())
        frame = self.border_layer.render(frame, lon, lat, span)
        frame = np.clip(frame.astype(np.float32) * self.vignette, 0, 255).astype(np.uint8)
        # Focus dim (visual.palette.focus_dim): a beat that names a chokepoint mutes the rest of
        # the plate by its own measured -0.08 V / 26 px feather, before any country ink.
        fd = next((op for op in (beat.get("ops") or []) if op.get("op") == "focus_dim"), None)
        if fd is not None:
            a_fd = GL.envelope(t - bs, float(fd.get("at_frac", 0.0)) * dur,
                               float(fd.get("until_frac", 1.0)) * dur, 0.4, 0.25)
            if a_fd > 0:
                cfg = dict(self.tokens["ggt"].get("focus_dim") or {})
                fpt = fd.get("at") or beat.get("focus")
                if fpt is None:
                    fpt = [lon, lat]
                fx, fy = K.MP_screen(_point(self.spec, fpt), lon, lat, span)
                r_px = float(fd.get("r_px") or 0.0)
                if not r_px and fd.get("r_km"):
                    p1 = [float(_point(self.spec, fpt)[0]) + 1.0, float(_point(self.spec, fpt)[1])]
                    qx, _qy = K.MP_screen(p1, lon, lat, span)
                    px_per_km = abs(qx - fx) / max(1e-6, 111.32 * max(0.15, math.cos(math.radians(float(_point(self.spec, fpt)[1])))))
                    r_px = float(fd["r_km"]) * px_per_km
                if not r_px:
                    r_px = 0.42 * W
                frame = focus_dim(frame, fx, fy, r_px * 1.0,
                                  amount=abs(float(cfg.get("d_v") or -0.08)) * a_fd,
                                  feather_px=float(fd.get("feather_px") or cfg.get("feather_px") or 26.0))
                self.focus_records.append({"t": round(float(t), 3), "beat": bid,
                                           "at": [round(fx, 1), round(fy, 1)],
                                           "r_px": round(r_px, 1), "alpha": round(a_fd, 3),
                                           "d_v": cfg.get("d_v"),
                                           "feather_px": cfg.get("feather_px")})
        # Documentary broadcast tone (ggt_docu_tone): a 5-10 % centre-weighted spotlight so
        # cream type keeps its contrast on a dark sea or a desert. Off unless the spec asks.
        tone = self.tone_opts
        if tone.get("tone") == "docu":
            frame = DTL.spotlight(frame, float(tone.get("spotlight", DTL.TONE["spotlight"])))

        # Country fills: solid ink (+hatch on a day plate) with a cream rim and outer glow.
        fills = self._fill_ops(beat, t - bs, dur)
        if fills:
            base_scr = lambda p: K.MP_screen(p, lon, lat, span)  # noqa: E731
            for op, a in fills:
                name = op.get("country") or op.get("name") or ""
                polys = self.country_polys(name)
                if not polys:
                    continue
                scr_polys = GL.project(polys, base_scr)
                # Flag representation (ggt_flag_rules): `flag: YE` fills the territory with the
                # national flag instead of a flat ink. `mode: auto` asks the committed rule
                # (area/min-side at the beat anchor camera) and paints nothing when the rule
                # says the subject is too small to read - a `micro_flag`/`flag_pair` op then
                # carries the card instead.
                code = op.get("flag")
                if code:
                    meas = FRG.measure(scr_polys)
                    key = f"{bid}:{name}"
                    # One form per country for the whole episode (ggt_flag_rules.decide_episode):
                    # the pinned mode was decided from this country's most zoomed-out frame, so
                    # a zoom can never swap a territory fill for a card mid-shot. The pin already
                    # carries the playlist's genre gate, so a modern_geo episode lands here with
                    # mode='none' (genre_omits_flags) and paints no flag.
                    dec = self.flag_modes.get(str(name)) or {"t": round(float(t), 3),
                                                             **FRG.decide(
                                                                 meas, remote=bool(op.get("remote")),
                                                                 playlist=self.spec.get("playlist"))}
                    self.flag_decisions.setdefault(key, {"t": round(float(t), 3), **dec,
                                                        "here": meas})
                    if str(op.get("mode") or "auto") == "auto" and \
                            dec["mode"] != "territory_flag_fill":
                        self.flag_frames.append({"t": round(float(t), 3), "beat": bid,
                                                 "country": name, "drawn": False, **dec})
                        continue
                    frame, frec = FRG.territory_flag_fill(
                        frame, scr_polys, str(code), alpha=float(op.get("alpha", 0.58)) * a,
                        relief=float(op.get("relief", 0.85)),
                        rim=GL.hex_rgb(op.get("rim") or "#F8F4E6", GL.CREAM),
                        rim_w=int(op.get("rim_w", 4)), glow=float(op.get("glow", 0.55)) * a,
                        desat=float(op.get("desat", 0.0)))
                    self.flag_frames.append({"t": round(float(t), 3), "beat": bid,
                                             "country": name, **dec, **frec})
                    continue
                hatch = bool(op.get("hatch", True)) and not night and not bool(op.get("solid"))
                frame = GL.solid_fill(
                    frame, scr_polys, op.get("color") or "#E2762C",
                    alpha=float(op.get("alpha", 0.86)) * a, hatch=hatch,
                    hatch_alpha=float(op.get("hatch_alpha", 0.92)) * a if hatch else 0.0,
                    rim=GL.hex_rgb(op.get("rim") or "#F8F4E6", GL.CREAM),
                    rim_w=int(op.get("rim_w", 3)),
                    glow=float(op.get("glow", 0.5)),
                    rim_backing=float(op.get("rim_backing", 0.0)))
        # Zones a beat is describing (a controlled pocket, a blockaded water, a threat range):
        # diagonal hatch, never the country's own flag fill (ggt_flag_rules.hatch_zone).
        for op, a in self._zone_ops(beat, t - bs, dur):
            zname = str(op.get("zone") or op.get("name") or "")
            zone = (self.spec.get("geo", {}).get("zones") or {}).get(zname) or {}
            ring = zone.get("polygon") or []
            if len(ring) < 3:
                continue
            scr = [[K.MP_screen(p, lon, lat, span) for p in ring]]
            frame, zrec = FRG.hatch_zone(
                frame, scr, color=str(op.get("color") or "#E2762C"),
                alpha=float(op.get("alpha", 0.34)) * a,
                hatch_alpha=float(op.get("hatch_alpha", 0.62)) * a,
                rim=GL.hex_rgb(op.get("rim") or "#F8F4E6", GL.CREAM),
                rim_w=int(op.get("rim_w", 5)), glow=float(op.get("glow", 0.40)) * a,
                gap_px=float(op.get("gap_px", 26.0)), width_px=float(op.get("width_px", 4.0)))
            self.zone_frames.append({"t": round(float(t), 3), "beat": bid, "zone": zname, **zrec})
        if with_tilt:
            frame = self.tilt.warp(frame)
        return frame

    def plate_frame(self, t: float) -> Image.Image:
        """The map under everything: terrain, grade, borders, vignette - no hulls, labels or routes.

        G-ASSET-PLATE reads this, so a hull's own colour (a red tanker) can never read as land.
        """
        frame = self._plate_image(t, with_tilt=False)
        return Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))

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
        tint, tw = self._tint_for(bid, mods, t, bs, dur)
        frame = self._plate_image(t, with_tilt=True)
        pil = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)).convert("RGBA")
        self.layer_order = ["plate"]
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        # Units are composited after the caption band dim: a hull that scored with the map
        # annotation would dissolve to 30 % exactly where a beat frames it low in shot.
        asset_ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        # Non-map devices (photo card / magnifier / inset) get their own layer between the map
        # graphics and the typography: above the route and the washes they sit on, below every
        # word, so a name is never printed on a photograph and a route never crosses a card.
        dev_ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        asset_d = ImageDraw.Draw(asset_ov)
        # Additive light layer for the level pack (pin halo, flag pair light). Kept apart from
        # `ov` so a glow never dims with the caption-band alpha: light adds, ink fades.
        glow_ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))

        def scr(p):
            # One projection for plate ink and annotation: the tilt is the frame's, not a
            # per-element choice, so a border and a route on it cannot drift apart.
            return self.tilt.map(K.MP_screen(p, lon, lat, span))

        _luma_box: dict = {}

        def plate_luma_fn():
            """Plate luma of this frame in 0..255 (cached): the water ring under a hull is read
            from it, so it must be the same scale G-ASSET-CONTRAST and _separation_lift use."""
            if "a" not in _luma_box:
                arr = np.asarray(pil.convert("RGB"), dtype=np.float32)
                _luma_box["a"] = 0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]
            return _luma_box["a"]

        pending: list[dict] = []
        asset_boxes: list[tuple[int, int, int, int]] = []
        lines: list[list[tuple[float, float]]] = []
        drawn: dict[str, tuple[float, float]] = {}

        def box_around(x, y, hw, hh):
            asset_boxes.append((int(x - hw), int(y - hh), int(x + hw), int(y + hh)))

        glow = False
        glow_rings: list[list[tuple[float, float]]] = []
        if SEL.has(mods, "region_outline_glow") and tw > 0.05:
            rings = []
            for ring in self.beat_rings.get(bid) or []:
                pts = [scr(p) for p in ring]
                if len(pts) >= 3:
                    rings.append(pts)
            if rings:
                MOD.draw_outline_glow(ov, rings, self.tokens, tw)
                glow = True
                glow_rings = rings
        if bid in self.stage.wash:
            self.region_frames.append({"t": round(float(t), 4), "beat": bid,
                                       "tw": round(float(tw), 4), "glow": bool(glow)})

        # Documentary tone: a 1/4-res luma map of the plate so a hairline label can pick its
        # own ink instead of printing cream on a bright wash (brief: "지명 대비 보완").
        if (self.spec.get("render") or {}).get("tone") == "docu":
            small = np.asarray(pil.convert("RGB").resize((270, 480)), dtype=np.float32)
            ctx_luma = 0.2126 * small[..., 0] + 0.7152 * small[..., 1] + 0.0722 * small[..., 2]
        else:
            ctx_luma = None
        ctx = {"ov": ov, "d": d, "scr": scr, "box_around": box_around, "pending": pending,
               "luma_small": ctx_luma, "plate_luma_fn": plate_luma_fn,
               "asset_ov": asset_ov, "asset_d": asset_d, "glow_ov": glow_ov, "dev_ov": dev_ov,
               "asset_boxes": asset_boxes, "beat": beat, "bid": bid, "bi": bi, "t": t,
               "t_local": t_local, "dur": dur, "mods": mods, "measure": None,
               "lines": lines, "drawn": drawn}
        has_route = any(op.get("op") == "route" for op in beat.get("ops") or [])
        if not has_route:
            self._draw_carry_route(ctx)
        for op in beat.get("ops") or []:
            if id(op) in self.narr_suppress.get(bid, ()):
                # A number the narration selector absorbed into a comparison bar's label:
                # drawing both would put the same figure on screen twice.
                continue
            handler = OPS.get(op["op"])
            if handler is None:
                raise SpecError(f"beat {bid}: unknown op '{op['op']}'")
            ctx = handler(self, ctx, op) or ctx
            log = getattr(self, "visual_log", None)
            if log is not None:
                log.note_op(ctx, op, source="spec")
        _narr_draw(self, ctx)
        measure_layer = ctx.get("measure")

        if measure_layer is not None:
            pil = measure_layer.composite(pil.convert("RGB")).convert("RGBA")
        if glow_ov.getbbox() is not None:
            # Light goes on the plate, under every ink stroke and letter: the bloom must never
            # wash out the words that sit on top of it.
            pil = Image.fromarray(GL.add_bloom(np.asarray(pil.convert("RGB")), glow_ov,
                                               strength=0.85, radius=16.0)).convert("RGBA")

        # Typography goes on its own layer: the caption band alpha must not dim labels
        # (red_sea lost 30% label alpha on 142 frames) - placement keeps them out of the band.
        typ = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        cam_busy = self._camera_busy(t)
        # The plate's bright coastline / country-border hairline is a typography obstacle, read
        # from the frame that is actually painted (so a camera move needs no geometry). A wash
        # beat adds its own ivory region outline above the plate; that line is an obstacle too
        # (panama t=9.8: "PANAMA" on the white Panama outline).
        boundary = LL.BoundaryInkMap.from_plate(pil.convert("RGB"))
        if glow_rings and boundary is not None:
            rgn = self.tokens["region"]
            core_w = max(2.0, float(rgn["default_border_px"]) * float(rgn["emphasis_stroke_mult"]) * 0.45)
            boundary = boundary.with_strokes(glow_rings, width_px=core_w + 2.0, closed=True)
        placed = self.stage.labels.place(t, pending, asset_boxes, lines=lines, cam_busy=cam_busy,
                                        boundary=boundary, beat_end=be) \
            if pending else self.stage.labels.place(t, [], asset_boxes, lines=lines,
                                                    boundary=boundary, beat_end=be)
        # R-ROUTE-1 / R-Z-1: a route stroke is never cut away under a word. The letters paint on
        # their own layer above the map, so a line under a label is continuous and still
        # readable; the old knockout cut up to 180 px out of the route (request §8.2) and made
        # the trace-ink and the painted glyphs disagree about where the gap was.
        ink_boxes = [tuple(int(v) for v in (r.get("ink") or r.get("bbox") or []))
                     for r in placed if (r.get("ink") or r.get("bbox"))]
        ink_boxes = [b for b in ink_boxes if len(b) == 4]
        self.stage.labels.revise_line_occ(lines)
        # Withhold typography that still fails the existing G-LBL-OCC overlap limit (a hull on
        # the letters; a route stroke is not an occlusion any more).
        placed = self.stage.labels.suppress_occluded(placed, QLR.OCC_OVERLAP_LIMIT)
        self._paint_route_strokes(ctx)
        self.layer_order.append("route_strokes")
        plate_luma = None
        # A device (photo card / magnifier / inset) is a foreground object: a name printed on
        # top of the photograph is unreadable, so a label whose ink box lands inside a device
        # that is on screen this frame is withheld rather than painted over it.
        _live = [d for d in self.device_records if abs(float(d.get("t", -99)) - float(t)) < 0.5]
        dev_boxes = [tuple(int(v) for v in d["box"]) for d in _live]
        _owned = {str(i) for d in _live for i in (d.get("owns") or [])}
        # Ids held back from this frame on purpose (a duplicate behind the compare panel, a name
        # that would print on a device). Per frame: the trace dicts are reused across frames.
        self._frame_withheld = set()
        for rec in placed:
            if float(rec.get("alpha") or 0.0) <= 0.0:
                continue
            # One lead: while the comparison pair is on screen, a spec number in the same beat
            # that repeats its figure ("-50% / 13,213 ships") is the duplicate badge the user
            # pointed at - the panel already carries the number, so the extra one stands down.
            _cpv = getattr(self, "_cmp_panel", None)
            _cp_here = bool(_cpv) and abs(float(_cpv.get("t", -99)) - float(t)) < 1e-6
            if (_cp_here or any(d.get("device") == "compare_panel" for d in _live)) and \
                    str(rec.get("id", "")).startswith(f"number:{bid}:") and ":cmp:" not in str(rec.get("id")):
                self._frame_withheld.add(str(rec.get("id")))
                continue
            if dev_boxes:
                bb = rec.get("ink") or rec.get("bbox")
                if bb and len(bb) == 4:
                    # Overlap, not centre: a name printed on the bright interior of a magnifier
                    # loses its contrast even when its centre is a few pixels outside the circle
                    # (measured: 'SHIPPING LANES' 1.48, 'YEMEN' 1.38, compare base 1.01).
                    a = max(1.0, (float(bb[2]) - float(bb[0])) * (float(bb[3]) - float(bb[1])))
                    inter = 0.0
                    for bx0, by0, bx2, by2 in dev_boxes:
                        w = min(float(bb[2]), bx2) - max(float(bb[0]), bx0)
                        h = min(float(bb[3]), by2) - max(float(bb[1]), by0)
                        if w > 0 and h > 0:
                            inter += w * h
                    if inter / a > 0.18 and str(rec.get("id")) not in _owned:
                        # Withheld on purpose: the name would be printed on a foreground object.
                        # Recorded per frame (the trace dict is reused) so the pixel gates do not
                        # score the map that shows through its empty reservation box.
                        self._frame_withheld.add(str(rec.get("id")))
                        continue
            lead = rec.get("leader")
            if lead:
                self._draw_leader(typ, lead, float(rec["alpha"]))
            if plate_luma is None:
                # The ground a label is read on is the *composited* one: a country wash, the
                # 45-degree occupation hatch or a territory fill sits on ``ov`` above the plate,
                # so reading the bare plate made a white word on a sunlit hatch look like white
                # on navy (measured 2.2:1 in the pixels, 6:1 by the plate). The fill rule and
                # the contrast plate below both need the ground the viewer sees.
                ground = Image.alpha_composite(pil.convert("RGBA"), ov).convert("RGB")
                plate_luma = TM._lum(np.asarray(ground))
            key = str(rec.get("id"))
            _box, paint = self._blit(typ, rec, bg_luma=self._label_bg_for(rec, plate_luma),
                                     scrim_luma=self._label_bg_luma(plate_luma, rec),
                                     scrim_state=self._scrim_state.get(key))
            if self.text.records:
                self._scrim_state[key] = bool(self.text.records[-1].get("scrim"))
            rec["paint"] = paint
            if paint:
                # G-LBL-INK-MATCH: the reservation box the layout dodged vs. the pixels the
                # viewer sees, both measured on the frame that was actually drawn.
                self.text_paint.append({"t": round(float(t), 4), "id": rec.get("id"),
                                        "kind": rec.get("kind"), "alpha": round(float(rec["alpha"]), 3),
                                        "ink": list(rec.get("ink") or rec.get("bbox") or []),
                                        "paint": [int(v) for v in paint],
                                        "held": bool(rec.get("held"))})

        painted_ids = {str(r.get("id")) for r in placed if float(r.get("alpha") or 0.0) > 0.0}
        if len(self._label_bg_lock) > len(painted_ids):
            self._label_bg_lock = {k: v for k, v in self._label_bg_lock.items() if k in painted_ids}
        if len(self._scrim_state) > len(painted_ids):
            self._scrim_state = {k: v for k, v in self._scrim_state.items() if k in painted_ids}

        ova = np.asarray(ov).copy()
        ova[:, :, 3] = (ova[:, :, 3].astype(np.float32) * self.band_a).astype(np.uint8)
        ov = Image.fromarray(ova, "RGBA")
        ov.alpha_composite(asset_ov)
        self.layer_order.append("assets")
        drawn_text = ink_boxes or [(int(r["bbox"][0]), int(r["bbox"][1]), int(r["bbox"][2]), int(r["bbox"][3]))
                                   for r in placed if r.get("bbox")]
        flow_clear = float(self.tokens["typography"]["line_obstacle_px"])
        flow_cfg = ((self.asset.vis() or {}).get("flow") or {}).get("heading_arrow") or {}
        flow_min = float(flow_cfg.get("len_px_abs_min") or 40.0)
        for mark in self._flow_marks_to_draw(ctx.get("flow_marks") or [], drawn_text,
                                            clear_px=flow_clear, abs_min=flow_min):
            # Flow arrows ride above the caption-band alpha: the reference keeps them at full
            # strength, and at 30 % a 10 px gold shaft turns into a grey smudge.
            self.attack.heading_arrow(ov, mark["x"], mark["y"], mark["angle_deg"], mark["length"],
                                      draw_frac=float(mark.get("draw_frac") or 1.0),
                                      alpha=float(mark.get("alpha") or 0.9), outline=False)
            # Only the arrows that reached the frame are recorded, so G-ASSET-FLOW and
            # G-ARROW-FOLLOW judge what the viewer sees.
            hx, hy = (ctx.get("drawn") or {}).get(mark.get("asset")) or (None, None)
            self.heading_records.append({"t": round(float(t), 3), "width_px": mark["width"],
                                         "len_px": round(float(mark["length"]), 1),
                                         "draw_frac": round(float(mark.get("draw_frac") or 1.0), 3),
                                         "hull_px": mark.get("hull_px"),
                                         "asset": mark.get("asset"), "kind": "vessel",
                                         "ax": round(float(mark["x"]), 1), "ay": round(float(mark["y"]), 1),
                                         "hx": (round(float(hx), 1) if hx is not None else None),
                                         "hy": (round(float(hy), 1) if hy is not None else None),
                                         "anchor": mark.get("anchor") or "map",
                                         "event": mark.get("event")})
            ex = mark["x"] + math.cos(math.radians(mark["angle_deg"])) * mark["length"]
            ey = mark["y"] + math.sin(math.radians(mark["angle_deg"])) * mark["length"]
            self._flow_boxes.append((int(min(mark["x"], ex)) - 10, int(min(mark["y"], ey)) - 10,
                                     int(max(mark["x"], ex)) + 10, int(max(mark["y"], ey)) + 10))
        # ---- the comparison panel, drawn from the boxes its figures actually landed in -------
        cp = getattr(self, "_cmp_panel", None)
        if cp and abs(float(cp.get("t", -99)) - float(t)) < 1e-6:
            boxes = [r["paint"] for r in self.text_paint
                     if str(r.get("id")) in cp["ids"] and abs(float(r["t"]) - float(t)) < 0.05]
            alphas = [float(r.get("alpha", 1.0)) for r in self.text_paint
                      if str(r.get("id")) in cp["ids"] and abs(float(r["t"]) - float(t)) < 0.05]
            if boxes:
                al = float(cp["alpha"]) * (min(alphas) if alphas else 1.0)
                boxes.sort(key=lambda b: b[0])
                base_bx, new_bx = boxes[0], boxes[-1]
                sub_h = _cmp_sub_reserve(self) if (cp.get("base_sub") or cp.get("new_sub")) else 0.0
                chip = _cmp_chip(cp)   # kept in the record for a later chip layout; not drawn
                chip_w = 0.0
                bx0 = base_bx[0] - 30
                # With a basis label the panel's top edge clears that label; without one it
                # keeps the plain 20 px seat above the figures.
                by0 = min(b[1] for b in boxes) - (sub_h if sub_h else 20.0)
                bx1 = max(new_bx[2] + 30 + chip_w, new_bx[2] + 30)
                by1 = max(b[3] for b in boxes) + 26
                self.text._draw_editorial_panel(dev_ov, (int(bx0), int(by0), int(bx1), int(by1)),
                                                alpha=al)
                _cmp_annotations(self, dev_ov, base_bx, new_bx, cp, al, chip, sub_h,
                                 panel=(bx0, by0, bx1, by1))
                dev_boxes.append((int(bx0), int(by0), int(bx1), int(by1)))
                self.device_records.append({"t": round(float(t), 3), "beat": bid,
                                            "device": "compare_panel", "owns": list(cp["ids"]),
                                            "box": [int(bx0), int(by0), int(bx1), int(by1)]})
        ov.alpha_composite(dev_ov)
        self.layer_order.append("devices")
        ov.alpha_composite(typ)
        self.layer_order.append("typography")
        self._assert_zorder()
        composited = None
        if self.measure_text_pixels:
            composited = np.asarray(Image.alpha_composite(pil, ov).convert("RGB"))
            self._measure_text_pixels(composited, placed, t)
            # G-GRAMMAR visual-similarity input: one HSV mean per second of the composited
            # frame, measured on the same playthrough the video comes from.
            if t >= self._hsv_next - 1e-9:
                small = cv2.resize(composited, (270, 480), interpolation=cv2.INTER_AREA)
                hsv = cv2.cvtColor(small, cv2.COLOR_RGB2HSV)
                self.hsv_samples.append({"t": round(float(t), 2),
                                         "hsv_mean": [round(float(hsv[..., 0].mean()), 1),
                                                      round(float(hsv[..., 1].mean()) / 255.0, 4),
                                                      round(float(hsv[..., 2].mean()) / 255.0, 4)]})
                self._hsv_next = float(t) + 1.0
        K.draw_captions(ov, self.chunks[bi], max(0.0, t_local), self.f_cap)
        self.layer_order.append("captions")
        self._note_ident_visibility(t, drawn)
        out = np.asarray(Image.alpha_composite(pil, ov).convert("RGB"))[:, :, ::-1].copy()
        out = self.extras.ending_fade(out, t, self.duration)
        self.layer_order.append("ending_fade")
        return Image.fromarray(out[:, :, ::-1])

    def _assert_zorder(self) -> None:
        """R-Z-1 / G-TEXT-ZORDER: after the typography layer only the caption band and the
        ending fade may composite. Asserted at run time so a new layer added in the wrong
        place fails the render instead of quietly covering the words.
        """
        order = self.layer_order
        if "typography" not in order:
            return
        after = order[order.index("typography") + 1:]
        allowed = {"captions", "ending_fade"}
        bad = [n for n in after if n not in allowed]
        if bad:
            raise AssertionError(f"layer order violates G-TEXT-ZORDER: {order} (after typography: {bad})")

    def _camera_busy(self, t: float) -> bool:
        """True while the camera pans faster than the label settle token (a new label waits)."""
        dt = 1.0 / 30.0
        lon0, lat0, span0, _ = self.plan.evaluate(max(0.0, t - dt))
        lon1, lat1, span1, _ = self.plan.evaluate(t)
        span_h = max(1e-6, span1 / (1080.0 / 1920.0))
        pan_h_s = math.hypot(lon1 - lon0, lat1 - lat0) / span_h / dt
        return pan_h_s > float(self.tokens["typography"]["settle_pan_h_s"])

    def _note_ident_visibility(self, t: float, drawn: dict[str, tuple[float, float]]) -> None:
        for op in self.ident_zoom.ops:
            if not (op.t0 - 1e-4 <= t <= op.t1 + 1e-4):
                continue
            xy = drawn.get(op.asset_id)
            vis = bool(xy and 0 <= xy[0] <= W and 0 <= xy[1] <= H)
            self.ident_frames.setdefault(op.asset_id, []).append((round(t, 4), vis))

    def _lane_bounds(self, ctx: dict, dense: list, n: int, klass: str = "ocean_liner",
                     hull_px: float = 96.0) -> tuple[float, float]:
        """Index range of a route that is actually in shot (hull-sized margin) and on water.

        The traveller used to ride the *drawn* route to its last vertex. Once a beat draws the
        whole route, that tip is off screen (the Mediterranean end while the camera holds the
        strait), so the hull left the frame and stayed there — the boat the plot was about
        became a missing asset.

        The margin is half the hull's own on-screen length: the room a hull needs to be seen
        as a hull. It used to be a flat ``m = 140.0`` px, which pulled a 60 px marker as far
        from the edge as a 260 px liner and, because the lane shrinks when the camera zooms
        in, clamped the index backwards (request §7.1-b). It is a length of *this* hull, not a
        frame constant. The bounds only limit where the hull may enter and brake; they never
        move a hull that is already further along (see ``_draw_ship``).

        **Provenance: derived, not measured.** The reference corpus's own hull-entry margin is
        unmeasured (request §7.2-1 `[unmeasured]`: the yellow blob's screen motion cannot be
        separated from zoom/tilt), so the request asked for a hull-proportional *derived* value
        instead of an invented threshold. The derivation (a hull whose centre sits closer than
        half its own screen length to the frame edge is cut, so it no longer reads as a hull),
        the before/after numbers and the plan to replace this with a measured table
        (``learned_vessel_water.json`` p50/p95) are recorded in
        ``flipcut/research/pr25_p0_implementation_2026-11-30.md`` §1.1.
        """
        last = float(max(0, int(n) - 1))
        if not dense:
            return -1.0, last
        scr = ctx["scr"]
        grid = getattr(self, "water_grid", None)
        m = 0.5 * max(1.0, float(hull_px))
        idx = []
        for i in range(min(int(n), len(dense))):
            x, y = scr(dense[i])
            if not (m <= x <= W - m and m <= y <= H - m):
                continue
            if grid is not None and not grid.is_allowed(float(dense[i][0]), float(dense[i][1]), klass):
                continue
            idx.append(i)
        if not idx:
            return -1.0, last
        return float(idx[0]), float(idx[-1])

    def _span(self, t: float) -> float:
        """Camera span in degrees at t (the visibility floor uses it)."""
        try:
            return float(self.plan.evaluate(float(t))[2])
        except Exception:
            return 24.0

    def _flow_marks_to_draw(self, marks: list[dict], text_boxes: list[tuple],
                            clear_px: float = 10.0, abs_min: float = 40.0) -> list[dict]:
        """Keep, shorten, shift, or hide gold arrows so they clear typography (§3.4).

        A shaft that only *misses* a reservation AABB can still sit on the letter caps
        (a few pixels of gap is not clearance). Each mark is resolved against the ink
        boxes with typography.line_obstacle_px as the gap, then shortened toward the
        learned flow floor, then shifted sideways, then dropped.
        """
        out = []
        for m in marks:
            # G-ASSET-FLOW already requires length in [0.7*hull, length_hull_mul*hull].
            # Shorten toward that floor; if typography still covers the shaft, hide it
            # instead of recording an out-of-band stub.
            hull = m.get("hull_px")
            # The gate reads hull_px and len_px rounded to 0.1 px, so keep the floor one
            # rounding step above 0.7*hull or a 82.80 px shaft fails 0.7*118.3 = 82.81.
            band_min = (max(float(abs_min), 0.7 * round(float(hull), 1) + 0.1)
                        if hull else float(abs_min))
            resolved = LL.resolve_heading_arrow(m, text_boxes, clear_px=clear_px,
                                                abs_min=band_min, frame_w=W, frame_h=H)
            if resolved is not None:
                out.append(resolved)
        return out

    def _hero_capped(self, px: float, span: float, design: float) -> float:
        """Ident hero size only while the shot is tight enough to justify it.

        A 264 px hull is 24.6 %W: the reference draws that inside a regional shot that
        holds the waterway (v8c: the Red Sea fills the frame). On a 14 deg pull-out the
        same px sits over the whole Horn of Africa, and the hull reads as a model boat
        parked on two countries. Outside ``visibility.ident_hero.max_span_deg`` the unit
        goes back to its design size, as the request allows.
        """
        hero = (self.asset.vis() or {}).get("ident_hero") or {}
        max_span = float(hero.get("max_span_deg") or 12.0)
        if float(span) <= max_span + 1e-6:
            return float(px)
        return float(min(float(px), float(design)))

    def _sprite_axis(self, sprite: str):
        """Measured hull axis of the sprite (cached), for the real heading error."""
        return self._sprite_meta(sprite)[0]

    def _sprite_style(self, sprite: str):
        """Style class measured from the sprite itself (cached)."""
        return self._sprite_meta(sprite)[1]

    def _sprite_meta(self, sprite: str):
        key = str(sprite)
        cache = self.__dict__.setdefault("_axis_cache", {})
        if key not in cache:
            img = None
            try:
                name = key.split(":", 1)[1] if ":" in key else key
                img = self.stage.bank.image(name)
            except Exception:
                img = self.stage.sprites.get(name if ':' in key else key)
            cache[key] = (AP.sprite_axis_deg(img), AP.sprite_style(img, key))
        return cache[key]

    def _beat_hero_elsewhere(self, beat: dict, asset_id: str) -> bool:
        """True when this beat titles another object (GALAXY LEADER), not this hull.

        The gold vector and an ident-size hull belong to the beat's subject. In the
        hijacking beat the container ship is map context behind the tanker and its name,
        so it stays at design size and carries no arrow (§3.4).
        """
        for op in beat.get("ops") or []:
            if op.get("op") != "ship" or op.get("asset") == asset_id:
                continue
            other = next((a for a in self.spec["assets"] if a["id"] == op.get("asset")), None)
            if other and (other.get("proper_name") or "").strip():
                return True
        return False

    # ------------------------------------------------------------------ flow arrows
    def _flow_budget(self) -> dict:
        """Per-episode arrow budget from the reference distribution (§1.3-1.5).

        The reference writes a movement arrow as a short *annotation*: 1-10 events per
        episode (p90 8 in 100 s = 5.9/min), one event 0.25-1.75 s, and an arrow on
        0.7-4.6 % of sampled frames. Our 86 s piece carried 169 recorded arrows over
        142 frames (an arrow on every moving frame of the hull), which is what the
        viewer saw as a vector stuck to the ship.
        """
        flow = self.asset.flow()
        cfg = flow.get("heading_arrow") or {}
        per_min = (cfg.get("events_per_min") or {})
        dur = float(self.duration)
        max_events = int(math.floor(float(per_min.get("p90") or 0.0) * dur / 60.0 + 1e-6))
        total_cap = float(cfg.get("arrow_time_frac_max") or 0.0) * dur
        return {"max_events": max_events, "total_cap_s": round(total_cap, 3),
                "min_gap_s": (dur / max_events) if max_events > 0 else dur,
                "dur_s": dur}

    def _flow_event_for(self, aid: str, t: float) -> dict | None:
        for ev in self._flow_events:
            if ev["asset"] == aid and ev["t0"] - 1e-6 <= t <= ev["t1"] + 1e-6:
                return ev
        return None

    def _flow_event_may_start(self, t: float) -> bool:
        b = self._flow_budget()
        if b["max_events"] <= 0 or b["total_cap_s"] <= 0.0:
            return False
        used = sum(float(ev["t1"]) - float(ev["t0"]) for ev in self._flow_events)
        if used >= b["total_cap_s"] - 1e-6:
            return False
        if self._flow_events and t - float(self._flow_events[-1]["t1"]) < b["min_gap_s"] - 1e-6:
            return False
        return True

    def _flow_anchor(self, ctx, x: float, y: float, hull_px: float, route_name: str,
                     s_idx: float | None = None) -> tuple[list[float], float]:
        """A point on the route ahead of the hull, in geographic coordinates.

        The arrow is an annotation of the *course*, so it is pinned to the map, not to the
        hull: the hull keeps sailing while the shaft stays where it was drawn. Returns
        (lonlat, angle_deg) with the angle pointing along the route.
        """
        route = (self.routes.get(str(route_name or "")) or {})
        dense = route.get("dense") or []
        if not dense:
            return None, 0.0
        want = float(hull_px) * 0.9
        if s_idx is None:
            idx0 = min(range(len(dense)), key=lambda i: (ctx["scr"](dense[i])[0] - x) ** 2
                       + (ctx["scr"](dense[i])[1] - y) ** 2)
        else:
            idx0 = max(0, min(len(dense) - 1, int(round(float(s_idx)))))
        j_end = idx0
        for k in range(1, 40):
            j = min(len(dense) - 1, idx0 + k)
            j_end = j
            px, py = ctx["scr"](dense[j])
            if math.hypot(px - x, py - y) >= want or j == len(dense) - 1:
                break
        anchor = [float(dense[j_end][0]), float(dense[j_end][1])]
        j_next = min(len(dense) - 1, j_end + 1)
        ax, ay = ctx["scr"](anchor)
        nx, ny = ctx["scr"](dense[j_next])
        ang = 0.0
        if math.hypot(nx - ax, ny - ay) > 1e-3:
            ang = math.degrees(math.atan2(ny - ay, nx - ax))
        elif j_end > 0:
            px, py = ctx["scr"](dense[j_end - 1])
            if math.hypot(ax - px, ay - py) > 1e-3:
                ang = math.degrees(math.atan2(ay - py, ax - px))
        return anchor, ang

    def _flow_suppressed(self, ctx) -> bool:
        """True when the shot already states its own direction (§1 arrow rule).

        User decision 2026-11-29 (request §1.6): a gold vector next to a route line repeats
        the line that is already drawn, and on a curved strait it shook with the hull. So an
        arrow is not drawn on a beat that paints a route line or follows one hull along it;
        the mechanism stays for the reference's other use (a fixed map annotation of a
        formation / front movement, no route line, no single tracked hull).
        """
        flow = self.asset.flow() or {}
        rules = [str(x) for x in (flow.get("suppress_when") or [])]
        if not rules:
            return False
        ops = (ctx.get("beat") or {}).get("ops") or []
        if "route_line_drawn" in rules and any(op.get("op") == "route" for op in ops):
            return True
        if "single_hull_follow" in rules:
            ships = [op for op in ops if op.get("op") == "route" and op.get("ship")]
            if len(ships) == 1:
                return True
        return False

    def _heading_arrow(self, ctx, x: float, y: float, angle_rad: float, hull_px: float,
                       aid: str, speed_px_s: float | None = None, route_name: str = "",
                       s_idx: float | None = None) -> None:
        """Gold course arrow, pinned to the map (§1 arrow rule).

        The reference keeps its gold vector as a short annotation of the movement
        direction (RFJhzBwVFSs t=10.2/10.5: shafts beside the fleet, 0.7-1.1 s draw-on,
        gone a moment later). A shaft riding a hull is blocked by
        ``visibility.flow.block_object_following``: it repeats the route line and, at one
        shaft per hull per frame, filled the shot (169 arrows / 142 frames).
        """
        flow = self.asset.flow()
        cfg = flow.get("heading_arrow") or {}
        if not cfg:
            return
        if self._flow_suppressed(ctx):
            return
        t = float(ctx["t"])
        ev = self._flow_event_for(aid, t)
        if ev is None:
            if speed_px_s is not None and float(speed_px_s) < float(flow.get("min_speed_px_s") or 12.0):
                return
            # The annotation belongs to a course the viewer can see: an arrow placed while
            # the hull is still off frame would put its shaft outside the margin too.
            if not (8.0 <= float(x) <= W - 8.0 and 8.0 <= float(y) <= H - 8.0):
                return
            if not self._flow_event_may_start(t):
                return
            anchor, _anchor_ang = self._flow_anchor(ctx, x, y, hull_px, route_name, s_idx)
            if anchor is None:
                return
            # Heading = the hull's own travel tangent (what the arrow claims), not the
            # polyline's vertex order: the reference shaft points where the vessels are going.
            ang = math.degrees(angle_rad)
            draw = cfg.get("draw_on_s") or [0.7, 1.1]
            draw_on = float(draw[-1] if isinstance(draw, list) else draw)
            len_s = (cfg.get("event_len_s") or {})
            ev_len = max(draw_on, float(len_s.get("p90") or draw_on))
            ev = {"id": len(self._flow_events), "asset": aid, "t0": round(t, 3),
                  "t1": round(t + ev_len, 3), "anchor": [float(anchor[0]), float(anchor[1])],
                  "angle_deg": float(ang), "draw_on_s": draw_on,
                  "hull_px": round(float(hull_px), 1), "beat": ctx.get("bid")}
            self._flow_events.append(ev)
        mul = float(cfg.get("length_hull_mul") or 1.6)
        length = min(float(ev["hull_px"]) * mul, float(cfg.get("len_frame_frac_max") or 0.30) * W)
        length = max(length, float(cfg.get("len_px_abs_min") or 40.0))
        length = min(length, float(cfg.get("len_frame_frac_max") or 0.30) * W)
        ax, ay = ctx["scr"](ev["anchor"])
        u = (t - float(ev["t0"])) / max(1e-6, float(ev["draw_on_s"]))
        # Queued, not drawn here: the caption-band alpha would dim a flow cue that the
        # reference keeps at full strength, so frame() draws these on the un-dimmed pass.
        ctx.setdefault("flow_marks", []).append({"x": ax, "y": ay,
                                                 "angle_deg": round(math.degrees(angle_rad), 1),
                                                 "length": length,
                                                 "draw_frac": max(0.0, min(1.0, u)),
                                                 "alpha": float(cfg.get("alpha") or 0.9),
                                                 "width": float(np.mean(cfg.get("shaft_width_px")
                                                                        if isinstance(cfg.get("shaft_width_px"), list)
                                                                        else [cfg.get("shaft_width_px") or 10.6])),
                                                 "hull_px": round(float(hull_px), 1),
                                                 "anchor": "map", "event": ev["id"],
                                                 "asset": aid})

    def _queue_route_stroke(self, ctx: dict, pts: list, *, outline: int, width: int,
                            outline_col: tuple, col: tuple, fade: float,
                            dashed: bool, dash: tuple, arrow: bool = False,
                            arrow_outline: tuple | None = None, arrow_size: float = 14.0,
                            thin: bool = False, thin_px: float = 2.0) -> None:
        """Defer a route stroke until typography is placed so it can be gapped under labels."""
        ctx.setdefault("route_strokes", []).append({
            "pts": pts, "outline": int(outline), "width": int(width),
            "outline_col": outline_col, "col": col, "fade": float(fade),
            "dashed": bool(dashed), "dash": dash, "arrow": bool(arrow),
            "arrow_outline": arrow_outline, "arrow_size": float(arrow_size),
            "thin": bool(thin), "thin_px": float(thin_px),
        })
        # Full polyline is still an obstacle for placement; occ is revised after the knockout.
        ctx["lines"].append({"pts": pts, "w": float(thin_px) * 2.0 if thin else (12.0 if dashed else 11.0),
                             "duty": (24.0 / 39.0) if dashed else 1.0, "gap": True})

    def _paint_route_strokes(self, ctx: dict) -> None:
        """Paint queued routes as continuous strokes (R-ROUTE-1: no label knockout).

        Each stroke records what was painted (``painted`` pieces and the full ``pts``) so
        G-ROUTE-CONTINUITY can tell an intended break (progressive draw, frame clip) from an
        unexplained one without guessing from pixels.
        """
        for st in ctx.get("route_strokes") or []:
            pts = [tuple(float(v) for v in p) for p in (st["pts"] or [])]
            if len(pts) < 2:
                continue
            if st.get("thin"):
                # Documentary tone: a hairline route, antialiased, with a small open head.
                DTL.thin_line(ctx["ov"], pts, width=float(st.get("thin_px") or 2.0),
                              col=tuple(st["col"][:3]), alpha=float(st["col"][3]) / 255.0 * float(st["fade"]),
                              dashed=st["dashed"], arrow=st["arrow"],
                              head_px=float(st.get("arrow_size") or 9.0))
            else:
                # Supersampled stroke. The halo width and the core width are the
                # measured path_line outline and width; the geometry is the
                # water-constrained curve from route_dense.
                K.paint_aa_route(ctx["ov"], pts, core=tuple(st["col"]), halo=tuple(st["outline_col"]),
                                 core_w=float(st["width"]), halo_w=float(st["outline"]),
                                 dashed=bool(st["dashed"]), dash=tuple(st["dash"]),
                                 arrow=bool(st["arrow"] and not st.get("thin")),
                                 arrow_size=float(st.get("arrow_size") or 14.0))
            self.route_strokes.append({"t": round(float(ctx["t"]), 4), "bi": ctx["bi"],
                                       "pts": [[round(p[0], 2), round(p[1], 2)] for p in pts],
                                       "painted": [[[round(p[0], 2), round(p[1], 2)] for p in pts]],
                                       "dashed": bool(st["dashed"]),
                                       "label_gap_px": 0.0})

    def _path_tangent_deg(self, aid: str, x: float, y: float, t: float,
                          commanded_deg: float) -> float:
        """Local path tangent in the current camera, from the unit's motion heading.

        ``commanded_deg`` is already the path tangent: the traveler samples the geo
        polyline around the hull and projects those points with *this* frame's camera
        (``TravelFrame.angle`` / the pose heading). Consecutive *screen* positions
        also contain the camera pan, so they are not the path tangent and would
        report ~180 deg errors during a zoom or hold.
        """
        self._heading_xy[aid] = (float(t), float(x), float(y))
        return float(commanded_deg)

    def _record_drawn_heading(self, aid: str, atype: str, t: float, x: float, y: float,
                              motion_deg: float, native_deg: float, pil_rotate_deg: float,
                              px: float, **kwargs) -> None:
        """G-ASSET-HEADING: drawn nose (native + applied rotation) vs path tangent."""
        tangent = self._path_tangent_deg(aid, x, y, t, motion_deg)
        err = AP.heading_error_from_draw(native_deg, pil_rotate_deg, tangent)
        self.asset.record(aid, atype, t, err, px, x=x, y=y, deg=motion_deg, **kwargs)

    def _draw_carry_route(self, ctx: dict) -> None:
        """Keep a red route from an earlier beat faintly on the map (v8c carry-over).

        The spec's b10-b12 have no route op, so the red Asia route vanished in the new render
        (regression R5). A beat without a route op inherits the last red route, at the token
        alpha, for at most route.carryover_max_beats beats.
        """
        tokr = self.tokens.get("route") or {}
        max_beats = int(tokr.get("carryover_max_beats") or 3)
        src = None
        for entry in reversed(self.route_log):
            if entry["red"] and ctx["bi"] - entry["bi"] <= max_beats and not entry.get("carried"):
                src = entry
                break
        if src is None:
            return
        rt = self.routes.get(src["name"])
        if not rt:
            return
        pts = [ctx["scr"](p) for p in rt["dense"]]
        if len(pts) < 2:
            return
        a = float(tokr.get("carryover_alpha") or 0.25)
        self._queue_route_stroke(ctx, pts, outline=10, width=5,
                                outline_col=(10, 14, 18, int(160 * a)),
                                col=RED[:3] + (int(238 * a),), fade=a,
                                dashed=False, dash=(0, 0), arrow=False)

    def _tint_for(self, bid: str, mods: list[str], t: float, bs: float, dur: float):
        """Region wash weight for this beat, from the spec's own wash op (no frame state)."""
        if not SEL.has(mods, "region_soft_wash"):
            return None, 0.0
        key = self._tint_key(bid)
        if bid not in self.beat_rings:
            return None, 0.0
        t0 = bs + float(self.stage.wash_at.get(bid, 0.0)) * dur
        return key, MOD.region_weight(t, t0, self.tokens)

    def _draw_leader(self, layer: Image.Image, lead: dict, alpha: float) -> None:
        """Hairline + end dot from a label to the point it names (reference LeaderLabel).

        Thin dark casing under a white hairline so the line reads on water and on land; the end
        dot sits on the anchor. Drawn on the typography layer, so the caption-band alpha never
        dims it and the text paints over its own start.
        """
        d = ImageDraw.Draw(layer)
        a = max(0.0, min(1.0, alpha))
        p0 = (float(lead["x0"]), float(lead["y0"]))
        p1 = (float(lead["x1"]), float(lead["y1"]))
        d.line([p0, p1], fill=(8, 10, 14, int(200 * a)), width=4)
        d.line([p0, p1], fill=(250, 250, 248, int(225 * a)), width=2)
        r = 3.5  # measured 7 px end dot in the reference
        d.ellipse((p1[0] - r - 1, p1[1] - r - 1, p1[0] + r + 1, p1[1] + r + 1),
                  fill=(8, 10, 14, int(220 * a)))
        d.ellipse((p1[0] - r, p1[1] - r, p1[0] + r, p1[1] + r),
                  fill=(250, 250, 248, int(240 * a)))

    def _water_luma(self, ctx: dict, x: float, y: float, hull_px: float) -> float | None:
        """Background luma a hull must separate from: the darker side of the plate ring.

        G-ASSET-CONTRAST compares the hull's pixels with the water around it, so the hull's
        separation lift has to be driven by the same ring. The plate (before any hull) is read
        once per frame and cached on the ctx.

        The ring's *median* is the wrong driver where land is in it: a hull inside a canal has
        water under it and both banks beside it, so the median is sand (luma ~100), the lift
        then reads the hull as "already separate" and the hull keeps the canal's own value
        (panama canal_ship, dL 4.9). A hull drawn in water is separated from the *water*, so
        the dark quartile of the ring is what it has to clear.
        """
        fn = ctx.get("plate_luma_fn")
        if fn is None:
            return None
        luma = fn()
        r = max(18.0, float(hull_px) * 0.85)
        vals = []
        for k in range(12):
            ang = 2 * math.pi * k / 12.0
            xx = int(max(0, min(W - 1, x + r * math.cos(ang))))
            yy = int(max(0, min(H - 1, y + r * math.sin(ang))))
            vals.append(float(luma[yy, xx]))
        return float(np.percentile(vals, 25)) if vals else None

    def _label_bg_for(self, rec: dict, luma: np.ndarray) -> float:
        """Background luma for this label record, fixed for the run it belongs to."""
        key = str(rec.get("id"))
        val = self._label_bg_lock.get(key)
        if val is None:
            val = self._label_bg_luma(luma, rec)
            self._label_bg_lock[key] = val
        return val

    def _label_bg_luma(self, luma: np.ndarray, rec: dict) -> float:
        """Median luminance of the plate under a label (the fill rule's input)."""
        box = rec.get("ink") or rec.get("bbox")
        if not box:
            return 0.0
        x0, y0, x1, y1 = [int(round(float(v))) for v in box]
        x0, x1 = max(0, min(x0, W)), max(0, min(x1, W))
        y0, y1 = max(0, min(y0, H)), max(0, min(y1, H))
        if x1 - x0 < 2 or y1 - y0 < 2:
            return 0.0
        patch = luma[y0:y1:2, x0:x1:2]
        # The brightest quarter of the word's own box, not its average: a fill has to clear the
        # worst patch it will be read on, not the dark half of a coastline crossing.
        return float(np.percentile(patch, 75)) if patch.size else 0.0

    def _measure_text_pixels(self, rgb: np.ndarray, placed: list[dict], t: float) -> None:
        """Measure each visible label on the composited frame (G-TXT-INK-VISIBLE).

        Uses the *painted* glyph box, so a label that the trace says is visible but that the
        frame does not show (or shows too faintly to read) is caught by pixels, not by the
        renderer's own record. Run only on the QC replay cadence.
        """
        for rec in placed:
            if float(rec.get("alpha") or 0.0) < 0.5:
                continue
            # A name the renderer withheld on purpose (it would sit on a magnifier, a photo
            # card or the comparison panel) is not on screen: measuring its reservation box
            # reads the map underneath and scored the *terrain's* contrast as the label's
            # (YEMEN 1.38-1.50 at t=43.0-44.8 under the 30 km ring, 2026-12-04 - a FAIL on a
            # label the frame never showed). What this gate is for - a trace that says
            # "visible" while the plate shows no glyph - survives: only deliberate holds skip.
            if str(rec.get("id")) in getattr(self, "_frame_withheld", ()):
                continue
            # No paint this frame at all: the trace says "visible" but the plate carries no
            # glyph (an alpha ramp that has not reached the ink, a hold). Its reservation box is
            # map, so measuring it scores the terrain. Whether a visible trace really painted is
            # a trace question, not a contrast one.
            if not rec.get("paint"):
                continue
            box = rec["paint"]
            got = TM.pixel_text_contrast(rgb, box)
            if got is None:
                continue
            ratio, ink, bg = got
            self.text_pixel_checks.append({
                "t": round(float(t), 3), "id": rec.get("id"), "kind": rec.get("kind"),
                "text": rec.get("text"), "alpha": round(float(rec["alpha"]), 3),
                "box": [int(v) for v in box], "ratio": round(float(ratio), 3),
                "ink_luma": round(float(ink), 1), "bg_luma": round(float(bg), 1),
                "held": bool(rec.get("held"))})

    def _blit(self, ov: Image.Image, rec: dict, bg_luma: float | None = None,
              scrim_luma: float | None = None, scrim_state: bool | None = None):
        kind = rec["kind"]
        extra = rec.get("extra") or {}
        if kind == "number":
            kind = extra.get("num_kind") or "count"
        sub = extra.get("secondary")
        box = self.text.draw(ov, (rec["x"], rec["y"]), rec["text"], kind, sub=sub,
                             tilt_deg=float(rec.get("tilt") or 0.0), alpha=float(rec["alpha"]),
                             font=rec.get("font") or None, px=rec.get("style_px"),
                             bg_luma=bg_luma, scrim_luma=scrim_luma, scrim_state=scrim_state,
                             fill_lock=extra.get("fill_lock"), plate=bool(extra.get("plate")))
        paint = (self.text.records[-1].get("paint") if self.text.records else None)
        return box, paint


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

def _queue_label(self, ctx, text, x, y, dx=0.0, dy=0.0, rid=None, kind="place", font=None, follow=False,
                 tilt=0.0, style_px=None):
    # P1-C: one line the first time a type tag reaches the queue, so a CI log says which generic
    # name was put on screen, when, on which beat - before any gate reports on it.
    if str(rid or "").startswith("type:"):
        seen = getattr(self, "tag_queued", None)
        if seen is None:
            seen = self.tag_queued = set()
        if str(rid) not in seen:
            seen.add(str(rid))
            print(f"[type-tag] queued {text!r} id={rid} t={float(ctx.get('t') or 0.0):.2f}s "
                  f"beat={ctx.get('bid')}", flush=True)
    # Reserve the box the painter actually covers (measured, tilt included), so layout, the
    # safe-band clamp and G-LBL-INK-MATCH all talk about the same rectangle.
    tw, th = self.text.ink_size(kind, text, None, px=style_px, tilt_deg=float(tilt or 0.0))
    ctx["pending"].append({"id": rid or f"{kind}:{text}", "text": text, "ax": float(x), "ay": float(y),
                           "pref_dx": float(dx), "pref_dy": float(dy), "kind": kind,
                           "font": font or self.f_lbl, "follow": follow, "extra": None,
                           "tilt": float(tilt), "style_px": style_px,
                           "block_w": tw, "block_h": th})


def _queue_number(self, ctx, text, x, y, sub=None, dx=0.0, dy=0.0, follow=False, rid=None,
                  ax=None, ay=None, white=False, num_kind="count", font=None, tilt=0.0, style_px=None,
                  block_h=None, block_w=None, fill=None, plate=False):
    lock = None
    if fill is not None and len(fill) >= 3:
        lock = (int(fill[0]), int(fill[1]), int(fill[2]))
    ctx["pending"].append({"id": rid or f"number:{text}", "text": text,
                           "ax": float(ax if ax is not None else x), "ay": float(ay if ay is not None else y),
                           "pref_dx": float(x - (ax if ax is not None else x)),
                           "pref_dy": float(y - (ay if ay is not None else y)),
                           "kind": "number", "font": font or (self.f_unit if white else self.f_num),
                           "follow": follow, "tilt": float(tilt), "style_px": style_px,
                           "block_h": block_h, "block_w": block_w,
                           "extra": {"secondary": sub, "num_kind": num_kind, "plate": bool(plate),
                                     "fill_p": None, "fill_s": None, "fill_lock": lock}})



# GeoGlobeTales first-appearance type tags: the generic name a type shows ONCE, on the
# picture (ggt_flag_callout_visual.json red_sea_v5_policy: "CONTAINER SHIP on first Asia-route
# appearance ... a repeat so no tag; MISSILE and DRONE once each on the attack beat").
_TYPE_TAG = {"container_ship": "CONTAINER SHIP", "tanker": "TANKER", "car_carrier": "CAR CARRIER",
             "cruise_missile": "MISSILE", "fpv_drone": "DRONE", "fighter": "FIGHTER",
             "helicopter": "HELICOPTER", "warship": "WARSHIP"}


def accent_rgba(tokens: dict, alpha: int = 235) -> tuple[int, int, int, int]:
    """Accent ink of the type system, single-sourced from learned_grammar.json.

    The reference type system has one accent colour (rules.yaml typography.accent_hex, carried
    by the grammar table); the renderer used to keep three copies of its RGB bytes.
    """
    hexv = str(tokens.get("accent_hex") or "#FFC93C").lstrip("#")
    r, g, b = (int(hexv[i:i + 2], 16) for i in (0, 2, 4))
    return (r, g, b, alpha)


def op_dot(self, ctx, op):
    p = _point(self.spec, op["at"])
    x, y = ctx["scr"](p)
    color = {"accent": accent_rgba(self.tokens), "red": (228, 68, 52, 235)}.get(op.get("color"), accent_rgba(self.tokens))
    r = 11
    ctx["d"].ellipse((x - r, y - r, x + r, y + r), fill=color, outline=(12, 16, 20, 255), width=3)
    ctx["box_around"](x, y, r + 5, r + 5)
    lb = op.get("label")
    if lb:
        kind = self.text.label_kind(lb["text"], lb.get("type"))
        _queue_label(self, ctx, self.text.case(kind, lb["text"]), x, y, dx=lb.get("dx", 0), dy=lb.get("dy", 60),
                     rid=f"geo:{lb['text']}", kind=kind, font=self.text.font(kind),
                     tilt=self.text.tilt(kind), style_px=(self.text.style(kind).get("px") or {}).get("p50"))
    return ctx


def op_ring(self, ctx, op):
    p = _point(self.spec, op["at"])
    x, y = ctx["scr"](p)
    t = ctx["t"]
    until = op.get("until")
    if until is not None and ctx["t_local"] >= float(until):
        return ctx
    r = 10 + 4 * math.sin(t * 9) if op.get("pulse", True) else 14
    ctx["d"].ellipse((x - r, y - r, x + r, y + r), fill=accent_rgba(self.tokens), outline=(12, 16, 20, 255), width=3)
    ctx["box_around"](x, y, r + 4, r + 4)
    lb = op.get("label")
    if lb and (lb.get("until") is None or ctx["t_local"] < float(lb["until"])):
        kind = self.text.label_kind(lb["text"], lb.get("type"))
        _queue_label(self, ctx, self.text.case(kind, lb["text"]), x, y, dx=lb.get("dx", 0), dy=lb.get("dy", 64),
                     rid=f"geo:{lb['text']}", kind=kind, font=self.text.font(kind),
                     tilt=self.text.tilt(kind), style_px=(self.text.style(kind).get("px") or {}).get("p50"))
    return ctx


def op_chokepoint_ring(self, ctx, op):
    """GeoGlobeTales chokepoint range rings (visual.region.chokepoint_ring).

    Two dashed gold rings at the grammar's own radii (250 / 500 km), pulsing at its own period:
    the reference way of saying "this gap is the thing" without a call-out. The radii are
    kilometres, so they are projected with this frame's scale and stay on the strait while the
    camera pushes in (a screen-fixed ring would detach from the water it marks).
    """
    a = _level_alpha(ctx, op)
    if a <= 0:
        return ctx
    p = _point(self.spec, op["at"])
    x, y = ctx["scr"](p)
    if not MOD.on_screen(x, y, margin=-40):
        return ctx
    cfg = dict(self.tokens["ggt"]["chokepoint_ring"])
    if op.get("radii_km"):
        cfg["radii_km"] = list(op["radii_km"])
    if op.get("pulse") is False:
        cfg["pulse"] = {}
    # km -> px from this frame's own projection (never a fixed px radius)
    p1 = [float(p[0]) + 1.0, float(p[1])]
    x1, _y1 = ctx["scr"](p1)
    px_per_deg = abs(x1 - x)
    px_per_km = px_per_deg / max(1e-6, 111.32 * max(0.15, math.cos(math.radians(float(p[1])))))
    rec = GL.range_rings(ctx["ov"], ctx["glow_ov"], x, y, px_per_km, cfg, alpha=a, t=ctx["t"])
    if rec.get("drawn"):
        biggest = max(r["r_px"] for r in rec["rings"])
        ctx["box_around"](x, y, min(biggest, W * 0.5), min(biggest, H * 0.5))
        self.ring_records.append({"t": round(float(ctx["t"]), 3), "beat": ctx["bid"],
                                  "px_per_km": round(px_per_km, 2), **rec})
    return ctx


def _cmp_chip(cp: dict) -> str:
    """The change chip's text, derived from the pair ('' when the change is too small to mark).

    Nothing is hardcoded: the rate is ``(new - base) / base`` of the two figures the narration
    itself gave, rounded to a whole percent, and it is only shown when the pair actually moved.
    """
    try:
        b, n = float(cp.get("base") or 0.0), float(cp.get("new") or 0.0)
    except (TypeError, ValueError):
        return ""
    if b <= 0 or abs(n - b) / b < 0.01:
        return ""
    pct = (n - b) / b * 100.0
    return f"{pct:+.0f}%".replace("+", "+").replace("-", "−")


def _cmp_chip_width(chip: str) -> float:
    """The chip's text width at the label size, measured the same way everywhere.

    A single measurer: the panel, the chip's own plate and the chip's anchor all read this, so a
    font measurement that comes back short can never let the panel clip the chip again.
    """
    if not chip:
        return 0.0
    return max(64.0, 23.0 * len(chip))


def _cmp_sub_reserve(self) -> float:
    """Room the pair's basis label needs above the figures' cap (px), measured on the font.

    The reserve and the label's own y come from the same glyph metrics, so the panel's top
    edge can never end up cutting through the year it was made taller for.
    """
    bb = self.f_lbl.getbbox("2024")
    ink_h = float(bb[3] - bb[1])
    return float(CMP_SUB_AIR) + ink_h + float(CMP_SUB_PAD)


def _cmp_annotations(self, ov, base_bx, new_bx, cp: dict, alpha: float, chip: str, sub_h: float,
                     panel: tuple[float, float, float, float] | None = None) -> None:
    """The pair's small type: a grey basis label over each figure, one arrow between, one chip.

    Drawn on the device layer, under the figures themselves, in the order the eye needs it:
    basis -> value -> direction -> change. The basis labels are the years the narration gave
    (``base_sub`` / ``new_sub`` of the comparison op); when a sentence gives none, nothing is
    invented and the row simply has no labels.

    Nothing here is placed by a guessed offset: a glyph's ink box decides where it lands. A
    fixed y for the arrow (previous: ``y_mid - 28``) put Anton's baseline-touching "→" on the
    figures' baseline, where it read as "_," under the comma (seen at 72.8 s, 02/04).
    """
    if alpha <= 0.01:
        return
    d = ImageDraw.Draw(ov)
    grey = (168, 176, 188, int(round(210 * alpha)))
    dim = (226, 232, 240, int(round(232 * alpha)))
    f_sub = self.f_lbl
    sbb = f_sub.getbbox("2024")          # digit ink; its bottom is the label's baseline
    for box, txt in ((base_bx, cp.get("base_sub")), (new_bx, cp.get("new_sub"))):
        if not txt:
            continue
        t = str(txt)
        try:
            tw = d.textlength(t, font=f_sub)
        except Exception:  # noqa: BLE001
            tw = len(t) * 18
        # Baseline CMP_SUB_AIR above the figure's cap, centred over the figure: the label is a
        # caption on the value under it, not a line of its own.
        d.text(((box[0] + box[2]) / 2 - tw / 2, float(box[1]) - CMP_SUB_AIR - float(sbb[3])),
               t, font=f_sub, fill=grey)
    # the arrow sits in the gap between the two figures, centred on their cap-height middle
    gap0, gap1 = float(base_bx[2]), float(new_bx[0])
    mid = (gap0 + gap1) / 2.0
    gap = gap1 - gap0
    if gap > 6:
        kind = str(cp.get("kind") or "count")
        hero = float(cp.get("hero") or 0.0)
        font = self.text.font(kind, hero or None)
        abb = font.getbbox("→")
        aw = float(abb[2] - abb[0])
        # Never wider than the figures, and always CMP_ARROW_AIR clear of both of them: the
        # arrow is the row's smallest mark and must not touch the numbers on either side.
        fit = 1.0
        if aw > 0 and gap - 2 * CMP_ARROW_AIR < aw:
            fit = max(0.35, (gap - 2 * CMP_ARROW_AIR) / aw)
        a_font = self.text.font(kind, hero * fit) if fit < 0.999 and hero else font
        ab = a_font.getbbox("→")
        cy = (min(base_bx[1], new_bx[1]) + max(base_bx[3], new_bx[3])) / 2.0
        d.text((mid - (ab[0] + ab[2]) / 2.0, cy - (ab[1] + ab[3]) / 2.0), "→",
               font=a_font, fill=dim)
    # The chip is optional in the agreed design and it is the one element whose text the label
    # layer does not paint, so it cannot be measured against the painted row; until it can be
    # laid out from the same paint boxes as the figures, the row ships without it rather than
    # with a chip clipped by the panel edge (seen at 72.8-73.2 s, 2026-12-03).


def _on_lead(self, ctx, x: float, y: float) -> bool:
    """True when (x, y) sits on a lead device drawn this frame (card, magnifier, compare panel)."""
    for d in self.device_records:
        if abs(float(d.get("t", -99)) - float(ctx["t"])) >= 0.5:
            continue
        b = d.get("box") or []
        if len(b) == 4 and b[0] <= x <= b[2] and b[1] <= y <= b[3]:
            return True
    return False


def op_pin(self, ctx, op):
    """Route-point pin: the GGT red teardrop (53x72 px), tip on the place.

    The reference marks a point on a route with this, not with a 3D photo tack or a glowing
    ball (ggt_flag_callout_visual.json pins.style). Height comes from the call-out grammar.

    ``until`` (seconds inside the beat) retires the pin like any other mark: a waypoint the
    camera pans down to the caption band would otherwise sit on the subtitle line.
    """
    if op.get("until") is not None and ctx["t_local"] >= float(op["until"]):
        return ctx
    a = _level_alpha(ctx, op)
    if a <= 0:
        return ctx
    if _on_lead(self, ctx, *ctx["scr"](_point(self.spec, op["at"]))):
        return ctx
    x, y = ctx["scr"](_point(self.spec, op["at"]))
    if not MOD.on_screen(x, y, margin=30):
        return ctx
    size = (self.tokens["ggt"].get("pins") or {}).get("size_px_1080x1920") or [53, 72]
    h = float(op.get("h") or size[1])
    rec = GL.red_pin(ctx["asset_ov"], ctx["glow_ov"], x, y, h=h, alpha=a)
    if rec.get("drawn"):
        ctx["box_around"](x, y - h * 0.5, rec["w_px"] * 0.6, h * 0.62)
        self.pin_records.append({"t": round(float(ctx["t"]), 3), "beat": ctx["bid"],
                                 "x": round(x, 1), "y": round(y, 1), **rec})
    lb = op.get("label")
    if lb and (lb.get("until") is None or ctx["t_local"] < float(lb["until"])):
        kind = self.text.label_kind(lb["text"], lb.get("type"))
        dy_lb = float(lb.get("dy", -h - 26))
        # A beat that ends in a comparison pair puts a panel in the space under the same point
        # the pin names, so a name seated below the tip is covered for a frame or two as the
        # panel arrives: the run breaks, the label comes back after the flicker gap, and the
        # gate reads a 0.2-0.4 s flicker (G-LBL-FLICKER, geo:SUEZ CANAL t=72.0, 2026-12-04).
        # The name retires where the panel starts: one clean run in the seat the spec chose,
        # and the two never contest the same pixels.
        cmp_t0 = None
        for _o in (self.narr_ops.get(str(ctx["bid"])) or ()):
            if str(_o.get("op")) == "compare":
                cmp_t0 = float(_o.get("t0") or 0.0)
                break
        if cmp_t0 is not None and float(ctx["t"]) >= cmp_t0 - 0.05:
            return ctx
        _queue_label(self, ctx, self.text.case(kind, lb["text"]), x, y,
                     dx=lb.get("dx", 0), dy=dy_lb, rid=f"geo:{lb['text']}",
                     kind=kind, font=self.text.font(kind), tilt=self.text.tilt(kind),
                     style_px=(self.text.style(kind).get("px") or {}).get("p50"))
    return ctx


def op_label(self, ctx, op):
    if op.get("after_frac") is not None and ctx["t_local"] < float(op["after_frac"]) * ctx["dur"]:
        return ctx
    p = _point(self.spec, op["at"])
    x, y = ctx["scr"](p)
    if not MOD.on_screen(x, y, margin=60):
        return ctx
    kind = self.text.label_kind(op["text"], op.get("type"))
    _queue_label(self, ctx, self.text.case(kind, op["text"]), x + op.get("dx", 0), y + op.get("dy", 0),
                 rid=f"geo:{op['text']}", kind=kind, font=self.text.font(kind),
                 tilt=self.text.tilt(kind), style_px=(self.text.style(kind).get("px") or {}).get("p50"))
    return ctx


def op_number(self, ctx, op):
    """One numeric element with a kind, a learned style and a learned dwell window."""
    if op.get("at_frac") is not None and ctx["t_local"] < float(op["at_frac"]) * ctx["dur"] + 1e-6:
        return ctx
    rid = f"number:{ctx['bid']}:{op['text']}"
    kind = self.text.number_kind(op["text"], op.get("sub"), op.get("type"))
    # An ident tag rides its hull (follow) and needs the long end of the learned dwell; a
    # free-standing value keeps the median so it cannot crowd the next beat.
    dwell = float(op.get("dwell") or self.text.dwell(kind, 1.75, pct=90 if op.get("follow") else 50))
    t0 = self._num_t0.setdefault(rid, float(ctx["t_local"]))
    if float(ctx["t_local"]) > t0 + dwell + 1e-6:
        return ctx
    if op.get("at_mid_of"):
        a, b = [list(p) for p in (self.spec.get("geo", {}).get(op["at_mid_of"]) or [])]
        p = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]
    else:
        p = _point(self.spec, op["at"])
    x, y = ctx["scr"](p)
    follow = bool(op.get("follow"))
    if not any(n.get("id") == rid for n in self.number_needs):
        self.number_needs.append({"id": rid, "kind": kind, "text": op["text"], "beat": ctx["bid"],
                                  "reason": op.get("need_reason") or self.text.need_reason(
                                      kind, op["text"], op.get("sub"), ctx["beat"].get("narration") or "")})
    st = self.text.style(kind)
    f_num = self.text.font(kind)
    ink_w, ink_h = self.text.ink_size(kind, op["text"], op.get("sub"),
                                      tilt_deg=self.text.tilt(kind))
    _queue_number(self, ctx, op["text"], x + op.get("dx", 0), y + op.get("dy", 0), sub=op.get("sub"),
                  block_h=ink_h, block_w=ink_w,
                  follow=follow, rid=rid, ax=x, ay=y, white=bool(op.get("white")), num_kind=kind,
                  font=self.text.font(kind), tilt=self.text.tilt(kind),
                  style_px=(st.get("px") or {}).get("p50"))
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
    ctx["lines"].append({"pts": [a, e], "w": 4.0, "duty": 1.0})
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
    red = False
    if op.get("red_after") is not None:
        red = ctx["t_local"] >= float(op["red_after"]) * ctx["dur"]
    fade = 1.0
    if red:
        fade = 1.0 - 0.55 * EASE(min(1.0, (ctx["t_local"] - float(op["red_after"]) * ctx["dur"]) / 0.8))
    col = (RED[:3] + (int(240 * fade),)) if red else accent_rgba(self.tokens, 238)
    pl = self.extras.path_line()
    dashed_here = rt["style"] == "dashed" or bool(op.get("dashed"))
    want_arrow = bool(op.get("arrow") and len(pts) >= 2 and frac >= 1.0)
    # Documentary broadcast tone (ggt_docu_tone): a 1.5-2.5 px sharp line with a small open
    # arrowhead instead of the 6-8 px gold stroke + dark outline. `tone: docu` also switches
    # the hull to its tactical plot silhouette (see _draw_ship).
    thin = bool(op.get("thin")) or str(op.get("tone") or "") == "docu"
    if thin:
        col = (tuple(op.get("color_rgb") or DTL.HAIRLINE) + (int(238 * fade),))
        self._queue_route_stroke(ctx, pts, outline=0, width=0,
                                 outline_col=(0, 0, 0, 0), col=col, fade=fade,
                                 dashed=dashed_here, dash=pl["dash"], arrow=want_arrow,
                                 arrow_outline=None, arrow_size=float(op.get("head_px", DTL.TONE["arrow_px"])),
                                 thin=True, thin_px=float(op.get("width_px", DTL.TONE["route_px"][1])))
    else:
        self._queue_route_stroke(ctx, pts, outline=pl["outline"], width=pl["width"],
                                 outline_col=(10, 14, 18, 175 if dashed_here else int(215 * fade)),
                                 col=col, fade=fade, dashed=dashed_here, dash=pl["dash"],
                                 arrow=want_arrow, arrow_outline=(10, 14, 18, 225), arrow_size=14.0)
    self.route_log.append({"bi": ctx["bi"], "name": name, "red": bool(red),
                           "drawn": round(float(frac), 3), "thin": bool(thin)})
    ship = op.get("ship")
    if ship:
        ctx = _draw_ship(self, ctx, ship, rt, n, route_name=name,
                         tone=str(op.get("tone") or ""))
    return ctx


def _draw_ship(self, ctx, asset_id: str, rt: dict, n: int, route_name: str = "",
               tone: str = ""):
    src = next((a for a in self.spec["assets"] if a["id"] == asset_id), None)
    if not src:
        return ctx
    dense = rt["dense"]
    hull_px = float(self._hull_px.get(asset_id) or src.get("design_px") or 96.0)
    lane_lo, lane_hi = self._lane_bounds(ctx, dense, n, self.vessel.class_for(src.get("sprite", "")),
                                         hull_px=hull_px)
    if asset_id not in self.stage.traveler.s:
        # Seed the traveller at the object's own position on this route (Bab for the Red Sea
        # hull, the Cape for the detour hull). Starting at index 0 put the hull at the far end
        # of a 6,000 km route, i.e. off screen for the whole ident hold.
        lonlat = src.get("lonlat") or [dense[0][0], dense[0][1]]
        idx = min(range(len(dense)), key=lambda i: (dense[i][0] - lonlat[0]) ** 2 + (dense[i][1] - lonlat[1]) ** 2)
        self.stage.traveler.s[asset_id] = float(idx)
    s_now = float(self.stage.traveler.s[asset_id])
    anchor = (self.mover_anchors.get(str(ctx["bid"])) or {}).get(asset_id)
    if anchor is not None and not self._prev_seen.get(asset_id, False):
        idx_a = min(range(len(dense)), key=lambda i: (dense[i][0] - float(anchor[0])) ** 2
                    + (dense[i][1] - float(anchor[1])) ** 2)
        if abs(s_now - float(idx_a)) > 1e-6:
            # Request §7.2-1(i): the beat's framing was computed with this hull's position in
            # it (mover_plan -> camera_planner). A hull that is not painted in the previous
            # frame can be re-seated onto that anchor without the viewer seeing a jump - the
            # same licence a camera cut gives (G-SHIP-MONO), applied to the frames where the
            # hull was hidden. From here the lane brakes it at the frame edge, so it stays in
            # shot instead of being dragged back (the old clamp) or lost (P0's hide-only rule).
            #
            # Allowed conditions, all three together (basis: pr25_p0_implementation_2026-11-30
            # §1.1) - (a) only a hull that was NOT visible in the previous frame (the viewer
            # cannot see this jump), (b) only onto the anchor the beat's own framing was built
            # around, and (c) never outside the lane: the index may only move forward in view.
            self.stage.traveler.s[asset_id] = float(idx_a)
            s_now = float(idx_a)
    if lane_lo >= 0 and self.plan.in_cut(ctx["t"]) and not (lane_lo - 1e-6 <= s_now <= lane_hi + 1e-6):
        # G-SHIP-MONO: the index may be re-seated on the visible lane only at a camera cut,
        # where the viewer sees a hard jump anyway. Outside a cut the hull keeps its progress
        # and simply leaves the shot; the old clamp pulled it backwards (2,280 km in b04).
        # G-SHIP-MONO is a physical invariant (backward distance allowed = 0), not a learned
        # threshold; the cut is the only licence to jump (request §7.2-1(b)(ii), §7.3).
        self.stage.traveler.s[asset_id] = min(max(s_now, lane_lo), lane_hi)
    # Forward limit: brake into the lane's far end while the hull is still approaching it.
    # Once it is past that end (the camera zoomed in and the lane shrank behind it) the hull
    # holds its progress instead of being dragged back, and resumes when the lane reaches it
    # again. ``s_max`` is never below the current index, which is what G-SHIP-MONO checks.
    cap_s = lane_hi if lane_lo >= 0 else float(max(0, int(n) - 1))
    s_max = max(s_now, cap_s)
    fr = self.stage.traveler.step(asset_id, dense, ctx["scr"], ctx["t"], s_max,
                                  tan_px=float(self._hull_px.get(asset_id, 96.0)))
    t = ctx["t"]
    ctx["drawn"][asset_id] = (fr.xy[0], fr.xy[1])

    def _px_per_idx(s_at: float) -> float:
        i0 = int(min(len(dense) - 2, max(0, int(s_at))))
        i1 = min(len(dense) - 1, i0 + 1)
        if i1 <= i0:
            return 0.0
        q0, q1 = ctx["scr"](dense[i0]), ctx["scr"](dense[i1])
        return float(math.hypot(q1[0] - q0[0], q1[1] - q0[1]))

    def _arc_since_last(s_at: float) -> float:
        """Screen arc travelled since this hull's previous sample, camera held still.

        Both geo points are projected with *this* frame's camera, so the number is the sailing
        distance only: a pan or zoom cannot look like a jump (G-SHIP-MONO).
        """
        cur = MOD.interp_idx(dense, s_at)
        prev = self._prev_route_pt.get(asset_id)
        self._prev_route_pt[asset_id] = cur
        if prev is None:
            return 0.0
        q0, q1 = ctx["scr"](prev), ctx["scr"](cur)
        return float(math.hypot(q1[0] - q0[0], q1[1] - q0[1]))

    if not (-hull_px <= fr.xy[0] <= W + hull_px and -hull_px <= fr.xy[1] <= H + hull_px):
        # Framed out and not a cut: the hull is not in this shot. Nothing is painted, the
        # index is kept, and the trace still records the frame with visible=False.
        self._prev_seen[asset_id] = bool(fr.visible)
        self.stage.motion_traces.append(fr.motion_trace(t, asset_id, px_per_idx=_arc_since_last(fr.s)))
        return ctx
    atype = self.asset.type_for(src.get("sprite", ""), src.get("keys"))
    design = float(src.get("design_px", 100.0))
    span = self._span(t)
    size = self.asset.visible_len(atype, self._hero_capped(self.ident_zoom.size_px(t, design, asset_id), span, design),
                                 span_deg=span, frame_w=K.W)
    # First appearance of a TYPE gets the GGT short name tag + brief scale pop; a repeat of the
    # same type is silent (ggt_flag_callout_visual.json fast_object_identification). A proper
    # name (GALAXY LEADER) keeps riding its own hull as before.
    type_label = str(src.get("type_label") or _TYPE_TAG.get(atype, ""))
    want_callout = bool(self.stage.has(ctx["bid"], "ident_tag"))
    # A type tag belongs to the beat that INTRODUCES the type (first appearance, GGT rule).
    # Without this a later beat whose hull happens to be on screen could open a second window.
    first_beat = self.asset_first_beat.get(asset_id)
    if type_label and first_beat and first_beat != ctx["bid"] and not src.get("proper_name"):
        type_label = ""
    tag_key = asset_id if src.get("proper_name") else f"type:{' '.join(type_label.lower().split())}"
    if want_callout and (src.get("proper_name") or type_label):
        text = str(src.get("proper_name") or type_label)
        req = self.stage.callouts.request("ship", fr.xy[0], fr.xy[1], text,
                                          fr.t_on or t, t, follow_id=asset_id,
                                          proper_name=src.get("proper_name"),
                                          asset_half_h=size * 0.5,
                                          label_half_h=LL.text_size(text, self.f_lbl)[1] * 0.5 + 6,
                                          text_is_type=not src.get("proper_name"))
        if req:
            kind = self.text.label_kind(req["text"], "event_title" if req.get("kind") == "proper_name" else None)
            _queue_label(self, ctx, self.text.case(kind, req["text"]), req["ax"], req["ay"], dx=req["pref_dx"],
                         dy=req["pref_dy"], rid=req["id"], kind=kind, follow=True,
                         font=self.text.font(kind), tilt=self.text.tilt(kind),
                         style_px=(self.text.style(kind).get("px") or {}).get("p50"))
            if req.get("type_tag") and not any(t.get("text") == req["text"] for t in self.tag_records):
                self.tag_records.append({"t": round(float(t), 3), "beat": ctx["bid"],
                                         "asset": asset_id, "text": req["text"],
                                         "label_id": req.get("id"),
                                         "requested_t": round(float(fr.t_on or t), 3),
                                         "hold_s": float((self.tokens["ggt"]["ident_tag"] or {}).get("hold_s") or 1.3),
                                         "first_appearance": True})
    pop = self.stage.callouts.pop_mul(tag_key, t)
    if pop != 1.0:
        size = size * pop
    ll = MOD.interp_idx(dense, fr.s)
    sprite_key = self.asset.single_sprite(atype, src.get("sprite", ""))
    glon, glat = float(ll[0]), float(ll[1])
    if self.water_grid is not None:
        # Hull centre is on water by construction (G-ASSET-TERRAIN is 0, not ~0): a route vertex
        # that rounds onto the shore pushes the centre out to the nearest allowed water cell.
        glon, glat, _moved = self.water_grid.snap_point(glon, glat,
                                                       self.vessel.class_for(src.get("sprite", "")))
    vrec = self.vessel.solve(asset_id, src.get("sprite", ""), glon, glat, t, size,
                             angle_deg=math.degrees(fr.angle), min_px=self.asset.screen_floor(atype))
    self._hull_px[asset_id] = float(vrec["px"])
    nose = self.asset.nose(atype)
    axis = self._sprite_axis(sprite_key)
    # A device on screen is a foreground object: a hull drawn on top of a photo card is a ship
    # sailing over a photograph, and it costs G-ASSET-CONTRAST as well (panama 2026-12-03).
    # The test runs *before* the record: G-ASSET-CONTRAST re-reads the record's frame to measure
    # the hull's own pixels, so a record left behind by a hull that was not drawn made the gate
    # measure the photo card behind it as a hull that does not separate (panama canal_ship
    # t=36.6 mode=water_marker dL 4.9: the card's own pixels). A hull that is not drawn has no
    # record.
    _dv = [tuple(int(v) for v in d["box"]) for d in self.device_records
           if abs(float(d.get("t", -99)) - float(t)) < 0.5]
    if _dv and any(bx0 <= fr.xy[0] <= bx2 and by0 <= fr.xy[1] <= by2 for bx0, by0, bx2, by2 in _dv):
        self._prev_seen[asset_id] = bool(fr.visible)
        return ctx
    self._record_drawn_heading(
        asset_id, atype, t, fr.xy[0], fr.xy[1], math.degrees(fr.angle), nose,
        AP.pil_rotate_paste_ship(math.degrees(fr.angle), nose),
        vrec["px"], mode=vrec["mode"], sprite=sprite_key, span_deg=span,
        axis_px=axis, style_measured=self._sprite_style(sprite_key))
    hero_elsewhere = self._beat_hero_elsewhere(ctx["beat"], asset_id)
    # Flow: a moving hull carries the reference's gold heading arrow astern of it, so the
    # eye is led along the route instead of having to find a static speck on the line.
    # It is queued, not drawn: frame() drops it when it would cross a place name or the
    # beat's own title, and records only the arrows that reach the frame.
    if vrec["mode"] in ("geo", "readable") and not hero_elsewhere:
        self._heading_arrow(ctx, fr.xy[0], fr.xy[1], fr.angle, vrec["px"], asset_id,
                            speed_px_s=fr.cap, route_name=route_name, s_idx=fr.s)
    if tone == "docu":
        # Broadcast tone: the hull is a plot symbol - steel plan silhouette, 1.2 px hairline,
        # no wake, no photo sprite, no ground shadow. Same recorded position and heading, so
        # the asset QC reads the same geometry.
        kind = str(src.get("sprite") or "container")
        kind = kind if kind in ("container", "tanker", "carrier", "warship") else "container"
        wpx = int(max(64.0, float(size) * 1.05))
        rec = DTL.tactical_marker(ctx["asset_ov"], ctx["glow_ov"], fr.xy[0], fr.xy[1], kind,
                                  w=wpx, angle_deg=math.degrees(fr.angle), alpha=1.0,
                                  ring=bool(ctx.get("docu_tone_ring", False)))
        if rec.get("box_px"):
            b = rec["box_px"]
            ctx["asset_boxes"].append((int(b[0]), int(b[1]), int(b[2]), int(b[3])))
        self._prev_seen[asset_id] = bool(fr.visible)
        self.stage.motion_traces.append(fr.motion_trace(t, asset_id, px_per_idx=_arc_since_last(fr.s)))
        return ctx
    # A device on screen is a foreground object: a hull drawn on top of a photo card is a ship
    # sailing over a photograph, and it costs G-ASSET-CONTRAST as well (panama 2026-12-03).
    if vrec["mode"] == "water_marker":
        # Canal symbol: the learned px band, a contact shadow (paste_hull) and a
        # short translucent wake. Not a flat ellipse on the sprite.
        # The canal symbol sits on water by construction, and it used to be the one hull path
        # that never received the background luma: on the Panama cut a dark hull on the
        # `#2B5261` canal measured dL 4.9 (G-ASSET-CONTRAST needs 30.8). Same separation lift
        # as every other hull, driven by the plate ring the gate measures.
        K.paste_ship_with_wake(ctx["asset_ov"], fr.xy[0], fr.xy[1], fr.angle, vrec["px"],
                               self.stage.sprites[src.get("sprite", "container")], None, with_wake=False,
                               sid=asset_id, inst_speed_px_s=fr.cap, tracker=self.stage.wake_tracker,
                               t_s=t, samples=self.stage.wake_samples, separate=self.asset.separate(),
                               bg_luma=self._water_luma(ctx, fr.xy[0], fr.xy[1], vrec["px"]))
        half = float(vrec["px"]) * 0.5
        ctx["box_around"](fr.xy[0], fr.xy[1], half, half * 0.42)
    else:
        # The Kelvin wake is a hero-scale device: at ident zoom it grows into a pale disc
        # that reads as a second landmass, so it stays off outside a realistic hull size.
        wake_on = (MOD.wake_enabled(self.tokens, vrec["px"]) and vrec["mode"] == "geo"
                   and vrec["px"] <= 240.0)
        boxes = K.paste_ship_with_wake(
            ctx["asset_ov"], fr.xy[0], fr.xy[1], fr.angle - math.radians(nose), vrec["px"],
            self.stage.sprites[src.get("sprite", "container")],
            self.stage.sprites["wake"], with_wake=wake_on, sid=asset_id, inst_speed_px_s=fr.cap,
            tracker=self.stage.wake_tracker, t_s=t, samples=self.stage.wake_samples,
            separate=self.asset.separate(),
            bg_luma=self._water_luma(ctx, fr.xy[0], fr.xy[1], vrec["px"]))
        ctx["asset_boxes"].extend(boxes)
    self._prev_seen[asset_id] = bool(fr.visible)
    self.stage.motion_traces.append(fr.motion_trace(t, asset_id, px_per_idx=_arc_since_last(fr.s)))
    return ctx


def op_ship(self, ctx, op):
    src = next((a for a in self.spec["assets"] if a["id"] == op["asset"]), None)
    if not src:
        return ctx
    t = ctx["t"]
    p = _point(self.spec, op.get("at")) if op.get("at") else list(src["lonlat"])
    x, y = ctx["scr"](p)
    design = float(src.get("design_px", 100.0))
    # The ident zoom's size only applies while the hero shot actually covers this asset; before
    # its op opens size_px() already returns the peak size, so a hull drawn on the beat's first
    # frames ballooned to 328 px (carrier band tops out at 288 px, G-ASSET-SCALE).
    size = self.ident_zoom.size_px(t, design, op["asset"]) if self.ident_zoom.covers(op["asset"], t) else design
    ang = math.radians(op.get("angle", -90))
    if op.get("turn"):
        span, a0, a1 = op["turn"]
        u = min(1.0, ctx["t_local"] / float(span))
        ang = math.radians(float(a0) + (float(a1) - float(a0)) * u)
    atype = self.asset.type_for(src.get("sprite", ""), src.get("keys"))
    span = self._span(t)
    size = self.asset.visible_len(atype, self._hero_capped(size, span, design), span_deg=span, frame_w=K.W)
    nose = self.asset.nose(atype)
    vrec = self.vessel.solve(op["asset"], src.get("sprite", ""), float(p[0]), float(p[1]), t, size,
                             angle_deg=math.degrees(ang), min_px=self.asset.screen_floor(atype))
    sprite_key = self.asset.single_sprite(atype, src.get("sprite", ""))
    axis = self._sprite_axis(sprite_key)
    self._record_drawn_heading(
        op["asset"], atype, t, x, y, math.degrees(ang), nose,
        AP.pil_rotate_paste_ship(math.degrees(ang), nose),
        vrec["px"], mode=vrec["mode"], sprite=sprite_key, span_deg=span,
        axis_px=axis, style_measured=self._sprite_style(sprite_key))
    wake_on = (MOD.wake_enabled(self.tokens, vrec["px"]) and vrec["mode"] == "geo"
               and vrec["px"] <= 240.0)
    boxes = K.paste_ship_with_wake(
        ctx["asset_ov"], x, y, ang - math.radians(nose), vrec["px"], self.stage.sprites[src.get("sprite", "container")],
        self.stage.sprites["wake"], with_wake=wake_on, wake_alpha=float(op.get("wake_alpha", 0.45)),
        sid=op["asset"], inst_speed_px_s=0.0 if op.get("turn") else 60.0,
        tracker=self.stage.wake_tracker, t_s=t, samples=self.stage.wake_samples,
        separate=self.asset.separate())
    # A parked hull shows no heading arrow: only a spec asking for flow (or a turning unit's
    # approach) gets the gold vector.
    if op.get("arrow"):
        self._heading_arrow(ctx, x, y, ang, vrec["px"], op["asset"], speed_px_s=60.0,
                            route_name=str(src.get("route") or ""))
    ctx["asset_boxes"].extend(boxes)
    ctx["drawn"][op["asset"]] = (x, y)
    self.stage.motion_traces.append(MOD.parked_motion_trace(t, op["asset"], x, y))
    if self.stage.has(ctx["bid"], "ident_tag") and src.get("proper_name"):
        req = self.stage.callouts.request("tanker", x, y, src["proper_name"],
                                          float(self.timing["beat_starts"][ctx["bi"]]), t,
                                          follow_id=op["asset"], proper_name=src["proper_name"],
                                          asset_half_h=size * 0.5,
                                          label_half_h=LL.text_size(src["proper_name"], self.f_lbl)[1] * 0.5 + 6)
        if req:
            kind = self.text.label_kind(req["text"], "event_title")
            _queue_label(self, ctx, self.text.case(kind, req["text"]), req["ax"], req["ay"], dx=req["pref_dx"],
                         dy=req["pref_dy"], rid=req["id"], kind=kind, follow=True,
                         font=self.text.font(kind), tilt=self.text.tilt(kind),
                         style_px=(self.text.style(kind).get("px") or {}).get("p50"))
    return ctx


def op_strikes(self, ctx, op):
    """Attack display: single-unit attacker, short tracer burst, impact FX.

    The red origin-to-target pillar that used to be drawn here is gone. Which effect a
    type gets (tracer / short trail / flash-only) and its length, width, colour and
    timing come from ``learned_attack_effects.json``; an unresolved type is reported
    and uses its nearest verified row instead of a fabricated vector.
    """
    t = ctx["t"]
    t_local = ctx["t_local"]
    from_t = float(op.get("from", 1.0))
    step = float(op.get("step", 0.45))
    live = [i for i in range(len(self.strike_targets)) if t_local >= from_t + i * step - 0.28]
    live_sorted = sorted(live, key=lambda i: from_t + i * step, reverse=True)
    strike_ids = set([i for i in live_sorted if t_local >= from_t + i * step][:2])
    explosions = self.stage.explosions
    tu95 = self.stage.tu95
    iz = self.ident_zoom
    exploding = [j for j in range(len(self.strike_targets)) if t_local >= from_t + j * step + 0.35]
    rank = {j: r for r, j in enumerate(sorted(exploding, reverse=True))}
    assets = op.get("assets") or []
    marks = 0
    cap = int((self.attack.t.get("policy") or {}).get("max_visible_attack_marks") or 2)
    live_pairs = []
    for i in strike_ids:
        ta = from_t + i * step
        for k, aid in enumerate(assets):
            live_pairs.append((t_local - ta, i, k, aid))
    live_pairs.sort(key=lambda z: z[0])
    visible = {(i, k) for _age, i, k, _aid in live_pairs[:cap]}
    for i in strike_ids:
        ta = from_t + i * step
        age = t_local - ta
        target = self.strike_targets[i]
        ax_t, ay_t = ctx["scr"](target)
        p0 = ctx["scr"](self.strike_origins[i])
        for k, (aid, extra_delay) in enumerate(zip(assets, (0.0, 0.12))):
            src_asset = next((a for a in self.spec["assets"] if a["id"] == aid), None)
            if not src_asset or not SEL.has(ctx["mods"], "asset_tu95_motion"):
                continue
            if (i, k) not in visible:
                continue
            iz_keep = iz.covers(aid, t)
            if i != 0 and not iz_keep:
                if age < extra_delay:
                    continue
            atype = self.asset.type_for(src_asset.get("sprite", ""), src_asset.get("keys"))
            typ = self.attack.type_for(src_asset.get("sprite", ""), src_asset.get("keys"))
            sprite = self.asset.single_sprite(atype, src_asset.get("sprite", ""))
            t0m = ctx["bi"] and float(self.timing["beat_starts"][ctx["bi"]]) + ta - 0.40 + extra_delay
            t1m = float(self.timing["beat_starts"][ctx["bi"]]) + ta + float(self.tokens["motion"]["ident_hold_s"])
            end = (ax_t + (36 if aid == "drone" else 0), ay_t - (18 if aid == "drone" else 0))
            start = (p0[0] + (18 if aid == "drone" else 0), p0[1] - (22 if aid == "drone" else 0))
            pose = tu95.pose(t, t0m, t1m, start, end)
            alpha = min(1.0, max(0.15, (t - t0m) / 0.22))
            ctx["drawn"][aid] = (pose.xy[0], pose.xy[1])
            length = self.asset.visible_len(
                atype, self.asset.scale_px(atype, iz.size_px(t, float(src_asset.get("design_px", 96)), aid)),
                span_deg=self._span(t), frame_w=K.W)
            # GGT: MISSILE / DRONE are named once each on this beat, with a brief pop.
            tlabel = str(src_asset.get("type_label") or _TYPE_TAG.get(atype, ""))
            tag_key = f"type:{' '.join(tlabel.lower().split())}"
            if tlabel and self.stage.has(ctx["bid"], "ident_tag"):
                req = self.stage.callouts.request("type", pose.xy[0], pose.xy[1], tlabel, t0m, t,
                                                  follow_id=aid, asset_half_h=length * 0.5,
                                                  label_half_h=LL.text_size(tlabel, self.f_lbl)[1] * 0.5 + 6,
                                                  text_is_type=True)
                if req:
                    kind = self.text.label_kind(req["text"], "event_title")
                    _queue_label(self, ctx, self.text.case(kind, req["text"]), req["ax"], req["ay"],
                                 dx=req["pref_dx"], dy=req["pref_dy"], rid=req["id"], kind=kind,
                                 follow=True, font=self.text.font(kind), tilt=self.text.tilt(kind),
                                 style_px=(self.text.style(kind).get("px") or {}).get("p50"))
                    if req.get("type_tag") and not any(t.get("text") == req["text"] for t in self.tag_records):
                        self.tag_records.append({"t": round(float(t), 3), "beat": ctx["bid"],
                                                 "asset": aid, "text": req["text"],
                                                 "label_id": req.get("id"),
                                                 "requested_t": round(float(t0m), 3),
                                                 "hold_s": float((self.tokens["ggt"]["ident_tag"] or {}).get("hold_s") or 1.3),
                                                 "first_appearance": True})
            pop = self.stage.callouts.pop_mul(tag_key, t)
            if pop != 1.0:
                length = length * pop
            nose = self.asset.nose(atype)
            try:
                im = self.stage.bank.image(sprite.split(":", 1)[1] if ":" in sprite else sprite)
                box = tu95.composite(ctx["asset_ov"], im, pose, length, self.tokens, alpha=alpha, nose_deg=nose,
                                     separate=self.asset.separate())
                ctx["asset_boxes"].append(box)
            except Exception:
                self.stage.bank.paste(ctx["asset_ov"], sprite, pose.xy[0], pose.xy[1],
                                      canvas_px=int(length), alpha=alpha, lift_px=pose.lift_px)
                ctx["box_around"](pose.xy[0], pose.xy[1], 50, 40)
            self._record_drawn_heading(
                aid, atype, t, pose.xy[0], pose.xy[1], math.degrees(pose.angle), nose,
                AP.pil_rotate_tu95(math.degrees(pose.angle), nose, pose.bank_deg),
                length, mode="single", sprite=sprite, span_deg=self._span(t),
                axis_px=self._sprite_axis(sprite), style_measured=self._sprite_style(sprite))
            # short burst from the nose toward the target — never a map-crossing vector
            tb = self.attack.tracer_burst(ctx["ov"], pose.xy[0], pose.xy[1] - pose.lift_px, ax_t, ay_t,
                                          typ, max(0.0, age), seed=i * 16 + k, alpha=alpha)
            ctx["asset_boxes"].extend(tb)
            marks += 1 if tb else 0
            if age >= 0.30:
                fb = self.attack.impact(ctx["ov"], ax_t, ay_t, typ, age - 0.30)
                ctx["asset_boxes"].extend(fb)
                self.impact_records.append({"t": round(t, 3), "type": typ, "age": round(age, 3),
                                            "tracer_overlap": bool(tb) or any(
                                                abs(r.get("t", -9) - t) < 2.3 for r in self.impact_records),
                                            "flash_s": (self.attack.t["impact"] or {}).get("flash_s")})
    # Every live impact keeps burning for its own window, not just the two newest strikes:
    # a raid on a strait reads as several fires along the route (the reference's Midway
    # shot), and capping the *impacts* at the two newest strikes reduced that to one flash.
    # The concurrent cap is the learned table policy, not a per-beat constant.
    max_fx = int((self.attack.t.get("policy") or {}).get("max_concurrent_explosions") or 3)
    fx_live = [j for j in exploding if 0.35 <= t_local - (from_t + j * step) <= 3.0]
    fx_live.sort(key=lambda j: t_local - (from_t + j * step))  # freshest first
    for j in fx_live[:max_fx]:
        tj = from_t + j * step
        age_j = t_local - tj
        ax_j, ay_j = ctx["scr"](self.strike_targets[j])
        if SEL.has(ctx["mods"], "fx_explosion_no_shake"):
            size = "medium" if j in (0, len(self.strike_targets) - 1) else "small"
            # Explosion / smoke boxes are drawn *under* the typography layer, so they are not
            # label occluders: GGT keeps its numbers and names on top of the FX (the old code
            # reserved their bbox and pushed labels around a freball).
            explosions.draw(ctx["ov"], self.stage.bank, ax_j, ay_j, age_j - 0.35,
                            size=size, rank=rank.get(j, 99))
        else:
            fx_id = ("fx_explosion_medium_docu" if j in (0, len(self.strike_targets) - 1)
                     else "fx_explosion_small_docu")
            self.stage.bank.paste_fx(ctx["ov"], fx_id, ax_j, ay_j, t_s=age_j - 0.35,
                                     canvas_px=200 if j == 0 else 150, hold_last=True)
            ctx["box_around"](ax_j, ay_j, 70, 70)
    if strike_ids:
        self.attack_frames.append({"t": round(t, 3), "n": len(strike_ids)})
        self.attack_mark_frames.append({"t": round(t, 3), "n": int(marks)})
    return ctx


def op_unit(self, ctx, op):
    """Single-unit sprite, rotated to its heading (no fixed 3/4 pose pasted as-is)."""
    x, y = ctx["scr"](_point(self.spec, op["at"]))
    atype = self.asset.type_for(op["asset"], [])
    px = self.asset.visible_len(atype, self.asset.scale_px(atype, float(op.get("px", 220))),
                                span_deg=self._span(ctx["t"]), frame_w=K.W)
    ang = math.radians(float(op.get("angle", -90)))
    nose = self.asset.nose(atype)
    sprite = self.asset.single_sprite(atype, op["asset"])
    im = self.stage.bank.image(sprite.split(":", 1)[1] if ":" in sprite else sprite)
    from modules import FlightPose
    pose = FlightPose(xy=(x, y), angle=ang - math.radians(nose), bank_deg=0.0, scale=1.0,
                      lift_px=0.0, shadow_dx=0, shadow_dy=0, u=0.0, speed_frac=0.0, phase="ident")
    box = self.stage.tu95.composite(ctx["asset_ov"], im, pose, px, self.tokens, alpha=1.0, nose_deg=0.0,
                                    separate=self.asset.separate())
    ctx["asset_boxes"].append(box)
    # composite is called with pose.angle = ang - native and nose_deg=0, so the
    # applied PIL rotation is the paste-ship convention, not tu95's nose sign.
    self._record_drawn_heading(
        op["asset"], atype, ctx["t"], x, y, math.degrees(ang), nose,
        AP.pil_rotate_paste_ship(math.degrees(ang), nose),
        px, mode="unit", sprite=sprite, span_deg=self._span(ctx["t"]),
        axis_px=self._sprite_axis(sprite), style_measured=self._sprite_style(sprite))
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
    # The wash itself is read once in Stage (beat -> countries -> plate tint). Nothing is
    # appended per frame any more: op_wash used to grow beat["_wash_countries"] on every drawn
    # frame, and the tint/glow read it one frame before the first append.
    return ctx


def op_fill(self, ctx, op):
    """Country fill / rim / hatch. Painted in the plate stage (``_plate_image``), so this op
    only exists so a spec can declare the fill time: a fill under a label must be ink of the
    map, below routes and type, never a sticker pasted over them."""
    return ctx


def _level_alpha(ctx, op) -> float:
    """Appear/exit alpha shared by the point assets (at_frac..until_frac of the beat)."""
    dur = float(ctx["dur"])
    t_in = float(op.get("at_frac", 0.0)) * dur
    t_out = float(op.get("until_frac", 1.0)) * dur
    return GL.envelope(float(ctx["t_local"]), t_in, t_out,
                       float(op.get("fade_s", 0.24)), float(op.get("exit_fade_s", 0.2)))


def op_hook_text(self, ctx, op):
    """Hook typography (level-up 1): heavy top-centre block, accent word with a neon bloom,
    and a thick hand-drawn curved arrow from the block to its point on the map.

    The block is screen-anchored like the reference type; the arrow's tip is re-projected every
    frame, so the curve tracks the place while the camera settles.
    """
    a = _level_alpha(ctx, op)
    if a <= 0:
        return ctx
    lines = tuple(str(v) for v in (op.get("lines") or []))
    sprite = GL.hook_block(lines, str(op.get("accent") or ""),
                           int(op.get("size", 104)), int(op.get("small_size", 62)),
                           str(op.get("accent_hex") or "#FC2822"),
                           str(op.get("layout") or "block"),
                           float(op.get("tilt_deg", -6.0)), float(op.get("skew_deg", -7.0)))
    cx = float(op.get("x", 0.5)) * W
    cy = float(op.get("y", 0.235)) * H
    box = GL.draw_hook(ctx["ov"], sprite, cx, cy, a, scale=float(op.get("scale", 1.0)))
    if op.get("arrow_at"):
        t0 = float(op.get("arrow_frac", op.get("at_frac", 0.0))) + float(op.get("arrow_delay", 0.12))
        ta = _level_alpha(ctx, dict(op, at_frac=t0, until_frac=op.get("until_frac", 1.0)))
        if ta > 0:
            tx, ty = ctx["scr"](_point(self.spec, op["arrow_at"]))
            p0 = (cx + float(op.get("arrow_dx", -0.10)) * W, box[3] - 12.0)
            GL.curved_arrow(ctx["ov"], p0, (tx, ty), bulge=float(op.get("bulge", 0.26)),
                            width=float(op.get("arrow_width", 11.0)),
                            col=GL.hex_rgb(op.get("arrow_color") or "#FFFFFF", GL.WHITE),
                            alpha=ta, head=float(op.get("head", 30.0)),
                            t_draw=min(1.0, ta * 1.6))
    if box[2] > box[0]:
        ctx["box_around"]((box[0] + box[2]) / 2, (box[1] + box[3]) / 2,
                          (box[2] - box[0]) / 2, (box[3] - box[1]) / 2)
    return ctx


def _device_view(self, lon: float, lat: float, span: float):
    """The map at another camera, drawn in the episode's own inks (for a magnifier or an inset).

    Same plate stack, the same grade, the same measured border hairline as the main frame; only
    the camera differs, so a magnifier can never look like a screenshot pasted on the map. Cached
    per camera because a locator usually holds still while the main camera moves.
    """
    # Quantised on purpose: a device is 300-600 px wide, so a 0.02 deg / 1 % camera change is
    # invisible inside it, while keying every frame would render a full extra plate per frame
    # (red_sea's magnifier alone added ~90 full warps to a 6 s beat).
    key = (round(float(lon) * 50.0), round(float(lat) * 50.0), round(float(span) * 100.0))
    cache = getattr(self, "_device_cache", None)
    if cache is None:
        cache = self._device_cache = {}
    if key in cache:
        return cache[key]
    frame, _ = self.stack.render(float(lon), float(lat), float(span))
    if self.ocean_tile is not None:
        frame = K.blend_ocean_texture(frame, self.ocean_tile, float(lon), float(lat), float(span))
    frame = self.extras.grade(frame)
    frame = GL.satellite_look(frame, self.tokens.get("plate_look"),
                              amount=float((self.spec.get("render") or {}).get("look", 1.0)))
    frame = GL.ocean_tone_lock(frame, *self._ocean_hsv())
    frame = self.border_layer.render(frame, float(lon), float(lat), float(span))
    # A device is read at ~300-600 px, so it gets the same lift a small inset needs: a touch of
    # brightness and contrast, no colour shift (the map's own grade stays the reference's).
    frame = np.clip(frame.astype(np.float32) * 1.10 + 6.0, 0, 255)
    img = Image.fromarray(cv2.cvtColor(np.clip(frame, 0, 255).astype(np.uint8), cv2.COLOR_BGR2RGB))
    # A device view is read at a few hundred pixels; keep it at 720 high so the cache cannot
    # grow into a plate bank (48 x 1080 x 1920 RGBA is ~380 MB).
    if img.height > 720:
        img = img.resize((int(round(img.width * 720.0 / img.height)), 720), Image.LANCZOS)
    if len(cache) > 24:
        cache.clear()
    cache[key] = img
    return img


def op_photo_card(self, ctx, op):
    """A measured photo card (see nonmap.py): an archive still inside the map's own ink.

    The card is a foreground object, so it is drawn on the asset layer and reserved in the
    layout, which keeps labels off it (G-NUM-NOOVERLAP / G-LBL-OCC read the same boxes).
    """
    a = _level_alpha(ctx, op)
    if a <= 0:
        return ctx
    src = Path(str(op.get("src") or ""))
    if not src.is_absolute():
        src = Path(__file__).resolve().parent / src
    w_px = float(op.get("size", 0.66)) * W
    cx = float(op.get("x", 0.5)) * W
    cy = float(op.get("y", 0.42)) * H
    box = NM.photo_card(ctx["dev_ov"], src, (cx, cy), w_px, a,
                        label=op.get("label"), scale=NM.entry_scale(a))
    if box[2] > box[0]:
        ctx["box_around"]((box[0] + box[2]) / 2, (box[1] + box[3]) / 2,
                          (box[2] - box[0]) / 2, (box[3] - box[1]) / 2)
        self.device_records.append({"t": round(float(ctx["t"]), 3), "beat": ctx["bid"],
                                    "device": "photo_card", "src": src.name,
                                    "box": [int(v) for v in box]})
    return ctx


def op_ring_magnifier(self, ctx, op):
    """A circular magnifier on a place: the same map at ``zoom`` x the current span."""
    a = _level_alpha(ctx, op)
    if a <= 0:
        return ctx
    lon, lat, span, _ = self.plan.evaluate(float(ctx["t"]))
    pt = op.get("at_screen")
    if pt is not None:
        cx, cy = float(pt[0]) * W, float(pt[1]) * H
        glon, glat = lon, lat
    else:
        glon, glat = _point(self.spec, op.get("at") or [lon, lat])
        cx, cy = ctx["scr"]([glon, glat])
    z = float(op.get("zoom", 0.45))
    vspan = float(op["span_deg"]) if op.get("span_deg") else max(1.2, span * z)
    view = _device_view(self, glon, glat, vspan)
    # the ring is placed on the place it magnifies unless the spec gives a screen point, and a
    # `dx`/`dy` (frame fractions) moves it clear of type the beat also draws there
    cx += float(op.get("dx", 0.0)) * W
    cy += float(op.get("dy", 0.0)) * H
    box = NM.ring_magnifier(ctx["dev_ov"], view, (cx, cy), a, label=op.get("label"),
                            scale=float(op.get("scale", 0.62)) * NM.entry_scale(a))
    if box[2] > box[0]:
        ctx["box_around"]((box[0] + box[2]) / 2, (box[1] + box[3]) / 2,
                          (box[2] - box[0]) / 2, (box[3] - box[1]) / 2)
        self.device_records.append({"t": round(float(ctx["t"]), 3), "beat": ctx["bid"],
                                    "device": "ring_magnifier", "box": [int(v) for v in box]})
    return ctx


def op_inset(self, ctx, op):
    """A corner locator: the region at a wide span, with the current view marked on it."""
    a = _level_alpha(ctx, op)
    if a <= 0:
        return ctx
    lon, lat, span, _ = self.plan.evaluate(float(ctx["t"]))
    bbox = op.get("bbox")
    if bbox:
        wlon = (float(bbox[0]) + float(bbox[2])) / 2.0
        wlat = (float(bbox[1]) + float(bbox[3])) / 2.0
        wspan = max(4.0, float(bbox[2]) - float(bbox[0]))
    else:
        wlon, wlat, wspan = float(op.get("lon", lon)), float(op.get("lat", lat)), float(op.get("span", span * 4.0))
    view = _device_view(self, wlon, wlat, wspan)
    # the current camera, projected into the locator's own frame
    sc = view.width / max(1e-6, wspan)              # inset px per degree of longitude
    vw, vh = view.width, view.height
    x0 = vw / 2 + (lon - wlon) * sc
    y0 = vh / 2 + (CP.lat_to_merc_y(lat) - CP.lat_to_merc_y(wlat)) * 360.0 * sc
    half_w = (span / 2.0) * sc
    half_h = half_w * (H / W)
    box_rect = (max(0, x0 - half_w), max(0, y0 - half_h), min(vw - 1, x0 + half_w), min(vh - 1, y0 + half_h))
    box = NM.inset_card(ctx["dev_ov"], view, str(op.get("corner", "tr")), a,
                        w_px=float(op.get("size", 0.30)) * W,
                        scale=float(op.get("scale", 1.0)), box_rect=box_rect)
    if box[2] > box[0]:
        ctx["box_around"]((box[0] + box[2]) / 2, (box[1] + box[3]) / 2,
                          (box[2] - box[0]) / 2, (box[3] - box[1]) / 2)
        self.device_records.append({"t": round(float(ctx["t"]), 3), "beat": ctx["bid"],
                                    "device": "inset", "box": [int(v) for v in box]})
    return ctx


def op_curve_arrow(self, ctx, op):
    """Free hand-drawn curved arrow between two geo points (or screen fractions)."""
    a = _level_alpha(ctx, op)
    if a <= 0:
        return ctx
    if op.get("from"):
        p0 = ctx["scr"](_point(self.spec, op["from"]))
    else:
        p0 = (float(op.get("x0", 0.5)) * W, float(op.get("y0", 0.4)) * H)
    p1 = ctx["scr"](_point(self.spec, op["to"] or op["at"]))
    GL.curved_arrow(ctx["ov"], p0, p1, bulge=float(op.get("bulge", 0.3)),
                    width=float(op.get("width", 10.0)),
                    col=GL.hex_rgb(op.get("color") or "#FFFFFF", GL.WHITE),
                    alpha=a, head=float(op.get("head", 28.0)),
                    t_draw=min(1.0, a * 1.5))
    return ctx


def op_flag_pair(self, ctx, op):
    """3D flag pair card (level-up 3) at a border / chokepoint point.

    Two waving-flag cards pinned to the place, joined by a white bracket: it says who is on
    each side without a sentence, which is what the reference does where a thin arrow used to
    be. Flags come from the shared 3D flag bank (``ggt_template/assets/flags3d``).
    """
    a = _level_alpha(ctx, op)
    if a <= 0:
        return ctx
    p = _point(self.spec, op["at"])
    ax, ay = ctx["scr"](p)
    x, y = ax + float(op.get("dx", 0.0)), ay + float(op.get("dy", 0.0))
    if not MOD.on_screen(x, y, margin=40):
        return ctx
    codes = tuple(op.get("flags") or ["YE", "SA"])
    # Flags go on the asset layer: the route strokes are repainted above map ink, and a gold
    # course line running over a flag card reads as a printing error.
    boxes = GL.flag_pair(ctx["asset_ov"], ctx["glow_ov"], x, y, codes,
                         w=int(op.get("w", 116)), gap_px=float(op.get("gap_px", 96.0)),
                         rot=tuple(op.get("rot") or (-8.0, 7.0)),
                         scale=float(op.get("scale", 1.0)), alpha=a,
                         stem_to=(ax, ay + float(op.get("stem_px", 26.0))))
    for b in boxes:
        ctx["box_around"]((b[0] + b[2]) / 2, (b[1] + b[3]) / 2,
                          (b[2] - b[0]) / 2, (b[3] - b[1]) / 2)
    return ctx


def op_glow_pin(self, ctx, op):
    """Glowing map pin (level-up 3): halo + hot core + pulse ring, replacing a plain dot."""
    a = _level_alpha(ctx, op)
    if a <= 0:
        return ctx
    x, y = ctx["scr"](_point(self.spec, op["at"]))
    col = {"accent": accent_rgba(self.tokens), "red": (228, 68, 52, 235),
           "gold": (255, 190, 60, 240), "white": (245, 245, 240, 240)}.get(op.get("color"), (255, 150, 40, 240))
    r = float(op.get("r", 11.0))
    pulse = 0.5 + 0.5 * math.sin(float(ctx["t"]) * 6.0) if op.get("pulse", True) else 0.0
    GL.glow_pin(ctx["asset_ov"], ctx["glow_ov"], x, y, r=r, col=(col[0], col[1], col[2]),
                alpha=a, pulse=pulse)
    ctx["box_around"](x, y, r * 2.2, r * 2.2)
    return ctx


def op_micro_flag(self, ctx, op):
    """Flag card for a subject that is NOT a readable territory (ggt_flag_rules).

    Two cases only: a micro territory / island / strait whose fill would be stripes, and a
    remote power acting from outside the frame. ``mode: auto`` measures the country polygon on
    this frame and draws nothing when the rule says the territory is big enough to fill (a
    `fill` op with `flag:` is then what paints it).
    """
    a = _level_alpha(ctx, op)
    if a <= 0:
        return ctx
    country = op.get("country")
    if country and str(op.get("mode") or "auto") == "auto" and not op.get("remote"):
        dec = self.flag_modes.get(str(country))
        if dec is None:
            polys = self.country_polys(str(country))
            dec = ({"t": round(float(ctx["t"]), 3),
                    **FRG.decide(FRG.measure(GL.project(polys, lambda p: ctx["scr"](p))),
                                 playlist=self.spec.get("playlist"))}
                   if polys else None)
        if dec and dec.get("mode") == "territory_flag_fill":
            return ctx
        if dec and dec.get("mode") == "none":
            # The playlist's corpus draws no flag (modern_geo): name the place, draw no badge.
            return ctx
    if op.get("at") is not None:
        x, y = ctx["scr"](_point(self.spec, op["at"]))
    else:
        # No point given: the badge sits on the country's own visual centre (the reference puts
        # the flag + name plate on the territory), not at a guessed screen spot.
        polys = self.country_polys(str(country)) if country else ()
        rings = GL.project(polys, lambda p: ctx["scr"](p)) if polys else []
        pts = [p for ring in rings for p in ring]
        if not pts:
            return ctx
        x = float(sorted(p[0] for p in pts)[len(pts) // 2])
        y = float(sorted(p[1] for p in pts)[len(pts) // 2])
    if not MOD.on_screen(x, y, margin=30):
        return ctx
    col = {"accent": accent_rgba(self.tokens), "red": (228, 68, 52, 235)}.get(op.get("color"), (255, 150, 40, 240))
    rec = FRG.micro_flag_pin(ctx["asset_ov"], ctx["glow_ov"], x, y, str(op.get("code") or "YE"),
                             w=int(op.get("w", 84)), dx=float(op.get("dx", 0.0)),
                             dy=float(op.get("dy", -62.0)), alpha=a,
                             ring=bool(op.get("ring", True)), col=(col[0], col[1], col[2]),
                             label=str(op.get("label") or ""),
                             label_size=int(op.get("label_size", 26)))
    if rec.get("box_px"):
        b = rec["box_px"]
        ctx["box_around"]((b[0] + b[2]) / 2, (b[1] + b[3]) / 2, (b[2] - b[0]) / 2, (b[3] - b[1]) / 2)
    return ctx


def op_tactical(self, ctx, op):
    """Documentary tactical marker (ggt_docu_tone): top-down steel hull + optional reticle.

    Not a photo-real hull with a wake: a low-saturation plan silhouette with a 1.2 px hairline,
    so the map reads as a plot rather than a sticker sheet. A target ring marks the thing the
    beat is about, not every object on it.
    """
    a = _level_alpha(ctx, op)
    if a <= 0:
        return ctx
    x, y = ctx["scr"](_point(self.spec, op["at"]))
    if not MOD.on_screen(x, y, margin=60):
        return ctx
    rec = DTL.tactical_marker(ctx["asset_ov"], ctx["glow_ov"], x, y, str(op.get("kind") or "container"),
                              w=int(op.get("w", 110)), angle_deg=float(op.get("angle", 0.0)),
                              alpha=a, ring=bool(op.get("ring", False)),
                              ring_px=float(op.get("ring_px", 30.0)), label=str(op.get("label") or ""),
                              label_dy=float(op.get("label_dy", 0.0)),
                              label_size=int(op.get("label_size", 26)))
    if rec.get("box_px"):
        b = rec["box_px"]
        ctx["box_around"]((b[0] + b[2]) / 2, (b[1] + b[3]) / 2, (b[2] - b[0]) / 2, (b[3] - b[1]) / 2)
    return ctx


def op_target(self, ctx, op):
    """A documentary reticle (ggt_docu_tone): hairline ring + four ticks + hot centre.

    Marks the thing the beat is about (a chokepoint, a strike aim point) without the neon
    glow-pin: the ring is thin enough that the coast behind it is still readable.
    """
    a = _level_alpha(ctx, op)
    if a <= 0:
        return ctx
    x, y = ctx["scr"](_point(self.spec, op["at"]))
    if not MOD.on_screen(x, y, margin=20):
        return ctx
    r = float(op.get("r", 40.0))
    col = {"accent": accent_rgba(self.tokens)[:3], "red": (228, 68, 52)}.get(op.get("color"), DTL.CREAM)
    DTL.target_ring(ctx["ov"], ctx["glow_ov"], x, y, r=r, col=col, alpha=a, ticks=True)
    ctx["box_around"](x, y, r * 1.2, r * 1.2)
    return ctx


def op_docu_leader(self, ctx, op):
    """1 px hairline from a place point to tracked caps (docu tone), with an optional elbow."""
    a = _level_alpha(ctx, op)
    if a <= 0:
        return ctx
    x0, y0 = ctx["scr"](_point(self.spec, op["at"]))
    if op.get("to_xy") is not None:
        x1, y1 = float(op["to_xy"][0]), float(op["to_xy"][1])
    else:
        x1, y1 = x0 + float(op.get("dx", 60.0)), y0 + float(op.get("dy", -60.0))
    ink, shadow = DTL.CREAM, None
    luma = ctx.get("luma_small")
    if luma is not None:
        ly = int(np.clip(y1 / H * luma.shape[0], 0, luma.shape[0] - 1))
        lx = int(np.clip(x1 / W * luma.shape[1], 0, luma.shape[1] - 1))
        patch = luma[max(0, ly - 2):ly + 3, max(0, lx - 4):lx + 5]
        local = float(patch.mean()) if patch.size else luma.mean()
        if local > 100.0:
            # bright ground: dark ink with a light halo reads, cream does not (measured 1.24:1)
            ink = (18, 22, 26)
            shadow = {"offset": (2, 2), "blur": 2.4, "alpha": 120, "light": True}
    DTL.leader(ctx["ov"], (x0, y0), (x1, y1), str(op.get("text") or ""),
               size=int(op.get("size", 32)), tracking=float(op.get("tracking", 0.12)),
               alpha=a, side=str(op.get("side") or "auto"), elbow=bool(op.get("elbow", False)),
               ink=ink, shadow=shadow)
    ctx["lines"].append({"pts": [[x0, y0], [x1, y1]], "w": 3.0, "duty": 1.0, "gap": False})
    return ctx


# ------------------------------------------------------- narration -> visual ops (§9)
#
# The ops below are not written in an episode's YAML: `narr_visual.plan()` derives them from the
# narration's own words (a spoken number, a comparator, a period, an object noun, an action verb)
# and this layer draws them. All of them are general primitives, so a new topic gets them for
# free; nothing here knows a place, a value or a sentence.

FAMILY_KIND = {"share": "percent", "distance": "quantity", "money": "count",
               "count": "count", "duration": "count"}


def _narr_alive(ctx, tokens: dict, fade_s: float | None = None) -> bool:
    """A selected element's stay ends with its sentence.

    A value belongs to the clause that said it; carrying it into the next beat put
    "3x" on top of the next beat's "SUEZ Canal" label (G-NUM-NOOVERLAP). Stopping one exit
    fade before the beat end lets it fade out where its sentence does.
    """
    fade = float(fade_s if fade_s is not None else
                 (tokens.get("typography") or {}).get("exit_fade_s") or 0.2)
    return float(ctx["dur"]) - float(ctx["t_local"]) > fade


def _narr_ramp(op: dict, t: float, default: float = 0.6) -> float:
    r = max(0.12, float(op.get("ramp_s") or default))
    return max(0.0, min(1.0, (float(t) - float(op.get("t0", 0.0))) / r))


def narr_number(self, ctx, op):
    """A spoken figure, placed at the word that says it (R-NARR-VIS-2)."""
    if not _narr_alive(ctx, self.tokens):
        return ctx
    if not op.get("at"):
        return ctx
    x, y = ctx["scr"](op["at"])
    kind = self.text.number_kind(op["text"], None, op.get("type"))
    rid = f"number:{ctx['bid']}:{op['text']}"
    dwell = float(self.text.dwell(kind, 1.75, pct=50))
    t0 = self._num_t0.setdefault(rid, float(op.get("t0", ctx["t"])))
    if float(ctx["t"]) > t0 + dwell + 1e-6:
        return ctx
    if not any(n.get("id") == rid for n in self.number_needs):
        self.number_needs.append({"id": rid, "kind": kind, "text": op["text"],
                                  "beat": ctx["bid"],
                                  "reason": op.get("why") or "spoken in the narration"})
    st = self.text.style(kind)
    ink_w, ink_h = self.text.ink_size(kind, op["text"], None, tilt_deg=self.text.tilt(kind))
    _queue_number(self, ctx, op["text"], x + float(op.get("dx") or 0.0),
                  y + float(op.get("dy") or 0.0), block_h=ink_h, block_w=ink_w,
                  rid=rid, ax=x, ay=y, num_kind=kind, font=self.text.font(kind),
                  tilt=self.text.tilt(kind), style_px=(st.get("px") or {}).get("p50"))
    return ctx


_HALO = (8, 10, 14, 180)
_TRACK = (248, 250, 252, 78)
# The comparison pair's small type: the basis label's baseline sits this far above the
# figures' cap, with this much air between it and the panel's top edge, and the arrow keeps
# this much clearance from the figures on each side. All three are about the basis label's
# own stroke weight (an Inter 50 line), not a guess at 1080x1920 pixels.
CMP_SUB_AIR = 12.0
CMP_SUB_PAD = 12.0
CMP_ARROW_AIR = 10.0
# A drop is coral, not the route red. (228, 68, 52) measures about 2.5:1 on a dark
# sea, under G-TXT-CONTRAST's 3.0 (red_sea b10 "13,213"). This is the same red
# family at a higher value: it still passes qc_narr_visual's red mask.
_DROP = (255, 122, 89, 235)


def _narr_layout(self) -> dict:
    return NV._layout(self.tokens)


def _narr_hero_px(self, kind: str) -> float:
    """Map-number cap for a narration hero figure, clamped to the style band.

    ``typography.map_number_cap_h_px`` is the measured reference cap (80 px). The style
    gate accepts 0.55–1.9 times the kind's own p50, so the cap is clamped into that band
    and never becomes a second size system. A count's p50 (44 px) does not survive
    ``qc_narr_visual`` at review resolution: the 3x3 open removes a stem that thin, and
    no component reaches the gate's existing area floor. The cap-height figure does,
    which is why the comparison is type and not a bar.
    """
    st = self.text.style(kind) or {}
    p50 = float((st.get("px") or {}).get("p50") or 44.0)
    cap = float((self.tokens.get("typography") or {}).get("map_number_cap_h_px") or p50)
    return float(min(max(p50, cap), p50 * 1.9))


def _narr_read_window(self, ctx, op) -> tuple[float, float, float]:
    """(ramp seconds, eased progress, seconds of the clause left from the word)."""
    remain = float(ctx["dur"]) - float(ctx["t_local"])
    t_end = float(ctx["t"]) + remain
    t0 = float(op.get("t0", 0.0))
    ramp = min(max(0.15, float(op.get("ramp_s") or 0.6)), max(0.15, t_end - t0))
    u = max(0.0, min(1.0, (float(ctx["t"]) - t0) / ramp))
    return ramp, EASE(u), t_end - t0


def _hairline(d, p0, p1, fill, width: float, halo: tuple | None = _HALO, halo_pad: int = 4) -> None:
    """A 2–4 px rule with a dark halo. No box, no outline rectangle."""
    if halo is not None and halo_pad > 0:
        d.line([p0, p1], fill=halo, width=int(max(1, round(width) + halo_pad)))
    d.line([p0, p1], fill=fill, width=int(max(1, round(width))))


def _chevron(d, x: float, y: float, size: float, fill, pointing: str = "right") -> None:
    s = max(8.0, float(size))
    if pointing == "down":
        a, b, c = (x - s * 0.42, y - s * 0.20), (x, y + s * 0.32), (x + s * 0.42, y - s * 0.20)
    else:
        a, b, c = (x - s * 0.20, y - s * 0.40), (x + s * 0.36, y), (x - s * 0.20, y + s * 0.40)
    _hairline(d, a, b, fill, 3, halo_pad=3)
    _hairline(d, c, b, fill, 3, halo_pad=3)


def _progress_rule(d, x0: float, x1: float, y: float, width: float, u: float, ink) -> None:
    """Full resting track, then the portion the ramp has reached."""
    _hairline(d, (x0, y), (x1, y), _TRACK, width, halo=(8, 10, 14, 130), halo_pad=3)
    xu = x0 + (x1 - x0) * max(0.0, min(1.0, float(u)))
    if xu - x0 >= 1.5:
        _hairline(d, (x0, y), (xu, y), ink, width, halo=(8, 10, 14, 160), halo_pad=2)


def _compare_seats(x: float, y: float, bw: float, bh: float, nw: float, nh: float,
                   lay: dict) -> dict:
    """Centres of the two values, the chevron, and the hairline under them.

    A pair wider than the layout's max stacks, so a long figure stays on the frame
    instead of running off the side. Nothing here is a per-episode position.
    """
    air = float(lay.get("compare_air_px") or 18)
    chev = float(lay.get("compare_chevron_px") or 22)
    gap = float(lay.get("compare_rule_gap_px") or 16)
    max_w = float(lay.get("compare_max_w_px") or 860)
    rule_px = float(lay.get("compare_rule_px") or 3)
    y0 = y + float(lay.get("compare_dy_px") or 120)
    if bw + nw + chev + air * 2 <= max_w:
        total = bw + air + chev + air + nw
        left = x - total / 2.0
        base = (left + bw / 2.0, y0)
        chev_xy = (left + bw + air + chev / 2.0, y0)
        new = (left + total - nw / 2.0, y0)
        rule_y = y0 + max(bh, nh) / 2.0 + gap
        rule = (left, left + total, rule_y)
        point = "right"
    else:
        total_h = bh + air + chev + air + nh
        top = y0 - total_h / 2.0
        base = (x, top + bh / 2.0)
        chev_xy = (x, top + bh + air + chev / 2.0)
        new = (x, top + total_h - nh / 2.0)
        rw = max(bw, nw)
        rule = (x - rw / 2.0, x + rw / 2.0, new[1] + nh / 2.0 + gap)
        point = "down"
    return {"base": base, "new": new, "chev": chev_xy, "rule": rule,
            "chev_px": chev, "rule_px": rule_px, "point": point}


def narr_compare(self, ctx, op):
    """A spoken comparison as editorial type: base, chevron, highlighted value (R-NARR-VIS-3).

    The new value is the accent (gold when it rises, coral when it drops). Both values
    are on screen together for the clause's read, not revealed after a bar finishes
    growing. The hairline under them is a 3 px progress rule. It is not a label obstacle
    (nothing is appended to ``ctx['lines']``), so place names are not asked to dodge it
    (G-LBL-REST / G-LBL-DWELL).

    ``qc_narr_visual.frame_events`` keeps gold and crimson components and rejects a
    hairline (aspect above 6, and a 3 px stroke does not survive the mask's open). The
    registering element is the accented figure at the map-number cap, not the rule.
    """
    if not _narr_alive(ctx, self.tokens):
        return ctx
    if not op.get("at"):
        return ctx
    _ramp, u, room = _narr_read_window(self, ctx, op)
    if u <= 0.0:
        return ctx
    x, y = ctx["scr"](op["at"])
    lay = _narr_layout(self)
    kind = FAMILY_KIND.get(str(op.get("family") or "count"), "count")
    hero = _narr_hero_px(self, kind)
    base_v = max(0.0, float(op.get("base") or 0.0))
    new_v = max(0.0, float(op.get("new") or 0.0))
    drop = new_v < base_v
    base_txt = str(op.get("base_text") or "")
    new_txt = str(op.get("new_text") or "")
    # The comparison's own context: the year the narration gives each figure ("26,434 (2023)
    # -> 13,213 (2024)"). Only what the sentence says - nothing is invented for a value that
    # has no such word.
    base_sub = str(op.get("base_sub") or "")
    new_sub = str(op.get("new_sub") or "")
    font = self.text.font(kind, hero)
    # The figure's own block is the number alone: the basis ("2023") is not the value's unit
    # line, it is the pair's small label printed above the row by ``_cmp_annotations``. Feeding
    # it to the label layer would both grow the figure's block downwards and print the year
    # twice (once under the value, once above it).
    bw = bh = nw = nh = 0.0
    if base_txt:
        bw, bh = self.text.ink_size(kind, base_txt, None, px=hero, tilt_deg=0.0)
    if new_txt:
        nw, nh = self.text.ink_size(kind, new_txt, None, px=hero, tilt_deg=0.0)
    if bw <= 0.0 and nw <= 0.0:
        return ctx
    seat = _compare_seats(x, y, bw or nw, bh or nh, nw or bw, nh or bh, lay)
    if base_sub or new_sub:
        # The basis labels ride above the figures inside the panel. The pair moves down by the
        # room they take, so the panel keeps the top edge it has without them: a panel that
        # grows upward instead reaches into the tags seated above it and pushes a place name
        # off the frame for the rest of the beat.
        drop_px = max(0.0, _cmp_sub_reserve(self) - 20.0)
        for _k in ("base", "new", "chev"):
            seat[_k] = (seat[_k][0], seat[_k][1] + drop_px)
        _rx0, _rx1, _ry = seat["rule"]
        seat["rule"] = (_rx0, _rx1, _ry + drop_px)
    accent = _DROP if drop else YELLOW
    _chevron(ctx["d"], seat["chev"][0], seat["chev"][1], seat["chev_px"], accent, seat["point"])
    x0, x1, ry = seat["rule"]
    _progress_rule(ctx["d"], x0, x1, ry, seat["rule_px"], u, accent)
    # Both values for the whole remaining read. A clause shorter than the read cannot
    # release them before the next beat, so it keeps the rule and omits the words.
    labels = self.stage.labels
    dwell = (float(getattr(labels, "min_dwell", 1.2) or 1.2)
             + float(getattr(labels, "exit_s", 0.2) or 0.2))
    if room + 1e-6 < dwell:
        return ctx
    # One panel for the pair, not one chip per figure: the two values are a single editorial
    # object (deep surface, 1 px hairline), and a shared surface is what makes them read that way.
    pair = []
    for role, txt, sub, xy, fill in (
            ("base", base_txt, base_sub, seat["base"], WHITE),
            ("new", new_txt, new_sub, seat["new"], accent)):
        if not txt:
            continue
        iw, ih = self.text.ink_size(kind, txt, None, px=hero, tilt_deg=0.0)
        pair.append((role, txt, sub, xy, fill, iw, ih))
    if len(pair) >= 2:
        x0 = min(xy[0] - iw / 2.0 for _r, _t, _s, xy, _f, iw, _ih in pair)
        x1 = max(xy[0] + iw / 2.0 for _r, _t, _s, xy, _f, iw, _ih in pair)
        y0 = min(xy[1] - ih / 2.0 for _r, _t, _s, xy, _f, _iw, ih in pair)
        y1 = max(xy[1] + ih / 2.0 for _r, _t, _s, xy, _f, _iw, ih in pair)
        # The panel is drawn *after* the pair is painted (see the paint loop): its box must be
        # the box the glyphs actually landed in, because the label layout can move a figure a
        # few dozen pixels after it is queued (at 72.8 s the old panel sat 90 px above its own
        # numbers and cut through them).
        self._cmp_panel = {"ids": [f"number:{ctx['bid']}:cmp:base", f"number:{ctx['bid']}:cmp:new"],
                           "t": float(ctx["t"]), "alpha": min(1.0, max(0.0, u) / 0.35),
                           "base_sub": base_sub, "new_sub": new_sub,
                           "base": base_v, "new": new_v,
                           "accent": accent, "kind": kind, "hero": float(hero)}
    for role, txt, sub, xy, fill, iw, ih in pair:
        # the row is a two-column reading: value | arrow | value, so each figure gives the
        # centre 24 px to the arrow (and the pair stays centred as a whole). A stacked pair
        # has the arrow below the base, not between the figures, so it keeps one column.
        _give = 0 if seat.get("point") == "down" else (24 if role == "base" else -24)
        xy = (xy[0] - _give, xy[1])
        _queue_number(self, ctx, txt, xy[0], xy[1], sub=None, block_h=ih, block_w=iw,
                      rid=f"number:{ctx['bid']}:cmp:{role}", ax=xy[0], ay=xy[1],
                      num_kind=kind, font=font, tilt=0.0, style_px=hero, fill=fill,
                      plate=False)
    return ctx


def narr_duration(self, ctx, op):
    """A spoken period as a hairline timeline and the duration in type (R-NARR-VIS-3).

    Endpoint ticks and a 3 px rule that fills with the ramp. Not a row of day squares,
    and not a label obstacle: place names stay where they were (G-LBL-DWELL / G-LBL-REST).
    The words are the element ``qc_narr_visual`` can keep; the rule is a hairline.
    """
    if not _narr_alive(ctx, self.tokens):
        return ctx
    if not op.get("at"):
        return ctx
    _ramp, u, _room = _narr_read_window(self, ctx, op)
    if u <= 0.0:
        return ctx
    x, y = ctx["scr"](op["at"])
    lay = _narr_layout(self)
    rule_w = float(lay.get("duration_rule_w_px") or 280)
    rule_px = float(lay.get("duration_rule_px") or 3)
    tick = float(lay.get("duration_tick_px") or 10)
    gap = float(lay.get("duration_text_gap_px") or 18)
    y0 = y + float(lay.get("duration_dy_px") or 150)
    x0, x1 = x - rule_w / 2.0, x + rule_w / 2.0
    accent = accent_rgba(self.tokens, 230)
    _progress_rule(ctx["d"], x0, x1, y0, rule_px, u, accent)
    for tx in (x0, x1):
        _hairline(ctx["d"], (tx, y0 - tick / 2.0), (tx, y0 + tick / 2.0), accent, 2, halo_pad=2)
    kind = self.text.number_kind(str(op["text"]), None, None)
    hero = _narr_hero_px(self, kind)
    ink_w, ink_h = self.text.ink_size(kind, str(op["text"]), None, px=hero, tilt_deg=0.0)
    _queue_number(self, ctx, str(op["text"]), x, y0 - gap - ink_h / 2.0,
                  block_h=ink_h, block_w=ink_w, rid=f"number:{ctx['bid']}:dur",
                  ax=x, ay=y0, num_kind=kind, font=self.text.font(kind, hero),
                  tilt=0.0, style_px=hero)
    return ctx


def narr_sticker(self, ctx, op):
    """The bank's own icon for a noun the narration names."""
    if not _narr_alive(ctx, self.tokens):
        return ctx
    if not op.get("at"):
        return ctx
    aid = str(op.get("asset") or "")
    if aid not in self.stage.bank:
        return ctx
    u = _narr_ramp(op, ctx["t"], default=float(self.tokens["typography"].get("appear_fade_s") or 0.2))
    if u <= 0.0:
        return ctx
    x, y = ctx["scr"](op["at"])
    lay = (self.tokens.get("narration_visual") or {}).get("layout") or {}
    px = float(lay.get("sticker_px") or 190)
    y = y + float(lay.get("sticker_dy_px") or 0.0)
    # Pasted, not registered as an occlusion box: typography is painted above every graphic
    # (R-Z-1), and a box here made the smoother drop a place name it could not dodge - the
    # intermittent 0.5 s "RED SEA" run G-LBL-DWELL flagged at the b07/b08 boundary.
    self.stage.bank.paste(ctx["asset_ov"], aid, x, y, canvas_px=px, alpha=min(1.0, u))
    return ctx


def narr_marker(self, ctx, op):
    """A map annotation for an action verb (price rise, vessels leaving, a seizure, a focus)."""
    if not _narr_alive(ctx, self.tokens):
        return ctx
    if not op.get("at"):
        return ctx
    u = _narr_ramp(op, ctx["t"])
    if u <= 0.0:
        return ctx
    x, y = ctx["scr"](op["at"])
    kind = str(op.get("kind") or "focus")
    lay = (self.tokens.get("narration_visual") or {}).get("layout") or {}
    s = float(lay.get("marker_px") or 70)
    offs = (lay.get("marker_offsets") or {}).get(kind) or [0, 0]
    x += float(offs[0])
    y += float(offs[1])
    gold = accent_rgba(self.tokens)
    red = (228, 68, 52, 235)
    ov = ctx["ov"]
    if kind == "rise":
        ex, ey = x, y - (s + 30) * u
        K.draw_vector_arrow(ov, (x, y), (ex, ey), fill=red, width=5.0, head=max(12.0, s * 0.28))
    elif kind == "exit":
        ship = next((aid for aid in self.stage.bank.assets
                     if aid.startswith("unit_") and "ship" in aid and "container" in aid), None)
        ex, ey = x + (s + 40) * u, y
        K.draw_vector_arrow(ov, (x, y), (ex, ey), fill=gold, width=4.5, head=max(12.0, s * 0.26))
        if ship:
            # Painted on the asset layer only: typography stays above it (R-Z-1), and an
            # occlusion box here dropped the place name it sits next to (G-LBL-DWELL).
            self.stage.bank.paste(ctx["asset_ov"], ship, x, y - 10.0, canvas_px=s * 2.6,
                                  alpha=min(1.0, u))
    elif kind in ("seize", "strike"):
        K.draw_reticle(ov, x, y, (s * 0.55) * u, fill=red, width=3.0, ticks=True)
    else:  # focus
        K.draw_map_target(ov, x, y, t=float(ctx["t"]), radius=14.0 + 4.0 * u, alpha=min(1.0, 0.55 + 0.45 * u),
                          color=gold[:3])
    return ctx


def narr_pin(self, ctx, op):
    """A named place as an editorial target, plus the place name.

    Concentric pulse ring and a high-contrast centre dot, supersampled, with a
    soft dark halo. A pin with no name is not drawn. Spec route pins still use
    ``op_pin``; this is only the narration mark.
    """
    label = op.get("label") if isinstance(op.get("label"), dict) else None
    if not str((label or {}).get("text") or "").strip():
        return ctx
    if not _narr_alive(ctx, self.tokens):
        return ctx
    if op.get("until") is not None and ctx["t_local"] >= float(op["until"]):
        return ctx
    a = _level_alpha(ctx, op)
    if a <= 0:
        return ctx
    x, y = ctx["scr"](_point(self.spec, op["at"]))
    if not MOD.on_screen(x, y, margin=30):
        return ctx
    K.draw_map_target(ctx["ov"], x, y, t=float(ctx["t"]), radius=20.0, alpha=a,
                      color=accent_rgba(self.tokens)[:3])
    ctx["box_around"](x, y, 22, 22)
    lb = label
    if lb.get("until") is None or ctx["t_local"] < float(lb["until"]):
        kind = self.text.label_kind(lb["text"], lb.get("type"))
        _queue_label(self, ctx, self.text.case(kind, lb["text"]), x, y,
                     dx=lb.get("dx", 0), dy=lb.get("dy", -46), rid=f"geo:{lb['text']}",
                     kind=kind, font=self.text.font(kind), tilt=self.text.tilt(kind),
                     style_px=(self.text.style(kind).get("px") or {}).get("p50"))
    return ctx


NARR_OPS = {"number": narr_number, "compare": narr_compare, "duration": narr_duration,
            "sticker": narr_sticker, "marker": narr_marker, "pin": narr_pin}


def _narr_draw(self, ctx) -> None:
    """Draw this beat's selected narration visuals (request §9)."""
    for op in (self.narr_ops.get(str(ctx["bid"])) or []):
        if float(ctx["t"]) < float(op.get("t0", 0.0)) - 1e-6:
            continue
        fn = NARR_OPS.get(str(op.get("op")))
        if fn is not None:
            fn(self, ctx, op)
        log = getattr(self, "visual_log", None)
        if log is not None:
            log.note_op(ctx, op, source="narration")


OPS = {"dot": op_dot, "ring": op_ring, "label": op_label, "number": op_number, "measure": op_measure,
       "route": op_route, "ship": op_ship, "strikes": op_strikes, "unit": op_unit, "fx": op_fx,
       "wash": op_wash,
       # GGT level pack (ggt_level.py): the shared look upgrades, available to any spec
       "fill": op_fill, "hook_text": op_hook_text, "curve_arrow": op_curve_arrow,
       "flag_pair": op_flag_pair, "glow_pin": op_glow_pin,
       # GeoGlobeTales parts (ggt_flag_callout_visual.json / learned_grammar.json):
       # chokepoint range rings and the red teardrop route pin.
       "chokepoint_ring": op_chokepoint_ring, "pin": op_pin,
       # flag branch rule (ggt_flag_rules) + documentary tone (ggt_docu_tone)
       "micro_flag": op_micro_flag, "tactical": op_tactical, "leader": op_docu_leader,
       "target": op_target,
       # non-map devices (nonmap.py): measured photo card / ring magnifier / corner inset
       "photo_card": op_photo_card, "ring_magnifier": op_ring_magnifier, "inset": op_inset,
       # a state/range hatch: painted on the plate by _plate_image, so its handler is a no-op
       "hatch_zone": lambda self, ctx, op: ctx,
       # focus dim is a plate pass (see _plate_image); the op only marks the beat's window
       "focus_dim": lambda self, ctx, op: ctx}


# --------------------------------------------------------------------------- audio

def build_audio(spec: dict, timing: dict, work_dir: Path, total: float, plan=None) -> Path:
    """Narration + one sound per visible event (sfx_plan.py), each at its own appear time."""
    import sfx_plan as SFP
    events = SFP.plan_sfx(spec, timing, plan)
    SFP.write_plan(events, work_dir / "sfx_plan.json")
    sfx = [(e["t"], e["sound"], e["db"]) for e in events]
    infos = timing.get("infos")
    if not infos:
        raise SpecError("audio needs the per-line TTS files: run once with a timing file absent "
                        "(cached) or keep the generated timing.json with 'infos'")
    audio = work_dir / "audio_mix.wav"
    R.build_audio_track(infos, [float(b) for b in timing["beat_starts"]], sfx, total, work_dir, audio)
    return audio


# --------------------------------------------------------------------------- QC

def qc_report(renderer: EpisodeRenderer, out_stem: Path, audio: Path, total: float,
              presets: dict, log=print) -> dict:
    plan, spec = renderer.plan, renderer.spec
    labels_by_beat = _labels_by_beat(renderer)
    cam_qc = CP.validate_plan(plan, spec_for_qc(renderer, labels_by_beat), presets)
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

    # P1-C: the gate's own input is unchanged (text/t/id, every sample counted as visible -
    # fixing that is a separate change), but the detail log also gets the alpha-bearing rows so
    # a failing run can state the painted run beside the measured one.
    tag_input = [{"text": r["text"], "t": r.get("t"), "id": r.get("id")}
                 for r in renderer.stage.labels.traces]
    tag_rows = [{"text": r.get("text"), "t": r.get("t"), "id": r.get("id"), "alpha": r.get("alpha")}
                for r in renderer.stage.labels.traces]
    tags = QGT.evaluate(tag_input)
    tags["requests"] = list(getattr(renderer, "tag_records", []) or [])
    if not tags.get("pass"):
        log("[qc] generic tags FAIL - detail:")
        for line in QGT.describe(tags, tag_rows, dt=QC_GATE_STEP_S):
            log("   " + line)
        for req in tags["requests"][:8]:
            log("   requested {text!r} at t={t}s hold={hold}s beat={beat} asset={asset}".format(
                text=req.get("text"), t=req.get("t"), hold=req.get("hold_s"),
                beat=req.get("beat"), asset=req.get("asset")))
        if not tags.get("violations"):
            log("   (the gate reported no violation rows; see tags above)")
    occ_worst = max((f["worst"] for f in renderer.occ_frames), default=0.0)
    renderer.occlusion_worst = float(occ_worst)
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
    (out_stem.parent / f"{out_stem.name}.narr_visual.json").write_text(json.dumps(
        renderer.narr_doc or {}, ensure_ascii=False, indent=1))
    vlog = getattr(renderer, "visual_log", None)
    if vlog is not None:
        vdoc = vlog.report(VEL.beat_windows(renderer.timing, renderer.spec.get("beats") or []))
        (out_stem.parent / f"{out_stem.name}.visual_event_log.json").write_text(
            json.dumps(vdoc, ensure_ascii=False, indent=1))
    (out_stem.parent / f"{out_stem.name}.text_paint.json").write_text(json.dumps(
        {"paint": renderer.text_paint, "pixels": renderer.text_pixel_checks,
         "route_strokes": renderer.route_strokes[:400]}, indent=0))

    audio_qc = None
    nar = out_stem.parent / f"{out_stem.name}.narration_meta.json"
    if audio.is_file() and nar.is_file():
        r = subprocess.run([sys.executable, str(HERE / "qc_audio_pace.py"), "--video",
                            str(out_stem.with_suffix(".mp4") if out_stem.with_suffix(".mp4").is_file() else ""),
                            "--narration-meta", str(nar)], capture_output=True, text=True)
        audio_qc = json.loads(r.stdout) if r.stdout.strip().startswith("{") else {"raw": r.stdout[-400:]}

    # The bot-request gates sample extra frames (`renderer.frame` at their own times), which
    # appends label/region traces out of order and after the sidecars above were written.
    # Snapshot the timeline the render actually walked, so the label gates judge that run and
    # not the QC's own re-sampling (the pollution showed up as 0.2 s label runs and -0.0 s
    # flicker gaps that no viewer would ever see).
    label_traces = list(renderer.stage.labels.traces)
    region_frames = list(renderer.region_frames)
    ident_ops = renderer.ident_zoom.sidecar()["ops"]
    # The same applies to motion: the bot-request gates draw extra frames, which step the
    # travellers again at times out of order. G-SHIP-MONO and G-ASSET-BEAT must judge the
    # timeline the episode actually walked, not the QC's own re-sampling.
    renderer.motion_snapshot = list(renderer.stage.motion_traces)

    bot = BQ.BotRequestQC(renderer, frame_fn=renderer.frame).run()
    (out_stem.parent / f"{out_stem.name}.bot_qc.json").write_text(json.dumps(bot, indent=1))

    # Label / territory gates. The runner calls them itself and a FAIL fails the render;
    # before this they existed as scripts nobody ran, so an empty `tracks {}` passed.
    required, staged = _staging_sets(renderer)
    gates = QLR.evaluate(
        label_traces, renderer.tokens,
        region_frames=region_frames,
        wash_beats={b: float(renderer.stage.wash_at.get(b, 0.0)) for b in renderer.stage.wash},
        spec_beat_times={b["id"]: (float(renderer.timing["beat_starts"][i]),
                                    float(renderer.timing["beat_ends"][i]))
                         for i, b in enumerate(renderer.spec["beats"])},
        ident_ops=ident_ops,
        staged_ids=staged, required_asset_ids=required,
        camera_events=sum(len(b.get("events") or []) for b in renderer.scene["beats"]),
        max_labels_on_screen=len(max(labels_by_beat.values(), key=len, default=[])))
    (out_stem.parent / f"{out_stem.name}.label_qc.json").write_text(json.dumps(gates, indent=1))
    (out_stem.parent / f"{out_stem.name}.region_frames.json").write_text(json.dumps(
        {"frames": region_frames}, indent=0))
    (out_stem.parent / f"{out_stem.name}.spec_echo.json").write_text(json.dumps({
        "beats": [{"id": b["id"], "t0": float(renderer.timing["beat_starts"][i]),
                   "t1": float(renderer.timing["beat_ends"][i]),
                   "wash": list(renderer.stage.wash.get(b["id"]) or []),
                   "wash_at": float(renderer.stage.wash_at.get(b["id"], 0.0))}
                  for i, b in enumerate(renderer.spec["beats"])],
        "required_asset_ids": sorted(required), "staged_ids": sorted(staged),
        "camera_events": sum(len(b.get("events") or []) for b in renderer.scene["beats"])}, indent=1))

    doc = {
        "spec": spec["id"], "title": spec.get("title"), "duration_s": round(total, 2),
        "bot_requests": bot,
        "camera": cam_qc["metrics"], "camera_passed": cam_qc["passed"], "violations": cam_qc["violations"],
        "label_gates": {"pass": gates["pass"], "violations": gates["violations"],
                        "gates": {k: v["pass"] for k, v in gates["gates"].items()}},
        "border": bqc, "banding": {"bi_max": worst["bi"], "status": worst["status"], "detail": worst["detail"]},
        "generic_tags": tags, "occlusion_worst": round(float(occ_worst), 4),
        "audio": audio_qc,
    }
    # G-GRAMMAR: the three machine checks (safe zone / palette similarity / native crop) plus
    # the rest of the learned table, judged on this render's own evidence.
    gq = grammar_qc(renderer, out_stem)
    doc["grammar"] = {"status": gq["status"], "counts": gq["counts"],
                      "fail": [r["check"] for r in gq["rows"] if r["status"] == "FAIL"],
                      "warn": [r["check"] for r in gq["rows"] if r["status"] == "WARN"],
                      "machine_checks": {r["check"]: r["status"] for r in gq["rows"]
                                         if r["check"] in ("safe_zone", "visual_similarity",
                                                           "native_crop")}}
    doc["passed"] = bool(cam_qc["passed"] and gates["pass"] and tags["pass"]
                         and gq["status"] != "FAIL")
    # Screen-space devices (photo card / ring magnifier / inset / compare panel) as they were
    # actually drawn, one record per frame. They are composited *after* the camera and do not
    # move with the map, so a QC that registers two frames with one global transform cannot
    # measure them (and, being large and textured, they capture that transform). motion_strip's
    # border_flicker reads this sidecar to measure the plate's own thin ink only.
    dev = [{"t": float(d["t"]), "device": d.get("device"), "box": [int(v) for v in d["box"]]}
           for d in getattr(renderer, "device_records", []) if d.get("box")]
    (out_stem.parent / f"{out_stem.name}.devices.json").write_text(json.dumps(
        {"spec": spec["id"], "t0": 0.0, "t1": round(total, 3), "devices": dev}, indent=0))
    (out_stem.parent / f"{out_stem.name}.episode_qc.json").write_text(json.dumps(doc, indent=1))
    return doc


def grammar_subject(renderer: EpisodeRenderer, out_stem: Path) -> dict:
    """The evidence ``qc_grammar`` measures, taken from the episode that was just rendered.

    Three of its checks are machine verdicts on real pixels, not on a table: the mobile safe
    zone (where every label actually sat), the palette similarity (HSV mean of the composited
    frames) and the 1:1 native crops of key elements. This builder hands those checks the
    render's own records so G-GRAMMAR cannot pass on an episode nobody drew.
    """
    boxes = []
    seen: dict[str, dict] = {}
    for rec in renderer.stage.labels.traces:
        if float(rec.get("alpha") or 0.0) < 0.5:
            continue
        b = rec.get("ink") or rec.get("bbox")
        if not b or len(b) != 4:
            continue
        rid = str(rec.get("id") or rec.get("text"))
        if rid in seen:
            continue
        frac = [float(b[0]) / W, float(b[1]) / H,
                (float(b[2]) - float(b[0])) / W, (float(b[3]) - float(b[1])) / H]
        row = {"id": rid, "text": rec.get("text"), "box": [round(v, 4) for v in frac],
               "t": float(rec.get("t") or 0.0)}
        seen[rid] = row
        boxes.append(row)

    # 1:1 native crops of the key elements: the hook card, the caption band, then the largest
    # map label. A crop is never rescaled (its width stays below the canvas width).
    crops = []
    crop_dir = out_stem.parent / f"{out_stem.name}_crops"
    crop_dir.mkdir(parents=True, exist_ok=True)
    picks: list[tuple[str, float, tuple[int, int, int, int]]] = []
    for i, b in enumerate(renderer.spec.get("beats") or []):
        hook = next((op for op in (b.get("ops") or []) if op.get("op") == "hook_text"), None)
        if hook is not None:
            t0 = float(renderer.timing["beat_starts"][i])
            dur = float(renderer.timing["beat_ends"][i]) - t0
            t_hook = t0 + (float(hook.get("at_frac", 0.3)) + 0.12) * dur
            y = float(hook.get("y", 0.235)) * H
            picks.append(("hook_type", t_hook,
                          (int(W * 0.08), int(max(0, y - 0.11 * H)),
                           int(W * 0.92), int(min(H, y + 0.11 * H)))))
            break
    mid = float(renderer.timing["beat_starts"][len(renderer.spec["beats"]) // 2])
    picks.append(("caption_band", mid + 1.0,
                  (int(W * 0.04), int(H * 0.665), int(W * 0.96), int(H * 0.755))))
    # the GGT point call-out: the flat flag badge on its dark name plate, 1:1
    for i, b in enumerate(renderer.spec.get("beats") or []):
        fp = next((op for op in (b.get("ops") or []) if op.get("op") == "micro_flag"), None)
        if fp is None or fp.get("at") is None:
            continue
        t0 = float(renderer.timing["beat_starts"][i])
        dur = float(renderer.timing["beat_ends"][i]) - t0
        t_fp = t0 + (float(fp.get("at_frac", 0.3)) + 0.35) * dur
        x, y = renderer.tilt.map(K.MP_screen(_point(renderer.spec, fp["at"]),
                                             *renderer.plan.evaluate(t_fp)[:3]))
        picks.append(("flag_badge", t_fp,
                      (int(max(0, x - 0.20 * W)), int(max(0, y - 0.16 * H)),
                       int(min(W, x + 0.20 * W)), int(min(H, y + 0.12 * H)))))
        break
    for i, (cid, ct, box) in enumerate(picks):
        x0, y0, x1, y1 = (max(0, box[0]), max(0, box[1]), min(W, box[2]), min(H, box[3]))
        if x1 - x0 < 40 or y1 - y0 < 30:
            continue
        fr = np.asarray(renderer.frame(float(ct)).convert("RGB"))
        p = crop_dir / f"crop_{i}_{str(cid).replace(':', '_').replace('/', '_')[:40]}.png"
        Image.fromarray(fr[y0:y1, x0:x1]).save(p)
        crops.append({"id": cid, "path": str(p)})

    return {"canvas": [W, H], "boxes": boxes, "frames": list(renderer.hsv_samples),
            "native_crops": crops, "ui_mask_boxes": [],
            "ggt": _ggt_records(renderer),
            "ocean_frac": float(((renderer.spec.get("region") or {}).get("ocean_frac")) or 0.35)}


def _ggt_records(renderer: EpisodeRenderer) -> dict:
    """The call-out parts the render drew, for qc_grammar.check_ggt_callout.

    Every field is a render record (what reached the frame), not a spec declaration: a pin the
    camera framed out is not in ``pin_records``, and a zone only appears where its hatch was
    actually painted.
    """
    callout = renderer.tokens.get("ggt") or {}
    pins_cfg = callout.get("pins") or {}
    size = pins_cfg.get("size_px_1080x1920") or [53, 72]
    tags_cfg = callout.get("ident_tag") or {}
    modes = []
    for country, dec in (renderer.flag_modes or {}).items():
        badge = str(dec.get("mode")) == "floating_flag_card"
        # A badge record carries the GGT grammar label; a fill is the country's own flag, which
        # the corpus only allows as a flat overlay (no extrusion, no tack). A genre that the
        # corpus measured WITHOUT flags (modern_geo) is on grammar when nothing is drawn:
        # mode='none' + a genre reason is the compliant record, not a missing one.
        ok = bool(dec.get("mode") in ("territory_flag_fill", "floating_flag_card")
                  and not dec.get("extruded") and not dec.get("tilt_deg"))
        if str(dec.get("mode")) == "none":
            ok = str(dec.get("reason") or "") in ("genre_omits_flags",
                                                  "genre_unmeasured_omits_flags")
        modes.append({"country": country, "mode": dec.get("mode"), "reason": dec.get("reason"),
                      "grammar_ok": ok, "badge": badge})
    return {"pins": list(renderer.pin_records), "rings": list(renderer.ring_records),
            "zones": list(renderer.zone_frames), "focus": list(renderer.focus_records),
            "tags": list(renderer.tag_records), "flag_modes": modes,
            "flag_genre": dict(getattr(renderer, "flag_genre", None) or {}),
            "pin_band": {"w": size[0], "h": size[1]},
            "tag_band_s": tags_cfg.get("hold_bounds_s") or [1.0, 1.5]}


def grammar_qc(renderer: EpisodeRenderer, out_stem: Path) -> dict:
    """G-GRAMMAR: the learned table's machine checks over this episode's own evidence."""
    import qc_grammar as QG
    subject = grammar_subject(renderer, out_stem)
    (out_stem.parent / f"{out_stem.name}.grammar_subject.json").write_text(
        json.dumps({k: v for k, v in subject.items() if k != "frames"}, indent=1))
    table = renderer.tokens.get("grammar")
    if table is None:
        import grammar_ssot as GS
        table = GS.load()
    res = QG.run(table=table, subject=subject)
    (out_stem.parent / f"{out_stem.name}.grammar_qc.json").write_text(json.dumps(res, indent=1))
    return res


def _labels_by_beat(renderer: EpisodeRenderer) -> dict[str, list[dict]]:
    """Peak concurrent labels of every beat, for camera QC's label checks and count gate."""
    out: dict[str, list[dict]] = {}
    rows = [r for r in renderer.stage.labels.traces if float(r.get("alpha", 0)) >= 0.5]
    for i, b in enumerate(renderer.spec["beats"]):
        t0 = float(renderer.timing["beat_starts"][i])
        t1 = float(renderer.timing["beat_ends"][i])
        sub = [r for r in rows if t0 <= float(r["t"]) < t1]
        per_t: dict[float, list[dict]] = {}
        for r in sub:
            per_t.setdefault(round(float(r["t"]), 2), []).append(r)
        peak = max(per_t.values(), key=len) if per_t else []
        out[b["id"]] = [{"text": r.get("text"),
                          "y_frac": round((float(r["bbox"][1]) + (float(r["bbox"][3]) - float(r["bbox"][1])) / 2)
                                          / float(H), 4)} for r in peak]
    return out


def _staging_sets(renderer: EpisodeRenderer) -> tuple[set[str], set[str]]:
    """Assets the spec draws vs assets that reached staging (ident zoom / motion trace)."""
    required: set[str] = set()
    for b in renderer.spec["beats"]:
        for op in b.get("ops") or []:
            for key in ("asset", "ship"):
                if isinstance(op.get(key), str):
                    required.add(op[key])
            for a in op.get("assets") or []:
                if isinstance(a, str):
                    required.add(a)
            if isinstance((op.get("unit") or {}).get("asset"), str):
                required.add(op["unit"]["asset"])
    ids = {a["id"] for a in renderer.spec.get("assets") or []}
    required &= ids
    staged = {a.get("id") for a in renderer.scene.get("assets") or [] if a.get("id") in required}
    return required, staged


def spec_for_qc(renderer: EpisodeRenderer, labels_by_beat: dict[str, list[dict]] | None = None) -> dict:
    """The dict camera_planner's validate_plan wants: beats with times, events and labels.

    `events` and `labels` used to be empty, so the camera QC verified nothing about the hook
    steps and measured max_labels_on_screen = 0 (request §3). Each beat now carries the
    events its spec built and the labels the render actually drew.
    """
    labels_by_beat = labels_by_beat or {}
    beats = []
    for i, b in enumerate(renderer.spec["beats"]):
        beat_id = b["id"]
        events = next((s.get("events") or [] for s in renderer.scene["beats"]
                       if s.get("beat_id") == beat_id), [])
        beats.append({"beat_id": beat_id, "t_start": float(renderer.timing["beat_starts"][i]),
                      "t_end": float(renderer.timing["beat_ends"][i]),
                      "events": events, "labels": labels_by_beat.get(beat_id) or [],
                      "beat_type": b["type"], "tags": b.get("tags") or []})
    return {"beats": beats, "duration": float(renderer.timing["beat_ends"][-1])}


# --------------------------------------------------------------------------- main

QC_GATE_STEP_S = 0.2


def _plan_and_stage(spec_path: Path, plates_dir: Path, work_dir: Path):
    """The one place a renderer's camera plan and live-mover framing are built.

    Two passes, both deterministic: the first plan is the spec's own camera (no movers), the
    second unions each beat's live mover into its framing boxes (request §7.2-1(i)). The ident
    overlay is applied last, exactly as before.

    Narration -> visual selection runs before the plan because it re-times a spoken number's
    reveal to the word that says it (R-NARR-VIS-2); a number reveal is a camera read hold, so
    the scene spec the planner consumes must already carry the word-timed value.
    """
    spec = load_spec(spec_path)
    timing = load_timing(spec, work_dir)
    presets = json.loads((HERE / "geoglobetales_presets.json").read_text())
    scene = staging_spec(spec, timing)
    tokens = SS.load()
    narr = NV.plan(spec, scene, timing, tokens)
    VEL.enrich(narr, spec, scene)
    NV.apply_retime(spec, narr)
    if narr.get("retime"):
        scene = staging_spec(spec, timing)
    plan = CP.build_event_camera_plan(scene, presets)
    movers = MV.plan(spec, scene, timing)
    plan = CP.build_event_camera_plan(scene, presets, movers=MV.camera_movers(movers))
    iz = MOD.IdentZoom(tokens)
    iz.opportunities(scene)
    plan = iz.overlay(plan, scene)
    plan = SP.cadence(plan, scene=scene, presets=presets, spec=spec)
    plan = SP.pace(plan, presets)
    return spec, timing, presets, scene, tokens, plan, iz, movers, narr


def _narr_kwargs(spec: dict, narr: dict) -> dict:
    """Renderer arguments for the selected visuals: ops per beat and the ops they absorb."""
    beats = {str(b.get("id")): b for b in spec.get("beats") or []}
    suppress: dict[str, list] = {}
    for bid, idxs in (narr.get("suppress") or {}).items():
        ops = (beats.get(bid) or {}).get("ops") or []
        suppress[bid] = [ops[i] for i in idxs if 0 <= i < len(ops)]
    return {"narr_ops": narr.get("by_beat") or {}, "narr_suppress": suppress, "narr_doc": narr}


def _new_renderer(spec_path: Path, plates_dir: Path, work_dir: Path) -> EpisodeRenderer:
    """A fresh renderer for one pass (plan, stage, water graph, plates)."""
    spec, timing, _presets, scene, tokens, plan, iz, movers, narr = _plan_and_stage(
        spec_path, Path(plates_dir), work_dir)
    stage = Stage(spec, scene, tokens, SEL.load(), Path(spec_path))
    return EpisodeRenderer(spec, scene, timing, plan, Path(plates_dir), work_dir, stage, iz,
                           mover_anchors=MV.anchors_by_beat(movers),
                           **_narr_kwargs(spec, narr))


def gate_replay(renderer: EpisodeRenderer, step_s: float = QC_GATE_STEP_S, log=print) -> int:
    """Walk the episode at the canonical gate cadence, for the QC records only.

    Both CLI paths (a rendered episode and ``--qc-only``) judge *these* records, so the
    samples and the verdicts cannot disagree: the 30 fps pass writes the video, the same
    0.2 s pass measures it. Every frame is drawn (state is time-based), only the encoded
    output differs.
    """
    n = 0
    renderer.measure_text_pixels = True
    for t in np.arange(0.0, renderer.duration, max(0.02, float(step_s))):
        renderer.frame(float(t))
        n += 1
    log(f"[qc] gate replay {n} frames @ {step_s:g}s")
    return n

def render(spec_path: Path, out_mp4: Path, plates_dir: Path, work_dir: Path,
           dry_run: bool = False, from_s: float = 0.0, to_s: float = 0.0,
           preset: str = "veryfast", crf: int = 19, qc: bool = True, audit_fps: float = 0.0,
           dump: Path | None = None, log=print) -> dict:
    """Render (or audit) one episode.

    ``audit_fps`` > 0 renders every k-th frame (k = FPS / audit_fps) and writes the mp4 at
    that rate: the timeline and audio are unchanged, so this is the "10 fps audit" the
    request documents allow for review (cheaper than a full 30 fps encode).
    `dump` merges this run's label/region traces into a JSON file so several chunked runs can
    be judged together by qc_labels_region.py --merge.
    """
    def _dump(renderer) -> None:
        if dump is None:
            return
        prev = {}
        if Path(dump).is_file():
            try:
                prev = json.loads(Path(dump).read_text())
            except Exception:
                prev = {}
        doc = {
            "traces": (prev.get("traces") or []) + renderer.stage.labels.traces,
            "region": (prev.get("region") or []) + renderer.region_frames,
            "ident": renderer.ident_zoom.sidecar(),
            "beats": [{"id": b["id"], "t0": float(renderer.timing["beat_starts"][i]),
                      "t1": float(renderer.timing["beat_ends"][i]),
                      "wash": list(renderer.stage.wash.get(b["id"]) or []),
                      "wash_at": float(renderer.stage.wash_at.get(b["id"], 0.0))}
                     for i, b in enumerate(renderer.spec["beats"])],
            "chunks": (prev.get("chunks") or []) + [{"from_s": float(from_s),
                                                    "to_s": float(to_s), "audit_fps": float(audit_fps)}],
        }
        req, staged = _staging_sets(renderer)
        doc["required_asset_ids"] = sorted(set(prev.get("required_asset_ids") or []) | req)
        doc["staged_ids"] = sorted(set(prev.get("staged_ids") or []) | staged)
        doc["camera_events"] = sum(len(b.get("events") or []) for b in renderer.scene["beats"])
        doc["max_labels_on_screen"] = max(len(v) for v in _labels_by_beat(renderer).values()) \
            if _labels_by_beat(renderer) else 0
        Path(dump).parent.mkdir(parents=True, exist_ok=True)
        Path(dump).write_text(json.dumps(doc, indent=0))
    t_start = time.time()
    spec = load_spec(spec_path)
    work_dir.mkdir(parents=True, exist_ok=True)
    out_mp4 = Path(out_mp4)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    stem = out_mp4.with_suffix("")

    timing = load_timing(spec, work_dir)
    total = float(timing["beat_ends"][-1])
    preouts = json.loads((HERE / "geoglobetales_presets.json").read_text())
    scene = staging_spec(spec, timing)
    tokens = SS.load()
    narr = NV.plan(spec, scene, timing, tokens)
    VEL.enrich(narr, spec, scene)
    NV.apply_retime(spec, narr)
    if narr.get("retime"):
        scene = staging_spec(spec, timing)
    plan = CP.build_event_camera_plan(scene, preouts)
    movers = MV.plan(spec, scene, timing)
    plan = CP.build_event_camera_plan(scene, preouts, movers=MV.camera_movers(movers))
    iz = MOD.IdentZoom(tokens)
    iz.opportunities(scene)
    plan = iz.overlay(plan, scene)
    plan = SP.cadence(plan, scene=scene, presets=preouts, spec=spec)
    plan = SP.pace(plan, preouts)
    presets = preouts
    cam_qc = CP.validate_plan(plan, scene, presets)
    m = cam_qc["metrics"]
    log(f"[2/6] camera passed={cam_qc['passed']} static={m['static_ratio']} zoom_p90={m['zoom_pct_s_p90']} "
        f"glide={m['longest_glide_s']} holds={m['holds_s']} viol={cam_qc['violations']}")
    sel_table = SEL.load()
    stage = Stage(spec, scene, tokens, sel_table, Path(spec_path))
    renderer = EpisodeRenderer(spec, scene, timing, plan, Path(plates_dir), work_dir, stage, iz,
                               mover_anchors=MV.anchors_by_beat(movers),
                               **_narr_kwargs(spec, narr))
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

    audio = build_audio(spec, timing, work_dir, total, plan=getattr(renderer, "plan", None))
    log(f"[4/6] audio {audio}")

    if float(from_s) > 1e-6:
        # A chunk that starts mid-episode replays a short run-in first, so label, wake and
        # zoom state at from_s are the ones a single continuous pass would have (chunked
        # renders concatenate without a label pop). Those frames are not encoded nor traced.
        warm = min(float((spec.get("render") or {}).get("warm_s", 2.0)), float(from_s))
        n_tr = len(renderer.stage.labels.traces)
        n_rg = len(renderer.region_frames)
        tw = float(from_s) - warm
        while tw < float(from_s) - 1e-9:
            renderer.frame(tw)
            tw += 1.0 / FPS
        del renderer.stage.labels.traces[n_tr:]
        del renderer.region_frames[n_rg:]

    if audit_fps and audit_fps > 0:
        # QC audit: walk the timeline at this sample rate, draw every sampled frame, write no
        # video. Frame state (labels, wakes, zoom) is time-based, so the traces match the
        # rendered mp4; it just costs less on a 2-core box.
        step = 1.0 / float(audit_fps)
        n = 0
        end = float(to_s) if to_s else total
        # A chunk that starts mid-episode first replays a short warm-up so label / wake / zoom
        # state is the same as in a single continuous pass; those frames are not recorded.
        warm = min(float((spec.get("render") or {}).get("warm_s", 2.0)), max(0.0, from_s))
        t = max(0.0, from_s - warm)
        while t < from_s - 1e-9:
            renderer.frame(t)
            t += step
        n_traces = len(renderer.stage.labels.traces)
        n_region = len(renderer.region_frames)
        while t <= end + 1e-9:
            renderer.frame(t)
            n += 1
            t += step
        del renderer.stage.labels.traces[:n_traces]
        del renderer.region_frames[:n_region]
        log(f"[5/6] audit {n} frames at {audit_fps:g} fps (no video)")
        _dump(renderer)
        doc = qc_report(renderer, stem, audio, total, presets, log=log)
        doc["render_s"] = round(time.time() - t_start, 1)
        doc["audit_fps"] = float(audit_fps)
        (stem.parent / f"{stem.name}.episode_qc.json").write_text(json.dumps(doc, indent=1))
        log(f"[6/6] audit done · camera {'PASS' if doc['camera_passed'] else 'FAIL'} · "
            f"labels {'PASS' if doc['label_gates']['pass'] else 'FAIL'}")
        if doc["label_gates"]["violations"]:
            log("   label gate violations: " + "; ".join(doc["label_gates"]["violations"]))
        return doc

    f0 = int(round(from_s * FPS))
    f1 = int(round((to_s or total) * FPS))
    f1 = max(f0 + 1, min(f1, int(round(total * FPS))))
    step = max(1, int(round(FPS / float(audit_fps)))) if audit_fps and audit_fps > 0 else 1
    out_rate = FPS // step
    chunk = (f1 - f0) / FPS
    cmd = [GE.ffmpeg(), "-y", "-nostdin", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W}x{H}", "-r", str(out_rate), "-i", "-", "-ss", f"{from_s:.3f}", "-i", str(audio),
           "-c:v", "libx264", "-preset", preset, "-crf", str(crf), "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-t", f"{chunk:.3f}", "-movflags", "+faststart", str(out_mp4)]
    log(f"[5/6] rendering {(f1 - f0 + step - 1) // step} frames at {out_rate} fps "
        f"({from_s:.1f}-{from_s + chunk:.1f}s) -> {out_mp4}")
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for fi in range(f0, f1, step):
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
        _dump(renderer)
        return {"spec": spec["id"], "duration_s": total, "camera_passed": cam_qc["passed"], "qc": "skipped"}
    _dump(renderer)
    # The gate records come from a canonical replay on a fresh renderer, exactly as
    # ``--qc-only`` builds them: the 30 fps pass above wrote the video, this pass measures it.
    judge = _new_renderer(spec_path, Path(plates_dir), work_dir)
    gate_replay(judge, QC_GATE_STEP_S, log=log)
    doc = qc_report(judge, stem, audio, total, presets, log=log)
    doc["render_s"] = round(time.time() - t_start, 1)
    doc["qc_pass"] = {"step_s": QC_GATE_STEP_S, "mode": "canonical_replay"}
    (stem.parent / f"{stem.name}.episode_qc.json").write_text(json.dumps(doc, indent=1))
    log(f"[6/6] done {out_mp4} · camera {'PASS' if doc['camera_passed'] else 'FAIL'} · "
        f"labels {'PASS' if doc['label_gates']['pass'] else 'FAIL'} · "
        f"banding BI {doc['banding']['bi_max']} ({doc['banding']['status']}) · "
        f"generic tags {'PASS' if doc['generic_tags']['pass'] else 'FAIL'}")
    if doc["label_gates"]["violations"]:
        log("   label gate violations: " + "; ".join(doc["label_gates"]["violations"]))
    if not doc["generic_tags"].get("pass"):
        # P1-C: the summary must name the tag, not only say FAIL (the detail block in qc_report
        # already printed the painted run; this repeats the shortest form next to the verdict).
        for bad in (doc["generic_tags"].get("violations") or [])[:4]:
            log(f"   generic tag fail: {bad.get('text')!r} t0={bad.get('t0')}s "
                f"hold={bad.get('hold_s')}s reason={bad.get('reason')}")
    return doc


def run_qc_only(spec_path: Path, out_mp4: Path, plates_dir: Path, work_dir: Path,
                step_s: float = QC_GATE_STEP_S, log=print) -> dict:
    """QC sidecars (camera/border/banding/text/asset/bot gates) without writing a video."""
    renderer = _new_renderer(spec_path, plates_dir, work_dir)
    spec = renderer.spec
    presets = json.loads((HERE / "geoglobetales_presets.json").read_text())
    out_mp4 = Path(out_mp4)
    stem = out_mp4.with_suffix("")
    audio = work_dir / "audio_mix.wav"
    total = float(renderer.duration)
    # Replay the episode at the canonical gate cadence to populate the per-frame records the
    # gates measure (text dwell, tracer bands, hull position, asset heading). Frames are
    # discarded; the same replay is what a rendered episode uses (see gate_replay).
    gate_replay(renderer, step_s, log=log)
    return qc_report(renderer, stem, audio, total, presets, log=log)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Render one episode from a spec file.")
    ap.add_argument("--spec", type=Path, required=True)
    ap.add_argument("--out-mp4", type=Path, default=None)
    ap.add_argument("--plates-dir", type=Path, default=HERE / "batch_out" / "plates")
    ap.add_argument("--work-dir", type=Path, default=None)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--check", action="store_true", help="validate the spec and exit")
    ap.add_argument("--no-qc", action="store_true", help="skip the QC sidecars (chunked renders)")
    ap.add_argument("--qc-step", type=float, default=0.2,
                    help="frame step for the QC-only replay (s)")
    ap.add_argument("--qc-only", action="store_true",
                    help="re-run the QC sidecars (incl. bot-request gates) on an existing spec, no frames")
    ap.add_argument("--from-s", type=float, default=0.0)
    ap.add_argument("--to-s", type=float, default=0.0)
    ap.add_argument("--preset", default="veryfast",
                    help="x264 preset (default veryfast; what every earlier render used)")
    ap.add_argument("--crf", type=int, default=19,
                    help="x264 CRF (default 19)")
    ap.add_argument("--audit-fps", type=float, default=0.0,
                    help="QC audit only: draw the timeline at this sample rate, write no video")
    ap.add_argument("--dump", type=Path, default=None,
                    help="merge this run's label/region traces into a JSON (chunked QC)")
    args = ap.parse_args(argv)
    if args.check:
        problems = check_spec(args.spec)
        print("OK" if not problems else "\n".join(problems))
        return 0 if not problems else 2
    spec = load_spec(args.spec)
    out = args.out_mp4 or (GE.out_dir() / f"{spec['id']}.mp4")
    work = args.work_dir or (GE.work_dir("flipcut_episode") / spec["id"])
    if args.qc_only:
        doc = run_qc_only(args.spec, out, args.plates_dir, work, step_s=args.qc_step)
    else:
        doc = render(args.spec, out, args.plates_dir, work, dry_run=args.dry_run,
                     from_s=args.from_s, to_s=args.to_s, preset=args.preset, crf=args.crf,
                     qc=not args.no_qc, audit_fps=args.audit_fps, dump=args.dump)
    print(json.dumps({k: doc[k] for k in doc if k in ("spec", "duration_s", "camera_passed")}, ensure_ascii=False))
    return 0 if doc.get("passed", doc.get("camera_passed", True)) else 1


if __name__ == "__main__":
    sys.exit(main())
