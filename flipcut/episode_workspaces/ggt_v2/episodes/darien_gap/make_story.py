"""Authoring input for the Darien Gap episode (story_v2.json is generated from it).

Kept beside the story so the two long geographic facts it encodes stay auditable:
the Pan-American Highway polyline (a schematic, ~35 waypoints; the reference's own
line is schematic too) and the beat map measured off the reference's transcript.

    python3 episodes/darien_gap/make_story.py     # rewrites story_v2.json here

The reference (`ulmKClgP85g`, 60.041 s, GeoGlobeTales' most-watched episode) runs
184 words at ~183 wpm, 5 hard cuts, and a zoom regime from the whole Americas
(hd ~130°) down to a jungle frame (hd ~0.6°) — an 8x wider span than the UK
episode this codebase was built on, which is why the story carries `cam_range`.
"""
from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent

# Schematic Pan-American Highway, split where the Gap is (Natural Earth coastline
# is the plate; these are the road's own waypoints, north end to south end).
NORTH = [
    [-148.4, 70.2], [-147.7, 64.8], [-141.2, 61.9], [-135.1, 60.7], [-127.0, 58.0],
    [-122.8, 55.0], [-118.8, 53.5], [-113.5, 53.5], [-114.1, 51.0], [-111.3, 47.5],
    [-107.0, 44.0], [-104.9, 39.7], [-105.0, 35.0], [-106.5, 31.8], [-105.2, 27.0],
    [-102.5, 23.0], [-99.1, 19.4], [-98.2, 17.0], [-96.7, 16.0], [-92.0, 15.5],
    [-90.5, 14.6], [-89.2, 13.7], [-88.0, 13.2], [-86.3, 12.1], [-85.0, 11.0],
    [-84.1, 9.9], [-82.5, 8.5], [-80.5, 8.3], [-79.4, 9.0], [-78.2, 8.6], [-77.65, 8.2],
]
SOUTH = [
    [-76.90, 8.10], [-76.20, 7.40], [-75.60, 6.50], [-74.10, 4.60], [-76.5, 2.0], [-78.5, -0.2],
    [-79.5, -4.0], [-78.0, -8.0], [-77.0, -12.0], [-75.0, -14.5], [-71.5, -16.4],
    [-70.4, -23.0], [-70.7, -33.4], [-72.5, -39.0], [-73.1, -41.5], [-72.1, -45.6],
    [-70.0, -50.5], [-68.3, -54.8],
]
GAP = [-77.28, 8.15]
DARIEN = "Panama|Darién"


def route(a, b, gap=None, **kw):
    ov = {"kind": "route", "pts": NORTH + (SOUTH if kw.pop("south", True) else []),
          "a": a, "b": b}
    ov.update(kw)
    if gap:
        ov["gap"] = {"lonlat": GAP, "size": gap}
    return ov


def beat(i, role, say, clauses, hint, cam, plate=None, overlays=None):
    return {"id": f"b{i:02d}_{role}", "role": role, "t_hint": hint, "say": say,
            "clauses": clauses, "cam": cam, "plate": plate or {"state": "sat"},
            "overlays": overlays or []}


def cl(say, cap):
    return {"say": say, "cap": cap}


