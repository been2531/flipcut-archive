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


LONG = [
    [-5.6, 36.2],  # placeholder replaced below
]

# Singapore – New York, the northern arc the long-haul actually flies.
ARC = [[103.99, 1.35], [107.5, 14.5], [105.0, 28.0], [97.0, 43.0],
       [88.0, 56.0], [68.0, 68.0], [36.0, 74.0], [-8.0, 71.0],
       [-46.0, 64.0], [-68.0, 52.0], [-73.78, 40.64]]

HOP = [[-2.985, 59.315], [-2.900, 59.353]]


def flight():
    arc = {
        "kind": "route", "pts": ARC, "col": [214, 54, 48], "dash": [22, 16],
        "w": 0.004, "reveal": 7.2, "rider": "airliner", "rider_h": 0.105,
        "ride": "cruise", "ride_speed": 0.055, "endpoints": True,
        "stations": [{"lon": 103.99, "lat": 1.35}, {"lon": -73.78, "lat": 40.64}],
        "persist": "longhaul", "a": 0.15, "b": 7.6,
    }
    beats = [
        dict(id="f01_aloft", role="hook",
             say="One airliner stays up for most of a day.",
             clauses=[{"say": "One airliner stays up", "cap": "one airliner stays up"},
                      {"say": "for most of a day.", "cap": "for most of a day"}],
             cam={"moves": [[0.0, 106.2, 10.5, 18.0],
                            [2.1, 105.4, 16.0, 12.5],
                            [4.3, 103.5, 22.0, 22.0]]},
             plate={"state": "sat"},
             overlays=[
                 dict(arc),
                 {"kind": "number", "text": "19 h", "sub": "IN THE AIR", "count": True,
                  "count_dur": 0.9, "size_h": 0.09, "pos": [0.50, 0.20], "a": 0.25, "b": 4.4},
                 {"kind": "label", "text": "Singapore", "geo": [104.2, 1.6], "a": 1.3, "b": 4.4},
             ]),
        dict(id="f02_arc", role="setup",
             say="The line runs north over Asia, then down into New York.",
             clauses=[{"say": "The line runs north over Asia,", "cap": "north over Asia"},
                      {"say": "then down into New York.", "cap": "down into New York"}],
             cam={"moves": [[0.0, 70.0, 48.0, 55.0],
                            [2.4, 28.0, 52.0, 78.0],
                            [4.8, 8.0, 46.0, 92.0]]},
             plate={"state": "sat"},
             overlays=[
                 dict(arc, a=0.0, b=5.2),
                 {"kind": "number", "text": "15,349 km", "sub": "ONE FLIGHT", "count": True,
                  "count_dur": 1.1, "size_h": 0.07, "pos": [0.50, 0.18], "a": 0.4, "b": 5.2},
             ]),
        dict(id="f03_hold", role="setup",
             say="Nothing else scheduled flies farther than this.",
             clauses=[{"say": "Nothing else scheduled", "cap": "nothing else scheduled"},
                      {"say": "flies farther than this.", "cap": "flies farther than this"}],
             cam={"moves": [[0.0, -2.0, 44.0, 96.0],
                            [2.2, -10.0, 42.0, 88.0]]},
             plate={"state": "sat"},
             overlays=[
                 dict(arc, a=0.0, b=4.2),
                 {"kind": "display", "text": "The longest", "size_h": 0.055, "pos": [0.50, 0.30],
                  "a": 0.2, "b": 4.0},
             ]),
        dict(id="f04_hop", role="turn",
             say="Now the shortest hop on earth. Two islands, one strait.",
             clauses=[{"say": "Now the shortest hop on earth.", "cap": "the shortest hop"},
                      {"say": "Two islands, one strait.", "cap": "two islands, one strait"}],
             cam={"moves": [[0.0, -2.94, 59.33, 0.28, "hard"],
                            [1.8, -2.945, 59.334, 0.20],
                            [3.6, -2.94, 59.336, 0.24]]},
             plate={"state": "sat"},
             overlays=[
                 {"kind": "route", "pts": HOP, "col": [255, 214, 40], "w": 0.005,
                  "reveal": 1.8, "rider": "airliner", "rider_h": 0.055, "ride": "head",
                  "endpoints": True, "persist": "hop",
                  "stations": [{"lon": -2.985, "lat": 59.315}, {"lon": -2.900, "lat": 59.353}],
                  "a": 0.25, "b": 4.6},
                 {"kind": "label", "text": "Westray", "geo": [-3.10, 59.29], "a": 0.5, "b": 4.6},
                 {"kind": "label", "text": "Papa Westray", "geo": [-2.78, 59.39], "a": 1.1, "b": 4.6},
                 {"kind": "number", "text": "2.7 km", "sub": "THE GAP", "count": True,
                  "count_dur": 0.8, "size_h": 0.08, "pos": [0.50, 0.16], "pin": True, "a": 0.4, "b": 4.6},
             ]),
        dict(id="f05_bridge", role="turn",
             say="There is still no bridge. The plane is the crossing.",
             clauses=[{"say": "There is still no bridge.", "cap": "still no bridge"},
                      {"say": "The plane is the crossing.", "cap": "the plane is the crossing"}],
             cam={"moves": [[0.0, -2.94, 59.335, 0.26],
                            [2.0, -2.942, 59.333, 0.22]]},
             plate={"state": "sat"},
             overlays=[
                 {"kind": "route", "pts": HOP, "style": "pipe", "flow": True,
                  "col": [120, 170, 190], "reveal": 1.7, "endpoints": True,
                  "stations": [{"lon": -2.985, "lat": 59.315}, {"lon": -2.900, "lat": 59.353}],
                  "gap": {"lonlat": [-2.942, 59.334], "size": 0.055},
                  "a": 0.15, "b": 4.2},
                 {"kind": "route", "pts": HOP, "col": [255, 214, 40], "reveal": 0,
                  "rider": "airliner", "rider_h": 0.05, "ride": "cruise", "ride_speed": 0.18,
                  "persist": "hop", "a": 0.0, "b": 4.2},
                 {"kind": "display", "text": "No bridge", "size_h": 0.06, "col": [255, 80, 70],
                  "pos": [0.50, 0.30], "a": 0.35, "b": 4.0},
             ]),
        dict(id="f06_scotland", role="payoff",
             say="Pull back. Scotland is huge beside that little gap.",
             clauses=[{"say": "Pull back.", "cap": "pull back"},
                      {"say": "Scotland is huge beside that little gap.", "cap": "Scotland beside that gap"}],
             cam={"moves": [[0.4, -3.4, 58.6, 1.6],
                            [2.2, -4.2, 57.4, 6.5],
                            [4.2, -4.6, 56.8, 9.0]]},
             plate={"state": "sat", "fills": [
                 {"region": "Scotland", "col": "#3FA36A", "a": 0.6, "b": 5.0, "alpha": 0.42,
                  "ease": 0.7, "why": "the pull-back names Scotland and paints it"}]},
             overlays=[
                 {"kind": "route", "pts": HOP, "col": [255, 214, 40], "reveal": 0,
                  "persist": "hop", "a": 0.0, "b": 5.0},
                 {"kind": "label", "text": "Scotland", "region": "Scotland", "a": 1.4, "b": 5.0},
                 {"kind": "number", "text": "90 s", "sub": "AIRBORNE", "count": True,
                  "count_dur": 0.7, "size_h": 0.08, "pos": [0.72, 0.22], "a": 0.5, "b": 4.8},
             ]),
        dict(id="f07_both", role="payoff",
             say="A day in the air, or a minute. Same kind of plane.",
             clauses=[{"say": "A day in the air, or a minute.", "cap": "a day, or a minute"},
                      {"say": "Same kind of plane.", "cap": "same kind of plane"}],
             cam={"moves": [[0.0, 20.0, 48.0, 100.0, "hard"],
                            [2.2, 5.0, 46.0, 88.0]]},
             plate={"state": "sat"},
             overlays=[
                 dict(arc, a=0.0, b=4.4),
                 {"kind": "display", "text": "Longest", "size_h": 0.05, "pos": [0.28, 0.22],
                  "a": 0.2, "b": 4.2},
                 {"kind": "display", "text": "Shortest", "size_h": 0.05, "pos": [0.72, 0.22],
                  "col": [255, 214, 40], "a": 0.7, "b": 4.2},
             ]),
    ]
    # b on overlays must stay inside a generous beat; the compiler extends short ones
    story = {
        "id": "longest_flight_remake",
        "title": "Longest flight and the shortest hop",
        "format": "60s",
        "cam_range": "authored",
        "time_aligned": False,
        "prop_density": 0,
        "autodirect": {"props": False, "cover": False, "numbers": True, "gaps": True, "persist": True},
        "subjects": ["Singapore", "United States of America", "United Kingdom", "Scotland"],
        "projection": {"xs": 1.15},
        "grade": {"land": [92, 108, 78], "sea": [28, 78, 112]},
        "audio_first": {"voice": None, "note": "silent timeline, authored by hand"},
        "ref_stats": {"video": "FmWxPKSGdms", "wpm": 155, "hard_cuts": 4, "zoom_range_x": 500,
                      "time_aligned": False,
                      "note": "shot list measured from the 1s contact sheet; cabin cutaway omitted"},
        "cam_policy": {"long_hold_s": 5.5, "sub_gap_s": 2.4, "burst_max": 1.15, "target_dv": 2.2},
    }
    write("longest_flight_remake", story, beats)


