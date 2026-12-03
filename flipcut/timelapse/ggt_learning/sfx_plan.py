"""One sound per visible event — the reference's SFX-to-picture pairing, in one plan.

The mix used to place a single generic whoosh at every beat start and a thud for a number, so a
zoom-through, a card entrance or a ring had no sound at all. ``ggt_template/v2core/sfx.py``
already models what the reference bank pairs with each event (its header table: camera burst ->
whoosh, overlay entry -> popb/stamp, number -> popb, inset -> stamp, magnifier -> whoosh) with a
per-kind gain relative to the voice. This module brings that table to this engine, driven by what
is *actually drawn*: the plan's own shot changes and the ops the spec draws, each at its own
appear time. A QCs and a human can read ``sfx_plan.json`` next to the frames.

Sounds are the engine's own synthesised bank (whoosh / thud / tick_pop, licence-free), so nothing
new enters the asset tree.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

# kind -> (synth sound, dB relative to the voice RMS). Gains follow ggt_template/v2core/sfx.py
# (KIND_SFX): cut/zoom_through near the whoosh gain there, overlay entries a little under it,
# labels quietest, so a busy beat cannot turn into a machine gun.
KIND = {
    "open": ("whoosh", -13.0),
    "cut": ("whoosh", -14.0),
    "zoom_through": ("whoosh", -15.0),
    "number": ("thud", -16.5),
    "strike": ("thud", -14.0),
    "photo_card": ("thud", -17.0),
    "inset": ("stamp" if False else "thud", -19.5),
    "ring_magnifier": ("whoosh", -19.0),
    "ring": ("thud", -23.0),
    "pin": ("tick_pop", -24.0),
    "label": ("tick_pop", -27.0),
    "route": ("whoosh", -25.0),
}

MIN_GAP_S = 0.085
# A run of shot changes inside half a second reads as *one* camera gesture, not five whooshes:
# the cadence pass can put cuts 0.2 s apart inside a pull-out, and five whooshes there sound
# like a machine gun (measured: red_sea's opening had 7 in 2 s before this).
ZOOM_MERGE_S = 0.55          # two hits closer than this read as one (v2core/sfx.py MIN_GAP)
BURST_WINDOW_S = 3.0
BURST_MAX = 7              # hits allowed in any 3 s window; the quietest are dropped


def _op_event_times(spec: dict, timing: dict) -> list[dict]:
    bs = [float(v) for v in timing["beat_starts"]]
    be = [float(v) for v in timing["beat_ends"]]
    out: list[dict] = []
    for i, beat in enumerate(spec["beats"]):
        t0 = bs[i]
        dur = max(1e-3, be[i] - t0)
        for op in beat.get("ops") or []:
            kind = str(op.get("op"))
            if kind == "number":
                at = op.get("at_frac")
                t = t0 + (float(at) * dur if at is not None else 0.0)
                out.append({"t": t, "kind": "number", "why": f"{beat['id']}:number"})
            elif kind in ("photo_card", "inset", "ring_magnifier"):
                at = float(op.get("at_frac", 0.0))
                out.append({"t": t0 + at * dur, "kind": kind, "why": f"{beat['id']}:{kind}"})
            elif kind in ("pin", "dot", "ring", "glow_pin", "chokepoint_ring", "micro_flag"):
                at = op.get("at_frac")
                if at is None:
                    continue
                out.append({"t": t0 + float(at) * dur, "kind": "ring" if "ring" in kind else "pin",
                            "why": f"{beat['id']}:{kind}"})
            elif kind == "label":
                at = op.get("at_frac")
                if at is None:
                    continue
                out.append({"t": t0 + float(at) * dur, "kind": "label", "why": f"{beat['id']}:label"})
            elif kind == "route":
                out.append({"t": t0 + float(op.get("draw_frac", 0.0)) * dur if op.get("draw_frac") else t0,
                            "kind": "route", "why": f"{beat['id']}:route"})
            elif kind == "strikes":
                from_t = float(op.get("from", 1.0))
                step = float(op.get("step", 0.45))
                n = len((spec.get("geo", {}).get("strikes") or {}).get("targets") or [])
                for k in range(n):
                    out.append({"t": t0 + from_t + k * step, "kind": "strike",
                                "why": f"{beat['id']}:strike{k + 1}"})
    return out


def _shot_events(plan) -> list[dict]:
    if plan is None:
        return []
    try:
        import shot_planner as SP
        times = SP.shots(plan)
    except Exception:  # noqa: BLE001 - a missing plan must never break the mix
        return []
    out = []
    for t in times:
        if float(t) <= 0.02:
            continue
        out.append({"t": float(t), "kind": "zoom_through", "why": "shot:zoom_through"})
    return out


def _merge_runs(events: list[dict], kind: str, window_s: float) -> list[dict]:
    """Collapse runs of one kind closer than ``window_s`` into the first hit of the run."""
    out: list[dict] = []
    for e in events:
        if (out and e["kind"] == kind and out[-1]["kind"] == kind
                and float(e["t"]) - float(out[-1]["t"]) < window_s):
            continue
        out.append(e)
    return out


def _merge(events: list[dict]) -> list[dict]:
    """One hit per MIN_GAP window (the loudest wins), then thin any 3 s burst."""
    events = sorted(events, key=lambda e: float(e["t"]))
    merged: list[dict] = []
    for e in events:
        if merged and abs(float(e["t"]) - float(merged[-1]["t"])) < MIN_GAP_S:
            if KIND[e["kind"]][1] > KIND[merged[-1]["kind"]][1]:
                merged[-1] = e
            continue
        merged.append(e)
    merged = _merge_runs(merged, "zoom_through", ZOOM_MERGE_S)
    # burst thinning: keep the loudest BURST_MAX hits of any rolling window
    out: list[dict] = []
    for e in merged:
        out.append(e)
        window = [x for x in out if float(e["t"]) - float(x["t"]) < BURST_WINDOW_S]
        if len(window) > BURST_MAX:
            quietest = min(window, key=lambda x: KIND[x["kind"]][1])
            out.remove(quietest)
    return out


def plan_sfx(spec: dict, timing: dict, plan=None) -> list[dict]:
    events = [{"t": 0.05, "kind": "open", "why": "episode:open"}]
    events += _shot_events(plan)
    events += _op_event_times(spec, timing)
    out = _merge(events)
    for e in out:
        e["t"] = round(float(e["t"]), 3)
        e["sound"], e["db"] = KIND[e["kind"]]
    return out


def write_plan(events: list[dict], path: Path) -> Path:
    path.write_text(json.dumps({"schema": "flipcut.sfx_plan/1.0",
                                "min_gap_s": MIN_GAP_S, "events": events}, ensure_ascii=False, indent=1))
    return path
