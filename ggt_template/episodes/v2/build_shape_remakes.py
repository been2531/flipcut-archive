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
    [-30.0, -6.0], [-34.0, -18.0], [-42.0, -32.0],
    [-58.0, -46.0], [-76.2, -40.0], [-76.0, -33.4],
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
ENDS = [
    {"geo": FENCE[0], "label": "THE BIGHT"},
    {"geo": FENCE[-1], "label": "DARLING DOWNS"},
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
    return {
        "kind": "route", "pts": FENCE, "col": [64, 168, 255], "w": 0.007,
        "reveal": reveal, "flow": True, "stations": STATIONS, "ends": ENDS,
        "rider": {"icon": "truck", "h": 0.055, "sea": False, "cruise": 0.0,
                  "persist": "fence_truck"},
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
            {"kind": "world_card", "tilt": -11, "w": 0.86, "hd": 155,
             "lon": -30, "lat": 6, "pos": [0.5, 0.43], "a": 0.0, "b": 1.15},
            {"kind": "label", "text": "CHILE", "region": "Chile", "a": 0.7, "b": 4.6, "fs": 1.35},
            {"kind": "route", "pts": CHILE_LINE, "col": [255, 60, 48], "w": 0.008,
             "reveal": 3.2, "a": 0.5, "b": 4.7},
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
            {"kind": "capital", "text": "LONDON", "geo": [-0.12, 51.51], "a": 0.3, "b": 5.6},
            {"kind": "capital", "text": "BAGHDAD", "geo": [44.37, 33.31], "a": 0.6, "b": 5.6},
            {"kind": "number", "text": "4,105 km", "sub": "2,551 mi", "size_h": 0.048,
             "pos": [0.72, 0.16], "a": 0.45, "b": 5.6},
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
            {"kind": "measure", "pts": [[-71.65, -31.6], [-70.55, -31.6]],
             "text": "90 km", "col": [255, 255, 255], "a": 1.5, "b": 3.85},
            {"kind": "number", "text": "90 km", "count": [0, 90], "unit": "km",
             "dur": 1.1, "sub": "AT THE WAIST", "size_h": 0.06,
             "pos": [0.5, 0.24], "a": 1.55, "b": 3.85},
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
            {"kind": "prop", "icon": "person_hiker_a", "h": 0.09, "persist": "locals_a",
             "stage": "enter", "geo": [-70.9, -34.2], "a": 0.8, "b": 6.1},
            {"kind": "prop", "icon": "person_woman", "h": 0.085, "persist": "locals_b",
             "stage": "enter", "geo": [-71.5, -36.2], "a": 1.4, "b": 6.1},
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
            {"kind": "route", "pts": SHIP, "col": [255, 214, 80], "w": 0.006,
             "reveal": 6.6, "flow": True,
             "ends": [{"geo": SHIP[0], "label": "IBERIA"}, {"geo": SHIP[-1], "label": "OFF CHILE"}],
             "rider": {"icon": "galleon", "h": 0.09, "sea": True, "cruise": 0.0},
             "a": 0.2, "b": 8.4},
            {"kind": "prop", "icon": "person_hiker_a", "h": 0.09, "persist": "locals_a",
             "stage": "exit", "geo": [-70.9, -34.2], "a": -5.4, "b": 6.2},
            {"kind": "prop", "icon": "person_woman", "h": 0.085, "persist": "locals_b",
             "stage": "exit", "geo": [-71.5, -36.2], "a": -4.8, "b": 6.6},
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
            {"kind": "label", "text": "SPAIN", "region": "Argentina", "a": 0.8, "b": 5.8},
            {"kind": "label", "text": "PORTUGAL", "region": "Brazil", "a": 1.8, "b": 5.9},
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
            {"kind": "label", "text": "CLOSED", "geo": [-69.2, -33.4], "a": 2.0, "b": 3.5},
            {"kind": "route", "pts": CHILE_LINE[3:], "col": [255, 70, 55], "w": 0.007,
             "reveal": 2.8, "flow": True, "head": True, "a": 3.2, "b": 6.7,
             "stations": [
                 {"geo": [-73.0, -36.8], "label": "CONCEPCION"},
                 {"geo": [-72.9, -41.5], "label": "PUERTO MONTT"},
             ]},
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
            {"kind": "route", "pts": ANDES, "col": [255, 140, 40], "w": 0.007,
             "reveal": 4.2, "flow": True,
             "ends": [{"geo": ANDES[0], "label": "NORTH"}, {"geo": ANDES[-1], "label": "SOUTH"}],
             "stations": [
                 {"geo": [-69.8, -33.0], "label": "THE ANDES"},
             ],
             "a": 0.3, "b": 8.3},
            {"kind": "label", "text": "PACIFIC", "geo": [-75.5, -33.5], "a": 3.4, "b": 8.2},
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
            {"kind": "route", "pts": CHILE_LINE, "col": [255, 64, 48], "w": 0.007,
             "reveal": 5.5, "flow": True, "head": True,
             "stations": [
                 {"geo": [-70.7, -33.45], "label": "SANTIAGO"},
                 {"geo": [-73.0, -36.8], "label": "CONCEPCION"},
                 {"geo": [-72.9, -41.5], "label": "PUERTO MONTT"},
                 {"geo": [-70.9, -53.2], "label": "PUNTA ARENAS"},
             ],
             "ends": [{"geo": CHILE_LINE[0], "label": "ARICA"},
                      {"geo": CHILE_LINE[-1], "label": "CAPE HORN"}],
             "a": 0.2, "b": 8.3},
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
            {"kind": "route", "pts": [[-70.4, -18.3], [-70.5, -24.5]], "head": True,
             "col": [255, 70, 60], "w": 0.007, "reveal": 2.4, "flow": True,
             "ends": [{"geo": [-70.4, -18.3], "label": "ARICA"},
                      {"geo": [-70.5, -24.5], "label": "ANTOFAGASTA"}],
             "a": 2.2, "b": 7.8},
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
            {"kind": "label", "text": "NO COAST", "geo": [-63.2, -17.8], "a": 1.2, "b": 6.2},
            {"kind": "number", "text": "4,270 km", "sub": "STILL THIS LONG", "size_h": 0.05,
             "pos": [0.5, 0.2], "a": 6.4, "b": 9.4},
            {"kind": "route", "pts": CHILE_LINE, "col": [255, 64, 48], "w": 0.006,
             "a": 6.2, "b": 9.45},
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
        [[0.0, 134.0, -25.0, 42.0], [2.2, 136.0, -25.5, 30.0]],
        {"state": "sat", "fills": [
            fill("Australia", "#E8873A", 0.15, 4.1, "the country the hook names", 0.4, 0.85),
        ]},
        [
            {"kind": "world_card", "tilt": -9, "w": 0.86, "hd": 155,
             "lon": 134, "lat": -10, "pos": [0.5, 0.43], "a": 0.0, "b": 1.65},
            {"kind": "label", "text": "AUSTRALIA", "region": "Australia", "a": 0.45, "b": 4.0, "fs": 1.2},
        ],
    ))
    beats.append(beat(
        "b02_find", "setup", 4.2, 9.4,
        [("Somewhere in that red dirt", "Somewhere in that red dirt"),
         ("is a fence.", "is a fence"),
         ("You can see it from above.", "You can see it from above")],
        # stay wide enough that the world plate does not turn to pixels, and
        # keep the drawing stroke inside the frame with its label
        [[0.0, 147.0, -26.8, 16.0], [2.2, 148.6, -26.6, 11.0], [4.2, 148.8, -26.65, 9.0]],
        {"state": "sat", "fills": [
            fill("Australia", "#E8873A", -0.5, 5.1, "Australia stays under the search", 0.28, 0.4),
        ]},
        [
            {"kind": "route", "pts": FENCE[-40:], "col": [255, 255, 255], "w": 0.008,
             "reveal": 2.2, "a": 1.6, "b": 5.0},
            {"kind": "loupe", "geo": [148.9, -26.55], "hd": 4.5, "zoom": 2.4, "r": 0.42,
             "pos": [0.5, 0.40], "line": FENCE[-60:], "a": 0.3, "b": 3.4},
            {"kind": "label", "text": "FENCE", "geo": [148.6, -26.2], "a": 2.4, "b": 5.05},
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
        [[0.0, 140.0, -24.0, 28.0], [2.4, 134.0, -16.0, 58.0],
         [5.4, 133.0, -14.0, 64.0], [7.8, 134.0, -22.0, 42.0]],
        {"state": "sat", "fills": [
            fill("Australia", "#E8873A", -0.4, 8.7, "the land the fence is drawn on", 0.32, 0.5),
        ]},
        [
            # birth 12.0 s, done at 16.0 s: halfway at 14 s is ~2,800 km, matching the frame
            fence_route(2.6, 8.6, reveal=4.0),
            {"kind": "number", "text": "5,614 km", "count": [0, 5614], "unit": "km",
             "count_ease": "linear", "dur": 4.0, "sub": "FENCE", "size_h": 0.05,
             "pos": [0.5, 0.22], "a": 2.6, "b": 8.5},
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
        [[0.0, 134.0, -22.0, 52.0], [2.8, 134.0, -24.0, 46.0],
         [4.2, -30.0, 46.0, 60.0], [6.4, 134.0, -25.0, 36.0]],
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
            fence_route(12.0 - 18.2, 7.7, reveal=4.0),
            {"kind": "number", "text": "5,614 km", "sub": "3,488 mi", "size_h": 0.048,
             "pos": [0.5, 0.2], "a": 3.6, "b": 7.6},
        ],
    ))
    beats.append(beat(
        "b05_speed", "turn", 26.0, 36.2,
        [("The fence keeps dingoes out.", "The fence keeps dingoes out"),
         ("A dingo can run sixty.", "A dingo can run sixty"),
         ("Kilometres an hour.", "Kilometres an hour")],
        [[0.0, 136.0, -26.0, 32.0, "hard"], [3.4, 138.0, -27.0, 26.0]],
        {"state": "blueprint", "fills": []},
        [
            fence_route(12.0 - 26.0, 10.0, reveal=4.0),
            {"kind": "number", "text": "60 km/h", "count": [0, 60], "unit": "km/h",
             "dur": 2.4, "sub": "A DINGO", "size_h": 0.07,
             "pos": [0.5, 0.22], "a": 2.2, "b": 8.4},
            {"kind": "prop", "icon": "dingo", "h": 0.16, "pos": [0.30, 0.48], "a": 0.3, "b": 6.5},
            {"kind": "prop", "icon": "sheep", "h": 0.13, "pos": [0.70, 0.50], "a": 0.8, "b": 6.8},
            {"kind": "prop", "icon": "kangaroo", "h": 0.20, "pos": [0.50, 0.58], "a": 4.5, "b": 9.6},
            {"kind": "label", "text": "DINGOES", "pos": [0.28, 0.32], "a": 0.4, "b": 9.8},
            {"kind": "label", "text": "STOCK", "pos": [0.72, 0.32], "a": 0.8, "b": 9.8},
        ],
    ))
    beats.append(beat(
        "b06_built", "setup", 36.2, 46.4,
        [("Crews built it by hand.", "Crews built it by hand"),
         ("Stations still stand on it.", "Stations still stand on it"),
         ("The wire did not arrive finished.", "The wire did not arrive finished")],
        [[0.0, 141.0, -28.0, 18.0, "hard"], [3.6, 146.4, -26.6, 8.0], [7.2, 144.0, -27.5, 12.0]],
        {"state": "sepia", "fills": [
            fill("Australia", "#C4A574", 0.2, 10.0, "the outback the crews worked", 0.28, 0.7),
        ]},
        [
            fence_route(12.0 - 36.2, 10.05, reveal=4.0),
            {"kind": "prop", "icon": "person_worker", "h": 0.09, "persist": "crew_a",
             "stage": "enter", "geo": [146.4, -26.55], "a": 0.6, "b": 9.9},
            {"kind": "prop", "icon": "person_man", "h": 0.085, "persist": "crew_b",
             "stage": "enter", "geo": [144.4, -26.75], "a": 1.3, "b": 9.9},
        ],
    ))
    beats.append(beat(
        "b07_heat", "payoff", 46.4, 54.2,
        [("North of the wire,", "North of the wire"),
         ("the dingoes stayed.", "the dingoes stayed"),
         ("The fence was already there.", "The fence was already there")],
        [[0.0, 134.0, -25.0, 34.0, "hard"], [3.2, 136.0, -25.5, 28.0]],
        {"state": "sat", "fills": [
            fill("Australia", "#E8873A", 0.2, 7.7, "Australia under the heat", 0.3, 0.6),
        ]},
        [
            fence_route(12.0 - 46.4, 7.7, reveal=4.0),
            {"kind": "danger", "geo": [133.5, -23.5], "r": 0.22, "skull": False,
             "col": [210, 40, 30], "a": 0.5, "b": 7.5, "grow": 1.1},
            {"kind": "prop", "icon": "person_worker", "h": 0.08, "persist": "crew_a",
             "stage": "hold", "geo": [146.4, -26.55], "a": -9.6, "b": 5.5},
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
            fence_route(12.0 - 54.2, 7.8, reveal=4.0),
            {"kind": "number", "text": "5,614 km", "sub": "STILL STANDING", "size_h": 0.055,
             "pos": [0.5, 0.18], "a": 0.4, "b": 7.7},
            {"kind": "label", "text": "STOCK", "geo": [145.5, -30.5], "a": 1.2, "b": 7.5},
            {"kind": "label", "text": "DINGOES", "geo": [138.0, -24.5], "a": 1.6, "b": 7.5},
        ],
    ))
    return pack(
        "dingo_fence_remake",
        "The world's longest fence",
        62.12,
        {"video": "iZS0b9U9UPs", "duration": 62.12, "words": 160, "wpm": 155,
         "hard_cuts": 5, "zoom_range_x": 10, "moves_per_10s": 2.4,
         "cut_times": [26.0, 36.2, 46.4]},
        {"land": [168, 112, 74], "sea": [26, 88, 112]},
        ["Australia", "United Kingdom", "United States of America"],
        beats,
    )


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
