"""Author the two border remakes and their hand timings.

Narration is paraphrased (the reference lines are not copied). Timings are
written by hand so a still at a reference timestamp shows the same beat —
Supertonic is not required. See v2core/silent_tl.py for the timeline shape.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]          # ggt_template/
EP = ROOT / "episodes" / "v2"

# Märket, 60.30 N 19.13 E. A skerry ~350 m long. The 1809 line ran straight;
# the 1985 line steps around the lighthouse so the lamp sits on the Finnish side.
ISLAND = [[
    [19.1235, 60.3016], [19.1265, 60.3024], [19.1310, 60.3020],
    [19.1345, 60.3010], [19.1360, 60.2998], [19.1355, 60.2984],
    [19.1325, 60.2976], [19.1285, 60.2972], [19.1250, 60.2978],
    [19.1228, 60.2990], [19.1226, 60.3004], [19.1235, 60.3016],
]]
# eastward-ish blade: left/north of the first legs is not the point —
# the zigzag itself is the blade. West lobe ends up one colour, east the other.
ZIG = [
    [19.1320, 60.3026], [19.1320, 60.3006], [19.1287, 60.3006],
    [19.1287, 60.2992], [19.1343, 60.2992], [19.1343, 60.2978],
    [19.1310, 60.2978], [19.1310, 60.2966],
]
# the sea line the early beats draw, ending in the same zigzag
# The gulf line the wide shot draws: down the Åland sea, then the kink,
# then a dashed tail south of the skerry (the yellow dashes at 14 s).
SEA_LINE = [
    [21.2, 65.2], [20.6, 63.6], [20.0, 62.2], [19.6, 61.0], [19.35, 60.45],
] + ZIG + [
    [19.14, 60.10], [19.10, 59.55], [19.05, 59.05],
]
STRAIGHT = [[19.1322, 60.3034], [19.1322, 60.2980]]
# Centroid of the bright rock on market_z15 (the skerry, not the NE point).
LIGHT = [19.1310, 60.2992]
# water just west of the skerry, inside a 0.05° frame
SHIPS = [
    [19.118, 60.3036], [19.122, 60.3016], [19.120, 60.2994], [19.116, 60.2978],
]
# gulf route for the wider "look closer" beat
GULF = [[20.2, 62.8], [19.7, 61.6], [19.35, 60.7], [19.20, 60.15]]

# Cyprus Attila line, west to east. Left of an eastward line is north.
# NE 10m Cyprus only reaches 35.19 N, so a line at 35.2 sits on the
# north coast and paints the whole island one colour. This blade crosses
# the polygon and leaves the north the smaller share.
# 35.14 N leaves about a third of the geoBoundaries Cyprus polygon to the north.
CY_LINE = [
    [32.22, 35.08], [32.55, 35.12], [32.95, 35.16], [33.36, 35.18],
    [33.75, 35.15], [34.15, 35.18], [34.58, 35.28],
]
# UK sovereign bases, rough outlines (Akrotiri, Dhekelia)
AKROTIRI = [[
    [32.94, 34.57], [33.07, 34.56], [33.11, 34.63], [33.02, 34.68],
    [32.93, 34.64], [32.94, 34.57],
]]
DHEKELIA = [[
    [33.66, 34.97], [33.84, 34.95], [33.88, 35.04], [33.74, 35.07],
    [33.64, 35.02], [33.66, 34.97],
]]


def clause(say, cap):
    return {"say": say, "cap": cap}


def beat(i, role, say, clauses, cam, plate=None, overlays=None, t0=0, t1=1):
    b = {"id": i, "role": role, "say": say, "clauses": clauses, "cam": cam,
         "_t0": t0, "_t1": t1}
    if plate:
        b["plate"] = plate
    if overlays:
        dur = float(t1) - float(t0)
        # A border's box is off-screen, so it does not count as something on
        # the frame. Hold a label, number, prop or flag across the whole beat.
        hold = {"label", "number", "display", "prop", "flag_card", "beacon",
                "magnifier", "chip", "rider", "emblem", "thumb"}
        held = [o for o in overlays if o.get("kind") in hold]
        if held:
            if min(float(o.get("a", 0)) for o in held) > 0.02:
                early = min(held, key=lambda o: float(o.get("a", 0)))
                early["a"] = -0.08
            late = max(held, key=lambda o: float(o.get("b", 0)))
            if float(late.get("b", 0)) < dur - 0.02:
                late["b"] = round(dur + 0.2, 3)
        b["overlays"] = overlays
    return b


def _pieces(c, a, z, max_s=3.15):
    """Split one clause so no piece runs past the 3.5 s gate."""
    dur = max(0.3, z - a)
    n = max(1, int(round(dur / max_s + 0.499)))
    ws = c["say"].split() or ["…"]
    # as even as the words allow
    groups = [[] for _ in range(n)]
    for i, w in enumerate(ws):
        groups[min(n - 1, int(i * n / len(ws)))].append(w)
    groups = [g for g in groups if g] or [ws]
    out = []
    step_n = len(groups)
    for i, g in enumerate(groups):
        aa = a + dur * i / step_n
        zz = a + dur * (i + 1) / step_n
        step = (zz - aa) / len(g)
        ww = [{"w": w, "a": round(aa + k * step, 3), "b": round(aa + (k + 1) * step, 3)}
              for k, w in enumerate(g)]
        cap = c["cap"] if i == 0 else " ".join(g[:6])
        if len(cap.split()) > 6:
            cap = " ".join(cap.split()[:6])
        out.append({"say": " ".join(g), "cap": cap, "t0": round(aa, 3), "t1": round(zz, 3), "words": ww})
    return out


def timeline(beats, lead=0.04):
    out = []
    first = None
    for b in beats:
        t0, t1 = b["_t0"], b["_t1"]
        span = max(0.4, t1 - t0)
        cs = []
        words_all = []
        n = len(b["clauses"])
        for i, c in enumerate(b["clauses"]):
            a = t0 + span * i / n
            z = t0 + span * (i + 1) / n
            for piece in _pieces(c, a, z):
                if first is None and piece["words"]:
                    first = piece["words"][0]["a"]
                words_all += piece["words"]
                piece["i"] = len(cs)
                cs.append(piece)
        out.append({"id": b["id"], "role": b["role"], "say": b["say"],
                    "t0": round(t0, 3), "t1": round(t1, 3),
                    "clauses": cs, "words": words_all})
    total = round(beats[-1]["_t1"] + 0.4, 3)
    nwords = sum(len(c["words"]) for b in out for c in b["clauses"])
    return {"total": total, "beats": out,
            "alignment": {"method": "hand", "note": "silent path, no TTS"},
            "wpm": round(nwords / max(0.1, total) * 60, 1),
            "spoken_wpm": round(nwords / max(0.1, total) * 60, 1),
            "first_word_s": first if first is not None else lead}


def dump(slug, story, beats):
    ep = EP / slug
    (ep / "out").mkdir(parents=True, exist_ok=True)
    clean = []
    for b in beats:
        b = dict(b)
        t0, t1 = b.pop("_t0"), b.pop("_t1")
        b["t_hint"] = [t0, t1]
        clean.append(b)
    story = dict(story, beats=clean)
    (ep / "story_v2.json").write_text(json.dumps(story, ensure_ascii=False, indent=1))
    tl = timeline(beats)
    (ep / "out" / "master_timeline.json").write_text(json.dumps(tl, ensure_ascii=False, indent=1))
    print(slug, "beats", len(clean), "total", tl["total"], "wpm", tl["wpm"])


def market():
    beats = []
    # 0-4.2 flags
    beats.append(beat(
        "b01_sweden", "hook", "Here is Sweden.",
        [clause("Here is Sweden.", "Here is Sweden")],
        {"moves": [[0.3, 17.5, 62.6, 14.0], [2.6, 16.8, 62.2, 11.5]]},
        {"state": "sat", "fills": [
            {"region": "Sweden", "col": "#006AA7", "flag": "SE", "a": 0.15, "b": 4.0,
             "alpha": 0.92, "ease": 0.55, "why": "the hook names Sweden and fills it with its flag"}]},
        [{"kind": "label", "text": "SWEDEN", "geo": [15.2, 67.2], "leader": [17.0, 63.5],
          "a": 0.35, "b": 2.3, "fs": 1.05}],
        0.0, 2.4))
    beats.append(beat(
        "b02_finland", "hook", "And here is Finland, right beside it.",
        [clause("And here is Finland, right beside it.", "And here is Finland")],
        {"moves": [[0.6, 19.2, 63.0, 9.8]]},
        {"state": "sat", "fills": [
            {"region": "Sweden", "col": "#006AA7", "flag": "SE", "a": -0.2, "b": 2.6,
             "alpha": 0.92, "why": "carried from the hook"},
            {"region": "Finland", "col": "#003580", "flag": "FI", "a": 0.2, "b": 2.8,
             "alpha": 0.92, "ease": 0.5, "why": "the line names Finland"}]},
        [{"kind": "label", "text": "SWEDEN", "geo": [15.2, 67.2], "leader": [17.0, 63.5],
          "a": 0.05, "b": 3.0, "fs": 1.0, "pid": "lab-se"},
         {"kind": "label", "text": "FINLAND", "geo": [27.5, 67.0], "leader": [25.5, 64.0],
          "a": 0.35, "b": 3.0, "fs": 1.0, "pid": "lab-fi"}],
        2.4, 5.5))
    beats.append(beat(
        "b03_shared", "setup", "The two of them share one border, on the land and on the sea.",
        [clause("The two of them share one border,", "They share one border"),
         clause("on the land and on the sea.", "on land and sea")],
        {"moves": [[0.2, 20.2, 63.4, 12.0], [3.2, 20.6, 62.8, 9.5]]},
        {"state": "sat", "fills": [
            {"region": "Sweden", "col": "#3BB54A", "a": -0.5, "b": 4.2, "alpha": 0.62,
             "ease": 0.45, "why": "Sweden is the subject, now in the flat political green"},
            {"region": "Finland", "col": "#2F6FE0", "a": -0.45, "b": 4.2, "alpha": 0.62,
             "ease": 0.45, "why": "Finland is the subject, flat political blue"}]},
        [{"kind": "label", "text": "SWEDEN", "geo": [16.0, 68.6], "region": "Sweden",
          "aim": "coast", "a": 0.05, "b": 4.0, "fs": 1.15, "pid": "lab-se"},
         {"kind": "label", "text": "FINLAND", "geo": [26.4, 66.8], "region": "Finland",
          "aim": "coast", "a": 0.1, "b": 4.0, "fs": 1.15, "pid": "lab-fi"},
         {"kind": "border", "pts": [[21.4, 65.4], [20.8, 63.8], [20.15, 62.4],
                                    [19.7, 61.15], [19.45, 60.2]],
          "col": "#F5D90A", "w": 0.012, "dash": [22, 14],
          "reveal": 0.9, "head": True, "ends": False,
          "a": 0.05, "b": 4.2, "pid": "gulf-dash"},
         {"kind": "magnifier", "geo": [19.85, 60.85], "r": 0.18, "zoom": 0.22,
          "a": 0.2, "b": 4.0, "handle": 55},
         {"kind": "label", "text": "THE GULF", "pos": [0.5, 0.18], "a": 0.05, "b": 4.0}],
        5.5, 9.6))
    beats.append(beat(
        "b04_closer", "turn", "Look closer, and closer again. The line starts to kink.",
        [clause("Look closer, and closer again.", "Look closer"),
         clause("The line starts to kink.", "The line starts to kink")],
        {"moves": [[0.6, 19.6, 61.4, 3.2], [2.2, 19.28, 60.55, 1.15],
                   [3.6, 19.18, 60.34, 0.28]]},
        {"state": "sat"},
        [{"kind": "label", "text": "CLOSER", "pos": [0.5, 0.16], "a": 0.0, "b": 3.6},
         {"kind": "border", "pts": SEA_LINE, "col": "#F5D90A", "w": 0.006, "dash": [18, 12],
          "reveal": 0.0, "a": -0.2, "b": 4.2, "pid": "sea-line"},
         {"kind": "rider", "icon": "container_ship", "pts": GULF, "h": 0.055,
          "travel": 3.4, "water": True, "a": 0.3, "b": 3.8, "pid": "gulf-ship"}],
        9.6, 13.2))
    beats.append(beat(
        "b05_zigzag", "turn", "On a rock smaller than a car park, the border turns into steps.",
        [clause("On a rock smaller than a car park,", "smaller than a car park"),
         clause("the border turns into steps.", "the border turns to steps")],
        {"moves": [[0.3, 19.1336, 60.3014, 0.012], [2.2, 19.1334, 60.3012, 0.010]]},
        {"state": "sat"},
        [         {"kind": "label", "text": "THE ROCK", "geo": [19.131, 60.3005], "a": 0.2, "b": 4.4, "fs": 0.7},
         {"kind": "border", "pts": ZIG, "col": "#F7F4EE", "w": 0.016, "reveal": 1.3,
          "ends": True, "a": 0.15, "b": 4.6, "pid": "zig-white"},
         {"kind": "border", "pts": [[19.14, 60.10], [19.12, 59.7], [19.08, 59.3]],
          "col": "#F5D90A", "w": 0.01, "dash": [16, 12], "reveal": 1.1,
          "a": 0.4, "b": 4.6, "pid": "zig-tail"},
         {"kind": "border", "pts": [[19.132, 60.303], [19.132, 60.3016], [19.136, 60.3016],
                                    [19.136, 60.3006]],
          "col": "#FF3B30", "w": 0.02, "reveal": 0.8, "glow": 1,
          "a": 0.5, "b": 3.2}],
        13.2, 17.8))
    beats.append(beat(
        "b06_story", "turn", "Under that kink there is a real story.",
        [clause("Under that kink there is a real story.", "There is a real story")],
        {"moves": [[1.2, 19.14, 60.30, 0.05]], "transition": "glide"},
        {"state": "night"},
        [{"kind": "display", "text": "A real story", "pos": [0.5, 0.42], "a": -0.3, "b": 3.2,
          "size_h": 0.055}],
        17.8, 21.0))
    beats.append(beat(
        "b07_war", "setup", "Early in the nineteenth century, Europe was at war.",
        [clause("Early in the nineteenth century,", "The nineteenth century"),
         clause("Europe was at war.", "Europe was at war")],
        {"moves": [[0.15, 12.0, 52.0, 28.0, "hard"], [2.4, 18.0, 54.0, 22.0]]},
        {"state": "sepia", "fills": [
            {"region": "Sweden", "col": "#3BB54A", "a": 0.4, "b": 5.5, "alpha": 0.45,
             "why": "Sweden is still the subject of the war that follows"}]},
        [{"kind": "number", "text": "1809", "tally": 0.7, "sub": "THE YEAR",
          "pos": [0.5, 0.22], "a": 0.3, "b": 5.2, "size_h": 0.09},
         {"kind": "prop", "icon": "armed_figure", "geo": [10.5, 51.5], "h": 0.09,
          "why": "Europe was at war", "a": 1.0, "b": 4.6, "pid": "soldier"}],
        21.2, 27.4))
    beats.append(beat(
        "b08_empire", "turn", "Sweden lost. What is now Finland passed to the Russian Empire.",
        [clause("Sweden lost.", "Sweden lost"),
         clause("What is now Finland passed to the Russian Empire.", "Finland passed to Russia")],
        {"moves": [[0.8, 24.0, 62.0, 16.0], [3.2, 27.0, 63.5, 12.5]]},
        {"state": "sat", "fills": [
            {"region": "Sweden", "col": "#3BB54A", "a": 0.1, "b": 8.0, "alpha": 0.62,
             "why": "Sweden, the side that lost"},
            {"region": "Russia", "col": "#C0392B", "a": 0.8, "b": 8.0, "alpha": 0.55,
             "ease": 0.6, "why": "the line names the Russian Empire"},
            {"region": "Finland", "col": "#C0392B", "a": 1.6, "b": 8.0, "alpha": 0.62,
             "ease": 0.55, "why": "Finland has just been named as passing to Russia"}]},
        [{"kind": "number", "text": "1809", "sub": "THE YEAR", "pos": [0.5, 0.16],
          "a": 0.1, "b": 7.4, "size_h": 0.08, "pid": "year-1809"},
         {"kind": "flag_card", "flag": "SE", "geo": [15.5, 60.5], "size_w": 0.10, "a": 0.4, "b": 7.2},
         {"kind": "flag_card", "flag": "RU", "geo": [32.0, 61.5], "size_w": 0.10, "a": 1.3, "b": 7.2},
         {"kind": "label", "text": "SWEDEN", "geo": [14.8, 63.4], "a": 0.3, "b": 7.0},
         {"kind": "label", "text": "RUSSIA", "geo": [34.0, 64.5], "a": 1.5, "b": 7.0}],
        27.6, 36.8))
    beats.append(beat(
        "b09_straight", "turn", "The new border ran dead straight across one tiny island.",
        [clause("The new border ran dead straight", "A new border"),
         clause("across one tiny island.", "across one tiny island")],
        {"moves": [[0.7, 20.5, 61.2, 4.5], [2.4, 19.22, 60.40, 0.42],
                   [3.8, 19.145, 60.304, 0.06]]},
        {"state": "sat", "fills": [
            {"region": ISLAND, "name": "Märket", "col": "#8C7A5C", "a": 1.6, "b": 5.2,
             "alpha": 0.5, "why": "the island the new border crosses"}]},
        [{"kind": "border", "pts": STRAIGHT, "col": "#F4F1EA", "w": 0.01, "reveal": 1.4,
          "ends": True, "a": 1.8, "b": 5.0, "pid": "straight"},
         {"kind": "number", "text": "1809", "sub": "STRAIGHT CUT", "pos": [0.5, 0.16],
          "a": 0.2, "b": 5.4, "size_h": 0.07}],
        37.0, 42.4))
    beats.append(beat(
        "b10_light", "setup", "Decades later the Finns built a lighthouse on the highest point.",
        [clause("Decades later the Finns built a lighthouse", "They built a lighthouse"),
         clause("on the highest point.", "on the highest point")],
        {"moves": [[0.15, 20.0, 62.8, 8.0, "hard"], [2.2, 19.8, 62.4, 7.2],
                   [6.0, 19.9, 62.3, 7.0]]},
        {"state": "sat", "fills": [
            {"region": "Sweden", "col": "#3BB54A", "a": 0.1, "b": 6.5, "alpha": 0.58,
             "why": "Sweden, still one side of the island"},
            {"region": "Finland", "col": "#2F6FE0", "a": 0.15, "b": 6.5, "alpha": 0.58,
             "why": "Finland, the side that built the light"}]},
        [{"kind": "number", "text": "1885", "tally": 0.8, "sub": "THE LIGHT",
          "pos": [0.5, 0.16], "a": 0.2, "b": 6.2, "size_h": 0.09},
         {"kind": "beacon", "geo": [19.85, 61.85], "h": 0.20, "a": 0.7, "b": 6.2, "pid": "light"},
         {"kind": "flag_card", "flag": "SE", "geo": [16.2, 61.2], "size_w": 0.11, "a": 0.4, "b": 6.0},
         {"kind": "flag_card", "flag": "FI", "geo": [23.4, 62.4], "size_w": 0.11, "a": 0.55, "b": 6.0}],
        42.6, 49.2))
    beats.append(beat(
        "b11_swedish", "turn", "That point sat on the Swedish side of the line.",
        [clause("That point sat on the Swedish side of the line.", "It was on the Swedish side")],
        {"moves": [[1.1, 19.15, 60.32, 0.18], [2.8, 19.142, 60.303, 0.048]]},
        {"state": "sat", "fills": [
            {"region": ISLAND, "name": "Märket", "col": "#8C7A5C", "a": 0.2, "b": 5.5,
             "alpha": 0.45, "why": "back on the skerry"}]},
        [{"kind": "border", "pts": STRAIGHT, "col": "#F4F1EA", "w": 0.012, "reveal": 0.9,
          "a": 0.3, "b": 5.2, "pid": "straight"},
         {"kind": "beacon", "geo": LIGHT, "h": 0.22, "a": 0.15, "b": 5.2, "pid": "light"},
         {"kind": "flag_card", "flag": "SE", "geo": [19.126, 60.3016], "size_w": 0.09,
          "a": 0.8, "b": 5.0, "pid": "flag-se"},
         {"kind": "flag_card", "flag": "FI", "geo": [19.148, 60.3012], "size_w": 0.09,
          "a": 0.9, "b": 5.0, "pid": "flag-fi"},
         {"kind": "label", "text": "Sweden", "pos": [0.5, 0.16], "a": 0.0, "b": 5.6}],
        49.4, 55.0))
    beats.append(beat(
        "b12_drink", "turn", "This is where a war usually starts. Not this time.",
        [clause("This is where a war usually starts.", "Where a war starts"),
         clause("Not this time.", "Not this time")],
        {"moves": [[1.4, 19.140, 60.302, 0.046]]},
        {"state": "sat", "fills": [
            {"region": ISLAND, "name": "Märket", "col": "#8C7A5C", "a": -0.2, "b": 6.5,
             "alpha": 0.45, "why": "the same skerry, still in frame"}]},
        [{"kind": "beacon", "geo": LIGHT, "h": 0.22, "a": -0.2, "b": 6.2, "pid": "light"},
         {"kind": "flag_card", "flag": "SE", "geo": [19.126, 60.3016], "size_w": 0.09,
          "a": -0.2, "b": 6.0, "pid": "flag-se"},
         {"kind": "flag_card", "flag": "FI", "geo": [19.148, 60.3012], "size_w": 0.09,
          "a": -0.2, "b": 6.0, "pid": "flag-fi"},
         {"kind": "rider", "icon": "container_ship", "pts": SHIPS, "h": 0.07,
          "travel": 5.5, "lag": 0.0, "water": True, "a": 0.4, "b": 6.2, "pid": "ship-a"},
         {"kind": "rider", "icon": "cruise_ship", "pts": SHIPS, "h": 0.06,
          "travel": 5.5, "lag": 1.4, "water": True, "a": 0.4, "b": 6.2, "pid": "ship-b"},
         ],
        55.2, 61.6))
    beats.append(beat(
        "b13_liked", "setup", "Sweden liked the light. So did every ship that passed it.",
        [clause("Sweden liked the light.", "Sweden liked the light"),
         clause("So did every ship that passed it.", "So did the ships")],
        {"moves": [[1.6, 19.138, 60.301, 0.042]]},
        {"state": "sat", "fills": [
            {"region": ISLAND, "name": "Märket", "col": "#8C7A5C", "a": -0.2, "b": 8.0,
             "alpha": 0.45, "why": "still the skerry"}]},
        [{"kind": "beacon", "geo": LIGHT, "h": 0.22, "a": -0.2, "b": 7.6, "pid": "light"},
         {"kind": "flag_card", "flag": "SE", "geo": [19.126, 60.3016], "size_w": 0.09,
          "a": -0.2, "b": 7.4, "pid": "flag-se"},
         {"kind": "flag_card", "flag": "FI", "geo": [19.148, 60.3012], "size_w": 0.09,
          "a": -0.2, "b": 7.4, "pid": "flag-fi"},
         {"kind": "rider", "icon": "container_ship", "pts": SHIPS, "h": 0.07,
          "travel": 6.0, "water": True, "a": -0.2, "b": 7.4, "pid": "ship-a"},
         {"kind": "rider", "icon": "cruise_ship", "pts": SHIPS, "h": 0.06,
          "travel": 6.0, "lag": 1.6, "water": True, "a": -0.2, "b": 7.4, "pid": "ship-b"}],
        61.8, 69.4))
    beats.append(beat(
        "b14_redraw", "payoff", "They left the lighthouse where it was, and redrew the border around it.",
        [clause("They left the lighthouse where it was,", "They left the lighthouse"),
         clause("and redrew the border around it.", "and redrew the border")],
        {"moves": [[1.5, 19.139, 60.3015, 0.038]]},
        {"state": "sat", "fills": [
            {"region": ISLAND, "name": "Märket", "col": "#8C7A5C", "a": -0.2, "b": 8.5,
             "alpha": 0.35, "why": "the rock under the new line"}]},
        [{"kind": "beacon", "geo": LIGHT, "h": 0.20, "a": -0.2, "b": 8.2, "pid": "light"},
         {"kind": "flag_card", "flag": "SE", "geo": [19.126, 60.3018], "size_w": 0.08,
          "a": -0.2, "b": 8.0, "pid": "flag-se"},
         {"kind": "flag_card", "flag": "FI", "geo": [19.150, 60.3010], "size_w": 0.08,
          "a": -0.2, "b": 8.0, "pid": "flag-fi"},
         {"kind": "border", "pts": ZIG, "col": "#F7F4EE", "w": 0.014, "reveal": 2.4,
          "ends": True, "flow": True, "a": 1.2, "b": 8.2, "pid": "zig-white"}],
        69.6, 78.2))
    beats.append(beat(
        "b15_equal", "payoff", "Each side kept the same amount of rock. Nobody fought.",
        [clause("Each side kept the same amount of rock.", "The same amount of rock"),
         clause("Nobody fought.", "Nobody fought")],
        {"moves": [[1.2, 19.137, 60.3010, 0.024], [3.4, 19.136, 60.3008, 0.020]]},
        {"state": "sat"},
        [{"kind": "split", "region": ISLAND, "line": ZIG,
          "a_col": "#2F6FE0", "b_col": "#3BB54A", "alpha": 0.78, "ease": 0.7,
          "reveal": 1.5, "line_col": "#F7F4EE", "line_w": 0.016,
          "a": 0.3, "b": 8.5, "pid": "split-island"},
         {"kind": "beacon", "geo": LIGHT, "h": 0.18, "a": -0.2, "b": 8.2, "pid": "light"},
         {"kind": "flag_card", "flag": "SE", "geo": [19.127, 60.3019], "size_w": 0.08,
          "a": -0.2, "b": 8.0, "pid": "flag-se"},
         {"kind": "flag_card", "flag": "FI", "geo": [19.149, 60.3006], "size_w": 0.08,
          "a": -0.2, "b": 8.0, "pid": "flag-fi"},
         {"kind": "label", "text": "SWEDEN", "geo": [19.129, 60.2994], "a": 1.4, "b": 7.6, "fs": 0.7},
         {"kind": "label", "text": "FINLAND", "geo": [19.146, 60.3022], "a": 1.6, "b": 7.6, "fs": 0.7}],
        78.4, 86.8))
    beats.append(beat(
        "b16_polite", "payoff", "The most polite border change in Europe.",
        [clause("The most polite border change in Europe.", "The most polite change")],
        {"moves": [[0.4, 19.1336, 60.3014, 0.010]]},
        {"state": "sat"},
        [{"kind": "label", "text": "Märket", "geo": [19.1336, 60.3022], "a": 0.2, "b": 11.0, "fs": 0.7}],
        87.0, 98.2))

    story = {
        "id": "market_island_remake",
        "title": "The kink in the Sweden–Finland line",
        "format": "80s",
        "total_hint": 94.0,
        "cam_range": "authored",
        "projection": {"xs": 1.25},
        "grade": {"land": [118, 122, 86], "sea": [28, 92, 112], "land_mix": 0.18},
        "subjects": ["Sweden", "Finland", "Russia"],
        "time_aligned": False,
        "ref_stats": {
            "duration": 94.0, "words": 160, "wpm": 150, "hard_cuts": 3,
            "zoom_range_x": 900, "moves_per_10s": 3.2,
            "wpm_windows": [[i * 10, 155] for i in range(10)],
        },
        "cam_policy": {"long_hold_s": 3.4, "sub_gap_s": 2.6, "sub_dist_h": 0.14,
                       "burst_max": 1.2, "target_dv": 2.2},
        "basemap": {"plates": ["aland_z10", "baltic_z8", "europe_north_z6", "world_z4"]},
    }
    # fix b02 window after I shortened it — the moves must fit
    dump("market_island_remake", story, beats)


def cyprus():
    beats = []
    beats.append(beat(
        "c01_island", "hook", "This island is Cyprus, alone in the eastern sea.",
        [clause("This island is Cyprus,", "This island is Cyprus"),
         clause("alone in the eastern sea.", "alone in the eastern sea")],
        {"moves": [[0.4, 33.2, 35.0, 6.5], [2.4, 33.3, 35.05, 3.4]]},
        {"state": "sat", "fills": [
            {"region": "Cyprus", "col": "#E8C872", "a": 0.3, "b": 4.5, "alpha": 0.35,
             "ease": 0.5, "why": "the hook names the island"}]},
        [{"kind": "label", "text": "Cyprus", "region": "Cyprus", "geo": [33.2, 34.85], "a": 0.5, "b": 4.2, "fs": 1.15},
         {"kind": "display", "text": "?", "pos": [0.28, 0.28], "a": 1.6, "b": 4.0, "size_h": 0.07},
         {"kind": "display", "text": "?", "pos": [0.50, 0.22], "a": 1.9, "b": 4.0, "size_h": 0.09},
         {"kind": "display", "text": "?", "pos": [0.70, 0.30], "a": 2.2, "b": 4.0, "size_h": 0.07}],
        0.0, 4.2))
    beats.append(beat(
        "c02_two", "turn", "For fifty years it has been cut in two.",
        [clause("For fifty years it has been cut in two.", "Cut in two for fifty years")],
        {"moves": [[1.2, 33.35, 35.05, 2.4]]},
        {"state": "sat"},
        [{"kind": "split", "region": "Cyprus", "line": CY_LINE,
          "a_col": "#C4453C", "b_col": "#2F6FED", "alpha": 0.72, "ease": 0.7,
          "reveal": 1.8, "line_col": "#F4F7F2", "line_w": 0.008,
          "a": 0.25, "b": 6.0, "pid": "cy-split"},
         {"kind": "number", "text": "50", "tally": 1.1, "sub": "YEARS",
          "pos": [0.5, 0.20], "a": 0.4, "b": 4.2, "size_h": 0.08}],
        4.2, 8.0))
    beats.append(beat(
        "c03_four", "turn", "Look again. It is not two pieces. It is four.",
        [clause("Look again. It is not two pieces.", "Not two pieces"),
         clause("It is four.", "It is four")],
        {"moves": [[0.5, 33.25, 35.35, 2.8], [2.4, 33.30, 35.10, 2.15]]},
        {"state": "sat", "fills": [
            {"region": AKROTIRI, "name": "Akrotiri", "col": "#F5C518", "a": 0.8, "b": 6.5,
             "alpha": 0.85, "ease": 0.45, "why": "one of the two British sovereign bases"},
            {"region": DHEKELIA, "name": "Dhekelia", "col": "#F5C518", "a": 1.0, "b": 6.5,
             "alpha": 0.85, "ease": 0.45, "why": "the other British sovereign base"}]},
        [{"kind": "split", "region": "Cyprus", "line": CY_LINE,
          "a_col": "#C4453C", "b_col": "#2F6FED", "alpha": 0.62, "ease": 0.3,
          "hatch": "both", "hatch_col": "#5C1018", "reveal": 0.0,
          "line_col": "#3DDC6A", "line_w": 0.014,
          "a": -0.1, "b": 6.2, "pid": "cy-split"},
         {"kind": "number", "text": "1", "sub": "south", "region": "Cyprus", "geo": [32.7, 34.78],
          "a": 0.35, "b": 6.2, "size_h": 0.055},
         {"kind": "number", "text": "2", "sub": "north", "geo": [33.95, 35.55],
          "a": 0.55, "b": 6.2, "size_h": 0.05},
         {"kind": "number", "text": "3", "sub": "line", "geo": [34.45, 35.62],
          "a": 2.6, "b": 6.2, "size_h": 0.04},
         {"kind": "number", "text": "4", "sub": "bases", "region": "Cyprus", "geo": [33.55, 34.62],
          "a": 0.95, "b": 6.2, "size_h": 0.042},
         {"kind": "label", "text": "Cyprus", "region": "Cyprus", "geo": [33.1, 34.70], "a": 0.2, "b": 6.4, "fs": 0.9},
         {"kind": "display", "text": "?", "pos": [0.22, 0.20], "a": 1.3, "b": 5.4, "size_h": 0.06},
         {"kind": "display", "text": "??", "pos": [0.50, 0.14], "a": 1.5, "b": 5.4, "size_h": 0.07},
         {"kind": "display", "text": "?", "pos": [0.76, 0.22], "a": 1.7, "b": 5.4, "size_h": 0.06}],
        8.0, 14.5))
    beats.append(beat(
        "c04_greek", "setup", "For a very long time the island sat in the Greek world.",
        [clause("For a very long time the island", "For a very long time"),
         clause("sat in the Greek world.", "in the Greek world")],
        {"moves": [[0.8, 30.5, 36.2, 8.5], [2.6, 28.0, 37.5, 11.0]]},
        {"state": "sat", "fills": [
            {"region": "Greece", "col": "#2F6FE0", "a": 0.4, "b": 5.0, "alpha": 0.45,
             "ease": 0.5, "why": "the line places the island in the Greek world"},
            {"region": "Cyprus", "col": "#2F6FE0", "a": 0.7, "b": 5.0, "alpha": 0.4,
             "why": "Cyprus, the subject, in that same world"}]},
        [{"kind": "flag_card", "flag": "GR", "geo": [29.0, 38.2], "size_w": 0.10, "a": -0.4, "b": 4.8},
         {"kind": "label", "text": "Greece", "region": "Greece", "geo": [28.2, 39.0], "a": -0.45, "b": 4.8}],
        14.5, 19.5))
    beats.append(beat(
        "c05_ottoman", "setup", "Then the Ottoman Empire held it, and a second community stayed.",
        [clause("Then the Ottoman Empire held it,", "Then the Ottoman Empire"),
         clause("and a second community stayed.", "a second community stayed")],
        {"moves": [[1.0, 32.0, 37.0, 9.0], [2.8, 33.0, 36.2, 7.2]]},
        {"state": "sat", "fills": [
            {"region": "Turkey", "col": "#C4453C", "a": 0.3, "b": 5.5, "alpha": 0.5,
             "ease": 0.55, "why": "the line names the Ottoman successor, Turkey"},
            {"region": "Cyprus", "col": "#E8C872", "a": 0.5, "b": 5.5, "alpha": 0.4,
             "why": "the island under that rule"}]},
        [{"kind": "flag_card", "flag": "TR", "geo": [32.5, 37.4], "size_w": 0.11, "a": 0.5, "b": 5.0},
         {"kind": "label", "text": "TURKEY", "geo": [32.0, 38.2], "a": 0.4, "b": 4.8}],
        19.5, 23.5))
    beats.append(beat(
        "c06_bases", "turn", "Britain kept two bases when it let the island go. About three percent.",
        [clause("Britain kept two bases when it let the island go.", "Britain kept two bases"),
         clause("About three percent.", "About three percent")],
        {"moves": [[1.2, 33.3, 34.95, 2.2]]},
        {"state": "sat", "fills": [
            {"region": "Cyprus", "col": "#2F6FE0", "a": 0.1, "b": 6.0, "alpha": 0.4,
             "why": "the republic that remained after the British left"},
            {"region": AKROTIRI, "name": "Akrotiri", "col": "#F5C518", "a": 0.6, "b": 6.0,
             "alpha": 0.9, "ease": 0.5, "why": "Akrotiri, one sovereign base"},
            {"region": DHEKELIA, "name": "Dhekelia", "col": "#F5C518", "a": 0.8, "b": 6.0,
             "alpha": 0.9, "ease": 0.5, "why": "Dhekelia, the other base"}]},
        [{"kind": "number", "text": "1925", "sub": "BRITISH RULE", "pos": [0.5, 0.18],
          "a": 0.2, "b": 4.6, "size_h": 0.08},
         {"kind": "flag_card", "flag": "GB", "geo": [33.0, 35.35], "size_w": 0.12, "a": 0.4, "b": 4.8},
         {"kind": "number", "text": "3%", "sub": "THE BASES", "pos": [0.22, 0.20],
          "a": 3.2, "b": 10.4, "size_h": 0.06},
         {"kind": "label", "text": "AKROTIRI", "geo": [33.02, 34.52], "a": 0.9, "b": 10.2, "fs": 0.7},
         {"kind": "label", "text": "DHEKELIA", "geo": [33.8, 35.12], "a": 1.1, "b": 10.2, "fs": 0.7}],
        23.5, 34.0))
    beats.append(beat(
        "c07_1974", "turn", "In 1974 a coup pulled Turkey's army onto the north of the island.",
        [clause("In 1974 a coup pulled Turkey's army", "In 1974 a coup"),
         clause("onto the north of the island.", "onto the north")],
        {"moves": [[0.8, 33.4, 35.25, 1.6], [2.8, 33.5, 35.35, 1.15]]},
        {"state": "sat", "fills": [
            {"region": "Cyprus", "col": "#8C7A5C", "a": 0.05, "b": 6.5, "alpha": 0.25,
             "why": "the island under the invasion"}]},
        [{"kind": "number", "text": "1974", "tally": 0.8, "sub": "THE INVASION",
          "pos": [0.5, 0.16], "a": 0.15, "b": 5.8, "size_h": 0.08},
         {"kind": "border", "pts": CY_LINE, "col": "#F4F1EA", "w": 0.008, "reveal": 2.2,
          "flow": True, "ends": True,
          "stations": [[32.95, 35.17], [33.37, 35.175], [33.85, 35.09]],
          "a": 0.4, "b": 6.0, "pid": "front"},
         {"kind": "rider", "icon": "tank_mbt", "pts": [[33.0, 35.55], [33.15, 35.40], [33.30, 35.28]],
          "h": 0.07, "travel": 3.2, "a": 0.8, "b": 5.6, "pid": "tank-a"},
         {"kind": "rider", "icon": "tank_mbt", "pts": [[33.6, 35.58], [33.7, 35.42], [33.75, 35.28]],
          "h": 0.065, "travel": 3.4, "lag": 0.6, "a": 0.8, "b": 5.6, "pid": "tank-b"},
         {"kind": "prop", "icon": "armed_figure", "geo": [33.45, 35.32], "h": 0.07,
          "why": "the invasion put troops on the island", "a": 1.4, "b": 5.4, "pid": "troops"}],
        34.0, 41.5))
    beats.append(beat(
        "c08_thirty6", "payoff", "The north, about thirty six percent, is held by a state only Turkey recognises.",
        [clause("The north, about thirty six percent,", "About thirty six percent"),
         clause("is held by a state only Turkey recognises.", "only Turkey recognises")],
        {"moves": [[1.8, 28.0, 36.8, 14.0], [5.2, 33.2, 35.3, 4.0]]},
        {"state": "sat"},
        [{"kind": "split", "region": "Cyprus", "line": CY_LINE,
          "a_col": "#C4453C", "b_col": "#2F6FED", "alpha": 0.7, "ease": 0.6,
          "hatch": "a", "hatch_col": "#6E1218", "reveal": 1.2,
          "line_col": "#F4F7F2", "line_w": 0.009,
          "a": 0.2, "b": 7.0, "pid": "cy-split"},
         {"kind": "number", "text": "36%", "tally": 1.0, "sub": "THE NORTH",
          "geo": [33.6, 35.32], "a": 0.5, "b": 6.4, "size_h": 0.07},
         {"kind": "flag_card", "flag": "TR", "geo": [33.9, 35.40], "size_w": 0.10, "a": 0.8, "b": 6.2},
         {"kind": "label", "text": "NORTH", "pos": [0.78, 0.30], "a": 0.6, "b": 6.0},
         {"kind": "measure", "pts": [[23.8, 38.4], [32.2, 35.2]], "text": "ENOSIS",
          "col": [70, 140, 255], "w": 0.006, "a": 0.4, "b": 6.0},
         {"kind": "measure", "pts": [[33.2, 37.4], [33.5, 35.45]], "text": "TAKSIM",
          "col": [220, 60, 50], "w": 0.006, "a": 0.7, "b": 6.0}],
        41.5, 48.0))
    beats.append(beat(
        "c09_green", "payoff", "The UN drew a buffer between them. People call it the Green Line.",
        [clause("The UN drew a buffer between them.", "A buffer between them"),
         clause("People call it the Green Line.", "the Green Line")],
        {"moves": [[1.0, 33.40, 35.10, 1.35], [3.0, 33.38, 35.16, 0.55]]},
        {"state": "sat"},
        [{"kind": "split", "region": "Cyprus", "line": CY_LINE,
          "a_col": "#C4453C", "b_col": "#2F6FED", "alpha": 0.66, "ease": 0.35,
          "hatch": "a", "hatch_col": "#6E1218", "reveal": 1.6,
          "line_col": "#7DFF9A", "line_w": 0.014,
          "a": -0.1, "b": 7.5, "pid": "cy-split"},
         {"kind": "label", "text": "GREEN LINE", "geo": [33.30, 35.22], "a": 1.2, "b": 6.8, "fs": 0.85},
         {"kind": "number", "text": "4%", "sub": "THE BUFFER", "pos": [0.72, 0.22],
          "a": 1.6, "b": 7.6, "size_h": 0.06}],
        48.0, 55.5))
    beats.append(beat(
        "c10_troops", "payoff", "Turkey sent troops onto the north of the island.",
        [clause("Turkey sent troops", "Turkey sent troops"),
         clause("onto the north of the island.", "onto the north")],
        {"moves": [[0.6, 32.5, 38.2, 12.0], [8.5, 33.4, 36.2, 6.5]]},
        {"state": "sat", "fills": [
            {"region": "Turkey", "col": "#D0121A", "a": 0.2, "b": 12.0, "alpha": 0.72,
             "ease": 0.55, "why": "the line says Turkey sent the troops"},
            {"region": "Greece", "col": "#2F6FE0", "a": 0.3, "b": 12.0, "alpha": 0.45,
             "why": "Greece, on the other side of the same sea"}]},
        [{"kind": "flag_card", "flag": "TR", "geo": [32.2, 36.15], "size_w": 0.07, "a": 0.6, "b": 8.0},
         {"kind": "flag_card", "flag": "TR", "geo": [33.0, 36.05], "size_w": 0.07, "a": 0.8, "b": 8.0},
         {"kind": "flag_card", "flag": "TR", "geo": [33.9, 36.15], "size_w": 0.07, "a": 1.0, "b": 8.0},
         {"kind": "emblem", "mark": "crescent", "region": "Turkey", "h": 0.14,
          "a": 0.4, "b": 10.0},
         {"kind": "split", "region": "Cyprus", "line": CY_LINE,
          "a_col": "#C4453C", "b_col": "#2F6FED", "alpha": 0.45, "ease": 0.4,
          "reveal": 0.0, "line_col": "#7DFF9A", "line_w": 0.01,
          "a": 0.1, "b": 5.4, "pid": "cy-split"}],
        55.5, 68.0))
    beats.append(beat(
        "c11_four", "payoff", "So the island answers to four powers, and the line is still there.",
        [clause("So the island answers to four powers,", "Four powers"),
         clause("and the line is still there.", "the line is still there")],
        {"moves": [[0.2, 33.35, 35.05, 2.0, "hard"], [2.2, 33.40, 35.02, 1.65]]},
        {"state": "sat", "fills": [
            {"region": AKROTIRI, "name": "Akrotiri", "col": "#F5C518", "a": 0.3, "b": 7.0,
             "alpha": 0.9, "why": "the bases, the fourth share"},
            {"region": DHEKELIA, "name": "Dhekelia", "col": "#F5C518", "a": 0.4, "b": 7.0,
             "alpha": 0.9, "why": "Dhekelia, with Akrotiri"}]},
        [{"kind": "split", "region": "Cyprus", "line": CY_LINE,
          "a_col": "#C4453C", "b_col": "#2F6FED", "alpha": 0.7, "ease": 0.45,
          "hatch": "a", "hatch_col": "#6E1218", "reveal": 0.8,
          "line_col": "#D8F5D0", "line_w": 0.011,
          "a": 0.15, "b": 17.0, "pid": "cy-split"},
         {"kind": "number", "text": "1", "sub": "south", "region": "Cyprus", "geo": [33.0, 34.92], "a": 0.4, "b": 16.5, "size_h": 0.055, "pid": "n1"},
         {"kind": "number", "text": "2", "sub": "north", "region": "Cyprus", "geo": [33.8, 35.42], "a": 0.6, "b": 16.5, "size_h": 0.055, "pid": "n2"},
         {"kind": "number", "text": "3", "sub": "line", "region": "Cyprus", "geo": [33.3, 35.16], "a": 0.8, "b": 16.5, "size_h": 0.045, "pid": "n3"},
         {"kind": "number", "text": "4", "sub": "bases", "region": "Cyprus", "geo": [33.0, 34.72], "a": 1.0, "b": 16.5, "size_h": 0.045, "pid": "n4"},
         {"kind": "label", "text": "CYPRUS", "geo": [33.15, 34.68], "a": 0.3, "b": 16.2, "fs": 1.1},
         {"kind": "flag_card", "flag": "CY", "geo": [32.70, 34.78], "size_w": 0.09, "a": 1.2, "b": 16.0},
         {"kind": "flag_card", "flag": "TR", "geo": [33.85, 35.38], "size_w": 0.09, "a": 1.4, "b": 16.0},
         {"kind": "label", "text": "GREEN LINE", "geo": [33.35, 35.28], "a": 6.0, "b": 16.0, "fs": 0.8}],
        68.0, 85.6))

    story = {
        "id": "cyprus_divided_remake",
        "title": "Why the island of Cyprus is cut in four",
        "format": "80s",
        "total_hint": 86.0,
        "cam_range": "authored",
        "projection": {"xs": 1.2},
        "grade": {"land": [150, 136, 96], "sea": [24, 86, 118], "land_mix": 0.18},
        "subjects": ["Cyprus", "Turkey", "Greece"],
        "time_aligned": False,
        "ref_stats": {
            "duration": 66.0, "words": 140, "wpm": 160, "hard_cuts": 2,
            "zoom_range_x": 60, "moves_per_10s": 3.0,
            "wpm_windows": [[i * 10, 160] for i in range(8)],
        },
        "cam_policy": {"long_hold_s": 3.4, "sub_gap_s": 2.6, "sub_dist_h": 0.14,
                       "burst_max": 1.2, "target_dv": 2.2},
        "basemap": {"plates": ["cyprus_z10", "cyprus_z8", "eastmed_z6", "europe_north_z6", "world_z4"]},
    }
    dump("cyprus_divided_remake", story, beats)


if __name__ == "__main__":
    market()
    cyprus()
