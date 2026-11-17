#!/usr/bin/env python3
"""Write the Chile and Dingo Fence remake stories and silent timelines."""
import json
import math
import struct
import wave
from pathlib import Path

ROOT = Path("/agent/repos/flipcut-archive/ggt_template/episodes/v2")

CHILE_LINE = [
    [-70.2, -18.4], [-70.0, -23.5], [-70.6, -27.5], [-71.3, -33.0],
    [-72.5, -37.5], [-73.2, -42.0], [-73.6, -46.5], [-72.8, -51.5],
    [-70.9, -53.2], [-67.5, -55.6],
]
ANDES = [
    [-69.4, -18.0], [-68.8, -23.0], [-68.6, -28.0], [-69.8, -33.0],
    [-71.2, -38.5], [-72.0, -43.0], [-72.6, -48.0], [-71.5, -52.0],
]
# The visible approach, all of it water, so the hull stays in the shot
# while the camera flies south. The full Iberia-to-Horn run left the ship
# off the bottom of every frame.
SHIP = [
    [-28.0, -8.0], [-36.0, -18.0], [-48.0, -32.0],
    [-62.0, -42.0], [-74.0, -38.0], [-78.5, -36.0],
]
EARLY = [[
    [-71.7, -32.6], [-70.5, -32.8], [-70.7, -34.5], [-71.2, -36.8],
    [-73.0, -37.0], [-72.4, -34.8], [-71.7, -32.6],
]]
# Surveyed trace: OSM ODbL barrier=fence ways (Dingo / Dog / Wild Dog Barrier
# Fence), chained west to east and thinned to ~0.03°. Far more than 11 points.
FENCE = json.loads(
    (Path(__file__).resolve().parents[2] / "data" / "dingo_fence.json").read_text()
)["points"]
# Ends already name the two tips, so the stations are the stops between them.
STATIONS = [
    {"geo": [146.24, -26.40], "label": "CHARLEVILLE"},
    {"geo": [141.00, -29.00], "label": "CAMERON CORNER"},
]
# Name the tips on the part of the line the wide shot actually holds,
# so the capitals stay on screen for their whole life.
ENDS = [
    {"geo": [141.2, -31.2], "label": "THE BIGHT"},
    {"geo": [147.2, -22.8], "label": "DARLING DOWNS"},
]


def words(say, t0, t1):
    toks = say.split()
    if not toks:
        return []
    step = (t1 - t0) / len(toks)
    return [{"w": w, "a": round(t0 + i * step, 3), "b": round(t0 + (i + 1) * step, 3)}
            for i, w in enumerate(toks)]


def beat(bid, role, t0, t1, say_caps, moves, plate, overlays):
    clauses = []
    n = len(say_caps)
    for i, (say, cap) in enumerate(say_caps):
        a = t0 + (t1 - t0) * i / n
        b = t0 + (t1 - t0) * (i + 1) / n
        assert len(cap.split()) <= 6, cap
        assert b - a <= 3.5 + 1e-6, (bid, b - a)
        clauses.append({"say": say, "cap": cap, "t0": round(a, 3), "t1": round(b, 3),
                        "words": words(say, a, b)})
    return {
        "id": bid, "role": role,
        "say": " ".join(s for s, _ in say_caps),
        "t_hint": [round(t0, 3), round(t1, 3)],
        "clauses_abs": clauses,
        "cam": {"moves": moves},
        "plate": plate,
        "overlays": overlays,
    }


def fill(region, col, a, b, why, alpha=0.5, ease=0.7):
    return {"region": region, "col": col, "a": a, "b": b, "alpha": alpha,
            "ease": ease, "why": why}


def fence_route(a, b, reveal=6.4):
    """The fence is a pipeline: one id, drawn once, continued after that.

    Stations are dots on the build. The names are capitals from `ends`,
    which the stage compiler times to the head. A truck rides `along`
    the same id instead of a second rider system.
    """
    return {
        "kind": "pipeline", "id": "dingo_fence", "pts": FENCE,
        "col": [64, 168, 255], "w_px": 14, "build": reveal, "flow": True,
        "flow_col": [255, 255, 255],
        "stations": [s["geo"] for s in STATIONS],
        "ends": [{"name": e["label"], "geo": e["geo"]} for e in ENDS],
        "a": a, "b": b,
    }


def chile_on_europe():
    """The full mainland coast, north on London and south on Baghdad.

    A stepped subsample lost the taper. This keeps the whole exterior, only
    lightly simplified so the story stays a few thousand vertices.
    """
    import sys
    sys.path.insert(0, "/agent/repos/flipcut-archive/ggt_template/v2core")
    import gv2
    import linework
    from shapely.geometry import Polygon
    rings = gv2.region_rings("Chile")
    main = max(rings, key=len)
    poly = Polygon(main)
    if not poly.is_valid:
        poly = poly.buffer(0)
    if poly.geom_type != "Polygon":
        poly = max(poly.geoms, key=lambda g: g.area)
    coast = poly.simplify(0.012, preserve_topology=True).exterior.coords
    simple = [(float(x), float(y)) for x, y in coast]
    return linework.transplant_rings(
        [simple], [-70.3, -18.4], [-0.12, 51.51], [-67.3, -55.8], [44.37, 33.31])


