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
    for i, item in enumerate(say_caps):
        if len(item) == 4:
            say, cap, a, b = item
        else:
            say, cap = item
            a = t0 + (t1 - t0) * i / n
            b = t0 + (t1 - t0) * (i + 1) / n
        assert len(cap.split()) <= 6, cap
        assert b - a <= 3.5 + 1e-6, (bid, cap, b - a)
        clauses.append({"say": say, "cap": cap, "t0": round(a, 3), "t1": round(b, 3),
                        "words": words(say, a, b)})
    return {
        "id": bid, "role": role,
        "say": " ".join(item[0] for item in say_caps),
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
    """One blue fence, drawn east to west, with a white casing and no stations.

    The reference line is a stroke on the satellite, not a pipeline with
    pump markers or endpoint names. It is authored once and held.
    """
    return {
        "kind": "route", "id": "dingo_fence", "pts": list(reversed(FENCE)),
        "col": [70, 176, 255], "casing": [255, 255, 255], "w": 0.012,
        "reveal": reveal, "a": a, "b": b,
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
    """The reference's captions, timing and framing. Chile stays paused."""
    beats = []
    # 0-3.5 s: upside down, then the same wide view the right way up.
    beats.append(beat(
        "b01_flip", "hook", 0.0, 3.55,
        [("Look at Australia", "Look at Australia", 1.55, 2.65),
         ("that's better", "that's better", 2.65, 3.55)],
        [[0.0, 136.0, -24.0, 170.0, "glide", 180],
         [2.15, 136.0, -24.0, 120.0, "glide", 0]],
        {"state": "sat", "fills": [
            fill("Australia", "#000000", 0.2, 3.4, "the country the opener names", 0.0, 0.2),
        ]},
        [],
    ))
    beats.append(beat(
        "b02_look", "setup", 3.55, 7.3,
        [("a closer look", "a closer look", 3.55, 5.3),
         ("not there", "not there", 5.3, 7.3)],
        [[0.0, 136.0, -24.0, 120.0, "glide", 0],
         [2.6, 136.0, -24.0, 120.0, "glide", 0]],
        {"state": "sat", "fills": []},
        [],
    ))
    beats.append(beat(
        "b03_fence", "turn", 7.3, 11.2,
        [("That's a fence", "That's a fence", 7.3, 9.2),
         ("any fence", "any fence", 9.2, 11.2)],
        [[0.0, 136.0, -24.0, 120.0], [2.6, 136.0, -24.0, 120.0]],
        {"state": "sat", "fills": []},
        [
            {"kind": "loupe", "geo": [145.6, -26.4], "hd": 2.2, "zoom": 4.2,
             "r": 0.46, "pos": [0.50, 0.40], "desert": True, "arrow": True, "hand": True,
             "line": [[143.4, -26.45], [147.6, -26.35]],
             "line_bed": [150, 96, 48], "line_ink": [236, 206, 150],
             "a": 0.15, "b": 3.8},
        ],
    ))
    beats.append(beat(
        "b04_count", "turn", 11.2, 15.7,
        [("in the world", "in the world", 11.2, 13.05),
         ("five and a half", "five and a half", 13.05, 15.7)],
        [[0.9, 138.0, -28.0, 150.0], [2.8, 138.0, -28.0, 150.0]],
        {"state": "sat", "fills": []},
        [
            fence_route(0.35, 12.3, reveal=5.2),
            {"kind": "number", "text": "2,927 km", "sub": "(1,819 mi)",
             "size_h": 0.030, "col": [255, 214, 32], "pos": [0.40, 0.46],
             "bracket": True, "a": 1.5, "b": 4.4},
        ],
    ))
    beats.append(beat(
        "b05_states", "payoff", 15.7, 19.6,
        [("three Australian states", "three Australian states", 15.7, 17.6),
         ("the distance", "the distance", 17.6, 19.6)],
        [[0.0, 138.0, -28.0, 150.0], [2.2, 138.0, -28.0, 150.0]],
        {"state": "sat", "fills": [
            fill("Australia|Queensland", "#F4F7FB", 0.05, 3.8, "Queensland under the fence", 0.55, 0.35),
            fill("Australia|New South Wales", "#F4F7FB", 0.15, 3.8, "New South Wales under the fence", 0.55, 0.35),
            fill("Australia|South Australia", "#F4F7FB", 0.25, 3.8, "South Australia under the fence", 0.50, 0.35),
        ]},
        [
            {"kind": "number", "text": "5,614 km", "sub": "(3,488 mi)",
             "size_h": 0.032, "col": [255, 214, 32], "pos": [0.38, 0.42],
             "bracket": True, "a": 0.1, "b": 3.8},
            {"kind": "label", "text": "Queensland", "geo": [153.4, -20.2], "fs": 0.42, "a": 0.2, "b": 3.8},
            {"kind": "label", "text": "New South Wales", "geo": [153.8, -32.4], "fs": 0.40, "a": 0.35, "b": 3.8},
            {"kind": "label", "text": "South Australia", "geo": [132.4, -29.6], "fs": 0.38, "a": 0.5, "b": 3.8},
        ],
    ))
    beats.append(beat(
        "b06_guy", "turn", 19.6, 23.7,
        [("to New York", "to New York", 19.6, 21.3),
         ("this guy", "this guy", 21.3, 23.7)],
        [[2.3, 140.0, -26.0, 52.0], [3.4, 140.0, -26.0, 52.0]],
        {"state": "sat", "fills": []},
        [
            {"kind": "split", "seam": 0.52, "side": "right",
             "right": {"lon": -40.0, "lat": 42.0, "hd": 55.0},
             "measure": [[-0.12, 51.51], [-74.01, 40.71]],
             "measure_text": "5,585 km", "a": 0.0, "b": 1.55},
            {"kind": "prop", "icon": "dingo", "id": "dingo_sil", "why": "this guy",
             "h": 0.13, "geo": [141.2, -28.6], "silhouette": True, "arrow": True,
             "static": True, "a": 1.55, "b": 4.0},
        ],
    ))
    beats.append(beat(
        "b07_blue", "turn", 23.7, 36.0,
        [("It's a wild dog", "It's a wild dog", 23.7, 25.5),
         ("of a medium-sized dog", "of a medium-sized dog", 25.5, 27.4),
         ("speeds of up to", "speeds of up to", 27.4, 29.6),
         ("per hour", "per hour", 29.6, 31.5),
         ("were kangaroos", "were kangaroos", 31.5, 33.6),
         ("and other smaller animals", "and other smaller animals", 33.6, 36.0)],
        [[0.0, 136.0, -26.0, 40.0, "hard"], [6.0, 136.0, -26.0, 40.0],
         [10.0, 136.0, -26.0, 40.0]],
        {"state": "grid", "fills": []},
        [
            {"kind": "prop", "icon": "dingo", "id": "dingo_stand", "why": "It's a wild dog",
             "h": 0.42, "pos": [0.50, 0.30], "allow_screen": True, "sticker": True,
             "a": 0.05, "b": 7.7},
            {"kind": "prop", "icon": "treadmill", "id": "tread", "why": "speeds of up to",
             "h": 0.15, "pos": [0.50, 0.56], "allow_screen": True, "sticker": True,
             "a": 0.2, "b": 7.8},
            {"kind": "prop", "icon": "dingo_run", "id": "dingo_run", "why": "were kangaroos",
             "h": 0.32, "pos": [0.24, 0.46], "allow_screen": True, "sticker": True,
             "a": 7.9, "b": 12.2},
            {"kind": "prop", "icon": "kangaroo", "id": "roo", "why": "were kangaroos",
             "h": 0.50, "pos": [0.68, 0.44], "allow_screen": True, "sticker": True,
             "a": 8.0, "b": 12.2},
        ],
    ))
    beats.append(beat(
        "b08_coast", "setup", 36.0, 45.6,
        [("Europeans arrived", "Europeans arrived", 36.0, 37.8),
         ("something new", "something new", 37.8, 39.6),
         ("And that", "And that", 39.6, 41.5),
         ("to the dingo's menu", "to the dingo's menu", 41.5, 43.4),
         ("weren't happy", "weren't happy", 43.4, 45.6)],
        [[0.0, 153.2, -31.4, 8.2, "hard"], [4.0, 152.8, -32.2, 7.4],
         [7.5, 152.6, -32.6, 7.0]],
        {"state": "sand", "fills": []},
        [
            {"kind": "crowd", "icon": "sheep", "n": 10, "rows": 4, "fig_h": 0.065,
             "pos": [0.34, 0.46], "a": 0.2, "b": 9.4},
            {"kind": "prop", "icon": "settler", "id": "settler_a", "why": "Europeans arrived",
             "h": 0.18, "pos": [0.52, 0.50], "allow_screen": True, "a": 0.3, "b": 9.4},
            {"kind": "prop", "icon": "settler", "id": "settler_b", "why": "Europeans arrived",
             "h": 0.16, "pos": [0.60, 0.38], "allow_screen": True, "a": 0.45, "b": 9.4},
            {"kind": "prop", "icon": "galleon", "id": "ships", "why": "Europeans arrived",
             "h": 0.22, "pos": [0.82, 0.64], "allow_screen": True, "a": 0.4, "b": 7.2},
        ],
    ))
    beats.append(beat(
        "b09_traps", "turn", 45.6, 51.4,
        [("with traps", "with traps", 45.6, 48.4),
         ("but the losses on farms", "but the losses on farms", 48.4, 51.4)],
        [[0.0, 152.8, -31.8, 7.6, "hard"], [3.0, 153.0, -32.2, 7.0]],
        {"state": "sand", "fills": []},
        [
            {"kind": "prop", "icon": "settler", "id": "settler_c", "why": "with traps",
             "h": 0.20, "pos": [0.46, 0.48], "allow_screen": True, "a": 0.05, "b": 5.6},
            {"kind": "prop", "icon": "settler", "id": "settler_d", "why": "with traps",
             "h": 0.17, "pos": [0.56, 0.36], "allow_screen": True, "a": 0.15, "b": 5.6},
            {"kind": "prop", "icon": "trap", "id": "trap_a", "why": "with traps",
             "h": 0.09, "pos": [0.28, 0.40], "allow_screen": True, "a": 0.2, "b": 5.6},
            {"kind": "crowd", "icon": "trap", "n": 2, "rows": 1, "fig_h": 0.07,
             "pos": [0.22, 0.46], "a": 0.25, "b": 5.6},
        ],
    ))
    beats.append(beat(
        "b10_blur", "turn", 51.4, 55.8,
        [("In some places", "In some places", 51.4, 53.5),
         ("so they were improved", "so they were improved", 53.5, 55.8)],
        [[0.0, 141.5, -25.2, 8.0, "hard"], [1.8, 141.8, -25.4, 4.5]],
        {"state": "sat", "fills": []},
        [
            {"kind": "zoomblur", "strength": 0.88, "pos": [0.5, 0.46], "a": 0.0, "b": 4.3},
        ],
    ))
    beats.append(beat(
        "b11_sides", "payoff", 55.8, 62.12,
        [("into one", "into one", 55.8, 57.5),
         ("with sheep country", "with sheep country", 57.5, 59.3),
         ("of Australia's", "of Australia's", 59.3, 61.0),
         ("on the other", "on the other", 61.0, 62.12)],
        [[0.0, 142.0, -28.0, 72.0, "hard"], [3.2, 142.0, -28.0, 72.0]],
        {"state": "sat", "fills": []},
        [
            {"kind": "route", "id": "dingo_fence_late", "pts": list(reversed(FENCE)),
             "col": [70, 176, 255], "casing": [255, 255, 255], "w": 0.012,
             "a": 0.05, "b": 6.2},
            {"kind": "crowd", "icon": "dingo", "n": 12, "rows": 4, "fig_h": 0.048,
             "geo": [124.5, -24.5], "a": 0.15, "b": 6.2},
            {"kind": "crowd", "icon": "dingo", "n": 8, "rows": 3, "fig_h": 0.046,
             "geo": [132.0, -27.5], "a": 0.25, "b": 6.2},
            {"kind": "crowd", "icon": "sheep", "n": 12, "rows": 4, "fig_h": 0.046,
             "geo": [146.5, -28.5], "a": 0.2, "b": 6.2},
            {"kind": "crowd", "icon": "sheep", "n": 8, "rows": 3, "fig_h": 0.044,
             "geo": [149.5, -33.0], "a": 0.3, "b": 6.2},
        ],
    ))
    story, tl = pack(
        "dingo_fence_remake",
        "The world's longest fence",
        62.12,
        {"video": "iZS0b9U9UPs", "duration": 62.12, "words": 90, "wpm": 120,
         "hard_cuts": 4, "zoom_range_x": 16, "moves_per_10s": 2.6,
         "wpm_windows": [[0, 90], [5, 100], [10, 90], [15, 80], [20, 90],
                         [25, 110], [30, 100], [35, 90], [40, 80], [45, 80],
                         [50, 70], [55, 90], [60, 80]],
         "cut_times": [23.7, 36.0, 45.6, 51.4]},
        {"photo": True, "caption_fs": 46,
         "sea": [36, 98, 111], "land": [120, 110, 70]},
        ["Australia"],
        beats,
    )
    story["cam_roll"] = True
    story["prop_density"] = 0
    story["country_labels"] = False
    story["projection"] = {"xs": 1.0}
    # The wide map holds for several seconds in the reference. A long hold
    # must not walk the camera toward the next key the whole time.
    story["cam_policy"] = {"long_hold_s": 16.0, "sub_gap_s": 8.0}
    story["cam_drift"] = False
    pairs = [
        (0, True), (3, True), (8, False), (14, True), (16, True), (22, True),
        (28, False), (32, False), (41, False), (46, False), (52, False), (60, True),
    ]
    story["framing"] = [
        {"ref": f"ref_stills/t{t:05.2f}.jpg", "ours": f"ours/t{t:05.2f}.jpg",
         "map": is_map, "min_iou": 0.70 if is_map else 0.0, "min_edge": 0.04}
        for t, is_map in pairs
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