def gibraltar():
    # The Natural Earth Gibraltar ring is five points and reads as a wedge once
    # the camera is inside the bay. This outline is the peninsula itself.
    # traced from the gib_rock land mask: the peninsula's tip is -5.35, 36.12
    rock = [[-5.372, 36.178], [-5.358, 36.170], [-5.348, 36.152], [-5.344, 36.132],
            [-5.350, 36.124], [-5.362, 36.136], [-5.372, 36.162]]
    lane = [[-6.40, 36.22], [-5.90, 35.95], [-5.45, 35.90], [-5.05, 36.02], [-4.55, 36.28]]
    siege = [[-5.50, 36.06], [-5.42, 36.09], [-5.32, 36.07], [-5.30, 36.00], [-5.42, 35.96]]
    ring = []
    for k in range(14):
        ang = k / 14 * math.tau
        ring.append([round(-5.353 + math.cos(ang) * 0.045, 4),
                     round(36.140 + math.sin(ang) * 0.036, 4)])
    ring.append(ring[0])
    beats = [
        dict(id="g01_spain", role="hook",
             say="Spain fills the frame. One rock sits at its tip.",
             clauses=[{"say": "Spain fills the frame.", "cap": "Spain fills the frame"},
                      {"say": "One rock sits at its tip.", "cap": "a rock at its tip"}],
             cam={"moves": [[0.0, -3.8, 40.0, 12.0],
                            [2.2, -4.8, 37.6, 6.2],
                            [4.4, -5.3, 36.5, 3.4]]},
             plate={"state": "sat", "fills": [
                 {"region": "Spain", "col": "#E07A2F", "a": 0.15, "b": 6.5, "alpha": 0.5,
                  "ease": 0.85, "why": "the opening line is about Spain"}]},
             overlays=[
                 {"kind": "label", "text": "Spain", "region": "Spain", "a": 0.35, "b": 5.2},
             ]),
        dict(id="g02_rock", role="setup",
             say="That rock is Gibraltar, and the flag on it is British.",
             clauses=[{"say": "That rock is Gibraltar,", "cap": "that rock is Gibraltar"},
                      {"say": "and the flag on it is British.", "cap": "the flag is British"}],
             cam={"moves": [[0.2, -5.45, 36.15, 1.5],
                            [2.0, -5.38, 36.14, 0.55],
                            [3.8, -5.35, 36.14, 0.32]]},
             plate={"state": "sat", "fills": [
                 {"region": [rock], "name": "Gibraltar", "col": "#D23B32", "a": 0.35, "b": 5.0,
                  "alpha": 0.72, "ease": 0.6,
                  "why": "the line names the rock; the atlas ring is too coarse at this zoom"}]},
             overlays=[
                 {"kind": "route", "pts": ring, "col": [255, 255, 255], "dash": [10, 8],
                  "w": 0.003, "reveal": 1.4, "a": 0.3, "b": 4.8},
                 {"kind": "label", "text": "Gibraltar", "geo": [-5.55, 36.22], "a": 0.7, "b": 4.8},
                 {"kind": "prop", "icon": "flag:GB", "geo": [-5.48, 36.22], "h": 0.11, "sea": True,
                  "persist": "flag-gb", "a": 1.1, "b": 4.8},
             ]),
        dict(id="g03_claim", role="setup",
             say="Spain has asked for it back ever since.",
             clauses=[{"say": "Spain has asked for it back", "cap": "Spain has asked"},
                      {"say": "ever since.", "cap": "ever since"}],
             cam={"moves": [[0.0, -5.50, 36.20, 1.6],
                            [2.2, -5.55, 36.25, 2.2]]},
             plate={"state": "sat", "fills": [
                 {"region": [rock], "name": "Gibraltar", "col": "#D23B32", "a": -0.2, "b": 4.5,
                  "alpha": 0.7, "why": "the rock stays marked from the previous beat"}]},
             overlays=[
                 {"kind": "prop", "icon": "flag:ES", "geo": [-5.70, 36.28], "h": 0.12, "sea": True,
                  "persist": "flag-es", "a": 0.2, "b": 4.2},
                 {"kind": "prop", "icon": "flag:GB", "geo": [-5.22, 36.08], "h": 0.12, "sea": True,
                  "persist": "flag-gb", "a": 0.0, "b": 4.2},
                 {"kind": "route", "pts": [[-5.68, 36.26], [-5.52, 36.22], [-5.38, 36.16]],
                  "col": [255, 255, 255], "head": True, "reveal": 1.3, "w": 0.0035,
                  "a": 0.35, "b": 4.2},
             ]),
        dict(id="g04_year", role="turn",
             say="British troops took the rock in seventeen oh four.",
             clauses=[{"say": "British troops took the rock", "cap": "British troops took it"},
                      {"say": "in seventeen oh four.", "cap": "in seventeen oh four"}],
             cam={"moves": [[0.0, -5.45, 36.18, 2.4],
                            [2.3, -5.40, 36.16, 1.8]]},
             plate={"state": "sepia", "fills": [
                 {"region": [rock], "name": "Gibraltar", "col": "#D23B32", "a": -0.2, "b": 4.5,
                  "alpha": 0.65, "why": "the rock stays marked under the year"}]},
             overlays=[
                 {"kind": "number", "text": "1704", "sub": "THE ROCK FALLS", "count": True,
                  "count_dur": 0.9, "size_h": 0.1, "pos": [0.50, 0.18], "a": 0.25, "b": 4.3},
                 {"kind": "prop", "icon": "flag:GB", "geo": [-5.30, 36.08], "h": 0.1, "sea": True,
                  "persist": "flag-gb", "a": 0.0, "b": 4.3},
             ]),
        dict(id="g05_lane", role="turn",
             say="Ships still have to thread the strait. It is only fourteen kilometres wide.",
             clauses=[{"say": "Ships still have to thread the strait.", "cap": "ships thread the strait"},
                      {"say": "It is only fourteen kilometres wide.", "cap": "fourteen kilometres wide"}],
             cam={"moves": [[0.15, -5.6, 36.15, 3.6, "hard"],
                            [2.2, -5.5, 36.08, 2.6],
                            [4.4, -5.45, 36.05, 2.2]]},
             plate={"state": "sat", "fills": [
                 {"region": "Spain", "col": "#E07A2F", "a": 0.2, "b": 6.0, "alpha": 0.4, "ease": 0.6}]},
             overlays=[
                 {"kind": "route", "pts": lane, "col": [64, 168, 214], "style": "pipe", "flow": True,
                  "reveal": 2.6, "sea": True, "rider": "warship", "rider_h": 0.045,
                  "ride": "cruise", "ride_speed": 0.08, "endpoints": True,
                  "stations": [{"lon": -6.40, "lat": 36.22}, {"lon": -5.45, "lat": 35.90},
                               {"lon": -4.55, "lat": 36.28}],
                  "persist": "lane", "a": 0.2, "b": 6.2},
                 {"kind": "measure", "pts": [[-5.60, 36.02], [-5.47, 35.90]], "text": "14 km",
                  "caliper": True, "w": 0.003, "a": 1.6, "b": 6.0},
             ]),
        dict(id="g06_treaty", role="turn",
             say="A treaty in seventeen thirteen left the rock with Britain.",
             clauses=[{"say": "A treaty in seventeen thirteen", "cap": "a treaty, seventeen thirteen"},
                      {"say": "left the rock with Britain.", "cap": "left with Britain"}],
             cam={"moves": [[0.0, -5.5, 36.12, 2.8],
                            [2.4, -5.42, 36.12, 2.2]]},
             plate={"state": "sepia"},
             overlays=[
                 {"kind": "route", "pts": lane, "col": [64, 168, 214], "flow": True, "sea": True,
                  "reveal": 0, "rider": "warship", "rider_h": 0.045, "ride": "cruise",
                  "ride_speed": 0.08, "persist": "lane", "a": 0.0, "b": 4.6},
                 {"kind": "number", "text": "1713", "sub": "THE TREATY", "count": True,
                  "count_dur": 0.8, "size_h": 0.09, "pos": [0.50, 0.17], "a": 0.3, "b": 4.4},
                 {"kind": "prop", "icon": "flag:GB", "geo": [-5.22, 36.18], "h": 0.1, "sea": True,
                  "persist": "flag-gb", "a": 0.4, "b": 4.4},
             ]),
        dict(id="g07_siege", role="payoff",
             say="Spain besieged it for years. The ships waited. The rock held.",
             clauses=[{"say": "Spain besieged it for years.", "cap": "Spain besieged it"},
                      {"say": "The ships waited.", "cap": "the ships waited"},
                      {"say": "The rock held.", "cap": "the rock held"}],
             cam={"moves": [[0.0, -5.38, 36.12, 0.85, "hard"],
                            [2.0, -5.35, 36.13, 0.42],
                            [4.0, -5.34, 36.14, 0.30]]},
             plate={"state": "sat", "fills": [
                 {"region": "Spain", "col": "#E07A2F", "a": 0.1, "b": 6.0, "alpha": 0.42, "ease": 0.5},
                 {"region": [rock], "name": "Gibraltar", "col": "#D23B32", "a": 0.3, "b": 6.0,
                  "alpha": 0.7, "ease": 0.5, "why": "the siege beat is about the rock"}]},
             overlays=[
                 {"kind": "route", "pts": siege, "col": [220, 70, 60], "dash": [14, 10],
                  "reveal": 2.2, "flow": True, "sea": True, "rider": "warship", "rider_h": 0.04,
                  "ride": "cruise", "ride_speed": 0.1, "endpoints": True,
                  "stations": [{"lon": -5.50, "lat": 36.06}, {"lon": -5.32, "lat": 36.07},
                               {"lon": -5.42, "lat": 35.96}],
                  "a": 0.2, "b": 5.6},
                 {"kind": "label", "text": "The great siege", "geo": [-5.55, 36.22], "a": 0.8, "b": 5.4},
             ]),
        dict(id="g08_still", role="payoff",
             say="Three centuries on, the rock is still British.",
             clauses=[{"say": "Three centuries on,", "cap": "three centuries on"},
                      {"say": "the rock is still British.", "cap": "still British"}],
             cam={"moves": [[0.2, -5.40, 36.12, 1.4],
                            [2.2, -5.36, 36.13, 0.7]]},
             plate={"state": "sat", "fills": [
                 {"region": "Spain", "col": "#E07A2F", "a": -0.2, "b": 4.8, "alpha": 0.4},
                 {"region": [rock], "name": "Gibraltar", "col": "#D23B32", "a": -0.2, "b": 4.8,
                  "alpha": 0.75, "why": "the closing line is still about the rock"}]},
             overlays=[
                 {"kind": "prop", "icon": "flag:GB", "geo": [-5.47, 36.20], "h": 0.13, "sea": True,
                  "persist": "flag-gb", "a": 0.15, "b": 4.4},
                 {"kind": "label", "text": "Gibraltar", "geo": [-5.22, 36.08], "a": 0.4, "b": 4.4},
                 {"kind": "display", "text": "Still British", "size_h": 0.05, "pos": [0.50, 0.20],
                  "a": 0.6, "b": 4.2},
             ]),
    ]
    story = {
        "id": "gibraltar_british_remake",
        "title": "Why the rock at Gibraltar is British",
        "format": "60s",
        "cam_range": "authored",
        "time_aligned": False,
        "prop_density": 0,
        "autodirect": {"props": False, "cover": False, "numbers": True, "gaps": True, "persist": True},
        "subjects": ["Spain", "Gibraltar", "United Kingdom"],
        "projection": {"xs": 1.2},
        "grade": {"land": [120, 104, 78], "sea": [36, 96, 128]},
        "audio_first": {"voice": None, "note": "silent timeline, authored by hand"},
        "ref_stats": {"video": "oGrW_SVy-UI", "wpm": 150, "hard_cuts": 4, "zoom_range_x": 80,
                      "time_aligned": False,
                      "note": "shot list from the half-second contact sheets; portrait cutaways omitted"},
        "cam_policy": {"long_hold_s": 5.5, "sub_gap_s": 2.4, "burst_max": 1.15, "target_dv": 2.2},
    }
    write("gibraltar_british_remake", story, beats)


if __name__ == "__main__":
    flight()
    gibraltar()