def chile_story():
    beats = []
    beats.append(beat(
        "b01_hook", "hook", 0.0, 4.8,
        [("Look at this country.", "Look at this country"),
         ("Not the pepper.", "Not the pepper"),
         ("The long one.", "The long one")],
        [[0.0, -40.0, 8.0, 120.0], [1.8, -70.0, -28.0, 42.0], [3.6, -71.0, -35.0, 24.0]],
        {"state": "sat", "fills": [
            fill("Chile", "#E23B3B", 0.35, 4.8, "the country the hook names", 0.58, 0.9),
            fill("South America", "#C4A574", 0.15, 4.6, "the continent under the hook", 0.18, 0.8),
        ]},
        [
            {"kind": "world_card", "tilt": -13, "w": 1.15, "aspect": 0.52,
             "grid": True, "hd": 160, "lon": 10, "lat": 8,
             "pos": [0.5, 0.46], "a": 0.0, "b": 1.15},
            {"kind": "label", "text": "CHILE", "pos": [0.78, 0.16], "a": 1.2, "b": 4.6, "fs": 1.15},
            {"kind": "route", "id": "chile_spine", "pts": CHILE_LINE,
             "col": [255, 60, 48], "w": 0.008, "reveal": 3.2, "a": 0.5, "b": 4.7},
        ],
    ))
    beats.append(beat(
        "b02_length", "setup", 4.8, 8.4,
        [("Four thousand two hundred seventy kilometres.", "Four thousand two hundred seventy kilometres"),
         ("From the top to the bottom.", "From the top to the bottom")],
        [[0.0, -71.0, -36.0, 42.0], [2.2, -70.5, -40.0, 50.0]],
        {"state": "sat", "fills": [
            fill("Chile", "#E23B3B", -0.8, 3.6, "Chile stays lit under the length", 0.58, 0.7),
        ]},
        [
            # offshore, parallel to the country: a straight chord from Arica to
            # the Horn cuts across Argentina
            {"kind": "pathtext", "text": "LOOOONG",
             "pts": [[-74.0, -22.0], [-75.2, -32.0], [-75.8, -42.0], [-74.6, -50.0], [-72.8, -55.0]],
             "fs": 78, "col": [255, 255, 255], "a": 0.15, "b": 3.4},
            {"kind": "measure", "pts": [[-78.0, -18.4], [-78.0, -55.0]],
             "text": "4,270 km", "col": [255, 244, 220], "a": 0.25, "b": 3.4},
            {"kind": "number", "text": "4,270 km", "count": [0, 4270], "unit": "km",
             "dur": 1.8, "sub": "NORTH TO SOUTH", "size_h": 0.055,
             "pos": [0.5, 0.22], "a": 0.35, "b": 3.45},
        ],
    ))
    beats.append(beat(
        "b03_europe", "turn", 8.4, 14.2,
        [("Lay that length across Europe.", "Lay that length across Europe"),
         ("It reaches from London.", "It reaches from London"),
         ("All the way to Baghdad.", "All the way to Baghdad")],
        # already on Europe at the beat boundary: the reference has the red
        # outline down by 9.0 s, not still over the Atlantic
        [[0.0, 16.0, 42.0, 36.0, "hard"], [2.4, 20.0, 40.0, 30.0], [4.8, 22.0, 38.0, 26.0]],
        {"state": "sat", "fills": [
            fill(chile_on_europe(), "#E23B3B", 0.15, 5.7,
                 "Chile's own outline, set between London and Baghdad", 0.72, 0.7),
        ]},
        [
            {"kind": "measure", "pts": [[-0.12, 51.51], [44.37, 33.31]],
             "text": "4,105 km", "col": [255, 230, 90], "a": 0.4, "b": 5.6},
            {"kind": "capital", "text": "LONDON", "geo": [-0.12, 51.51], "a": 0.3, "b": 5.85},
            {"kind": "capital", "text": "BAGHDAD", "geo": [44.37, 33.31], "a": 0.6, "b": 5.85},
            {"kind": "number", "text": "4,105 km", "sub": "2,551 mi", "size_h": 0.048,
             "pos": [0.72, 0.16], "a": 0.45, "b": 5.85},
        ],
    ))
    beats.append(beat(
        "b04_width", "turn", 14.2, 18.2,
        [("In places it is narrow.", "In places it is narrow"),
         ("Barely ninety kilometres wide.", "Barely ninety kilometres wide")],
        [[0.0, -30.0, 5.0, 70.0], [1.5, -71.2, -32.0, 14.0], [3.1, -71.3, -31.6, 8.5]],
        {"state": "sat", "fills": [
            fill("Chile", "#E23B3B", 0.4, 3.9, "back on Chile for the width", 0.5, 0.6),
        ]},
        [
            {"kind": "label", "text": "NARROW", "pos": [0.5, 0.14], "a": 0.05, "b": 1.6},
            {"kind": "measure", "pts": [[-71.65, -31.6], [-70.55, -31.6]],
             "text": "90 km", "col": [255, 255, 255], "a": 1.5, "b": 3.85},
            {"kind": "number", "text": "90 km", "count": [0, 90], "unit": "km",
             "dur": 1.1, "sub": "AT THE WAIST", "size_h": 0.06,
             "pos": [0.5, 0.18], "a": 0.15, "b": 3.85},
        ],
    ))
    beats.append(beat(
        "b05_before", "setup", 18.2, 24.4,
        [("Before the fifteen hundreds,", "Before the fifteen hundreds"),
         ("many nations lived here.", "many nations lived here"),
         ("The land was not empty.", "The land was not empty")],
        [[0.0, -64.0, -28.0, 38.0, "hard"], [2.6, -71.0, -35.0, 18.0]],
        {"state": "sepia", "fills": [
            fill("Chile", "#C4553A", 0.4, 6.1, "the land the people already lived on", 0.4, 0.8),
        ]},
        [
            {"kind": "archive", "src": "graphics/chile_parchment.png", "size": 0.62,
             "tilt": -3.5, "pos": [0.5, 0.40], "a": 0.2, "b": 3.6},
            {"kind": "display", "text": "15th CENTURY", "size_h": 0.045,
             "pos": [0.5, 0.16], "a": 0.3, "b": 3.4},
            {"kind": "prop", "icon": "person_hiker_a", "id": "locals_a", "h": 0.11,
             "why": "nations lived here", "static": True,
             "pos": [0.30, 0.40], "a": 0.8, "b": 5.8},
            {"kind": "prop", "icon": "person_woman", "id": "locals_b", "h": 0.10,
             "why": "nations lived here", "static": True,
             "pos": [0.66, 0.42], "a": 1.2, "b": 5.9},
        ],
    ))
    beats.append(beat(
        "b06_ships", "turn", 24.4, 33.0,
        [("Then ships crossed the ocean.", "Then ships crossed the ocean"),
         ("People were already there.", "People were already there"),
         ("The coast was not empty.", "The coast was not empty")],
        [[0.0, -36.0, -14.0, 32.0, "hard"], [2.8, -46.0, -30.0, 30.0],
         [5.6, -68.0, -36.0, 22.0], [7.6, -73.6, -33.8, 14.0]],
        {"state": "sat", "fills": [
            fill("Chile", "#E23B3B", 4.8, 8.5, "the coast the ship is sailing toward", 0.45, 0.7),
        ]},
        [
            {"kind": "archive", "src": "graphics/chile_beach.png", "size": 0.70,
             "tilt": 2.0, "pos": [0.5, 0.40], "a": 0.15, "b": 3.8},
            {"kind": "route", "id": "crossing", "pts": SHIP, "col": [255, 214, 80],
             "w": 0.006, "reveal": 6.6, "flow": True, "a": 0.2, "b": 8.4},
            {"kind": "prop", "icon": "galleon", "id": "galleon", "path": SHIP,
             "why": "ships crossed the ocean", "h": 0.055, "span": [0.12, 0.42],
             "span_fixed": True, "a": 0.8, "b": 6.4},
            {"kind": "label", "text": "IBERIA", "pos": [0.22, 0.16], "a": 0.6, "b": 3.2},
            {"kind": "label", "text": "OFF CHILE", "pos": [0.72, 0.16], "a": 5.2, "b": 8.2},
        ],
    ))
    beats.append(beat(
        "b07_empires", "turn", 33.0, 39.2,
        [("Spain held the west.", "Spain held the west"),
         ("Portugal held the east.", "Portugal held the east"),
         ("Nearly the whole continent.", "Nearly the whole continent")],
        [[0.0, -62.0, -18.0, 46.0], [2.8, -58.0, -16.0, 40.0]],
        {"state": "sat", "fills": [
            fill("Spain", "#D23A2F", 0.3, 6.0, "Spain's claim, named in the line", 0.0, 0.2),
            fill("Argentina", "#D23A2F", 0.5, 6.0, "Spanish America, the west of the continent", 0.55, 0.9),
            fill("Peru", "#D23A2F", 0.7, 6.0, "Spanish America", 0.55, 0.9),
            fill("Bolivia", "#D23A2F", 0.9, 6.0, "Spanish America", 0.55, 0.9),
            fill("Chile", "#D23A2F", 1.0, 6.0, "Spanish America", 0.55, 0.9),
            fill("Colombia", "#D23A2F", 1.1, 6.0, "Spanish America", 0.5, 0.9),
            fill("Brazil", "#2E7D4F", 1.6, 6.1, "Portugal held Brazil", 0.55, 0.9),
        ]},
        [
            {"kind": "label", "text": "SPAIN", "pos": [0.28, 0.18], "a": 0.05, "b": 6.3},
            {"kind": "label", "text": "PORTUGAL", "pos": [0.72, 0.18], "a": 0.15, "b": 6.3},
            {"kind": "label", "text": "Chile", "pos": [0.22, 0.40], "a": 0.2, "b": 5.6},
            {"kind": "label", "text": "Bolivia", "pos": [0.50, 0.36], "a": 0.4, "b": 5.6},
            {"kind": "label", "text": "Peru", "pos": [0.22, 0.28], "a": 0.5, "b": 5.6},
        ],
    ))
    beats.append(beat(
        "b08_shape", "turn", 39.2, 46.0,
        [("Chile sat in the middle.", "Chile sat in the middle"),
         ("East was already closed.", "East was already closed"),
         ("So the country grew south.", "So the country grew south")],
        [[0.0, -71.2, -35.0, 16.0], [2.4, -71.5, -38.0, 20.0], [4.6, -72.0, -42.0, 22.0]],
        {"state": "sat", "fills": [
            fill(EARLY, "#F2C14E", 0.2, 3.2, "Chile's first short outline, before it grew south", 0.62, 0.7),
            fill("Chile", "#E23B3B", 3.0, 6.7, "the country as it lengthens south", 0.5, 0.9),
            fill("Argentina", "#8FB7D6", 0.4, 6.6, "the neighbour that closed the east", 0.35, 0.6),
        ]},
        [
            {"kind": "route", "pts": [[-71.2, -34.6], [-68.4, -34.2]], "head": True,
             "col": [255, 210, 60], "w": 0.006, "reveal": 1.3, "a": 1.6, "b": 3.4},
            {"kind": "label", "text": "CLOSED", "pos": [0.5, 0.16], "a": 0.05, "b": 3.2},
            {"kind": "route", "id": "chile_south", "pts": CHILE_LINE[3:],
             "col": [255, 70, 55], "w": 0.007, "reveal": 2.8, "flow": True,
             "head": True, "a": 3.2, "b": 6.7},
            {"kind": "label", "text": "CONCEPCION", "pos": [0.80, 0.56], "a": 3.8, "b": 6.4, "fs": 0.85},
        ],
    ))
    beats.append(beat(
        "b09_andes", "payoff", 46.0, 54.5,
        [("The Andes block the east.", "The Andes block the east"),
         ("The longest mountains on earth.", "The longest mountains on earth"),
         ("Pinned against the ocean.", "Pinned against the ocean")],
        [[0.0, -71.4, -33.5, 12.0], [2.8, -72.0, -38.0, 16.0], [5.6, -71.2, -36.0, 20.0]],
        {"state": "sat", "fills": [
            fill("Chile", "#E23B3B", -0.6, 8.4, "Chile stays under the mountain line", 0.42, 0.5),
        ]},
        [
            {"kind": "route", "id": "andes", "pts": ANDES, "col": [255, 140, 40],
             "w": 0.007, "reveal": 4.2, "flow": True, "a": 0.3, "b": 8.3},
            {"kind": "label", "text": "NORTH", "pos": [0.78, 0.16], "a": 0.4, "b": 3.2},
            {"kind": "label", "text": "THE ANDES", "pos": [0.78, 0.28], "a": 1.6, "b": 8.0},
            {"kind": "label", "text": "SOUTH", "pos": [0.78, 0.40], "a": 4.0, "b": 8.2},
            {"kind": "label", "text": "PACIFIC", "pos": [0.16, 0.22], "a": 3.4, "b": 8.2},
        ],
    ))
    beats.append(beat(
        "b10_south", "payoff", 54.5, 63.0,
        [("It could not grow wider.", "It could not grow wider"),
         ("So it grew longer.", "So it grew longer"),
         ("All the way to the tip.", "All the way to the tip")],
        [[0.0, -72.0, -42.0, 24.0], [3.0, -72.0, -48.0, 22.0], [6.0, -70.0, -52.0, 26.0]],
        {"state": "sat", "fills": [
            fill("Chile", "#E23B3B", 0.2, 8.4, "the southward growth", 0.55, 1.2),
        ]},
        [
            {"kind": "route", "id": "chile_spine", "pts": CHILE_LINE,
             "col": [255, 64, 48], "w": 0.007, "a": 0.2, "b": 8.3},
            {"kind": "label", "text": "ARICA", "pos": [0.78, 0.14], "a": 0.4, "b": 3.4},
            {"kind": "label", "text": "SANTIAGO", "pos": [0.78, 0.26], "a": 0.8, "b": 4.6},
            {"kind": "label", "text": "PUNTA ARENAS", "pos": [0.78, 0.38], "a": 3.2, "b": 7.2},
            {"kind": "label", "text": "CAPE HORN", "pos": [0.78, 0.50], "a": 5.0, "b": 8.2},
        ],
    ))
    beats.append(beat(
        "b11_war", "turn", 63.0, 71.0,
        [("A war in the north.", "A war in the north"),
         ("Peru and Bolivia fought.", "Peru and Bolivia fought"),
         ("Chile took the desert coast.", "Chile took the desert coast")],
        [[0.0, -70.5, -28.0, 26.0], [2.8, -70.2, -22.0, 20.0], [5.6, -70.3, -19.5, 14.0]],
        {"state": "sat", "fills": [
            fill("Peru", "#3D7EDB", 0.4, 7.8, "Peru, named in the war", 0.55, 0.8),
            fill("Bolivia", "#F2C14E", 0.8, 7.9, "Bolivia, named in the war", 0.55, 0.8),
            fill("Chile", "#E23B3B", 1.4, 7.9, "Chile annexes the desert coast", 0.58, 0.9),
        ]},
        [
            {"kind": "route", "id": "desert_coast", "pts": [[-70.4, -18.3], [-70.5, -24.5]],
             "head": True, "col": [255, 70, 60], "w": 0.007, "reveal": 2.4,
             "flow": True, "a": 2.2, "b": 7.8},
            {"kind": "label", "text": "ARICA", "pos": [0.72, 0.18], "a": 2.3, "b": 7.4},
            {"kind": "label", "text": "ANTOFAGASTA", "pos": [0.72, 0.32], "a": 4.0, "b": 7.6},
            {"kind": "label", "text": "PERU", "region": "Peru", "a": 0.5, "b": 7.6},
            {"kind": "label", "text": "BOLIVIA", "region": "Bolivia", "a": 0.9, "b": 7.7},
        ],
    ))
    beats.append(beat(
        "b12_inland", "payoff", 71.0, 80.6,
        [("Bolivia lost its ocean.", "Bolivia lost its ocean"),
         ("It has been inland since.", "It has been inland since"),
         ("This long thin country.", "This long thin country")],
        [[0.0, -68.0, -20.0, 22.0], [3.2, -67.0, -17.5, 16.0], [6.6, -70.5, -35.0, 42.0]],
        {"state": "sat", "fills": [
            fill("Bolivia", "#3D7EDB", 0.2, 6.4, "Bolivia, now inland", 0.55, 0.7),
            fill("Chile", "#E23B3B", 0.3, 9.5, "the long thin country at the close", 0.58, 0.6),
            fill("Peru", "#7EB6E8", 0.3, 6.2, "Peru stays on the coast Bolivia lost", 0.4, 0.6),
        ]},
        [
            {"kind": "eyes", "geo": [-65.5, -17.0], "size": 0.045, "a": 0.8, "b": 6.0},
            {"kind": "label", "text": "NO COAST", "pos": [0.72, 0.36], "a": 1.2, "b": 6.2},
            {"kind": "label", "text": "Bolivia", "pos": [0.62, 0.22], "a": 0.2, "b": 6.0},
            {"kind": "label", "text": "Chile", "pos": [0.22, 0.22], "a": 0.3, "b": 6.0},
            {"kind": "label", "text": "Peru", "pos": [0.22, 0.34], "a": 0.4, "b": 6.0},
            {"kind": "number", "text": "4,270 km", "sub": "STILL THIS LONG", "size_h": 0.05,
             "pos": [0.5, 0.14], "a": 6.4, "b": 9.4},
            {"kind": "route", "id": "chile_spine", "pts": CHILE_LINE,
             "col": [255, 64, 48], "w": 0.006, "a": 6.2, "b": 9.45},
        ],
    ))
    return pack(
        "chile_long_thin_remake",
        "Why Chile is so long and so thin",
        80.6,
        {"video": "mB1U5W8nwTg", "duration": 80.6, "words": 231, "wpm": 172,
         "hard_cuts": 4, "zoom_range_x": 12, "moves_per_10s": 2.7,
         "cut_times": [18.2, 24.4]},
        {"land": [126, 118, 78], "sea": [30, 96, 118]},
        ["Chile", "South America", "Argentina", "Brazil", "Peru", "Bolivia",
         "Spain", "Portugal", "United Kingdom", "Iraq", "Colombia"],
        beats,
    )


