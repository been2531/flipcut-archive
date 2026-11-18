"""Frame-by-frame dwell audit for the whole 0-83 s timeline.

For every frame (30 fps) this replays the *actual* layout pass the renderer runs
(`comp.collect` -> `comp.layout`) and records, per element, whether it was drawn,
when it first/last appeared, how long it stayed on screen and why it was missing
on frames where its own window was open.

It renders no plate and no pixels — only the geometry the text goes through — so
the whole 83 s is measurable in seconds, and the numbers describe what the
compositor really does rather than what the timeline asks for. `qc_v2` calls
`measure()` for its TEXT_DWELL gate; the CLI writes the Before/After report.

    python3 dwell_audit.py --run before          # -> out/dwell_audit_before.json
    python3 dwell_audit.py --combine             # -> out/dwell_audit_83s.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import comp
import episode
import gv2
import render_v2

ROOT = Path(__file__).resolve().parent
OUT = episode.out_dir()
FPS = 30


def key_of(story):
    m = {}
    for b in story["beats"]:
        for oi, ov in enumerate(b.get("overlays") or []):
            m[id(ov)] = f"{b['id']}#{oi:02d}"
    return m


def measure(story=None, tl=None, cam=None, fa=0, fb=None):
    """Replay the layout over [fa, fb) frames and return the dwell report."""
    if story is None:
        story, tl = render_v2.load()
    if cam is None:
        cam = render_v2.build_camera(story, tl)
    comp.ensure_plan(story, tl, cam)
    keys = key_of(story)
    meta = {}
    for bi, b in enumerate(story["beats"]):
        tb = tl["beats"][bi]
        for oi, ov in enumerate(b.get("overlays") or []):
            if ov.get("_culled"):
                continue                    # the compiler took it off the map
            k = f"{b['id']}#{oi:02d}"
            a0, b0 = comp._frames_of(ov, tb)
            meta[k] = {"beat": b["id"], "kind": ov["kind"], "text": (ov.get("text") or ""),
                       "win": [round(a0, 3), None if b0 is None else round(b0, 3)],
                       "beat_span": [round(tb["t0"], 3), round(tb["t1"], 3)]}
    n_frames = int(round(tl["total"] * FPS)) + 30
    if fb is not None:
        n_frames = min(n_frames, fb)
    seen = {}
    cues = comp.caption_cues(tl)
    cue_state = {i: {"n": 0, "first": None, "last": None} for i in range(len(cues))}
    for i in range(fa, n_frames):
        t = i / FPS
        c = cam.at(t)
        items = comp.collect(story, tl, c, t)
        comp.layout(items, c, t)
        for it in items:
            k = keys[id(it["ov"])]
            st = seen.setdefault(k, {"n": 0, "first": None, "last": None, "why": {}})
            ov, (a0, b0) = it["ov"], it["win"]
            if "box" not in it:
                if ov["kind"] == "flash":
                    st["n"] += 1
                    st["first"] = t if st["first"] is None else st["first"]
                    st["last"] = t
                    continue
                why = it.get("drop_reason") or "dropped"
                st["why"][why] = st["why"].get(why, 0) + 1
                continue
            al = 1.0
            if b0 is not None and b0 - t < 0.18:
                al = max(0.0, (b0 - t) / 0.18)
            if al > 0.02:
                st["n"] += 1
                st["first"] = t if st["first"] is None else st["first"]
                st["last"] = t
            else:
                st["why"]["alpha"] = st["why"].get("alpha", 0) + 1
        q = comp.active_cue(tl, t)
        if q is not None:
            idx = cues.index(q)
            cs = cue_state[idx]
            cs["n"] += 1
            cs["first"] = t if cs["first"] is None else cs["first"]
            cs["last"] = t

    els = []
    for k, m in meta.items():
        st = seen.get(k, {"n": 0, "first": None, "last": None, "why": {"never": 1}})
        win = m["win"][1] - m["win"][0] if m["win"][1] else None
        lim = comp.MIN_DWELL.get(m["kind"])
        els.append({"key": k, "beat": m["beat"], "kind": m["kind"], "text": m["text"],
                    "window_s": None if win is None else round(win, 3),
                    "visible_s": round(st["n"] / FPS, 3),
                    "first_visible_s": st["first"], "last_visible_s": st["last"],
                    "missing_frames": st["why"],
                    "limit_s": lim,
                    "under_min": bool(lim and st["n"] / FPS < lim - 1e-6)})
    caps = []
    for i, q in enumerate(cues):
        cs = cue_state[i]
        dur = q["t1"] - q["t0"]
        caps.append({"key": f"cap{i:02d}", "kind": "caption", "text": q["cap"],
                     "cue_s": round(dur, 3), "visible_s": round(cs["n"] / FPS, 3),
                     "first_visible_s": cs["first"], "last_visible_s": cs["last"],
                     "merged": q["merged"], "limit_s": comp.MIN_CAP,
                     "under_min": cs["n"] / FPS < comp.MIN_CAP - 1e-6})
    vis_over = [e["visible_s"] for e in els if e["visible_s"] > 0]
    vis_cap = [e["visible_s"] for e in caps]
    doc = {
        "frames": n_frames - fa, "fps": FPS,
        "duration_s": round((n_frames - fa) / FPS, 2),
        "thresholds": {"caption_s": comp.MIN_CAP, "overlay_s": comp.MIN_DWELL},
        "overlays": len(els),
        "overlays_invisible": [e for e in els if e["visible_s"] == 0],
        "overlays_under_min": sorted([e for e in els if e["under_min"]],
                                     key=lambda e: e["visible_s"]),
        "captions": len(caps),
        "captions_under_min": sorted([e for e in caps if e["under_min"]],
                                     key=lambda e: e["visible_s"]),
        "elements": sorted(els, key=lambda e: e["visible_s"]),
        "caption_cues": sorted(caps, key=lambda e: e["visible_s"]),
    }
    doc["stats"] = {
        "overlay_count": len(els),
        "overlay_min": min(vis_over) if vis_over else 0.0,
        "overlay_p10": pct(vis_over, 10), "overlay_median": pct(vis_over, 50),
        "overlay_mean": round(sum(vis_over) / len(vis_over), 3) if vis_over else 0.0,
        "caption_count": len(caps),
        "caption_min": min(vis_cap) if vis_cap else 0.0,
        "caption_p10": pct(vis_cap, 10), "caption_median": pct(vis_cap, 50),
        "caption_mean": round(sum(vis_cap) / len(vis_cap), 3) if vis_cap else 0.0,
        "overlays_invisible": len(doc["overlays_invisible"]),
        "overlays_under_min": len(doc["overlays_under_min"]),
        "captions_under_min": len(doc["captions_under_min"]),
    }
    return doc


def pct(v, p):
    if not v:
        return 0.0
    v = sorted(v)
    k = (len(v) - 1) * p / 100
    lo, hi = int(k), min(len(v) - 1, int(k) + 1)
    return round(v[lo] + (v[hi] - v[lo]) * (k - lo), 3)


def report(doc, label):
    (OUT / f"dwell_audit_{label}.json").write_text(
        json.dumps(doc, indent=1, ensure_ascii=False))
    print(json.dumps({"label": label, **doc["stats"]}, indent=1, ensure_ascii=False))
    for e in doc["overlays_under_min"][:25]:
        print("  OV ", e["kind"], repr(e["text"])[:26], "vis", e["visible_s"],
              "win", e["window_s"], e["beat"], e["missing_frames"])
    for e in doc["captions_under_min"][:25]:
        print("  CAP", repr(e["text"])[:26], "vis", e["visible_s"], "cue", e["cue_s"])


def _pick(e, keys):
    return {k: e.get(k) for k in keys if k in e}


def combine():
    b = json.loads((OUT / "dwell_audit_before.json").read_text())
    a = json.loads((OUT / "dwell_audit_after.json").read_text())
    OV = ("key", "kind", "text", "window_s", "visible_s", "missing_frames")
    CAP = ("key", "text", "cue_s", "visible_s")

    def side(d, labels):
        stats = d["stats"]
        stats["overlays_invisible"] = stats.get("overlays_invisible") or (
            len(d["overlays_invisible"]) if isinstance(d.get("overlays_invisible"), list)
            else d.get("overlays_invisible"))
        return {
            "stats": stats,
            "overlays_under_min": [_pick(e, OV) for e in d["overlays_under_min"]],
            "captions_under_min": [_pick(e, CAP) for e in d["captions_under_min"]],
            "shortest_overlays": [_pick(e, OV) for e in d.get("elements", [])][:15],
            "shortest_captions": [_pick(e, CAP) for e in
                                  d.get("caption_cues") or d.get("captions_under_min", [])][:15],
            "invisible": [e if isinstance(e, str) else _pick(e, OV)
                          for e in (d.get("overlays_invisible")
                                    if isinstance(d.get("overlays_invisible"), list) else [])][:12],
        }

    doc = {
        "timeline": "0.00-83.00 s, 30 fps, full layout replay",
        "method": "comp.collect() + comp.layout() replayed per frame (no pixels); an element counts "
                  "as visible only while it has a placed box and alpha > 0.02",
        "thresholds": a["thresholds"],
        "before": side(b, "before"),
        "after": side(a, "after"),
        "full": {"before": (b.get("elements", []) + b.get("caption_cues", [])),
                 "after": (a.get("elements", []) + a.get("caption_cues", []))},
    }
    (OUT / "dwell_audit_83s.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False))
    print("wrote out/dwell_audit_83s.json")
    print(json.dumps({"before": doc["before"]["stats"], "after": doc["after"]["stats"]},
                     indent=1, ensure_ascii=False))


if __name__ == "__main__":
    if sys.argv[1] == "--run":
        report(measure(), sys.argv[2])
    elif sys.argv[1] == "--combine":
        combine()