STORY = {
    "id": "darien_gap_v2",
    "title": "The Darien Gap · the road that stops (v2 AUDIO_FIRST, cross-check on a non-UK reference)",
    "format": "60s",
    "total_hint": 60.0,
    # The reference's own zoom regime, kept as authored: it runs from the whole
    # Americas to a 0.6° jungle frame, so the UK 6.5-26° compression would flatten
    # every one of its moves into the same shot.
    "cam_range": "authored",
    # the beats below were timed to the reference's own Whisper word times, so a
    # reference still's timestamp is our timestamp (see render_v2.map_ref_time)
    "time_aligned": True,
    # this episode's own move rhythm (2026-11-17): its reference holds still for
    # up to 5 s and fires ~16 moves in 60 s, so the long-hold punctuation is
    # looser than the UK's, and every move is sized against screen travel.
    "cam_policy": {"long_hold_s": 6.5, "sub_gap_s": 3.4, "sub_dist_h": 0.30,
                   "sub_max": 2, "burst_max": 1.25, "target_dv": 2.3,
                   "target_zj": 1.1},
    "subjects": ["Darien Gap", DARIEN],
    "ref_stats": {
        "video": "ulmKClgP85g",
        "duration": 60.041,
        "words": 184,
        "wpm": 183.2,
        "hard_cuts": 5,
        "zoom_range_x": 210.0,
        "moves_per_10s": 2.7,
        "wpm_windows": [[0.0, 204.0], [5.0, 222.0], [10.0, 210.0], [15.0, 156.0],
                        [20.0, 150.0], [25.0, 150.0], [30.0, 162.0], [35.0, 192.0],
                        [40.0, 204.0], [45.0, 216.0], [50.0, 174.0], [55.0, 132.0]],
        "cut_times": [22.93, 24.73, 30.90, 37.90, 58.80],
        "note": "10 Hz frame-difference capture (refcam2/ulmKClgP85g.txt) + Whisper word "
                "times; cut times are the 40+ MAD spikes that also change the plate",
    },
    "audio_first": {"wpm_target": 183, "clause_max_s": 3.4, "pause_s": [0.12, 0.22],
                    "first_word_s": 0.10, "mix": {"bed": None, "sfx": "entrance_only",
                                                  "lufs": -14}},
    # measured against the reference's own stills: our kx=ky mercator cut of the
    # same vertical field showed ~2/3 of the longitude their frame holds
    "projection": {"xs": 1.45},
    "grade": {"land": [78, 104, 54], "sea": [34, 94, 106],
              "note": "the reference's tropical land is jungle green; the UK module's "
                      "olive tint turned Amazonia khaki (measured on the 2.2 s still)"},
    "basemap": {"src": "gibs", "plates": ["darien_close", "darien_mid", "darien_wide"]},
    # Beat timings follow the reference's own Whisper word times (word@second):
    #   "this piece of land" 6.32-6.82 → green fill 6.60
    #   "Darien Gap"         7.50-7.90 → frame-wide wordmark 7.60
    #   "dangerous places"   9.14-9.58 → red zone + skull 9.90
    #   "an attempt"        13.50     → Pan-American Highway 13.60-15.20
    # A 24-word b02 used to run 5.37-12.30 and pushed every later beat 1-2 s late.
    "beats": [
        # ---------------------------------------------------------------- 1
        beat(1, "hook",
             "You can drive from Alaska to Panama, and from Colombia to Chile, but not across this.",
             [cl("You can drive from Alaska to Panama,", "from Alaska to Panama"),
              cl("and from Colombia to Chile,", "from Colombia to Chile"),
              cl("but not across this.", "but not across this")],
             [0.0, 4.58],
             {"lon": -150.0, "lat": 66.0, "hd": 8.0, "transition": "glide",
              "moves": [[0.0, -148.0, 62.0, 11.0], [1.05, -144.0, 58.0, 40.0],
                        [2.45, -126.0, 40.0, 84.0], [4.00, -100.0, 16.0, 118.0]]},
             plate={"state": "sat", "fills": [
                 {"region": "North America", "col": "#5EC8F6", "a": 2.95, "b": 5.9,
                  "alpha": 0.62, "why": "REF t=03.40 s floods the northern landmass blue"}]},
             overlays=[route(0.0, 6.45, gap=0.165, col=[250, 214, 20], w=0.0080,
                             dash=[22, 15], reveal=1.10, dots=[GAP], x_glow=1.3,
                             x_w=1.15)]),
        # ---------------------------------------------------------------- 2
        beat(2, "name",
             "This piece of land, between two countries, is the Darien Gap.",
             [cl("This piece of land,", "this piece of land"),
              cl("between two countries,", "between two countries"),
              cl("is the Darien Gap.", "the Darien Gap")],
             [5.48, 7.90],
             {"lon": -100.0, "lat": 16.0, "hd": 118.0, "transition": "glide",
              "moves": [[0.08, -79.6, 8.60, 118.0], [1.40, -79.3, 8.45, 4.6]]},
             plate={"state": "sat", "fills": [
                 {"region": DARIEN, "col": "#1FBF2A", "a": 1.26, "alpha": 0.80,
                  "why": "the episode's subject region"}]},
             overlays=[
                 {"kind": "wordmark", "text": "Dari\u00e9n Gap", "a": 2.28, "b": 4.25,
                  "size_h": 0.46, "bleed": True, "face": "archivo_black",
                  "col": [240, 255, 240], "glow": [40, 255, 90], "glow_r": 0.11,
                  "glow_k": 1.25, "glow_alpha": 1.0, "pos": [0.50, 0.47],
                  "fade_in": 0.34}]),
        # ---------------------------------------------------------------- 3
        beat(3, "danger",
             "One of the most dangerous places on Earth.",
             [cl("One of the most", "one of the most"),
              cl("dangerous places on Earth.", "dangerous places")],
             [8.56, 10.34],
             {"lon": -78.6, "lat": 8.55, "hd": 4.4, "transition": "glide",
              "moves": [[1.45, -77.95, 8.35, 6.4]]},
             plate={"state": "sat", "fills": [
                 {"region": DARIEN, "col": "#D2271B", "a": 0.88, "alpha": 0.86,
                  "why": "the danger the line names"}]},
             overlays=[
                 {"kind": "danger", "lonlat": [-77.85, 8.35], "r": 0.40,
                  "skull_h": 0.30, "a": 0.88, "b": 3.10, "grow": 0.62, "fade_in": 0.30,
                  "col": [222, 24, 22]}]),
        # ---------------------------------------------------------------- 4
        beat(4, "road",
             "It is the only break in the Pan-American Highway, the longest road "
             "humanity has ever tried to build.",
             [cl("It is the only break", "the only break"),
              cl("in the Pan-American Highway,", "Pan-American Highway"),
              cl("the longest road humanity has ever tried to build.", "the longest road")],
             [10.34, 15.48],
             {"lon": -78.6, "lat": 8.55, "hd": 6.4, "transition": "glide",
              "moves": [[0.40, -78.0, 7.0, 88.0], [2.10, -85.0, 4.0, 112.0],
                        [3.20, -92.0, 5.0, 118.0], [4.20, -100.0, 10.0, 140.0]]},
             plate={"state": "sat"},
             overlays=[
                 route(1.55, 5.20, gap=0.045, col=[250, 214, 20], w=0.0088, glow=1.6,
                       reveal=1.10, dots=[[-79.4, 9.0], [-76.1, 6.2]], x_glow=0.9),
                 {"kind": "label", "text": "Pan-American Highway", "a": 1.95, "b": 3.85,
                  "pos": [0.50, 0.32], "fs": 0.62, "col": [255, 255, 255], "shadow": True},
                 # 0.24 H put the pill's plate + drop shadow (0.10·h down, 0.28·h blur)
                 # straight across the label's caps at 15.09-15.24 s: two centred
                 # lines 90 px apart read as one crowded block. 0.19 H keeps the
                 # same composition and leaves ~50 px of clean plate between them.
                 {"kind": "chip", "text": "30,000 km", "a": 3.70, "b": 5.05,
                  "pos": [0.50, 0.19], "fs": 54, "col": [255, 255, 255]}]),
        # ---------------------------------------------------------------- 5
        beat(5, "why",
             "So why was this road never actually built here?",
             [cl("So why was this road", "why was this road"),
              cl("never actually built here?", "never built")],
             [16.70, 18.94],
             {"lon": -78.2, "lat": 8.4, "hd": 40.0, "transition": "cut",
              "moves": [[0.06, -77.9, 8.35, 9.0, "cut"]]},
             plate={"state": "night", "fills": [
                 {"region": DARIEN, "col": "#D2271B", "a": 0.35, "alpha": 0.66,
                  "why": "the danger the beat asks about"}]},
             overlays=[
                 {"kind": "prop", "icon": "warning", "col": [255, 96, 84], "h": 0.075,
                  "geo": [-77.55, 8.15], "a": 0.55, "b": 2.8},
                 {"kind": "display", "text": "WHY?", "a": 0.10, "b": 1.5,
                  "pos": [0.50, 0.20], "fs": 132, "col": [255, 226, 150], "shadow": True}]),
        # ---------------------------------------------------------------- 6
        beat(6, "160km",
             "A hundred and sixty kilometres of forest, rivers and swamps, wedged "
             "between Panama and Colombia.",
             [cl("A hundred and sixty kilometres", "160 kilometres"),
              cl("of forest, rivers and swamps,", "forest, rivers, swamps"),
              cl("wedged between Panama and Colombia.", "Panama and Colombia")],
             [19.14, 26.14],
             {"lon": -77.6, "lat": 8.2, "hd": 6.0, "transition": "glide",
              "moves": [[0.30, -77.7, 8.3, 6.2], [3.40, -78.3, 8.7, 4.0]]},
             plate={"state": "sat", "fills": [
                 {"region": DARIEN, "col": "#1FBF2A", "a": -1, "alpha": 0.66}]},
             overlays=[
                 {"kind": "measure", "pts": [[-77.9, 9.05], [-77.15, 7.35]],
                  "text": "160 km", "a": 0.55, "b": 3.5, "fs": 52, "w": 0.0034},
                 {"kind": "label", "text": "Panama", "region": "Panama", "a": 0.85, "b": 3.5,
                  "fs": 0.60, "col": [255, 255, 255], "shadow": True},
                 {"kind": "label", "text": "Dari\u00e9n", "region": DARIEN, "a": 2.30, "b": 5.0,
                  "fs": 0.58, "col": [255, 255, 255], "shadow": True},
                 {"kind": "label", "text": "Colombia", "region": "Colombia", "a": 0.95, "b": 3.5,
                  "fs": 0.60, "col": [255, 255, 255], "shadow": True}]),
        # ---------------------------------------------------------------- 7
        beat(7, "rain",
             "It rains almost every day, and every track turns to mud.",
             [cl("It rains almost every day,", "it rains every day"),
              cl("and every track turns to mud.", "every track turns to mud")],
             [27.00, 30.40],
             {"lon": -77.4, "lat": 8.4, "hd": 2.4, "transition": "glide",
              "moves": [[0.35, -77.4, 8.4, 3.4], [2.40, -77.9, 8.2, 3.0]]},
             plate={"state": "sat", "fills": [
                 {"region": DARIEN, "col": "#1FBF2A", "a": -1, "alpha": 0.55}]},
             overlays=[
                 {"kind": "prop", "icon": "droplet", "col": [190, 226, 255], "h": 0.055,
                  "geo": [-77.62, 8.30], "a": 0.60, "b": 3.0},
                 {"kind": "prop", "icon": "palm_tree", "col": [120, 210, 120], "h": 0.045,
                  "geo": [-77.95, 8.05], "a": 1.20, "b": 3.0}]),
        # ---------------------------------------------------------------- 8
        beat(8, "cost",
             "The cost runs into the billions, and no one can maintain a road through there.",
             [cl("The cost runs into the billions,", "billions of dollars"),
              cl("and no one can maintain a road through there.", "no road to keep")],
             [30.48, 33.16],
             {"lon": -80.0, "lat": 8.0, "hd": 30.0, "transition": "cut",
              "moves": [[0.06, -84.0, 9.0, 52.0, "cut"], [2.10, -86.5, 8.8, 40.0]]},
             plate={"state": "sat"},
             overlays=[
                 {"kind": "display", "text": "BILLIONS", "a": 0.30, "b": 2.8,
                  "pos": [0.50, 0.26], "fs": 118, "col": [255, 226, 150], "shadow": True},
                 {"kind": "prop", "icon": "ban", "col": [255, 120, 110], "h": 0.060,
                  "geo": [-78.6, 8.6], "a": 2.05, "b": 4.2}]),
        # ---------------------------------------------------------------- 9
        beat(9, "1972",
             "In 1972 the highway stopped here, and fifty years later it still stops here.",
             [cl("In 1972 the highway stopped here,", "1972: the highway ends"),
              cl("and fifty years later it still stops here.", "it still ends here")],
             [34.52, 37.42],
             {"lon": -77.8, "lat": 8.3, "hd": 20.0, "transition": "cut",
              "moves": [[0.06, -77.8, 8.3, 14.0, "cut"], [3.30, -78.6, 8.35, 8.2]]},
             plate={"state": "sat", "fills": [
                 {"region": DARIEN, "col": "#1FBF2A", "a": -1, "alpha": 0.60}]},
             overlays=[
                 {"kind": "label", "text": "Dari\u00e9n Gap", "a": 2.10, "b": 4.3,
                  "pos": [0.50, 0.30], "fs": 0.58, "col": [255, 255, 255], "shadow": True},
                 {"kind": "number", "text": "1972", "a": 0.20, "b": 2.6,
                  "geo": [-78.9, 9.2], "fs": 0.30, "col": [255, 255, 255]},
                 route(0.15, 3.2, gap=0.05, col=[250, 214, 20], w=0.0062, glow=1.2,
                       reveal=0.9, dots=[[-79.4, 9.0], [-76.1, 6.2]])]),
        # ---------------------------------------------------------------- 10
        beat(10, "migrants",
             "For migrants it is the only land route north.",
             [cl("For migrants it is", "for migrants"),
              cl("the only land route north.", "the only land route north")],
             [38.26, 40.40],
             {"lon": -78.0, "lat": 8.3, "hd": 12.0, "transition": "cut",
              "moves": [[0.06, -78.5, 8.5, 16.0, "cut"], [2.00, -78.3, 8.4, 40.0]]},
             plate={"state": "sat", "fills": [
                 {"region": DARIEN, "col": "#1FBF2A", "a": -1, "alpha": 0.60}]},
             overlays=[
                 route(0.10, 3.3, gap=0.045, col=[250, 214, 20], w=0.0050,
                       reveal=1.0, dots=[[-79.4, 9.0], [-76.1, 6.2]]),
                 {"kind": "crowd", "region": DARIEN, "n": 22, "h": 0.016,
                  "a": 0.55, "b": 3.2}]),
        # ---------------------------------------------------------------- 11
        beat(11, "crossing",
             "They walk for days through mud and rivers, and not all of them arrive.",
             [cl("They walk for days through mud and rivers,", "days of mud and rivers"),
              cl("and not all of them arrive.", "not all arrive")],
             [41.00, 46.16],
             {"lon": -77.7, "lat": 8.3, "hd": 5.0, "transition": "glide",
              "moves": [[0.25, -77.8, 8.4, 5.4], [2.30, -78.35, 8.15, 3.6]]},
             plate={"state": "sat", "fills": [
                 {"region": DARIEN, "col": "#1FBF2A", "a": -1, "alpha": 0.62}]},
             overlays=[
                 {"kind": "crowd", "region": DARIEN, "n": 26, "h": 0.020,
                  "a": 0.20, "b": 3.3, "red": 7},
                 {"kind": "label", "text": "Colombia", "region": "Colombia", "a": 1.95, "b": 3.9,
                  "fs": 0.56, "col": [255, 255, 255], "shadow": True}]),
        # ---------------------------------------------------------------- 12
        beat(12, "gangs",
             "The danger here is not just the terrain and the rivers: armed gangs control "
             "much of the route, and kidnapping is part of the price.",
             [cl("The danger here is not just", "not just the terrain"),
              cl("the terrain and the rivers:", "the terrain and the rivers"),
              cl("armed gangs control much of the route,", "armed gangs control the route"),
              cl("and kidnapping is part of the price.", "kidnapping is part of the price")],
             [47.44, 50.38],
             {"lon": -78.2, "lat": 8.5, "hd": 9.0, "transition": "cut",
              "moves": [[0.06, -78.0, 8.4, 8.0, "cut"], [1.30, -77.9, 8.3, 6.4],
                        [2.60, -77.75, 8.2, 7.2]]},
             plate={"state": "night", "fills": [
                 {"region": DARIEN, "col": "#D2271B", "a": 0.30, "alpha": 0.55,
                  "why": "armed groups hold the route"}]},
             overlays=[
                 {"kind": "prop", "icon": "no_entry", "col": [255, 120, 110], "h": 0.070,
                  "geo": [-77.70, 8.30], "a": 0.20, "b": 2.6},
                 {"kind": "prop", "icon": "warning", "col": [255, 150, 90], "h": 0.050,
                  "geo": [-77.50, 8.05], "a": 2.35, "b": 4.0},
                 {"kind": "crowd", "region": DARIEN, "n": 9, "h": 0.020,
                  "a": 0.55, "b": 2.8, "red": 9},
                 {"kind": "display", "text": "ARMED GANGS", "a": 4.30, "b": 6.10,
                  "pos": [0.50, 0.24], "fs": 92, "col": [255, 150, 120], "shadow": True},
                 {"kind": "chip", "text": "kidnapping", "a": 6.55, "b": 7.30,
                  "pos": [0.50, 0.34], "fs": 50, "col": [255, 235, 228]}]),
        # ---------------------------------------------------------------- 13
        beat(13, "close",
             "No road. No bridge. Just jungle, a border, and people.",
             [cl("No road. No bridge.", "no road, no bridge"),
              cl("Just jungle, a border, and people.", "just jungle, a border")],
             [55.60, 59.32],
             {"lon": -95.0, "lat": 9.0, "hd": 118.0, "transition": "glide",
              "moves": [[0.25, -77.9, 8.3, 118.0], [1.55, -78.4, 8.4, 112.0],
                        [3.30, -78.4, 8.4, 13.0]]},
             plate={"state": "sat"},
             overlays=[
                 route(0.10, 3.6, gap=0.045, col=[250, 214, 20], w=0.0046,
                       reveal=1.0, dots=[[-79.4, 9.0], [-76.1, 6.2]])]),
    ],
}


if __name__ == "__main__":
    out = HERE / "story_v2.json"
    out.write_text(json.dumps(STORY, indent=1, ensure_ascii=False))
    words = sum(len(b["say"].split()) for b in STORY["beats"])
    print("wrote", out, "beats", len(STORY["beats"]), "words", words)