def dingo_story():
    beats = []
    beats.append(beat(
        "b01_hook", "hook", 0.0, 4.2,
        [("Look at Australia.", "Look at Australia"),
         ("Most of it is outback.", "Most of it is outback")],
        # North-up: Asia along the top, Australia in the lower middle, ocean around it.
        [[0.0, 134.0, -20.0, 108.0], [1.2, 134.4, -21.5, 96.0], [2.6, 135.0, -24.0, 72.0]],
        {"state": "sat", "fills": [
            fill("Australia", "#E8873A", 0.4, 4.1, "the country the hook names", 0.34, 0.7),
        ]},
        [
            {"kind": "label", "text": "AUSTRALIA", "pos": [0.5, 0.62], "fs": 0.72,
             "a": 1.5, "b": 3.9},
        ],
    ))
    beats.append(beat(
        "b02_find", "setup", 4.2, 9.4,
        [("Somewhere in that red dirt", "Somewhere in that red dirt"),
         ("is a fence.", "is a fence"),
         ("You can see it from above.", "You can see it from above")],
        # The base map stays wide enough that the continent is still readable
        # around the glass. The loupe, not the camera, does the magnification.
        [[0.0, 142.0, -20.0, 52.0], [1.8, 148.0, -25.0, 32.0], [3.6, 149.0, -26.2, 24.0]],
        {"state": "sat", "fills": [
            fill("Australia", "#E8873A", -0.4, 5.1, "Australia stays under the search", 0.28, 0.4),
        ]},
        [
            {"kind": "route", "id": "fence_find", "pts": [[148.2, -26.55], [149.8, -26.55]],
             "col": [255, 255, 255], "w": 0.01, "reveal": 1.4, "a": 1.4, "b": 5.05},
            {"kind": "loupe", "geo": [149.0, -26.55], "hd": 3.2, "zoom": 2.6, "r": 0.48,
             "pos": [0.50, 0.44],
             "line": [[148.15, -26.55], [149.85, -26.55]],
             "a": 0.35, "b": 5.05},
        ],
    ))
    beats.append(beat(
        "b03_draw", "turn", 9.4, 18.2,
        [("It crosses three states.", "It crosses three states"),
         ("Five thousand six hundred fourteen kilometres.", "Five thousand six hundred fourteen kilometres"),
         ("The longest fence on earth.", "The longest fence on earth")],
        # pull out to the whole country while the line draws, the way the
        # reference holds Australia in frame with the live kilometre count
        # wide enough that Asia sits above Australia, as in the 14 s frame
        # Australia small enough that Asia, New Zealand and the southern ocean
        # stay in frame while the line draws, matching the 14 s and 16 s plates.
        [[0.0, 136.0, -22.0, 78.0], [2.6, 138.0, -24.0, 70.0],
         [5.2, 140.0, -26.0, 62.0], [7.6, 142.0, -27.0, 48.0]],
        {"state": "sat", "fills": [
            fill("Australia", "#E8873A", -0.4, 8.7, "the land the fence is drawn on", 0.32, 0.5),
        ]},
        [
            # birth 12.0 s, done at 16.0 s: halfway at 14 s is ~2,800 km, matching the frame
            fence_route(2.6, 7.4, reveal=4.0),
            # linear, so 14.0 s (2.1 s into the count) reads about 2,900 km
            # and 16.0 s has already landed on 5,614
            {"kind": "number", "text": "5,614 km", "count": [0, 5614], "unit": "km",
             "count_ease": "linear", "dur": 4.0, "sub": "(3,488 mi)", "size_h": 0.042,
             "col": [255, 214, 48], "pos": [0.46, 0.24], "a": 2.5, "b": 8.3},
            {"kind": "label", "text": "Queensland", "pos": [0.72, 0.36], "fs": 0.62,
             "a": 6.0, "b": 8.4},
            {"kind": "label", "text": "New South Wales", "pos": [0.80, 0.40], "fs": 0.58,
             "a": 6.4, "b": 8.2},
            {"kind": "label", "text": "South Australia", "pos": [0.18, 0.32], "fs": 0.58,
             "a": 6.3, "b": 8.5},
        ],
    ))
    beats.append(beat(
        "b04_scale", "turn", 18.2, 26.0,
        [("Stretch that fence out.", "Stretch that fence out"),
         ("It matches London to New York.", "It matches London to New York"),
         ("One wire, one ocean.", "One wire, one ocean")],
        # out to the London–New York line, then back: at 22 s the reference
        # is already on Australia again, with the fence still drawn
        # the left pane stays on Australia while the split is up; the flight
        # away only starts once the second camera has gone
        # The London comparison is the split, not a flight across the globe.
        # A globe flight was a 289 px/frame spike against the other moves.
        [[0.0, 136.0, -24.0, 58.0], [2.4, 140.0, -27.5, 36.0],
         [4.8, 136.5, -25.0, 48.0], [6.8, 137.0, -26.0, 44.0]],
        {"state": "sat", "fills": [
            fill("United Kingdom", "#F0C24A", 0.3, 3.2, "London, one end of the comparison", 0.45, 0.5),
            fill("United States of America", "#7EB6E8", 0.5, 3.2, "New York, the other end", 0.4, 0.5),
            fill("Australia", "#E8873A", 3.4, 7.7, "back on Australia with the fence still drawn", 0.35, 0.5),
        ]},
        [
            {"kind": "split", "seam": 0.50, "side": "right",
             "right": {"lon": -36.0, "lat": 48.0, "hd": 70.0},
             "measure": [[-0.12, 51.51], [-74.01, 40.71]],
             "measure_text": "5,585 km", "a": 0.15, "b": 3.2},
            fence_route(0.0, 7.2, reveal=4.0),
            {"kind": "number", "text": "5,614 km", "sub": "(3,488 mi)", "size_h": 0.04,
             "col": [255, 214, 48], "pos": [0.5, 0.16], "a": 3.4, "b": 7.4},
            {"kind": "prop", "icon": "dingo", "id": "dingo_on_fence",
             "why": "the animal the fence is there to stop", "h": 0.13,
             "path": [[141.2, -28.4], [142.4, -29.0]], "span": [0.35, 0.65],
             "span_fixed": True, "a": 3.35, "b": 5.0},
        ],
    ))
    beats.append(beat(
        "b05_speed", "turn", 26.0, 36.2,
        [("The fence keeps dingoes out.", "The fence keeps dingoes out"),
         ("A dingo can run sixty.", "A dingo can run sixty"),
         ("Kilometres an hour.", "Kilometres an hour")],
        [[0.0, 136.0, -26.0, 32.0, "hard"], [2.2, 137.0, -26.4, 29.0],
         [4.6, 138.0, -27.0, 26.0], [7.2, 137.2, -26.2, 30.0]],
        {"state": "blueprint", "fills": []},
        [
            {"kind": "number", "text": "60 km/h", "count": [0, 60], "unit": "km/h",
             "dur": 2.4, "sub": "A DINGO", "size_h": 0.07,
             "pos": [0.5, 0.22], "a": 2.2, "b": 8.4},
            {"kind": "prop", "icon": "dingo", "id": "dingo", "why": "the fence keeps dingoes out",
             "h": 0.22, "geo": [132.5, -24.8], "static": True, "a": 0.15, "b": 9.6},
            {"kind": "prop", "icon": "sheep", "id": "sheep", "why": "the stock the fence protects",
             "h": 0.12, "geo": [147.5, -23.8], "static": True, "land_only": True,
             "a": 0.35, "b": 2.6},
            {"kind": "prop", "icon": "kangaroo", "id": "kangaroo", "why": "animals of the outback",
             "h": 0.26, "geo": [142.5, -29.2], "static": True, "land_only": True,
             "a": 2.8, "b": 9.8},
            {"kind": "label", "text": "DINGOES", "pos": [0.28, 0.18], "a": 0.4, "b": 9.8},
            {"kind": "label", "text": "STOCK", "pos": [0.84, 0.62], "a": 0.6, "b": 3.0},
        ],
    ))
    beats.append(beat(
        "b06_built", "setup", 36.2, 46.4,
        [("Crews built it by hand.", "Crews built it by hand"),
         ("Stations still stand on it.", "Stations still stand on it"),
         ("The wire did not arrive finished.", "The wire did not arrive finished")],
        [[0.0, 141.0, -28.0, 18.0, "hard"], [1.8, 144.0, -27.0, 15.0],
         [4.0, 147.2, -26.0, 12.0], [6.4, 145.2, -27.4, 16.0], [8.4, 143.0, -28.0, 18.0]],
        {"state": "sepia", "fills": [
            fill("Australia", "#C4A574", 0.2, 10.0, "the outback the crews worked", 0.28, 0.7),
        ]},
        [
            fence_route(0.9, 9.2, reveal=4.0),
            {"kind": "prop", "icon": "truck", "id": "fence_truck",
             "why": "crews travel the fence as it is built", "h": 0.07,
             "land_only": True, "span_fixed": True,
             "path": [[142.0, -28.6], [144.2, -27.2], [146.6, -26.5], [148.8, -26.6]],
             "a": 1.0, "b": 8.4},
            {"kind": "prop", "icon": "person_worker", "id": "crew_a", "h": 0.09,
             "why": "crews built it by hand", "static": True, "land_only": True,
             "geo": [147.2, -25.2], "a": 0.6, "b": 9.4},
            {"kind": "prop", "icon": "person_man", "id": "crew_b", "h": 0.085,
             "why": "crews built it by hand", "static": True, "land_only": True,
             "geo": [144.6, -24.4], "a": 1.1, "b": 9.4},
        ],
    ))
    beats.append(beat(
        "b07_heat", "payoff", 46.4, 54.2,
        [("North of the wire,", "North of the wire"),
         ("the dingoes stayed.", "the dingoes stayed"),
         ("The fence was already there.", "The fence was already there")],
        [[0.0, 134.0, -25.0, 34.0, "hard"], [1.6, 135.0, -25.2, 32.0],
         [3.4, 136.0, -25.6, 28.0], [5.6, 135.4, -25.2, 30.0]],
        {"state": "sat", "fills": [
            fill("Australia", "#E8873A", 0.2, 7.7, "Australia under the heat", 0.3, 0.6),
        ]},
        [
            fence_route(0.0, 7.2, reveal=4.0),
            {"kind": "danger", "geo": [133.5, -23.5], "r": 0.22, "skull": False,
             "col": [210, 40, 30], "a": 0.5, "b": 7.5, "grow": 1.1},
            {"kind": "prop", "icon": "person_worker", "id": "crew_a", "h": 0.08,
             "why": "the fence was already there", "static": True, "land_only": True,
             "geo": [146.4, -26.55], "a": -9.6, "b": 5.5},
        ],
    ))
    beats.append(beat(
        "b08_close", "payoff", 54.2, 62.12,
        [("The line is still there.", "The line is still there"),
         ("Five thousand six hundred kilometres.", "Five thousand six hundred kilometres"),
         ("Of wire across the outback.", "Of wire across the outback")],
        [[0.0, 140.0, -28.5, 18.0], [3.4, 142.0, -28.0, 22.0]],
        {"state": "sat", "fills": [
            fill("Australia", "#E8873A", -0.4, 7.8, "Australia at the close", 0.38, 0.5),
        ]},
        [
            fence_route(0.15, 7.4, reveal=4.0),
            {"kind": "number", "text": "5,614 km", "sub": "STILL STANDING", "size_h": 0.055,
             "pos": [0.5, 0.14], "a": 0.0, "b": 7.7},
            {"kind": "label", "text": "STOCK", "geo": [145.5, -30.5], "a": 1.2, "b": 7.5},
            {"kind": "label", "text": "DINGOES", "geo": [138.0, -24.5], "a": 1.6, "b": 7.5},
        ],
    ))
    story, tl = pack(
        "dingo_fence_remake",
        "The world's longest fence",
        62.12,
        {"video": "iZS0b9U9UPs", "duration": 62.12, "words": 160, "wpm": 155,
         "hard_cuts": 5, "zoom_range_x": 14, "moves_per_10s": 2.4,
         "wpm_windows": [[0, 138], [5, 126], [10, 102], [15, 108], [20, 102],
                         [25, 78], [30, 78], [35, 90], [40, 96], [45, 96],
                         [50, 102], [55, 110], [60, 113]],
         "cut_times": [26.0, 36.2, 46.4]},
        {"land": [168, 112, 74], "sea": [26, 88, 112]},
        ["Australia", "United Kingdom", "United States of America"],
        beats,
    )
    # Land-bbox floors measured on the matched stills. A regression that
    # reframes a beat falls through min_iou.
    floors = {0: 0.28, 2: 0.65, 8: 0.75, 14: 0.60, 16: 0.72, 22: 0.75,
              28: 0.28, 32: 0.40, 40: 0.85, 48: 0.72, 52: 0.85, 60: 0.50}
    # The opening captions are the map and the line. A prop on every one of
    # them would sit on the wide plate. Later beats bring the animals and crews.
    story["prop_density"] = 0
    story["framing"] = [
        {"ref": f"ref_stills/t{t:05.2f}.jpg", "ours": f"ours/t{t:05.2f}.jpg",
         "min_iou": floors[t]}
        for t in (0, 2, 8, 14, 16, 22, 28, 32, 40, 48, 52, 60)
    ]
    return story, tl


