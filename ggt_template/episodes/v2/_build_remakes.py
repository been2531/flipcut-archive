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
            t = round(t + dur + 0.18, 3)
        t = round(t + 0.08, 3)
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


def write(slug, story, beats):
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
    (ep / "story_v2.json").write_text(json.dumps(story, ensure_ascii=False, indent=1))
    (ep / "out" / "master_timeline.json").write_text(json.dumps(tl, ensure_ascii=False, indent=1))
    print(f"{slug}: {tl['total']}s  {len(beats)} beats  {tl['words']} words  {tl['wpm']} wpm")



# Europe–Asia dash, the route the 5 s and 11 s frames actually show.
ARC = [[-73.9, 40.7], [-40, 50], [-12, 53], [8, 49], [28, 42],
       [48, 33], [72, 24], [92, 14], [103.85, 1.35]]
HOP = [[-2.97, 59.325], [-2.90, 59.352]]
WESTR = [[-3.02, 59.27], [-2.93, 59.27], [-2.90, 59.33], [-2.95, 59.37], [-3.04, 59.35]]
PAPA = [[-2.905, 59.345], [-2.875, 59.348], [-2.868, 59.372], [-2.90, 59.378]]


def flight():
    arc = {
        "kind": "route", "pts": ARC, "style": "barber", "col": [214, 48, 42],
        "dash": [26, 16], "w": 0.0045, "reveal": 4.2, "rider": "airliner",
        "rider_h": 0.09, "ride": "cruise", "ride_speed": 0.06,
        "persist": "longhaul", "a": 0.2, "b": 6.0,
    }
    beats = [
        dict(id="f01_europe", role="hook",
             say="The longest one crosses Europe in a single dash.",
             clauses=[{"say": "The longest one crosses Europe", "cap": "it crosses Europe"},
                      {"say": "in a single dash.", "cap": "in a single dash"}],
             cam={"moves": [[0.0, 12.0, 40.0, 38.0], [2.2, 16.0, 38.0, 34.0]]},
             plate={"state": "sat"},
             overlays=[
                 dict(arc),
                 {"kind": "timer", "frm": 1, "to": 19, "unit": "H", "dur": 1.2,
                  "col": [90, 255, 120], "size_h": 0.06, "pos": [0.58, 0.30],
                  "geo": [14.0, 47.0], "a": 0.15, "b": 4.6},
             ]),
        dict(id="f02_pins", role="setup",
             say="A pin drops on Singapore, then one on New York.",
             clauses=[{"say": "A pin drops on Singapore,", "cap": "a pin on Singapore"},
                      {"say": "then one on New York.", "cap": "one on New York"}],
             cam={"moves": [[0.2, 70.0, 16.0, 48.0], [2.4, 102.0, 6.0, 32.0]]},
             plate={"state": "sat"},
             overlays=[
                 dict(arc, a=0.0, b=5.2, reveal=0),
                 {"kind": "pin", "geo": [103.85, 1.35], "text": "Singapore", "a": 0.3, "b": 5.0},
                 {"kind": "pin", "geo": [-73.9, 40.7], "text": "New York", "a": 1.4, "b": 5.0},
             ]),
        dict(id="f03_count", role="setup",
             say="Nine thousand five hundred miles. Fifteen thousand kilometres.",
             clauses=[{"say": "Nine thousand five hundred miles.", "cap": "nine thousand miles"},
                      {"say": "Fifteen thousand kilometres.", "cap": "fifteen thousand kilometres"}],
             cam={"moves": [[0.0, 15.0, 32.0, 140.0], [2.4, 10.0, 30.0, 160.0]]},
             plate={"state": "sat"},
             overlays=[
                 dict(arc, a=0.0, b=5.0, reveal=0),
                 {"kind": "pin", "geo": [103.85, 1.35], "text": "Singapore", "a": 0.0, "b": 5.0, "persist": "pin-sin"},
                 {"kind": "pin", "geo": [-73.9, 40.7], "text": "New York", "a": 0.0, "b": 5.0, "persist": "pin-ny"},
                 {"kind": "number", "text": "9,537 mi", "count": True, "count_dur": 1.0,
                  "col": [255, 214, 40], "size_h": 0.055, "pos": [0.50, 0.34], "a": 0.25, "b": 4.8},
                 {"kind": "number", "text": "15,349 km", "count": True, "count_dur": 1.1,
                  "size_h": 0.05, "pos": [0.50, 0.43], "a": 0.45, "b": 4.8},
             ]),
        dict(id="f04_names", role="turn",
             say="Off Scotland, two islands. Westray and Papa Westray.",
             clauses=[{"say": "Off Scotland, two islands.", "cap": "off Scotland, two islands"},
                      {"say": "Westray and Papa Westray.", "cap": "Westray and Papa Westray"}],
             cam={"moves": [[0.0, -2.95, 59.15, 1.6, "hard"], [2.2, -2.94, 59.32, 0.7]]},
             plate={"state": "sat", "fills": [
                 {"region": [WESTR], "name": "Westray", "col": "#E0A030", "a": 0.4, "b": 5.0,
                  "alpha": 0.55, "hatch": {"gap": 10, "ang": -28, "col": [255, 236, 180]},
                  "why": "the beat names Westray and hatches it"},
                 {"region": [PAPA], "name": "Papa Westray", "col": "#C44828", "a": 0.9, "b": 5.0,
                  "alpha": 0.6, "hatch": {"gap": 8, "ang": 32, "col": [255, 210, 180]},
                  "why": "the beat names Papa Westray and hatches it"},
             ]},
             overlays=[
                 {"kind": "label", "text": "Westray", "geo": [-3.08, 59.30], "a": 0.5, "b": 4.8},
                 {"kind": "label", "text": "Papa Westray", "geo": [-2.78, 59.40], "a": 1.0, "b": 4.8},
                 {"kind": "timer", "frm": 0, "to": 53, "unit": " sec", "dur": 0.8,
                  "col": [255, 214, 40], "size_h": 0.035, "geo": [-2.90, 59.37], "a": 0.3, "b": 4.6},
             ]),
        dict(id="f05_caliper", role="turn",
             say="The gap itself is one point one six miles.",
             clauses=[{"say": "The gap itself is", "cap": "the gap itself"},
                      {"say": "one point one six miles.", "cap": "one point one six miles"}],
             cam={"moves": [[0.2, -2.938, 59.338, 0.28], [2.0, -2.936, 59.340, 0.24]]},
             plate={"state": "sat"},
             overlays=[
                 {"kind": "measure", "pts": [[-2.965, 59.332], [-2.905, 59.350]],
                  "text": "1.16 mi", "sub": "1.87 km", "caliper": True,
                  "col": [255, 214, 40], "fs": 44, "a": 0.25, "b": 4.4},
             ]),
        dict(id="f06_ban", role="turn",
             say="A bridge here just does not make sense.",
             clauses=[{"say": "A bridge here just", "cap": "a bridge here"},
                      {"say": "does not make sense.", "cap": "does not make sense"}],
             cam={"moves": [[0.0, -2.94, 59.336, 0.40], [1.8, -2.936, 59.338, 0.34]]},
             plate={"state": "sat"},
             overlays=[
                 {"kind": "ban", "icon": "bridge_truss", "geo": [-2.935, 59.338],
                  "r": 0.20, "dur": 0.45, "a": 0.3, "b": 4.2},
             ]),
        dict(id="f07_hop", role="payoff",
             say="So a small plane rides the dash between the pins.",
             clauses=[{"say": "So a small plane rides the dash", "cap": "a plane rides the dash"},
                      {"say": "between the pins.", "cap": "between the pins"}],
             cam={"moves": [[0.2, -3.05, 59.20, 1.3], [2.2, -2.95, 59.28, 0.9]]},
             plate={"state": "sat"},
             overlays=[
                 {"kind": "route", "pts": HOP, "style": "barber", "col": [214, 48, 42],
                  "dash": [16, 10], "reveal": 1.6, "rider": "airliner", "rider_h": 0.05,
                  "ride": "head", "a": 0.2, "b": 4.6},
                 {"kind": "pin", "geo": [-2.97, 59.325], "a": 0.15, "b": 4.6},
                 {"kind": "pin", "geo": [-2.90, 59.352], "a": 1.3, "b": 4.6},
             ]),
    ]
    story = {
        "id": "longest_flight_remake",
        "title": "Longest flight and the shortest hop",
        "format": "60s", "cam_range": "authored", "time_aligned": False,
        "prop_density": 0,
        "autodirect": {"props": False, "cover": False, "numbers": True, "gaps": False, "persist": True},
        "subjects": ["United Kingdom", "Scotland"],
        "projection": {"xs": 1.15},
        "grade": {"land": [92, 108, 78], "sea": [18, 70, 100]},
        "audio_first": {"voice": None, "note": "silent timeline, authored by hand"},
        "ref_stats": {"video": "FmWxPKSGdms", "wpm": 155, "hard_cuts": 4, "zoom_range_x": 400,
                      "time_aligned": False, "note": "SHOTS.md from ffmpeg frames"},
        "cam_policy": {"long_hold_s": 5.5, "sub_gap_s": 2.4, "burst_max": 1.15, "target_dv": 2.2},
    }
    write("longest_flight_remake", story, beats)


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
                 {"kind": "prop", "icon": "flag:GB", "geo": [-5.28, 36.18], "h": 0.09, "sea": True,
                  "persist": "flag-gb", "a": 0.8, "b": 5.0},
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
                 {"kind": "prop", "icon": "flag:ES", "geo": [-5.55, 36.28], "h": 0.10, "a": 0.2, "b": 4.4},
                 {"kind": "prop", "icon": "flag:GB", "geo": [-5.32, 36.12], "h": 0.10, "sea": True,
                  "persist": "flag-gb", "a": 0.6, "b": 4.4},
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
                 {"kind": "prop", "icon": "sail", "geo": [-4.95, 35.92], "h": 0.13, "sea": True,
                  "a": 0.3, "b": 5.2},
                 {"kind": "prop", "icon": "flag:GB", "geo": [-5.34, 36.13], "h": 0.07, "sea": True,
                  "a": 0.2, "b": 5.2},
                 {"kind": "prop", "icon": "flag:ES", "geo": [-5.36, 36.17], "h": 0.06, "a": 0.4, "b": 5.2},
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
                 {"kind": "ballot", "pos": [0.62, 0.32],
                  "rows": [{"text": "UK", "check": True}, {"text": "Spain", "check": False}],
                  "text": "99%", "count": True, "dur": 1.0, "size_h": 0.04, "a": 0.25, "b": 4.4},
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
    write("gibraltar_british_remake", story, beats)


if __name__ == "__main__":
    flight()
    gibraltar()
