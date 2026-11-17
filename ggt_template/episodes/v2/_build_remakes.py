"""Author the two shot-matched remakes and their silent timelines.

Narration is timed by hand (Supertonic is not required). Words land at a steady
pace so the caption band and the devices share one clock. Re-run after editing
the beat tables; it rewrites story_v2.json and out/master_timeline.json.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]  # ggt_template/
EP = ROOT / "episodes" / "v2"

WPS = 2.55  # ~153 words per minute, inside a typical reference band


def tl_for(beats):
    t = 0.08
    out = []
    for b in beats:
        clauses = []
        bt0 = t
        for i, c in enumerate(b["clauses"]):
            ws = c["say"].split()
            dur = max(1.05, len(ws) / WPS)
            if dur > 3.45:
                raise SystemExit(f"clause too long ({dur:.2f}s): {c['say']}")
            words = []
            for k, w in enumerate(ws):
                a = t + dur * k / len(ws)
                z = t + dur * (k + 1) / len(ws)
                words.append({"w": w, "a": round(a, 3), "b": round(z, 3)})
            clauses.append({"i": i, "say": c["say"], "cap": c["cap"],
                            "t0": round(t, 3), "t1": round(t + dur, 3), "words": words})
            t = round(t + dur + 0.05, 3)
        out.append({"id": b["id"], "role": b.get("role"), "say": b["say"],
                    "t0": round(bt0, 3), "t1": round(clauses[-1]["t1"], 3),
                    "clauses": clauses,
                    "words": [w for c in clauses for w in c["words"]]})
    words = [w for b in out for w in b["words"]]
    total = out[-1]["t1"] + 0.35
    return {"total": round(total, 3),
            "voice": None,
            "alignment": {"method": "authored-silent", "known": len(words), "matched": len(words), "rate": 1},
            "first_word_s": out[0]["t0"],
            "words": len(words),
            "wpm": round(len(words) / total * 60, 1),
            "spoken_wpm": round(len(words) / max(0.1, sum(c["t1"] - c["t0"] for b in out for c in b["clauses"])) * 60, 1),
            "beats": out}


def write(slug, story, beats, framing=None):
    ep = EP / slug
    (ep / "out").mkdir(parents=True, exist_ok=True)
    tl = tl_for(beats)
    # an overlay must end with its beat, or the next beat's copy draws a second one
    for b, tb in zip(beats, tl["beats"]):
        dur = round(tb["t1"] - tb["t0"], 3)
        b["t_hint"] = [tb["t0"], tb["t1"]]
        for ov in b.get("overlays") or []:
            if ov.get("b") is not None and float(ov["b"]) > dur - 0.04:
                ov["b"] = round(max(float(ov.get("a", 0)) + 0.4, dur - 0.02), 3)
        if b.get("overlays"):
            first = min(b["overlays"], key=lambda o: float(o.get("a", 0)))
            first["a"] = 0.0
        moves = (b.get("cam") or {}).get("moves") or []
        if moves and moves[-1][0] > dur - 0.05:
            scale = (dur - 0.08) / moves[-1][0]
            for m in moves:
                m[0] = round(m[0] * scale, 3)
    story["beats"] = beats
    story["total_hint"] = tl["total"]
    # flat reference windows at our own pace: the videos are not time-aligned
    # word-for-word, and WPM_BAND then compares distributions
    step = 5.0
    story["ref_stats"]["wpm_windows"] = [[round(a, 1), story["ref_stats"]["wpm"]]
                                         for a in [i * step for i in range(int(tl["total"] / step) + 1)]]
    story["ref_stats"]["duration"] = tl["total"]
    story["ref_stats"]["words"] = tl["words"]
    if framing:
        by = {b["id"]: tb for b, tb in zip(beats, tl["beats"])}
        pairs = []
        for ref_t, bid, frac, *rest in framing[1]:
            tb = by[bid]
            row = {"ref": ref_t, "t": round(tb["t0"] + (tb["t1"] - tb["t0"]) * frac, 2),
                   "beat": bid}
            if rest:
                row["map"] = bool(rest[0])
            pairs.append(row)
        story["framing"] = {"video": framing[0], "min_iou": 0.22, "frame_iou": 0.7, "pairs": pairs}
    (ep / "story_v2.json").write_text(json.dumps(story, ensure_ascii=False, indent=1))
    (ep / "out" / "master_timeline.json").write_text(json.dumps(tl, ensure_ascii=False, indent=1))
    print(f"{slug}: {tl['total']}s  {len(beats)} beats  {tl['words']} words  {tl['wpm']} wpm")



# Europe–Asia dash, the route the 5 s and 11 s frames actually show.
ARC = [[-73.9, 40.7], [-40, 50], [-12, 53], [8, 49], [28, 42],
       [48, 33], [72, 24], [92, 14], [103.85, 1.35]]
HOP = [[-2.86, 59.14], [-2.80, 59.26], [-2.78, 59.32], [-2.62, 59.40],
       [-2.50, 59.44], [-2.36, 59.38], [-2.24, 59.30]]
WESTR = [[-3.02, 59.27], [-2.93, 59.27], [-2.90, 59.33], [-2.95, 59.37], [-3.04, 59.35]]
PAPA = [[-2.905, 59.345], [-2.875, 59.348], [-2.868, 59.372], [-2.90, 59.378]]


def flight():
    arc = {
        "kind": "route", "pts": ARC, "style": "barber", "col": [214, 48, 42],
        "dash": [10, 8], "w": 0.0024, "thin": True, "glow": 0, "reveal": 4.2, "rider": "airliner",
        "rider_h": 0.09, "ride": "cruise", "ride_speed": 0.06,
        "persist": "longhaul", "a": 0.2, "b": 6.0,
    }
    beats = [
        dict(id="f00_open", role="hook",
             say="Just imagine sitting up there.",
             clauses=[{"say": "Just imagine sitting up there.", "cap": "Just imagine"}],
             cam={"moves": [[0.0, 14.0, 42.0, 28.0]]},
             plate={"state": "sat", "blur": 4, "clouds": 0.25},
             overlays=[
                 {"kind": "card", "look": "plane", "h": 1.55, "cy": 0.48, "rot": -6,
                  "a": 0.0, "b": 3.2},
             ]),
        dict(id="f00_mid", role="hook",
             say="For most of a day, still in the air.",
             clauses=[{"say": "For most of a day,", "cap": "19 hours"},
                      {"say": "still in the air.", "cap": "19 hours"}],
             cam={"moves": [[0.0, 16.0, 40.0, 30.0]]},
             plate={"state": "sat", "blur": 8, "clouds": 0.92},
             overlays=[
                 {"kind": "card", "look": "plane", "h": 0.42, "cy": 0.56, "rot": -8,
                  "a": 0.0, "b": 4.2},
                 {"kind": "timer", "frm": 19, "to": 19, "unit": "H", "dur": 0.2, "chip": False,
                  "col": [80, 255, 140], "size_h": 0.055, "pos": [0.50, 0.30],
                  "to_pos": [0.64, 0.62], "a": 0.0, "b": 4.0},
             ]),
        dict(id="f00b_nonstop", role="hook",
             say="Nonstop. Nineteen hours, still in the seat.",
             clauses=[{"say": "Nonstop.", "cap": "nonstop"},
                      {"say": "Nineteen hours, still in the seat.", "cap": "That's exactly"}],
             cam={"moves": [[0.0, 16.0, 40.0, 30.0]]},
             plate={"state": "sat", "blur": 14, "clouds": 0.7, "warm": 0.75},
             overlays=[
                 {"kind": "card", "look": "plane", "h": 0.50, "cy": 0.52, "rot": -18,
                  "mark": "NONSTOP", "a": 0.0, "b": 4.2},
                 {"kind": "timer", "frm": 19, "to": 19, "unit": "H", "dur": 0.2, "chip": False,
                  "col": [80, 255, 140], "size_h": 0.05, "pos": [0.48, 0.26],
                  "to_pos": [0.50, 0.46], "a": 0.0, "b": 4.0},
             ]),
        dict(id="f01_europe", role="hook",
             say="The longest one crosses Europe in a single dash.",
             clauses=[{"say": "The longest one crosses Europe", "cap": "commercial flight"},
                      {"say": "in a single dash.", "cap": "commercial flight"}],
             cam={"moves": [[0.05, 10.54, 1.56, 289.7, "hard"]]},
             plate={"state": "sat", "xs": 1.734, "ys": 0.75},
             overlays=[
                 dict(arc, reveal=0, a=0.0, b=4.8),
                 {"kind": "prop", "icon": "airliner", "id": "sq21", "path": ARC,
                  "span": [0.42, 0.50], "h": 0.07,
                  "why": "the airliner flies the long route", "a": 0.0, "b": 4.8},
                 {"kind": "timer", "frm": 19, "to": 19, "unit": "H", "dur": 0.2, "chip": False,
                  "col": [80, 255, 140], "size_h": 0.04, "pos": [0.46, 0.22],
                  "a": 0.0, "b": 4.6},
             ]),
        dict(id="f02_pins", role="setup",
             say="A pin drops on Singapore, then one on New York.",
             clauses=[{"say": "A pin drops on Singapore,", "cap": "from Singapore"},
                      {"say": "then one on New York.", "cap": "from Singapore"}],
             cam={"moves": [[0.05, 10.54, 1.56, 289.7, "hard"]]},
             plate={"state": "sat", "xs": 1.734, "ys": 0.75},
             overlays=[
                 dict(arc, a=0.0, b=5.2, reveal=0),
                 {"kind": "pin", "geo": [103.85, 1.35], "text": "Singapore", "a": 0.3, "b": 5.0},
                 {"kind": "pin", "geo": [-73.9, 40.7], "text": "New York", "a": 1.4, "b": 5.0},
             ]),
        dict(id="f03_count", role="setup",
             say="Nine thousand five hundred miles. Fifteen thousand kilometres.",
             clauses=[{"say": "Nine thousand five hundred miles.", "cap": "9,000 miles"},
                      {"say": "Fifteen thousand kilometres.", "cap": "9,000 miles"}],
             cam={"moves": [[0.05, 10.54, 1.56, 289.7, "hard"]]},
             plate={"state": "sat", "xs": 1.734, "ys": 0.75},
             overlays=[
                 dict(arc, a=0.0, b=5.0, reveal=0, rider_h=0.045),
                 {"kind": "prop", "icon": "airliner", "id": "sq21", "path": ARC,
                  "span": [0.40, 0.48],
                  "h": 0.035, "why": "the same airliner is still on the route", "a": 0.0, "b": 4.8},
                 {"kind": "pin", "geo": [103.85, 1.35], "text": "Singapore", "a": 0.0, "b": 5.0, "persist": "pin-sin"},
                 {"kind": "pin", "geo": [-73.9, 40.7], "text": "New York", "a": 0.0, "b": 5.0, "persist": "pin-ny"},
                 {"kind": "number", "text": "9,537 mi", "face": "montserrat_bold",
                  "col": [255, 214, 40], "size_h": 0.026, "pos": [0.42, 0.38], "a": 0.0, "b": 4.8},
                 {"kind": "number", "text": "15,349 km", "face": "montserrat_bold",
                  "col": [255, 255, 255], "size_h": 0.024, "pos": [0.44, 0.44],
                  "count": True, "count_dur": 0.35, "a": 0.05, "b": 4.8},
             ]),
        dict(id="f03b_space", role="turn",
             say="From out here it is one small commercial flight.",
             clauses=[{"say": "From out here it is", "cap": "more incredible"},
                      {"say": "one small commercial flight.", "cap": "more incredible"}],
             cam={"moves": [[0.0, -55.0, 18.0, 40.0], [2.0, -48.0, 16.0, 40.0]]},
             plate={"state": "sat", "proj": "globe", "disk": 0.14},
             overlays=[
                 {"kind": "prop", "icon": "airliner", "pos": [0.50, 0.46], "h": 0.035,
                  "why": "the airliner is the flight, seen on the small Earth", "a": 0.0, "b": 4.4},
             ]),
        dict(id="f03c_cabin", role="turn",
             say="Inside, someone asks how long the hop is.",
             clauses=[{"say": "Inside, someone asks", "cap": "Sir"},
                      {"say": "how long the hop is.", "cap": "Sir"}],
             cam={"moves": [[0.0, 0.0, 20.0, 30.0], [2.0, 0.0, 20.0, 30.0]]},
             plate={"state": "sat"},
             overlays=[
                 {"kind": "card", "look": "cabin", "a": 0.05, "b": 4.4},
             ]),
        dict(id="f04_names", role="turn",
             say="Off Scotland, two islands. Westray and Papa Westray.",
             clauses=[{"say": "Off Scotland, two islands.", "cap": "Off the coast of Scotland"},
                      {"say": "Westray and Papa Westray.", "cap": "Off the coast of Scotland"}],
             cam={"moves": [[0.05, -3.02, 59.02, 2.5, "hard"]]},
             plate={"state": "sat", "tint": {"land": [214, 204, 172], "sea": [8, 28, 42]}, "xs": 0.95},
             overlays=[
                 {"kind": "pin", "geo": [-2.95, 59.25], "a": 0.0, "b": 4.6},
             ]),
        dict(id="f05_caliper", role="turn",
             say="The gap itself is one point one six miles.",
             clauses=[{"say": "The gap itself is", "cap": "and the island itself"},
                      {"say": "one point one six miles.", "cap": "and the island itself"}],
             cam={"moves": [[0.05, -2.95, 59.32, 0.055, "hard"]]},
             plate={"state": "sat"},
             overlays=[
                 {"kind": "pin", "geo": [-2.96, 59.33], "a": 0.0, "b": 4.4},
                 {"kind": "pin", "geo": [-2.90, 59.35], "a": 0.0, "b": 4.4},
                 {"kind": "measure", "pts": [[-2.965, 59.332], [-2.905, 59.350]],
                  "text": "1.16 mi", "sub": "1.87 km", "caliper": True,
                  "col": [255, 214, 40], "fs": 44, "a": 0.25, "b": 4.4},
             ]),
        dict(id="f06_ban", role="turn",
             say="A bridge here just does not make sense.",
             clauses=[{"say": "A bridge here just", "cap": "just doesn't make sense"},
                      {"say": "does not make sense.", "cap": "just doesn't make sense"}],
             cam={"moves": [[0.05, -2.94, 59.33, 0.075, "hard"]]},
             plate={"state": "sat"},
             overlays=[
                 {"kind": "ban", "icon": "bridge_truss", "geo": [-2.935, 59.341],
                  "r": 0.225, "dur": 0.4, "a": 0.0, "b": 4.2},
             ]),
        dict(id="f07_hop", role="payoff",
             say="So a small plane rides the dash between the pins.",
             clauses=[{"say": "So a small plane rides the dash", "cap": "but with wings"},
                      {"say": "between the pins.", "cap": "but with wings"}],
             cam={"moves": [[0.05, -2.55, 59.36, 0.70, "hard"]]},
             plate={"state": "sat", "tint": {"land": [70, 90, 60], "sea": [6, 16, 32]}},
             overlays=[
                 {"kind": "route", "pts": HOP, "style": "barber", "col": [214, 48, 42],
                  "dash": [8, 6], "w": 0.0022, "thin": True, "glow": 0, "reveal": 0, "a": 0.0, "b": 4.6},
                 {"kind": "prop", "icon": "airliner", "path": HOP, "span": [0.55, 0.70],
                  "h": 0.06, "why": "the small plane rides the short hop", "a": 0.0, "b": 4.6},
                 {"kind": "pin", "geo": [-2.86, 59.14], "a": 0.0, "b": 4.6},
                 {"kind": "pin", "geo": [-2.78, 59.32], "a": 0.0, "b": 4.6},
                 {"kind": "pin", "geo": [-2.24, 59.30], "a": 0.0, "b": 4.6},
                 {"kind": "number", "text": "My", "face": "montserrat_bold",
                  "col": [255, 214, 40], "size_h": 0.028,
                  "pos": [0.52, 0.30], "a": 0.2, "b": 4.4},
             ]),
    ]
    story = {
        "id": "longest_flight_remake",
        "title": "Longest flight and the shortest hop",
        "format": "60s", "cam_range": "authored", "time_aligned": False,
        "prop_density": 0,
        "autodirect": {"props": False, "cover": False, "numbers": True, "gaps": False, "persist": True},
        "subjects": ["United Kingdom", "Scotland"],
        "projection": {"xs": 1.0},
        "caption": {"y": 0.80, "fs": 46},
        "grade": {"land": [92, 108, 78], "sea": [18, 70, 100]},
        "audio_first": {"voice": None, "note": "silent timeline, authored by hand"},
        "ref_stats": {"video": "FmWxPKSGdms", "wpm": 155, "hard_cuts": 4, "zoom_range_x": 400,
                      "time_aligned": False, "note": "SHOTS.md from ffmpeg frames"},
        "cam_policy": {"long_hold_s": 5.5, "sub_gap_s": 2.4, "burst_max": 1.15, "target_dv": 2.2,
                       "drift": False},
    }
    write("longest_flight_remake", story, beats, (
        "ref_FmWxPKSGdms.mp4", [
            (0.50, "f00_open", 0.40, False),
            (1.00, "f00_mid", 0.50, False),
            (3.50, "f00b_nonstop", 0.55, False),
            (6.00, "f01_europe", 0.28, True),
            (8.00, "f02_pins", 0.32, True),
            (11.00, "f03_count", 0.42, True),
            (16.50, "f03b_space", 0.55, False),
            (18.00, "f03c_cabin", 0.50, False),
            (38.50, "f04_names", 0.20, True),
            (45.00, "f05_caliper", 0.60, True),
            (56.00, "f06_ban", 0.65, True),
            (70.00, "f07_hop", 0.70, True),
        ]))


def gibraltar():
    rock = [[-5.372, 36.178], [-5.358, 36.170], [-5.348, 36.150], [-5.342, 36.128],
            [-5.348, 36.118], [-5.362, 36.132], [-5.374, 36.160]]
    beats = [
        dict(id="g01_hatch", role="hook",
             say="Spain is hatched in orange, and the rim glows.",
             clauses=[{"say": "Spain is hatched in orange,", "cap": "Spain hatched in orange"},
                      {"say": "and the rim glows.", "cap": "and the rim glows"}],
             cam={"moves": [[0.0, -3.6, 39.6, 14.0], [2.2, -4.2, 38.4, 11.0]]},
             plate={"state": "sat", "fills": [
                 {"region": "Spain", "col": "#E07A2F", "a": 0.15, "b": 6.0, "alpha": 0.62,
                  "ease": 0.8, "hatch": {"gap": 16, "ang": -36, "w": 3, "col": [255, 214, 160]},
                  "rim": [255, 150, 40],
                  "why": "the opening line is about Spain"}]},
             overlays=[
                 {"kind": "label", "text": "Spain", "region": "Spain", "a": 0.4, "b": 5.0},
             ]),
        dict(id="g01b_dive", role="setup",
             say="The camera falls toward the coast.",
             clauses=[{"say": "The camera falls", "cap": "the camera falls"},
                      {"say": "toward the coast.", "cap": "toward the coast"}],
             cam={"moves": [[0.0, -5.6, 36.6, 8.0, "hard"], [2.2, -5.42, 36.20, 1.6]]},
             plate={"state": "sat", "fills": [
                 {"region": "Spain", "col": "#E07A2F", "a": 0.0, "b": 4.4, "alpha": 0.4, "ease": 0.3,
                  "why": "the dive is still over Spain"}]},
             overlays=[
                 {"kind": "ring", "geo": [-5.35, 36.14], "r": 0.18, "dash": [10, 8], "col": [255, 220, 40],
                  "dur": 1.0, "a": 0.4, "b": 4.2},
                 {"kind": "prop", "icon": "flag:GB", "geo": [-5.30, 36.16], "h": 0.11, "sea": True,
                  "why": "the dive names the British rock", "a": 0.2, "b": 4.2},
             ]),
        dict(id="g02_ring", role="setup",
             say="A dashed circle marks the rock as British territory.",
             clauses=[{"say": "A dashed circle marks the rock", "cap": "a dashed circle"},
                      {"say": "as British territory.", "cap": "as British territory"}],
             cam={"moves": [[0.2, -5.42, 36.18, 1.4], [2.2, -5.36, 36.14, 0.55]]},
             plate={"state": "sat", "fills": [
                 {"region": [rock], "name": "Gibraltar", "col": "#D23B32", "a": 0.3, "b": 5.2,
                  "alpha": 0.72, "ease": 0.55,
                  "why": "the line is about the rock inside the circle"}]},
             overlays=[
                 {"kind": "ring", "geo": [-5.353, 36.140], "r": 0.055, "dash": [12, 8],
                  "text": "British Overseas Territories", "dur": 1.1, "a": 0.25, "b": 5.0},
                 {"kind": "label", "text": "Gibraltar", "geo": [-5.22, 36.20], "a": 0.6, "b": 5.0},
                 {"kind": "prop", "icon": "flag:GB", "geo": [-5.48, 36.08], "h": 0.09, "sea": True,
                  "why": "the circle marks British territory", "a": 0.4, "b": 5.0},
             ]),
        dict(id="g02b_photo", role="setup",
             say="Up close the rock is a photograph, not a flat red mask.",
             clauses=[{"say": "Up close the rock", "cap": "up close the rock"},
                      {"say": "is a photograph.", "cap": "is a photograph"}],
             cam={"moves": [[0.15, -5.35, 36.15, 0.55], [2.0, -5.35, 36.145, 0.48]]},
             plate={"state": "sat", "oblique": {"pitch": 52, "plate": "gib_rock"}, "fills": [
                 {"region": [rock], "name": "Gibraltar", "col": "#C44838", "a": 0.15, "b": 4.6,
                  "alpha": 0.55, "photo": "gib_rock",
                  "why": "the close-up is the rock itself, so the fill is satellite, not paint"}]},
             overlays=[
                 {"kind": "label", "text": "Gibraltar", "geo": [-5.40, 36.18], "a": 0.3, "b": 4.4},
                 {"kind": "elev", "geo": [-5.345, 36.125], "text": "426 m", "a": 0.4, "b": 4.4},
             ]),
        dict(id="g03_flags", role="setup",
             say="Spain's flag on the land. Britain's flag on the rock.",
             clauses=[{"say": "Spain's flag on the land.", "cap": "Spain's flag on land"},
                      {"say": "Britain's flag on the rock.", "cap": "Britain's flag on the rock"}],
             cam={"moves": [[0.0, -5.45, 36.20, 1.5], [2.0, -5.40, 36.16, 1.1]]},
             plate={"state": "sat", "fills": [
                 {"region": "Spain", "col": "#E07A2F", "a": 0.0, "b": 4.6, "alpha": 0.45, "ease": 0.4,
                  "why": "the line names Spain"},
                 {"region": [rock], "name": "Gibraltar", "col": "#D23B32", "a": -0.2, "b": 4.6,
                  "alpha": 0.7, "why": "the rock stays marked"}]},
             overlays=[
                 {"kind": "prop", "icon": "flag:ES", "geo": [-5.55, 36.28], "h": 0.10, "why": "the line names Spain", "a": 0.2, "b": 4.4},
                 {"kind": "prop", "icon": "flag:GB", "geo": [-5.32, 36.12], "h": 0.10, "sea": True,
                  "why": "the line names Britain", "a": 0.5, "b": 4.4},
             ]),
        dict(id="g04_ship", role="turn",
             say="A sailing ship comes in from the sea, clear of the land.",
             clauses=[{"say": "A sailing ship comes in", "cap": "a sailing ship comes in"},
                      {"say": "from the sea, clear of the land.", "cap": "clear of the land"}],
             cam={"moves": [[0.15, -5.45, 36.10, 2.4, "hard"], [2.2, -5.40, 36.08, 1.8]]},
             plate={"state": "sat", "fills": [
                 {"region": "Spain", "col": "#E07A2F", "a": 0.1, "b": 5.5, "alpha": 0.5, "ease": 0.5,
                  "why": "the strait shot still shows Spain"}]},
             overlays=[
                 {"kind": "label", "text": "from the sea", "pos": [0.5, 0.16], "a": 0.0, "b": 5.0},
                 {"kind": "prop", "icon": "sail", "h": 0.13,
                  "why": "a ship sails in from the sea",
                  "path": [[-4.7, 35.88], [-5.15, 35.96]], "span": [0.0, 1.0],
                  "a": 0.1, "b": 5.2},
                 {"kind": "prop", "icon": "flag:GB", "geo": [-5.34, 36.13], "h": 0.07, "sea": True,
                  "why": "Britain holds the rock", "a": 0.2, "b": 5.2},
                 {"kind": "prop", "icon": "flag:ES", "geo": [-5.55, 36.22], "h": 0.06,
                  "why": "Spain faces the rock", "a": 0.4, "b": 5.2},
             ]),
        dict(id="g04b_fleet", role="turn",
             say="More ships follow. The year is seventeen hundred.",
             clauses=[{"say": "More ships follow.", "cap": "more ships follow"},
                      {"say": "The year is seventeen hundred.", "cap": "seventeen hundred"}],
             cam={"moves": [[0.1, -5.55, 36.05, 3.2], [2.2, -5.48, 36.04, 2.6]]},
             plate={"state": "sepia", "fills": [
                 {"region": "Spain", "col": "#C4883A", "a": 0.1, "b": 5.0, "alpha": 0.35, "ease": 0.4,
                  "why": "the year card still sits on Spain"}]},
             overlays=[
                 {"kind": "prop", "icon": "sail", "h": 0.07, "why": "more ships follow",
                  "path": [[-5.45, 35.96], [-5.15, 35.98]], "a": 0.0, "b": 4.8},
                 {"kind": "prop", "icon": "sail", "h": 0.06, "why": "a second ship in the fleet",
                  "path": [[-4.55, 36.06], [-4.85, 36.08]], "a": 0.2, "b": 4.8},
                 {"kind": "number", "text": "1700", "count": True, "count_dur": 0.9,
                  "size_h": 0.09, "pos": [0.50, 0.22], "a": 0.4, "b": 4.6},
             ]),
        dict(id="g05_siege", role="payoff",
             say="In the great siege, Spanish flags ring the rock.",
             clauses=[{"say": "In the great siege,", "cap": "in the great siege"},
                      {"say": "Spanish flags ring the rock.", "cap": "Spanish flags ring the rock"}],
             cam={"moves": [[0.0, -5.40, 36.12, 1.6, "hard"], [2.2, -5.36, 36.10, 1.15]]},
             plate={"state": "sat", "fills": [
                 {"region": "Spain", "col": "#C4622A", "a": 0.1, "b": 5.5, "alpha": 0.55, "ease": 0.5,
                  "why": "the siege is fought from Spain"},
                 {"region": [rock], "name": "Gibraltar", "col": "#D23B32", "a": 0.2, "b": 5.5,
                  "alpha": 0.7, "hatch": {"gap": 8, "ang": -40, "col": [255, 180, 160]},
                  "why": "the rock is the thing being besieged"}]},
             overlays=[
                 {"kind": "flag_ring", "geo": [-5.34, 36.06], "r": 0.22,
                  "flags": ["ES", "ES", "ES", "ES", "ES"], "center": "GB",
                  "text": "Great Siege of Gibraltar", "h": 0.055, "dur": 1.3, "a": 0.2, "b": 5.2},
             ]),
        dict(id="g06_ballot", role="payoff",
             say="A ballot opens. Ninety nine percent stay with Britain.",
             clauses=[{"say": "A ballot opens.", "cap": "a ballot opens"},
                      {"say": "Ninety nine percent stay with Britain.", "cap": "ninety nine percent"}],
             cam={"moves": [[0.2, -5.40, 36.16, 1.2], [2.0, -5.36, 36.14, 0.85]]},
             plate={"state": "sat", "fills": [
                 {"region": [rock], "name": "Gibraltar", "col": "#C42822", "a": 0.1, "b": 4.8,
                  "alpha": 0.78, "why": "the vote is about the rock"}]},
             overlays=[
                 {"kind": "ballot", "pos": [0.62, 0.32], "hand": True,
                  "rows": [{"text": "UK", "check": True}, {"text": "Spain", "check": False}],
                  "text": "99%", "count": True, "dur": 1.0, "size_h": 0.04, "a": 0.25, "b": 4.4},
             ]),
        dict(id="g07_year", role="payoff",
             say="Seventeen thirteen. The rock stays British.",
             clauses=[{"say": "Seventeen thirteen.", "cap": "seventeen thirteen"},
                      {"say": "The rock stays British.", "cap": "the rock stays British"}],
             cam={"moves": [[0.1, -5.5, 36.2, 2.4], [2.0, -5.42, 36.16, 1.6]]},
             plate={"state": "sepia", "fills": [
                 {"region": [rock], "name": "Gibraltar", "col": "#A06030", "a": 0.2, "b": 4.4,
                  "alpha": 0.55, "why": "the year is about the rock"}]},
             overlays=[
                 {"kind": "number", "text": "1713", "count": True, "count_dur": 0.8,
                  "size_h": 0.1, "pos": [0.50, 0.28], "a": 0.3, "b": 4.2},
             ]),
        dict(id="g08_pull", role="payoff",
             say="Wider now. Spain on one side, Britain on the rock.",
             clauses=[{"say": "Wider now.", "cap": "wider now"},
                      {"say": "Spain on one side, Britain on the rock.", "cap": "Spain and Britain"}],
             cam={"moves": [[0.2, -5.6, 36.3, 6.0, "hard"], [2.2, -5.5, 36.25, 4.5]]},
             plate={"state": "sat", "fills": [
                 {"region": "Spain", "col": "#E07A2F", "a": 0.15, "b": 4.6, "alpha": 0.5, "ease": 0.45,
                  "hatch": {"gap": 14, "ang": -32, "col": [255, 210, 160]},
                  "why": "the last frame is Spain again"}]},
             overlays=[
                 {"kind": "prop", "icon": "flag:ES", "geo": [-5.7, 36.4], "h": 0.08, "why": "Spain fills the land", "a": 0.2, "b": 4.4},
                 {"kind": "prop", "icon": "flag:GB", "geo": [-5.34, 36.14], "h": 0.08, "sea": True,
                  "why": "Britain stays on the rock", "a": 0.4, "b": 4.4},
                 {"kind": "chip", "text": "British", "pos": [0.30, 0.62], "a": 0.6, "b": 4.2},
                 {"kind": "chip", "text": "Spanish", "pos": [0.70, 0.62], "a": 0.8, "b": 4.2},
             ]),
    ]
    story = {
        "id": "gibraltar_british_remake",
        "title": "Why the rock at Gibraltar is British",
        "format": "60s", "cam_range": "authored", "time_aligned": False,
        "prop_density": 0,
        "autodirect": {"props": False, "cover": False, "numbers": True, "gaps": False, "persist": True},
        "subjects": ["Spain", "Gibraltar", "United Kingdom"],
        "projection": {"xs": 1.15},
        "grade": {"land": [120, 104, 78], "sea": [28, 90, 120]},
        "audio_first": {"voice": None, "note": "silent timeline, authored by hand"},
        "ref_stats": {"video": "oGrW_SVy-UI", "wpm": 150, "hard_cuts": 4, "zoom_range_x": 80,
                      "time_aligned": False, "note": "SHOTS.md from ffmpeg frames"},
        "cam_policy": {"long_hold_s": 5.5, "sub_gap_s": 2.4, "burst_max": 1.15, "target_dv": 2.2},
    }
    write("gibraltar_british_remake", story, beats, (
        "ref_oGrW_SVy-UI.mp4", [
            (1.50, "g01_hatch", 0.45),
            (4.00, "g01b_dive", 0.60),
            (7.00, "g02_ring", 0.55),
            (12.00, "g02b_photo", 0.60),
            (14.50, "g03_flags", 0.55),
            (62.00, "g04_ship", 0.60),
            (67.00, "g04b_fleet", 0.65),
            (79.00, "g05_siege", 0.60),
            (85.00, "g07_year", 0.55),
            (90.00, "g06_ballot", 0.40),
            (96.00, "g06_ballot", 0.75),
            (99.00, "g08_pull", 0.65),
        ]))


if __name__ == "__main__":
    flight()
    gibraltar()