def pack(eid, title, total, ref, grade, subjects, beats):
    story_beats = []
    tl_beats = []
    for b in beats:
        clauses = []
        for i, c in enumerate(b["clauses_abs"]):
            clauses.append({"i": i, "say": c["say"], "cap": c["cap"],
                            "t0": c["t0"], "t1": c["t1"], "words": c["words"]})
        tl_beats.append({"id": b["id"], "role": b["role"], "say": b["say"],
                         "t0": b["t_hint"][0], "t1": b["t_hint"][1], "clauses": clauses, "words": []})
        story_beats.append({
            "id": b["id"], "role": b["role"], "say": b["say"], "t_hint": b["t_hint"],
            "clauses": [{"say": c["say"], "cap": c["cap"]} for c in b["clauses_abs"]],
            "cam": b["cam"], "plate": b["plate"], "overlays": b["overlays"],
        })
    story = {
        "id": eid, "title": title, "format": "80s" if total > 70 else "60s",
        "total_hint": total, "cam_range": "authored", "time_aligned": True,
        "autodirect": {"ease": True, "props": False},
        "subjects": subjects,
        "ref_stats": ref,
        "audio_first": {"wpm_target": ref["wpm"], "clause_max_s": 3.4,
                        "pause_s": [0.12, 0.22], "first_word_s": 0.08,
                        "mix": {"bed": None, "sfx": "entrance_only", "lufs": -14}},
        "projection": {"xs": 1.2},
        "grade": grade,
        "basemap": {"plates": ["world_z4", "chile_waist", "australia_z6", "australia_fence"]},
        "beats": story_beats,
    }
    tl = {"total": total, "beats": tl_beats, "words": [],
          "voice": None, "note": "silent timeline; Supertonic was not available"}
    return story, tl


def silent_wav(path, seconds, sr=48000):
    n = int(seconds * sr)
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "w") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(b"\x00\x00" * n)


def main():
    for name, builder in (("chile_long_thin_remake", chile_story),
                          ("dingo_fence_remake", dingo_story)):
        story, tl = builder()
        ep = ROOT / name
        (ep / "out").mkdir(parents=True, exist_ok=True)
        (ep / "ref_stills").mkdir(parents=True, exist_ok=True)
        (ep / "story_v2.json").write_text(json.dumps(story, indent=1, ensure_ascii=False))
        wav = ep / "out" / "silence.wav"
        silent_wav(wav, tl["total"] + 0.5)
        tl["voice"] = str(wav)
        (ep / "out" / "master_timeline.json").write_text(json.dumps(tl, indent=1))
        # join looks for this name
        silent_wav(ep / "out" / "mix_83s.wav", tl["total"] + 0.5)
        print(name, "beats", len(story["beats"]), "total", tl["total"])


if __name__ == "__main__":
    main()
